"""Mock-ups of Ace's four Dominion rooms (design.md "The first 12 rooms").
python3 tools/citadel/ace_rooms_mockups.py writes docs/mockups/ace_rooms.png
(the four rooms, 2 x 2, captioned) and docs/mockups/ace_A1..A4.png.

Hardware-true like the enemy mock-ups: the game's real characters and
room colours, Ace's real sprite, the approved enemy art. The maps are in
ace_rooms_draft.py."""
import os, sys, io, contextlib, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_mockups_render import Screen, SX, SY, G
from PIL import Image, ImageDraw, ImageFont
from ace_rooms_draft import ROOMS_DRAFT
with contextlib.redirect_stdout(io.StringIO()):
    import enemy_mockups as E1                    # the approved art (batch 1)
    import enemy_mockups2 as E2                   # (batch 2)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "mockups")
C = G["COLORS"]
LIFT = ["X" * 16, "X" + "." * 14 + "X", "X" * 16, ".X.X.X.X.X.X.X.X"]

def room_screen(d):
    rows = [r.replace("B", "#").replace("Z", "#").replace("D", "#") for r in d["map"]]
    regs = {"BAK": 0x00, "PF0": C["PF0"], "PF1": C["PF1"],
            "PF2": C["PF3"] if d.get("lift") else C["PF2"], "PF3": G["COL_LASER"]}
    s = Screen(rows, regs)
    for r, row in enumerate(d["map"]):
        for c, ch in enumerate(row):
            if ch == "B": s.put(r, c, G["BARRIER"])
            if ch == "Z": s.put(r, c, G["LIVE"])
            if ch == "D": s.put(r, c, G["SHUT"])
    used = {s.code[r][c] & 0x7F for r in range(24) for c in range(40)}
    free = [c for c in range(64, 110) if c not in used]
    n = free[0]
    if d.get("lift"):
        ev = d["lift"]
        c0 = ev["x"] // 4
        for r in range(1, 22):
            for c in range(c0, c0 + 4):
                if d["map"][r][c] == ".": s.put(r, c, 0)                 # the shaft: black
        for r in range(15, 22):                                          # its pipe (lift low)
            s.put(r, c0 + 1, 4); s.put(r, c0 + 2, 5)
        s.p3.append((ev["x"], 116, LIFT, C["PF3"]))                      # half way up
    for (r, c) in d.get("mines", []):
        n = s.art(r, c, E1.MINE, n)
    if d.get("cannon"):
        r, c, way = d["cannon"]
        art = E1.CANNON if way == "right" else [row[::-1] for row in E1.CANNON]
        n = s.art(r, c, art, n)
    if d.get("crusher"):
        r, c = d["crusher"]
        for rr in range(1, r):
            n = s.art(rr, c + 2, E2.CHAIN, n)
        n = s.art(r, c, E2.CRUSH, n)
    s.hero(18, 156, "Ace", "idle")
    for kind, x, y in d["enemies"]:
        if kind == "drone":
            s.p3.append((x, y, G["DRONE_FRAMES"]["fly1"], 0x34))
        elif kind == "sentry":
            s.p3.append((x, y, G["SENTRY_FRAMES"]["walk1"], 0x16))
        elif kind == "probe":
            s.p3.append((x, y, E2.PROBE, 0xE8))
        elif kind == "clinger":
            s.p3.append((x, y, ["...X...."] * 6 + E1.CLINGER[6:], 0x76))
        elif kind == "traumatizer":
            s.p3.append((x, y, E1.TR_BODY, 0xC6))
            s.p3.append((x, y, E1.TR_FIFTH, 0x26))
    return s.render()

try:
    F1 = ImageFont.truetype("DejaVuSans-Bold.ttf", 18); F2 = ImageFont.truetype("DejaVuSans.ttf", 14)
except Exception:
    F1 = F2 = ImageFont.load_default()

def captioned(im, title, text):
    lines = textwrap.wrap(text, 98)
    out = Image.new("RGB", (im.width, im.height + 40 + 18 * len(lines)), (24, 24, 32))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((10, im.height + 8), title, fill=(240, 240, 240), font=F1)
    d.multiline_text((10, im.height + 32), "\n".join(lines), fill=(190, 190, 200), font=F2, spacing=4)
    return out

shots = []
for k, d in enumerate(ROOMS_DRAFT, 1):
    im = captioned(room_screen(d), d["name"], d["note"])
    im.save(os.path.join(OUT, f"ace_A{k}.png"))
    shots.append(im)
w, h = shots[0].width, max(s.height for s in shots)
sheet = Image.new("RGB", (2 * w + 30, 2 * h + 30), (16, 16, 22))
for k, im in enumerate(shots):
    sheet.paste(im, (10 + (k % 2) * (w + 10), 10 + (k // 2) * (h + 10)))
sheet.save(os.path.join(OUT, "ace_rooms.png"))
print("ok")
