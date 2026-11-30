#!/usr/bin/env python3
"""Asset pipeline entry point.

Runs every generator, validates the outputs, and FAILS LOUDLY if anything is
inconsistent. The engine consumes the emitted include files; nothing is ever
patched in place.

Outputs:
  gen/hd.bin            HD char-sprite frames, raw binary (BYTEFILE)
  gen/hd_pmg.bin        hero PMG color planes for gameplay (BYTEFILE)
  gen/charset.bin       ANTIC 4 playfield charset (1024 bytes, BYTEFILE)
  gen/music.bin         music patterns (128 bytes each, BYTEFILE)
  gen/song_ord.bin      song pattern order table (BYTEFILE)
  gen/title.bin         title screen cells (960 bytes, BYTEFILE)
  gen/title_glyphs.bin  title charset page (1024 bytes, BYTEFILE)
  gen/title_dli.bin     title DLI/VBI blob (180 bytes, BYTEFILE)
  gen/title_pmg.bin     title figure player overlay (512 bytes, BYTEFILE)
  gen/sprites_data.bas  PMG-layer sprite frames (M1 use)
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
    ("title", os.path.join(HERE, "title.py")),
]

# Josh's FujiConvert cartridge is consumed by build_cart.py (theme audio
# banks embedded in the game cart; title streaming wires them up later).
THEME_CAR = os.path.join(
    ROOT, "Centurions_theme pdm16_14_0 mono 31200Hz thecart pal.car")


def expected_outputs():
    return [
        os.path.join(ROOT, "gen", "hd.bin"),
        os.path.join(ROOT, "gen", "hd_pmg.bin"),
        os.path.join(ROOT, "gen", "charset.bin"),
        os.path.join(ROOT, "gen", "music.bin"),
        os.path.join(ROOT, "gen", "sprites_data.bas"),
        os.path.join(ROOT, "gen", "song_ord.bin"),
        os.path.join(ROOT, "gen", "title.bin"),
        os.path.join(ROOT, "gen", "title_glyphs.bin"),
        os.path.join(ROOT, "gen", "title_dli.bin"),
        os.path.join(ROOT, "gen", "title_pmg.bin"),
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
