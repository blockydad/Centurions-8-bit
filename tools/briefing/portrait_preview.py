#!/usr/bin/env python3
# the briefing portrait as the cartridge draws it: bands, the frame's side
# missiles, the lips sprite (shut)
import sys; sys.path.insert(0,'tools/briefing')
import numpy as np, brief_assets as A, briefing_mockup as B
from PIL import Image
bl, lips = A.bands()
sets, band_set, screen, bl2, mouth, pg = A.build()
im = np.zeros((128, 80, 3), np.uint8)
for b,(regs,cells) in enumerate(bl):
    for c,(g,inv) in enumerate(cells):
        for r in range(8):
            for k in range(4):
                v=(g[r]>>(6-2*k))&3
                col=[0,regs[0],regs[1],regs[3] if inv else regs[2]][v]
                im[b*8+r, c*4+k] = B.rgb(col) if v else (0,0,0)
fr = B.rgb(A.FRAME)
im[8:120, 0:4] = fr; im[8:120, 76:80] = fr            # (missiles 2, 3)
mx, my, mw, mh = A.MOUTH
frame = mouth[2] if len(sys.argv) < 3 else mouth[0]
for r in range(mh):
    for k in range(8):
        if frame[r] & (0x80 >> k):
            im[8 + A.SHIFT + my + r, 4 + mx + k] = B.rgb(A.LIPS_COL)
Image.fromarray(im).resize((80*8,128*4),Image.NEAREST).save(sys.argv[1])
