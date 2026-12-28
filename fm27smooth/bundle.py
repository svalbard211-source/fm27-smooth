"""Read and rebuild UnityFS bundles, using only the standard library.

Only the blocks that really change are compressed again; every other byte of the
bundle is copied as is.
"""
import lzma
import struct

from . import SmoothError

NONE, LZMA, LZ4, LZ4HC = 0, 1, 2, 3


def lz4_decompress(src):
    out = bytearray()
    i = 0

    def length(n):
        nonlocal i
        if n == 15:
            while True:
                b = src[i]
                i += 1
                n += b
                if b != 255:
                    break
        return n

    while i < len(src):
        token = src[i]
        i += 1
        n = length(token >> 4)
        out += src[i:i + n]
        i += n
        if i >= len(src):
            break
        back = src[i] | src[i + 1] << 8
        i += 2
        n = length(token & 15) + 4
        p = len(out) - back
        if back >= n:
            out += out[p:p + n]
        else:
            chunk = bytes(out[p:])
            out += (chunk * (n // back + 1))[:n]
    return bytes(out)


def lz4_compress(src):
    out = bytearray()

    def length(n):
        while n >= 255:
            out.append(255)
            n -= 255
        out.append(n)

    def sequence(literals, back=0, n=0):
        out.append(min(len(literals), 15) << 4 | (min(n - 4, 15) if n else 0))
        if len(literals) >= 15:
            length(len(literals) - 15)
        out.extend(literals)
        if n:
            out.extend(struct.pack("<H", back))
            if n - 4 >= 15:
                length(n - 19)

    seen = {}
    i = start = 0
    while i < len(src) - 12:  # LZ4 rule: no match may start in the last 12 bytes
        key = src[i:i + 4]
        j = seen.get(key, -1)
        seen[key] = i
        if j < 0 or i - j > 65535:
            i += 1
            continue
        n = 4
        while i + n < len(src) - 5 and src[j + n] == src[i + n]:
            n += 1
        sequence(src[start:i], i - j, n)
        for t in range(i + 1, min(i + n, len(src) - 4)):
            seen[src[t:t + 4]] = t
        i += n
        start = i
    sequence(src[start:])
    return bytes(out)


def _decompress(data, flags):
    mode = flags & 63
    if mode == NONE:
        return data
    if mode in (LZ4, LZ4HC):
        return lz4_decompress(data)
    if mode == LZMA:
        p = data[0]
        spec = {"id": lzma.FILTER_LZMA1, "dict_size": struct.unpack("<I", data[1:5])[0],
                "lc": p % 9, "lp": p // 9 % 5, "pb": p // 45}
        return lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=[spec]).decompress(data[5:])
    raise SmoothError("Unknown compression in a game file.")


class Bundle:
    def __init__(self, raw):
        try:
            self._parse(raw)
        except (struct.error, IndexError, ValueError, lzma.LZMAError) as e:
            raise SmoothError("A game file is damaged or has an unknown format.") from e

    def _parse(self, raw):
        if raw[:8] != b"UnityFS\0" or struct.unpack(">I", raw[8:12])[0] < 7:
            raise SmoothError("A game file has an unknown format.")
        self.raw = raw
        i = raw.index(b"\0", raw.index(b"\0", 12) + 1) + 1
        size, packed, _, flags = struct.unpack(">QIII", raw[i:i + 20])
        if size != len(raw) or flags & 128:
            raise SmoothError("A game file is damaged or has an unknown format.")
        self._sizes_at = i
        self._info_at = (i + 20 + 15) & ~15
        self.flags = flags
        self.info = _decompress(raw[self._info_at:self._info_at + packed], flags)
        p = self._info_at + packed
        if flags & 0x200:
            p = (p + 15) & ~15
        self.blocks = []  # (offset in raw, packed size, size, flags)
        data = bytearray()
        for k in range(struct.unpack(">I", self.info[16:20])[0]):
            size, packed, f = struct.unpack(">IIH", self.info[20 + 10 * k:30 + 10 * k])
            block = _decompress(raw[p:p + packed], f)
            if len(block) != size:
                raise SmoothError("A game file is damaged.")
            self.blocks.append((p, packed, size, f))
            data += block
            p += packed
        self.data = bytes(data)

    def files(self):
        """Offset of each file inside the decompressed data."""
        o = 20 + 10 * len(self.blocks)
        count = struct.unpack(">I", self.info[o:o + 4])[0]
        o += 4
        result = {}
        for _ in range(count):
            offset = struct.unpack(">Q", self.info[o:o + 8])[0]
            end = self.info.index(b"\0", o + 20)
            result[self.info[o + 20:end].decode()] = offset
            o = end + 1
        return result

    def rebuild(self, data):
        """The same bundle with other data of the same length."""
        if len(data) != len(self.data):
            raise ValueError("data must keep its length")
        info, body, at = bytearray(self.info), [], 0
        for k, (p, packed, size, f) in enumerate(self.blocks):
            chunk = self.raw[p:p + packed]
            new = bytes(data[at:at + size])
            if new != self.data[at:at + size]:
                if f & 63 == LZMA:
                    raise SmoothError("Unsupported compression in a game file.")
                chunk = lz4_compress(new) if f & 63 else new
                if len(chunk) >= size:
                    chunk, f = new, f & ~63
                struct.pack_into(">IIH", info, 20 + 10 * k, size, len(chunk), f)
            body.append(chunk)
            at += size
        body, info = b"".join(body), bytes(info)
        packed = lz4_compress(info) if self.flags & 63 else info
        if self.flags & 63 and len(packed) >= len(info):  # the game refuses a table that grew
            raise SmoothError("A game file could not be rebuilt.")
        table = packed
        if self.flags & 0x200:
            table += b"\0" * (-(self._info_at + len(packed)) % 16)
        head = self.raw[:self._sizes_at] + struct.pack(
            ">QIII", self._info_at + len(table) + len(body), len(packed), len(info), self.flags)
        return head + b"\0" * (self._info_at - len(head)) + table + body
