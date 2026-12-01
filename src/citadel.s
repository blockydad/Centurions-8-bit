; Terror Citadel test room: Jake walks, jumps and handles ledges.
; Standard 16 KB cartridge ($8000-$BFFF) for now; banking comes later.
;
; One coordinate system for everything (CLAUDE.md):
;   px  0..159  ANTIC mode-4 pixels (1 color clock each); HPOS = 48 + px
;   py  0..191  scanlines from the top of the playfield;
;               player memory row = VOFF + py
;   room cell (col, row) = (x / 4, y / 8)
; Jake's sprite is 8 x 20 at (px, py); his collision box is the 6 x 20
; area x = px+1 .. px+6, y = py .. py+19.

.include "hw.inc"

SCREEN  = $2000             ; 40 x 24 room characters (960 bytes)
TEXT    = SCREEN + 960      ; 40-character text line under the room
PMG     = $3000             ; player/missile area (2 KB aligned)
P0MEM   = PMG + $400        ; single-line players: P0 $3400, P1 $3500, P2 $3600
VOFF    = 32                ; player memory row of the first playfield line

; ---- movement tuning (8.8 fixed point, pixels per frame at 60 fps) -------
WALK_MAX     = $0140        ; 1.25 px/frame top walking speed
NEG_WALK_MAX = $10000 - WALK_MAX
GROUND_ACCEL = $28          ; reach top speed in 8 frames
GROUND_DECEL = $40          ; stop within 5 frames when the stick is released
AIR_ACCEL    = $18          ; steering in the air: weaker than on the ground
AIR_DECEL    = $08          ; slight air drag
JUMP_V       = $10000 - $0300   ; launch speed -3.0 px/frame (~29 px full jump)
G_HOLD       = $26          ; gravity while rising with the stick held up
G_RELEASE    = $70          ; gravity while rising after up is released (short hop)
G_FALL       = $50          ; gravity while falling: heavier than rising (no float)
MAX_FALL     = $0400        ; terminal fall speed 4 px/frame (< 8 px tile)
COYOTE_FR    = 5            ; frames after leaving a ledge when a jump still works
JBUF_FR      = 6            ; frames a jump press is remembered before landing
; SPAWN_X / SPAWN_Y come from tools/citadel/rooms.py via citadel_assets.inc

.segment "ZEROPAGE"
px_f:       .res 1          ; x fraction
px:         .res 1          ; x pixel
py_f:       .res 1
py:         .res 1
vx_l:       .res 1          ; x velocity, signed 8.8
vx_h:       .res 1
vy_l:       .res 1          ; y velocity, signed 8.8 (+ = down)
vy_h:       .res 1
grounded:   .res 1
coyote:     .res 1
jbuf:       .res 1
held:       .res 1          ; stick held up this frame (jump)
prev_up:    .res 1
dir:        .res 1          ; stick: $FF left, 0 none, 1 right
facing:     .res 1          ; 0 right, 1 left
anim_t:     .res 1
anim_f:     .res 1          ; sprite frame 0..7
frames:     .res 2          ; physics steps run
vbi_done:   .res 1
old_py:     .res 1
acc:        .res 1
dec_:       .res 1
col:        .res 1
tmp:        .res 1
ptr:        .res 2
dst:        .res 2
vptr:       .res 2          ; VBI-only pointers
vdst:       .res 2
suit_i:     .res 1          ; suit-color picker: current candidate
prev_fire:  .res 1

.exportzp px_f, px, py_f, py, vx_l, vx_h, vy_l, vy_h, grounded, coyote, jbuf
.exportzp facing, anim_f, frames, held, prev_up, dir, suit_i

.segment "CHARSET"
charset:
.include "citadel_charset.inc"

.segment "DLIST"
dlist:
        .byte $70, $70, $70             ; 24 blank lines
        .byte $44, <SCREEN, >SCREEN     ; mode 4 + screen address
        .repeat 22
        .byte $04
        .endrepeat
        .byte $84                       ; last room line + display list interrupt
        .byte $42, <TEXT, >TEXT         ; text line (suit-color picker, test room)
        .byte $41, <dlist, >dlist       ; wait for vertical blank, restart

.segment "RODATA"
.include "citadel_assets.inc"

rowlo:  .repeat 32, I
        .if I < 24
        .byte <(SCREEN + I * 40)
        .else
        .byte <(SCREEN + 23 * 40)
        .endif
        .endrepeat
rowhi:  .repeat 32, I
        .if I < 24
        .byte >(SCREEN + I * 40)
        .else
        .byte >(SCREEN + 23 * 40)
        .endif
        .endrepeat
fr_lo:  .repeat 8, I
        .byte <(jake_frames + I * 60)
        .endrepeat
fr_hi:  .repeat 8, I
        .byte >(jake_frames + I * 60)
        .endrepeat
poff:   .byte 0, 20, 40

.segment "CODE"

; ---------------------------------------------------------------------------
start:
        cld
        lda #0
        ldx #$80
@zp:    sta $00,x
        inx
        bne @zp
        sta SDMCTL                      ; display off while setting up

        ; room map -> screen RAM (4 pages; the overrun past 960 is harmless)
        lda #<room_map
        sta ptr
        lda #>room_map
        sta ptr+1
        lda #<SCREEN
        sta dst
        lda #>SCREEN
        sta dst+1
        ldx #4
        ldy #0
@cp:    lda (ptr),y
        sta (dst),y
        iny
        bne @cp
        inc ptr+1
        inc dst+1
        dex
        bne @cp

        ; clear player/missile memory
        lda #<PMG
        sta dst
        lda #>PMG
        sta dst+1
        ldx #8
        lda #0
        tay
@pm:    sta (dst),y
        iny
        bne @pm
        inc dst+1
        dex
        bne @pm

        ldy #39                         ; text line under the room
@tx:    lda text_line,y
        sta TEXT,y
        dey
        bpl @tx
        jsr ShowSuit                    ; suit color 1 + its label

        lda #<dlist
        sta SDLSTL
        lda #>dlist
        sta SDLSTL+1
        lda #>charset
        sta CHBAS
        lda #COL_PF0
        sta COLOR0
        lda #COL_PF1
        sta COLOR1
        lda #COL_PF2
        sta COLOR2
        lda #COL_BAK
        sta COLOR4
        lda #COL_P1
        sta PCOLR1
        lda #COL_P2
        sta PCOLR2

        lda #>PMG
        sta PMBASE
        lda #0
        sta SIZEP0
        sta SIZEP1
        sta SIZEP2
        sta SIZEP3
        sta SIZEM
        lda #1                          ; players in front of the playfield
        sta GPRIOR
        lda #3                          ; players + missiles on
        sta GRACTL

        lda #SPAWN_X
        sta px
        lda #SPAWN_Y
        sta py
        sta old_py

        lda #7                          ; deferred vertical blank -> Vbi
        ldx #>Vbi
        ldy #<Vbi
        jsr SETVBV
        lda #<Dli                       ; display list interrupt: font for the text line
        sta VDSLST
        lda #>Dli
        sta VDSLST+1
        lda #$C0                        ; enable DLI + vertical blank interrupts
        sta NMIEN
        lda #$3E                        ; normal playfield, single-line PMG, DL on
        sta SDMCTL

; ---------------------------------------------------------------------------
; Main loop: exactly one physics step per displayed frame.
Main:
        lda #0
        sta vbi_done
@wait:  lda vbi_done
        beq @wait
        jsr ReadInput
        jsr SuitPicker
        jsr Physics
        jsr Animate
        inc frames
        bne Main
        inc frames+1
        jmp Main

; ---------------------------------------------------------------------------
ReadInput:
        ldx #0
        lda STICK0
        and #$04
        bne @nl
        ldx #$FF                        ; left
@nl:    lda STICK0
        and #$08
        bne @nr
        ldx #1                          ; right
@nr:    stx dir
        ; Jump = stick up (straight up, up-left or up-right). The fire
        ; button stays free for shooting (Terror Citadel, design.md).
        lda STICK0                      ; bit 0 clear = up
        and #$01
        eor #$01
        sta held
        beq @np
        lda prev_up
        bne @np
        lda #JBUF_FR                    ; new push: remember it a few frames
        sta jbuf
@np:    lda held
        sta prev_up
        rts

; ---------------------------------------------------------------------------
Physics:
        ; ---- horizontal velocity ----
        lda grounded
        beq @air
        lda #GROUND_ACCEL
        sta acc
        lda #GROUND_DECEL
        sta dec_
        jmp @hv
@air:   lda #AIR_ACCEL
        sta acc
        lda #AIR_DECEL
        sta dec_
@hv:    lda dir
        beq @nodir
        bmi @left

        lda #0                          ; ---- stick right ----
        sta facing
        lda vx_h
        bpl @radd
        clc                             ; moving left: brake as well
        lda vx_l
        adc dec_
        sta vx_l
        lda vx_h
        adc #0
        sta vx_h
@radd:  clc
        lda vx_l
        adc acc
        sta vx_l
        lda vx_h
        adc #0
        sta vx_h
        bmi @hd1
        lda vx_l                        ; clamp to +WALK_MAX
        cmp #<WALK_MAX
        lda vx_h
        sbc #>WALK_MAX
        bcc @hd1
        lda #<WALK_MAX
        sta vx_l
        lda #>WALK_MAX
        sta vx_h
@hd1:   jmp @hdone

@left:  lda #1                          ; ---- stick left ----
        sta facing
        lda vx_h
        bmi @lsub
        ora vx_l
        beq @lsub
        sec                             ; moving right: brake as well
        lda vx_l
        sbc dec_
        sta vx_l
        lda vx_h
        sbc #0
        sta vx_h
@lsub:  sec
        lda vx_l
        sbc acc
        sta vx_l
        lda vx_h
        sbc #0
        sta vx_h
        bpl @hdone
        lda vx_l                        ; clamp to -WALK_MAX
        cmp #<NEG_WALK_MAX
        lda vx_h
        sbc #>NEG_WALK_MAX
        bcs @hdone
        lda #<NEG_WALK_MAX
        sta vx_l
        lda #>NEG_WALK_MAX
        sta vx_h
        jmp @hdone

@nodir: lda vx_h                        ; ---- no stick: slow to a stop ----
        bmi @neg
        ora vx_l
        beq @hdone
        sec
        lda vx_l
        sbc dec_
        sta vx_l
        lda vx_h
        sbc #0
        sta vx_h
        bpl @hdone
        lda #0
        sta vx_l
        sta vx_h
        jmp @hdone
@neg:   clc
        lda vx_l
        adc dec_
        sta vx_l
        lda vx_h
        adc #0
        sta vx_h
        bmi @hdone
        lda #0
        sta vx_l
        sta vx_h
@hdone:

        ; ---- jump (buffered press + coyote time) ----
        lda jbuf
        beq @nj
        lda grounded
        ora coyote
        beq @nj
        lda #<JUMP_V
        sta vy_l
        lda #>JUMP_V
        sta vy_h
        lda #0
        sta grounded
        sta coyote
        sta jbuf
@nj:    lda jbuf
        beq @nb
        dec jbuf
@nb:

        ; ---- gravity ----
        lda vy_h
        bpl @fall
        lda held
        beq @rel
        lda #G_HOLD
        bne @addg
@rel:   lda #G_RELEASE
        bne @addg
@fall:  lda #G_FALL
@addg:  clc
        adc vy_l
        sta vy_l
        lda vy_h
        adc #0
        sta vy_h
        bmi @gd
        lda vy_l                        ; clamp to MAX_FALL
        cmp #<MAX_FALL
        lda vy_h
        sbc #>MAX_FALL
        bcc @gd
        lda #<MAX_FALL
        sta vy_l
        lda #>MAX_FALL
        sta vy_h
@gd:

        ; ---- move horizontally, then resolve against walls ----
        clc
        lda px_f
        adc vx_l
        sta px_f
        lda px
        adc vx_h
        sta px
        lda vx_h
        ora vx_l
        beq @xd
        lda vx_h
        bmi @xl
        lda px                          ; moving right: leading edge px+6
        clc
        adc #6
        lsr
        lsr
        sta col
        jsr SideHit
        beq @xd
        lda col                         ; flush against the wall: px+6 = col*4-1
        asl
        asl
        sec
        sbc #7
        sta px
        lda #0
        sta vx_l
        sta vx_h
        lda #$FF                        ; pinned: pushing on never creeps a pixel
        sta px_f
        jmp @xd
@xl:    lda px                          ; moving left: leading edge px+1
        clc
        adc #1
        lsr
        lsr
        sta col
        jsr SideHit
        beq @xd
        lda col                         ; flush: px+1 = (col+1)*4
        asl
        asl
        clc
        adc #3
        sta px
@xstop: lda #0
        sta px_f
        sta vx_l
        sta vx_h
@xd:

        ; ---- move vertically, then land or bump the head ----
        clc
        lda py_f
        adc vy_l
        sta py_f
        lda py
        adc vy_h
        sta py
        lda vy_h
        bmi @up
        lda py                          ; feet: the line just below the box
        clc
        adc #20
        sta tmp
        jsr RowHit
        beq @inair
        lda tmp                         ; stand on the tile top
        and #$F8
        sec
        sbc #20
        sta py
        lda #0
        sta py_f
        sta vy_l
        sta vy_h
        lda #1
        sta grounded
        bne @yd
@inair: lda #0
        sta grounded
        beq @yd
@up:    lda #0
        sta grounded
        lda py                          ; head: top line of the box
        sta tmp
        jsr RowHit
        beq @yd
        lda tmp                         ; bump: top of box = tile bottom
        and #$F8
        clc
        adc #8
        sta py
        lda #0
        sta py_f
        sta vy_l
        sta vy_h
@yd:

        ; ---- coyote time ----
        lda grounded
        beq @nc
        lda #COYOTE_FR
        sta coyote
        rts
@nc:    lda coyote
        beq @cd
        dec coyote
@cd:    rts

; SideHit: is any cell in column 'col' solid along the box's height?
; Probes y = py, py+6, py+13, py+19 (never more than 7 px apart, so an
; 8 px tall tile can't slip between probes).  Out: A != 0 if solid.
SideHit:
        lda py
        jsr Probe
        bne @y
        lda py
        clc
        adc #6
        jsr Probe
        bne @y
        lda py
        clc
        adc #13
        jsr Probe
        bne @y
        lda py
        clc
        adc #19
        jsr Probe
@y:     rts

; RowHit: is the cell under either foot column solid at line 'tmp'?
; Columns of the box's left (px+1) and right (px+6) edges.
RowHit:
        lda px
        clc
        adc #1
        lsr
        lsr
        sta col
        lda tmp
        jsr Probe
        bne @y
        lda px
        clc
        adc #6
        lsr
        lsr
        sta col
        lda tmp
        jsr Probe
@y:     rts

; Probe: A = y line, col = column -> A = solidity (flags set)
Probe:
        lsr
        lsr
        lsr
        tax
        lda rowlo,x
        sta ptr
        lda rowhi,x
        sta ptr+1
        ldy col
        lda (ptr),y
        tay
        lda solid_tab,y
        rts

; ---------------------------------------------------------------------------
Animate:
        lda grounded
        bne @g
        lda #3                          ; in the air: jump pose
        bne @set
@g:     lda vx_h
        ora vx_l
        bne @walk
        sta anim_t                      ; standing still: idle
        beq @set
@walk:  inc anim_t
        lda anim_t
        lsr
        lsr
        lsr
        and #1
        clc
        adc #1                          ; walk1 / walk2, 8 frames each
@set:   ldx facing
        beq @r
        clc
        adc #4
@r:     sta anim_f
        rts

; ---------------------------------------------------------------------------
; Deferred vertical blank: draw Jake from the last completed physics step.
; Runs before the beam reaches the playfield, so the sprite never tears.
Vbi:
        lda px
        clc
        adc #48
        sta HPOSP0
        sta HPOSP1
        sta HPOSP2
        ldx #0
@pl:    lda old_py                      ; erase the old 20 rows
        clc
        adc #VOFF
        sta vdst
        txa
        clc
        adc #>P0MEM
        sta vdst+1
        ldy #19
        lda #0
@er:    sta (vdst),y
        dey
        bpl @er
        ldy anim_f                      ; source: frame + player plane
        lda fr_lo,y
        clc
        adc poff,x
        sta vptr
        lda fr_hi,y
        adc #0
        sta vptr+1
        lda py
        clc
        adc #VOFF
        sta vdst
        ldy #19
@dr:    lda (vptr),y
        sta (vdst),y
        dey
        bpl @dr
        inx
        cpx #3
        bne @pl
        lda py
        sta old_py
        lda #1
        sta vbi_done
        jmp XITVBV

; ---------------------------------------------------------------------------
; Temporary suit-color picker (test room only): each new press of fire moves
; Jake's main suit color to the next candidate and updates the text line.
; Fire is otherwise reserved for shooting; this goes once a color is chosen.
SuitPicker:
        lda STRIG0                      ; 0 = pressed
        eor #1
        ldx prev_fire
        sta prev_fire
        cmp #1
        bne @no
        cpx #0
        bne @no
        ldy suit_i
        iny
        cpy #NSUIT
        bcc @ok
        ldy #0
@ok:    sty suit_i
        jmp ShowSuit
@no:    rts

ShowSuit:
        ldy suit_i
        lda suit_colors,y
        sta PCOLR0
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hex_digits,x
        sta TEXT+TEXT_HEX
        pla
        and #$0F
        tax
        lda hex_digits,x
        sta TEXT+TEXT_HEX+1
        ldx suit_i
        inx
        lda hex_digits,x
        sta TEXT+TEXT_IDX
        rts

; Display list interrupt at the end of the room: the text line below uses
; the built-in Atari font. (The OS restores the room font every frame.)
Dli:    pha
        lda #$E0
        sta WSYNC
        sta CHBASE
        pla
        rti

init:   rts

.segment "CARTHDR"
        .word start                     ; run address
        .byte 0                         ; cartridge present
        .byte 4                         ; run the cartridge, no disk boot
        .word init                      ; init address
