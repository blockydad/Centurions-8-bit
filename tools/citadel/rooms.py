"""Terror Citadel room maps: the one source for the asset generator, the
movement model, the reachability checker and the tests.

A room is 40 x 24 cells; each cell is 4 px wide and 8 px tall.
  '#'  stone block (solid)
  '='  stone ledge top (solid; same as '#' with a lit top edge)
  'x'  stone block meant only as a ceiling/decoration (solid) - the
       reachability check does not require Jake to be able to stand on it
  '.'  open air

Elevators are hardware sprites, not map cells: a 16 px wide lift whose top
surface runs between 'bottom' and 'top' (y of its top line) at 1 px per
frame, pausing 'wait' frames at each end. Jake can land on it from above
and jump up through it from below (one-way).
"""

TEST_ROOM = [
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
    "#..............................xxxxxx..#",  # 18  low tunnel roof (y 144..159):
    "#....=========.................xxxxxx..#",  # 19  16 px clearance - duck to get through
    "#....#########.........................#",  # 20  step A (top y = 152) rising from the floor
    "#....#########.........................#",  # 21
    "#======================================#",  # 22  floor (top y = 176)
    "########################################",  # 23
]
TEST_SPAWN = (100, 156)       # sprite left edge x, top y: on the floor, clear air above

# One lift in the shaft at the far left (x 4..19), from the floor up to the
# level of ledge D.
TEST_ELEVATORS = [dict(x=4, top=72, bottom=176, wait=60)]
EV_W = 16

SOLID_CELLS = "#=x"
CEILING_ONLY = "x"

for _r in TEST_ROOM:
    assert len(_r) == 40
assert len(TEST_ROOM) == 24
