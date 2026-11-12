#!/usr/bin/env python3
"""snapshot_build.py: keep a separate ROM for each release candidate.

From RC30 on, every release keeps its own build next to the working ROM:

    build/topnd_en.gbc          # latest build (build.py writes this)
    build/topnd_en_rcNN.gbc     # immutable snapshot for release NN
    dist/Narikiri Dungeon GBC English RCNN.bps / .ips

Usage:
    python -X utf8 tools/snapshot_build.py 31
    python -X utf8 tools/snapshot_build.py 31 --force   # replace an existing snapshot

The tool refuses to overwrite a snapshot with a different SHA-1 unless --force is given, so an
RC number cannot silently change after it has been sent out for testing.
"""
import argparse
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build" / "topnd_en.gbc"


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser(description="copy the working ROM to build/topnd_en_rcNN.gbc")
    ap.add_argument("rc", type=int, help="release candidate number, e.g. 31")
    ap.add_argument("--force", action="store_true", help="replace an existing snapshot")
    args = ap.parse_args()

    if not BUILD.is_file():
        raise SystemExit(f"{BUILD.relative_to(ROOT)} does not exist - run tools/build.py first")

    target = ROOT / "build" / f"topnd_en_rc{args.rc}.gbc"
    digest = sha1(BUILD)
    if target.exists():
        old = sha1(target)
        if old == digest:
            print(f"== RC{args.rc} snapshot already matches: {target.relative_to(ROOT)} ({digest})")
            return
        if not args.force:
            raise SystemExit(
                f"{target.relative_to(ROOT)} already exists with SHA-1 {old}, "
                f"the working ROM is {digest}. Use --force only if RC{args.rc} was never released."
            )
    shutil.copyfile(BUILD, target)
    print(f"== wrote {target.relative_to(ROOT)} ({digest})")


if __name__ == "__main__":
    main()
