"""Sound effects (Josh's list after v22, docs/design.md "Sound effects").

Each effect is one value pair per frame for one POKEY channel:
(AUDC, AUDF). AUDC = distortion | volume (atari800 pokey.h):
    $A0 pure tone          (NOTPOLY5 | PURETONE)
    $80 white noise        (NOTPOLY5, POLY17)
    $C0 buzz               (NOTPOLY5 | POLY4)
    $20 rough, gritty tone (POLY5 | PURETONE)
AUDF: with AUDCTL = 0 (64 kHz clock) a pure tone is 63921 / (2 * (AUDF + 1)) Hz;
bigger AUDF = lower. The VBI plays one pair per frame (src/citadel.s, VSound).

Channels: 1 the hero (jump, landing, deaths, steps), 2 his gun, 3 the
enemy, 4 the room (energy door). Lift rooms: the first lift hums on
channel 4, the second on channel 3 (rooms with 2 lifts have no enemy and
no gun, so 3 is free) - each its own voice (LIFT_HUM).
A new effect on a channel replaces the old one, except a step, which
never cuts another sound off.
"""

PURE, NOISE, BUZZ, GRIT = 0xA0, 0x80, 0xC0, 0x20


def ramp(a, b, n):
    """n values from a to b, rounded."""
    return [round(a + (b - a) * i / max(1, n - 1)) for i in range(n)]


def fx(dist, audf, vol):
    """One frame per entry; dist may be a list (one per frame)."""
    n = len(audf)
    assert len(vol) == n
    d = dist if isinstance(dist, list) else [dist] * n
    return [(d[i] | max(0, min(15, v)), max(0, min(255, f))) for i, (f, v) in enumerate(zip(audf, vol))]


def _sizzle(n=84, seed=7):
    import random
    rng = random.Random(seed)
    out = []
    for i in range(n):
        env = 1 - i / n                           # the fade
        if rng.random() < 0.14:                   # a pop
            out.append((GRIT | max(1, round(12 * env + 2)), rng.randint(12, 40)))
        else:                                     # the hiss
            out.append((NOISE | max(1, round((7 + rng.randint(-3, 4)) * env + 1)), rng.randint(0, 2)))
    return out


EFFECTS = {
    # 1. jump: a soft whoosh of noise sweeping down; landing: a short low thud
    # (Josh, v25: lift-off subtler - a short, muffled pulse of wind: low,
    # quiet noise that swells and dies away)
    "jump":   (1, fx(NOISE, ramp(70, 110, 6), [1, 3, 3, 2, 1, 1])),
    "thud":   (1, fx(NOISE, [200, 230, 250, 255], [9, 6, 3, 1])),
    # 2. squashed / fallen: v25's tinny squish - noise and buzz in turn,
    # sliding down. Josh, after v28 (crunch-gurgle v27, crackle v28 tried):
    # the most distinct from the zap and the explosion - booked.
    "squish": (1, fx([NOISE, BUZZ] * 9, ramp(8, 70, 18), ramp(13, 1, 18))),
    # walking (Josh, v25): a soft pitter-patter, quieter than the thud -
    # one tiny tick of low noise per step
    "step":   (1, fx(NOISE, [150, 190], [2, 1])),
    # 4. zapped (second hit): a buzz/hiss rising in pitch, fading with the cloud
    "zap":    (1, fx([GRIT, GRIT, NOISE, NOISE] * 12, ramp(110, 6, 48), ramp(14, 1, 48))),
    # 4b. fried on a live energy door (Josh, after v39; booked after v41): a sizzle - high
    # hiss (noise, top of the range), its level jittering like fat in a
    # pan, with gritty pops now and then; dies away over ~1.5 s
    "sizzle": (1, _sizzle()),
    # Ace's jet hop (Josh, 2026-12-03): a jet's burst as he boosts off - a
    # rush of noise that sweeps up in pitch, then trails away
    "jet":    (1, fx(NOISE, ramp(60, 8, 10) + ramp(10, 30, 8), ramp(11, 7, 10) + ramp(6, 1, 8))),
    # Max's charge (Josh, 2026-12-03): a heavy rush - a low, rough thrum
    # of noise and buzz that swells and drops away; his push: a crate
    # grinding a cell along the floor
    "charge": (1, fx([NOISE, BUZZ] * 9, ramp(150, 210, 18), [8, 11, 12, 12, 11] + ramp(10, 1, 13))),
    "scrape": (1, fx([GRIT, NOISE] * 3, [200, 120, 210, 130, 220, 140], [7, 5, 6, 4, 4, 2])),
    # 5. his gun: a clean falling "pew" ...
    "pew":    (2, fx(PURE, [18, 22, 28, 36, 46, 60], [10, 9, 8, 6, 4, 2])),
    # ... the drone's (v49, Josh: more menacing; picked from candidates,
    # drone_candidates.py): its shot, "tin rattle" - three clipped bursts of
    # a high, harsh buzz jumping between two clashing notes, each quieter
    # (rests: volume 0, AUDC $A0 - not 0, the end mark)
    "eshot":  (3, [(BUZZ | 12, 6), (BUZZ | 11, 4), (PURE, 0), (BUZZ | 9, 6), (BUZZ | 8, 4), (PURE, 0),
                   (BUZZ | 6, 6), (BUZZ | 5, 4), (PURE, 0), (BUZZ | 3, 6)]),
    # its bomb, "doom whistle" - the whistle falls lower and longer and
    # swells as it comes, a rasp every third frame
    "bomb":   (3, fx([BUZZ if i % 3 == 2 else PURE for i in range(32)], ramp(28, 120, 32),
                     ramp(3, 10, 28) + [9, 6, 3, 1])),
    # the wall guns' shot (Josh after v64: tonal, punchy, its own - picked
    # "E dunk-ting", tools/citadel/gun_candidates.py): a low punch, then a
    # high ring that wavers as it dies
    "gshot":  (3, fx(PURE, [120, 140] + [20 + (1 if i % 2 else 0) for i in range(9)],
                     [14, 10] + ramp(11, 1, 9))),
    # a jammed gun (v65, the jammer rooms): fire pressed - a dull, choked
    # buzz instead of the pew
    "dud":    (2, fx(BUZZ, [90, 120, 150], [7, 4, 2])),
    # a back door slamming shut behind a hero (v68): a heavy clang - a
    # buzzing strike, then noise thudding away (channel 2: 4 is the rooms'
    # hums - the drone's, the lifts' - which it would cut)
    "shut":   (2, fx([BUZZ, BUZZ, NOISE, BUZZ] + [NOISE] * 10, [60, 64, 200, 70] + ramp(150, 250, 10),
                     [15, 13, 12, 9] + ramp(10, 1, 10))),
    # the jammer's electric charge dropping (v66): a short crackle - gritty
    # snaps and hiss by turns, high, dying away
    "spark":  (3, [(GRIT | 11, 3), (NOISE | 9, 0), (GRIT | 10, 5), (NOISE | 7, 1), (GRIT | 8, 4),
                   (NOISE | 5, 0), (GRIT | 5, 6), (NOISE | 3, 1), (GRIT | 2, 4)]),
    # 6. the drone hit: an obnoxious buzzing "whaaa"; destroyed: an explosion
    "whaa":   (3, fx(BUZZ, ramp(36, 72, 22), [13] * 14 + ramp(12, 2, 8))),
    "boom":   (3, fx(NOISE, ramp(30, 255, 45), [15, 15, 14, 14, 13] + ramp(13, 1, 40))),
    # Jake's ground slam (2026-12-02): the strike - a heavy low boom, noise
    # dropping deep and dying over a third of a second (his own channel)
    "slam":   (1, fx(NOISE, [40, 70] + ramp(110, 255, 18), [15, 14] + ramp(13, 1, 18))),
    # cracked plates giving way: a gritty crumble, noise sliding down with
    # a rattling volume (the room's channel)
    "crumble": (4, fx(NOISE, ramp(20, 160, 24),
                      [12, 8, 11, 7, 11, 6, 10, 6, 9, 5, 9, 5, 8, 4, 7, 4, 6, 3, 5, 3, 4, 2, 2, 1])),
    # a shot bouncing off the sentry's armour: a short high clank (the gun's
    # channel, cutting off the pew)
    "clank":  (2, fx(GRIT, [6, 8, 6, 10], [12, 10, 6, 2])),
    # the sentry's footfall (Josh, after v35: the patrolling sentry needs a
    # sound): a short gritty clank every other step (channel 4, cutting its
    # servo whine for a moment)
    "sstep":  (4, fx(GRIT, [10, 12, 40], [7, 4, 2])),
    # 7. the energy door: a buzz that swells up, then is turned down over
    # the dissolve (Josh, v26: no punch at the start) - 32 frames
    "door":   (4, fx(BUZZ, [28, 30] * 16, ramp(1, 11, 10) + ramp(11, 1, 22))),
    # the shield (Josh after v56): as it forms, a rising shimmer - a pure
    # tone sweeping up, warbling between two close notes, swelling (16
    # frames, the forming); as it dissolves (v58, Josh: tonal, not a dry
    # crack; fading in and out like the energy door's dissolving) - the
    # shimmer's mirror: a pure tone gliding down from where the forming
    # ended, the same warble, swelling in and dying away (30 frames)
    "shield": (1, fx(PURE, [f + (3 if i % 2 else 0) for i, f in enumerate(ramp(90, 14, 16))],
                     ramp(3, 10, 10) + [10, 9, 8, 6, 4, 2])),
    "unshield": (1, fx(PURE, [f + (3 if i % 2 else 0) for i, f in enumerate(ramp(16, 70, 30))],
                       ramp(1, 8, 8) + ramp(8, 1, 22))),
}

# The lifts' hum (Josh, v25: subtle, not harsh, cold machinery): a low pure
# tone, very quiet, wavering slowly between two close pitches, a touch
# higher going up than going down; only while the lift moves. Josh, v26:
# two lifts switched one hum back and forth - now each lift has its own
# voice, the second a fifth above the first, so together they make a
# cold, steady chord instead of a jumping one.
LIFT_HUM = dict(dist=PURE, vol=2, period=16,
                lifts=[dict(up=(232, 236), down=(244, 248)),     # ~136 Hz / ~130 Hz
                       dict(up=(154, 157), down=(162, 165))])    # a fifth above

# A live drone's hum (Josh, after v30: a mechanical hum, a different
# profile from the lifts'): on channel 4 while it's alive. Where the lifts
# are a soft pure tone, the drone is a rotor: the 4-bit buzz, low and raspy,
# its volume fluttering every frame (wub-wub-wub at 15 Hz), its pitch
# labouring between two notes every 8 frames. Quiet: peaks at volume 3.
# Josh, after v31: the two notes a minor third apart. The buzz repeats every
# 15 clock steps, so its pitch is 63921 / (AUDF + 1) / 15 Hz - but only when
# AUDF + 1 shares no factor with 15 (the 4-bit poly runs at the chip's full
# clock and the channel samples it every 28 x (AUDF + 1) cycles; a common
# factor of 3 or 5 cuts the pattern short and the note jumps up).
# v32 tried a minor third (AUDF 25 / 30). Josh, after v32: an augmented
# fourth / diminished fifth - the tritone, 6 semitones, ratio sqrt 2 = 1.414.
# AUDF 21 and 30 (22 and 31: both fine) give 194 Hz and 137 Hz: 31/22 = 1.409,
# 5.94 semitones (6 cents flat), the low note kept from v32.
DRONE_HUM = dict(dist=BUZZ, audf=(21, 30), vol=(3, 2, 1, 2))
for _f in DRONE_HUM["audf"]:
    assert (_f + 1) % 3 and (_f + 1) % 5, "4-bit buzz: AUDF + 1 must not share a factor with 15"

# The sentry's servo whine (Josh, after v35), on channel 4 while it walks:
# a third profile, neither the lifts' low soft tones nor the drone's raspy
# rotor - a quiet mid-pitched pure tone (~430-500 Hz) with a wobble, one
# value a frame round and round (v42; Josh, after v40: whine and wobble
# both steady, walking or standing - only the footfall clank, "sstep",
# every 8 px it walks, follows its movement).
SENTRY_WHINE = dict(dist=PURE, vol=2, audf=(70, 68, 66, 64, 63, 64, 66, 68))
