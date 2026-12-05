; Dominion Descent test rooms: Jake walks, jumps, ducks, handles ledges,
; rides a timed elevator, and goes through doors from room to room. Standard 16 KB cartridge ($8000-$BFFF) for now;
; banking comes later.
;
; One coordinate system for everything (CLAUDE.md):
;   px  0..159  ANTIC mode-4 pixels (1 color clock each); HPOS = 48 + px
;   py  0..191  scanlines from the top of the playfield;
;               player memory row = VOFF + py
;   room cell (col, row) = (x / 4, y / 8)
; Jake's sprite is 8 x 20 at (px, py). His collision box is x = px+1..px+6,
; y = py..py+19 standing, py+8..py+19 ducking.
; The elevator is player 3 (double width, 16 px): its top surface is the
; line ev_y, x = ev_x .. ev_x+15. It is solid all round.
;
; tools/citadel/physics_model.py mirrors ReadInput, Elevator and Physics
; exactly; tests/test_physics_model.py checks them byte for byte.

.include "hw.inc"

; SFX "NAME": start sound effect SFX_NAME on its channel (tools/citadel/sfx.py)
.macro SFX nm
        lda #.ident(.concat("SFX_", nm))
        sta sfx_req + .ident(.concat("SFXCH_", nm))
.endmacro

SCREEN  = $2000             ; 40 x 24 room characters (960 bytes)
CHARRAM = $2800             ; the character set, copied to RAM (waiting heroes
                            ; are drawn into glyphs 96-119)
HGLYPH  = 96
SHOW_WAITING = 0            ; the two waiting heroes drawn in the room? (Josh,
                            ; after v36: no - the Dominion design is moving to
                            ; separate missions; space still switches, the next
                            ; hero appearing where he was last left)
PMG     = $3000             ; player/missile area (2 KB aligned)
STATUS  = $3000             ; the status line: 40 characters (ANTIC codes) - in
                            ; PMG's unused first pages (v53: not just after the
                            ; screen - Transfer copies whole pages, $2000-$23FF)
FONTRAM = $2400             ; the OS's font copied here (1 KB), + icons (v51)
FRAMERAM = $3800            ; hero frames, copied from bank 1 at power-on
CARTBANK = $D500            ; XEGS cartridge: write a bank number (0-7) here
BANK_PLAY = 0               ; the bank switched in during play (rooms)
BANK_FRAMES = 1
BANK_SOUND = 2              ; recorded sounds (played with play paused)
P0MEM   = PMG + $400        ; single-line players: P0 $3400, P1 $3500, P2 $3600
P3MEM   = PMG + $700        ; first elevator
MMEM    = PMG + $300        ; missiles: second elevator
VOFF    = 32                ; player memory row of the first playfield line

; ---- movement tuning (8.8 fixed point, pixels per frame at 60 fps) -------
; Signed off by Josh after test room v2: change only on request.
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
; ---- ducking (new, for Josh to judge) ----
DUCK_MAX     = $0080        ; 0.5 px/frame shuffle while ducked
NEG_DUCK_MAX = $10000 - DUCK_MAX
DUCK_TOP     = 8            ; ducked box starts 8 px below the sprite top
EV_W         = 16           ; elevator width
; ---- death (all Citadel deaths): squash, splat with blood, melt away ----
DEAD_FRAMES  = 90           ; 1.5 s from death to respawn
FALL_MAX     = 90           ; a fall (from the highest point) longer than this
                            ; kills (Josh: half the playfield, then 90 after v15)
; the frames per 4-frame beat (death_seq), BLOOD_FROM and COL_BLOOD come
; from tools/citadel/make_assets.py
; SPAWN_X/Y, START_ROOM and the per-room tables (rm_..., room_lo/hi) come
; from tools/citadel/rooms.py via citadel_assets.inc

.segment "ZEROPAGE"
; --- Jake + elevator state (this block's order is read by the model test) ---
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
down_held:  .res 1          ; stick held down this frame
ducking:    .res 1
ev_y:       .res 1          ; elevator top surface line
ev_t:       .res 1          ; elevator pause timer
ev_s:       .res 1          ; 0 wait at bottom, 1 rising, 2 wait at top, 3 falling
on_ev:      .res 1          ; Jake is standing on the elevator
dead:       .res 1          ; squashed: playing the death sequence
dead_t:     .res 1          ; frames since death
room:       .res 1          ; current room
xfer:       .res 1          ; frames left drawing the new room (play paused)
ent_x:      .res 1          ; where Jake came into this room: he respawns here
ent_y:      .res 1
ftop:       .res 1          ; highest point (smallest py) since last on the ground
act:        .res 1          ; hero in control: 0 Jake, 1 Ace, 2 Max
swreq:      .res 1          ; space bar pressed this frame: switch heroes
hx0:        .res 1          ; where each hero waits (the one in control:
hx1:        .res 1          ; where he was when he took over)
hx2:        .res 1
hy0:        .res 1
hy1:        .res 1
hy2:        .res 1
hface0:     .res 1
hface1:     .res 1
hface2:     .res 1
e2_y:       .res 1          ; the room's second lift (if any): top line,
e2_t:       .res 1          ; pause timer, state - the first lift is ev_y,
e2_s:       .res 1          ; ev_t, ev_s (swapped in turn by SwapLift)
; --- the current room's lift (set by SetRoom from the rm_ tables) ---
ev_x:       .res 1          ; left edge
ev_r:       .res 1          ; ev_x + 15: right edge
ev_end:     .res 1          ; ev_x + 16
ev_mid:     .res 1          ; ev_x + 8
ev_l7:      .res 1          ; ev_x - 7: px that puts the box flush on its left
ev_top:     .res 1
ev_bot:     .res 1
ev_wb:      .res 1          ; pause at the bottom
ev_wt:      .res 1          ; pause at the top
pipe_col:   .res 1
rmoff:      .res 2          ; room map address - SCREEN (collision reads the map)
; --- drawing the waiting heroes into the room (DrawHero): pointers ---
cptr:       .res 2          ; glyph pointer
sptr:       .res 2          ; screen pointer
rptr:       .res 2          ; room map pointer
bptr:       .res 2          ; standby image pointer
cbase:      .res 2          ; the slot's first glyph in CHARRAM
dptr:       .res 2          ; glyph being filled (pass 1)
; --- everything else ---
ev_dy:      .res 1          ; elevator movement this frame ($FF up, 0, 1 down)
e2_dy:      .res 1          ; ...the second lift's
lcur:       .res 1          ; which lift ev_* is now (0/1; 0 between steps)
nlifts:     .res 1          ; lifts in this room (1-2)
vy0:        .res 1          ; lift tops for the VBI to draw (never swapped)
vy1:        .res 1
old_e2_y:   .res 1
anim_t:     .res 1
anim_f:     .res 1          ; sprite frame 0..11
frames:     .res 2          ; physics steps run
vbi_done:   .res 1
old_py:     .res 1
old_ev_y:   .res 1
acc:        .res 1
dec_:       .res 1
maxv_l:     .res 1          ; speed limit this frame (walking or ducked)
maxv_h:     .res 1
negmax_l:   .res 1
negmax_h:   .res 1
pfeet:      .res 1          ; feet line before this frame's vertical move
lov:        .res 1          ; box overlapped the lift before the horizontal move
lov2:       .res 1          ; ...the second lift
gsave:      .res 1          ; px before a grace nudge (to undo it)
wasg:       .res 1          ; grounded at the start of this physics step
col:        .res 1
tmp:        .res 1
ptr:        .res 2
dst:        .res 2
vptr:       .res 2          ; VBI-only pointers
vdst:       .res 2
vtop:       .res 1          ; VBI: pipe top line
vk:         .res 1          ; VBI: pipe fill of the current cell

.exportzp px_f, px, py_f, py, vx_l, vx_h, vy_l, vy_h, grounded, coyote, jbuf
.exportzp facing, anim_f, frames, held, prev_up, dir
.exportzp down_held, ducking, ev_y, ev_t, ev_s, on_ev, dead, dead_t
.exportzp room, xfer, ent_x, ent_y, ftop, ev_x, act, swreq
.exportzp hx0, hx1, hx2, hy0, hy1, hy2, hface0, hface1, hface2
.exportzp e2_y, e2_t, e2_s, nlifts, lcur, ptr
.export cs, locked, d_hp, d_x, d_y, d_wp, d_flash, d_boom, e_on, e_x, e_y, e_vx, e_vy, e_cd
.export s_on, s_x, s_y, s_dir, fprev, fedge, hp, inv, hhp0, hhp1, hhp2, rsolved, dtype, dpy, bar_t
.export slam, slam_t, wv_l, wv_r, wl_on, wr_on, wv_y, wv_t, sn_on, sn_x, sn_dir, sn_boom, sn_leg, sn_wait, kick, kdir, charge, cdir, mback, mwin, mprev, bcol, bpush, rbroke, rcoff, hroom, rsnap, warp, SNAP, snap_a
.export aiming, aim_t, pend, upedge, oof, bar_d, doff, jake_frames, FRAMERAM, zap_seq, tmin, tsec, tfr, STATUS
.export sfx_req, sfx_pl, sfx_ph, oof_sample, BARGLYPH, LIVEGLYPH, LIVE, CRATE

.segment "BSS"             ; page 6
; --- drawing the waiting heroes into the room (DrawHero) ---
hh:         .res 1          ; hero
slot:       .res 1          ; 0/1: which 12 glyphs (96.., 108..)
gb:         .res 1          ; first glyph of the slot
c0:         .res 1          ; top-left cell
r0:         .res 1
sh:         .res 1          ; px & 3
yoff:       .res 1          ; py & 7
kk:         .res 1
ii:         .res 1
jj:         .res 1
hrow:       .res 1
v0:         .res 3          ; one row of the hero, shifted into 3 cells
m0:         .res 3          ; its mask
gbuf:       .res 8          ; one glyph being copied
vcol:       .res 1          ; VBI: pipe column
; --- combat (this block's order is read by the model test, after the
; zero-page block) ---
cs:
locked:     .res 1          ; the room's barred door is shut
d_hp:       .res 1          ; drone: hits left (0 = destroyed / none)
d_x:        .res 1          ; drone: top-left (8 x 8)
d_y:        .res 1
d_wp:       .res 1          ; drone: the point of its path it heads for
d_flash:    .res 1          ; drone: frames left flashing after a hit
d_boom:     .res 1          ; drone: frames left exploding
e_on:       .res 1          ; the enemy's shot or bomb is flying
e_x:        .res 1          ; (2 px wide; 2 tall, or 4 for a bomb)
e_y:        .res 1
e_vx:       .res 1          ; px/frame, signed
e_vy:       .res 1          ; 0 shot, 2 bomb
e_cd:       .res 1          ; frames before the drone can attack again
s_on:       .res 1          ; the hero's shot is flying
s_x:        .res 1          ; shot: 2 px wide, 2 tall (4 when going up)
s_y:        .res 1
s_dir:      .res 1          ; 1 right, $FF left, 2 up, 3 up-right, 4 up-left
fprev:      .res 1          ; fire held last frame
fedge:      .res 1          ; fire newly pressed this frame
hp:         .res 1          ; the hero in control: hits he can still take
inv:        .res 1          ; frames left blinking after a hit (can't be hit)
hhp0:       .res 1          ; each hero's hits (the waiting ones)
hhp1:       .res 1
hhp2:       .res 1
rsolved:    .res 8          ; per room: its challenge is done
aiming:     .res 1          ; fire held: 1 arm out (planted, no new jumps), 2 pushed
                            ; up (shoots after UP_GRACE), 3 raised, 4 raised diagonally
aim_t:      .res 1          ; frames the arm has been out (stops at 255)
pend:       .res 1          ; aiming 1: fire let go, shoot once the arm has been out
                            ; AIM_MIN; aiming 2: frames since the push up
upedge:     .res 1          ; stick newly pushed up this frame
oof:        .res 1          ; first hit: play the "oof" at the start of the next step
bar_d:      .res 1          ; drone destroyed: frames until the door's barrier goes
slam:       .res 1          ; Jake's melee: 2 diving at the ground, 1 the strike as he
slam_t:     .res 1          ; lands (slam_t counts SLAM_WIND..SLAM_END)
wv_x:                       ; its shockwave: two fronts running out along the floor
wv_l:       .res 1          ; (wv_x,0 left, wv_x,1 right)
wv_r:       .res 1
w_on:
wl_on:      .res 1          ; (w_on,x: that front still running)
wr_on:      .res 1
wv_y:       .res 1          ; the surface they run on (its top y)
wv_t:       .res 1          ; frames the wave still runs
sn_on:      .res 1          ; the room's sentry robot: walking
sn_x:       .res 1
sn_dir:     .res 1          ; 1 right, $FF left
sn_boom:    .res 1          ; knocked over: frames of its explosion
sn_leg:     .res 1          ; its patrol: the leg it's on (rm_sn_p0 + this in sn_px/sn_pw)
sn_wait:    .res 1          ; ...frames it still stands there
kick:       .res 1          ; Ace's jet hop: 1 armed (in the air), 2 hopping
kdir:       .res 1          ; ...its way: 1 right, $FF left
charge:     .res 1          ; Max's shoulder charge: frames left
cdir:       .res 1          ; ...its way
mback:      .res 1          ; (the charge's input: the first push's way,
mwin:       .res 1          ;  frames left for the second, opposite push,
mprev:      .res 1          ;  the stick's side last frame)
bcol:       .res 1          ; the room's crate: its left column ($FF: none)
bpush:      .res 1          ; ...frames Max has pushed it towards the next cell
rbroke:     .res 8          ; per room: its cracked plates are broken
rcoff:      .res 8          ; per room: cells its crate has been pushed (v48, Josh: it stays put)
hroom:      .res 3          ; per hero: the room he's in (v55: each his own)
rsnap:      .res 8          ; per room: its state is kept in SNAP (a hero waits
                            ; there, the room frozen as he left it)
CS_LEN = * - cs
warp:       .res 1          ; (tests) set: place the heroes anew (Place)
; --- the current room's drone (SetRoom) ---
dr_wp0:     .res 1          ; its path: first point in wp_x / wp_y
dr_nwp:     .res 1          ; ...and how many
; --- graphics only (not in the model) ---
dtype:      .res 1          ; how he died: 0 crushed / fell, 1 zapped, 2 fried (energy door)
shoot_t:    .res 1          ; frames left in a shooting pose
shoot_up:   .res 1          ; ...pointing up
bar_t:      .res 1          ; frames left in the barrier's dissolve
dpy:        .res 1          ; where the VBI draws him (rises when zapped)
doff:       .res 1          ; ...and how far forward (the aiming frames: +-2)
; --- sound (not in the model) ---
sfx_req:    .res 4          ; per POKEY channel: effect to start (SFX_*), 0 none
sfx_pl:     .res 4          ; ...where it's playing (0 high byte: silent)
sfx_ph:     .res 4
pdead:      .res 1          ; dead last step (for the death sounds)
pgnd:       .res 1          ; on the ground last step (for the landing thud)
pfr:        .res 1          ; frame shown last step (for the footsteps)
rawdir:     .res 1          ; this step's stick left/right, before aiming plants him
sentryrm:   .res 1          ; this room has a sentry (player 3 is it)
sn_top:     .res 1          ; its top y (its feet: sn_feet - it walks one floor)
sn_feet:    .res 1
brow:       .res 1          ; the crate's top row ($FF: none)
obcol:      .res 1          ; where DrawCrate last drew it ($FF: not drawn)
pushv:      .res 1          ; frames left showing Max's push pose
tmin:       .res 1          ; the countdown (status line): minutes,
tsec:       .res 1          ; seconds,
tfr:        .res 1          ; frames into this second
sv_hp0:     .res 1          ; the room's sprite positions and sizes as the VBI
sv_hp1:     .res 1          ; last set them (PlayOof puts them back: the status
sv_sz1:     .res 1          ; line's DLI moved them, and with interrupts off
sv_hp3:     .res 1          ; nothing else will)
sv_sz3:     .res 1
osmp:       .res 1          ; (PlayOof: the next sample, while its line idles;
vjob:       .res 1          ;  the next job's window of VCOUNT,
vend:       .res 1          ;  ...one past its end;
oph:        .res 1          ;  which job: 0 status line, 1-2 room)
owr:        .res 1          ; the shockwave as drawn last (DrawWaves): its row,
owc:        .res 2          ; per front its first column and how many cells (0-2)
own:        .res 2
wvk:        .res 1          ; (SlamStep: which front)
h_x0:       .res 1          ; SnHit: the box to test against the sentry
h_x1:       .res 1
h_y0:       .res 1
h_y1:       .res 1
; --- VBI: where the missiles were drawn ---
old_dy:     .res 1          ; VBI: where the drone was drawn
os_on:      .res 1
os_y:       .res 1
ob_on:      .res 1
ob_y:       .res 1
; --- the current room's lifts (SetRoom), [0] first, [1] second ---
l_x:        .res 2
l_top:      .res 2
l_bot:      .res 2
l_wb:       .res 2
l_wt:       .res 2
l_pipe:     .res 2

.segment "CHARSET"
charset:
.include "citadel_charset.inc"

.import __SFXDATA_LOAD__, __SFXDATA_RUN__, __SFXDATA_SIZE__

.segment "DLIST"
dlist:
        .byte $70, $70, $70             ; 24 blank lines
        .byte $44, <SCREEN, >SCREEN     ; mode 4 + screen address
        .repeat 22
        .byte $04
        .endrepeat
        .byte $84                       ; (the last row: its DLI sets up...)
        .byte $30                       ; 4 blank lines (v54: the oof sets the
                                        ;  status line up in them)
        .byte $42, <STATUS, >STATUS     ; ...the status line: mode 2 text (v50)
        .byte $41, <dlist, >dlist       ; wait for vertical blank, restart


.segment "RODATA"
.include "citadel_assets.inc"
.assert DEATH_BEATS * 4 >= DEAD_FRAMES, error, "death_seq too short"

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
fr_lo:  .repeat NFRAMES * 2, I           ; (the RAM copy: readable whatever
        .byte <(FRAMERAM + I * 60)      ; bank is switched in)
        .endrepeat
fr_hi:  .repeat NFRAMES * 2, I
        .byte >(FRAMERAM + I * 60)
        .endrepeat
.assert FRAMERAM + FRAMES_LEN <= $5000, error, "hero frames overrun their RAM"
poff:   .byte 0, 20, 40
; a diagonal shot's 4 lines in missile 0 (bit 1 = its left half, bit 0 =
; its right half; double width): up-right "/" then up-left "\"
dg_m0:  .byte $01, $01, $02, $02, $02, $02, $01, $01

.segment "BANK2"
; Josh's "oof": take 4 (Josh, v26: "more character than the others").
; Takes 1-8 stay in assets/audio (make_sound.py); only this one ships.
oof_sample:
.incbin "oof_take4.nib"
.assert * - oof_sample = OOF_BYTES, error, "oof_take4.nib is not OOF_BYTES long"

.segment "CODE"

; ---------------------------------------------------------------------------
start:
        cld
        lda #0
        ldx #$80
@zp:    sta $00,x
        inx
        bne @zp
@b6:    sta $0600,x                     ; and page 6 (BSS): silent, nothing pending
        inx
        bne @b6
        lda #0                          ; POKEY as the game expects it, whatever
        sta AUDCTL                      ; ran before (Josh, after v35: on the
        lda #3                          ; real 800XL via AVGCart, channels 3 and
        sta SKCTL                       ; 4 came out wrong - a loader had left
        sta SSKCTL                      ; them joined, as for serial I/O)
        lda #1
        sta pgnd                        ; (he starts on the ground: no thud)
        lda #0
        sta SDMCTL                      ; display off while setting up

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

        lda #BANK_FRAMES                ; hero frames -> RAM (from bank 1)
        sta CARTBANK
        lda #<jake_frames
        sta ptr
        lda #>jake_frames
        sta ptr+1
        lda #<FRAMERAM
        sta dst
        lda #>FRAMERAM
        sta dst+1
        ldy #0
        ldx #>(FRAMES_LEN + 255)
@fc:    lda (ptr),y
        sta (dst),y
        iny
        bne @fc
        inc ptr+1
        inc dst+1
        dex
        bne @fc
        lda #<charset                   ; character set -> RAM (4 pages, also
        sta ptr                         ; from bank 1)
        lda #>charset
        sta ptr+1
        lda #<CHARRAM
        sta dst
        lda #>CHARRAM
        sta dst+1
        ldx #4
        ldy #0
@ch:    lda (ptr),y
        sta (dst),y
        iny
        bne @ch
        inc ptr+1
        inc dst+1
        dex
        bne @ch
        lda #3                          ; sound effects -> RAM (from bank 3, v50)
        sta CARTBANK
        lda #<__SFXDATA_LOAD__
        sta ptr
        lda #>__SFXDATA_LOAD__
        sta ptr+1
        lda #<__SFXDATA_RUN__
        sta dst
        lda #>__SFXDATA_RUN__
        sta dst+1
        ldx #>(__SFXDATA_SIZE__ + 255)
        ldy #0
@sx:    lda (ptr),y
        sta (dst),y
        iny
        bne @sx
        inc ptr+1
        inc dst+1
        dex
        bne @sx
        lda #BANK_PLAY                  ; rooms and the code in bank 0
        sta CARTBANK                    ; (CODE0): bank 0, for play

        lda #<dlist
        sta SDLSTL
        lda #>dlist
        sta SDLSTL+1
        lda #>CHARRAM
        sta CHBAS
        lda #COL_PF0
        sta COLOR0
        lda #COL_PF1
        sta COLOR1
        lda #COL_PF2
        sta COLOR2
        lda #COL_PF3                    ; lift pipe metal (inverse characters)
        sta COLOR3
        lda #COL_BAK
        sta COLOR4
        lda #COL_P0
        sta PCOLR0
        lda #COL_P1
        sta PCOLR1
        lda #COL_P2
        sta PCOLR2
        lda #COL_P3
        sta PCOLR3

        lda #>PMG
        sta PMBASE
        lda #0
        sta SIZEP0
        sta SIZEP1
        sta SIZEP2
        lda #$55                        ; missiles: double width (second lift)
        sta SIZEM
        lda #1                          ; elevator: double width (16 px)
        sta SIZEP3
        lda #$11                        ; players in front of the playfield;
        sta GPRIOR                      ; missiles as a 5th player (PF3 grey)
        lda #3                          ; players + missiles on
        sta GRACTL

        ldx #2                          ; the three heroes where they start,
@hs:    lda hero_x0,x                   ; each in his own room (v55)
        sta hx0,x
        lda hero_y0,x
        sta hy0,x
        lda hero_r0,x
        sta hroom,x
        dex
        bpl @hs
        lda #HERO_HP                    ; every hero's hits
        sta hhp0
        sta hhp1
        sta hhp2
        sta hp
        lda #0                          ; Jake in control
        sta act
        lda hx0
        sta px
        lda hy0
        sta py
        sta old_py
        sta ftop
        lda hroom
        sta room
        jsr SetRoom                     ; lifts wait at the bottom
        lda ev_y
        sta old_ev_y
        sta vy0
        lda e2_y
        sta old_e2_y
        sta vy1
        lda #6                          ; draw the whole room now
        sta xfer
@cp:    jsr Transfer
        lda xfer
        bne @cp

        ldy #0                          ; the OS's font -> RAM (v51), and the
@fn:    lda $E000,y                     ; status line's two icons into it
        sta FONTRAM,y
        lda $E100,y
        sta FONTRAM+$100,y
        lda $E200,y
        sta FONTRAM+$200,y
        lda $E300,y
        sta FONTRAM+$300,y
        iny
        bne @fn
        ldy #15
@ic:    lda icon_glyphs,y
        sta FONTRAM + $41 * 8,y
        dey
        bpl @ic
        jsr StatusInit                  ; the status line's text
        lda #<Dli                       ; its display list interrupt
        sta VDSLST
        lda #>Dli
        sta VDSLST+1
        lda #7                          ; deferred vertical blank -> Vbi
        ldx #>Vbi
        ldy #<Vbi
        jsr SETVBV
        lda #$C0                        ; VBI and DLI
        sta NMIEN
        lda #$3E                        ; normal playfield, single-line PMG, DL on
        sta SDMCTL

; ---------------------------------------------------------------------------
; Main loop: exactly one step per displayed frame.
Main:
        lda #0
        sta vbi_done
@wait:  lda vbi_done
        beq @wait
        lda oof                         ; hit: the "oof" first, play paused
        beq @go
        jsr PlayOof
        jmp Main
@go:    lda warp                        ; (tests: the heroes placed anew)
        beq @nw
        jsr Place
@nw:    jsr ReadInput
        lda xfer
        beq @play
        jsr Transfer                    ; new room: draw it, play paused
        jmp @anim
@play:  lda nlifts
        beq @one
        jsr Elevator
        jsr TwoLifts
        bne @one
        jsr SwapLift
        jsr Elevator
        jsr SwapLift
@one:   jsr Combat
        lda dead
        beq @alive
        jsr DeathStep                   ; squashed: no movement, count down
        jmp @anim
@alive: jsr Switch
        lda xfer
        bne @anim                       ; switched: paused while redrawing
        jsr Physics
        jsr Squash
@anim:  jsr Barrier
        jsr DrawCrate
        jsr Status
        jsr Animate
        jsr DrawWaves
        lda ev_y                        ; lift tops for the VBI (lcur = 0 here)
        sta vy0
        lda e2_y
        sta vy1
        inc frames
        bne Main
        inc frames+1
        jmp Main

; (the boot runs straight on into Main: nothing may sit between them)

; ---------------------------------------------------------------------------
; SetRoom: make 'room' current: its lifts (reset to waiting at the bottom)
; and pipes; Jake's position now becomes where he respawns in it.
SetRoom:
        ldx room
        lda rm_nl,x
        sta nlifts
        ldy #0                          ; lift 0 at [room], lift 1 at [NROOMS + room]
@lift:  lda rm_ev_x,x
        sta l_x,y
        lda rm_ev_top,x
        sta l_top,y
        lda rm_ev_bot,x
        sta l_bot,y
        lda rm_ev_wb,x
        sta l_wb,y
        lda rm_ev_wt,x
        sta l_wt,y
        lda rm_pipe,x
        sta l_pipe,y
        txa
        clc
        adc #NROOMS
        tax
        iny
        cpy #2
        bne @lift
        lda l_bot                       ; both lifts wait at the bottom
        sta ev_y
        lda l_bot+1
        sta e2_y
        lda l_wb
        sta ev_t
        lda l_wb+1
        sta e2_t
        lda #0
        sta ev_s
        sta e2_s
        sta on_ev
        sta lcur
        jsr LoadLift
        lda #0                          ; combat: no shots flying
        sta s_on
        sta e_on
        sta e_cd
        sta d_hp
        sta d_boom
        sta d_flash
        sta d_wp
        sta locked
        sta bar_t
        sta bar_d
        sta aiming
        sta pend
        sta slam
        sta wv_t
        sta wl_on
        sta wr_on
        sta sn_on
        sta sn_boom
        sta sn_leg
        sta sn_wait
        sta kick
        sta charge
        sta mwin
        sta bpush
        sta pushv
        sta own
        sta own+1
        ldx room
        lda rm_bcol,x                   ; the room's crate (if any): where it
        bmi @nbx                        ; was left (v48, Josh)
        clc
        adc rcoff,x
@nbx:   sta bcol
        lda rm_brow,x
        sta brow
        lda #$FF
        sta obcol                       ; (not drawn yet)
        lda rm_sentry,x                 ; the room's sentry (if any): walking
        sta sentryrm                    ; right from its stretch's left end,
        lda rm_sn_x1,x                  ; unless already knocked over
        sta sn_x
        lda rm_sn_y,x
        sta sn_feet
        sec
        sbc #16
        sta sn_top
        lda #1
        sta sn_dir
        lda sentryrm
        beq @nosn
        lda rsolved,x
        bne @nosn
        lda #1
        sta sn_on
@nosn:
        lda rm_pf3,x                    ; PF3: the pipes' grey, or (combat
        sta COLOR3                      ; rooms) the laser color
        lda rm_wp0,x                    ; the room's drone (if any) starts at
        sta dr_wp0                      ; the first point of its path
        lda rm_nwp,x
        sta dr_nwp
        ldy dr_wp0
        lda wp_x,y
        sta d_x
        lda wp_y,y
        sta d_y
        lda rm_drone,x
        beq @nod
        lda rsolved,x
        bne @nod                        ; already destroyed
        lda #DRONE_HP
        sta d_hp
        lda #1
        sta locked
@nod:   lda #0                          ; player 3 and missiles start empty
        tay
@pm:    sta P3MEM,y
        sta MMEM,y
        iny
        bne @pm
        sta os_on
        sta ob_on
        lda #$11                        ; missiles as a fifth player: one color
        sta GPRIOR                      ; (PF3) for every shot and bomb
        ldx room
        lda room_lo,x                   ; collision reads the room's map
        sec
        sbc #<SCREEN
        sta rmoff
        lda room_hi,x
        sbc #>SCREEN
        sta rmoff+1
        lda px
        sta ent_x
        lda py
        sta ent_y
        rts

; LoadLift: the working lift values (ev_x, ev_r, ...) for lift lcur
LoadLift:
        ldx lcur
        lda l_x,x
        sta ev_x
        clc
        adc #EV_W - 1
        sta ev_r
        clc
        adc #1
        sta ev_end
        lda ev_x
        clc
        adc #EV_W / 2
        sta ev_mid
        lda ev_x
        sec
        sbc #7
        sta ev_l7
        lda l_top,x
        sta ev_top
        lda l_bot,x
        sta ev_bot
        lda l_wb,x
        sta ev_wb
        lda l_wt,x
        sta ev_wt
        lda l_pipe,x
        sta pipe_col
        rts

; SwapLift: make the other lift the current one: its state into ev_y,
; ev_t, ev_s, ev_dy, lov (and back), its values into ev_x... Every lift rule
; is written for "the lift" (ev_*); with two lifts each rule runs, swaps,
; runs again and swaps back.
SwapLift:
        ldx ev_y
        ldy e2_y
        stx e2_y
        sty ev_y
        ldx ev_t
        ldy e2_t
        stx e2_t
        sty ev_t
        ldx ev_s
        ldy e2_s
        stx e2_s
        sty ev_s
        ldx ev_dy
        ldy e2_dy
        stx e2_dy
        sty ev_dy
        ldx lov
        ldy lov2
        stx lov2
        sty lov
        lda lcur
        eor #1
        sta lcur
        jmp LoadLift

; TwoLifts: Z clear (bne) if the room has a second lift
TwoLifts:
        lda nlifts
        cmp #2
        rts

; Transfer: while xfer > 0 play is paused (the main loop skips the lift and
; Jake's movement) and each frame does one slice of the redraw:
;   xfer 6..3: copy one page (of 4) of the current room's map to the screen
;   xfer 2, 1: draw the first, then the second waiting hero
; (one slice per frame keeps every frame inside its time). Going through a
; door starts at 6 with the picture off; switching heroes starts at 2.
Transfer:
        lda xfer                        ; count this frame's slice first (the
        dec xfer                        ; state is then right even while the
        cmp #3                          ; slow drawing runs on)
        bcc @heroes
        ldx room
        lda room_lo,x
        sta ptr
        lda room_hi,x
        sta ptr+1
        lda #<SCREEN
        sta dst
        lda #>SCREEN
        sta dst+1
        lda #5                          ; page = 6 - xfer (before this frame's
        sec                             ; count)
        sbc xfer
        pha
        clc
        adc ptr+1
        sta ptr+1
        pla
        clc
        adc dst+1
        sta dst+1
        ldy #0                          ; (the last page runs past the 960
@cp:    lda (ptr),y                     ; bytes; that part is off screen)
        sta (dst),y
        iny
        bne @cp
        lda xfer                        ; last page (rows 19-23) drawn: a
        cmp #2                          ; barred door already opened?
        bne @x2
        ldx room
        lda rbroke,x                    ; (cracked plates already broken?)
        beq @nb
        jsr OpenCracks
        ldx room
@nb:    lda rm_drone,x
        beq @x2
        lda locked
        bne @x2
        jmp OpenBarrier
@x2:    rts
@heroes:
        ldx act
        jsr NextHero
        cmp #2                          ; (A = xfer still)
        beq @first
        jsr NextHero
@first: stx hh
        lda xfer                        ; slot: 0 for the first (xfer now 1),
        eor #1                          ; 1 for the second (xfer now 0)
        sta slot
        jsr DrawHero
        lda xfer
        bne @x
        lda #$3E                        ; picture back on
        sta SDMCTL
@x:     rts

; ---------------------------------------------------------------------------
; Combat: the room's drone flies its path and attacks; the hero's shot
; flies; fire shoots. Runs every frame of play (also while the hero is
; dead), before he moves.
DRONE_HP    = 3
HERO_HP     = 2             ; enemy hits a hero takes; the next one zaps him
INV_FR      = 60            ; frames he blinks (can't be hit) after a hit
BOMB_V      = 2             ; bomb falls 2 px/frame
ESHOT_V     = 2             ; the drone's shot flies 2 px/frame
BOMB_CD     = 30            ; frames between the drone's attacks
ESHOT_CD    = 45
SHOT_V      = 3             ; the hero's shot flies 3 px/frame
FLASH_FR    = 8
BOOM_FR     = 48
BARGLYPH    = CHARRAM + BARRIER * 8   ; the barrier's glyph (RAM: it moves)
LIVEGLYPH   = CHARRAM + LIVE * 8      ; live floor's (it moves too)
DOOR_DELAY  = 75            ; frames (1.25 s) from the explosion to the door opening
SHOOT_POSE  = 10            ; frames of a shot's pose (2 arm out, then recoil)
AIM_MIN     = 4             ; frames the arm is out before a shot leaves it
UP_GRACE    = 3             ; pushed up: shoot on the 3rd frame, so a diagonal push
                            ; whose side arrives a frame or two late still counts
DIAG_V      = 2             ; a diagonal shot: 2 px across and 2 up a frame
SLAM_WIND   = 8             ; the strike: slam_t starts here as he lands...
SLAM_END    = 20            ; ...and he's planted till 20 (12 frames)
WAVE_V      = 2             ; the shockwave: each front 2 px a frame
WAVE_T      = 12            ; ...for 12 frames (24 px each way)
WAVE_T_DIVE = 18            ; ...18 after a dive (36 px)
; Ace's melee (Josh, 2026-12-03): the jet hop kick - armed in the air (fire
; held + stick left or right), it goes off as he lands: a long, low arc his
; way at a set speed, foot out (knocks a sentry over; crosses what a jump can't)
KICK_VX     = $0200         ; 2 px a frame across
KICK_NVX    = $10000 - KICK_VX
KICK_VY     = $10000 - $01C0    ; off the floor at 1.75 px a frame up
KICK_G      = $18           ; its own light gravity, rising and falling
; Max's melee (Josh, 2026-12-03): on the ground, fire held - the stick one
; way then the other within CHARGE_WIN frames: the shoulder charge, the
; second way; pressed against a crate, the stick towards it: the push
CHARGE_VX   = $0300         ; 3 px a frame...
CHARGE_NVX  = $10000 - CHARGE_VX
CHARGE_FR   = 14            ; ...for 14 frames (~42 px; v48, Josh: no charging from a safe distance)
CHARGE_WIN  = 12            ; the forward push within 12 frames of the back one
PUSH_FR     = 8             ; frames per cell pushed
Combat:
        jsr DoorStep
        jsr DroneStep
        jsr SentryStep
        jsr EnemyStep
        jsr ShotStep
        jsr SlamStep
        jsr KickStep
        jsr ChargeStep
        jsr FireStep
        jmp DoorTouch

; DroneStep: the drone flies its path, hurts on touch, and attacks
DroneStep:
        lda d_hp                        ; ---- the drone ----
        bne @live
        lda d_boom                      ; exploding
        beq @done
        dec d_boom
        jmp @done
@live:  lda d_wp                        ; fly 1 px toward its next point
        clc
        adc dr_wp0
        tax
        lda d_x
        cmp wp_x,x
        beq @xok
        bcs @xl
        inc d_x
        bne @xok
@xl:    dec d_x
@xok:   lda d_y
        cmp wp_y,x
        beq @yok
        bcs @yl
        inc d_y
        bne @yok
@yl:    dec d_y
@yok:   lda d_x                         ; there? head for the next point
        cmp wp_x,x
        bne @flash
        lda d_y
        cmp wp_y,x
        bne @flash
        inc d_wp
        lda d_wp
        cmp dr_nwp
        bne @flash
        lda #0
        sta d_wp
@flash: lda d_flash
        beq @nf
        dec d_flash
@nf:    lda dead                        ; touching him hurts
        bne @atk
        jsr DroneTouches
        beq @atk
        jsr HeroHit
@atk:   jmp DroneAttack
@done:  rts

; DroneAttack: bomb him if he's below it, shoot him if he's level with it
DroneAttack:
        lda e_cd                        ; attack: bomb him if he's below it,
        beq @can                        ; shoot him if he's level with it
        dec e_cd
@r:     rts
@can:   lda e_on
        bne @r
        lda dead
        bne @r
        jsr BoxTop                      ; below it, centres within 8 px?
        sta tmp
        lda d_y
        clc
        adc #7
        cmp tmp
        bcs @level
        lda px
        sec
        sbc d_x                         ; (px+3) - (d_x+3)
        clc
        adc #7                          ; within -7..+7 -> 0..14
        cmp #15
        bcs @done
        lda d_x
        clc
        adc #3
        sta e_x
        lda d_y
        clc
        adc #8
        sta e_y
        lda #0
        sta e_vx
        lda #BOMB_V
        sta e_vy
        SFX "BOMB"
        lda #BOMB_CD
        bne @fired
@level: lda py                          ; level: his box and its 8 lines overlap
        clc
        adc #19
        cmp d_y
        bcc @done
        lda #0
        sta e_vy
        lda d_y
        clc
        adc #3
        sta e_y
        lda px
        cmp d_x
        bcc @shl
        lda d_x                         ; he's to the right
        clc
        adc #8
        sta e_x
        lda #ESHOT_V
        bne @she
@shl:   lda d_x
        sec
        sbc #2
        sta e_x
        lda #<-ESHOT_V
@she:   sta e_vx
        SFX "ESHOT"
        lda #ESHOT_CD
@fired: sta e_cd
        lda #1
        sta e_on

@done:  rts

; EnemyStep: the enemy's shot / bomb flies; it can hit the hero
EnemyStep:
        lda e_on                        ; ---- the enemy's shot / bomb ----
        beq @done
        lda e_x
        clc
        adc e_vx
        sta e_x
        cmp #159
        bcs @eoff                       ; off the screen at the side
        lda e_y
        clc
        adc e_vy
        sta e_y
        cmp #190
        bcs @eoff                       ; off the bottom
        lda e_x
        lsr
        lsr
        sta col
        lda e_vy                        ; leading edge: a bomb's bottom
        beq @ey
        lda #3
@ey:    clc
        adc e_y
        jsr Probe
        bne @eoff                       ; hit something solid
        lda dead
        bne @done
        lda inv
        bne @done                       ; blinking: it passes through him
        jsr EnemyHits
        beq @done
        jsr HeroHit
@eoff:  lda #0
        sta e_on

@done:  rts

; ShotStep: the hero's shot flies; it can hit the drone
ShotStep:
        lda s_on                        ; ---- the hero's shot ----
        bne @on
        rts
@on:    lda s_dir                       ; (3, 4: diagonal; $FF is left)
        cmp #3
        beq @dg
        cmp #4
        bne @nd
@dg:    lda s_y                         ; diagonal: up 2...
        sec
        sbc #DIAG_V
        sta s_y
        cmp #192
        bcc @dx
        jmp @soff                       ; off the top
@dx:    lda s_dir                       ; ...and 2 across
        cmp #3
        bne @dl
        lda s_x
        clc
        adc #DIAG_V
        jmp @sm
@dl:    lda s_x
        sec
        sbc #DIAG_V
        jmp @sm
@nd:    cmp #2
        bne @sh
        lda s_y                         ; up
        sec
        sbc #SHOT_V
        sta s_y
        cmp #192
        bcc @sp
        jmp @soff                       ; off the top
@sh:    lda s_dir
        bmi @sl
        lda s_x
        clc
        adc #SHOT_V
        jmp @sm
@sl:    lda s_x
        sec
        sbc #SHOT_V
@sm:    sta s_x
        cmp #159
        bcs @soff                       ; off the screen (either side)
@sp:    lda s_x
        lsr
        lsr
        sta col
        lda s_y
        jsr Probe
        bne @soff                       ; hit something solid
        lda sn_on                       ; the sentry: armoured, it bounces off
        beq @nsn
        lda s_x
        sta h_x0
        clc
        adc #1
        sta h_x1
        lda s_y
        sta h_y0
        ldx #1
        lda s_dir
        cmp #1
        beq @hb
        cmp #$FF
        beq @hb
        ldx #3
@hb:    txa
        clc
        adc s_y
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
        lda #DOOR_DELAY
        sta bar_d
@soff:  lda #0
        sta s_on

@done:  rts

; DoorStep: after the drone is destroyed, the barrier stays DOOR_DELAY
; frames, then opens (dissolving, with its sound)
DoorStep:
        lda bar_d
        beq @x
        dec bar_d
        bne @x
        lda #0
        sta locked
        lda #32
        sta bar_t
        SFX "DOOR"
@x:     rts

; DoorTouch: the energy barrier kills on touch, like a second shot (Josh,
; v26): pressed against it (it's solid while locked, so he stops at px 149,
; his box right next to column 39) with his box beside its rows 19-21.
BAR_PX     = 39 * 4 - 7     ; px when his box touches the barrier
BAR_TOP    = 19 * 8
BAR_BOT    = 22 * 8 - 1
DoorTouch:
        lda locked
        beq @x
        lda dead
        bne @x
        lda px
        cmp #BAR_PX
        bcc @x
        cmp #160
        bcs @x
        lda py
        clc
        adc #19
        cmp #BAR_TOP
        bcc @x
        jsr BoxTop
        cmp #BAR_BOT + 1
        bcs @x
        lda #1                          ; fried (Josh, after v39: its own
        sta dead                        ; death - a sizzle, a cloud of smoke)
        lda #2
        sta dtype
        lda #0
        sta dead_t
        sta hp
@x:     rts

; FireStep: blinking counts down; fire aims and shoots (Josh, v20-v22):
;   fire held     -> never a jump (the stick's up push shoots instead)
;   fire pressed  -> arm out (aiming 1): planted on the ground (the stick
;                    only turns him)
;   fire let go   -> the shot leaves the fist, the arm recoils (the arm is
;                    out at least AIM_MIN frames first, so it always shows)
;   fire held + stick pushed up -> a shot straight up, at once; the arm
;                    stays raised (aiming 3) and each new push shoots again;
;                    letting go then just lowers the arm
; aiming 2: pushed up while his last shot still flies (it goes when gone).
; Runs before Physics, so it can take the stick away from it.
FireStep:
        lda inv                         ; ---- blinking after a hit ----
        beq @fi
        dec inv
@fi:    lda dead
        beq @al
        lda #0                          ; dead: no aiming
        sta aiming
        sta pend
        rts
@al:    lda fprev                       ; fire held: no jumping, ever
        beq @nf
        lda #0
        sta jbuf
@nf:    lda slam                        ; (slamming, hopping, charging: no gun)
        ora kick
        ora charge
        bne @r0
        lda aiming
        bne @aim
        lda fedge                       ; ---- fire pressed: arm out ----
        beq @r0
        jsr TwoLifts
        bne @go                         ; (a 2-lift room has no missiles free)
@r0:    rts
@go:    lda #1
        sta aiming
        lda #0
        sta aim_t
        sta pend
        sta mwin
        lda dir                         ; (a side already held doesn't count)
        sta mprev
@aim:   lda act                         ; Jake: fire held + down in the air:
        bne @nd                         ; the dive (Josh, after v45: the same
        lda grounded                    ; order as Ace's hop - jump, fire, then
        bne @nd                         ; the way to go)
        lda aiming
        cmp #1
        bne @nd
        lda down_held
        beq @nd
        lda #2
        sta slam
        lda #<MAX_FALL
        sta vy_l
        lda #>MAX_FALL
        sta vy_h
        lda #0
        sta aiming
        sta pend
        rts
@nd:    lda #0                          ; ---- aiming: down doesn't duck ----
        sta down_held
        inc aim_t
        bne @t
        dec aim_t                       ; (stops at 255)
@t:     lda dir                         ; (the stick's side, before planting)
        sta rawdir
        lda act                         ; Ace: fire + sideways in the air arms
        cmp #1                          ; the jet hop (no shot)
        bne @nk
        lda grounded
        bne @nk
        lda aiming
        cmp #1
        bne @nk
        lda upedge
        bne @nk
        lda rawdir
        beq @nk
        sta kdir
        lda #1
        sta kick
        lda #0
        sta aiming
        sta pend
        rts
@nk:    jsr MaxAim                      ; Max: the charge, or the push
        bcc @nm
        rts
@nm:    lda grounded                    ; planted: the stick only turns him
        beq @np
        lda dir
        beq @np
        ldx #0
        cmp #1
        beq @fc
        inx
@fc:    stx facing
        lda #0
        sta dir
@np:    lda fprev                       ; still held: pushed up = shoot up
        beq @rel
        lda upedge
        beq @hu
        lda #2                          ; (2: wants up - if his last shot is
        sta aiming                      ; still flying, it goes when it's gone)
        lda #0
        sta pend
@hu:    lda aiming
        cmp #2
        bne @x
        lda pend                        ; count to UP_GRACE (and stay there)
        cmp #UP_GRACE
        bcs @g
        inc pend
        lda pend
        cmp #UP_GRACE
        bcc @x
@g:     lda held
        beq @x
        lda s_on
        bne @x                          ; one shot at a time
        jmp ShootUp
@rel:   lda aiming                      ; let go after shooting up: arm down
        cmp #1
        bne @end
        lda #1                          ; let go: shoot when the arm is out
        sta pend
        lda aim_t
        cmp #AIM_MIN
        bcc @x
@end:   lda #0
        sta pend
        ldx aiming
        sta aiming
        dex
        bne @x
        lda s_on
        bne @x                          ; one shot at a time
        jmp ShootOut
@x:     rts

; ShootUp: a shot straight up from the raised hand - or, with the stick
; pushed up-left / up-right, diagonally from the fist up by his face
; (Josh, after v29). The arm stays raised while fire is held.
ShootUp:
        SFX "PEW"
        lda #0
        sta pend
        lda #1
        sta s_on
        lda #SHOOT_POSE
        sta shoot_t
        lda rawdir
        bne @dg
        lda #3                          ; ---- straight up ----
        sta aiming
        lda #2
        sta s_dir
        lda #1
        sta shoot_up
        lda py
        sec
        sbc #4
        sta s_y
        lda px
        ldy facing
        bne @fu
        clc
        adc #6
@fu:    sta s_x
        rts
@dg:    lda #4                          ; ---- diagonally ----
        sta aiming
        lda #2
        sta shoot_up
        lda py
        sta s_y
        lda rawdir
        bmi @dl
        lda #0
        sta facing
        lda #3
        sta s_dir
        lda px
        clc
        adc #10
        sta s_x
        rts
@dl:    lda #1
        sta facing
        lda #4
        sta s_dir
        lda px
        sec
        sbc #4
        sta s_x
        rts

; ShootOut: a shot out of the fist of the outstretched arm, the way he faces
ShootOut:
        SFX "PEW"
        lda #1
        sta s_on
        lda #SHOOT_POSE
        sta shoot_t
        lda #0
        sta shoot_up
        ldx #1
        lda px
        clc
        adc #10
        ldy facing
        beq @fr
        ldx #$FF
        lda px
        sec
        sbc #4
@fr:    sta s_x
        stx s_dir
        lda ducking                     ; fist height: lower when squatting
        beq @fs
        lda #14
        bne @fy
@fs:    lda #7
@fy:    clc
        adc py
        sta s_y
        rts

; PlayOof: Josh's recorded "oof" (assets/audio/oof.nib, bank 2) through
; POKEY channel 1 in volume-only mode: 4-bit samples, one every 2 scanlines
; (7850 Hz), timed by WSYNC. Play is paused meanwhile: the VBI is switched
; off (it reads nothing from the switched bank, but it would break the
; timing) and switched back on before the frame's own VBI is due. Starts at
; a fixed line, so the pause is always the same: OOF_FRAMES steps (this one
; and 15 more VBIs that never come). The model counts the same.
OOF_BYTES  = 1001           ; 2002 samples = 4004 lines (tools/citadel/make_sound.py)
; the idle lines' jobs (OofJob): a sample every 2 lines, or 3 now and then
; (on the busiest lines the loop's work runs over) - so each job has a
; window of lines (VCOUNT: line / 2), checked in every idle slot:
OOF_V0     = 112            ; the status line's set-up: lines 224-227 (blank;
                            ;  its text from 228)
OOF_V1     = 4              ; the room back, in two halves: lines 8-29 (blank,
OOF_V1E    = 15             ;  the playfield from 32)
OOF_SYNC   = 50             ; start on line 100 (VCOUNT 50): ends on line 174,
                            ; 15 frames on, well before the VBI at 248
PlayOof:
@vb:    lda VCOUNT                      ; wait for the frame's end (its status
        cmp #120                        ; line drawn, the VBI still to come)...
        bcc @vb
        lda #0
        sta oof
        sta NMIEN                       ; no VBI while it plays
        jsr StIconsOff                  ; ...the room's look back (the loop below
        sei                             ; sets the status line up, v54)
        lda #BANK_SOUND
        sta CARTBANK
        lda #<oof_sample
        sta ptr
        lda #>oof_sample
        sta ptr+1
        lda #<OOF_BYTES
        sta dst
        lda #>OOF_BYTES
        sta dst+1
        lda #0
        sta AUDCTL
        ldx #7                          ; every other sound stops
@mute:  sta AUDF1,x
        dex
        bpl @mute
        ldx #3
@stop:  sta sfx_ph,x
        sta sfx_req,x
        dex
        bpl @stop
        lda #OOF_V0                     ; (the idle lines' jobs: the first, the
        sta vjob                        ;  status line's)
        lda #OOF_V0 + 2
        sta vend
        lda #0
        sta oph
@sync:  lda VCOUNT
        cmp #OOF_SYNC
        bne @sync
        ldy #0
@lp:    lda (ptr),y                     ; two samples per byte, high nibble first
        tax
        lsr
        lsr
        lsr
        lsr
        ora #$10
        sta osmp
        sta WSYNC                       ; (a sample every other line - about:
        lda VCOUNT                      ; the line between is idle. v54: in the
        cmp vjob                        ; next job's window of lines it sets the
        bcc @n1                         ; status line up, or puts the room back,
        cmp vend                        ; as the DLI and VBI would - interrupts
        bcs @n1                         ; are off)
        jsr OofJob
@n1:    sta WSYNC
        lda osmp
        sta AUDC1
        txa
        and #$0F
        ora #$10
        sta osmp
        sta WSYNC
        lda VCOUNT
        cmp vjob
        bcc @n2
        cmp vend
        bcs @n2
        jsr OofJob
@n2:    sta WSYNC
        lda osmp
        sta AUDC1
        iny
        bne @c
        inc ptr+1
@c:     lda dst                         ; one byte fewer
        bne @d
        dec dst+1
@d:     dec dst
        lda dst
        ora dst+1
        bne @lp
        lda #0
        sta AUDC1                       ; silent
        sta vbi_done
        lda #BANK_PLAY
        sta CARTBANK
        lda #$C0                        ; the VBI (and the status line's DLI) again
        sta NMIEN
        cli
        rts

; OofJob (PlayOof's idle lines, interrupts off; fixed bank - bank 2 is
; in; A, the next sample, kept): in turn - just above the status line:
; what its DLI sets up; in the top blank lines: the room's look back (the
; VBI's copies), in two halves (each fits its idle line). Lines as NTSC
; (262), as PlayOof's timing.
OofJob:
        pha
        lda oph
        beq @st
        cmp #1
        beq @r1
        lda sv_hp0                      ; (half 2)
        sta HPOSP0
        sta HPOSP2
        lda sv_hp1
        sta HPOSP1
        lda PCOLR2
        sta COLPM2
        lda #OOF_V0
        sta vjob
        lda #OOF_V0 + 2
        sta vend
        lda #0
        sta oph
        pla
        rts
@r1:    lda CHBAS                       ; (half 1)
        sta CHBASE
        lda COLOR1
        sta COLPF1
        lda COLOR2
        sta COLPF2
        lda PCOLR0
        sta COLPM0
        lda PCOLR1
        sta COLPM1
        lda #2                          ; (half 2: the next idle line)
        sta oph
        pla
        rts
@st:    lda #>FONTRAM                   ; (the status line)
        sta CHBASE
        lda #COL_STATBG
        sta COLPF2
        lda #COL_STATFG
        sta COLPF1
        lda #COL_STHEART
        sta COLPM0
        sta COLPM1
        sta COLPM2
        lda st_hpos
        sta HPOSP0
        lda st_hpos+1
        sta HPOSP1
        lda st_hpos+2
        sta HPOSP2
        lda #OOF_V1
        sta vjob
        lda #OOF_V1E
        sta vend
        lda #1                          ; (X untouched: it holds the byte's
        sta oph                         ;  second sample)
        pla
        rts

; HeroHit: an enemy hit the hero: one hit fewer; the last one zaps him
HeroHit:
        dec hp
        bne @ok
        lda #1
        sta dead
        sta dtype
        lda #0
        sta dead_t
        rts
@ok:    lda #INV_FR
        sta inv
        lda #1                          ; "oof!" (Josh's voice), next step
        sta oof
        rts

; DroneTouches: A = 1 if the living drone (d_x..+7, d_y..+7) overlaps his
; box and he isn't blinking
DroneTouches:
        lda inv
        bne @no
        lda d_x
        clc
        adc #7
        cmp px                          ; drone right >= box left (px+1)?
        beq @no
        bcc @no
        lda px
        clc
        adc #6
        cmp d_x                         ; box right >= drone left?
        bcc @no
        lda d_y
        clc
        adc #7
        sta tmp
        jsr BoxTop
        cmp tmp                         ; box top <= drone bottom?
        beq @y1
        bcs @no
@y1:    lda py
        clc
        adc #19
        cmp d_y                         ; box bottom >= drone top?
        bcc @no
        lda #1
        rts
@no:    lda #0
        rts

; EnemyHits: A = 1 if the enemy's shot / bomb overlaps his box
EnemyHits:
        lda e_x
        clc
        adc #1
        cmp px                          ; its right >= box left (px+1)?
        beq @no
        bcc @no
        lda px
        clc
        adc #6
        cmp e_x                         ; box right >= its left?
        bcc @no
        lda e_vy                        ; its bottom: +3 bomb, +1 shot
        beq @s1
        lda #2
@s1:    clc
        adc #1
        adc e_y
        sta tmp
        jsr BoxTop
        cmp tmp                         ; box top <= its bottom?
        beq @y1
        bcs @no
@y1:    lda py
        clc
        adc #19
        cmp e_y                         ; box bottom >= its top?
        bcc @no
        lda #1
        rts
@no:    lda #0
        rts

; ShotHits: A = 1 if the hero's shot (s_x..+1, s_y..+1, or +3 going up)
; overlaps the living drone (d_x..+7, d_y..+7)
ShotHits:
        lda d_hp
        beq @no
        lda s_x
        clc
        adc #1
        cmp d_x
        bcc @no
        lda d_x
        clc
        adc #7
        cmp s_x
        bcc @no
        lda s_dir                       ; shot's bottom (4 lines up or diagonal;
        cmp #1                          ; sideways 1 / $FF: 2 lines)
        beq @s1
        cmp #$FF
        beq @s1
        lda #3
        bne @s2
@s1:    lda #1
@s2:    clc
        adc s_y
        cmp d_y
        bcc @no
        lda d_y
        clc
        adc #7
        cmp s_y
        bcc @no
        lda #1
        rts
@no:    lda #0
        rts

; ---------------------------------------------------------------------------
.segment "CODE0"            ; (bank 0: switched in all through play)

; Barrier (CODE0 since v54: the fixed bank is full): the dissolve once the room is done: every 8 frames a thinner
; stage (glyphs 29-31), then gone (graphics only).
Barrier:
        lda frames                      ; live floor: its arcs crawl the same
        and #3                          ; way, always (Josh, 2026-12-03)
        bne @lv
        ldx LIVEGLYPH
        ldy #0
@lr:    lda LIVEGLYPH+1,y
        sta LIVEGLYPH,y
        iny
        cpy #7
        bne @lr
        stx LIVEGLYPH+7
@lv:    lda locked                      ; shut: the energy crawls up the door
        beq @nc                         ; (Josh, v27): its glyph's 8 rows turn
        lda frames                      ; one row up every 4 frames
        and #3
        bne @nc
        ldx BARGLYPH
        ldy #0
@rot:   lda BARGLYPH+1,y
        sta BARGLYPH,y
        iny
        cpy #7
        bne @rot
        stx BARGLYPH+7
@nc:    lda bar_t
        beq @x
        dec bar_t
        lda bar_t
        and #7
        bne @x
        lda bar_t                       ; 24 -> 29, 16 -> 30, 8 -> 31, 0 -> 0
        beq @g
        lsr
        lsr
        lsr
        sta tmp
        lda #32
        sec
        sbc tmp
@g:     jmp SetBarrier
@x:     rts

; OpenBarrier: the barred door's cells (right wall, rows 19-21) show open
; air (they are already passable: locked = 0). SetBarrier: show code A.
OpenBarrier:
        lda #0
SetBarrier:
        ldx #19
@r:     pha
        lda rowlo,x
        sta ptr
        lda rowhi,x
        sta ptr+1
        pla
        ldy #39
        sta (ptr),y
        inx
        cpx #22
        bne @r
        rts


; SentryStep: the sentry patrols its stretch of floor, 1 px a frame: legs
; of (where it walks to, frames it then stands there), round and round
; (rooms.py; Josh, after v36: less rhythmic). Touching it hurts. Knocked
; over: its explosion runs down.
SentryStep:
        lda sn_boom
        beq @nb
        dec sn_boom
@nb:    lda sn_on
        bne @on
        rts
@on:    lda sn_wait                     ; standing still
        beq @go
        dec sn_wait
        jmp @nf
@go:    ldy room
        lda sn_leg
        clc
        adc rm_sn_p0,y
        tax
        lda sn_px,x                     ; where this leg goes
        cmp sn_x
        beq @arr
        lda #1                          ; a step towards it
        bcs @d
        lda #$FF
@d:     sta sn_dir
        clc
        adc sn_x
        sta sn_x
        and #7                          ; a footfall every 8 px: its clank
        bne @nc
        SFX "SSTEP"
@nc:    lda sn_px,x
        cmp sn_x
        bne @nf
@arr:   lda sn_pw,x                     ; there: it stands, then the next leg
        sta sn_wait
        inc sn_leg
        lda sn_leg
        cmp rm_sn_pn,y
        bcc @nf
        lda #0
        sta sn_leg
@nf:    lda dead
        bne @x
        lda px                          ; his box against it
        sta h_x0
        clc
        adc #6
        sta h_x1
        jsr BoxTop
        sta h_y0
        lda py
        clc
        adc #19
        sta h_y1
        jsr SnHit
        beq @x
        lda kick                        ; Ace's hop into it: knocked over
        cmp #2
        beq @ko
        lda charge                      ; Max's charge: likewise
        bne @ko
        lda slam                        ; diving onto it: he knocks it over
        cmp #2
        bne @hit
@ko:    lda #0
        sta sn_on
        lda #BOOM_FR
        sta sn_boom
        ldy room
        lda #1
        sta rsolved,y
        SFX "BOOM"
        rts
@hit:   lda inv                         ; otherwise touching it hurts
        bne @x
        jmp HeroHit
@x:     rts

; StatusInit: the status line (v50; Josh: at the bottom) - its text, and
; the countdown full (TIME_MIN:00; placeholder, game time)
StatusInit:
        ldx #39
@c:     lda status_tmpl,x
        sta STATUS,x
        dex
        bpl @c
        lda #TIME_MIN
        sta tmin
        lda #0
        sta tsec
        sta tfr
        rts

; Dli (CODE0: interrupts are on only while bank 0 is in): on the room's last row - the status line below it is mode 2 text in
; the OS's own font, its colours (the VBI's shadows put the room's back)
Dli:    pha
        lda #>FONTRAM
        sta WSYNC
        sta CHBASE
        lda #COL_STATBG
        sta COLPF2
        lda #COL_STATFG
        sta COLPF1
        lda GPRIOR                      ; sprites over the text (each icon takes
        ora #1                          ; its sprite's hue)
        sta PRIOR
        lda #COL_STHEART
        sta COLPM0
        sta COLPM1
        sta COLPM2
        lda #COL_STCLOCK
        sta COLPM3
        lda #0
        sta SIZEP0
        sta SIZEP1
        sta SIZEP2
        lda #3                          ; (the clock's: quad width)
        sta SIZEP3
        lda st_hpos
        sta HPOSP0
        lda st_hpos+1
        sta HPOSP1
        lda st_hpos+2
        sta HPOSP2
        lda st_hpos+3
        sta HPOSP3
        pla
        rti

; StIconsOff (PlayOof, interrupts off, at the frame's end): the status
; line's sprites cleared (no DLI to put them under it - they'd show at the
; room's positions), and everything its DLI changed put back for the room
; - font, colours, priority, sprite positions and sizes (v53: the room was
; drawn in the status line's font all through the oof)
StIconsOff:
        lda #0
        ldx #7
@c:     sta P3MEM + ST_ROW,x            ; (the hearts stay: v54, PlayOof sets
                                        ;  the status line up itself)
        sta MMEM + ST_ROW,x
        dex
        bpl @c
        lda CHBAS
        sta CHBASE
        lda COLOR1
        sta COLPF1
        lda COLOR2
        sta COLPF2
        lda GPRIOR
        sta PRIOR
        lda PCOLR0
        sta COLPM0
        lda PCOLR1
        sta COLPM1
        lda PCOLR2
        sta COLPM2
        lda PCOLR3
        sta COLPM3
        lda sv_hp0
        sta HPOSP0
        sta HPOSP2
        lda sv_hp1
        sta HPOSP1
        lda sv_sz1
        sta SIZEP1
        lda sv_hp3
        sta HPOSP3
        lda sv_sz3
        sta SIZEP3
        lda #0
        sta SIZEP0
        sta SIZEP2
        rts

; Status (every frame): the countdown ticks a second every 60 frames,
; stopping at 0:00 (what happens then: later); the hero in control's
; name in inverse.
Status:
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
        ldy #0                          ; the three names
@nm:    ldx st_nm0,y
@ch:    lda STATUS,x
        and #$7F
        cpy act
        bne @pl
        ora #$80                        ; (in control: inverse)
@pl:    sta STATUS,x
        inx
        txa
        cmp st_nm1,y
        bne @ch
        iny
        cpy #3
        bne @nm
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

; KickStep: Ace's jet hop (Josh, 2026-12-03). Armed in the air (FireStep),
; it goes off as he lands: up and away his way at KICK_VX (Physics holds
; the speed and uses KICK_G); done when he lands again or a wall stops him.
; No steering, jumping or ducking meanwhile.
KickStep:
        lda dead
        beq @al
        lda #0
        sta kick
        rts
@al:    lda kick
        beq @x
        cmp #1
        bne @hop
        lda grounded                    ; armed: off he goes as he lands
        beq @x
        lda #2
        sta kick
        lda #<KICK_VY
        sta vy_l
        lda #>KICK_VY
        sta vy_h
        lda #0
        sta grounded
        sta coyote
        sta on_ev
        ldx #0
        lda kdir
        cmp #1
        beq @f
        inx
@f:     stx facing
        SFX "JET"
        jmp @pl
@hop:   lda grounded                    ; hopping: landed again, or a wall
        bne @end                        ; stopped him - done
        lda vx_l
        ora vx_h
        bne @pl
@end:   lda #0
        sta kick
        rts
@pl:    lda #0
        sta dir
        sta jbuf
        sta down_held
@x:     rts

; ChargeStep: Max's shoulder charge (Josh, 2026-12-03), started in
; MaxAim: CHARGE_VX his way (Physics holds it) for CHARGE_FR frames, done
; early if he leaves the ground or a wall stops him; a cracked wall just
; ahead gives way (all the room's cracked cells, as Jake's dive does).
ChargeStep:
        lda dead
        beq @al
        lda #0
        sta charge
        rts
@al:    lda charge
        beq @x
        lda grounded
        beq @end
        lda vx_l
        ora vx_h
        bne @go
@end:   lda #0
        sta charge
        rts
@go:    dec charge
        beq @x
        ldx room
        lda rbroke,x
        bne @pl
        lda cdir                        ; the column just ahead
        bmi @lf
        lda px
        clc
        adc #9
        jmp @cc
@lf:    lda px
        sec
        sbc #2
@cc:    lsr
        lsr
        sta col
        lda py
        jsr CellIs
        bne @brk
        lda py
        clc
        adc #6
        jsr CellIs
        bne @brk
        lda py
        clc
        adc #13
        jsr CellIs
        bne @brk
        lda py
        clc
        adc #19
        jsr CellIs
        beq @pl
@brk:   ldx room                        ; a cracked wall: it gives way
        lda #1
        sta rbroke,x
        jsr OpenCracks
        SFX "CRUMBLE"
@pl:    lda #0
        sta dir
        sta jbuf
        sta down_held
@x:     rts

; MaxAim (FireStep, aiming): Max on the ground, fire held - a push one way
; then the other within CHARGE_WIN frames starts the charge (carry set:
; FireStep is done); otherwise a push into his crate shoves it (Push).
MaxAim:
        lda act
        cmp #2
        bne @no
        lda grounded
        beq @no
        lda aiming
        cmp #1
        bne @no
        lda rawdir
        beq @np
        cmp mprev
        beq @np
        ldx mwin
        beq @first
        clc
        adc mback                       ; (1 + $FF = 0: the opposite way)
        bne @first
        lda #CHARGE_FR                  ; ---- the charge ----
        sta charge
        lda rawdir
        sta cdir
        sta mprev
        ldx #0
        cmp #1
        beq @f
        inx
@f:     stx facing
        lda #0
        sta aiming
        sta pend
        sta mwin
        SFX "CHARGE"
        sec
        rts
@first: lda rawdir
        sta mback
        lda #CHARGE_WIN
        sta mwin
@np:    lda rawdir
        sta mprev
        lda mwin
        beq @pu
        dec mwin
@pu:    jsr Push
@no:    clc
        rts

; Push: Max's power push - pressed flat against the crate (on its floor),
; the stick towards it: every PUSH_FR frames it moves a cell, and he with
; it, if the cells it moves into are open with floor under them.
Push:
        lda bcol
        bpl @p1
@reset: lda #0
        sta bpush
        rts
@p1:    lda rawdir
        beq @reset
        bmi @lft
        lda px                          ; right: px + 7 = bcol * 4
        clc
        adc #7
        sta tmp
        lda bcol
        asl
        asl
        cmp tmp
        bne @reset
        beq @side
@lft:   lda bcol                        ; left: px = bcol * 4 + 7 (box px+1..px+6;
        asl                             ; v48: was + 8, a pixel off - pushing
        asl                             ; left never took)
        clc
        adc #7
        cmp px
        bne @reset
@side:  lda brow                        ; on its floor
        clc
        adc #2
        asl
        asl
        asl
        sta tmp
        lda py
        clc
        adc #20
        cmp tmp
        bne @reset
        lda #4                          ; (his push pose)
        sta pushv
        inc bpush
        lda bpush
        cmp #PUSH_FR
        bcc @x
        lda #0
        sta bpush
        lda bcol
        clc
        adc rawdir
        sta tmp                         ; (the new column: not left of where
        ldx room                        ; it starts - Max can always get
        cmp rm_bcol,x                   ; behind it - nor into the wall)
        bcc @x
        cmp #38
        bcs @x
        ldx rawdir                      ; the column it moves into
        bmi @ll
        lda bcol
        clc
        adc #2
        bne @lc
@ll:    lda tmp
@lc:    sta col
        lda tmp
        pha
        lda brow
        asl
        asl
        asl
        jsr Probe
        bne @no
        lda brow
        clc
        adc #1
        asl
        asl
        asl
        jsr Probe
        bne @no
        lda brow
        clc
        adc #2
        asl
        asl
        asl
        jsr Probe
        beq @no                         ; (no floor there)
        pla
        sta bcol
        ldx room                        ; (remembered for the room)
        sec
        sbc rm_bcol,x
        sta rcoff,x
        lda rawdir
        bmi @ml
        lda px
        clc
        adc #4
        sta px
        jmp @snd
@ml:    lda px
        sec
        sbc #4
        sta px
@snd:   SFX "SCRAPE"
        rts
@no:    pla
@x:     rts

; DrawCrate: the room's crate as 2 x 2 characters (CRATE..CRATE+3), once
; the room is drawn; where it was, the room's own cells come back
DrawCrate:
        lda xfer
        bne @x
        lda bcol
        cmp obcol
        beq @dr
        lda obcol                       ; moved: the room's cells where it was
        bmi @nw
        sta jj
        lda #0
        sta kk
        jsr @cells
@nw:    lda bcol
        sta obcol
@dr:    lda bcol
        bmi @x
        sta jj
        lda #1
        sta kk
@cells: lda brow                        ; kk 0: restore, 1: draw (2 rows x 2)
        tax
        jsr @row
        ldx brow
        inx
@row:   lda rowlo,x
        sta sptr
        clc
        adc rmoff
        sta rptr
        lda rowhi,x
        sta sptr+1
        adc rmoff+1
        sta rptr+1
        txa
        sec
        sbc brow                        ; (0 top, 1 bottom: glyph + 2)
        asl
        clc
        adc #CRATE
        sta tmp
        ldy jj
        lda kk
        beq @rs
        lda tmp
        sta (sptr),y
        iny
        lda tmp
        clc
        adc #1
        sta (sptr),y
        rts
@rs:    lda (rptr),y
        sta (sptr),y
        iny
        lda (rptr),y
        sta (sptr),y
@x:     rts

; SnHit: A = 1 if the box h_x0..h_x1, h_y0..h_y1 overlaps the walking
; sentry (8 x 16, sn_x, sn_top)
SnHit:
        lda h_x1
        cmp sn_x
        bcc @no
        lda sn_x
        clc
        adc #7
        cmp h_x0
        bcc @no
        lda h_y1
        cmp sn_top
        bcc @no
        lda sn_top
        clc
        adc #15
        cmp h_y0
        bcc @no
        lda #1
        rts
@no:    lda #0
        rts

; SlamStep: Jake's melee (Josh, 2026-12-02; after v34: from a jump only).
; Down + fire in the air: he dives, straight down at full speed; as he
; lands, the strike: on cracked plates they break (no wave - he drops
; through); anywhere else a shockwave runs out both ways along the floor
; and knocks a sentry over. Planted till SLAM_END. Diving onto a sentry
; knocks it over too (SentryStep).
SlamStep:
        lda dead
        beq @al
        lda #0
        sta slam
        jmp @wave
@al:    lda slam
        beq @wave
        cmp #2
        bne @gr
        lda grounded                    ; diving: landed?
        beq @fall
        lda #WAVE_T_DIVE
        jsr Strike
        jmp @plant
@fall:  lda #<MAX_FALL
        sta vy_l
        lda #>MAX_FALL
        sta vy_h
        jmp @plant
@gr:    inc slam_t
        lda slam_t
        cmp #SLAM_END
        bcc @plant
        lda #0
        sta slam
@plant: lda slam                        ; planted: no walking, jumping, ducking
        beq @wave
        lda #0
        sta dir
        sta jbuf
        sta down_held
@wave:  lda wv_t                        ; ---- the shockwave ----
        bne @w
        rts
@w:     dec wv_t
        ldx #0
@fr:    stx wvk
        lda w_on,x
        beq @nx
        lda wv_x,x
        clc
        adc wv_dv,x
        sta wv_x,x
        cmp #160
        bcs @kill                       ; off the screen
        lsr
        lsr
        sta col
        lda wv_y                        ; floor under it?
        jsr Probe
        beq @kill
        lda wv_y                        ; a wall in its way?
        sec
        sbc #1
        jsr Probe
        bne @kill
        lda wv_t                        ; spent?
        beq @kill
        lda sn_on                       ; the sentry knocked over?
        beq @nx
        lda wv_y
        cmp sn_feet
        bne @nx
        ldx wvk
        lda wv_x,x
        cmp sn_x
        bcc @nx
        lda sn_x
        clc
        adc #7
        cmp wv_x,x
        bcc @nx
        lda #0
        sta sn_on
        lda #BOOM_FR
        sta sn_boom
        ldy room
        lda #1
        sta rsolved,y
        SFX "BOOM"
        jmp @nx
@kill:  ldx wvk
        lda #0
        sta w_on,x
@nx:    ldx wvk
        inx
        cpx #2
        bne @fr
        rts

wv_dv:  .byte $100 - WAVE_V, WAVE_V

; Strike: he lands from the dive (A = how long its wave would run): cracked
; plates under his feet break (all the room's, at once); anywhere else the
; wave starts from under his middle, both ways
Strike:
        sta wv_t
        lda #1
        sta slam
        lda #SLAM_WIND
        sta slam_t
        lda py
        clc
        adc #20
        sta wv_y
        ldx room
        lda rbroke,x
        bne @nc
        lda px
        clc
        adc #1
        lsr
        lsr
        sta col
        lda wv_y
        jsr CellIs
        bne @brk
        lda px
        clc
        adc #6
        lsr
        lsr
        sta col
        lda wv_y
        jsr CellIs
        beq @nc
@brk:   ldx room                        ; landed on cracked plates: they
        lda #1                          ; break (all the room's), no wave
        sta rbroke,x
        lda #0
        sta wv_t
        jsr OpenCracks
        SFX "CRUMBLE"
        rts
@nc:    lda px
        clc
        adc #3
        and #$FE                        ; (even: the wave's glyphs step 2 px)
        sta wv_l
        sta wv_r
        lda #1
        sta wl_on
        sta wr_on
        SFX "SLAM"
        rts

; OpenCracks: the room's cracked plates (all in one row, rm_cracks) show
; open air
OpenCracks:
        ldx room
        lda rm_crackn,x                 ; (v48: a cracked wall spans rows)
        beq @done
        sta kk
        lda rm_cracks,x
        sta jj
@row:   ldx jj
        jsr @one
        inc jj
        dec kk
        bne @row
@done:  rts
@one:   lda rowlo,x
        sta sptr
        clc
        adc rmoff
        sta rptr
        lda rowhi,x
        sta sptr+1
        adc rmoff+1
        sta rptr+1
        ldy #39
@c:     lda (rptr),y
        cmp #CRACKED
        bne @n
        lda #0
        sta (sptr),y
@n:     dey
        bpl @c
        rts

; VSentry (VBI): player 3 = the sentry at sn_x, sn_top: walking (legs swap
; every 4 px), its explosion, or nothing
VSentry:
        lda #0
        sta SIZEP3
        sta sv_sz3
        lda sn_x
        clc
        adc #48
        sta HPOSP3
        sta sv_hp3
        lda sn_top
        clc
        adc #VOFF
        tax
        ldy #0
        lda sn_on
        beq @boom
        lda sn_x
        and #4
        beq @f
        ldy #16
        bne @f
@boom:  lda sn_boom
        beq @none
        ldy #32
        and #8
        beq @f
        ldy #48
@f:     lda #16
        sta vk
@row:   lda sentry_gfx,y
        sta P3MEM,x
        inx
        iny
        dec vk
        bne @row
        rts
@none:  lda #0
        ldy #16
@clr:   sta P3MEM,x
        inx
        dey
        bne @clr
        rts

; DrawWaves (main loop, after Animate): the shockwave's fronts as
; characters (Josh, after v34: "))" running right, "((" running left, ice
; blue) on the row just above the floor they run on; first the cells drawn
; last time get the room back (if they still show the wave)
DrawWaves:
        lda owr
        jsr WRow
        ldx #1
@er:    lda own,x
        beq @en
        ldy owc,x
        jsr @back
        lda own,x
        cmp #2
        bne @en
        iny
        jsr @back
@en:    lda #0
        sta own,x
        dex
        bpl @er
        lda wv_t
        beq @x
        lda wv_y
        lsr
        lsr
        lsr
        sec
        sbc #1
        sta owr
        jsr WRow
        ldx #1
@dr:    lda w_on,x
        beq @dn
        lda wv_x,x
        lsr
        lsr
        sta owc,x
        tay
        lda wv_x,x
        and #2
        bne @half
        lda wv_g,x                      ; on a cell's edge: the whole pair
        jsr @put
        lda #1
        sta own,x
        bne @dn
@half:  lda wv_g,x                      ; 2 px in: split over two cells
        clc
        adc #1
        jsr @put
        iny
        cpy #40
        bcs @h1
        lda wv_g,x
        clc
        adc #2
        jsr @put
@h1:    lda #2
        sta own,x
@dn:    dex
        bpl @dr
@x:     rts
@put:   pha                             ; (never over a waiting hero's drawing)
        lda (sptr),y
        cmp #HGLYPH
        pla
        bcs @p
        sta (sptr),y
@p:     rts
@back:  cpy #40
        bcs @b
        lda (sptr),y
        cmp #WAVE_GLYPH
        bcc @b
        cmp #WAVE_GLYPH + 6
        bcs @b
        lda (rptr),y
        sta (sptr),y
@b:     rts

wv_g:   .byte WAVE_GLYPH + 3, WAVE_GLYPH  ; left front "((", right front "))"

; WRow: A = row -> sptr (screen) and rptr (the room's map) at its start
WRow:
        tax
        lda rowlo,x
        sta sptr
        clc
        adc rmoff
        sta rptr
        lda rowhi,x
        sta sptr+1
        adc rmoff+1
        sta rptr+1
        rts

; ---------------------------------------------------------------------------
; Three heroes, three places (v55, Josh): each hero is in a room of his own
; (hroom). The hero in control goes to another room through a door, or by
; switching to a hero who waits in another room. A room a hero waits in
; stays frozen while he's away: its moving parts (lifts, drone, shots,
; sentry, the door's delay) are kept in SNAP (32 bytes a room) and put back
; when someone comes into it again.
SNAP    = PMG + $100        ; 8 rooms x 32 bytes, in PMG's unused pages

; what a frozen room keeps: zero-page addresses first, then page 6 (BSS)
snap_a: .byte <ev_y, <ev_t, <ev_s, <e2_y, <e2_t, <e2_s
SNAP_ZP = * - snap_a
        .byte <locked, <d_hp, <d_x, <d_y, <d_wp, <d_flash, <d_boom
        .byte <e_on, <e_x, <e_y, <e_vx, <e_vy, <e_cd
        .byte <s_on, <s_x, <s_y, <s_dir, <bar_d
        .byte <sn_on, <sn_x, <sn_dir, <sn_boom, <sn_leg, <sn_wait
SNAP_N = * - snap_a
.assert SNAP_N <= 32, error, "a frozen room keeps at most 32 bytes"
.assert >locked = 6 && >sn_wait = 6 && >bar_d = 6, error, "snap_a: page 6 assumed"
.assert NROOMS <= 8, error, "SNAP holds 8 rooms"

; GoRoom: A = the room the hero in control goes to. The room he leaves is
; kept (rsnap) if another hero waits in it; the new one is set up - as it
; was kept, if it was - and drawn over the next 6 frames with the picture
; off, play paused (Transfer).
GoRoom: pha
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
        ldx room
        lda rsnap,x
        beq @draw
        lda #0                          ; kept: as it was left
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
        asl
        sta ptr
        lda #>SNAP
        sta ptr+1
        ldy #SNAP_N - 1
        rts

; Place (tests: 'warp' set): the heroes anew where hroom, hx, hy, hface
; say - Jake in control, no room kept, his room set up and drawn afresh.
Place:  ldx #7
        lda #0
        sta warp
@r:     sta rsnap,x
        dex
        bpl @r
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

.segment "CODE"

; ---------------------------------------------------------------------------
; NextHero: X = the hero after X (0 -> 1 -> 2 -> 0).
NextHero:
        inx
        cpx #3
        bne @x
        ldx #0
@x:     rts

; Switch: space bar -> the next hero takes over where he waits; the one
; who was in control waits where he stands. Only standing on solid ground
; (not on the lift, not squatting), and not where his drawing would overlap
; the lift's shaft (so the lift never meets a waiting hero).
Switch:
        lda swreq
        bne @s1
@r:     rts
@s1:    lda grounded
        beq @r
        lda on_ev
        bne @r
        lda ducking
        bne @r
        jsr ShaftClear                  ; his drawing clear of every shaft?
        bne @r
        jsr TwoLifts
        bne @ok
        jsr SwapLift
        jsr ShaftClear
        pha
        jsr SwapLift
        pla
        bne @r
@ok:    jsr EraseHeroes
        ldx act
        lda px
        sta hx0,x
        lda py
        sta hy0,x
        lda facing
        sta hface0,x
        lda hp
        sta hhp0,x
        jsr NextHero
        stx act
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
        ldx act                         ; he waits in another room (v55):
        lda hroom,x                     ; that room, as it was left
        cmp room
        beq @here
        jmp GoRoom
@here:  lda #2                          ; redraw the waiting two over the next
        sta xfer                        ; 2 frames, play paused (Transfer)
        rts

; ShaftClear: A = 0 if his 3 drawn cell columns are clear of the (current)
; lift's shaft, else 1.
ShaftClear:
        lda nlifts
        beq @ok
        lda px
        and #$FC
        sta tmp
        lda ev_r
        cmp tmp
        bcc @ok                         ; all right of the shaft
        lda tmp
        clc
        adc #11
        cmp ev_x
        bcc @ok                         ; all left of it
        lda #1
        rts
@ok:    lda #0
        rts

; EraseHeroes: put the room's own cells back where the two waiting heroes
; are drawn.
EraseHeroes:
        ldx act
        jsr NextHero
        stx hh
        jsr EraseHero
        ldx hh
        jsr NextHero
        stx hh
        jmp EraseHero

EraseHero:
        jsr HeroCells
        lda #0
        sta jj
@row:   lda r0
        clc
        adc jj
        cmp #24
        bcs @x
        jsr RowPtrs
        ldy c0
        ldx #3
@cell:  cpy #40
        bcs @nr
        lda (rptr),y
        cmp #BARRIER                    ; (the barrier: only while it's shut -
        bne @ck                         ; Josh, v26: switching heroes by the
        lda locked                      ; opened door brought it back)
        beq @put
        lda #BARRIER
        bne @put
@ck:    cmp #CRACKED                    ; (cracked plates: only till broken)
        bne @put
        ldx room
        lda rbroke,x
        beq @kc
        lda #0
        beq @put
@kc:    lda #CRACKED
@put:   sta (sptr),y
        iny
        dex
        bne @cell
@nr:    inc jj
        lda jj
        cmp #4
        bne @row
@x:     rts

; HeroCells: hero hh's top-left cell (c0, r0), shift and line offset.
HeroCells:
        ldx hh
        lda hx0,x
        and #3
        sta sh
        lda hx0,x
        lsr
        lsr
        sta c0
        lda hy0,x
        and #7
        sta yoff
        lda hy0,x
        lsr
        lsr
        lsr
        sta r0
        rts

; RowPtrs: A = row -> sptr (screen row), rptr (the room map's row)
RowPtrs:
        tax
        lda rowlo,x
        sta sptr
        clc
        adc rmoff
        sta rptr
        lda rowhi,x
        sta sptr+1
        adc rmoff+1
        sta rptr+1
        rts

; GlyphPtr: A = glyph number (0-127) -> cptr = its 8 bytes in CHARRAM
GlyphPtr:
        pha
        asl
        asl
        asl
        sta cptr
        pla
        lsr
        lsr
        lsr
        lsr
        lsr
        clc
        adc #>CHARRAM
        sta cptr+1
        rts

; DrawHero: hero hh into slot 'slot': each of his 3 x 4 cells gets its own
; glyph = the cell's own glyph (whatever is there, the other hero too) with
; his pixels laid over it. The standby images come pre-shifted for each of
; the 4 pixel offsets in a cell (make_assets.py), so this fits in a frame.
DrawHero:
.if SHOW_WAITING = 0
        rts                             ; (not drawn - Josh, after v36)
.endif
.assert SHOW_WAITING = 0, error, "the standby images are parked in bank 3 (v41), unreadable in play: move them back to bank 0 first"
        jsr HeroCells
        lda slot                        ; the slot's 12 glyphs: gb, cbase
        beq @g0
        lda #HGLYPH + 12
        ldx #<(CHARRAM + (HGLYPH + 12) * 8)
        ldy #>(CHARRAM + (HGLYPH + 12) * 8)
        bne @g1
@g0:    lda #HGLYPH
        ldx #<(CHARRAM + HGLYPH * 8)
        ldy #>(CHARRAM + HGLYPH * 8)
@g1:    sta gb
        sta kk
        stx cbase
        stx dptr
        sty cbase+1
        sty dptr+1
        ; pass 1: copy each cell's glyph into the slot, point the cell at it
        lda #0
        sta jj
@row:   lda #0
        sta ii
        lda r0
        clc
        adc jj
        cmp #24
        bcs @skiprow
        jsr RowPtrs
@cell:  lda c0
        clc
        adc ii
        cmp #40
        bcs @nextc
        tay
        lda (sptr),y                    ; what's in the cell now
        pha
        and #$80
        ora kk
        sta (sptr),y                    ; the cell now shows our glyph
        pla
        and #$7F
        jsr GlyphPtr
        ldy #7
@cp:    lda (cptr),y
        sta (dptr),y
        dey
        bpl @cp
@nextc: jsr NextSlotGlyph
        inc ii
        lda ii
        cmp #3
        bne @cell
        jmp @nrow
@skiprow:
        jsr NextSlotGlyph
        jsr NextSlotGlyph
        jsr NextSlotGlyph
@nrow:  inc jj
        lda jj
        cmp #4
        bne @row
        ; pass 2: lay his 20 rows over the slot's glyphs
        ldx hh                          ; image: (hero * 2 + facing) * 4 + shift
        lda hface0,x
        and #1
        sta tmp
        txa
        asl
        ora tmp
        asl
        asl
        ora sh
        tax
        lda sb_lo,x
        sta bptr
        lda sb_hi,x
        sta bptr+1
        lda #0
        sta hrow
@line:  lda hrow                        ; row data: 3 values, 3 masks
        asl
        adc hrow
        asl
        tay
        ldx #0
@ld:    lda (bptr),y
        sta v0,x
        iny
        inx
        cpx #6
        bne @ld
        lda yoff                        ; glyph byte = cell row * 24 + line
        clc
        adc hrow
        pha
        and #7
        sta tmp
        pla
        lsr
        lsr
        lsr
        tax                             ; cell row (0-3) -> * 24
        lda tmp
        clc
        adc times24,x
        tay
        ldx #0
@put:   lda m0,x
        eor #$FF
        and (cbase),y
        ora v0,x
        sta (cbase),y
        tya
        clc
        adc #8                          ; the next cell to the right
        tay
        inx
        cpx #3
        bne @put
        inc hrow
        lda hrow
        cmp #20
        bne @line
        rts

; NextSlotGlyph: kk + 1, dptr + 8
NextSlotGlyph:
        inc kk
        lda dptr
        clc
        adc #8
        sta dptr
        bcc @x
        inc dptr+1
@x:     rts

times24: .byte 0, 24, 48, 72

; ---------------------------------------------------------------------------
ReadInput:
        lda #0                          ; space bar: switch heroes
        sta swreq
        lda CH
        cmp #$21
        bne @nk
        lda #$FF
        sta CH
        lda #1
        sta swreq
@nk:    lda STRIG0                      ; fire: 0 = pressed
        eor #1
        tax
        eor #1                          ; newly pressed = now and not before
        and #1
        ora fprev
        eor #1
        sta fedge
        stx fprev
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
        lda STICK0                      ; bit 1 clear = down (duck)
        lsr
        and #$01
        eor #$01
        sta down_held
        ; Jump = stick up (straight up, up-left or up-right). The fire
        ; button stays free for shooting (Terror Citadel, design.md).
        lda STICK0                      ; bit 0 clear = up
        and #$01
        eor #$01
        sta held
        ldx #0
        lda held
        beq @np
        lda prev_up
        bne @np
        inx                             ; new push (fire held: shoots up)
        lda #JBUF_FR                    ; new push: remember it a few frames
        sta jbuf
@np:    stx upedge
        lda held
        sta prev_up
        rts

; ---------------------------------------------------------------------------
; Elevator: fixed cycle - wait at the bottom, rise 1 px/frame, wait at the
; top, sink 1 px/frame. ev_dy = how it moved this frame.
Elevator:
        lda #0
        sta ev_dy
        lda ev_s
        beq @wb
        cmp #1
        beq @up
        cmp #2
        beq @wt
        inc ev_y                        ; 3: sinking
        lda #1
        sta ev_dy
        lda ev_y
        cmp ev_bot
        bne @x
        lda #0
        sta ev_s
        lda ev_wb
        sta ev_t
        rts
@up:    dec ev_y                        ; 1: rising
        lda #$FF
        sta ev_dy
        lda ev_y
        cmp ev_top
        bne @x
        lda #2
        sta ev_s
        lda ev_wt
        sta ev_t
        rts
@wb:    dec ev_t                        ; 0: waiting at the bottom
        bne @x
        lda #1
        sta ev_s
        rts
@wt:    dec ev_t                        ; 2: waiting at the top
        bne @x
        lda #3
        sta ev_s
@x:     rts

; ---------------------------------------------------------------------------
Physics:
        lda grounded                    ; (for fall damage: did he land now?)
        sta wasg
        ; ---- ride the elevator: move with it ----
        lda on_ev
        beq @nocarry
        cmp #2
        bne @r0
        jsr SwapLift                    ; riding the second lift
        jsr Ride
        pha
        jsr SwapLift
        pla
        beq @nocarry
        rts                             ; crushed
@r0:    jsr Ride
        beq @nocarry
        rts
@nocarry:

        ; ---- duck: down on the ground; stand up only where there's room ----
        lda ducking
        beq @nduck
        lda down_held
        and grounded
        bne @dd                         ; still holding down on the ground
        lda py                          ; room to stand? (8 lines above the box)
        sta tmp
        jsr RowHit
        bne @dd
        lda py
        clc
        adc #7
        sta tmp
        jsr RowHit
        bne @dd
        lda #0
        sta ducking
        beq @dd
@nduck: lda down_held
        and grounded
        sta ducking
@dd:
        lda ducking                     ; speed limit: walking or shuffling
        beq @fullspd
        lda #<DUCK_MAX
        sta maxv_l
        lda #>DUCK_MAX
        sta maxv_h
        lda #<NEG_DUCK_MAX
        sta negmax_l
        lda #>NEG_DUCK_MAX
        sta negmax_h
        jmp @spd
@fullspd:
        lda #<WALK_MAX
        sta maxv_l
        lda #>WALK_MAX
        sta maxv_h
        lda #<NEG_WALK_MAX
        sta negmax_l
        lda #>NEG_WALK_MAX
        sta negmax_h
@spd:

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
@hv:    lda kick                        ; Ace's jet hop: a set speed, his way
        cmp #2
        bne @hv2
        lda kdir
        bmi @kl
        lda #<KICK_VX
        sta vx_l
        lda #>KICK_VX
        sta vx_h
        jmp @hdone
@kl:    lda #<KICK_NVX
        sta vx_l
        lda #>KICK_NVX
        sta vx_h
        jmp @hdone
@hv2:   lda charge                      ; Max's charge: likewise
        beq @hv3
        lda cdir
        bmi @cl
        lda #<CHARGE_VX
        sta vx_l
        lda #>CHARGE_VX
        sta vx_h
        jmp @hdone
@cl:    lda #<CHARGE_NVX
        sta vx_l
        lda #>CHARGE_NVX
        sta vx_h
        jmp @hdone
@hv3:   lda dir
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
        lda vx_l                        ; clamp to +max
        cmp maxv_l
        lda vx_h
        sbc maxv_h
        bcc @hd1
        lda maxv_l
        sta vx_l
        lda maxv_h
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
        lda vx_l                        ; clamp to -max
        cmp negmax_l
        lda vx_h
        sbc negmax_h
        bcs @hdone
        lda negmax_l
        sta vx_l
        lda negmax_h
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

        ; ---- jump (buffered press + coyote time); not while ducked ----
        lda jbuf
        beq @nj
        lda ducking
        bne @nj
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
        SFX "JUMP"
@nj:    lda jbuf
        beq @nb
        dec jbuf
@nb:

        ; ---- gravity ----
        lda kick                        ; (the hop: its own, light)
        cmp #2
        bne @g0
        lda #KICK_G
        bne @addg
@g0:    lda vy_h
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
        jsr LiftBox                     ; already overlapping a lift? (then
        sta lov                         ; its sides don't push him out)
        jsr TwoLifts
        bne @lov1
        jsr SwapLift
        jsr LiftBox
        sta lov                         ; (lov2 once swapped back)
        jsr SwapLift
@lov1:
        clc
        lda px_f
        adc vx_l
        sta px_f
        lda px
        adc vx_h
        sta px
        ; through a door? Past px 153 (box edge beyond the right wall) or
        ; below 0 (wrapped to 240+) means the next room on that side.
        cmp #154
        bcc @inroom
        ldx room
        cmp #240
        bcs @exl
        lda rm_right,x
        bmi @inroom                     ; no room there (can't happen: walls)
        ldy #0                          ; arriving at its left edge
        beq @enter
@exl:   lda rm_left,x
        bmi @inroom
        ldy #3                          ; arriving at its right edge
@enter: tax                             ; he comes through alone (v55: the
        lda arrive,y                    ; others stay where they were left)
        sta px
        lda #0
        sta px_f
        txa
        jmp GoRoom                      ; (draw it, picture off meanwhile)
@inroom:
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
        jsr SidePush                    ; lifts are solid at the sides
        jsr TwoLifts
        bne @lxd
        jsr SwapLift
        jsr SidePush
        jsr SwapLift
@lxd:

        ; ---- move vertically, then land or bump the head ----
        lda py                          ; feet line before moving
        clc
        adc #20
        sta pfeet
        clc
        lda py_f
        adc vy_l
        sta py_f
        lda py
        adc vy_h
        sta py
        lda vy_h
        bmi @up

        ; falling or standing: the lifts first (LandLift), then the tiles
        jsr LandLift
        bne @yd
        jsr TwoLifts
        bne @noev
        jsr SwapLift
        jsr LandLift
        pha
        jsr SwapLift
        pla
        bne @yd
@noev:  lda #0
        sta on_ev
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
        sta on_ev
        lda py                          ; head: top line of the box
        sta tmp
        jsr RowHit
        beq @lhead
        lda tmp                         ; bump: top of box = tile bottom
        and #$F8
        clc
        adc #8
        sta py
        lda #0
        sta py_f
        sta vy_l
        sta vy_h
@lhead: jsr HeadLift                    ; lifts' undersides are solid too
        jsr TwoLifts
        bne @yd
        jsr SwapLift
        jsr HeadLift
        jsr SwapLift
@yd:

        ; ---- fall damage, coyote time ----
        lda grounded
        beq @falling
        lda wasg
        bne @gtop
        lda py                          ; just landed: fell how far from the top?
        sec
        sbc ftop
        bcc @gtop
        cmp #FALL_MAX + 1
        bcc @gtop
        lda #1                          ; too far: killed by the fall
        sta dead
        lda #0
        sta dead_t
        beq @gt2
@gtop:  jsr LiveFloor                   ; on live floor: fried
@gt2:   lda py                          ; on the ground: the fall starts here
        sta ftop
        lda #COYOTE_FR
        sta coyote
        rts
@falling:
        lda py                          ; in the air: keep the highest point
        cmp ftop
        bcs @nc
        sta ftop
@nc:    lda coyote
        beq @cd
        dec coyote
@cd:    rts

; LiveFloor: standing on live floor ('Z', the LIVE glyph) under either
; side of his box fries him (Josh, 2026-12-03) - the energy door's death.
LiveFloor:
        lda on_ev
        bne @x
        lda px
        clc
        adc #1
        jsr @at
        beq @fry
        lda px
        clc
        adc #6
        jsr @at
        bne @x
@fry:   lda #1
        sta dead
        lda #2
        sta dtype
        lda #0
        sta dead_t
        sta hp
@x:     rts
@at:    lsr                             ; Z = 1 if the map cell under his feet
        lsr                             ; at x = A is live floor
        tay
        lda py
        clc
        adc #20
        lsr
        lsr
        lsr
        tax
        lda rowlo,x
        clc
        adc rmoff
        sta ptr
        lda rowhi,x
        adc rmoff+1
        sta ptr+1
        lda (ptr),y
        cmp #LIVE
        rts

; ---------------------------------------------------------------------------
; SidePush: the (current) lift is solid: walking into its side stops him
; flush (unless he already overlapped it before moving: lov).
SidePush:
        lda vx_h
        ora vx_l
        beq @x
        lda lov
        bne @x                          ; was already overlapping it
        jsr LiftBox
        beq @x
        lda vx_h
        bmi @l
        lda ev_l7                       ; flush with its left side: px+6 = ev_x-1
        sta px
        lda #$FF
        sta px_f
        bne @s
@l:     lda ev_r                        ; flush with its right side: px+1 = ev_x+16
        sta px
        lda #0
        sta px_f
@s:     lda #0
        sta vx_l
        sta vx_h
@x:     rts

; LandLift: land on the (current) lift if the box overlaps it sideways and
; the feet reached its top line this frame, coming from above it (or from
; inside its 4 lines, if it rose into him). A = 1 if he landed.
LandLift:
        jsr LiftX
        beq @no
        lda ev_y
        clc
        adc #3
        cmp pfeet
        bcc @no                         ; feet were below the lift's body
        lda py
        clc
        adc #20
        cmp ev_y
        bcc @no                         ; feet haven't reached it yet
        ldx ev_y                        ; standing on it would sink his feet
        dex                             ; into a tile he straddles? then the
        stx tmp                         ; tile holds him and the lift goes on
        jsr RowHit
        bne @no
        lda ev_y                        ; stand on the lift
        sec
        sbc #20
        sta py
        lda #0
        sta py_f
        sta vy_l
        sta vy_h
        lda #1
        sta grounded
        clc
        adc lcur                        ; on_ev: 1 first lift, 2 second
        sta on_ev
        lda #1
        rts
@no:    lda #0
        rts

; HeadLift: head bump on the (current) lift's underside, if the box top
; crossed its bottom line (ev_y+3) coming from below.
HeadLift:
        jsr LiftX
        beq @x
        lda ev_y
        clc
        adc #3
        sta tmp                         ; lift's bottom line
        lda py
        cmp tmp
        beq @h
        bcs @x                          ; head still below it
@h:     lda pfeet
        sec
        sbc #20                         ; head line before moving
        cmp tmp
        beq @x
        bcc @x                          ; wasn't below it before
        lda ev_y
        clc
        adc #4
        sta py
        lda #0
        sta py_f
        sta vy_l
        sta vy_h
@x:     rts

; ---------------------------------------------------------------------------
; Ride: carried by the lift he stands on (the current one). A = 1 if it
; crushed him against a ceiling, else 0.
Ride:
        lda ev_dy
        beq @no
        clc
        adc py
        sta py
        lda ev_dy
        bpl @no
        jsr BoxTop                      ; carried up: is the head blocked?
        sta tmp
        jsr RowHit
        beq @no
        jsr CeilGrace                   ; only an edge or two under it?
        beq @no                         ; nudged clear: carry on riding
        ; blocked: the lift crushes him against the ceiling. His remains
        ; are squeezed onto the lift (centred: the blood spans its 16 px
        ; exactly, clear of the brick) and ride it (DeathStep).
        lda #1
        sta dead
        lda #0
        sta dead_t
        sta px_f
        sta vx_l
        sta vx_h
        sta vy_l
        sta vy_h
        lda ev_x
        clc
        adc #4
        sta px
        lda #1
        rts
@no:    lda #0
        rts

; ---------------------------------------------------------------------------
; Squash: the lift came down this frame into Jake (not riding it). Standing
; on the ground beneath it, he is crushed. In mid-air he is knocked down
; ahead of it - and it keeps coming. (The lift is solid all round: being
; under it is deadly; only avoidance and timing save him.)
Squash:
        jsr SquashLift
        jsr TwoLifts
        bne @x
        jsr SwapLift
        jsr SquashLift
        jmp SwapLift
@x:     rts

SquashLift:
        lda lcur                        ; riding this lift? then it can't crush him
        clc
        adc #1
        cmp on_ev
        beq @x
        lda ev_dy
        cmp #1
        bne @x                          ; only a descending lift crushes
        jsr LiftBox
        beq @x
        lda grounded
        beq @knock
        jsr LiftGrace                   ; only an edge or two under it?
        beq @x                          ; brushed aside, not crushed
        lda #1
        sta dead
        lda #0
        sta dead_t
@x:     rts
@knock: lda ev_y                        ; head just under the lift
        clc
        adc #4
        sta py
        lda #0
        sta py_f
        lda vy_h                        ; moving down at least as fast as it
        bmi @setv
        bne @x
@setv:  lda #0
        sta vy_l
        lda #1
        sta vy_h
        rts

; Grace (Josh, after v11): a crush that catches only GRACE px or less of
; the box's edge looks like a glitch, so instead the edge is nudged clear.
GRACE = 2

; LiftGrace: the descending lift overlaps the standing box sideways by at
; most GRACE px? Then nudge him out from under it: A = 0. Else A = 1.
LiftGrace:
        lda px
        sta gsave
        clc                             ; which side of the lift is he on?
        adc #3
        cmp ev_mid
        bcc @left
        lda ev_r                        ; right side: overlap = lift right - box left + 1
        sec
        sbc px
        cmp #GRACE + 1
        bcs @no
        lda ev_r                        ; box left edge (px + 1) just right of it
        sta px
        bne @ok
@left:  lda px                          ; left side: overlap = box right - lift left + 1
        clc
        adc #7
        sec
        sbc ev_x
        cmp #GRACE + 1
        bcs @no
        lda ev_l7                       ; box right edge (px + 6) just left of it
        sta px
@ok:    jsr FitOrDuck                   ; room there? (Josh, v14: not into a
        bne @undo                       ; low walkway - squat, or no grace)
        lda #0
        sta px_f
        rts
@undo:  lda gsave
        sta px
@no:    lda #1
        rts

; FitOrDuck: is the box clear of tiles where it is now? If not standing,
; try it squatting (and stay squatting). A = 0 fits, 1 doesn't (ducking
; left as it was).
FitOrDuck:
        jsr BoxClear
        beq @y
        lda ducking
        bne @n
        lda #1
        sta ducking
        jsr BoxClear
        beq @y
        lda #0
        sta ducking
@n:     lda #1
        rts
@y:     lda #0
        rts

; BoxClear: A = 0 if neither edge column of the box touches a tile along
; its height, else non-zero.
BoxClear:
        lda px
        clc
        adc #1
        lsr
        lsr
        sta col
        jsr SideHit
        bne @x
        lda px
        clc
        adc #6
        lsr
        lsr
        sta col
        jsr SideHit
@x:     rts

; CeilGrace: riding up, the ceiling (line tmp) catches only one edge of the
; box, by at most GRACE px? Then nudge him clear under the open side:
; A = 0. Else A = 1.
CeilGrace:
        lda px
        sta gsave
        lda px                          ; left edge column solid?
        clc
        adc #1
        lsr
        lsr
        sta col
        lda tmp
        jsr Probe
        beq @lok
        lda px                          ; both edges caught: crushed
        clc
        adc #6
        lsr
        lsr
        sta col
        lda tmp
        jsr Probe
        bne @no
        lda px                          ; left edge only: overlap = 4 - ((px+1) & 3)
        clc
        adc #1
        and #3
        eor #$FF
        sec
        adc #4
        cmp #GRACE + 1
        bcs @no
        clc
        adc px                          ; nudge right by the overlap
        sta px
        jmp @ok
@lok:   lda px                          ; right edge only: overlap = ((px+6) & 3) + 1
        clc
        adc #6
        and #3
        clc
        adc #1
        cmp #GRACE + 1
        bcs @no
        sta tmp
        lda px                          ; nudge left by the overlap
        sec
        sbc tmp
        sta px
@ok:    jsr BoxClear                    ; nudged into another tile? no grace
        bne @undo
        lda #0
        sta px_f
        rts
@undo:  lda gsave
        sta px
@no:    lda #1
        rts

; LiftX: A = 1 if the box overlaps the lift sideways (x), else 0.
LiftX:
        lda nlifts
        beq @no
        lda px
        clc
        adc #6
        cmp ev_x
        bcc @no                         ; box right edge left of the lift
        lda px
        clc
        adc #1
        cmp ev_end
        bcs @no                         ; box left edge right of the lift
        lda #1
        rts
@no:    lda #0
        rts

; LiftBox: A = 1 if the box overlaps the lift's 4-line body, else 0.
LiftBox:
        jsr LiftX
        beq @no
        jsr BoxTop
        sta tmp
        lda ev_y                        ; lift's bottom line at or below the box top
        clc
        adc #3
        cmp tmp
        bcc @no
        lda py                          ; box bottom at or below the lift's top
        clc
        adc #19
        cmp ev_y
        bcc @no
        lda #1
        rts
@no:    lda #0
        rts

; DeathStep: count the death sequence; then respawn at the room's start.
DeathStep:
        lda on_ev                       ; crushed on a lift: the remains ride it
        beq @nr
        cmp #2
        beq @r2
        lda ev_y
        bne @rs
@r2:    lda e2_y
@rs:    sec
        sbc #20
        sta py
@nr:    inc dead_t
        lda dead_t
        cmp #DEAD_FRAMES
        bcc @x
        lda #0
        sta dead
        sta dead_t
        sta px_f
        sta py_f
        sta vx_l
        sta vx_h
        sta vy_l
        sta vy_h
        sta grounded
        sta coyote
        sta jbuf
        sta ducking
        sta on_ev
        sta facing
        sta inv
        sta dtype
        lda #HERO_HP                    ; a fresh life: two hits again
        sta hp
        lda ent_x                       ; back where he came into the room
        sta px
        lda ent_y
        sta py
        sta ftop
@x:     rts

; BoxTop: A = top line of the collision box (lower when ducked)
BoxTop:
        lda ducking
        beq @s
        lda py
        clc
        adc #DUCK_TOP
        rts
@s:     lda py
        rts

; SideHit: is any cell in column 'col' solid along the box's height?
; Standing probes y = py, py+6, py+13, py+19; ducked probes py+8, py+13,
; py+19 (never more than 7 px apart, so an 8 px tile can't slip between).
; Out: A != 0 if solid.
SideHit:
        lda ducking
        bne @low
        lda py
        jsr Probe
        bne @y
        lda py
        clc
        adc #6
        jsr Probe
        bne @y
        jmp @mid
@low:   lda py
        clc
        adc #DUCK_TOP
        jsr Probe
        bne @y
@mid:   lda py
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
        lda bcol                        ; Max's crate (2 x 2 cells): solid
        bmi @nc                         ; ($FF: none)
        txa
        sec
        sbc brow
        cmp #2
        bcs @nc
        lda col
        sec
        sbc bcol
        cmp #2
        bcs @nc
        lda #1
        rts
@nc:
        lda rowlo,x                     ; the room's map, not the screen:
        clc                             ; what's drawn there (waiting heroes,
        adc rmoff                       ; the pipe) never changes what's solid
        sta ptr
        lda rowhi,x
        adc rmoff+1
        sta ptr+1
        ldy col
        lda (ptr),y
        cmp #BARRIER                    ; a barred door: solid while shut
        beq @bar
        cmp #CRACKED                    ; cracked plates: solid till broken
        beq @cr
        tay
        lda solid_tab,y
        rts
@bar:   lda locked
        rts
@cr:    ldx room
        lda rbroke,x
        eor #1
        rts

; CellIs: A = y, col = column: Z clear (bne) if the room's map has code
; CRACKED there
CellIs:
        lsr
        lsr
        lsr
        tax
        lda rowlo,x
        clc
        adc rmoff
        sta ptr
        lda rowhi,x
        adc rmoff+1
        sta ptr+1
        ldy col
        lda (ptr),y
        cmp #CRACKED
        beq @y
        lda #0
        rts
@y:     lda #1
        rts

; ---------------------------------------------------------------------------
; Frames per facing: 0 idle, 1 walk1, 2 walk2, 3 jump, 4 duck, 5 crawl,
; 6 squash1, 7 squash2, 8 squash3 (pancake), 9 gone
Animate:
        jsr Colors
        jsr BodySounds
        lda py                          ; where he's drawn: here...
        sta dpy
        lda dead
        beq @alive
        lda dead_t                      ; one frame per 4-frame beat
        lsr
        lsr
        tax
        lda dtype
        bne @zap
        lda death_seq,x
        jmp @set
@zap:   lda dead_t                      ; ...or rising as he evaporates
        lsr
        lsr
        sta tmp
        lda py
        sec
        sbc tmp
        bcs @zy
        lda #0
@zy:    sta dpy
        lda zap_seq,x                   ; (fried: the same, in greys - Colors)
        jmp @set
@alive: lda shoot_t                     ; arm out after a shot
        beq @nsh
        dec shoot_t
@nsh:   lda inv                         ; blinking after a hit
        and #4
        beq @vis
        lda #FR_BLANK
        jmp @set
@vis:   lda kick                        ; Ace's jet hop: foot out
        cmp #2
        bne @nkf
        lda #FR_KICK
        jmp @set
@nkf:   lda charge                      ; Max's charge - or his push
        ora pushv
        beq @nch
        lda pushv
        beq @cf
        dec pushv
@cf:    lda #FR_CHARGE
        jmp @set
@nch:   lda slam                        ; the melee: diving, or the strike
        beq @nsl
        cmp #2
        bne @sl2
        lda #FR_DIVE
        jmp @set
@sl2:   lda #FR_SLAM2
        jmp @set
@nsl:   lda aiming                      ; fire held: arm out...
        beq @na
        cmp #1
        beq @arm
        cmp #3
        beq @up                         ; ...raised (after shooting up)
        cmp #4
        beq @diag                       ; ...raised diagonally
        lda rawdir                      ; 2, pushed up: the way it'll go
        bne @diag
@up:    lda #FR_SHOOTUP
        jmp @set
@diag:  ldy #2                          ; (drawn 2 px forward, like aiming)
        ldx facing
        beq @dfr
        ldy #$FE
@dfr:   lda #FR_SHOOTDIAG
        jmp @set2
@na:
        lda shoot_t
        beq @nshoot
        lda shoot_up
        beq @so
        cmp #2
        beq @diag
        lda #FR_SHOOTUP
        jmp @set
@so:    lda shoot_t                     ; the shot leaves: arm still out...
        cmp #SHOOT_POSE - 2
        bcs @arm
        lda ducking                     ; ...then the recoil
        beq @sf
        lda #FR_DUCKSHOOT
        jmp @set
@sf:    lda #FR_SHOOT
        jmp @set
@arm:   ldy #2                          ; arm out: drawn 2 px further forward
        ldx facing
        beq @af
        ldy #$FE
@af:    lda ducking
        beq @as
        lda #FR_DUCKAIM
        jmp @set2
@as:    lda #FR_AIM
        jmp @set2
@nshoot:
        lda ducking
        beq @stand
        lda vx_h
        ora vx_l
        beq @dstill
        inc anim_t                      ; shuffling: duck / crawl, 8 frames each
        lda anim_t
        lsr
        lsr
        lsr
        and #1
        clc
        adc #4
        bne @set
@dstill:
        lda #4
        bne @set
@stand: lda grounded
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
@set:   ldy #0                          ; (drawn where he is)
@set2:  ldx facing
        beq @r
        clc
        adc #NFRAMES
@r:     sta anim_f                      ; frame and offset stored together
        sty doff                        ; (the VBI reads both)
        ; ---- a footstep each time his legs change (walking, crawling) ----
        cmp pfr
        beq @nf
        sta pfr
        lda grounded
        beq @nf
        lda anim_f
        cmp #NFRAMES
        bcc @fr0
        sbc #NFRAMES
@fr0:   cmp #1                          ; walk1
        beq @step
        cmp #2                          ; walk2
        beq @step
        cmp #5                          ; crawl
        bne @nf
@step:  lda sfx_ph                      ; never over another of his sounds
        ora sfx_req
        bne @nf
        SFX "STEP"
@nf:    rts

; BodySounds: a thud when he lands; a squish or the zap when he dies
BodySounds:
        lda dead
        beq @alive
        cmp pdead
        beq @x                          ; (already dying)
        sta pdead
        lda dtype
        beq @sq
        cmp #2
        beq @fry
        SFX "ZAP"
        rts
@fry:   SFX "SIZZLE"
        rts
@sq:    SFX "SQUISH"
        rts
@alive: sta pdead
        lda grounded
        tax
        beq @g
        cmp pgnd
        beq @g
        SFX "THUD"
@g:     stx pgnd
@x:     rts

; Colors: Jake's normal colors; from the splat on, P1 is blood red.
Colors:
        lda sentryrm                    ; player 3: the sentry (brass; burning
        beq @ns                         ; when knocked over)...
        lda sn_on
        beq @sb
        lda #COL_SENTRY
        bne @p3
@sb:    lda #COL_BOOM
        bne @p3
@ns:    lda nlifts                      ; ...the lift's grey, or the drone
        bne @lc
        lda d_flash
        and #2
        beq @dn
        lda #$0E                        ; hit: flashing white
        bne @p3
@dn:    lda d_hp
        bne @dc
        lda #COL_BOOM
        bne @p3
@dc:    lda #COL_DRONE
        bne @p3
@lc:    lda #COL_P3
@p3:    sta PCOLR3
        lda dead                        ; zapped: white flash, then the
        beq @hc                         ; orange/yellow cloud
        lda dtype
        beq @hc
        cmp #2
        bne @zp
        lda dead_t                      ; fried: an electric flicker, then
        cmp #8                          ; the zap's cloud in grey and white
        bcs @sm                         ; (Josh, after v41)
        and #2
        beq @fw
        lda #$9C                        ; (pale electric blue)
        bne @fc
@fw:    lda #$0E
@fc:    sta PCOLR0
        sta PCOLR1
        sta PCOLR2
        rts
@sm:    lda #COL_FRY0
        sta PCOLR0
        sta PCOLR2
        lda #COL_FRY1
        sta PCOLR1
        rts
@zp:    lda dead_t
        cmp #8
        bcs @zc
        lda #$0E
        sta PCOLR0
        sta PCOLR1
        sta PCOLR2
        rts
@zc:    lda #COL_ZAP0
        sta PCOLR0
        sta PCOLR2
        lda #COL_ZAP1
        sta PCOLR1
        rts
@hc:    ldx act                         ; the hero in control's own colors
        lda hero_c0,x
        sta PCOLR0
        lda hero_c2,x
        sta PCOLR2
        jsr Bloody
        beq @norm
        lda #COL_BLOOD
        sta PCOLR1
        rts
@norm:  ldx act
        lda hero_c1,x
        sta PCOLR1
        rts

; Bloody: A = 1 while P1 shows the blood (dead, dead_t >= BLOOD_FROM).
Bloody:
        lda dead
        beq @no
        lda dtype                       ; (zapped: no blood)
        bne @no
        lda dead_t
        cmp #BLOOD_FROM
        bcc @no
        lda #1
        rts
@no:    lda #0
        rts

; ---------------------------------------------------------------------------
; Deferred vertical blank: draw Jake and the elevator from the last
; completed step. Runs before the beam reaches the playfield, so nothing
; tears.
Vbi:
        lda px
        clc
        adc #48
        clc
        adc doff                        ; (aiming: 2 px further forward)
        sta HPOSP0
        sta HPOSP1
        sta HPOSP2
        sta sv_hp0
        sta sv_hp1
        lda #0                          ; (the status line's DLI changes them)
        sta SIZEP0
        sta SIZEP2
        jsr Bloody                      ; blood: P1 double width, centred
        sta SIZEP1
        sta sv_sz1
        beq @nb
        lda px
        clc
        adc #48 - 4
        sta HPOSP1
        sta sv_hp1
@nb:    ldx #0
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
        lda dpy                         ; (higher while he evaporates)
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
        lda dpy
        sta old_py

        lda nlifts
        bne @lift0
        lda sentryrm
        beq @vd
        jsr VSentry                     ; no lifts: player 3 is the sentry...
        jmp @lifts_done
@vd:    jsr VDrone                      ; ...or the drone
        jmp @lifts_done
@lift0: lda #1                          ; lifts: player 3 double width
        sta SIZEP3
        sta sv_sz3
        lda l_x                         ; first lift: player 3, 4 lines tall,
        clc                             ; top at vy0 (lift tops come from the
        adc #48                         ; main loop: never mid-swap)
        sta HPOSP3
        sta sv_hp3
        lda old_ev_y
        clc
        adc #VOFF
        tax
        lda #0
        sta P3MEM,x
        sta P3MEM+1,x
        sta P3MEM+2,x
        sta P3MEM+3,x
        lda vy0
        sta old_ev_y
        clc
        adc #VOFF
        tax
        lda #$FF
        sta P3MEM,x
        sta P3MEM+1,x
        sta P3MEM+2,x
        lda #$7E
        sta P3MEM+3,x

@lifts_done:
        ; second lift: the four missiles side by side (double width, 4 px
        ; each), shown as the "fifth player" in the pipes' grey; in rooms
        ; with fewer lifts the missiles are the hero's shot and the bomb
        lda nlifts
        cmp #2
        beq @l2
        jsr VShots
        jmp @nol2
@l2:    lda #$55
        sta SIZEM
        lda old_e2_y
        clc
        adc #VOFF
        tax
        lda #0
        sta MMEM,x
        sta MMEM+1,x
        sta MMEM+2,x
        sta MMEM+3,x
        lda nlifts
        cmp #2
        bne @nol2
        lda l_x+1
        clc
        adc #48
        sta HPOSM3                      ; M3 leftmost ... M0 rightmost
        adc #4
        sta HPOSM2
        adc #4
        sta HPOSM1
        adc #4
        sta HPOSM0
        lda vy1
        sta old_e2_y
        clc
        adc #VOFF
        tax
        lda #$FF
        sta MMEM,x
        sta MMEM+1,x
        sta MMEM+2,x
        lda #$7E                        ; corners off, like the first lift
        sta MMEM+3,x
@nol2:
        ; pipes: from just under each lift (top+4) down to the floor
        lda nlifts
        beq @np2
        lda vy0
        ldx l_pipe
        jsr VPipe
        lda nlifts
        cmp #2
        bne @np2
        lda vy1
        ldx l_pipe+1
        jsr VPipe
@np2:
        jsr VSound
        lda #1
        sta vbi_done
        jmp XITVBV

; VSound: each POKEY channel plays its effect, one (AUDC, AUDF) pair per
; frame (tools/citadel/sfx.py); a new request (sfx_req, from the game)
; replaces what the channel was playing.
VSound:
        lda #0                          ; (every frame: plain 64 kHz clocks,
        sta AUDCTL                      ; four separate channels)
        ldx #3
@ch:    lda sfx_req,x                   ; a new effect?
        beq @run
        tay
        lda #0
        sta sfx_req,x
        lda sfx_lo-1,y
        sta sfx_pl,x
        lda sfx_hi-1,y
        sta sfx_ph,x
@run:   lda sfx_ph,x                    ; playing?
        beq @nx
        sta vptr+1
        lda sfx_pl,x
        sta vptr
        txa
        asl
        sta vk                          ; (AUDFn / AUDCn: 2 apart)
        ldy #0
        lda (vptr),y                    ; AUDC (0: the end)
        beq @end
        pha
        iny
        lda (vptr),y
        ldy vk
        sta AUDF1,y
        pla
        sta AUDC1,y
        lda sfx_pl,x                    ; next pair
        clc
        adc #2
        sta sfx_pl,x
        bcc @nx
        inc sfx_ph,x
        jmp @nx
@end:   sta sfx_ph,x                    ; (A = 0) done: silent
        ldy vk
        sta AUDC1,y
@nx:    dex
        bpl @ch
        jsr LiftHums
        ; ---- a live drone's hum on channel 4 (Josh, after v30): a rotor's
        ; buzz, fluttering, its pitch labouring up and down (DRONE_HUM) ----
        lda d_hp
        beq @dx
        lda sfx_ph+3
        bne @dx                         ; (an effect has the channel)
        lda RTCLOK2
        and #3
        tax
        lda dhum_v,x
        sta AUDC1+6
        lda RTCLOK2
        lsr
        lsr
        lsr
        and #1
        tax
        lda dhum_f,x
        sta AUDF1+6
@dx:    lda sn_on                       ; ---- a live sentry's servo whine,
        beq @sx                         ; channel 4: on, and warbling, all the
        lda sfx_ph+3                    ; time - walking or standing (Josh, after
        bne @sx                         ; v39/v40: any break sounds like a glitch) ----
        lda RTCLOK2                     ; (its wobble: one step a frame, as
        and #7                          ; when it walked 1 px a frame)
        tax
        lda swhine_f,x
        sta AUDF1+6
        lda #SW_C
        sta AUDC1+6
@sx:    rts

; LiftHums: the lifts' hum (when the channel is free): the first lift on
; channel 4, the second on channel 3 - each its own voice
LiftHums:
        lda lcur                        ; (mid-swap, ev_* is the second lift)
        beq @ns
        lda e2_s
        ldy ev_s
        jmp @hs
@ns:    lda ev_s
        ldy e2_s
@hs:    tax                             ; (the second's state on the stack)
        tya
        pha
        txa
        ldx #3
        ldy #0
        jsr HumLift
        pla
        ldx nlifts
        cpx #2
        bne @h1
        ldx #2
        ldy #4
        jmp HumLift
@h1:    lda sfx_ph+2                    ; no second lift here: channel 3 is
        bne @hx                         ; silent unless an effect plays (Josh,
        sta AUDC1+4                     ; v27: leaving the 2-lift room mid-hum
@hx:    rts                             ; left its tone ringing)

; HumLift: A = a lift's state (1 rising, 3 sinking: odd = moving), X = its
; POKEY channel (0-3), Y = its first value in hum_f. Hums while it moves
; (wavering every HUM_PERIOD frames), silent otherwise - unless a sound
; effect has the channel.
HumLift:
        sta vcol
        sty vk
        lda sfx_ph,x
        bne @x                          ; an effect is playing there
        txa
        asl
        tay                             ; (AUDFn / AUDCn: 2 apart)
        lda vcol
        and #1
        beq @off
        lda vcol
        cmp #1
        beq @up
        lda vk                          ; sinking: the lower pair
        clc
        adc #2
        sta vk
@up:    lda RTCLOK2
        lsr
        lsr
        lsr
        lsr
        and #1
        clc
        adc vk
        tax
        lda hum_f,x
        sta AUDF1,y
        lda #HUM_C
        sta AUDC1,y
        rts
@off:   lda #0
        sta AUDC1,y
@x:     rts
.assert HUM_PERIOD = 16, error, "VSound's hum assumes a 16-frame waver"

; VDrone: player 3 shows the room's drone (8 x 8 at d_x, dr_y): flying
; (two frames), exploding (two frames), or nothing.
VDrone:
        lda #0
        sta SIZEP3
        sta sv_sz3
        lda d_x
        clc
        adc #48
        sta HPOSP3
        sta sv_hp3
        lda old_dy                      ; erase where it was
        clc
        adc #VOFF
        tax
        lda #0
        ldy #8
@er:    sta P3MEM,x
        inx
        dey
        bne @er
        lda d_y
        sta old_dy
        clc
        adc #VOFF
        tax
        ldy #0                          ; which frame: Y = offset in drone_gfx
        lda d_hp
        beq @boom
        lda RTCLOK2
        and #4
        beq @f1
        ldy #8
        bne @f1
@boom:  lda d_boom
        beq @none
        ldy #16
        and #8
        beq @f1
        ldy #24
@f1:    lda #8
        sta vk
@row:   lda drone_gfx,y
        sta P3MEM,x
        inx
        iny
        dec vk
        bne @row
        rts
@none:  lda #0
        ldy #8
@clr:   sta P3MEM,x
        inx
        dey
        bne @clr
        rts

; VShots: missile 0 = the hero's shot (a 4 px streak sideways, 2 lines;
; 2 px x 4 lines going up), missile 3 = the enemy's shot (2 lines) or bomb
; (4 lines); all in the room's laser color (fifth player: PF3).
VShots:
        lda s_dir                       ; M0 double width sideways and
        cmp #2                          ; diagonal, normal up
        beq @nar
        lda #$01
        bne @sz
@nar:   lda #$00
@sz:    sta SIZEM
        lda os_on                       ; erase where they were (4 lines each)
        beq @e1
        lda os_y
        clc
        adc #VOFF
        tax
        ldy #4
@es:    lda MMEM,x
        and #$FC
        sta MMEM,x
        inx
        dey
        bne @es
@e1:    lda ob_on
        beq @e2
        lda ob_y
        clc
        adc #VOFF
        tax
        ldy #4
@eb:    lda MMEM,x
        and #$3F
        sta MMEM,x
        inx
        dey
        bne @eb
@e2:    lda s_on                        ; the hero's shot
        sta os_on
        beq @d1
        lda s_x
        clc
        adc #48
        sta HPOSM0
        lda s_y
        sta os_y
        clc
        adc #VOFF
        tax
        lda s_dir
        cmp #3
        bcc @nd
        cmp #5
        bcs @nd
        sec                             ; diagonal: a slanted 4 x 4 streak
        sbc #3                          ; leaning the way it flies (dg_m0)
        asl
        asl
        tay
@dg:    lda MMEM,x
        and #$FC
        ora dg_m0,y
        sta MMEM,x
        inx
        iny
        tya
        and #3
        bne @dg
        jmp @d1
@nd:    ldy #2
        cmp #2
        bne @ds
        ldy #4
@ds:    lda MMEM,x
        ora #$03
        sta MMEM,x
        inx
        dey
        bne @ds
@d1:    lda e_on                        ; the enemy's shot / bomb
        sta ob_on
        beq @d2
        lda e_x
        clc
        adc #48
        sta HPOSM3
        lda e_y
        sta ob_y
        clc
        adc #VOFF
        tax
        ldy #2
        lda e_vy
        beq @db
        ldy #4
@db:    lda MMEM,x
        ora #$C0
        sta MMEM,x
        inx
        dey
        bne @db
@d2:    rts

; VPipe: draw a lift's pipe: A = lift top, X = left pipe column. From just
; under the lift (top+4) down to the floor, cell columns X and X+1, rows
; 1..21; each cell gets the character for how many of its 8 lines the
; pipe fills.
VPipe:
        clc
        adc #4
        sta vtop
        stx vcol
        ldx #1
@prow:  lda rowlo,x
        sta vdst
        lda rowhi,x
        sta vdst+1
        txa                             ; fill = (row*8 + 8) - top, 0..8
        asl
        asl
        asl
        clc
        adc #8
        sec
        sbc vtop
        bcs @pos
        lda #0                          ; pipe starts below this cell
        beq @have
@pos:   cmp #9
        bcc @have
        lda #8                          ; whole cell
@have:  sta vk
        ldy vk
        lda pipe_code_l,y
        ldy vcol
        sta (vdst),y
        ldy vk
        lda pipe_code_r,y
        ldy vcol
        iny
        sta (vdst),y
        inx
        cpx #22
        bne @prow
        rts

init:   rts

.segment "CARTHDR"
        .word start                     ; run address
        .byte 0                         ; cartridge present
        .byte 4                         ; run the cartridge, no disk boot
        .word init                      ; init address
