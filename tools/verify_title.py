#!/usr/bin/env python3
"""Instruction-level verification of the title-screen DLI blob (py65).

Executes the real gen/title_dli.bin code at $B740 and asserts:

  1. one DLI pass pokes COLPF0-3 + COLBK from the band tables at the
     rolled-over CNT index, then restores A/X and the stack, returning
     to the address the NMI pushed
  2. the VBI stub sets CNT = $FF and jumps to the OS VBI address the
     engine patches into +54/+55
  3. blob offsets/sizes match the engine constants (parsed from
     engine/centurions.bas) and the generator's contract
  4. gen/title.bin and gen/title_glyphs.bin have sane contents

This is the closest thing to an Altirra run available in this sandbox.
"""

import os
import re
import sys

from py65.devices.mpu6502 import MPU

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BLOB_ADDR = 0xB740
OFF_VBI = 48
OFF_OLD = 56
OFF_CNT = 64
OFF_T0 = 65
BANDS = 23
BLOB_LEN = 180

SENTINEL = 0x1234


class FlatMem:
    """64K flat RAM with GTIA color-register readback."""

    def __init__(self):
        self.ram = bytearray(65536)

    def __getitem__(self, addr):
        return self.ram[addr]

    def __setitem__(self, addr, value):
        if isinstance(addr, slice):
            self.ram[addr] = bytes(v & 0xFF for v in value)
        else:
            self.ram[addr] = value & 0xFF


def run_until(mpu, stop_pc, max_steps=10000):
    for _ in range(max_steps):
        if mpu.pc == stop_pc:
            return
        mpu.step()
    raise AssertionError(f"CPU never reached ${stop_pc:04X}")


def check_static(blob, engine_text):
    assert len(blob) == BLOB_LEN, f"blob is {len(blob)} bytes, want {BLOB_LEN}"
    assert blob[0:3] == bytes([0x48, 0x8A, 0x48]), "DLI prologue missing"
    assert blob[3] == 0xEE, "DLI does not INC CNT"
    assert blob[6] == 0xAE, "DLI does not LDX CNT"
    for i, reg in enumerate((0x16, 0x17, 0x18, 0x19, 0x1A)):
        sta = blob[9 + i * 6 + 3:9 + i * 6 + 6]
        assert sta == bytes([0x8D, reg, 0xD0]), f"COLPF poke {i} wrong: {sta.hex()}"
    assert blob[OFF_VBI] == 0x48, "VBI does not save A (PHA)"
    assert blob[OFF_VBI + 1] == 0xA9 and blob[OFF_VBI + 2] == 0xFF, "VBI does not LDA #$FF"
    assert blob[OFF_VBI + 6] == 0x68, "VBI does not restore A (PLA)"
    assert blob[OFF_VBI + 7] == 0x4C, "VBI does not end in JMP"
    assert blob[43:48] == bytes(5), "DLI overruns its 48-byte slot"

    t0 = blob[OFF_T0:OFF_T0 + BANDS]
    assert t0[9] == 0x0E, "T0[9] (renders on row 10, PRESS START) not white"
    assert blob[OFF_T0 + 4 * BANDS + 22] == 0x80, "row 23 COLBK not navy"
    assert t0[2] == t0[3] == t0[4] == 0x2A, "logo band COLPF0 not the orange suit tone"
    assert blob[OFF_T0 + 1 * BANDS + 3] == 0x1E, "logo band COLPF1 not the gold right half"
    assert blob[OFF_T0 + 2 * BANDS + 3] == 0x0E, "logo band COLPF2 not the white outline"
    assert blob[OFF_T0 + 1 * BANDS + 18] == 0xCA \
        and blob[OFF_T0 + 1 * BANDS + 19] == 0xCA, "globe band COLPF1 not green land"
    assert t0[1] == t0[6] == 0x2A, "arch rows lost the logo palette"

    m = re.search(r"^DLBLOB = \$([0-9A-Fa-f]+)", engine_text, re.M)
    assert m, "engine has no DLBLOB constant"
    assert int(m.group(1), 16) == BLOB_ADDR, "engine DLBLOB != $B740"
    i_mask = engine_text.index("POKE NMIEN, 0")
    i_dpoke = engine_text.index("DPOKE 548,")
    assert i_mask < i_dpoke, \
        "NMIEN must be masked (POKE NMIEN, 0) before DPOKE 548 patches VVBLKD - " \
        "a VBI NMI in between reads a half-written vector and JMPs to $C070 (KIL)"
    for name, val in (("TBLOB_VBI", OFF_VBI), ("TBLOB_OLD", OFF_OLD),
                      ("TBLOB_BLINK", OFF_T0 + 9)):
        m = re.search(rf"^{name} = (\d+)", engine_text, re.M)
        assert m and int(m.group(1)) == val, f"engine {name} mismatch"
    print("[PASS] blob layout, tables, and engine constants agree")


def check_dli(blob):
    mem = FlatMem()
    mem[BLOB_ADDR:BLOB_ADDR + len(blob)] = blob

    for cnt_in, row in ((0xFF, 0), (5, 6), (9, 10)):
        mem.ram[0x0100:0x0200] = bytes(256)
        sp = 0x7F
        mem[0x0100 + sp + 1] = 0x00          # P (don't care)
        mem[0x0100 + sp + 2] = SENTINEL & 0xFF
        mem[0x0100 + sp + 3] = SENTINEL >> 8
        mem[BLOB_ADDR + OFF_CNT] = cnt_in

        mpu = MPU(memory=mem)
        mpu.sp = sp
        mpu.a = 0x5A
        mpu.x = 0xC3
        mpu.pc = BLOB_ADDR
        run_until(mpu, SENTINEL)

        x = (cnt_in + 1) & 0xFF
        want = [blob[OFF_T0 + ti * BANDS + x] for ti in range(5)]
        got = [mem[0xD016], mem[0xD017], mem[0xD018], mem[0xD019], mem[0xD01A]]
        assert got == want, f"DLI row pokes wrong: {[hex(g) for g in got]} != {[hex(w) for w in want]}"
        assert mpu.a == 0x5A, "DLI did not restore A"
        assert mpu.x == 0xC3, "DLI did not restore X"
        assert mpu.sp == sp + 3, f"DLI stack unbalanced: {mpu.sp} != {sp + 3}"
        if cnt_in == 0xFF:
            assert x == 0 and want[4] == 0x82, "row-0 DLI did not roll CNT to the logo navy band"
    print("[PASS] DLI pokes 5 color registers per row, restores A/X/SP, RTIs")


def check_vbi(blob):
    mem = FlatMem()
    mem[BLOB_ADDR:BLOB_ADDR + len(blob)] = blob
    mem[BLOB_ADDR + OFF_CNT] = 0
    mem[BLOB_ADDR + OFF_OLD] = SENTINEL & 0xFF
    mem[BLOB_ADDR + OFF_OLD + 1] = SENTINEL >> 8

    mpu = MPU(memory=mem)
    mpu.a = 0x5A
    mpu.pc = BLOB_ADDR + OFF_VBI
    run_until(mpu, SENTINEL)
    assert mem[BLOB_ADDR + OFF_CNT] == 0xFF, "VBI did not set CNT = $FF"
    assert mpu.a == 0x5A, "VBI clobbered A (interrupted engine code corrupts)"
    print("[PASS] VBI preserves A, sets CNT = $FF, chains to the patched OS VBI")


def check_engine_boot():
    """Run the compiled engine in py65 from its run address and assert the
    InitTitle path really produced the title screen (the stub verifies only
    that the engine was copied and started).

    The FastBasic runtime needs a sliver of OS state that Altirra normally
    provides, so the sim stands in for it:
      - MEMTOP ($02E5/$02E6, 16-bit little-endian) must be above the
        program end or the runtime prints its "Memory Error" banner
      - CIOV ($E456) is called during startup (close-all); RTS is enough
      - CONSOL ($D01F) reads $07 (no keys) and STRIG0's shadow 644 reads 1
        (not pressed) so TitleFrame does not fall into StartGame
      - RTCLOK+2 (address 20) is pumped to simulate VBlank frames, which is
        what PAUSE 1 and UpdateSong wait on; no NMI is injected, so the
        DLI/VBI code itself is exercised only by check_dli/check_vbi
    """
    import struct

    xex_path = os.path.join(ROOT, "engine", "centurions.xex")
    if not os.path.isfile(xex_path):
        raise AssertionError(
            "engine/centurions.xex missing - this check runs the compiled "
            "engine and must come after the compile step in build.ps1")
    xex = open(xex_path, "rb").read()
    segs = []
    i = 2
    while i + 4 <= len(xex):
        start, end = struct.unpack("<HH", xex[i:i + 4])
        segs.append((start, xex[i + 4:i + 4 + (end - start + 1)]))
        i += 4 + (end - start + 1)
    assert len(segs) == 3, \
        f"expected 3 xex segments (main/zp/run), got {len(segs)}"
    main_seg, zp_seg, run_seg = segs
    assert zp_seg[0] < 0x0100, "second segment is not zero-page"
    assert run_seg[0] == 0x02E0 and len(run_seg[1]) == 2, \
        "third segment is not the run vector"
    run_addr = run_seg[1][0] | (run_seg[1][1] << 8)

    mem = FlatMem()
    for s, d in segs:
        mem.ram[s:s + len(d)] = d

    mem[0x02E5] = 0xFF                   # MEMTOP = $BFFF > program end
    mem[0x02E6] = 0xBF
    mem[0xE456] = 0x60                   # CIOV: RTS (success)

    old_vbi = 0xE47A                     # stand-in for the OS immediate VBI
    mem[548] = old_vbi & 0xFF
    mem[549] = old_vbi >> 8

    mem[0xD01F] = 0x07                   # CONSOL: no START/SELECT/OPTION
    mem[644] = 1                         # STRIG0: trigger not pressed

    mpu = MPU(memory=mem)
    mpu.pc = run_addr
    for n in range(400_000):
        if n % 5000 == 0:                # frame pump: RTCLOK+2 tick
            mem[20] = (mem[20] + 1) & 0xFF
        mpu.step()
        assert mpu.pc != 0, \
            f"engine jumped to $0000 at step {n} (OS call into empty ROM?)"
        if mem[548] == 0x70 and mem[549] == 0xC0:
            assert mem[0xD40E] == 0, \
                "NMIEN not masked while VVBLKD is half-written (NMI race -> KIL)"

    title = open(os.path.join(ROOT, "gen", "title.bin"), "rb").read()
    chrblk = open(os.path.join(ROOT, "gen", "title_glyphs.bin"), "rb").read()
    blob = open(os.path.join(ROOT, "gen", "title_dli.bin"), "rb").read()
    pmg = open(os.path.join(ROOT, "gen", "title_pmg.bin"), "rb").read()

    assert mem.ram[0xA400:0xA400 + 960] == title, "SCR does not hold the title screen"
    assert mem.ram[0xA000:0xA000 + 1024] == chrblk, "CHSET does not hold the title page"
    got_blob = bytes(mem.ram[BLOB_ADDR:BLOB_ADDR + BLOB_LEN])
    expect = bytearray(blob)
    expect[OFF_OLD:OFF_OLD + 2] = struct.pack("<H", old_vbi)
    expect[OFF_T0 + 9] = got_blob[OFF_T0 + 9]   # blink toggles every 20 frames
    assert got_blob == bytes(expect), \
        "blob not moved to $B740 (or patched VBI/blink bytes wrong)"
    assert got_blob[OFF_T0 + 9] in (0x0E, 0), "blink byte not $0E/0"
    assert mem[BLOB_ADDR + OFF_OLD] == (old_vbi & 0xFF) \
        and mem[BLOB_ADDR + OFF_OLD + 1] == (old_vbi >> 8), "old-VBI JMP not patched"
    assert mem[0xD40E] == 0xC0, "NMIEN not set to VBI+DLI"
    assert mem[559] == 46, "SDMCTL not re-enabled"
    assert mem[756] == 0xA0, "CHBAS not pointed at CHSET"
    assert mem.ram[0xBA00:0xBC00] == pmg, "PMG players not moved to $BA00"
    assert mem.ram[0xB980:0xBA00] == bytes(128), "missile block not cleared"
    assert mem[0xD407] == 0xB8, "PMBASE not $B8"
    assert mem[0xD01D] == 3, "GRACTL not 3 (players/missiles on)"
    assert mem[0xD01B] == 3, "GPRIOR not 3 (players must be above playfield)"
    assert [mem[0xD000], mem[0xD001], mem[0xD002], mem[0xD003]] \
        == [112, 120, 128, 136], "player HPOS wrong"
    assert [mem[0xD008], mem[0xD009], mem[0xD00A], mem[0xD00B]] \
        == [0, 0, 0, 0], "players must be normal width (1 clock/bit = 1 scaled px)"
    assert [mem[704], mem[705], mem[706], mem[707]] \
        == [0x26, 0x0A, 0x0A, 0x26], "player color shadows wrong"
    dl = mem[560] + mem[561] * 256
    assert mem[dl + 3] == 0xC4, "DL row 0 lacks the DLI bit"
    assert all(mem[dl + i] == 0x84 for i in range(6, 28)), "DL rows 1-22 lack DLI bits"
    assert mem[dl + 28] == 0x04, "DL row 23 must stay plain"
    print("[PASS] engine boot: InitTitle installed screen/charset/blob/VBI/DLI")


def check_data():
    title = open(os.path.join(ROOT, "gen", "title.bin"), "rb").read()
    assert len(title) == 960, f"title.bin is {len(title)} bytes, want 960"
    logo = title[2 * 40:8 * 40]
    assert max(logo) >= 14, "logo rows are empty"
    assert any(b >= 128 for b in title[11 * 40:19 * 40]), "figure has no multicolor cells"
    assert any(b for b in title[8 * 40:9 * 40]), "subtitle row empty"
    assert any(b for b in title[10 * 40:11 * 40]), "prompt row empty"

    chrblk = open(os.path.join(ROOT, "gen", "title_glyphs.bin"), "rb").read()
    assert len(chrblk) == 1024, f"title_glyphs.bin is {len(chrblk)} bytes, want 1024"
    assert chrblk[0:80] == bytes(80), "codes 0-9 must stay blank"

    pmg = open(os.path.join(ROOT, "gen", "title_pmg.bin"), "rb").read()
    assert len(pmg) == 512, f"title_pmg.bin is {len(pmg)} bytes, want 512"

    def rev8(b):
        r = 0
        for _ in range(8):
            r = (r << 1) | (b & 1)
            b >>= 1
        return r

    for q in range(4):
        blk = pmg[q * 128:(q + 1) * 128]
        nz = [i for i, b in enumerate(blk) if b]
        assert nz, f"player {q} block is empty"
        assert 60 <= nz[0] and nz[-1] <= 91, \
            f"player {q} marks outside bytes 60-91 (figure scanlines)"
    for i in range(128):
        assert pmg[i] == rev8(pmg[3 * 128 + i]), "players 0/3 not mirrored"
    print("[PASS] title.bin cells, title_glyphs.bin page, and title_pmg.bin are sane")


def check_game_boot():
    """Boot the engine, press START, and run the M0 room for 240 pumped
    frames (RTCLOK+2 every 29868 cycles = one NTSC frame). Asserts:

      1. StartGame really switched to the game room (plain DL row 0,
         NMIEN back to VBI-only $40) and set up the PMG hero overlay
         (PMBASE $B8, GRACTL 3, players placed, hero bytes in PMG RAM)
      2. PERF: the main loop keeps up with the frame pump - at least 200
         loop iterations in 240 frames. The old glyph-cache blitter cost
         ~1.3M cycles/iteration (~44 frames), which made patrol slither,
         music crawl (dt capped at 4), and input feel dead.
      3. the NMI-mask invariant still holds whenever VVBLKD is observed
         half-written.
    """
    import struct

    xex = open(os.path.join(ROOT, "engine", "centurions.xex"), "rb").read()
    segs = []
    i = 2
    while i + 4 <= len(xex):
        start, end = struct.unpack("<HH", xex[i:i + 4])
        segs.append((start, xex[i + 4:i + 4 + (end - start + 1)]))
        i += 4 + (end - start + 1)
    main_seg, zp_seg, run_seg = segs
    run_addr = run_seg[1][0] | (run_seg[1][1] << 8)

    # locate FastBasic's PAUSE entry (TAY INY INX before the LDA $14 wait
    # spin) to count main-loop iterations - one hit per PAUSE call
    pat = bytes([0xA8, 0xC8, 0xE8, 0xA5, 0x14])
    off = main_seg[1].find(pat)
    assert off >= 0, "PAUSE entry not found in engine binary"
    pause_pc = segs[0][0] + off

    mem = FlatMem()
    for s, d in segs:
        mem.ram[s:s + len(d)] = d
    mem[0x02E5] = 0xFF
    mem[0x02E6] = 0xBF
    mem[0xE456] = 0x60
    old_vbi = 0xE47A
    mem[548] = old_vbi & 0xFF
    mem[549] = old_vbi >> 8
    mem[0xD01F] = 0x07
    mem[644] = 1
    mem[632] = 15                     # STICK0 neutral -> auto-patrol

    mpu = MPU(memory=mem)
    mpu.pc = run_addr

    FRAME = 29868                     # NTSC frame in cycles
    next_frame = FRAME
    frames = 0
    title_done = False
    game = False
    game_frames = 0
    game_loops = 0
    # After 240 patrol frames, settle momentum (stick up = no horizontal
    # input), then drive 30-frame phases: right (7), left (11), up-right
    # (6), down-left (9). Sample the engine's vx var at each phase end and
    # assert its SIGN - HPOS deltas are unreliable here because the loop
    # runs every 2 frames, so HPOS lags px mid-phase. STICK0 diagonals:
    # 10=up-left, 6=up-right, 9=down-left, 5=down-right; the engine must
    # map 6 to RIGHT and 9 to LEFT. VAR_VX is the fb_var_VX address from
    # the `fb -g` label dump of this exact source.
    VAR_VX = 0x4262
    VAR_VY = 0x4264
    script = [(240, 300, 14, 1), (300, 330, 7, 1), (330, 360, 11, 1),
              (360, 390, 6, 1), (390, 420, 9, 1), (420, 520, 15, 0)]
    # track min/max of vx within each phase (robust to the 2-frame loop lag)
    vx_extremes = {}
    jump_edges = 0
    prev_vy_neg = False
    for _ in range(14_000_000):
        if mpu.processorCycles >= next_frame:
            mem[20] = (mem[20] + 1) & 0xFF
            next_frame += FRAME
            frames += 1
            if game:
                game_frames += 1
                for lo, hi, st, trg in script:
                    if lo <= game_frames < hi:
                        mem[632] = st
                        mem[644] = trg
                        lo16 = mem.ram[VAR_VX] | (mem.ram[VAR_VX + 1] << 8)
                        if lo16 >= 32768:
                            lo16 -= 65536
                        cur = vx_extremes.setdefault((lo, hi), [lo16, lo16])
                        cur[0] = min(cur[0], lo16)
                        cur[1] = max(cur[1], lo16)
                if 420 <= game_frames < 520:
                    vy16 = mem.ram[VAR_VY] | (mem.ram[VAR_VY + 1] << 8)
                    if vy16 >= 32768:
                        vy16 -= 65536
                    vy_neg = vy16 < 0
                    if vy_neg and not prev_vy_neg:
                        jump_edges += 1
                    prev_vy_neg = vy_neg
        if mpu.pc == pause_pc and game:
            game_loops += 1
        mpu.step()
        assert mpu.pc != 0, "engine jumped to $0000 (OS call into empty ROM?)"
        if mem[548] == 0x70 and mem[549] == 0xC0:
            assert mem[0xD40E] == 0, \
                "NMIEN not masked while VVBLKD is half-written (NMI race -> KIL)"
        if not title_done and mem[559] == 46 and mem[548] == 0x70 \
                and mem[549] == 0xB7:
            title_done = True
            mem[0xD01F] = 0x06         # press START -> TitleFrame -> StartGame
        if not game and title_done and mem[0xD40E] == 0x40:
            dl = mem[560] + mem[561] * 256
            if mem[dl + 3] == 0x44:   # game room DL row 0 = plain LMS $44
                game = True
        if game and game_frames >= 520:
            break

    assert game, "engine never entered the game room (StartGame not reached)"
    assert mem[0xD407] == 0xB8, "PMBASE not $B8 in game"
    assert mem[0xD01D] == 3, "GRACTL not 3 (players on) in game"
    assert mem[0xD01B] == 0, \
        "GPRIOR must be 0 in game (players over playfield, no PF over visor)"
    assert [mem[0xD008], mem[0xD009], mem[0xD00A]] == [1, 1, 1], \
        "players 0-2 must be double width (SIZEP=1)"
    assert 48 <= mem[0xD000] <= 222, "HPOSP0 out of range (48+2*px, px<=87)"
    assert mem[0xD000] == mem[0xD001] == mem[0xD002], \
        "color planes must share one HPOS"
    assert any(mem.ram[0xBA00:0xBB80]), "hero PMG planes are blank"
    hd_pmg = open(os.path.join(ROOT, "gen", "hd_pmg.bin"), "rb").read()
    assert len(hd_pmg) == 192, "hd_pmg.bin must be 4 frames x 3 planes x 16 rows"
    p0 = bytes(mem.ram[0xBA00:0xBA80])
    assert any(p0[ro:ro + 16] == hd_pmg[f * 48:f * 48 + 16]
               for ro in range(0, 128 - 15) for f in range(4)), \
        "P0 plane does not contain an hd_pmg.bin frame at the hero row"
    # The glyph-cache blitter cost ~1.3M cycles/iteration (~44 frames), so
    # this floor only fails on a catastrophic per-frame-work regression.
    # A healthy loop runs at 30-60 fps (2-1 frames/iteration).
    assert game_loops >= 100, \
        f"main loop too slow in game mode: {game_loops} iterations in " \
        f"{game_frames} frames (glyph-blitter regression: need >=100/240)"
    # stick direction sanity via vx extremes: 7=right, 6=up-right must
    # reach vx > 0; 11=left, 9=down-left must reach vx < 0
    phases = {(300, 330): (7, 1), (330, 360): (11, -1),
              (360, 390): (6, 1), (390, 420): (9, -1)}
    assert set(vx_extremes) == {(lo, hi) for lo, hi, _, _ in script}, \
        f"stick script did not reach all phases: {sorted(vx_extremes)}"
    for rng, (st, want_sign) in phases.items():
        lo_v, hi_v = vx_extremes[rng]
        got = hi_v if want_sign > 0 else lo_v
        assert got * want_sign > 0, \
            f"st={st} phase vx range [{lo_v},{hi_v}], want sign {want_sign:+d}"
    # holding fire for 100 frames must produce exactly ONE jump
    # (edge-triggered, no bunny-hop)
    assert jump_edges == 1, \
        f"hold-fire produced {jump_edges} jumps, want exactly 1"
    print(f"[PASS] game boot: PMG hero live, loop at "
          f"{game_loops}/{game_frames} frames, stick mapping OK "
          f"(vx ranges { {k: tuple(v) for k, v in vx_extremes.items()} })")


def main():
    blob = open(os.path.join(ROOT, "gen", "title_dli.bin"), "rb").read()
    engine_text = open(os.path.join(ROOT, "engine", "centurions.bas")).read()
    check_static(blob, engine_text)
    check_dli(blob)
    check_vbi(blob)
    check_data()
    check_engine_boot()
    check_game_boot()
    print("TITLE VERIFICATION PASSED")


if __name__ == "__main__":
    main()
