#!/usr/bin/env python3
"""Simulation of the M0 HDRender glyph-cache blitter (ground truth check).

Reimplements the engine's HDRender algorithm byte-for-byte against a
reference compositor (sprite pixels over tile background in pixel space),
at unaligned positions and across consecutive draws (restore path), then
renders what ANTIC would show as previews/m0_sim.png.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402
from hd_chars import FRAMES, shifted_rows, CHAR_VAL  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CACHE_BASE = 14


def load_hd_data():
    """Parse gen/hd_data.bas exactly as the engine will read it."""
    arrays = {}
    with open(os.path.join(ROOT, "gen", "hd_data.bas")) as f:
        for line in f:
            if line.startswith("DATA "):
                name, vals = line[5:].split(" BYTE = ")
                arrays[name.strip().rstrip("()")] = [int(v) for v in vals.split(",")]
    assert len(arrays) == 16
    for name, vals in arrays.items():
        assert len(vals) == 160, name
    return arrays


def load_charset():
    data = open(os.path.join(ROOT, "gen", "charset.bin"), "rb").read()
    assert len(data) == 1024
    return bytearray(data)


def build_screen():
    """Same room the engine's InitHardware builds."""
    scr = bytearray(960)
    scr[22 * 40:23 * 40] = b"\x54" * 40      # tile 84 rock floor
    scr[23 * 40:24 * 40] = b"\x54" * 40
    scr[18 * 40 + 12:18 * 40 + 20] = b"\x50" * 8  # tile 80 platform ledge
    scr[10 * 40 + 5] = 10                    # a cell to float through
    scr[6 * 40 + 30] = 92                    # a wall chunk
    return scr


class Engine:
    """The exact HDRender algorithm from engine/centurions.bas."""

    def __init__(self, scr, chset, arrays):
        self.scr = bytearray(scr)
        self.shad = bytearray(scr)
        self.chset = bytearray(chset)
        self.arrays = arrays
        self.old_px = 0
        self.old_py = 0

    def hdrender(self, px, py, anim_f):
        scr, shad, chset = self.scr, self.shad, self.chset

        # restore cells covered last frame
        ocol = self.old_px // 4
        orow = self.old_py // 8
        for rr in range(5):
            for cc in range(5):
                i = (orow + rr) * 40 + ocol + cc
                b = scr[i]
                if b >= 128:
                    scr[i] = shad[i]

        # pick pre-shifted frame base (engine: 16-branch IF tree)
        s = px & 3
        fbase_name = f"ace_f{anim_f}_s{s}"
        fbase = self.arrays[fbase_name]
        fb = 0  # engine uses ADR(); we index the parsed list directly

        # blit
        c = px // 4
        r = py // 8
        v = py & 7
        ci = 0
        for rr in range(5):
            for cc in range(5):
                i = (r + rr) * 40 + c + cc
                code = shad[i]
                empty = 1
                for gr in range(8):
                    sr = rr * 8 + gr - v
                    mrg = chset[code * 8 + gr]
                    if 0 <= sr < 32:
                        sb = fbase[fb + sr * 5 + cc]
                        if sb != 0:
                            empty = 0
                            m = ((sb | sb * 2) & 0xAA) | ((sb | sb // 2) & 0x55)
                            mrg = (mrg & (255 - m)) | sb
                    chset[(CACHE_BASE + ci) * 8 + gr] = mrg
                if empty == 0:
                    scr[i] = 128 + CACHE_BASE + ci
                    ci += 1
        self.old_px = px
        self.old_py = py

    def assert_clean(self, px, py):
        """No borrowed cell may exist outside the current 5x5 window."""
        c, r = px // 4, py // 8
        win = {(r + rr) * 40 + c + cc for rr in range(5) for cc in range(5)}
        stray = [i for i, b in enumerate(self.scr) if b >= 128 and i not in win]
        assert not stray, f"stray cache codes at {stray}"


def reference_pixel(scr, chset, px, py, anim_f, x, y):
    """What a perfect compositor would show: sprite over tile background."""
    BAK, PF0, PF1, PF2, PF3 = range(5)
    if px <= x < px + 16 and py <= y < py + 32:
        v = CHAR_VAL[FRAMES[anim_f][y - py][x - px]]
        if v:
            return [PF0, PF1, PF3][v - 1]
    code = scr[(y // 8) * 40 + x // 4]
    glyph = chset[(code & 127) * 8 + (y % 8)]
    pair = (glyph >> (6 - 2 * (x % 4))) & 3
    if pair == 0:
        return BAK
    if code >= 128:
        return [PF0, PF1, PF3][pair - 1]
    return [PF0, PF1, PF2][pair - 1]


def hw_render(scr, chset, px, py, anim_f, w=160, h=192):
    """Render the simulated screen with ANTIC mode-4 hardware semantics."""
    out = []
    for y in range(h):
        row = []
        for x in range(w):
            code = scr[(y // 8) * 40 + x // 4]
            glyph = chset[(code & 127) * 8 + (y % 8)]
            pair = (glyph >> (6 - 2 * (x % 4))) & 3
            if pair == 0:
                row.append(0)  # BAK
            elif code >= 128:
                row.append([1, 2, 4][pair - 1])  # PF0/PF1/PF3
            else:
                row.append([1, 2, 3][pair - 1])  # PF0/PF1/PF2
        out.append(row)
    return out


def main():
    arrays = load_hd_data()
    chset0 = load_charset()
    scr0 = build_screen()

    # Sanity: tile codes used must all be < 128 and outside cache slots.
    for b in scr0:
        assert b < 128 and not (CACHE_BASE <= b < 39), b

    scenarios = [
        ("unaligned px=83 py=101 idle", 83, 101, 0),
        ("landed on floor px=88 py=144 walk", 88, 144, 1),
        ("on platform px=83 py=112 jump", 83, 112, 3),
    ]

    pal = [(16, 18, 28), (72, 128, 240), (200, 204, 216),
           (110, 84, 60), (228, 172, 132)]
    scale = 4
    shots = []
    eng = Engine(scr0, chset0, arrays)
    for label, px, py, f in scenarios:
        eng.hdrender(px, py, f)
        eng.assert_clean(px, py)
        hw = hw_render(eng.scr, eng.chset, px, py, f)
        ref = [[reference_pixel(scr0, chset0, px, py, f, x, y)
                for x in range(160)] for y in range(192)]
        # Reference uses 0..4 indices; hardware render 0..4 too
        # (PF2=3 terrain, PF3=4 skin). Identical meaning per pixel.
        diff = [(x, y) for y in range(192) for x in range(160)
                if hw[y][x] != ref[y][x]]
        assert not diff, f"{label}: {len(diff)} px differ, first {diff[:5]}"
        print(f"[PASS] {label}: pixel-exact vs reference compositor")
        shots.append((label, hw))

    # Consecutive-move test: restore path across three draws.
    moves = [(83, 101, 0), (84, 101, 0), (100, 101, 0), (100, 102, 1)]
    for px, py, f in moves:
        eng.hdrender(px, py, f)
        eng.assert_clean(px, py)
        hw = hw_render(eng.scr, eng.chset, px, py, f)
        ref = [[reference_pixel(scr0, chset0, px, py, f, x, y)
                for x in range(160)] for y in range(192)]
        diff = [(x, y) for y in range(192) for x in range(160)
                if hw[y][x] != ref[y][x]]
        assert not diff, f"move {px},{py},f{f}: {len(diff)} px differ"
    print("[PASS] consecutive moves: restore path pixel-exact, no strays")
    shots.append((f"after moves -> {moves[-1]}", hw_render(
        eng.scr, eng.chset, *moves[-1])))

    # Emit preview: scenarios stacked with a 16px gap.
    gap = 16
    W, H = 160, 192
    width = W + 2 * gap
    height = len(shots) * (H + gap) + gap
    px_img = [[0] * width for _ in range(height)]
    for si, (label, img) in enumerate(shots):
        yoff = gap + si * (H + gap)
        for y in range(H):
            for x in range(W):
                px_img[yoff + y][gap + x] = img[y][x]
    write_png(os.path.join(ROOT, "previews", "m0_sim.png"),
              width, height, pal, px_img)
    print("[OK] previews/m0_sim.png "
          f"({len(shots)} engine-exact scenario renders)")


if __name__ == "__main__":
    main()
