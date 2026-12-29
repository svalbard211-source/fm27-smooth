"""Build the two downloads from the source folder. The same sources always give the same files.

    python packaging/build.py python-3.14.x-embed-amd64.zip

The argument is the "Windows embeddable package" published on python.org. Its files, signed by the
Python Software Foundation, are copied untouched: this project adds no program of its own, only
readable scripts.
"""
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "packaging"


def app_files():
    yield "app/run.py", (HERE / "run.py").read_bytes()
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
            info.external_attr = (0o755 if name.endswith(".command") else 0o644) << 16
            z.writestr(info, data)


def scripts(extension, newline):
    """The two files to double-click. They only differ by the command they give."""
    lines = (HERE / ("start" + extension)).read_text("utf8").splitlines()
    for name, command in (("Turn on", "on"), ("Turn off", "off")):
        yield name + extension, newline.join([*lines, ""]).replace("COMMAND", command).encode()


def main(embedded):
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    downloads = {
        "FM27-Smooth-Windows.zip": [*scripts(".bat", "\r\n"), *app_files(), *python_files(embedded)],
        "FM27-Smooth-Mac.zip": [*scripts(".command", "\n"), *app_files()],
    }
    sums = []
    for name, files in downloads.items():
        write(dist / name, "FM27 Smooth", files)
        sums.append("%s  %s\n" % (hashlib.sha256((dist / name).read_bytes()).hexdigest(), name))
    (dist / "SHA256SUMS.txt").write_bytes("".join(sums).encode())
    print("".join(sums), end="")


if __name__ == "__main__":
    main(sys.argv[1])
