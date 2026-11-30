# Engine Design Contract

This document is the constitution for the Centurions engine. Every change to
the engine either conforms to it, or changes the document first in the same
commit. Rules here exist because their violation (or absence) destroyed the
first attempt at this game.

## 1. Shipping format

- **Development target:** disk executable (`.xex`), 64KB 800XL, no DOS resident
  at runtime (Altirra boots the xex directly).
- **Integer target REQUIRED:** compile with `-t:atari-int` (build.ps1 does).
  The fixed-point physics assumes integer division; on the default
  floating-point target every position becomes fractional, which corrupts
  cell addresses, the glyph-cache restore window, and the sequencer pointers
  (first live run proved exactly that failure mode).
- **Distribution target (deferred):** 64KB XEGS bank-switched cartridge. The
  cartridge packaging step is added only after gameplay is stable, and its
  memory consequences are re-verified at that time (see section 6).

## 2. Memory map (to be VERIFIED at Milestone 0 - placeholder values below)

The addresses below are the *plan*, not the truth. The FastBasic cross-compiler
allocates its own variables/stack; where it actually places them is checked by
inspecting the generated `centurions.asm` / link map before buffers are
finalized. The generator `tools/build_assets.py` emits the chosen addresses as
constants so the engine and the tools can never disagree.

| Region        | Placeholder | Constraint                                     |
|---------------|-------------|------------------------------------------------|
| Charset       | `$A000`     | 1KB, 1KB-aligned                               |
| Screen RAM    | `$A400`     | 40x24 = 960 bytes                              |
| Screen shadow | `$A800`     | clean screen copy for glyph-cache restore      |
| Display list  | `$B700`     | 32 bytes; must not cross a 1KB boundary        |
| PMG base      | `$B800`     | 2KB-aligned; unused in M0, M1 underlay/effects |

Rules:

- Buffers are reserved from the **top** of free RAM, downward, away from the
  FastBasic program and its variable area. Never assume; verify.
- A runtime self-check in the engine's init pokes/reads back one byte of each
  buffer region. If the compiler's variable area collides, this is a build-time
  problem caught in Milestone 0, not a mid-project mystery.

## 3. Characters: HD mode-4 char-sprites (glyph-cache blitter)

User decision: **HD everywhere** - all characters (heroes, companions,
enemies) use character-based ANTIC mode-4 sprites, not PMG. This is how the
highest-definition Atari 8-bit games (e.g. Great Axe) draw their casts.

- **Grid format for source art:** 16x32 cells, each char a mode-4 pixel:
  '.' = transparent, '1' = suit (PF0), '2' = metal (PF1), '3' = skin (PF3).
- **Multicolor screen codes:** a mode-4 cell whose screen byte has bit 7 set
  renders its glyph in multicolor: bit pairs 00 = BAK (transparent),
  01 = PF0, 10 = PF1, 11 = PF3. Non-multicolor cells (codes < 128) render
  00 = BAK, 01 = PF0, 10 = PF1, 11 = PF2 - this is what all tiles use.
- **Glyph-cache blitter (HDRender):** for each of the <= 25 cells the sprite
  covers (5x5 window), composite the sprite's pre-shifted bytes over the
  original tile glyph (read from the clean SHAD copy) into reserved charset
  slots 14-38, then POKE the screen cell to 128+slot. Any screen byte
  >= 128 is a borrowed cell and is restored from SHAD next frame.
- **Pre-shifted data:** Python emits 4 shift variants (0-3 mode-4 pixels)
  per animation frame; the engine never shifts at runtime. Data layout:
  `gen/hd.bin` = 4 frames x 4 shifts x 160 bytes, frame-major (frame `f`,
  shift `s` at offset `(f*4 + s)*160`); engine byte = `ADR(hd_bin) +
  (f*4 + s)*160 + row*5 + cell`. Loaded via `DATA hd_bin() BYTEFILE`, the
  cross-compiler's raw-binary data directive (there is no INCLUDE statement
  in FastBasic - verified in the compiler grammar, v4.8.1).
- **Shared playfield palette** (tiles and char-sprites share registers):
  708 = PF0 hero suit (Ace `$8A` / Jake `$2A` / Max `$CA`), 709 = PF1 metal
  `$0C`, 710 = PF2 terrain `$26` (brown; `$84` renders blue on NTSC),
  711 = PF3 skin `$36`, 712 = BAK dark.
  Changing hero is a single POKE to 708. Tiles never use pair '1' except
  the cell tile, so terrain never flashes in the suit color.
- **No outline in gameplay sprites:** a mode-4 cell offers only 3 sprite
  colors + transparency, and the third slot is reserved for skin. The 1px
  outline from the concept art returns in **M1** as a PMG underlay player
  (PMG is otherwise unused in gameplay; SDMCTL = 46 in M0 keeps PMG DMA off).
- **Cost control:** only cells the sprite actually covers are re-written;
  empty cells keep their tile code and consume no cache slot. Worst case is
  25 cells x 8 rows of composite (~10-15k cycles); the M0 slice is the
  measurement, not a guess.
- Title screens / static art (M2) may instead use baked non-multicolor codes
  where an outline via PF2 is acceptable (at the cost of the skin slot), or
  DLI mid-screen palette changes. Decided when that milestone is built.

### 3a. PMG (M1 onward: outlines, effects, title accents)

- **Single-line resolution** (SDMCTL bit 4 set, bit 3 = PMG DMA on).
  GTIA reads: missiles at `PMBASE+$300`, players at `PMBASE+$400..$700`.
- All four SIZE registers (`$D008-$D00B`) are explicitly cleared at init and
  whenever display mode changes. Nothing is left to GTIA power-on state.
- Horizontal positions are poked directly to hardware `$D000-$D003` after
  DMActl is stable. Color registers: the OS shadow registers 704-707 are used
  (the OS VBI copies them); we do not fight the OS.

## 4. Music and SFX

- The music sequencer is **driven by real elapsed frames**, not by loop
  iterations: it reads the hardware frame counter (`RTCLOK+2`, location 20)
  and advances one sequencer step per accumulated ticks. `dt = 0` advances
  nothing (never double-steps); `dt` is capped (max 4) so hitches don't
  machine-gun notes.
- If/when the loop overruns its frame budget, music tempo is *immune* by
  design. Slowing gameplay is a bug to fix in the gameplay code; music never
  bends to match it.
- SFX and music never write the same POKEY channel raw while the other is
  live: SFX own voice 4 (`AUDF4/AUDC4`), music owns voices 1-3. No FastBasic
  `SOUND` statements inside the game loop; all POKEY writes are explicit
  `POKE`s to `$D200-$D208`.
- Song data: pattern tables in `gen/`, order lists reference only patterns
  that exist. `tools/build_assets.py` validates order tables against the
  pattern count at build time - a song can never point at an empty pattern
  again.
- Rests are encoded as volume 0 (`AUDC = 0`), never as frequency 0 with a
  live volume byte. A rest can never produce a tone.
- **AUDC's high nibble selects the waveform.** A bare volume byte (high
  nibble 0) selects 5-bit polynomial NOISE, not a tone - the first live
  run played the whole theme as garbled rumble because the generator
  emitted `AUDC = volume`. All melodic voices use distortion `$A`
  (pure tone): `AUDC = $A0 + volume` (`tools/music.py` enforces this).

## 5. Display List Interrupts

- FastBasic 4.7+ has native DLI support; we use it instead of hand-assembled
  machine-code blobs.
- A DLI may only touch registers it documents. No DLI ever writes to the
  `$02xx` page (vectors/shadows) - the first attempt's DLIs zeroed their own
  interrupt vector (`STA $0200/$0201`), a self-destructing time bomb.
- DLI count per frame is minimized; color-band effects that can be done with
  the display list itself (mode lines) are done with the display list.

## 6. Bank switching (cartridge step, deferred)

When the cartridge packaging step is added:

- Only a small allowlist of procedures may write `$D500`. The bank is restored
  to the code bank at the end of every read.
- The mapper's contract is verified *first* with a throwaway test image
  (fill each bank with its own number, display what reads back) before any
  game code relies on it. XEGS 64K reference: bank 7 fixed at `$A000-$BFFF`,
  banks 0-6 selectable at `$8000-$9FFF` via `$D500`.
- Asset windows are read-only to game logic; nothing executes from the
  switchable window.

## 7. Change discipline

- Source files are edited as whole files in git commits. **No regex surgery,
  no in-place string patching, no line-number splicing - ever.** A patch that
  can silently fail to match is a patch that doesn't exist.
- The build script fails loudly: each step verifies its own output exists and
  has the expected size before proceeding.
- One behavior change per iteration. Every iteration is verifiable in Altirra
  by the human before the next change is made.
- Diagnoses come from the Altirra debugger (memory windows, watchpoints,
  break-on-register-write), never from screenshot archaeology alone.

## 8. Verified FastBasic language facts (v4.8.1, from compiler source + probes)

Each fact below was verified against the FastBasic grammar
(`src/syntax/*.syn`) or by compiling a probe and reading the emitted token
stream. These are the traps the first attempt fell into; do not re-learn
them at runtime.

- **`AND` / `OR` are LOGICAL (boolean) operators**, not bitwise. They
  coerce to 0/1 and compile to `TOK_L_AND` / `TOK_L_OR` - the sprite
  merge mask built with them produced 0/+1 instead of a bit mask
  (probe t1). The bitwise operators are **`&` (and), `!` (or), `EXOR`
  (xor)** (probe t2). Boolean use of `AND`/`OR` (e.g. `IF a = 1 OR b = 2`)
  is correct and stays.
- **Precedence is not classic BASIC.** The flattened grammar
  (`INT_EXPR: T_EXPR BIT_EXPR_MORE ...`) makes `&`/`!`/EXOR bind TIGHTER
  than `*`//`MOD`, which bind tighter than `+`/`-`. So `sb ! sb * 2`
  evaluates as `(sb ! sb) * 2`. **Fully parenthesize every bit-math
  expression** - no exceptions.
- **There is no `INCLUDE` statement.** External binaries load with
  `DATA name() BYTEFILE "file.bin"` (path resolves against the .bas
  file's folder first, then the CWD).
- **Single-line `IF ... THEN` executes exactly ONE statement.** Statement
  lists after `:` on that line run unconditionally - a silent-bug hazard.
  Single-line `IF ... THEN ... ELSE` is a parse error; use multi-line
  `IF / ELSE / ENDIF` blocks.
- **`EXEC` arguments are comma-separated**; `PROC` declarations keep
  space-separated parameters. `EXIT` outside a loop but inside a PROC
  compiles to a conditional PROC return (safe, verified by probe t3).
- **Compile with `-t:atari-int`** (section 1): on the default
  floating-point target `/` is real division, which breaks every
  fixed-point computation in the engine.
