#!/usr/bin/env python3
"""Build the game cartridge (The!Cart, type 65) from the compiled xex.

Cart layout, 8KB banks:
  bank 0            boot stub + Atari cart vectors
  banks 1..N        engine xex segments (main segment chunked, then zero-page)
  banks N+1..       theme audio banks copied verbatim from Josh's FujiConvert
                    cartridge (sample banks only; its player bank is dropped)

Header note: the CART format stores the type and checksum fields in MSB
(big-endian) order - the spec in atari800's DOC/cart.txt says so, and the
FujiConvert theme cartridge (type 65, MSB) is the working reference. Writing
them little-endian makes Altirra read type 0x41000000 and reject the image
with "No compatible mappers found".

Atari cartridge boot convention (verified against FujiConvert's player image
and the atari800 cartridge documentation):
  $BFFA-B  START vector - the OS jumps here when the cart's flags say
           "boot cartridge, no DOS" ($BFFD bit 2 set, $BFFC = 0 for 8K)
  $BFFE-F  INIT vector  - called by the OS first; must RTS

Boot stub job: copy the engine from cart banks into RAM, patch the FastBasic
run vector, disable the The!Cart window ($D5A2 bit 0 = 0 -> real RAM visible
at $A000-$BFFF, reversible: any write to $D5A0/$D5A1 re-enables), and jump
into the engine. The stub itself runs in two phases: the OS enters it inside
the bank-mapped window, where any bank-select write would swap the code under
the running CPU - so phase 1 first copies the stub to free RAM at $0600 and
continues there, and all bank writes then execute from RAM. The disable
write must also execute from RAM - the window vanishes under running code
otherwise - so the tail is copied to $0400 (cassette buffer, unused by the
engine) first.

The engine keeps its buffers at $A000-$BFFF; with the cart disabled those
are ordinary 64K-machine RAM, byte-identical to the xex build.

Verification: tools/verify_cart.py runs this stub instruction-level in py65
against the real cart file and asserts the RAM image matches the xex.
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

XEX = os.path.join(ROOT, "engine", "centurions.xex")
THEME_CAR = os.path.join(
    ROOT, "Centurions_theme pdm16_14_0 mono 31200Hz thecart pal.car")
OUT = os.path.join(ROOT, "centurions.car")

BANK = 8192
CART_TYPE_THECART_32M = 65
BANK_LO_REG = 0xD5A0
BANK_HI_REG = 0xD5A1
ENABLE_REG = 0xD5A2
TAIL_ADDR = 0x0400
TAIL_LEN = 20


def parse_xex(path):
    raw = open(path, "rb").read()
    if raw[:2] != b"\xff\xff":
        sys.exit("FAIL: not an xex file: " + path)
    segs = []
    i = 2
    while i + 4 <= len(raw):
        start, end = struct.unpack("<HH", raw[i:i + 4])
        n = end - start + 1
        segs.append((start, raw[i + 4:i + 4 + n]))
        i += 4 + n
    if len(segs) < 3:
        sys.exit("FAIL: expected main, zero-page and run-vector segments")
    if len(segs) > 3:
        sys.exit("FAIL: xex has " + str(len(segs)) + " segments; the boot stub\n"
                 "copies only main + zero-page and would drop: "
                 + ", ".join(f"${s:04X}" for s, _ in segs[3:]))
    main_seg = segs[0]
    zp_seg = next(((a, d) for a, d in segs if a < 0x0100), None)
    run_seg = next(((a, d) for a, d in segs if a == 0x02E0), None)
    if zp_seg is None or run_seg is None or len(run_seg[1]) != 2:
        sys.exit("FAIL: xex missing zero-page or run-vector segment")
    run_addr = run_seg[1][0] | (run_seg[1][1] << 8)
    return main_seg, zp_seg, run_addr


def emit_copy_chunk(dst_hi, bank, pages, tail_abs=None):
    """Copy `pages` full 256-byte pages from the cart window to page-aligned
    RAM at (dst_hi, page 0), advancing the dst page pointer. Optionally
    follows with an absolute-copy of the final partial run."""
    out = bytearray()
    out += bytes([0xA9, bank & 0xFF, 0x8D, BANK_LO_REG & 0xFF,
                  BANK_LO_REG >> 8])          # LDA #blo / STA $D5A0
    out += bytes([0xA9, (bank >> 8) & 0xFF, 0x8D, BANK_HI_REG & 0xFF,
                  BANK_HI_REG >> 8])          # LDA #bhi / STA $D5A1
    out += bytes([0xA9, 0xA0, 0x85, 0x81])    # LDA #$A0 / STA $81 (window
                                              # base: INC $81 walked it past
                                              # $BFFF after the previous bank)
    out += bytes([0xA9, dst_hi, 0x85, 0x83])  # LDA #dsthi / STA $83
    out += bytes([0xA2, pages])               # LDX #pages
    loop = bytes([0xB1, 0x80,                # c: LDA ($80),Y
                  0x91, 0x82,                #    STA ($82),Y
                  0xC8,                      #    INY
                  0xD0, 0xF9,                #    BNE c
                  0xE6, 0x81,                #    INC $81 (next source page)
                  0xE6, 0x83,                #    INC $83 (next dest page)
                  0xCA,                      #    DEX
                  0xD0, 0xF2])               #    BNE c (back to LDA)
    out += loop
    if tail_abs is not None:
        src_abs, dst_abs, count = tail_abs
        assert count < 256
        out += bytes([0xA2, 0x00])                          # LDX #0
        start = len(out)
        out += bytes([0xBD]) + struct.pack("<H", src_abs)   # c3: LDA src,X
        out += bytes([0x9D]) + struct.pack("<H", dst_abs)   #     STA dst,X
        out += bytes([0xE8])                                #     INX
        out += bytes([0xE0, count])                         #     CPX #count
        off = (start - (len(out) + 2)) & 0xFF               #     BNE c3
        out += bytes([0xD0, off])
    return out


def build_stub(main_seg, zp_seg, run_addr):
    main_start, main_data = main_seg
    zp_start, zp_data = zp_seg
    assert zp_start < 0x100, "zero-page segment outside page zero"
    if main_start + len(main_data) > 0xA000:
        sys.exit("FAIL: engine code reaches $A000-$BFFF; cart window conflict")
    if main_start < 0x2000:
        sys.exit("FAIL: engine code below $2000 would clobber zero-page stack")

    full_chunks = len(main_data) // BANK
    rem = len(main_data) % BANK

    P1_LEN = 17   # SEI LDX#0 LDA STA INX CPX BNE JMP (phase-1 self-copy)
    STUB_RAM = 0x0600

    body = bytearray()
    body += bytes([0xA9, 0x00, 0x85, 0x80])        # LDA #0 / STA $80
    body += bytes([0xA9, 0xA0, 0x85, 0x81])        # LDA #$A0 / STA $81
    body += bytes([0xA9, 0x00, 0x85, 0x82])        # LDA #0 / STA $82
    body += bytes([0xA0, 0x00])                    # LDY #0

    bank_no = 1
    off = 0
    for _ in range(full_chunks):
        body += emit_copy_chunk((main_start + off) >> 8, bank_no, 32)
        off += BANK
        bank_no += 1
    if rem:
        pages = rem // 256
        last = rem % 256
        dst_page_base = main_start + off
        tail_abs = None
        if last:
            tail_abs = (0xA000 + pages * 256, dst_page_base + pages * 256,
                        last)
        body += emit_copy_chunk(dst_page_base >> 8, bank_no, pages, tail_abs)
        bank_no += 1

    zp_bank = bank_no
    body += bytes([0xA9, zp_bank & 0xFF, 0x8D, BANK_LO_REG & 0xFF,
                   BANK_LO_REG >> 8])
    body += bytes([0xA9, (zp_bank >> 8) & 0xFF, 0x8D, BANK_HI_REG & 0xFF,
                   BANK_HI_REG >> 8])
    body += bytes([0xA2, len(zp_data) - 1])        # LDX #zp_len-1
    start = len(body)
    body += bytes([0xBD, 0x00, 0xA0])              # z: LDA $A000,X
    body += bytes([0x95, zp_start & 0xFF])         #     STA zp,X
    body += bytes([0xCA])                          #     DEX
    body += bytes([0x10, (start - (len(body) + 2)) & 0xFF])  # BPL z

    tail = bytearray(TAIL_LEN)
    t = bytearray()
    t += bytes([0xA9, run_addr & 0xFF, 0x8D, 0xE0, 0x02])
    t += bytes([0xA9, (run_addr >> 8) & 0xFF, 0x8D, 0xE1, 0x02])
    t += bytes([0xA9, 0x00, 0x8D, ENABLE_REG & 0xFF, ENABLE_REG >> 8])
    t += bytes([0x58])                             # CLI
    t += bytes([0x4C]) + struct.pack("<H", run_addr)
    assert len(t) <= TAIL_LEN, len(t)
    tail[:len(t)] = t

    body += bytes([0xA2, TAIL_LEN - 1])            # LDX #TAIL_LEN-1
    start = len(body)
    body += bytes([0xBD, 0x00, 0x00])              # t: LDA tail,X (patched)
    body += bytes([0x9D]) + struct.pack("<H", TAIL_ADDR)   #     STA $0400,X
    body += bytes([0xCA])                                 #     DEX
    body += bytes([0x10, (start - (len(body) + 2)) & 0xFF])  # BPL t
    body += bytes([0x4C]) + struct.pack("<H", TAIL_ADDR)     # JMP $0400
    tail_lda_operand = start + 1
    body += tail

    # Phase 1: the OS enters the stub inside the bank-mapped window, where
    # any $D5A0/$D5A1 write would instantly swap the code under the running
    # CPU. So the stub first copies itself to free RAM at $0600 and continues
    # there; every bank write then executes from RAM. Count-up + CPX (not
    # DEX/BPL, whose N flag breaks past 128) so the stub may exceed 128 B.
    total = P1_LEN + len(body)
    assert total <= 0xFF, "boot stub too large for one-page RAM copy"
    p1 = bytearray([0x78])                                     # SEI
    p1 += bytes([0xA2, 0x00])                                  # LDX #0
    p1 += bytes([0xBD, 0x00, 0xA0])                            # l: LDA $A000,X
    p1 += bytes([0x9D]) + struct.pack("<H", STUB_RAM)          #     STA $0600,X
    p1 += bytes([0xE8])                                        #     INX
    p1 += bytes([0xE0, total])                                 #     CPX #total
    p1 += bytes([0xD0, (3 - (len(p1) + 2)) & 0xFF])            #     BNE l
    p1 += bytes([0x4C]) + struct.pack("<H", STUB_RAM + P1_LEN)  # JMP body
    assert len(p1) == P1_LEN, f"phase-1 length {len(p1)} != P1_LEN {P1_LEN}"

    stub = p1 + body
    tail_addr = STUB_RAM + P1_LEN + (len(body) - TAIL_LEN)
    op = P1_LEN + tail_lda_operand
    stub[op:op + 2] = struct.pack("<H", tail_addr)

    stub += bytes([0x60])                          # INIT: RTS (window)
    init_rts_addr = 0xA000 + len(stub) - 1
    if len(stub) > BANK - 6:
        sys.exit("FAIL: boot stub outgrew bank 0")

    padded = bytearray(BANK)
    padded[:len(stub)] = stub
    # Atari cart vectors at $BFFA-$BFFF
    padded[BANK - 6:BANK - 4] = struct.pack("<H", 0xA000)   # START -> stub
    padded[BANK - 4] = 0x00                                 # 8K cart
    padded[BANK - 3] = 0x04                                 # boot cart, no DOS
    padded[BANK - 2:BANK] = struct.pack("<H", init_rts_addr)  # INIT -> RTS
    return bytes(padded), bank_no + 1


def build_cart():
    if not os.path.isfile(XEX):
        sys.exit("FAIL: " + XEX + " missing - compile the engine first")
    main_seg, zp_seg, run_addr = parse_xex(XEX)
    print(f"[xex] main ${main_seg[0]:04X}-${main_seg[0] + len(main_seg[1]) - 1:04X} "
          f"({len(main_seg[1])} B), zp ${zp_seg[0]:04X} ({len(zp_seg[1])} B), "
          f"run ${run_addr:04X}")

    stub_bank, engine_banks = build_stub(main_seg, zp_seg, run_addr)

    banks = [stub_bank]
    off = 0
    main_data = main_seg[1]
    for i in range(engine_banks - 2):
        chunk = main_data[i * BANK:(i + 1) * BANK]
        banks.append(chunk.ljust(BANK, b"\x00"))
    zp_data = zp_seg[1]
    banks.append(zp_data.ljust(BANK, b"\x00"))

    theme_note = "no theme cartridge found"
    if os.path.isfile(THEME_CAR):
        raw = open(THEME_CAR, "rb").read()
        if raw[:4] != b"CART":
            sys.exit("FAIL: theme .car has bad magic")
        src_banks = len(raw[16:]) // BANK
        audio = raw[16 + BANK:]          # drop the FujiConvert player bank
        for i in range(len(audio) // BANK):
            banks.append(audio[i * BANK:(i + 1) * BANK])
        theme_note = (f"{len(audio) // BANK} theme audio banks from "
                      f"{os.path.basename(THEME_CAR)}")

    payload = b"".join(banks)
    checksum = sum(payload) & 0xFFFFFFFF
    header = (b"CART" + struct.pack(">III", CART_TYPE_THECART_32M,
                                    checksum, 0))
    with open(OUT, "wb") as f:
        f.write(header + payload)
    print(f"[cart] bank 0 = boot stub, banks 1-{engine_banks - 2} = engine, "
          f"{theme_note}")
    print(f"[cart] {len(banks)} banks -> {OUT} ({len(payload)} bytes, "
          f"type {CART_TYPE_THECART_32M})")
    print("[cart] Altirra: File > Open Cartridge... > centurions.car "
          "(type auto-detected); boots straight into the game")
    print("[NOTE] verify with: python tools/verify_cart.py")


if __name__ == "__main__":
    build_cart()
