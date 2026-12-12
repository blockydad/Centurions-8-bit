; shots.s - the hero's shots (v63, Josh: two on screen at once).
;
; Two slots: s_on, s_x, s_y, s_dir (missile 0) and s2_on, s2_x, s2_y,
; s2_dir (missile 1), the same distance apart (SK2), so the code below
; works on either with X = sk = 0 or SK2. Moved here from the fixed bank
; (ShotStep, ShotHits, ShootUp, ShootOut), which is full.
;
; The second slot is missile 1, which the shield's outline uses too: it
; isn't offered while a shield dissolves round him (shd), and the VBI
; doesn't draw it while the shield shows (shv).
; tools/citadel/physics_model.py mirrors all of it (_shots, _shot_free).

.segment "RAMCODE"

; ShotFree: Z set (A = 0) if a shot can go, and sk = its slot - the first
; if it's free, else the second unless a shield dissolves round him
ShotFree:
        jsr Jammed                      ; (v65: a jammer room - none; v66:
        bne @n                          ;  till its shield goes, jam.s)
        ldx #0
        lda s_on
        beq @y
        ldx #SK2
        lda s2_on
        bne @n
        lda shd
        bne @n
@y:     stx sk
        lda #0
        rts
@n:     lda #1
        rts

; ShotStep: the hero's shots fly - the first, then the second; each can
; hit the drone (or bounce off the sentry)
ShotStep:
        lda #0
        sta sk
        jsr Shot1
        lda #SK2
        sta sk
Shot1:  ldx sk
        lda s_on,x
        bne @on
        rts
@on:    lda s_dir,x                     ; (3, 4: diagonal; $FF is left)
        cmp #3
        beq @dg
        cmp #4
        bne @nd
@dg:    lda s_y,x                       ; diagonal: up 2...
        sec
        sbc #DIAG_V
        sta s_y,x
        cmp #192
        bcc @dx
        jmp @soff                       ; off the top
@dx:    lda s_dir,x                     ; ...and 2 across
        cmp #3
        bne @dl
        lda s_x,x
        clc
        adc #DIAG_V
        jmp @sm
@dl:    lda s_x,x
        sec
        sbc #DIAG_V
        jmp @sm
@nd:    cmp #2
        bne @sh
        lda s_y,x                       ; up
        sec
        sbc #SHOT_V
        sta s_y,x
        cmp #192
        bcc @sp
        jmp @soff                       ; off the top
@sh:    lda s_dir,x
        bmi @sl
        lda s_x,x
        clc
        adc #SHOT_V
        jmp @sm
@sl:    lda s_x,x
        sec
        sbc #SHOT_V
@sm:    sta s_x,x
        cmp #159
        bcc @sp
        jmp @soff                       ; off the screen (either side)
@sp:    lda s_x,x
        lsr
        lsr
        sta col
        jsr MachHit                     ; (v66: the jammer - jam.s)
        beq @mh
        jmp @soff
@mh:    ldx sk
        lda s_y,x
        jsr Probe
        beq @pc
        jmp @soff                       ; hit something solid
@pc:
        lda sn_on                       ; the sentry: armoured, it bounces off
        beq @nsn
        ldx sk
        lda s_x,x
        sta h_x0
        clc
        adc #1
        sta h_x1
        lda s_y,x
        sta h_y0
        ldy #1
        lda s_dir,x
        cmp #1
        beq @hb
        cmp #$FF
        beq @hb
        ldy #3
@hb:    tya
        clc
        adc s_y,x
        sta h_y1
        jsr SnHit
        beq @nsn
        SFX "CLANK"
        jmp @soff
@nsn:   jsr ShotHits
        beq @done
        dec d_hp                        ; hit the drone
        lda #FLASH_FR
        sta d_flash
        lda d_hp
        beq @kill
        SFX "WHAA"
        jmp @soff
@kill:  SFX "BOOM"
        lda #BOOM_FR                    ; destroyed: the room is done; the
        sta d_boom                      ; door's barrier goes DOOR_DELAY later
        lda #0                          ; (Josh, v25: so the explosion doesn't
        sta e_on                        ; drown its sound, and there's time
        ldx room                        ; to look over and see it go)
        lda #1
        sta rsolved,x
        lda #CH_DRONE                   ; (v68: a drone room: done)
        jsr ChalDone
        lda #DOOR_DELAY
        sta bar_d
@soff:  ldx sk
        lda #0
        sta s_on,x
@done:  rts

; ShotHits: A = 1 if shot sk (s_x..+1, s_y..+1, or +3 going up) overlaps
; the living drone (d_x..+7, d_y..+7)
ShotHits:
        lda d_hp
        beq @no
        ldx sk
        lda s_x,x
        clc
        adc #1
        cmp d_x
        bcc @no
        lda d_x
        clc
        adc #7
        cmp s_x,x
        bcc @no
        lda s_dir,x                     ; shot's bottom (4 lines up or diagonal;
        cmp #1                          ; sideways 1 / $FF: 2 lines)
        beq @s1
        cmp #$FF
        beq @s1
        lda #3
        bne @s2
@s1:    lda #1
@s2:    clc
        adc s_y,x
        cmp d_y
        bcc @no
        lda d_y
        clc
        adc #7
        cmp s_y,x
        bcc @no
        lda #1
        rts
@no:    lda #0
        rts

; ShootUp (into slot sk, ShotFree): a shot straight up from the raised
; hand - or, with the stick pushed up-left / up-right, diagonally from the
; fist up by his face (Josh, after v29). The arm stays raised while fire
; is held.
ShootUp:
        SFX "PEW"
        lda #0
        sta pend
        ldx sk
        lda #1
        sta s_on,x
        lda #SHOOT_POSE
        sta shoot_t
        lda rawdir
        bne @dg
        lda #3                          ; ---- straight up ----
        sta aiming
        lda #2
        sta s_dir,x
        lda #1
        sta shoot_up
        lda py
        sec
        sbc #4
        sta s_y,x
        lda px
        ldy facing
        bne @fu
        clc
        adc #6
@fu:    sta s_x,x
        rts
@dg:    lda #4                          ; ---- diagonally ----
        sta aiming
        lda #2
        sta shoot_up
        lda py
        sta s_y,x
        lda rawdir
        bmi @dl
        lda #0
        sta facing
        lda #3
        sta s_dir,x
        lda px
        clc
        adc #10
        sta s_x,x
        rts
@dl:    lda #1
        sta facing
        lda #4
        sta s_dir,x
        lda px
        sec
        sbc #4
        sta s_x,x
        rts

; ShootOut (into slot sk, ShotFree): a shot out of the fist of the
; outstretched arm, the way he faces
ShootOut:
        SFX "PEW"
        ldx sk
        lda #1
        sta s_on,x
        lda #SHOOT_POSE
        sta shoot_t
        lda #0
        sta shoot_up
        lda facing
        bne @fl
        lda #1
        sta s_dir,x
        lda px
        clc
        adc #10
        jmp @fx
@fl:    lda #$FF
        sta s_dir,x
        lda px
        sec
        sbc #4
@fx:    sta s_x,x
        lda ducking                     ; fist height: lower when squatting
        beq @fs
        lda #14
        bne @fy
@fs:    lda #7
@fy:    clc
        adc py
        sta s_y,x
        rts

; VShot2 (VBI, after VShots): missile 1 = the second shot, drawn like the
; first (a 4 px streak sideways, 2 lines; 2 px x 4 lines up; a slanted
; 4 x 4 diagonally) - not while the shield shows (it has M1). Then the
; missiles' widths: M0 and M1 double sideways and diagonal, normal up.
VShot2:
        lda o2_on                       ; erase where it was (4 lines)
        beq @e
        lda o2_y
        clc
        adc #VOFF
        tax
        ldy #4
@es:    lda MMEM,x
        and #$F3
        sta MMEM,x
        inx
        dey
        bne @es
@e:     lda #0
        sta o2_on
        lda s2_on
        beq @sz
        lda shv                         ; (the shield's outline has M1)
        bne @sz
        lda #1
        sta o2_on
        lda s2_x
        clc
        adc #48
        sta HPOSM1
        lda s2_y
        sta o2_y
        clc
        adc #VOFF
        tax
        lda s2_dir
        cmp #3
        bcc @nd
        cmp #5
        bcs @nd
        sec                             ; diagonal: leaning the way it flies
        sbc #3
        asl
        asl
        tay
@dg:    lda MMEM,x
        and #$F3
        ora dg_m1,y
        sta MMEM,x
        inx
        iny
        tya
        and #3
        bne @dg
        beq @sz
@nd:    ldy #2
        cmp #2
        bne @ds
        ldy #4
@ds:    lda MMEM,x
        ora #$0C
        sta MMEM,x
        inx
        dey
        bne @ds
@sz:    ldy #$00                        ; the widths
        lda s2_dir
        cmp #2
        beq @n1
        ldy #$04
@n1:    sty vsz
        ldy #$00
        lda s_dir
        cmp #2
        beq @n0
        ldy #$01
@n0:    tya
        ora vsz
        ldx room                        ; (v66: a jammer's charge, missile 3:
        ldy rm_jam,x                    ;  double width)
        beq @nz
        ora #$40
@nz:    sta SIZEM
        rts

dg_m1:  .byte $04, $04, $08, $08, $08, $08, $04, $04   ; (dg_m0, for M1)
