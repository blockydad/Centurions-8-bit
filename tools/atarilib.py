"""Shared helpers for the Centurions asset generators.

Pure stdlib - no dependencies. Provides a minimal indexed PNG writer for
sprite/tile previews and POKEY pitch math so tools and engine agree on
note tables.
"""

import struct
import zlib


def write_png(path, width, height, palette, pixels):
    """Write an indexed-color PNG.

    palette: list of (r, g, b) tuples (max 256).
    pixels:  list of rows, each row a list of palette indices.
    """
    assert len(palette) <= 256
    raw = b""
    for row in pixels:
        assert len(row) == width, f"row width {len(row)} != {width}"
        raw += b"\x00" + bytes(row)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0)
    pal = b"".join(bytes(p) for p in palette)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", header))
        f.write(chunk(b"PLTE", pal))
        f.write(chunk(b"IDAT", zlib.compress(raw)))
        f.write(chunk(b"IEND", b""))


# POKEY pure tone, AUDCTL = 0 (64 kHz base clock):
#   f_out = 63921 / (2 * (AUDF + 1))
_POKEY_CLOCK = 63921.0

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_freq(name):
    """MIDI-ish note name like 'A3', 'C#4' -> frequency in Hz (A4 = 440)."""
    name = name.strip()
    semis = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4,
             "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    if name[1] == "#":
        pitch, octave = name[:2], int(name[2:])
    else:
        pitch, octave = name[:1], int(name[1:])
    midi = (octave + 1) * 12 + semis[pitch]
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def audf_for(name):
    """AUDF byte (0-255) for pure-tone playback of note `name` at 64 kHz."""
    f = note_freq(name)
    audf = round(_POKEY_CLOCK / (2.0 * f) - 1)
    if audf < 0 or audf > 255:
        raise ValueError(f"note {name} ({f:.1f} Hz) outside 64kHz pure-tone range")
    return audf
