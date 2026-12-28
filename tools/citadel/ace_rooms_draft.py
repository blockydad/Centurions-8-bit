"""Ace's four Dominion rooms, draft maps for the mock-ups (Claude,
2026-12-27; design.md "The first 12 rooms"). Not in the cartridge yet:
tools/citadel/ace_rooms_mockups.py draws them and checks them with the
real movement model (reach.py) before Josh sees them.

Symbols as rooms.py ('#' block, '=' walkway, 'x' ceiling-only, 'B'
barrier, 'Z' live floor, 'D' the shut door behind him). Doors are at floor
level (rows 19-21), as the engine has them. Every walkway is held up:
joined to a wall or a block, or on a pillar.

Enemies (drawn by the mock-up, not cells): 'enemies' lists (kind, x, y)."""

A1 = dict(name="A1 the lift shaft", lift=dict(x=40, top=72, bottom=176, wait_bottom=50, wait_top=50),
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
    "#.............##############...........#",  # 9   the bulkhead's top (y 72)
    "#.............##############...........#",  # 10
    "#.............##############...........#",  # 11
    "#.............##############====.......#",  # 12  steps down its far side (y 96)
    "#.............##############...........#",  # 13
    "#.............##############...........#",  # 14
    "#.............##############======.....#",  # 15  (y 120)
    "#.............##############...........#",  # 16
    "#.............##############...........#",  # 17
    "#.............##############========...#",  # 18  (y 144)
    "D.............##############...........B",  # 19  in (shut behind him) / out (barred)
    "D.............##############...........B",  # 20
    "D.............##############...........B",  # 21
    "#======================================#",  # 22
    "########################################",  # 23
  ],
  cannon=(21, 12, "left"),                          # in the bulkhead's face, firing back at the door
  enemies=[("drone", 76, 52), ("drone", 128, 152)],
  note="Ace comes in at the floor; a sheer bulkhead blocks the way. The lift (the missiles, grey) "
       "carries him up beside it; a drone patrols over its top. Down the far side by three steps; a "
       "second drone guards the floor by the barred exit. A wall cannon in the bulkhead's face fires "
       "back along the floor at the door - duck its bolts or wreck it. Exit: both drones down.")

A2 = dict(name="A2 the mine gallery",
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
    "#.........====================.........#",  # 14  the gallery (y 112)
    "#.........###................###.......#",  # 15  on two piers
    "#.......#####................#####.....#",  # 16  steps (y 128)
    "#.......#####................#####.....#",  # 17
    "#.......#####................#####.....#",  # 18
    "D.....#######................#######...B",  # 19  steps (y 152)
    "D.....#######................#######...B",  # 20
    "D.....#######................#######...B",  # 21
    "#============ZZZZZZZZZZZZZZZZ==========#",  # 22  live floor between the piers
    "########################################",  # 23
  ],
  mines=[(13, 19), (21, 3)],                         # (row, col): on the gallery; by the exit
  enemies=[("sentry", 100, 96), ("probe", 80, 48)],
  note="Live floor fills the pit between two piers, so the way on is up the steps and along the "
       "gallery. A sentry patrols the gallery past a floor mine: shoot the mine as it rattles by "
       "and the blast takes it out. A hover probe drifts overhead, firing down; another mine "
       "waits by the exit, to hop. Exit: the sentry and the probe gone.")

A3 = dict(name="A3 the chasm",
  map=[
    "########################################",  # 0
    "#..........xxxxxxxxxxxxxxxxxxx.........#",  # 1   a girder hung from the roof
    "#..........xxxxxxxxxxxxxxxxxxx.........#",  # 2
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
    "#.........##.............########......#",  # 17  the near ledge / the far pillar (y 136)
    "#.........##.............########......#",  # 18
    "D.......####.............########......B",  # 19  a step up (y 152)
    "D.......####.............########......B",  # 20
    "D.......####.............########......B",  # 21
    "#===========ZZZZZZZZZZZZZ########ZZ====#",  # 22  the chasm floor is live
    "########################################",  # 23
  ],
  enemies=[("sentry", 112, 120), ("clinger", 76, 24)],
  note="A chasm floored with live plating. From the near ledge to the far pillar is 52 px - "
       "too far for a jump; only Ace's jet hop kick crosses it, and the kick knocks over the "
       "sentry patrolling the pillar as he lands. A clinger hangs from the girder over the gap "
       "and drops on him if he waits under it. Exit: the sentry down.")

A4 = dict(name="A4 the Traumatizer hall",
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
    "#.........=======.............=====....#",  # 14  the walkway / the far ledge (y 112)
    "#.........###..##.............##.......#",  # 15  on a block and a pillar / on its pier
    "#.........###..##.............##.......#",  # 16
    "#.......#####..##.............##.......#",  # 17  a step (y 136)
    "#.......#####..##.............##.......#",  # 18
    "D.....#######..##.............##.......B",  # 19  a step (y 152)
    "D.....#######..##.............##.......B",  # 20
    "D.....#######..##.............##.......B",  # 21
    "#============ZZ##ZZZZZZZZZZZZZ##=======#",  # 22
    "########################################",  # 23
  ],
  crusher=(3, 11),                                  # (row of the weight, first col): over the walkway
  enemies=[("sentry", 52, 96), ("drone", 88, 60), ("traumatizer", 140, 140)],
  note="Up onto a walkway where a sentry patrols under a hanging crusher - shoot the chain as it "
       "passes beneath. From the walkway's end, a jet hop kick (52 px, over live floor) reaches the "
       "far ledge; a drone patrols above the gap. The ledge's pier walls off the floor below, so "
       "the kick is the only way; then down to the floor, where the Traumatizer stands guard by the "
       "exit, stepping to and fro and firing from both arms - shoot it from the ledge or the floor, "
       "ducking its bolts. "
       "Exit: the Traumatizer destroyed.")

ROOMS_DRAFT = [A1, A2, A3, A4]
