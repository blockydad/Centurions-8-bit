#!/usr/bin/env python3
"""Asset pipeline entry point.

Runs every generator, validates the outputs, and FAILS LOUDLY if anything is
inconsistent. The engine consumes the emitted include files; nothing is ever
patched in place.

Outputs:
  gen/hd.bin            HD char-sprite frames, raw binary (BYTEFILE)
  gen/charset.bin       ANTIC 4 playfield charset (1024 bytes, BYTEFILE)
  gen/music.bin         music patterns (128 bytes each, BYTEFILE)
  gen/song_ord.bin      song pattern order table (BYTEFILE)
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
]

# The theme transcription needs Josh's FujiConvert cartridge; skip cleanly
# when it is absent so the rest of the pipeline stays runnable.
THEME_CAR = os.path.join(
    ROOT, "Centurions_theme pdm16_14_0 mono 31200Hz thecart pal.car")


def expected_outputs():
    return [
        os.path.join(ROOT, "gen", "hd.bin"),
        os.path.join(ROOT, "gen", "charset.bin"),
        os.path.join(ROOT, "gen", "music.bin"),
        os.path.join(ROOT, "gen", "sprites_data.bas"),
    ]


def main():
    steps = list(STEPS)
    if os.path.isfile(THEME_CAR):
        # The transcribed theme replaces the hand-arranged pass as the source
        # of gen/music.bin / gen/song_ord.bin (one source of truth).
        steps[3] = ("theme_pdm", os.path.join(HERE, "theme_from_pdm.py"))
    else:
        print("[theme_pdm] cartridge not present - using hand-arranged music.py")
    for name, script in steps:
        print(f"[{name}] running {os.path.basename(script)}")
        r = subprocess.run([sys.executable, script], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"FAIL: {name} generator exited {r.returncode}")

    outs = expected_outputs()
    if os.path.isfile(THEME_CAR):
        outs.append(os.path.join(ROOT, "gen", "song_ord.bin"))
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
