"""Exact Python copy of Jake's movement code and the elevator in
src/citadel.s (ReadInput, Elevator, Physics, Squash, DeathStep).

Same integer math, same 8-bit / 16-bit wrap-around, same order of steps,
so a planner (tools/citadel/reach.py) can try thousands of moves quickly.
tests/test_physics_model.py runs random input through this model and the
real cartridge side by side and fails on any difference - if you change
src/citadel.s, change this file to match.
"""
from dataclasses import dataclass, field, replace
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from rooms import JM_HP, CHG_V, CHG_CD, SOLID_CELLS, TOG_GAP  # noqa: E402  (v66: the jammer's numbers;
                                                        #  v68: which symbols are solid)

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
DRONE_HP, HERO_HP, INV_FR = 3, 8, 60
HIT_E = 2            # (v69) energy a drone's / sentry's hit takes (HERO_HP: full)
AIM_MIN = 4              # frames the arm is out before a shot leaves it
UP_GRACE = 3             # pushed up: shoot on the 3rd frame (a late diagonal side counts)
DIAG_V = 2               # a diagonal shot: 2 px across and 2 up a frame
OOF_FRAMES = 17          # the "oof" pauses play this many frames (PlayOof; 17 since v51: it
                         # starts at the end of a frame, after the status line is drawn)
SLAM_WIND = 8            # the strike: slam_t starts here as he lands...
SLAM_END = 20            # ...and he's planted till 20 (12 frames)
WAVE_V = 2               # the shockwave: each front 2 px a frame
WAVE_T = 12              # ...for 12 frames (24 px each way)
WAVE_T_DIVE = 18         # ...18 after a dive (36 px)
# Ace's melee (Josh, 2026-12-03): the jet hop kick - armed in the air (fire
# held + stick left or right), it goes off as he lands: a long, low arc his
# way at a set speed, foot out (knocks a sentry over; crosses what a jump can't)
KICK_VX = 0x0200         # 2 px a frame across
KICK_VY = 0x10000 - 0x01C0   # off the floor at 1.75 px a frame up
KICK_G = 0x18            # its own light gravity, rising and falling (~16 px high, ~74 px long)
# Max's melee (Josh, 2026-12-03): on the ground, fire held -
# - shoulder charge: the stick one way then the other within CHARGE_WIN
#   frames: he charges the second way, CHARGE_VX for CHARGE_FR frames;
#   knocks a sentry over, smashes a cracked wall;
# - power push: pressed against a crate, the stick towards it: every
#   PUSH_FR frames the crate (and he) move one cell (4 px).
CHARGE_VX = 0x0300       # 3 px a frame
CHARGE_FR = 14           # ...for 14 frames (~42 px; v48, Josh: no charging from a safe distance)
CHARGE_WIN = 12          # the forward push within 12 frames of the back one
PUSH_FR = 8              # frames per cell pushed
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
    rsolved8: int = 0
    rsolved9: int = 0
    rsolved10: int = 0
    rsolved11: int = 0
    rsolved12: int = 0
    rsolved13: int = 0
    rsolved14: int = 0
    rsolved15: int = 0
    aiming: int = 0      # fire held: arm out, planted, no new jumps
    aim_t: int = 0
    pend: int = 0
    upedge: int = 0      # stick newly pushed up this frame
    oof: int = 0         # first hit: the "oof" plays at the start of the next step
    bar_d: int = 0       # drone destroyed: frames until the door's barrier goes
    slam: int = 0        # Jake's melee: 2 diving at the ground, 1 the strike as he
    slam_t: int = 0      #   lands (slam_t counts SLAM_WIND..SLAM_END)
    wv_l: int = 0        # its shockwave: two fronts running out along the floor
    wv_r: int = 0
    wv_y: int = 0        # (the surface they run on: its top y)
    wv_t: int = 0        # frames the wave still runs
    wl_on: int = 0
    wr_on: int = 0
    sn_on: int = 0       # the room's sentry robot: walking
    sn_x: int = 0
    sn_dir: int = 0      # 1 right, $FF left
    sn_boom: int = 0     # knocked over: frames of its explosion
    sn_leg: int = 0      # its patrol: the leg it's on (room.sentry["path"])
    sn_wait: int = 0     # ...frames it still stands there
    kick: int = 0        # Ace's jet hop: 1 armed (in the air), 2 hopping
    kdir: int = 0        # ...its way: 1 right, $FF left
    charge: int = 0      # Max's shoulder charge: frames left
    cdir: int = 0        # ...its way
    mback: int = 0       # (the charge's input: the first push's way...
    mwin: int = 0        #  ...frames left for the second, opposite push
    mprev: int = 0       #  ...and the stick's side last frame)
    bcol: int = 0xFF     # the room's crate: its left column ($FF: no crate)
    bpush: int = 0       # ...frames Max has pushed it towards the next cell
    pushed: int = 0      # (v72) Max pushed during this press: no shot on release
    rbroke0: int = 0     # per room: its cracked plates are broken
    rbroke1: int = 0
    rbroke2: int = 0
    rbroke3: int = 0
    rbroke4: int = 0
    rbroke5: int = 0
    rbroke6: int = 0
    rbroke7: int = 0
    rbroke8: int = 0
    rbroke9: int = 0
    rbroke10: int = 0
    rbroke11: int = 0
    rbroke12: int = 0
    rbroke13: int = 0
    rbroke14: int = 0
    rbroke15: int = 0
    rcoff0: int = 0      # per room: cells its crate has been pushed (v48: it stays put)
    rcoff1: int = 0
    rcoff2: int = 0
    rcoff3: int = 0
    rcoff4: int = 0
    rcoff5: int = 0
    rcoff6: int = 0
    rcoff7: int = 0
    rcoff8: int = 0
    rcoff9: int = 0
    rcoff10: int = 0
    rcoff11: int = 0
    rcoff12: int = 0
    rcoff13: int = 0
    rcoff14: int = 0
    rcoff15: int = 0
    hroom0: int = 0      # per hero: the room he's in (v55: each his own)
    hroom1: int = 0
    hroom2: int = 0
    rsnap0: int = 0      # per room: kept frozen (a hero waits there) - in snap
    rsnap1: int = 0
    rsnap2: int = 0
    rsnap3: int = 0
    rsnap4: int = 0
    rsnap5: int = 0
    rsnap6: int = 0
    rsnap7: int = 0
    rsnap8: int = 0
    rsnap9: int = 0
    rsnap10: int = 0
    rsnap11: int = 0
    rsnap12: int = 0
    rsnap13: int = 0
    rsnap14: int = 0
    rsnap15: int = 0
    hsh0: int = 3        # per hero: shields left (v56)
    hsh1: int = 3
    hsh2: int = 3
    hlv0: int = 5        # per hero: lives left
    hlv1: int = 5
    hlv2: int = 5
    hph0: int = 0        # per hero, away: 0 none / 1 shielded / 2 exposed / 3 down
    hph1: int = 0
    hph2: int = 0
    hst0: int = 0        # per hero: seconds left of being shielded / exposed
    hst1: int = 0
    hst2: int = 0
    afr: int = 0         # frames into the away timers' second
    shf: int = 0         # a shield forming (frames, play paused), then the switch
    shd: int = 0         # his shield dissolving, switched back to him: no hits
    rng: int = 1         # random numbers: one step a frame
    s2_on: int = 0       # the hero's second shot (v63: two at once; missile 1)
    s2_x: int = 0
    s2_y: int = 0
    s2_dir: int = 0
    jm_hp: int = 0       # (v66) the jammer: shots left in it (0: none / destroyed)
    rjd0: int = 0        # per room: its jammer destroyed
    rjd1: int = 0
    rjd2: int = 0
    rjd3: int = 0
    rjd4: int = 0
    rjd5: int = 0
    rjd6: int = 0
    rjd7: int = 0
    rjd8: int = 0
    rjd9: int = 0
    rjd10: int = 0
    rjd11: int = 0
    rjd12: int = 0
    rjd13: int = 0
    rjd14: int = 0
    rjd15: int = 0
    rdone0: int = 0      # (v68) per room: its challenge done (way.s)
    rdone1: int = 0
    rdone2: int = 0
    rdone3: int = 0
    rdone4: int = 0
    rdone5: int = 0
    rdone6: int = 0
    rdone7: int = 0
    rdone8: int = 0
    rdone9: int = 0
    rdone10: int = 0
    rdone11: int = 0
    rdone12: int = 0
    rdone13: int = 0
    rdone14: int = 0
    rdone15: int = 0
    # working values (not part of the compared state): this frame's lift
    # movements, overlap before the x move, which lift ev_* is now
    ev_dy: int = field(default=0, compare=False)
    e2_dy: int = field(default=0, compare=False)
    lov: int = field(default=0, compare=False)
    lov2: int = field(default=0, compare=False)
    lcur: int = field(default=0, compare=False)
    stall: int = field(default=0, compare=False)   # frames still paused by the "oof"
    kpend: int = field(default=0, compare=False)   # space pressed during the pause
    pfeet: int = field(default=0, compare=False)
    # the frozen rooms' kept values (the cartridge's SNAP): room -> SNAP values
    snap: dict = field(default_factory=dict, compare=False)


NO_LIFT = dict(x=0, top=0, bottom=0, wait_bottom=1, wait_top=1)
DOOR_RIGHT = 154         # px at or past this (and below 240) = through the right door
DOOR_LEFT = 240          # px wrapped to here or past = through the left door
XFER_FRAMES = 6          # 4 frames drawing the room, 2 drawing the waiting heroes
SWITCH_FRAMES = 2        # switching heroes: 2 frames redrawing the waiting two


class Room:
    """One room. Rooms joined by doors belong to a World; a Room made on its
    own is a world of one (no doors)."""

    def __init__(self, rows, elevators, spawn=(0, 0), solid=SOLID_CELLS, exits=None, drone=None,
                 sentry=None, crate=None):
        # 1 solid, 0 air, 2 a barred door's barrier (solid while locked),
        # 3 a cracked plate (solid until broken), 4 live floor (solid; it
        # fries whoever stands on it)
        self.flat = [1 if c in solid else 2 if c == "B" else 3 if c == "C" else 4 if c == "Z" else 0
                     for r in rows for c in r]
        self.drone = drone               # dict(path=[(x, y), ...]) or None
        self.sentry = sentry             # dict(x1, x2, y) or None
        self.crate = crate               # dict(col, row, ...) or None: 2 x 2 cells, solid
        self.bcol = 0xFF                 # (where it is now: S.bcol)
        self.locked = 0
        self.broke = 0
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
        if self.bcol != 0xFF and ((row - self.crate["row"]) & 0xFF) < 2 and ((col - self.bcol) & 0xFF) < 2:
            return 1                     # the crate
        i = row * 40 + col
        v = self.flat[i] if i < len(self.flat) else 1
        return self.locked if v == 2 else (0 if self.broke else 1) if v == 3 else 1 if v == 4 else v

    def live(self, y, col):
        row = min((y & 0xFF) >> 3, 23)
        i = row * 40 + col
        return i < len(self.flat) and self.flat[i] == 4

    def cracked(self, y, col):
        row = min((y & 0xFF) >> 3, 23)
        i = row * 40 + col
        return i < len(self.flat) and self.flat[i] == 3

    def start(self, x, y, heroes=None):
        """State right after boot: the hero in control at (x, y) in this
        room, its lift waiting at the bottom; heroes = [(x, y)] * 3 where
        the three start (default: all at (x, y))."""
        s = S(px=x, py=y, room=self.index, ftop=y, hp=HERO_HP,
              hhp0=HERO_HP, hhp1=HERO_HP, hhp2=HERO_HP,
              hroom0=self.index, hroom1=self.index, hroom2=self.index)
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

    def start(self, layout):
        """State right after boot with the heroes at layout = [(room, x, y)]
        * 3 (rooms.START): Jake in control in his room."""
        (r, x, y), _, _ = layout
        s = self.rooms[r].start(x, y, heroes=[(hx, hy) for _, hx, hy in layout])
        for k, (hr, _, _) in enumerate(layout):
            setattr(s, f"hroom{k}", hr)
        return s

    @classmethod
    def from_rooms(cls, defs, solid=SOLID_CELLS):
        """From rooms.ROOMS."""
        rooms = [Room(d["map"], d["elevators"], solid=solid, exits=d["exits"],
                      drone=d.get("drone"), sentry=d.get("sentry"), crate=d.get("crate"))
                 for d in defs]
        for r, d in zip(rooms, defs):
            r.jam = d.get("jammer")              # (v65: a jammer room; v66 its machine)
            r.challenge = d.get("challenge")     # (v68: what has to be done in it)
            r.together = bool(d.get("together")) # (v70: all three share it - tog.s)
        return cls(rooms)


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
    s.s_on = s.s2_on = s.e_on = s.e_cd = s.d_hp = s.d_boom = s.d_flash = s.d_wp = s.locked = 0
    s.aiming = s.pend = s.bar_d = 0
    s.slam = s.wv_t = s.wl_on = s.wr_on = s.sn_on = s.sn_boom = s.sn_leg = s.sn_wait = 0
    s.kick = s.charge = s.mwin = s.bpush = 0
    s.bcol = (room.crate["col"] + getattr(s, f"rcoff{room.index}")) & 0xFF if room.crate else 0xFF
    room.bcol = s.bcol
    s.d_x, s.d_y = room.drone["path"][0] if room.drone else (0, 0)
    if room.drone and not getattr(s, f"rsolved{room.index}"):
        s.d_hp, s.locked = DRONE_HP, 1
    s.sn_x, s.sn_dir = (room.sentry["x1"] if room.sentry else 0), 1
    if room.sentry and not getattr(s, f"rsolved{room.index}"):
        s.sn_on = 1
    s.jm_hp = 0                                  # (v66) JamEnter: the jammer, unless
    if getattr(room, "jam", None):               # destroyed; its shield, unless the
        if not getattr(s, f"rjd{room.index}"):   # room's challenge is done
            s.jm_hp = JM_HP
        if not getattr(s, f"rsolved{room.index}"):
            s.locked = 1
    room.locked = s.locked
    room.broke = getattr(s, f"rbroke{room.index}")
    s.ent_x, s.ent_y = s.px, s.py


# heroes.s (v55, v56): shields, the heroes away, the rooms they wait in
SHIELDS, LIVES = 3, 5
SHIELD_S, WARN_S, EXPOSE_S = 30, 10, 5
FORM_FR, DISSOLVE_FR, FOE_GAP = 16, 30, 40
LOSS_S = 10              # (v58) died away, unswitched to: a life every this

# what a room someone waits in keeps (the cartridge's snap_a, in order)
SNAP = ["ev_y", "ev_t", "ev_s", "e2_y", "e2_t", "e2_s",
        "locked", "d_hp", "bar_d", "sn_on"]


def _go_room(world, s, new):
    """GoRoom: the hero in control goes to room 'new'. The room he leaves is
    kept if another hero waits in it; the new one is set up (SetRoom) - as
    it was kept, its enemies put back (PlaceFoes), if it was - and drawn
    over the next frames. (v70, TogFollow: from a together room the other
    two come along, TOG_GAP px apart behind him, on his line.)"""
    if getattr(world.rooms[s.room], "together", False):
        x, k = s.px, s.act
        for _ in range(2):
            k = (k + 1) % 3
            x = (x + TOG_GAP) & 0xFF
            setattr(s, f"hroom{k}", new)
            _set_hero(s, k, x, s.py, 0)
    if any(getattr(s, f"hroom{k}") == s.room for k in range(3) if k != s.act):
        setattr(s, f"rsnap{s.room}", 1)
        s.snap = {**s.snap, s.room: tuple(getattr(s, f) for f in SNAP)}
    s.room = new
    setattr(s, f"hroom{s.act}", new)
    room = world.rooms[new]
    _set_room(room, s)
    if getattr(s, f"rsnap{new}"):
        setattr(s, f"rsnap{new}", 0)
        for f, v in zip(SNAP, s.snap[new]):
            setattr(s, f, v)
        room.locked = s.locked
        _place_foes(room, s)
    s.xfer = XFER_FRAMES


def _pick(s, xs):
    """Pick: from a random point of the route on, the first at least FOE_GAP
    px from him whose next point is nearer him; else the first that far;
    else the random one."""
    n, ctr = len(xs), (s.px + 3) & 0xFF
    first = s.rng % n
    gap = lambda k: abs(xs[k] - ctr)
    for want_heading in (True, False):
        for i in range(n):
            k = (first + i) % n
            if gap(k) >= FOE_GAP and (not want_heading or gap((k + 1) % n) < gap(k)):
                return k
    return first


def _place_foes(room, s):
    """PlaceFoes: the room's living drone and sentry put back at a point of
    their routes (Pick)."""
    if s.d_hp:
        path = room.drone["path"]
        k = _pick(s, [x for x, _ in path])
        s.d_x, s.d_y = path[k]
        s.d_wp = (k + 1) % len(path)
    if s.sn_on:
        xs = [x for x, _ in room.sentry["path"]]
        k = _pick(s, xs)
        s.sn_x = xs[k]
        s.sn_leg = (k + 1) % len(xs)
        s.sn_dir = 1 if xs[s.sn_leg] >= s.sn_x else 0xFF
        s.sn_wait = 0


def _away(s):
    """Away: the dissolving shield; each second, the timers of the heroes
    away - shield gone: a hit, then exposed; exposed too long: down."""
    if s.shd:
        s.shd -= 1
    s.afr += 1
    if s.afr < 60:
        return
    s.afr = 0
    for k in (2, 1, 0):
        if k == s.act or getattr(s, f"hph{k}") not in (1, 2):
            continue
        setattr(s, f"hst{k}", (getattr(s, f"hst{k}") - 1) & 0xFF)
        if getattr(s, f"hst{k}"):
            continue
        if getattr(s, f"hph{k}") == 1:
            setattr(s, f"hhp{k}", max(0, getattr(s, f"hhp{k}") - HIT_E))
            if getattr(s, f"hhp{k}"):
                setattr(s, f"hph{k}", 2)
                setattr(s, f"hst{k}", EXPOSE_S)
                continue
        _down(s, k)


def _down(s, k):
    """Down: hero k died away: a life fewer; back at his room's entrance,
    the room as new, and exposed again: another life in LOSS_S s (v58)."""
    if getattr(s, f"hlv{k}"):
        setattr(s, f"hlv{k}", getattr(s, f"hlv{k}") - 1)
    setattr(s, f"hhp{k}", HERO_HP)
    setattr(s, f"hph{k}", 2)
    setattr(s, f"hst{k}", LOSS_S)
    _set_hero(s, k, ARRIVE["left"][0], ARRIVE_Y, 0)
    setattr(s, f"rsnap{getattr(s, f'hroom{k}')}", 0)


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
        if getattr(s, f"hlv{s.act}"):            # a life fewer (v56)
            setattr(s, f"hlv{s.act}", getattr(s, f"hlv{s.act}") - 1)
        _room_reset(room, s)                     # (v68)


def _chal_done(room, s, kind):
    """ChalDone: 'kind' just done - if that's the room's challenge, the room
    is done (v68)."""
    if getattr(room, "challenge", None) == kind:
        setattr(s, f"rdone{room.index}", 1)


def _room_reset(room, s):
    """RoomReset: respawned in a room whose challenge isn't done - the room
    as he found it: its flags cleared, then set up and drawn afresh as on
    entering (Enter)."""
    i = room.index
    if not getattr(room, "challenge", None) or getattr(s, f"rdone{i}"):
        return
    for f in ("rsolved", "rbroke", "rcoff", "rjd"):
        setattr(s, f"{f}{i}", 0)
    _set_room(room, s)
    s.xfer = XFER_FRAMES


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
    room.broke = getattr(s, f"rbroke{room.index}")
    room.bcol = s.bcol
    s = replace(s)
    s.lcur = 0
    if s.oof or s.stall:                         # PlayOof: play paused, nothing read -
        if stick & KEY:                          # but a space press is kept by the
            s.kpend = 1                          # keyboard and counts right after
        if s.oof:
            s.oof, s.stall = 0, OOF_FRAMES - 1
        else:
            s.stall -= 1
        return s
    s.rng = (s.rng >> 1) ^ (0xB8 if s.rng & 1 else 0)
    _read_input(s, stick)
    s.swreq = 1 if stick & KEY or s.kpend else 0
    s.kpend = 0
    fire = 1 if stick & FIRE else 0
    s.fedge = 1 if fire and not s.fprev else 0
    s.fprev = fire
    if s.xfer:
        s.xfer -= 1
        return s
    if s.shf:                                    # a shield forming, then the switch
        s.shf -= 1
        if not s.shf:
            _switch_now(room, s)
        return s
    if room.nlifts:
        s.ev_dy = elevator(room, s)
        if room.nlifts == 2:
            _swap(room, s)
            s.ev_dy = elevator(room, s)
            _swap(room, s)
    _combat(room, s)
    _away(s)
    room.locked = s.locked
    if s.dead:
        _death_step(room, s)
        return s
    _switch(room, s)
    if s.xfer or s.shf:
        return s                                 # switched: paused while redrawing
    s = _physics(room, s)
    room = world.rooms[s.room]
    room.ev = room.lifts[0]
    room.locked = s.locked
    room.broke = getattr(s, f"rbroke{room.index}")
    room.bcol = s.bcol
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
    _machine(room, s)
    _sentry(room, s)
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
    # ---- the hero's shots (v63: two - the first, then the second) ----
    for k in SLOTS:
        _shot(room, s, Shot(s, k))
    _slam(room, s)
    _kick(room, s)
    _charge(room, s)
    _fire(room, s)
    _door_touch(room, s)


def _sentry_top(room):
    return (room.sentry["y"] - 16) & 0xFF


def _hits_sentry(room, s, x0, x1, y0, y1):
    """Does the box x0..x1, y0..y1 overlap the walking sentry (8 x 16, feet
    on room.sentry y)?"""
    top = _sentry_top(room)
    return (x1 & 0xFF) >= s.sn_x and ((s.sn_x + 7) & 0xFF) >= (x0 & 0xFF) \
        and (y1 & 0xFF) >= top and ((top + 15) & 0xFF) >= (y0 & 0xFF)


def _sentry(room, s):
    """SentryStep: the sentry patrols its stretch of floor, 1 px a frame:
    legs of (where it walks to, frames it then stands there), round and
    round (rooms.py; Josh, after v36: less rhythmic). Touching it hurts."""
    if s.sn_boom:
        s.sn_boom -= 1
    if not s.sn_on:
        return
    if s.sn_wait:                                # standing still
        s.sn_wait -= 1
    else:
        path = room.sentry["path"]
        tx, tw = path[s.sn_leg]
        if tx != s.sn_x:                         # a step towards it
            s.sn_dir = 1 if tx > s.sn_x else 0xFF
            s.sn_x = (s.sn_x + s.sn_dir) & 0xFF
        if tx == s.sn_x:                         # there: it stands, then the next leg
            s.sn_wait = tw
            s.sn_leg = (s.sn_leg + 1) % len(path)
    if not s.dead and _hits_sentry(room, s, s.px, s.px + 6, _box_top(s), s.py + 19):
        if s.slam == 2 or s.kick == 2 or s.charge:   # dive, Ace's hop, Max's charge: knocked over
            s.sn_on, s.sn_boom = 0, BOOM_FR
            setattr(s, f"rsolved{s.room}", 1)
            _jam_unlock(room, s)
            _chal_done(room, s, "sentry")
        elif not s.inv:                          # otherwise touching it hurts
            _hero_hit(s)


def _slam(room, s):
    """SlamStep: Jake's melee (Josh, 2026-12-02; after v34: from a jump
    only). Down + fire in the air: he dives, straight down at full speed;
    as he lands, the strike: on cracked plates they break (no wave - he
    drops through); anywhere else a shockwave runs out both ways along the
    floor, and knocks a sentry over. Planted SLAM_END - SLAM_WIND frames
    after. Diving onto a sentry knocks it over too (SentryStep)."""
    if s.dead:
        s.slam = 0
    elif s.slam == 2:
        if s.grounded:
            _strike(room, s, WAVE_T_DIVE)
        else:
            s.vy = MAX_FALL
    elif s.slam == 1:
        s.slam_t += 1
        if s.slam_t >= SLAM_END:
            s.slam = 0
    if s.slam:                                   # planted, no jumping, no ducking
        s.dir = s.jbuf = s.down_held = 0
    if s.wv_t:                                   # ---- the shockwave ----
        s.wv_t -= 1
        for side, v in (("l", -WAVE_V), ("r", WAVE_V)):
            if not getattr(s, f"w{side}_on"):
                continue
            x = (getattr(s, f"wv_{side}") + v) & 0xFF
            setattr(s, f"wv_{side}", x)
            if (x >= 160 or not room.probe(s.wv_y, x >> 2)
                    or room.probe((s.wv_y - 1) & 0xFF, x >> 2) or not s.wv_t):
                setattr(s, f"w{side}_on", 0)     # off the floor, into a wall, or spent
            elif s.sn_on and s.wv_y == room.sentry["y"] and s.sn_x <= x <= ((s.sn_x + 7) & 0xFF):
                s.sn_on, s.sn_boom = 0, BOOM_FR  # knocked over
                setattr(s, f"rsolved{s.room}", 1)
                _jam_unlock(room, s)
                _chal_done(room, s, "sentry")


def _kick(room, s):
    """KickStep: Ace's jet hop (Josh, 2026-12-03). Armed in the air (see
    _fire), it goes off as he lands: up and away his way at KICK_VX
    (Physics holds the speed and uses KICK_G); done when he lands again or
    a wall stops him. No steering, jumping or ducking meanwhile."""
    if s.dead:
        s.kick = 0
        return
    if not s.kick:
        return
    if s.kick == 1:
        if not s.grounded:
            return
        s.kick, s.vy = 2, KICK_VY
        s.grounded = s.coyote = s.on_ev = 0
        s.facing = 0 if s.kdir == 1 else 1
    elif s.grounded or not s.vx:
        s.kick = 0
        return
    s.dir = s.jbuf = s.down_held = 0


def _charge(room, s):
    """ChargeStep: Max's shoulder charge (Josh, 2026-12-03), started in
    _fire: CHARGE_VX his way (Physics holds it) for CHARGE_FR frames, done
    early if he leaves the ground or a wall stops him; a cracked wall just
    ahead gives way (all the room's cracked cells, as Jake's dive does)."""
    if s.dead:
        s.charge = 0
        return
    if not s.charge:
        return
    if not s.grounded or not s.vx:
        s.charge = 0
        return
    s.charge -= 1
    if not s.charge:
        return
    col = (((s.px + 9) if s.cdir == 1 else (s.px - 2)) & 0xFF) >> 2
    if not room.broke and any(room.cracked((s.py + dy) & 0xFF, col) for dy in (0, 6, 13, 19)):
        setattr(s, f"rbroke{s.room}", 1)
        room.broke = 1
    s.dir = s.jbuf = s.down_held = 0


def _push(room, s, rawdir):
    """Max's power push: pressed flat against the crate (on its floor),
    the stick towards it: every PUSH_FR frames it moves a cell, and he
    with it - if the cells it moves into are open air with floor under
    them. Anything else: the count starts again."""
    c = room.crate
    side = ((s.px + 7) & 0xFF) == s.bcol * 4 if rawdir == 1 else s.px == (s.bcol * 4 + 7) & 0xFF
    if not (s.bcol != 0xFF and rawdir and side and ((s.py + 20) & 0xFF) == (c["row"] + 2) * 8):
        s.bpush = 0
        return
    s.pushed = 4                                 # (v72: the push pose's value, as the 6502)
    s.bpush += 1
    if s.bpush < PUSH_FR:
        return
    s.bpush = 0
    new = (s.bcol + rawdir) & 0xFF
    lead = (s.bcol + 2) if rawdir == 1 else new
    if not c["col"] <= new <= 37:                # (not left of where it starts:
        return                                   # Max can always get behind it)
    if room.probe(c["row"] * 8, lead) or room.probe((c["row"] + 1) * 8, lead):
        return
    if not room.probe((c["row"] + 2) * 8, lead):
        return
    s.bcol = room.bcol = new
    setattr(s, f"rcoff{s.room}", (new - c["col"]) & 0xFF)
    if new == c["solved"]:                       # (v68: under the window: done)
        _chal_done(room, s, "crate")
    s.px = (s.px + 4 * (1 if rawdir == 1 else -1)) & 0xFF


def _strike(room, s, wave_t):
    s.slam, s.slam_t = 1, SLAM_WIND
    y = s.wv_y = (s.py + 20) & 0xFF              # the surface under his feet
    if not room.broke and any(room.cracked(y, col)
                              for col in (((s.px + 1) & 0xFF) >> 2, ((s.px + 6) & 0xFF) >> 2)):
        setattr(s, f"rbroke{s.room}", 1)         # landed on cracked plates: they
        room.broke = 1                           # break (all the room's), no wave
        s.wv_t = 0
        return
    s.wv_t = wave_t
    s.wv_l = s.wv_r = (s.px + 3) & 0xFE          # (even: the wave's glyphs step 2 px)
    s.wl_on = s.wr_on = 1


BAR_PX, BAR_TOP, BAR_BOT = 39 * 4 - 7, 19 * 8, 22 * 8 - 1


def _door_touch(room, s):
    """DoorTouch: the shut energy barrier (column 39, rows 19-21) kills on
    touch, like a second shot (Josh, v26)."""
    if (s.locked and room.drone and not s.dead and BAR_PX <= s.px < 160 and ((s.py + 19) & 0xFF) >= BAR_TOP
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
    if s.slam or s.kick or s.charge:
        return
    if not s.aiming:
        if not s.fedge:                          # (v61: in a 2-lift room too)
            return
        s.aiming, s.aim_t, s.pend = 1, 0, 0
        s.mprev, s.mwin = s.dir, 0               # (a side already held doesn't count)
        s.pushed = 0
    if s.act == 0 and not s.grounded and s.aiming == 1 and s.down_held:
        s.slam, s.vy = 2, MAX_FALL               # Jake: fire held + down in the air:
        s.aiming = s.pend = 0                    # the dive (Josh, after v45: like Ace's)
        return
    s.down_held = 0                              # aiming: down doesn't duck
    s.aim_t = min(s.aim_t + 1, 255)
    rawdir = s.dir                               # (the stick's side, before planting)
    if s.act == 1 and not s.grounded and s.aiming == 1 and not s.upedge and rawdir:
        s.kick, s.kdir = 1, rawdir               # Ace: fire + sideways in the air
        s.aiming = s.pend = 0                    # arms the jet hop (no shot)
        return
    if s.act == 2 and s.grounded and s.aiming == 1:
        if rawdir and rawdir != s.mprev:         # Max: a push one way, then the
            if s.mwin and rawdir == (-s.mback) & 0xFF:   # other: the charge
                s.charge, s.cdir = CHARGE_FR, rawdir
                s.facing = 0 if rawdir == 1 else 1
                s.aiming = s.pend = s.mwin = 0
                s.mprev = rawdir
                return
            s.mback, s.mwin = rawdir, CHARGE_WIN
        s.mprev = rawdir
        if s.mwin:
            s.mwin -= 1
        _push(room, s, rawdir)                   # ...or a crate to shove
    if s.grounded and s.dir:                     # planted: the stick only turns him
        s.facing = 0 if s.dir == 1 else 1
        s.dir = 0
    if s.fprev:
        if s.upedge:
            s.aiming, s.pend = 2, 0              # wants up (waits for his last shot)
        if s.aiming == 2:
            if s.pend < UP_GRACE:
                s.pend += 1
            h = _shot_free(room, s) if s.pend >= UP_GRACE and s.held else None
            if h:
                s.pend, h.on = 0, 1              # (the arm stays raised)
                if not rawdir:                   # straight up
                    s.aiming, h.dir, h.y = 3, 2, (s.py - 4) & 0xFF
                    h.x = s.px if s.facing else (s.px + 6) & 0xFF
                else:                            # diagonally, the way the stick leans
                    s.aiming, h.y = 4, s.py
                    if rawdir == 1:
                        s.facing, h.dir, h.x = 0, 3, (s.px + 10) & 0xFF
                    else:
                        s.facing, h.dir, h.x = 1, 4, (s.px - 4) & 0xFF
        return
    if s.aiming == 1:                            # let go: out of the fist
        s.pend = 1
        if s.aim_t < AIM_MIN:
            return
    shoot = s.aiming == 1 and not s.pushed       # (v72: not after a push)
    s.aiming = s.pend = 0                        # (after shooting up: arm down)
    if s.pushed:
        s.pushed = 0
        return
    h = _shot_free(room, s) if shoot else None  # (v63: two at a time)
    if not h:
        return
    h.on = 1
    if s.facing == 0:
        h.dir, h.x = 1, (s.px + 10) & 0xFF
    else:
        h.dir, h.x = 0xFF, (s.px - 4) & 0xFF
    h.y = (s.py + (14 if s.ducking else 7)) & 0xFF


def _hero_hit(s):
    """HeroHit: HIT_E energy fewer; empty, he's zapped. (Not while his
    shield dissolves.)"""
    if s.shd:
        return
    s.hp = max(0, s.hp - HIT_E)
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


def _jammed(room, s):
    """Jammed: a jammer room whose shield is still up (v66)."""
    return bool(getattr(room, "jam", None)) and bool(s.locked)


def _jam_unlock(room, s):
    """JamUnlock: a jammer room's challenge done - its shield goes
    DOOR_DELAY frames on, as a barred door's barrier."""
    if getattr(room, "jam", None):
        s.bar_d = DOOR_DELAY


def _machine(room, s):
    """MachStep: the jammer, its shield gone and not destroyed, drops an
    electric charge (the enemy shot slot: falling CHG_V px a frame, 1 px a
    frame the hero's way) once the last is gone and CHG_CD frames on."""
    jm = getattr(room, "jam", None)
    if not jm or s.locked or not s.jm_hp or s.dead:
        return
    if s.e_cd:
        s.e_cd -= 1
        return
    if s.e_on:
        return
    fx = jm["col"] * 4 + 5
    mid = (s.px + 3) & 0xFF
    s.e_on, s.e_x, s.e_y, s.e_vy = 1, fx, (jm["row"] + 4) * 8, CHG_V
    s.e_vx = 0 if mid == fx else 1 if mid > fx else 0xFF
    s.e_cd = CHG_CD


def _mach_hit(room, s, h):
    """MachHit: shot h hit the jammer (its shield gone, not destroyed) - one
    shot fewer in it; the last destroys it."""
    jm = getattr(room, "jam", None)
    if not jm or s.locked or not s.jm_hp:
        return False
    x0, y0 = jm["col"] * 4, jm["row"] * 8
    bottom = (h.y + (1 if h.dir in (1, 0xFF) else 3)) & 0xFF
    if not (((h.x + 1) & 0xFF) >= x0 and x0 + 11 >= h.x and bottom >= y0 and y0 + 23 >= h.y):
        return False
    s.jm_hp -= 1
    if not s.jm_hp:
        setattr(s, f"rjd{s.room}", 1)
        _chal_done(room, s, "jammer")
    return True


SLOTS = ("s_", "s2_")


class Shot:
    """One of the hero's two shots (ShotStep's slot sk): its on / x / y /
    dir, read and written in the state as s_* or s2_*."""

    def __init__(self, s, k):
        object.__setattr__(self, "_s", s)
        object.__setattr__(self, "_k", k)

    def __getattr__(self, n):
        return getattr(self._s, self._k + n)

    def __setattr__(self, n, v):
        setattr(self._s, self._k + n, v)


def _shot_free(room, s):
    """ShotFree: the slot a new shot goes in - the first if free, else the
    second unless a shield dissolves round him (it has missile 1) - or None;
    none in a jammer room (v65)."""
    if _jammed(room, s):
        return None
    if not s.s_on:
        return Shot(s, "s_")
    if not s.s2_on and not s.shd:
        return Shot(s, "s2_")
    return None


def _shot(room, s, h):
    """Shot1: shot h flies; it can hit the drone (or bounce off the sentry)."""
    if not h.on:
        return
    if h.dir in (3, 4):
        h.y = (h.y - DIAG_V) & 0xFF
        off = h.y >= 192
        if not off:
            h.x = (h.x + DIAG_V if h.dir == 3 else h.x - DIAG_V) & 0xFF
            off = h.x >= 159
    elif h.dir == 2:
        h.y = (h.y - SHOT_V) & 0xFF
        off = h.y >= 192
    else:
        h.x = (h.x + SHOT_V if h.dir == 1 else h.x - SHOT_V) & 0xFF
        off = h.x >= 159
    if off:
        h.on = 0
    elif _mach_hit(room, s, h):                  # (v66: the jammer, before the room)
        h.on = 0
    elif room.probe(h.y, h.x >> 2):
        h.on = 0
    elif s.sn_on and _hits_sentry(room, s, h.x, h.x + 1, h.y,
                                  h.y + (1 if h.dir in (1, 0xFF) else 3)):
        h.on = 0                                 # armoured: the shot bounces off
    elif _shot_hits(s, h):
        s.d_hp -= 1
        s.d_flash = FLASH_FR
        if s.d_hp == 0:
            s.d_boom = BOOM_FR
            s.e_on = 0
            s.bar_d = DOOR_DELAY
            setattr(s, f"rsolved{s.room}", 1)
            _chal_done(room, s, "drone")
        h.on = 0


def _shot_hits(s, h):
    bottom = (h.y + (1 if h.dir in (1, 0xFF) else 3)) & 0xFF
    return (s.d_hp and ((h.x + 1) & 0xFF) >= s.d_x and ((s.d_x + 7) & 0xFF) >= h.x
            and bottom >= s.d_y and ((s.d_y + 7) & 0xFF) >= h.y)


def _switch(room, s):
    """Switch: space -> the next hero takes over where he waits."""
    if not s.swreq or not s.grounded or s.on_ev or s.ducking:
        return
    if any(_both(room, s, _shaft_blocked)):
        return                                   # his drawing would meet a shaft
    if getattr(s, f"hsh{s.act}") and not getattr(room, "together", False):
        s.shf = FORM_FR                          # SwitchGo: a shield forms first
        return                                   # (v70: not in a together room)
    _switch_now(room, s)


def _switch_now(room, s):
    """SwitchNow: the hero in control waits (shielded if he has a shield
    left, else exposed for twice as long); the next takes over."""
    _set_hero(s, s.act, s.px, s.py, s.facing)
    setattr(s, f"hhp{s.act}", s.hp)
    if getattr(room, "together", False):         # (v70: no enemies - no shield,
        setattr(s, f"hph{s.act}", 0)             #  no timer)
        setattr(s, f"hst{s.act}", 0)
    elif getattr(s, f"hsh{s.act}"):
        setattr(s, f"hsh{s.act}", getattr(s, f"hsh{s.act}") - 1)
        setattr(s, f"hph{s.act}", 1)
        setattr(s, f"hst{s.act}", SHIELD_S)
    else:
        setattr(s, f"hph{s.act}", 2)
        setattr(s, f"hst{s.act}", EXPOSE_S * 2)
    s.act = (s.act + 1) % 3
    s.shd = DISSOLVE_FR if getattr(s, f"hph{s.act}") == 1 else 0
    setattr(s, f"hph{s.act}", 0)
    s.hp = getattr(s, f"hhp{s.act}")
    s.inv = 0
    s.px, s.py, s.facing = _hero(s, s.act)
    s.ent_x, s.ent_y, s.ftop = s.px, s.py, s.py
    s.px_f = s.py_f = s.vx = s.vy = s.jbuf = 0
    s.aiming = s.pend = s.slam = s.kick = s.charge = 0
    s.coyote = COYOTE_FR
    new = getattr(s, f"hroom{s.act}")
    if new != s.room:                            # he waits in another room (v55)
        _go_room(room.world, s, new)
    else:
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
    if s.kick == 2:                              # Ace's jet hop: a set speed
        vx = KICK_VX if s.kdir == 1 else (0x10000 - KICK_VX)
    elif s.charge:                               # Max's charge: likewise
        vx = CHARGE_VX if s.cdir == 1 else (0x10000 - CHARGE_VX)
    elif s.dir == 1:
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
    if s.kick == 2:
        g = KICK_G
    elif s.vy & 0x8000:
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
            # he comes through alone (v55: the others stay where they were)
            spots = ARRIVE["right" if side == "left" else "left"]
            s.px, s.px_f = spots[0], 0
            _go_room(room.world, s, room.exits[side])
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
        elif not s.on_ev and any(room.live((s.py + 20) & 0xFF, ((s.px + d) & 0xFF) >> 2) for d in (1, 6)):
            s.dead, s.dead_t, s.hp = 1, 0, 0       # on live floor: fried
        s.ftop = s.py
        s.coyote = COYOTE_FR
    else:
        if s.py < s.ftop:
            s.ftop = s.py
        if s.coyote:
            s.coyote -= 1
    return s
