"""build_vwf.py: compatibility alias for tools/build.py, the main VWF build.

The main build entrypoint is `tools/build.py` (output `build/topnd_en_vwf.gbc`). This script is kept so
older notes and commands that invoke `tools/build_vwf.py` keep working.

    python -X utf8 tools/build_vwf.py
"""
from build import main

if __name__ == "__main__":
    raise SystemExit(main())
