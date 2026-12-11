; jam.s - the jammer rooms (v65, Josh 2026-12-11; the first: the jammer
; hall, JAM_HALL). In a room with rm_jam set:
;   - the heroes' guns are jammed: ShotFree (shots.s) never offers a shot,
;     so no arm out and nothing fires; fire pressed gives a dud (JamDud) and
;     sets the machine's lights flashing fast for a moment. The melee
;     moves (dive, hop, charge, push) still work - they aren't the gun.
;   - the machine (background characters, make_assets.py JAM_*): its
;     yellow and white-grey lights blink by turns (Jam: their glyphs
;     rewritten in the character set).
;   - the status line's jam icon, red (Status, heroes.s).
;   - the two missiles the shots would use are free: two energy sparks
;     bounce round their boxes (VSparks, VBI) - for the look, like the
;     hall's other enemies for now.
; tools/citadel/physics_model.py mirrors the jam (_shot_free); the rest is
; graphics and sound.

.segment "RAMCODE"

JAM_SLOW = 16                   ; frames per blink
JAM_FLASH = 24                  ; after a dud: this long...
JAM_FAST = 2                    ; ...blinking this fast

j_fl:   .res 1                  ; frames left of the fast flashing (a dud)
sp_x:   .res 2                  ; the sparks: where...
sp_y:   .res 2
sp_dx:  .res 2                  ; ...and which way (+-2 across, +-1 up/down)
sp_dy:  .res 2
osp_on: .res 2                  ; VBI: drawn last frame (and where)
osp_y:  .res 2
vsk:    .res 1                  ; (VSparks: which)
vsm:    .res 1                  ; (its missile bits)

; Jam (each frame, HallStep): the machine's lights, by turns - yellow,
; then white-grey; fast for a moment after a dud
Jam:
        ldx room
        lda rm_jam,x
        beq @x
        lda frames
        ldx j_fl
        beq @slow
        dec j_fl
        and #JAM_FAST
        jmp @ph
@slow:  and #JAM_SLOW
@ph:    beq @w
        ldy #7                          ; yellow lit, white-grey dark
@y:     lda jam_on,y
        sta CHARRAM + JAM_Y * 8,y
        lda jam_off,y
        sta CHARRAM + JAM_W * 8,y
        dey
        bpl @y
@x:     rts
@w:     ldy #7                          ; the other way round
@v:     lda jam_off,y
        sta CHARRAM + JAM_Y * 8,y
        lda jam_on,y
        sta CHARRAM + JAM_W * 8,y
        dey
        bpl @v
        rts

; JamDud (fire pressed, FireStep): in a jammer room, the dud and the
; machine flashing - its doing, plain to see
JamDud:
        ldx room
        lda rm_jam,x
        beq @x
        SFX "DUD"
        lda #JAM_FLASH
        sta j_fl
@x:     rts

; JamKey (J, HallKey): all three heroes into the jammer hall - or, from
; it, back where the game starts them
JamKey:
        lda #$FF
        sta CH
        ldx #2
        lda room
        cmp #JAM_HALL
        beq @back
@in:    lda jh_lay,x
        sta hroom,x
        lda jh_lay + 3,x
        sta hx0,x
        lda jh_lay + 6,x
        sta hy0,x
        lda #0
        sta hface0,x
        dex
        bpl @in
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
        rts

; SparksEnter (each room set up, HallEnter): the sparks start at their
; boxes' corners - in a jammer room; elsewhere they're off (and erased)
SparksEnter:
        ldx #1
@e:     lda osp_on,x                    ; (any drawn: erased)
        beq @ne
        lda osp_y,x
        clc
        adc #VOFF
        tay
        lda #4
        sta ty
@er:    lda MMEM,y
        and sp_mask,x
        sta MMEM,y
        iny
        dec ty
        bne @er
        lda #0
        sta osp_on,x
@ne:    dex
        bpl @e
        ldx #1
@k:     lda sp_x0,x
        sta sp_x,x
        lda sp_y0,x
        sta sp_y,x
        lda #2
        sta sp_dx,x
        lda #1
        sta sp_dy,x
        dex
        bpl @k
        lda #0
        sta j_fl
        rts

; VSparks (VBI, HallVbi): each spark a step on, bouncing off its box's
; sides; drawn in missile 0 / 1 (4 lines, double width, crackling: two
; shapes by turns) - not while the shield shows (it uses the missiles);
; out of a jammer room, only erased
VSparks:
        ldx #1
@k:     stx vsk
        lda sp_mask,x
        sta vsm
        lda osp_on,x                    ; erase
        beq @ne
        lda osp_y,x
        clc
        adc #VOFF
        tay
        lda #4
        sta vty
@er:    lda MMEM,y
        and vsm
        sta MMEM,y
        iny
        dec vty
        bne @er
        ldx vsk
        lda #0
        sta osp_on,x
@ne:    ldy room
        lda rm_jam,y
        bne @mv
        jmp @nx
@mv:    lda sp_x,x                      ; move: across...
        clc
        adc sp_dx,x
        sta sp_x,x
        cmp sp_x1,x
        bcc @x1
        lda #$FE
        sta sp_dx,x
@x1:    lda sp_x0,x
        cmp sp_x,x
        bcc @x2
        lda #2
        sta sp_dx,x
@x2:    lda sp_y,x                      ; ...and up / down
        clc
        adc sp_dy,x
        sta sp_y,x
        cmp sp_y1,x
        bcc @y1
        lda #$FF
        sta sp_dy,x
@y1:    lda sp_y0,x
        cmp sp_y,x
        bcc @y2
        lda #1
        sta sp_dy,x
@y2:    lda shv                         ; (the shield has the missiles)
        beq @dw
        jmp @nx
@dw:
        lda sp_x,x                      ; draw
        clc
        adc #48
        cpx #0
        bne @h1
        sta HPOSM0
        beq @hd
@h1:    sta HPOSM1
@hd:    lda #1
        sta osp_on,x
        lda sp_y,x
        sta osp_y,x
        clc
        adc #VOFF
        tay
        lda RTCLOK2                     ; its shape: one of two, by turns
        and #4
        sta vty
        txa
        asl
        asl
        asl
        ora vty                         ; (sp_img + spark * 8 + shape * 4)
        tax
        lda #4
        sta vty
@dr:    lda MMEM,y
        and vsm
        ora sp_img,x
        sta MMEM,y
        iny
        inx
        dec vty
        bne @dr
@nx:    ldx vsk
        dex
        bmi @kd
        jmp @k
@kd:    ldy room
        lda rm_jam,y
        beq @r
        lda #$05                        ; (M0, M1 double width)
        sta SIZEM
@r:     rts

sp_mask: .byte $FC, $F3         ; (each spark's missile bits cleared)
sp_img:  .byte $01, $03, $03, $02, $02, $03, $03, $01   ; M0: two shapes
         .byte $04, $0C, $0C, $08, $08, $0C, $0C, $04   ; M1
