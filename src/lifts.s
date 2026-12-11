; lifts.s - the lifts as character graphics (v61, Josh: off the sprites,
; and off PF3, so the shield's yellow leaves them be). Included at the end
; of citadel.s; runs from RAM (RAMCODE); both routines run in the VBI.
;
; Each lift is a slab 16 px wide (4 cells), 4 lines tall, in the room's
; machinery grey (PF2), in fixed glyphs (make_assets.py: LIFT_CODE) by its
; top's line in its cell: the 4 cells of the row its top is in, and those
; of the row below when it reaches into it (its top 5-7 lines into a
; cell); its pipe (the middle two cells) below it in the same glyphs, the
; rest of the pipe VPipe's, as before. A line at a time, as the lift's
; position (vy0, vy1: the main loop's, a frame behind) moves.

.export LIFTG, P3MEM, vy0, lift_code, l_x, lo_r, pipe_code_l, pipe_code_r, s_on, vr0, vr1, vrow, vrend, lo_sp

.segment "RAMCODE"

lo_r:   .byte $FF, $FF      ; each lift's top row last drawn ($FF: none)
lo_sp:  .byte 0, 0          ; ...and whether the row below too
lo_off: .byte 0, 0          ; its top's line in its cell
vk2:    .res 1              ; (the lift being done)
vlc:    .res 1              ; its left column
vrow:   .res 1
vr0:    .res 1              ; its top's row
vr1:    .res 1              ; the row below, if it reaches in ($FF: not)
vcode:  .res 1              ; its glyphs (the first)
vtop2:  .res 1              ; where its pipe starts
vrend:  .res 1              ; the last row to do

; LiftsReset (each room set up): nothing drawn yet
LiftsReset:
        lda #$FF
        sta lo_r
        sta lo_r + 1
        rts

; VLifts (VBI): each lift and its pipe, row by row (1-21), each cell
; written once a frame, finished - its final code (a first try put the
; old cells back, then drew the pipe, then the lift: a row the beam was
; showing meanwhile came out empty). In the lift's row(s): its glyphs
; (lift_code, by its top's line in its cell; the row below too when it
; reaches into it: lines 5-7). Elsewhere: the pipe's middle two cells by
; how far down the cell the pipe starts (from the lift's top + 4); the
; outer two the room's own where the lift was last frame.
VLifts: lda xfer                        ; a room being drawn (or redrawn):
        beq @k0                         ; all of each lift's rows again once
        lda #$FF                        ; it's done (Transfer's copy of the
        sta lo_r                        ; map wipes the shafts - v61 fix)
        sta lo_r + 1
@k0:    ldx #0
@k:     cpx nlifts
        bcc @go
        rts
@go:    stx vk2
        lda l_x,x
        lsr
        lsr
        sta vlc
        lda vy0,x
        sta vtop2
        lsr
        lsr
        lsr
        sta vr0
        lda vy0,x
        and #7
        tay
        lda lift_code,y
        sta vcode
        lda #$FF                        ; the row below: if it reaches in
        cpy #5
        bcc @ns
        lda vr0
        clc
        adc #1
@ns:    sta vr1
        lda vtop2                       ; the pipe from top + 4
        clc
        adc #4
        sta vtop2
        lda #1                          ; the rows that can have changed: where
        sta vrow                        ; it is and was, and 2 below (moving a
        lda #21                         ; line a frame) - all of them, the
        sta vrend                       ; first time in a room
        ldx vk2
        lda lo_r,x
        bmi @row
        cmp vr0                         ; from the higher of the two
        bcc @lo
        lda vr0
@lo:    sta vrow
        lda lo_r,x                      ; to the lower + 2
        cmp vr0
        bcs @hi
        lda vr0
@hi:    clc
        adc #2
        cmp #21
        bcc @he
        lda #21
@he:    sta vrend
        lda vrow
        bne @r1
        inc vrow                        ; (from row 1)
@r1:    cmp #22
        bcc @row
        jmp @dn                         ; (at the floor: its row only, below)
@row:   ldy vrow
        lda rowlo,y
        sta vdst
        clc
        adc rmoff
        sta vptr
        lda rowhi,y
        sta vdst + 1
        adc rmoff + 1
        sta vptr + 1
        cpy vr0
        bne @n0
        lda vcode
        jsr LPut
        jmp @next
@n0:    cpy vr1
        bne @n1
        lda vcode
        clc
        adc #4
        jsr LPut
        jmp @next
@n1:    tya                             ; the pipe: fill = row * 8 + 8 - start
        asl
        asl
        asl
        clc
        adc #8
        sec
        sbc vtop2
        bcs @pos
        lda #0
        beq @hv
@pos:   cmp #9
        bcc @hv
        lda #8
@hv:    tax
        ldy vlc
        iny
        lda pipe_code_l,x
        sta (vdst),y
        iny
        lda pipe_code_r,x
        sta (vdst),y
        ldx vk2                         ; the outer two: the room's own, where
        lda vrow                        ; the lift was
        cmp lo_r,x
        beq @rs
        lda lo_sp,x
        beq @next
        lda lo_r,x
        clc
        adc #1
        cmp vrow
        bne @next
@rs:    ldy vlc
        lda (vptr),y
        sta (vdst),y
        iny
        iny
        iny
        lda (vptr),y
        sta (vdst),y
@next:  inc vrow
        lda vrend
        cmp vrow
        bcc @dn
        jmp @row
@dn:
        ldy #22                         ; the floor's row: a lift at the bottom
        lda rowlo + 22                  ; (its top level with the floor's)
        sta vdst
        clc
        adc rmoff
        sta vptr
        lda rowhi + 22
        sta vdst + 1
        adc rmoff + 1
        sta vptr + 1
        ldx vk2
        lda vr0
        cmp #22
        bne @nb
        lda #LIFT_FLOOR
        jsr LPut
        jmp @sv
@nb:    lda lo_r,x                      ; (it was: the floor back)
        cmp #22
        bne @sv
        ldy vlc
        ldx #4
@fb:    lda (vptr),y
        sta (vdst),y
        iny
        dex
        bne @fb
@sv:    ldx vk2                         ; where it is now
        lda vr0
        sta lo_r,x
        lda #0
        ldy vr1
        bmi @s0
        lda #1
@s0:    sta lo_sp,x
        inx
        jmp @k

; LPut: A = the first of 4 glyphs: in cells vlc.. of the row at vdst
LPut:   ldy vlc
        sta (vdst),y
        iny
        clc
        adc #1
        sta (vdst),y
        iny
        adc #1
        sta (vdst),y
        iny
        adc #1
        sta (vdst),y
        rts
