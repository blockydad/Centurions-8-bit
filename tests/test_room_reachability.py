"""Josh's level rule: every surface needed in normal play must be reachable,
in every room, from every way into it; and every door must be reachable,
so Jake can always go on and come back.
The planner plays out real moves (jumps, ducking, waiting for and riding the
lift, going through doors) with the verified movement model
(tests/test_physics_model.py).
Note: each room takes ~30-40 s."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
from rooms import ROOMS, entries  # noqa: E402
from reach import analyze  # noqa: E402


def needed_unreachable(surf):
    return [(t["y"], t["x0"], t["x1"]) for t in surf if not t["reachable"] and not t["ceiling_only"]]


class Reachability(unittest.TestCase):
    def check_room(self, i):
        surf, lifts, doors = analyze(i)
        self.assertEqual(needed_unreachable(surf), [], ROOMS[i]["name"])
        self.assertEqual(lifts, set(range(1, len(ROOMS[i]["elevators"]) + 1)), ROOMS[i]["name"])
        self.assertEqual(doors, set(ROOMS[i]["exits"]), ROOMS[i]["name"])

    def test_room_0_outer_cave(self):
        self.check_room(0)

    def test_room_1_inner_hall(self):
        self.check_room(1)

    def test_room_2_guard_post(self):
        self.check_room(2)

    def test_room_3_sentry_hall(self):
        self.check_room(3)

    def test_room_4_live_floor(self):
        self.check_room(4)

    def test_only_aces_hop_crosses_the_live_floor(self):
        # Control (Josh, 2026-12-03): without Ace's jet hop, the far side of
        # room 4's live floor is out of reach from either door.
        for (x, y), side in zip(entries(4), ("left", "right")):
            surf, _, doors = analyze(4, starts=[(x, y)], kick=False)
            self.assertEqual(doors, {side})                 # only back the way he came
            self.assertEqual(len(needed_unreachable(surf)), 1)   # the far floor
            surf, _, doors = analyze(4, starts=[(x, y)])        # Ace's hop: across
            self.assertEqual((doors, needed_unreachable(surf)), ({"left", "right"}, []))

    def test_room_5_breach(self):
        self.check_room(5)

    def test_room_6_test_hall(self):
        self.check_room(6)

    def test_the_window_needs_maxs_crate(self):
        # Control (Josh, 2026-12-03): with the crate left where it starts,
        # the window - and the right door - are out of reach from the left.
        (x, y), _ = entries(5)
        surf, _, doors = analyze(5, starts=[(x, y)], crate_at=ROOMS[5]["crate"]["col"])
        self.assertEqual(doors, {"left"})
        surf, _, doors = analyze(5, starts=[(x, y)])        # pushed under the window
        self.assertEqual((doors, needed_unreachable(surf)), ({"left", "right"}, []))

    def test_every_room_can_be_entered(self):
        # every room but the first has at least one door in (from a room
        # that exists), and the doors' arrival spots are on the floor
        for i in range(1, len(ROOMS)):
            self.assertTrue(entries(i), ROOMS[i]["name"])

    def test_checker_needs_the_lift_to_reach_ledge_d(self):
        # Control: a lift that only rises 8 px can't carry Jake up to ledge D
        # (top y=72), so the checker must report D as out of reach.
        weak = [dict(ROOMS[0]["elevators"][0], top=168)]
        surf, _, _ = analyze(0, elevators=weak)
        self.assertEqual(needed_unreachable(surf), [(72, 20, 55)])


if __name__ == "__main__":
    unittest.main()
