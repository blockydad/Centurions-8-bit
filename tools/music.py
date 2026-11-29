#!/usr/bin/env python3
"""POKEY music data generator - first-draft theme.

Layout matches the engine's sequencer (one step = 8 bytes):
  F1, V1, F2, V2, F3, V3, F4, V4
Voices 1-3 belong to the music; voice 4 is reserved for SFX.

Rules enforced here (see design_contract.md section 4):
  - rests are AUDC = 0 with AUDF = 0 (never frequency 0 with live volume)
  - every melodic voice uses distortion $A (pure tone): the AUDC high
    nibble selects the waveform, and a bare volume byte (high nibble 0)
    selects 5-bit polynomial NOISE, not a tone - the cause of the first
    live run's "garbled noise instead of music"
  - every song order table references only patterns that exist
  - all notes verified against the 64 kHz pure-tone range

"-" = rest. Voice roles: 1 = lead, 2 = bass, 3 = arpeggio.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import audf_for  # noqa: E402

STEPS = 16

# Theme: Am - F - C - G, two bars each, eighths.
LEAD = [
    # Am
    ["A4", "-", "C5", "-", "E5", "-", "D5", "C5", "-", "-", "A4", "-", "C5", "D5", "E5", "-"],
    # F
    ["C5", "-", "A4", "-", "F4", "-", "A4", "C5", "-", "-", "F4", "-", "A4", "-", "C5", "-"],
    # C
    ["E5", "-", "G5", "-", "E5", "-", "C5", "-", "D5", "-", "E5", "D5", "C5", "-", "G4", "-"],
    # G
    ["D5", "-", "B4", "-", "G4", "-", "B4", "D5", "-", "-", "D5", "-", "E5", "D5", "B4", "-"],
]
BASS = [
    ["A3", "-", "-", "-", "A3", "-", "E3", "-", "A3", "-", "-", "-", "A3", "-", "E3", "-"],
    ["F3", "-", "-", "-", "F3", "-", "C3", "-", "F3", "-", "-", "-", "F3", "-", "C3", "-"],
    ["C3", "-", "-", "-", "C3", "-", "G3", "-", "C3", "-", "-", "-", "C3", "-", "G3", "-"],
    ["G3", "-", "-", "-", "G3", "-", "D3", "-", "G3", "-", "-", "-", "G3", "-", "D3", "-"],
]
ARPEGGIO = [
    ["A4", "C5", "E5", "C5", "A4", "C5", "E5", "C5", "A4", "C5", "E5", "C5", "A4", "C5", "E5", "C5"],
    ["F4", "A4", "C5", "A4", "F4", "A4", "C5", "A4", "F4", "A4", "C5", "A4", "F4", "A4", "C5", "A4"],
    ["C4", "E4", "G4", "E4", "C4", "E4", "G4", "E4", "C4", "E4", "G4", "E4", "C4", "E4", "G4", "E4"],
    ["G4", "B4", "D5", "B4", "G4", "B4", "D5", "B4", "G4", "B4", "D5", "B4", "G4", "B4", "D5", "B4"],
]

# arp keeps moving under the lead's rests; too quiet and the repeating bass
# dominates as a monotone drone between lead phrases.
VOL = {"lead": 10, "bass": 8, "arp": 8}
DIST_PURE = 10  # AUDC distortion nibble: pure tone


def audc_for(vol):
    return (DIST_PURE << 4) | vol

SONGS = {
    "song_theme_ord": [0, 1, 2, 3],
}


def step_bytes(lead, bass, arp):
    out = []
    for i in range(STEPS):
        for notes, vol in ((lead, VOL["lead"]), (bass, VOL["bass"]), (arp, VOL["arp"])):
            n = notes[i]
            if n == "-":
                out += [0, 0]
            else:
                out += [audf_for(n), audc_for(vol)]
        out += [0, 0]  # voice 4: SFX-only
    return out


def main():
    root = os.path.join(os.path.dirname(__file__), "..")

    patterns = []
    for pi in range(len(LEAD)):
        data = step_bytes(LEAD[pi], BASS[pi], ARPEGGIO[pi])
        assert len(data) == STEPS * 8
        patterns.append(data)

    for name, order in SONGS.items():
        assert all(0 <= p < len(patterns) for p in order), \
            f"{name} references nonexistent pattern"

    os.makedirs(os.path.join(root, "gen"), exist_ok=True)
    flat = bytes(b for p in patterns for b in p)
    with open(os.path.join(root, "gen", "music.bin"), "wb") as f:
        f.write(flat)
    total = sum(len(p) for p in patterns)
    print(f"[OK] gen/music.bin: {len(patterns)} patterns "
          f"({total} bytes, contiguous), order tables validated")


if __name__ == "__main__":
    main()
