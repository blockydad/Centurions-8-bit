#!/usr/bin/env python3
"""POKEY music data generator - Centurions theme, first pass.

PROVENANCE (read this before judging the result):
  This is a HAND-ARRANGED approximation of the main theme of "Centurions:
  Power Xtreme" (Udi Harpaz, 1986), written from structural memory of the
  tune: driving 16th-note action riff in E minor, chord movement Em-C-D,
  and a rising heroic fanfare hook for the "Power Xtreme" cadence.
  It is NOT a note-for-note transcription - no authentic transcription
  source exists in the repo. `sources/centurions_theme.mid` was produced
  by an AI music generator (Jukeblocks), not a transcriber, and is
  deliberately NOT used here (chromatic pitch set, no riff structure).
  When a real fan-made SMF of the theme is available, convert it with
  `tools/midi_import.py <file.mid>` - it emits the same outputs.

Layout matches the engine's sequencer (one step = 8 bytes):
  F1, C1, F2, C2, F3, C3, F4, C4
Voices 1-3 belong to the music; voice 4 is reserved for SFX.
One step = a 16th note at 180 BPM -> 12 steps/s -> mus_rate = 5 frames
(NTSC). One pattern = 16 steps = 1 bar; the song is 8 bars.

Rules enforced here (see design_contract.md section 4):
  - rests are AUDC = 0 with AUDF = 0 (never frequency 0 with live volume)
  - every melodic voice uses distortion $A (pure tone): the AUDC high
    nibble selects the waveform, and a bare volume byte (high nibble 0)
    selects 5-bit polynomial NOISE, not a tone - the cause of the first
    live run's "garbled noise instead of music"
  - every song order table references only patterns that exist
  - all notes verified against the 64 kHz pure-tone range
    (f >= 63921/512 ~= 124.8 Hz; C3 and above)

"-" = rest. Voice roles: 1 = lead, 2 = bass, 3 = arpeggio.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import audf_for, note_freq, write_png  # noqa: E402

STEPS = 16
BPM = 180
FRAMES_PER_STEP = 5  # 60 fps * 60 / (BPM * 4) = 5.0 exactly

# Chord progression: Em Em C D | Em C D Em (cadence bar 8)
LEAD = [
    # bar 1 - Em main riff
    ["E4", "-", "E4", "G4", "-", "E4", "-", "G4", "B4", "-", "A4", "G4", "-", "E4", "-", "-"],
    # bar 2 - Em riff answer
    ["B4", "-", "B4", "-", "A4", "G4", "A4", "-", "G4", "-", "E4", "-", "D4", "E4", "-", "-"],
    # bar 3 - C lift
    ["C5", "-", "B4", "C5", "-", "G4", "-", "E4", "G4", "-", "A4", "-", "G4", "-", "-", "-"],
    # bar 4 - D drive
    ["F#4", "-", "A4", "-", "D5", "-", "C#5", "-", "D5", "-", "E5", "-", "F#5", "-", "E5", "-"],
    # bar 5 - Em fanfare ("Power...")
    ["E5", "-", "E5", "-", "E5", "-", "D5", "-", "B4", "-", "E5", "-", "G5", "-", "F#5", "-"],
    # bar 6 - C fanfare answer
    ["G5", "-", "E5", "-", "C5", "-", "B4", "-", "C5", "-", "E5", "-", "D5", "-", "C5", "-"],
    # bar 7 - D climb
    ["D5", "-", "D5", "-", "F#5", "-", "E5", "-", "D5", "-", "A4", "-", "B4", "-", "C#5", "-"],
    # bar 8 - Em "...Xtreme!" cadence
    ["B4", "C5", "D5", "-", "E5", "-", "-", "-", "B4", "-", "E5", "-", "E4", "-", "-", "-"],
]
BASS = [
    ["E3", "-", "E3", "-", "E4", "-", "E3", "-", "E3", "-", "E3", "-", "E4", "-", "E3", "-"],
    ["E3", "-", "E3", "-", "E4", "-", "E3", "-", "E3", "-", "E3", "-", "E4", "-", "E3", "-"],
    ["C3", "-", "C3", "-", "C4", "-", "C3", "-", "C3", "-", "C3", "-", "C4", "-", "C3", "-"],
    ["D3", "-", "D3", "-", "D4", "-", "D3", "-", "D3", "-", "D3", "-", "D4", "-", "D3", "-"],
    ["E3", "-", "E3", "-", "E4", "-", "E3", "-", "E3", "-", "E3", "-", "E4", "-", "E3", "-"],
    ["C3", "-", "C3", "-", "C4", "-", "C3", "-", "C3", "-", "C3", "-", "C4", "-", "C3", "-"],
    ["D3", "-", "D3", "-", "D4", "-", "D3", "-", "D3", "-", "D3", "-", "D4", "-", "D3", "-"],
    ["E3", "-", "E3", "-", "E4", "-", "E3", "-", "B3", "-", "B3", "-", "E3", "-", "E3", "-"],
]
ARP = [
    ["E4", "G4", "B4", "G4"] * 4,
    ["E4", "G4", "B4", "G4"] * 4,
    ["C4", "E4", "G4", "E4"] * 4,
    ["D4", "F#4", "A4", "F#4"] * 4,
    ["E4", "G4", "B4", "G4"] * 4,
    ["C4", "E4", "G4", "E4"] * 4,
    ["D4", "F#4", "A4", "F#4"] * 4,
    ["E4", "G4", "B4", "G4"] * 4,
]

VOL = {"lead": 10, "bass": 8, "arp": 7}
DIST_PURE = 10  # AUDC distortion nibble: pure tone

SONGS = {
    "song_theme_ord": list(range(len(LEAD))),
}


def audc_for(vol):
    return (DIST_PURE << 4) | vol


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


def validate():
    lowest = 63921.0 / 512
    for group in (LEAD, BASS, ARP):
        for bar in group:
            assert len(bar) == STEPS, f"bar has {len(bar)} steps, expected {STEPS}"
            for n in bar:
                if n != "-":
                    assert note_freq(n) >= lowest, f"note {n} below 64kHz pure-tone range"
    for name, order in SONGS.items():
        assert all(0 <= p < len(LEAD) for p in order), \
            f"{name} references nonexistent pattern"


def emit_roll(root):
    """Piano-roll preview: all bars left-to-right, one voice per color."""
    def pitch(n):
        if n == "-":
            return None
        semi = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5,
                "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}[n[:-1]]
        return (int(n[-1]) + 1) * 12 + semi

    all_p = [p for bar in LEAD + BASS + ARP for n in bar
             for p in [pitch(n)] if p is not None]
    lo, hi = min(all_p), max(all_p)
    total = len(LEAD) * STEPS
    scale = 4
    w, h = total * scale, (hi - lo + 3) * scale
    pal = [(24, 24, 36), (90, 170, 255), (200, 150, 60), (90, 200, 110), (60, 60, 80)]
    px = [[0] * w for _ in range(h)]

    def put(step, p, ci):
        x0 = step * scale
        y0 = (hi - p) * scale
        for yy in range(y0, min(y0 + scale, h)):
            for xx in range(x0, min(x0 + scale, w)):
                px[1 + yy][xx] = ci

    for ci, group in ((1, LEAD), (2, BASS), (3, ARP)):
        for pi, bar in enumerate(group):
            for si, n in enumerate(bar):
                p = pitch(n)
                if p is not None:
                    put(pi * STEPS + si, p, ci)

    for pi in range(len(LEAD) + 1):  # bar separator lines every pattern
        x = min(pi * STEPS * scale, w - 1)
        for yy in range(h):
            if px[yy][x] == 0:
                px[yy][x] = 4

    out = os.path.join(root, "previews")
    os.makedirs(out, exist_ok=True)
    write_png(os.path.join(out, "music_roll.png"), w, h, pal, px)


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    validate()

    patterns = []
    for pi in range(len(LEAD)):
        data = step_bytes(LEAD[pi], BASS[pi], ARP[pi])
        assert len(data) == STEPS * 8
        patterns.append(data)

    os.makedirs(os.path.join(root, "gen"), exist_ok=True)
    flat = bytes(b for p in patterns for b in p)
    with open(os.path.join(root, "gen", "music.bin"), "wb") as f:
        f.write(flat)
    with open(os.path.join(root, "gen", "song_ord.bin"), "wb") as f:
        f.write(bytes(SONGS["song_theme_ord"]))
    emit_roll(root)

    total = sum(len(p) for p in patterns)
    print(f"[OK] gen/music.bin: {len(patterns)} patterns ({total} bytes, contiguous)")
    print(f"[OK] gen/song_ord.bin: {SONGS['song_theme_ord']}")
    print("[OK] previews/music_roll.png")
    print(f"[SET] engine: mus_rate = {FRAMES_PER_STEP} "
          f"({BPM} BPM, 16th steps), ORDER_LEN = {len(SONGS['song_theme_ord'])}")


if __name__ == "__main__":
    main()
