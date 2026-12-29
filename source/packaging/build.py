"""Build the download from the source folder. The same sources always give the same file.

    python packaging/build.py python-3.14.x-embed-amd64.zip BepInEx-Unity.IL2CPP-win-x64-6.0.0-be.793.zip

The first file is the "Windows embeddable package" published on python.org, the second one the loader for
Unity mods published on builds.bepinex.dev. Both are copied untouched. The only program of this project is
FM27Smooth.dll, built from the `button` folder.
"""
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "packaging"
sys.path.insert(0, str(ROOT))

from fm27smooth.setup import LOADER_SHA256  # noqa: E402


def app_files():
    yield "app/run.py", (HERE / "run.py").read_bytes()
    yield "app/files/FM27Smooth.dll", (HERE / "FM27Smooth.dll").read_bytes()
    for p in sorted((HERE / "licenses").glob("*.txt")):
        yield "app/licenses/" + p.name, p.read_bytes()
    for p in sorted((ROOT / "fm27smooth").rglob("*")):
        if p.suffix in (".py", ".json"):
            yield "app/" + p.relative_to(ROOT).as_posix(), p.read_bytes()
    yield "LICENSE.txt", (ROOT.parent / "LICENSE").read_bytes()


def python_files(embedded):
    with zipfile.ZipFile(embedded) as z:
        for name in sorted(z.namelist()):
            yield "python/" + name, z.read(name)


def write(target, folder, files):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            info = zipfile.ZipInfo("%s/%s" % (folder, name), (2026, 1, 1, 0, 0, 0))  # no build date inside
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            z.writestr(info, data)


def loader_file(archive):
    data = Path(archive).read_bytes()
    if hashlib.sha256(data).hexdigest() != LOADER_SHA256:
        raise SystemExit("This is not the expected BepInEx file.")
    yield "app/files/BepInEx.zip", data


def scripts():
    """The two files to double-click. They only differ by the command they give."""
    lines = (HERE / "start.bat").read_text("utf8").splitlines()
    for name in ("Install", "Uninstall"):
        yield name + ".bat", "\r\n".join([*lines, ""]).replace("COMMAND", name.lower()).encode()


def main(embedded, loader):
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    name = "FM27-Smooth.zip"
    write(dist / name, "FM27 Smooth", [*scripts(), *app_files(), *loader_file(loader), *python_files(embedded)])
    line = "%s  %s\n" % (hashlib.sha256((dist / name).read_bytes()).hexdigest(), name)
    (dist / "SHA256SUMS.txt").write_bytes(line.encode())
    print(line, end="")


if __name__ == "__main__":
    main(*sys.argv[1:])
