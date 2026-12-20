# Working rules for this repo

Josh (repo owner) does not code. Claude writes all code and gives Josh clear,
numbered, linear instructions whenever something is needed from him.

- **Design source of truth:** `docs/design.md`. Read it first. Update it in the
  same commit as any decision change.
- **Active branch:** `fresh-start` (6502 assembly). The branch
  `vibe/skeleton-92b331` is the abandoned Mistral/FastBasic attempt; read it only
  for lessons (`docs/postmortem.md` there), never build on it.
- **Toolchain:** `tools/setup_toolchain.sh` builds ca65/ld65 and a headless
  atari800 (with AltirraOS built in) into `tools/bin/`.
- **Target:** stock 800XL; 128 KB XEGS cartridge (.car type 14, `src/cart128.cfg`;
  bank layout in docs/design.md: v23, moved to 128 KB in v38). Runs on Josh's
  real 800XL from his AVGCart; Josh tests in Altirra day to day.
- **Code space:** the fixed bank (CODE) is full; new code goes in RAMCODE
  (`src/heroes.s`, `src/testhall.s`; bank 4, copied to RAM $0800 at
  power-on; 6 KB). Since v59 the old bank-0 code runs from RAM too and
  bank 0 holds rooms; the display list runs from RAM (dlram).
- **Build:** `tools/build.sh` → `build/citadel.car`. **Test:**
  `python3 -m unittest discover -s tests -v`. Tests drive the real cartridge
  on a headless 800XL through `tools/bin/a8run` (atari800 as a library,
  built by `tools/setup_toolchain.sh`; see `tools/harness/a8.py`).
- **Verified hardware facts:** with a display list starting with 2 × $70
  (v70; was 3 × $70 and row 32 + y), single-line player memory row = 24 + y;
  HPOS = 48 + x (x in mode-4 pixels).
  Checked by screenshot in `tests/test_citadel_physics.py`.
- **Movement model:** `tools/citadel/physics_model.py` is an exact Python
  copy of Jake's 6502 movement code; `tests/test_physics_model.py` proves it
  byte for byte against the cartridge. Any change to movement in
  `src/citadel.s` must be mirrored there (the test fails otherwise).
- **Rooms:** maps (and elevators, spawn) live in `tools/citadel/rooms.py`.
  Every surface needed in play must be reachable (Josh's rule; in the
  Dominion, paths are forward-only - each room's exit from its entrance):
  `tools/citadel/reach.py` plays out real moves with the model — jumps,
  ducking, waiting for and riding lifts; `tests/test_room_reachability.py`
  enforces it (~30–40 s per room). Mark ceiling/decoration-only blocks `x`.
- **Physics/controls are signed off by Josh:** don't retune unless asked.
  Jump = stick up (not while fire is held: fire + up shoots up, v21); fire
  is reserved for shooting; no ladders (elevators).
- **Test before Josh:** every gameplay behavior (movement, collision, timing)
  gets an automated test that runs the real 6502 code in the emulator. A change
  reaches Josh only after its tests pass. Josh judges look and feel in Altirra.
- **One coordinate system:** sprites and collision derive from the same
  position values; ANTIC mode 4/E pixel = 1 color clock; normal playfield
  starts at HPOS 48.
- **Mock-ups first (Josh, 2026-12-19):** any change to imagery (portraits,
  sprites, rooms' look, screens) is shown to Josh as a mock-up and approved
  before it goes into code or a cartridge.
- **Small steps:** one change per deliverable; each deliverable states exactly
  what Josh should look for.
- **No in-place regex patching of source.** Edit files whole, commit to git.
- Verify hardware facts against documentation or the emulator; don't assert
  from memory.
