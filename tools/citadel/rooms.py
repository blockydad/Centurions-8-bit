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
frame, pausing 'wait_bottom' / 'wait_top' frames at each end (each lift can
have its own timing - Josh: varied pauses make the patterns harder). Jake
can land on it from above and jump up through it from below (one-way); if
he stands on the ground under it as it comes down, he is squashed.
A hydraulic pipe, half the lift's width and centered under it, rises out of
the floor to hold it up; it is scenery (drawn as background characters in
cell columns (x+4)/4 and (x+8)/4, which must be open air above the floor).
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

# Background texture (tools/citadel/backgrounds.py), by how deep into
# Dominion the room is (Josh): "rock" for the outer rooms cut into the
# mountain, "panels" (bulkhead plates) deeper inside the base.
TEST_BACKGROUND = "rock"

# One lift in the shaft at the far left (x 4..19), from the floor up to the
# level of ledge D.
TEST_ELEVATORS = [dict(x=4, top=72, bottom=176, wait_bottom=60, wait_top=60)]
EV_W = 16

SOLID_CELLS = "#=x"
CEILING_ONLY = "x"

for _r in TEST_ROOM:
    assert len(_r) == 40
assert len(TEST_ROOM) == 24
