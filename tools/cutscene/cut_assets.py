#!/usr/bin/env python3
"""The breach-and-hub cut scene's data, from the approved mock-ups
(cutscene_mockups.py scenery, cut_hw.py's hardware rules).

    python3 tools/cutscene/cut_assets.py build/gen

writes
  cut_bank8.inc   BANK8: the outside's and the hub's character sets and
                  screens (ANTIC reads them from the cartridge)
  cut_bank10.inc  BANK10: the broken outside's
  cut_ram.inc     data copied to RAM with the cut scene's code: each
                  scene's colours per character row, the hero frames, the
                  captions, the shots
Every scene must draw with no pixel recoloured, and every shot's sprites
must fit the hardware's rules - the script stops otherwise.
"""
import os
import sys
import itertools

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import cutscene_mockups as C

W, CAP_ROW = C.W, C.CAP_ROW
FRAMES, HC = C.FRAMES, C.HC
FONT_PAGE = 0x24                       # the game's font (FONTRAM $2400)
VOFF = 24                              # player memory row = 24 + y (2 x $70)
HPOS0 = 48                             # HPOS = 48 + x
CAP_LUM = 0x0E


# --- scenery --------------------------------------------------------------

def cell_sets(blk):
    return [set(int(v) for v in np.unique(blk[:, x:x + 4])) for x in range(0, W, 4)]


def options(blk):
    """Every way to give a character row's colours registers with no pixel
    recoloured: (base colours, PF2 colour, PF3 colour)."""
    cols = sorted(set(int(v) for v in np.unique(blk)))
    cells = cell_sets(blk)
    out = []
    for p2, p3 in itertools.permutations(cols + [None, None], 2):
        base = [c for c in cols if c not in (p2, p3)]
        if len(base) > 3 or (p2 is None and p3 is not None and len(cols) < 5 and False):
            continue
        a, b = set(base) | ({p2} - {None}), set(base) | ({p3} - {None})
        if all(s <= a or s <= b for s in cells):
            out.append((base, p2, p3))
    return out


def candidates(blk, want_pf3=None):
    """A row's possible registers: BAK, PF0, PF1, PF2, PF3 (None: free)."""
    edge = [int(v) for v in list(blk[:, 0]) + list(blk[:, -1])]
    edge_col = max(set(edge), key=edge.count)
    out = []
    for base, p2, p3 in options(blk):
        for perm in set(itertools.permutations(base + [None] * (3 - len(base)))):
            regs = list(perm) + [p2, p3]
            if want_pf3 is not None:
                if p3 is None:
                    regs[4] = want_pf3
                elif p3 != want_pf3:
                    continue
            soft = 0 if regs[0] in (edge_col, None) else 6     # (BAK: the borders too -
            out.append((tuple(regs), p3, soft))                  #  the edge's colour, no bars)
    if not out:
        raise SystemExit("a character row needs more colours than it can have")
    return out


def plan(blocks, wants):
    """Every row's registers, so that from one row to the next at most 3 of
    the six (CHBASE, BAK, PF0-PF3) change: the DLI has time for 3 writes
    before the row's first line is drawn - the rest land late (ANTIC's DMA
    takes the first line's cycles). The character set is decided later, so
    a row change counts 2 for safety only where colours change 3."""
    rows = [candidates(blk, w) for blk, w in zip(blocks, wants)]
    INF = 10 ** 9
    # dynamic programming over the rows: state = the registers (free ones
    # take the row above's values)
    states = {(0, 0, 0, 0, 0): (0, [])}
    for cands in rows:
        nxt = {}
        for prev, (cost, path) in states.items():
            for regs, p3, soft in cands:
                full = tuple(prev[i] if r is None else r for i, r in enumerate(regs))
                ch = sum(1 for i in range(5) if full[i] != prev[i])
                c = cost + soft + ch + (INF if ch > 2 and path else 0)
                if full not in nxt or c < nxt[full][0]:
                    nxt[full] = (c, path + [(full, p3)])
        # keep the cheapest states
        states = dict(sorted(nxt.items(), key=lambda t: t[1][0])[:400])
    cost, path = min(states.values(), key=lambda t: t[0])
    if cost >= INF:
        raise SystemExit("a row needs more than 3 register changes")
    return path


def scene_data(pf, row0, want_pf3_rows=()):
    """pf: the scene's colours (rows x 160). Returns the rows' registers and
    cells (glyph, inverse)."""
    a = np.asarray(pf).astype(int)
    blocks = [a[y:y + 8] for y in range(row0, CAP_ROW, 8)]
    wants = [0x02 if any(y <= r < y + 8 for r in want_pf3_rows) else None
             for y in range(row0, CAP_ROW, 8)]
    rows = []
    for blk, (regs, p3) in zip(blocks, plan(blocks, wants)):
        cells = []
        for x in range(0, W, 4):
            c = blk[:, x:x + 4]
            s = set(int(v) for v in np.unique(c))
            inv = p3 is not None and p3 in s and not (regs[3] == p3)
            g = []
            for yy in range(8):
                byte = 0
                for k in range(4):
                    v = int(c[yy, k])
                    if v == regs[0]:
                        code = 0
                    elif v == regs[1]:
                        code = 1
                    elif v == regs[2]:
                        code = 2
                    else:
                        code = 3                         # PF2, or PF3 in an inverse cell
                    byte |= code << (6 - 2 * k)
                g.append(byte)
            cells.append((tuple(g), inv))
        rows.append((list(regs), cells))
    return rows


def pack(rows):
    """Character sets (128 glyphs each) row by row; glyph 0 blank."""
    sets, cur, row_set = [], {(0,) * 8: 0}, []
    for regs, cells in rows:
        need = {g for g, _ in cells} - set(cur)
        if len(cur) + len(need) > 128:
            sets.append(cur)
            cur = {(0,) * 8: 0}
            need = {g for g, _ in cells} - set(cur)
        for g in sorted(need):
            cur[g] = len(cur)
        row_set.append(len(sets))
    sets.append(cur)
    screen = []
    for (regs, cells), si in zip(rows, row_set):
        for g, inv in cells:
            screen.append(sets[si][g] | (0x80 if inv else 0))
    return sets, row_set, screen


def charset_bytes(s):
    out = bytearray(1024)
    for g, i in s.items():
        out[i * 8:i * 8 + 8] = bytes(g)
    return out


def make_scene(name, s, row0, page0, want_pf3_rows=()):
    rows = scene_data(s.pf, row0, want_pf3_rows)
    sets, row_set, screen = pack(rows)
    return dict(name=name, rows=rows, sets=sets, row_set=row_set, screen=screen,
                pages=[page0 + 4 * i for i in range(len(sets))])


# --- the shots ------------------------------------------------------------

HEROES = ("Jake", "Ace", "Max")
FRAME_LIST = ["idle", "shoot", "wave", "walk1", "walk2", "walk3", "charge"]


def frame_id(name, mirror):
    return FRAME_LIST.index(name) * 2 + (1 if mirror else 0)


def layer_rows(frame, layer):
    return [i for i, r in enumerate(FRAMES[frame]) if layer in r]


# shot: scene, frames, caption, flags, sound, heroes, beams
#  hero: (who, x, y, frame, mirror, dx, xend, vanish)   dx: px per 2 frames
#  flags: 1 alarm, 2 timer, 4 beams grow, 8 beams shrink, 16 five players
SCENE_OUT, SCENE_BROKEN, SCENE_HUB = 0, 1, 2
F_ALARM, F_TIMER, F_GROW, F_SHRINK, F_FIVE = 1, 2, 4, 8, 16
S_NONE, S_BEAM, S_CRASH, S_SLAM, S_CLAP = 0, 1, 2, 3, 4
LAND = (("Jake", 28, 70), ("Ace", 44, 98), ("Max", 60, 122))
HUB = dict(Jake=(84, 106), Ace=(52, 130), Max=(100, 154))

CAPTIONS = ["POWER XTREME!",
            "MAX: The fortress was set to self-destruct!",
            "JAKE: It's a trap!",
            "MAX: We don't have a choice! We have to finish this.",
            "MAX: Let's find Doc Terror before time runs out!",
            "ACE: See you guys when this is all over!"]


def H(who, x, y, frame="idle", mirror=False, dx=0, xend=None, vanish=False):
    return (who, x, y, frame, mirror, dx, x if xend is None else xend, vanish)


SHOTS = [
    # (Josh, 2026-12-22) no "self-destruct activated" caption: the alarm,
    # then the Centurions' own words tell it
    dict(scene=SCENE_OUT, frames=70, caption=0, flags=F_GROW, sound=S_BEAM, heroes=[]),
    dict(scene=SCENE_OUT, frames=50, caption=0, flags=F_SHRINK, sound=S_BEAM, heroes=[]),
    dict(scene=SCENE_OUT, frames=45, caption=None, flags=0, sound=S_NONE,
         heroes=[H(w, x, y) for w, x, y in LAND]),
    dict(scene=SCENE_OUT, frames=46, caption=None, flags=0, sound=S_NONE,
         heroes=[H("Jake", 28, 70), H("Ace", 44, 98), H("Max", 60, 122, "charge", dx=2, xend=104)]),
    dict(scene=SCENE_BROKEN, frames=45, caption=None, flags=0, sound=S_CRASH,
         heroes=[H("Jake", 28, 70), H("Ace", 44, 98), H("Max", 104, 122)]),
    dict(scene=SCENE_BROKEN, frames=60, caption=None, flags=0, sound=S_NONE,
         heroes=[H("Jake", 28, 70, dx=1, xend=58), H("Ace", 44, 98, dx=1, xend=74),
                 H("Max", 104, 122, dx=1, xend=116, vanish=True)]),
    dict(scene=SCENE_HUB, frames=120, caption=None, flags=F_ALARM | F_TIMER, sound=S_NONE,
         heroes=[H("Jake", *HUB["Jake"]), H("Ace", *HUB["Ace"]), H("Max", *HUB["Max"], mirror=True)]),
    dict(scene=SCENE_HUB, frames=180, caption=1, flags=F_ALARM | F_TIMER, sound=S_NONE,
         heroes=[H("Jake", *HUB["Jake"]), H("Ace", *HUB["Ace"]), H("Max", *HUB["Max"], mirror=True)]),
    dict(scene=SCENE_HUB, frames=120, caption=2, flags=F_ALARM | F_TIMER, sound=S_NONE,
         heroes=[H("Jake", *HUB["Jake"], mirror=True), H("Ace", *HUB["Ace"]), H("Max", *HUB["Max"], mirror=True)]),
    dict(scene=SCENE_HUB, frames=170, caption=3, flags=F_ALARM | F_TIMER, sound=S_NONE,
         heroes=[H("Jake", *HUB["Jake"]), H("Ace", *HUB["Ace"]), H("Max", *HUB["Max"], mirror=True)]),
    dict(scene=SCENE_HUB, frames=170, caption=4, flags=F_ALARM | F_TIMER, sound=S_NONE,
         heroes=[H("Jake", *HUB["Jake"]), H("Ace", *HUB["Ace"]), H("Max", *HUB["Max"], mirror=True)]),
    dict(scene=SCENE_HUB, frames=170, caption=5, flags=F_ALARM | F_TIMER, sound=S_NONE,
         heroes=[H("Ace", 40, 92, "wave"), H("Jake", 84, 122), H("Max", 100, 154, mirror=True)]),
    dict(scene=SCENE_HUB, frames=50, caption=None, flags=F_ALARM | F_TIMER, sound=S_NONE,
         heroes=[H("Ace", 40, 92, "walk1", mirror=True, dx=-1, xend=22, vanish=True),
                 H("Jake", 84, 122), H("Max", 100, 154, mirror=True)]),
    dict(scene=SCENE_HUB, frames=70, caption=None, flags=F_ALARM | F_TIMER | F_FIVE, sound=S_CLAP,
         heroes=[H("Jake", 74, 122, "shoot"), H("Max", 82, 128, "wave", mirror=True)]),
    dict(scene=SCENE_HUB, frames=50, caption=None, flags=F_ALARM | F_TIMER | F_FIVE, sound=S_NONE,
         heroes=[H("Jake", 88, 98, "walk1", dx=1, xend=95, vanish=True),
                 H("Max", 124, 112, "walk1", dx=1, xend=134, vanish=True)]),
    dict(scene=SCENE_HUB, frames=40, caption=None, flags=F_ALARM | F_TIMER, sound=S_SLAM, heroes=[]),
]
BEAM_X = [x for _, x, _ in LAND]


def band_start(scene, b):
    return (8 if scene == SCENE_HUB else 0) + 8 * b


def nbands(scene):
    return 21 if scene == SCENE_HUB else 22


def owners(shot):
    """Which hero each character row's players belong to: P0/P1 (outline,
    armour) and P2 (skin). A player passes to the hero below at a row's
    start: the DLI moves and recolours it there, in the row's first lines, so
    the hero below must start 2 lines in, and nobody above may reach in."""
    sc = shot["scene"]
    nb = nbands(sc)
    five = shot["flags"] & F_FIVE
    heroes = shot["heroes"]
    fifth = None
    if five:
        fifth = max(range(len(heroes)), key=lambda i: heroes[i][2])     # the one in front
    res = {}
    for key, layers in (("p01", "og"), ("p2", "s")):
        spans = []
        for i, h in enumerate(heroes):
            if key == "p01" and i == fifth:
                continue
            rows = sorted(set(r for L in layers for r in layer_rows(h[3], L)))
            spans.append((h[2] + rows[0], h[2] + rows[-1], i))
        spans.sort()
        own = []
        for b in range(nb):
            s0 = band_start(sc, b)
            here = [i for t, bt, i in spans if t <= s0 + 7 and bt >= s0]
            if len(here) > 1:
                raise SystemExit(f"shot {SHOTS.index(shot)}: two heroes' {key} in row {b}")
            if here:
                own.append(here[0])
            else:
                below = [i for t, bt, i in spans if t > s0 + 7]
                own.append(below[0] if below else 0xFF)
        for b in range(1, nb):
            if own[b] != own[b - 1] and own[b] != 0xFF:
                t = [sp for sp in spans if sp[2] == own[b]][0][0]
                if t < band_start(sc, b) + 2:
                    raise SystemExit(f"shot {SHOTS.index(shot)}: {key} passes to hero {own[b]} "
                                     f"too late (row {b}, top {t})")
        res[key] = own
    res["fifth"] = 0xFF if fifth is None else fifth
    return res


# --- output -----------------------------------------------------------------

def db(name, data, per=16):
    out = [f"{name}:"]
    data = list(data)
    for i in range(0, len(data), per):
        out.append("        .byte " + ",".join(f"${v:02X}" for v in data[i:i + per]))
    return "\n".join(out)


def atascii_internal(ch):
    o = ord(ch)
    if 32 <= o < 96:
        return o - 32
    if 96 <= o < 128:
        return o
    return 0


def caption_bytes(text):
    import textwrap
    ls = textwrap.wrap(text, 40, break_on_hyphens=False)
    assert len(ls) <= 2, text
    ls = ([""] + ls if len(ls) == 1 else ls)
    return [atascii_internal(c) for line in ls for c in line.center(40)]


def frame_layers(frame, mirror):
    out = []
    for L in "ogs":
        for row in FRAMES[frame]:
            r = row[::-1] if mirror else row
            out.append(sum(0x80 >> k for k, ch in enumerate(r) if ch == L))
    return out


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    s_out = C.Scene(); C.outside(s_out)
    s_brk = C.Scene(); C.outside(s_brk, broken=True)
    s_hub = C.Scene(); C.hub(s_hub, alarm=1)
    # (five-player shots: missiles as Max's armour take PF3's colour - $02
    # there, the hub's dark grey)
    five_rows = set()
    for sh in SHOTS:
        if sh["flags"] & F_FIVE:
            h = max(sh["heroes"], key=lambda h: h[2])
            five_rows |= set(range(h[2], h[2] + 20))
    out = make_scene("out", s_out, 0, 0x80)
    hub = make_scene("hub", s_hub, 8, 0x80 + 4 * len(out["sets"]), sorted(five_rows))
    brk = make_scene("brk", s_brk, 0, 0x80)
    # (the broken outside in bank 10 at the outside's addresses: the same
    # number of sets, so its screen lands where the outside's is)
    assert len(out["sets"]) == len(brk["sets"]) == 2 and len(hub["sets"]) == 1
    # the hub without the alarm: walls grey, lamps dark
    off = {0x32: C.HUB_W, 0x36: C.HUB_WD}
    # (the scenes' screens follow their sets)
    b8 = ["; generated by tools/cutscene/cut_assets.py", '.segment "BANK8"']
    for i, s in enumerate(out["sets"] + hub["sets"]):
        b8.append(db(f"cut_cs8_{i}", charset_bytes(s)))
    # (a screen must not cross a 4 KB boundary: ANTIC's screen counter wraps
    # there - the outside's at $8C00, the hub's at $9000)
    b8.append(db("cut_scr_out", out["screen"]))
    b8.append(f"        .res $1000 - {len(out['screen'])} - 3 * $400 - 0, $00   ; (to $9000)"
              .replace("$1000 - ", "$1000 - "))
    b8.append(db("cut_scr_hub", hub["screen"]))
    b10 = ["; generated by tools/cutscene/cut_assets.py", '.segment "BANK10"']
    for i, s in enumerate(brk["sets"]):
        b10.append(db(f"cut_cs10_{i}", charset_bytes(s)))
    b10.append("        .res $400, $00                  ; (so its screen is where the outside's is: $8C00)")
    b10.append(db("cut_scr_brk", brk["screen"]))
    open(os.path.join(outdir, "cut_bank8.inc"), "w").write("\n".join(b8) + "\n")
    open(os.path.join(outdir, "cut_bank10.inc"), "w").write("\n".join(b10) + "\n")

    ram = ["; generated by tools/cutscene/cut_assets.py (copied to RAM with the code)"]

    def table(sc, alarm_off=False):
        nb = len(sc["rows"])
        t = {k: [] for k in ("bak", "pf0", "pf1", "pf2", "pf3", "ch")}
        for (regs, _), si in zip(sc["rows"], sc["row_set"]):
            r = [off.get(v, v) if alarm_off else v for v in regs]
            for k, v in zip(("bak", "pf0", "pf1", "pf2", "pf3"), r):
                t[k].append(v)
            t["ch"].append(sc["pages"][si])
        # the last entry: the captions (ANTIC 2: PF2 the background, PF1 the letters)
        for k, v in (("bak", 0), ("pf0", 0), ("pf1", CAP_LUM), ("pf2", 0), ("pf3", 0), ("ch", FONT_PAGE)):
            t[k].append(v)
        return t, nb + 1
    for nm, sc, ao in (("out", out, False), ("brk", brk, False), ("hub", hub, False), ("hub_off", hub, True)):
        t, n = table(sc, ao)
        flat = []
        keys = ("ch", "pf0", "pf1", "pf2", "pf3", "bak")
        for k in keys:                                          # (CutCopy: nine tables of 23)
            flat += (t[k] + [0] * 23)[:23]
        # the registers that change into each row: the DLI's three quick writes
        slots = [[], [], []]
        for e in range(23):
            if e == 0:
                ch = [0, 1, 5]                                  # (CutVbi sets PF1-PF3; the DLI on the
            elif e >= n - 1:                                    #  line above sets the rest)
                ch = [0, 1, 2]                                  # (in blank lines: all are written)
            else:
                ch = [i for i, k in enumerate(keys) if t[k][e] != t[k][e - 1]]
                assert len(ch) <= 3, (nm, e, ch)
                ch = (ch + [0, 0, 0])[:3]
            for k in range(3):
                slots[k].append(ch[k])
        for k in range(3):
            flat += slots[k]
        ram.append(db(f"cut_{nm}_tab", flat))
    ram.append(f"CUT_NE_OUT = {nbands(SCENE_OUT) + 1}")
    ram.append(f"CUT_NE_HUB = {nbands(SCENE_HUB) + 1}")
    # hero frames: o, g, s layers (20 rows each), each frame then its mirror
    fr = []
    for name in FRAME_LIST:
        for m in (False, True):
            fr += frame_layers(name, m)
    ram.append(db("cut_frames", fr))
    ram.append("cut_fr_lo: .byte " + ",".join(f"<(cut_frames+{60 * i})" for i in range(len(FRAME_LIST) * 2)))
    ram.append("cut_fr_hi: .byte " + ",".join(f">(cut_frames+{60 * i})" for i in range(len(FRAME_LIST) * 2)))
    ram.append(f"CUT_FR_WALK = {frame_id('walk1', False)}")
    # hero colours: outline, armour, skin
    for k, nm in enumerate("ogs"):
        ram.append(db(f"cut_col_{nm}", [HC[w][k] for w in HEROES]))
    # captions
    caps = []
    for t in CAPTIONS:
        caps += caption_bytes(t)
    ram.append(db("cut_caps", caps))
    ram.append("cut_cap_lo: .byte " + ",".join(f"<(cut_caps+{80 * i})" for i in range(len(CAPTIONS))))
    ram.append("cut_cap_hi: .byte " + ",".join(f">(cut_caps+{80 * i})" for i in range(len(CAPTIONS))))
    # shots
    rec = []
    own_tabs = []
    for i, sh in enumerate(SHOTS):
        o = owners(sh) if sh["heroes"] else {"p01": [0xFF] * nbands(sh["scene"]), "p2": [0xFF] * nbands(sh["scene"]), "fifth": 0xFF}
        own_tabs.append(o)
        hs = sh["heroes"] + [None] * (3 - len(sh["heroes"]))
        r = [sh["scene"], sh["frames"], 0xFF if sh["caption"] is None else sh["caption"],
             sh["flags"], sh["sound"], o["fifth"]]
        for h in hs:
            if h is None:
                r += [0xFF, 0, 0, 0, 0, 0, 0]
            else:
                who, x, y, frame, mirror, dx, xend, vanish = h
                r += [HEROES.index(who) | (0x80 if vanish else 0), x, y, frame_id(frame, mirror),
                      dx & 0xFF, xend, 1 if frame.startswith("walk") else 0]
        rec += r
        p01 = o["p01"] + [0xFF] * (22 - len(o["p01"]))
        p2 = o["p2"] + [0xFF] * (22 - len(o["p2"]))
        rec += p01 + p2
    ram.append(f"CUT_NSHOTS = {len(SHOTS)}")
    ram.append(f"CUT_SHOT_LEN = {6 + 3 * 7 + 44}")
    ram.append(db("cut_shots", rec))
    L = 6 + 3 * 7 + 44
    ram.append("cut_shot_lo: .byte " + ",".join(f"<(cut_shots+{L * i})" for i in range(len(SHOTS))))
    ram.append("cut_shot_hi: .byte " + ",".join(f">(cut_shots+{L * i})" for i in range(len(SHOTS))))
    ram.append(db("cut_beam_x", [x + 1 + HPOS0 for x in BEAM_X]))
    ram.append(db("cut_beam_land", [y for _, _, y in LAND]))
    ram.append(db("cut_rainbow", list(C.RAINBOW[:8])))
    sq = ["o.o...", ".o.o..", "..o.o.", "...o.o", "..o.o.", ".o.o.."]
    ram.append(db("cut_squig", [sum(0x80 >> k for k, ch in enumerate(r) if ch == "o") for r in sq]))
    open(os.path.join(outdir, "cut_ram.inc"), "w").write("\n".join(ram) + "\n")
    consts = [f"CUT_OUT_PAGES = {len(out['sets'])}", f"CUT_HUB_PAGE = ${hub['pages'][0]:02X}"]
    open(os.path.join(outdir, "cut_consts.inc"), "w").write("\n".join(consts) + "\n")
    print("cut scene:", len(out["sets"]), "+", len(hub["sets"]), "sets in bank 8,",
          len(brk["sets"]), "in bank 10;", len(SHOTS), "shots,",
          sum(s["frames"] for s in SHOTS), "frames")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/gen")
