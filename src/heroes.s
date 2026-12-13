; heroes.s - three heroes, three places; shields and switching (v55, v56).
; Included at the end of citadel.s. Runs from RAM (RAMCODE: copied from
; bank 4 at power-on), so it runs whatever bank is switched in; it reads
; bank 0's tables only during play, when bank 0 is in.
;
; Each hero is in a room of his own (hroom). Space puts a shield round the
; hero in control (if he has one left: 3 each, Josh), then hands control
; to the next hero - in his room, where he was left. While a hero is away:
;   shielded  (hph 1): SHIELD_S seconds; the last WARN_S his name flashes
;                      on the status line; then a hit, and exposed
;   exposed   (hph 2): EXPOSE_S seconds (twice that if he had no shield
;                      left), his name flashing fast; then he dies
;   he dies away: a life fewer, back at his room's entrance, the room as
;                      new - and exposed again (v58, Josh): another life
;                      every LOSS_S seconds till he's switched to
; These timers stand in for his room's enemies (Josh, 2026-12-05): nothing
; runs off screen. A room someone waits in keeps only its lifts, door and
; which enemies are left (SNAP); coming into it again, its enemies are put
; back (PlaceFoes): each at a point of its own route, chosen then - at
; random, at least FOE_GAP px from the hero, heading his way if it can.
; Switching back to a shielded hero, his shield shows and dissolves over
; DISSOLVE_FR frames - no hits meanwhile, but he'd better move.

SHIELDS     = 3         ; per hero (placeholder, Josh)
LIVES       = 5         ; per hero (placeholder: the status line's hearts)
SHIELD_S    = 30        ; seconds a shield holds (placeholder, game time)
WARN_S      = 10        ; ...the last ones: his name flashes
EXPOSE_S    = 5         ; exposed: seconds till he dies (x2 with no shield)
LOSS_S      = 10        ; (v58) died away, unswitched to: a life every this
FORM_FR     = 16        ; frames the shield takes to form (play paused)
DISSOLVE_FR = 30        ; frames it takes to dissolve, switched back to him
FOE_GAP     = 40        ; px: enemies put back at least this far from him

SNAP    = PMG + $100        ; 8 rooms x 16 bytes, in PMG's unused pages

.segment "BSS"
ctr:    .res 1              ; (Pick) his middle
first:  .res 1              ; (Pick) the random first point
pass:   .res 1              ; (Pick) 2: far and heading his way, 1: far
sav:    .res 1
ecol:   .res 1              ; (v69, Status) the energy bar's next column
ecnt:   .res 1              ; ...characters left
cnt:    .res 1              ; (Pick) points on the route
sh_on:  .res 1              ; a shield shows (PF3 yellow meanwhile)
shv:    .res 1              ; ...its outline this frame (the VBI draws it)
; (the VBI's own)
shdrawn: .res 1             ; the outline is in the missiles, from line:
shoy:   .res 1
shkeep: .res 1              ; the missile bits that aren't the shield's
shown:  .res 1              ; ...and those that are
shn:    .res 1
shbt:   .res 1

.segment "RAMCODE"

; ---------------------------------------------------------------------------
; Switching (Switch has checked he may)

; SwitchGo: with a shield left, it forms first (Forming); else at once
SwitchGo:
        ldy room                        ; (v70: a together room - no enemies:
        lda rm_tog,y                    ;  no shield needed)
        bne SwitchNow
        ldx act
        lda hsh,x
        beq SwitchNow
        lda #FORM_FR
        sta shf
        SFX "SHIELD"                    ; (v57) its shimmer
        rts

; Forming (each frame while shf, play paused): then the switch
Forming:
        dec shf
        beq SwitchNow
        rts

; SwitchNow: the hero in control waits (shielded if he has a shield left,
; else exposed for twice as long); the next takes over, where he was left
SwitchNow:
        jsr EraseHeroes
        ldx act
        lda px
        sta hx0,x
        lda py
        sta hy0,x
        lda facing
        sta hface0,x
        lda hp
        sta hhp0,x
        ldy room                        ; (v70: a together room - he waits
        lda rm_tog,y                    ;  there unshielded, no timer: no
        bne @tog                        ;  enemies)
        lda hsh,x
        beq @bare
        dec hsh,x
        lda #1
        sta hph,x
        lda #SHIELD_S
        bne @set
@bare:  lda #2
        sta hph,x
        lda #EXPOSE_S * 2
@set:   sta hst,x
        jmp @nx
@tog:   lda #0
        sta hph,x
        beq @set
@nx:    jsr NextHero
        stx act
        lda #0
        sta shd
        lda hph,x                       ; his shield still up: it dissolves
        cmp #1
        bne @ns
        lda #DISSOLVE_FR
        sta shd
@ns:    lda #0
        sta hph,x
        lda hhp0,x
        sta hp
        lda #0
        sta inv
        lda hx0,x
        sta px
        sta ent_x
        lda hy0,x
        sta py
        sta ent_y
        sta ftop
        lda hface0,x
        sta facing
        lda #0
        sta px_f
        sta py_f
        sta vx_l
        sta vx_h
        sta vy_l
        sta vy_h
        sta jbuf
        sta aiming
        sta pend
        sta slam
        sta kick
        sta charge
        lda #COYOTE_FR
        sta coyote
        lda hroom,x                     ; he waits in another room (v55)
        cmp room
        beq @here
        jmp GoRoom
@here:  lda #2                          ; same room: 2 frames, play paused
        sta xfer                        ; (Transfer)
        rts

; ---------------------------------------------------------------------------
; Away (each frame of play): the dissolving shield; each second, the
; timers of the heroes away
Away:
        lda shd
        beq @t
        dec shd
@t:     inc afr
        lda afr
        cmp #60
        bcc @x
        lda #0
        sta afr
        ldx #2
@h:     cpx act
        beq @n
        lda hph,x
        cmp #1
        beq @tick
        cmp #2
        bne @n
@tick:  dec hst,x
        bne @n
        lda hph,x
        cmp #1
        bne @die
        lda hhp0,x                      ; his shield gone: a hit (v69:
        sec                             ;  HIT_E energy)...
        sbc #HIT_E
        bcs @e
        lda #0
@e:     sta hhp0,x
        beq @die
        lda #2                          ; ...then exposed
        sta hph,x
        lda #EXPOSE_S
        sta hst,x
        bne @n
@die:   jsr Down
@n:     dex
        bpl @h
@x:     rts

; Down: hero X died away: a life fewer; back at his room's entrance, his
; room as new, and exposed again: another life in LOSS_S s (keeps X)
Down:   lda hlv,x
        beq @z
        dec hlv,x
@z:     lda #HERO_HP
        sta hhp0,x
        lda #2
        sta hph,x
        lda #LOSS_S
        sta hst,x
        lda arrive
        sta hx0,x
        lda #ARRIVE_Y
        sta hy0,x
        lda #0
        sta hface0,x
        ldy hroom,x
        sta rsnap,y
        rts

; ---------------------------------------------------------------------------
; Rooms

; what a room someone waits in keeps: zero-page addresses first, then
; page 6 (BSS)
snap_a: .byte <ev_y, <ev_t, <ev_s, <e2_y, <e2_t, <e2_s
SNAP_ZP = * - snap_a
        .byte <locked, <d_hp, <bar_d, <sn_on
SNAP_N = * - snap_a
.assert SNAP_N <= 16, error, "a room keeps at most 16 bytes"
.assert >locked = 6 && >d_hp = 6 && >bar_d = 6 && >sn_on = 6, error, "snap_a: page 6 assumed"
.assert NROOMS <= MAXROOMS && MAXROOMS * 16 <= $100, error, "SNAP holds 16 rooms"

; GoRoom: A = the room the hero in control goes to. The room he leaves is
; kept (rsnap) if another hero waits in it; the new one is set up - as it
; was kept, its enemies put back, if it was - and drawn over the next 6
; frames with the picture off, play paused (Transfer).
GoRoom: jsr TogFollow                   ; (v70: from a together room, the
        pha                             ;  other two come along; A kept)
        ldx act
        jsr NextHero
        lda hroom,x
        cmp room
        beq @keep
        jsr NextHero
        lda hroom,x
        cmp room
        bne @go
@keep:  ldx room
        lda #1
        sta rsnap,x
        jsr SnapPtr
@sv:    ldx snap_a,y
        cpy #SNAP_ZP
        bcc @sz
        lda $0600,x
        bcs @ss                         ; (always: carry still set)
@sz:    lda $00,x
@ss:    sta (ptr),y
        dey
        bpl @sv
@go:    pla
        sta room
        ldx act
        sta hroom,x
Enter:  jsr SetRoom                     ; (fresh, his position his respawn point)
        jsr HallEnter                   ; (PF2, the display list's DLIs: testhall.s)
        ldx room
        lda rsnap,x
        beq @draw
        lda #0                          ; kept: as it was left...
        sta rsnap,x
        jsr SnapPtr
@rs:    lda (ptr),y
        ldx snap_a,y
        cpy #SNAP_ZP
        bcc @rz
        sta $0600,x
        bcs @rn                         ; (always)
@rz:    sta $00,x
@rn:    dey
        bpl @rs
        jsr PlaceFoes                   ; ...its enemies put back
@draw:  lda #6                          ; draw it over the next 6 frames,
        sta xfer                        ; picture off meanwhile
        lda #0
        sta SDMCTL
        rts

; SnapPtr: ptr = the current room's place in SNAP; Y = SNAP_N - 1
SnapPtr:
        lda room
        asl
        asl
        asl
        asl
        sta ptr
        lda #>SNAP
        sta ptr+1
        ldy #SNAP_N - 1
        rts

; PlaceFoes: the room's living drone and sentry put back (Pick)
PlaceFoes:
        lda d_hp
        beq @sn
        lda dr_nwp
        sta cnt
        lda #<wp_x
        clc
        adc dr_wp0
        sta ptr
        lda #>wp_x
        adc #0
        sta ptr+1
        jsr Pick                        ; Y = the point it's put at
        tya
        clc
        adc dr_wp0
        tax
        lda wp_x,x
        sta d_x
        lda wp_y,x
        sta d_y
        jsr NextPt                      ; ...heading for the next
        sty d_wp
@sn:    lda sn_on
        beq @x
        ldx room
        lda rm_sn_pn,x
        sta cnt
        lda #<sn_px
        clc
        adc rm_sn_p0,x
        sta ptr
        lda #>sn_px
        adc #0
        sta ptr+1
        jsr Pick
        lda (ptr),y
        sta sn_x
        jsr NextPt                      ; its next leg's end
        sty sn_leg
        ldx #1
        lda (ptr),y
        cmp sn_x
        bcs @r
        ldx #$FF
@r:     stx sn_dir
        lda #0
        sta sn_wait
@x:     rts

; NextPt: Y = the point after Y on the route (cnt points)
NextPt: iny
        cpy cnt
        bcc @x
        ldy #0
@x:     rts

; Pick: ptr -> the x's of an enemy's route (cnt points). From a random
; point on: the first at least FOE_GAP px from him whose next point is
; nearer him; else the first that far; else the random one. -> Y
Pick:   lda px
        clc
        adc #3
        sta ctr
        lda rng
@m:     cmp cnt                         ; rng mod cnt
        bcc @s
        sbc cnt
        bcs @m                          ; (always)
@s:     sta first
        lda #2
        sta pass
@p:     ldy first
        ldx cnt
@k:     jsr Gap
        cmp #FOE_GAP
        bcc @nx
        sta tmp
        lda pass
        cmp #2
        bne @got                        ; (pass 1: far is enough)
        sty sav
        jsr NextPt
        jsr Gap
        ldy sav
        cmp tmp
        bcc @got                        ; its next point nearer him
@nx:    jsr NextPt
        dex
        bne @k
        dec pass
        bne @p
        ldy first
@got:   rts

; Gap: A = |x of point Y - his middle| (keeps X, Y)
Gap:    lda (ptr),y
        sec
        sbc ctr
        bcs @p
        eor #$FF
        adc #1                          ; (carry clear: -A)
@p:     rts

; Place (tests: 'warp' set): the heroes anew where hroom, hx, hy, hface
; say - Jake in control, shields and lives full, no room kept, his room set
; up and drawn afresh.
Place:  ldx #MAXROOMS - 1                ; (v70: 16 room slots)
        lda #0
        sta warp
@r:     sta rsnap,x
        dex
        bpl @r
        ldx #2
@h:     lda #SHIELDS
        sta hsh,x
        lda #LIVES
        sta hlv,x
        lda #0
        sta hph,x
        sta hst,x
        dex
        bpl @h
        sta afr
        sta shf
        sta shd
        sta act
        sta px_f
        sta py_f
        sta vx_l
        sta vx_h
        sta vy_l
        sta vy_h
        lda hx0
        sta px
        lda hy0
        sta py
        sta ftop
        lda hface0
        sta facing
        lda hroom
        sta room
        jmp Enter

; ---------------------------------------------------------------------------
; ShieldDraw (every frame; graphics only): the shield round the hero in
; control while it forms (FORM_FR frames before a switch, flickering in)
; or dissolves (switched back to a shielded hero, flickering out). Sets
; what the VBI draws (VShotsSh: a thin outline in the missiles, v57) and
; PF3 the laser yellow meanwhile (the borders don't use PF3 since v57).
ShieldDraw:
        jsr HallStep                    ; (the test hall's guns: testhall.s)
        lda xfer
        bne @off
        ldx shf
        beq @d
        lda vis_f,x                     ; forming
        jmp @v
@d:     ldx shd
        beq @off
        cpx #DISSOLVE_FR                ; (dissolving: the sound, as it starts)
        bne @nd
        SFX "UNSHIELD"
@nd:    lda vis_d,x
@v:     sta shv
        lda #1
        sta sh_on
        lda #COL_LASER
        sta COLOR3
        rts
@off:   lda #0
        sta shv
        lda sh_on                       ; none now: PF3 the room's own
        beq @x
        lda #0
        sta sh_on
        ldx room
        lda rm_pf3,x
        sta COLOR3
@x:     rts

; shown in which frames: forming (by shf, FORM_FR..1) and dissolving (by
; shd, DISSOLVE_FR..1) - flickering in, steady, flickering out
vis_f:  .byte 0, 1,1,1,1,1,1,1,1, 1,0,1,0,1,0,0,1
vis_d:  .byte 0, 0,0,1,0,0,1,0,1,0,1, 0,1,0,1,1,0,1,1,1,1, 1,1,1,1,1,1,1,1,1,1
.assert * - vis_d = DISSOLVE_FR + 1 && * - vis_f = FORM_FR + 1 + DISSOLVE_FR + 1, error, "vis tables"

; VShotsSh (VBI; in place of VShots, rooms with fewer than 2 lifts): the
; shots, then the shield's outline (shv) round him in the missiles - M1 its
; left side, M2 (quad width) its top and bottom, M0 its right side unless
; his own shot is out (M0 is his shot); M3 (the enemy's) untouched.
VShotsSh:
        jsr VShots
        jsr HallVbi                     ; (the test hall's enemies: testhall.s)
        lda shdrawn                     ; last frame's away
        beq @dr
        lda shoy
        clc
        adc #VOFF
        tax
        ldy #SH_H
@e:     lda MMEM,x
        and shkeep
        sta MMEM,x
        inx
        dey
        bne @e
        lda #0
        sta shdrawn
@dr:    lda shv
        beq @x
        lda px                          ; left side: x - 2
        clc
        adc #48 - 2
        sta HPOSM1
        adc #2                          ; top and bottom: x .. x + 7
        sta HPOSM2
        ldx #$C3                        ; (keeping M3 and his shot's M0)
        lda #$30                        ; (M2 quad; M0 as VShots set it)
        ldy s_on
        beq @own
        ldy s_dir
        cpy #2
        beq @sz
        ora #$01
        bne @sz
@own:   lda px                          ; right side: x + 8
        clc
        adc #48 + 8
        sta HPOSM0
        ldx #$C0                        ; (keeping M3)
        lda #$30
@sz:    sta SIZEM
        stx shkeep
        txa
        eor #$FF
        sta shown                       ; the shield's bits
        lda frames                      ; the march phase's lines
        lsr
        lsr
        and #3
        tay
        lda sh_ph23,y
        tay
        lda py
        sec
        sbc #3
        sta shoy
        clc
        adc #VOFF
        tax
        lda #SH_H
        sta shn
@l:     lda sh_mtab,y
        and shown
        sta shbt
        lda MMEM,x
        and shkeep
        ora shbt
        sta MMEM,x
        inx
        iny
        dec shn
        bne @l
        lda #1
        sta shdrawn
@x:     rts

sh_ph23: .byte 0, SH_H, SH_H * 2, SH_H * 3

; ---------------------------------------------------------------------------
; Status (every frame): the countdown ticks a second every 60 frames,
; stopping at 0:00 (what happens then: later); each hero's lives and
; shields; the hero in control's name in inverse; a hero away whose
; shield is running out: his name flashes (fast once exposed).
Status:
        jsr HallKey                     ; (T: the test hall: testhall.s)
        inc tfr
        lda tfr
        cmp #60
        bcc @draw
        lda #0
        sta tfr
        lda tsec
        bne @dec
        lda tmin
        beq @draw
        dec tmin
        lda #60
        sta tsec
@dec:   dec tsec
@draw:  ldx #7                          ; the icons' sprites (their colours)
@sp:    lda st_heart,x
        sta P0MEM + ST_ROW,x
        sta P0MEM + $100 + ST_ROW,x
        sta P0MEM + $200 + ST_ROW,x
        lda #0
        sta P3MEM + ST_ROW,x
        dex
        bpl @sp
        lda tmin                        ; the last minute (1:00 on): the clock
        beq @lm                         ; flashes red
        cmp #1
        bne @nf
        lda tsec
        bne @nf
@lm:    lda frames
        and #16
        beq @nf
        lda #$FC                        ; (6 characters' worth, quad width)
        ldx #7
@fl:    sta P3MEM + ST_ROW,x
        dex
        bpl @fl
@nf:    lda tmin
        jsr @dig
        stx STATUS+ST_MIN
        sta STATUS+ST_MIN+1
        lda tsec
        jsr @dig
        stx STATUS+ST_SEC
        sta STATUS+ST_SEC+1
        ldy #0                          ; each hero
@nm:    lda hlv,y                       ; his lives and shields
        clc
        adc #ST_ZERO
        ldx st_lv,y
        sta STATUS,x
        lda hsh,y
        clc
        adc #ST_ZERO
        ldx st_sh,y
        sta STATUS,x
        lda #0                          ; his name: flashing?
        sta tmp
        lda hph,y
        cmp #2
        bne @n1
        lda #8                          ; exposed: fast
        bne @fv
@n1:    cmp #1
        bne @fx
        lda hst,y
        cmp #WARN_S + 1
        bcs @fx
        lda #16                         ; shield running out
@fv:    and frames
        sta tmp
@fx:    ldx st_nm0,y
@ch:    lda tmp                         ; (flashing, off: blank)
        bne @bl
        lda status_tmpl,x
        cpy act
        bne @pl
        ora #$80                        ; (in control: inverse)
        bne @pl
@bl:    lda #0
@pl:    sta STATUS,x
        inx
        txa
        cmp st_nm1,y
        bne @ch
        iny
        cpy #3
        bne @nm
        ldy #2                          ; (v69) each hero's energy bar, under
@eb:    lda hhp0,y                      ; his name: 6 characters, 2 units each
        cpy act
        bne @e1
        lda hp
@e1:    sta tmp
        lda st_nm0,y
        sta ecol
        ldx #6
@ek:    lda tmp                         ; this character: 0, 1 or 2 units full
        cmp #2
        bcc @e2
        lda #2
@e2:    clc
        adc bar_base-1,x                ; (the 5th: the tick at 8; the last:
        stx ecnt                        ;  the bar's end)
        ldx ecol
        sta STATUS2,x
        inc ecol
        ldx ecnt
        lda tmp
        sec
        sbc #2
        bcs @e3
        lda #0
@e3:    sta tmp
        dex
        bne @ek
        dey
        bpl @eb
        rts
@dig:   ldx #ST_ZERO                    ; A (0-99) -> X tens, A ones (digits)
@t:     cmp #10
        bcc @o
        sbc #10
        inx
        bne @t
@o:     clc
        adc #ST_ZERO
        rts
bar_base: .byte BAR_END, BAR_TICK, BAR_C, BAR_C, BAR_C, BAR_C  ; (v69: by characters left)
