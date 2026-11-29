#!/usr/bin/env python3
"""Forensic check of an Altirra title-screen screenshot (no PIL needed).

Calibrates the window from the screen's own content and verifies the PMG
overlay sits exactly on the figure:

  1. vertical: the $84-navy backdrop run = figure+globe band (rows 11-20,
     80 scanlines); figure = its first 64 scanlines
  2. horizontal: the arch's PF1 body color ($1E) spans playfield px 6-157
     (letters at cells 0-39, right halves), which pins window-px per
     playfield-px and the playfield's left edge
  3. verdict: gold/silver overlay pixels must lie inside playfield px
     58-102 (the figure is 64-95) and start at the figure's top; overlay
     pixels to the right of px 102 are the displaced-players signature

Usage: python3 tools/check_title_shot.py <screenshot.png> [...]
Exit code 0 = all screenshots pass, 1 = any fails loudly.
"""

import os
import struct
import sys
import zlib

import numpy as np

# Exact-RGB anchors (Altirra default NTSC palette, observed in Josh's
# screenshots). Matching uses a tolerance so palette variants still hit.
NAVY_84 = (18, 62, 178)
NAVY_82 = (0, 35, 141)
NAVY_80 = (0, 20, 99)
SUIT = (210, 163, 58)      # $2A
SKIN = (255, 234, 143)     # $28
GOLD = (143, 100, 0)       # $26
SILVER = (170, 164, 173)   # $0A
LOGO_R = (242, 249, 129)   # $1E arch right halves

FIG_PX = (64, 95)          # figure in playfield px (cells 16-23)
OVERLAY_TOL_PX = 6         # allowed drift outside the figure
TOL_RGB = 25


def load_png(path):
    d = open(path, "rb").read()
    assert d[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, idat = 8, b""
    while pos < len(d):
        ln, typ = struct.unpack(">I4s", d[pos:pos + 8])
        chunk = d[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", chunk[:10])
        elif typ == b"IDAT":
            idat += chunk
        pos += 12 + ln
    assert depth == 8 and ctype in (2, 6), f"unsupported PNG: depth={depth} type={ctype}"
    nch = {2: 3, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * nch
    out = np.zeros((h, w, 3), dtype=int)
    prev = np.zeros(stride, dtype=int)
    p = 0
    for y in range(h):
        ft = raw[p]
        p += 1
        line = np.frombuffer(raw[p:p + stride], dtype=np.uint8).astype(int).copy()
        p += stride
        if ft == 1:
            for i in range(nch, stride):
                line[i] = (line[i] + line[i - nch]) & 255
        elif ft == 2:
            line = (line + prev) & 255
        elif ft == 3:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                b = prev[i]
                c = prev[i - nch] if i >= nch else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        assert ft in (0, 1, 2, 3, 4), f"bad filter {ft}"
        out[y] = line.reshape(w, nch)[:, :3]
        prev = line
    return out


def near(img, rgb, tol=TOL_RGB):
    return (np.abs(img - np.array(rgb)).sum(axis=2) <= tol * 3 // 2)


def check(path):
    img = load_png(path)
    h, w, _ = img.shape
    print(f"[shot] {os.path.basename(path)}: {w}x{h}")

    # vertical: longest run of rows dominated by $84 navy
    m84 = near(img, NAVY_84, 18)
    frac = m84.mean(axis=1)
    rows = frac > 0.5
    best = (0, 0)
    y = 0
    while y < h:
        if rows[y]:
            y2 = y
            while y2 + 1 < h and rows[y2 + 1]:
                y2 += 1
            if y2 - y > best[1] - best[0]:
                best = (y, y2)
            y = y2 + 1
        else:
            y += 1
    yA, yB = best
    band_sl = 80.0
    px_per_sl = (yB - yA + 1) / band_sl
    assert 2.0 < px_per_sl < 4.0, f"navy band {yA}-{yB} not figure+globe scale"
    fig_rows = int(round(64 * px_per_sl))
    fig_top, fig_bot = yA, yA + fig_rows
    print(f"[shot] figure band y {fig_top}-{fig_bot} ({px_per_sl:.2f} win px/scanline)")

    # horizontal: arch right-half body color spans playfield px 6..157
    m1e = near(img, LOGO_R, 30)
    m1e[int(h * 0.55):, :] = False
    ys, xs = np.nonzero(m1e)
    assert len(xs) > 200, "arch PF1 body color not found - is this a title screenshot?"
    span_px = 157 - 6
    s = (xs.max() - xs.min()) / span_px
    x0 = xs.min() - 6 * s
    print(f"[shot] calibration: playfield px 0 @ win x {x0:.1f}, {s:.2f} win px/px")

    def to_pf(wx):
        return (wx - x0) / s

    # figure extent = suit+skin+overlay inside the figure band
    fig = img[fig_top:fig_bot]
    body = near(fig, SUIT) | near(fig, SKIN) | near(fig, GOLD) | near(fig, SILVER)
    ys, xs = np.nonzero(body)
    assert len(xs) > 500, "no figure content in the navy band"
    f_l, f_r = to_pf(xs.min()), to_pf(xs.max())
    print(f"[shot] figure content spans playfield px {f_l:.1f}-{f_r:.1f} (expect ~64-95)")

    # overlay pixels must sit on the figure
    ov = near(fig, GOLD) | near(fig, SILVER)
    ys, xs = np.nonzero(ov)
    assert len(xs) > 100, "overlay (gold/silver) not visible at all"
    o_l, o_r = to_pf(xs.min()), to_pf(xs.max())
    lo, hi = FIG_PX[0] - OVERLAY_TOL_PX, FIG_PX[1] + OVERLAY_TOL_PX
    print(f"[shot] overlay spans playfield px {o_l:.1f}-{o_r:.1f} (expect ~64-95)")
    assert lo <= o_l and o_r <= hi, (
        f"OVERLAY DISPLACED: spans px {o_l:.1f}-{o_r:.1f}, "
        f"figure is {FIG_PX[0]}-{FIG_PX[1]} (players off the figure)")
    top_sl = ys.min() / px_per_sl
    assert top_sl < 6, f"overlay top {top_sl:.1f} scanlines below figure top"
    print("[PASS] overlay on the figure, top aligned")
    return True


def main():
    assert len(sys.argv) > 1, "usage: check_title_shot.py <screenshot.png> [...]"
    bad = 0
    for p in sys.argv[1:]:
        try:
            check(p)
        except AssertionError as e:
            bad += 1
            print(f"[FAIL] {os.path.basename(p)}: {e}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
