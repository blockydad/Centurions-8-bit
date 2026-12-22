"""The breach-and-hub cut scene (v77; Josh, 2026-12-18/22; design.md "The
breach-and-hub cut scene"). Runs the real cartridge: C in the test hall
plays it alone; it also follows the briefing.

The scenery is checked pixel by pixel against the approved mock-ups
(tools/cutscene/cutscene_mockups.py) - so a colour change landing a line
late (as in the briefing before v76) fails here."""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools", "cutscene"))
from test_citadel_physics import RoomBase, Y0, VOFF  # noqa: E402
import cutscene_mockups as C  # noqa: E402
import cut_assets as CA  # noqa: E402

TOTAL = sum(s["frames"] for s in CA.SHOTS)


class CutScene(RoomBase):

    def start(self):
        self.a.run(1, key="c")
        for _ in range(120):                    # (copied to RAM, its first frame)
            self.a.run(1)
            if self.a.peek("c_shot") == 0 and self.a.peek("c_t") > 0:
                return
        self.fail("the cut scene didn't start")

    def to(self, shot, t):
        for _ in range(TOTAL + 200):
            if self.a.peek("c_shot") == shot and self.a.peek("c_t") == t:
                return
            self.a.run(1)
        self.fail(f"never reached shot {shot}, frame {t}")

    def scenery_check(self, scene, alarm, shot):
        """The screen's scenery against the mock-up's, pixel for pixel - each
        mock-up colour must come out as one colour on screen, a different one
        for each (the emulator's palette isn't the mock-up's) - with the
        heroes' boxes left out."""
        s = C.Scene()
        if scene == "hub":
            C.hub(s, alarm=alarm)
        else:
            C.outside(s, broken=(scene == "brk"))
        ex = np.asarray(s.pf).astype(int)
        im = self.a.screen().astype(int)
        sub = im[Y0:Y0 + 176, 32:352:2]
        mask = np.zeros((176, 160), bool)
        hx = self.a.mem(self.a.lbl["h_x"], 3)
        for k, h in enumerate(CA.SHOTS[shot]["heroes"]):
            y = h[2]
            mask[y:y + 20, max(0, hx[k] - 1):hx[k] + 10] = True
        r0 = 8 if scene == "hub" else 0
        seen = {}
        for y in range(r0, 176):
            for x in range(160):
                if not mask[y, x]:
                    seen.setdefault(int(ex[y, x]), {}).setdefault(tuple(sub[y, x]), []).append((y, x))
        cmap = {k: max(v, key=lambda c: len(v[c])) for k, v in seen.items()}
        wrong = [p for k, v in seen.items() for c, ps in v.items() if c != cmap[k] for p in ps]
        self.assertEqual(wrong[:10], [], f"{scene}: {len(wrong)} pixels not as the mock-up")
        self.assertEqual(len(set(cmap.values())), len(cmap), "two mock-up colours came out the same")

    # --------------------------------------------------------------------
    def test_plays_and_comes_back(self):
        """C: all 16 shots, about 24 s, then back in the game as it was,
        running again."""
        room = self.a.peek("room")
        self.start()
        n = 0
        while self.a.peek("c_shot") != len(CA.SHOTS) - 1 or self.a.peek("c_t") < CA.SHOTS[-1]["frames"] - 1:
            self.a.run(1)
            n += 1
            self.assertLess(n, TOTAL + 100)
        self.assertGreater(n, TOTAL - 100)
        self.a.run(20)
        self.assertEqual(self.a.peek("room"), room)
        f0 = self.a.peek("frames")
        x0 = self.s()["x"]
        self.a.run(20, left=True)
        self.assertNotEqual(self.a.peek("frames"), f0)      # (the game's VBI back)
        self.assertNotEqual(self.s()["x"], x0)              # (and its controls)

    def test_scenery_outside(self):
        self.start()
        self.to(2, 10)
        self.scenery_check("out", 0, 2)

    def test_scenery_broken(self):
        self.start()
        self.to(4, 10)
        self.scenery_check("brk", 0, 4)

    def test_scenery_hub_alarm_on_and_off(self):
        self.start()
        self.to(7, 8)                          # (the alarm flips every 16 frames)
        on = self.a.peek("c_alarm") == 0        # (0: red - the scene's colours 2, 3 off)
        self.scenery_check("hub", 1 if on else 0, 7)
        self.to(7, 24)
        self.scenery_check("hub", 0 if on else 1, 7)

    def test_heroes_drawn(self):
        """In the hub, each Centurion as his frame: three colours, where the
        frame has them, nothing else in his box."""
        self.start()
        self.to(7, 30)
        im = self.a.screen().astype(int)
        hx = self.a.mem(self.a.lbl["h_x"], 3)
        for k, h in enumerate(CA.SHOTS[7]["heroes"]):
            who, _, y, frame, mirror = h[:5]
            fr = [r[::-1] if mirror else r for r in C.FRAMES[frame]]
            box = im[Y0 + y:Y0 + y + 20, 32 + 2 * hx[k]:32 + 2 * (hx[k] + 8):2]
            for layer in "ogs":
                cols = {tuple(box[r, c]) for r in range(20) for c in range(8) if fr[r][c] == layer}
                self.assertEqual(len(cols), 1, f"{who}'s {layer}: {cols}")

    def test_countdown(self):
        """From 15:00 when the alarm starts, a second each 60 frames."""
        self.start()
        self.to(6, 1)
        def shown():
            b = self.a.mem(self.a.lbl["cut_timer"] + 7, 5)
            return "".join(":" if v == 0x1A else str(v - 0x10) for v in b)
        self.assertEqual(shown(), "15:00")
        self.a.run(121)
        self.assertEqual(shown(), "14:58")

    def test_no_caption_with_the_alarm(self):
        """(Josh, 2026-12-22) no "self-destruct activated" caption: the alarm
        alone; then Max's line."""
        self.start()
        self.to(6, 5)
        cap = self.a.mem(0x7FA0, 80)
        self.assertEqual(bytes(cap), bytes(80))
        self.to(7, 5)
        text = "".join(chr(v + 32) if v < 64 else chr(v) for v in self.a.mem(0x7FA0, 80))
        self.assertIn("MAX: The fortress was set to", text)

    def test_beams_steady(self):
        """The beams don't flicker: drawn over themselves, never cleared
        first."""
        self.start()
        self.to(0, 40)
        counts = []
        for _ in range(6):
            self.a.run(1)
            im = self.a.screen().astype(int)
            col = im[Y0:Y0 + 60, 32 + 2 * 29:32 + 2 * 35]
            counts.append(int((np.abs(col - im[Y0:Y0 + 60, 32 + 2 * 20:32 + 2 * 26]).sum(axis=2) > 30).sum()))
        self.assertTrue(all(c > 20 for c in counts), counts)

    def test_high_five_both_drawn(self):
        """The high-five: Jake and Max at once, Max on the fifth player."""
        self.start()
        self.to(13, 20)
        im = self.a.screen().astype(int)
        hx = self.a.mem(self.a.lbl["h_x"], 3)
        for k, h in enumerate(CA.SHOTS[13]["heroes"]):
            box = im[Y0 + h[2]:Y0 + h[2] + 20, 32 + 2 * hx[k]:32 + 2 * (hx[k] + 8):2]
            fr = [r[::-1] if h[4] else r for r in C.FRAMES[h[3]]]
            want = sum(ch in "ogs" for r in fr for ch in r)
            floor = tuple(im[Y0 + h[2] + 22, 32 + 2 * hx[k]])
            drawn = sum(tuple(box[r, c]) != floor for r in range(20) for c in range(8))
            self.assertGreater(drawn, want * 0.8, h[0])


if __name__ == "__main__":
    unittest.main()
