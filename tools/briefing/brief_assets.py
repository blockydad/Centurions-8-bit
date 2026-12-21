"""Dominion Descent's briefing: the cartridge's data (v71). Called by
tools/build.sh; writes build/gen/brief_assets.inc.

The portrait is traced as in the approved mock-up (briefing_mockup.py:
roles, clean-up, Josh's fixes), then turned into what the hardware shows:
- ANTIC mode 4, 16 character rows (128 lines): row 0 the comm screen's top
  bar, rows 1-14 the portrait (72 x 112 px), row 15 its bottom bar; its 20
  middle columns (x 40-119; the rest black);
- per character row ("band"): PF0-PF3 and the character set (CHBASE),
  set by a display-list interrupt; BAK black all through (outlines, the
  wall). In the portrait bands PF0 = the screen's navy, PF1 the band's
  commonest other colour, PF2 the next, PF3 the third - a cell shows PF3
  in place of PF2 when its character is inverse (bit 7): so a cell holds
  BAK, PF0, PF1 and one of PF2 / PF3;
- the comm screen's side bars: missiles 2 and 3 (double width, 4 px), in
  the frame's light blue (players 2 and 3's colour);
- her lips: player 1 (its own colour) - three mouth frames (open, half,
  closed) swapped while she talks;
- the text: ANTIC mode 2, 8 lines under the portrait (128-191): the
  heading, then the page's up to 7 lines (40 columns).
Bank 7 holds the character sets, the portrait screen and the pages; the
briefing copies them to RAM ($6900-$7FFF) and runs with bank 0 in.
"""
import os, sys, textwrap
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "citadel"))
import numpy as np
import briefing_mockup as BM

PW, PH = BM.PW, BM.PH                  # 72 x 112
FX0 = 44                               # the portrait's left pixel (frame 40-119)
FY0 = 8                                # its top row (band 1)
BAK, NAVY, FRAME = 0x00, 0x80, BM.FRAME
LIPS_COL = 0x36
MOUTH = (21, 60, 8, 7)                 # the mouth: x, y (portrait), width, rows
EYES = (36, 47, 15, 36)                # her eyes and brows: rows, columns (v74)
SHIFT = 2                              # (v74, Josh) the portrait 2 rows down in its
                                       #  bands, as in the mock-up he approved (its
                                       #  character rows fell there): which colours
                                       #  share a cell, so how her suit looks, goes by
                                       #  it. Her last 2 rows fall under the frame.

# the script (design.md: Josh, 2026-12-18/19, Claude's fixes approved),
# in pages that break between sentences; each page wrapped at 40 columns,
# at most 7 lines ("" = a blank line)
PAGES = [
    ["Alright boys, Crystal here. You've neutralized every attack Doc Terror has "
     "launched so far. But we can't settle for neutralization."],
    ["It turns out a doom drone that was damaged by Ace led our satellites straight to "
     "Doc Terror's Arctic fortress, Dominion. You have an opportunity now to eliminate "
     "the Doc Terror threat once and for all."],
    ["Sky Vault has already beamed an EMP to the ground outside the entrance, taking out "
     "the entirety of Terror's perimeter defenses. The three of you will follow together "
     "shortly."],
    ["Your mission will be to breach the outer hub and then find your way to Dominion's "
     "central bunker, where Doc Terror and his dimwitted sidekick Hacker will likely be "
     "waiting."],
    ["I'd recommend taking branching paths once you're inside to keep all three of you "
     "from hitting a dead end. But be careful. We don't know if our EMP had an effect "
     "beyond Dominion's outer walls, so there's no telling what you'll find inside."],
    ["Each of your exo-frames has been equipped with a limited number of energy shields. "
     "They don't last long, so use them wisely; replenish them if you can.", "", "Good luck..."],
]
HEADING = "SKY VAULT: MISSION BRIEFING"
LINES_PER_PAGE = 7                     # (text rows 1-7; row 0 the heading)


def pages():
    out = []
    for parts in PAGES:
        lines = []
        for t in parts:
            lines += textwrap.wrap(t, 40) if t else [""]
        assert len(lines) <= LINES_PER_PAGE, (len(lines), lines)
        out.append(lines)
    return out


def internal(ch):
    o = ord(ch)
    if 32 <= o < 96:
        return o - 32
    if 96 <= o < 128:
        return o
    raise ValueError(ch)


LOCKED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crystal_locked.txt")
LETTERS = {"H": "hair", "h": "hairdk", ".": "bg", "s": "skin", "A": "armour", "a": "armsh",
           "u": "uniform", "o": "outline", "p": "panel", "q": "panel2", "e": "eye",
           "l": "lips", "c": "consolp", "k": "consolo"}


def locked_portrait():
    """(v74, Josh: "lock her in") her approved roles, from crystal_locked.txt
    - the trace's clean-up broke ties by Python's per-run hash order, so
    rebuilding could move a few pixels; the file can't."""
    rows = [ln.rstrip("\n") for ln in open(LOCKED) if not ln.startswith("#")]
    assert len(rows) == PH and all(len(r) == PW for r in rows)
    return np.array([[LETTERS[c] for c in r] for r in rows])


def portrait_pixels():
    """The portrait as Atari colours (72 x 112), the mouth's lips taken out
    (a sprite), other pink line work folded to the hair's dark brown."""
    role = locked_portrait()
    mx, my, mw, mh = MOUTH
    lips = np.zeros((PH, PW), bool)
    pix = np.zeros((PH, PW), int)
    for y in range(PH):
        for x in range(PW):
            r = role[y, x]
            if r == "lips":
                if mx <= x < mx + mw and my <= y < my + mh:
                    lips[y, x] = True
                    pix[y, x] = BM.ROLES["skin"][1]
                else:
                    pix[y, x] = BM.ROLES["hairdk"][1]
            elif r == "eye":
                pix[y, x] = NAVY
            else:
                c = BM.ROLES[r][1]
                pix[y, x] = BAK if c is None else c
    pix = clean_specks(pix, role, lips)
    pix = np.vstack([np.full((SHIFT, PW), NAVY), pix[:PH - SHIFT]])
    lips = np.vstack([np.zeros((SHIFT, PW), bool), lips[:PH - SHIFT]])
    return pix, lips


def clean_specks(pix, role, lips):
    """(v74, Josh) stray black and navy pixels inside her - small patches
    of BAK or NAVY (not her eyes, not the background round her) - take the
    commonest colour around them. Torso line work too: black dashes there
    read as specks."""
    from scipy import ndimage
    out = pix.copy()
    # (v74, Josh) no blue touching her hair beside her eyes
    hair = np.isin(role, ["hair", "hairdk"])
    near_hair = np.zeros_like(hair)
    near_hair[:, 1:] |= hair[:, :-1]
    near_hair[:, :-1] |= hair[:, 1:]
    near_hair[1:] |= hair[:-1]
    near_hair[:-1] |= hair[1:]
    y0, y1, x0, x1 = EYES
    box = np.zeros_like(hair)
    box[y0:y1 + 1, x0:x1 + 3] = True                   # (v76: from her face's edge - from
                                                      #  2 px left of it, it turned the
                                                      #  screen's navy by her hair to skin)
    out[box & near_hair & np.isin(pix, [BAK, NAVY]) & ~hair] = BM.ROLES["skin"][1]
    for col in (BAK, NAVY):
        lab, n = ndimage.label(pix == col)
        for i in range(1, n + 1):
            m = lab == i
            ys, xs = np.nonzero(m)
            if m.sum() > (16 if ys.min() >= 74 else 6):
                continue                                  # (real shapes)
            if np.isin(role[m], ["eye"]).any() or lips[m].any():
                continue                                  # her eyes, her mouth
            if (EYES[0] <= ys).all() and (ys <= EYES[1]).all() and \
               (EYES[2] <= xs).all() and (xs <= EYES[3]).all():
                continue                                  # (v74, Josh: her eyes and
                                                          #  brows as they were)
            if ys.min() == 0 or xs.min() == 0 or xs.max() == PW - 1:
                continue                                  # (the background)
            ring = ndimage.binary_dilation(m, np.ones((3, 3), bool)) & ~m
            vals = [v for v in pix[ring] if v not in (BAK, NAVY)]
            if not vals:
                continue                                  # (inside the background)
            out[m] = max(set(vals), key=vals.count)
    return out


def bands():
    """Per band: (pf0, pf1, pf2, pf3) and its 20 cells as (glyph bytes,
    inverse)."""
    pix, lips = portrait_pixels()
    rgb = BM.rgb
    near = lambda v, opts: min(opts, key=lambda a: ((np.array(rgb(a)) - rgb(v)) ** 2).sum())
    out = []
    prev = (0, 0, 0)
    for b in range(16):
        cells = []
        if b in (0, 15):                               # the frame's bars
            regs = (FRAME, 0, 0, 0)
            rows = range(2, 8) if b == 0 else range(0, 6)
            for c in range(20):
                g = [0x55 if r in rows else 0 for r in range(8)]
                cells.append((g, False))
            out.append((regs, cells))
            continue
        blk = pix[(b - 1) * 8:b * 8]                   # 8 x 72
        full = np.zeros((8, 80), int)                  # x 40-119: 2 px black (missile under) + portrait
        full[:, 4:76] = blk
        vals, cnt = np.unique(blk, return_counts=True)
        extra = [v for v, n in sorted(zip(vals, cnt), key=lambda t: -t[1]) if v not in (BAK, NAVY)]
        HAIR = BM.ROLES["hair"][1]                     # (v72: her hair's swept end
        if HAIR in extra[3:] and (blk == HAIR).sum() >= 6:   # reaches into a suit
            extra.remove(HAIR)                         #  band: it keeps its brown)
            extra.insert(2, HAIR)
        top = (extra + [0, 0, 0])[:3]
        # (the hardware: a band's colours are set by its DLI, which can only
        # land after its first line has begun - so keep each colour in the
        # register it had in the band above where possible: then that first
        # line shows right)
        slots = [p if p and p in top else None for p in prev]
        rest = [v for v in top if v not in slots]
        for i in range(3):
            if slots[i] is None:
                slots[i] = rest.pop(0) if rest else 0
        A, B, C = slots
        prev = (A, B, C)
        regs = (NAVY, A, B, C)
        for c in range(20):
            cell = full[:, c * 4:c * 4 + 4].copy()
            have = set(np.unique(cell))
            two = [v for v in (B, C) if v and v in have]
            best = max(two, key=lambda v: (cell == v).sum()) if two else (B or C or A)
            inv = bool(C) and best == C and best != B
            ok = [BAK, NAVY, A, best]
            for v in have:
                if v not in ok:
                    cell[cell == v] = near(v, [o for o in ok if o])
            code = {BAK: 0, NAVY: 1, A: 2, best: 3}
            g = [sum(code[cell[r, k]] << (6 - 2 * k) for k in range(4)) for r in range(8)]
            cells.append((g, inv))
        out.append((regs, cells))
    return out, lips


def build():
    bl, lips = bands()
    # character sets: each band's glyphs into the current set (code 0 =
    # blank, shared); a new set when one is full
    sets, cur, band_set, screen = [], {(0,) * 8: 0}, [], []
    for regs, cells in bl:
        new = {tuple(g) for g, _ in cells} - set(cur)
        if len(cur) + len(new) > 128:
            sets.append(cur)
            cur = {(0,) * 8: 0}
            new = {tuple(g) for g, _ in cells} - set(cur)
        for g in sorted(new):
            cur[g] = len(cur)
        band_set.append(len(sets))
        screen.append([cur[tuple(g)] | (0x80 if inv else 0) for g, inv in cells])
    sets.append(cur)
    assert len(sets) <= 3, len(sets)
    # mouth frames (player 1, 8 px): open = the trace; half; closed
    mx, my, mw, mh = MOUTH
    openf = [sum((0x80 >> k) for k in range(8) if lips[my + SHIFT + r, mx + k]) for r in range(mh)]
    half = [0x3C, 0x7E, 0x81, 0x7E, 0x3C, 0x00, 0x00]
    shut = [0x3E, 0x7F, 0xFF, 0x00, 0xFF, 0x7E, 0x3C]
    pg = pages()
    return sets, band_set, screen, bl, (openf, half, shut), pg


CS_RAM = 0x6C00                        # character sets (1 KB each, aligned)
SCR_RAM = 0x6900                       # the portrait screen: 16 rows x 40
DL_RAM = 0x6B80                        # the display list
TXT_RAM = 0x7800                       # the text window: 8 lines x 40


def main(out_path):
    sets, band_set, screen, bl, mouth, pg = build()
    assert all(len(p) <= LINES_PER_PAGE for p in pg)
    txt_pages = []
    for p in pg:
        b = []
        for ln, line in enumerate(p):
            b += [internal(c) for c in line]
            b.append(0xFE)                             # next line
        b[-1] = 0xFF                                   # end of the page
        txt_pages.append(b)
    PAGES_RAM = TXT_RAM + 320
    page_bytes = sum(len(b) for b in txt_pages)
    assert PAGES_RAM + page_bytes <= 0x8000, hex(PAGES_RAM + page_bytes)
    assert CS_RAM + len(sets) * 1024 <= TXT_RAM
    L = ["; generated by tools/briefing/brief_assets.py - do not edit",
         f"BR_NCS = {len(sets)}", f"BR_CS_RAM = ${CS_RAM:04X}", f"BR_SCR_RAM = ${SCR_RAM:04X}",
         f"BR_DL_RAM = ${DL_RAM:04X}", f"BR_TXT_RAM = ${TXT_RAM:04X}", f"BR_PAGES_RAM = ${PAGES_RAM:04X}",
         f"BR_PAGE_BYTES = {page_bytes}", f"BR_NPAGES = {len(txt_pages)}",
         f"BR_MOUTH_X = {48 + FX0 + MOUTH[0]}", f"BR_MOUTH_ROW = {FY0 + SHIFT + MOUTH[1]}",
         f"BR_MOUTH_H = {MOUTH[3]}", f"BR_FRAME = ${FRAME:02X}", f"BR_LIPS = ${LIPS_COL:02X}",
         f"BR_FRAME_X0 = {48 + FX0 - 4}", f"BR_FRAME_X1 = {48 + FX0 + PW}",
         f"BR_SIDE_ROW0 = {FY0}", f"BR_SIDE_ROWS = {PH}",
         '.segment "BANK7"', "br_cs:"]
    for st in sets:
        inv = {v: k for k, v in st.items()}
        data = []
        for code in range(128):
            data += list(inv.get(code, (0,) * 8))
        for i in range(0, 1024, 32):
            L.append("        .byte " + ",".join(f"${b:02X}" for b in data[i:i + 32]))
    L.append("br_scr:                ; 16 rows x 40 (the portrait in columns 10-29)")
    for row in screen:
        full = [0] * 10 + row + [0] * 10
        L.append("        .byte " + ",".join(f"${b:02X}" for b in full))
    L.append("br_pages:              ; each page: internal codes, $FE = next line, $FF = end")
    for b in txt_pages:
        for i in range(0, len(b), 32):
            L.append("        .byte " + ",".join(f"${v:02X}" for v in b[i:i + 32]))
    L.append("br_end:")
    L.append('.segment "BANK0"')
    # per band, read by the DLI for the NEXT band: index 0 = band 0 (set in the VBI
    # through the shadows), 1-15 the bands, 16 = the text window
    cols = list(zip(*[regs for regs, _ in bl]))
    names = ("br_pf0", "br_pf1", "br_pf2", "br_pf3")
    for n, col in zip(names, cols):
        L.append(f"{n}: .byte " + ",".join(f"${v:02X}" for v in col) + (",$00" if n != "br_pf1" else ",$0C"))
    L.append("br_ch: .byte " + ",".join(f"${(CS_RAM >> 8) + 4 * s:02X}" for s in band_set) + ",>FONTRAM")
    L.append("br_head: .byte " + ",".join(f"${internal(c):02X}" for c in HEADING))
    L.append(f"BR_HEAD_LEN = {len(HEADING)}")
    for n, f in zip(("br_m_open", "br_m_half", "br_m_shut"), mouth):
        L.append(f"{n}: .byte " + ",".join(f"${v:02X}" for v in f))
    L.append("br_pg_lo: .byte " + ",".join(f"<(BR_PAGES_RAM + {sum(len(b) for b in txt_pages[:i])})" for i in range(len(txt_pages))))
    L.append("br_pg_hi: .byte " + ",".join(f">(BR_PAGES_RAM + {sum(len(b) for b in txt_pages[:i])})" for i in range(len(txt_pages))))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    open(out_path, "w").write("\n".join(L) + "\n")
    print(f"briefing: {len(sets)} character sets, {len(txt_pages)} pages, {page_bytes} text bytes")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "gen", "brief_assets.inc"))
