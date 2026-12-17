"""Rebuild many_earths.zip (the engine the page loads) from the package. Run: python docs/play/build.py"""
import os
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def files():
    out = []
    for dp, dn, fn in os.walk(os.path.join(ROOT, "many_earths")):
        dn[:] = sorted(d for d in dn if d != "__pycache__")
        for f in sorted(fn):
            if not f.endswith(".pyc"):
                p = os.path.join(dp, f)
                out.append((os.path.relpath(p, ROOT).replace(os.sep, "/"), p))
    return out


def build():
    target = os.path.join(os.path.dirname(__file__), "many_earths.zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name, p in files():
            info = zipfile.ZipInfo(name, (2026, 12, 17, 0, 0, 0))   # fixed date: the same bytes every build
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(p, "rb") as f:
                z.writestr(info, f.read())
    return target


if __name__ == "__main__":
    print(build())
