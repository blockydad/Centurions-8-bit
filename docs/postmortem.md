# Post-mortem: the first attempt (Gemini project)

Condensed from a full conversation review (2025). Kept in-repo so the failure
modes stay visible to anyone touching this codebase.

## What the project was

"Centurions: Power Xtreme" - 64KB XEGS bank-switched cartridge, FastBasic
cross-compiler, Python asset pipeline (36 rooms, sprite/tileset/music banks),
PowerShell build script, Altirra. Reached: bootable title screen, music, one
attract-mode demo - with graphics corruption, tempo drift, and a source file
progressively corrupted by automated patching.

## Root causes (ranked)

1. **In-place regex/string patching of the single source file, no version
   control.** PowerShell `.Replace()` silently no-ops on whitespace/EOL
   mismatch; .NET regex replacement strings interpreted color values like
   `$0A` as capture substitutions and spliced matched lines into themselves;
   line-slicing deleted an `ENDIF`. Each "fix" either did nothing or broke
   something new. The infinite error loop was the patch mechanism, not the game.
2. **Screenshot-driven diagnosis.** Every bug was "solved" by interpreting a
   PNG. Theories contradicted themselves across turns (the same white bars
   were diagnosed as stretched sprites, then as tiles, then as sprites again).
   The Altirra debugger - memory windows, watchpoints - was never used.
3. **Unverified hardware facts asserted as certainty.** e.g. "`$AA` in ANTIC 4
   renders as vertical stripes" (false - it's a solid color-1 row), "FastBasic
   `SOUND` overwrites `AUDCTL`" (unverified), "MOVE uses zero-page pointers
   $80-$85" (fabricated). Several fix rounds chased these phantoms.
4. **Real bugs present but buried under the noise.** The genuinely correct
   diagnoses (missing PROC name; banner DATA 25 bytes vs MOVE 31; song order
   tables pointing at never-generated patterns 8-12 causing a monotone beep)
   were right, but delivered through the same unreliable patch mechanism.
5. **One real root cause never found:** `SDMCTL = 46` (`$2E`) selects
   *double-line* PMG resolution, while all sprite code wrote player data at
   *single-line* offsets (PMBASE+$400..). GTIA read different memory than the
   code wrote - consistent with the persistent sprite corruption.
6. **Complexity before correctness.** Attract mode, 36 banked rooms, 4 songs,
   DLIs - all built before a single playable room existed. Debugging happened
   at maximum complexity, in the most fragile subsystem, first.

## What was correct and worth keeping as knowledge

- XEGS 64K mapper contract: bank 7 fixed at `$A000-$BFFF`, banks 0-6
  selectable at `$8000-$9FFF` via `$D500` (verified against AtariWiki docs).
- Asset pipeline *architecture*: validated ASCII room maps, RLE packing,
  offset tables, one-command build.
- The music analysis method (pattern tables -> POKEY registers) and the
  rest-encoding rule that came out of it (volume 0, never frequency 0).

## Rules adopted (see design_contract.md)

Git from commit zero; whole-file edits only; loud build asserts; Altirra
debugger over screenshots; frame-driven music sequencer; native FastBasic DLIs;
vertical slice before any subsystem complexity; one change per iteration.
