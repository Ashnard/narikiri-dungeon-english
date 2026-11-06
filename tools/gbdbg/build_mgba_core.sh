#!/bin/bash
# build_mgba_core.sh: build a minimal, dependency-light libmgba.
#
# The prebuilt 0.10.5 package links libavcodec.so.61 and lua5.4 (Ubuntu oracular sonames) which this release does not
# provide, so it cannot even be dlopen'd here. Building the core from source with the optional video/lua/elf pieces
# disabled avoids the whole problem and is what a headless harness actually needs.
set -e
MGBA="$HOME/mgba"
SRC="$MGBA/mGBA-src"
BUILD="$MGBA/build"

mkdir -p "$BUILD"
cd "$BUILD"

if [ ! -f CMakeCache.txt ]; then
  # 0.10.5's CMakeLists asks for a minimum policy this CMake has dropped; the flag it prints is the fix.
  cmake "$SRC" \
    -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_QT=OFF \
    -DBUILD_SDL=OFF \
    -DBUILD_GL=OFF \
    -DBUILD_GLES2=OFF \
    -DUSE_FFMPEG=OFF \
    -DUSE_LUA=OFF \
    -DUSE_ELF=OFF \
    -DUSE_ZLIB=ON \
    -DUSE_PNG=ON \
    -DUSE_MINIZIP=OFF \
    -DUSE_SQLITE3=OFF \
    -DUSE_EPOXY=OFF 2>&1 | tail -6
fi

cmake --build . --target mgba -j "$(nproc)" 2>&1 | tail -6
ls -l "$BUILD"/libmgba.so* 2>/dev/null || find "$BUILD" -name 'libmgba.so*' | head
