' =============================================================
' CENTURIONS - M0 vertical slice (HD-everywhere)
' STATUS: compiles clean with FastBasic 4.8.1 (-t:atari-int); live-run
' verification in Altirra happens on the dev machine.
' Anything that fails here gets fixed as a whole-file edit, never a patch.
'
' Two states (gmode): 0 = M1 title screen (DLI color-band poster with
' logo, subtitle, blinking prompt, X-pose figure; START or fire starts the
' game), 1 = the M0 test room. Walk, jump, gravity, coyote time, 4-frame
' walk cycle, frame-driven music sequencer (voices 1-3), jump SFX (voice 4).
' No bank switching; the title screen adds one DLI blob at $B740.
'
' Music: hand-arranged E-minor action placeholder (tools/music.py ->
' gen/music.bin + gen/song_ord.bin) driving the frame sequencer on voices
' 1-3. The real theme plays at full decoded quality from The!Cart ROM banks
' (tools/build_cart.py embeds Josh's FujiConvert sample banks); the
' title-screen streamer that plays them is the next increment. A
' suspenseful minor-key gameplay track replaces this placeholder later;
' tools/theme_from_pdm.py (automated transcription) and tools/midi_import.py
' are kept for provenance and future conversion work.
'
' The stick fully controls the hero; neutral stick = idle (friction).
'
' Characters are 16x32 sprites drawn as three overlapping double-width
' PMG players P0-P2 (suit/metal/skin color planes, gen/hd_pmg.bin), so
' hero compositing is free in hardware - the glyph-cache blitter it
' replaces cost ~1.3M cycles/frame in interpreted code (44-frame loop).
' Shared playfield palette (design_contract.md section 3):
'   PF0 (708) = hero suit, PF1 (709) = metal, PF2 (710) = terrain,
'   PF3 (711) = skin, BAK (712) = backdrop; player colors at 704-707.
' SELECT key cycles hero = POKE 704/708. M1 title adds a four-player
' overlay over the title figure.
' Data files are loaded with DATA ... BYTEFILE (the cross-compiler has no
' INCLUDE statement). BYTEFILE resolves the path against this file's folder
' first, then the CWD; build.ps1 runs fb from the project root, so "gen/..."
' works.
'   '!' and '&' are the BITWISE or/and (AND/OR are boolean); bitwise ops bind
'   tighter than * and /, so bit-math is fully parenthesized (see
'   design_contract.md section 8).
' =============================================================

DATA hd_bin() BYTEFILE "gen/hd.bin"
DATA hd_pmg() BYTEFILE "gen/hd_pmg.bin"
DATA charset_data() BYTEFILE "gen/charset.bin"
DATA music_pat() BYTEFILE "gen/music.bin"
DATA song_theme_ord() BYTEFILE "gen/song_ord.bin"
DATA title_bin() BYTEFILE "gen/title.bin"
DATA title_chr() BYTEFILE "gen/title_glyphs.bin"
DATA title_dli() BYTEFILE "gen/title_dli.bin"
DATA title_pmg() BYTEFILE "gen/title_pmg.bin"

' --- Hardware ---
SDMCTL = 559 : SDLSTL = 560 : CHBAS = 756
PMBASE = $D407 : GRACTL = $D01D : GPRIOR = $D01B
HPOSP0 = $D000 : HPOSP1 = $D001 : HPOSP2 = $D002 : HPOSP3 = $D003
SIZEP0 = $D008 : SIZEP1 = $D009 : SIZEP2 = $D00A : SIZEP3 = $D00B
CONSOL = $D01F
AUDF1 = $D200 : AUDC1 = $D201 : AUDF2 = $D202 : AUDC2 = $D203
AUDF3 = $D204 : AUDC3 = $D205 : AUDF4 = $D206 : AUDC4 = $D207
AUDCTL = $D208 : SKCTL = $D20F
NMIEN = $D40E

' --- Memory (design_contract.md section 2; verified by M0 self-check) ---
CHSET = $A000
SCR   = $A400
SHAD  = $A800
DL    = $B700
DLBLOB = $B740      ' title DLI/VBI blob (180 B; $B800+ is PMG space)

' --- Game constants ---
GRAV = 80          ' downward accel (fixed point, 1/64 px per frame^2)
JUMP_V = -640      ' initial jump velocity (~40px apex: clears the 32px
                   ' ledge from the floor; snappy MR-style fixed profile)
MAX_FALL = 400
COYOTE = 6
TILE_SOLID_MIN = 80
TILE_PLAT = 80     ' jump-through platform ledge: solid only when landing
TILE_LADDER = 96
NUM_HEROES = 3
ORDER_LEN = 8      ' song_theme_ord entries; must match the generator output
MUS_RATE = 5       ' frames per 16th step = 180 BPM at 60 fps
TBLOB_VBI = 48     ' blob offsets - MUST match tools/title.py
TBLOB_OLD = 56
TBLOB_CNT = 64
TBLOB_BLINK = 74   ' T0[9] = band rendered on row 10 (PRESS START blink;
                   ' DLIs fire on the last scanline of a row, so T[i]
                   ' displays on row i+1)

' Hero suit colors (PF0, register 708): 0=Ace blue, 1=Jake gold, 2=Max green
DATA suit_col() BYTE = $8A, $2A, $CA

' Display list: 3 blank, mode-4 LMS row 0, 23 more mode-4 rows, JVB (32 bytes)
DATA dlist() BYTE = $70, $70, $70, $44, $00, $A4, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $41, $00, $A0

' --- State ---
' Spawn standing on the platform ledge (top of tile row 18 = y 144), so
' the first frame shows a stable hero, not a mid-air fall. The auto-patrol
' then walks him back and forth across the ledge; walking off either edge
' drops him to the floor; jump tests the platform landing.
py = 112 : py_fp = py * 64
px = 56 : px_fp = px * 64
vx = 0 : vy = 0
on_ground = 0 : coyote_t = 0 : anim_t = 0 : anim_f = 0 : facing = 1
old_px = px : old_py = py : old_f = -1
hero_id = 0 : prev_sel = 0 : prev_trg = 1
sfx_t = 0
last_rt = 0 : mus_accum = 0 : mus_step = 0 : mus_idx = 0
song_id = 1 : mus_rate = MUS_RATE
gmode = 0 : blink_t = 0 : blink_on = 1

' =============================================================
PROC Fail code
  PRINT "SELF-CHECK FAILED: " : PRINT code
  DO : LOOP
ENDPROC

PROC InitHardware
  POKE SDMCTL, 0
  POKE NMIEN, $40
  POKE AUDCTL, 0
  POKE SKCTL, 3

  ' Memory self-check: poke/read back every buffer region head.
  POKE CHSET, $55
  IF PEEK(CHSET) <> $55 THEN EXEC Fail 1
  POKE SHAD, $AA
  IF PEEK(SHAD) <> $AA THEN EXEC Fail 2
  POKE DL, $BB
  IF PEEK(DL) <> $BB THEN EXEC Fail 3

ENDPROC

PROC StartGame
  ' Leave the title DLIs behind (the VBI chain stays hooked up; VDSLST
  ' goes quiet with NMIEN bit 7 off).
  POKE NMIEN, $40
  gmode = 1

  ' Gameplay charset + M0 room screen
  MOVE ADR(charset_data), CHSET, 1024
  MSET SCR, 960, 0
  MSET SCR + 22 * 40, 40, 84
  MSET SCR + 23 * 40, 40, 84
  ' Platform ledge (tile 80, 9 cells at cols 10-18 = px 40-75). Kept
  ' inside the PMG-safe zone (px clamp 76, sprite ends clock 215) so the
  ' ledge's visual right edge is reachable and walk-off-able.
  MSET SCR + 18 * 40 + 10, 9, 80

  ' Display list back to plain mode-4 rows (no DLIs)
  DPOKE ADR(dlist) + 30, ADR(dlist)
  POKE ADR(dlist) + 3, $44
  FOR i = 6 TO 28
    POKE ADR(dlist) + i, $04
  NEXT i
  DPOKE SDLSTL, ADR(dlist)
  POKE CHBAS, CHSET / 256

  ' Shared playfield palette (shadows 708-712; OS VBI copies them)
  POKE 708, suit_col(hero_id)
  POKE 709, $0C
  POKE 710, $26
  POKE 711, $36
  POKE 712, $00

  ' Hero is a hardware PMG overlay: three double-width players (P0-P2)
  ' overlapping at one HPOS, one per sprite color plane (suit/metal/
  ' skin). Same PMG layout as the title figure: PMBASE $B8, double-line
  ' players at $BA00/$BA80/$BB00 (128 B each, 1 byte = 2 scanlines).
  ' Blank all PMG RAM and park the players first so no stale title
  ' overlay can render (that was the vertical-stripes bug: SDMCTL with
  ' PMG DMA on while the title figure data was still in PMG RAM).
  POKE SDMCTL, 46
  POKE PMBASE, $B8
  POKE GRACTL, 3
  ' GPRIOR bit0 = 0: players over playfield. (3 = PF over P0/P1, which let
  ' platform dots paint over the hero's visor plane P0.)
  POKE GPRIOR, 0
  POKE SIZEP0, 1 : POKE SIZEP1, 1 : POKE SIZEP2, 1 : POKE SIZEP3, 0
  MSET $B800, 2048, 0
  POKE HPOSP0, 0 : POKE HPOSP1, 0 : POKE HPOSP2, 0 : POKE HPOSP3, 0
  ' Player color shadows (OS VBI copies 704-707 to COLPM0-3)
  POKE 704, suit_col(hero_id)
  POKE 705, $0C
  POKE 706, $36
  POKE 707, 0

  ' Fresh hero state for a new run
  px = 56 : py = 112
  px_fp = px * 64 : py_fp = py * 64
  vx = 0 : vy = 0
  on_ground = 0 : coyote_t = 0 : anim_t = 0 : anim_f = 0
  facing = 1 : prev_trg = 1
  old_px = px : old_py = py : old_f = -1
  sfx_t = 0
ENDPROC

PROC InitTitle
  ' Poster screen, full title charset page, DLI blob at $B740
  MOVE ADR(title_bin), SCR, 960
  MOVE ADR(title_chr), CHSET, 1024
  MOVE ADR(title_dli), DLBLOB, 180

  ' Display list: DLI on row 0 ($C4) and rows 1-22 ($84); row 23 plain
  DPOKE ADR(dlist) + 30, ADR(dlist)
  POKE ADR(dlist) + 3, $C4
  FOR i = 6 TO 27
    POKE ADR(dlist) + i, $84
  NEXT i
  POKE ADR(dlist) + 28, $04
  DPOKE SDLSTL, ADR(dlist)
  POKE CHBAS, CHSET / 256
  POKE SDMCTL, 46

  ' PMG overlay over the figure: four normal-width (8 color clock)
  ' players side by side (double line, so players live at PMBASE $B8 +
  ' $200/$280/$300/$380 and one byte covers 2 scanlines). Missiles stay
  ' blank. Colors go to the shadow registers 704-707; the OS VBI copies
  ' them to $D012-$D015.
  ' HPOS: mode-4 pixels are 1 color clock wide (160 px playfield = 160
  ' clocks) and the normal playfield's left edge sits at HPOS 48. The
  ' figure spans cells 16-23 = playfield px 64-95 = HPOS 112-143. One
  ' overlay bit (1 bit per scaled px in gen/title_pmg.bin) is exactly
  ' 1 clock, so players are NORMAL width and P0..P3 at HPOS
  ' 112/120/128/136 tile the figure left to right. GPRIOR = 3 (priority
  ' select 11) puts the players above the figure's playfield pixels -
  ' with GPRIOR 0 they hide behind the figure and only leak through its
  ' background gaps.
  MSET $B980, 128, 0
  MOVE ADR(title_pmg), $BA00, 512
  POKE PMBASE, $B8
  POKE GPRIOR, 3
  POKE SIZEP0, 0 : POKE SIZEP1, 0 : POKE SIZEP2, 0 : POKE SIZEP3, 0
  POKE HPOSP0, 112 : POKE HPOSP1, 120 : POKE HPOSP2, 128 : POKE HPOSP3, 136
  POKE 704, $26 : POKE 705, $0A : POKE 706, $0A : POKE 707, $26
  POKE GRACTL, 3

  ' Mask ALL NMIs while patching the vectors: InitHardware already turned
  ' the VBI on (NMIEN=$40), so a VBI NMI landing between the two byte stores
  ' of DPOKE 548 reads a half-updated VVBLKD ($70/$C0 = $C070, mid-instruction
  ' inside the OS VBI) and JMPs there -> KIL crash.
  POKE NMIEN, 0
  ' Chain the OS VBI behind ours (keeps RTCLOK + shadow register updates),
  ' then enable both NMI sources. The blob's VBI resets the DLI row count
  ' every frame; the row-0 DLI rolls CNT from $FF to 0.
  ' Poke the OS VBI address byte-by-byte: FastBasic arithmetic is signed
  ' 16-bit, so ov / 256 would store $E5 for an OS vector like $E47A
  ' (negative truncation) and mis-chain the VBI on real hardware.
  ov = PEEK(548) + PEEK(549) * 256
  POKE DLBLOB + TBLOB_OLD, PEEK(548)
  POKE DLBLOB + TBLOB_OLD + 1, PEEK(549)
  DPOKE 548, DLBLOB + TBLOB_VBI
  DPOKE 512, DLBLOB
  POKE NMIEN, $C0

  ' Row-0 palette until the first DLI (navy backdrop; the DLI bands then
  ' hold the per-row gradient - T[i] renders on row i+1)
  POKE 708, $0E : POKE 709, 0 : POKE 710, 0 : POKE 711, 0
  POKE 712, $80
ENDPROC

PROC TitleFrame
  ' Belt-and-braces: re-assert the PMG overlay state every frame.
  ' Screenshot forensics proved the registers already hold the init
  ' values at render time, so this is insurance against future runtime
  ' agents, not a fix. It also refreshes the player data in case
  ' $BA00-$BBFF ever gets scribbled.
  MOVE ADR(title_pmg), $BA00, 512
  POKE GPRIOR, 3
  POKE SIZEP0, 0 : POKE SIZEP1, 0 : POKE SIZEP2, 0 : POKE SIZEP3, 0
  POKE HPOSP0, 112 : POKE HPOSP1, 120 : POKE HPOSP2, 128 : POKE HPOSP3, 136
  POKE 704, $26 : POKE 705, $0A : POKE 706, $0A : POKE 707, $26

  ' Blink PRESS START by poking the row-9 COLPF0 band entry (T0[8]; the
  ' DLIs re-read the table every frame, so the table byte is the truth).
  INC blink_t
  IF blink_t >= 20
    blink_t = 0
    blink_on = 1 - blink_on
    IF blink_on = 1
      POKE DLBLOB + TBLOB_BLINK, $0E
    ELSE
      POKE DLBLOB + TBLOB_BLINK, 0
    ENDIF
  ENDIF

  ' START (CONSOL bit 0) or joystick fire starts the game
  IF (PEEK(CONSOL) & 1) = 0 OR PEEK(644) = 0
    EXEC StartGame
  ENDIF
ENDPROC

PROC UpdateSong
  ' Frame-driven: advances by elapsed VBlanks, never by loop iterations.
  now_rt = PEEK(20)
  dt = (now_rt - last_rt) & 255
  last_rt = now_rt
  IF dt = 0 THEN EXIT
  IF dt > 8 THEN dt = 8
  mus_accum = mus_accum + dt

  DO
    IF mus_accum < mus_rate THEN EXIT
    mus_accum = mus_accum - mus_rate
    pat = song_theme_ord(mus_idx)
    ptr = ADR(music_pat) + pat * 128 + mus_step * 8
    POKE AUDF1, PEEK(ptr)
    POKE AUDC1, PEEK(ptr + 1)
    POKE AUDF2, PEEK(ptr + 2)
    POKE AUDC2, PEEK(ptr + 3)
    POKE AUDF3, PEEK(ptr + 4)
    POKE AUDC3, PEEK(ptr + 5)
    INC mus_step
    IF mus_step >= 16
      mus_step = 0
      INC mus_idx
      IF mus_idx >= ORDER_LEN THEN mus_idx = 0
    ENDIF
  LOOP
ENDPROC

PROC UpdateSfx
  IF sfx_t = 0 THEN EXIT
  DEC sfx_t
  IF sfx_t = 0
    POKE AUDC4, 0
  ELSE
    POKE AUDF4, 200 - sfx_t * 8
    POKE AUDC4, 10
  ENDIF
ENDPROC

PROC SfxJump
  sfx_t = 12
ENDPROC

' Tile at playfield column/row (tile index = screen byte)
PROC TileAt c r
  IF c < 0 OR c > 39 OR r < 0 OR r > 23
    TILE = 84
  ELSE
    TILE = PEEK(SCR + r * 40 + c)
  ENDIF
ENDPROC

PROC Solid t
  SOLID = (t >= TILE_SOLID_MIN AND t < 96) OR t = 13
ENDPROC

' Side collision: the jump-through platform (TILE_PLAT) must NOT block
' horizontal movement - only landing (vertical) treats it as solid.
PROC SolidSide t
  SOLID = (t >= TILE_SOLID_MIN AND t < 96 AND t <> TILE_PLAT) OR t = 13
ENDPROC

PROC MoveAndCollide
  ' Horizontal: probe the LEADING edge of the visible 8px sprite
  ' (px..px+7): (px+7)/4 walking right, (px+1)/4 walking left or idle.
  px_fp = px_fp + vx
  px = px_fp / 64
  IF vx > 0
    c = (px + 7) / 4
  ELSE
    c = (px + 1) / 4
  ENDIF
  r1 = (py + 2) / 8
  r2 = (py + 28) / 8
  EXEC TileAt c, r1
  EXEC SolidSide TILE
  IF SOLID
    px_fp = px_fp - vx
    vx = 0
    px = px_fp / 64
  ENDIF
  IF px < 0
    px = 0 : px_fp = 0
  ENDIF
  ' px <= 76 keeps the double-width player fully on screen with margin
  ' (the sprite covers px..px+7, HPOS = 48+2*px = 200 max, sprite ends
  ' clock 215; the playfield ends at clock 368) AND stays past the
  ' platform's right fall-off point (px 69 for the cols 10-18 ledge),
  ' so the ledge can be walked off both edges without spilling off the
  ' screen.
  IF px > 76
    px = 76 : px_fp = 76 * 64
  ENDIF

  ' Vertical: 32px tall box, feet probe one pixel below the sprite
  py_fp = py_fp + vy
  IF vy < MAX_FALL THEN vy = vy + GRAV
  py = py_fp / 64

  on_ground = 0
  IF vy >= 0
    r = (py + 32) / 8
    ' Leading-foot support on the VISIBLE sprite (8 mode-4 px wide,
    ' px..px+7): walking right the right foot (px+7) must stay on solid
    ' ground, walking left the left foot (px+1); idle = either foot.
    ' The hero drops off a ledge exactly when the visible foot crosses
    ' the platform's visual edge (right fall at px 69, left fall at
    ' px 38 for the cols 10-18 = px 40-75 ledge), so he never stands
    ' with the sprite overhanging past the visual edge.
    IF vx > 0
      c1 = (px + 7) / 4
      EXEC TileAt c1, r
      EXEC Solid TILE
      IF SOLID THEN on_ground = 1
    ELIF vx < 0
      c1 = (px + 1) / 4
      EXEC TileAt c1, r
      EXEC Solid TILE
      IF SOLID THEN on_ground = 1
    ELSE
      c1 = (px + 1) / 4
      EXEC TileAt c1, r
      EXEC Solid TILE
      IF SOLID THEN on_ground = 1
      c1 = (px + 7) / 4
      EXEC TileAt c1, r
      EXEC Solid TILE
      IF SOLID THEN on_ground = 1
    ENDIF
    IF on_ground
      py = r * 8 - 32
      py_fp = py * 64
      vy = 0
    ENDIF
  ENDIF
  IF py > 152
    py = 152 : py_fp = py * 64
  ENDIF
ENDPROC

PROC PMGRender
  ' Hardware sprite: skip entirely when nothing changed (static hero =
  ' zero render work). P0-P2 are double-width (16 px) players overlapping
  ' at one HPOS, one per color plane of gen/hd_pmg.bin.
  IF px = old_px AND py = old_py AND anim_f = old_f THEN EXIT
  ' mode-4 px = 2 color clocks; full-width playfield starts at HPOS 48
  h = 48 + px * 2
  POKE HPOSP0, h : POKE HPOSP1, h : POKE HPOSP2, h
  ' 3 blank DL lines = 24 scanlines; double-line PMG = 2 scanlines/byte,
  ' and sprite byte b renders at scanline 2*b-6 (measured in Altirra), so
  ' ro = 16 + py/2 puts the feet (art row 31 = byte ro+15) on scanlines
  ' py+56/py+57 = exactly the surface top (24 + py + 32): feet flush on
  ' the floor/platform, no black padding underneath (collision uses py).
  ro = 16 + py / 2
  oro = 16 + old_py / 2
  ' Flicker fix: never clear the whole plane (a 128-byte wipe caught by
  ' the beam showed as flicker). Write the new 16-row window first, then
  ' clear only the part of the old window the new one does not cover.
  FOR p = 0 TO 2
    b = $BA00 + p * $80
    MOVE ADR(hd_pmg) + anim_f * 48 + p * 16, b + ro, 16
    IF oro <> ro
      IF oro < ro
        MSET b + oro, ro - oro, 0
      ELSE
        MSET b + ro + 16, oro - ro, 0
      ENDIF
    ENDIF
  NEXT p
  old_px = px : old_py = py : old_f = anim_f
ENDPROC

' =============================================================
EXEC InitHardware
EXEC InitTitle
last_rt = PEEK(20)

DO
  ' Wait for vertical blank FIRST, so per-frame work starts at the top of
  ' the frame with maximum time before the beam reaches the sprite region.
  ' PAUSE 0, not PAUSE 1: FastBasic's PAUSE n waits n+1 RTCLOK ticks, so
  ' PAUSE 1 ran the loop at 30fps (slow patrol, laggy input, dt-capped
  ' music crawl). PAUSE 0 waits exactly one frame.
  PAUSE 0
  EXEC UpdateSong
  EXEC UpdateSfx

  IF gmode = 0
    EXEC TitleFrame
  ELSE
  st = PEEK(632)
  trg = PEEK(644)

  ' Horizontal input -> velocity, Montezuma's-Revenge style (extracted
  ' from the MR xex on main): while a direction is held the hero moves at
  ' a CONSTANT speed - no accel ramp, no friction drift; on release he
  ' stops dead (vx = 0) and the walk anim halts immediately.
  ' STICK0: 15=center, 14=up, 13=down, 11=left, 7=right, 10=up-left,
  ' 6=up-right, 9=down-left, 5=down-right.
  ' Ground top speed is higher than air control, so jumps don't carry
  ' the hero clear across the screen.
  IF on_ground = 1
    vmax = 180
  ELSE
    vmax = 100
  ENDIF
  IF st = 11 OR st = 10 OR st = 9
    vx = -vmax
    facing = -1
  ELIF st = 7 OR st = 6 OR st = 5
    vx = vmax
    facing = 1
  ELSE
    vx = 0
  ENDIF

  ' Jump with fire, coyote time
  IF on_ground
    coyote_t = COYOTE
  ELSE
    DEC coyote_t
  ENDIF
  ' edge-triggered: holding fire must not bunny-hop on landing
  IF trg = 0 AND prev_trg = 1 AND coyote_t > 0 AND vy = 0
    vy = JUMP_V
    coyote_t = 0
    EXEC SfxJump
  ENDIF
  prev_trg = trg

  EXEC MoveAndCollide

  ' SELECT cycles hero (edge-detected, CONSOL bit 1 = 0 when pressed)
  c = PEEK(CONSOL)
  sel_down = 0
  IF (c & 2) = 0 THEN sel_down = 1
  IF sel_down = 1 AND prev_sel = 0
    INC hero_id
    IF hero_id >= NUM_HEROES THEN hero_id = 0
    POKE 708, suit_col(hero_id)
    POKE 704, suit_col(hero_id)
  ENDIF
  prev_sel = sel_down

  ' Animation: walk cycle when moving, idle otherwise
  IF vx <> 0
    INC anim_t
    IF anim_t >= 6
      anim_t = 0
      anim_f = 1 + (anim_f & 1)
      IF anim_f > 2 THEN anim_f = 1
    ENDIF
  ELSE
    anim_f = 0
  ENDIF
  IF vy <> 0 THEN anim_f = 3

  EXEC PMGRender
  ENDIF
LOOP
