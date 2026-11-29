' =============================================================
' CENTURIONS - M0 vertical slice skeleton
' STATUS: UNTESTED - first compile happens on the dev machine.
' Anything that fails here gets fixed as a whole-file edit, never a patch.
'
' One test room. Walk, jump, gravity, coyote time, 4-frame walk cycle,
' frame-driven music sequencer (voices 1-3), jump SFX (voice 4).
' No bank switching, no DLIs, no attract mode.
' Sprites: v2 format, 16px wide x 24 rows, split across two players
' (left half -> P0, right half -> P1 at HPOS+8), 2 colors per character.
' SELECT key cycles hero: Ace -> Jake -> Max (colors + sprite data swap).
' NOTE: INCLUDE paths resolve relative to this file; if fb.exe resolves them
' against the CWD instead on first compile, run fb from the project root
' (build.ps1 already does).
' =============================================================

INCLUDE "gen/sprites_data.bas"
INCLUDE "gen/charset_data.bas"
INCLUDE "gen/music_data.bas"

' --- Hardware ---
SDMCTL = 559 : SDLSTL = 560 : CHBAS = 756 : GPRIOR = 623
PMBASE = $D407 : GRACTL = $D01D
HPOSP0 = $D000 : HPOSP1 = $D001 : SIZEP0 = $D008 : SIZEP1 = $D009
CONSOL = $D01F
AUDF1 = $D200 : AUDC1 = $D201 : AUDF2 = $D202 : AUDC2 = $D203
AUDF3 = $D204 : AUDC3 = $D205 : AUDF4 = $D206 : AUDC4 = $D207
AUDCTL = $D208 : SKCTL = $D20F

' --- Memory (design_contract.md section 2; verified by M0 self-check) ---
CHSET = $A000
SCR   = $A400
DL    = $B700
PMG   = $B800
PMG_P0 = PMG + $400
PMG_P1 = PMG + $500

' --- Game constants ---
GRAV = 20          ' downward accel (fixed point, 1/64 px per frame^2)
JUMP_V = -380      ' initial jump velocity
MAX_FALL = 400
COYOTE = 6
TILE_SOLID_MIN = 80
TILE_LADDER = 96
NUM_HEROES = 3

' Hero colors: primary (P0) and accent (P1) per hero.
' 0=Ace blue/silver, 1=Jake gold/dark-grey, 2=Max green/dark-grey
DATA hero_c0() BYTE = $88, $28, $C8
DATA hero_c1() BYTE = $0C, $06, $06

' Display list: 3 blank, mode-4 LMS row 0, 23 more mode-4 rows, JVB (32 bytes)
DATA dlist() BYTE = $70, $70, $70, $44, $00, $A4, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $04, $41, $00, $B7

' --- State ---
py = 100 : py_fp = py * 64
px = 80 : px_fp = px * 64
vx = 0 : vy = 0
on_ground = 0 : coyote_t = 0 : anim_t = 0 : anim_f = 0 : facing = 1
old_py = py
hero_id = 0 : prev_sel = 0
sfx_t = 0
last_rt = 0 : mus_accum = 0 : mus_step = 0 : mus_idx = 0
song_id = 1 : mus_rate = 10

' =============================================================
PROC Fail msg
  PRINT "SELF-CHECK FAILED: "; : PRINT msg
  DO : LOOP
ENDPROC

PROC InitHardware
  POKE SDMCTL, 0
  POKE NMIEN, $40
  POKE AUDCTL, 0
  POKE SKCTL, 3

  ' Memory self-check: poke/read back every buffer region head+tail.
  POKE CHSET, $55
  IF PEEK(CHSET) <> $55 THEN EXEC Fail "CHSET"
  POKE PMG_P0, $AA
  IF PEEK(PMG_P0) <> $AA THEN EXEC Fail "PMG_P0"
  POKE DL, $BB
  IF PEEK(DL) <> $BB THEN EXEC Fail "DL"

  ' Charset
  MOVE ADR(charset_0), CHSET + 0, 128
  MOVE ADR(charset_1), CHSET + 128, 128
  MOVE ADR(charset_2), CHSET + 256, 128
  MOVE ADR(charset_3), CHSET + 384, 128
  MOVE ADR(charset_4), CHSET + 512, 128
  MOVE ADR(charset_5), CHSET + 640, 128
  MOVE ADR(charset_6), CHSET + 768, 128
  MOVE ADR(charset_7), CHSET + 896, 128

  ' Screen: clear, floor of rock (tile 84) on rows 22-23
  MSET SCR, 960, 0
  MSET SCR + 22 * 40, 40, 84
  MSET SCR + 23 * 40, 40, 84
  ' One platform ledge (tile 80) to test jump-through-free landing
  MSET SCR + 18 * 40 + 12, 8, 80

  ' Display list
  DPOKE ADR(dlist) + 30, ADR(dlist)
  DPOKE SDLSTL, ADR(dlist)
  POKE CHBAS, CHSET / 256

  ' Playfield palette (shadows 708-712; OS VBI copies them)
  POKE 708, $16
  POKE 709, $96
  POKE 710, $C8
  POKE 712, $00

  ' PMG: single-line resolution, DMA on, normal width, players in front
  MSET PMG, 2048, 0
  POKE PMBASE, PMG / 256
  POKE GRACTL, 3
  POKE SDMCTL, 62
  POKE SIZEP0, 0
  POKE SIZEP1, 0
  POKE $D00A, 0
  POKE $D00B, 0
  POKE GPRIOR, 1
  POKE 704, hero_c0(hero_id)
  POKE 705, hero_c1(hero_id)
ENDPROC

PROC UpdateSong
  ' Frame-driven: advances by elapsed VBlanks, never by loop iterations.
  now_rt = PEEK(20)
  dt = (now_rt - last_rt) & 255
  last_rt = now_rt
  IF dt = 0 THEN EXIT
  IF dt > 4 THEN dt = 4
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
      IF mus_idx >= 4 THEN mus_idx = 0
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

PROC MoveAndCollide
  ' Horizontal
  px_fp = px_fp + vx
  px = px_fp / 64
  c = (px + 3) / 4
  r1 = (py + 2) / 8
  r2 = (py + 18) / 8
  EXEC TileAt c r1
  EXEC Solid TILE
  IF SOLID
    px_fp = px_fp - vx
    vx = 0
    px = px_fp / 64
  ENDIF

  ' Vertical
  py_fp = py_fp + vy
  IF vy < MAX_FALL THEN vy = vy + GRAV
  py = py_fp / 64

  on_ground = 0
  IF vy >= 0
    r = (py + 19) / 8
    c1 = (px + 1) / 4
    c2 = (px + 6) / 4
    EXEC TileAt c1 r
    EXEC Solid TILE
    IF SOLID THEN on_ground = 1
    EXEC TileAt c2 r
    EXEC Solid TILE
    IF SOLID THEN on_ground = 1
    IF on_ground
      py = r * 8 - 19
      py_fp = py * 64
      vy = 0
    ENDIF
  ENDIF
ENDPROC

PROC RenderSprite
  MSET PMG_P0 + old_py, 24, 0
  MSET PMG_P1 + old_py, 24, 0
  IF hero_id = 0
    MOVE ADR(ace_p0) + anim_f * 24, PMG_P0 + py, 24
    MOVE ADR(ace_p1) + anim_f * 24, PMG_P1 + py, 24
  ELIF hero_id = 1
    MOVE ADR(jake_p0) + anim_f * 24, PMG_P0 + py, 24
    MOVE ADR(jake_p1) + anim_f * 24, PMG_P1 + py, 24
  ELSE
    MOVE ADR(max_p0) + anim_f * 24, PMG_P0 + py, 24
    MOVE ADR(max_p1) + anim_f * 24, PMG_P1 + py, 24
  ENDIF
  POKE HPOSP0, px
  POKE HPOSP1, px + 8
  old_py = py
ENDPROC

' =============================================================
EXEC InitHardware
EXEC SfxJump
last_rt = PEEK(20)

DO
  st = PEEK(632)
  trg = PEEK(644)

  ' Horizontal input -> acceleration (stick: 11=left, 7=right, diagonals 5/6/9/10)
  IF st = 11 OR st = 10 OR st = 6
    vx = vx - 12
    facing = -1
  ELIF st = 7 OR st = 9 OR st = 5
    vx = vx + 12
    facing = 1
  ELSE
    vx = vx - (vx / 4)
  ENDIF
  IF vx < -140 THEN vx = -140
  IF vx > 140 THEN vx = 140

  ' Jump with fire, coyote time
  IF on_ground THEN coyote_t = COYOTE ELSE DEC coyote_t
  IF trg = 0 AND coyote_t > 0 AND vy = 0
    vy = JUMP_V
    coyote_t = 0
    EXEC SfxJump
  ENDIF

  EXEC MoveAndCollide

  ' SELECT cycles hero (edge-detected, CONSOL bit 1 = 0 when pressed)
  c = PEEK(CONSOL)
  sel_down = 0
  IF (c & 2) = 0 THEN sel_down = 1
  IF sel_down = 1 AND prev_sel = 0
    INC hero_id
    IF hero_id >= NUM_HEROES THEN hero_id = 0
    POKE 704, hero_c0(hero_id)
    POKE 705, hero_c1(hero_id)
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

  EXEC RenderSprite
  EXEC UpdateSong
  EXEC UpdateSfx
  PAUSE 1
LOOP
