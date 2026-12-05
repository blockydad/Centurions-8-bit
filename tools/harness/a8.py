"""Drive the real cartridge on a headless 800XL, frame by frame.

    a = Atari("build/citadel.car")          # boots the cartridge
    a.run(30)                                 # 30 frames, no input
    a.run(10, right=True, fire=True)          # hold right + fire for 10 frames
    a.peek("px")                              # byte at a label from the link map
    a.shot("out.png")                         # screenshot
"""
import os
import subprocess
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8


def labels(path):
    out = {}
    for line in open(path):
        parts = line.split()
        if len(parts) == 3 and parts[0] == "al":
            out[parts[2].lstrip(".")] = int(parts[1], 16)
    return out


class Atari:
    def __init__(self, car=os.path.join(ROOT, "build", "citadel.car"), lbl=None, heroes=None):
        """heroes: [(room, x, y)] * 3 - right after power-on, the heroes are
        placed there instead (place)."""
        self.lbl = labels(lbl or car.rsplit(".", 1)[0] + ".lbl")
        self.p = subprocess.Popen([os.path.join(ROOT, "tools", "bin", "a8run"), car, "0"],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.frame = 0
        if heroes:
            for _ in range(100):             # power-on done (it clears page 6):
                self.run(1)                  # the game's steps counting
                if self.peek("frames"):
                    break
            self.place(heroes)

    def place(self, heroes):
        """Place the three heroes at [(room, x, y)] (facing right), Jake in
        control, through the cartridge's own Place (its 'warp' request);
        returns once his room is drawn."""
        self.poke(self.lbl["hroom"], [r for r, _, _ in heroes])
        self.poke(self.lbl["hx0"], [x for _, x, _ in heroes] + [y for _, _, y in heroes] + [0, 0, 0])
        self.poke(self.lbl["warp"], [1])
        for _ in range(20):
            self.run(1)
            if not self.peek("warp") and not self.peek("xfer"):
                break
        else:
            raise RuntimeError("Place did not finish")
        got = (self.peek("room"), list(self.peek("hroom", 3)), self.peek("px"), self.peek("py"))
        want = (heroes[0][0], [r for r, _, _ in heroes], heroes[0][1], heroes[0][2])
        if got != want:
            raise RuntimeError(f"Place: heroes at {got}, not {want}")

    def _cmd(self, c):
        self.p.stdin.write(c + "\n")
        self.p.stdin.flush()
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("emulator exited")
            if "crash" in line:
                raise RuntimeError("6502 crashed: " + line.strip())
            line = line.strip()
            # skip the emulator's own start-up chatter; replies are "ok ..." or hex
            if line.startswith("ok") or (line and all(ch in "0123456789abcdef" for ch in line)):
                return line

    def run(self, n=1, left=False, right=False, up=False, down=False, fire=False, key=None):
        """key: a character held down for these frames, e.g. key=" " (space)."""
        joy = (LEFT if left else 0) | (RIGHT if right else 0) | (UP if up else 0) | (DOWN if down else 0)
        r = self._cmd(f"run {n} {joy} {1 if fire else 0} {ord(key) if key else 0}")
        self.frame = int(r.split()[1])

    def pokey(self, reg, val):
        """Write POKEY register 'reg' ($D200 + reg) directly, as a stray
        program or loader would (tests: settings left behind)."""
        self._cmd(f"pokey {0xD200 + reg:x} {val:x}")

    def rec(self, path):
        """Record the sound from now on into 'path' (raw PCM); None stops.
        Returns (rate, channels, bytes per sample)."""
        r = self._cmd(f"rec {path or '-'}").split()
        return int(r[1]), int(r[2]), int(r[3])

    @staticmethod
    def pcm(path, fmt):
        """A recording as a float array (-1..1), mono."""
        rate, ch, w = fmt
        raw = open(path, "rb").read()
        if w == 1:
            x = (np.frombuffer(raw, np.uint8).astype(float) - 128) / 128
        else:
            x = np.frombuffer(raw[:len(raw) // 2 * 2], np.int16).astype(float) / 32768
        return x.reshape(-1, ch).mean(axis=1) if ch > 1 else x

    def poke(self, addr, data):
        """Write bytes into RAM at addr (tools only: e.g. a sound to
        audition through the game's own player)."""
        self._cmd(f"poke {addr:x} {bytes(data).hex()}")

    def mem(self, addr, n=1):
        return bytes.fromhex(self._cmd(f"peek {addr:x} {n}"))

    def peek(self, name, n=1):
        b = self.mem(self.lbl[name], n)
        return b[0] if n == 1 else b

    def s16(self, name):
        lo, hi = self.mem(self.lbl[name], 2)
        v = lo | hi << 8
        return v - 0x10000 if v & 0x8000 else v

    def state(self):
        return {"x": self.peek("px") + self.peek("px_f") / 256, "y": self.peek("py") + self.peek("py_f") / 256,
                "vx": self.s16("vx_l") / 256, "vy": self.s16("vy_l") / 256,
                "grounded": self.peek("grounded"), "coyote": self.peek("coyote"),
                "frames": self.peek("frames") | self.peek("frames", 2)[1] << 8}

    def screen(self):
        tmp = f"/tmp/a8shot_{os.getpid()}.ppm"
        self._cmd(f"shot {tmp}")
        return np.asarray(Image.open(tmp).convert("RGB"))

    def shot(self, path):
        Image.fromarray(self.screen()).save(path)

    def close(self):
        try:
            self._cmd("quit")
        except Exception:
            pass
        self.p.wait(timeout=5)
        self.p.stdin.close()
        self.p.stdout.close()
