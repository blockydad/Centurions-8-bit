"""Reachability check for Terror Citadel rooms.

Josh's rule (design.md): nothing needed in normal play may be out of reach.

How it works: starting from Jake's spawn surface, it plays out a wide set of
real moves from every standing spot - walking off edges, short/medium/full
jumps, from a standstill or a running start, steering left/right/not at all
and letting go of the stick mid-air, ducking and shuffling - using
tools/citadel/physics_model.py, which tests/test_physics_model.py proves
matches the cartridge byte for byte. Wherever Jake actually ends up standing
becomes reachable, and the search repeats from there. Obstacles in the way
are handled because the real collision code runs.

Timed elevators: near a lift, moves are tried after waiting different
lengths of time (so the lift is at different points of its cycle), and once
Jake can get onto a lift, every point of its cycle is explored from it (he
can ride it as long as he likes). A move that gets Jake squashed counts
only up to the moment he dies.

Cells marked 'x' in a room (ceiling/decoration only) are not required.

A room's challenge is taken as already done - its drone shot down (its
barred door open), its sentry knocked over, a jammer's shield gone: the
planned runs in tests/test_physics_model.py prove each can be done.

Each Centurion separately (v67, Josh: each has his own path, with
challenges only his melee gets past): a room is proven once for each hero
rooms.py says must get through it (ROOM_HEROES), from where he can come in
(hero_starts), with his own moves only - Ace's jet hop only for Ace;
cracked plates broken only by whoever breaks them (floor plates: Jake's
dive; a wall: Max's charge); a crate pushed into place only by Max. Rooms are checked one at a time, from every way into them (the start
spot, and each door with a room behind it); every door must be reachable
too, so Jake can always go on and come back. A move that takes Jake
through a door counts as reaching that door. (v68, forward only: a room's
back door is shut - 'D' cells, solid - so the only door to reach is its
forward one, from where he comes in.)

Usage: python3 tools/citadel/reach.py      (report for every room)
"""
import os
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import physics_model as pm  # noqa: E402
from rooms import (ROOMS, START_ROOM, START_SPAWN, SOLID_CELLS, CEILING_ONLY, entries,  # noqa: E402
                   HERO_LETTERS, crack_breaker, hero_starts)

HEIGHT_PX = 20       # Jake's height
MAX_FRAMES = 150     # longest move tried
NEAR_LIFT = 48       # px: spots this close to a lift also try waiting for it
LIFT = "lift"        # node name for "standing on the elevator"


def surfaces(room, broken=True):
    """Standing surfaces: runs of solid cells with Jake-sized headroom.
    Each: y (top line), x0/x1 (pixel span), ceiling_only. broken: the
    room's cracked plates broken (else they stand: a floor under an
    unbroken cracked wall is two surfaces, one each side - v67)."""
    air = ".BC" if broken else ".B"
    out = []
    need_rows = (HEIGHT_PX + 7) // 8
    for r in range(1, len(room)):
        run = None
        for c in range(len(room[r]) + 1):
            ok, kind = False, None
            if c < len(room[r]):
                cell = room[r][c]
                clear = r - need_rows >= 0 and all(room[r - k][c] in air for k in range(1, need_rows + 1))
                # (barriers and cracked plates: open, the room being done)
                ok = cell in SOLID_CELLS and clear
                kind = cell in CEILING_ONLY if ok else None
            if ok and run and run["ceiling_only"] == kind:
                run["x1"] = c * 4 + 3
            else:
                if run:
                    out.append(run)
                run = {"y": r * 8, "x0": c * 4, "x1": c * 4 + 3, "ceiling_only": kind} if ok else None
    return out


def where(surf, s):
    """Which surface Jake is standing on (index, LIFT, or None)."""
    if not s.grounded:
        return None
    if s.on_ev:
        return f"{LIFT}{s.on_ev}"                # "lift1" / "lift2"
    feet = s.py + HEIGHT_PX
    for i, t in enumerate(surf):
        if t["y"] == feet and t["x0"] <= s.px + 6 and t["x1"] >= s.px + 1:
            return i
    return None


def full_moves():
    L, R, U, D = pm.LEFT, pm.RIGHT, pm.UP, pm.DOWN
    out = []
    for d in (L, R, 0):
        for hold in (1, 6, 12, 40):                          # jump strength
            for steer_frames in (MAX_FRAMES, 6, 12, 20, 30):   # when to let go / counter-steer
                for after in (0, L if d == R else R if d == L else 0):
                    out.append([(min(hold, steer_frames), U | d),
                                (max(0, steer_frames - hold), d),
                                (MAX_FRAMES, after)])
        if d:
            for k in (6, 12, 20):                              # straight up, then steer
                out.append([(k, U), (MAX_FRAMES, U | d)])      # (up past a ledge's edge)
        out.append([(MAX_FRAMES, d)])                          # walk (off an edge)
        out.append([(MAX_FRAMES, D | d)])                      # duck and shuffle
        out.append([(60, D | d), (MAX_FRAMES, d)])             # duck through, then walk
    return out


def kick_moves():
    """Ace's jet hop (Josh, 2026-12-03): jump (straight up, or either way),
    fire + the way to go a moment later, then let go - he hops as he lands."""
    L, R, U, F = pm.LEFT, pm.RIGHT, pm.UP, pm.FIRE
    out = []
    for j in (L, R, 0):
        for k in (2, 8, 16):
            for d in (L, R):
                out.append([(k, U | j), (2, F | d), (MAX_FRAMES, 0)])
    return out


def quick_moves():
    """Smaller set for timed tries (waiting for / riding a lift)."""
    L, R, U, D = pm.LEFT, pm.RIGHT, pm.UP, pm.DOWN
    out = []
    for d in (L, R, 0):
        out.append([(MAX_FRAMES, d)])
        for hold in (6, 40):
            out.append([(hold, U | d), (MAX_FRAMES, d)])
    return out


def play(room, surf, start, script):
    """Run a script; return the set of places Jake stood on along the way
    (a door he went through counts, as "door-left" / "door-right")."""
    s, seen = start, set()
    for frames, stick in script:
        last = None
        for _ in range(frames):
            s = pm.step(room, s, stick)
            if s.dead:
                return seen                     # squashed: the move fails here
            if s.room != room.index:
                seen.add("door-left" if s.px >= 100 else "door-right")
                return seen
            w = where(surf, s)
            if w is not None:
                seen.add(w)
                # Jake stopped changing (settled, or pushing against a wall):
                # nothing new can happen in this segment. Lift rides and
                # waiting for the lift are explored separately (LIFT node,
                # timed tries near it).
                me = (s.px, s.px_f, s.py, s.py_f, s.vx, s.vy, s.ducking, s.on_ev)
                if me == last and not s.on_ev:
                    break
                last = me
    return seen


def lift_phases(room):
    """The lifts' states over time, from boot: one full cycle for a single
    lift; for two (each on its own timing) the first two cycles of the
    slower one - enough to see every pairing that matters."""
    s = room.start(0, 0)
    w = room.world
    out = []
    cycle = [2 * (ev["bottom"] - ev["top"]) + ev["wait_bottom"] + ev["wait_top"]
             for ev in room.lifts[:room.nlifts]]
    if not cycle:
        return [(s.ev_y, s.ev_t, s.ev_s, s.e2_y, s.e2_t, s.e2_s)]
    n = cycle[0] if room.nlifts == 1 else 2 * max(cycle)
    for _ in range(n):
        out.append((s.ev_y, s.ev_t, s.ev_s, s.e2_y, s.e2_t, s.e2_s))
        s = replace(s, xfer=0, dead=0)
        room.ev = room.lifts[0]
        pm.elevator(room, s)
        if room.nlifts == 2:
            pm._swap(room, s)
            pm.elevator(room, s)
            pm._swap(room, s)
    return out


def embedded(room, x, y):
    """His box (x+1..x+6, y..y+19) overlaps something solid: no place to
    stand (v68: the standing spots tried run a little past a surface's
    ends - into a shut back door there)."""
    return any(room.probe((y + dy) & 0xFF, ((x + dx) & 0xFF) >> 2)
               for dx in (1, 6) for dy in (0, 6, 13, 19))


def cleared_start(room, x, y, crate_at=None, broken=True):
    """room.start, with the room's challenge already done (its drone shot
    down, its barrier open, its crate pushed into place - see the note at
    the top). crate_at: put the crate there instead. broken: its cracked
    plates broken."""
    s = room.start(x, y)
    setattr(s, f"rsolved{room.index}", 1)
    setattr(s, f"rbroke{room.index}", 1 if broken else 0)
    pm._set_room(room, s)
    if room.crate:
        s.bcol = room.bcol = room.crate["solved"] if crate_at is None else crate_at
    return s


def analyze(i=START_ROOM, starts=None, elevators=None, defs=ROOMS, kick=None, crate_at=None,
            hero=None):
    """Check room i of defs, starting from 'starts' (default: every way in).
    'elevators' replaces the room's lifts (for control tests). 'kick': also
    try Ace's jet hop (default: in rooms with live floor, which need it).
    'hero' (0 Jake, 1 Ace, 2 Max): that Centurion alone (v67) - his way in
    (hero_starts), his moves (the hop only for Ace), the cracks broken only
    if he breaks them, the crate pushed only by Max. Returns (surfaces with
    'reachable', lifts reached (set of 1/2), doors reached)."""
    broken = True
    if hero is not None:
        if kick is None:
            kick = hero == 1
        if starts is None and defs is ROOMS:
            starts = hero_starts(i, hero)
        brk = crack_breaker(i) if defs is ROOMS else None
        broken = brk is None or brk == HERO_LETTERS[hero]
        if crate_at is None and hero != 2 and defs[i].get("crate"):
            crate_at = defs[i]["crate"]["col"]            # (where it starts: only Max moves it)
    defs = [dict(d) for d in defs]
    if elevators is not None:
        defs[i]["elevators"] = elevators
    world = pm.World.from_rooms(defs)
    room = world.rooms[i]
    rows, evs = defs[i]["map"], defs[i]["elevators"]
    if starts is None:
        starts = ([START_SPAWN] if i == START_ROOM else []) + entries(i)
    surf = surfaces(rows, broken)
    bcol = None
    if room.crate:                                   # Max's crate: pushed into place
        bcol = room.crate["solved"] if crate_at is None else crate_at
        surf.append({"y": room.crate["row"] * 8, "x0": bcol * 4, "x1": bcol * 4 + 7,
                     "ceiling_only": False})         # (its top: a surface)
    phases = lift_phases(room)
    seen, todo = set(), []
    for sx, sy in starts:
        first = where(surf, pm.step(room, cleared_start(room, sx, sy, crate_at, broken), 0))
        assert isinstance(first, int), f"start {sx, sy} is not on a surface"
        if first not in seen:
            seen.add(first)
            todo.append(first)
    fm, qm = full_moves(), quick_moves()
    if kick is None:
        kick = any("Z" in r for r in rows)
    km = kick_moves() if kick else []
    done = {f"rsolved{i}": 1, f"rbroke{i}": 1 if broken else 0}   # (the room's challenge done)
    if bcol is not None:
        done["bcol"] = bcol

    def at_phase(st, ph):
        st = replace(st)
        st.ev_y, st.ev_t, st.ev_s, st.e2_y, st.e2_t, st.e2_s = ph
        return st
    step_ph = 4 if room.nlifts == 1 else 8

    while todo:
        node = todo.pop()
        if isinstance(node, str) and node.startswith("door"):
            continue                                  # leads out of this room
        found = set()
        if isinstance(node, str) and node.startswith(LIFT):
            # standing on a lift anywhere along it, at every point of the cycle
            k = int(node[len(LIFT):])
            ev = evs[k - 1]
            for ph in phases[::step_ph]:
                y = ph[0] if k == 1 else ph[3]
                for x in range(ev["x"] - 5, ev["x"] + pm.EV_W, 3):
                    st = at_phase(pm.S(px=x & 0xFF, py=(y - HEIGHT_PX) & 0xFF, grounded=1,
                                       coyote=pm.COYOTE_FR, on_ev=k, room=i,
                                       ftop=(y - HEIGHT_PX) & 0xFF, **done), ph)
                    for sc in qm:
                        found |= play(room, surf, st, sc)
        else:
            t = surf[node]
            for x in range(t["x0"] - 5, t["x1"] + 1, 2):
                base = pm.S(px=x & 0xFF, py=t["y"] - HEIGHT_PX, grounded=1, coyote=pm.COYOTE_FR,
                            room=i, ftop=t["y"] - HEIGHT_PX, **done)
                st0 = at_phase(base, phases[0])
                if where(surf, pm.step(room, st0, 0)) != node:
                    continue                          # not a real standing spot
                if embedded(room, x & 0xFF, t["y"] - HEIGHT_PX):
                    continue                          # (v68: inside a wall - a shut door)
                starts = [st0]
                for v, need in ((pm.WALK_MAX, -8), (pm.NEG_WALK_MAX, 8)):   # room to run up
                    if t["x0"] - 5 <= x + need <= t["x1"]:
                        r = replace(st0)
                        r.vx = v
                        starts.append(r)
                for st in starts:
                    for sc in fm:
                        found |= play(room, surf, st, sc)
                    for sc in km:                     # (Ace in control)
                        found |= play(room, surf, replace(st, act=1), sc)
                near = any(x + 6 >= ev["x"] - NEAR_LIFT and x + 1 <= ev["x"] + pm.EV_W + NEAR_LIFT
                           for ev in evs)
                if near:                              # wait for a lift: other phases
                    for ph in phases[2 * step_ph::2 * step_ph]:
                        for sc in qm:
                            found |= play(room, surf, at_phase(base, ph), sc)
        for n in found:
            if n not in seen:
                seen.add(n)
                todo.append(n)
    for k, t in enumerate(surf):
        t["reachable"] = k in seen
    doors = {n.split("-")[1] for n in seen if isinstance(n, str) and n.startswith("door")}
    lifts = {int(n[len(LIFT):]) for n in seen if isinstance(n, str) and n.startswith(LIFT)}
    return surf, lifts, doors


if __name__ == "__main__":
    bad_any = False
    for i, d in enumerate(ROOMS):
        for h in d["heroes"]:
            surf, lifts, doors = analyze(i, hero=HERO_LETTERS.index(h))
            print(f"room {i} ({d['name']}), {h}")
            for t in surf:
                tag = "ok" if t["reachable"] else (
                    "not reachable (ceiling only, allowed)" if t["ceiling_only"] else "UNREACHABLE")
                print(f"  top y={t['y']:3d}  x {t['x0']:3d}..{t['x1']:3d}  {tag}")
            want = set(range(1, len(d["elevators"]) + 1))
            print("  lifts:", "all reachable" if lifts >= want else f"UNREACHABLE: {sorted(want - lifts)}")
            missing = {d["forward"]} - doors if d["forward"] else set()
            print("  doors:", "all reachable" if not missing else f"UNREACHABLE: {sorted(missing)}")
            bad = [t for t in surf if not t["reachable"] and not t["ceiling_only"]]
            bad_any |= bool(bad) or bool(missing) or not lifts >= want
    sys.exit(1 if bad_any else 0)
