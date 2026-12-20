"""Crystal's portrait is locked (Josh, 2026-12-19, after mock-up 7):
the briefing's portrait data must not change by accident. If a change is
wanted, Josh approves a mock-up first; then update LOCKED here."""
import hashlib
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "briefing"))

LOCKED = "2f68f1294e4e5f1841ab22c1dc74ba553d0d859e21b6587b7fc0387d9fb67b3e"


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
        b = np.array(Image.open(os.path.join(ROOT, "docs", "mockups", "brief7_portrait.png")).convert("RGB"))
        self.assertEqual(int((a != b).any(axis=2).sum()), 0)


if __name__ == "__main__":
    print(fingerprint())
