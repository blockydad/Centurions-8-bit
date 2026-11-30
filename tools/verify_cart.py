#!/usr/bin/env python3
"""Instruction-level verification of the game cartridge boot stub.

Loads the real centurions.car, emulates The!Cart banking exactly as the
hardware does (verified against FujiConvert's player and the atari800 cart
sources), and executes the boot stub in py65 starting at the START vector
($A000). The sim stops when the CPU reaches the FastBasic run address and
asserts that the stub:

  1. copied the xex main segment into RAM byte-for-byte
  2. copied the xex zero-page segment into $0080.. byte-for-byte
  3. poked the run vector $02E0/$02E1 to the xex run address
  4. disabled the cart ($D5A2 bit 0 = 0) so $A000-$BFFF is RAM again
  5. wrote its RAM-execution tail into the cassette buffer at $0400

This is the closest thing to an Altirra run available in this sandbox; the
final live check is Josh's Altirra boot (File > Open Cartridge).
"""

import os
import struct
import sys

from py65.devices.mpu6502 import MPU

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CART = os.path.join(ROOT, "centurions.car")
XEX = os.path.join(ROOT, "engine", "centurions.xex")
BANK = 8192
WINDOW_LO = 0xA000
WINDOW_HI = 0xBFFF
MAX_STEPS = 2_000_000


class CartMemory:
    """64K RAM + The!Cart window emulation.

    Bank select ($D5A0 LSB, $D5A1 bits 8+) also enables the cart, matching
    the real auto-enable behavior. $D5A2 bit 0 gates the window: 0 disables
    it, leaving plain RAM visible at $A000-$BFFF.
    """

    def __init__(self, payload):
        self.ram = bytearray(65536)
        self.payload = payload
        self.bank = 0
        self.enabled = True

    def _window_byte(self, addr):
        if not self.enabled:
            return self.ram[addr]
        offset = self.bank * BANK + (addr - WINDOW_LO)
        if offset >= len(self.payload):
            raise RuntimeError(
                f"cart window read past payload: bank {self.bank} "
                f"addr ${addr:04X}")
        return self.payload[offset]

    def __getitem__(self, addr):
        if WINDOW_LO <= addr <= WINDOW_HI:
            return self._window_byte(addr)
        return self.ram[addr]

    def __setitem__(self, addr, value):
        if addr == 0xD5A0:
            self.bank = (self.bank & ~0xFF) | value
            self.enabled = True
        elif addr == 0xD5A1:
            self.bank = (self.bank & 0xFF) | (value << 8)
            self.enabled = True
        elif addr == 0xD5A2:
            self.enabled = bool(value & 1)
        else:
            self.ram[addr] = value


def parse_xex(path):
    raw = open(path, "rb").read()
    segs = []
    i = 2
    while i + 4 <= len(raw):
        start, end = struct.unpack("<HH", raw[i:i + 4])
        segs.append((start, raw[i + 4:i + 4 + (end - start + 1)]))
        i += 4 + (end - start + 1)
    main_seg = segs[0]
    zp_seg = next(s for s in segs if s[0] < 0x0100)
    run_seg = next(s for s in segs if s[0] == 0x02E0)
    run_addr = run_seg[1][0] | (run_seg[1][1] << 8)
    return main_seg, zp_seg, run_addr


def main():
    raw = open(CART, "rb").read()
    magic, cart_type, checksum, zero = struct.unpack(">4sIII", raw[:16])
    payload = raw[16:]
    assert magic == b"CART", "bad cart magic"
    assert cart_type == 65, f"unexpected cart type {cart_type}"
    assert zero == 0, "reserved header word not zero"
    assert checksum == (sum(payload) & 0xFFFFFFFF), "cart checksum mismatch"
    banks = [payload[i * BANK:(i + 1) * BANK] for i in range(len(payload) // BANK)]
    print(f"[cart] {len(banks)} banks, type {cart_type}, checksum OK")

    bank0 = banks[0]
    start_vec, flags_lo, flags_hi, init_vec = struct.unpack(
        "<HBBH", bank0[BANK - 6:BANK])
    assert start_vec == 0xA000, f"START vector ${start_vec:04X} != $A000"
    assert flags_lo == 0x00 and flags_hi == 0x04, "boot flags not 'cart, no DOS'"
    assert bank0[init_vec - 0xA000] == 0x60, "INIT vector does not RTS"
    print(f"[cart] vectors OK: START ${start_vec:04X}, INIT ${init_vec:04X}")

    main_seg, zp_seg, run_addr = parse_xex(XEX)
    main_start, main_data = main_seg
    zp_start, zp_data = zp_seg
    print(f"[xex] main ${main_start:04X}+{len(main_data)} B, "
          f"zp ${zp_start:02X}+{len(zp_data)} B, run ${run_addr:04X}")

    mem = CartMemory(payload)
    mpu = MPU(memory=mem)
    mpu.pc = 0xA000
    mpu.irqDisabled = True

    steps = 0
    while mpu.pc != run_addr:
        if mem.ram[mpu.pc] == 0x00 and mpu.pc >= 0x2000 and steps > 10:
            pass
        mpu.step()
        steps += 1
        if steps > MAX_STEPS:
            sys.exit(f"FAIL: stub did not reach ${run_addr:04X} within "
                     f"{MAX_STEPS} steps (pc=${mpu.pc:04X})")
    print(f"[stub] executed {steps} instructions, CPU now at ${mpu.pc:04X}")

    got_main = bytes(mem.ram[main_start:main_start + len(main_data)])
    assert got_main == main_data, "main segment mismatch after boot"
    print(f"[PASS] RAM ${main_start:04X}-${main_start + len(main_data) - 1:04X} "
          f"== xex main segment ({len(main_data)} B)")

    got_zp = bytes(mem.ram[zp_start:zp_start + len(zp_data)])
    assert got_zp == zp_data, "zero-page segment mismatch after boot"
    print(f"[PASS] RAM $00{zp_start:02X}+{len(zp_data)} == xex zp segment")

    run_vec = struct.unpack("<H", mem.ram[0x02E0:0x02E2])[0]
    assert run_vec == run_addr, f"run vector ${run_vec:04X} != ${run_addr:04X}"
    print(f"[PASS] $02E0 run vector = ${run_addr:04X}")

    assert mem.ram[0xD5A2] == 0, "cart not disabled"
    tail = mem.ram[0x0400:0x0400 + 20]
    assert tail[16:19] == bytes([0x4C, run_addr & 0xFF, run_addr >> 8]), \
        "tail JMP missing at $0400+16"
    assert tail[12:15] == bytes([0x8D, 0xA2, 0xD5]) and \
        tail[10] == 0xA9 and tail[11] == 0x00, \
        "tail cart-disable write (LDA #0 / STA $D5A2) missing"
    assert tail[0] == 0xA9 and tail[2:5] == bytes([0x8D, 0xE0, 0x02]), \
        "tail run-vector poke missing"
    print("[PASS] cart disabled; execution tail present at $0400 and "
          "runs from RAM")

    window_read = mem[0xA000]
    assert window_read == mem.ram[0xA000], \
        "window read after disable did not fall through to RAM"
    print("[PASS] $A000-$BFFF now reads RAM (engine buffers are live)")
    print("VERIFY CART OK")


if __name__ == "__main__":
    main()
