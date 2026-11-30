#!/usr/bin/env bash
# Builds the toolchain into tools/bin (Linux): ca65/ld65 assembler+linker and a
# headless atari800 emulator (built-in AltirraOS, no ROM files needed).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; SRC="$ROOT/.toolsrc"; mkdir -p "$SRC" "$ROOT/tools/bin"
[ -d "$SRC/cc65" ] || git clone -q --depth 1 https://github.com/cc65/cc65 "$SRC/cc65"
make -C "$SRC/cc65" -j"$(nproc)" bin >/dev/null
cp "$SRC/cc65/bin/ca65" "$SRC/cc65/bin/ld65" "$SRC/cc65/bin/da65" "$ROOT/tools/bin/"
if [ ! -x "$ROOT/tools/bin/atari800" ]; then
  [ -d "$SRC/atari800" ] || git clone -q --depth 1 https://github.com/atari800/atari800 "$SRC/atari800"
  (cd "$SRC/atari800" && ./autogen.sh >/dev/null && ./configure --target=default --with-video=no --with-sound=no >/dev/null && make -j"$(nproc)" >/dev/null)
  cp "$SRC/atari800/src/atari800" "$ROOT/tools/bin/"
fi
if [ ! -x "$ROOT/tools/bin/a8run" ]; then
  # atari800 as a library, for the frame-by-frame test driver
  [ -d "$SRC/lib800" ] || cp -r "$SRC/atari800" "$SRC/lib800"
  (cd "$SRC/lib800" && make distclean >/dev/null 2>&1 || true
   ./configure --target=libatari800 --disable-netsio >/dev/null
   sed -i 's/-Werror//g' src/Makefile && make -j"$(nproc)" >/dev/null)
  gcc -O2 -o "$ROOT/tools/bin/a8run" "$ROOT/tools/harness/a8run.c" \
      -I"$SRC/lib800/src/libatari800" "$SRC/lib800/src/libatari800.a" -lm
fi
echo "toolchain ready in tools/bin"
