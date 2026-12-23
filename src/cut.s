; ---------------------------------------------------------------------------
; cut.s - the breach-and-hub cut scene (Josh, 2026-12-18/22; v78 after his
; notes on v77): the beam-in outside Dominion, Max breaking the hub's
; wall, the alarm and the countdown inside, the Centurions' words, and each
; one through his own door - one at a time, the door opening and shutting.
;
; Its code and tables live in bank 9 and run in RAM ($6900, where the
; briefing's screen was: CutGo copies them). The scenery - character sets
; and rows - stays in the cartridge for ANTIC: the outside in bank 8, the
; hub in bank 10. Every row of the picture has its own LMS, so a variant -
; the broken wall, a door's states - is a few rows' addresses changed.
; Built by tools/cutscene/cut_assets.py from the approved mock-ups, checked
; there against the hardware's rules.
;
; A DLI per character row sets its colours, font and its players' places
; and colours. Each Centurion is three layers - outline (P0), armour (P1),
; skin (P2) - and keeps his slot (Jake, Ace, Max); at different depths
; they share the players row by row. In the hub Max, 6 rows in front of
; Jake, uses P3 and the missiles (joined: a fifth player, in PF3's
; colour) and shares P2 for his skin.
;
; (v78) Everything that changes the picture's layout - a new shot, a
; variant, a hero moving up or down - happens just after the vertical
; blank, before the beam reaches the heroes; heroes are only drawn again
; when that changes, and only the rows they leave are cleared. CutVbi
; resets the DLI's row first (v77 reset it after a long copy: a DLI could
; come during the copy, and the whole frame's rows were one off - doubled
; heroes, scrambled captions, red over the text).
; ---------------------------------------------------------------------------

.segment "ZEROPAGE"
c_ptr:   .res 2             ; the shot
c_s0:    .res 2             ; (CutDraw) a frame; (CutShot) a caption, owners
c_p0:    .res 2             ; (CutDraw, CutBeams) player memory
c_p1:    .res 2
c_p2:    .res 2
; (the briefing's zero page, free while the cut scene runs)
c_nv1  = br_n0             ; (CutDli) the next row's three changing values
c_nv2  = br_n1
c_nv3  = br_n2
c_zx   = br_zx
c_zy   = br_zy
c_s1   = bptr                ; (CutVbi's copy; CutVariant)
c_src = c_s0
c_d0p = c_p0
c_d1p = c_p1
c_d2p = c_p2
c_d0 = c_p0
c_d1 = c_p1
c_d2 = c_p2

.segment "CODE"
.import __CUTCODE_LOAD__, __CUTCODE_RUN__, __CUTCODE_SIZE__
; CutGo (fixed bank): the cut scene. Copies its code to RAM (bank 9),
; shows it with bank 8 in, and comes back with bank 0 in. Expects the
; briefing's set-up: the game's VBI off, its shadows kept (BrExit after).
CutGo:
        lda #$40                        ; (no DLIs while banks swap)
        sta NMIEN
        lda #9
        sta CARTBANK
        lda #<__CUTCODE_LOAD__
        sta ptr
        lda #>__CUTCODE_LOAD__
        sta ptr+1
        lda #<__CUTCODE_RUN__
        sta dst
        lda #>__CUTCODE_RUN__
        sta dst+1
        ldx #>(__CUTCODE_SIZE__ + 255)
        jsr CopyPages
        lda #8
        sta CARTBANK
        jsr CutMain
        lda #0
        sta CARTBANK
        rts

.segment "CUTCODE"
.export c_pend, c_band, c_flags, c_ptr, c_scene, c_lamp, CutDli, t_s1, t_ch, c_shot, c_t, c_min, c_sec, c_ne, h_x, h_y, h_vis, c_dstate, CutMain

TIMER_COL = 7                           ; "MM:SS" in the 20-column line
HPOS0_CUT = 48
FONT_PAGE_CUT = $24
F_LAMPS = 1
F_TIMER = 2
F_GROW = 4
F_SHRINK = 8
F_FIVE = 16
; shot record: header, then three slots of 9
SH_SCENE = 0
SH_FRAMES = 1
SH_CAP = 2
SH_FLAGS = 3
SH_SOUND = 4
SH_FIVE = 5
SH_DOOR = 6
SH_DHERO = 7
SH_VAR = 8
SH_OWN = 9
SH_HEROES = 10

; (the captions and the countdown: ANTIC reads them - outside the copied
; block, and clear of a 4 KB boundary)
cut_timer  = $7F8C          ; the countdown's line (20)
cut_capbuf = $7FA0          ; the caption shown (80: two lines)

; variables (in RAM with the code)
c_band:  .byte 0            ; the row the DLI sets next
c_ne:    .byte 0            ; rows (entries) this display list has
c_pend:  .byte $FF          ; (CutVbi) a scene to take: 0 outside, 1 hub
c_pne:   .byte 0
c_shot:  .byte 0
c_t:     .byte 0            ; frames into the shot
c_flags: .byte 0
c_five:  .byte $FF          ; the slot on the fifth player ($FF: none)
c_scene: .byte $FF
c_door:  .byte $FF          ; this shot's door, and who goes through it
c_dhero: .byte $FF
c_dstate: .byte 0           ; its state shown (0 shut .. DOOR_STATES open)
c_snd:   .byte 0            ; frames left of the sound effect
c_sndk:  .byte 0
c_siren: .byte 0
c_sdir:  .byte 0
c_lamp:  .byte 0
c_tmr:   .byte 0            ; the countdown started
c_min:   .byte 0
c_sec:   .byte 0
c_sub:   .byte 0
c_redraw: .byte 0
c_hide:  .byte 0
c_tmp:   .byte 0
c_zx2:   .byte 0
c_row:   .byte 0
c_own01: .res 22            ; this shot's owners of P0/P1, P2 per row
c_own2:  .res 22
h_vis:   .res 3             ; the heroes, by slot: Jake, Ace, Max
h_van:   .res 3             ; (bit 7: gone once he's there)
h_x:     .res 3
h_y:     .res 3
h_fid:   .res 3
h_dx:    .res 3
h_xend:  .res 3
h_dy:    .res 3
h_yend:  .res 3
h_walk:  .res 3
h_dfid:  .res 3             ; the frame drawn ($FF: draw again)
h_dpl:   .res 3             ; where drawn: 0 P0-P2, 1 P3/missiles/P2
t_ch:    .res 23            ; per row: font, colours (CutCopy: nine of 23)
t_pf0:   .res 23
t_pf1:   .res 23
t_pf2:   .res 23
t_pf3:   .res 23
t_bak:   .res 23
t_s1:    .res 23            ; the registers changing into each row (0 CHBASE,
t_s2:    .res 23            ;  1-4 PF0-PF3, 5 BAK): the DLI's quick writes
t_s3:    .res 23
t_cm3:   .res 23            ; (v79) P3's colour per row (outside: the wall in the border)
t_q1l:   .res 23            ; (CutPrep) per row: the quick stores' addresses, values
t_q1h:   .res 23
t_q1v:   .res 23
t_q2l:   .res 23
t_q2h:   .res 23
t_q2v:   .res 23
t_q3l:   .res 23
t_q3h:   .res 23
t_q3v:   .res 23
t_hp0:   .res 23            ; per row: the players' places and colours
t_hp1:   .res 23
t_hp2:   .res 23
t_cm0:   .res 23
t_cm1:   .res 23
t_cm2:   .res 23

; ---------------------------------------------------------------------------
CutMain:
        lda #0
        ldx #3
@sz:    sta SIZEP0,x
        dex
        bpl @sz
        sta SIZEM
        sta AUDC1
        sta AUDC1+2
        sta c_shot
        sta c_tmr
        ldx #2
@hv:    sta h_vis,x
        dex
        bpl @hv
        lda #$FF
        sta c_scene
        sta c_pend
        sta c_five
        jsr CutClearPM
        lda #$36                        ; the countdown's red (PF0 on its line)
        sta COLOR0
        lda #0
        sta COLOR4
        lda #FONT_PAGE_CUT
        sta CHBAS
        lda #1
        sta GPRIOR
        ldx #19
        lda #0
@tb:    sta cut_timer,x
        dex
        bpl @tb
        lda #<CutDli
        sta VDSLST
        lda #>CutDli
        sta VDSLST+1
        lda #7
        ldx #>CutVbi
        ldy #<CutVbi
        jsr SETVBV
        jsr CutShot
        jsr CutFrame
        lda #$C0
        sta NMIEN
        jmp @in
@loop:  jsr CutFrame
        ldy #SH_FRAMES                  ; the shot over: the next, at once
        lda (c_ptr),y                   ;  after the vertical blank
        cmp c_t
        bne @in
        inc c_shot
        lda c_shot
        cmp #CUT_NSHOTS
        beq @end
        jsr CutShot
@in:    jsr CutDoor
        jsr CutHeroes
        jsr CutTables
        jsr CutBeams
        jsr CutSound
        jsr CutTimer
        jsr CutLamps
        jsr CutBig
        inc c_t
        jmp @loop
@end:   lda #$40
        sta NMIEN
        lda #0
        sta AUDC1
        sta AUDC1+2
        sta AUDC1+4
        ldx #7
@hp:    sta HPOSP0,x
        dex
        bpl @hp
        jsr CutClearPM
        lda #7
        ldx #>XITVBV
        ldy #<XITVBV
        jsr SETVBV
        rts

; CutFrame: wait for the next vertical blank
CutFrame:
        lda RTCLOK2
@w:     cmp RTCLOK2
        beq @w
        rts

CutClearPM:
        lda #0
        tax
@c:     sta MMEM,x
        sta P0MEM,x
        sta P0MEM + $100,x
        sta P0MEM + $200,x
        sta P0MEM + $300,x
        inx
        bne @c
        rts

; ---------------------------------------------------------------------------
; CutShot: shot c_shot begins - its scene, caption, sound, heroes, owners
CutShot:
        ldx c_shot
        lda cut_shot_lo,x
        sta c_ptr
        lda cut_shot_hi,x
        sta c_ptr+1
        ldy #SH_VAR                     ; a variant (the broken wall): first,
        lda (c_ptr),y                   ;  before the beam reaches it
        bmi @nv
        jsr CutVariant
@nv:
        lda c_flags                     ; the beams over: their last rows go
        and #(F_GROW | F_SHRINK)        ;  (the heroes are drawn this frame -
        beq @nb                         ;  only the beams' rows, quickly)
        ldy #SH_FLAGS
        lda (c_ptr),y
        and #(F_GROW | F_SHRINK)
        bne @nb
        lda #0                          ; (this frame no sprites - hidden at
        ldx #22                         ;  once, before the heroes are drawn:
@hz:    sta t_hp0,x                     ;  they appear on the next, whole)
        sta t_hp1,x
        sta t_hp2,x
        dex
        bpl @hz
        inc c_hide
        jsr CutBeamsOff
@nb:    ; a new scene: switched at the next vertical blank - wait for it, so
        ; no frame shows the new shot's heroes on the old scene
        ldy #SH_SCENE
        lda (c_ptr),y
        cmp c_scene
        beq @nsc
        sta c_scene
        jsr CutScene
@nsc:   lda #0                          ; (v81, Josh: a blip in the siren at
        sta c_t                         ;  each shot change - channel 1 was
        sta c_dstate                    ;  silenced here; CutSound does it, if
        sta AUDC1+4                     ;  neither siren nor beams goes on)
        ; heroes who leave, move to another row or change players: their
        ; old rows cleared (the rest are drawn over where they are)
        ldx #0
        ldy #SH_HEROES
@u:     lda h_vis,x
        beq @un
        lda (c_ptr),y                   ; (present in the new shot?)
        beq @und
        iny
        iny
        lda (c_ptr),y                   ; (the same row?)
        dey
        dey
        cmp h_y,x
        bne @und
        jsr CutWhere                    ; (the same players?)
        cmp h_dpl,x
        beq @un
@und:   jsr CutUndraw
@un:    tya
        clc
        adc #9
        tay
        inx
        cpx #3
        bne @u
        ldy #SH_FLAGS
        lda (c_ptr),y
        sta c_flags
        ldy #SH_FIVE
        lda (c_ptr),y
        sta c_five
        ldy #SH_DOOR
        lda (c_ptr),y
        sta c_door
        iny
        lda (c_ptr),y
        sta c_dhero
        ; the caption, into its buffer (or none)
        ldy #SH_CAP
        lda (c_ptr),y
        tax
        cpx #$FF
        bne @cap
        lda #0
        ldy #79
@clr:   sta cut_capbuf,y
        dey
        bpl @clr
        bmi @cdone
@cap:   lda c_scene                     ; outside: the big caption (ANTIC 7,
        bne @small                      ;  20 columns, its own colours)
        ldy #19
@bg:    lda cut_big,y
        sta cut_capbuf,y
        dey
        bpl @bg
        bmi @cdone
@small: lda cut_cap_lo,x
        sta c_s0
        lda cut_cap_hi,x
        sta c_s0+1
        ldy #79
@cp:    lda (c_s0),y
        sta cut_capbuf,y
        dey
        bpl @cp
@cdone: ldy #SH_SOUND
        lda (c_ptr),y
        sta c_sndk
        tax
        lda cut_snd_len,x
        sta c_snd
        lda #1                          ; five players: missiles join as one,
        ldx c_five                      ;  in PF3's colour
        bmi @g
        lda #$11
@g:     sta GPRIOR
        ; the owners, per row
        ldy #SH_OWN
        lda (c_ptr),y
        tax
        lda cut_own_lo,x
        sta c_s0
        lda cut_own_hi,x
        sta c_s0+1
        ldy #43
@o:     lda (c_s0),y
        sta c_own01,y
        dey
        bpl @o
        ; the heroes
        ldx #0
        ldy #SH_HEROES
@h:     lda (c_ptr),y
        and #1
        sta h_vis,x
        lda (c_ptr),y
        sta h_van,x
        iny
        lda (c_ptr),y
        sta h_x,x
        iny
        lda (c_ptr),y
        sta h_y,x
        iny
        lda (c_ptr),y
        sta h_fid,x
        iny
        lda (c_ptr),y
        sta h_dx,x
        iny
        lda (c_ptr),y
        sta h_xend,x
        iny
        lda (c_ptr),y
        sta h_dy,x
        iny
        lda (c_ptr),y
        sta h_yend,x
        iny
        lda (c_ptr),y
        sta h_walk,x
        iny
        lda #$FF
        sta h_dfid,x
        inx
        cpx #3
        bne @h
        inc c_redraw
        ldx c_five                      ; the fifth player's colour (P3: his outline)
        bmi @x
        lda cut_col_o,x
        sta PCOLR0+3
@x:     rts

; CutWhere: which players slot X uses in this shot -> A (0 P0-P2, 1 fifth)
CutWhere:
        sty c_tmp
        ldy #SH_FIVE
        txa
        cmp (c_ptr),y
        beq @f
        lda #0
        ldy c_tmp
        rts
@f:     lda #1
        ldy c_tmp
        rts

; CutVariant: variant A - its rows' addresses into the display list.
; (v82) Not while ANTIC fetches those rows' addresses (cut_var_w0-w1, in
; VCOUNT): each is two bytes, and Altirra showed a row fetched between
; the two writes as Jake's door opened - new low byte, old high byte,
; another part of the picture (a red line over the hub's floor).
CutVariant:
        tax
@w:     lda VCOUNT
        cmp cut_var_w0,x
        bcc @go
        cmp cut_var_w1,x
        bcc @w
@go:
        lda cut_var_lo,x
        sta c_s1
        lda cut_var_hi,x
        sta c_s1+1
        ldy #0
        lda (c_s1),y                    ; rows
        tax
        iny
@v:     lda (c_s1),y                    ; (the DL byte's address, its new value)
        sta c_s0
        iny
        lda (c_s1),y
        sta c_s0+1
        iny
        sty c_tmp
        lda (c_s1),y
        ldy #0
        sta (c_s0),y
        ldy c_tmp
        iny
        lda (c_s1),y
        ldy #1
        sta (c_s0),y
        ldy c_tmp
        iny
        iny
        dex
        bne @v
        rts

; ---------------------------------------------------------------------------
; CutDoor: a door shot - the door opens (DOOR_FRAMES a state), its hero
; goes through, it shuts with a thud
CutDoor:
        lda c_door
        bmi @x
        jsr CutHiss
        lda c_t
        cmp #3 * DOOR_FRAMES + 2
        bne @nv
        ldx c_dhero                     ; open: he steps through
        jsr CutUndraw
        lda #0
        sta h_vis,x
        inc c_redraw
@nv:    lda c_t                         ; the state now
        cmp #3 * DOOR_FRAMES
        bcs @o
        lsr                             ; opening: 1, 2, 3
        lsr
        clc
        adc #1
        bne @s
@o:     cmp #5 * DOOR_FRAMES + 2        ; open a while, then shutting: 2, 1, 0
        bcc @open
        sbc #5 * DOOR_FRAMES + 2
        lsr
        lsr
        eor #$FF
        clc
        adc #DOOR_STATES
        bpl @s
        lda #0
        beq @s
@open:  lda #DOOR_STATES
@s:     cmp c_dstate
        beq @x
        sta c_dstate
        pha
        bne @nt
        lda #5                          ; shut: the thud
        sta c_sndk
        lda #16
        sta c_snd
@nt:    lda c_door                      ; variant: CUT_VAR_DOOR + door * 4 + state
        asl
        asl
        sta c_tmp
        pla
        clc
        adc c_tmp
        adc #CUT_VAR_DOOR
        jmp CutVariant
@x:     rts

; CutHiss: (v79, Josh) the door's own sound - a hiss while it slides
; (channel 3: the siren keeps channel 1, the thud channel 2)
CutHiss:
        lda c_t
        cmp #3 * DOOR_FRAMES            ; opening
        bcc @on
        cmp #5 * DOOR_FRAMES + 2        ; open
        bcc @off
        cmp #8 * DOOR_FRAMES + 2        ; shutting
        bcs @off
@on:    and #7
        ora #$10
        sta AUDF1+4
        lda #$86
        sta AUDC1+4
        rts
@off:   lda #0
        sta AUDC1+4
        rts

; ---------------------------------------------------------------------------
; CutHeroes: walk them (every second frame), take them where they're going,
; draw them again where something changed (top first: the one below wins a
; shared player's rows)
CutHeroes:
        lda c_t
        and #1
        bne @draw
        ldx #0
@m:     lda h_vis,x
        beq @n
        lda h_x,x
        cmp h_xend,x
        beq @ny
        clc
        adc h_dx,x
        sta h_x,x
@ny:    lda h_y,x
        cmp h_yend,x
        beq @at
        jsr CutUndraw                   ; (up or down: his old rows cleared)
        lda h_y,x
        clc
        adc h_dy,x
        sta h_y,x
        lda #$FF
        sta h_dfid,x
        inc c_redraw
        jmp @n
@at:    lda h_x,x
        cmp h_xend,x
        bne @n
        lda h_van,x                     ; there: through the hole
        bpl @n
        jsr CutUndraw
        lda #0
        sta h_vis,x
        inc c_redraw
@n:     inx
        cpx #3
        bne @m
@draw:  ldx #0
@f:     lda h_vis,x
        beq @fn
        jsr CutFid
        cmp h_dfid,x
        beq @fn
        sta h_dfid,x
        inc c_redraw
@fn:    inx
        cpx #3
        bne @f
        lda c_redraw
        beq @x
        lda #0
        sta c_redraw
        lda c_hide                      ; (v79) the rows' places and colours
        bne @dr                         ;  first: a hero drawn into a row the
        jsr CutTables                   ;  frame hasn't reached shows there
@dr:    ldx #0                          ;  with his own place, not another's
@d:     lda h_vis,x
        beq @dn
        jsr CutDraw
@dn:    inx
        cpx #3
        bne @d
@x:     rts

; CutFid: hero X's frame now (walking: the walk frames, in turn) -> A
CutFid:
        lda h_walk,x
        beq @still
        lda h_x,x
        cmp h_xend,x
        bne @w
        lda h_y,x
        cmp h_yend,x
        beq @still
@w:     lda h_fid,x
        and #1
        sta c_tmp
        lda c_t                         ; (c_t / 8) mod 3: the walk phase
        lsr
        lsr
        lsr
@m3:    cmp #3
        bcc @p
        sbc #3
        bcs @m3
@p:     asl
        clc
        adc #CUT_FR_WALK
        ora c_tmp
        rts
@still: lda h_fid,x
        rts

; CutPlayers: slot X's players' pages into c_d0..c_d2 (+1), its row into
; c_row; h_dpl set
CutPlayers:
        jsr CutWhere
        sta h_dpl,x
        lda h_y,x
        clc
        adc #VOFF
        sta c_row
        lda h_dpl,x
        bne @fifth
        lda #>P0MEM
        sta c_d0+1
        lda #>(P0MEM + $100)
        sta c_d1+1
        jmp @s
@fifth: lda #>(P0MEM + $300)
        sta c_d0+1
        lda #>MMEM
        sta c_d1+1
@s:     lda #>(P0MEM + $200)
        sta c_d2+1
        lda c_row
        sta c_d0
        sta c_d1
        sta c_d2
        rts

; CutUndraw: slot X's 20 rows cleared, where he was drawn
CutUndraw:
        sty c_zy2
        lda h_dpl,x
        pha
        lda h_y,x
        clc
        adc #VOFF
        sta c_d0
        sta c_d1
        sta c_d2
        pla
        bne @f5
        lda #>P0MEM
        sta c_d0+1
        lda #>(P0MEM + $100)
        sta c_d1+1
        jmp @s
@f5:    lda #>(P0MEM + $300)
        sta c_d0+1
        lda #>MMEM
        sta c_d1+1
@s:     lda #>(P0MEM + $200)
        sta c_d2+1
        lda #0
        ldy #19
@c:     sta (c_d0p),y
        sta (c_d1p),y
        sta (c_d2p),y
        dey
        bpl @c
        ldy c_zy2
        rts

; CutDraw: slot X into player memory
CutDraw:
        stx c_zx2
        jsr CutPlayers
        ldx c_zx2
        ldy h_dfid,x
        lda cut_fr_lo,y
        sta c_src
        lda cut_fr_hi,y
        sta c_src+1
        ldy #19
@r:     lda (c_src),y
        sta (c_d0p),y
        dey
        bpl @r
        jsr CutSrc20
        ldy #19
@r1:    lda (c_src),y
        sta (c_d1p),y
        dey
        bpl @r1
        jsr CutSrc20
        ldy #19
@r2:    lda (c_src),y
        sta (c_d2p),y
        dey
        bpl @r2
        ldx c_zx2
        rts

CutSrc20:
        lda c_src
        clc
        adc #20
        sta c_src
        bcc @x
        inc c_src+1
@x:     rts

; ---------------------------------------------------------------------------
; CutTables: each row's players - where and what colour
CutTables:
        lda c_hide                      ;  appear on the next, whole)
        beq @sh
        lda #0
        sta c_hide
        ldx #22
@z:     sta t_hp0,x
        sta t_hp1,x
        sta t_hp2,x
        dex
        bpl @z
        rts
@sh:    lda c_flags
        and #(F_GROW | F_SHRINK)
        beq @h
        lda c_t                         ; the beams: rainbow colours scrolling
        lsr
        sta c_tmp
        ldx #0
@b:     txa
        clc
        adc c_tmp
        and #7
        tay
        lda cut_rainbow,y
        sta t_cm0,x
        iny
        tya
        and #7
        tay
        lda cut_rainbow,y
        sta t_cm1,x
        iny
        tya
        and #7
        tay
        lda cut_rainbow,y
        sta t_cm2,x
        lda cut_beam_x
        sta t_hp0,x
        lda cut_beam_x+1
        sta t_hp1,x
        lda cut_beam_x+2
        sta t_hp2,x
        inx
        cpx #22
        bne @b
        jmp @cap
@h:     ldx #0
@r:     ldy c_own01,x
        cpy #$FF
        beq @no
        lda h_vis,y
        beq @no
        lda h_x,y
        clc
        adc #HPOS0_CUT
        sta t_hp0,x
        sta t_hp1,x
        lda cut_col_o,y
        sta t_cm0,x
        lda cut_col_g,y
        sta t_cm1,x
        jmp @p2
@no:    lda #0
        sta t_hp0,x
        sta t_hp1,x
@p2:    ldy c_own2,x
        cpy #$FF
        beq @no2
        lda h_vis,y
        beq @no2
        lda h_x,y
        clc
        adc #HPOS0_CUT
        sta t_hp2,x
        lda cut_col_s,y
        sta t_cm2,x
        jmp @nx
@no2:   lda #0
        sta t_hp2,x
@nx:    inx
        cpx #22
        bne @r
        ldx c_five                      ; the fifth player follows its hero
        bmi @cap
        lda cut_col_o,x                 ; (its colour, P3's, in every row)
        ldy #22
@c3:    sta t_cm3,y
        dey
        bpl @c3
        lda h_vis,x
        beq @off5
        lda h_x,x
        clc
        adc #HPOS0_CUT
        sta HPOSP0+3
        sta HPOSM0+3
        adc #2
        sta HPOSM0+2
        adc #2
        sta HPOSM0+1
        adc #2
        sta HPOSM0
        jmp @cap
@off5:  lda #0
        sta HPOSP0+3
        sta HPOSM0
        sta HPOSM0+1
        sta HPOSM0+2
        sta HPOSM0+3
@cap:   ldx c_ne                        ; the captions' entry: no sprites
        dex
        lda #0
        sta t_hp0,x
        sta t_hp1,x
        sta t_hp2,x
        rts

; ---------------------------------------------------------------------------
; CutBig: (v79, Josh) the big POWER XTREME!: its four colours run through
; the beams' rainbow while they come down, then hold still
CutBig:
        lda c_scene
        bne @x
        lda c_flags
        and #(F_GROW | F_SHRINK)
        beq @hold
        lda c_t
        and #3
        bne @x
        inc c_bph
@hold:  ldx c_ne                        ; (the captions' row: its PF0-PF3)
        dex
        lda c_bph
        and #7
        tay
        lda cut_rainbow,y
        sta t_pf0,x
        iny
        tya
        and #7
        tay
        lda cut_rainbow,y
        sta t_pf1,x
        iny
        tya
        and #7
        tay
        lda cut_rainbow,y
        sta t_pf2,x
        iny
        tya
        and #7
        tay
        lda cut_rainbow,y
        sta t_pf3,x
@x:     rts

c_bph:   .byte 0

; ---------------------------------------------------------------------------
; CutLamps: (v78, Josh: only the lamps over the doors flash, not the room)
CutLamps:
        lda c_flags
        and #F_LAMPS
        beq @x
        lda c_t
        and #15
        bne @x
        lda c_lamp
        eor #1
        sta c_lamp
        ldy #LAMP_ON
        lsr
        bcs @on
        ldy #LAMP_OFF
@on:    ldx #CUT_NLAMPS - 1
@l:     lda cut_lamp_ofs,x
        stx c_tmp
        tax
        tya
        sta t_ch,x
        ldx c_tmp
        dex
        bpl @l
        jmp CutPrep
@x:     rts

; ---------------------------------------------------------------------------
CutBeams:
        lda c_flags
        and #(F_GROW | F_SHRINK)
        bne @go
        rts
@go:    ldx #0                          ; (no clearing all first: the screen
                                        ;  would show the beams half drawn - each
                                        ;  is drawn over itself, and only rows it
                                        ;  has left are cleared)
@beam:  stx c_zx2
        lda c_flags
        and #F_GROW
        beq @shr
        lda #0                          ; growing: top 0, bottom 3 rows a frame
        sta c_top
        lda c_t
        asl
        adc c_t
        bcs @full
        sta c_bot
        lda cut_beam_land,x
        clc
        adc #20
        cmp c_bot
        bcs @drw
@full:  lda cut_beam_land,x
        clc
        adc #20
        sta c_bot
        jmp @drw
@shr:   lda cut_beam_land,x             ; shrinking: all reach their heroes at
        clc                             ;  the shot's end, 2 rows a frame
        adc #20
        sta c_bot
        ldy #1
        lda (c_ptr),y
        sec
        sbc c_t                         ; frames left
        asl
        sta c_tmp
        lda cut_beam_land,x
        sec
        sbc c_tmp
        bcs @t
        lda #0
@t:     sta c_top
@drw:   lda cut_pm_hi,x             ; (v77: only the rows that change - the
        sta c_p0+1                      ;  squiggle stands still, its colours
        lda #VOFF                       ;  scroll; a frame has no time to draw
        sta c_p0                        ;  three whole beams)
        ldy b_top,x                     ; rows it has left at the top: cleared
        lda #0
@cl:    cpy c_top
        bcs @cl0
        sta (c_p0),y
        iny
        bne @cl
@cl0:   lda c_top
        sta b_top,x
        ldy b_bot,x                     ; rows new at the bottom: drawn
        cpy c_top
        bcs @y0
        ldy c_top
@y0:    lda c_bot
        sta b_bot,x
        tya
@m6:    cmp #6                          ; (its pattern row: y mod 6)
        bcc @mt
        sbc #6
        bcs @m6
@mt:    tax
@row:   cpy c_bot
        bcs @nb
        lda cut_squig,x
        sta (c_p0),y
        inx
        cpx #6
        bcc @nw
        ldx #0
@nw:    iny
        bne @row
@nb:    ldx c_zx2
        inx
        cpx #3
        beq @bx
        jmp @beam
@bx:    rts

; CutBeamsOff: the beams' rows cleared (b_top..b_bot of each)
CutBeamsOff:
        ldx #2
@b:     lda cut_pm_hi,x
        sta c_p0+1
        lda #VOFF
        sta c_p0
        lda b_bot,x
        sta c_tmp
        ldy b_top,x
        lda #0
@c:     cpy c_tmp
        bcs @n
        sta (c_p0),y
        iny
        bne @c
@n:     dex
        bpl @b
        rts

c_top:  .byte 0
c_bot:  .byte 0
b_top:  .byte 0, 0, 0       ; each beam's rows now drawn: b_top..b_bot-1
b_bot:  .byte 0, 0, 0
c_zy2:  .byte 0
cut_pm_hi: .byte >P0MEM, >(P0MEM + $100), >(P0MEM + $200)


; ---------------------------------------------------------------------------
CutSound:
        lda c_flags
        and #(F_GROW | F_SHRINK)
        beq @nb
        lda c_t                         ; the beam-in: a shimmer
        asl
        asl
        and #$1F
        ora #$20
        sta AUDF1
        lda #$A5
        sta AUDC1
        jmp @fx
@nb:    lda c_flags
        and #F_LAMPS
        bne @sir
        sta AUDC1                       ; (neither: channel 1 quiet)
        beq @fx
@sir:
        lda c_sdir                      ; the siren: a tone sweeping up and down
        bne @dn
        inc c_siren
        lda c_siren
        cmp #$30
        bne @out
        inc c_sdir
        bne @out
@dn:    dec c_siren
        bne @out
        dec c_sdir
@out:   lda c_siren
        clc
        adc #$30
        sta AUDF1
        lda #$A4
        sta AUDC1
@fx:    lda c_snd                       ; a crash, a clap, a door slam: noise, fading
        beq @x
        dec c_snd
        ldx c_sndk
        lda cut_snd_f,x
        sta AUDF1+2
        lda c_snd
        cpx #4                          ; (v79: the clap and the thud loud -
        bcs @loud                       ;  twice their frames left; the rest half)
        lsr
        bpl @cl
@loud:  asl
@cl:    cmp #15
        bcc @v
        lda #15
@v:     ora #$80
        sta AUDC1+2
        rts
@x:     lda #0
        sta AUDC1+2
        rts

cut_snd_len: .byte 0, 0, 32, 24, 10, 16
cut_snd_f:   .byte 0, 0, $40, $C0, $03, $E0


; ---------------------------------------------------------------------------
CutTimer:
        lda c_flags
        and #F_TIMER
        beq @x
        lda c_tmr
        bne @run
        inc c_tmr
        lda #15
        sta c_min
        lda #0
        sta c_sec
        lda #60
        sta c_sub
        jmp @show
@run:   dec c_sub
        bne @x
        lda #60
        sta c_sub
        dec c_sec
        bpl @show
        lda #59
        sta c_sec
        dec c_min
@show:  lda c_min
        jsr CutTwo
        stx cut_timer + TIMER_COL
        sta cut_timer + TIMER_COL + 1
        lda #$1A                        ; ":"
        sta cut_timer + TIMER_COL + 2
        lda c_sec
        jsr CutTwo
        stx cut_timer + TIMER_COL + 3
        sta cut_timer + TIMER_COL + 4
@x:     rts

; CutTwo: A (0-99) -> X tens, A ones, as screen digits
CutTwo:
        ldx #$10
@t:     cmp #10
        bcc @o
        sbc #10
        inx
        bne @t
@o:     ora #$10

        rts

; ---------------------------------------------------------------------------
; CutVbi (deferred VBI): the DLI's row reset first; then a new scene's
; colours (and bank) - quick, done before the picture starts; then the
; first row's colours
CutVbi:
        ldx #0
        stx c_band
        lda t_pf1                       ; the first row's colours set here, in the
        sta COLPF1                      ;  vertical blank - its DLI has time for
        lda t_pf2                       ;  only part of them (the hub: PF1-PF3
        sta COLPF2                      ;  only - the countdown above uses BAK,
        lda t_pf3                       ;  PF0 and the font)
        sta COLPF3
        lda c_ne
        cmp #CUT_NE_OUT
        bne @st
        lda t_ch
        sta CHBASE
        lda t_pf0
        sta COLPF0
        lda t_bak
        sta COLBK
@st:    lda SDMCTL                      ; (v81) the picture off (CutScene): black,
        bne @on                         ;  not a frame of the first row's colour
        sta COLBK
@on:    ldx #0
        jsr CutStage
        jmp XITVBV

; CutScene: (v78) a new scene - with the picture off for a frame (a
; clean cut): its bank, colour tables, display list. (v77 did the copy in
; the vertical blank: too long - a DLI could come in the middle)
CutScene:
        lda #$40                        ; (no DLIs; the picture off)
        sta NMIEN
        lda #0
        sta SDMCTL
        jsr CutFrame
        ldx c_scene
        lda cut_sc_bank,x
        sta CARTBANK
        lda cut_sc_dl_lo,x
        sta SDLSTL
        lda cut_sc_dl_hi,x
        sta SDLSTL+1
        lda cut_sc_ne,x
        sta c_ne
        txa
        jsr CutCopy
        jsr CutPrep
        jsr CutBorder
        jsr CutFrame                    ; (the new display list taken)
        lda #$3E
        sta SDMCTL
        lda #$C0
        sta NMIEN
        rts

; CutBorder: (v79, Josh: the wall flush to the screen's edge) outside,
; P3 four times wide just past the picture's right edge, solid down the
; wall's rows - the wall carried on into the border; in the hub P3 is
; the fifth player's again
CutBorder:
        lda #0
        tax
@c:     sta P0MEM + $300,x
        inx
        bne @c
        ldx c_scene
        bne @hub
        lda #3
        sta SIZEP0+3
        lda #HPOS0_CUT + 160
        sta HPOSP0+3
        lda #$FF
        ldx #CUT_P3_TOP
@w:     sta P0MEM + $300,x
        inx
        cpx #CUT_P3_BOT
        bne @w
        rts
@hub:   lda #0
        sta SIZEP0+3
        sta HPOSP0+3
        rts

; CutPrep: for every row, its three changing registers' addresses and
; values, ready for the DLI to stage quickly (again when a lamp flips)
CutPrep:
        ldx #22
@e:     ldy t_s1,x
        lda cut_reg_lo,y
        sta t_q1l,x
        lda cut_reg_hi,y
        sta t_q1h,x
        jsr @val
        sta t_q1v,x
        ldy t_s2,x
        lda cut_reg_lo,y
        sta t_q2l,x
        lda cut_reg_hi,y
        sta t_q2h,x
        jsr @val
        sta t_q2v,x
        ldy t_s3,x
        lda cut_reg_lo,y
        sta t_q3l,x
        lda cut_reg_hi,y
        sta t_q3h,x
        jsr @val
        sta t_q3v,x
        dex
        bpl @e
        rts
@val:   lda cut_tbl_lo,y                ; register Y's value in row X
        sta c_s0
        lda cut_tbl_hi,y
        sta c_s0+1
        txa
        tay
        lda (c_s0),y
        rts

; CutCopy: scene A's colours and fonts into the row tables
CutCopy:
        asl
        tax
        lda cut_sc_src,x
        sta c_s1
        lda cut_sc_src+1,x
        sta c_s1+1
        ldy #0                          ; ten tables of 23, one after another
@c:     lda (c_s1),y
        sta t_ch,y
        iny
        cpy #23 * 10
        bne @c
        rts

; CutStage: row X ready for the DLI: its three changing registers'
; addresses into the DLI's quick stores, their values staged (CutPrep
; worked them out)
CutStage:
        lda t_q1l,x
        sta cut_st1+1
        lda t_q1h,x
        sta cut_st1+2
        lda t_q2l,x
        sta cut_st2+1
        lda t_q2h,x
        sta cut_st2+2
        lda t_q3l,x
        sta cut_st3+1
        lda t_q3h,x
        sta cut_st3+2
        lda t_q1v,x
        sta c_nv1
        lda t_q2v,x
        sta c_nv2
        lda t_q3v,x
        sta c_nv3
        rts

cut_reg_lo: .byte <CHBASE, <COLPF0, <COLPF1, <COLPF2, <COLPF3, <COLBK
cut_reg_hi: .byte >CHBASE, >COLPF0, >COLPF1, >COLPF2, >COLPF3, >COLBK
cut_tbl_lo: .byte <t_ch, <t_pf0, <t_pf1, <t_pf2, <t_pf3, <t_bak
cut_tbl_hi: .byte >t_ch, >t_pf0, >t_pf1, >t_pf2, >t_pf3, >t_bak

; CutDli: a row's colours and font. ANTIC's DMA takes nearly all of a
; character row's first line, so only the three stores right after WSYNC
; land before it is drawn: they write the three registers that change into
; this row (the asset tool keeps it to three; the addresses are put into
; them by CutStage). Then all six again (no change, or - in blank lines -
; the full set), then the players' places and colours.
CutDli: pha
        stx c_zx
        sty c_zy
        lda c_nv1
        ldx c_nv2
        ldy c_nv3
        sta WSYNC
cut_st1: sta CHBASE
cut_st2: stx COLPF0
cut_st3: sty COLPF1
        ldx c_band
        beq @all                        ; (all six only where it has time:
        inx                             ;  the first row and the captions -
        cpx c_ne                        ;  blank lines above them)
        dex
        bcc @spr
@all:   lda t_ch,x
        sta CHBASE
        lda t_pf0,x
        sta COLPF0
        lda t_pf1,x
        sta COLPF1
        lda t_pf2,x
        sta COLPF2
        lda t_pf3,x
        sta COLPF3
        lda t_bak,x
        sta COLBK
@spr:   lda t_hp0,x
        sta HPOSP0
        lda t_hp1,x
        sta HPOSP0+1
        lda t_hp2,x
        sta HPOSP0+2
        lda t_cm0,x
        sta COLPM0
        lda t_cm1,x
        sta COLPM0+1
        lda t_cm2,x
        sta COLPM0+2
        lda t_cm3,x
        sta COLPM0+3
        inx
        cpx c_ne
        bcc @s
        ldx #0
@s:     stx c_band
        jsr CutStage
        ldy c_zy
        ldx c_zx
        pla
        rti


; per scene: bank, display list, rows, colour tables (outside, hub)
cut_sc_bank:  .byte 8, 10
cut_sc_dl_lo: .byte <cut_dl_out, <cut_dl_hub
cut_sc_dl_hi: .byte >cut_dl_out, >cut_dl_hub
cut_sc_ne:    .byte CUT_NE_OUT, CUT_NE_HUB
cut_sc_src:   .word cut_out_tab, cut_hub_tab

.include "cut_ram.inc"
