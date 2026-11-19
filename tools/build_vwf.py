"""Build the complete English translation with selective in-ROM VWF dialogue rendering.

The default path rebuilds the translated ROM from the hash-pinned Japanese dump, generates the
font from the current script, then writes a separate 4 MiB VWF build. It does not replace the
ordinary 2 MiB build.

    python -X utf8 tools/build_vwf.py
    python -X utf8 tools/build_vwf.py --base build/topnd_en.gbc
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
sys.path.insert(0, str(ROOT / "tools"))

import vwf_rom_harness as harness  # noqa: E402


def run(script: str) -> None:
    result = subprocess.run([PY, "-X", "utf8", str(ROOT / "tools" / script)],
                            cwd=ROOT, check=False)
    if result.returncode:
        raise SystemExit(f"{script} failed (exit {result.returncode})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path,
                        help="use an existing 2 MiB English build instead of rebuilding from the Japanese ROM")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "topnd_en_vwf.gbc")
    args = parser.parse_args()

    run("make_font_vwf.py")
    if args.base is None:
        run("build.py")
        base = ROOT / "build" / "topnd_en.gbc"
    else:
        base = args.base if args.base.is_absolute() else ROOT / args.base
    output = args.out if args.out.is_absolute() else ROOT / args.out
    report = harness.build_full_translated(base, output)
    print(f"== VWF build {output.relative_to(ROOT)} ({report['output_size']} bytes)")
    print(f"== {report['text_processing']}")
    print(f"== SHA-1 {report['vwf_output_sha1']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
