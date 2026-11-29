# Milestones

Each milestone has acceptance criteria. A milestone is done when *the human
has verified every criterion in Altirra*, not when the code compiles.

## M0 - Vertical slice (current)

One test room. Player (Ace) walks, jumps, falls with gravity; coyote time;
one animation cycle (idle 2-frame + walk 4-frame); one SFX (jump) on voice 4;
a placeholder music loop playing through the sequencer. Colors set explicitly.

**Acceptance:**
- [ ] Boots from `build.ps1 -RunAltirra` with zero manual steps.
- [ ] Walk left/right with stick; jump with fire or up; collision with floor
      and one platform tile; no fall-through at any position tested.
- [ ] Music tempo identical during idle, walking, and jumping (the sequencer
      is frame-driven; it cannot drift with load - verify it doesn't).
- [ ] Sprite renders with 3 colors (P0/P1/overlap), no garbage rows above or
      below the character at any y position.
- [ ] Memory self-check passes (buffers read back where they were written).

## M1 - Title screen + demo hooks

Custom charset title screen, "PRESS START", idle timer hands off to an
attract-mode *stub* that simply resets to title (the real demo comes after
gameplay exists - this time in the right order).

**Acceptance:**
- [ ] Title charset/tile art approved via `previews/` PNGs before build.
- [ ] No DLI yet unless the title needs one color band - if so, native
      FastBasic DLI only.
- [ ] Idle timer -> demo stub -> back to title loops cleanly for 10+ minutes.

## M2 - First real gameplay room

One designed room (not generated): ladder, gate, cell pickup, one enemy drone
with patrol AI, projectile, explosion effect, score.

**Acceptance:**
- [ ] Room tile art approved via previews.
- [ ] Enemy patrol + missile collision (MOPL) verified with HITCLR discipline.
- [ ] Cell pickup increments score and the HUD.
- [ ] Full M0 criteria still pass in this room.

## M3 - Campaign structure

Room progression, briefing screens between operations, victory screen.
Reuses only proven components.

## M4 - Cartridge packaging

Add `make_car_64k.py` step per design contract section 6 (mapper verified
first with a throwaway test image). All M0-M3 acceptance criteria re-run
against the cartridge build.
