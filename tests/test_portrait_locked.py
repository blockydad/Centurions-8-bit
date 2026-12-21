"""Crystal's portrait is locked (Josh, 2026-12-19, after mock-up 7; v76: mock-up 9):
the briefing's portrait data must not change by accident. If a change is
wanted, Josh approves a mock-up first; then update LOCKED here."""
import hashlib
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "briefing"))

LOCKED = "12fb8ec23bf1025aba5e9f5d8ffd3aa1f17971d5120f9d019d9f45c8e11c9422"


def fingerprint():
    import brief_assets as A
    sets, band_set, screen, bl, mouth, pg = A.build()
    blob = json.dumps([[sorted(s.items()) for s in sets], band_set, screen,
                       [[list(r), [[list(g), bool(i)] for g, i in c]] for r, c in bl],
                       mouth], default=int).encode()
    return hashlib.sha256(blob).hexdigest()


class PortraitLocked(unittest.TestCase):
    def test_portrait_unchanged(self):
        self.assertEqual(fingerprint(), LOCKED)

    def test_matches_the_approved_mock_up(self):
        import subprocess
        import numpy as np
        from PIL import Image
        out = "/tmp/portrait_check.png"
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "briefing", "portrait_preview.py"), out],
                       cwd=ROOT, check=True)
        a = np.array(Image.open(out).convert("RGB"))
        b = np.array(Image.open(os.path.join(ROOT, "docs", "mockups", "brief9_portrait.png")).convert("RGB"))
        self.assertEqual(int((a != b).any(axis=2).sum()), 0)


if __name__ == "__main__":
    print(fingerprint())
