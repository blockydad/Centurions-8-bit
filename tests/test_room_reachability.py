"""Josh's level rule: every surface needed in normal play must be reachable.
The planner plays out real moves (jumps, ducking, waiting for and riding the
lift) with the verified movement model (tests/test_physics_model.py).
Note: each analysis takes ~30-40 s."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
from rooms import TEST_ROOM, TEST_SPAWN, TEST_ELEVATORS  # noqa: E402
from reach import analyze  # noqa: E402


def needed_unreachable(surf):
    return [(t["y"], t["x0"], t["x1"]) for t in surf if not t["reachable"] and not t["ceiling_only"]]


class Reachability(unittest.TestCase):
    def test_test_room_everything_needed_is_reachable(self):
        surf, lift = analyze(TEST_ROOM, TEST_SPAWN, TEST_ELEVATORS)
        self.assertEqual(needed_unreachable(surf), [])
        self.assertTrue(lift)

    def test_checker_needs_the_lift_to_reach_ledge_d(self):
        # Control: a lift that only rises 8 px can't carry Jake up to ledge D
        # (top y=72), so the checker must report D as out of reach.
        weak = [dict(TEST_ELEVATORS[0], top=168)]
        surf, _ = analyze(TEST_ROOM, TEST_SPAWN, weak)
        self.assertEqual(needed_unreachable(surf), [(72, 20, 55)])


if __name__ == "__main__":
    unittest.main()
