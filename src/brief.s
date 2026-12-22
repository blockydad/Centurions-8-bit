; brief.s - Dominion Descent's briefing (v71; design.md "Dominion
; Descent's briefing"): Crystal Kane on a Sky Vault comm screen, her
; message typed out below, page by page. Fire speeds the typing up and,
; once a page is out, moves to the next; it can't be skipped as a whole.
; B on the keyboard shows it (for now - in the game it comes before the
; breach-and-hub cut scene, by the POWER XTREME beam-in).
;
; The screen (tools/briefing/brief_assets.py makes its data):
;   2 x 8 blank lines; 16 mode 4 rows - the comm screen's top bar, the
;   portrait (14 rows), its bottom bar - each with a display-list
;   interrupt that sets the next row's colours (BrDli; br_pf0-3, br_ch);
;   then 8 mode 2 lines: the heading and the page's lines.
;   Sprites: missiles 2 and 3 the screen's side bars (double width, light
;   blue: players 2 and 3's colour); player 1 her lips (three mouth frames).
; Its data sits in bank 7; BrCopy (fixed bank: it swaps bank 0 out) copies
; it to RAM ($6900-$7FFF), and the briefing runs with bank 0 in. The
; game's deferred VBI is off meanwhile (the OS still copies the shadow
; registers each frame: band 0's colours come from them).

.include "brief_assets.inc"

BR_ROWS_TXT = 8             ; text lines (row 0 the heading)
.export DliR, P0MEM
.export br_pg, br_done, br_row, br_col, br_dn, br_trg, BR_TXT_RAM, BR_DL_RAM, BR_SCR_RAM, BR_CS_RAM, BrDli, BR_NPAGES, br_snd, br_nclk

.segment "ZEROPAGE"
br_n0:   .res 1             ; (BrDli, v76) the next band's colours and font,
br_n1:   .res 1             ;  staged by BrStage - in zero page, so the DLI's
br_n2:   .res 1             ;  loads before WSYNC are quick
br_n3:   .res 1
br_nch:  .res 1
br_zx:   .res 1             ; (BrDli: X and Y kept here, quicker than the stack)
br_zy:   .res 1

.segment "BSS2"
br_cut:  .res 1             ; (v77) CutKey: skip to the cut scene
br_dn:   .res 1             ; (BrDli) the band it sets up next (1-16)
br_pg:   .res 1             ; the page being typed
br_row:  .res 1             ; the cursor: text row (1-7)...
br_col:  .res 1             ; ...and column
br_done: .res 1             ; 1: the page is out, waiting for fire
br_trg:  .res 1             ; fire last frame (1 = pressed)
br_clk:  .res 1             ; RTCLOK2 last seen
br_snd:  .res 1             ; frames left of the beep sounding
br_gap:  .res 1             ; frames left of the silence before the next
br_nclk: .res 1             ; (beeps so far: for the tests)
br_typ:  .res 1             ; 1: a letter typed this frame (the mouth moves)

br_sv:   .res 16            ; the game's shadows, put back after

.segment "CODE"
; BrCopy: the briefing's data from bank 7 to RAM (no interrupts while bank
; 0 is out)
BrCopy:
        lda #0
        sta NMIEN
        sei
        lda #7
        sta CARTBANK
        lda #<br_cs
        sta ptr
        lda #>br_cs
        sta ptr+1
        lda #<BR_CS_RAM
        sta dst
        lda #>BR_CS_RAM
        sta dst+1
        ldx #BR_NCS * 4
        jsr CopyPages
        lda #<br_scr                    ; the portrait screen (640 bytes)
        sta ptr
        lda #>br_scr
        sta ptr+1
        lda #<BR_SCR_RAM
        sta dst
        lda #>BR_SCR_RAM
        sta dst+1
        ldx #3
        jsr CopyPages
        lda #<br_pages                  ; the pages
        sta ptr
        lda #>br_pages
        sta ptr+1
        lda #<BR_PAGES_RAM
        sta dst
        lda #>BR_PAGES_RAM
        sta dst+1
        ldx #>(BR_PAGE_BYTES + 255)
        jsr CopyPages
        lda #BANK_PLAY
        sta CARTBANK
        cli
        lda #$40                        ; the VBI back (the DLIs: once the
        sta NMIEN                       ;  briefing's display list is up)
        rts

.segment "BANK0"
; BriefKey (B, HallKey): the briefing, then back to the game as it was
CutKey:                                 ; (v77) C: the cut scene alone (for testing)
        lda #1
        sta br_cut
BriefKey:
        lda #$FF
        sta CH
        jsr Briefing
        lda #$FF
        sta CH
        rts

Briefing:
        jsr BrFrame                     ; (just after a vertical blank)
        ldx #4                          ; the game's shadows, kept
@sv:    lda COLOR0,x
        sta br_sv,x
        dex
        bpl @sv
        ldx #3
@sp:    lda PCOLR0,x
        sta br_sv + 5,x
        dex
        bpl @sp
        lda CHBAS
        sta br_sv + 9
        lda GPRIOR
        sta br_sv + 10
        lda SDLSTL
        sta br_sv + 11
        lda SDLSTL+1
        sta br_sv + 12
        lda #0                          ; silence
        sta AUDC1
        sta AUDC1 + 2
        sta AUDC1 + 4
        sta AUDC1 + 6
        lda #7                          ; the game's VBI off
        ldx #>XITVBV
        ldy #<XITVBV
        jsr SETVBV
        lda br_cut                      ; (C: the cut scene alone)
        beq @br
        lda #0
        sta br_cut
        jsr BrBlank
        jsr CutGo
        jmp BrExit
@br:    jsr BrCopy                      ; (leaves the DLIs off)
        jsr BrClearPM
        ; the display list
        ldx #BR_DLT_LEN - 1
@dl:    lda br_dlt,x
        sta BR_DL_RAM,x
        dex
        bpl @dl
        ; the text window: blank, the heading on row 0
        lda #0
        ldx #159
@tx:    sta BR_TXT_RAM,x
        sta BR_TXT_RAM + 160,x
        dex
        bne @tx
        sta BR_TXT_RAM
        sta BR_TXT_RAM + 160
        ldx #BR_HEAD_LEN - 1
@hd:    lda br_head,x
        sta BR_TXT_RAM,x
        dex
        bpl @hd
        ; the comm screen's sides: missiles 2 and 3 on the portrait's rows
        ldx #BR_SIDE_ROWS - 1
@sd:    lda #$F0
        sta MMEM + VOFF + BR_SIDE_ROW0,x
        dex
        bpl @sd
        lda #BR_FRAME_X0
        sta HPOSM2
        lda #BR_FRAME_X1
        sta HPOSM3
        lda #$50                        ; missiles 2 and 3 double width
        sta SIZEM
        lda #BR_MOUTH_X
        sta HPOSP1
        lda #0
        sta SIZEP1
        ; band 0 and the sprites' colours, through the shadows
        lda #BR_FRAME
        sta COLOR0
        sta PCOLR2
        sta PCOLR3
        lda #0
        sta COLOR1
        sta COLOR2
        sta COLOR3
        sta COLOR4
        sta PCOLR0
        lda #BR_LIPS
        sta PCOLR1
        lda #>BR_CS_RAM
        sta CHBAS
        lda #1                          ; players over the playfield; missiles
        sta GPRIOR                      ;  in their players' colours
        lda #<BrDli
        sta VDSLST
        lda #>BrDli
        sta VDSLST+1
        lda #<BR_DL_RAM
        sta SDLSTL
        lda #>BR_DL_RAM
        sta SDLSTL+1
        jsr BrFrame                     ; (the new display list from here)
        ldx #1
        stx br_dn
        jsr BrStage                     ; (band 1's colours ready)
        lda #$C0
        sta NMIEN
        lda #0
        sta br_pg
        sta br_snd
        sta br_gap
        sta br_nclk
        lda #1                          ; (fire must be let go first)
        sta br_trg
        jsr BrPage
; one frame at a time
@loop:  jsr BrFrame
        lda #0
        sta br_typ
        jsr BrMouth
        jsr BrBeep
        ldx STRIG0                      ; fire: 0 = pressed
        lda br_done
        bne @wait
        txa                             ; typing: one letter every second
        beq @fast                       ;  frame, four a frame with fire held
        lda RTCLOK2
        and #1
        beq @mo
        jsr BrType
        jmp @mo
@fast:  jsr BrType
        jsr BrType
        jsr BrType
        jsr BrType
@mo:    jmp @tr
@wait:  lda RTCLOK2                     ; the page is out: the cursor blinks

        and #16
        beq @c0
        lda #$3F                        ; ("_")
        bne @c1
@c0:    lda #0
@c1:    jsr BrCursor
        ldx STRIG0                      ; a new press of fire: the next page
        cpx #0
        bne @tr
        lda br_trg
        bne @tr
        inc br_pg
        lda br_pg
        cmp #BR_NPAGES
        beq @end
        jsr BrPage
@tr:    lda STRIG0
        eor #1
        sta br_trg
        jmp @loop
@end:   lda STRIG0                      ; let go of fire before the game
        beq @rel
        jsr BrBlank
        jsr CutGo                       ; (v77) then the breach-and-hub cut scene
        jmp BrExit
@rel:   jsr BrFrame
        jmp @end

; BrBlank: (v81, Josh: a garbled flash going into the beam-in) the
; screen black and still before the cut scene switches banks - no DLIs,
; no briefing VBI, no picture DMA (else, while its code is copied, the
; briefing's display list shows another bank's bytes)
BrBlank:
        jsr BrFrame                     ; (in the vertical blank: the next
        lda #$40                        ;  frame black from its top line)
        sta NMIEN
        lda #0
        sta DMACTL
        sta SDMCTL
        sta COLBK
        sta COLOR4
        sta AUDC1
        sta AUDC1 + 2
        sta AUDC1 + 4
        sta AUDC1 + 6
        lda #7
        ldx #>XITVBV
        ldy #<XITVBV
        jmp SETVBV

; BrExit: the game's screen and VBI back
BrExit:
        lda #$40                        ; no DLIs while the display lists swap
        sta NMIEN
        lda #0
        sta AUDC1
        jsr BrClearPM
        ldx #7                          ; the status line's hearts again
@ht:    lda st_heart,x                  ;  (Status redraws them only each second)
        sta P0MEM + ST_ROW,x
        sta P0MEM + $100 + ST_ROW,x
        sta P0MEM + $200 + ST_ROW,x
        dex
        bpl @ht
        ldx #4
@sv:    lda br_sv,x
        sta COLOR0,x
        dex
        bpl @sv
        ldx #3
@sp:    lda br_sv + 5,x
        sta PCOLR0,x
        dex
        bpl @sp
        lda br_sv + 9
        sta CHBAS
        lda br_sv + 10
        sta GPRIOR
        lda br_sv + 11
        sta SDLSTL
        lda br_sv + 12
        sta SDLSTL+1
        lda #<DliR
        sta VDSLST
        lda #>DliR
        sta VDSLST+1
        lda #0
        sta SIZEM
        jsr BrFrame
        lda #7
        ldx #>Vbi
        ldy #<Vbi
        jsr SETVBV
        lda #$C0
        sta NMIEN
        rts

; BrFrame: wait for the next vertical blank
BrFrame:
        lda RTCLOK2
@w:     cmp RTCLOK2
        beq @w
        rts

; BrClearPM: the players and missiles blank, all the way down (the
; status line's hearts and clock too: BrExit draws them again - StatusPM)
BrClearPM:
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

; BrPage: the text rows cleared, page br_pg from its start
BrPage:
        lda #0                          ; (rows 1-7: 280 bytes, in two halves)
        ldx #139
@cl:    sta BR_TXT_RAM + 40,x
        sta BR_TXT_RAM + 180,x
        dex
        bne @cl
        sta BR_TXT_RAM + 40
        sta BR_TXT_RAM + 180
        ldx br_pg
        lda br_pg_lo,x
        sta ptr
        lda br_pg_hi,x
        sta ptr+1
        lda #1
        sta br_row
        lda #0
        sta br_col
        sta br_done
        lda #$3F
        jmp BrCursor

; BrType: the next letter of the page (or the next line, or the page's end)
BrType:
        lda br_done
        bne @x
        ldy #0
        lda (ptr),y
        inc ptr
        bne @p
        inc ptr+1
@p:     cmp #$FF
        beq @end
        cmp #$FE
        beq @nl
        pha
        jsr BrAt
        pla
        sta (dst),y
        beq @sp                         ; (a space)
        lda #1
        sta br_typ
@sp:    inc br_col
        lda #$3F
        jmp BrCursor
@nl:    lda #0
        jsr BrCursor                    ; (the cursor off this line)
        inc br_row
        lda #0
        sta br_col
        lda #$3F
        jmp BrCursor
@end:   lda #0
        jsr BrCursor
        lda #1
        sta br_done
@x:     rts

; BrCursor: A (a character) at the cursor - if it's on the line
BrCursor:
        ldy br_col
        cpy #40
        bcs @x
        pha
        jsr BrAt
        pla
        sta (dst),y
@x:     rts

; BrAt: dst = the cursor's text row, Y = its column
BrAt:
        ldx br_row
        lda br_row_lo,x
        sta dst
        lda br_row_hi,x
        sta dst+1
        ldy br_col
        rts

; BrStage: X = a band (1-16): its colours and font into br_n0..3, br_nch
BrStage:
        lda br_pf0,x
        sta br_n0
        lda br_pf1,x
        sta br_n1
        lda br_pf2,x
        sta br_n2
        lda br_pf3,x
        sta br_n3
        lda br_ch,x
        sta br_nch
        rts

; BrBeep: the typing sound (v74, Josh): the old beep, but in a Morse-code
; rhythm - dits and dahs with uneven gaps - while a page types, not one
; for every letter. (v73's key click is gone: its 128 lines of WSYNC made
; the colour changes between bands land a line late now and then - the
; picture seemed to shake.)
BrBeep: lda br_snd                      ; sounding?
        beq @off
        dec br_snd
        bne @x
        lda #0                          ; the beep ends: then a gap, mostly
        sta AUDC1                       ;  3-6 frames, about 1 in 4 times
        lda RANDOM                      ;  10-17 (between "words")
        and #3
        clc
        adc #3
        sta br_gap
        lda RANDOM
        cmp #$40
        bcs @x
        lda RANDOM
        and #7
        clc
        adc #10
        sta br_gap
@x:     rts
@off:   lda br_gap
        beq @go
        dec br_gap
        rts
@go:    lda br_done                     ; (only while a page types)
        bne @x
        lda #$18                        ; the old beep: high, soft
        sta AUDF1
        lda #$A4
        sta AUDC1
        inc br_nclk
        lda RANDOM                      ; a dit (3 frames) or, 1 in 3, a
        cmp #$55                        ;  dah (7)
        lda #3
        bcs @d
        lda #7
@d:     sta br_snd
        rts

; BrMouth: her lips - moving while a page is typed (open, half, shut,
; half), shut once it is out. (v72: it went by br_typ, set only on the
; frames a letter comes - every second one - so the lips snapped shut
; between: a flicker that looked twice too fast)
BrMouth:
        lda br_done
        bne @shut
        lda RTCLOK2                     ; (v72, Josh: half as fast - a new
        lsr                             ;  mouth every 8 frames)
        lsr
        lsr
        and #3
        tax
        lda br_mf_lo,x
        sta bptr                        ; (the standby drawing's pointer: free here)
        lda br_mf_hi,x
        sta bptr+1
        jmp @draw
@shut:  lda #<br_m_shut
        sta bptr
        lda #>br_m_shut
        sta bptr+1
@draw:  ldy #BR_MOUTH_H - 1
@d:     lda (bptr),y
        sta P0MEM + $100 + VOFF + BR_MOUTH_ROW,y
        dey
        bpl @d
        rts

br_mf_lo: .byte <br_m_open, <br_m_half, <br_m_shut, <br_m_half
br_mf_hi: .byte >br_m_open, >br_m_half, >br_m_shut, >br_m_half
br_row_lo: .repeat BR_ROWS_TXT, i
        .byte <(BR_TXT_RAM + i * 40)
        .endrepeat
br_row_hi: .repeat BR_ROWS_TXT, i
        .byte >(BR_TXT_RAM + i * 40)
        .endrepeat

; the display list (copied to BR_DL_RAM)
br_dlt: .byte $70, $70
        .byte $C4, <BR_SCR_RAM, >BR_SCR_RAM       ; band 0 (DLI: sets band 1)
        .repeat 15
        .byte $84                                 ; bands 1-15 (each: a DLI)
        .endrepeat
        .byte $10                                 ; (v72) 2 blank lines: band 15's DLI
                                                  ;  sets the text's colours and font
                                                  ;  there - landing in the heading's
                                                  ;  first lines, it cut its top off
        .byte $42, <BR_TXT_RAM, >BR_TXT_RAM       ; the text: the heading...
        .repeat BR_ROWS_TXT - 1
        .byte $02                                 ; ...and the page's lines
        .endrepeat
        .byte $41, <BR_DL_RAM, >BR_DL_RAM
BR_DLT_LEN = * - br_dlt

; BrDli: on each band's last line, the next band's colours and character
; set (index 16: the text window's)
BrDli:  pha                             ; (v76) as little as can be before
        stx br_zx                       ;  WSYNC: the DLI starts in the band's
        lda br_n1                       ;  last line, but that line's DMA leaves
        ldx br_n3                       ;  the CPU only about half of it - with
        sta WSYNC                       ;  more here it missed the line's end,
        sta COLPF1                      ;  and its colours came a line late:
        stx COLPF3                      ;  stray brown lines on her suit, a
        lda br_n2                       ;  navy line in the bottom bar. The
        sta COLPF2                      ;  colours are staged in zero page
        lda br_n0                       ;  by the DLI before.
        sta COLPF0
        lda br_nch
        sta CHBASE
        sty br_zy
        ldx br_dn                       ; the next band's, ready for its DLI
        inx
        cpx #17
        bcc @s
        ldx #1
@s:     stx br_dn
        jsr BrStage
        ldy br_zy
        ldx br_zx
        pla
        rti
