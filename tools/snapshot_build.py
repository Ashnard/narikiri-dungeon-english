#!/usr/bin/env python3
"""snapshot_build.py: keep a separate immutable ROM for each Beta or release candidate.

Every numbered release keeps its own build next to the working ROMs:

    build/topnd_en_vwf.gbc         # main 4 MiB VWF build (build.py writes this)
    build/topnd_en.gbc             # 2 MiB classic base (build_classic.py; intermediate/classic snapshot source)
    build/topnd_en_rcNN.gbc        # snapshot for release candidate NN
    build/topnd_en_betaNN.gbc      # snapshot for historical Beta NN (--label beta)
    dist/Narikiri Dungeon GBC English RCNN.bps / .ips
    dist/Narikiri Dungeon GBC English BetaNN.bps / .ips

Historical RC1-RC42 were renamed Beta1-Beta42; RC43 was renamed RC1. The tool defaults to
the release-candidate prefix (rc) so new snapshots use the current scheme.

Usage:
    python -X utf8 tools/snapshot_build.py 1
    python -X utf8 tools/snapshot_build.py 1 --source build/topnd_en_vwf.gbc
    python -X utf8 tools/snapshot_build.py 42 --label beta
    python -X utf8 tools/snapshot_build.py 1 --force   # replace an existing snapshot

The source defaults to the main VWF build build/topnd_en_vwf.gbc for release candidates (rc)
and to the 2 MiB classic base build/topnd_en.gbc for historical Betas (beta). Pass --source to
override either default.

The tool refuses to overwrite a snapshot with a different SHA-1 unless --force is given, so a
release number cannot silently change after it has been sent out for testing.
"""
import argparse
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_MAIN = ROOT / "build" / "topnd_en_vwf.gbc"
BUILD_CLASSIC = ROOT / "build" / "topnd_en.gbc"


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser(
        description="copy a working ROM to build/topnd_en_rcNN.gbc or build/topnd_en_betaNN.gbc")
    ap.add_argument("number", type=int, help="release number, e.g. 1 for RC1 or 42 for Beta42")
    ap.add_argument("--label", choices=("rc", "beta"), default="rc",
                    help="snapshot family (default rc; use beta for historical Betas)")
    ap.add_argument("--source", type=Path, default=None,
                    help="ROM to snapshot (default: build/topnd_en_vwf.gbc for rc, build/topnd_en.gbc for beta)")
    ap.add_argument("--force", action="store_true", help="replace an existing snapshot")
    args = ap.parse_args()

    default = BUILD_MAIN if args.label == "rc" else BUILD_CLASSIC
    source = default if args.source is None else (args.source if args.source.is_absolute()
                                                  else ROOT / args.source)
    if not source.is_file():
        try:
            label = source.relative_to(ROOT)
        except ValueError:
            label = source
        raise SystemExit(f"{label} does not exist - run the matching build script first")

    tag = f"{'RC' if args.label == 'rc' else 'Beta'}{args.number}"
    target = ROOT / "build" / f"topnd_en_{args.label}{args.number}.gbc"
    digest = sha1(source)
    if target.exists():
        old = sha1(target)
        if old == digest:
            print(f"== {tag} snapshot already matches: {target.relative_to(ROOT)} ({digest})")
            return
        if not args.force:
            raise SystemExit(
                f"{target.relative_to(ROOT)} already exists with SHA-1 {old}, "
                f"the working ROM is {digest}. Use --force only if {tag} was never released."
            )
    shutil.copyfile(source, target)
    print(f"== wrote {target.relative_to(ROOT)} ({digest}, {source.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
