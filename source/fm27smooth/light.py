"""Make the lighter crowd and shaders, from the player's own game files.

Nothing in the game is changed: the results are new files, kept next to the switch, which loads them by
itself. Each one has its own internal name, so the game can hold it and the original at the same time.
"""
import hashlib
import re
import struct

from . import SmoothError, mesh, shaders
from .bundle import read_bundle
from .serialized import SerializedFile

SHADERS = tuple("shaders_assets_%s.bundle" % name for name in (
    "fmuber", "sdr_blendedpitchshader", "crowdpeopledirectinstanced", "crowdpeopleindirectinstanced",
    "crowdseatsdirectinstanced", "crowdseatsindirectinstanced"))
CROWD = "match-crowd_assets_assets_data_match_crowd_fm27_runtime.bundle"
LAST_SHADER = "shaders_assets_finalpost.bundle"
ASSETS = "globalgamemanagers.assets"
STEPS = {"last_step": "step_last.bundle", "colour_step": "step_colour.bundle"}

# Triangles kept for the three simpler models of a spectator (the game has about 6000, 1900 and 340),
# and for the simplest model of a seat. The closest model is not changed.
_PERSON = ((3, 94), (2, 600), (1, 2000))
_SEAT = ((3, 70),)
_MESH, _SHADER, _BUNDLE = 43, 48, 142  # Unity's numbers for these kinds of objects


def make(game, log=lambda text: None):
    """Yield (source, made): `made` maps file names to their bytes, made from the game file `source`.

    It is the error instead when this version of the game is not known: the switch works without that part.
    """
    parts = [(name, lambda name=name: _shader(game, name)) for name in SHADERS]
    parts += [(ASSETS, lambda: _last_steps(game)), (CROWD, lambda: _crowd(game, log))]
    for number, (source, build) in enumerate(parts, 1):
        log("%d of %d" % (number, len(parts)))
        try:
            yield source, build()
        except SmoothError as e:
            yield source, e


def _one(items, what):
    items = list(items)
    if len(items) != 1:
        raise SmoothError("This game version is not supported (%s not found)." % what)
    return items[0]


def _own_name(name):
    return "CAB-" + hashlib.md5(("smooth" + name).encode(), usedforsecurity=False).hexdigest()


def _renamed(bundle, data, salt=""):
    """A bundle that holds one file, with new data and a name of its own."""
    name, = bundle.files()
    bundle.info = bytes(bundle.info).replace(name.encode(), _own_name(salt + name).encode())
    return bundle.rebuild_resized(data)


def _shader(game, name):
    bundle = read_bundle(game.read(name))
    f = SerializedFile(bundle.data, 0)
    obj = _one((o for o in f.objects if o.class_id == _SHADER), "shader")
    content = bundle.data[obj.offset:obj.offset + obj.size]
    new = shaders.lighten(content, f.read(obj, 20), obj.offset, shaders.changes_for(name))
    read_bundle.cache_clear()  # its name changes below
    return {name.replace("shaders_assets_", ""): _renamed(bundle, f.replace(obj, new))}


def _last_steps(game):
    """Our own last two steps of the image: smooth edges, sharpness and exposure, then a clean enlargement."""
    data = game.read(ASSETS)
    objects = {hashlib.sha256(data[o.offset:o.offset + o.size]).hexdigest(): o
               for o in SerializedFile(data).objects if o.class_id == _SHADER}
    made = {}
    for step, file in STEPS.items():
        changes = shaders.changes_for(step)
        obj = objects.get(changes["sha256"])
        if obj is None:
            raise SmoothError("This game version is not supported (last steps of the image).")
        shader = data[obj.offset:obj.offset + obj.size]
        fields = {k: (at, struct.unpack_from("<i", shader, at)[0]) for k, at in changes["fields"].items()}
        # The game keeps these shaders outside any bundle: ours travel in a copy of a small one.
        bundle = read_bundle(game.read(LAST_SHADER))
        read_bundle.cache_clear()
        f = SerializedFile(bundle.data, 0)
        place = _one((o for o in f.objects if o.class_id == _SHADER), "shader")
        made[file] = _renamed(bundle, f.replace(place, shaders.lighten(shader, fields, 0, changes)), step)
    return made


def _crowd(game, log):
    """The same models under another name, and the list "model, address in the file"."""
    bundle = read_bundle(game.read(CROWD))
    read_bundle.cache_clear()
    files = bundle.files()
    main = _one((name for name in files if not name.endswith(".resS")), "crowd models")
    f = SerializedFile(bundle.data, files[main])
    data, names = bytearray(bundle.data), {}
    models = [obj for obj in f.objects if obj.class_id == _MESH]
    for number, obj in enumerate(models):
        if number % 20 == 0:
            log("crowd, %d%%" % (100 * number // len(models)))
        fields = f.read(obj, 20)
        name = names[obj.path_id] = fields["m_Name"][1]
        plan = _PERSON if name.startswith("Crowd_") else _SEAT if name.startswith("StadiumSeat") else ()
        if plan:
            if fields["m_IndexFormat"][1] != 0 or fields["m_SubMeshes.length"][1] != 4:
                raise SmoothError("This game version is not supported (crowd models).")
            stream = fields.get("m_StreamData.path", (0, ""))[1]
            at = files[stream.split("/")[-1]] + fields["m_StreamData.offset"][1] if stream else None
            read = mesh.vertex_reader(bundle.data, fields, at)
            _simplify(bundle.data, data, fields, read, plan, name.startswith("Crowd_"))
    if not names:
        raise SmoothError("This game version is not supported (crowd models).")
    index = f.read(_one((o for o in f.objects if o.class_id == _BUNDLE), "list of crowd models"), 100000)
    lines = []
    for key, (_, address) in index.items():
        entry = re.fullmatch(r"(m_Container\[\d+\]\.data)\.first", key)
        name = entry and names.get(index[entry[1] + ".second.asset.m_PathID"][1])
        if name:
            lines.append("%s\t%s" % (name, address))
    own = _own_name(main)
    # the name also appears inside the file, where a model says in which part its points are
    data = bytes(data).replace(main.encode(), own.encode())
    info = bytes(bundle.info).replace(main.encode(), own.encode())
    bundle.info = info
    return {"crowd.models": bundle.rebuild(data), "crowd.txt": "\n".join(lines).encode()}


def _simplify(original, data, fields, read, plan, person):
    """Shorten the triangle lists of one model; `plan` holds (level of detail, triangles wanted)."""
    def bones(i):
        weights = {}
        for w, j in zip(read(mesh.BONE_WEIGHTS, i), read(mesh.BONE_INDICES, i)):
            weights[j] = weights.get(j, 0) + w
        return weights

    def position(i):
        return read(mesh.POSITION, i)

    def look(i):  # the flat faces of a seat must keep their own light
        return read(mesh.UV, i) if person else (*read(mesh.UV, i), *(.4 * x for x in read(mesh.NORMAL, i)))

    def same_look(i):
        return tuple(round(x, 2) for x in read(mesh.UV, i)), read(mesh.COLOR, i)

    for level, target in plan:
        sub = "m_SubMeshes[%d].data." % level
        count = fields[sub + "indexCount"][1]
        start = fields["m_IndexBuffer.length"][0] + 4 + fields[sub + "firstByte"][1]
        if fields[sub + "baseVertex"][1] or fields[sub + "topology"][1]:
            raise SmoothError("This game version is not supported (crowd models).")
        if count // 3 <= target:
            continue
        index = struct.unpack_from("<%dH" % count, original, start)
        triangles = mesh.simplify([index[i:i + 3] for i in range(0, count, 3)], position, look, bones, target,
                                  weight=mesh.seen_from_pitch if person and level == 3 else None)
        if person and level > 1:
            triangles = mesh.share_vertices(triangles, position, same_look)
        if len(triangles) > target * 1.6:
            raise SmoothError("This game version is not supported (crowd models).")
        struct.pack_into("<%dH" % (3 * len(triangles)), data, start, *[i for t in triangles for i in t])
        struct.pack_into("<I", data, fields[sub + "indexCount"][0], 3 * len(triangles))
