"""Reachability check for Terror Citadel rooms.

Josh's rule (design.md): nothing needed in normal play may be out of reach.

How it works: starting from Jake's spawn surface, it plays out a wide set of
real moves from every standing spot - walking off edges, short/medium/full
jumps, from a standstill or a running start, steering left/right/not at all
and letting go of the stick mid-air - using tools/citadel/physics_model.py,
which tests/test_physics_model.py proves matches the cartridge byte for
byte. Wherever Jake actually lands becomes reachable, and the search repeats
from there. Obstacles in the way of a jump (like a slab overhead) are
handled because the real collision code runs.

Cells marked 'x' in a room (ceiling/decoration only) are not required to be
reachable.

Usage: python3 tools/citadel/reach.py      (report for the test room)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import physics_model as pm  # noqa: E402
from rooms import TEST_ROOM, TEST_SPAWN, SOLID_CELLS, CEILING_ONLY  # noqa: E402

HEIGHT_PX = 20       # Jake's height
MAX_FRAMES = 150     # longest move tried


def surfaces(room):
    """Standing surfaces: runs of solid cells with Jake-sized headroom.
    Each: y (top line), x0/x1 (pixel span), ceiling_only."""
    out = []
    need_rows = (HEIGHT_PX + 7) // 8
    for r in range(1, len(room)):
        run = None
        for c in range(len(room[r]) + 1):
            ok, kind = False, None
            if c < len(room[r]):
                cell = room[r][c]
                clear = r - need_rows >= 0 and all(room[r - k][c] == "." for k in range(1, need_rows + 1))
                ok = cell in SOLID_CELLS and clear
                kind = cell in CEILING_ONLY if ok else None
            if ok and run and run["ceiling_only"] == kind:
                run["x1"] = c * 4 + 3
            else:
                if run:
                    out.append(run)
                run = {"y": r * 8, "x0": c * 4, "x1": c * 4 + 3, "ceiling_only": kind} if ok else None
    return out


def surface_at(surf, s):
    feet = s.py + HEIGHT_PX
    for i, t in enumerate(surf):
        if t["y"] == feet and t["x0"] <= s.px + 6 and t["x1"] >= s.px + 1:
            return i
    return None


def moves():
    """Input scripts: list of (frames, stick) segments."""
    L, R, U = pm.LEFT, pm.RIGHT, pm.UP
    out = []
    for d in (L, R, 0):
        for hold in (1, 6, 12, 40):                          # jump strength
            for steer_frames in (MAX_FRAMES, 6, 12, 20, 30):   # when to let go / counter-steer
                for after in (0, L if d == R else R if d == L else 0):
                    out.append([(min(hold, steer_frames), U | d),
                                (max(0, steer_frames - hold), d),
                                (MAX_FRAMES, after)])
        out.append([(MAX_FRAMES, d)])                          # walk off an edge
    return out


def play(room, start, script):
    """Run a script from a standing state; return the landing state or None."""
    s, left_ground = start, False
    for frames, stick in script:
        for _ in range(frames):
            s = pm.step(room, s, stick)
            if not s.grounded:
                left_ground = True
            elif left_ground:
                return s
    return None


def starts(t):
    """Standing spots on surface t: every 2 px, standing still or running."""
    out = []
    for x in range(t["x0"] - 5, t["x1"] + 1, 2):
        st = pm.standing(x & 0xFF, t["y"] - HEIGHT_PX)
        out.append(st)
        for v, need in ((pm.WALK_MAX, -8), (pm.NEG_WALK_MAX, 8)):   # room to have run up
            if t["x0"] - 5 <= x + need <= t["x1"]:
                r = pm.standing(x & 0xFF, t["y"] - HEIGHT_PX)
                r.vx = v
                out.append(r)
    return out


def analyze(rows, spawn):
    room = pm.Room(rows)
    surf = surfaces(rows)
    first = surface_at(surf, pm.standing(*spawn))
    assert first is not None, "spawn is not on a surface"
    seen, todo = {first}, [first]
    scripts = moves()
    while todo:
        i = todo.pop()
        for st in starts(surf[i]):
            if surface_at(surf, pm.step(room, st, 0)) != i:
                continue                              # not a real standing spot
            for sc in scripts:
                land = play(room, st, sc)
                if land is None:
                    continue
                j = surface_at(surf, land)
                if j is not None and j not in seen:
                    seen.add(j)
                    todo.append(j)
    for i, t in enumerate(surf):
        t["reachable"] = i in seen
    return surf


def unreachable(rows, spawn):
    return [t for t in analyze(rows, spawn) if not t["reachable"] and not t["ceiling_only"]]


if __name__ == "__main__":
    for t in analyze(TEST_ROOM, TEST_SPAWN):
        tag = "ok" if t["reachable"] else ("not reachable (ceiling only, allowed)" if t["ceiling_only"] else "UNREACHABLE")
        print(f"top y={t['y']:3d}  x {t['x0']:3d}..{t['x1']:3d}  {tag}")
    bad = unreachable(TEST_ROOM, TEST_SPAWN)
    print("all needed surfaces reachable" if not bad else f"{len(bad)} unreachable surface(s)")
    sys.exit(1 if bad else 0)
