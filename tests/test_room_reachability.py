"""Josh's level rule: every surface needed in normal play must be reachable.
The planner plays out real jumps with the verified movement model
(tests/test_physics_model.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
from rooms import TEST_ROOM, TEST_SPAWN  # noqa: E402
from reach import unreachable  # noqa: E402


class Reachability(unittest.TestCase):
    def test_test_room_everything_needed_is_reachable(self):
        self.assertEqual(unreachable(TEST_ROOM, TEST_SPAWN), [])

    def test_checker_catches_an_unreachable_platform(self):
        # The low block in the test room is too high to reach (Josh found this
        # in Altirra). Marked as a normal platform, the checker must flag it.
        room = [r.replace("x", "#") for r in TEST_ROOM]
        bad = unreachable(room, TEST_SPAWN)
        self.assertEqual([(b["y"], b["x0"], b["x1"]) for b in bad], [(144, 124, 143)])


if __name__ == "__main__":
    unittest.main()
