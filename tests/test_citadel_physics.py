"""Terror Citadel movement tests: run the real cartridge on a headless 800XL.

Run:  python3 -m unittest discover -s tests -v      (after tools/build.sh)

Room landmarks (tools/citadel/rooms.py):
  spawn x=100 on the floor, clear air above
  floor top y=176 -> standing py=156; walls: x 0..3 and 156..159 (door
  in the right wall at rows 19-21, to room 1)
  Ace waits at x=60, Max at x=84 (space bar switches)
  step A: x 20..55, top y=152 (standing py=132), rises from the floor
  slab B: x 64..99, top y=128, bottom y=135; slab C: x 108..147, top y=104
  low tunnel: roof x 112..135, y 144..159 (16 px over the floor: duck)
  ledge D: x 20..55, top y=72 (standing py=52): only by the lift
  lift: x 4..19, top line between y=176 and y=72, 1 px/frame, waits 60
Jake's box: x = px+1 .. px+6, y = py .. py+19 (py+8 .. py+19 ducked).
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "harness"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
from a8 import Atari as _Atari  # noqa: E402
from rooms import TEST_START, CAVE_START, START, JAM_START, ROOMS, JAM_HALL, TEST_HALL, HUB_START, OUTSIDE_HUB, HUB  # noqa: E402


def Atari(*args, heroes=TEST_START, **kw):
    """The cartridge with the heroes in the test layout (rooms.TEST_START:
    Jake in the first room, Ace and Max where the game starts them), unless
    'heroes' says otherwise (None: just as the game starts)."""
    return _Atari(*args, heroes=heroes, **kw)

FLOOR_Y = 156
# (v70: the picture moved up 8 lines) screenshot rows: the playfield's first
# line, the status line's first line; player memory row of playfield line 0
Y0 = 16
ST = Y0 + 192 + 4
VOFF = 24
ST_ROW = VOFF + 192 + 4     # the status line's first line in player memory
STEP_Y = 132
NFRAMES = 32        # Jake frames per facing (tools/citadel/make_assets.py ORDER)
WALK_MAX = 1.25


class RoomBase(unittest.TestCase):
    """Boots the cartridge; shared helpers (no tests here)."""
    HEROES_AT = TEST_START                   # where the heroes are (None: as the game starts)

    def setUp(self):
        self.a = Atari(heroes=self.HEROES_AT)
        for _ in range(100):                 # (power-on: till the game runs)
            if self.a.peek("frames"):
                break
            self.a.run(1)
        self.a.run(30)                       # boot and settle

    def tearDown(self):
        self.a.close()

    # helpers -------------------------------------------------------------
    def s(self):
        return self.a.state()

    def walk_to(self, x):
        """Walk toward x (sprite left edge), release in time, stop within ~4 px."""
        for _ in range(400):
            st = self.s()
            d = x - st["x"]
            if abs(d) <= 3:
                self.a.run(10)
                return
            self.a.run(1, right=d > 0, left=d < 0)
        self.fail("could not reach x=%s" % x)

    def onto_step(self):
        """From the spawn: walk left until clear of slab B (which overhangs
        x 64..99), then jump left onto step A."""
        while self.s()["x"] > 58:
            self.a.run(1, left=True)
        for i in range(30):                  # steer left only until landing
            self.a.run(1, up=True, left=self.s()["grounded"] == 0 or i == 0)
        self.a.run(20)
        self.assertEqual(self.s()["y"], STEP_Y)

    def replay(self, seq):
        """Feed a planner's input sequence (tests/test_physics_model.py) to
        the cartridge."""
        import test_physics_model as M
        for st in seq:
            self.a.run(1, left=bool(st & M.L), right=bool(st & M.R), up=bool(st & M.U),
                       down=bool(st & M.D), fire=bool(st & M.F), key=" " if st & M.K else None)

    def to_room_1(self):
        """Through the guard post (shooting its drone down) into room 1, as
        planned on the movement model."""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_1(p)
        self.replay(p.seq)
        self.a.run(2)                     # (the cartridge acts on the stick a frame late)
        self.assertEqual((self.a.peek("room"), self.a.peek("xfer")), (1, 0))
        self.a.run(20)

    def jump_track(self, hold, frames=70, **dirs):
        """Push the stick up (jump), hold it 'hold' frames, record y per frame."""
        ys = []
        for i in range(frames):
            self.a.run(1, up=i < hold, **dirs)
            ys.append(self.s()["y"])
        return ys



class Cartridge(RoomBase):
    """The 128 KB XEGS cartridge (type 14): sixteen 8 KB banks (bank 15
    fixed at $A000). Before v38: 64 KB (type 13)."""

    def test_is_a_128k_xegs_cartridge_and_boots_into_the_room(self):
        car = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "build", "citadel.car"), "rb").read()
        self.assertEqual(car[:4], b"CART")
        self.assertEqual(int.from_bytes(car[4:8], "big"), 14)
        self.assertEqual(len(car), 16 + 131072)
        rom = car[16:]
        for b in range(15):                              # no "right cartridge" in any bank
            self.assertNotEqual(rom[b * 0x2000 + 0x1FFC], 0, f"bank {b}")
        # the hero frames were copied from bank 1 into RAM at power-on
        lbl = self.a.lbl
        n = 60 * 2 * NFRAMES
        src = lbl["jake_frames"] - 0x8000 + 0x2000       # bank 1
        self.assertEqual(bytes(self.a.mem(lbl["FRAMERAM"], n)), rom[src:src + n])
        self.assertEqual((self.a.peek("room"), self.s()["y"]), (0, FLOOR_Y))   # in play


class Citadel(RoomBase):
    """Walking, jumping, walls and ledges."""

    def test_spawn_standing_on_floor(self):
        st = self.s()
        self.assertEqual(st["y"], FLOOR_Y)
        self.assertEqual(st["grounded"], 1)
        self.assertEqual(st["vx"], 0)

    def test_walk_reaches_top_speed_in_8_frames_and_never_exceeds(self):
        speeds = []
        for _ in range(30):
            self.a.run(1, right=True)
            speeds.append(self.s()["vx"])
        first_max = next(i for i, v in enumerate(speeds) if v == WALK_MAX)
        self.assertLessEqual(first_max, 9)       # 1 frame of input latency + 8
        self.assertTrue(all(v <= WALK_MAX for v in speeds))

    def test_stops_within_5_frames_of_release(self):
        self.a.run(20, left=True)                 # open floor that way
        self.assertEqual(self.s()["vx"], -WALK_MAX)
        for i in range(7):
            self.a.run(1)
            if self.s()["vx"] == 0:
                break
        self.assertLessEqual(i, 5)
        self.assertEqual(self.s()["vx"], 0)

    def test_left_and_right_are_mirror_images(self):
        self.walk_to(64)                          # room to run both ways
        self.a.run(20)
        r = []
        for _ in range(12):
            self.a.run(1, right=True)
            r.append(self.s()["vx"])
        self.a.run(20)
        l_ = []
        for _ in range(12):
            self.a.run(1, left=True)
            l_.append(-self.s()["vx"])
        self.assertEqual(r, l_)

    def test_right_wall_above_the_door_stops_flush(self):
        while self.s()["x"] < 138:               # shuffle through the tunnel
            self.a.run(1, right=True, down=True)
        self.a.run(10)
        self.a.run(6, up=True)                    # jump straight up, then push right
        xs = []
        for _ in range(16):
            self.a.run(1, right=True, up=True)
            st = self.s()
            if st["y"] < 140:                     # head above the door (rows 19-21)
                xs.append(int(st["x"]))
                self.assertEqual(self.a.peek("room"), 0)
        self.assertTrue(xs)
        self.assertEqual(max(xs), 149)            # box edge x+6 = 155, wall starts at 156

    def test_step_side_stops_flush(self):
        self.a.run(120, left=True)
        self.assertEqual(self.s()["x"], 55.0)     # box edge x+1 = 56, step ends at 55
        self.assertEqual(self.s()["y"], FLOOR_Y)

    def test_full_jump_height_and_heavier_fall(self):
        ys = self.jump_track(hold=60)
        apex = min(ys)
        height = FLOOR_Y - apex
        self.assertGreaterEqual(height, 26)
        self.assertLessEqual(height, 30)
        up = ys.index(apex)
        land = next(i for i in range(up, len(ys)) if ys[i] == FLOOR_Y)
        self.assertLess(land - up, up)            # falling is faster than rising
        self.assertEqual(self.s()["grounded"], 1)

    def test_tap_gives_short_hop(self):
        ys = self.jump_track(hold=1, frames=40)
        self.assertLess(FLOOR_Y - min(ys), 12)

    def test_fire_button_does_not_jump(self):
        # fire is reserved for shooting; only stick-up jumps
        for _ in range(40):
            self.a.run(1, fire=True)
            self.assertEqual(self.s()["y"], FLOOR_Y)

    def test_up_left_and_up_right_jump_in_that_direction(self):
        self.to_room_1()                          # open floor, nothing overhead
        x0 = self.s()["x"]
        ys = []
        for _ in range(20):
            self.a.run(1, up=True, right=True)
            ys.append(self.s()["y"])
        self.assertLess(min(ys), FLOOR_Y - 20)
        self.assertGreater(self.s()["x"], x0 + 10)
        self.a.run(60)
        x1 = self.s()["x"]
        ys = []
        for _ in range(20):
            self.a.run(1, up=True, left=True)
            ys.append(self.s()["y"])
        self.assertLess(min(ys), FLOOR_Y - 20)
        self.assertLess(self.s()["x"], x1 - 10)

    def test_jump_height_grows_with_hold(self):
        heights = []
        for hold in (1, 4, 8, 14, 40):
            self.a.run(30)
            heights.append(FLOOR_Y - min(self.jump_track(hold=hold, frames=60)))
        self.assertEqual(heights, sorted(heights))
        self.assertGreater(heights[-1] - heights[0], 14)

    def test_jump_onto_step(self):
        self.onto_step()
        self.assertEqual(self.s()["grounded"], 1)

    def test_walk_off_step_edge_at_the_exact_pixel(self):
        self.onto_step()
        self.walk_to(36)
        prev = self.s()
        for _ in range(40):
            self.a.run(1, right=True)
            st = self.s()
            if not st["grounded"]:
                # left the step on the first frame no foot pixel is over it
                self.assertGreaterEqual(st["x"], 55)
                self.assertLess(prev["x"], 55)
                return
            prev = st
        self.fail("never walked off the step")

    def _walk_off_then_press(self, delay):
        self.onto_step()
        self.walk_to(36)
        while self.s()["grounded"]:
            self.a.run(1, right=True)
        self.a.run(delay, right=True)
        self.a.run(1, right=True, up=True)
        self.a.run(1, right=True, up=True)
        return self.s()["vy"]

    def test_coyote_time_allows_late_jump(self):
        self.assertLess(self._walk_off_then_press(2), -2.0)   # jumped

    def test_no_jump_long_after_leaving_ledge(self):
        self.assertGreater(self._walk_off_then_press(8), 0)   # still falling

    def _land_with_early_press(self, early):
        """Jump (up held 12 frames), then push up again 'early' frames
        before the landing frame; return the state 2 frames after landing."""
        ys = self.jump_track(hold=12, frames=60)
        land = ys.index(FLOOR_Y, ys.index(min(ys)))
        self.a.run(30)
        press = land - early
        for i in range(land + 2):
            self.a.run(1, up=(i < 12) or (i >= press))
        return self.s()

    def test_jump_buffer_too_early_is_ignored(self):
        st = self._land_with_early_press(12)
        self.assertEqual(st["y"], FLOOR_Y)
        self.assertEqual(st["grounded"], 1)

    def test_jump_pressed_just_before_landing_still_fires(self):
        st = self._land_with_early_press(3)
        self.assertLess(st["y"], FLOOR_Y)          # already airborne again
        self.assertLess(st["vy"], 0)

    def test_head_bumps_low_ceiling(self):
        self.walk_to(70)                          # under slab B
        ys = self.jump_track(hold=40, frames=50)
        self.assertEqual(min(ys), 136)            # head stops at the slab's bottom (135)
        self.a.run(20)
        self.assertEqual(self.s()["y"], FLOOR_Y)

    def test_never_falls_through_or_leaves_the_room(self):
        pattern = [dict(right=True), dict(left=True)]
        for k in range(16):
            for i in range(40):
                self.a.run(1, up=(i % 20) < 12, **pattern[k % 2])
                st = self.s()
                self.assertLessEqual(st["y"], FLOOR_Y)
                self.assertGreaterEqual(st["x"], 3)
                self.assertLessEqual(st["x"], 149)

    def test_one_physics_step_per_frame(self):
        f0 = self.s()["frames"]
        self.a.run(300, right=True, up=True)
        self.a.run(300, left=True)
        self.assertEqual((self.s()["frames"] - f0) & 0xFFFF, 600)


class SpriteMatchesPhysics(unittest.TestCase):
    """The drawn sprite and the collision box come from the same numbers."""

    def bbox(self, a):
        """Jake's drawn pixels near his position (the lift is elsewhere)."""
        x = int(a.state()["x"])
        x0, x1 = max(0, x - 12), min(160, x + 20)
        full = a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        im = full[:, 2 * x0:2 * x1]
        # scenery colours: everything drawn well away from Jake
        away = np.concatenate([full[:, :2 * max(0, x0 - 8)], full[:, 2 * min(160, x1 + 8):]], 1)
        scenery = {tuple(c) for c in away.reshape(-1, 3)}
        lit = np.array([[tuple(c) not in scenery for c in row] for row in im])
        ys, xs = lit.nonzero()
        return ys.min(), ys.max(), x0 + xs.min() // 2, x0 + xs.max() // 2

    def test_standing_and_jumping(self):
        a = Atari()
        try:
            a.run(30)
            for label, steps in (("standing", []), ("walking", [dict(n=7, right=True)]),
                                 ("rising", [dict(n=6, up=True)])):
                for st in steps:
                    a.run(**st)
                a.run(1, up=label == "rising")    # sprite is drawn at the next vertical blank
                s = a.state()
                # one frame later the screen shows the state from before that frame;
                # compare against the state the sprite was drawn from
                top, bot, left, right = self.bbox(a)
                self.assertGreaterEqual(left, int(s["x"]) - 2, label)
                self.assertLessEqual(right, int(s["x"]) + 9, label)
            a.run(60)
            s = a.state()
            top, bot, left, right = self.bbox(a)
            self.assertEqual((top, bot), (int(s["y"]), int(s["y"]) + 19))   # feet on the floor line
            self.assertEqual(bot, 175)
            self.assertGreaterEqual(left, int(s["x"]))
            self.assertLessEqual(right, int(s["x"]) + 7)
        finally:
            a.close()


TUNNEL_X0, TUNNEL_X1 = 112, 135
LIFT_X0, LIFT_X1 = 4, 19
LIFT_TOP, LIFT_BOT, LIFT_WAIT = 72, 176, 60
LEDGE_D_Y = 52


class DuckAndLift(RoomBase):
    """Ducking (down) and the timed elevator."""

    def until(self, cond, limit=1000, **stick):
        for _ in range(limit):
            if cond(self.full()):
                return self.full()
            self.a.run(1, **stick)
        self.fail("condition never met")

    def full(self):
        st = self.s()
        for k in ("ducking", "ev_y", "ev_s", "ev_t", "on_ev", "anim_f", "dead", "dead_t"):
            st[k] = self.a.peek(k)
        return st

    def to_floor_left(self):
        """Onto step A, then off its left end down into the corner under the
        lift shaft (only safe while the lift is away - see squash tests)."""
        self.onto_step()
        self.until(lambda s: s["x"] <= 8 and s["grounded"] == 1, left=True)
        self.a.run(5)

    def board_from_step(self):
        """The safe way on: wait at step A's left end (clear of the shaft)
        and step off onto the lift as it sinks past."""
        self.onto_step()
        self.until(lambda s: s["x"] <= 24, left=True)
        self.a.run(15)
        self.assertGreater(int(self.s()["x"]) + 1, LIFT_X1)          # not over the shaft
        self.until(lambda s: s["ev_s"] == 3 and s["ev_y"] == 154)     # sinking just below
        return self.until(lambda s: s["on_ev"] == 1, left=True)

    # ducking ------------------------------------------------------------
    def test_duck_shuffles_at_half_speed(self):
        self.a.run(5, down=True)
        self.assertEqual(self.full()["ducking"], 1)
        speeds = []
        for _ in range(30):
            self.a.run(1, down=True, left=True)
            speeds.append(self.s()["vx"])
        self.assertEqual(min(speeds), -0.5)       # shuffle, not walk
        self.assertIn(self.full()["anim_f"] % NFRAMES, (4, 5))  # duck / crawl frames
        self.a.run(10)
        self.assertEqual(self.full()["ducking"], 0)        # stands when released
        self.assertEqual(self.s()["y"], FLOOR_Y)

    def test_standing_jake_cannot_enter_the_tunnel(self):
        self.a.run(120, right=True)
        st = self.s()
        self.assertEqual(int(st["x"]) + 6, TUNNEL_X0 - 1)   # flush with its side
        self.assertEqual(st["y"], FLOOR_Y)

    def test_ducked_jake_crawls_through_and_stays_down_underneath(self):
        self.until(lambda s: s["x"] >= TUNNEL_X0 + 4, down=True, right=True)
        self.a.run(30)                            # let go of everything under the roof
        st = self.full()
        self.assertEqual(st["ducking"], 1)        # no room to stand
        self.a.run(1, up=True)
        self.a.run(10, up=True)
        self.assertEqual(self.s()["y"], FLOOR_Y)  # can't jump while ducked
        # keep shuffling right; he stands as soon as the roof is behind him
        st = self.until(lambda s: s["ducking"] == 0, right=True)
        self.assertGreaterEqual(int(st["x"]) + 1, TUNNEL_X1 + 1)
        self.assertEqual(st["y"], FLOOR_Y)

    def test_no_ducking_in_the_air(self):
        self.a.run(6, up=True)
        for _ in range(10):
            self.a.run(1, down=True)
            self.assertEqual(self.full()["ducking"], 0)
        st = self.until(lambda s: s["grounded"] == 1, down=True)
        self.a.run(2, down=True)
        self.assertEqual(self.full()["ducking"], 1)   # ducks once he lands

    # elevator ----------------------------------------------------------
    def test_lift_runs_a_fixed_cycle(self):
        ys = []
        for _ in range(800):
            self.a.run(1)
            ys.append(self.a.peek("ev_y"))
        self.assertEqual((min(ys), max(ys)), (LIFT_TOP, LIFT_BOT))
        steps = {abs(b - a) for a, b in zip(ys, ys[1:])}
        self.assertEqual(steps, {0, 1})           # 1 px per frame, or paused
        travel = LIFT_BOT - LIFT_TOP
        period = 2 * (travel + LIFT_WAIT)
        self.assertEqual(ys[100:100 + period], ys[100 + period:100 + 2 * period])
        tops = sum(1 for y in ys[:period] if y == LIFT_TOP)
        self.assertEqual(tops, LIFT_WAIT + 1)     # pauses 60 frames at the top

    def test_ride_the_lift_up_to_ledge_d(self):
        self.board_from_step()
        self.until(lambda s: s["ev_s"] == 1)                # ride down, then it rises
        while True:                                         # ride: feet on the lift
            st = self.full()
            if st["on_ev"]:
                self.assertEqual(int(st["y"]) + 20, st["ev_y"])
            if st["ev_s"] == 2:                             # waiting at the top
                break
            self.a.run(1)
        self.assertEqual(int(st["y"]), LEDGE_D_Y)
        self.a.run(30, right=True)                          # step off onto ledge D
        self.a.run(20)
        st = self.full()
        self.assertEqual((st["y"], st["grounded"], st["on_ev"]), (LEDGE_D_Y, 1, 0))
        self.assertGreater(st["x"], LIFT_X1)

    def test_jump_off_the_moving_lift(self):
        self.board_from_step()
        self.until(lambda s: s["on_ev"] == 1 and s["ev_s"] == 1 and s["ev_y"] < 140)
        self.a.run(1, up=True)
        self.a.run(1, up=True)
        st = self.full()
        self.assertEqual(st["on_ev"], 0)
        self.assertLess(st["vy"], -2)

    def ride_to_top(self):
        self.board_from_step()
        self.until(lambda s: s["ev_s"] == 2)               # waiting level with ledge D

    def test_straddling_a_ledge_it_holds_him_as_the_lift_sinks(self):
        self.ride_to_top()
        self.until(lambda s: s["x"] >= 14, right=True)     # half on ledge D, half on the lift
        self.a.run(10)
        self.assertLess(int(self.s()["x"]) + 1, LIFT_X1 + 1)   # still straddling
        st = self.until(lambda s: s["ev_s"] == 3 and s["ev_y"] > LIFT_TOP + 10)
        for _ in range(60):                                # lift sinks away beneath him
            self.a.run(1)
            st = self.full()
            self.assertEqual((st["y"], st["grounded"], st["on_ev"]), (LEDGE_D_Y, 1, 0))
        # ...and the lift coming back up picks him up again
        st = self.until(lambda s: s["ev_s"] == 2)
        self.assertEqual((st["y"], st["on_ev"], st["dead"]), (LEDGE_D_Y, 1, 0))

    def test_lift_crushes_him_against_a_ledge_underside(self):
        self.board_from_step()
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 140)
        self.until(lambda s: s["x"] >= 16, right=True, down=True)   # shuffle: 3 px under ledge D
        self.a.run(3)
        self.assertIn(int(self.full()["x"]), (16, 17))      # 3-4 px: past the grace
        st = self.until(lambda s: s["dead"] == 1)
        self.assertEqual(st["ev_y"] - 20, LEDGE_D_Y + 27)  # head pressed into ledge D's underside
        for _ in range(85):                                # remains ride the lift,
            st = self.full()                               # squeezed onto it
            if not st["dead"]:
                break
            self.assertEqual(st["x"], LIFT_X0 + 4)
            self.assertEqual(int(st["y"]) + 20, st["ev_y"])
            self.a.run(1)
        self.a.run(10)
        st = self.full()
        self.assertEqual((st["dead"], st["x"], st["y"]), (0, 100.0, FLOOR_Y))

    def test_lift_underside_is_solid_and_jumping_into_it_is_fatal(self):
        # arrive under the lift while it's away at the top...
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 130)
        self.to_floor_left()
        self.assertEqual(self.full()["on_ev"], 0)
        # ...and jump as it comes down towards his head
        self.until(lambda s: s["ev_s"] == 3 and 120 <= s["ev_y"] <= 126 and s["grounded"] == 1)
        bumped = False
        for _ in range(120):
            self.a.run(1, up=True)
            st = self.full()
            if st["dead"]:
                break
            self.assertGreaterEqual(int(st["y"]), st["ev_y"] + 4)   # head never enters it
            self.assertEqual(st["on_ev"], 0)                        # never gets on top
            if int(st["y"]) == st["ev_y"] + 4 and not st["grounded"]:
                bumped = True
        self.assertTrue(bumped)                   # hit the underside in mid-air
        self.assertEqual(st["dead"], 1)           # knocked down, then crushed

    def test_lift_side_is_solid(self):
        # on step A, walk left into the lift as it passes the step's height
        self.onto_step()
        self.until(lambda s: s["x"] <= 24, left=True)
        self.until(lambda s: s["ev_s"] == 3 and s["ev_y"] == 134)
        self.a.run(4, left=True)                  # sinking past: its body beside him
        for _ in range(10):
            self.a.run(1, left=True)
            st = self.full()
            self.assertEqual(int(st["x"]) + 1, LIFT_X1 + 1)   # flush with its right side
            self.assertEqual((st["grounded"], st["dead"]), (1, 0))

    def test_lift_is_drawn_where_it_is(self):
        self.a.run(80)                            # lift on its way up
        ev = self.a.peek("ev_y")
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        region = im[ev - 3:ev + 8, 2 * LIFT_X0:2 * (LIFT_X1 + 1)]
        lift_rgb = region.reshape(-1, 3)[region.sum(2).argmax()]   # brightest = the lift
        same = (abs(region - lift_rgb).sum(2) < 10)
        wide = same.sum(1) >= 20                        # lift rows (the pipe is 14 px wide)
        ys = wide.nonzero()[0] + ev - 3
        self.assertIn(ys.min(), (ev - 1, ev, ev + 1))   # drawn from the previous frame
        self.assertEqual(ys.max() - ys.min(), 3)        # 4 lines tall
        xs = same[wide].nonzero()[1]
        self.assertEqual(xs.max() - xs.min() + 1, 32)   # 16 px wide (2 screen px each)

    # pipe -----------------------------------------------------------------
    def test_pipe_reaches_from_the_floor_to_the_lift(self):
        pipe_col = (LIFT_X0 + 4) // 4
        for frames in (1, 50, 30, 40, 200):              # lift at various heights
            self.a.run(frames - 1)
            ev0 = self.a.peek("ev_y")                    # (the pipe may still show the
            self.a.run(1)                                # previous frame's lift: a row
            ev = self.a.peek("ev_y")                     # it was or wasn't in then is
            col = [self.a.mem(0x2000 + r * 40 + pipe_col, 2) for r in range(1, 22)]
            for r, (lc, rc) in zip(range(1, 22), col):   # either way; v37 shifted the
                fills = [max(0, min(8, r * 8 + 8 - (e + 4))) for e in (ev0, ev)]   # timing)
                lift_rows = {e // 8 for e in (ev0, ev)} | {(e + 3) // 8 for e in (ev0, ev)}
                if not any(fills) and r not in lift_rows:      # (v61: the lift's own
                    self.assertEqual((lc, rc), (0, 0), f"row {r}, lift {ev}")   # cells: glyphs)
                elif all(fills):                         # (a pipe cell, or the lift's
                    self.assertTrue(lc and rc, f"row {r}, lift {ev}")   #  own: v61)

    def test_pipe_is_grey_with_a_checkered_shadow_edge(self):
        self.a.run(80)
        ev = self.a.peek("ev_y")
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        pipe_x = ((LIFT_X0 + 4) // 4) * 4                    # 8 px pipe
        pipe = im[ev + 8:FLOOR_Y + 20, 2 * pipe_x:2 * (pipe_x + 8)]
        colors = {tuple(c) for c in pipe.reshape(-1, 3)}
        self.assertEqual(len(colors), 2)                      # one grey and black only
        grey = max(colors, key=sum)
        self.assertTrue(max(grey) - min(grey) < 12)           # grey, not purple
        lit = (pipe.sum(2) > 30)
        self.assertTrue(lit[:, :12].all())                    # lit face: solid grey
        a, b = lit[:, 12:14].all(1), lit[:, 14:16].all(1)   # the 2 shade pixels
        self.assertFalse((lit[:, 12:14].any(1) & ~a).any())  # each pixel whole
        self.assertFalse((lit[:, 14:16].any(1) & ~b).any())
        self.assertTrue((a != b).all())                       # one grey, one black...
        self.assertTrue(all(a[i] != a[i + 1]                  # ...swapping every line
                            for i in range(len(a) - 1)))

    def test_pipe_is_scenery(self):
        # with the lift up, Jake can stand in the corner "in front of" the pipe
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 130)
        self.to_floor_left()
        st = self.full()
        self.assertEqual((st["y"], st["grounded"], st["dead"]), (FLOOR_Y, 1, 0))
        self.assertLessEqual(st["x"], 8)

    # squash death -----------------------------------------------------------
    def test_lift_coming_down_squashes_jake_standing_under_it(self):
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 130)
        self.to_floor_left()
        st = self.until(lambda s: s["dead"] == 1)
        self.assertEqual(st["ev_y"] + 3, FLOOR_Y)       # lift's underside reached his head
        self.assertEqual(st["ev_s"], 3)

    def test_ducking_only_delays_the_squash(self):
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 130)
        self.to_floor_left()
        st = self.until(lambda s: s["dead"] == 1, down=True)
        self.assertEqual(st["ev_y"] + 3, FLOOR_Y + 8)   # ducked head is 8 px lower

    def test_squash_sequence_then_respawn_at_the_start(self):
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 130)
        self.to_floor_left()
        self.until(lambda s: s["dead"] == 1)
        frames_seen, bloody = [], 0
        for _ in range(89):
            self.a.run(1, right=True, up=True)          # input is ignored while dead
            st = self.full()
            if not st["dead"]:
                break
            f = st["anim_f"] % NFRAMES
            if not frames_seen or frames_seen[-1] != f:
                frames_seen.append(f)
            self.assertLessEqual(st["x"], 8)            # he doesn't move
            if st["dead_t"] >= 8:
                self.assertEqual(self.a.mem(0x02C1)[0], 0x44)   # P1 is blood red...
                bloody += 1
            else:
                self.assertEqual(self.a.mem(0x02C1)[0], 0x04)   # ...after the squash
            self.assertNotIn(0x0E, list(self.a.mem(0x02C0, 3)))  # no white flash
        # squash1, squash2, splat1, splat2, melt1-3, pool, pool fading
        self.assertEqual(frames_seen, list(range(6, 15)))
        self.assertGreater(bloody, 70)
        self.a.run(2)
        st = self.full()
        self.assertEqual((st["dead"], st["x"], st["y"]), (0, 100.0, FLOOR_Y))   # back at the start
        self.assertEqual(list(self.a.mem(0x02C0, 3)), [0x2A, 0x04, 0x3C])      # colors restored

    def test_blood_is_red_wider_than_jake_and_melts_into_the_floor(self):
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 130)
        self.to_floor_left()
        self.until(lambda s: s["dead"] == 1)
        x = int(self.full()["x"])
        def red_mask():
            im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
            band = im[FLOOR_Y - 12:FLOOR_Y + 20]               # around his feet
            r, g, b = band[..., 0], band[..., 1], band[..., 2]
            return (r > 60) & (r > 2 * g) & (r > 2 * b)
        scenery_red = red_mask()                               # e.g. warning lights; no blood yet
        def red_pixels():
            ys, xs = (red_mask() & ~scenery_red).nonzero()
            return ys + FLOOR_Y - 12, xs // 2                  # mode-4 pixels
        self.a.run(20)                                         # splat: blood spatter
        ys, xs = red_pixels()
        self.assertTrue(len(xs))
        self.assertLess(xs.min(), x)                           # spreads past his sides
        self.assertGreater(xs.max(), x + 7)
        self.assertLessEqual(ys.max(), FLOOR_Y + 19)           # on the floor, not under it
        self.a.run(55)                                         # melted: only a pool
        st = self.full()
        self.assertEqual(st["dead"], 1)
        f = st["anim_f"] % NFRAMES
        self.assertIn(f, (13, 14))                             # pool / pool fading
        ys, xs = red_pixels()
        self.assertTrue(len(ys))
        self.assertEqual(set(ys), {FLOOR_Y + 19})              # one line on the floor
        self.a.run(20)
        self.assertEqual(self.full()["dead"], 0)
        ys, xs = red_pixels()
        self.assertEqual(len(ys), 0)                           # gone after respawn

    def test_riding_the_lift_never_squashes(self):
        self.board_from_step()
        for _ in range(400):                            # a full cycle and more
            self.a.run(1)
            self.assertEqual(self.full()["dead"], 0)


ROOM1_LIFT_X = 76


class Doors(RoomBase):
    """Flip-screen rooms: room 0's right door leads to room 2 (the guard
    post) and back; room 1 is beyond it."""

    def through_right_door(self):
        while self.s()["x"] < 134:               # shuffle through the tunnel
            self.a.run(1, right=True, down=True)
        frames = []
        for _ in range(60):
            self.a.run(1, right=True)
            st = self.s()
            frames.append((self.a.peek("room"), self.a.peek("xfer"), int(st["x"]),
                           self.a.mem(0x022F)[0]))            # SDMCTL shadow
            if frames[-1][0] == 2 and frames[-1][1] == 0:
                return frames
        self.fail("never reached room 2")

    def test_right_door_leads_to_the_guard_post(self):
        frames = self.through_right_door()
        moving = [f for f in frames if f[0] == 2]
        self.assertEqual([f[1] for f in moving], [6, 5, 4, 3, 2, 1, 0])   # 6 frames drawing it
        self.assertEqual({f[2] for f in moving[:-1]}, {moving[0][2]})  # Jake waits meanwhile
        self.assertTrue(all(f[3] == 0 for f in moving[:-1]))         # picture off
        self.assertEqual(moving[-1][3], 0x3E)                       # and back on
        self.assertEqual(moving[0][2], 18)                          # first in line at room 2's door
        st = self.s()
        self.assertEqual((st["y"], self.a.peek("ent_x"), self.a.peek("ent_y")),
                         (FLOOR_Y, moving[0][2], FLOOR_Y))          # respawn point = door
        # room 2 is on screen: its left door open, the perch on its tower
        # (row 10, cols 21..24) drawn, its right door barred; no lifts
        scr = lambda r, c: self.a.mem(0x2000 + r * 40 + c)[0]
        solid = {1, 2, 3, 24, 25, 0x80 | 26, 0x80 | 27}
        self.assertFalse({scr(r, 0) for r in (19, 20, 21)} & solid)  # door open
        self.assertEqual({scr(r, 39) for r in (19, 20, 21)}, {28})  # barrier
        self.assertEqual([scr(10, c) for c in range(21, 25)], [24, 2, 2, 25])
        self.assertEqual(self.a.peek("nlifts"), 0)

    def test_left_door_is_shut_behind_him(self):
        # (v68, forward only: it led back to room 0 till v67)
        self.through_right_door()
        for _ in range(90):
            self.a.run(1, left=True)
        self.assertEqual((self.a.peek("room"), self.a.peek("px")), (2, 3))   # against it

    def test_death_in_room_1_respawns_at_its_door(self):
        self.to_room_1()
        x0 = int(self.a.peek("ent_x"))
        st = self.until_room1_lift_rising()
        self.a.run(1)
        for _ in range(600):                      # stand under the lift
            if self.a.peek("dead"):
                break
            self.a.run(1)
        self.assertEqual(self.a.peek("dead"), 1)
        for _ in range(120):
            self.a.run(1)
            if not self.a.peek("dead"):
                break
        st = self.s()
        self.assertEqual((self.a.peek("room"), int(st["x"]), st["y"]), (1, x0, FLOOR_Y))

    def until_room1_lift_rising(self):
        for _ in range(400):                      # wait for it at the top
            if self.a.peek("ev_s") == 2:
                break
            self.a.run(1)
        for _ in range(400):                      # walk in under it
            st = self.s()
            if st["x"] >= ROOM1_LIFT_X + 4:
                return st
            self.a.run(1, right=True)
        self.fail("never got under the lift")


HERO_COLORS = [(0x2A, 0x04, 0x3C), (0x88, 0x0E, 0x3C), (0xC6, 0x02, 0x3C)]   # Jake, Ace, Max
HERO_X = [100, 60, 84]


class Heroes(RoomBase):
    """Three heroes in one room: space switches; the two waiting aren't
    drawn (v37)."""
    HEROES_AT = CAVE_START

    def drawn_cells(self, x):
        """Screen codes of the 3 x 4 cells a hero standing at x covers."""
        return [self.a.mem(0x2000 + r * 40 + c)[0] & 0x7F
                for r in range(FLOOR_Y // 8, FLOOR_Y // 8 + 3) for c in range(x // 4, x // 4 + 3)]

    def test_the_two_waiting_heroes_are_not_drawn(self):
        """Josh, after v36: the waiting heroes are no longer drawn (the
        design moves to separate missions)."""
        for x in HERO_X:
            self.assertFalse(any(96 <= g < 120 for g in self.drawn_cells(x)), x)

    def test_space_switches_jake_ace_max_and_back(self):
        for k in (1, 2, 0):
            self.a.run(1, key=" ")
            self.a.run(30)                        # (the shield forms first, v56)
            self.assertEqual(self.a.peek("act"), k)
            self.assertEqual(int(self.s()["x"]), HERO_X[k])
            self.assertEqual(tuple(self.a.mem(0x02C0, 3)), HERO_COLORS[k])   # his colors
            for x in HERO_X:                      # (no one drawn as he waits)
                self.assertFalse(any(96 <= g < 120 for g in self.drawn_cells(x)), (k, x))

    def test_switching_pauses_play_while_the_shield_forms_then_two_frames(self):
        x = self.s()["x"]
        self.a.run(1, key=" ")
        self.assertEqual((self.a.peek("shf"), self.a.peek("act")), (16, 0))
        self.a.run(15, left=True)                 # (paused: he doesn't move)
        self.assertEqual((self.a.peek("shf"), self.a.peek("act"), self.s()["x"]), (1, 0, x))
        self.a.run(1)
        self.assertEqual((self.a.peek("act"), self.a.peek("xfer")), (1, 2))
        self.a.run(1)
        self.assertEqual(self.a.peek("xfer"), 1)
        self.a.run(1)
        self.assertEqual(self.a.peek("xfer"), 0)

    def test_waiting_heroes_are_not_obstacles(self):
        # Jake walks left straight through Max (84) and into Ace (60), up
        # to step A's side (x 55)
        self.walk_to(56)
        self.assertLessEqual(self.s()["x"], 58)
        self.assertEqual(self.s()["y"], FLOOR_Y)

    def test_waiting_heroes_look_like_the_room_not_like_sprites(self):
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        ace = im[FLOOR_Y:FLOOR_Y + 20, 2 * 60:2 * 68].reshape(-1, 3)
        colors = {tuple(c) for c in ace if sum(c) > 40}
        self.assertTrue(colors)
        for c in colors:                          # the room's cool tones only
            self.assertGreaterEqual(c[2], c[0], c)

    def test_switch_refused_under_the_lift_shaft(self):
        self.onto_step()
        for _ in range(400):                      # wait for the lift to be up...
            if self.a.peek("ev_s") == 1 and self.a.peek("ev_y") < 130:
                break
            self.a.run(1)
        while self.s()["x"] > 8 or not self.s()["grounded"]:
            self.a.run(1, left=True)              # ...into the corner under it
        self.a.run(5)
        self.a.run(1, key=" ")
        self.a.run(5)
        self.assertEqual(self.a.peek("act"), 0)


class ThreePlaces(RoomBase):
    """v55 (Josh): three heroes, three places - the game starts with Jake in
    the guard post, Ace by the live floor, Max in the breach room; space
    jumps to the next hero, in his room, where he was left (the screen goes
    dark while the room is drawn, as through a door)."""
    HEROES_AT = None

    def screen_codes(self):
        return bytes(c & 0x7F for c in self.a.mem(0x2000, 960))

    def test_space_shows_the_next_heros_room(self):
        live = self.a.lbl["LIVE"]
        self.assertEqual((self.a.peek("room"), self.a.peek("act")), (2, 0))
        self.assertNotIn(live, self.screen_codes()[22 * 40:23 * 40])
        self.a.run(1, key=" ")
        self.a.run(16)                                          # (the shield forms)
        self.assertEqual(self.a.mem(0x022F)[0], 0)              # picture off...
        self.a.run(8)
        self.assertEqual(self.a.mem(0x022F)[0], 0x3E)           # ...and on again
        self.assertEqual((self.a.peek("room"), self.a.peek("act"), self.a.peek("px")), (4, 1, START[1][1]))
        self.assertIn(live, self.screen_codes()[22 * 40:23 * 40])   # the live floor
        self.assertEqual(tuple(self.a.mem(0x02C0, 3)), HERO_COLORS[1])   # Ace's colors
        inv = [c >> 7 for c in self.a.mem(self.a.lbl["STATUS"], 40)]
        self.assertEqual([i for i in range(40) if inv[i]], [20, 21, 22])   # ACE in control
        self.a.run(1, key=" ")
        self.a.run(30)
        self.assertEqual((self.a.peek("room"), self.a.peek("act"), self.a.peek("px")), (5, 2, START[2][1]))
        self.assertEqual(tuple(self.a.mem(0x02C0, 3)), HERO_COLORS[2])

    def test_the_guard_post_comes_back(self):
        """v56 (Josh): coming back, the room is drawn as before, its door
        still barred, its drone put back on its path well away from him."""
        before = self.screen_codes()
        for _ in range(3):                                       # Ace, Max, Jake again
            self.a.run(1, key=" ")
            self.a.run(30)
        self.assertEqual((self.a.peek("room"), self.a.peek("act")), (2, 0))
        self.assertGreaterEqual(abs(self.a.peek("d_x") - (self.a.peek("px") + 3)), 40)
        self.a.run(40)                                           # (his shield gone)
        self.assertEqual(self.screen_codes(), before)
        self.assertEqual(self.a.peek("locked"), 1)               # its door still barred


class Shields(RoomBase):
    """v56/v57 (Josh): space puts a shield round the hero in control - a
    thin yellow outline round him (v57), its dashes marching - then the
    next takes over; switched back to a shielded hero, his shield
    dissolves; the status line counts each hero's shields and lives, and
    flashes the name of a hero away whose shield is running out."""
    HEROES_AT = None

    def shield_bits(self):
        """The shield's missile bits (M0-M2) set anywhere in the playfield."""
        return sum(bin(b & 0x3F).count("1") for b in self.a.mem(self.a.lbl["MMEM"] + VOFF, 192))

    def yellow(self, im):
        """Pixels of the laser yellow ($1E) in a screenshot region."""
        r, g, b = im[..., 0].astype(int), im[..., 1].astype(int), im[..., 2].astype(int)
        return (r > 180) & (g > 200) & (b < 150)              # (~211, 229, 116)

    def heard(self, frames, key_first=True):
        from sfx import EFFECTS
        spans = {n: (self.a.lbl["sfx_" + n], self.a.lbl["sfx_" + n] + 2 * len(f) + 1)
                 for n, (c, f) in EFFECTS.items()}
        heard = set()
        for k in range(frames):
            self.a.run(1, key=" " if key_first and k == 0 else None)
            pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
            for i in range(4):
                ad = ph[i] << 8 | pl[i]
                if ph[i]:
                    heard |= {n for n, (lo, hi) in spans.items() if lo <= ad < hi}
        return heard

    def test_the_shield_forms_round_him_then_the_switch(self):
        self.a.run(10)
        self.a.run(1, key=" ")
        self.a.run(12)
        self.assertEqual((self.a.peek("act"), self.a.peek("room")), (0, 2))   # not yet
        self.assertGreater(self.shield_bits(), 20)           # its outline, in the missiles
        self.assertEqual(self.a.mem(0x02C7)[0], 0x1E)        # the laser yellow
        self.a.run(12)
        self.assertEqual((self.a.peek("act"), self.a.peek("room")), (1, 4))
        self.assertEqual(self.shield_bits(), 0)

    def test_the_shield_is_a_line_round_him(self):
        """v57 (Josh: a clearer line round him): yellow on both sides of him
        and above him, none on him, at most a thin line."""
        self.a.run(10)
        self.a.run(1, key=" ")
        self.a.run(10)
        px, py = self.a.peek("px"), self.a.peek("py")
        im = self.a.screen()
        def box(x0, x1, y0, y1):                 # (mode-4 x, playfield lines)
            return self.yellow(im[Y0 + y0:Y0 + y1, 32 + 2 * x0:32 + 2 * x1])
        self.assertGreater(box(px - 2, px - 1, py, py + 18).sum(), 10)        # left of him
        self.assertGreater(box(px + 9, px + 10, py, py + 18).sum(), 10)       # right of him
        self.assertGreater(box(px, px + 8, py - 3, py - 2).sum(), 4)          # above him
        self.assertEqual(box(px - 6, px - 2, py, py + 18).sum(), 0)           # nothing outside
        self.assertEqual(box(px, px + 8, py + 2, py + 17).sum(), 0)           # nor inside

    def test_the_border_stays_put_while_the_shield_shows(self):
        """v57 (Josh): the room's border doesn't light up in the shield's
        yellow - Ace's room has no enemies, so its PF3 is grey otherwise."""
        self.a.run(1, key=" ")
        self.a.run(40)                                       # Ace, in room 4
        self.a.run(1, key=" ")
        self.a.run(10)                                       # his shield forming
        self.assertEqual((self.a.peek("act"), self.a.peek("room")), (1, 4))
        self.assertEqual(self.a.mem(0x02C7)[0], 0x1E)
        im = self.a.screen()
        border = np.concatenate([im[Y0:Y0 + 8, 32:352].reshape(-1, 3), im[Y0:Y0 + 192, 32:40].reshape(-1, 3),
                                 im[Y0:Y0 + 192, 344:352].reshape(-1, 3)])
        self.assertEqual(self.yellow(border[None]).sum(), 0)

    def test_the_shield_sounds(self):
        """v57 (Josh): a shimmer as it forms, a crackle as it dissolves."""
        self.assertIn("shield", self.heard(10))              # space: it forms
        self.a.run(30)                                       # (Ace)
        self.a.run(1, key=" ")
        self.a.run(30)                                       # (Max)
        heard = self.heard(60)                               # space: Jake again,
        self.assertEqual(self.a.peek("act"), 0)              # his shield dissolving
        self.assertIn("unshield", heard)

    def test_switched_back_his_shield_dissolves(self):
        for _ in range(3):                                   # Ace, Max, Jake again
            self.a.run(1, key=" ")
            self.a.run(30)
        self.assertEqual((self.a.peek("act"), self.a.peek("room")), (0, 2))
        self.assertEqual(self.a.peek("sh_on"), 1)            # still dissolving...
        self.a.run(30)
        self.assertEqual((self.a.peek("sh_on"), self.shield_bits()), (0, 0))   # ...gone
        self.assertEqual(self.a.peek("shd"), 0)

    def test_status_counts_shields_and_lives(self):
        self.a.run(1, key=" ")
        self.a.run(30)
        st = self.a.mem(self.a.lbl["STATUS"], 40)
        zero = 16                                            # "0" (ANTIC code)
        self.assertEqual([st[17] - zero, st[28] - zero, st[39] - zero], [2, 3, 3])   # shields
        self.assertEqual([st[14] - zero, st[25] - zero, st[36] - zero], [5, 5, 5])   # lives

    def test_his_name_flashes_as_his_shield_runs_out(self):
        self.a.run(1, key=" ")
        self.a.run(30)                                       # Ace in control, Jake away
        st0 = self.a.lbl["STATUS"] + 8                       # "JAKE"
        names = set()
        for _ in range(40):
            self.a.run(1)
            names.add(bytes(self.a.mem(st0, 4)))
        self.assertEqual(len(names), 1)                      # 30 s left: steady
        self.a.poke(self.a.lbl["hst"], [5])                  # 5 s left
        for _ in range(40):
            self.a.run(1)
            names.add(bytes(self.a.mem(st0, 4)))
        self.assertIn(bytes(4), names)                       # blank...
        self.assertEqual(len(names), 2)                      # ...and back


class TestHall(RoomBase):
    """v59 (Josh, 2026-12-07): T puts the heroes in the test hall, a room to
    judge the enemy tricks: player 3 reused in three bands of the screen
    (a DLI above each new band), two enemies sharing it by turns in the
    middle band, and light-grey wall guns firing bolts. All harmless for
    now. T again: back to the game's start."""
    HEROES_AT = None

    def enter(self):
        self.a.run(2, key="t")
        self.a.run(20)
        self.assertEqual((self.a.peek("room"), self.a.peek("act"), self.a.peek("px")), (6, 0, 18))

    def test_t_puts_them_in_the_test_hall_and_back(self):
        self.enter()
        self.assertEqual(list(self.a.peek("hroom", 3)), [6, 6, 6])
        self.a.run(2, key="t")
        self.a.run(20)
        self.assertEqual((self.a.peek("room"), list(self.a.peek("hroom", 3))), (2, [r for r, _, _ in START]))

    def test_its_display_list_cuts_the_screen_into_bands(self):
        dl = self.a.lbl["dlram"]              # (v70: 2 blank-line instructions: row r at dl + 4 + r)
        self.assertEqual(self.a.mem(0x0230)[0] | self.a.mem(0x0231)[0] << 8, dl)   # (in RAM)
        self.assertEqual([r for r in range(1, 23) if self.a.mem(dl + 4 + r)[0] & 0x80], [])
        self.enter()
        self.assertEqual([r for r in range(1, 23) if self.a.mem(dl + 4 + r)[0] & 0x80], [10, 16])
        self.a.run(2, key="t")
        self.a.run(20)
        self.assertEqual([r for r in range(1, 23) if self.a.mem(dl + 4 + r)[0] & 0x80], [])

    def test_player_3_shows_an_enemy_in_each_band(self):
        """Each band's enemy is drawn where its band puts player 3, each in
        its band's colour (three different colours on screen at once)."""
        self.enter()
        self.a.run(31)
        im = self.a.screen()
        en_x, en_y = self.a.peek("en_x", 4), self.a.lbl["en_y"]
        ys = self.a.mem(en_y, 4)
        hp = [self.a.mem(0xD000 + 3)[0], *self.a.peek("dl_hp", 2)]   # (HPOSP3 can't be read back)
        cols = []
        for k, e in ((0, 0), (2, 3)):
            x = en_x[e] + 3                                          # (its widest row: line 3)
            cols.append(tuple(int(v) for v in im[Y0 + ys[e] + 3, 32 + 2 * x]))
        mid = [e for e in (1, 2) if self.a.peek("dl_hp") - 48 == en_x[e]]
        self.assertEqual(len(mid), 1)                                # the one shown this frame
        x = en_x[mid[0]] + 3
        cols.insert(1, tuple(int(v) for v in im[Y0 + ys[mid[0]] + 3, 32 + 2 * x]))
        self.assertEqual(len(set(cols)), 3, cols)
        for c in cols:
            self.assertGreater(sum(c), 150, cols)                    # (not the dark background)

    def test_the_middle_band_shares_player_3_by_turns(self):
        self.enter()
        self.a.run(30)
        xs = []
        for _ in range(4):
            self.a.run(1)
            xs.append(self.a.peek("dl_hp"))
        self.assertNotEqual(xs[0], xs[1])                          # one, the other,
        self.assertEqual(abs(xs[0] - xs[2]), 2)                    # each moving on

    def test_the_wall_guns_fire_bolts(self):
        """Each gun fires a bolt that glides 2 px every frame (v60, Josh on
        the 800XL: 4 px every 2nd frame looked doubled), in the laser
        yellow (inverse: PF3), and is gone when it meets something solid."""
        self.enter()
        xs = []
        for _ in range(140):
            self.a.run(1)
            xs.append(self.a.peek("g_x"))                      # the ground gun's
        out = [x for x in xs if x != 0xFF]
        self.assertGreater(len(out), 20)
        self.assertTrue(all(b - a == 2 for a, b in zip(out, out[1:]) if b != 0xFF and a != 0xFF and b > a))
        run = [x for x in xs[xs.index(out[0]):] if x != 0xFF]
        self.assertEqual(run[1] - run[0], 2)                       # every frame
        self.assertEqual(self.a.mem(0x02C7)[0], 0x1E)              # PF3: the laser yellow
        self.assertEqual(self.a.mem(0x02C6)[0], 0x0C)              # PF2: the guns' grey
        self.assertLess(max(out), 31 * 4)                          # stopped by the step

    def dive(self):
        """Jump, fire, then down: a dive; till the hero lands (slam 1)."""
        self.a.run(10)
        self.a.run(6, up=True)
        self.a.run(1, fire=True)
        self.a.run(1, down=True, fire=True)
        for _ in range(60):
            self.a.run(1)
            if self.a.peek("slam") == 1:
                break

    def test_waves_and_bolts_leave_nothing_behind(self):
        """v60 (Josh, on the 800XL): the dive's waves run along the row the
        guns fire along; nothing may stay stuck there once they're gone."""
        self.enter()
        row0 = self.a.mem(0x2000 + 21 * 40, 40)
        for _ in range(5):                                         # dive after dive,
            self.dive()                                            # bolts crossing
            self.a.run(15)
        for _ in range(400):                                       # all quiet again
            self.a.run(1)
            if self.a.peek("wv_t") == 0 and self.a.peek("g_x") == 0xFF:
                break
        self.assertEqual(bytes(self.a.mem(0x2000 + 21 * 40, 40)), bytes(row0))

    def test_the_crawler_stays_off_the_step(self):
        """(Josh, 2026-12-10) a patrolling enemy stops at steps."""
        self.enter()
        xs = []
        for _ in range(120):
            self.a.run(1)
            xs.append(self.a.peek("en_x", 2)[1])
        self.assertGreaterEqual(min(xs), 24)                       # the step ends at x 23

    def test_its_enemies_are_harmless_and_the_game_keeps_pace(self):
        self.enter()
        f0 = self.a.peek("frames")
        self.a.run(200, right=True)
        self.assertEqual((self.a.peek("frames") - f0) & 0xFF, 200)  # a step every frame
        self.assertEqual((self.a.peek("hp"), self.a.peek("dead")), (8, 0))


class LiftChars(RoomBase):
    """v61 (Josh): the lifts are character graphics - off the sprites (player
    3 and the missiles are free) and off PF3: the shield's yellow leaves the
    lift, its pipe and the cave's rock be."""
    HEROES_AT = CAVE_START

    def test_the_lift_is_drawn_in_its_own_glyphs_not_a_sprite(self):
        self.a.run(80)
        y = self.a.peek("vy0")                                   # (drawn a frame behind)
        codes = set(self.a.mem(self.a.lbl["lift_code"], 8))      # (by its line in its cell)
        rows = []
        for r in {(y - 1) // 8, y // 8, (y + 1) // 8}:
            row = list(self.a.mem(0x2000 + r * 40 + 1, 4))
            if row[0] in codes and row == [row[0] + k for k in range(4)]:
                rows.append(r)
        self.assertEqual(len(rows), 1, (y, rows))
        self.assertEqual(sum(self.a.mem(self.a.lbl["P3MEM"] + VOFF, 192)), 0)    # player 3 unused

    def test_the_shield_leaves_the_lift_and_pipe_grey(self):
        self.a.run(30)
        def shaft():
            im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
            return im[100:176, 2 * 4:2 * 20]                   # the lift's shaft
        before = shaft()
        self.assertEqual(self.a.mem(0x02C7)[0], 0x1E)          # PF3: the laser yellow
        self.a.run(1, key=" ")
        self.a.run(10)                                         # the shield forming
        self.assertEqual(self.a.peek("shf") > 0, True)
        during = shaft()
        ev = self.a.peek("ev_y")
        self.assertEqual(int((abs(before[ev - 100 + 8:] - during[ev - 100 + 8:]).sum(2) > 30).sum()), 0)


class InnerHallAfterV61(RoomBase):
    """Josh, after v61 (Altirra): in the two-lift room nobody could shoot
    (a rule from when the second lift was the missiles); and coming in,
    the shafts were broken till each lift had been all the way up and down
    (the room's drawing wiped them; only the rows by the lift got redrawn)."""
    HEROES_AT = [(1, 60, 156), (1, 40, 156), (1, 20, 156)]

    def test_he_can_shoot_in_the_two_lift_room(self):
        self.assertEqual((self.a.peek("room"), self.a.peek("nlifts")), (1, 2))
        self.a.run(1, fire=True)
        self.a.run(1)
        self.a.run(12)
        self.assertEqual(self.a.peek("s_on"), 1)

    def pipe_gaps(self):
        """Lines missing from each lift's pipe, between its top and the floor."""
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        gaps = 0
        for x0 in (76, 132):
            col = im[:, 2 * (x0 + 5)]                          # (through the pipe)
            grey = np.abs(col - np.array([137, 137, 137])).sum(1) < 40   # (the machinery grey)
            ys = np.nonzero(grey[:176])[0]
            if len(ys):
                gaps += sum(1 for y in range(ys.min(), 176) if not grey[y])
        return gaps

    def test_the_shafts_are_whole_coming_back_to_the_room(self):
        """Coming back to a room someone waits in, its lifts are where they
        were - mid-shaft - and their pipes whole at once."""
        self.a.place([(1, 60, 156), (5, 18, 156), (2, 18, 156)])
        self.a.run(100)                                            # (lifts on the way up)
        for _ in range(3):                                         # Ace, Max, Jake again
            self.a.run(1, key=" ")
            self.a.run(25)
        self.assertEqual((self.a.peek("room"), self.a.peek("act")), (1, 0))
        top = self.a.peek("vy0", 2)
        self.assertTrue(any(8 < y < 160 for y in top), top)       # (a lift mid-shaft)
        for _ in range(20):
            self.a.run(1)
            self.assertEqual(self.pipe_gaps(), 0)


class AfterV62(RoomBase):
    """Josh, after v62: two of his shots on screen at once (the second in
    missile 1), the arm out only when a shot can go; a walk that isn't a
    crab walk (side-on, four poses); and on the 800XL a black box behind
    each life counter's heart."""
    HEROES_AT = [(1, 20, 156), (1, 40, 156), (1, 60, 156)]

    def laser_xs(self, y):
        """Columns (mode-4 pixels) of laser yellow on line y."""
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        row = im[y]
        return sorted({x // 2 for x in range(320)
                       if row[x][0] > 150 and row[x][1] > 150 and row[x][2] < 120})

    def tap_fire(self):
        self.a.run(5, fire=True)
        self.a.run(2)

    def test_two_shots_fly_at_once_in_two_missiles(self):
        self.tap_fire()
        self.assertEqual((self.a.peek("s_on"), self.a.peek("s2_on")), (1, 0))
        self.a.run(4)
        self.tap_fire()
        self.assertEqual((self.a.peek("s_on"), self.a.peek("s2_on")), (1, 1))
        x0, x1 = self.a.peek("s_x"), self.a.peek("s2_x")
        self.assertGreater(x0, x1 + 8)                       # the first ahead
        self.assertEqual(self.a.peek("s2_y"), FLOOR_Y + 7)
        self.a.run(1)
        xs = self.laser_xs(FLOOR_Y + 7)
        self.assertTrue(any(abs(x - x0) <= 6 for x in xs), (xs, x0))   # both drawn
        self.assertTrue(any(abs(x - x1) <= 6 for x in xs), (xs, x1))
        for _ in range(60):                                  # both fly off
            self.a.run(1)
        self.assertEqual((self.a.peek("s_on"), self.a.peek("s2_on")), (0, 0))
        self.a.run(1)
        self.assertEqual(self.laser_xs(FLOOR_Y + 7), [])     # and are gone

    def test_both_flying_no_arm_and_no_third_shot(self):
        self.tap_fire()
        self.a.run(2)
        self.tap_fire()
        launched = 0
        prev = (1, 1)
        for i in range(8):                                   # a third press: no arm
            self.a.run(1, fire=True)
            if i >= 2:
                self.assertNotIn(self.a.peek("anim_f") % NFRAMES, (23, 24))
        self.a.run(1)
        on = (self.a.peek("s_on"), self.a.peek("s2_on"))
        self.assertEqual(on, (1, 1))                         # nothing new went
        for _ in range(60):
            self.a.run(1)
        self.a.run(5, fire=True)                             # free again: the arm
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 23)

    def test_the_walk_strides_and_passes(self):
        """Side-on, four poses of 4 frames: stride, pass, stride, pass;
        the strides drawn a row lower (the body dips); a footstep as each
        stride lands - every 8 frames, as before."""
        self.a.run(12, right=True)                           # (up to speed)
        poses = []
        for _ in range(32):
            self.a.run(1, right=True)
            poses.append(self.a.peek("anim_f"))
        k = poses.index(1)
        cyc = poses[k:k + 16]
        self.assertEqual(cyc, [1] * 4 + [2] * 4 + [30] * 4 + [2] * 4)
        fr = self.a.lbl["FRAMERAM"]
        def top_row(f):                                      # P0-P2, his first line
            return [self.a.mem(fr + f * 60 + 20 * p, 1)[0] for p in range(3)]
        self.assertEqual(top_row(1), [0, 0, 0])              # strides: a row lower
        self.assertEqual(top_row(30), [0, 0, 0])
        self.assertNotEqual(top_row(2), [0, 0, 0])           # passing: up
        self.a.run(20)
        for _ in range(16):                                  # facing left: mirrored
            self.a.run(1, left=True)
        self.a.run(12, left=True)
        f = self.a.peek("anim_f")
        self.assertIn(f, [NFRAMES + g for g in (1, 2, 30)])

    def test_footsteps_every_eight_frames(self):
        lo = self.a.lbl["sfx_step"]
        self.a.run(12, right=True)
        starts = []
        for i in range(48):
            self.a.run(1, right=True)
            pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
            if any(ph[c] and (ph[c] << 8 | pl[c]) == lo + 2 for c in range(4)):
                starts.append(i)
        gaps = {b - a for a, b in zip(starts, starts[1:])}
        self.assertGreaterEqual(len(starts), 5, starts)
        self.assertEqual(gaps, {8}, starts)

    def test_the_hearts_have_no_dark_box(self):
        """The heart is drawn in whole colour clocks: under its red sprite,
        every pixel is the red heart or the bar's own blue - none near
        black (on the 800XL those read as a box)."""
        self.assertEqual(self.a.mem(0x2400 + 0x40 * 8, 8),
                         bytes([0x00, 0x33, 0x3F, 0x3F, 0x3F, 0x0C, 0x00, 0x00]))
        im = self.a.screen().astype(int)
        bar = im[ST:ST + 8, 32:352]                            # (the status line's 8 lines)
        cols, counts = np.unique(bar.reshape(-1, 3), axis=0, return_counts=True)
        bg = cols[counts.argmax()]                           # the bar's blue
        self.assertGreater(bg[2], 2 * bg[0])
        for col in [i for i, ch in enumerate("H15:00  JAKE L5 S3  ACE L5 S3  MAX L5 S3") if ch == "L"]:
            cell = bar[:, 8 * col:8 * col + 8].reshape(-1, 3)
            for c in cell:
                if (c == bg).all():
                    continue
                self.assertGreater(c.sum(), 250, (col, c, bg))   # lit: no dark pixels


class JammerRoom(RoomBase):
    """v66 (Josh, 2026-12-11): the jammer as a mini-boss. The machine hangs
    from the ceiling at the top centre (background characters, its own
    character set), a thin yellow shield round it; while it's up the guns
    are jammed - fire: a dud, the arm still out, the lamps flashing fast.
    The sentry knocked over, the shield dissolves (the door's sound), the
    guns work, the machine drops electric charges; 5 shots destroy it."""
    HEROES_AT = JAM_START

    def cell(self, r, c):
        return self.a.mem(0x2000 + r * 40 + c, 1)[0]

    def lamp(self, code):
        return bytes(self.a.mem(self.a.lbl["CHARRAM2"] + code * 8, 8))

    def heard(self, names):
        out = set()
        rng = {n: self.a.lbl["sfx_" + n] for n in names}
        pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
        for c in range(4):
            ad = ph[c] << 8 | pl[c]
            out |= {n for n, lo in rng.items() if ph[c] and lo <= ad < lo + 64}
        return out

    def test_the_machine_hangs_at_the_top_centre_in_its_shield(self):
        jm = ROOMS[JAM_HALL]["jammer"]
        R, C = jm["row"], jm["col"]
        self.assertEqual(self.a.mem(0x02F4, 1)[0], self.a.lbl["CHARRAM2"] >> 8)   # its own characters
        jy, jw = self.a.lbl["JAM_Y"], self.a.lbl["JAM_W"]
        self.assertEqual([self.cell(R + 1, C + k) for k in range(3)], [jy | 0x80, jw, jy | 0x80])
        self.assertEqual(self.cell(R - 1, C + 1), self.a.lbl["JPX"] | 0x80)   # the pole, through
        jsh = self.a.lbl["JSH"]                                             # the shield's top
        ring = [self.cell(R + k, C - 1) for k in range(3)] + [self.cell(R + 3, C + k) for k in range(3)]
        self.assertTrue(all(jsh | 0x80 <= v < (jsh + 8) | 0x80 for v in ring), ring)
        self.assertEqual((self.a.peek("locked"), self.a.peek("jm_hp")), (1, 5))
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]               # yellow round it
        band = im[8 * (R + 3):8 * (R + 3) + 3, 2 * 4 * (C - 1):2 * 4 * (C + 4)].reshape(-1, 3)
        self.assertTrue(any(p[0] > 150 and p[1] > 150 and p[2] < 120 for p in band))

    def test_lamps_blink_by_turns(self):
        jy, jw = self.a.lbl["JAM_Y"], self.a.lbl["JAM_W"]
        on = bytes(self.a.mem(self.a.lbl["jam_on"], 8))
        off = bytes(self.a.mem(self.a.lbl["jam_off"], 8))
        seen = set()
        for _ in range(40):
            self.a.run(1)
            self.assertIn((self.lamp(jy), self.lamp(jw)), ((on, off), (off, on)))
            seen.add(self.lamp(jy) == on)
        self.assertEqual(seen, {True, False})

    def test_jammed_a_dud_the_arm_out_the_lamps_flashing(self):
        jy = self.a.lbl["JAM_Y"]
        heard = set()
        for _ in range(8):
            self.a.run(1, fire=True)
            heard |= self.heard(["dud"])
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 23)          # the arm out (Josh)
        self.assertIn("dud", heard)
        flips, last = 0, self.lamp(jy)
        for _ in range(12):
            self.a.run(1)
            flips += self.lamp(jy) != last
            last = self.lamp(jy)
        self.assertGreaterEqual(flips, 4)
        self.a.run(30)
        self.assertEqual((self.a.peek("s_on"), self.a.peek("s2_on")), (0, 0))   # nothing fired

    def test_no_jam_icon(self):
        for _ in range(40):
            self.a.run(1)
            self.assertEqual(self.a.peek("STATUS", 7)[6], 0)             # (Josh: too much)

    def test_the_fight(self):
        import test_physics_model as M
        p = M.Planner(JAM_START)
        p.press(0, 10)
        M.jammer_fight(p)
        jm = ROOMS[JAM_HALL]["jammer"]
        R, C = jm["row"], jm["col"]
        heard, charge_seen, dissolving = set(), False, set()
        self.a.run(10)
        for st in p.seq[10:]:
            self.replay([st])
            heard |= self.heard(["door", "spark", "whaa", "boom"])
            bt = self.a.peek("bar_t")
            if bt:
                dissolving.add(self.cell(R + 3, C) & 0x7F)
            if self.a.peek("e_on") and not charge_seen and self.a.peek("e_y") > 80:
                y, x = self.a.peek("e_y"), self.a.peek("e_x")
                im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
                box = im[y - 2:y + 6, 2 * (x - 3):2 * (x + 6)].reshape(-1, 3)
                charge_seen = any(c[0] > 150 and c[1] > 150 and c[2] < 120 for c in box)
        self.assertTrue({"door", "spark", "whaa", "boom"} <= heard, heard)
        self.assertTrue(charge_seen)                                    # yellow, drawn
        jsh = self.a.lbl["JSH"]
        self.assertTrue({jsh + 3 + 8, jsh + 3 + 16, jsh + 3 + 24} & dissolving, dissolving)   # thinning
        ring = [self.cell(R + k, C - 1) for k in range(3)] + [self.cell(R + 3, C + k) for k in range(3)]
        self.assertEqual(ring, [0] * 6)                                 # gone
        self.assertEqual(self.cell(R - 1, C + 1), self.a.lbl["JPOLE"])  # the pole alone
        self.assertEqual((self.a.peek("jm_hp"), self.a.peek("rjd", 8)[JAM_HALL]), (0, 1))
        off = bytes(self.a.mem(self.a.lbl["jam_off"], 8))
        self.assertEqual((self.lamp(self.a.lbl["JAM_Y"]), self.lamp(self.a.lbl["JAM_W"])), (off, off))
        self.a.run(6, fire=True)                                        # the guns work
        self.a.run(2)
        self.assertEqual(self.a.peek("s_on"), 1)

    def test_j_again_back(self):
        self.a.run(1, key="j")
        self.a.run(40)
        self.assertEqual(self.a.peek("room"), START[0][0])
        self.assertEqual(self.a.mem(0x02F4, 1)[0], 0x28)              # the usual characters
        self.a.run(6, fire=True)
        self.a.run(2)
        self.assertEqual(self.a.peek("s_on"), 1)


class WayThrough(RoomBase):
    """v68, Dominion step 4 (design.md: forward only; death in a room).
    Each room's back door is shut - solid from the start, drawn as a
    shutter; coming through it, a hero sees it open a moment, then slam
    shut (with its sound). A hero dying in a room whose challenge isn't
    done gets the room back as he found it; done, it stays done."""
    HEROES_AT = [(5, 140, 156), (5, 120, 156), (5, 100, 156)]

    def cell(self, r, c):
        return self.a.mem(0x2000 + r * 40 + c, 1)[0]

    def test_through_a_door_it_slams_shut_behind_him(self):
        shut = self.a.lbl["SHUT"]
        lo = self.a.lbl["sfx_shut"]
        for _ in range(60):
            self.a.run(1, right=True)
            if self.a.peek("room") == 1 and not self.a.peek("xfer"):
                break
        self.assertEqual(self.a.peek("room"), 1)
        self.assertEqual([self.cell(r, 0) for r in (19, 20, 21)], [0, 0, 0])   # open a moment
        heard, shut_at = False, None
        for i in range(20):
            self.a.run(1)
            pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
            heard |= any(ph[c] and lo <= (ph[c] << 8 | pl[c]) < lo + 40 for c in range(4))
            if shut_at is None and self.cell(20, 0) == shut:
                shut_at = i
        self.assertIsNotNone(shut_at)
        self.assertLess(shut_at, 12)
        self.assertEqual([self.cell(r, 0) for r in (19, 20, 21)], [shut] * 3)   # shut
        self.assertTrue(heard)
        for _ in range(80):                                       # no way back
            self.a.run(1, left=True)
        self.assertEqual((self.a.peek("room"), self.a.peek("px")), (1, 3))

    def test_a_start_room_shows_its_back_door_shut(self):
        shut = self.a.lbl["SHUT"]
        self.assertEqual([self.cell(r, 0) for r in (19, 20, 21)], [shut] * 3)


class RoomReset(RoomBase):
    """v68: dying in the jammer room before its machine is destroyed - the
    sentry he knocked over is back, the shield up again; after, it all
    stays done."""
    HEROES_AT = JAM_START

    def die(self):
        self.a.poke(self.a.lbl["dead"], bytes([1]))
        for _ in range(200):
            self.a.run(1)
            if not self.a.peek("dead") and not self.a.peek("xfer"):
                break
        self.a.run(2)

    def play(self, upto):
        import test_physics_model as M
        p = M.Planner(JAM_START)
        p.press(0, 10)
        M.jammer_fight(p)
        self.a.run(10)
        for st in p.seq[10:]:
            self.replay([st])
            if upto(self):
                return
        self.a.run(30)

    def test_dying_before_its_done_resets_the_room(self):
        self.play(lambda t: not t.a.peek("sn_on"))               # the sentry down...
        self.a.run(100)                                          # ...the shield gone
        self.assertEqual((self.a.peek("locked"), self.a.peek("rsolved", 8)[JAM_HALL]), (0, 1))
        self.die()
        self.assertEqual((self.a.peek("sn_on"), self.a.peek("locked"), self.a.peek("jm_hp"),
                          self.a.peek("rsolved", 8)[JAM_HALL], self.a.peek("rdone", 8)[JAM_HALL]),
                         (1, 1, 5, 0, 0))                        # as he found it
        jsh = self.a.lbl["JSH"]
        jm = ROOMS[JAM_HALL]["jammer"]
        self.assertTrue(jsh | 0x80 <= self.cell(jm["row"] + 3, jm["col"]) < (jsh + 8) | 0x80)   # shield drawn

    def test_dying_after_its_done_keeps_it_done(self):
        self.play(lambda t: False)
        self.assertEqual((self.a.peek("jm_hp"), self.a.peek("rdone", 8)[JAM_HALL]), (0, 1))
        self.die()
        self.assertEqual((self.a.peek("sn_on"), self.a.peek("locked"), self.a.peek("jm_hp"),
                          self.a.peek("rdone", 8)[JAM_HALL]), (0, 0, 0, 1))

    def cell(self, r, c):
        return self.a.mem(0x2000 + r * 40 + c, 1)[0]


class GunSound(RoomBase):
    """v65 (Josh after v64): the wall guns' own shot sound, "dunk-ting"."""
    HEROES_AT = [(TEST_HALL, 18, 156), (TEST_HALL, 42, 156), (TEST_HALL, 66, 156)]

    def test_the_guns_shot_is_its_own(self):
        lo = self.a.lbl["sfx_gshot"]
        heard = False
        for _ in range(150):
            self.a.run(1)
            pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
            heard |= any(ph[c] and lo <= (ph[c] << 8 | pl[c]) < lo + 24 for c in range(4))
        self.assertTrue(heard)


class CaveWaves(RoomBase):
    """v60 (Josh, on the 800XL): in the outer cave the dive's waves showed on
    one side only and vanished early (never drawn over the cave's rock,
    codes 96 up, since v35); they run out both ways there too."""

    def test_the_waves_run_both_ways_over_the_rock(self):
        self.a.run(10)
        self.a.run(6, up=True)
        self.a.run(1, fire=True)
        self.a.run(1, down=True, fire=True)
        for _ in range(60):
            self.a.run(1)
            if self.a.peek("slam") == 1:
                break
        cols = set()
        for _ in range(40):
            self.a.run(1)
            row = self.a.mem(0x2000 + 21 * 40, 40)
            cols |= {c for c, v in enumerate(row) if 40 <= v <= 45}
        x = self.a.peek("px") // 4
        self.assertTrue(cols and min(cols) <= x - 8 and max(cols) >= x + 8, (x, sorted(cols)))


class SecondLift(RoomBase):
    """Room 1's second lift (lift B, x 132..147): drawn with the missiles."""

    def test_drawn_where_it_is_with_its_pipe(self):
        self.to_room_1()
        for frames in (1, 60, 60, 60):            # at different heights
            self.a.run(frames)
            y = self.a.peek("e2_y")
            im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
            grey = (abs(im - im[y + 2, 2 * 134]).sum(2) < 10)   # its color, mid-lift
            wide = grey[y - 3:y + 8, 2 * 132:2 * 148].sum(1) >= 20
            rows = wide.nonzero()[0] + y - 3
            self.assertIn(rows.min(), (y - 1, y, y + 1))         # (drawn a frame behind)
            self.assertEqual(rows.max() - rows.min(), 3)          # 4 lines tall
            line = grey[rows.min() + 1]                          # (its second line: the
            lo = hi = 2 * 136                                    #  run of its colour
            while line[lo - 1]:                                  #  through its middle;
                lo -= 1                                          #  v61: a walkway's end
            while line[hi + 1]:                                  #  light can be grey
                hi += 1                                          #  beside it)
            self.assertLessEqual(lo, 2 * 132)
            self.assertEqual(hi, 2 * 148 - 1)                    # ...to x 147
            self.assertGreaterEqual(lo, 2 * 132 - 4)             # from x 132 (or a light)
            if y < 160:                           # its pipe below it, half as wide
                pipe = grey[y + 8:176, 2 * 136:2 * 144]
                self.assertGreater(pipe[:, :8].mean(), 0.9)



class GuardPost(RoomBase):
    """Room 2: the drone, its bombs, the hero's shot, the barred door."""

    def enter(self):
        while self.s()["x"] < 134 and self.a.peek("room") == 0:
            self.a.run(1, right=True, down=True)
        for _ in range(80):
            if self.a.peek("room") == 2 and self.a.peek("xfer") == 0:
                return
            self.a.run(1, right=True)
        self.fail("never reached the guard post")

    def cell(self, r, c):
        return self.a.mem(0x2000 + r * 40 + c)[0]

    def test_door_barred_and_drone_flying(self):
        self.enter()
        self.assertEqual((self.a.peek("d_hp"), self.a.peek("locked")), (3, 1))
        self.assertEqual([self.cell(r, 39) for r in (19, 20, 21)], [28] * 3)   # barrier
        self.a.run(2)
        dx, dy = self.a.peek("d_x"), self.a.peek("d_y")
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        drone = im[dy - 2:dy + 10, 2 * (dx - 2):2 * (dx + 10)]
        reds = [c for c in drone.reshape(-1, 3) if c[0] > 2 * c[2] and c[0] > 60]
        self.assertGreater(len(reds), 20)                 # a rust-red drone, there
        self.assertEqual(self.a.peek("nlifts"), 0)        # player 3 is the drone here

    def test_fire_held_reaches_out_then_shoots_on_release(self):
        """Josh, v20: fire held = the arm reaches out past his body
        (drawn 2 px further forward); let go = the shot leaves the fist."""
        self.enter()
        self.a.run(10)
        x = int(self.s()["x"])
        def arm_pixels():
            im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
            cells = im[FLOOR_Y + 7, 2 * (x + 8):2 * (x + 10)]
            return sum(1 for c in cells if c.sum() > 120)
        self.assertEqual(arm_pixels(), 0)                 # standing: nothing out there
        self.a.run(6, fire=True)
        self.assertEqual((self.a.peek("aiming"), self.a.peek("s_on")), (1, 0))
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 23)   # the aiming pose
        self.assertEqual(self.a.peek("doff"), 2)
        self.assertGreater(arm_pixels(), 0)               # the arm reaches out
        self.a.run(1)
        self.a.run(1)                                     # (a frame late) let go: the shot
        self.assertEqual(self.a.peek("s_on"), 1)
        sx, sy = self.a.peek("s_x"), self.a.peek("s_y")
        self.assertEqual(sy, FLOOR_Y + 7)                 # from the fist
        self.assertGreaterEqual(sx, x + 10)               # in front of it, moving right
        self.a.run(1)
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        row = im[sy - 1:sy + 3, 2 * (x + 6):2 * (x + 34)]
        laser = [c for c in row.reshape(-1, 3) if c[0] > 150 and c[1] > 150 and c[2] < 120]
        self.assertTrue(laser)                            # the laser yellow, not his suit
        self.a.run(3)
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 15)   # the recoil
        self.assertEqual(self.a.peek("doff"), 0)
        for _ in range(40):                               # flies off (or into the tower)
            self.a.run(1)
        self.assertEqual(self.a.peek("s_on"), 0)

    def test_held_fire_aims_and_one_release_shoots_once(self):
        self.enter()
        self.a.run(10)
        x = int(self.s()["x"])
        shots = 0
        prev = 0
        for i in range(80):
            self.a.run(1, fire=True, right=i > 20)        # (planted: the stick only turns him)
            on = self.a.peek("s_on")
            shots += on and not prev
            prev = on
        self.assertEqual((shots, int(self.s()["x"])), (0, x))
        for _ in range(20):
            self.a.run(1)
            on = self.a.peek("s_on")
            shots += on and not prev
            prev = on
        self.assertEqual(shots, 1)

    def test_shooting_the_drone_down_opens_the_door(self):
        import test_physics_model as M
        seq, _, _, _ = M.guard_post_inputs()
        self.a.close()
        self.a = M.Atari()
        self.a.run(30)
        for st in seq:
            self.a.run(1, left=bool(st & M.L), right=bool(st & M.R), up=bool(st & M.U),
                       down=bool(st & M.D), fire=bool(st & M.F))
        self.assertEqual(self.a.peek("room"), 3)          # out the far door (the sentry hall)
        self.assertEqual(self.a.peek("rsolved", 8)[2], 1)
        for _ in range(60):                               # and back in: still open
            self.a.run(1, left=True)
            if self.a.peek("room") == 2 and self.a.peek("xfer") == 0:
                break
        self.a.run(2)
        self.assertEqual(self.a.peek("locked"), 0)
        self.assertNotIn(28, [self.cell(r, 39) for r in (19, 20, 21)])   # barrier gone


class Combat(RoomBase):
    """v20 combat details on the cartridge."""

    def enter(self):
        while self.s()["x"] < 134 and self.a.peek("room") == 0:
            self.a.run(1, right=True, down=True)
        for _ in range(80):
            if self.a.peek("room") == 2 and self.a.peek("xfer") == 0:
                return
            self.a.run(1, right=True)
        self.fail("never reached the guard post")

    def test_fire_held_then_up_shoots_straight_up_without_jumping(self):
        self.enter()
        self.a.run(10)
        y = int(self.s()["y"])
        self.a.run(2, fire=True)
        self.a.run(4, up=True, fire=True)                 # (fires on the 3rd frame)
        self.assertEqual((self.a.peek("s_on"), self.a.peek("s_dir")), (1, 2))
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 16)   # the arm-up pose
        self.a.run(20, up=True, fire=True)
        self.assertEqual(int(self.s()["y"]), y)           # no jump
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 16)   # arm stays raised
        for _ in range(3):                                # Josh, v21: fire still held,
            self.a.run(50, fire=True)                     # each push up shoots again
            self.a.run(4, up=True, fire=True)
            self.assertEqual((self.a.peek("s_on"), self.a.peek("s_dir")), (1, 2))
            self.a.run(10, up=True, fire=True)
            self.assertEqual(int(self.s()["y"]), y)       # never a jump

    def test_v69_a_hit_takes_two_energy_the_last_zaps(self):
        """(v69, Josh) Energy 8; a drone's hit takes 2 - so four hits, not
        two. With 2 left, the next hit zaps him."""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.goto_surface(p, 80, 84, 99)
        self.replay(p.seq)
        self.a.poke(self.a.lbl["hp"], [2])
        for _ in range(3000):
            self.a.run(1)
            if self.a.peek("dead") or self.a.peek("inv"):
                break
        self.assertEqual((self.a.peek("dead"), self.a.peek("hp")), (1, 0))

    def test_first_hit_oof_pauses_play_16_frames(self):
        """The first hit plays Josh's recorded "oof": play stops for 16
        frames (the step that plays it, then 15 with no VBI), then goes on
        with him blinking."""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.goto_surface(p, 80, 84, 99)
        self.replay(p.seq)
        for _ in range(3000):
            self.a.run(1)
            if self.a.peek("inv"):
                break
        self.assertEqual(self.a.peek("hp"), 6)                     # (v69) 8 - 2
        steps = []
        for _ in range(24):
            self.a.run(1)
            steps.append(self.a.peek("frames"))
        moved = [b != a for a, b in zip(steps, steps[1:])]
        self.assertEqual(moved[:15], [False] * 15)       # paused while it plays
        self.assertTrue(all(moved[16:]))                 # then a step every frame

    def test_diagonal_shot_pose_and_streak(self):
        """Josh, after v29: fire held + up-right: the diagonal pose (arm up by
        his face, drawn 2 px forward) and a streak leaning "/" as it flies.
        (From the perch: open air above.)"""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.goto_surface(p, 80, 84, 99)
        self.replay(p.seq)
        self.a.run(2)
        self.a.run(2, fire=True)
        self.a.run(4, up=True, right=True, fire=True)
        self.assertEqual((self.a.peek("s_on"), self.a.peek("s_dir")), (1, 3))
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 25)   # the diagonal pose
        self.assertEqual(self.a.peek("doff"), 2)
        self.a.run(3, up=True, right=True, fire=True)
        self.assertEqual(self.a.peek("s_on"), 1)
        sx, sy = self.a.peek("s_x"), self.a.peek("s_y")
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        rows = {}
        for y in range(sy - 4, sy + 8):                     # (the VBI drew it a frame back)
            xs = [x for x in range(2 * (sx - 4), 2 * (sx + 6)) if im[y, x].sum() > 300]
            if xs:
                rows[y] = sum(xs) / len(xs)
        ys = sorted(rows)
        self.assertGreaterEqual(len(ys), 3, rows)
        self.assertGreater(rows[ys[0]], rows[ys[-1]])       # top further right: "/"

    def test_same_laser_color_for_every_hero(self):
        self.a.place([(2, 18, 156), (2, 9, 156), (2, 0, 156)])   # all three in the guard post
        self.a.run(10)
        cols = set()
        for k in range(3):
            self.a.run(1, fire=True)
            self.a.run(2)
            cols.add(self.a.mem(0x02C7)[0])               # PF3: the missiles' color
            self.a.run(30)
            self.a.run(1, key=" ")                        # next hero
            self.a.run(10)
        self.assertEqual(cols, {0x1E})

    def test_two_hits_then_zapped_rising_into_a_cloud(self):
        import test_physics_model as M
        seq, hps, end = M.perch_inputs()
        # replay up to the zap
        p = M.Planner()
        M.to_room_2(p)
        M.goto_surface(p, 80, 84, 99)
        self.replay(p.seq)
        hits, blinked = [], False
        for _ in range(3000):
            self.a.run(1)
            if self.a.peek("inv") and self.a.peek("anim_f") % NFRAMES == 22:
                blinked = True                            # hidden: blinking after a hit
            if self.a.peek("dead"):
                break
        self.assertTrue(blinked)
        self.assertEqual((self.a.peek("dead"), self.a.peek("dtype")), (1, 1))
        self.a.run(12)
        self.assertIn(self.a.mem(0x02C0)[0], (0x1E,))     # the yellow cloud
        dpy = [self.a.peek("dpy")]
        for _ in range(30):
            self.a.run(1)
            dpy.append(self.a.peek("dpy"))
        self.assertLess(dpy[-1], dpy[0])                  # drawn higher and higher

    def touch_barrier(self):
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.goto_surface(p, 176, 136, 155)                  # the far floor, drone still up
        p.until(lambda s: s.dead, M.R)                    # walk into it
        self.replay(p.seq[:-4])
        for _ in range(8):
            if self.a.peek("dead"):
                break
            self.a.run(1, right=True)
        self.assertEqual((self.a.peek("dead"), self.a.peek("dtype")), (1, 2))
        self.assertLess(self.a.peek("dead_t"), 3)

    def test_live_door_fries_him_into_grey_smoke(self):
        """Josh, after v39: running into a live energy door is its own
        death - an electric flicker, then (Josh, after v41) the zap's very
        evaporation, rising, only in grey and white."""
        self.touch_barrier()
        flick = set()
        while self.a.peek("dead_t") < 7:
            self.a.run(1)
            flick.add(self.a.mem(0x02C0)[0])
        self.assertEqual(flick, {0x0E, 0x9C})             # white / pale blue
        zap = [self.a.mem(self.a.lbl["zap_seq"] + k)[0] for k in range(23)]
        frames, dpy = [], []
        while self.a.peek("dead"):
            self.a.run(1)
            if self.a.peek("dead") and self.a.peek("dead_t") >= 12:
                frames.append((self.a.peek("dead_t") >> 2, self.a.peek("anim_f") % NFRAMES))
                dpy.append(self.a.peek("dpy"))
                self.assertEqual(list(self.a.mem(0x02C0, 3)), [0x08, 0x0E, 0x08])   # grey, white
        self.assertTrue(all(f in (zap[b], zap[b - 1]) for b, f in frames[1:-1]), frames)   # the zap's frames
        self.assertGreaterEqual(len({f for _, f in frames}), 4)
        self.assertLess(dpy[-2], dpy[0])                  # rising

    def test_barrier_stays_open_when_switching_heroes_by_it(self):
        """Josh, v26: back in the cleared guard post from the inner hall
        (all three arrive by the right door), switching heroes brought the
        barrier's picture back. It must stay open."""
        self.to_room_1()
        for _ in range(200):                              # back left into room 2
            self.a.run(1, left=True)
            if self.a.peek("room") == 2 and self.a.peek("xfer") == 0:
                break
        self.a.run(30)
        self.assertEqual(self.a.peek("locked"), 0)
        cells = lambda: [self.a.mem(0x2000 + r * 40 + 39)[0] & 0x7F for r in (19, 20, 21)]
        self.assertNotIn(28, cells())
        for _ in range(3):                                # every hero in turn
            self.a.run(1, key=" ")
            self.a.run(20)
            self.assertNotIn(28, cells())

    def test_barrier_dissolves(self):
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.fight(p)
        self.replay(p.seq)
        self.a.run(2)                                     # (input a frame late)
        left = self.a.peek("bar_d")
        self.assertGreater(left, 0)                       # exploding: the door waits...
        for _ in range(left - 2):
            self.a.run(1)
            self.assertEqual(self.a.peek("locked"), 1)
        stages = []
        for _ in range(60):
            self.a.run(1)
            c = self.a.mem(0x2000 + 20 * 40 + 39)[0]
            if not stages or stages[-1] != c:
                stages.append(c)
            if c == 0:
                break
        self.assertEqual(stages[-4:], [29, 30, 31, 0])    # thinner and thinner, gone
        self.assertEqual(self.a.peek("locked"), 0)


class JakeColors(unittest.TestCase):
    """Jake's suit colors: orange $2A (Josh's pick), dark grey, skin. Fire
    changes nothing (the temporary color picker is gone)."""

    def test_colors_fixed_and_fire_changes_nothing(self):
        a = Atari()
        try:
            a.run(30)
            self.assertEqual(list(a.mem(0x02C0, 3)), [0x2A, 0x04, 0x3C])   # PCOLR0-2
            for _ in range(5):
                a.run(2, fire=True)
                a.run(2)
            self.assertEqual(list(a.mem(0x02C0, 3)), [0x2A, 0x04, 0x3C])
            self.assertEqual(a.state()["y"], 156)                          # fire never jumped
        finally:
            a.close()


if __name__ == "__main__":
    unittest.main()


class Sound(RoomBase):
    """Josh's sound list (docs/design.md): each effect starts where it
    should (read from the sound player's state), and the game is audible."""

    def heard_during(self, seq, extra=0):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
        import test_physics_model as M
        from sfx import EFFECTS
        rng = {n: (self.a.lbl["sfx_" + n], self.a.lbl["sfx_" + n] + 2 * len(f) + 1)
               for n, (c, f) in EFFECTS.items()}
        heard = set()
        for st in list(seq) + [0] * extra:
            self.a.run(1, left=bool(st & M.L), right=bool(st & M.R), up=bool(st & M.U),
                       down=bool(st & M.D), fire=bool(st & M.F), key=" " if st & M.K else None)
            pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
            for i in range(4):
                ad = ph[i] << 8 | pl[i]
                if ph[i]:
                    heard |= {n for n, (lo, hi) in rng.items() if lo <= ad < hi}
        return heard

    def test_silent_at_power_on(self):
        self.assertEqual(list(self.a.peek("sfx_ph", 4)), [0, 0, 0, 0])

    def test_guard_post_fight_sounds(self):
        import test_physics_model as M
        fmt = self.a.rec("/tmp/a8_guard_post.raw")
        heard = self.heard_during(M.guard_post_inputs()[0])
        self.a.rec(None)
        for n in ("jump", "thud", "pew", "bomb", "whaa", "boom", "door"):
            self.assertIn(n, heard)
        x = self.a.pcm("/tmp/a8_guard_post.raw", fmt)
        self.assertGreater(np.abs(x).max(), 0.05)          # it really makes sound

    def test_drone_shot_and_zap_death_sounds(self):
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.goto_surface(p, 80, 84, 99)
        heard = self.heard_during(p.seq, 1200)
        self.assertIn("eshot", heard)
        self.assertIn("zap", heard)
        self.assertNotIn("squish", heard)

    def test_drone_sounds_are_the_v49_picks(self):
        """Josh, 2026-12-04: the drone's shot is the "tin rattle", its
        bomb the "doom whistle" - on the cartridge as booked: the shot in
        clipped bursts (silent frames between) of a high harsh buzz, the
        bomb a long falling whistle that grows louder."""
        from sfx import EFFECTS, BUZZ
        for n in ("eshot", "bomb"):
            data = EFFECTS[n][1]
            at = self.a.lbl["sfx_" + n]
            self.assertEqual(list(self.a.mem(at, 2 * len(data) + 1)),
                             [b for c, f in data for b in (c, f)] + [0], n)
        shot = EFFECTS["eshot"][1]
        self.assertEqual([c & 15 == 0 for c, _ in shot].count(True), 3)      # three rests
        self.assertTrue(all(c & 0xE0 == BUZZ for c, _ in shot if c & 15))
        bomb = EFFECTS["bomb"][1]
        self.assertEqual(len(bomb), 32)
        self.assertLess(bomb[0][1], bomb[-1][1])                              # falling
        self.assertLess(bomb[0][0] & 15, bomb[27][0] & 15)                    # swelling

    def test_squish_is_the_booked_v25_one(self):
        """Josh, after v28: the squish is v25's (noise and buzz in turn,
        sliding down from 8 to 70, volume 13 down to 1, 18 frames)."""
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
        from sfx import EFFECTS
        ch, frames = EFFECTS["squish"]
        want = [((0x80 if i % 2 == 0 else 0xC0) | round(13 - 12 * i / 17), round(8 + 62 * i / 17))
                for i in range(18)]
        self.assertEqual((ch, frames), (1, want))
        at = self.a.lbl["sfx_squish"]
        self.assertEqual(list(self.a.mem(at, 37)), [b for p in want for b in p] + [0])

    def test_live_door_sizzles(self):
        """Josh, after v39: fried on the energy door, a sizzle - not the
        zap, not the squish."""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.goto_surface(p, 176, 136, 155)
        p.until(lambda s: s.dead, M.R)
        heard = self.heard_during(p.seq, 30)
        self.assertIn("sizzle", heard)
        self.assertNotIn("zap", heard)
        self.assertNotIn("squish", heard)

    def test_aces_hop_jets_and_live_floor_sizzles(self):
        """Josh, 2026-12-03: Ace's jet hop goes off with a jet's burst;
        walking onto room 4's live floor fries Jake - the energy door's
        sizzle."""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_4(p)
        n = len(p.seq)
        M.hop_live_floor(p, M.R)
        heard = self.heard_during(p.seq, 10)
        self.assertIn("jet", heard)
        q = M.Planner()
        M.to_room_4(q)
        q.until(lambda s: s.dead, M.R, 200)
        self.setUp()
        heard = self.heard_during(q.seq, 30)
        self.assertIn("sizzle", heard)
        self.assertEqual(self.a.peek("dtype"), 2)

    def test_squash_death_squishes(self):
        import test_physics_model as M
        heard = self.heard_during(M.squash_inputs(), 30)
        self.assertIn("squish", heard)
        self.assertNotIn("zap", heard)

    def test_walking_patters(self):
        heard = set()
        import test_physics_model as M
        heard = self.heard_during([M.R] * 60 + [M.L] * 60)
        self.assertIn("step", heard)

    def test_lifts_hum_only_while_moving(self):
        """Room 0's lift: the hum is there while it rises or sinks, not
        while it waits (the sound is recorded per frame)."""
        fmt = self.a.rec("/tmp/a8_hum.raw")
        states, sizes = [], []
        import os as _os
        for _ in range(400):
            self.a.run(1)
            states.append(self.a.peek("ev_s"))
            sizes.append(_os.path.getsize("/tmp/a8_hum.raw"))
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_hum.raw", fmt)
        w = fmt[1] * fmt[2]
        moving, waiting = [], []
        for i in range(10, len(sizes)):
            seg = x[sizes[i - 1] // w:sizes[i] // w]
            if len(seg) and states[i] == states[i - 1] == states[i - 2]:
                (moving if states[i] & 1 else waiting).append(np.std(seg))
        self.assertTrue(moving and waiting)
        self.assertGreater(np.median(moving), 0.004)          # humming
        self.assertLess(np.median(waiting), 0.001)            # quiet
        self.assertGreater(np.median(moving), 5 * np.median(waiting) + 1e-4)

    def test_the_oof_is_josh_take_4(self):
        """Josh, v26: take 4 is the one."""
        rom = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "build", "citadel.rom"), "rb").read()
        take4 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                  "assets", "audio", "oof_take4.nib"), "rb").read()
        at = self.a.lbl["oof_sample"] - 0x8000 + 2 * 0x2000     # bank 2
        self.assertEqual(rom[at:at + len(take4)], take4)

    def test_two_lifts_two_voices(self):
        """Josh, v26: in the 2-lift room each lift hums on its own channel
        (the second a fifth above), so both sound together instead of one
        hum jumping between them. Checked in the recorded sound: while both
        move, both pitches are there; while only one moves, only its own."""
        import os as _os
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
        from sfx import LIFT_HUM
        self.to_room_1()
        fmt = self.a.rec("/tmp/a8_hum2.raw")
        rows, sizes = [], []
        for _ in range(900):
            self.a.run(1)
            rows.append((self.a.peek("ev_s"), self.a.peek("e2_s"), self.a.peek("lcur")))
            sizes.append(_os.path.getsize("/tmp/a8_hum2.raw"))
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_hum2.raw", fmt)
        w = fmt[1] * fmt[2]
        rate = fmt[0]

        def hz(audf):
            return 63921 / (2 * (audf + 1))

        def band_power(seg, lift):
            f = np.fft.rfftfreq(len(seg), 1 / rate)
            p = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
            lo = min(hz(v) for v in LIFT_HUM["lifts"][lift]["up"] + LIFT_HUM["lifts"][lift]["down"]) - 4
            hi = max(hz(v) for v in LIFT_HUM["lifts"][lift]["up"] + LIFT_HUM["lifts"][lift]["down"]) + 4
            ref = p[(f > 60) & (f < 600)].mean()
            return p[(f >= lo) & (f <= hi)].max() / ref

        def stretch(want):
            """The longest run of frames where (lift 1 moving, lift 2 moving) == want."""
            best, cur = (0, 0), None
            for i, (a, b, l) in enumerate(rows):
                m = (a & 1, b & 1) if not l else (b & 1, a & 1)
                if m == want:
                    cur = cur if cur is not None else i
                    if i - cur > best[1] - best[0]:
                        best = (cur, i)
                else:
                    cur = None
            return best

        both = stretch((1, 1))
        self.assertGreater(both[1] - both[0], 12)
        seg = x[sizes[both[0] + 2] // w:sizes[both[1]] // w]
        self.assertGreater(band_power(seg, 0), 20)
        self.assertGreater(band_power(seg, 1), 20)
        one = stretch((1, 0))
        if one[1] - one[0] > 12:
            seg = x[sizes[one[0] + 2] // w:sizes[one[1]] // w]
            self.assertGreater(band_power(seg, 0), 20)
            self.assertLess(band_power(seg, 1), band_power(seg, 0) / 10)

    def test_no_hum_left_ringing_after_the_2_lift_room(self):
        """Josh, v27: leaving the 2-lift room while a lift moved left its
        tone ringing in the next room. Leave while both hum; the guard post
        (later the sentry hall, then the live floor room; since v47 the
        breach: nothing moving) must then be quiet."""
        import os as _os
        self.to_room_1()
        for _ in range(900):                              # both lifts moving
            self.a.run(1)
            if self.a.peek("ev_s") & 1 and self.a.peek("e2_s") & 1:
                break
        self.assertTrue(self.a.peek("ev_s") & 1 and self.a.peek("e2_s") & 1)
        for _ in range(3):                                # (v68: no door back -
            self.a.run(1, key=" ")                        #  away by switching to
            self.a.run(60)                                #  the hero in the breach)
            if self.a.peek("room") == 5:
                break
        self.assertEqual(self.a.peek("room"), 5)          # (the breach)
        self.a.run(40)
        fmt = self.a.rec("/tmp/a8_after.raw")
        self.a.run(60)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_after.raw", fmt)
        self.assertLess(np.std(x), 0.002)                 # silence


    def test_live_drone_hums(self):
        """Josh, after v30: a live drone hums (a raspy rotor buzz on channel
        4, DRONE_HUM); once it's destroyed the hum is gone. Checked in the
        recorded sound: the buzz's pitches (the 4-bit buzz repeats every 15
        clock steps) are there while it lives, not after."""
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
        from sfx import DRONE_HUM
        import test_physics_model as M
        hz = [63921 / (f + 1) / 15 for f in DRONE_HUM["audf"]]
        ratio = max(hz) / min(hz)
        self.assertAlmostEqual(12 * np.log2(ratio), 6, delta=0.1)   # a tritone (Josh, v33)

        def buzz(path, fmt):
            x = self.a.pcm(path, fmt)
            f = np.fft.rfftfreq(len(x), 1 / fmt[0])
            p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
            ref = p[(f > 60) & (f < 1500)].mean() + 1e-12
            return min(p[(f > h - 6) & (f < h + 6)].max() for h in hz) / ref   # both notes

        p = M.Planner()
        M.to_room_2(p)
        self.replay(p.seq)
        self.assertGreater(self.a.peek("d_hp"), 0)
        self.a.run(30)                                     # (v68: its door shut - that
        fmt = self.a.rec("/tmp/a8_drone.raw")              #  sound over)
        self.a.run(40)                                     # just arrived, drone alive
        self.a.rec(None)
        self.assertGreater(buzz("/tmp/a8_drone.raw", fmt), 8)       # (absent: about 1)
        M.fight(p)                                         # ...shot down (still in the
        self.setUp()                                       # guard post: the sentry hall
        self.replay(p.seq)                                 # next door has its own sounds)
        self.a.run(200)
        self.assertEqual((self.a.peek("d_hp"), self.a.peek("room")), (0, 2))
        fmt = self.a.rec("/tmp/a8_drone2.raw")
        self.a.run(40)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_drone2.raw", fmt)
        self.assertLess(np.std(x), 0.002)                  # quiet


    def test_sound_survives_a_stray_pokey_setting(self):
        """Josh, after v35: on the real 800XL (via his AVGCart) channels 3
        and 4 came out wrong - lift hums a toneless rumble or a whistle, the
        drone's sounds odd, until the first oof (which happened to reset the
        chip). A loader had left POKEY's channels 3 and 4 joined, as for
        serial I/O (AUDCTL $28). The game now resets AUDCTL every frame: set
        it wrong mid-play and the lift's hum is still its ~135 Hz tone."""
        import os as _os
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
        from sfx import LIFT_HUM
        self.a.pokey(8, 0x28)                              # what the loader left
        for _ in range(400):
            self.a.run(1)
            if self.a.peek("ev_s") & 1:
                break
        self.a.pokey(8, 0x28)                              # ...and again, mid-play
        self.a.run(2)
        fmt = self.a.rec("/tmp/a8_audctl.raw")
        self.a.run(40)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_audctl.raw", fmt)
        f = np.fft.rfftfreq(len(x), 1 / fmt[0])
        p = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        peak = f[(f > 20)][np.argmax(p[(f > 20)])]
        hz = [63921 / (2 * (v + 1)) for v in LIFT_HUM["lifts"][0]["up"]]
        self.assertTrue(min(hz) - 5 <= peak <= max(hz) + 5, peak)

    def test_patrolling_sentry_sounds(self):
        """Josh, after v35: the sentry needs a sound - a servo whine that
        warbles with its stride, and a clank every other step; gone once
        it's knocked over."""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.clear_guard_post(p)
        p.until(lambda s: s.room == 3 and s.xfer == 0, M.R)
        heard = self.heard_during(p.seq, 60)
        self.assertIn("sstep", heard)
        # (v39: it stands still now and then - the whine while it walks
        # its longest leg, 56 to 70; Josh, after v39: and still while it
        # stands at 63 - only the clank follows its steps)
        for _ in range(600):
            if (self.a.peek("sn_leg"), self.a.peek("sn_wait"), self.a.peek("sn_x")) == (0, 0, 56):
                break
            self.a.run(1)
        fmt = self.a.rec("/tmp/a8_sentry.raw")
        self.a.run(12)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_sentry.raw", fmt)
        f = np.fft.rfftfreq(len(x), 1 / fmt[0])
        pw = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        band = pw[(f > 420) & (f < 520)].max() / (pw[(f > 60) & (f < 1500)].mean() + 1e-12)
        self.assertGreater(band, 8)                        # the whine
        for _ in range(600):
            if self.a.peek("sn_leg") == 2 and self.a.peek("sn_x") == 63:
                break
            self.a.run(1)
        self.a.run(8)                                      # (its last clank dies away)
        self.assertGreater(self.a.peek("sn_wait"), 20)     # standing
        fmt = self.a.rec("/tmp/a8_sentry3.raw")
        self.a.run(26)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_sentry3.raw", fmt)
        pw = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        f = np.fft.rfftfreq(len(x), 1 / fmt[0])
        band = pw[(f > 420) & (f < 520)].max() / (pw[(f > 60) & (f < 1500)].mean() + 1e-12)
        self.assertGreater(band, 8)                        # standing: the whine goes on
        # (Josh, after v40: its wobble too - the pitch, frame by frame,
        # still swings across its range while it stands)
        n = fmt[0] // 60
        hz = []
        for k in range(len(x) // n):
            w = x[k * n:(k + 1) * n] - x[k * n:(k + 1) * n].mean()
            ac = np.correlate(w, w, "full")[n - 1:]
            lo, hi = fmt[0] // 560, fmt[0] // 400           # periods of 400-560 Hz
            hz.append(fmt[0] / (lo + int(np.argmax(ac[lo:hi]))))
        self.assertGreater(max(hz) - min(hz), 25, hz)      # the wobble
        M.slam_sentry(p)
        self.setUp()
        self.replay(p.seq)
        self.a.run(60)
        self.assertEqual(self.a.peek("sn_on"), 0)
        fmt = self.a.rec("/tmp/a8_sentry2.raw")
        self.a.run(40)
        self.a.rec(None)
        self.assertLess(np.std(self.a.pcm("/tmp/a8_sentry2.raw", fmt)), 0.002)   # quiet


class EnergyBarrier(RoomBase):
    """Josh, v27: while shut, the barrier's energy crawls (its glyph's rows
    turn one up every 4 frames); once open it stays still (and gone)."""

    def glyph(self):
        return self.a.mem(self.a.lbl["BARGLYPH"], 8)

    def test_energy_crawls_while_shut(self):
        self.a.run(1, right=True)
        while self.a.peek("room") == 0:
            self.a.run(1, right=True, down=True)
        self.a.run(20)
        self.assertEqual(self.a.peek("locked"), 1)
        seen = set()
        for _ in range(8):
            g = self.glyph()
            seen.add(g)
            self.a.run(4)
        self.assertGreaterEqual(len(seen), 4)              # it moves
        g = sorted(seen)[0]
        rots = {g[k:] + g[:k] for k in range(8)}
        self.assertTrue(seen <= rots)                      # the same shape, turned


class SentryHall(RoomBase):
    """Jake's melee in the sentry hall (room 3), on the cartridge's screen:
    the sentry (player 3, brass), the dive and strike poses, the shockwave
    (Josh, after v34: "))" and "((" in ice blue, as characters on the row
    above the floor), the cracked plates opening."""

    def arrive(self):
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        M.clear_guard_post(p)
        p.until(lambda s: s.room == 3 and s.xfer == 0, M.R)
        self.replay(p.seq)
        self.a.run(2)
        self.assertEqual(self.a.peek("room"), 3)
        return p

    def cell(self, r, c):
        return self.a.mem(0x2000 + r * 40 + c)[0]

    def test_sentry_patrol_is_not_a_metronome(self):
        """Josh, after v36: its patrol less rhythmic. It stands still for
        different lengths of time and turns short of its stretch's ends
        too - the legs in rooms.py, played by the cartridge."""
        from rooms import ROOMS
        path = ROOMS[3]["sentry"]["path"]
        self.arrive()
        xs = []
        for _ in range(2 * sum(w for _, w in path) + 4 * 14 * len(path)):
            xs.append(self.a.peek("sn_x"))
            self.a.run(1)
        runs, n = [], 1                                    # how long it stands still
        for a, b in zip(xs, xs[1:]):
            if a == b:
                n += 1
            else:
                if n > 1:
                    runs.append(n)
                n = 1
        self.assertGreaterEqual(len(set(runs)), 4)         # pauses of different lengths
        turns = {xs[i] for i in range(1, len(xs) - 1)
                 if (xs[i] - xs[i - 1]) * (xs[i + 1] - xs[i]) < 0}
        stops = {xs[i] for i in range(1, len(xs) - 1)
                 if xs[i] != xs[i - 1] and xs[i] == xs[i + 1]}
        self.assertTrue({x for x, _ in path} <= turns | stops, (turns, stops))
        self.assertTrue(any(56 < x < 70 for x in turns | stops))   # turns short of the ends
        self.assertEqual((min(xs), max(xs)), (56, 70))     # on its stretch

    def test_sentry_drawn_walking(self):
        self.arrive()
        self.assertEqual(self.a.peek("sn_on"), 1)
        self.a.run(1)
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        x = self.a.peek("sn_x")
        top = 176 - 16
        box = im[top:top + 16, 2 * (x - 2):2 * (x + 10)]
        self.assertGreater(int((box.sum(axis=2) > 150).sum()), 40)   # something's there
        self.assertEqual([self.cell(13, c) for c in (31, 32, 33, 34)], [22] * 4)   # cracked plates

    def test_dive_strike_and_wave(self):
        self.arrive()
        self.a.run(1, down=True, fire=True)                         # on the ground: no dive
        self.a.run(3)
        self.assertEqual(self.a.peek("slam"), 0)
        for _ in range(40):                                         # away from the waiting
            self.a.run(1, right=True)                               # heroes (the wave isn't
            if self.s()["x"] >= 34:                                 # drawn over them)
                break
        self.a.run(10)
        self.a.run(6, up=True)
        self.a.run(1, fire=True)                                    # in the air: fire,
        self.a.run(1, down=True, fire=True)                         # then down - dive
        self.a.run(2)
        self.assertEqual(self.a.peek("slam"), 2)
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 27)       # diving
        for _ in range(60):
            self.a.run(1)
            if self.a.peek("slam") == 1:
                break
        self.a.run(4)
        self.assertEqual(self.a.peek("anim_f") % NFRAMES, 26)       # the strike
        row = [self.cell(21, c) for c in range(40)]                 # the wave: glyphs 40-45
        self.assertTrue(any(40 <= v <= 42 for v in row), row)       # "))" running right
        self.assertTrue(any(43 <= v <= 45 for v in row), row)       # "((" running left
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        c = next(c for c, v in enumerate(row) if 40 <= v <= 45)
        cell = im[168:176, 8 * c:8 * c + 8]
        blue = [px for px in cell.reshape(-1, 3) if px[2] > 150 and px[2] > px[0] + 40]
        self.assertTrue(blue)                                       # ice blue
        for _ in range(40):
            self.a.run(1)
        self.assertFalse(any(40 <= self.cell(21, c) <= 45 for c in range(40)))   # gone after

    def test_diving_onto_the_plates_opens_them(self):
        import test_physics_model as M
        p = self.arrive()
        M.slam_sentry(p)
        M.goto_surface(p, *M.ROOF_LEFT)
        p.until(lambda s: s.px >= M.ON_CRACKS, M.R)
        p.press(0, 10)
        self.setUp()
        self.replay(p.seq)
        self.a.run(2)
        self.assertEqual([self.cell(13, c) for c in (31, 32, 33, 34)], [22] * 4)
        self.a.run(4, up=True)
        self.a.run(1, down=True, fire=True)
        for _ in range(40):
            self.a.run(1)
            if self.a.peek("rbroke", 8)[3]:
                break
        self.a.run(2)
        self.assertEqual(self.a.peek("rbroke", 8)[3], 1)
        self.assertEqual(self.a.peek("wv_t"), 0)                    # no wave
        crumble = self.a.lbl["CRUMBLE"]                             # (v64: they break
        self.assertTrue(all(crumble <= self.cell(13, c) <= crumble + 2  #  apart first...
                            for c in (31, 32, 33, 34)))
        for _ in range(30):
            if not self.a.peek("cr_t"):
                break
            self.a.run(1)
        self.assertEqual([self.cell(13, c) for c in (31, 32, 33, 34)], [0] * 4)   # ...open
        self.assertEqual([self.cell(13, c) for c in (30, 35)], [1, 1])            # the rest stays
        for _ in range(60):
            self.a.run(1)
        self.assertGreater(self.s()["y"], 84)                        # dropped in

    def test_melee_sounds(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "citadel"))
        from sfx import EFFECTS
        heard = set()
        self.arrive()
        rng = {n: (self.a.lbl["sfx_" + n], self.a.lbl["sfx_" + n] + 2 * len(f) + 1)
               for n, (c, f) in EFFECTS.items()}
        self.a.run(4, fire=True)                                     # a shot: clank off its armour
        for i in range(90):
            self.a.run(1, up=(30 <= i < 36), down=(i == 36), fire=(i == 36))   # ...a dive
            pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
            for k in range(4):
                ad = ph[k] << 8 | pl[k]
                if ph[k]:
                    heard |= {n for n, (lo, hi) in rng.items() if lo <= ad < hi}
        for n in ("clank", "slam"):
            self.assertIn(n, heard)


class LiveFloor(RoomBase):
    """Room 4 (Josh, 2026-12-03): a strip of live floor only Ace's jet hop
    crosses; on the cartridge's screen."""

    def arrive(self):
        import test_physics_model as M
        p = M.Planner()
        M.to_room_4(p)
        self.replay(p.seq)
        self.a.run(2)
        self.assertEqual(self.a.peek("room"), 4)
        return p

    def test_live_floor_drawn_and_crawling(self):
        self.arrive()
        row = [self.a.mem(0x2000 + 22 * 40 + c)[0] for c in range(40)]
        live = self.a.lbl["LIVEGLYPH"]
        self.assertEqual([c for c in range(40) if row[c] == self.a.lbl["LIVE"]],
                         list(range(14, 28)))
        seen = set()
        for _ in range(8):
            seen.add(self.a.mem(live, 8))
            self.a.run(4)
        self.assertGreaterEqual(len(seen), 4)              # the arcs crawl

    def test_aces_hop_kick_pose(self):
        """Ace hopping: the kick pose (foot out) all the way over."""
        import test_physics_model as M
        p = self.arrive()
        n = len(p.seq)
        M.hop_live_floor(p, M.R)
        poses = set()
        for st in p.seq[n:]:
            self.replay([st])
            if self.a.peek("kick") == 2:
                poses.add(self.a.peek("anim_f") % NFRAMES)
        self.a.run(2)                                      # (the stick's frame of lag)
        self.assertEqual(poses, {28})                      # the kick frame
        self.assertEqual((self.a.peek("dead"), self.a.peek("kick")), (0, 0))
        self.assertGreaterEqual(self.a.peek("px"), 111)    # over the live floor


class Breach(RoomBase):
    """Room 5 (Josh, 2026-12-03): Max's shoulder charge through a cracked
    wall, his power push of a crate under a high window; on the cartridge's
    screen and speaker."""

    def arrive(self):
        import test_physics_model as M
        p = M.Planner()
        M.to_room_4(p)
        M.cross_live_floor(p)
        self.replay(p.seq)
        self.a.run(2)
        self.assertEqual(self.a.peek("room"), 5)
        return p

    def cell(self, r, c):
        return self.a.mem(0x2000 + r * 40 + c)[0]

    def test_crate_and_cracked_wall_drawn(self):
        self.arrive()
        crate = self.a.lbl["CRATE"]
        self.assertEqual([self.cell(r, c) for r in (20, 21) for c in (12, 13)],
                         [crate, crate + 1, crate + 2, crate + 3])
        self.assertEqual({self.cell(r, c) for r in range(16, 22) for c in (9, 10)}, {22})   # cracked

    def test_charge_breaks_the_wall_then_the_push(self):
        """The charge: his charge pose, its rush, the wall gone (its cells
        cleared on screen) with a crumble; the push: the crate drawn a cell
        on at a time, the old cells back to the room's, a scrape each."""
        import test_physics_model as M
        p = self.arrive()
        n = len(p.seq)
        M.take_over(p, 2)
        M.charge(p, M.R)
        poses, heard = set(), set()
        rng = {k: (self.a.lbl["sfx_" + k], self.a.lbl["sfx_" + k] + 80) for k in ("charge", "crumble", "scrape")}
        def listen():
            pl, ph = self.a.peek("sfx_pl", 4), self.a.peek("sfx_ph", 4)
            for i in range(4):
                ad = ph[i] << 8 | pl[i]
                heard.update(k for k, (lo, hi) in rng.items() if ph[i] and lo <= ad < hi)
        for st in p.seq[n:]:
            self.replay([st])
            listen()
            if self.a.peek("charge"):
                poses.add(self.a.peek("anim_f") % NFRAMES)
        self.a.run(2)
        self.assertEqual(poses, {29, 31})                           # the charge poses (v64:
        self.assertEqual(self.a.peek("rbroke", 8)[5], 1)            #  his legs driving)
        crumble = self.a.lbl["CRUMBLE"]                             # v64: breaking apart
        stages = []                                                 # (top row, bottom row)
        for _ in range(40):
            stages.append((self.cell(16, 9), self.cell(21, 9)))
            if not self.a.peek("cr_t"):
                break
            self.a.run(1)
        seen = {c for pair in stages for c in pair}
        self.assertTrue({crumble, crumble + 1, crumble + 2} <= seen, stages)
        top_first = [k for k, (a, b) in enumerate(stages) if a == 0]
        bot_first = [k for k, (a, b) in enumerate(stages) if b == 0]
        self.assertLess(top_first[0], bot_first[0])                 # from the top down
        self.assertEqual({self.cell(r, c) for r in range(16, 22) for c in (9, 10)}, {0})   # gone
        self.assertTrue({"charge", "crumble"} <= heard, heard)
        m = len(p.seq)
        M.push_crate(p, M.R, 14)
        pushing = []
        for st in p.seq[m:]:
            self.replay([st])
            listen()
            if self.a.peek("pushv"):
                pushing.append(self.a.peek("anim_f") % NFRAMES)
        self.assertEqual(set(pushing), {29, 31})                    # v64: legs driving
        runs = [len(list(g)) for _, g in __import__("itertools").groupby(pushing)]
        self.assertTrue(all(r <= 4 for r in runs), runs)            # a pose at most 4 frames
        self.a.run(2)
        self.assertEqual((self.a.peek("s_on"), self.a.peek("s2_on")), (0, 0))   # v72: let go -
        self.assertIn("scrape", heard)                              #  no shot after a push
        crate = self.a.lbl["CRATE"]
        self.assertEqual(self.a.peek("bcol"), 14)
        self.assertEqual([self.cell(r, c) for r in (20, 21) for c in (14, 15)],
                         [crate, crate + 1, crate + 2, crate + 3])
        self.assertNotIn(self.cell(20, 12), range(crate, crate + 4))    # its old cells: the room's
        self.assertNotIn(self.cell(21, 13), range(crate, crate + 4))


class StatusLine(RoomBase):
    """v50/v51 (Josh): under the room, a line of text in the Atari's own
    font (copied to RAM, + an hourglass and a shield): the countdown, then
    each Centurion's name with his lives (a red heart) and shields (a
    shield with a cross; v52: in the bar's light blue, not yellow). The name in control in inverse; the clock flashing red
    in its last minute. Placeholder numbers; only the countdown moves."""

    LAYOUT = "H15:00  JAKE L5 S3  ACE L5 S3  MAX L5 S3"

    def text(self):
        return bytes(c & 0x7F for c in self.a.mem(self.a.lbl["STATUS"], 40))

    def show(self):
        icons = {0x41: "H", 0x42: "S", 0x40: "L"}
        return "".join(icons.get(c, chr(c + 32)) for c in self.text())

    def test_reads_as_placed(self):
        t = self.show()
        self.assertEqual(t[0] + t[6:], self.LAYOUT[0] + self.LAYOUT[6:])
        inv = [c >> 7 for c in self.a.mem(self.a.lbl["STATUS"], 40)]
        self.assertEqual([i for i in range(40) if inv[i]], [8, 9, 10, 11])   # JAKE: in control

    def test_icons_in_the_font(self):
        font = self.a.lbl["FONTRAM"] if "FONTRAM" in self.a.lbl else 0x2400
        self.assertEqual(self.a.mem(font + 0x40 * 8, 8), bytes([0x00, 0x33, 0x3F, 0x3F, 0x3F, 0x0C, 0x00, 0x00]))  # (v63: whole colour clocks)
        self.assertEqual(self.a.mem(font + 0x21 * 8, 8), self.a.mem(0xE000 + 0x21 * 8, 8))  # 'A': the OS's
        self.assertNotEqual(self.a.mem(font + 0x41 * 8, 8), bytes(8))                       # hourglass
        self.assertNotEqual(self.a.mem(font + 0x42 * 8, 8), bytes(8))                       # shield

    def test_countdown_ticks_once_a_second_and_stops_at_zero(self):
        def mmss():
            return self.show()[1:6]
        while self.a.peek("tfr") != 0:
            self.a.run(1)
        start = (self.a.peek("tmin"), self.a.peek("tsec"))
        self.a.run(60)
        m, sec = self.a.peek("tmin"), self.a.peek("tsec")
        self.assertEqual(m * 60 + sec, start[0] * 60 + start[1] - 1)
        self.assertEqual(mmss(), f"{m:02d}:{sec:02d}")
        self.a.poke(self.a.lbl["tmin"], [1])                # (fast-forward: 1:01)
        self.a.poke(self.a.lbl["tsec"], [1])
        self.a.run(120)
        self.assertEqual(mmss(), "00:59")                  # over the minute
        self.a.poke(self.a.lbl["tmin"], [0])
        self.a.poke(self.a.lbl["tsec"], [2])
        self.a.run(300)
        self.assertEqual((self.a.peek("tmin"), self.a.peek("tsec"), mmss()), (0, 0, "00:00"))

    def test_the_hero_in_control_is_in_inverse(self):
        self.a.run(1, key=" ")
        self.a.run(30)
        self.assertEqual(self.a.peek("act"), 1)
        inv = [c >> 7 for c in self.a.mem(self.a.lbl["STATUS"], 40)]
        self.assertEqual([i for i in range(40) if inv[i]], [20, 21, 22])       # ACE

    def cell(self, im, col):
        """The 8 x 8 screen pixels of status line character 'col'."""
        return im[ST:ST + 8, 32 + 8 * col:40 + 8 * col]

    def test_drawn_in_the_os_font_hearts_red_the_rest_blue(self):
        im = self.a.screen().astype(int)
        band = im[ST:ST + 8, 32:352]
        bg = np.median(band.reshape(-1, 3), axis=0)
        self.assertGreater(bg[2], bg[0] + 20)              # deep blue
        light = (band.sum(axis=2) > bg.sum() + 200)
        t = light[:, 8 * 9:8 * 10]                         # 'A' of JAKE (inverse: dark on light)
        self.assertGreater((~light[:, 8 * 8:8 * 12]).sum(), 20)
        def tint(col):
            c = self.cell(im, col).reshape(-1, 3)
            lit = c[c.sum(axis=1) > bg.sum() + 150]
            return lit.mean(axis=0)
        for col in (13, 24, 35):                           # hearts: red
            r, g, b = tint(col)
            self.assertTrue(r > g + 40 and r > b + 30, (col, r, g, b))
        for col in (16, 27, 38):                           # shields: the text's light blue
            r, g, b = tint(col)                            # (Josh, after v51)
            self.assertTrue(b > r + 20, (col, r, g, b))
        sh = self.cell(im, 16).sum(axis=2) > bg.sum() + 150
        self.assertFalse(sh[2, 2:6].any())                 # the cross on it (dark)
        r, g, b = tint(1)                                  # the clock: plain (light blue) text
        self.assertLess(r, b)
        room = im[Y0:Y0 + 192, 32:352]
        self.assertLess(np.abs(room.mean(axis=(0, 1)) - np.array([20, 20, 40])).max(), 60)

    # (v69, Josh: status mock-up 3) a second line: each hero's energy bar
    # under his name - 6 characters, 2 units each; a tick at 8 (full), the
    # bar's end after 12 (energy cells, later); in the text's light blue
    BAR_C, BAR_TICK, BAR_END = 0x43, 0x46, 0x49

    def bars(self):
        t = self.a.mem(self.a.lbl["STATUS"] + 40, 40)
        return [list(t[c:c + 6]) for c in (8, 20, 31)]

    def want(self, units):
        out = []
        for k in range(6):
            n = max(0, min(2, units - 2 * k))
            out.append((self.BAR_END if k == 5 else self.BAR_TICK if k == 4 else self.BAR_C) + n)
        return out

    def test_energy_bars_full_under_each_name(self):
        self.assertEqual(self.a.peek("hp"), 8)
        self.assertEqual(self.bars(), [self.want(8)] * 3)
        t = self.a.mem(self.a.lbl["STATUS"] + 40, 40)
        self.assertEqual([i for i in range(40) if t[i]], list(range(8, 14)) + list(range(20, 26)) + list(range(31, 37)))

    def test_bars_follow_each_heros_energy(self):
        self.a.poke(self.a.lbl["hp"], [5])                 # Jake, in control
        self.a.poke(self.a.lbl["hhp1"], [0])               # Ace, waiting
        self.a.poke(self.a.lbl["hhp2"], [11])              # Max: padded (cells, later)
        self.a.run(2)
        self.assertEqual(self.bars(), [self.want(5), self.want(0), self.want(11)])

    def test_bar_font_characters(self):
        font = 0x2400
        full = self.a.mem(font + (self.BAR_C + 2) * 8, 8)
        self.assertEqual(full, bytes([0, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0]))
        self.assertEqual(self.a.mem(font + self.BAR_TICK * 8, 8),
                         bytes([0x80, 0xFF, 0x80, 0x80, 0x80, 0x80, 0xFF, 0x80]))
        self.assertEqual(self.a.mem(font + (self.BAR_END + 1) * 8, 8),
                         bytes([0, 0xFF, 0xF1, 0xF1, 0xF1, 0xF1, 0xFF, 0]))

    def test_second_line_is_on_screen_light_blue(self):
        """The display list shows the second line (8 more lines, ST + 8 .. ST + 15
        of the screenshot); the bars' pixels are the text's light blue."""
        im = self.a.screen().astype(int)
        bg = np.median(im[ST:ST + 8, 32:352].reshape(-1, 3), axis=0)
        line2 = im[ST + 8:ST + 16, 32:352]
        lit = line2.sum(axis=2) > bg.sum() + 150
        self.assertGreater(lit[:, 8 * 8:8 * 12].sum(), 100)          # Jake's full part
        self.assertFalse(lit[:, 0:8 * 8].any())                       # nothing before it
        r, g, b = line2[lit].mean(axis=0)
        self.assertTrue(b > r + 20, (r, g, b))                        # light blue, untinted
        self.a.poke(self.a.lbl["hp"], [0])
        self.a.run(2)
        im2 = self.a.screen().astype(int)
        lit2 = im2[ST + 8:ST + 16, 32:352].sum(axis=2) > bg.sum() + 150
        self.assertLess(lit2[:, 8 * 8:8 * 12].sum(), lit[:, 8 * 8:8 * 12].sum() / 2)  # empty: outline only

    def test_last_minute_the_clock_flashes_red(self):
        def red():
            for _ in range(40):
                self.a.run(1)
                if self.a.mem(self.a.lbl["P3MEM"] + ST_ROW)[0] if "P3MEM" in self.a.lbl else self.a.mem(0x3700 + ST_ROW)[0]:
                    r, g, b = self.cell(self.a.screen().astype(int), 2).reshape(-1, 3).mean(axis=0)
                    return r > b + 30
            return False
        self.a.poke(self.a.lbl["tmin"], [1])
        self.a.poke(self.a.lbl["tsec"], [30])
        self.assertFalse(red())                            # 1:30: no
        self.a.poke(self.a.lbl["tmin"], [1])
        self.a.poke(self.a.lbl["tsec"], [0])
        self.a.poke(self.a.lbl["tfr"], [0])
        self.assertTrue(red())                             # 1:00: flashing
        on = []
        for _ in range(64):
            self.a.run(1)
            on.append(self.a.mem(0x3700 + ST_ROW)[0] != 0)
        self.assertTrue(any(on) and not all(on))           # on and off

    def test_bar_survives_room_changes(self):
        """v53 (Josh, after v52: numbers and symbols in the bar after
        changing rooms): drawing a room copies whole pages of screen
        memory - the status line's text must live elsewhere."""
        import test_physics_model as M
        p = M.Planner()
        M.to_room_2(p)
        before = self.show()
        self.replay(p.seq)
        self.a.run(10)
        self.assertEqual(self.a.peek("room"), 2)
        after = self.show()
        self.assertEqual(after[0] + after[6:], before[0] + before[6:])
        self.assertRegex(after[1:6], r"^\d\d:\d\d$")

    def lift_resting(self):
        """Play on till the room's lift has just come down (it then rests
        at the bottom for a while: nothing on screen moves)."""
        for _ in range(600):
            self.a.run(1)
            if self.a.peek("ev_s") == 0 and self.a.peek("ev_t") >= 25:
                break
        self.a.run(2)

    def test_room_looks_the_same_while_the_oof_plays(self):
        """v53 (Josh, after v52: the whole screen turned to symbols on a
        hit): with interrupts off through the oof, the room keeps its own
        font, colours and sprite positions - nothing the status line's DLI
        set is left over."""
        self.lift_resting()
        im0 = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        hero0 = np.nonzero(np.abs(im0 - im0[0, 0]).sum(axis=2)[:, :] > 0)
        self.a.poke(self.a.lbl["oof"], [1])
        worst = 0
        for _ in range(20):
            self.a.run(1)
            im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
            worst = max(worst, (np.abs(im - im0).sum(axis=2) > 30).sum())
        self.assertLess(worst, 60)                          # (the lift's hum aside: still)

    def test_bar_stays_up_while_the_oof_plays(self):
        """The "oof" plays with interrupts off: no DLI to set the status
        line up. Since v54 (Josh, after v53: the bar shouldn't vanish) the
        oof's own playback loop does it, in an idle line just above the
        bar, and puts the room back in the top blank lines - the bar and
        the room look exactly as before the hit, all through it."""
        self.lift_resting()
        im0 = self.a.screen().astype(int)
        self.a.poke(self.a.lbl["oof"], [1])
        for _ in range(24):
            self.a.run(1)
            im = self.a.screen().astype(int)
            self.assertEqual((np.abs(im[Y0:ST + 16, 32:352] - im0[Y0:ST + 16, 32:352]).sum(axis=2) > 30).sum(), 0)
        self.assertTrue(self.show().startswith("H"))

    def test_the_oof_sounds_as_booked(self):
        """v54's playback loop does a little more work; the oof must still
        sound as booked (v25, take 4): its length within 1.5% of the
        booked one's (11224 samples at 44.1 kHz, v49-v53)."""
        fmt = self.a.rec("/tmp/a8_oof54.raw")
        self.a.poke(self.a.lbl["oof"], [1])
        self.a.run(24)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_oof54.raw", fmt)
        act = np.nonzero(np.abs(x - np.median(x[:2000])) > 0.01)[0]
        n = act[-1] - act[0]
        self.assertTrue(11224 <= n <= 11224 * 1.015, n)


class TogetherRooms(RoomBase):
    """v70 (Dominion step 5): outside the hub the three Centurions stand
    together; the two waiting are drawn into the room (background
    characters, the room's colours, in its own character set - CHARRAM3,
    codes TGLYPH..TGLYPH+23 in place of the lifts'). No enemies there:
    switching needs no shield and runs no timer. Max's charge breaks the
    hub's cracked wall; through the door beyond, all three go into the hub
    together. H puts them outside the hub (H again: back)."""
    HEROES_AT = HUB_START
    TG = 72                                   # (make_assets.py: LIFTG)

    def drawn(self, x, y=156):
        """How many of a hero's 3 x 4 cells at (x, y) show his glyphs."""
        scr = self.a.mem(0x2000, 960)
        c0, r0 = x >> 2, y >> 3
        return sum(1 for r in range(r0, min(24, r0 + 4)) for c in range(c0, c0 + 3)
                   if self.TG <= (scr[r * 40 + c] & 0x7F) < self.TG + 24)

    def test_the_waiting_two_are_drawn_in(self):
        self.assertEqual((self.a.peek("room"), self.a.peek("act")), (OUTSIDE_HUB, 0))
        self.assertEqual(self.a.peek("CHBAS") if "CHBAS" in self.a.lbl else self.a.mem(0x2F4)[0], 0x58)
        self.assertGreaterEqual(self.drawn(42), 6)                # Ace
        self.assertGreaterEqual(self.drawn(66), 6)                # Max
        self.assertEqual(self.drawn(18), 0)                       # Jake: the sprite
        im = self.a.screen().astype(int)[Y0:Y0 + 192, 32:352]
        ace = im[156:176, 2 * 42:2 * 50]
        self.assertGreater((ace.sum(axis=2) > 150).sum(), 30)     # on the screen

    def test_switching_needs_no_shield(self):
        self.a.run(1, key=" ")
        self.assertEqual(self.a.peek("shf"), 0)
        self.a.run(10)
        self.assertEqual(self.a.peek("act"), 1)
        self.assertEqual(list(self.a.mem(self.a.lbl["hsh"], 3)), [3, 3, 3])
        self.assertEqual(self.a.peek("hph"), 0)                   # Jake: no timer
        self.assertGreaterEqual(self.drawn(18), 6)                # Jake drawn now,
        self.assertEqual(self.drawn(42), 0)                       # Ace the sprite
        self.a.run(60 * 40)
        self.assertEqual((self.a.peek("hlv"), self.a.peek("dead")), (5, 0))

    def test_max_breaches_and_all_three_go_into_the_hub(self):
        import test_physics_model as M
        p = M.Planner(HUB_START)
        p.press(M.K)
        p.press(0, 10)
        p.press(M.K)
        p.press(0, 10)
        p.until(lambda s: s.px > 100 and s.vx == 0, M.R, 400)
        p.press(M.L, 12)
        p.press(0, 20)
        M.charge(p, M.R)
        p.until(lambda s: s.room == HUB and not s.xfer, M.R, 300)
        self.replay(p.seq + [0] * 10)
        self.assertEqual(self.a.peek("room"), HUB)
        self.assertEqual(list(self.a.mem(self.a.lbl["hroom"], 3)), [HUB] * 3)
        self.assertEqual(self.a.mem(self.a.lbl["rbroke"] + OUTSIDE_HUB)[0], 1)
        self.assertGreaterEqual(self.drawn(42), 6)                # Jake and Ace,
        self.assertGreaterEqual(self.drawn(66), 6)                # behind Max
        self.assertEqual(self.a.mem(0x2000 + 20 * 40)[0] & 0x7F, 127)   # the breach shut behind

    def test_h_toggles_back_to_the_start(self):
        self.a.run(1, key="h")
        self.a.run(20)
        self.assertEqual(list(self.a.mem(self.a.lbl["hroom"], 3)), [r for r, _, _ in START])
        self.assertEqual(self.a.mem(0x2F4)[0], 0x28)              # the usual characters


class NotTogether(RoomBase):
    """v70: elsewhere the waiting heroes stay undrawn (J's jammer room puts
    all three in one room too, but it isn't a together room)."""
    HEROES_AT = JAM_START

    def test_jammer_room_draws_no_waiting_heroes(self):
        scr = self.a.mem(0x2000, 960)
        for x in (JAM_START[1][1], JAM_START[2][1]):              # Ace's and Max's cells:
            cells = [scr[r * 40 + c] & 0x7F for r in range(19, 22) for c in range(x >> 2, (x >> 2) + 3)]
            self.assertFalse([c for c in cells if 72 <= c < 96], x)   # the room's own (panels)
        self.assertEqual(self.a.mem(0x2F4)[0], 0x50)              # its own copy (CHARRAM2)

    def test_h_from_the_game_puts_them_outside_the_hub(self):
        self.a.run(1, key="h")
        self.a.run(20)
        self.assertEqual((self.a.peek("room"), list(self.a.mem(self.a.lbl["hroom"], 3))),
                         (OUTSIDE_HUB, [OUTSIDE_HUB] * 3))


class Briefing(RoomBase):
    """v71 (Josh; design.md "Dominion Descent's briefing"): B shows Crystal
    Kane's briefing - her portrait on a Sky Vault comm screen (mode 4, its
    colours set row by row), her message typed below (mode 2, white on
    black), page by page: one letter every second frame, four a frame with
    fire held; a page out, a new press of fire turns it; after the last,
    back to the game as it was. Her lips (player 1) move while letters are
    typed."""

    def open(self):
        self.a.run(1, key="b")
        for _ in range(10):
            self.a.run(1)
            if self.a.mem(0x230, 2) == bytes([self.a.lbl["BR_DL_RAM"] & 0xFF, self.a.lbl["BR_DL_RAM"] >> 8]):
                break

    def text_rows(self):
        t = self.a.mem(self.a.lbl["BR_TXT_RAM"], 320)
        return ["".join(chr(c + 32) if c < 64 else chr(c) for c in t[r * 40:(r + 1) * 40]).rstrip("_ ")
                for r in range(8)]

    def typed(self):
        return sum(len(r.replace(" ", "")) for r in self.text_rows()[1:])

    def test_b_opens_it_with_the_heading(self):
        self.open()
        self.assertEqual(self.a.mem(0x230, 2), bytes([self.a.lbl["BR_DL_RAM"] & 0xFF, self.a.lbl["BR_DL_RAM"] >> 8]))
        self.assertEqual(self.text_rows()[0], "SKY VAULT: MISSION BRIEFING")
        self.assertEqual(self.a.peek("br_pg"), 0)

    def test_a_letter_every_second_frame_four_with_fire(self):
        self.open()
        self.a.run(5)
        n0 = self.typed()
        self.a.run(40)
        slow = self.typed() - n0
        self.a.run(10, fire=True)
        fast = self.typed() - n0 - slow
        self.assertTrue(12 <= slow <= 20, slow)                      # ~20 letters (spaces don't count)
        self.assertGreater(fast, 2 * slow / 4 * 1.5)                  # far faster than 10 frames' worth
        self.assertTrue(self.text_rows()[1].startswith("Alright boys, Crystal"), self.text_rows()[1])

    def test_a_page_turns_only_on_a_new_press(self):
        self.open()
        for _ in range(200):
            self.a.run(1, fire=True)
            if self.a.peek("br_done"):
                break
        self.assertEqual(self.a.peek("br_done"), 1)
        self.assertIn("settle for", " ".join(self.text_rows()))
        self.a.run(30, fire=True)                                     # held: no turn
        self.assertEqual(self.a.peek("br_pg"), 0)
        self.a.run(2)
        self.a.run(1, fire=True)
        self.a.run(1)
        self.assertEqual((self.a.peek("br_pg"), self.a.peek("br_done")), (1, 0))
        self.assertEqual(self.text_rows()[0], "SKY VAULT: MISSION BRIEFING")
        self.assertLess(self.typed(), 10)                             # the new page from its start

    def test_all_pages_then_back_to_the_game(self):
        room, hx = self.a.peek("room"), self.a.peek("px")
        dl = self.a.mem(0x230, 2)
        self.open()
        pages = self.a.lbl["BR_NPAGES"]
        for p in range(pages):
            for _ in range(300):
                self.a.run(1, fire=True)
                if self.a.peek("br_done"):
                    break
            self.a.run(2)
            self.a.run(1, fire=True)
        # (v77) then the breach-and-hub cut scene: its DLI in, ~24 s, then out
        cut = bytes([self.a.lbl["CutDli"] & 0xFF, self.a.lbl["CutDli"] >> 8])
        for _ in range(60):
            self.a.run(1)
            if self.a.mem(0x200, 2) == cut:
                break
        self.assertEqual(self.a.mem(0x200, 2), cut)
        for _ in range(2000):
            self.a.run(1)
            if self.a.mem(0x200, 2) == bytes([self.a.lbl["DliR"] & 0xFF, self.a.lbl["DliR"] >> 8]):
                break
        for _ in range(20):
            self.a.run(1)
        self.assertEqual(self.a.mem(0x230, 2), dl)                    # the game's display list
        self.assertEqual(self.a.mem(0x200, 2), bytes([self.a.lbl["DliR"] & 0xFF, self.a.lbl["DliR"] >> 8]))
        self.assertEqual((self.a.peek("room"), self.a.peek("px")), (room, hx))
        self.assertTrue(any(self.a.mem(self.a.lbl["P0MEM"] + ST_ROW, 8)))   # the hearts back
        f = self.a.peek("frames")
        self.a.run(10, right=True)
        self.assertGreater(self.a.peek("frames"), f)                  # the game running
        self.assertGreater(self.a.peek("px"), hx)

    def test_the_portrait_on_screen(self):
        self.open()
        self.a.run(20)
        im = self.a.screen().astype(int)
        bar = im[Y0 + 3, 160:220]                                     # the comm screen's top bar
        self.assertTrue((bar.std(axis=0) < 2).all() and bar[:, 2].mean() > bar[:, 0].mean() + 40)
        inside = im[Y0 + 20:Y0 + 110, 130:260]
        self.assertGreater(len({tuple(c) for c in inside.reshape(-1, 3)}), 6)   # many colours
        outside = im[Y0 + 20:Y0 + 110, 40:100]
        self.assertLess(outside.max(), 20)                            # black round it
        text = im[Y0 + 130:Y0 + 140, 32:352]
        self.assertGreater((text.sum(axis=2) > 400).sum(), 50)        # white letters

    def test_her_lips_move_while_typing_and_shut_after(self):
        self.open()
        rows = self.a.lbl["P0MEM"] + 0x100 + VOFF
        seen = set()
        for _ in range(24):
            self.a.run(1)
            seen.add(bytes(self.a.mem(rows, 192)))
        self.assertGreaterEqual(len(seen), 2)
        for _ in range(200):
            self.a.run(1, fire=True)
            if self.a.peek("br_done"):
                break
        self.a.run(3)
        a = bytes(self.a.mem(rows, 192))
        self.a.run(9)
        self.assertEqual(bytes(self.a.mem(rows, 192)), a)             # still: shut

    def test_lips_change_every_8_frames(self):
        """v72 (Josh: too quick - half as fast): a new mouth every 8 frames."""
        self.open()
        rows = self.a.lbl["P0MEM"] + 0x100 + VOFF
        seq = []
        for _ in range(40):
            self.a.run(1)
            seq.append(bytes(self.a.mem(rows, 192)))
        runs = [len(list(g)) for _, g in __import__("itertools").groupby(seq)][1:-1]
        self.assertTrue(runs and all(r == 8 for r in runs), runs)

    def test_typing_beeps_like_morse(self):
        """v74 (Josh: back to the beep, but like Morse code, not every
        letter): beeps of 3 or 7 frames with gaps, while a page types."""
        self.open()
        n0 = self.a.peek("br_nclk")
        lens, run = [], 0
        for _ in range(150):
            self.a.run(1)
            if self.a.peek("br_snd"):
                run += 1
            elif run:
                lens.append(run)
                run = 0
        beeps = (self.a.peek("br_nclk") - n0) & 0xFF
        self.assertGreater(beeps, 5)
        self.assertLess(beeps, 40)                            # (fewer than the letters)
        self.assertTrue(set(lens) <= {2, 3, 6, 7}, lens)      # (as seen, a frame short)
        d = os.path.dirname(os.path.abspath(__file__))
        src = open(os.path.join(d, "..", "src", "brief.s")).read()
        self.assertNotIn("stx CONSOL", src)

    def test_picture_steady_while_typing(self):
        """v74 (Josh: lines along the frame and her shoulder blinked, as if
        the screen shook): while text types, nothing in the picture changes
        but her mouth."""
        self.open()
        self.a.run(20)
        ims = []
        for _ in range(60):
            self.a.run(1)
            ims.append(self.a.screen().astype(int))
        first = ims[0]
        rows = set()
        for im in ims[1:]:
            rows |= {y for y in range(Y0, Y0 + 130) if (im[y, 40:340] != first[y, 40:340]).any()}
        m = Y0 + 2 + 8 + 60                                 # (her mouth: rows m..m+7)
        self.assertEqual(sorted(r for r in rows if not m - 2 <= r <= m + 9), [])

    def test_heading_whole(self):
        """v72 (Josh: SKY VAULT's tops cut off): blank lines between the
        portrait and the text, so its colours and font change there."""
        self.open()
        dl = self.a.mem(self.a.lbl["BR_DL_RAM"], 30)
        i = bytes(dl).index(0x42)
        self.assertEqual(dl[i - 1], 0x10)
        self.a.run(30)
        im = self.a.screen().astype(int)
        lit = [y for y in range(Y0 + 120, Y0 + 150) if (im[y, 32:352].sum(axis=1) > 400).any()]
        top = lit[0]
        self.assertTrue((im[top - 1, 32:352].sum(axis=1) < 100).all())   # black just above

