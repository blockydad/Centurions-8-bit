; tog.s - the rooms all three Centurions share (v70, Dominion step 5:
; outside the hub, and the hub; design.md "Where the Centurions are
; together"). Included at the end of citadel.s; bank 0 code (play only).
;
; In a together room (rm_tog):
;   - the two waiting Centurions are drawn into the room as background
;     characters (DrawHero, in the room's colours - characters can't take
;     their own), into its own copy of the character set, CHARRAM3, in
;     place of the lifts' glyphs (a together room has no lifts);
;   - no enemies there: switching needs no shield and uses none, and no
;     away timers run (heroes.s: SwitchGo, SwitchNow);
;   - going through a door, the other two come along: they arrive TOG_GAP
;     and 2 x TOG_GAP px behind the one in control (TogFollow).
; H on the keyboard puts the three outside the hub (H again: back where the
; game starts them).

.segment "BSS2"
tf_r:   .res 1              ; (TogFollow) the room they go to
tf_x:   .res 1              ; ...the next one's px

.segment "BANK0"

; HubKey (H, HallKey): all three outside the hub - or, from a together
; room, back where the game starts them
HubKey:
        lda #$FF
        sta CH
        ldx #2
        ldy room
        lda rm_tog,y
        bne @back
@in:    lda hb_lay,x
        sta hroom,x
        lda hb_lay + 3,x
        sta hx0,x
        lda hb_lay + 6,x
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

; TogEnter (each room set up, HallEnter, after JamEnter): a together
; room shows its own copy of the character set (made at power-on; copying
; it here made the step overrun its frame)
TogEnter:
        ldx room
        lda rm_tog,x
        beq @x
        lda #>CHARRAM3
        sta CHBAS
@x:     rts

; TogFollow (GoRoom; A = the room the hero in control goes to, kept): from
; a together room, the other two come along - behind him, TOG_GAP px apart,
; on his line, facing right
TogFollow:
        sta tf_r
        ldx room
        lda rm_tog,x
        beq @x
        lda px
        sta tf_x
        ldx act
        ldy #2
@h:     jsr NextHero
        lda tf_r
        sta hroom,x
        lda tf_x
        clc
        adc #TOG_GAP
        sta tf_x
        sta hx0,x
        lda py
        sta hy0,x
        lda #0
        sta hface0,x
        dey
        bne @h
@x:     lda tf_r
        rts
