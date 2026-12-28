"""Every value the tool can change, where it lives, and how to write it.

Each tweak reads the game's own field names or checks the value it expects to find.
If anything looks different (new game version, another mod), it stops before writing.
"""
import math
import struct

from . import SmoothError, mesh
from .bundle import Bundle
from .serialized import SerializedFile

SETTINGS = "settings_assets_all.bundle"
GRAPHICS = "graphics_assets_all.bundle"
SCENE = "scenes_scenes_matchplayback.bundle"
CROWD = "match-crowd_assets_assets_data_match_crowd_fm27_runtime.bundle"
PITCH = "art-stadiums-pitch_assets_all.bundle"
GROUND = "art-environments-tiles_assets_stadiums.bundle"
ASSETS = "globalgamemanagers.assets"
MANAGERS = "globalgamemanagers"


class Option:
    """One setting: the file it lives in, the game's own value, and the range allowed."""

    def __init__(self, file, original, low, high, help):
        self.file, self.original, self.low, self.high, self.help = file, original, low, high, help

    def parse(self, value):
        try:
            v = type(self.original)(value)
        except (TypeError, ValueError):
            v = None
        if v is None or not self.low <= v <= self.high:
            raise SmoothError("Value out of range: expected %s to %s." % (self.low, self.high))
        return v


OPTIONS = {
    # crowd
    "crowd_fidelity": Option(SETTINGS, 1, 0, 1, "1: PC crowd, 0: the lighter crowd the game keeps for the Switch"),
    "crowd_shadows": Option(SETTINGS, 1, 0, 1, "shadows received by the crowd"),
    "crowd_attendance": Option(SETTINGS, 1.0, 0.1, 1.0, "1.0: full crowd, 0.75: a quarter of the spectators are not drawn"),
    "crowd_lod_bias": Option(CROWD, 1.5, 0.2, 1.5, "lower: spectators switch to simpler models sooner"),
    "crowd_far_triangles": Option(CROWD, 0, 0, 340, "triangles of a distant spectator (0: original, about 340)"),
    "crowd_mid_triangles": Option(CROWD, 0, 0, 2000, "triangles of a mid-distance spectator (0: original)"),
    "seat_triangles": Option(CROWD, 0, 0, 300, "triangles of a distant seat (0: original)"),
    # pitch
    "grass_distance": Option(PITCH, 50.0, 0.0, 50.0, "distance of the 3D grass, in metres"),
    "simple_pitch": Option(ASSETS, 0, 0, 1, "1: the simple pitch of the game's Balanced quality"),
    "ground_last": Option(GROUND, 0, 0, 1, "1: draws the ground around the stadium last, only where it can be seen"),
    # floodlights and match camera
    "floodlights": Option(SCENE, 8, 2, 8, "8: original, 2: two stronger lights that cover the same pitch"),
    "floodlight_power": Option(SCENE, 59600.0, 10000.0, 200000.0, "power of each light when there are two"),
    "reflection_probes": Option(SCENE, 0, 0, 1, "0: all of them, 1: only the main one"),
    "edge_smoothing": Option(SCENE, 2, 0, 2, "smooth edges of the 3D image. 0: none, 1: FXAA, 2: SMAA"),
    # render profile
    "interface_copy": Option(SETTINGS, 1, 0, 1, "1: draws the interface in a separate image first, 0: directly"),
    "lights_per_object": Option(GRAPHICS, 8, 1, 8, "lights computed per object"),
    "hdr_precision": Option(GRAPHICS, 1, 0, 1, "1: 64-bit colour buffer, 0: 32-bit"),
    "opaque_copy": Option(GRAPHICS, 1, 0, 1, "extra copy of the image, for effects seen through glass"),
    "upscaling_filter": Option(GRAPHICS, 0, 0, 4, "0: automatic, 1: bilinear, 2: nearest, 3: FSR, 4: STP"),
    "shadow_distance": Option(GRAPHICS, 80.0, 0.0, 80.0, "distance of shadows, in metres"),
    "shadow_cascades": Option(GRAPHICS, 4, 1, 4, "levels of shadow detail"),
    "match_shadow_cascades": Option(GRAPHICS, 4, 1, 4, "the same, for the profile used while a match plays"),
    # image effects
    "fx_reflections": Option(ASSETS, 1, 0, 1, "screen-space reflections"),
    "fx_light_map": Option(ASSETS, 1, 0, 1, "extra light map used by indirect light"),
    "fx_indirect_light": Option(ASSETS, 1, 0, 1, "indirect light"),
    "fx_soft_shadows": Option(ASSETS, 1, 0, 1, "extra soft shadows"),
    "fx_finish": Option(ASSETS, 1, 0, 1, "final sharpening and colour pass"),
    # engine
    "decal_technique": Option(ASSETS, 0, 0, 1, "0: automatic, 1: lighter technique for pitch and stadium decals"),
    "decal_layers": Option(ASSETS, 1, 0, 1, "decals limited to chosen objects"),
    "depth_first_pass": Option(ASSETS, 1, 0, 1, "1: draws the scene a first time for depth only, 0: skips it"),
    "msaa": Option(ASSETS, 8, 1, 8, "samples per pixel for edge smoothing: 1, 2, 4 or 8"),
    "shadow_map": Option(ASSETS, 2048, 512, 2048, "size of the main shadow map"),
    "floodlight_shadows": Option(ASSETS, 1, 0, 1, "shadows cast by the floodlights"),
    "floodlight_shadow_map": Option(ASSETS, 8192, 1024, 8192, "size of the floodlight shadow map"),
    "soft_shadows": Option(ASSETS, 1, 0, 1, "blurred shadow edges"),
    "soft_shadow_quality": Option(ASSETS, 3, 1, 3, "quality of blurred shadow edges"),
    "light_cookies": Option(ASSETS, 1, 0, 1, "patterns projected by lights"),
    "model_detail": Option(MANAGERS, 2.0, 0.4, 2.0, "detail of 3D models at a distance"),
    "anisotropic": Option(MANAGERS, 1, 0, 1, "sharper textures seen at an angle"),
    "bones": Option(MANAGERS, 4, 1, 4, "bones per vertex for player animation: 1, 2 or 4"),
}
_CHOICES = {"msaa": (1, 2, 4, 8), "bones": (1, 2, 4), "floodlights": (2, 8),
            "shadow_map": (512, 1024, 2048), "floodlight_shadow_map": (1024, 2048, 4096, 8192)}
ORIGINALS = {k: o.original for k, o in OPTIONS.items()}


def parse(values):
    """Check names and ranges; keep only what differs from the game's own values."""
    result = {}
    for key, value in values.items():
        if key not in OPTIONS:
            raise SmoothError("Unknown setting: %s" % key)
        v = OPTIONS[key].parse(value)
        if v not in _CHOICES.get(key, (v,)):
            raise SmoothError("%s must be one of: %s" % (key, ", ".join(map(str, _CHOICES[key]))))
        if v != OPTIONS[key].original:
            result[key] = v
    if "floodlight_power" in result and "floodlights" not in result:
        del result["floodlight_power"]
    return result


def files_for(values):
    """Game files that must change for these values."""
    files = {OPTIONS[k].file for k in values}
    return sorted(files)


class Editor:
    """In-place edits of one file, each checked against the original value first."""

    def __init__(self, data):
        self.original = data
        self.data = bytearray(data)

    def check(self, offset, fmt, expected, what):
        found, = struct.unpack_from(fmt, self.original, offset)
        if abs(found - expected) > 1e-5 * max(1, abs(expected)):
            raise NotOriginal(what)

    def put(self, offset, fmt, value):
        struct.pack_into(fmt, self.data, offset, value)

    def swap(self, offset, fmt, original, value, what):
        self.check(offset, fmt, original, what)
        self.put(offset, fmt, value)


class NotOriginal(SmoothError):
    def __init__(self, what):
        super().__init__("A game file is not in its original state (%s)." % what)


def _one(items, what):
    items = list(items)
    if len(items) != 1:
        raise SmoothError("This game version is not supported (%s not found)." % what)
    return items[0]


def _serialized(bundle):
    names = [n for n in bundle.files() if not n.endswith((".resS", ".resource"))]
    return [SerializedFile(bundle.data, bundle.files()[n]) for n in names]


def apply(file, raw, values):
    """New content of one file. With no values, only checks that the file is original."""
    if file in (ASSETS, MANAGERS):
        editor = Editor(raw)
        _assets(editor, values) if file == ASSETS else _managers(editor, values)
        return bytes(editor.data)
    bundle = Bundle(raw)
    editor = Editor(bundle.data)
    {SETTINGS: _settings, GRAPHICS: _graphics, SCENE: _scene, CROWD: _crowd, PITCH: _pitch,
     GROUND: _ground}[file](
        bundle, editor, values)
    data = bytes(editor.data)
    return raw if data == bundle.data else bundle.rebuild(data)


# --- one function per file -------------------------------------------------------------

def _settings(bundle, ed, v):
    d = bundle.data
    a = d.find(b"DefaultConfigurationProvider")
    z = d.find(b"Backtrace Configuration", a)
    if a < 0 or z < 0:
        raise SmoothError("This game version is not supported (settings not found).")
    for key, field, fmt in (("crowd_fidelity", b"AllowHighFidelityCrowd", "<i"),
                            ("crowd_shadows", b"AllowCrowdReceiveShadows", "<i"),
                            ("crowd_attendance", b"CrowdAttendanceScalar", "<f"),
                            ("interface_copy", b"AllowUIColorspaceConversion", "<i")):
        entry = struct.pack("<I", len(field)) + field
        if d.count(entry, a, z) != 1:
            raise SmoothError("This game version is not supported (settings not found).")
        at = (d.index(entry, a, z) + len(entry) + 3) & ~3
        ed.swap(at, fmt, ORIGINALS[key], v.get(key, ORIGINALS[key]), key)


def _graphics(bundle, ed, v):
    profiles = {}
    for f in _serialized(bundle):
        for obj in f.objects:
            fields = f.read(obj)
            profiles[fields.get("m_Name", (0, ""))[1].strip()] = fields
    for key, profile, field, fmt in (
            ("lights_per_object", "Standalone_Custom_Default", "m_additionalLightsPerObjectLimit", "<i"),
            ("hdr_precision", "Standalone_Custom_Default", "m_hdrColorBufferPrecision", "<i"),
            ("opaque_copy", "Standalone_Custom_Default", "m_requireOpaqueTexture", "<B"),
            ("upscaling_filter", "Standalone_Custom_Default", "m_upscalingFilter", "<i"),
            ("shadow_distance", "Standalone_Custom_Default", "m_shadowDistance", "<f"),
            ("shadow_cascades", "Standalone_Custom_Default", "m_shadowCascadeCount", "<i"),
            ("match_shadow_cascades", "MatchPlayback", "m_shadowCascadeCount", "<i")):
        fields = profiles.get("URPOverrideQualitySettings_" + profile, {})
        if field not in fields:
            raise SmoothError("This game version is not supported (%s not found)." % field)
        ed.swap(fields[field][0], fmt, ORIGINALS[key], v.get(key, ORIGINALS[key]), key)


def _script_value(bundle, field, name=None):
    def hits():
        for f in _serialized(bundle):
            for obj in f.objects:
                if obj.class_id == 114 and any(n[2] == field for n in obj.nodes or ()):
                    fields = f.read(obj)
                    if name is None or fields["m_Name"][1] == name:
                        for path, (at, _) in fields.items():
                            if path.endswith(field):
                                yield at
    return _one(hits(), field)


def _pitch(bundle, ed, v):
    ed.swap(_script_value(bundle, "m_maxGrassDistance"), "<f", ORIGINALS["grass_distance"],
            v.get("grass_distance", ORIGINALS["grass_distance"]), "grass_distance")


def _ground(bundle, ed, v):
    """Drawn after the pitch and the stands (2000), the hidden part of the ground costs nothing."""
    def queues():
        for f in _serialized(bundle):
            for obj in f.objects:
                if obj.class_id == 21:
                    fields = f.read(obj, 1)
                    if fields["m_Name"][1] == "GrassWild_01_M":
                        yield fields["m_CustomRenderQueue"][0]
    ed.swap(_one(queues(), "ground"), "<i", -1, 2100 if v.get("ground_last") else -1, "ground_last")


def _crowd(bundle, ed, v):
    ed.swap(_script_value(bundle, "m_lodBias", "CrowdPeopleDataFM27"), "<f", ORIGINALS["crowd_lod_bias"],
            v.get("crowd_lod_bias", ORIGINALS["crowd_lod_bias"]), "crowd_lod_bias")
    far, mid, seat = (v.get(k, 0) for k in ("crowd_far_triangles", "crowd_mid_triangles", "seat_triangles"))
    if not (far or mid or seat):
        return
    d, offsets = bundle.data, bundle.files()
    for f in _serialized(bundle):
        for obj in f.objects:
            if obj.class_id != 43:
                continue
            fields = f.read(obj, 20)
            name = fields["m_Name"][1]
            plan = [(3, far), (2, mid)] if name.startswith("Crowd_") else \
                [(3, seat)] if name.startswith("StadiumSeat") else []
            plan = [(level, target) for level, target in plan if target]
            if not plan:
                continue
            if fields["m_IndexFormat"][1] != 0 or fields["m_SubMeshes.length"][1] != 4:
                raise SmoothError("This game version is not supported (crowd models).")
            stream = fields.get("m_StreamData.path", (0, ""))[1]
            at = offsets[stream.split("/")[-1]] + fields["m_StreamData.offset"][1] if stream else None
            _simplify_model(ed, fields, mesh.vertex_reader(d, fields, at), plan)


def _simplify_model(ed, fields, read, plan):
    """Shorten the triangle lists of one model; `plan` holds (level of detail, triangles wanted)."""
    def bones(i):
        weights = {}
        for w, j in zip(read(mesh.BONE_WEIGHTS, i), read(mesh.BONE_INDICES, i)):
            weights[j] = weights.get(j, 0) + w
        return weights

    for level, target in plan:
        sub = "m_SubMeshes[%d].data." % level
        count = fields[sub + "indexCount"][1]
        start = fields["m_IndexBuffer.length"][0] + 4 + fields[sub + "firstByte"][1]
        if fields[sub + "baseVertex"][1] or fields[sub + "topology"][1]:
            raise SmoothError("This game version is not supported (crowd models).")
        if count // 3 <= target:
            continue
        index = struct.unpack_from("<%dH" % count, ed.original, start)
        triangles = mesh.simplify([index[i:i + 3] for i in range(0, count, 3)],
                                  lambda i: read(mesh.POSITION, i), lambda i: read(mesh.UV, i), bones, target)
        if len(triangles) > target * 1.6:
            raise SmoothError("A crowd model cannot go down to %d triangles; try a higher value." % target)
        struct.pack_into("<%dH" % (3 * len(triangles)), ed.data, start, *[i for t in triangles for i in t])
        ed.put(fields[sub + "indexCount"][0], "<I", 3 * len(triangles))


_CAMERA_CONTROL = 4727068842518486734  # script that sets SMAA again at every match


def _edge_smoothing(ed, scripts, v):
    camera = _one((m for m in scripts if "m_Antialiasing" in m), "match camera")
    control = _one((m for m in scripts if m["m_Script.m_PathID"][1] == _CAMERA_CONTROL), "match camera")
    wanted = v.get("edge_smoothing", 2)
    ed.swap(camera["m_Antialiasing"][0], "<i", 2, wanted, "edge_smoothing")
    ed.swap(control["m_Enabled"][0], "<B", 1, 1 if wanted == 2 else 0, "edge_smoothing")


_KEPT = {"Pitch A": (1, -1), "Pitch C": (-1, 1)}  # signs of x and z: two opposite corners
_OFF = ("Pitch B", "Pitch D", "Pitch A (Fill)", "Pitch B (Fill)", "Pitch C (Fill)", "Pitch D (Fill)")
_LIGHT_AT, _HALF_PITCH, _MARGIN = (80.0, 100.0, 90.0), (38.0, 56.0), 5.0


def _look(f):
    """Quaternion that turns (0, 0, 1) towards f."""
    n = math.sqrt(sum(a * a for a in f))
    x, y, z = (a / n for a in f)
    yaw, tilt = math.atan2(x, z) / 2, -math.asin(y) / 2
    return (math.cos(yaw) * math.sin(tilt), math.sin(yaw) * math.cos(tilt),
            -math.sin(yaw) * math.sin(tilt), math.cos(yaw) * math.cos(tilt))


def _scene(bundle, ed, v):
    scene = _serialized(bundle)[-1]
    objects = {o.path_id: (o.class_id, scene.read(o, 200)) for o in scene.objects}

    def owner(fields):
        return fields["m_GameObject.m_PathID"][1]
    _edge_smoothing(ed, [m for class_id, m in objects.values() if class_id == 114], v)
    lights, probes = {}, []
    for class_id, m in objects.values():
        if class_id == 215:
            probes.append((objects[owner(m)][1]["m_Name"][1], m))
        if class_id == 108:
            lights[objects[owner(m)][1]["m_Name"][1]] = {"owner": owner(m), "light": m, "parent": [0.0] * 3}
    for class_id, m in objects.values():
        for light in lights.values():
            if class_id in (4, 114) and owner(m) == light["owner"]:
                if class_id == 4:
                    light["place"] = m
                    up = m["m_Father.m_PathID"][1]
                    while up:
                        q = objects[up][1]
                        if any(abs(q["m_LocalRotation." + a][1]) > 1e-4 or abs(q["m_LocalScale." + a][1] - 1) > 1e-4
                               for a in "xyz"):
                            raise SmoothError("This game version is not supported (floodlights).")
                        light["parent"] = [p + q["m_LocalPosition." + a][1] for p, a in zip(light["parent"], "xyz")]
                        up = q["m_Father.m_PathID"][1]
                elif "m_maxLightIntensity" in m:
                    light["control"] = m
    small = [m for name, m in probes if name != "Reflection Probe"]
    if set(lights) != set(_KEPT) | set(_OFF) | {"Sun"} or not small \
            or len(small) != len(probes) - 1 or any("control" not in lights[n] for n in (*_KEPT, *_OFF)):
        raise SmoothError("This game version is not supported (match scene).")
    for name in (*_KEPT, *_OFF):
        power = 6000 if "Fill" in name else 5000
        ed.check(lights[name]["control"]["m_maxLightIntensity"][0], "<f", power, "floodlights")
    if v.get("reflection_probes"):
        for m in small:  # a tiny box under the stadium: no pixel uses it any more
            for a in "xyz":
                ed.put(m["m_BoxSize." + a][0], "<f", 0.01)
            ed.put(m["m_BoxOffset.y"][0], "<f", -500.0)
            ed.put(m["m_BlendDistance"][0], "<f", 0.0)
    if v.get("floodlights", 8) != 2:
        return
    for name in _OFF:
        ed.put(lights[name]["control"]["m_maxLightIntensity"][0], "<f", 0.0)
        ed.put(lights[name]["light"]["m_Range"][0], "<f", 0.01)
    power = v.get("floodlight_power", ORIGINALS["floodlight_power"])
    everything = lights["Pitch A (Fill)"]["light"]["m_CullingMask.m_Bits"][1]
    for name, (sx, sz) in _KEPT.items():
        light = lights[name]
        at = (sx * _LIGHT_AT[0], _LIGHT_AT[1], sz * _LIGHT_AT[2])
        aim = [-a for a in at]
        far = math.sqrt(sum(a * a for a in aim))
        angle = 0
        for x in (-_HALF_PITCH[0], _HALF_PITCH[0]):
            for z in (-_HALF_PITCH[1], _HALF_PITCH[1]):
                w = (x - at[0], -at[1], z - at[2])
                dot = sum(i * j for i, j in zip(w, aim)) / far / math.sqrt(sum(i * i for i in w))
                angle = max(angle, math.degrees(math.acos(dot)))
        for a, p, base in zip("xyz", at, light["parent"]):
            ed.put(light["place"]["m_LocalPosition." + a][0], "<f", p - base)
        for a, q in zip("xyzw", _look(aim)):
            ed.put(light["place"]["m_LocalRotation." + a][0], "<f", q)
        ed.put(light["light"]["m_SpotAngle"][0], "<f", 2 * (angle + _MARGIN))
        ed.put(light["light"]["m_InnerSpotAngle"][0], "<f", 2 * (angle - _MARGIN))
        ed.put(light["light"]["m_CullingMask.m_Bits"][0], "<I", everything)
        ed.put(light["control"]["m_maxLightIntensity"][0], "<f", power)


_RENDERER = "UniversalRenderPipelineAsset_Standalone_Custom_Renderer"
_PIPELINE = "UniversalRenderPipelineAsset_Standalone_Custom"
_EFFECTS = {"fx_reflections": "ShinySSRR", "fx_light_map": "RadiantShadowMapRenderFeature",
            "fx_indirect_light": "RadiantRenderFeature", "fx_soft_shadows": "UmbraRenderFeature",
            "fx_finish": "Beautify"}
# This file has no field names: rank of each 4-byte field in the pipeline settings.
_PIPELINE_FIELDS = {"msaa": (17, "<i"), "shadow_map": (35, "<i"), "floodlight_shadows": (38, "<i"),
                    "floodlight_shadow_map": (39, "<i"), "soft_shadows": (57, "<i"), "soft_shadow_quality": (60, "<i"),
                    "light_cookies": (66, "<B")}
_LAYERS = -134217609  # drawing layers of the Custom renderer: all but the two of the detailed pitch


def _assets(ed, v):
    names = SerializedFile(ed.original).names()
    d = ed.original
    _, renderer, after = _one((x for x in names.values() if x[0] == _RENDERER), "renderer")
    end = renderer.offset + renderer.size
    links = {struct.unpack_from("<iq", d, o)[1] for o in range(after, end - 11, 4)
             if struct.unpack_from("<i", d, o)[0] == 0}

    def feature(name):
        return _one((names[k][2] for k in links if k in names and names[k][0] == name), name)
    for key, name in _EFFECTS.items():
        ed.swap(feature(name), "<B", 1, v.get(key, 1), key)
    decals = feature("DecalRendererFeature")
    ed.check(decals, "<B", 1, "decals")
    ed.swap(decals + 4, "<i", 0, v.get("decal_technique", 0), "decal_technique")
    ed.swap(decals + 12, "<i", 1, v.get("decal_layers", 1), "decal_layers")
    ed.check(decals + 16, "<i", 0, "decals")
    simple = v.get("simple_pitch", 0)
    for name in ("RenderField", "FieldColourCaptureFeature"):
        ed.swap(feature(name), "<B", 1, 0 if simple else 1, "simple_pitch")

    # opaque layers sit between a stencil/depth pair and "all transparent layers"
    words = [struct.unpack_from("<i", d, o)[0] for o in range(renderer.offset, end - 3, 4)]
    i = _one((i for i in range(4, len(words) - 1)
              if words[i - 2] == 3 and words[i - 1] == -1 and words[i] == _LAYERS and words[i + 1] == -1), "layers")
    ed.swap(renderer.offset + 4 * (i - 1), "<i", -1, -1 if v.get("depth_first_pass", 1) else 0, "depth_first_pass")
    ed.swap(renderer.offset + 4 * i, "<i", _LAYERS, -1 if simple else _LAYERS, "simple_pitch")

    _, _, pipeline = _one((x for x in names.values() if x[0] == _PIPELINE), "pipeline")
    for key, (rank, fmt) in _PIPELINE_FIELDS.items():
        ed.swap(pipeline + 4 * rank, fmt, ORIGINALS[key], v.get(key, ORIGINALS[key]), key)


def _managers(ed, v):
    d, name = ed.original, b"Standalone-Custom"
    first = d.find(name)
    at = d.find(name, first + 1)
    if first < 0 or at < 0:
        raise SmoothError("This game version is not supported (quality levels not found).")
    at = at + len(name) + 3 & ~3
    for key, offset, fmt in (("bones", 48, "<i"), ("anisotropic", 100, "<i"), ("model_detail", 132, "<f")):
        ed.swap(at + offset, fmt, ORIGINALS[key], v.get(key, ORIGINALS[key]), key)
