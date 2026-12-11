"""Audition sound candidates through the game's own sound player: the
cartridge is played to room 4 (silent: no lifts, no enemies), each
candidate is put in spare RAM and channel 3 of the sound player pointed at
it, and the emulator's output recorded to a WAV. (v47: poking the sound
chip directly from outside fought the player and chopped the sound.)

Usage: python3 tools/citadel/audition.py OUTDIR [MODULE]
  (candidates: MODULE.CANDS - default drone_candidates; files PREFIX_name.wav)
"""
import sys, wave, numpy as np
sys.path[:0] = ["tests", "tools/harness", "tools/citadel"]
import os
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/snd"
os.makedirs(OUT, exist_ok=True)
import test_physics_model as M
from a8 import Atari
import importlib
_mod = importlib.import_module(sys.argv[2] if len(sys.argv) > 2 else "drone_candidates")
CANDS, PREFIX = _mod.CANDS, getattr(_mod, "PREFIX", "drone")
p = M.Planner(); M.to_room_4(p)
a = Atari(); a.run(30)
for st in p.seq:
    a.run(1, left=bool(st & M.L), right=bool(st & M.R), up=bool(st & M.U), down=bool(st & M.D), fire=bool(st & M.F), key=" " if st & M.K else None)
a.run(30)
pl, ph = a.lbl["sfx_pl"], a.lbl["sfx_ph"]
AT = 0x6000                                   # spare RAM
for name, frames in CANDS.items():
    a.poke(AT, [b for c, f in frames for b in (c, f)] + [0])
    fmt = a.rec(f"{OUT}/{name}.raw")
    a.run(10)
    a.poke(pl + 2, [AT & 0xFF]); a.poke(ph + 2, [AT >> 8])      # channel 3: play it
    a.run(len(frames) + 25)
    a.rec(None)
    x = a.pcm(f"{OUT}/{name}.raw", fmt)
    x = x - np.median(x)
    with wave.open(f"{OUT}/{PREFIX}_{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(fmt[0])
        w.writeframes((np.clip(x * 2.5, -1, 1) * 32000).astype(np.int16).tobytes())
    n = fmt[0] // 60
    pk = []
    for k in range(10, 10 + len(frames), 4):
        seg = x[k * n:(k + 1) * n]
        f = np.fft.rfftfreq(len(seg), 1 / fmt[0]); pw = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        pk.append(int(f[1:][pw[1:].argmax()]))
    print(name, "peaks Hz", pk)
