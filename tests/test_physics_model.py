"""The Python movement model (tools/citadel/physics_model.py) must match the
real 6502 code exactly: same joystick input into both, compare every byte
of Jake's and the elevator's state on every frame. The reachability planner
relies on it.
"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "citadel"))
from a8 import Atari as _Atari  # noqa: E402
import physics_model as pm  # noqa: E402
import reach  # noqa: E402
from rooms import ROOMS, START, TEST_START, CAVE_START, JAM_START, HUB_START, OUTSIDE_HUB, HUB, TOG_GAP  # noqa: E402


def Atari(*args, heroes=TEST_START, **kw):
    """The cartridge with the heroes in the test layout (rooms.TEST_START:
    Jake in the first room, Ace and Max where the game starts them), unless
    'heroes' says otherwise (None: just as the game starts)."""
    return _Atari(*args, heroes=heroes, **kw)

FIELDS = ["px_f", "px", "py_f", "py", "vx_l", "vx_h", "vy_l", "vy_h",
          "grounded", "coyote", "jbuf", "held", "prev_up", "dir", "facing",
          "down_held", "ducking", "ev_y", "ev_t", "ev_s", "on_ev", "dead", "dead_t",
          "room", "xfer", "ent_x", "ent_y", "ftop", "act", "swreq",
          "hx0", "hx1", "hx2", "hy0", "hy1", "hy2", "hface0", "hface1", "hface2",
          "e2_y", "e2_t", "e2_s"]
L, R, U, D, K, F = pm.LEFT, pm.RIGHT, pm.UP, pm.DOWN, pm.KEY, pm.FIRE
# the combat block ('cs' in page 6), in order
CFIELDS = ["locked", "d_hp", "d_x", "d_y", "d_wp", "d_flash", "d_boom",
           "e_on", "e_x", "e_y", "e_vx", "e_vy", "e_cd", "s_on", "s_x", "s_y", "s_dir",
           "fprev", "fedge", "hp", "inv", "hhp0", "hhp1", "hhp2"] + [f"rsolved{i}" for i in range(16)] + [
           "aiming", "aim_t", "pend", "upedge", "oof", "bar_d",
           "slam", "slam_t", "wv_l", "wv_r", "wl_on", "wr_on", "wv_y", "wv_t",
           "sn_on", "sn_x", "sn_dir", "sn_boom", "sn_leg", "sn_wait", "kick", "kdir",
           "charge", "cdir", "mback", "mwin", "mprev", "bcol", "bpush"] + [f"rbroke{i}" for i in range(16)] + [
           f"rcoff{i}" for i in range(16)] + [f"hroom{i}" for i in range(3)] + [f"rsnap{i}" for i in range(16)] \
    + [f"{f}{i}" for f in ("hsh", "hlv", "hph", "hst") for i in range(3)] + ["afr", "shf", "shd", "rng",
                                                                     "s2_on", "s2_x", "s2_y", "s2_dir",
                                                                     "jm_hp"] + [f"rjd{i}" for i in range(16)] \
    + [f"rdone{i}" for i in range(16)] + ["pushed"]
LEDGE_D_TOP = 72


def read(a):
    b = a.mem(a.lbl["px_f"], len(FIELDS))
    d = dict(zip(FIELDS, b))
    d.update(zip(CFIELDS, a.mem(a.lbl["cs"], len(CFIELDS))))
    return pm.S(px_f=d["px_f"], px=d["px"], py_f=d["py_f"], py=d["py"],
                vx=d["vx_l"] | d["vx_h"] << 8, vy=d["vy_l"] | d["vy_h"] << 8,
                grounded=d["grounded"], coyote=d["coyote"], jbuf=d["jbuf"],
                held=d["held"], prev_up=d["prev_up"], dir=d["dir"], facing=d["facing"],
                down_held=d["down_held"], ducking=d["ducking"], ev_y=d["ev_y"],
                ev_t=d["ev_t"], ev_s=d["ev_s"], on_ev=d["on_ev"],
                dead=d["dead"], dead_t=d["dead_t"], room=d["room"], xfer=d["xfer"],
                ent_x=d["ent_x"], ent_y=d["ent_y"], ftop=d["ftop"],
                **{k: d[k] for k in FIELDS[FIELDS.index("act"):] + CFIELDS})


def random_inputs(seed, n):
    """Bursts of human-like stick input: hold a direction/jump/duck a while."""
    rng = random.Random(seed)
    out = []
    last_key = -99
    while len(out) < n:
        stick = rng.choice([0, L, R, U, U | L, U | R, R, L, D, D | L, D | R, K,
                            F, F | L, F | R, F | U])
        if stick == K:
            # the space bar: a single press, never within 8 frames of the last
            # one (the OS ignores a key pressed again too soon)
            if len(out) - last_key >= 8:
                last_key = len(out)
                out += [K]
        else:
            out += [stick] * rng.randint(1, 30)
    return out[:n]


class Planner:
    """Steers the model to build an input sequence; the cartridge then gets
    the same inputs. (They only follow the same path if model and cartridge
    really match - which is what these tests check.)"""

    def __init__(self, layout=TEST_START):
        self.room = pm.World.from_rooms(ROOMS)
        self.layout = layout
        self.s = self.room.start(layout)
        for _ in range(30):
            self.s = pm.step(self.room, self.s, 0)
        self.seq = []

    def press(self, stick, n=1):
        for _ in range(n):
            self.s = pm.step(self.room, self.s, stick)
            self.seq.append(stick)

    def until(self, cond, stick=0, limit=2000):
        for _ in range(limit):
            if cond(self.s):
                return
            self.press(stick)
        raise AssertionError("planner: condition never met")

    def onto_step(self):
        self.until(lambda s: s.px <= 58, L)
        self.press(U | L)
        self.until(lambda s: s.grounded, U | L)
        self.press(0, 15)

    def hop(self, top, x0, x1):
        """Find a real move (walk, jump: the reachability checker's set),
        maybe after first walking along the current surface, that ends with
        Jake standing on the surface with top line 'top' between x0..x1,
        alive; play it."""
        room0 = self.s.room

        def on_target(s):
            return (not s.dead and s.grounded and not s.on_ev and (s.py + 20) & 0xFF == top
                    and x0 - 5 <= s.px <= x1 and s.room == room0 and not s.xfer)
        starts = [(self.s, [])]
        for d in (L, R):                     # walk first, then settle
            s, seq = self.s, []
            for n in range(40):
                s = pm.step(self.room, s, d)
                seq.append(d)
                if n % 6 == 5:
                    t, tq = s, list(seq)
                    for _ in range(6):
                        t = pm.step(self.room, t, 0)
                        tq.append(0)
                    if t.grounded and not t.dead and t.py == self.s.py:
                        starts.append((t, tq))
        for s0, pre in starts:
            for script in reach.full_moves():
                s, seq = s0, list(pre)
                done = False
                for frames, stick in script:
                    for _ in range(min(frames, 90)):
                        s = pm.step(self.room, s, stick)
                        seq.append(stick)
                        if s.dead or on_target(s) or s.room != room0:
                            done = True
                            break
                    if done:
                        break
                if on_target(s):
                    t, tq = s, list(seq)
                    for _ in range(12):
                        t = pm.step(self.room, t, 0)
                        tq.append(0)
                    if on_target(t):
                        self.seq += tq
                        self.s = t
                        return
        raise AssertionError(f"planner: no move reaches the surface at {top}")


def lift_ride_inputs():
    """Board the lift from step A as it sinks past, ride it to the bottom and
    up to the top, step onto ledge D, step back on, ride down, then jump up
    through it from below as it comes down again."""
    p = Planner()
    p.onto_step()
    p.until(lambda s: s.px <= 24, L)                 # near step A's left end,
    p.press(0, 15)                                   # but clear of the shaft (x 4..19)
    assert p.s.px + 1 > 19, "planner: standing over the lift shaft"
    p.until(lambda s: s.ev_s == 3 and s.ev_y == 154)  # lift sinking just below
    p.until(lambda s: s.on_ev, L)                    # step off onto it
    p.press(0, 5)
    p.until(lambda s: s.ev_s == 2)                   # ride down, wait, up to the top
    p.until(lambda s: s.px >= 24 and s.grounded and not s.on_ev, R)   # onto ledge D
    p.press(0, 10)
    p.until(lambda s: s.on_ev, L)                    # back onto the lift (still at the top)
    p.press(0, 5)
    p.until(lambda s: s.ev_s == 0)                   # ride all the way down
    p.press(0, 20)
    return p.seq


def squash_inputs():
    """Stand in the corner under the lift while it's up; it comes down and
    squashes him; he reappears at the start; then play on."""
    p = Planner()
    p.until(lambda s: s.ev_s == 1 and s.ev_y < 130)  # lift on its way up
    p.onto_step()
    p.until(lambda s: s.px <= 8 and s.grounded and not s.on_ev, L)
    p.press(0, 5)
    p.until(lambda s: s.dead)                         # wait under it...
    p.until(lambda s: not s.dead)                     # ...squashed, then respawn
    p.press(0, 10)
    return p.seq


def board_lift(p):
    p.onto_step()
    p.until(lambda s: s.px <= 24, L)
    p.press(0, 15)
    p.until(lambda s: s.ev_s == 3 and s.ev_y == 154)
    p.until(lambda s: s.on_ev, L)
    p.press(0, 5)


def straddle_inputs():
    """Ride to the top, stand half on ledge D: the lift sinks away, the
    ledge holds him; it comes back up and picks him up."""
    p = Planner()
    board_lift(p)
    p.until(lambda s: s.ev_s == 2)
    p.until(lambda s: s.px >= 14, R)
    p.press(0, 10)
    assert p.s.px + 1 < 20 and p.s.on_ev, "planner: not straddling"
    p.until(lambda s: s.ev_s == 3)
    p.until(lambda s: s.ev_s == 2)
    p.press(0, 20)
    return p.seq


def crush_inputs():
    """Ride up with his head under ledge D: crushed, remains ride the lift,
    respawn."""
    p = Planner()
    board_lift(p)
    p.until(lambda s: s.ev_s == 1 and s.ev_y < 140)
    p.until(lambda s: s.px >= 14, R)
    p.until(lambda s: s.dead)
    p.until(lambda s: not s.dead)
    p.press(0, 10)
    return p.seq


def ceiling_grace_inputs(target):
    """Ride up with the box's right edge (target - 13) px under ledge D:
    1-2 px is nudged clear, 3 px is crushed (Josh: GRACE)."""
    p = Planner()
    board_lift(p)
    p.until(lambda s: s.ev_s == 1 and s.ev_y < 150)
    p.until(lambda s: s.px >= target, D | R)          # duck-shuffle: exact pixels
    p.press(0, 3)
    assert p.s.px == target and p.s.on_ev
    p.until(lambda s: s.dead or s.ev_s == 2)
    return p.seq, p.s


def lift_grace_inputs(target):
    """Stand on step A with the box's left edge (20 - target - 1) px under the
    shaft as the lift comes down: 1-2 px is brushed aside, 3 px is crushed."""
    p = Planner()
    p.onto_step()
    p.until(lambda s: s.px <= 24, L)
    p.press(0, 15)
    p.until(lambda s: s.ev_s == 2)                    # lift at the top: safe
    p.until(lambda s: s.px <= target, D | L)
    p.press(0, 3)
    assert p.s.px == target and p.s.grounded
    p.until(lambda s: s.dead or s.ev_s == 0)
    return p.seq, p.s


def door_inputs():
    """Through the guard post (drone shot down), the sentry hall (sentry
    knocked over, cracked plates broken), the live floor and the breach
    into room 1, get crushed under its lift (respawn at the door: room 1
    has no challenge, nothing to reset); then (v68, forward only) back
    left: the door he came through is shut - he stays in room 1."""
    p = Planner()
    to_room_1(p)
    assert (p.s.px, p.s.ent_x, p.s.ent_y) == (18, 18, 156)       # in by the door
    p.until(lambda s: s.ev_s == 2)                       # lift up at the top...
    p.until(lambda s: s.px >= 80, R)                     # ...walk in under it
    p.until(lambda s: s.dead, 0)                         # ...and stay there
    p.until(lambda s: not s.dead, 0)
    assert (p.s.room, p.s.px, p.s.py, p.s.xfer) == (1, 18, 156, 0), "respawn where he came in"
    p.press(L, 80)                                       # the way back: shut
    assert (p.s.room, p.s.px) == (1, 3), (p.s.room, p.s.px)
    p.press(0, 10)
    return p.seq


def to_room_2(p):
    """From the start: duck through the tunnel, out of the right door into
    the guard post (room 2)."""
    p.until(lambda s: s.px >= 100, R)                    # up to the tunnel (x 112..135)
    p.until(lambda s: s.px >= 134 or s.room == 2, D | R)
    p.until(lambda s: s.room == 2 and s.xfer == 0, R)


def fight(p, limit=6000):
    """Beat the room's drone with a short look-ahead on the model: every 8
    frames try each move (stand, walk, jump, duck; a shot sideways = fire
    held 4 frames then let go, standing or squatting, either way; a shot up
    = fire held, then the stick pushed up, standing or at the top of a
    jump), score it by what happens over the next 48 frames (never die,
    don't get hit, land hits, stay near the drone), play the best. Proves
    the drone can be beaten with Josh's v20 controls; the cartridge must
    then match."""
    moves = [[stick] * 8 for stick in (0, L, R, U, U | L, U | R, D, D | L, D | R)]
    for stick in (0, L, R, D, D | L, D | R):           # sideways: hold, let go
        moves.append([F | stick] * 4 + [stick] * 4)
    for stick in (0, L, R):          # up (stick 0) or diagonally up (L / R), from the
        moves.append([F, F | U | stick, F | U | stick, F | U | stick] + [stick] * 4)   # ground
        moves.append([U] * 2 + [F, F | U | stick, F | U | stick, F | U | stick] + [stick] * 2)  # jump
    seen = [p.s.d_hp]
    while p.s.d_hp and len(p.seq) < limit:
        best = None
        for mv in moves:
            if (mv[0] & F and p.s.fprev) or p.s.aiming:
                continue
            s, seq = p.s, []
            for st in mv:
                s = pm.step(p.room, s, st)
                seq.append(st)
            t = s
            for _ in range(40):
                t = pm.step(p.room, t, 0)
            score = 0
            if t.dead or s.dead or t.room != p.s.room:
                score -= 10000
            score -= 400 * (p.s.hp - t.hp)
            score += 300 * (p.s.d_hp - t.d_hp)
            score -= abs((s.px + 3) - (s.d_x + 3)) // 4
            if best is None or score > best[0]:
                best = (score, seq, s)
        p.seq += best[1]
        p.s = best[2]
        if p.s.d_hp != seen[-1]:
            seen.append(p.s.d_hp)
    assert p.s.d_hp == 0 and not p.s.dead, "planner: drone not destroyed"
    return seen


def goto_surface(p, top, x0, x1):
    """Get to the surface at 'top' (x0..x1) by hops between the room's
    surfaces: breadth-first over surfaces, each hop found on the model."""
    import copy
    rows = ROOMS[p.s.room]["map"]
    surf = reach.surfaces(rows)
    goal = next(i for i, t in enumerate(surf) if t["y"] == top and t["x0"] <= x0 and t["x1"] >= x1)
    start = reach.where(surf, p.s)
    frontier = [(start, p.s, [])]
    seen = {start}
    while frontier:
        nxt = []
        for here, st, seq in frontier:
            if here == goal:
                p.s, p.seq = st, p.seq + seq
                return
            for i, t in enumerate(surf):
                if i in seen:
                    continue
                q = copy.copy(p)
                q.s, q.seq = st, []
                try:
                    q.hop(t["y"], t["x0"], t["x1"])
                except AssertionError:
                    continue
                seen.add(i)
                nxt.append((i, q.s, seq + q.seq))
        frontier = nxt
    raise AssertionError("planner: couldn't get there")


def clear_guard_post(p):
    """Room 2: beat the drone, then go to the far floor."""
    fight(p)
    p.press(0, 20)
    goto_surface(p, 176, 136, 155)


ROOF_LEFT = (104, 112, 123)       # room 3: the roof left of its cracked plates
ON_CRACKS = 124                   # ...px with both his feet on the plates


def dive(p, up=6, then=0):
    """Jake's melee (Josh, after v34: from a jump only; after v45: jump,
    fire held, then down - Ace's order): jump (up held 'up' frames,
    steering 'then'), fire, then down too, ride it down."""
    p.press(U | then, up)
    p.press(F | then)
    p.press(D | F | then)
    p.until(lambda s: s.slam != 2, then, 120)


def slam_sentry(p):
    """Room 3: wait for the sentry to walk into reach, then jump and dive:
    the strike's shockwave knocks it over. The moment is found on the
    model: the first wait after which the dive gets it and he takes no
    hit."""
    import copy
    for k in range(0, 300, 2):
        q = copy.copy(p)
        q.seq = []
        q.press(0, k)
        dive(q)
        q.press(0, 40)
        if not q.s.sn_on and q.s.hp == p.s.hp and not q.s.dead:
            p.press(0, k)
            dive(p)
            p.press(0, 40)
            return k
    raise AssertionError("planner: no dive gets the sentry")


def clear_sentry_hall(p):
    """Room 3 (Josh, 2026-12-02): dive-slam the sentry over, up the stairs
    to the roof, onto its cracked plates, jump and dive: they break, he
    drops into the chamber; out of the right door into room 4."""
    slam_sentry(p)
    goto_surface(p, *ROOF_LEFT)                      # the roof, left of the cracks
    p.until(lambda s: s.px >= ON_CRACKS, R)          # onto the cracked plates
    p.press(0, 10)
    dive(p, 4)                                       # they give way
    p.until(lambda s: s.grounded and s.py + 20 > 104 and not s.slam, 0, 200)
    goto_surface(p, 176, 140, 150)                   # down to the chamber's floor
    p.until(lambda s: s.room == 4 and s.xfer == 0, R)


LIVE_EDGE = {R: 44, L: 112}      # room 4: where Ace stands to hop the live floor


def hop_live_floor(p, d):
    """Room 4 (Josh, 2026-12-03): Ace (switched to, if need be) walks to
    the live floor's edge, jumps, fire + the way to go in the air, and hops
    over it as he lands."""
    while p.s.act != 1:
        p.press(0, 2)                                # (the stick acts a frame late,
        p.press(K)                                   # the space bar at once: settle first)
        p.until(lambda s: not s.xfer and not s.shf and s.grounded, 0)
    x = LIVE_EDGE[d]
    if p.s.px != x:
        way = R if p.s.px < x else L
        p.until(lambda s: abs(s.px - x) <= 3, way)
        p.until(lambda s: s.vx == 0, 0)
        while p.s.px != x:                           # (a frame's nudge at a time)
            p.press(R if p.s.px < x else L)
            p.until(lambda s: s.vx == 0, 0)
    p.press(U, 4)                                    # jump...
    p.press(F | d, 2)                                # ...arm the hop
    p.until(lambda s: s.kick == 2, 0, 100)           # lands: off he goes
    p.until(lambda s: s.kick == 0, 0, 100)           # ...and lands again
    assert not p.s.dead and p.s.grounded
    assert (p.s.px >= 111) if d == R else (p.s.px + 6 <= 55), p.s.px


def cross_live_floor(p):
    """Room 4, from the left door: hop the live floor, into room 5."""
    hop_live_floor(p, R)
    p.until(lambda s: s.room == 5 and s.xfer == 0, R)


def switch(p):
    """Space: the shield forms (play paused), the next hero takes over;
    till play goes on, and a few frames more."""
    p.press(K)
    p.until(lambda s: not s.shf and not s.xfer, 0)
    p.press(0, 3)


def take_over(p, k):
    """Switch heroes (space) until hero k (0 Jake, 1 Ace, 2 Max) is in control."""
    while p.s.act != k:
        p.press(0, 2)                                # (settle: see hop_live_floor)
        p.press(K)
        p.until(lambda s: not s.xfer and not s.shf and s.grounded, 0)


def jammer_fight(p):
    """(v66) The jammer room, J's layout: Max takes over, charges the sentry
    over (again till it's down), the machine's shield goes DOOR_DELAY later,
    then he stands under the machine shooting up till it's destroyed.
    Returns the frames at which the sentry fell and the shield went."""
    take_over(p, 2)
    for _ in range(6):
        if not p.s.sn_on:
            break
        p.until(lambda s: not s.sn_on or ((s.sn_x - s.px) & 0xFF) < 36, R, 300)
        if p.s.sn_on:
            charge(p, R)
    assert not p.s.sn_on, "the sentry still stands"
    fell = len(p.seq)
    p.until(lambda s: not s.locked, 0, 200)
    opened = len(p.seq)
    for _ in range(40):                          # under it, shooting up
        if not p.s.jm_hp:
            break
        p.until(lambda s: s.px <= 62 and not s.dead and s.grounded, L, 200)
        p.until(lambda s: s.px >= 68 or s.dead, R, 20)       # (facing right: the shot
                                                             #  from px + 6, under it)
        p.press(0, 2)
        p.press(F, 3)
        p.press(F | U, 4)
        p.press(F, 20)
        p.press(0, 4)
    return fell, opened


def charge(p, d):
    """Max's shoulder charge (Josh, 2026-12-03): fire held, the stick back
    then forward (the way d); ride it out."""
    back = L if d == R else R
    p.press(0, 2)
    p.press(F)
    p.press(F | back, 2)
    p.press(F | d)
    assert p.s.charge, "no charge"
    p.until(lambda s: not s.charge, F, 60)
    p.press(0, 2)


def push_crate(p, d, col):
    """Max's power push: walk up to the crate, then fire + towards it until
    its left column is 'col'."""
    p.until(lambda s: s.vx == 0 and s.grounded, d, 200)  # pressed against it
    p.press(0, 2)
    p.press(F)
    p.until(lambda s: s.bcol == col, F | d, 400)
    p.press(0, 4)


def cross_breach(p):
    """Room 5, from the left door: Max charges through the cracked wall,
    pushes the crate under the window, climbs it, and through; out of the
    right door into room 1."""
    take_over(p, 2)
    charge(p, R)
    assert p.s.rbroke5, "the wall stands"
    push_crate(p, R, ROOMS[5]["crate"]["solved"])
    p.press(U | R, 10)                               # onto the crate
    p.until(lambda s: s.grounded, R, 60)
    p.press(0, 6)
    assert p.s.py + 20 == 160, p.s.py
    p.press(U | R, 14)                               # up to the window's sill
    p.until(lambda s: s.grounded, R, 60)
    assert p.s.py + 20 == 144, p.s.py
    p.until(lambda s: s.room == 1 and s.xfer == 0, R, 400)


_TO_ROOM_1 = {}
_TO_ROOM_4 = {}


def to_room_4(p):
    """From the start, through the guard post and the sentry hall into room
    4, the live floor (planned once, then reused)."""
    if not p.seq and "done" in _TO_ROOM_4:
        p.seq, p.s = list(_TO_ROOM_4["done"][0]), _TO_ROOM_4["done"][1]
        return
    fresh = not p.seq
    to_room_2(p)
    clear_guard_post(p)
    p.until(lambda s: s.room == 3 and s.xfer == 0, R)
    clear_sentry_hall(p)
    if fresh:
        _TO_ROOM_4["done"] = (list(p.seq), p.s)


def to_room_1(p):
    """From the start, through the guard post, the sentry hall and (Ace
    hopping it) the live floor into room 1 (planned once,
    then reused: the planning takes a while)."""
    if not p.seq and "done" in _TO_ROOM_1:
        p.seq, p.s = list(_TO_ROOM_1["done"][0]), _TO_ROOM_1["done"][1]
        return
    fresh = not p.seq
    to_room_4(p)
    cross_live_floor(p)
    cross_breach(p)
    if fresh:
        _TO_ROOM_1["done"] = (list(p.seq), p.s)


def grace_under_walkway_inputs():
    """Josh's v14 case: standing between room 1's lift and the low walkway
    (step G), 2 px under the lift as it comes down. The nudge away from the
    lift would put his head in the walkway, so he squats instead."""
    p = Planner()
    to_room_1(p)
    p.until(lambda s: s.ev_s == 2)                    # lift waiting at the top
    p.until(lambda s: s.px >= 89 and s.vx == 0, R)    # pinned against step G
    p.press(0, 3)
    assert p.s.px == 89 and not p.s.ducking
    p.until(lambda s: s.dead or (s.ev_s == 0 and s.ev_y == 176))
    p.press(0, 5)
    return p.seq, p.s


def fall_inputs():
    """Room 1: ride the lift up to ledge E and walk off its left end - a
    112 px drop to the floor (more than half the playfield) kills; respawn
    at the door."""
    p = Planner()
    to_room_1(p)
    p.until(lambda s: s.ev_s == 3 and s.ev_y >= 120)  # lift coming down: set off
    p.until(lambda s: s.px >= 60, R)
    p.until(lambda s: s.ev_s == 0, 0)                 # it's down: step on
    p.until(lambda s: s.on_ev and s.px >= 78, R)
    p.press(0, 10)
    p.until(lambda s: s.ev_s == 2)                    # at the top, level with ledge E
    p.until(lambda s: not s.grounded, L)              # off ledge E's left end
    p.until(lambda s: s.grounded or s.dead)
    died, landed_y = p.s.dead, p.s.py
    p.until(lambda s: not s.dead)
    p.press(0, 5)
    return p.seq, died, landed_y, p.s


def switching_inputs():
    """All three in the first room: space bar Jake -> Ace -> Max -> Jake,
    each moving a little; a switch refused in the corner under the lift;
    then Jake through the door alone, and Ace back in the first room."""
    p = Planner(CAVE_START)
    log = []
    switch(p)
    log.append((p.s.act, p.s.px))                       # Ace, where he waited
    p.press(L, 20)                                       # Ace walks left
    p.press(0, 8)
    ace_x = p.s.px
    switch(p)
    log.append((p.s.act, p.s.px, p.s.hx1))               # Max; Ace waits where he stopped
    switch(p)
    log.append((p.s.act, p.s.px))                        # Jake again
    # under the lift's shaft a switch is refused
    p.onto_step()
    p.until(lambda s: s.ev_s == 1 and s.ev_y < 130)
    p.until(lambda s: s.px <= 8 and s.grounded, L)
    p.press(0, 5)
    p.press(K)
    p.press(0, 9)
    log.append(p.s.act)
    # walk back right and through the door: alone (v55) - the others stay
    p.until(lambda s: s.px >= 60, R)
    p.until(lambda s: s.px >= 100, R)
    p.until(lambda s: s.px >= 134 or s.room == 2, D | R)
    p.until(lambda s: s.room == 2 and s.xfer == 0, R)
    log.append((p.s.px, p.s.hx1, p.s.hx2, p.s.hroom0, p.s.hroom1, p.s.hroom2))
    p.press(0, 3)
    switch(p)                                            # Ace takes over: back in room 0
    log.append((p.s.act, p.s.px, p.s.room))
    return p.seq, log, ace_x


# all three in the sentry hall, lined up by its left door as they arrived
# up to v54 (Jake, then Ace, then Max): for Ace's and Max's moves on its sentry
SENTRY_START = [(3, 18, 156), (3, 9, 156), (3, 0, 156)]


def three_places_inputs():
    """v55/v56 (Josh): the game's start - Jake in the guard post, Ace by the
    live floor, Max in the breach room. Space: a shield forms round the
    hero in control (play paused), then the next takes over, in his room,
    where he was left. A room left behind keeps only its lifts, door and
    which enemies are left: coming back, its drone is put back on its path,
    away from him; his shield dissolves meanwhile."""
    p = Planner(START)
    log = {}
    p.press(0, 40)                                       # the drone flies its path
    p.press(R, 6)
    p.until(lambda s: s.vx == 0 and s.grounded and not s.oof and not s.stall)
    p.press(0, 2)
    log["jake"] = p.s.px
    p.press(K)                                           # the shield forms...
    log["forming"] = (p.s.act, p.s.shf, p.s.xfer)
    p.until(lambda s: not s.shf, 0)                      # ...-> Ace, in room 4
    log["ace"] = (p.s.act, p.s.room, p.s.px, p.s.py, p.s.xfer, p.s.rsnap2,
                  p.s.hph0, p.s.hst0, p.s.hsh0)
    log["kept2"] = p.s.snap[2]
    p.until(lambda s: not s.xfer)
    p.press(R, 8)                                        # Ace walks a little
    p.until(lambda s: s.vx == 0)
    p.press(0, 2)
    log["ace_x"] = p.s.px
    p.press(K)                                           # -> Max, in room 5
    p.until(lambda s: not s.shf and not s.xfer)
    log["max"] = (p.s.act, p.s.room, p.s.px, p.s.rsnap2, p.s.rsnap4)
    p.press(R, 6)
    p.until(lambda s: s.vx == 0)
    p.press(0, 2)
    p.press(K)                                           # -> Jake, back in room 2
    p.until(lambda s: not s.shf and not s.xfer)
    log["back"] = (p.s.act, p.s.room, p.s.px, p.s.rsnap2, p.s.rsnap4, p.s.rsnap5,
                   p.s.shd, p.s.hph0)
    log["now2"] = tuple(getattr(p.s, f) for f in pm.SNAP)
    log["drone"] = (p.s.d_x, p.s.d_y, p.s.d_wp)
    p.press(0, 60)                                       # and the drone flies on
    p.press(0, 2)
    p.press(K)                                           # -> Ace, where he was left
    p.until(lambda s: not s.shf and not s.xfer)
    log["ace2"] = (p.s.act, p.s.room, p.s.px)
    p.press(0, 30)
    return p.seq, log


def away_inputs(seconds):
    """Jake switches away (shielded) and Ace waits out 'seconds' of play in
    the live floor's room."""
    p = Planner(START)
    p.press(0, 2)
    p.press(K)
    p.until(lambda s: not s.shf and not s.xfer, 0)
    p.press(0, seconds * 60)
    return p


def lift_b_inputs():
    """Room 1's second lift: past lift A while it's up, onto lift B at the
    floor, ride it up to ledge H and step off; then wait under lift B on
    the floor and get crushed by it."""
    p = Planner()
    to_room_1(p)
    p.until(lambda s: s.ev_s == 2)                    # lift A waiting at the top
    p.until(lambda s: s.px >= 108, R)                 # past it
    p.press(0, 10)
    p.until(lambda s: s.e2_s == 2)                    # lift B up: cross its shaft
    p.until(lambda s: s.px >= 148, R)                 # (squatting under step G)
    p.press(0, 10)
    p.until(lambda s: s.e2_s == 0, 0)                 # it's down: step on from the right
    p.until(lambda s: s.on_ev == 2, L)
    p.press(0, 5)
    rode = p.s.on_ev
    p.until(lambda s: s.e2_s == 2)                    # at the top, level with ledge H
    p.until(lambda s: s.px <= 120, L)                 # onto ledge H
    p.press(0, 10)
    on_h = (p.s.py, p.s.on_ev, p.s.dead)
    return p.seq, rode, on_h


def lift_b_squash_inputs():
    p = Planner()
    to_room_1(p)
    p.until(lambda s: s.ev_s == 2)
    p.until(lambda s: s.px >= 108, R)
    p.until(lambda s: s.e2_s == 2)                    # lift B up at the top
    p.until(lambda s: s.px >= 136, R)                 # under it
    p.press(0, 2)
    p.until(lambda s: s.dead, 0)
    p.until(lambda s: not s.dead, 0)
    p.press(0, 5)
    return p.seq, p.s


def guard_post_inputs():
    """Room 2: beat the drone (planned with look-ahead), cross to the far
    floor, out through the opened door."""
    p = Planner()
    to_room_2(p)
    locked_before = p.s.locked
    hp = fight(p)
    after = (p.s.locked, p.s.rsolved2, p.s.d_boom > 0, p.s.bar_d > 0)
    p.until(lambda s: not s.locked, 0)          # (the door opens 1.25 s later)
    p.press(0, 20)
    goto_surface(p, 176, 136, 155)
    p.until(lambda s: s.room == 3 and s.xfer == 0, R)
    return p.seq, locked_before, hp, after


def perch_inputs():
    """Room 2: climb to the perch and just stand there: the drone gets him
    (Josh, v19: the perch mustn't be a safe spot). Two hits, then he's
    zapped; he comes back at the door with both hits again. (v69: energy
    8, a hit 2: four hits.)"""
    p = Planner()
    to_room_2(p)
    goto_surface(p, 80, 84, 99)
    hps = [p.s.hp]
    for _ in range(3000):
        p.press(0)
        if p.s.hp != hps[-1] and not p.s.dead:
            hps.append(p.s.hp)
        if p.s.dead:
            hps.append("dead")
            break
    p.until(lambda s: not s.dead)
    p.press(0, 5)
    return p.seq, hps, p.s


class ModelMatchesCartridge(unittest.TestCase):
    def check(self, inputs, label, layout=TEST_START):
        a = Atari(heroes=layout)
        try:
            for i, f in enumerate(FIELDS):
                self.assertEqual(a.lbl[f], a.lbl["px_f"] + i, f"zero-page order changed: {f}")
            for i, f in enumerate(CFIELDS):
                if not f.startswith(("rsolved", "rbroke", "rcoff", "hroom", "rsnap", "hsh", "hlv", "hph", "hst", "rjd", "rdone")):
                    self.assertEqual(a.lbl[f], a.lbl["cs"] + i, f"combat block order changed: {f}")
            room = pm.World.from_rooms(ROOMS)
            a.run(30)
            model = read(a)
            prev = 0                 # the game acts on the stick one frame late,
            for i, stick in enumerate(inputs):   # on the space bar at once
                a.run(1, left=bool(stick & L), right=bool(stick & R), up=bool(stick & U),
                      down=bool(stick & D), fire=bool(stick & F), key=" " if stick & K else None)
                model = pm.step(room, model, (prev & ~K) | (stick & K))
                prev = stick
                real = read(a)
                self.assertEqual(model, real, f"{label}, frame {i}")
            return real
        finally:
            a.close()

    def test_random_play_1(self):
        self.check(random_inputs(1, 1500), "seed 1")

    def test_random_play_2(self):
        self.check(random_inputs(2, 1500), "seed 2")

    def test_random_play_3(self):
        self.check(random_inputs(3, 1500), "seed 3")

    def test_planned_lift_ride(self):
        self.check(lift_ride_inputs(), "lift ride")

    def test_planned_squash_and_respawn(self):
        self.check(squash_inputs() + random_inputs(4, 600), "squash + seed 4")

    def test_planned_straddle_ledge(self):
        self.check(straddle_inputs(), "straddle")

    def test_planned_crush_against_ledge(self):
        self.check(crush_inputs() + random_inputs(6, 300), "crush + seed 6")

    def test_planned_doors_and_respawn_in_room_1(self):
        self.check(door_inputs() + random_inputs(7, 600), "doors + seed 7")

    def test_grace_nudge_squats_under_a_low_walkway(self):
        seq, end = grace_under_walkway_inputs()
        self.assertEqual((end.dead, end.px, end.ducking), (0, 91, 1))   # alive, squatting
        self.check(seq, "grace under step G")

    def test_long_fall_kills(self):
        seq, died, landed_y, end = fall_inputs()
        self.assertEqual((died, landed_y), (1, 156))      # 112 px from ledge E (py 44)
        self.assertEqual((end.room, end.px, end.py), (1, 18, 156))  # back where he came in
        self.check(seq, "fall from ledge E")

    def test_fall_limit_is_90_lines_from_the_peak(self):
        # model only (the planned runs above prove the model is the cartridge)
        w = pm.World.from_rooms(ROOMS)
        def jump_off(px, py, stick, on_ev=0, ev=(176, 0, 45), up=True, push=40):
            s = pm.S(px=px, py=py, grounded=1, coyote=5, on_ev=on_ev, room=1, ftop=py,
                     ev_y=ev[0], ev_s=ev[1], ev_t=ev[2])
            top = s.py
            for i in range(200):
                s = pm.step(w, s, (U if up and i < 40 else 0) | (stick if i < push else 0))
                top = min(top, s.py)
                if s.dead or (i > 3 and s.grounded and not s.on_ev):
                    return s.py - top, s.dead
        # full jump from ledge F (top 112) to the floor: 93 lines from the peak
        self.assertEqual(jump_off(106, 92, L), (93, 1))
        # stepping off room 1's lift at the top (64) onto step G (152): 88
        self.assertEqual(jump_off(86, 44, R, on_ev=1, ev=(64, 2, 80), up=False, push=6), (88, 0))

    def test_switching_heroes_and_going_through_doors_alone(self):
        seq, log, ace_x = switching_inputs()
        self.assertEqual(log[0], (1, 60))                 # Ace took over where he waited
        self.assertEqual(log[1], (2, 84, ace_x))          # Max; Ace waits where he stopped
        self.assertEqual(log[2], (0, 100))                # Jake back where he was
        self.assertEqual(log[3], 0)                       # refused under the shaft
        self.assertEqual(log[4], (18, ace_x, 84, 2, 0, 0))   # Jake alone in room 2
        self.assertEqual(log[5], (1, ace_x, 0))           # Ace: back in room 0, where he was
        self.check(seq, "switching", CAVE_START)

    def test_the_game_starts_each_hero_in_his_own_room(self):
        a = _Atari()                                     # just as the game starts
        try:
            for _ in range(100):                         # (power-on: till the game
                if a.peek("frames"):                     #  runs - v63's bigger copy
                    break                                #  at power-on: a frame more)
                a.run(1)
            a.run(1)
            self.assertEqual((a.peek("room"), a.peek("act"), a.peek("px"), a.peek("py")), (2, 0, 18, 156))
            self.assertEqual(list(a.peek("hroom", 3)), [r for r, _, _ in START])
            self.assertEqual(list(a.peek("hx0", 6)), [x for _, x, _ in START] + [y for _, _, y in START])
            self.assertEqual(list(a.peek("rsnap", 8)), [0] * 8)
        finally:
            a.close()

    def test_three_heroes_three_places(self):
        seq, log = three_places_inputs()
        ace0, max0 = START[1], START[2]
        self.assertEqual(log["forming"], (0, pm.FORM_FR, 0))    # shield first, play paused
        self.assertEqual(log["ace"], (1, 4, ace0[1], ace0[2], 6, 1, 1, pm.SHIELD_S, 2))
        self.assertEqual(log["max"], (2, 5, max0[1], 1, 1))     # Max in room 5; 2 and 4 kept
        self.assertEqual(log["back"], (0, 2, log["jake"], 0, 1, 1, pm.DISSOLVE_FR, 0))
        self.assertEqual(log["now2"], log["kept2"])      # the guard post's door, lifts, drone's hits
        d_x, d_y, d_wp = log["drone"]                    # its drone put back on its path,
        path = ROOMS[2]["drone"]["path"]                 # well away from him
        self.assertIn((d_x, d_y), path)
        self.assertGreaterEqual(abs(d_x - (log["jake"] + 3)), pm.FOE_GAP)
        self.assertEqual(path[d_wp], path[(path.index((d_x, d_y)) + 1) % len(path)])
        self.assertEqual(log["ace2"], (1, 4, log["ace_x"]))
        self.check(seq, "three places", START)

    def test_a_shield_runs_out_then_he_dies_away(self):
        """Away, Jake's shield holds SHIELD_S seconds, then a hit; EXPOSE_S
        seconds later he dies: a life fewer, back at his room's entrance -
        and (v58, Josh) another life every LOSS_S seconds till switched to."""
        p = away_inputs(pm.SHIELD_S - 1)
        self.assertEqual((p.s.hph0, p.s.hst0, p.s.hhp0), (1, 1, pm.HERO_HP))
        p.press(0, 60)
        self.assertEqual((p.s.hph0, p.s.hst0, p.s.hhp0), (2, pm.EXPOSE_S, pm.HERO_HP - pm.HIT_E))
        p.press(0, pm.EXPOSE_S * 60)
        self.assertEqual((p.s.hph0, p.s.hst0, p.s.hhp0, p.s.hlv0, p.s.hx0, p.s.rsnap2),
                         (2, pm.LOSS_S, pm.HERO_HP, pm.LIVES - 1, 18, 0))
        p.press(0, pm.LOSS_S * 60)                       # still not switched to
        self.assertEqual((p.s.hph0, p.s.hst0, p.s.hlv0), (2, pm.LOSS_S, pm.LIVES - 2))
        p.press(0, 2)
        p.press(K)                                       # Max next; then Jake, as new
        p.until(lambda s: not s.shf and not s.xfer, 0)
        p.press(0, 2)
        p.press(K)
        p.until(lambda s: s.act == 0 and not s.xfer, 0)
        self.assertEqual((p.s.room, p.s.px, p.s.hp, p.s.shd, p.s.hph0), (2, 18, pm.HERO_HP, 0, 0))
        self.check(p.seq + [0] * 20, "a shield runs out")

    def test_no_shields_left_switches_at_once_exposed_twice_as_long(self):
        """With no shields left, space switches at once (no shield forms) and
        the hero left is exposed for twice EXPOSE_S, then dies."""
        p = Planner(START)
        for _ in range(9):                               # 3 rounds: every shield used
            p.press(0, 2)
            p.press(K)
            p.until(lambda s: not s.shf and not s.xfer, 0)
        self.assertEqual((p.s.act, p.s.hsh0, p.s.hsh1, p.s.hsh2), (0, 0, 0, 0))
        p.press(0, 2)
        p.press(K)
        self.assertEqual((p.s.act, p.s.shf, p.s.hph0, p.s.hst0), (1, 0, 2, pm.EXPOSE_S * 2))
        p.until(lambda s: not s.xfer, 0)
        p.press(0, pm.EXPOSE_S * 2 * 60 + 60)
        self.assertEqual((p.s.hph0, p.s.hlv0), (2, pm.LIVES - 1))   # (exposed again:
        self.assertIn(p.s.hst0, (pm.LOSS_S, pm.LOSS_S - 1))         #  the next life)
        self.check(p.seq, "no shields left")

    def test_switched_back_his_shield_takes_no_hits_while_it_dissolves(self):
        """The model's rule: HeroHit does nothing while shd counts down."""
        s = pm.S(hp=pm.HERO_HP, shd=5)
        pm._hero_hit(s)
        self.assertEqual((s.hp, s.oof, s.dead), (pm.HERO_HP, 0, 0))
        s.shd = 0
        pm._hero_hit(s)
        self.assertEqual((s.hp, s.oof), (pm.HERO_HP - pm.HIT_E, 1))   # (v69: energy)

    def test_second_lift_ride_to_ledge_h(self):
        seq, rode, on_h = lift_b_inputs()
        self.assertEqual(rode, 2)                         # on lift B
        self.assertEqual(on_h, (12, 0, 0))                # standing on ledge H (top 32)
        self.check(seq + random_inputs(8, 400), "lift B + seed 8")

    def test_second_lift_crushes(self):
        seq, end = lift_b_squash_inputs()
        self.assertEqual((end.room, end.px, end.dead), (1, 18, 0))   # crushed, respawned
        self.check(seq, "lift B squash")

    def test_guard_post_shoot_the_drone_open_the_door(self):
        seq, locked_before, hp, after = guard_post_inputs()
        self.assertEqual(locked_before, 1)                 # door barred while it flies
        self.assertEqual(hp, [3, 2, 1, 0])                 # three hits
        self.assertEqual(after, (1, 1, True, True))        # room done, exploding; barrier
                                                           # still up a moment (Josh, v25)
        self.check(seq, "guard post")

    def test_guard_post_perch_is_not_safe(self):
        seq, hps, end = perch_inputs()
        self.assertEqual(hps, [8, 6, 4, 2, "dead"])        # (v69) four hits, then zapped
        self.assertEqual((end.room, end.px, end.py, end.hp), (2, 18, 156, pm.HERO_HP))
        self.check(seq + random_inputs(9, 300), "perch + seed 9")

    def test_aim_and_shoot_controls(self):
        """Josh, v20: fire held = arm out, planted (the stick only turns
        him), no jumping; let go = the shot leaves the fist (never before
        the arm has been out 4 frames); fire held + stick up = a shot
        straight up, no jump."""
        p = Planner()
        to_room_2(p)
        p.press(0, 10)
        x0 = p.s.px
        p.press(F, 2)
        p.press(F | R, 20)                       # walk while aiming: planted
        self.assertEqual((p.s.aiming, p.s.px, p.s.facing, p.s.s_on), (1, x0, 0, 0))
        p.press(F | L, 3)                        # ...the stick turns him
        self.assertEqual((p.s.px, p.s.facing), (x0, 1))
        p.press(0)                               # let go: out of the left fist
        self.assertEqual((p.s.aiming, p.s.s_on, p.s.s_dir), (0, 1, 0xFF))
        self.assertEqual((p.s.s_x, p.s.s_y), (x0 - 4, p.s.py + 7))
        p.press(0, 60)
        p.press(F)                               # a quick tap: the arm still shows
        p.press(0)
        self.assertEqual((p.s.aiming, p.s.s_on), (1, 0))
        p.press(0, 2)
        self.assertEqual((p.s.aiming, p.s.s_on), (0, 1))
        p.press(0, 60)
        y0 = p.s.py
        p.press(F, 3)
        p.press(F | U, 3)                        # fire held, pushed up: up (on the 3rd
        self.assertEqual((p.s.s_on, p.s.s_dir, p.s.aiming), (1, 2, 3))   # frame), no jump
        p.press(F | U, 20)
        self.assertEqual((p.s.py, p.s.grounded), (y0, 1))
        ups = 0                                  # Josh, v21: fire still held, each
        for _ in range(4):                       # new push up shoots up again,
            p.press(F, 50)                       # never a jump
            p.press(F | U, 3)
            ups += p.s.s_dir == 2 and p.s.s_y == ((p.s.py - 4) & 0xFF)
            p.press(F | U, 8)
            self.assertEqual((p.s.py, p.s.grounded), (y0, 1))
        self.assertEqual(ups, 4)
        p.press(0)                               # letting go: arm down, no shot
        self.assertEqual(p.s.aiming, 0)
        p.press(0, 50)
        self.assertEqual(p.s.s_on, 0)
        p.press(0, 60)
        p.press(F, 4)                            # a shot sideways...
        p.press(0)
        self.assertEqual((p.s.s_on, p.s.s_dir), (1, 0xFF))
        p.press(F)
        p.press(F | U, 3)                        # ...and up while it still flies: a
        self.assertEqual((p.s.s_on, p.s.s2_on, p.s.s2_dir, p.s.aiming),   # second at
                         (1, 1, 2, 3))                                     # once (v63)
        p.press(F, 2)
        p.press(F | U)                           # a third: both fly - it waits...
        self.assertEqual(p.s.aiming, 2)
        for _ in range(80):                      # ...and goes once one is gone
            p.press(F | U)
            if p.s.aiming == 3:
                break
        self.assertEqual((p.s.s_on, p.s.s2_on, p.s.aiming), (1, 1, 3))
        p.press(0, 60)
        p.press(U, 3)                            # fire free again: up jumps
        self.assertLess(p.s.py, y0)
        self.check(p.seq + random_inputs(11, 400), "aim controls + seed 11")

    def test_diagonal_shots(self):
        """Josh, after v29: fire held + stick pushed up-right / up-left = a
        shot diagonally up that way (2 across, 2 up a frame) from the fist
        up by his face; the side may arrive a frame or two after the up."""
        p = Planner()
        to_room_2(p)
        p.press(0, 10)
        x, y = p.s.px, p.s.py
        p.press(F, 2)
        p.press(F | U | R, 3)                    # up-right together
        self.assertEqual((p.s.s_on, p.s.s_dir, p.s.aiming, p.s.facing), (1, 3, 4, 0))
        self.assertEqual((p.s.s_x, p.s.s_y), (x + 10, y))
        p.press(F | U | R)
        self.assertEqual((p.s.s_x, p.s.s_y), (x + 12, y - 2))   # flying up-right
        self.assertEqual((p.s.py, p.s.px), (y, x))               # no jump, planted
        p.press(0, 80)
        p.press(F, 2)
        p.press(F | U)                           # up first...
        p.press(F | U | L, 2)                    # ...the left side a frame late
        self.assertEqual((p.s.s_dir, p.s.facing), (4, 1))
        self.assertEqual((p.s.s_x, p.s.s_y), (x - 4, y))
        p.press(F | U | L, 2)
        self.assertEqual((p.s.s_x, p.s.s_y), (x - 8, y - 4))
        p.press(0, 80)
        p.press(F, 2)
        p.press(F | U, 3)                        # straight up still straight up
        self.assertEqual(p.s.s_dir, 2)
        self.check(p.seq + random_inputs(13, 300), "diagonal shots + seed 13")

    def test_dive_slam_sentry_and_cracked_plates(self):
        """Josh, 2026-12-02 / after v34: Jake's melee comes only from a jump
        (down + fire in the air: a dive). In the sentry hall: shots bounce
        off the armoured sentry; touching it hurts; a dive's strike sends a
        shockwave along the floor that knocks it over; on the roof, a dive
        onto the cracked plates breaks them (no wave) and he drops in."""
        p = Planner()
        to_room_2(p)
        clear_guard_post(p)
        p.until(lambda s: s.room == 3 and s.xfer == 0, R)
        self.assertEqual((p.s.sn_on, p.s.rbroke3), (1, 0))
        p.press(F, 4)                                     # a shot at it...
        p.press(0)
        self.assertEqual(p.s.s_on, 1)
        p.until(lambda s: not s.s_on)
        self.assertEqual(p.s.sn_on, 1)                    # ...bounces off its armour
        hp = p.s.hp
        p.until(lambda s: s.hp < hp or s.dead, R, 400)    # walk into it: hurts
        self.assertEqual(p.s.hp, hp - pm.HIT_E)
        p.until(lambda s: s.px <= 18, L)                  # back off
        p.until(lambda s: not s.inv, 0)
        p.press(D | F)                                    # on the ground: no dive
        p.press(0, 5)                                     # (an ordinary shot)
        self.assertEqual((p.s.slam, p.s.ducking), (0, 0))
        p.until(lambda s: s.px >= 30, R)                  # (a step in: the wave's reach
        p.press(0, 10)                                    # is 36 px; the sentry keeps
        p.until(lambda s: s.sn_dir == 0xFF and s.sn_x < 64)   # its distance from the door)
        p.press(U, 6)
        p.press(F)                                        # in the air: fire, then
        p.press(D | F)                                    # down - the dive
        self.assertEqual((p.s.slam, p.s.vy), (2, pm.MAX_FALL))
        p.until(lambda s: s.slam == 1, 0, 60)             # the strike as he lands
        self.assertEqual((p.s.wv_t, p.s.wl_on, p.s.wr_on), (pm.WAVE_T_DIVE - 1, 1, 1))
        self.assertEqual(p.s.wv_l % 2, 0)
        x = p.s.px
        p.press(L, 6)
        self.assertEqual(p.s.px, x)                       # planted while it lasts
        p.until(lambda s: not s.sn_on, 0, 30)             # knocked over
        self.assertEqual((p.s.rsolved3, p.s.sn_boom > 0), (1, True))
        p.until(lambda s: not s.slam, 0)
        goto_surface(p, *ROOF_LEFT)                       # the roof
        p.until(lambda s: s.px >= ON_CRACKS, R)
        p.press(0, 10)
        self.assertEqual(p.s.rbroke3, 0)
        p.press(U, 4)
        p.press(D | F)
        p.until(lambda s: s.slam != 2, 0, 60)
        self.assertEqual((p.s.rbroke3, p.s.wv_t), (1, 0))  # the plates give way, no wave
        p.until(lambda s: s.grounded and not s.slam, 0, 100)
        self.assertGreater(p.s.py, 84)                    # he dropped in
        self.check(p.seq + random_inputs(14, 300), "dive slam + seed 14")

    def test_diving_onto_the_sentry_knocks_it_over(self):
        """Josh, after v34: diving onto a sentry doesn't hurt - it knocks it
        over; jumping onto it without the dive hurts."""
        p = Planner()
        to_room_2(p)
        clear_guard_post(p)
        p.until(lambda s: s.room == 3 and s.xfer == 0, R)
        import copy
        for k, j in ((k, j) for k in range(0, 400, 2) for j in (12, 8, 16)):
            q = copy.copy(p)                              # a plain jump onto it: hurts
            q.seq = []                                    # (v39: it stops and turns
            q.press(0, k)                                 # mid-stretch - a few jumps)
            q.press(U | R, j)
            q.until(lambda s: s.grounded or s.hp < p.s.hp, R, 60)
            if q.s.hp < p.s.hp:
                break
        self.assertLess(q.s.hp, p.s.hp)
        for k in range(0, 200, 2):                        # the same, diving: knocks it over
            q = copy.copy(p)
            q.seq = []
            q.press(0, k)
            q.press(U | R, 10)
            q.press(D | F | R)
            q.press(R, 30)
            if not q.s.sn_on and q.s.wv_t == 0 and q.s.slam != 2:
                break
        self.assertEqual((q.s.sn_on, q.s.hp), (0, p.s.hp))
        self.check(p.seq + q.seq, "dive onto the sentry")

    def test_live_floor_fries(self):
        """Josh, 2026-12-03: room 4's live floor - walking onto it kills
        (the energy door's death: all his hits gone); he comes back at the
        door."""
        p = Planner()
        to_room_4(p)
        self.assertEqual(p.s.act, 0)
        p.until(lambda s: s.dead, R, 200)
        self.assertEqual((p.s.hp, p.s.room), (0, 4))
        self.assertTrue(p.s.px + 6 >= 56 and p.s.grounded)  # on the live strip
        p.until(lambda s: not s.dead, 0)
        self.assertEqual((p.s.px, p.s.py), (18, 156))       # back at the door
        self.check(p.seq + random_inputs(41, 200), "live floor + seed 41")

    def test_aces_jet_hop(self):
        """Josh, 2026-12-03: Ace's melee - in the air, fire held + stick
        sideways arms it; as he lands he hops off at a set speed, high and
        long (~16 px up, ~74 across: over the live floor a jump can't
        clear), foot out; done when he lands again. Steering does nothing
        meanwhile, and no shot leaves the gun."""
        p = Planner()
        to_room_4(p)
        hop_live_floor(p, R)
        self.assertEqual((p.s.s_on, p.s.kick, p.s.room, p.s.act), (0, 0, 4, 1))
        real = self.check(p.seq + [0] * 10, "jet hop over the live floor")
        self.assertEqual((real.act, real.room, real.dead, real.kick), (1, 4, 0, 0))
        self.assertGreaterEqual(real.px, 111)              # the cartridge's Ace, over it
        self.check(p.seq + random_inputs(42, 300), "jet hop over the live floor + seed 42")

    def test_only_ace_hops(self):
        """Jake: fire + sideways in the air is an ordinary sideways shot,
        no hop."""
        p = Planner()
        to_room_4(p)
        p.press(U, 4)
        p.press(F | R, 2)
        p.until(lambda s: s.grounded, 0, 100)
        p.press(0, 20)
        self.assertEqual((p.s.act, p.s.kick, p.s.dead), (0, 0, 0))
        self.assertLess(p.s.px, 40)                        # no hop: still by the door
        self.check(p.seq, "Jake: fire + sideways in the air")

    def test_aces_hop_knocks_the_sentry_over(self):
        """Ace's hop into the sentry knocks it over (like Jake's dive onto
        it); he isn't hurt."""
        import copy
        p = Planner(SENTRY_START)
        p.press(0, 2)                                     # (settle: see hop_live_floor)
        p.press(K)
        p.until(lambda s: not s.xfer and not s.shf and s.grounded, 0)
        self.assertEqual(p.s.act, 1)
        for k in range(0, 300, 2):
            q = copy.copy(p)
            q.seq = []
            q.press(0, k)
            q.press(U, 4)
            q.press(F | R, 2)
            q.until(lambda s: s.kick == 2 or s.dead, 0, 100)
            q.until(lambda s: s.kick == 0 or s.dead or not s.sn_on, 0, 100)
            if not q.s.sn_on and q.s.hp == p.s.hp and not q.s.dead:
                break
        self.assertEqual((q.s.sn_on, q.s.hp, q.s.rsolved3), (0, p.s.hp, 1))
        q.press(0, 30)
        real = self.check(p.seq + q.seq, "Ace's hop into the sentry", SENTRY_START)
        self.assertEqual((real.act, real.sn_on, real.hp), (1, 0, p.s.hp))

    def test_max_breaches_the_breach_room(self):
        """Josh, 2026-12-03: Max's melee in room 5 - fire held, back then
        forward: the shoulder charge smashes the cracked wall; fire held
        against the crate, towards it: the power push, a cell at a time; on
        the crate, a jump reaches the window. The cartridge's Max gets
        through."""
        p = Planner()
        to_room_4(p)
        cross_live_floor(p)
        n = len(p.seq)
        take_over(p, 2)
        charge(p, R)
        self.assertEqual((p.s.rbroke5, p.s.bcol), (1, 12))  # the wall's down; the crate stopped him
        push_crate(p, R, 24)
        self.assertEqual(p.s.px, 24 * 4 - 7)                # flat against it, moved with it
        real = self.check(p.seq + [0] * 10, "Max: charge, push")
        self.assertEqual((real.act, real.room, real.rbroke5, real.bcol), (2, 5, 1, 24))
        cross_breach(p)
        real = self.check(p.seq + random_inputs(51, 300), "Max: through the breach + seed 51")

    def test_no_shot_after_a_push(self):
        """v72 (Josh): letting go of fire after a push fires no shot; a
        press with no push still does. The cartridge does the same."""
        p = Planner()
        to_room_4(p)
        cross_live_floor(p)
        take_over(p, 2)
        charge(p, R)
        p.press(0, 30)
        p.until(lambda s: s.vx == 0 and s.grounded, R, 200)
        p.press(0, 2)
        p.press(F)
        p.until(lambda s: s.bcol == 13, F | R, 400)
        p.press(F, 3)
        n = len(p.seq)
        p.press(0, 6)                                     # let go
        self.assertEqual((p.s.s_on, p.s.s2_on, p.s.pushed), (0, 0, 0))
        p.press(L, 8)                                     # (turned away from the crate)
        p.press(0, 4)
        p.press(F, 8)                                     # a plain press: a shot
        p.press(0, 1)
        self.assertTrue(p.s.s_on or p.s.s2_on)
        self.check(p.seq + [0] * 10, "Max: push, let go, then a shot")

    def test_crate_stays_where_max_left_it(self):
        """Josh, after v47: the crate stays where Max left it (v68: no going
        back out of the breach any more - its back door is shut; he stays
        in). It can't be pushed left of where it starts (so Max can always
        get behind it again)."""
        p = Planner()
        to_room_4(p)
        cross_live_floor(p)
        take_over(p, 2)
        charge(p, R)
        push_crate(p, R, 15)                              # 3 cells on
        p.press(L, 120)                                   # (the way back: shut)
        p.press(0, 2)
        self.assertEqual((p.s.room, p.s.bcol, p.s.rcoff5, p.s.rdone5), (5, 15, 3, 0))
        p.press(R, 4)                                     # (back over to it)
        p.until(lambda s: s.vx == 0 and s.grounded, R, 200)
        p.until(lambda s: s.vx == 0 and s.grounded, R, 200)   # up to it,
        p.press(U | R, 14)                                # over it,
        p.until(lambda s: s.grounded and s.py == 156, R, 100)
        p.press(R, 10)
        p.until(lambda s: s.vx == 0 and s.grounded, L, 100)   # back against its right side
        self.assertEqual(p.s.px, 15 * 4 + 7)
        p.press(0, 2)
        p.press(F)
        p.press(F | L, 200)                               # push it left: back to 12, no further
        self.assertEqual(p.s.bcol, 12)
        p.press(0, 4)
        real = self.check(p.seq, "the crate stays put")
        self.assertEqual((real.bcol, real.rcoff5), (12, 0))

    def test_v70_outside_the_hub_switching_needs_no_shield(self):
        """v70 (Dominion step 5): outside the hub all three stand together;
        no enemies there, so a switch is at once - no shield forms, none is
        used, and no away timer runs for the one left waiting."""
        p = Planner(HUB_START)
        self.assertEqual((p.s.room, p.s.act), (OUTSIDE_HUB, 0))
        p.press(K)
        self.assertEqual(p.s.shf, 0)                       # no shield forming
        p.press(0, 10)
        self.assertEqual(p.s.act, 1)
        p.press(0, 60 * 40)                                # (longer than a shield holds)
        self.assertEqual((p.s.hsh0, p.s.hph0, p.s.hst0, p.s.hlv0), (pm.SHIELDS, 0, 0, pm.LIVES))
        self.check(p.seq[:400], "outside the hub: switch", layout=HUB_START)

    def test_v70_max_breaches_the_hub_and_all_three_go_in(self):
        """v70: switched to Max, his charge breaks the hub's cracked wall;
        through it, all three come into the hub together - the other two
        TOG_GAP px apart behind him."""
        p = Planner(HUB_START)
        p.press(K)
        p.press(0, 10)
        p.press(K)
        p.press(0, 10)
        self.assertEqual(p.s.act, 2)                       # Max
        p.until(lambda s: s.px > 100 and s.vx == 0, R, 400)   # (up against the cracked wall,
        p.press(L, 12)                                     #  then a step back: a run-up)
        p.press(0, 20)
        self.assertEqual((p.s.room, p.s.rbroke8), (OUTSIDE_HUB, 0))
        charge(p, R)
        p.until(lambda s: s.room == HUB and not s.xfer, R, 300)
        p.press(0, 5)
        self.assertEqual([getattr(p.s, f"hroom{k}") for k in range(3)], [HUB] * 3)
        self.assertEqual((p.s.hx0, p.s.hx1), (18 + TOG_GAP, 18 + 2 * TOG_GAP))   # Jake, then Ace
        self.assertEqual(p.s.hy0, 156)
        real = self.check(p.seq + random_inputs(70, 300), "the breach into the hub + seed 70", layout=HUB_START)
        self.assertEqual(real.room, HUB)

    def test_max_charge_needs_back_then_forward(self):
        """Forward alone, or back then forward too late (past CHARGE_WIN
        frames), is no charge; fire held + a side in open space only turns
        him."""
        p = Planner()
        to_room_4(p)
        cross_live_floor(p)
        take_over(p, 2)
        p.press(0, 2)
        p.press(F)
        p.press(F | R, 4)                                 # forward only
        self.assertEqual(p.s.charge, 0)
        p.press(F, pm.CHARGE_WIN + 2)                     # (a pause: R-then-L would
        p.press(F | L, 2)                                 # charge left) turns him...
        self.assertEqual((p.s.facing, p.s.charge), (1, 0))
        p.press(F, pm.CHARGE_WIN + 2)                     # ...too long a pause...
        p.press(F | R)
        self.assertEqual(p.s.charge, 0)                   # ...no charge
        p.press(F, pm.CHARGE_WIN + 2)                     # (that push opened a window too)
        p.press(F | L)                                    # (back...
        p.press(F | R)                                    # ...forward: now)
        self.assertTrue(p.s.charge)
        p.until(lambda s: not s.charge, F, 60)
        p.press(0, 20)
        real = self.check(p.seq, "Max: the charge's timing")
        self.assertEqual(real.rbroke5, 1)

    def test_max_charge_knocks_the_sentry_over(self):
        """Max's charge into the sentry knocks it over (like Jake's dive and
        Ace's hop); he isn't hurt."""
        import copy
        p = Planner(SENTRY_START)
        take_over(p, 2)
        p.until(lambda s: s.px >= 24, R, 100)              # (closer: v48's charge is short)
        p.until(lambda s: s.vx == 0, 0, 30)
        for k in range(0, 300, 2):
            q = copy.copy(p)
            q.seq = []
            q.press(0, k)
            charge(q, R)
            q.press(0, 10)
            if not q.s.sn_on and q.s.hp == p.s.hp and not q.s.dead:
                break
        self.assertEqual((q.s.sn_on, q.s.hp, q.s.rsolved3), (0, p.s.hp, 1))
        real = self.check(p.seq + q.seq, "Max's charge into the sentry", SENTRY_START)
        self.assertEqual((real.act, real.sn_on, real.hp), (2, 0, p.s.hp))

    def test_only_jake_slams(self):
        """Only Jake dives: for Ace down + fire is no melee move (an
        ordinary shot)."""
        p = Planner()
        p.press(0, 10)
        p.press(K)
        p.press(0, 40)
        self.assertEqual(p.s.act, 1)
        p.press(U, 4)
        p.press(F)
        p.press(D | F, 3)
        p.press(0, 10)
        self.assertEqual((p.s.slam, p.s.kick), (0, 0))
        self.check(p.seq, "Ace: fire + down in the air")

    def test_space_during_the_oof_switches_right_after(self):
        """Found with a changed drone path: the space bar pressed during the
        oof's pause isn't lost - the keyboard keeps it and the switch comes
        the moment play goes on (the model must do the same)."""
        p = Planner()
        to_room_2(p)
        goto_surface(p, 80, 84, 99)
        p.until(lambda s: s.oof, 0, 3000)                 # hit: the oof is next
        p.press(0, 5)
        p.press(K)                                        # space, mid-pause
        p.press(0, 40)
        self.assertEqual(p.s.act, 1)                      # Ace took over after it
        self.check(p.seq, "space during the oof")

    def test_touching_the_shut_barrier_zaps_him(self):
        """Josh, v26: the energy barrier kills on touch, like a second shot."""
        p = Planner()
        to_room_2(p)
        goto_surface(p, 176, 136, 155)                    # the far floor, drone still up
        self.assertEqual((p.s.locked, p.s.dead), (1, 0))
        p.until(lambda s: s.dead, R)                      # walk into it
        self.assertEqual((p.s.px, p.s.hp, p.s.locked), (pm.BAR_PX, 0, 1))
        p.until(lambda s: not s.dead, 0)
        self.assertEqual((p.s.room, p.s.px), (2, 18))      # back at the left door
        # (v68) the drone not yet shot down - the room as he found it: set
        # up and drawn afresh, the drone back at the start of its route
        self.assertEqual((p.s.xfer, p.s.d_hp, (p.s.d_x, p.s.d_y), p.s.rdone2),
                         (pm.XFER_FRAMES, pm.DRONE_HP, ROOMS[2]["drone"]["path"][0], 0))
        self.check(p.seq + random_inputs(12, 200), "barrier touch + seed 12")

    def test_ceiling_grace(self):
        for target, dies in ((14, 0), (15, 0), (16, 1)):    # 1, 2, 3 px under the ledge
            seq, end = ceiling_grace_inputs(target)
            self.assertEqual(end.dead, dies, target)
            if not dies:
                self.assertEqual((end.px, end.py), (13, LEDGE_D_TOP - 20))   # nudged, rode up
            self.check(seq, f"ceiling grace {target}")

    def test_lift_grace(self):
        for target, dies in ((18, 0), (17, 0), (16, 1)):    # 1, 2, 3 px under the lift
            seq, end = lift_grace_inputs(target)
            self.assertEqual(end.dead, dies, target)
            if not dies:
                self.assertEqual((end.px, end.grounded), (19, 1))    # brushed onto the step
            self.check(seq, f"lift grace {target}")

    def test_jammer_hall_no_shots(self):
        """v65: in a jammer room the guns are jammed - fire never shoots
        (up, out or diagonally); the melee still goes (Jake's dive)."""
        p = Planner(JAM_START)
        p.press(0, 10)
        for _ in range(3):
            p.press(F, 6)                        # out...
            p.press(0, 10)
            p.press(F, 3)                        # ...and up
            p.press(F | U, 10)
            p.press(0, 10)
        self.assertEqual(max(p.s.s_on, p.s.s2_on), 0)
        p.press(U, 8)                            # a jump, then fire + down: the dive
        p.press(F, 1)
        p.press(F | D, 2)
        self.assertEqual(p.s.slam, 2)
        p.press(0, 60)
        self.check(p.seq + random_inputs(23, 400), "jammer hall + seed 23", layout=JAM_START)

    def test_jammer_mini_boss(self):
        """v66 (Josh): the sentry knocked over, the machine's shield goes
        (DOOR_DELAY frames later), the guns work again; the machine drops
        electric charges; JM_HP shots destroy it - model and cartridge as
        one, frame by frame."""
        p = Planner(JAM_START)
        p.press(0, 10)
        self.assertEqual((p.s.locked, p.s.jm_hp), (1, pm.JM_HP))
        fell, opened = jammer_fight(p)
        self.assertTrue(0 < opened - fell <= pm.DOOR_DELAY)    # (fell: after the charge's end)
        self.assertEqual((p.s.jm_hp, p.s.rjd7), (0, 1))
        self.check(p.seq + random_inputs(29, 300), "jammer fight + seed 29", layout=JAM_START)

    def test_planned_lift_then_random(self):
        self.check(lift_ride_inputs()[:400] + random_inputs(5, 1200), "lift + seed 5")


if __name__ == "__main__":
    unittest.main()
