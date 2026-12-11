; testhall.s - the test hall (v59, Josh 2026-12-07): a room to judge the
; enemy tricks in Altirra and on the 800XL. Included at the end of
; citadel.s; runs from RAM (RAMCODE).
;
; T on the keyboard puts all three heroes in the test hall (T again: back
; to the game's start). In it:
;   - smooth enemies reusing player 3: the screen is cut into 3 bands (the
;     display list has a DLI on the row above each new band); each band has
;     its own player-3 position and colour, so player 3 shows a different
;     enemy on each floor. The middle band has two enemies that share
;     player 3 by turns, a frame each (flicker: 30 times a second each).
;   - coarse enemies: wall guns, character graphics in light grey (PF2 is
;     that grey in this room), firing bolts that move a cell at a time.
; For now they're only for the look: they do nothing to the heroes.
;
; The display list runs from RAM since v59 (dlram), so a room can have
; DLIs of its own; DliR, the DLI, sends the status line's on to Dli.

.export dlram, en_x, en_y, dl_hp, GUN, band_col, g_b

.segment "RAMCODE"

; The display list (copied from dlist; 3 x 8 blank lines, 24 rows of mode
; 4, 4 blank lines, the status line). Row r's instruction: dlram + 5 + r
; (r = 1..23). It mustn't cross a 1 KB boundary (ANTIC).
dlram:  .byte $70, $70, $70
        .byte $44, <SCREEN, >SCREEN
        .repeat 22
        .byte $04
        .endrepeat
        .byte $84
        .byte $30
        .byte $42, <STATUS, >STATUS
        .byte $41, <dlram, >dlram
dlram_end:
.assert (dlram & $FC00) = ((dlram_end - 1) & $FC00), error, "dlram crosses 1 KB"

; the test hall's state
gi:     .res 1              ; (the gun being done)
ty:     .res 1
g_t:    .res NGUNS          ; frames till each gun fires
g_f:    .res NGUNS          ; frames its muzzle still flashes
g_b:    .res NGUNS          ; its bolt's column ($FF: none)
g_s:    .res NGUNS          ; the screen code under its bolt
en_x:   .res NEN            ; each enemy's x, and which way it goes
en_d:   .res NEN
dl_hp:  .res 2              ; player 3's position in bands 1 and 2
vgi:    .res 1              ; (the VBI's own)
vty:    .res 1

; DliR: the DLI. Above the status line (VCOUNT < 100): the test hall's
; bands - player 3's position and colour for the band starting below;
; else the status line's (Dli).
DliR:   pha
        lda VCOUNT
        cmp #100
        bcs @st
        txa
        pha
        ldx #0
        lda VCOUNT
        cmp #DLV
        bcc @b
        inx
@b:     lda dl_hp,x
        sta WSYNC
        sta HPOSP3
        lda band_col + 1,x
        sta COLPM3
        pla
        tax
        pla
        rti
@st:    pla
        jmp Dli

; HallEnter (each room set up, Enter): PF2 the room's own; the display
; list's DLIs for the room (the test hall's bands; none elsewhere); the
; test hall's guns and enemies from the start.
HallEnter:
        ldx room
        lda rm_pf2,x
        sta COLOR2
        ldx #21                         ; rows 1..22: no DLI
@c:     lda dlram + 6,x
        and #$7F
        sta dlram + 6,x
        dex
        bpl @c
        lda room
        cmp #TEST_HALL
        bne @x
        lda #$84
        ldx band_dlrow
        sta dlram + 5,x
        ldx band_dlrow + 1
        sta dlram + 5,x
        ldx #NGUNS - 1
@g:     lda #$FF
        sta g_b,x
        lda #0
        sta g_f,x
        txa                             ; (staggered: 30, 70, 110 frames)
        asl
        asl
        asl
        sta ty
        asl
        asl
        adc ty
        adc #30
        sta g_t,x
        dex
        bpl @g
        ldx #NEN - 1
@e:     lda en_x0,x
        sta en_x,x
        lda #1
        sta en_d,x
        dex
        bpl @e
@x:     rts

; HallStep (each frame, Main; graphics only): the wall guns - each fires a
; bolt every 2 s (if its last one is gone), its muzzle flashing; bolts
; move a cell every 2 frames till they meet something solid.
HallStep:
        lda room
        cmp #TEST_HALL
        bne @x
        lda xfer
        bne @x
        ldx #NGUNS - 1
@g:     stx gi
        lda g_f,x                       ; the flash going
        beq @nf
        dec g_f,x
        bne @nf
        jsr GunCell
        lda #GUN
        jsr GunDir
        sta (sptr),y
        ldx gi
@nf:    lda frames                      ; its bolt
        and #1
        bne @nb
        lda g_b,x
        bmi @nb
        jsr BoltMove
        ldx gi
@nb:    dec g_t,x
        bne @n
        lda #120
        sta g_t,x
        lda g_b,x
        bpl @n                          ; (its last bolt still out)
        lda #8                          ; fire: the flash, a bolt
        sta g_f,x
        lda gun_col,x
        sta g_b,x
        jsr GunCell
        lda #GUN + 2
        jsr GunDir
        sta (sptr),y
        SFX "ESHOT"
        ldx gi
@n:     dex
        bpl @g
@x:     rts

; GunCell: gun gi's cell -> sptr / rptr its row, Y its column
GunCell:
        ldx gi
        lda gun_row,x
        jsr RowPtrs
        ldx gi
        ldy gun_col,x
        rts

; GunDir: A = a gun glyph (firing right) -> the one for gun gi's way
GunDir: ldx gi
        pha
        lda gun_dir,x
        bmi @l
        pla
        rts
@l:     pla
        clc
        adc #1
        rts

; BoltMove: gun gi's bolt a cell on, or gone if the next cell is solid
BoltMove:
        lda gun_row,x
        jsr RowPtrs
        ldx gi
        ldy g_b,x
        tya
        cmp gun_col,x
        beq @mv                         ; (still at the gun: nothing under it)
        lda g_s,x
        sta (sptr),y
@mv:    tya
        clc
        adc gun_dir,x
        tay
        cpy #40
        bcs @end
        lda (rptr),y
        sty ty
        tax
        lda solid_tab,x
        ldx gi
        ldy ty
        cmp #0
        bne @end
        lda (sptr),y
        sta g_s,x
        lda #GUN + 4
        sta (sptr),y
        tya
        sta g_b,x
        rts
@end:   lda #$FF
        sta g_b,x
        rts

; HallVbi (VBI, after the shots; rooms with fewer than 2 lifts): the test
; hall's smooth enemies - each moves a pixel a frame back and forth along
; its floor, its legs/fins moving; drawn in player 3, in its band; in a
; band of two, one a frame, by turns.
HallVbi:
        lda room
        cmp #TEST_HALL
        beq @go
        rts
@go:    ldx #NEN - 1
@m:     lda en_x,x
        clc
        adc en_d,x
        sta en_x,x
        cmp en_x1,x
        bcc @m1
        lda #$FF
        sta en_d,x
@m1:    lda en_x0,x
        cmp en_x,x
        bcc @m2
        lda #1
        sta en_d,x
@m2:    lda en_y,x                      ; its rows cleared
        clc
        adc #VOFF
        tay
        lda #0
        sta P3MEM,y
        sta P3MEM + 1,y
        sta P3MEM + 2,y
        sta P3MEM + 3,y
        sta P3MEM + 4,y
        sta P3MEM + 5,y
        sta P3MEM + 6,y
        sta P3MEM + 7,y
        dex
        bmi @md
        jmp @m
@md:
        ldx #NEN - 1
@d:     lda en_two,x                    ; shown this frame?
        beq @sh
        lda RTCLOK2
        and #1
        cmp en_sub,x
        bne @nx
@sh:    lda en_x,x                      ; its band's position
        clc
        adc #48
        ldy en_band,x
        beq @b0
        sta dl_hp - 1,y
        jmp @dr
@b0:    sta HPOSP3
        sta sv_hp3
@dr:    stx vgi
        lda RTCLOK2                     ; its picture: which of 2
        and #8
        clc
        adc en_shp,x
        sta vty
        lda en_y,x
        clc
        adc #VOFF
        tax
        ldy vty
        lda #8
        sta vty
@r:     lda en_img,y
        sta P3MEM,x
        inx
        iny
        dec vty
        bne @r
        ldx vgi
@nx:    dex
        bpl @d
        lda #0
        sta SIZEP3
        sta sv_sz3
        lda band_col
        sta COLPM3
        sta PCOLR3
@x:     rts

; HallKey (each frame, Status): T puts all three heroes in the test hall -
; or, from the test hall, back where the game starts them (Place)
HallKey:
        lda CH
        and #$3F
        cmp #$2D                        ; (T)
        bne @x
        lda #$FF
        sta CH
        ldx #2
        lda room
        cmp #TEST_HALL
        beq @back
@th:    lda th_lay,x
        sta hroom,x
        lda th_lay + 3,x
        sta hx0,x
        lda th_lay + 6,x
        sta hy0,x
        lda #0
        sta hface0,x
        dex
        bpl @th
        bmi @go
@back:  lda hero_r0,x
        sta hroom,x
        lda hero_x0,x
        sta hx0,x
        lda hero_y0,x
        sta hy0,x
        lda #0
        sta hface0,x
        dex
        bpl @back
@go:    lda #1
        sta warp
@x:     rts
