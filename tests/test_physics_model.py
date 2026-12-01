"""The Python movement model (tools/citadel/physics_model.py) must match the
real 6502 code exactly: same joystick input into both, compare every byte
of Jake's and the elevator's state on every frame. The reachability planner
relies on it.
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
from rooms import TEST_ROOM, TEST_ELEVATORS  # noqa: E402

FIELDS = ["px_f", "px", "py_f", "py", "vx_l", "vx_h", "vy_l", "vy_h",
          "grounded", "coyote", "jbuf", "held", "prev_up", "dir", "facing",
          "down_held", "ducking", "ev_y", "ev_t", "ev_s", "on_ev"]
L, R, U, D = pm.LEFT, pm.RIGHT, pm.UP, pm.DOWN


def read(a):
    b = a.mem(a.lbl["px_f"], len(FIELDS))
    d = dict(zip(FIELDS, b))
    return pm.S(px_f=d["px_f"], px=d["px"], py_f=d["py_f"], py=d["py"],
                vx=d["vx_l"] | d["vx_h"] << 8, vy=d["vy_l"] | d["vy_h"] << 8,
                grounded=d["grounded"], coyote=d["coyote"], jbuf=d["jbuf"],
                held=d["held"], prev_up=d["prev_up"], dir=d["dir"], facing=d["facing"],
                down_held=d["down_held"], ducking=d["ducking"], ev_y=d["ev_y"],
                ev_t=d["ev_t"], ev_s=d["ev_s"], on_ev=d["on_ev"])


def random_inputs(seed, n):
    """Bursts of human-like stick input: hold a direction/jump/duck a while."""
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        stick = rng.choice([0, L, R, U, U | L, U | R, R, L, D, D | L, D | R])
        out += [stick] * rng.randint(1, 30)
    return out[:n]


def to_lift_inputs():
    """Guided: onto step A, off its left end onto the lift, ride up, walk
    onto ledge D, ride back down, jump up through the lift."""
    seq = [L] * 40                                  # to step A's side
    seq += [U | L] * 30 + [0] * 20                  # jump onto step A
    seq += [L] * 40 + [0] * 30                      # off its left end: floor / lift
    seq += [0] * 200                                # ride (whatever the cycle)
    seq += [R] * 30 + [0] * 60                      # walk right (onto D if at the top)
    seq += [L] * 30 + [0] * 300                     # back onto the lift, ride down
    seq += [U] * 20 + [0] * 60 + [D] * 30 + [D | R] * 40
    return seq


class ModelMatchesCartridge(unittest.TestCase):
    def check(self, inputs, label):
        a = Atari()
        try:
            for i, f in enumerate(FIELDS):
                self.assertEqual(a.lbl[f], a.lbl["px_f"] + i, f"zero-page order changed: {f}")
            room = pm.Room(TEST_ROOM, TEST_ELEVATORS[0])
            a.run(30)
            model = read(a)
            prev = 0                 # the game acts on input one frame late
            for i, stick in enumerate(inputs):
                a.run(1, left=bool(stick & L), right=bool(stick & R),
                      up=bool(stick & U), down=bool(stick & D))
                model = pm.step(room, model, prev)
                prev = stick
                real = read(a)
                self.assertEqual(model, real, f"{label}, frame {i}")
        finally:
            a.close()

    def test_random_play_1(self):
        self.check(random_inputs(1, 1500), "seed 1")

    def test_random_play_2(self):
        self.check(random_inputs(2, 1500), "seed 2")

    def test_random_play_3(self):
        self.check(random_inputs(3, 1500), "seed 3")

    def test_guided_lift_ride(self):
        self.check(to_lift_inputs(), "lift ride")

    def test_guided_lift_then_random(self):
        self.check(to_lift_inputs()[:330] + random_inputs(4, 1200), "lift + seed 4")


if __name__ == "__main__":
    unittest.main()
