"""Exact Python copy of Jake's movement code and the elevator in
src/citadel.s (ReadInput, Elevator, Physics, Squash, DeathStep).

Same integer math, same 8-bit / 16-bit wrap-around, same order of steps,
so a planner (tools/citadel/reach.py) can try thousands of moves quickly.
tests/test_physics_model.py runs random input through this model and the
real cartridge side by side and fails on any difference - if you change
src/citadel.s, change this file to match.
"""
from dataclasses import dataclass, field, replace

# tuning: must equal src/citadel.s
WALK_MAX = 0x0140
NEG_WALK_MAX = 0x10000 - WALK_MAX
GROUND_ACCEL = 0x28
GROUND_DECEL = 0x40
AIR_ACCEL = 0x18
AIR_DECEL = 0x08
JUMP_V = 0x10000 - 0x0300
G_HOLD = 0x26
G_RELEASE = 0x70
G_FALL = 0x50
MAX_FALL = 0x0400
COYOTE_FR = 5
JBUF_FR = 6
DUCK_MAX = 0x0080
NEG_DUCK_MAX = 0x10000 - DUCK_MAX
DUCK_TOP = 8
EV_W = 16
DEAD_FRAMES = 90
FALL_MAX = 90            # a fall longer than this kills (Josh, after v15)

UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8      # stick bits as pushed (active high)
KEY = 16                                # the space bar (switch heroes)
FIRE = 32                               # the fire button
DRONE_HP, HERO_HP, INV_FR = 3, 2, 60
AIM_MIN = 4              # frames the arm is out before a shot leaves it
UP_GRACE = 3             # pushed up: shoot on the 3rd frame (a late diagonal side counts)
DIAG_V = 2               # a diagonal shot: 2 px across and 2 up a frame
OOF_FRAMES = 16          # the "oof" pauses play this many frames (PlayOof)
DOOR_DELAY = 75          # frames from the drone's explosion to the door opening
BOMB_V, ESHOT_V, BOMB_CD, ESHOT_CD, SHOT_V, FLASH_FR, BOOM_FR = 2, 2, 30, 45, 3, 8, 48
ARRIVE = {"left": (18, 9, 0), "right": (135, 144, 153)}   # = rooms.ARRIVE
ARRIVE_Y = 156


@dataclass
class S:
    px_f: int = 0
    px: int = 0
    py_f: int = 0
    py: int = 0
    vx: int = 0          # 16-bit two's complement
    vy: int = 0
    grounded: int = 0
    coyote: int = 0
    jbuf: int = 0
    held: int = 0
    prev_up: int = 0
    dir: int = 0         # 0xFF left, 0 none, 1 right
    facing: int = 0
    down_held: int = 0
    ducking: int = 0
    ev_y: int = 0
    ev_t: int = 0
    ev_s: int = 0        # 0 wait bottom, 1 rising, 2 wait top, 3 sinking
    on_ev: int = 0
    dead: int = 0        # squashed: death sequence playing
    dead_t: int = 0
    room: int = 0        # current room
    xfer: int = 0        # frames left drawing a new room (play paused)
    ent_x: int = 0       # where Jake came into the room: he respawns here
    ent_y: int = 0
    ftop: int = 0        # highest point (smallest py) since last on the ground
    act: int = 0         # hero in control: 0 Jake, 1 Ace, 2 Max
    swreq: int = 0       # space bar pressed this frame
    hx0: int = 0         # where each hero waits
    hx1: int = 0
    hx2: int = 0
    hy0: int = 0
    hy1: int = 0
    hy2: int = 0
    hface0: int = 0
    hface1: int = 0
    hface2: int = 0
    e2_y: int = 0        # the room's second lift (if any); the first is ev_y...
    e2_t: int = 0
    e2_s: int = 0
    # combat (the cartridge's 'cs' block, in order)
    locked: int = 0      # the room's barred door is shut
    d_hp: int = 0        # drone: hits left
    d_x: int = 0
    d_y: int = 0
    d_wp: int = 0        # the point of its path it heads for
    d_flash: int = 0
    d_boom: int = 0
    e_on: int = 0        # the enemy's shot / bomb
    e_x: int = 0
    e_y: int = 0
    e_vx: int = 0
    e_vy: int = 0
    e_cd: int = 0
    s_on: int = 0        # the hero's shot
    s_x: int = 0
    s_y: int = 0
    s_dir: int = 0       # 1 right, 0xFF left, 2 up
    fprev: int = 0
    fedge: int = 0
    hp: int = 0          # hits the hero in control can still take
    inv: int = 0         # blinking after a hit
    hhp0: int = 0
    hhp1: int = 0
    hhp2: int = 0
    rsolved0: int = 0    # per room: its challenge is done
    rsolved1: int = 0
    rsolved2: int = 0
    rsolved3: int = 0
    rsolved4: int = 0
    rsolved5: int = 0
    rsolved6: int = 0
    rsolved7: int = 0
    aiming: int = 0      # fire held: arm out, planted, no new jumps
    aim_t: int = 0
    pend: int = 0
    upedge: int = 0      # stick newly pushed up this frame
    oof: int = 0         # first hit: the "oof" plays at the start of the next step
    bar_d: int = 0       # drone destroyed: frames until the door's barrier goes
    # working values (not part of the compared state): this frame's lift
    # movements, overlap before the x move, which lift ev_* is now
    ev_dy: int = field(default=0, compare=False)
    e2_dy: int = field(default=0, compare=False)
    lov: int = field(default=0, compare=False)
    lov2: int = field(default=0, compare=False)
    lcur: int = field(default=0, compare=False)
    stall: int = field(default=0, compare=False)   # frames still paused by the "oof"
    pfeet: int = field(default=0, compare=False)


NO_LIFT = dict(x=0, top=0, bottom=0, wait_bottom=1, wait_top=1)
DOOR_RIGHT = 154         # px at or past this (and below 240) = through the right door
DOOR_LEFT = 240          # px wrapped to here or past = through the left door
XFER_FRAMES = 6          # 4 frames drawing the room, 2 drawing the waiting heroes
SWITCH_FRAMES = 2        # switching heroes: 2 frames redrawing the waiting two


class Room:
    """One room. Rooms joined by doors belong to a World; a Room made on its
    own is a world of one (no doors)."""

    def __init__(self, rows, elevators, spawn=(0, 0), solid="#=x", exits=None, drone=None):
        # 1 solid, 0 air, 2 a barred door's barrier (solid while locked)
        self.flat = [1 if c in solid else 2 if c == "B" else 0 for r in rows for c in r]
        self.drone = drone               # dict(path=[(x, y), ...]) or None
        self.locked = 0
        if isinstance(elevators, dict):
            elevators = [elevators]
        # dict(x, top, bottom, wait_bottom, wait_top) each; a missing second
        # lift is a dummy, as in the cartridge's tables
        self.lifts = list(elevators) + [NO_LIFT] * (2 - len(elevators))
        self.nlifts = len(elevators)
        self.ev = self.lifts[0]          # the current lift (SwapLift)
        self.spawn = spawn               # where Jake starts (first room) / test spawn
        self.exits = dict(exits or {})   # side -> room index
        self.index = 0
        self.world = World([self])

    def probe(self, y, col):
        row = (y & 0xFF) >> 3
        if row > 23:
            row = 23
        i = row * 40 + col
        v = self.flat[i] if i < len(self.flat) else 1
        return self.locked if v == 2 else v

    def start(self, x, y, heroes=None):
        """State right after boot: the hero in control at (x, y) in this
        room, its lift waiting at the bottom; heroes = [(x, y)] * 3 where
        the three start (default: all at (x, y))."""
        s = S(px=x, py=y, room=self.index, ftop=y, hp=HERO_HP,
              hhp0=HERO_HP, hhp1=HERO_HP, hhp2=HERO_HP)
        for k, (hx, hy) in enumerate(heroes or [(x, y)] * 3):
            _set_hero(s, k, hx, hy, 0)
        _set_room(self, s)
        return s


def _hero(s, k):
    return getattr(s, f"hx{k}"), getattr(s, f"hy{k}"), getattr(s, f"hface{k}")


def _set_hero(s, k, x, y, face):
    setattr(s, f"hx{k}", x)
    setattr(s, f"hy{k}", y)
    setattr(s, f"hface{k}", face)


class World:
    def __init__(self, rooms):
        self.rooms = rooms
        for i, r in enumerate(rooms):
            r.index, r.world = i, self

    @classmethod
    def from_rooms(cls, defs, solid="#=x"):
        """From rooms.ROOMS."""
        return cls([Room(d["map"], d["elevators"], solid=solid, exits=d["exits"],
                         drone=d.get("drone")) for d in defs])


def _set_room(room, s):
    """SetRoom: the room's lifts reset to waiting at the bottom; Jake's
    position becomes where he respawns."""
    a, b = room.lifts
    s.ev_y, s.ev_s, s.ev_t = a["bottom"], 0, a["wait_bottom"]
    s.e2_y, s.e2_s, s.e2_t = b["bottom"], 0, b["wait_bottom"]
    s.on_ev = 0
    s.lcur = 0
    room.ev = room.lifts[0]
    # combat: no shots flying; the room's drone unless already destroyed
    s.s_on = s.e_on = s.e_cd = s.d_hp = s.d_boom = s.d_flash = s.d_wp = s.locked = 0
    s.aiming = s.pend = s.bar_d = 0
    s.d_x, s.d_y = room.drone["path"][0] if room.drone else (0, 0)
    if room.drone and not getattr(s, f"rsolved{room.index}"):
        s.d_hp, s.locked = DRONE_HP, 1
    room.locked = s.locked
    s.ent_x, s.ent_y = s.px, s.py


def _swap(room, s):
    """SwapLift: the other lift becomes the current one."""
    s.ev_y, s.e2_y = s.e2_y, s.ev_y
    s.ev_t, s.e2_t = s.e2_t, s.ev_t
    s.ev_s, s.e2_s = s.e2_s, s.ev_s
    s.ev_dy, s.e2_dy = s.e2_dy, s.ev_dy
    s.lov, s.lov2 = s.lov2, s.lov
    s.lcur ^= 1
    room.ev = room.lifts[s.lcur]


def _both(room, s, rule):
    """Run rule(room, s) for the first lift, then for the second (if any)."""
    r = rule(room, s)
    if room.nlifts == 2:
        _swap(room, s)
        r2 = rule(room, s)
        _swap(room, s)
        return r, r2
    return r, None


def _side_hit(room, s, col):
    probes = (DUCK_TOP, 13, 19) if s.ducking else (0, 6, 13, 19)
    for dy in probes:
        if room.probe((s.py + dy) & 0xFF, col):
            return True
    return False


def _row_hit(room, s, y):
    return room.probe(y, ((s.px + 1) & 0xFF) >> 2) or room.probe(y, ((s.px + 6) & 0xFF) >> 2)


def _box_top(s):
    return (s.py + DUCK_TOP) & 0xFF if s.ducking else s.py


def elevator(room, s):
    """Advance the lift one frame; returns its movement (-1, 0, +1)."""
    ev = room.ev
    if s.ev_s == 0:
        s.ev_t = (s.ev_t - 1) & 0xFF
        if s.ev_t == 0:
            s.ev_s = 1
        return 0
    if s.ev_s == 1:
        s.ev_y = (s.ev_y - 1) & 0xFF
        if s.ev_y == ev["top"]:
            s.ev_s, s.ev_t = 2, ev["wait_top"]
        return -1
    if s.ev_s == 2:
        s.ev_t = (s.ev_t - 1) & 0xFF
        if s.ev_t == 0:
            s.ev_s = 3
        return 0
    s.ev_y = (s.ev_y + 1) & 0xFF
    if s.ev_y == ev["bottom"]:
        s.ev_s, s.ev_t = 0, ev["wait_bottom"]
    return 1


def _death_step(room, s):
    if s.on_ev:                       # crushed on a lift: remains ride it
        s.py = ((s.e2_y if s.on_ev == 2 else s.ev_y) - 20) & 0xFF
    s.dead_t = (s.dead_t + 1) & 0xFF
    if s.dead_t >= DEAD_FRAMES:
        s.dead = s.dead_t = 0
        s.px_f = s.py_f = s.vx = s.vy = 0
        s.grounded = s.coyote = s.jbuf = s.ducking = s.on_ev = s.facing = 0
        s.inv = 0
        s.hp = HERO_HP
        s.px, s.py = s.ent_x, s.ent_y
        s.ftop = s.py


def _lift_x(room, s):
    """LiftX: the box overlaps the lift sideways."""
    if not room.nlifts:
        return False
    ev = room.ev
    return ((s.px + 6) & 0xFF) >= ev["x"] and ((s.px + 1) & 0xFF) < ev["x"] + EV_W


def _lift_box(room, s):
    """LiftBox: the box overlaps the lift's 4-line body."""
    if not _lift_x(room, s):
        return False
    if ((s.ev_y + 3) & 0xFF) < _box_top(s):
        return False
    if ((s.py + 19) & 0xFF) < s.ev_y:
        return False
    return True


GRACE = 2   # px of a box edge a crush may catch before it counts (Josh)


def _lift_grace(room, s):
    """LiftGrace: lift over at most GRACE px of the box edge -> nudge clear."""
    ev = room.ev
    saved = s.px
    if ((s.px + 3) & 0xFF) >= ev["x"] + EV_W // 2:
        if ((ev["x"] + EV_W - 1 - s.px) & 0xFF) > GRACE:
            return False
        s.px = (ev["x"] + EV_W - 1) & 0xFF
    else:
        if ((s.px + 7 - ev["x"]) & 0xFF) > GRACE:
            return False
        s.px = (ev["x"] - 7) & 0xFF
    if not _fit_or_duck(room, s):            # no room there: no grace (Josh, v14)
        s.px = saved
        return False
    s.px_f = 0
    return True


def _ceil_grace(room, s, top):
    """CeilGrace: the ceiling catches one box edge by at most GRACE px ->
    nudge clear under the open side."""
    saved = s.px
    left = room.probe(top, ((s.px + 1) & 0xFF) >> 2)
    right = room.probe(top, ((s.px + 6) & 0xFF) >> 2)
    if left and right:
        return False
    if left:
        ov = (4 - ((s.px + 1) & 3)) & 0xFF
        if ov > GRACE:
            return False
        s.px = (s.px + ov) & 0xFF
    else:
        ov = ((s.px + 6) & 3) + 1
        if ov > GRACE:
            return False
        s.px = (s.px - ov) & 0xFF
    if not _box_clear(room, s):              # nudged into another tile: no grace
        s.px = saved
        return False
    s.px_f = 0
    return True


def _box_clear(room, s):
    """BoxClear: neither edge column of the box touches a tile."""
    return not (_side_hit(room, s, ((s.px + 1) & 0xFF) >> 2)
                or _side_hit(room, s, ((s.px + 6) & 0xFF) >> 2))


def _fit_or_duck(room, s):
    """FitOrDuck: clear standing, or else squatting (stays squatting)."""
    if _box_clear(room, s):
        return True
    if s.ducking:
        return False
    s.ducking = 1
    if _box_clear(room, s):
        return True
    s.ducking = 0
    return False


def _squash_lift(room, s):
    """A descending lift crushes Jake on the ground; in mid-air it knocks
    him down ahead of it. (Not the lift he rides.)"""
    if s.on_ev == s.lcur + 1 or s.ev_dy != 1 or not _lift_box(room, s):
        return
    if s.grounded:
        if _lift_grace(room, s):
            return
        s.dead, s.dead_t = 1, 0
        return
    s.py = (s.ev_y + 4) & 0xFF
    s.py_f = 0
    if s.vy & 0x8000 or s.vy < 0x100:
        s.vy = 0x100


def step(where, s, stick):
    """One frame: ReadInput, then (while a new room is being drawn) just
    the transfer, or the lifts and Physics + Squash (or the death sequence
    while squashed), exactly as the 6502 does. 'where' is a World or any
    Room of it; the current room is s.room."""
    world = where if isinstance(where, World) else where.world
    room = world.rooms[s.room]
    room.ev = room.lifts[0]
    room.locked = s.locked
    s = replace(s)
    s.lcur = 0
    if s.oof:                                    # PlayOof: play paused, nothing read
        s.oof, s.stall = 0, OOF_FRAMES - 1
        return s
    if s.stall:
        s.stall -= 1
        return s
    _read_input(s, stick)
    s.swreq = 1 if stick & KEY else 0
    fire = 1 if stick & FIRE else 0
    s.fedge = 1 if fire and not s.fprev else 0
    s.fprev = fire
    if s.xfer:
        s.xfer -= 1
        return s
    if room.nlifts:
        s.ev_dy = elevator(room, s)
        if room.nlifts == 2:
            _swap(room, s)
            s.ev_dy = elevator(room, s)
            _swap(room, s)
    _combat(room, s)
    room.locked = s.locked
    if s.dead:
        _death_step(room, s)
        return s
    _switch(room, s)
    if s.xfer:
        return s                                 # switched: paused while redrawing
    s = _physics(room, s)
    room = world.rooms[s.room]
    room.ev = room.lifts[0]
    room.locked = s.locked
    _both(room, s, _squash_lift)
    return s


def _combat(room, s):
    """Combat: the drone flies its path and attacks, the enemy's shot or
    bomb flies, the hero's shot flies, fire shoots."""
    path = room.drone["path"] if room.drone else [(0, 0)]
    # ---- the door: opens DOOR_DELAY frames after the explosion ----
    if s.bar_d:
        s.bar_d -= 1
        if not s.bar_d:
            s.locked = 0
    # ---- the drone ----
    if not s.d_hp:
        if s.d_boom:
            s.d_boom -= 1
    else:
        tx, ty = path[s.d_wp]
        if s.d_x != tx:
            s.d_x = (s.d_x + (1 if s.d_x < tx else -1)) & 0xFF
        if s.d_y != ty:
            s.d_y = (s.d_y + (1 if s.d_y < ty else -1)) & 0xFF
        if (s.d_x, s.d_y) == (tx, ty):
            s.d_wp = (s.d_wp + 1) % len(path)
        if s.d_flash:
            s.d_flash -= 1
        if not s.dead and _drone_touches(s):
            _hero_hit(s)
        if s.e_cd:
            s.e_cd -= 1
        elif not s.e_on and not s.dead:
            if ((s.d_y + 7) & 0xFF) < _box_top(s):                   # he's below it
                if ((s.px - s.d_x + 7) & 0xFF) < 15:
                    s.e_on, s.e_x, s.e_y = 1, (s.d_x + 3) & 0xFF, (s.d_y + 8) & 0xFF
                    s.e_vx, s.e_vy, s.e_cd = 0, BOMB_V, BOMB_CD
            elif ((s.py + 19) & 0xFF) >= s.d_y:                       # level with it
                s.e_vy, s.e_y = 0, (s.d_y + 3) & 0xFF
                if s.px >= s.d_x:
                    s.e_x, s.e_vx = (s.d_x + 8) & 0xFF, ESHOT_V
                else:
                    s.e_x, s.e_vx = (s.d_x - 2) & 0xFF, (-ESHOT_V) & 0xFF
                s.e_cd, s.e_on = ESHOT_CD, 1
    # ---- the enemy's shot / bomb ----
    if s.e_on:
        s.e_x = (s.e_x + s.e_vx) & 0xFF
        off = s.e_x >= 159
        if not off:
            s.e_y = (s.e_y + s.e_vy) & 0xFF
            off = s.e_y >= 190 or room.probe((s.e_y + (3 if s.e_vy else 0)) & 0xFF, s.e_x >> 2)
        if off:
            s.e_on = 0
        elif not s.dead and not s.inv and _enemy_hits(s):
            _hero_hit(s)
            s.e_on = 0
    # ---- the hero's shot ----
    if s.s_on:
        if s.s_dir in (3, 4):
            s.s_y = (s.s_y - DIAG_V) & 0xFF
            off = s.s_y >= 192
            if not off:
                s.s_x = (s.s_x + DIAG_V if s.s_dir == 3 else s.s_x - DIAG_V) & 0xFF
                off = s.s_x >= 159
        elif s.s_dir == 2:
            s.s_y = (s.s_y - SHOT_V) & 0xFF
            off = s.s_y >= 192
        else:
            s.s_x = (s.s_x + SHOT_V if s.s_dir == 1 else s.s_x - SHOT_V) & 0xFF
            off = s.s_x >= 159
        if off or room.probe(s.s_y, s.s_x >> 2):
            s.s_on = 0
        elif _shot_hits(s):
            s.d_hp -= 1
            s.d_flash = FLASH_FR
            if s.d_hp == 0:
                s.d_boom = BOOM_FR
                s.e_on = 0
                s.bar_d = DOOR_DELAY
                setattr(s, f"rsolved{s.room}", 1)
            s.s_on = 0
    _fire(room, s)
    _door_touch(room, s)


BAR_PX, BAR_TOP, BAR_BOT = 39 * 4 - 7, 19 * 8, 22 * 8 - 1


def _door_touch(room, s):
    """DoorTouch: the shut energy barrier (column 39, rows 19-21) kills on
    touch, like a second shot (Josh, v26)."""
    if (s.locked and not s.dead and BAR_PX <= s.px < 160 and ((s.py + 19) & 0xFF) >= BAR_TOP
            and _box_top(s) <= BAR_BOT):
        s.dead, s.dead_t, s.hp = 1, 0, 0


def _fire(room, s):
    # ---- blinking, fire (aim while held, shoot on release / pushed up) ----
    if s.inv:
        s.inv -= 1
    if s.dead:
        s.aiming = s.pend = 0
        return
    if s.fprev:
        s.jbuf = 0                               # fire held: no jumping, ever
    if not s.aiming:
        if not s.fedge or room.nlifts == 2:
            return
        s.aiming, s.aim_t, s.pend = 1, 0, 0
    s.aim_t = min(s.aim_t + 1, 255)
    rawdir = s.dir                               # (the stick's side, before planting)
    if s.grounded and s.dir:                     # planted: the stick only turns him
        s.facing = 0 if s.dir == 1 else 1
        s.dir = 0
    if s.fprev:
        if s.upedge:
            s.aiming, s.pend = 2, 0              # wants up (waits for his last shot)
        if s.aiming == 2:
            if s.pend < UP_GRACE:
                s.pend += 1
            if s.pend >= UP_GRACE and s.held and not s.s_on:
                s.pend, s.s_on = 0, 1            # (the arm stays raised)
                if not rawdir:                   # straight up
                    s.aiming, s.s_dir, s.s_y = 3, 2, (s.py - 4) & 0xFF
                    s.s_x = s.px if s.facing else (s.px + 6) & 0xFF
                else:                            # diagonally, the way the stick leans
                    s.aiming, s.s_y = 4, s.py
                    if rawdir == 1:
                        s.facing, s.s_dir, s.s_x = 0, 3, (s.px + 10) & 0xFF
                    else:
                        s.facing, s.s_dir, s.s_x = 1, 4, (s.px - 4) & 0xFF
        return
    if s.aiming == 1:                            # let go: out of the fist
        s.pend = 1
        if s.aim_t < AIM_MIN:
            return
    shoot = s.aiming == 1
    s.aiming = s.pend = 0                        # (after shooting up: arm down)
    if not shoot or s.s_on:
        return
    s.s_on = 1
    if s.facing == 0:
        s.s_dir, s.s_x = 1, (s.px + 10) & 0xFF
    else:
        s.s_dir, s.s_x = 0xFF, (s.px - 4) & 0xFF
    s.s_y = (s.py + (14 if s.ducking else 7)) & 0xFF


def _hero_hit(s):
    """HeroHit: one hit fewer; the last one zaps him."""
    s.hp = (s.hp - 1) & 0xFF
    if s.hp == 0:
        s.dead, s.dead_t = 1, 0
    else:
        s.inv = INV_FR
        s.oof = 1                                # "oof!" (Josh's voice), next step


def _drone_touches(s):
    return (not s.inv and ((s.d_x + 7) & 0xFF) > s.px and ((s.px + 6) & 0xFF) >= s.d_x
            and _box_top(s) <= ((s.d_y + 7) & 0xFF) and ((s.py + 19) & 0xFF) >= s.d_y)


def _enemy_hits(s):
    bottom = (s.e_y + (3 if s.e_vy else 1)) & 0xFF
    return (((s.e_x + 1) & 0xFF) > s.px and ((s.px + 6) & 0xFF) >= s.e_x
            and _box_top(s) <= bottom and ((s.py + 19) & 0xFF) >= s.e_y)


def _shot_hits(s):
    bottom = (s.s_y + (1 if s.s_dir in (1, 0xFF) else 3)) & 0xFF
    return (s.d_hp and ((s.s_x + 1) & 0xFF) >= s.d_x and ((s.d_x + 7) & 0xFF) >= s.s_x
            and bottom >= s.d_y and ((s.d_y + 7) & 0xFF) >= s.s_y)


def _switch(room, s):
    """Switch: space -> the next hero takes over where he waits."""
    if not s.swreq or not s.grounded or s.on_ev or s.ducking:
        return
    if any(_both(room, s, _shaft_blocked)):
        return                                   # his drawing would meet a shaft
    _set_hero(s, s.act, s.px, s.py, s.facing)
    setattr(s, f"hhp{s.act}", s.hp)
    s.act = (s.act + 1) % 3
    s.hp = getattr(s, f"hhp{s.act}")
    s.inv = 0
    s.px, s.py, s.facing = _hero(s, s.act)
    s.ent_x, s.ent_y, s.ftop = s.px, s.py, s.py
    s.px_f = s.py_f = s.vx = s.vy = s.jbuf = 0
    s.aiming = s.pend = 0
    s.coyote = COYOTE_FR
    s.xfer = SWITCH_FRAMES


def _shaft_blocked(room, s):
    """ShaftClear (inverted): his 3 drawn cell columns overlap the lift's shaft."""
    if not room.nlifts:
        return False
    ev = room.ev
    cl = s.px & 0xFC
    return not (ev["x"] + EV_W - 1 < cl or ((cl + 11) & 0xFF) < ev["x"])


def _read_input(s, stick):
    d = 0
    if stick & LEFT:
        d = 0xFF
    if stick & RIGHT:
        d = 1
    s.dir = d
    s.down_held = 1 if stick & DOWN else 0
    s.held = 1 if stick & UP else 0
    s.upedge = 0
    if s.held and not s.prev_up:
        s.jbuf = JBUF_FR
        s.upedge = 1
    s.prev_up = s.held


def _ride(room, s):
    """Ride: carried by the (current) lift; True if crushed on a ceiling."""
    if not s.ev_dy:
        return False
    dy = 1 if s.ev_dy == 1 else -1
    s.py = (s.py + dy) & 0xFF
    if dy < 0 and _row_hit(room, s, _box_top(s)) and not _ceil_grace(room, s, _box_top(s)):
        # crushed against the ceiling; remains squeezed onto the lift
        s.dead, s.dead_t = 1, 0
        s.px, s.px_f = (room.ev["x"] + 4) & 0xFF, 0
        s.vx = s.vy = 0
        return True
    return False


def _side_push(room, s):
    """SidePush: walking into the (current) lift's side stops him flush."""
    ev = room.ev
    if s.vx and not s.lov and _lift_box(room, s):
        if not s.vx & 0x8000:
            s.px, s.px_f = (ev["x"] - 7) & 0xFF, 0xFF
        else:
            s.px, s.px_f = (ev["x"] + EV_W - 1) & 0xFF, 0
        s.vx = 0


def _land_lift(room, s):
    """LandLift: land on the (current) lift; True if he did."""
    feet = (s.py + 20) & 0xFF
    if (_lift_x(room, s) and ((s.ev_y + 3) & 0xFF) >= s.pfeet and feet >= s.ev_y
            and not _row_hit(room, s, (s.ev_y - 1) & 0xFF)):
        s.py = (s.ev_y - 20) & 0xFF
        s.py_f = 0
        s.vy = 0
        s.grounded = 1
        s.on_ev = 1 + s.lcur
        return True
    return False


def _head_lift(room, s):
    """HeadLift: head bump on the (current) lift's underside."""
    if _lift_x(room, s):
        bottom = (s.ev_y + 3) & 0xFF
        if s.py <= bottom and ((s.pfeet - 20) & 0xFF) > bottom:
            s.py = (s.ev_y + 4) & 0xFF
            s.py_f = 0
            s.vy = 0


def _physics(room, s):
    """Physics: exactly as the 6502 routine."""
    wasg = s.grounded

    # ---- ride the elevator ----
    if s.on_ev:
        if s.on_ev == 2:
            _swap(room, s)
            crushed = _ride(room, s)
            _swap(room, s)
        else:
            crushed = _ride(room, s)
        if crushed:
            return s

    # ---- duck ----
    if s.ducking:
        if not (s.down_held and s.grounded):
            if not _row_hit(room, s, s.py) and not _row_hit(room, s, (s.py + 7) & 0xFF):
                s.ducking = 0
    else:
        s.ducking = 1 if (s.down_held and s.grounded) else 0
    maxv, negmax = (DUCK_MAX, NEG_DUCK_MAX) if s.ducking else (WALK_MAX, NEG_WALK_MAX)

    # ---- horizontal velocity ----
    acc, dec = (GROUND_ACCEL, GROUND_DECEL) if s.grounded else (AIR_ACCEL, AIR_DECEL)
    vx = s.vx
    if s.dir == 1:
        s.facing = 0
        if vx & 0x8000:
            vx = (vx + dec) & 0xFFFF
        vx = (vx + acc) & 0xFFFF
        if not vx & 0x8000 and vx >= maxv:
            vx = maxv
    elif s.dir == 0xFF:
        s.facing = 1
        if not vx & 0x8000 and vx != 0:
            vx = (vx - dec) & 0xFFFF
        vx = (vx - acc) & 0xFFFF
        if vx & 0x8000 and vx < negmax:
            vx = negmax
    else:
        if vx & 0x8000:
            vx = (vx + dec) & 0xFFFF
            if not vx & 0x8000:
                vx = 0
        elif vx != 0:
            vx = (vx - dec) & 0xFFFF
            if vx & 0x8000:
                vx = 0
    s.vx = vx

    # ---- jump ----
    if s.jbuf and not s.ducking and (s.grounded or s.coyote):
        s.vy = JUMP_V
        s.grounded = s.coyote = s.jbuf = 0
    if s.jbuf:
        s.jbuf -= 1

    # ---- gravity ----
    if s.vy & 0x8000:
        g = G_HOLD if s.held else G_RELEASE
    else:
        g = G_FALL
    s.vy = (s.vy + g) & 0xFFFF
    if not s.vy & 0x8000 and s.vy >= MAX_FALL:
        s.vy = MAX_FALL

    # ---- move x ----
    s.lov = _lift_box(room, s)
    if room.nlifts == 2:
        _swap(room, s)
        s.lov = _lift_box(room, s)
        _swap(room, s)
    x16 = ((s.px << 8) | s.px_f) + s.vx
    s.px, s.px_f = (x16 >> 8) & 0xFF, x16 & 0xFF
    if s.px >= DOOR_RIGHT:                       # through a door
        side = "left" if s.px >= DOOR_LEFT else "right"
        if side in room.exits:
            s.room = room.exits[side]
            # all three come through, single file (Josh)
            spots = ARRIVE["right" if side == "left" else "left"]
            s.px, s.px_f = spots[0], 0
            _set_hero(s, (s.act + 1) % 3, spots[1], ARRIVE_Y, s.facing)
            _set_hero(s, (s.act + 2) % 3, spots[2], ARRIVE_Y, s.facing)
            _set_room(room.world.rooms[s.room], s)
            s.xfer = XFER_FRAMES
            return s
    if s.vx:
        if not s.vx & 0x8000:
            col = ((s.px + 6) & 0xFF) >> 2
            if _side_hit(room, s, col):
                s.px = (col * 4 - 7) & 0xFF
                s.vx = 0
                s.px_f = 0xFF
        else:
            col = ((s.px + 1) & 0xFF) >> 2
            if _side_hit(room, s, col):
                s.px = (col * 4 + 3) & 0xFF
                s.px_f = 0
                s.vx = 0
    # the lifts are solid at the sides
    _both(room, s, _side_push)

    # ---- move y ----
    s.pfeet = (s.py + 20) & 0xFF
    y16 = ((s.py << 8) | s.py_f) + s.vy
    s.py, s.py_f = (y16 >> 8) & 0xFF, y16 & 0xFF
    if not s.vy & 0x8000:
        landed = _land_lift(room, s)
        if not landed and room.nlifts == 2:
            _swap(room, s)
            landed = _land_lift(room, s)
            _swap(room, s)
        if not landed:
            s.on_ev = 0
            t = (s.py + 20) & 0xFF
            if _row_hit(room, s, t):
                s.py = ((t & 0xF8) - 20) & 0xFF
                s.py_f = 0
                s.vy = 0
                s.grounded = 1
            else:
                s.grounded = 0
    else:
        s.grounded = 0
        s.on_ev = 0
        t = s.py
        if _row_hit(room, s, t):
            s.py = ((t & 0xF8) + 8) & 0xFF
            s.py_f = 0
            s.vy = 0
        _both(room, s, _head_lift)            # lifts' undersides are solid too

    # ---- fall damage, coyote ----
    if s.grounded:
        if not wasg and s.py >= s.ftop and s.py - s.ftop > FALL_MAX:
            s.dead, s.dead_t = 1, 0                # killed by the fall
        s.ftop = s.py
        s.coyote = COYOTE_FR
    else:
        if s.py < s.ftop:
            s.ftop = s.py
        if s.coyote:
            s.coyote -= 1
    return s
