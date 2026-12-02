"""Josh's recorded "oof" (assets/audio/oof_takes_josh.m4a, several takes)
-> 4-bit samples the Atari plays through POKEY's volume-only mode.

Run by hand when the recording changes (needs ffmpeg); the build only reads
the outputs, which are committed:
    assets/audio/oof_take<N>.nib     2 samples per byte (high nibble first):
                                     takes 1-4 as recorded, 5-8 the same takes
                                     pitched down (LOWER), to hear a lower
                                     register before re-recording
    previews/oof_take<N>_atari.wav   how each take sounds played back that way
The test build lets Josh pick a take with keys 1-8 (src/citadel.s, ReadInput).

Playback (src/citadel.s, PlayOof): one sample every 2 scanlines =
1789773 / 114 / 2 = 7849.9 Hz, OOF_BYTES bytes = 2 * OOF_BYTES samples.
"""
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, resample_poly, sosfilt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SRC = os.path.join(ROOT, "assets", "audio", "oof_takes_josh.m4a")
OUT = os.path.join(ROOT, "assets", "audio")
PREV = os.path.join(ROOT, "previews")
RATE = 1789773 / 114 / 2          # Atari NTSC: one sample per 2 scanlines
OOF_BYTES = 1001                  # must match OOF_BYTES in src/citadel.s
OOF_TAKE = 3                      # the take the game starts with (1-based)
LOWER = 0.8                       # takes 5-8: played 0.8x as fast (about 4 semitones down)
IN_RATE = 31400                   # decode rate (= 4 x RATE, near enough)


def decode(path):
    tmp = "/tmp/oof_decode.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-ac", "1",
                    "-ar", str(IN_RATE), tmp], check=True)
    r, x = wavfile.read(tmp)
    return x.astype(float) / 32768


def takes(x):
    """Each take: from just before it gets loud to just after it fades."""
    w = int(0.01 * IN_RATE)
    e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same"))
    on = e > e.max() * 0.12
    gap = int(0.08 * IN_RATE)
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j:j + gap].any():
                j += 1
            out.append((max(0, i - int(0.02 * IN_RATE)), min(len(x), j + int(0.03 * IN_RATE))))
            i = j
        else:
            i += 1
    return out


def to_nibbles(seg, slow=1.0):
    n = 2 * OOF_BYTES
    if slow != 1.0:                                  # lower and longer
        seg = resample_poly(seg, int(round(100 / slow)), 100)
    seg = sosfilt(butter(2, 120, "hp", fs=IN_RATE, output="sos"), seg)
    seg = sosfilt(butter(4, 3400, "lp", fs=IN_RATE, output="sos"), seg)
    y = resample_poly(seg, 1, 4)                     # 31400 -> 7850 Hz
    y = y / (np.abs(y).max() + 1e-9)
    y = np.sign(y) * np.abs(y) ** 0.6                # louder quiet parts: 4 bits is coarse
    ramp = 24                                        # no click going in or out
    body = n - 2 * ramp
    y = y[:body]
    if len(y) > body - 200:                          # too long: fade its tail
        f = np.linspace(1, 0, 200)
        y[-200:] *= f
    y = np.concatenate([y, np.zeros(body - len(y))])
    v = np.round(7.5 + 7.5 * y)
    v = np.concatenate([np.linspace(0, 8, ramp), v, np.linspace(8, 0, ramp)])
    v = np.clip(np.round(v), 0, 15).astype(int)
    return v


def pack(v):
    return bytes((int(v[i]) << 4) | int(v[i + 1]) for i in range(0, len(v), 2))


def preview(v, path):
    """What POKEY plays: each value held for 2 scanlines."""
    held = np.repeat(v.astype(float), 4)             # 4 x 7850 Hz = 31400 Hz
    wav = ((held - 7.5) / 7.5 * 0.8 * 32767).astype(np.int16)
    wavfile.write(path, IN_RATE, wav)


def main():
    x = decode(SRC)
    segs = takes(x)
    print(f"{len(segs)} takes:", ", ".join(f"{(b - a) / IN_RATE:.2f} s" for a, b in segs))
    assert len(segs) == 4, "expected 4 takes"
    for k, (a, b) in enumerate(segs + segs, 1):
        v = to_nibbles(x[a:b], 1.0 if k <= 4 else LOWER)
        assert len(v) == 2 * OOF_BYTES
        open(os.path.join(OUT, f"oof_take{k}.nib"), "wb").write(pack(v))
        preview(v, os.path.join(PREV, f"oof_take{k}_atari.wav"))
    print("written; the game starts with take", OOF_TAKE)


if __name__ == "__main__":
    sys.exit(main())
