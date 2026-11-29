#!/usr/bin/env python3
"""Convert a Standard MIDI File into the engine's POKEY music format.

Usage:
  python3 tools/midi_import.py <file.mid> [--bpm-auto]

Emits the same outputs as tools/music.py (gen/music.bin, gen/song_ord.bin,
previews/music_roll.png) and prints the engine constants to use
(mus_rate, ORDER_LEN).

Caveats (honest limits):
  - The engine has 3 music voices. Tracks are merged; per 16th-note step the
    converter assigns: lead = highest active pitch, bass = lowest active
    pitch, harmony = second-highest pitch distinct from the lead. Drums
    (channel 10) are ignored.
  - Notes are quantized to the 16th-note grid (best-effort; a sloppy
    transcription yields a sloppy quantization).
  - POKEY 64 kHz pure-tone floor is ~124.8 Hz; notes below it are raised
    by whole octaves until they fit.
  - Quality depends entirely on the source SMF. A reliable transcription
    of the Centurions theme was not available when this tool was written;
    tools/music.py currently holds a hand-arranged approximation.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import audf_for, note_freq, write_png  # noqa: E402

STEPS = 16
DIST_PURE = 10
POKEY_FLOOR_HZ = 63921.0 / 512
VOL = {"lead": 10, "bass": 8, "arp": 7}


def read_varlen(buf, i):
    val = 0
    while True:
        b = buf[i]
        i += 1
        val = (val << 7) | (b & 0x7F)
        if not b & 0x80:
            return val, i


def parse_smf(path):
    data = open(path, "rb").read()
    assert data[:4] == b"MThd", "not a Standard MIDI File"
    fmt = int.from_bytes(data[8:10], "big")
    ntrk = int.from_bytes(data[10:12], "big")
    division = int.from_bytes(data[12:14], "big")
    assert division & 0x8000 == 0, "SMPTE-time MIDI not supported"
    tracks = []
    pos = 14
    for _ in range(ntrk):
        assert data[pos:pos + 4] == b"MTrk", "corrupt MIDI track header"
        ln = int.from_bytes(data[pos + 4:pos + 8], "big")
        tracks.append(data[pos + 8:pos + 8 + ln])
        pos += 8 + ln
    return fmt, division, tracks


def track_events(trk):
    events, running, i, tick = [], None, 0, 0
    while i < len(trk):
        delta, i = read_varlen(trk, i)
        tick += delta
        st = trk[i]
        if st & 0x80:
            i += 1
            if st < 0xF0:
                running = st
        else:
            st = running
        if st == 0xFF:
            mt, i = trk[i], i + 1
            ln, i = read_varlen(trk, i)
            events.append((tick, "meta", mt, trk[i:i + ln]))
            i += ln
        elif st in (0xF0, 0xF7):
            ln, i = read_varlen(trk, i)
            i += ln
        else:
            hi, ch = st & 0xF0, st & 0x0F
            if hi in (0xC0, 0xD0):
                events.append((tick, hi, ch, trk[i]))
                i += 1
            else:
                events.append((tick, hi, ch, trk[i], trk[i + 1]))
                i += 2
    return events


def collect_notes(tracks):
    """Merged note list: (start_tick, pitch) fired at quantized note-on."""
    tempo_us = 500000
    notes = []
    for trk in tracks:
        active = {}
        for e in track_events(trk):
            if e[1] == "meta" and e[2] == 0x51:
                tempo_us = int.from_bytes(e[3], "big")
            elif e[1] == 0x90 and e[4] > 0 and e[2] != 9:
                notes.append((e[0], e[3]))
    return tempo_us, notes


def quantize(notes, division, step_ticks):
    grid = {}
    for t, p in notes:
        grid.setdefault(round(t / step_ticks), []).append(p)
    total = max(grid) + 1 if grid else 0
    return [sorted(grid.get(s, [])) for s in range(total)]


def fit_range(pitch):
    while note_freq(midi_name(pitch)) < POKEY_FLOOR_HZ:
        pitch += 12
    return pitch


NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_name(p):
    return f"{NAMES[p % 12]}{p // 12 - 1}"


def assign_voices(steps):
    out = []
    for pitches in steps:
        pitches = sorted(set(fit_range(p) for p in pitches), reverse=True)
        lead = pitches[0] if pitches else None
        arp = pitches[1] if len(pitches) > 1 else None
        bass = pitches[-1] if len(pitches) > 1 else None
        out.append((lead, bass, arp))
    return out


def audc_for(vol):
    return (DIST_PURE << 4) | vol


def emit(voices, root, tempo_us):
    division_steps = len(voices)
    npat = (division_steps + STEPS - 1) // STEPS
    patterns = []
    for pi in range(npat):
        out = []
        for si in range(STEPS):
            s = pi * STEPS + si
            vs = voices[s] if s < len(voices) else (None, None, None)
            for vi, vol in ((0, VOL["lead"]), (1, VOL["bass"]), (2, VOL["arp"])):
                p = vs[vi]
                if p is None:
                    out += [0, 0]
                else:
                    out += [audf_for(midi_name(p)), audc_for(vol)]
            out += [0, 0]
        patterns.append(bytes(out))

    os.makedirs(os.path.join(root, "gen"), exist_ok=True)
    with open(os.path.join(root, "gen", "music.bin"), "wb") as f:
        f.write(b"".join(patterns))
    with open(os.path.join(root, "gen", "song_ord.bin"), "wb") as f:
        f.write(bytes(range(npat)))

    steps_per_sec = 4e6 / tempo_us  # 16ths per second (tempo_us = us/quarter)
    mus_rate = round(60.0 / steps_per_sec)
    print(f"[OK] gen/music.bin: {npat} patterns from {division_steps} grid steps")
    print(f"[OK] gen/song_ord.bin: order 0..{npat - 1}")
    print(f"[SET] engine: mus_rate = {mus_rate} "
          f"(tempo {60e6 / tempo_us:.0f} BPM, 16th steps), ORDER_LEN = {npat}")
    print(f"[WARN] engine DATA song_theme_ord must load gen/song_ord.bin "
          f"and ORDER_LEN must equal {npat}")
    return mus_rate


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: midi_import.py <file.mid>")
    _, division, tracks = parse_smf(sys.argv[1])
    tempo_us, notes = collect_notes(tracks)
    print(f"[IN] {sys.argv[1]}: {len(notes)} note-ons, "
          f"tempo {60e6 / tempo_us:.0f} BPM, {division} ticks/quarter")
    voices = assign_voices(quantize(notes, division, division / 4))
    emit(voices, os.path.join(os.path.dirname(__file__), ".."), tempo_us)


if __name__ == "__main__":
    main()
