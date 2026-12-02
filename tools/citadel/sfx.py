"""Sound effects (Josh's list after v22, docs/design.md "Sound effects").

Each effect is one value pair per frame for one POKEY channel:
(AUDC, AUDF). AUDC = distortion | volume (atari800 pokey.h):
    $A0 pure tone          (NOTPOLY5 | PURETONE)
    $80 white noise        (NOTPOLY5, POLY17)
    $C0 buzz               (NOTPOLY5 | POLY4)
    $20 rough, gritty tone (POLY5 | PURETONE)
AUDF: with AUDCTL = 0 (64 kHz clock) a pure tone is 63921 / (2 * (AUDF + 1)) Hz;
bigger AUDF = lower. The VBI plays one pair per frame (src/citadel.s, VSound).

Channels: 1 the hero (jump, landing, deaths), 2 his gun, 3 the enemy,
4 the room (energy door). A new effect on a channel replaces the old one.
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


EFFECTS = {
    # 1. jump: a soft whoosh of noise sweeping down; landing: a short low thud
    "jump":   (1, fx(NOISE, ramp(3, 14, 8), [2, 4, 5, 5, 4, 3, 2, 1])),
    "thud":   (1, fx(NOISE, [200, 230, 250, 255], [9, 6, 3, 1])),
    # 2. squashed / fallen: a wet squish - noise and buzz in turn, sliding down
    "squish": (1, fx([NOISE, BUZZ] * 9, ramp(8, 70, 18), ramp(13, 1, 18))),
    # 4. zapped (second hit): a buzz/hiss rising in pitch, fading with the cloud
    "zap":    (1, fx([GRIT, GRIT, NOISE, NOISE] * 12, ramp(110, 6, 48), ramp(14, 1, 48))),
    # 5. his gun: a clean falling "pew" ...
    "pew":    (2, fx(PURE, [18, 22, 28, 36, 46, 60], [10, 9, 8, 6, 4, 2])),
    # ... the drone's: lower and gritty; its bomb: a falling whistle
    "eshot":  (3, fx(GRIT, ramp(50, 110, 7), [10, 9, 8, 7, 5, 3, 1])),
    "bomb":   (3, fx(PURE, ramp(24, 70, 24), [5] * 18 + [4, 3, 3, 2, 2, 1])),
    # 6. the drone hit: an obnoxious buzzing "whaaa"; destroyed: an explosion
    "whaa":   (3, fx(BUZZ, ramp(36, 72, 22), [13] * 14 + ramp(12, 2, 8))),
    "boom":   (3, fx(NOISE, ramp(30, 255, 45), [15, 15, 14, 14, 13] + ramp(13, 1, 40))),
    # 7. the energy door: a buzz turned down over the dissolve (32 frames)
    "door":   (4, fx(BUZZ, [28, 30] * 16, ramp(12, 1, 32))),
}
