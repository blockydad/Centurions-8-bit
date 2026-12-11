; crumble.s - cracked plates breaking apart (v64, Josh: a break-apart when
; Max charges through a cracked wall; Jake's dive through cracked floor
; plates gets it too). On the screen only: the plates are open (rbroke)
; the moment they break, as before - the model needs nothing.
;
; Over CR_FR frames each row of the room's cracks goes through the three
; CRUMBLE glyphs (4 frames each) and is gone; each row 2 frames after the
; one above, so the wall comes down from the top.

.segment "RAMCODE"

CR_FR   = 24                    ; (6 rows: the last starts at 10, done at 22)
CR_STEP = 4                     ; frames per stage
CR_LAG  = 2                     ; frames between rows

; CrackBreak: the room's cracked plates start breaking (drawn this frame)
CrackBreak:
        lda #CR_FR
        sta cr_t
        ; (on into CrackAnim)

; CrackAnim (each frame): draw each crack row's stage; at the end, open
CrackAnim:
        lda cr_t
        bne @go
        rts
@go:    dec cr_t
        ldx room
        lda rm_crackn,x
        beq @end
        sta crk_n
        lda rm_cracks,x
        sta crk_r
        lda #0
        sta crk_k
@row:   lda #CR_FR - 1                  ; frames since the break...
        sec
        sbc cr_t
        sec
        sbc crk_k                       ; ...less this row's lag (2 per row)
        bcc @nx                         ; (not started: still cracked)
        sec
        sbc crk_k
        bcc @nx
        lsr                             ; stage = / CR_STEP
        lsr
        cmp #3
        bcc @st
        lda #0                          ; done: open
        beq @put
@st:    clc
        adc #CRUMBLE
@put:   sta crg
        ldx crk_r
        jsr CrackRow
@nx:    inc crk_r
        inc crk_k
        dec crk_n
        bne @row
@end:   lda cr_t
        bne @x
        ldx room                        ; the last frame: all open
        lda rm_crackn,x
        beq @x
        lda #0
        sta crg
        jsr OpenCracks
@x:     lda #0
        sta crg
        rts
