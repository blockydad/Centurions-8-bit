; jam.s - the jammer rooms (v65 first look; v66, Josh 2026-12-11: the
; machine is a mini-boss). In a room with rm_jam set (the jammer room,
; JAM_HALL; tools/citadel/rooms.py):
;   - the machine hangs from the ceiling at the top centre, solid - its
;     pole and its 3 x 3 box of background characters, yellow and
;     white-grey lamps blinking by turns (Jam: their glyphs rewritten);
;   - round it a thin yellow shield ('B' cells: solid while the room is
;     locked, as a barred door's barrier), its energy crawling (Jam);
;   - while locked, the heroes' guns are jammed (Jammed): fire gives a dud
;     and sets the lamps flashing fast; the arm still comes out (ArmOK);
;   - the room's other challenge done - its sentry knocked over - the
;     shield goes (JamUnlock: as a barred door's barrier, DOOR_DELAY
;     frames later, dissolving with the door's sound: JamShield), the
;     guns work, and the machine drops electric charges (MachStep: the
;     enemy shot / bomb, missile 3, zig-zagging: VCharge) till shot JM_HP
;     times (MachHit).
; The room shows its own copy of the character set (CHARRAM2, made at
; power-on): the machine's pole and shield in place of the lifts'.
; tools/citadel/physics_model.py mirrors the rules (jam, shield, charges,
; hits); the rest is graphics and sound.

.segment "CODE"             ; (v66: most in the fixed bank, the rest from RAM -
                            ;  neither has room for all of it)

JAM_SLOW = 16                   ; frames per blink
JAM_FLASH = 24                  ; after a dud: this long...
JAM_FAST = 2                    ; ...blinking this fast
HIT_FLASH = 12                  ; (hit: the lamps flash this long)

; Jammed: A = 1 (bne) if the heroes' guns are jammed here and now - a
; jammer room whose shield is still up
Jammed:
        ldx room
        lda rm_jam,x
        beq @x
        lda locked
        beq @x
        lda #1
@x:     rts

; ArmOK (Animate, fire held): Z set (beq) if the arm comes out - a shot
; can go, or the guns are jammed (Josh, after v65: the arm out makes the
; jam plainer)
ArmOK:
        jsr ShotFree
        beq @y
        jsr Jammed
        bne @y
        lda #1
        rts
@y:     lda #0
        rts

; JamDud (fire pressed, FireStep): jammed - the dud, and the machine's
; lamps flashing fast: its doing, plain to see
JamDud:
        jsr Jammed
        beq @x
        SFX "DUD"
        lda #JAM_FLASH
        sta j_fl
@x:     rts

; JamEnter (each room set up, HallEnter): the room's character set; in a
; jammer room the machine (unless destroyed) and its shield (unless the
; room's challenge is done: locked)
JamEnter:
        lda #0
        sta j_fl
        sta jm_hp
        ldx room
        lda rm_jam,x
        bne @j
        lda #>CHARRAM
        sta CHBAS
        rts
@j:     lda #>CHARRAM2
        sta CHBAS
        lda rjd,x
        bne @nd
        lda #JM_HP
        sta jm_hp
@nd:    lda rsolved,x
        bne @x
        lda #1
        sta locked
@x:     rts

; JamOpen (the room drawn, Transfer): its shield gone already - cleared
JamOpen:
        ldx room
        lda rm_jam,x
        beq @x
        lda locked
        bne @x
        lda #0
        jmp JamShield
@x:     rts

; JamUnlock (a sentry knocked over): in a jammer room the shield goes,
; DOOR_DELAY frames on (DoorStep: then unlocked, dissolving, the door's
; sound) - as a barred door's barrier when its drone is destroyed. (X kept.)
JamUnlock:
        ldy room
        lda rm_jam,y
        beq @x
        lda #DOOR_DELAY
        sta bar_d
@x:     rts

; JamShield (SetBarrier, in a jammer room; JamOpen): its shield's cells
; as A says - 29, 30, 31: thinner and thinner (the barrier's dissolve);
; 0: gone (the pole's cell: the pole alone)
JamShield:
        sta tmp
        ldx #JSH_N - 1
@c:     ldy jsh_r,x
        lda rowlo,y
        sta ptr
        lda rowhi,y
        sta ptr+1
        lda tmp
        beq @gone
        sec                             ; stage 1-3
        sbc #28
        ldy jsh_k,x
        cpy #8
        beq @px
        asl
        asl
        asl
        clc
        adc jsh_k,x
        adc #JSH
        ora #$80
        bne @put
@px:    clc
        adc #JPX
        ora #$80
        bne @put
@gone:  lda jsh_k,x
        cmp #8
        bne @air
        lda #JPOLE
        bne @put
@air:   lda #0
@put:   ldy jsh_c,x
        sta (ptr),y
        dex
        bpl @c
        rts

.segment "RAMCODE"

; Jam (each frame, Barrier): a jammer room's lamps - by turns (yellow,
; then white-grey), fast for a moment after a dud or a hit, dark once
; destroyed; its shield's energy crawling while it's up (sides up, top
; and bottom along: the characters' rows rotated, every 4 frames)
Jam:
        ldx room
        lda rm_jam,x
        bne @go
        rts
@go:    lda jm_hp
        beq @dark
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
        sta CHARRAM2 + JAM_Y * 8,y
        lda jam_off,y
        sta CHARRAM2 + JAM_W * 8,y
        dey
        bpl @y
        bmi @sh
@w:     ldy #7                          ; the other way round
@v:     lda jam_off,y
        sta CHARRAM2 + JAM_Y * 8,y
        lda jam_on,y
        sta CHARRAM2 + JAM_W * 8,y
        dey
        bpl @v
        bmi @sh
@dark:  ldy #7                          ; destroyed: both dark
@d:     lda jam_off,y
        sta CHARRAM2 + JAM_Y * 8,y
        sta CHARRAM2 + JAM_W * 8,y
        dey
        bpl @d
@sh:    lda locked                      ; ---- the shield's energy ----
        beq @x
        lda frames
        and #3
        bne @x
        ldx #0                          ; the sides: rows up (as the door)
@sd:    lda CHARRAM2 + JSH * 8,x
        pha
        ldy #0
@rr:    lda CHARRAM2 + JSH * 8 + 1,x
        sta CHARRAM2 + JSH * 8,x
        inx
        iny
        cpy #7
        bne @rr
        pla
        sta CHARRAM2 + JSH * 8,x
        inx
        cpx #16
        bne @sd
        ldx #15                         ; the top and bottom: along (2 bits)
@tb:    lda CHARRAM2 + (JSH + 2) * 8,x
        asl
        adc #0
        asl
        adc #0
        sta CHARRAM2 + (JSH + 2) * 8,x
        dex
        bpl @tb
@x:     rts

.segment "CODE"

; MachStep (each frame, Combat, after DroneStep): the machine, its shield
; gone and not destroyed, drops an electric charge (the enemy shot slot,
; falling CHG_V px a frame and drifting 1 px a frame the hero's way) when
; the last is gone and CHG_CD frames have passed
MachStep:
        ldx room
        lda rm_jam,x
        beq @x
        lda locked
        bne @x
        lda jm_hp
        beq @x
        lda dead
        bne @x
        lda e_cd
        beq @f
        dec e_cd
@x:     rts
@f:     lda e_on
        bne @x
        lda #1
        sta e_on
        lda #JM_FX
        sta e_x
        lda #JM_FY
        sta e_y
        lda #CHG_V
        sta e_vy
        ldy #0                          ; his way (his middle: px + 3)
        lda px
        clc
        adc #3
        cmp #JM_FX
        beq @v
        ldy #1
        bcs @v
        ldy #$FF
@v:     sty e_vx
        lda #CHG_CD
        sta e_cd
        SFX "SPARK"
        rts

; MachHit (ShotStep, each shot before it's checked against the room): A =
; 1 if shot sk hit the machine (its shield gone, not yet destroyed) - one
; shot fewer in it; the last destroys it (the room's jammer done: rjd)
MachHit:
        ldx room
        lda rm_jam,x
        beq @no
        lda locked
        bne @no
        lda jm_hp
        beq @no
        ldx sk
        lda s_x,x
        clc
        adc #1
        cmp #JM_X0
        bcc @no
        lda #JM_X1
        cmp s_x,x
        bcc @no
        ldy #1                          ; the shot's bottom (as ShotHits)
        lda s_dir,x
        cmp #1
        beq @b
        cmp #$FF
        beq @b
        ldy #3
@b:     tya
        clc
        adc s_y,x
        cmp #JM_Y0
        bcc @no
        lda #JM_Y1
        cmp s_y,x
        bcc @no
        lda #HIT_FLASH
        sta j_fl
        dec jm_hp
        beq @kill
        SFX "WHAA"
        lda #1
        rts
@kill:  SFX "BOOM"
        ldx room
        lda #1
        sta rjd,x
        lda #CH_JAMMER                  ; (v68: a jammer room: done)
        jsr ChalDone
        lda #1
        rts
@no:    lda #0
        rts

.segment "RAMCODE"

; JamKey (J, HallKey): all three heroes into the jammer room - or, from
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

; VCharge (VBI, VShots, in a jammer room): missile 3 = the machine's
; electric charge - 4 lines zig-zagging, the zig flipping every 2 frames
; (crackling), double width (VShot2)
VCharge:
        lda e_on
        sta ob_on
        beq @x
        lda e_x
        clc
        adc #48 - 1
        sta HPOSM3
        lda e_y
        sta ob_y
        clc
        adc #VOFF
        tax
        lda RTCLOK2
        and #2
        tay
        lda #4
        sta vty
@d:     lda MMEM,x
        ora zz_m3,y
        sta MMEM,x
        inx
        tya
        eor #1
        tay
        dec vty
        bne @d
@x:     jmp VShot2

zz_m3:  .byte $80, $40, $40, $80        ; (by turns: left-right, right-left)
