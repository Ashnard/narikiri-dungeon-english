"""setup_emu.py: fetch the headless emulator library (PyBoy) into work/pylibs.

PyBoy gives scripted input, frames and RAM without a desktop session, which is how every claim in docs/re/ was
produced (docs/re/emulation.md).  It is installed into the gitignored work/ tree rather than site-packages so a
clone can be bootstrapped without touching the system Python.

The wheel must match the interpreter that has numpy.  On this machine that is the harness runtime:
    python   (3.12)
If that is not present, run this script with any interpreter that has numpy and it will fetch the matching wheel
(exact-version wheels only; no source build).

    python -X utf8 tools/setup_emu.py            # install / verify
    python -X utf8 tools/setup_emu.py --check    # report only
"""
import io
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "work" / "pylibs"
PYBOY_VERSION = "2.9.0"
INDEX = f"https://pypi.org/pypi/pyboy/{PYBOY_VERSION}/json"


def platform_tag():
    if sys.platform == "win32":
        return "win_amd64"
    if sys.platform == "darwin":
        return "macosx_11_0_universal2"
    return "manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64"


def find_wheel():
    import json
    with urllib.request.urlopen(INDEX, timeout=60) as f:
        meta = json.load(f)
    py = f"cp{sys.version_info.major}{sys.version_info.minor}"
    plat = platform_tag()
    for item in meta["urls"]:
        name = item["filename"]
        if name.startswith(f"pyboy-{PYBOY_VERSION}-{py}-") and plat in name and name.endswith(".whl"):
            return name, item["url"]
    available = [i["filename"] for i in meta["urls"]]
    raise SystemExit(f"no wheel for {py}-{plat}; available: {available}")


def check():
    if not (LIB / "pyboy").is_dir():
        return False
    try:
        import numpy  # noqa: F401
    except ImportError:
        print("numpy missing - use the runtime interpreter (see AGENTS.md)")
        return False
    sys.path.insert(0, str(LIB))
    try:
        from pyboy import PyBoy  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        print(f"pyboy present but not importable: {exc}")
        return False
    return True


def install():
    name, url = find_wheel()
    print(f"fetching {name}")
    req = urllib.request.Request(url, headers={"User-Agent": "setup-emu/1"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = resp.read()
    if len(data) < 1_000_000:
        raise SystemExit(f"suspiciously small download ({len(data)} bytes)")
    shutil.rmtree(LIB, ignore_errors=True)
    LIB.mkdir(parents=True)
    zipfile.ZipFile(io.BytesIO(data)).extractall(LIB)
    print(f"installed into {LIB.relative_to(ROOT)}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        print("pyboy ready" if check() else "pyboy not ready")
        raise SystemExit(0 if check() else 1)
    if not check():
        install()
    print("pyboy ready"
          if check() else "install finished but import failed - check numpy on this interpreter")
