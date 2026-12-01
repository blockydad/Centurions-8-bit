"""Terror Citadel movement tests: run the real cartridge on a headless 800XL.

Run:  python3 -m unittest discover -s tests -v      (after tools/build.sh)

Room landmarks (tools/citadel/rooms.py):
  spawn x=100 on the floor, clear air above
  floor top y=176 -> standing py=156; walls: x 0..3 and 156..159
  step A: x 20..55, top y=152 (standing py=132), rises from the floor
  slab B: x 64..99, top y=128, bottom y=135; slab C: x 108..147, top y=104
  low tunnel: roof x 124..147, y 144..159 (16 px over the floor: duck)
  ledge D: x 20..55, top y=72 (standing py=52): only by the lift
  lift: x 4..19, top line between y=176 and y=72, 1 px/frame, waits 60
Jake's box: x = px+1 .. px+6, y = py .. py+19 (py+8 .. py+19 ducked).
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "harness"))
from a8 import Atari  # noqa: E402

FLOOR_Y = 156
STEP_Y = 132
WALK_MAX = 1.25


class RoomBase(unittest.TestCase):
    """Boots the cartridge; shared helpers (no tests here)."""

    def setUp(self):
        self.a = Atari()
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

    def jump_track(self, hold, frames=70, **dirs):
        """Push the stick up (jump), hold it 'hold' frames, record y per frame."""
        ys = []
        for i in range(frames):
            self.a.run(1, up=i < hold, **dirs)
            ys.append(self.s()["y"])
        return ys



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

    def test_right_wall_stops_flush(self):
        self.a.run(220, right=True, down=True)   # shuffle through the tunnel
        self.a.run(20, right=True)
        xs = []
        for _ in range(20):
            self.a.run(1, right=True)
            xs.append(int(self.s()["x"]))
        self.assertEqual(set(xs), {149})          # box edge x+6 = 155, wall starts at 156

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
        im = a.screen().astype(int)[24:216, 32 + 2 * x0:32 + 2 * x1]
        stone = (im[..., 2] > im[..., 1] + 20) & (abs(im[..., 0] - im[..., 2]) < 60)
        lit = (im.sum(2) > 30) & ~stone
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


TUNNEL_X0, TUNNEL_X1 = 124, 147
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
        for k in ("ducking", "ev_y", "ev_s", "ev_t", "on_ev", "anim_f"):
            st[k] = self.a.peek(k)
        return st

    def to_floor_left(self):
        """Onto step A, then off its left end down to the floor/lift area."""
        self.onto_step()
        self.until(lambda s: s["x"] <= 8 and s["grounded"] == 1, left=True)
        self.a.run(10)

    # ducking ------------------------------------------------------------
    def test_duck_shuffles_at_half_speed(self):
        self.a.run(5, down=True)
        self.assertEqual(self.full()["ducking"], 1)
        speeds = []
        for _ in range(30):
            self.a.run(1, down=True, left=True)
            speeds.append(self.s()["vx"])
        self.assertEqual(min(speeds), -0.5)       # shuffle, not walk
        self.assertIn(self.full()["anim_f"] % 6, (4, 5))   # duck / crawl frames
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
        self.to_floor_left()
        st = self.until(lambda s: s["on_ev"] == 1)          # the lift picks him up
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
        self.to_floor_left()
        self.until(lambda s: s["on_ev"] == 1 and s["ev_s"] == 1 and s["ev_y"] < 140)
        self.a.run(1, up=True)
        self.a.run(1, up=True)
        st = self.full()
        self.assertEqual(st["on_ev"], 0)
        self.assertLess(st["vy"], -2)

    def test_jump_up_through_the_lift_from_below(self):
        # arrive under the lift while it's away at the top...
        self.until(lambda s: s["ev_s"] == 1 and s["ev_y"] < 130)
        self.to_floor_left()
        self.assertEqual(self.full()["on_ev"], 0)
        # ...and jump as it comes down to just above his head
        self.until(lambda s: s["ev_s"] == 3 and 140 <= s["ev_y"] <= 146 and s["grounded"] == 1)
        passed = False
        for _ in range(60):
            self.a.run(1, up=True)
            st = self.full()
            if int(st["y"]) + 20 < st["ev_y"]:
                passed = True                     # feet went above the lift's top
            if st["on_ev"]:
                break
        self.assertTrue(passed)
        self.assertEqual(st["on_ev"], 1)          # and he landed on it from above

    def test_lift_is_drawn_where_it_is(self):
        self.a.run(80)                            # lift on its way up
        ev = self.a.peek("ev_y")
        im = self.a.screen().astype(int)[24:216, 32:352]
        grey = (abs(im[..., 0] - im[..., 1]) < 12) & (abs(im[..., 1] - im[..., 2]) < 12) & (im[..., 0] > 150)
        ys, xs = grey[:, 2 * LIFT_X0:2 * (LIFT_X1 + 1)].nonzero()
        self.assertIn(ys.min(), (ev - 1, ev, ev + 1))   # drawn from the previous frame
        self.assertEqual(ys.max() - ys.min(), 3)        # 4 lines tall
        self.assertEqual(xs.max() - xs.min() + 1, 32)   # 16 px wide (2 screen px each)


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
