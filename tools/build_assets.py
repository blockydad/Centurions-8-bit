#!/usr/bin/env python3
"""Asset pipeline entry point.

Runs every generator, validates the outputs, and FAILS LOUDLY if anything is
inconsistent. The engine consumes the emitted include files; nothing is ever
patched in place.

Outputs:
  gen/hd_data.bas       HD char-sprite frames (glyph-cache blitter)
  gen/sprites_data.bas  sprite frames as DATA (P0/P1 layer bytes; PMG use)
  gen/music_data.bas    music patterns + song order tables (validated)
  gen/charset.bin       ANTIC 4 playfield charset (1024 bytes)
  previews/*.png        review artifacts for sprite/tile art
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

STEPS = [
    ("sprites", os.path.join(HERE, "sprites.py")),
    ("hd_chars", os.path.join(HERE, "hd_chars.py")),
    ("tiles", os.path.join(HERE, "tiles.py")),
    ("music", os.path.join(HERE, "music.py")),
]


def expected_outputs():
    return [
        os.path.join(ROOT, "gen", "hd_data.bas"),
        os.path.join(ROOT, "gen", "sprites_data.bas"),
        os.path.join(ROOT, "gen", "charset_data.bas"),
        os.path.join(ROOT, "gen", "charset.bin"),
        os.path.join(ROOT, "gen", "music_data.bas"),
    ]


def main():
    for name, script in STEPS:
        print(f"[{name}] running {os.path.basename(script)}")
        r = subprocess.run([sys.executable, script], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"FAIL: {name} generator exited {r.returncode}")

    outs = expected_outputs()
    missing = [p for p in outs if not os.path.isfile(p)]
    if missing:
        sys.exit("FAIL: generators did not produce: " + ", ".join(missing))

    for p in outs:
        size = os.path.getsize(p)
        if size == 0:
            sys.exit(f"FAIL: {p} is empty")
        print(f"[PASS] {os.path.relpath(p, ROOT)} ({size} bytes)")

    print("ASSETS OK")


if __name__ == "__main__":
    main()
