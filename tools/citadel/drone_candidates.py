"""Drone sound candidates (Josh, after v46: more menacing). Not in the game yet."""
import sys; sys.path.insert(0, "tools/citadel")
from sfx import fx, ramp, PURE, NOISE, BUZZ, GRIT, EFFECTS
# lateral shot: v47 candidates
# A "snarl": a sharp crack, then a low rasp tearing downward (buzz and grit in turn)
SHOT_A = fx([NOISE] * 2 + [BUZZ, GRIT] * 7, [6, 14] + ramp(40, 150, 14), [14, 12] + ramp(12, 1, 14))
# B "growl-zap": a buzzy bolt that drops an octave and wobbles, longer tail
SHOT_B = fx([BUZZ] * 18, [a + (6 if i % 2 else 0) for i, a in enumerate(ramp(30, 120, 18))], [13, 13, 12] + ramp(11, 1, 15))
# downward bomb: v47 candidates
# A "doom whistle": the whistle falls lower and longer, and swells as it comes (rasp every 3rd frame)
BOMB_A = fx([BUZZ if i % 3 == 2 else PURE for i in range(32)], ramp(28, 120, 32), ramp(3, 10, 28) + [9, 6, 3, 1])
# B "siren-drop": a warbling falling siren, low gritty undertone, swelling
BOMB_B = fx([GRIT if i % 2 else PURE for i in range(34)],
            [a + (4 if (i // 2) % 2 else -4) for i, a in enumerate(ramp(30, 110, 34))], ramp(4, 11, 30) + [8, 5, 3, 1])
# lateral shot, second pair (Josh, 2026-12-04: tinny, unpleasant, somewhat
# staccato); "rests" are volume-0 frames (AUDC $A0: not 0, the end mark)
REST = (PURE, 0)
# C "tin rattle": three clipped bursts of a high, harsh buzz, its pitch
# jumping between two clashing notes, each burst quieter
SHOT_C = [(BUZZ | 12, 6), (BUZZ | 11, 4), REST, (BUZZ | 9, 6), (BUZZ | 8, 4), REST,
          (BUZZ | 6, 6), (BUZZ | 5, 4), REST, (BUZZ | 3, 6)]
# D "tin chatter": four needle-thin high ticks a clashing interval apart
# (~3.2 and ~2.3 kHz), a gritty edge on the first, with gaps between
SHOT_D = [(GRIT | 12, 9), REST, (PURE | 11, 13), REST, (PURE | 9, 9), REST, (PURE | 7, 13), REST,
          (PURE | 4, 9)]
CANDS = {"shot_old": EFFECTS["eshot"][1], "shot_C_tin_rattle": SHOT_C, "shot_D_tin_chatter": SHOT_D,
         "shot_A_snarl": SHOT_A, "shot_B_growl": SHOT_B,
         "bomb_old": EFFECTS["bomb"][1], "bomb_A_doom_whistle": BOMB_A, "bomb_B_siren_drop": BOMB_B}
