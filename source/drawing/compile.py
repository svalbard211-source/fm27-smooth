"""Compile our two drawing programs with the compiler of Windows, and write them in shaders.json.

    python drawing/compile.py            write them
    python drawing/compile.py --check    only compare with what shaders.json holds
"""
import base64
import ctypes as c
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent / "fm27smooth" / "shaders.json"
COLOUR = {"GAIN": 1.6, "SHARP": .2, "THRESHOLD": .05, "RELATIVE": .125, "STEPS": 4, "SOFTEN": .4}
LAST = {"GAIN": 1, "SHARP": 1}
# place in the game's list of variants: settings
PROGRAMS = {"last_step": {30: {**LAST, "SRGB": 0}, 32: {**LAST, "SRGB": 0},
                          31: {**LAST, "SRGB": 1}, 33: {**LAST, "SRGB": 1}},
            "colour_step": {41: {**COLOUR, "GLOW": 1}, 18: {**COLOUR, "GLOW": 0}}}


class Macro(c.Structure):
    _fields_ = [("name", c.c_char_p), ("value", c.c_char_p)]


def _bytes(blob):
    methods = c.cast(c.cast(blob, c.POINTER(c.c_void_p))[0], c.POINTER(c.c_void_p))
    start = c.WINFUNCTYPE(c.c_void_p, c.c_void_p)(methods[3])(blob)
    size = c.WINFUNCTYPE(c.c_size_t, c.c_void_p)(methods[4])(blob)
    return c.string_at(start, size)


def compiled(source, values):
    d3d = c.WinDLL("d3dcompiler_47")
    macros = (Macro * (len(values) + 1))(*[Macro(k.encode(), str(v).encode()) for k, v in values.items()])
    code, errors, stripped = c.c_void_p(), c.c_void_p(), c.c_void_p()
    if d3d.D3DCompile(source, c.c_size_t(len(source)), b"FM27 Smooth", macros, None, b"main", b"ps_5_0",
                      1 << 15, 0, c.byref(code), c.byref(errors)):
        raise SystemExit(_bytes(errors).decode())
    code = _bytes(code)
    if d3d.D3DStripShader(code, c.c_size_t(len(code)), 7, c.byref(stripped)):
        raise SystemExit("The program could not be stripped.")
    return _bytes(stripped)


def main(check):
    recipes, same = json.loads(TARGET.read_text("utf8")), True
    for step, variants in PROGRAMS.items():
        source = (HERE / (step + ".hlsl")).read_bytes().replace(b"\r\n", b"\n")
        for place, values in variants.items():
            code = base64.b64encode(compiled(source, values)).decode()
            equal = recipes[step]["replace"][str(place)] == code
            print(step, place, len(code), "same" if equal else "different")
            same &= equal
            recipes[step]["replace"][str(place)] = code
    if check:
        raise SystemExit(0 if same else 1)
    TARGET.write_text(json.dumps(recipes, separators=(",", ":")), "utf8")


if __name__ == "__main__":
    main("--check" in sys.argv)
