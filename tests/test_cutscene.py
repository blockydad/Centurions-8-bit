"""The breach-and-hub cut scene (v77-v78; Josh, 2026-12-18/22; design.md
"The breach-and-hub cut scene"). Runs the real cartridge: C in the test
hall plays it alone; it also follows the briefing.

The scenery is checked pixel by pixel against the approved mock-ups
(tools/cutscene/cutscene_mockups.py) - so a colour change landing a line
late, or a frame whose rows are one off, fails here."""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools", "cutscene"))
from test_citadel_physics import RoomBase, Y0  # noqa: E402
import cutscene_mockups as C  # noqa: E402
import cut_assets as CA  # noqa: E402

TOTAL = sum(s["frames"] for s in CA.SHOTS)
HS = CA.resolve()
SHOT = {"heroes": 2, "charge": 3, "broken": 4, "enter": 5, "approach": 6, "alarm": 7, "max1": 8,
        "ace_walk": 13, "ace_door": 14, "high_five": 16, "jake_walk": 17, "max_walk": 19}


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

    def heroes(self):
        L = self.a.lbl
        return list(zip(self.a.mem(L["h_vis"], 3), self.a.mem(L["h_x"], 3), self.a.mem(L["h_y"], 3)))

    def scenery_check(self, scene, widen=0):
        """The screen's scenery against the mock-up's, pixel for pixel - each
        mock-up colour must come out as one colour on screen, a different one
        for each (the emulator's palette isn't the mock-up's) - with the
        heroes' boxes left out."""
        ex = np.asarray(scene.pf).astype(int)
        im = self.a.screen().astype(int)
        sub = im[Y0:Y0 + 176, 32:352:2]
        mask = np.zeros((176, 160), bool)
        for vis, x, y in self.heroes():
            if vis:
                mask[max(0, y - 2):y + 22, max(0, x - 1 - widen):x + 10 + widen] = True
        r0 = 8 if scene.timer else 0
        seen = {}
        for y in range(r0, 176):
            for x in range(160):
                if not mask[y, x]:
                    seen.setdefault(int(ex[y, x]), {}).setdefault(tuple(sub[y, x]), []).append((y, x))
        cmap = {k: max(v, key=lambda c: len(v[c])) for k, v in seen.items()}
        wrong = [p for k, v in seen.items() for c, ps in v.items() if c != cmap[k] for p in ps]
        self.assertEqual(wrong[:10], [], f"{len(wrong)} pixels not as the mock-up")
        self.assertEqual(len(set(cmap.values())), len(cmap), "two mock-up colours came out the same")

    def hub(self, doors=(0, 0, 0)):
        s = C.Scene()
        lamp = CA.LAMP_ON if self.a.peek("c_lamp") else CA.LAMP_OFF
        C.hub(s, lamp=lamp, doors=doors)
        s.timer = "x"
        return s

    # --------------------------------------------------------------------
    def test_plays_and_comes_back(self):
        """C: all the shots, about 27 s, then back in the game as it was,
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

    def test_scenery_outside_and_broken(self):
        self.start()
        self.to(SHOT["heroes"], 10)
        s = C.Scene(); C.outside(s)
        self.scenery_check(s)
        self.to(SHOT["broken"], 10)
        s = C.Scene(); C.outside(s, broken=True)
        self.scenery_check(s)

    def test_scenery_hub_lamps_on_and_off(self):
        """(v78, Josh) only the lamps over the doors flash; the room stays."""
        self.start()
        self.to(SHOT["max1"], 8)
        self.scenery_check(self.hub())
        a = self.a.peek("c_lamp")
        self.to(SHOT["max1"], 24)
        self.assertNotEqual(self.a.peek("c_lamp"), a)
        self.scenery_check(self.hub())

    def test_steady_through_lamp_flashes(self):
        """(v78, Josh: the heroes doubled, the captions scrambled, red over
        the text with each flash) frames either side of a flash: nothing but
        the lamps differ."""
        self.start()
        self.to(SHOT["max1"], 14)
        before = self.a.screen().astype(int)
        self.a.run(4)
        after = self.a.screen().astype(int)
        diff = np.argwhere((before != after).any(axis=2))
        rows = sorted(set(int(r) for r in diff[:, 0]))
        lamp_rows = range(Y0 + 56, Y0 + 66)
        self.assertEqual([r for r in rows if r not in lamp_rows], [])

    def test_steady_through_shot_changes(self):
        """(v78, Josh: the heroes flashed double, the screen flashed at the
        break) every frame around a shot change, and around each lamp flash,
        the scenery is the mock-up's - except the cut into the hub, which is
        two blank frames. (A hero who moves 2 px a frame can show a frame
        behind: his box is widened.)"""
        self.start()
        self.to(SHOT["heroes"], 1)
        bad = []
        while self.a.peek("c_shot") < len(CA.SHOTS) - 1:
            sh, t = self.a.peek("c_shot"), self.a.peek("c_t")
            near = t < 4 or t > CA.SHOTS[sh]["frames"] - 4 or (sh >= SHOT["alarm"] and t % 16 in (15, 0, 1))
            if near and not (sh == SHOT["alarm"] and t < 2):
                if CA.SHOTS[sh]["scene"] == CA.SCENE_OUT:
                    sc = C.Scene()
                    C.outside(sc, broken=(sh >= SHOT["broken"]))
                else:
                    d = [0, 0, 0]
                    if CA.SHOTS[sh]["door"]:
                        d[CA.SHOTS[sh]["door"][0]] = self.a.peek("c_dstate") / CA.DOOR_STATES
                    sc = self.hub(tuple(d))
                try:
                    self.scenery_check(sc, widen=4)
                except AssertionError as e:
                    bad.append((sh, t, str(e)[:60]))
            self.a.run(1)
        self.assertEqual(bad, [])

    def test_door_opens_and_shuts(self):
        """(Josh: clearly, over more frames) Ace's door open, then shut."""
        self.start()
        self.to(SHOT["ace_door"], 3 * CA.DOOR_FRAMES)
        self.assertEqual(self.a.peek("c_dstate"), CA.DOOR_STATES)
        self.scenery_check(self.hub((1, 0, 0)))
        self.to(SHOT["ace_door"], CA.SHOTS[SHOT["ace_door"]]["frames"] - 2)
        self.assertEqual(self.a.peek("c_dstate"), 0)
        self.assertEqual(self.heroes()[1][0], 0)            # (Ace gone through)
        self.scenery_check(self.hub())

    def test_no_teleports(self):
        """(Josh) in the hub no hero jumps: from frame to frame - and so from
        shot to shot - each moves at most a few pixels."""
        self.start()
        self.to(SHOT["alarm"], 1)                  # (from the cut into the hub)
        prev = self.heroes()
        while self.a.peek("c_shot") < len(CA.SHOTS) - 1:
            self.a.run(1)
            now = self.heroes()
            for (v0, x0, y0), (v1, x1, y1) in zip(prev, now):
                if v0 and v1:
                    self.assertLessEqual(abs(x1 - x0) + abs(y1 - y0), 6, (self.a.peek("c_shot"), now))
            prev = now

    def test_heroes_drawn(self):
        """In the hub, each Centurion as his frame: three colours, where the
        frame has them."""
        self.start()
        self.to(SHOT["max1"], 30)
        im = self.a.screen().astype(int)
        for k, (vis, x, y) in enumerate(self.heroes()):
            who = CA.HEROES[k]
            h = HS[SHOT["max1"]][who]
            fr = [r[::-1] if h["mirror"] else r for r in C.FRAMES[h["frame"]]]
            box = im[Y0 + y:Y0 + y + 20, 32 + 2 * x:32 + 2 * (x + 8):2]
            for layer in "ogs":
                cols = {tuple(box[r, c]) for r in range(20) for c in range(8) if fr[r][c] == layer}
                self.assertEqual(len(cols), 1, f"{who}'s {layer}: {cols}")

    def test_no_stray_sprite_rows(self):
        """After the beams, player memory holds the heroes and nothing else."""
        self.start()
        self.to(SHOT["heroes"], 5)
        rows = set()
        for vis, x, y in self.heroes():
            if vis:
                rows |= set(range(24 + y, 24 + y + 20))
        for p in range(3):
            m = self.a.mem(self.a.lbl["P0MEM"] + 0x100 * p, 256)
            stray = [r for r in range(256) if m[r] and r not in rows]
            self.assertEqual(stray, [], f"P{p}")

    def test_countdown(self):
        """From 15:00 when the alarm starts, a second each 60 frames."""
        self.start()
        self.to(SHOT["alarm"], 1)

        def shown():
            b = self.a.mem(0x7F8C + 7, 5)
            return "".join(":" if v == 0x1A else str(v - 0x10) for v in b)
        self.assertEqual(shown(), "15:00")
        self.a.run(120)
        self.assertEqual(shown(), "14:58")

    def test_no_caption_with_the_alarm(self):
        """(Josh, 2026-12-22) no "self-destruct activated" caption: the alarm
        alone; then Max's line."""
        self.start()
        self.to(SHOT["alarm"], 5)
        self.assertEqual(bytes(self.a.mem(0x7FA0, 80)), bytes(80))
        self.to(SHOT["max1"], 5)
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
            x = CA.LAND["Jake"][0]
            col = im[Y0:Y0 + 60, 32 + 2 * (x + 1):32 + 2 * (x + 7)]
            ref = im[Y0:Y0 + 60, 32 + 2 * (x - 9):32 + 2 * (x - 3)]
            counts.append(int((np.abs(col - ref).sum(axis=2) > 30).sum()))
        self.assertTrue(all(c > 20 for c in counts), counts)

    def test_high_five_both_drawn(self):
        """The high-five: Jake and Max at once, Max on the fifth player."""
        self.start()
        self.to(SHOT["high_five"], 20)
        im = self.a.screen().astype(int)
        for k, (vis, x, y) in enumerate(self.heroes()):
            who = CA.HEROES[k]
            if who not in HS[SHOT["high_five"]]:
                continue
            h = HS[SHOT["high_five"]][who]
            fr = [r[::-1] if h["mirror"] else r for r in C.FRAMES[h["frame"]]]
            box = im[Y0 + y:Y0 + y + 20, 32 + 2 * x:32 + 2 * (x + 8):2]
            want = sum(ch in "ogs" for r in fr for ch in r)
            floor = tuple(im[Y0 + y + 22, 32 + 2 * x])
            drawn = sum(tuple(box[r, c]) != floor for r in range(20) for c in range(8))
            self.assertGreater(drawn, want * 0.8, who)


    def caption_colours(self):
        im = self.a.screen().astype(int)
        band = im[Y0 + 176 + 2:Y0 + 176 + 18, 32:352].reshape(-1, 3)
        return sorted(c for c in set(map(tuple, band)) if sum(c) > 40)   # (not black)

    def test_big_caption_flashes_then_holds(self):
        """(v79, Josh) POWER XTREME! in the beams' colours, changing while
        they come down; then still, up through the breach; gone in the hub."""
        self.start()
        seen = set()
        for t in range(20, 60, 4):
            self.to(0, t)
            seen.add(tuple(self.caption_colours()))
        self.assertGreater(len(seen), 3)
        self.to(SHOT["heroes"], 5)
        held = self.caption_colours()
        self.assertGreater(len(held), 1)
        for sh in (SHOT["charge"], SHOT["broken"], SHOT["enter"], SHOT["approach"]):
            self.to(sh, 10)
            self.assertEqual(self.caption_colours(), held)
        self.to(SHOT["alarm"], 30)
        self.assertEqual(self.caption_colours(), [])

    def test_no_garbled_frames_going_in(self):
        """(v81, Josh: a fast garbled flash where the briefing cut to the
        beam-in - its display list showed another bank while the cut
        scene's code was copied) from the key to the first cut scene frame,
        every frame is the game as it was, then black, then the cut scene."""
        before = self.a.screen().astype(int)
        self.a.run(1, key="c")
        frames = []
        for _ in range(120):
            self.a.run(1)
            frames.append(self.a.screen().astype(int))
            if self.a.peek("c_shot") == 0 and self.a.peek("c_t") > 2:
                break
        kinds = []
        for im in frames:
            if (im != before).any(axis=2).mean() < 0.02:          # (the game: a sprite
                kinds.append("game")                               #  or two may move)
            elif im.sum(axis=2).max() < 40:
                kinds.append("black")
            else:
                kinds.append("other")
        k = "".join(x[0] for x in kinds)
        self.assertRegex(k, r"^g*b+o+$")
        first = frames[k.index("o")][Y0:Y0 + 176, 32:352]
        sky = first[:40].reshape(-1, 3)
        self.assertGreater(len({tuple(c) for c in sky}), 1)        # the outside, its sky
        for im in frames[k.index("o"):]:
            self.assertLess(np.abs(im - frames[-1]).sum(axis=2).astype(bool).mean(), 0.2)

    def test_siren_unbroken_at_shot_changes(self):
        """(v81, Josh: a blip in the hub's siren) channel 1 was silenced at
        every shot change, for most of a frame: no gap in it now."""
        self.start()
        self.to(SHOT["alarm"], 2)
        fmt = self.a.rec("/tmp/a8_siren.raw")
        self.a.run(600)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_siren.raw", fmt)
        flat = np.abs(np.diff(x)) < 1e-4
        run = best = 0
        for v in flat:
            run = run + 1 if v else 0
            best = max(best, run)
        self.assertLess(best / fmt[0], 0.003)

    def test_approach_angled_and_moving_at_the_cut(self):
        """(v80, Josh) after Max goes in, Jake heads down and Ace up toward
        the hole, both walking right - and still walking when the hub comes."""
        self.start()
        n = CA.SHOTS[SHOT["approach"]]["frames"]
        self.to(SHOT["approach"], 1)
        (_, jx0, jy0), (_, ax0, ay0), (mv, _, _) = self.heroes()
        self.assertEqual(mv, 0)                              # (Max gone in)
        self.to(SHOT["approach"], n - 3)
        a = self.heroes()
        self.to(SHOT["approach"], n - 1)
        (jv, jx, jy), (av, ax, ay), _ = self.heroes()
        self.assertTrue(jv and av)
        self.assertGreater(jx, jx0)
        self.assertGreater(jy, jy0)                          # Jake: down toward it
        self.assertGreater(ax, ax0)
        self.assertLess(ay, ay0)                             # Ace: up toward it
        self.assertGreater(jx, a[0][1])                      # both still walking
        self.assertGreater(ax, a[1][1])

    def test_wall_into_the_right_border(self):
        """(v79, Josh: flush to the screen's edge) the border right of the
        picture is the wall's colour wherever the wall reaches the edge.
        (Its colour changes by character rows: the rim's lighter grey runs
        to the end of the rim's last row, and the next row's first two lines -
        the DLI sets it after its quick stores - then the face.)"""
        self.start()
        self.to(SHOT["heroes"], 5)
        im = self.a.screen().astype(int)
        for y in range((CA.WALL_RIM // 8 + 1) * 8 + 2, CA.WALL_BOT):
            self.assertEqual(tuple(im[Y0 + y, 356]), tuple(im[Y0 + y, 350]), f"row {y}")


class CutSounds(RoomBase):
    """(v79, Josh) the doors' own sound over the siren; a louder slap."""
    start = CutScene.start
    to = CutScene.to

    def loud(self, sh, t0, n):
        self.to(sh, t0)
        fmt = self.a.rec("/tmp/a8_cut_snd.raw")
        self.a.run(n)
        self.a.rec(None)
        x = self.a.pcm("/tmp/a8_cut_snd.raw", fmt)
        return np.abs(x).max(), np.sqrt((x ** 2).mean())

    def test_door_hiss_and_slap(self):
        self.start()
        opening = self.loud(SHOT["ace_door"], 0, 12)
        held = self.loud(SHOT["ace_door"], 14, 6)            # open: the siren alone
        shutting = self.loud(SHOT["ace_door"], 22, 10)
        self.assertGreater(opening[1], 1.5 * held[1])
        self.assertGreater(shutting[1], 1.5 * held[1])
        clap = self.loud(SHOT["high_five"], 0, 10)
        after = self.loud(SHOT["high_five"], 20, 10)
        self.assertGreater(clap[0], 3 * after[0])            # a crack well over the siren


if __name__ == "__main__":
    unittest.main()
