"""Josh's level rule: every surface needed in normal play must be reachable,
in every room, from every way into it; and every door must be reachable.
v67: each Centurion separately - a room is proven once for each hero who
must get through it (rooms.py ROOM_HEROES), with his own moves only (Josh:
each has his own path, with challenges only his melee gets past). The
tests are made from the room list, so a new room can't be left out (v66's
jammer room was: its pocket trapped Jake and Ace).
The planner plays out real moves (jumps, ducking, waiting for and riding the
lift, going through doors) with the verified movement model
(tests/test_physics_model.py).
Note: each room takes ~30-60 s per hero."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
from rooms import ROOMS, entries, HERO_LETTERS, hero_starts, JAM_HALL  # noqa: E402
from reach import analyze  # noqa: E402

NAMES = {"J": "jake", "A": "ace", "M": "max"}


def needed_unreachable(surf):
    return [(t["y"], t["x0"], t["x1"]) for t in surf if not t["reachable"] and not t["ceiling_only"]]


def ways_on(i):
    """The doors a room must let him through (v68, forward only): its
    forward door - its back door is shut."""
    return {ROOMS[i]["forward"]} if ROOMS[i]["forward"] else set()


class Reachability(unittest.TestCase):
    def check_room(self, i, h):
        surf, lifts, doors = analyze(i, hero=h)
        what = f'{ROOMS[i]["name"]}, {NAMES[HERO_LETTERS[h]]}'
        self.assertEqual(needed_unreachable(surf), [], what)
        self.assertEqual(lifts, set(range(1, len(ROOMS[i]["elevators"]) + 1)), what)
        self.assertEqual(doors, ways_on(i), what)        # on - and never back

    def test_only_aces_hop_crosses_the_live_floor(self):
        # Control (Josh, 2026-12-03): without Ace's jet hop, the far side of
        # room 4's live floor is out of reach from its way in. (v68: the
        # door behind him is shut - no way back either.)
        (x, y), = entries(4)
        surf, _, doors = analyze(4, starts=[(x, y)], kick=False)
        self.assertEqual(doors, set())
        self.assertEqual(len(needed_unreachable(surf)), 1)   # the far floor
        surf, _, doors = analyze(4, starts=[(x, y)])        # Ace's hop: across
        self.assertEqual((doors, needed_unreachable(surf)), ({"right"}, []))

    def test_jake_alone_cant_cross_the_live_floor(self):
        # Control (v67): checked as Jake (no hop), the live floor stops him
        surf, _, doors = analyze(4, hero=0)
        self.assertEqual(doors, set())

    def test_the_window_needs_maxs_crate(self):
        # Control (Josh, 2026-12-03): with the crate left where it starts,
        # the window - and the right door - are out of reach from the left.
        (x, y), = entries(5)
        surf, _, doors = analyze(5, starts=[(x, y)], crate_at=ROOMS[5]["crate"]["col"])
        self.assertEqual(doors, set())
        surf, _, doors = analyze(5, starts=[(x, y)])        # pushed under the window
        self.assertEqual((doors, needed_unreachable(surf)), ({"right"}, []))

    def test_only_max_gets_through_the_breach(self):
        # Control (v67): checked as Jake or Ace, the breach's cracked wall
        # stands (only Max's charge breaks it) and the crate stays put: from
        # the left door, the right one is out of reach; as Max, through
        (x, y), = entries(5)
        for h in (0, 1):
            surf, _, doors = analyze(5, starts=[(x, y)], hero=h)
            self.assertEqual(doors, set(), h)
        surf, _, doors = analyze(5, starts=[(x, y)], hero=2)
        self.assertEqual(doors, {"right"})

    def test_v66s_jammer_room_trapped_jake_and_ace(self):
        # Control (v67): v66's jammer room - its walkway reaching over to the
        # step - left Jake and Ace in the pocket under it; Max got out
        old = [dict(d) for d in ROOMS]
        m = list(old[JAM_HALL]["map"])
        m[16] = "#==========" + m[16][11:]
        old[JAM_HALL]["map"] = m
        for h, trapped in ((0, True), (1, True), (2, False)):
            surf, _, _ = analyze(JAM_HALL, starts=hero_starts(JAM_HALL, h), defs=old, kick=h == 1,
                                 hero=h)
            self.assertEqual(bool(needed_unreachable(surf)), trapped, h)

    def test_back_doors_are_shut(self):
        # Control (v68, forward only): with its back door open, room 3
        # would let him go back the way he came; shut, it doesn't
        (x, y), = entries(3)
        surf, _, doors = analyze(3, starts=[(x, y)], hero=0)
        self.assertEqual(doors, {"right"})
        old = [dict(d) for d in ROOMS]
        old[3]["map"] = [r.replace("D", ".") for r in old[3]["map"]]
        surf, _, doors = analyze(3, starts=[(x, y)], defs=old, hero=0)
        self.assertEqual(doors, {"left", "right"})

    def test_every_room_says_who_must_get_through(self):
        for d in ROOMS:
            self.assertTrue(d["heroes"], d["name"])

    def test_every_room_can_be_entered(self):
        # every room but the first has a way in - its back door (v68), or
        # where T / J put the heroes - and each hero who must get through
        # it has somewhere to start from
        for i in range(1, len(ROOMS)):
            self.assertTrue(entries(i), ROOMS[i]["name"])
        for i, d in enumerate(ROOMS):
            for h in d["heroes"]:
                self.assertTrue(hero_starts(i, HERO_LETTERS.index(h)), (d["name"], h))

    def test_checker_needs_the_lift_to_reach_ledge_d(self):
        # Control: a lift that only rises 8 px can't carry Jake up to ledge D
        # (top y=72), so the checker must report D as out of reach.
        weak = [dict(ROOMS[0]["elevators"][0], top=168)]
        surf, _, _ = analyze(0, elevators=weak)
        self.assertEqual(needed_unreachable(surf), [(72, 20, 55)])


# one test per room per Centurion who must get through it - made from the
# room list (a room added is a room tested)
for _i, _d in enumerate(ROOMS):
    for _h in _d["heroes"]:
        _k = HERO_LETTERS.index(_h)
        _name = f'test_room_{_i}_{_d["name"].replace(" ", "_")}_{NAMES[_h]}'
        setattr(Reachability, _name, lambda self, i=_i, k=_k: self.check_room(i, k))


if __name__ == "__main__":
    unittest.main()
