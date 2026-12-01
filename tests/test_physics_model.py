"""The Python movement model (tools/citadel/physics_model.py) must match the
real 6502 code exactly: same random joystick input into both, compare every
byte of Jake's state on every frame. The reachability planner relies on it.
"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "citadel"))
from a8 import Atari  # noqa: E402
import physics_model as pm  # noqa: E402
from rooms import TEST_ROOM  # noqa: E402

FIELDS = ["px_f", "px", "py_f", "py", "vx_l", "vx_h", "vy_l", "vy_h",
          "grounded", "coyote", "jbuf", "held", "prev_up", "dir", "facing"]


def read(a):
    b = a.mem(a.lbl["px_f"], len(FIELDS))
    d = dict(zip(FIELDS, b))
    return pm.S(px_f=d["px_f"], px=d["px"], py_f=d["py_f"], py=d["py"],
                vx=d["vx_l"] | d["vx_h"] << 8, vy=d["vy_l"] | d["vy_h"] << 8,
                grounded=d["grounded"], coyote=d["coyote"], jbuf=d["jbuf"],
                held=d["held"], prev_up=d["prev_up"], dir=d["dir"], facing=d["facing"])


def random_inputs(seed, n):
    """Bursts of human-like stick input: hold a direction/jump for a while."""
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        stick = rng.choice([0, pm.LEFT, pm.RIGHT, pm.UP, pm.UP | pm.LEFT, pm.UP | pm.RIGHT,
                            pm.RIGHT, pm.LEFT])
        out += [stick] * rng.randint(1, 30)
    return out[:n]


class ModelMatchesCartridge(unittest.TestCase):
    def check(self, seed, n=900):
        # ZP layout must be contiguous in the order above
        a = Atari()
        try:
            for i, f in enumerate(FIELDS):
                self.assertEqual(a.lbl[f], a.lbl["px_f"] + i, f"zero-page order changed: {f}")
            room = pm.Room(TEST_ROOM)
            a.run(30)
            model = read(a)
            prev = 0                 # the game acts on input one frame late
            for i, stick in enumerate(random_inputs(seed, n)):
                a.run(1, left=bool(stick & pm.LEFT), right=bool(stick & pm.RIGHT), up=bool(stick & pm.UP))
                model = pm.step(room, model, prev)
                prev = stick
                real = read(a)
                self.assertEqual(model, real, f"seed {seed}, frame {i}")
        finally:
            a.close()

    def test_random_play_1(self):
        self.check(1)

    def test_random_play_2(self):
        self.check(2)

    def test_random_play_3(self):
        self.check(3)


if __name__ == "__main__":
    unittest.main()
