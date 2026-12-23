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
    return [set(int(v) for v in np.unique(blk[:, x:x + 4])) for x in range(0, blk.shape[1], 4)]   # (v78: all variants side by side)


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
    edge = [int(v) for v in blk[:, 0]]           # (v79: the left edge - the right border is
                                                 #  P3 outside, the wall carried on)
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


def plan_rows(blocks_per_band, wants):
    """plan() over bands whose every variant (the broken wall, a door's
    states) must draw with the same registers: the variants side by side."""
    return plan([np.hstack(bs) for bs in blocks_per_band], wants)


def cells_of(blk, regs, p3):
    cells = []
    for x in range(0, W, 4):
        c = blk[:, x:x + 4]
        s = set(int(v) for v in np.unique(c))
        inv = p3 is not None and p3 in s and regs[3] != p3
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
                    code = 3                             # PF2, or PF3 in an inverse cell
                byte |= code << (6 - 2 * k)
            g.append(byte)
        cells.append((tuple(g), inv))
    return cells


def build_scene(base, variants, row0, want_rows=()):
    """base: the scene's colours; variants: {name: colours} (only the rows
    that differ are kept). Returns the rows' registers, the character sets,
    each band's set, the base rows' cells and each variant's {band: cells}."""
    a = np.asarray(base).astype(int)
    vs = {k: np.asarray(v).astype(int) for k, v in variants.items()}
    ys = list(range(row0, CAP_ROW, 8))
    per_band, vrows = [], {k: {} for k in vs}
    for b, y in enumerate(ys):
        blocks = [a[y:y + 8]]
        for k, v in vs.items():
            if (v[y:y + 8] != a[y:y + 8]).any():
                vrows[k][b] = v[y:y + 8]
                blocks.append(v[y:y + 8])
        per_band.append(blocks)
    wants = [0x02 if any(y <= r < y + 8 for r in want_rows) else None for y in ys]
    path = plan_rows(per_band, wants)
    regs = [list(r) for r, _ in path]
    base_cells = [cells_of(a[y:y + 8], r, p3) for y, (r, p3) in zip(ys, path)]
    var_cells = {k: {b: cells_of(blk, path[b][0], path[b][1]) for b, blk in d.items()}
                 for k, d in vrows.items()}
    # character sets, band by band (each band's variants in its set)
    sets, cur, band_set = [], {(0,) * 8: 0}, []
    for b in range(len(ys)):
        need = {g for g, _ in base_cells[b]}
        for k in var_cells:
            if b in var_cells[k]:
                need |= {g for g, _ in var_cells[k][b]}
        if len(cur) + len(need - set(cur)) > 128:
            sets.append(cur)
            cur = {(0,) * 8: 0}
        for g in sorted(need - set(cur)):
            cur[g] = len(cur)
        band_set.append(len(sets))
    sets.append(cur)
    def codes(b, cells):
        return [sets[band_set[b]][g] | (0x80 if inv else 0) for g, inv in cells]
    base_rows = [codes(b, c) for b, c in enumerate(base_cells)]
    var_rows = {k: {b: codes(b, c) for b, c in d.items()} for k, d in var_cells.items()}
    return dict(regs=regs, sets=sets, band_set=band_set, rows=base_rows, vrows=var_rows)


def charset_bytes(s):
    out = bytearray(1024)
    for g, i in s.items():
        out[i * 8:i * 8 + 8] = bytes(g)
    return out


# --- the shots ------------------------------------------------------------

HEROES = ("Jake", "Ace", "Max")        # (each always in his own slot: drawn in this order)
FRAME_LIST = ["idle", "shoot", "wave", "walk1", "walk2", "walk3", "charge"]


def frame_id(name, mirror):
    return FRAME_LIST.index(name) * 2 + (1 if mirror else 0)


def layer_rows(frame, layer):
    return [i for i, r in enumerate(FRAMES[frame]) if layer in r]


SCENE_OUT, SCENE_HUB = 0, 1
F_TIMER, F_GROW, F_SHRINK, F_FIVE, F_LAMPS = 2, 4, 8, 16, 1
S_NONE, S_BEAM, S_CRASH, S_SLAM, S_CLAP, S_THUD = 0, 1, 2, 3, 4, 5
LAMP_ON, LAMP_OFF = 0x36, 0x32
WALL_TOP, WALL_RIM, WALL_BOT = 14, 21, 149   # the outer wall at the picture's right edge
BIG = "POWER XTREME!"                         # (v79, Josh: bigger, the beams' colours)
# (v78, Josh: Max at the hole's depth when he hits the wall) top to bottom:
# Jake, Max, Ace
LAND = dict(Jake=(28, 70), Max=(60, 106), Ace=(44, 130))
BEAMS = ["Jake", "Max", "Ace"]
# the hub: Ace behind (his door the near left one: he walks to it), Jake,
# and Max 6 rows in front of Jake (always the fifth player there: they
# high-five without a cut)
HUB = dict(Ace=(52, 90), Jake=(70, 114), Max=(110, 120))
DOOR_FRAMES = 4                        # frames per door state (closed, 1/3, 2/3, open)
DOOR_STATES = 3

CAPTIONS = ["POWER XTREME!",
            "MAX: The fortress was set to self-destruct!",
            "JAKE: It's a trap!",
            "MAX: We don't have a choice! We have to finish this.",
            "MAX: Let's find Doc Terror before time runs out!",
            "ACE: See you guys when this is all over!"]


def mv(frame="idle", mirror=False, to=None, step=(0, 0), vanish=False, walk=None, cut=False):
    """A hero in a shot: his frame, where he walks to (from where he is),
    by step px every 2 frames. cut: the shot ends before he gets there (the
    next scene comes with him mid-stride)."""
    return dict(frame=frame, mirror=mirror, to=to, step=step, vanish=vanish,
                walk=(to is not None) if walk is None else walk, cut=cut)


def S(scene, frames, heroes, caption=None, flags=0, sound=S_NONE, five=None, door=None,
      variant=None, start=None):
    return dict(scene=scene, frames=frames, heroes=heroes, caption=caption, flags=flags,
                sound=sound, five=five, door=door, variant=variant, start=start)


HUBF = F_TIMER | F_LAMPS
SHOTS = [
    # (Josh, 2026-12-22) no "self-destruct activated" caption: the alarm,
    # then the Centurions' own words tell it
    S(SCENE_OUT, 70, {}, caption=0, flags=F_GROW, sound=S_BEAM),
    S(SCENE_OUT, 50, {}, caption=0, flags=F_SHRINK, sound=S_BEAM),
    S(SCENE_OUT, 40, {w: mv() for w in HEROES}, caption=0, start=LAND),
    # (Josh: a charge, not a crouched walk) 2 px a frame
    S(SCENE_OUT, 26, {"Jake": mv(), "Ace": mv(),
                      "Max": mv("charge", to=(104, 106), step=(4, 0), walk=False)}, caption=0),
    S(SCENE_OUT, 40, {w: mv() for w in HEROES}, caption=0, sound=S_CRASH, variant="broken"),
    S(SCENE_OUT, 26, {"Jake": mv(to=(41, 70), step=(1, 0)), "Ace": mv(to=(57, 130), step=(1, 0)),
                      "Max": mv(to=(116, 106), step=(1, 0), vanish=True)}, caption=0),
    # (v80, Josh: angled toward the hole, still walking at the cut) Max
    # gone, Jake heads down and Ace up toward it - as far as they can: two
    # heroes can't share a character row (the players), so Jake stops
    # coming down at 88 and Ace going up at 114; the hub comes mid-stride
    S(SCENE_OUT, 56, {"Jake": mv(to=(100, 88), step=(1, 1), cut=True),
                      "Ace": mv(to=(100, 114), step=(1, -1), cut=True)},
      caption=0),
    S(SCENE_HUB, 120, {"Ace": mv(), "Jake": mv(), "Max": mv(mirror=True)}, flags=HUBF, five="Max",
      start=HUB),
    S(SCENE_HUB, 180, {"Ace": mv(), "Jake": mv(), "Max": mv(mirror=True)}, caption=1, flags=HUBF, five="Max"),
    S(SCENE_HUB, 120, {"Ace": mv(), "Jake": mv(), "Max": mv(mirror=True)}, caption=2, flags=HUBF, five="Max"),
    S(SCENE_HUB, 170, {"Ace": mv(), "Jake": mv(), "Max": mv(mirror=True)}, caption=3, flags=HUBF, five="Max"),
    S(SCENE_HUB, 170, {"Ace": mv(), "Jake": mv(), "Max": mv(mirror=True)}, caption=4, flags=HUBF, five="Max"),
    S(SCENE_HUB, 150, {"Ace": mv("wave"), "Jake": mv(), "Max": mv(mirror=True)}, caption=5, flags=HUBF,
      five="Max"),
    # (Josh: no teleports) Ace walks to his door...
    S(SCENE_HUB, 64, {"Ace": mv("walk1", True, to=(23, 82), step=(-1, -1)), "Jake": mv(),
                      "Max": mv(mirror=True)}, flags=HUBF, five="Max"),
    # ...it opens, he goes through, it shuts (Josh: clearly, over more frames)
    S(SCENE_HUB, 48, {"Ace": mv(mirror=True), "Jake": mv(), "Max": mv(mirror=True)}, flags=HUBF,
      five="Max", door=(0, "Ace")),
    S(SCENE_HUB, 36, {"Jake": mv(), "Max": mv("walk1", True, to=(78, 120), step=(-2, 0))},
      flags=HUBF, five="Max"),
    S(SCENE_HUB, 50, {"Jake": mv("shoot"), "Max": mv("wave", True)}, flags=HUBF, five="Max", sound=S_CLAP),
    # (Josh: one at a time through the doors)
    S(SCENE_HUB, 46, {"Jake": mv("walk1", to=(90, 75), step=(1, -3)), "Max": mv(mirror=True)},
      flags=HUBF, five="Max"),
    S(SCENE_HUB, 48, {"Jake": mv(), "Max": mv(mirror=True)}, flags=HUBF, five="Max", door=(1, "Jake")),
    S(SCENE_HUB, 56, {"Max": mv("walk1", to=(130, 80), step=(2, -2))}, flags=HUBF),
    S(SCENE_HUB, 48, {"Max": mv()}, flags=HUBF, door=(2, "Max")),
    S(SCENE_HUB, 30, {}, flags=HUBF),
]


def resolve():
    """Every shot's heroes: where each starts (where he was, or the shot's
    start), where he ends, and his span of rows."""
    pos = {}
    out = []
    for i, sh in enumerate(SHOTS):
        if sh["start"]:
            pos.update(sh["start"])
        hs = {}
        for who, m in sh["heroes"].items():
            x0, y0 = pos[who]
            x1, y1 = m["to"] if m["to"] else (x0, y0)
            dx, dy = m["step"]
            for a, b, d in ((x0, x1, dx), (y0, y1, dy)):
                if a != b:
                    assert d and (b - a) % d == 0 and (b - a) // d > 0, (i, who, a, b, d)
            steps = max(abs(x1 - x0) // max(1, abs(dx)) if dx else 0,
                        abs(y1 - y0) // max(1, abs(dy)) if dy else 0)
            if m["cut"]:
                assert 2 * steps > sh["frames"] and SHOTS[i + 1]["start"], (i, who)
            else:
                assert 2 * steps <= sh["frames"], (i, who, steps)
            hs[who] = dict(m, x0=x0, y0=y0, x1=x1, y1=y1)
            pos[who] = (x1, y1)
        out.append(hs)
    return out


def band_start(scene, b):
    return (8 if scene == SCENE_HUB else 0) + 8 * b


def nbands(scene):
    return 21 if scene == SCENE_HUB else 22


def owners(i, sh, hs):
    """Each character row's owner of P0/P1 (outline, armour) and of P2
    (skin), over every place the heroes pass in the shot. A player passes to
    the hero below at a row's start (the DLI moves it there, in the row's
    first lines): he must start 2 lines in, and nobody above reach in."""
    sc = sh["scene"]
    nb = nbands(sc)
    res = {}
    for key, layers in (("p01", "og"), ("p2", "s")):
        spans = []
        for who, h in hs.items():
            if key == "p01" and who == sh["five"]:
                continue
            frames = [h["frame"]] + (["walk1", "walk2", "walk3"] if h["walk"] else [])
            rows = sorted(set(r for f in frames for L in layers for r in layer_rows(f, L)))
            top, bot = min(h["y0"], h["y1"]) + rows[0], max(h["y0"], h["y1"]) + rows[-1]
            spans.append((top, bot, HEROES.index(who)))
        spans.sort()
        own = []
        for b in range(nb):
            s0 = band_start(sc, b)
            here = [k for t, bt, k in spans if t <= s0 + 7 and bt >= s0]
            if len(here) > 1:
                raise SystemExit(f"shot {i}: two heroes' {key} in row {b}")
            if here:
                own.append(here[0])
            else:
                # (v79) a row nobody reaches stays with the hero above, while
                # the one below can still take over at the next row: the
                # owners then don't change with a pose (a hand-over moving
                # between shots showed a hero's row at another's place)
                below = [(t, k) for t, bt, k in spans if t > s0 + 7]
                if own and own[-1] != 0xFF and below and below[0][0] >= s0 + 8 + 2:
                    own.append(own[-1])
                else:
                    own.append(below[0][1] if below else 0xFF)
        for b in range(1, nb):
            if own[b] != own[b - 1] and own[b] != 0xFF:
                t = [sp for sp in spans if sp[2] == own[b]][0][0]
                if t < band_start(sc, b) + 2:
                    raise SystemExit(f"shot {i}: {key} passes to {HEROES[own[b]]} too late "
                                     f"(row {b}, top {t})")
        res[key] = own + [0xFF] * (22 - nb)
    return res


# --- output -----------------------------------------------------------------

def db(name, data, per=16):
    out = [f"{name}:"] if name else []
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


SHARED = 0x9400                        # (the data both banks carry, at the same address)


def layout(segment, sets, base_rows, var_rows, shared=None):
    """A bank: its character sets from $8000, then its rows - none crossing a
    4 KB boundary (ANTIC's screen counter wraps there; every row has its own
    LMS, so only a row itself must not cross). Returns the lines and each
    row's address."""
    lines = [f'.segment "{segment}"']
    for i, st in enumerate(sets):
        lines.append(db(f"cut_cs_{segment}_{i}", charset_bytes(st)))
    addr = 0x8000 + 0x400 * len(sets)
    addrs = {}
    allrows = [("base", b, r) for b, r in enumerate(base_rows)]
    for k, d in var_rows.items():
        for b, r in sorted(d.items()):
            allrows.append((k, b, r))
    for k, b, r in allrows:
        if (addr & 0xF000) != ((addr + 39) & 0xF000):
            pad = ((addr + 39) & 0xF000) - addr
            lines.append(f"        .res {pad}, $00")
            addr += pad
        addrs[(k, b)] = addr
        lines.append(db(None, r, 40))
        addr += 40
    if shared is not None:
        # the CPU's data, read in either scene: at the same address in both
        # banks (labels in bank 8's copy only)
        assert addr <= SHARED, hex(addr)
        lines.append(f"        .res ${SHARED:04X} - ${addr:04X}, $00")
        for name, data in shared:
            lines.append(db(name if segment == "BANK8" else None, data))
            addr = SHARED + sum(len(d) for _, d in shared[:shared.index((name, data)) + 1])
    assert addr <= 0x9FFA, hex(addr)
    return lines, addrs


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    s_out = C.Scene(); C.outside(s_out)
    s_brk = C.Scene(); C.outside(s_brk, broken=True)
    s_hub = C.Scene(); C.hub(s_hub, lamp=LAMP_ON)
    door_var = {}
    for d in range(3):
        for st in range(1, DOOR_STATES + 1):
            sc = C.Scene()
            doors = [0, 0, 0]
            doors[d] = st / DOOR_STATES
            C.hub(sc, lamp=LAMP_ON, doors=doors)
            door_var[f"door{d}_{st}"] = sc.pf
    hs_all = resolve()
    five_rows = set()
    for sh, hs in zip(SHOTS, hs_all):
        if sh["five"]:
            h = hs[sh["five"]]
            for y in (h["y0"], h["y1"]):
                five_rows |= set(range(y, y + 20))
    out = build_scene(s_out.pf, {"broken": s_brk.pf}, 0)
    hub = build_scene(s_hub.pf, door_var, 8, sorted(five_rows))
    # outside in bank 8, the hub in bank 10 (the cut between them switches)
    _, a8 = layout("BANK8", out["sets"], out["rows"], out["vrows"])        # (addresses first)
    _, a10 = layout("BANK10", hub["sets"], hub["rows"], hub["vrows"])
    hdr = "; generated by tools/cutscene/cut_assets.py"

    ram = [hdr + " (copied to RAM with the code)"]
    # the display lists: every row its own LMS (variants: a row's address)
    def dl(name, scene, addrs):
        nb = nbands(scene)
        L = [f"{name}:"]
        if scene == SCENE_OUT:
            L.append("        .byte $70, $F0                          ; (DLI: the first row)")
        else:
            L.append("        .byte $70, $70")
            L.append("        .byte $C6, <cut_timer, >cut_timer       ; the countdown (ANTIC 6, red)")
        for b in range(nb):
            a = addrs[("base", b)]
            L.append(f"{name}_r{b}: .byte $C4, ${a & 0xFF:02X}, ${a >> 8:02X}")
        L.append("        .byte $10                               ; (2 blank lines: the captions' colours)")
        if scene == SCENE_OUT:
            L.append("        .byte $47, <cut_capbuf, >cut_capbuf     ; (v79) the big caption: ANTIC 7")
        else:
            L.append("        .byte $42, <cut_capbuf, >cut_capbuf")
            L.append("        .byte $02")
        L.append(f"        .byte $41, <{name}, >{name}")
        return L
    ram += dl("cut_dl_out", SCENE_OUT, a8)
    ram += dl("cut_dl_hub", SCENE_HUB, a10)
    # variants: (DL byte, lo, hi) triples; door d state 0 = its base rows
    variants = {"broken": ("cut_dl_out", a8, out["vrows"]["broken"].keys(), "broken")}
    vrec, vnames, vwin = [], [], []
    def add_var(name, dlname, addrs, bands, key):
        vnames.append(name)
        # (v82) the VCOUNT window in which ANTIC fetches these rows'
        # addresses: CutVariant doesn't write them then (two bytes each -
        # a row fetched between them shows another part of the picture)
        row0 = 0 if dlname == "cut_dl_out" else 8
        top = VOFF + row0 + 8 * min(bands)
        bot = VOFF + row0 + 8 * max(bands)
        vwin.append(((top // 2) - 3, (bot // 2) + 2))
        rec = [len(bands)]
        for b in sorted(bands):
            rec.append(f"<({dlname}_r{b}+1)")
            rec.append(f">({dlname}_r{b}+1)")
            a = addrs[(key, b)]
            rec += [f"${a & 0xFF:02X}", f"${a >> 8:02X}"]
        vrec.append(rec)
    add_var("broken", "cut_dl_out", a8, out["vrows"]["broken"].keys(), "broken")
    for d in range(3):
        bands = set()
        for st in range(1, DOOR_STATES + 1):
            bands |= set(hub["vrows"][f"door{d}_{st}"].keys())
        add_var(f"door{d}_0", "cut_dl_hub", a10, bands, "base")
        for st in range(1, DOOR_STATES + 1):
            key = f"door{d}_{st}"
            # (a state's rows: its own where it differs, else the base row)
            addrs = dict(a10)
            for b in bands:
                if (key, b) in a10:
                    addrs[(key, b)] = a10[(key, b)]
                else:
                    addrs[(key, b)] = a10[("base", b)]
            add_var(key, "cut_dl_hub", addrs, bands, key)
    for i, r in enumerate(vrec):
        ram.append(f"cut_var{i}: .byte " + ",".join(str(v) for v in r))
    ram.append("cut_var_lo: .byte " + ",".join(f"<cut_var{i}" for i in range(len(vrec))))
    ram.append("cut_var_hi: .byte " + ",".join(f">cut_var{i}" for i in range(len(vrec))))
    ram.append("cut_var_w0: .byte " + ",".join(str(a) for a, _ in vwin))
    ram.append("cut_var_w1: .byte " + ",".join(str(b) for _, b in vwin))
    VAR = {n: i for i, n in enumerate(vnames)}

    def table(sc):
        nb = len(sc["regs"])
        t = {k: [] for k in ("bak", "pf0", "pf1", "pf2", "pf3", "ch")}
        pages = [0x80 + 4 * i for i in range(len(sc["sets"]))]
        for regs, si in zip(sc["regs"], sc["band_set"]):
            for k, v in zip(("bak", "pf0", "pf1", "pf2", "pf3"), regs):
                t[k].append(v)
            t["ch"].append(pages[si])
        for k, v in (("bak", 0), ("pf0", 0), ("pf1", CAP_LUM), ("pf2", 0), ("pf3", 0), ("ch", FONT_PAGE)):
            t[k].append(v)
        return t, nb + 1
    lamp_ofs = []
    for nm, sc in (("out", out), ("hub", hub)):
        t, n = table(sc)
        flat = []
        keys = ("ch", "pf0", "pf1", "pf2", "pf3", "bak")
        for ki, k in enumerate(keys):
            col = (t[k] + [0] * 23)[:23]
            if nm == "hub":
                lamp_ofs += [ki * 23 + e for e, v in enumerate(col[:n - 1]) if v == LAMP_ON]
            flat += col
        slots = [[], [], []]
        for e in range(23):
            if e == 0:
                ch = [0, 1, 5]                                  # (CutVbi sets PF1-PF3)
            elif e >= n - 1:
                ch = [0, 1, 2]                                  # (in blank lines: all are written)
            else:
                ch = [i for i, k in enumerate(keys) if t[k][e] != t[k][e - 1]]
                assert len(ch) <= 3, (nm, e, ch)
                ch = (ch + [0, 0, 0])[:3]
            for k in range(3):
                slots[k].append(ch[k])
        for k in range(3):
            flat += slots[k]
        # (v79) P3's colour per row: outside it carries the wall on into the
        # right border (its rim, then its face); the hub sets its own
        cm3 = []
        for e in range(23):
            y0 = (8 if nm == "hub" else 0) + 8 * e
            if nm == "out" and y0 + 7 >= WALL_TOP and y0 <= WALL_BOT:
                cm3.append(C.STEEL_L if y0 <= WALL_RIM else C.STEEL)
            else:
                cm3.append(0)
        flat += cm3
        ram.append(db(f"cut_{nm}_tab", flat))
    assert lamp_ofs, "no lamps found"
    ram.append(db("cut_lamp_ofs", lamp_ofs))
    ram.append(f"CUT_NLAMPS = {len(lamp_ofs)}")
    ram.append(f"CUT_NE_OUT = {nbands(SCENE_OUT) + 1}")
    ram.append(f"CUT_NE_HUB = {nbands(SCENE_HUB) + 1}")
    ram.append(f"LAMP_ON = ${LAMP_ON:02X}")
    ram.append(f"CUT_P3_TOP = {VOFF + WALL_TOP}")
    ram.append(f"CUT_P3_BOT = {VOFF + WALL_BOT + 1}")
    # the big caption: ANTIC 7, 20 columns - each letter in one of four
    # colours (bits 6-7: PF0-PF3), turn about
    big, k = [], 0
    for ch in BIG.center(20):
        c = atascii_internal(ch)
        if ch != " ":
            c |= (k % 4) << 6
            k += 1
        big.append(c)
    ram.append(db("cut_big", big))
    ram.append(f"LAMP_OFF = ${LAMP_OFF:02X}")
    fr = []
    for name in FRAME_LIST:
        for m in (False, True):
            fr += frame_layers(name, m)
    shared = [("cut_frames", fr)]
    ram.append("cut_fr_lo: .byte " + ",".join(f"<(cut_frames+{60 * i})" for i in range(len(FRAME_LIST) * 2)))
    ram.append("cut_fr_hi: .byte " + ",".join(f">(cut_frames+{60 * i})" for i in range(len(FRAME_LIST) * 2)))
    ram.append(f"CUT_FR_WALK = {frame_id('walk1', False)}")
    for k, nm in enumerate("ogs"):
        ram.append(db(f"cut_col_{nm}", [HC[w][k] for w in HEROES]))
    caps = []
    for t in CAPTIONS:
        caps += caption_bytes(t)
    shared.append(("cut_caps", caps))
    ram.append("cut_cap_lo: .byte " + ",".join(f"<(cut_caps+{80 * i})" for i in range(len(CAPTIONS))))
    ram.append("cut_cap_hi: .byte " + ",".join(f">(cut_caps+{80 * i})" for i in range(len(CAPTIONS))))
    # shots: header, three hero slots (Jake, Ace, Max), the owners' table
    own_tabs, rec = [], []
    for i, (sh, hs) in enumerate(zip(SHOTS, hs_all)):
        o = owners(i, sh, hs) if hs else {"p01": [0xFF] * 22, "p2": [0xFF] * 22}
        key = tuple(o["p01"] + o["p2"])
        if key not in own_tabs:
            own_tabs.append(key)
        door = sh["door"]
        r = [sh["scene"], sh["frames"], 0xFF if sh["caption"] is None else sh["caption"],
             sh["flags"] | (F_FIVE if sh["five"] else 0), sh["sound"],
             0xFF if not sh["five"] else HEROES.index(sh["five"]),
             0xFF if not door else door[0],
             0xFF if not door else HEROES.index(door[1]),
             0xFF if not sh["variant"] else VAR[sh["variant"]],
             own_tabs.index(key)]
        for who in HEROES:
            if who not in hs:
                r += [0] * 9
                continue
            h = hs[who]
            r += [1 | (0x80 if h["vanish"] else 0), h["x0"], h["y0"], frame_id(h["frame"], h["mirror"]),
                  h["step"][0] & 0xFF, h["x1"], h["step"][1] & 0xFF, h["y1"], 1 if h["walk"] else 0]
        rec += r
    L = 10 + 27
    ram.append(f"CUT_NSHOTS = {len(SHOTS)}")
    shared.append(("cut_shots", rec))
    ram.append("cut_shot_lo: .byte " + ",".join(f"<(cut_shots+{L * i})" for i in range(len(SHOTS))))
    ram.append("cut_shot_hi: .byte " + ",".join(f">(cut_shots+{L * i})" for i in range(len(SHOTS))))
    own_flat = [v for t in own_tabs for v in t]
    shared.append(("cut_owners", own_flat))
    ram.append("cut_own_lo: .byte " + ",".join(f"<(cut_owners+{44 * i})" for i in range(len(own_tabs))))
    ram.append("cut_own_hi: .byte " + ",".join(f">(cut_owners+{44 * i})" for i in range(len(own_tabs))))
    ram.append(f"CUT_VAR_DOOR = {VAR['door0_0']}       ; door d, state s: CUT_VAR_DOOR + d * {DOOR_STATES + 1} + s")
    ram.append(f"DOOR_STATES = {DOOR_STATES}")
    ram.append(f"DOOR_FRAMES = {DOOR_FRAMES}")
    ram.append(db("cut_beam_x", [LAND[w][0] + 1 + HPOS0 for w in BEAMS]))
    ram.append(db("cut_beam_land", [LAND[w][1] for w in BEAMS]))
    ram.append(db("cut_rainbow", list(C.RAINBOW[:8])))
    sq = ["o.o...", ".o.o..", "..o.o.", "...o.o", "..o.o.", ".o.o.."]
    ram.append(db("cut_squig", [sum(0x80 >> k for k, ch in enumerate(r) if ch == "o") for r in sq]))
    open(os.path.join(outdir, "cut_ram.inc"), "w").write("\n".join(ram) + "\n")
    b8, _ = layout("BANK8", out["sets"], out["rows"], out["vrows"], shared)
    b10, _ = layout("BANK10", hub["sets"], hub["rows"], hub["vrows"], shared)
    open(os.path.join(outdir, "cut_bank8.inc"), "w").write(hdr + "\n" + "\n".join(b8) + "\n")
    open(os.path.join(outdir, "cut_bank10.inc"), "w").write(hdr + "\n" + "\n".join(b10) + "\n")
    open(os.path.join(outdir, "cut_consts.inc"), "w").write("; (none)\n")
    print("cut scene:", len(out["sets"]), "sets (bank 8),", len(hub["sets"]), "(bank 10);",
          len(SHOTS), "shots,", sum(s["frames"] for s in SHOTS), "frames,", len(own_tabs), "owner tables,",
          len(lamp_ofs), "lamp entries")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/gen")
