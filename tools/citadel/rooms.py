"""Dominion Descent room maps: the one source for the asset generator, the
movement model, the reachability checker and the tests.

A room is 40 x 24 cells; each cell is 4 px wide and 8 px tall.
  '#'  solid block (riveted steel plate; rock on the room's border)
  '='  walkway top (solid; grating with a lit edge, red lights at its ends)
  'x'  solid block meant only as a ceiling/decoration - the reachability
       check does not require Jake to be able to stand on it
  'B'  energy barrier across a door: solid until the room's challenge is
       done (its drone destroyed), then open air
  'C'  cracked plate: solid until Jake's ground slam breaks it (all of a
       room's cracked plates go together), then open air
  'Z'  live floor: electrified plating, solid, but standing or landing on
       it fries a hero (the energy-door death) - not a surface to reach
  '.'  open air

Rooms are flip-screen: a gap in the left or right wall is a door, and
walking through it takes Jake to the room named in 'exits' on that side
(he keeps his height, so the two doors must line up). Every room's floor
is row 22.

Elevators are hardware sprites, not map cells: a 16 px wide lift whose top
surface runs between 'bottom' and 'top' (y of its top line) at 1 px per
frame, pausing 'wait_bottom' / 'wait_top' frames at each end (each lift can
have its own timing - Josh: varied pauses make the patterns harder). It is
solid all round: Jake lands on it from above; being under it as it comes
down is deadly. A hydraulic pipe, half the lift's width and centered under
it, rises out of the floor to hold it up; it is scenery (drawn as
background characters in cell columns (x+4)/4 and (x+8)/4, which must be
open air above the floor). Up to two lifts per room: the first is drawn
with hardware player 3, the second with the four missiles (the hardware's
"fifth player", in the grey of the pipes).

background: how deep into Dominion the room is (Josh): "rock" for the
outer rooms cut into the mountain, "panels" deeper inside the base.
"""

ROOMS = [
    dict(name="outer cave", background="rock", exits=dict(right=2),
         map=[
             "########################################",  # 0
             "#......................................#",  # 1
             "#......................................#",  # 2
             "#......................................#",  # 3
             "#......................................#",  # 4
             "#......................................#",  # 5
             "#......................................#",  # 6
             "#......................................#",  # 7
             "#......................................#",  # 8
             "#....=========.........................#",  # 9   ledge D (top y = 72): only by the lift
             "#......................................#",  # 10
             "#......................................#",  # 11
             "#......................................#",  # 12
             "#..........................==========..#",  # 13  slab C (top y = 104), walk under
             "#......................................#",  # 14
             "#......................................#",  # 15
             "#...............=========..............#",  # 16  slab B (top y = 128), walk under
             "#......................................#",  # 17
             "#...........................xxxxxx.....#",  # 18  low tunnel roof (x 112..135, y 144..159):
             "#....=========..............xxxxxx......",  # 19  16 px clearance - duck through;
             "#....#########..........................",  # 20  door to room 1 (rows 19-21)
             "#....#########..........................",  # 21  step A (top y = 152)
             "#======================================#",  # 22  floor (top y = 176)
             "########################################",  # 23
         ],
         # one lift in the shaft at the far left (x 4..19), from the floor up
         # to the level of ledge D
         elevators=[dict(x=4, top=72, bottom=176, wait_bottom=60, wait_top=60)]),

    dict(name="inner hall", background="panels", exits=dict(left=5),
         map=[
             "########################################",  # 0
             "#......................................#",  # 1
             "#......................................#",  # 2
             "#......................................#",  # 3
             "#......................==========......#",  # 4   ledge H (top y = 32): from lift B's top
             "#......................................#",  # 5
             "#......................................#",  # 6
             "#......................................#",  # 7
             "#...===============....................#",  # 8   ledge E (top y = 64): from lift A's top
             "#......................................#",  # 9
             "#......................................#",  # 10
             "#......................................#",  # 11
             "#......................................#",  # 12
             "#......................................#",  # 13
             "#.........................======.......#",  # 14  ledge F (top y = 112): off either lift
             "#......................................#",  # 15
             "#......................................#",  # 16
             "#......................................#",  # 17
             "#......................................#",  # 18
             "........................=========......#",  # 19  step G (top y = 152); door to room 0
             ".......................................#",  # 20  (rows 19-21)
             ".......................................#",  # 21
             "#======================================#",  # 22  floor (top y = 176): the lift's
             "########################################",  # 23  shaft is in the walkway's path
         ],
         # lift A mid-room (x 76..91), floor to ledge E: a short wait at the
         # bottom and a long one at the top (Josh: vary the pauses); lift B
         # on the right (x 132..147), floor to ledge H, on its own timing
         elevators=[dict(x=76, top=64, bottom=176, wait_bottom=45, wait_top=90),
                    dict(x=132, top=32, bottom=176, wait_bottom=30, wait_top=70)]),
]

ROOMS.append(
    dict(name="guard post", background="panels", exits=dict(left=0, right=3),
         map=[
             "########################################",  # 0
             "#......................................#",  # 1
             "#......................................#",  # 2
             "#......................................#",  # 3
             "#......................................#",  # 4
             "#......................................#",  # 5
             "#......................................#",  # 6
             "#......................................#",  # 7  the drone flies a loop over the whole room (see path)
             "#......................................#",  # 8
             "#......................................#",  # 9
             "#....................====..............#",  # 10  perch (top y = 80)
             "#....................####..............#",  # 11
             "#....................####..............#",  # 12
             "#................====####===...........#",  # 13  stair 3 / far step 1 (top 104)
             "#................###########...........#",  # 14
             "#................###########...........#",  # 15
             "#............====###########===........#",  # 16  stair 2 / far step 2 (top 128)
             "#............##################........#",  # 17
             "#............##################........#",  # 18
             "........=====##################===.....B",  # 19  stair 1 / far step 3 (top 152); doors:
             "........##########################.....B",  # 20  left to room 0, right to room 3 -
             "........##########################.....B",  # 21  barred (B) until the drone is down
             "#======================================#",  # 22  floor (top y = 176)
             "########################################",  # 23
         ],
         elevators=[],
         # a Doom drone flying a loop over the whole room (1 px/frame toward
         # each point in turn, both axes at once): low over the far floor, up,
         # high over the perch, down over the left floor, back across level
         # with the perch. It bombs a hero below it and shoots one level
         # with it; 3 hits destroy it and open the barred door. A stepped
         # tower in the middle (its top, the perch, level with part of the
         # loop), stairs down and back up on both sides. (It starts over the
         # far floor, well clear of the left door - CUSHION; the right door
         # is barred while it flies.)
         drone=dict(path=[(140, 104), (140, 40), (88, 40), (20, 56), (20, 120),
                          (60, 72), (112, 64)])))

ROOMS.append(
    dict(name="sentry hall", background="panels", exits=dict(left=2, right=4),
         map=[
             "########################################",  # 0
             "#......................................#",  # 1
             "#......................................#",  # 2
             "#......................................#",  # 3
             "#......................................#",  # 4
             "#......................................#",  # 5
             "#......................................#",  # 6
             "#......................................#",  # 7
             "#......................................#",  # 8
             "#......................................#",  # 9
             "#......................................#",  # 10
             "#......................................#",  # 11
             "#......................................#",  # 12
             "#...........................###CCCC#####",  # 13  roof (top 104) over the chamber; its
             "#...........................#..........#",  # 14  cracked plates (C) give way to a dive
             "#...........................#..........#",  # 15
             "#.......................====#....==....#",  # 16  stair 2 (top 128); ledge S2 under the hole
             "#.......................#####..........#",  # 17
             "#.......................#####..........#",  # 18
             "....................====#####..==.......",  # 19  stair 1 (top 152); ledge S1 under the hole
             "....................#########...........",  # 20  (crawl under it); doors: left to room 2,
             "....................#########...........",  # 21  right to room 1
             "#======================================#",  # 22  floor (top y = 176)
             "########################################",  # 23
         ],
         elevators=[],
         # Jake's melee (Josh, 2026-12-02; after v34: a dive from a jump):
         # a sentry robot walks the floor between the left door and the
         # stairs (well clear of the door - CUSHION) - armoured (shots
         # bounce off), it hurts to touch; a dive's shockwave along the
         # floor, or diving onto it, knocks it over. Up the stairs, the
         # chamber with the way on is roofed over: dive onto the cracked
         # plates to drop in. Inside, ledges lead back up through the hole.
         # Its patrol (Josh, after v36: less rhythmic): legs of (where it
         # walks to, frames it then stands there), round and round from x1
         # - uneven turns, a double-take, pauses of different lengths.
         sentry=dict(x1=56, x2=70, y=176,
                     path=[(70, 20), (63, 40), (67, 12), (56, 28),
                           (61, 0), (59, 16), (70, 0), (56, 36)])))

ROOMS.append(
    # Ace's jet hop (Josh, 2026-12-03): a strip of live floor too wide for
    # any jump (a running jump carries 42 px; the strip is 56) - only Ace's
    # hop (74 px) gets over it, either way: jump, fire + the way to go, and
    # he hops as he lands. Room order: sentry hall (3) -> here -> inner
    # hall (1).
    dict(name="live floor", background="panels", exits=dict(left=3, right=5),
         map=["########################################"]                  # 0
             + ["#......................................#"] * 18             # 1-18
             + ["........................................"] * 3              # 19-21 doors: left to
             + ["#=============ZZZZZZZZZZZZZZ===========#",                  # 22 room 3, right to 1
                "########################################"],                # 23
         elevators=[]))

ROOMS.append(
    # Max's melee (Josh, 2026-12-03): a cracked wall (C) only his shoulder
    # charge breaks, then a window high in the next wall - its sill 32 px
    # up, and a jump reaches 30: push the crate (16 px tall) under it, climb
    # it, and through. A step on the far side leads back up to the window.
    # Room order: live floor (4) -> here -> inner hall (1).
    dict(name="breach", background="panels", exits=dict(left=4, right=1),
         map=[
             "########################################",  # 0
             "#........##...............##...........#",  # 1
             "#........##...............##...........#",  # 2
             "#........##...............##...........#",  # 3
             "#........##...............##...........#",  # 4
             "#........##...............##...........#",  # 5
             "#........##...............##...........#",  # 6
             "#........##...............##...........#",  # 7
             "#........##...............##...........#",  # 8
             "#........##...............##...........#",  # 9
             "#........##...............##...........#",  # 10
             "#........##...............##...........#",  # 11
             "#........##...............##...........#",  # 12
             "#........##...............##...........#",  # 13
             "#........##...............##...........#",  # 14
             "#........##............................#",  # 15 the window (rows 15-17)
             "#........CC............................#",  # 16 the cracked wall (C, rows 16-21):
             "#........CC............................#",  # 17 Max's charge breaks it
             "#........CC...............##...........#",  # 18 the window's sill (top y = 144)
             ".........CC...............######........",  # 19 the step back up (top y = 152);
             ".........CC...............######........",  # 20 doors (rows 19-21): left to room 4,
             ".........CC...............######........",  # 21 right to room 1
             "#======================================#",  # 22 floor (top y = 176)
             "########################################",  # 23
         ],
         elevators=[],
         # the crate: 2 x 2 cells, its top-left cell at (row, col); 'solved':
         # where it goes for the climb (the reachability check assumes it
         # there, as it assumes a room's other challenges done)
         crate=dict(col=12, row=20, solved=24)))

# The test hall (v59, Josh 2026-12-07: a room to judge the enemy tricks in
# Altirra and on the 800XL before they become rules). Not on any path:
# T on the keyboard puts all three heroes here (and T again back to the
# game's start). Three floors - the ground, a middle walkway (top 128), a
# top walkway (top 80) - joined by steps. On each floor, smooth enemies
# reusing player 3 (a band of the screen each: the display list changes
# its position and colour between the floors); on the middle floor two
# that share player 3 by turns (flicker). And coarse enemies: wall guns
# (character graphics, light grey - PF2 is that grey in this room) firing
# along each floor. For now they're all for the look: harmless. (v60, Josh:
# a patrolling enemy stops at steps - its route stays off scenery.)
ROOMS.append(
    dict(name="test hall", background="panels", exits=dict(),
         map=[
             "########################################",  # 0
             "#......................................#",  # 1
             "#......................................#",  # 2
             "#......................................#",  # 3
             "#......................................#",  # 4   band 0 (lines 0-87): a skimmer
             "#......................................#",  # 5   over the top walkway
             "#......................................#",  # 6
             "#......................................#",  # 7
             "#......................................#",  # 8
             "#......................................#",  # 9   gun (right wall) fires left
             "#.........=============================#",  # 10  top walkway (top 80)
             "#......................................#",  # 11  band 1 (lines 88-135): two
             "#......................................#",  # 12  crawlers on the middle walkway,
             "#=====.................................#",  # 13  by turns; step up (top 104)
             "######.................................#",  # 14
             "######.................................#",  # 15  gun (right wall) fires left
             "#===========================...........#",  # 16  middle walkway (top 128)
             "#......................................#",  # 17  band 2 (lines 136-191): a
             "#......................................#",  # 18  skimmer over the ground
             "#..............................====....#",  # 19  step up (top 152)
             "#..............................####....#",  # 20
             "#..............................####....#",  # 21  gun (left wall) fires right
             "#======================================#",  # 22  floor (top 176)
             "########################################",  # 23
         ],
         elevators=[],
         spawn=(18, 156),
         # the wall guns: (row, col, which way they fire: 1 right, -1 left)
         guns=[(21, 0, 1), (15, 39, -1), (9, 39, -1)],
         # the bands of player 3: (first line, colour, its enemies); each
         # enemy: (shape, y, x from, x to); two in a band: by turns
         bands=[(0, 0xC8, [("skimmer", 58, 40, 140)]),
                (88, 0x36, [("crawler", 120, 24, 60), ("crawler", 120, 70, 104)]),
                (136, 0x68, [("skimmer", 150, 20, 116)])]))
TEST_HALL = len(ROOMS) - 1

# The jammer room (v65 the jammer hall; v66, Josh 2026-12-11: the
# machine commands the room - hung at the top centre from the ceiling,
# solid, a mini-boss). In it the heroes' guns are jammed (fire: a dud, the
# arm still out, the machine's lamps flashing fast). A thin energy shield
# round the machine ('B' cells: solid while the room is locked, like a
# barred door's barrier); the room's other challenge - here its sentry,
# knocked over with a melee move (Jake's dive, Ace's hop, Max's charge) -
# done, the shield dissolves as the door's barrier does (its sound too),
# the jamming stops, and the machine starts dropping electric charges
# (zig-zagging, drifting the hero's way) till it's shot JM_HP times. No
# lifts here: their characters are this room's own (the machine's pole and
# shield). J on the keyboard puts the heroes here (J again: back to the
# game's start). Not on any path.
ROOMS.append(
    dict(name="jammer room", background="panels", exits=dict(),
         map=[
             "########################################",  # 0
             "#..................x...................#",  # 1   the pole (from the ceiling)
             "#................BBxBB.................#",  # 2   the shield's top
             "#................BxxxB.................#",  # 3   the machine (3 x 3), the
             "#................BxxxB.................#",  # 4   shield's sides
             "#................BxxxB.................#",  # 5
             "#................BBBBB.................#",  # 6   the shield's bottom
             "#......................................#",  # 7
             "#......................................#",  # 8
             "#......................................#",  # 9
             "#......................................#",  # 10
             "#......................................#",  # 11
             "#......................................#",  # 12
             "#......................................#",  # 13
             "#......................................#",  # 14
             "#......................................#",  # 15
             "#========..............................#",  # 16  a walkway (top 128; v67: short
                                                              #     of the step - a clear jump)
             "#......................................#",  # 17
             "#......................................#",  # 18
             "#..........===.........................#",  # 19  a step up to it (top 152)
             "#..........###.........................#",  # 20
             "#..........###.........................#",  # 21
             "#======================================#",  # 22  floor (top 176)
             "########################################",  # 23
         ],
         elevators=[],
         spawn=(8, 156),
         # the machine: its top-left cell (row, col); the pole above it at
         # col + 1 from row 1; the shield round it, one cell out
         jammer=dict(row=3, col=18),
         # the sentry: on the floor, right of the machine (CUSHION from the
         # heroes' spawn), an uneven patrol
         sentry=dict(x1=96, x2=140, y=176,
                     path=[(140, 24), (118, 40), (128, 10), (96, 30),
                           (110, 0), (104, 18), (140, 0), (96, 36)])))
JAM_HALL = len(ROOMS) - 1
# Outside the hub (v70, Dominion step 5; design.md "Where the Centurions
# are together"): the three Centurions stand together before the hub's
# wall; the player switches to Max and charges its cracked part (C: stacked
# cracks - Max's charge breaks them) - the breach; through it all three go
# into the hub together. H on the keyboard puts the three here (H again:
# back to the game's start). "together" rooms: the two waiting Centurions
# are drawn into the room (background characters, the room's colours), no
# enemies, so switching here needs no shield and no timers run; going
# through a door, the other two come along.
ROOMS.append(
    dict(name="outside hub", background="panels", exits=dict(right=9), test=True, together=True,
         map=[
             "########################################",  # 0
             "#.................................##...#",  # 1   the hub's outer wall (2 thick),
             "#.................................##...#",  # 2   its door beyond it
             "#.................................##...#",  # 3
             "#.................................##...#",  # 4
             "#.................................##...#",  # 5
             "#.................................##...#",  # 6
             "#.................................##...#",  # 7
             "#.................................##...#",  # 8
             "#.................................##...#",  # 9
             "#.................................##...#",  # 10
             "#.................................##...#",  # 11
             "#.................................##...#",  # 12
             "#.................................##...#",  # 13
             "#.................................##...#",  # 14
             "#.................................##...#",  # 15
             "#.................................CC...#",  # 16  its cracked part (C, rows 16-21):
             "#.................................CC...#",  # 17  Max's charge breaks it - the
             "#.................................CC...#",  # 18  breach
             "#.................................CC....",  # 19  the door into the hub (rows
             "#.................................CC....",  # 20  19-21)
             "#.................................CC....",  # 21
             "#======================================#",  # 22  floor (top 176)
             "########################################",  # 23
         ],
         elevators=[],
         spawn=(18, 156)))
OUTSIDE_HUB = len(ROOMS) - 1

# The hub (v70: a placeholder - all three come in together through the
# breach; its three doors (two in the side walls, one up top by a lift),
# the self-destruct countdown and the doors sealing come next build).
ROOMS.append(
    dict(name="hub", background="panels", exits=dict(left=8), test=True, together=True,
         map=[
             "########################################",  # 0
             "#......................................#",  # 1
             "#......................................#",  # 2
             "#......................................#",  # 3
             "#......................................#",  # 4
             "#......................................#",  # 5
             "#......................................#",  # 6
             "#......................................#",  # 7
             "#......................................#",  # 8
             "#......................................#",  # 9
             "#......................................#",  # 10
             "#......................................#",  # 11
             "#......................................#",  # 12
             "#......................................#",  # 13
             "#......................................#",  # 14
             "#......................................#",  # 15
             "#......................................#",  # 16
             "#......................................#",  # 17
             "#......................................#",  # 18
             ".......................................#",  # 19  the breach (from outside;
             ".......................................#",  # 20  shut behind them: its back
             ".......................................#",  # 21  door)
             "#======================================#",  # 22  floor (top 176)
             "########################################",  # 23
         ],
         elevators=[]))
HUB = len(ROOMS) - 1
assert ROOMS[OUTSIDE_HUB]["exits"]["right"] == HUB
# together rooms: all three come through a door together, the others at
# these px behind the one in control (ARRIVE + 24, + 48)
TOG_GAP = 24

# the machine (Josh, v66): shots to destroy it (a drone takes 3); its
# charges: fall this many px a frame (drifting 1 px a frame the hero's way),
# one at a time, this many frames apart
JM_HP = 5
CHG_V = 2
CHG_CD = 40

# Josh (after v34): arriving through a door, a hero gets room to get his
# bearings - no enemy right on top of him, at least in the early rooms of
# Dominion Descent (harsher drops may come later in that phase). Checked
# below: a sentry's whole stretch, and a drone's starting point, stay this
# many px clear of where the heroes arrive.
CUSHION = 32

START_ROOM = 0
START_SPAWN = (100, 156)      # sprite left edge x, top y: on the floor, clear air above

# The three heroes (Dominion Descent), in switching order (space bar: Jake
# -> Ace -> Max -> Jake), with where they stood up to v54: all three in the
# first room, Jake in control at START_SPAWN (CAVE_START below).
HEROES = [("Jake", START_SPAWN), ("Ace", (60, 156)), ("Max", (84, 156))]

# Where each hero starts the game (v55, Josh: three heroes, three places -
# each Centurion in his own room; space jumps to the next one, in his room,
# exactly where he was left): (room, x, y), in switching order. Jake (in
# control) in the guard post, Ace by the live floor, Max in the breach room.
START = [(2, 18, 156), (4, 40, 156), (5, 18, 156)]
# The tests' layouts (placed by the harness through the cartridge's Place):
# all three in the first room, as up to v54; and the usual one - Jake in the
# first room (the whole way through the rooms ahead of him), Ace and Max
# where the game starts them.
CAVE_START = [(START_ROOM, _x, _y) for _, (_x, _y) in HEROES]
TEST_START = [(START_ROOM,) + START_SPAWN] + START[1:]
# the jammer room, as J puts the heroes there (make_assets.py jh_lay)
JAM_START = [(JAM_HALL, ROOMS[JAM_HALL]["spawn"][0] + 24 * k, ROOMS[JAM_HALL]["spawn"][1]) for k in range(3)]
# outside the hub, as H puts the heroes there (v70; make_assets.py hb_lay)
HUB_START = [(OUTSIDE_HUB, ROOMS[OUTSIDE_HUB]["spawn"][0] + TOG_GAP * k, ROOMS[OUTSIDE_HUB]["spawn"][1])
             for k in range(3)]

# Arriving through a door, the hero stands at the first px of these, on the
# floor (left door, right door). Up to v54 all three travelled together and
# the other two stood behind him (the other px); since v55 each hero goes
# through doors alone - the others stay where they were left.
ARRIVE = {"left": (18, 9, 0), "right": (135, 144, 153)}
ARRIVE_Y = 176 - 20


def standing_spot_ok(room, x, y=ARRIVE_Y):
    """A hero can wait at (x, y): clear air for his box, solid floor under
    his feet, and his drawn cells (3 columns) clear of the lift's shaft."""
    m = room["map"]
    cols = {(x + 1) >> 2, (x + 6) >> 2}
    rows = range(y >> 3, (y + 19) // 8 + 1)
    clear = all(m[r][c] in ".B" for r in rows for c in cols)   # (a barrier is open by then)
    floor = all(m[(y + 20) >> 3][c] in SOLID_CELLS for c in cols)
    cl = x & 0xFC
    away = all(cl > ev["x"] + EV_W - 1 or cl + 11 < ev["x"] for ev in room["elevators"])
    return clear and floor and away and 0 <= x <= 153

SOLID_CELLS = "#=xD"          # (D: a back door, shut - v68)
CEILING_ONLY = "x"
EV_W = 16
FLOOR_ROW = 22
DOOR_X = {"left": 0, "right": 153}    # where Jake appears coming through a door


def door_rows(room, side):
    """Rows of the door cells in the room's left or right wall (open, or
    barred by 'B' until the room's challenge is done)."""
    c = 0 if side == "left" else 39
    return [r for r in range(len(room["map"])) if room["map"][r][c] in ".BD"]


# Who has to get through each room (v67, Josh: each Centurion his own path,
# some challenges only his own melee gets him past). The reach checker
# proves each room once per Centurion named here, with his own moves only:
# J Jake (his dive breaks cracked floor plates), A Ace (his jet hop
# crosses live floor), M Max (his charge breaks cracked walls, he pushes
# crates). Today's rooms: Jake's start and the rooms behind it; Ace's
# live floor; Max's breach; the hall beyond, where Ace and Max meet; the
# test rooms, where J / T put all three.
ROOM_HEROES = {"outer cave": "J", "inner hall": "AM", "guard post": "J", "sentry hall": "J",
               "live floor": "A", "breach": "M", "test hall": "JAM", "jammer room": "JAM",
               "outside hub": "M", "hub": "JAM"}   # (v70: only Max breaks the hub's wall)
HERO_LETTERS = "JAM"


def crack_breaker(i):
    """Who breaks room i's cracked plates: cracks in one row are floor
    plates (Jake's dive); stacked down rows, a wall (Max's charge)."""
    rows = {r for r, row in enumerate(ROOMS[i]["map"]) if "C" in row}
    if not rows:
        return None
    return "J" if len(rows) == 1 else "M"


def hero_starts(i, k):
    """Where hero k (0 Jake, 1 Ace, 2 Max) can be standing as he comes
    into room i: through each of its doors; his own start spot if the game
    starts him here; in a room without doors, where T / J put him (its
    spawn, 24 px apart)."""
    if not ROOMS[i]["exits"] or (ROOMS[i].get("together") and "spawn" in ROOMS[i]):
        x, y = ROOMS[i]["spawn"]                  # (v70: outside the hub, where H
        return [(x + 24 * k, y)]                  #  puts them)
    out = entries(i)
    r, x, y = START[k]
    if r == i:
        out = [(x, y)] + out
    if i == START_ROOM and not out:              # (the first room, before the
        out = [START_SPAWN]                      #  heroes had rooms of their own)
    return out


def entries(i):
    """Where Jake stands on arriving in room i: (x, y) per door with a
    neighbour behind it (feet on the floor below the door); a room without
    doors (the test hall): its spawn."""
    if "spawn" in ROOMS[i] and (not ROOMS[i]["exits"] or ROOMS[i].get("together")):
        return [ROOMS[i]["spawn"]]
    out = []
    for side in ("left", "right"):              # (v68: in only through its back
        if side in ROOMS[i]["exits"] and side == ROOMS[i].get("back"):   # door - where
            rows = door_rows(ROOMS[i], side)     # the game puts him, ARRIVE)
            out.append((ARRIVE[side][0], (max(rows) + 1) * 8 - 20))
    return out


for _i, _room in enumerate(ROOMS):
    _m = _room["map"]
    _room["heroes"] = ROOM_HEROES[_room["name"]]        # (every room says who)
    _room.setdefault("together", False)
    # a together room: no lifts (the waiting heroes' characters take the
    # lifts' codes in its own character set) and no enemies
    assert not _room["together"] or not (_room["elevators"] or _room.get("drone")
                                         or _room.get("sentry") or _room.get("jammer")), _room["name"]
    assert _room["heroes"] and set(_room["heroes"]) <= set(HERO_LETTERS), _room["name"]
    assert 0 <= len(_room["elevators"]) <= 2, _room["name"]
    _room.setdefault("drone", None)
    _room.setdefault("sentry", None)
    _room.setdefault("crate", None)
    # the sentry walks on player 3 like a drone flies: one or the other, and
    # no lifts
    assert not (_room["sentry"] and (_room["drone"] or _room["elevators"])), _room["name"]
    # combat budget (design.md): a room with a drone has no lifts (the
    # drone takes player 3, its bombs and the hero's shots the missiles)
    assert not (_room["drone"] and _room["elevators"]), _room["name"]
    # barriers: a barred door (a drone's room), or a jammer's shield (v66)
    assert ("B" in "".join(_room["map"])) == bool(_room["drone"] or _room.get("jammer")), _room["name"]
    # the cushion on arrival (Josh, after v34)
    for _side in _room["exits"]:
        _ax = ARRIVE[_side]
        _x0, _x1 = min(_ax), max(_ax) + 6                 # the heroes' boxes
        if _room["sentry"]:
            _sn = _room["sentry"]
            # its patrol stays on its stretch and comes back to where it starts
            assert all(_sn["x1"] <= _x <= _sn["x2"] and 0 <= _w <= 255 for _x, _w in _sn["path"]), _room["name"]
            assert _sn["path"][-1][0] == _sn["x1"] and 1 <= len(_sn["path"]) <= 32, _room["name"]
            assert _sn["x1"] >= _x1 + CUSHION or _sn["x2"] + 7 <= _x0 - CUSHION, (_room["name"], _side)
        if _room["drone"]:
            _dx, _dy = _room["drone"]["path"][0]
            assert (_dx >= _x1 + CUSHION or _dx + 7 <= _x0 - CUSHION
                    or _dy + 7 <= ARRIVE_Y - CUSHION), (_room["name"], _side)
    # the barrier is where the code draws it and kills on touch (SetBarrier,
    # DoorTouch: column 39, rows 19-21) - in a jammer room, round the machine
    # (make_assets.py jam_layout checks those cells)
    if not _room.get("jammer"):
        assert [(r, c) for r, row in enumerate(_room["map"]) for c, ch in enumerate(row) if ch == "B"] in (
            [], [(19, 39), (20, 39), (21, 39)]), _room["name"]
    assert len(_m) == 24 and all(len(r) == 40 for r in _m), _room["name"]
    assert _m[FLOOR_ROW].strip("#=Z") == "", _room["name"]   # (live floor counts as floor)
    for _side, _c in (("left", 0), ("right", 39)):
        _open = door_rows(_room, _side)
        assert bool(_open) == (_side in _room["exits"]), (_room["name"], _side)
        if _open:
            _other = ROOMS[_room["exits"][_side]]
            _back = "right" if _side == "left" else "left"
            assert _other["exits"].get(_back) == _i, (_room["name"], _side)
            assert door_rows(_other, _back) == _open, ("doors don't line up", _room["name"])
            assert max(_open) == FLOOR_ROW - 1 and len(_open) >= 3, _room["name"]

for _name, (_x, _y) in HEROES:
    assert standing_spot_ok(ROOMS[START_ROOM], _x, _y), _name
for _r, _x, _y in START:
    assert standing_spot_ok(ROOMS[_r], _x, _y), (_r, _x)
for _i, _room in enumerate(ROOMS):
    for _side in _room["exits"]:
        if _room["together"] and _side == "right":
            continue                    # (v70: the way on out of the hub's outside - nobody comes in by it)
        for _x in ARRIVE[_side]:
            assert standing_spot_ok(_room, _x), (_room["name"], _side, _x)

# ---- the way through (v68, Dominion step 4; design.md: forward only) ----
# Each room's forward door is the way on (FORWARD: today all of them go
# right, the order the rooms were built in); its other door, its back door,
# is shut: 'D' cells, solid (SOLID_CELLS), drawn as a shutter - a hero
# coming through it arrives inside (ARRIVE, 18 px in) and it slams shut
# behind him (the look and the sound only: it's solid from the start).
# Each room names its challenge - what has to be done in it - and the game
# keeps a done flag per room: a hero dying in a room whose challenge isn't
# done gets the room back as he found it (enemies back, cracked plates
# whole, the crate where it started); done, it stays done.
FORWARD = {}                        # room name -> "left" / "right" (default right)
CHALLENGE = {"guard post": "drone", "sentry hall": "sentry", "breach": "crate",
             "jammer room": "jammer"}
CHALLENGES = ["drone", "sentry", "crate", "jammer"]   # (codes 1-4; 0: none)
for _i, _room in enumerate(ROOMS):
    _fw = FORWARD.get(_room["name"], "right")
    _bk = "left" if _fw == "right" else "right"
    _room["forward"] = _fw if _fw in _room["exits"] else None
    _room["back"] = _bk if _bk in _room["exits"] else None
    _room["challenge"] = CHALLENGE.get(_room["name"])
    assert _room["challenge"] in [None] + CHALLENGES, _room["name"]
    if _room["back"]:
        _c = 0 if _bk == "left" else 39
        _room["map"] = [row[:_c] + ("D" if r in door_rows(_room, _bk) else row[_c]) + row[_c + 1:]
                        for r, row in enumerate(_room["map"])]
        assert ARRIVE[_bk][0] >= 8 if _bk == "left" else ARRIVE[_bk][0] + 7 <= 151   # (clear of it)

# the first room, under its old names (tests and tools written for one room)
TEST_ROOM = ROOMS[0]["map"]
TEST_SPAWN = START_SPAWN
TEST_ELEVATORS = ROOMS[0]["elevators"]
TEST_BACKGROUND = ROOMS[0]["background"]
