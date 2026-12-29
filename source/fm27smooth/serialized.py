"""Minimal reader for Unity serialized files (format 22), with their type trees.

It gives the position of every field, so a value can be changed in place.
"""
import struct

from . import SmoothError

# Unity's shared string table. Type trees point into it by byte offset, so the order matters.
_COMMON = (
    "AABB AnimationClip AnimationCurve AnimationState Array Base BitField bitset bool char ColorRGBA "
    "Component data deque double dynamic_array FastPropertyName first float Font GameObject Generic|Mono "
    "GradientNEW GUID GUIStyle int list long|long map Matrix4x4f MdFour MonoBehaviour MonoScript m_ByteSize "
    "m_Curve m_EditorClassIdentifier m_EditorHideFlags m_Enabled m_ExtensionPtr m_GameObject m_Index "
    "m_IsArray m_IsStatic m_MetaFlag m_Name m_ObjectHideFlags m_PrefabInternal m_PrefabParentObject "
    "m_Script m_StaticEditorFlags m_Type m_Version Object pair PPtr<Component> PPtr<GameObject> "
    "PPtr<Material> PPtr<MonoBehaviour> PPtr<MonoScript> PPtr<Object> PPtr<Prefab> PPtr<Sprite> "
    "PPtr<TextAsset> PPtr<Texture> PPtr<Texture2D> PPtr<Transform> Prefab Quaternionf Rectf RectInt "
    "RectOffset second set short size SInt16 SInt32 SInt64 SInt8 staticvector string TextAsset TextMesh "
    "Texture Texture2D Transform TypelessData UInt16 UInt32 UInt64 UInt8 unsigned|int unsigned|long|long "
    "unsigned|short vector Vector2f Vector3f Vector4f m_ScriptingClassIdentifier Gradient Type* "
    "int2_storage int3_storage BoundsInt m_CorrespondingSourceObject m_PrefabInstance m_PrefabAsset "
    "FileSize Hash128 RenderingLayerMask"
)
_COMMON = ("\0".join(_COMMON.split()).replace("|", " ") + "\0").encode()

_FORMATS = {
    "bool": "?", "UInt8": "B", "char": "B", "SInt8": "b", "SInt16": "h", "short": "h", "UInt16": "H",
    "unsigned short": "H", "int": "i", "SInt32": "i", "unsigned int": "I", "UInt32": "I", "Type*": "I",
    "float": "f", "double": "d", "SInt64": "q", "long long": "q", "UInt64": "Q",
    "unsigned long long": "Q", "FileSize": "Q",
}


def _text(b, o):
    return b[o:b.index(b"\0", o)].decode("utf8", "replace")


def _name(strings, x):
    """Names come from the file's own table, or from Unity's when the top bit is set."""
    return _text(_COMMON, x & 0x7FFFFFFF) if x & 0x80000000 else _text(strings, x)


class Object:
    def __init__(self, path_id, class_id, offset, size, nodes, entry):
        self.path_id, self.class_id = path_id, class_id
        self.offset, self.size, self.nodes, self.entry = offset, size, nodes, entry


class SerializedFile:
    """`data` may hold a serialized file that starts at `start`."""

    def __init__(self, data, start=0):
        self.data = data
        try:
            self._parse(data, start)
        except (struct.error, IndexError, ValueError) as e:
            raise SmoothError("A game file has an unknown layout.") from e

    def _parse(self, b, start):
        version, = struct.unpack_from(">I", b, start + 8)
        size, data_at = struct.unpack_from(">QQ", b, start + 24)
        if version != 22 or not 1000 < size <= len(b) - start:
            raise SmoothError("A game file has an unknown layout.")
        en = self.endian = ">" if b[start + 16] else "<"
        o = b.index(b"\0", start + 48) + 1
        has_tree = b[o + 4]
        count, = struct.unpack_from(en + "I", b, o + 5)
        o += 9
        types = []
        for _ in range(count):
            class_id, = struct.unpack_from(en + "i", b, o)
            o += 7 + (16 if class_id == 114 else 0) + 16
            nodes = None
            if has_tree:
                n, length = struct.unpack_from(en + "II", b, o)
                o += 8
                strings = b[o + 32 * n:o + 32 * n + length]
                nodes = []
                for i in range(n):
                    _, level, _, t, nm, _, _, meta, _ = struct.unpack_from(en + "HBBIIiIIQ", b, o + 32 * i)
                    nodes.append((level, _name(strings, t), _name(strings, nm), meta))
                o += 32 * n + length
                deps, = struct.unpack_from(en + "I", b, o)
                o += 4 + 4 * deps
            types.append((class_id, nodes))
        count, = struct.unpack_from(en + "I", b, o)
        self._count_at = o
        o += 4
        self.objects = []
        for _ in range(count):
            o = start + ((o - start + 3) & ~3)
            pid, at, size, ti = struct.unpack_from(en + "qQII", b, o)
            class_id, nodes = types[ti]
            self.objects.append(Object(pid, class_id, start + data_at + at, size, nodes, o))
            o += 24

    def read(self, obj, array_limit=60):
        """Field path -> (offset, value). Long arrays only list their first items."""
        if not obj.nodes:
            raise SmoothError("A game file has no field names.")
        try:
            fields, used = _dump(self.data, self.endian, obj.nodes, obj.offset, array_limit)
        except (struct.error, IndexError) as e:
            raise SmoothError("A game file has an unknown layout.") from e
        if used != obj.size:
            raise SmoothError("A game file has an unknown layout.")
        return fields

    def replace(self, obj, content):
        """A new file, where `obj` may have another size. Only for a file that starts at 0."""
        old_end = obj.offset + obj.size
        after = [o for o in self.objects if o.offset > obj.offset]
        next_at = min((o.offset for o in after), default=len(self.data))
        step = 16  # every object starts at a multiple of 16
        gap = -(obj.offset + len(content)) % step if after else len(self.data) - old_end
        if after and any(o.offset % step for o in self.objects):
            raise SmoothError("A game file has an unknown layout.")
        new = bytearray(self.data[:obj.offset]) + content + bytes(gap) + self.data[next_at:]
        moved = len(new) - len(self.data)
        struct.pack_into(">Q", new, 24, len(new))
        struct.pack_into(self.endian + "I", new, obj.entry + 16, len(content))
        for o in after:
            at, = struct.unpack_from(self.endian + "Q", new, o.entry + 8)
            struct.pack_into(self.endian + "Q", new, o.entry + 8, at + moved)
        return bytes(new)

    def add(self, new):
        """A new file with more objects: (object of the same type, content). Only for a file that starts at 0.

        They get the path ids that follow the highest one.
        """
        d, en = self.data, self.endian
        header, data_at = struct.unpack_from(">I", d, 20)[0], struct.unpack_from(">Q", d, 32)[0]
        table_end = self.objects[-1].entry + 24
        path_id = max(o.path_id for o in self.objects)
        if self.objects[-1].path_id != path_id:  # the game looks for them in order
            raise SmoothError("A game file has an unknown layout.")
        entries, contents = b"", bytearray(d[data_at:])
        for number, (model, content) in enumerate(new, 1):
            contents += bytes(-len(contents) % 16)
            kind, = struct.unpack_from(en + "I", d, model.entry + 20)
            entries += struct.pack(en + "qQII", path_id + number, len(contents), len(content), kind)
            contents += content
        head = bytearray(d[:table_end]) + entries + d[table_end:48 + header]
        struct.pack_into(en + "I", head, self._count_at, len(self.objects) + len(new))
        struct.pack_into(">I", head, 20, len(head) - 48)
        head += bytes(-len(head) % 16)
        struct.pack_into(">QQ", head, 24, len(head) + len(contents), len(head))
        return bytes(head + contents)

    def names(self):
        """Path id -> (name, object, offset after the name) for scripts stored without field names."""
        result = {}
        for obj in self.objects:
            if obj.class_id == 114:
                n, = struct.unpack_from(self.endian + "i", self.data, obj.offset + 28)
                if 0 <= n <= obj.size - 32:
                    at = obj.offset + 32
                    name = self.data[at:at + n].decode("utf8", "replace")
                    result[obj.path_id] = (name, obj, at + (n + 3 & ~3))
        return result


def _dump(b, en, nodes, base, limit):
    out = {}

    def align(o):
        return base + ((o - base + 3) & ~3)

    def read(i, o, show, path):
        level, t, name, meta = nodes[i]
        end = i + 1
        while end < len(nodes) and nodes[end][0] > level:
            end += 1
        if t == "string":
            n, = struct.unpack_from(en + "i", b, o)
            if show:
                out[path + name] = (o, bytes(b[o + 4:o + 4 + n]).decode("utf8", "replace"))
            return align(o + 4 + n)
        if t in _FORMATS and end == i + 1:
            f = en + _FORMATS[t]
            if show:
                out[path + name] = (o, struct.unpack_from(f, b, o)[0])
            o += struct.calcsize(f)
        elif t == "TypelessData" or (end > i + 1 and nodes[i + 1][1] == "Array"):
            item = i + 2 if t == "TypelessData" else i + 3
            n, = struct.unpack_from(en + "i", b, o)
            if show:
                out[path + name + ".length"] = (o, n)
            o += 4
            if t == "TypelessData" or nodes[item][1] in ("UInt8", "char"):
                o += n
            else:
                for x in range(n):
                    o = read(item, o, show and x < limit, "%s%s[%d]." % (path, name, x))
            if t != "TypelessData" and nodes[i + 1][3] & 0x4000:
                o = align(o)
        else:
            k = i + 1
            while k < end:
                o = read(k, o, show, path + (name + "." if level else ""))
                child = nodes[k][0]
                k += 1
                while k < end and nodes[k][0] > child:
                    k += 1
        return align(o) if meta & 0x4000 else o

    return out, read(0, base, True, "") - base
