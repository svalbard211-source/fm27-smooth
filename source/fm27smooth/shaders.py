"""Skip parts of the game's shaders, the small programs that colour each pixel (Windows only).

`shaders.json` lists, for each program of FM27 that is made lighter, what to skip. A program is
recognised by the checksum it carries (DXBC, the Direct3D format). Positions count 4-byte words.

    "checksum": ["new checksum", [start, length, ...], {"position": [new words]}]
                                  replaced by "do nothing"  small rewrites

Nothing is moved: a program keeps its length. No game code is stored in this project.
"""
import json
import struct
from pathlib import Path

from . import SmoothError
from .bundle import lz4_compress, lz4_decompress

_NOTHING = struct.pack("<I", 0x0100003A)  # the "nop" instruction
_UNKNOWN = "This game version is not supported (shaders)."


def changes_for(file):
    return json.loads((Path(__file__).parent / "shaders.json").read_text("utf8"))[file]


def lighten(shader, fields, base, changes):
    """New bytes of a Shader object. `fields` come from SerializedFile.read, relative to `base`."""
    def value(name):
        at, v = fields[name]
        return at - base, v

    if value("platforms.length")[1] != 1 or value("platforms[0].data")[1] != 4:  # 4: Direct3D 11
        raise SmoothError(_UNKNOWN)
    length_at, length = value("compressedBlob.length")
    blob_at = length_at + 4
    new, blob, todo = bytearray(shader), b"", dict(changes.get("programs", {}))
    for i in range(value("offsets[0].data.length")[1]):
        offset_at, offset = value("offsets[0].data[%d].data" % i)
        size_at, size = value("compressedLengths[0].data[%d].data" % i)
        packed = shader[blob_at + offset:blob_at + offset + size]
        data = bytearray(lz4_decompress(packed))
        changed = _cut_programs(data, changes.get("programs", {}), todo)
        for segment, at, old, word in changes.get("words", ()):
            if segment == i:
                if struct.unpack_from("<I", data, at)[0] != old:
                    raise SmoothError(_UNKNOWN)
                struct.pack_into("<I", data, at, word)
                changed = True
        if changed:
            packed = lz4_compress(bytes(data))
        struct.pack_into("<I", new, offset_at, len(blob))
        struct.pack_into("<I", new, size_at, len(packed))
        blob += packed
    if todo:
        raise SmoothError(_UNKNOWN)
    struct.pack_into("<I", new, length_at, len(blob))
    rest = blob_at + ((length + 3) & ~3)
    return bytes(new[:blob_at]) + blob + bytes(-len(blob) % 4) + shader[rest:]


def _cut_programs(data, programs, todo):
    changed, at = False, data.find(b"DXBC")
    while at >= 0:
        checksum = bytes(data[at + 4:at + 20]).hex()
        if checksum in programs:
            new_checksum, cuts, rewrites = programs[checksum]
            for start, length in zip(cuts[::2], cuts[1::2]):
                data[at + 4 * start:at + 4 * (start + length)] = _NOTHING * length
            for start, words in rewrites.items():
                struct.pack_into("<%dI" % len(words), data, at + 4 * int(start), *words)
            data[at + 4:at + 20] = bytes.fromhex(new_checksum)
            todo.pop(checksum, None)
            changed = True
        at = data.find(b"DXBC", at + 4)
    return changed
