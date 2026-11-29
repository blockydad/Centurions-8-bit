# Engine Design Contract

This document is the constitution for the Centurions engine. Every change to
the engine either conforms to it, or changes the document first in the same
commit. Rules here exist because their violation (or absence) destroyed the
first attempt at this game.

## 1. Shipping format

- **Development target:** disk executable (`.xex`), 64KB 800XL, no DOS resident
  at runtime (Altirra boots the xex directly).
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
| Display list  | `$B700`     | 32 bytes; must not cross a 1KB boundary        |
| PMG base      | `$B800`     | 2KB-aligned (single-line resolution)           |

Rules:

- Buffers are reserved from the **top** of free RAM, downward, away from the
  FastBasic program and its variable area. Never assume; verify.
- A runtime self-check in the engine's init pokes/reads back one byte of each
  buffer region. If the compiler's variable area collides, this is a build-time
  problem caught in Milestone 0, not a mid-project mystery.

## 3. Player/Missile Graphics

- **Single-line resolution** (SDMCTL bit 4 set, bit 3 = PMG DMA on).
  GTIA reads: missiles at `PMBASE+$300`, players at `PMBASE+$400..$700`.
- All four SIZE registers (`$D008-$D00B`) are explicitly cleared at init and
  whenever display mode changes. Nothing is left to GTIA power-on state.
- Sprite layering: each character is **16 pixels wide x 24 scanlines**, split
  across two players side by side (left half -> even player P0/P2, right half
  -> odd player P1/P3 at HPOS+8). Two colors per character: primary in the
  even player, accent in the odd player, with GTIA priority P0>P1>P2>P3
  letting accent pixels appear anywhere in the 16px width. Heroes ride
  P0/P1; companions and enemies ride P2/P3. Missiles stay free for effects.
- Grid format for source art: '1' = primary, '2' = accent, '.' = empty.
- Sprite data lives in RAM buffers, written by the render routine every frame
  (old rows cleared, new rows drawn). The previous row position is tracked and
  cleared exactly - no `MSET` of the whole 2KB per frame.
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
