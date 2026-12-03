"""Wrap a raw cartridge image in the .car header Altirra and atari800 read.
Usage: make_car.py <in.rom> <out.car> <type>   (type 2 = standard 16 KB, 13 = XEGS 64 KB, 14 = XEGS 128 KB)"""
import struct, sys
data = open(sys.argv[1], "rb").read()
hdr = b"CART" + struct.pack(">II", int(sys.argv[3]), sum(data) & 0xFFFFFFFF) + b"\0" * 4
open(sys.argv[2], "wb").write(hdr + data)
