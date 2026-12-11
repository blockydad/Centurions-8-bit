"""Wall-gun shot candidates (Josh, after v64: tonal, punchy like a shot -
not the bomb's drawn-out warble - and unlike the heroes' "pew" (a high
pure tone falling) and the drone's "tin rattle" (harsh buzz bursts)).
Not in the game yet: the guns still use the drone's shot sound.
Rendered by tools/citadel/audition.py OUTDIR gun_candidates."""
import sys; sys.path.insert(0, "tools/citadel")
from sfx import fx, ramp, PURE, NOISE, BUZZ, GRIT, EFFECTS
PREFIX = "gun"
# A "thunk": the pew's shape an octave and more down - a low pure tone
# dropping fast, hard attack (a heavier, lower gun than his)
A_THUNK = fx(PURE, ramp(50, 160, 8), [14, 13, 11, 9, 7, 5, 3, 1])
# B "twin blip": a falling two-note chirp - each frame jumps an octave,
# the pair sliding down: a bright little arpeggio burst
B_TWIN = fx(PURE, [24, 49, 28, 57, 33, 67, 40, 81], [12, 12, 11, 10, 8, 6, 3, 1])
# C "zip-up": the opposite of every other shot - a quick upward sweep,
# "fwip" (all the others fall)
C_ZIP = fx(PURE, ramp(100, 14, 7), [9, 12, 13, 12, 9, 5, 2])
# D "gritty bark": a rough-edged tone (poly5: tonal, but with grain)
# dropping short and hard
D_BARK = fx(GRIT, ramp(30, 90, 7), [14, 13, 11, 8, 6, 3, 1])
# E "dunk-ting": a low punch, then a high ring that wavers as it dies
E_TING = fx(PURE, [120, 140] + [20 + (1 if i % 2 else 0) for i in range(9)],
            [14, 10] + ramp(11, 1, 9))
CANDS = {"ref_hero_pew": EFFECTS["pew"][1], "ref_drone_shot_now": EFFECTS["eshot"][1],
         "ref_drone_bomb": EFFECTS["bomb"][1],
         "A_thunk": A_THUNK, "B_twin_blip": B_TWIN, "C_zip_up": C_ZIP,
         "D_gritty_bark": D_BARK, "E_dunk_ting": E_TING}
