; ---------------------------------------------------------------------------
; cut.s - the breach-and-hub cut scene (Josh, 2026-12-18/22): the beam-in
; outside Dominion, Max breaking the hub's wall, the alarm and the countdown
; inside, the Centurions' words, and each one through his own door.
;
; Its code and tables live in bank 9 and run in RAM ($6900, where the
; briefing's screen was: CutGo copies them); the scenery - character sets
; and screens - stays in the cartridge, banks 8 and 10, for ANTIC to read
; (the broken outside sits in bank 10 at the outside's addresses, so
; switching the bank is the cut). Built from tools/cutscene/cut_assets.py
; (the approved mock-ups; every scene and shot checked against the
; hardware's rules there).
;
; Each character row has its own colours and character set, and its own
; owners of players 0-2: a DLI per row sets them (CutDli), from tables the
; main loop fills each frame. Each Centurion is three layers - outline
; (P0), armour (P1), skin (P2); standing at different depths, the three
; share the players row by row. In the high-five and the run to the doors
; the one in front uses P3 and the missiles (joined: a fifth player, in
; PF3's colour) and shares P2 for his skin.
; ---------------------------------------------------------------------------

.segment "ZEROPAGE"
c_ptr:   .res 2             ; the shot
c_s0:    .res 2             ; (CutDraw) a frame
c_p0:    .res 2             ; (CutDraw, CutBeams) player memory
c_p1:    .res 2
c_p2:    .res 2
; (the briefing's zero page, free while the cut scene runs)
c_nv1  = br_n0             ; (CutDli) the next row's three changing values
c_nv2  = br_n1
c_nv3  = br_n2
c_zx   = br_zx
c_zy   = br_zy
c_s1   = bptr                ; (CutVbi's copy)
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
.export CutDli, cut_st1, cut_st2, cut_st3, t_s1, t_ch, c_alarm, c_shot, c_t, c_min, c_sec, cut_timer, c_ne, h_x, h_vis, CutMain
.include "cut_consts.inc"

CUT_DLI_BANDS_OUT = 22
CUT_DLI_BANDS_HUB = 21
TIMER_COL = 7                           ; "MM:SS" in the 20-column line

; the display lists
cut_dl_out:
        .byte $70, $F0                              ; (DLI: the first row's colours)
        .byte $C4, <cut_scr_out, >cut_scr_out
        .repeat CUT_DLI_BANDS_OUT - 1
        .byte $84
        .endrepeat
        .byte $10                                   ; (2 blank lines: the captions'
cut_dlo_cap:                                        ;  colours are set there)
        .byte $42, <cut_capbuf, >cut_capbuf         ; the captions: two lines
        .byte $02
        .byte $41, <cut_dl_out, >cut_dl_out
cut_dl_hub:
        .byte $70, $70
        .byte $C6, <cut_timer, >cut_timer           ; the countdown: ANTIC 6, red (PF0)
        .byte $C4, <cut_scr_hub, >cut_scr_hub       ;  (its DLI: the first row's CHBASE,
        .repeat CUT_DLI_BANDS_HUB - 1               ;  PF0 and BAK; PF1-PF3, which the
        .byte $84                                   ;  countdown doesn't use, CutVbi sets)
        .endrepeat
        .byte $10
cut_dlh_cap:
        .byte $42, <cut_capbuf, >cut_capbuf
        .byte $02
        .byte $41, <cut_dl_hub, >cut_dl_hub

; variables (in RAM with the code)
c_band:  .byte 0            ; the row the DLI sets next
c_ne:    .byte 0            ; rows (entries) this display list has
c_pend:  .byte $FF          ; (CutVbi) a scene's colours to take: 0 out, 1 broken, 2 hub, 3 hub (alarm off)
c_pbank: .byte $FF          ; (CutVbi) a bank to switch to
c_pne:   .byte 0
c_shot:  .byte 0
c_t:     .byte 0            ; frames into the shot
c_flags: .byte 0
c_five:  .byte $FF
c_scene: .byte $FF
c_snd:   .byte 0            ; frames left of the sound effect
c_sndk:  .byte 0
c_siren: .byte 0
c_sdir:  .byte 0
c_alarm: .byte 0
c_tmr:   .byte 0            ; the countdown started
c_min:   .byte 0
c_sec:   .byte 0
c_sub:   .byte 0
c_own01: .res 22            ; this shot's owners of P0/P1, P2 per row
c_own2:  .res 22
h_who:   .res 3             ; the heroes ($FF: none; bit 7: goes through a door at xend)
h_x:     .res 3
h_y:     .res 3
h_fid:   .res 3
h_dx:    .res 3
h_xend:  .res 3
h_walk:  .res 3
h_vis:   .res 3
t_ch:    .res 23            ; per row: font, colours, players' places and colours
t_pf0:   .res 23
t_pf1:   .res 23
t_pf2:   .res 23
t_pf3:   .res 23
t_bak:   .res 23
t_s1:    .res 23            ; the registers changing into each row (0 CHBASE,
t_s2:    .res 23            ;  1-4 PF0-PF3, 5 BAK): the DLI's quick writes
t_s3:    .res 23
t_hp0:   .res 23
t_hp1:   .res 23
t_hp2:   .res 23
t_cm0:   .res 23
t_cm1:   .res 23
t_cm2:   .res 23
; (the captions and the countdown: ANTIC reads them, so outside this block
; and clear of a 4 KB boundary - its screen counter wraps there)
cut_timer  = $7F8C          ; the countdown's line (20)
cut_capbuf = $7FA0          ; the caption shown (80: two lines)
cut_blank  = cut_capbuf

; ---------------------------------------------------------------------------
CutMain:
        lda #0
        sta SIZEP0
        sta SIZEP0+1
        sta SIZEP0+2
        sta SIZEP0+3
        sta SIZEM
        sta AUDC1
        sta AUDC1+2
        sta AUDC1+4
        sta AUDC1+6
        sta c_shot
        sta c_tmr
        sta c_alarm
        lda #$FF
        sta c_scene
        sta c_pend
        sta c_pbank
        jsr CutClearPM
        lda #$36                        ; the countdown's red (PF0 on its line)
        sta COLOR0
        lda #0
        sta COLOR4
        sta COLOR1
        sta COLOR2
        sta COLOR3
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
@loop:  jsr CutFrame
        jsr CutSound
        jsr CutTimer
        jsr CutAlarm
        jsr CutHeroes
        jsr CutBeams
        jsr CutTables
        inc c_t
        ldy #1
        lda (c_ptr),y                   ; the shot's length
        cmp c_t
        bne @loop
        inc c_shot
        lda c_shot
        cmp #CUT_NSHOTS
        beq @end
        jsr CutShot
        jmp @loop
@end:   lda #$40
        sta NMIEN
        lda #0
        sta AUDC1
        sta AUDC1+2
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

FONT_PAGE_CUT = $24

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
; CutShot: shot c_shot begins - its scene, caption, heroes and owners
CutShot:
        ldx c_shot
        lda cut_shot_lo,x
        sta c_ptr
        lda cut_shot_hi,x
        sta c_ptr+1
        lda #0
        sta c_t
        sta AUDC1
        ldy #3
        lda (c_ptr),y
        and #F_SHRINK                   ; (shrinking follows growing: the beams
        bne @keep                       ;  stay as they are)
        jsr CutClearPM
        lda #$FF
        sta h_dfid
        sta h_dfid+1
        sta h_dfid+2
        lda #0
        ldx #2
@bz:    sta b_top,x
        sta b_bot,x
        dex
        bpl @bz
@keep:  ldy #3
        lda (c_ptr),y
        sta c_flags
        ldy #5
        lda (c_ptr),y
        sta c_five
        ; the scene
        ldy #0
        lda (c_ptr),y
        cmp c_scene
        beq @same
        sta c_scene
        tax
        lda cut_sc_bank,x
        sta c_pbank
        lda cut_sc_dl_lo,x
        sta SDLSTL
        lda cut_sc_dl_hi,x
        sta SDLSTL+1
        lda cut_sc_ne,x
        sta c_pne
        stx c_pend
@same:  ; the caption, into its buffer (or none)
        ldy #2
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
@cap:   lda cut_cap_lo,x
        sta c_s0
        lda cut_cap_hi,x
        sta c_s0+1
        ldy #79
@cp:    lda (c_s0),y
        sta cut_capbuf,y
        dey
        bpl @cp
@cdone:
        ; the sound
        ldy #4
        lda (c_ptr),y
        sta c_sndk
        tax
        lda cut_snd_len,x
        sta c_snd
        ; five players: missiles join as one, in PF3's colour
        lda #1
        ldx c_five
        cpx #$FF
        beq @g
        lda #$11
@g:     sta GPRIOR
        ; the heroes
        ldx #0
        ldy #6
@h:     lda (c_ptr),y
        sta h_who,x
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
        sta h_walk,x
        iny
        lda h_who,x
        cmp #$FF
        lda #0
        bcs @nv                         ; (none: $FF)
        lda #1
@nv:    sta h_vis,x
        inx
        cpx #3
        bne @h
        ldx #0                          ; the owners, per row
@o:     lda (c_ptr),y
        sta c_own01,x
        iny
        inx
        cpx #22
        bne @o
        ldx #0
@o2:    lda (c_ptr),y
        sta c_own2,x
        iny
        inx
        cpx #22
        bne @o2
        ; the fifth player's colour (P3: his outline)
        ldx c_five
        cpx #$FF
        beq @x
        lda h_who,x
        and #$7F
        tax
        lda cut_col_o,x
        sta PCOLR0+3
@x:     rts

; ---------------------------------------------------------------------------
; CutHeroes: walk them, take through their doors, draw them (top first:
; the one below wins a shared player's rows)
CutHeroes:
        ldx #0
@m:     lda h_vis,x
        beq @n
        lda c_t
        and #1
        bne @n
        lda h_x,x
        cmp h_xend,x
        beq @at
        clc
        adc h_dx,x
        sta h_x,x
        jmp @n
@at:    lda h_who,x                     ; at his door: through it
        bpl @n
        lda #0
        sta h_vis,x
        stx c_zx2
        jsr CutClearPM                  ; (the others are drawn again below)
        ldx c_zx2
        inc c_redraw
@n:     inx
        cpx #3
        bne @m
        ; (v77) drawn again only when a frame changes - every frame took too
        ; long; then all of them, top first (the one below wins a shared
        ; player's rows)
        ldx #0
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
        ldx #0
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
        beq @still
        lda h_fid,x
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

c_redraw: .byte 0
h_dfid:  .byte $FF, $FF, $FF

; CutDraw: hero X into player memory
CutDraw:
        stx c_zx2
        lda h_dfid,x
        tay
        lda cut_fr_lo,y
        sta c_src
        lda cut_fr_hi,y
        sta c_src+1
        lda h_y,x
        clc
        adc #VOFF
        sta c_row
        ; destinations: o, g, s
        cpx c_five
        beq @fifth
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

; (CutDraw's pointers: in zero page through the copies below)
c_zx2:   .byte 0
c_tmp:   .byte 0
c_row:   .byte 0

; ---------------------------------------------------------------------------
; CutTables: each row's players - where and what colour
CutTables:
        lda c_flags
        and #(F_GROW | F_SHRINK)
        beq @h
        ; the beams: in every row, rainbow colours scrolling down
        lda c_t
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
        lda h_who,y
        and #$7F
        tay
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
        lda h_who,y
        and #$7F
        tay
        lda cut_col_s,y
        sta t_cm2,x
        jmp @nx
@no2:   lda #0
        sta t_hp2,x
@nx:    inx
        cpx #22
        bne @r
        ; the fifth player follows its hero (P3 and the four missiles)
        ldx c_five
        cpx #$FF
        beq @cap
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

HPOS0_CUT = 48

; ---------------------------------------------------------------------------
; CutBeams: the beam-in's beams - growing down from the top of the screen
; to where each lands, then shrinking down to their heroes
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

c_top:  .byte 0
c_bot:  .byte 0
b_top:  .byte 0, 0, 0       ; each beam's rows now drawn: b_top..b_bot-1
b_bot:  .byte 0, 0, 0
c_zy2:  .byte 0
cut_pm_hi: .byte >P0MEM, >(P0MEM + $100), >(P0MEM + $200)

; ---------------------------------------------------------------------------
; CutSound: the shot's sound; the siren under the alarm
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
        and #F_ALARM
        beq @fx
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
        lsr
        cmp #15
        bcc @v
        lda #15
@v:     ora #$80
        sta AUDC1+2
        rts
@x:     lda #0
        sta AUDC1+2
        rts

cut_snd_len: .byte 0, 0, 32, 24, 8
cut_snd_f:   .byte 0, 0, $40, $C0, $08

; ---------------------------------------------------------------------------
; CutTimer: the countdown - from 15:00 once the alarm sounds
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
; CutAlarm: the hub's walls and lamps flash red with the alarm
CutAlarm:
        lda c_flags
        and #F_ALARM
        beq @x
        lda c_t
        and #15
        bne @x
        lda c_alarm
        eor #1
        sta c_alarm
        clc
        adc #2                          ; 2: alarm on (red), 3: off
        sta c_pend
@x:     rts

; ---------------------------------------------------------------------------
; CutVbi (deferred VBI): the new frame's first row staged; a scene's
; colours, a bank, taken here so they change with the frame
CutVbi:
        lda c_pbank
        bmi @nb
        sta CARTBANK
        lda #$FF
        sta c_pbank
@nb:    lda c_pend
        bmi @np
        jsr CutCopy
        lda #$FF
        sta c_pend
        lda c_pne
        sta c_ne
@np:    lda t_pf1                       ; the first row's colours set here, in the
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
@st:    ldx #0
        stx c_band
        jsr CutStage
        jmp XITVBV

; CutCopy: scene A's colours and fonts into the row tables
CutCopy:
        asl
        tax
        lda cut_sc_src,x
        sta c_s1
        lda cut_sc_src+1,x
        sta c_s1+1
        ldy #0                          ; nine tables of 23, one after another
@c:     lda (c_s1),y
        sta t_ch,y
        iny
        cpy #23 * 9
        bne @c
        rts

; CutStage: row X ready for the DLI: its three changing registers - their
; addresses into the DLI's quick stores, their values staged
CutStage:
        ldy t_s1,x
        lda cut_reg_lo,y
        sta cut_st1+1
        lda cut_reg_hi,y
        sta cut_st1+2
        lda cut_tbl_lo,y
        sta @l1+1
        lda cut_tbl_hi,y
        sta @l1+2
@l1:    lda $FFFF,x
        sta c_nv1
        ldy t_s2,x
        lda cut_reg_lo,y
        sta cut_st2+1
        lda cut_reg_hi,y
        sta cut_st2+2
        lda cut_tbl_lo,y
        sta @l2+1
        lda cut_tbl_hi,y
        sta @l2+2
@l2:    lda $FFFF,x
        sta c_nv2
        ldy t_s3,x
        lda cut_reg_lo,y
        sta cut_st3+1
        lda cut_reg_hi,y
        sta cut_st3+2
        lda cut_tbl_lo,y
        sta @l3+1
        lda cut_tbl_hi,y
        sta @l3+2
@l3:    lda $FFFF,x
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
        lda t_ch,x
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
        lda t_hp0,x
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

; (cut_mod3 gone: CutFid works out the walk phase)

; per scene: bank, display list, rows, colour tables (out, broken, hub, hub off)
cut_sc_bank:  .byte 8, 10, 8, 8
cut_sc_dl_lo: .byte <cut_dl_out, <cut_dl_out, <cut_dl_hub, <cut_dl_hub
cut_sc_dl_hi: .byte >cut_dl_out, >cut_dl_out, >cut_dl_hub, >cut_dl_hub
cut_sc_ne:    .byte CUT_NE_OUT, CUT_NE_OUT, CUT_NE_HUB, CUT_NE_HUB
cut_sc_src:   .word cut_out_tab, cut_brk_tab, cut_hub_tab, cut_hub_off_tab

F_ALARM = 1
F_TIMER = 2
F_GROW = 4
F_SHRINK = 8
F_FIVE = 16

.include "cut_ram.inc"
