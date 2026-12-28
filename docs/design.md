# Centurions: Dominion Descent — Game Design

**The game's name (Josh, 2026-12-13): "Centurions: Dominion Descent"**,
after its final mission - more its own concept than the show's slogan.
(Was "Centurions: Power Xtreme". "Power Xtreme!" stays the heroes' call,
as in the beam-in.) The title screen's subtitle is "DOMINION DESCENT"
(booked, Josh 2026-12-13: `previews/title_redraw_poster_v13.png`).

A 64 KB game for the Atari 8-bit family. **Minimum machine: stock Atari 800XL**
(64 KB RAM, NTSC primary, PAL should still run). Distributed as a 64 KB
bank-switched cartridge (XEGS-style, 8 × 8 KB banks). 128 KB cartridge is the
fallback if the budget below doesn't hold — decided only if we actually run out.

Status of each item: **Decided**, **TBD** (open design question), or
**Proposed** (Claude's suggestion awaiting Josh's sign-off).

## Flow

1. **Title screen** (Decided) — closely evokes `docs/reference/title_reference.png`:
   gradient "CENTURIONS" logo, "DOMINION DESCENT" subtitle (v13, booked), Ace / Max / Jake in
   their X-pose. Theme music plays until the player presses fire on a CX40
   joystick. No demo/attract mode (dropped to save space).
2. **Start screen** (Decided) — simple text: game size, author, year, and a
   prompt to choose the starting mission (by hero).
3. **Briefing** (Decided) — every mission opens with Crystal Kane: context,
   objectives, stakes. Each briefing is a self-contained mini-story so the
   three hero missions can be played in any order.
4. **Missions 1–3** in the player's chosen order (Decided), each ending in a
   boss fight against one of Doc Terror's robot forces (see Bosses).
5. **Dominion Descent** unlocks only after all three hero missions are complete
   (Decided). Final boss: **Doc Terror** (appears nowhere else).
6. **Victory screen.**

Storyline: TBD. Mission order may later depend on the story (TBD).

## Missions

| Operation | Hero | Style (reference) | Setting | Structure |
|---|---|---|---|---|
| Tidal Siege | Max Ray (sea) | Side-scrolling shooter (R-Type); bi-directional like Defender if feasible | Aquatic | One continuous level → Mako (boss) |
| Stratosphere Strike | Ace McCloud (air) | Vertical scrolling shooter (1942) | Sky, not explicitly over water | One continuous level → flying Cybervore Shark (boss) |
| Desert Intercept | Jake Rockwell (land) + Shadow | Overhead run-and-gun (Commando / Front Line) | Desert: terrain, textures, colors | One continuous level → Gog (boss) |
| Dominion Descent | All three | Multi-room platformer (Montezuma's Revenge) | Doc Terror's underground HQ, Dominion | ~12–16 flip-screen rooms → Doc Terror |

- **Desert Intercept:** Shadow accompanies Jake and can be sent to complete
  on-screen tasks; control may switch from Jake to Shadow mid-mission when an
  objective calls for it (Proposed shape; details TBD).
- **Dominion Descent:** interchangeable control of all three heroes (details TBD).
  This is the only mission with jumping physics.
- The old "36 rooms" structure from the Gemini attempt is retired.

### Shared structure: checkpoints and rising difficulty (Josh's idea)
- **Decided (Josh):** each of missions 1–3 is one long level split by
  checkpoints; each section after a checkpoint is harder than the last;
  the level ends in the boss fight. Dominion Descent ends in Hacker,
  then Doc Terror (see Bosses).
- **Decided (Josh): 3 checkpoints per operation.** Start → checkpoint 1
  → checkpoint 2 → checkpoint 3, and the boss fight begins immediately on
  reaching checkpoint 3. So: 3 sections of rising difficulty, then the
  boss. The Citadel follows the same pattern: 3 wings (its ~16 rooms
  split roughly 5/5/6), each harder, then Doc Terror at checkpoint 3.
  Dying sends you back to the last checkpoint reached (a death in a boss
  fight restarts that fight), not to the mission start.
- What "harder" turns into differs per mission (more and faster enemies,
  denser fire, tighter lift timing in the Citadel) but always comes from
  one small per-section table, so the ramp is tunable in one place.

### Lives (Open — Josh raised it, to decide later)
Questions: one shared pool for all Centurions, or a count per hero? Where
can extra lives be earned? Claude's first thoughts, to react to later:
- **Shared pool** reads simplest and fits the Citadel, where all three
  heroes are in play at once (a per-hero count would let one hero's
  deaths end the run while the others are fine, or need a rule for it).
- **Per-hero counts** suit missions 1–3 (one hero each) and could make
  the mission order a real choice, but complicate the Citadel.
- **Extra lives:** a reward for beating each mission boss; a rare Sky
  Vault capsule at a telegraphed hard spot (fits the capsule rules); a
  score threshold. Difficulty level sets the starting count.

### Scoring (Open — Josh, to decide later)
Whether the game keeps a score at all, what earns points, and whether a
score threshold grants extra lives (see Lives). Nothing built yet.

### Saving progress to disk (Open - Josh, to circle back on near the end)
Should the game be able to save progress (e.g. to a disk drive)? To
decide towards the end of the project. Note for then (Claude): the
game keeps POKEY's serial settings plain for its sounds (AUDCTL 0 every
frame, v36); disk I/O uses channels 3 and 4 for the serial clock, so a
save would set them up for the transfer and restore the sound settings
afterwards. A cartridge alone can't store anything; saving needs a disk
drive (or the SD-card disk emulation some multicarts offer).

### Enemy numbers per room (Decided, Josh, 2026-12-03)
- Enemies get more numerous room by room as each Centurion's Dominion
  path goes on, by mixing every sprite trick available. With one
  Centurion drawn (players 0-2) and no lifts:
  1. player 3: one free-moving sprite enemy (today's drone / sentry);
  2. the four missiles as a fifth player: a second sprite enemy (shots
     then drawn as background characters);
  3. reusing player 3 (and the fifth player) further down the screen,
     repositioned mid-frame: about 3-5 sprite enemies, no two sharing a
     horizontal band - suits rooms of stacked floors. Not built yet:
     to be proven in the emulator first;
  4. enemies drawn as background characters (turrets, wall guns,
     crawlers, energy fields): several more, coarser movement, room
     colours only.
- Lifts take sprites too (lift 1 player 3, lift 2 the missiles), so each
  room trades lifts against enemies. The room generator gets these
  limits as rules per room type.
- **Decisions (Josh, 2026-12-07):**
  1. Flicker isn't ruled out: to be judged in a demo, in Altirra and then
     on the real 800XL, before a ruling.
  2. The heroes keep their 3 colours (3 players); sacrifices go elsewhere.
  3. Lifts drawn as smooth character graphics (pre-shifted), freeing their
     sprites - pending a test of the look and feel.
  4. "Rooms in horizontal floors" is fine as a rule for busy rooms, but it
     must not make floor reuse the only trick: the others stay in play.
  5. Smooth (sprite) enemies: drones, sentries, chasers; coarse
     (character) enemies: turrets, wall guns, hazards - drawn in a light
     grey (a colour register of their own where the room allows, or a
     colour change per band of rows) so they don't blend into walls and
     floors. Josh wants to see the coarse ones in action.
- **Shield polish (Josh's questions after v56, 2026-12-07):** a clearer
  line round the hero (an outline drawn into a few characters, pixel-
  aligned to him, its dashes marching); the yellow mustn't light the
  room's border (PF3 to be kept for energy: lasers, the energy door, the
  shield - the border and speckle on another register); a sound as the
  shield forms (and dissolves).
- **Rooms in bulk (Josh asked, 2026-12-07):** yes - a generator built on
  the rules (each Centurion's moves, enemy limits, floors), every room
  proven by the reach checker, rated (length, moves needed, danger) and
  picked to climb in difficulty along each path; hand-made set pieces
  mixed in. Rooms made offline and stored (compressed if need be), not
  generated on the machine.

### Difficulty levels (Proposed, Josh asked if feasible: yes)
- Chosen once on the start screen. Three levels, named after characters
  from the show (Decided, Josh, 2026-12-03):
  - **Lucy**: Easy
  - **Traumatizer**: Intermediate
  - **Uniborg**: Hard
- Cheap on the cartridge (128 KB since v38): one small table of numbers per level
  (enemy speed, fire rate and hit points, how many hits or lives the
  heroes get, capsule contents), read by the same code: a few dozen bytes,
  no extra levels or art.
- What stays the same at every level: the signed-off movement and
  controls, and the room layouts. Lift timing stays too, unless Josh
  wants it varied, because every needed surface must stay reachable;
  the reachability check would then run once per difficulty.
- Each difficulty multiplies the per-section ramp above, so Hard is a
  steeper climb rather than a different game.

## Feel

**Controls (Dominion Descent)** — Decided (Josh): **jump = stick up**
(up-left / up-right jump in that direction); holding up longer jumps higher.
The **fire button is reserved for shooting**.
**No ladders; elevators instead** — Decided (Josh). Up always means jump;
vertical travel between levels of a room uses elevator platforms.

Physics and controls signed off by Josh after test room v2 ("wouldn't change
a thing") — the tuning below is now the baseline; change only on request.

**Level design rule: everything needed must be reachable** — Decided (Josh).
No platform or surface needed in normal play may sit beyond a full jump.
Enforced automatically: `tools/citadel/reach.py` lists every standing
surface Jake can't reach from the spawn, and `tests/test_room_reachability.py`
fails if any exist. Blocks meant only as ceilings or decoration are marked
`x` in the room map and skipped. The checker's jump limits come from the
measured jump, which the physics tests pin down.

**Platforming physics (Dominion Descent)** — Decided target: *Super Mario Bros.,
not Moon Patrol.* Mid-air steering allowed; nothing floaty. Concrete rules,
each one an automated test:
- fast, snappy rise; gravity on the way down stronger than on the way up
- releasing jump early cuts the jump short (variable height)
- air control weaker than ground control
- a few frames of "coyote time" after walking off a ledge
- a jump pressed a few frames before landing still fires (jump buffer)
- collision and the drawn sprite use one shared coordinate system (the bug
  class that sank the Mistral attempt)

Current tuning (`src/citadel.s`, all covered by `tests/test_citadel_physics.py`):
walk top speed 1.25 px/frame reached in 8 frames, stop within 5 frames; full
jump ~29 px (launch 3.0 px/frame), 20 frames up / 14 down; tap = short hop
(< 12 px); air steering about 60% of ground; 5 frames coyote time; jump
press remembered 6 frames before landing; terminal fall 4 px/frame.

**Sprite sizes** — Decided: smaller than the Mistral attempt's 16×32.
On-foot heroes ~8 px wide × 16–20 px tall (Panama Joe scale), three colors
via two overlapped hardware players. Ships ~8–12 px.

## Audio

- Title: the show's theme as a 3–4 voice POKEY arrangement transcribed from
  `Centurions_theme.mid`. Real sampled audio of the full theme does not fit
  (≈60 KB for 30 s). Optional: a 1–2 s sampled "Power Xtreme!" sting (~3 KB) — Proposed.
- Missions 1–3: minimal music; emphasis on a varied set of sound effects and
  audible texture.
- Dominion Descent: music can be more forward to convey gravity.

### Sound effects: Josh's first list (after v22; Claude's plan per item)
POKEY: 4 voices (pure tone or noise, 16 volume steps), plus a
"volume-only" mode for short digitized samples (CPU-heavy while playing).
Effects get priority over music; each effect claims a voice.
1. Jump: a soft noise "whoosh" on take-off; a short low thud on landing.
2. Squash and fall deaths: a "squish" (noise, sliding down in pitch).
3. First enemy hit (the blink): an "Oof". **Decided (Josh): a real
   recorded "oof"** (Josh records it: several takes, phone voice memo;
   Claude cuts and converts it to a 4-bit sample, ~0.2 s, ~500 bytes).
   Play stops for that instant while it plays. Maybe one per hero.
4. Zap death: a buzz/hiss rising in pitch while fading out, in step with
   the pixel cloud.
5. Hero shots sound different from drone and boss shots.
6. Drone hit: an obnoxious buzzing "whaaa" (first two hits); an explosion
   on the third.
7. Energy door: a buzz fading out over the dissolve, like a speaker being
   turned down.
Status: all booked by Josh (v25-v29): oof take 4, lift-off "pulse of
wind", landing thud, footsteps, v25 squish, zap, pew, drone sounds,
explosion, door swell-and-fade, two-voice lift hum, the drone's tritone
rotor hum (v33).

### The waiting heroes: Josh's answer (2026-12-02)
(Josh, after v22, wasn't satisfied with two heroes standing as inactive
decor.) **Decided - Dominion Descent's structure:**
1. Mission briefing from Crystal Kane.
2. Max's melee breaches the way in: he charges through a door into an
   outer room that has three exits to different parts of Dominion.
3. From there each Centurion goes on his own mini-mission inside
   Dominion (one hero in play at a time, no one waiting as decor).
4. All three lead to the final clash with Hacker / Doc Terror. How that
   sequence works (sprites, control in single-player) - later.
Consequences to work through: the "all three travel together" rule and
the waiting-hero drawing apply up to the breach; switching heroes and
the standby grey look need rethinking for the three mini-missions.

**Simultaneous missions, the timer and shields (Josh, 2026-12-02,
tentative - details to tinker with):**
- **Switch any time:** the player can switch between the three
  Centurions' mini-missions whenever needed, without finishing one
  first - all three play out "at the same time".
- **One countdown for all three**, on screen, from the moment Dominion
  Descent begins: all three must reach the inner citadel (Hacker and Doc
  Terror) before it hits zero.
- **Story:** Crystal Kane's briefing says Sky Vault beamed an
  electromagnetic pulse that knocked out Doc Terror's *perimeter* Doom
  drones for a while - that's why the Centurions get in unchallenged -
  but nothing inside Dominion is expected to be affected: expect
  constant obstacles inside. Breaching the outer room triggers the
  fortress's self-destruct (the timer); the three doors seal behind them;
  the only way to survive is to reach the inner citadel. Breaking into it
  puts Hacker and Doc Terror inside the blast too, so Doc Terror has to
  halt the self-destruct - and the final battle plays out.
- **Space bar = shield + switch in one action:** a temporary shield
  forms around the Centurion being left (yellow, pixelated, moving like
  the energy door's crawl), then control switches.
- **Switching back to a shielded Centurion (Josh, 2026-12-05):** his
  shield shows only briefly, then quickly dissolves - he has to take
  evasive action at once against whatever is active in his room (the room
  was frozen as he left it, so its enemies pick up exactly where they
  were). If his shield already ran out, see 1. below.
- **Rooms while a Centurion is away (Josh, 2026-12-05; replaces v55's
  frozen rooms):** the damage he takes while away comes only from the
  shield timer, which stands in for the enemies. His room's enemies are
  taken out while he's away - nothing runs off screen - and the room
  remembers only which enemies are still there (and their damage). On
  switching back they're put in again, placed at that moment (the
  placement rule is set in step 3). Lifts and other machinery: as left.
- **Where the Centurions are together (Josh, 2026-12-05):** all three
  stand together outside the hub; Max breaches; all three appear in the
  hub together; then each goes to his own door (Josh picked, 2026-12-05:
  the self-destruct starts and the three doors begin to seal - the
  player gets all three through, one at a time, before they close). From
  there to Doc Terror's inner hideout no two are ever in the same room.
  Sharing a room otherwise (v55: walking back through doors) is only a
  testing convenience until the forward-only doors (step 4).
- **New direction (Josh, 2026-12-12, after v70): the breach AND the hub's
  door race are one continuous cut scene** - replaces the playable breach,
  the playable hub and the door race below (and v70's together rooms,
  which were a stand-in). It ends by drawing attention to the Centurions
  splitting onto their own paths in the hub, the doors slamming behind
  them, starting the self-destruct timer: the stakes rise, and it marks
  the game's final push. Josh asked for a quasi-2.5D look, like Great
  Axe's (an Atari 8-bit port of Golden Axe) environments. Claude: feasible
  - a cut scene is scripted, so it can have its own character sets and
  colour bands down the screen (display-list interrupts), and figures at
  different depths stand at different heights, so the sprites can be
  reused band by band: all three Centurions in full colour. Mock-ups
  first - but **before them (Josh): talk through Crystal Kane's briefing**
  (what it involves, how it flows into this cut scene).
- **Dominion Descent's briefing (Josh, 2026-12-13):** no set length. Text
  "typed" onto the screen, with a portrait of Crystal Kane whose mouth
  moves; ideally music. She tells them: Sky Vault delivered an EMP to
  Dominion's entrance that disabled all perimeter defences - the chance to
  breach the fortress and infiltrate it; the perimeter is down but the
  interior defences are expected to be intact - expect danger and
  difficulty (wording TBD). Their mission: fight through Doc Terror's
  interior defences to his inner citadel (word not settled) and take him
  out, with Hacker. **Nothing about the self-destruct:** they learn it in
  the breach-and-hub cut scene, which raises the urgency. Open: how the
  pages advance (fire, or on their own) and whether it can be skipped;
  how it hands over to the cut scene; the script's wording (Claude can
  draft).
  **Josh (2026-12-13):** fire speeds up the typing and moves to the next
  page; the briefing can't be skipped as a whole. It hands over with the
  **"POWER XTREME!" beam-in** (Kane's transporter puts the three at
  Dominion's entrance; the breach-and-hub cut scene follows). The script:
  Josh is still thinking it over.
- **The briefing script (Josh, 2026-12-18; Claude's fixes marked [..],
  approved by Josh - "Alright boys" stays without a comma, informal):**
  > Alright boys, Crystal here. You've neutralized every attack Doc
  > Terror has launched so far. But we can't settle for neutralization. It turns out a doom
  > drone that was damaged by Ace [led] our satellites straight to Doc
  > Terror's Arctic fortress, Dominion. You have an opportunity now to
  > eliminate the Doc Terror threat once and for all.
  >
  > Sky Vault has already beamed an EMP to the ground outside the
  > entrance, taking out the entirety of Terror's perimeter defenses. The
  > three of you will follow together shortly. Your mission will be to
  > breach the outer hub and then find your way to Dominion's central
  > bunker, where Doc Terror and his dimwitted sidekick Hacker will likely
  > be waiting.
  >
  > I'd recommend taking branching paths once you're inside to [keep] all
  > three of you [from] hitting a dead end. But be careful. We don't know
  > if our EMP had an effect beyond Dominion's outer walls, so there's no
  > telling what you'll find inside. Each of your exo-frames [has] been
  > equipped with a limited number of energy shields. They don't last
  > long, so use them wisely; replenish them if you can.
  >
  > Good luck[...]
  (Straight apostrophes and "..." - the Atari's font has no curly quotes
  or ellipsis character.) "Central bunker" settles the "inner citadel"
  wording.
- **Josh (2026-12-19): go - build the briefing and the breach-and-hub cut
  scene.** Lives, energy cells, the shield pickup: decided later, once
  something close to the whole game is in place and Josh has played it -
  the weak spots show where boosts belong.
- **Briefing mock-up 1 feedback (Josh, 2026-12-19):** recognizable - keep
  the direction; clean the pixels (face, the stray hair pixels right of
  her head, a neater contour down the right side of her hair). The whole
  background black, the comm screen and Crystal as they are; the text on
  black, in the screen frame's light blue (no text-window colour). The
  heading: "SKY VAULT: MISSION BRIEFING". Her opening: "Alright boys,
  Crystal here." (script updated).
- **Cut scene mock-ups 1-4 feedback (Josh, 2026-12-19):** outside: add
  debris - broken sentries and drones scattered about, damage done to the
  area. The beam-in: squiggly beams from the top of the screen down to
  where each lands, shrinking down to their level and vanishing as they
  appear - and more colourful (Claude: yes - the beams are sprites, which
  run the screen's full height; their colours change down the screen).
  The hub: smaller doors, less symmetrically placed, drawn cleanly against
  the floor (no oddly angled frames); more texture. (The white blob by
  Ace in frame 4 was a stand-in "waving hand" sprite - replaced by a
  waving pose.)
- **Mock-ups round 2 (Josh, 2026-12-19):** the briefing's text: the
  40-column white-on-black option (5 pages, mixed case). Crystal much
  better - a few spots still to clean: Josh marked them (the streak
  above her hair, the notch at her left cheek, the hair block sticking out
  on the right, specks on her shoulders) - cleaned (mock-up 3). The hub
  with its ringed floor: good (Josh). The beam-in and
  the whole outside scene: great. The hub: arrangement and proportions
  right; the floor back to mock-up 1's plain floor with its ring, the
  walls' grid kept.
- **Crystal Kane's look (Josh, 2026-12-19):** reference images
  `docs/reference/crystal_kane_1.png` - `_3.png` (from the show): long
  red-auburn hair swept to one side, blue eyes, red lips; a navy uniform
  with white/light-grey shoulder armour; seen on a Sky Vault comm screen
  (a light-blue framed monitor, consoles behind her) - a natural frame for
  the briefing's portrait.
- **The breach-and-hub cut scene, beat by beat (Josh, 2026-12-18):** the
  beam-in; the Centurions breach the outer hub; then a visual and audible
  alarm - the self-destruct sequence has started. Max works out what has
  happened: "The fortress was set to self-destruct!" Jake: "It's a trap!"
  Max: "We don't have a choice! We have to finish this. Let's find Doc
  Terror before time runs out!" Ace runs to one of the doors, turns and
  waves to the other two: "See you guys when this is all over!" - and
  runs through. Max and Jake high-five, then run through the other two
  doors. Dominion Descent's play then starts with **Ace** (the first
  through a door): cutting to his first challenge begins with the door
  slamming behind him. (Replaces the earlier hub door race: the order and
  the doors are scripted.)
- **The solo paths' first rooms (Josh, 2026-12-18, for later):** each
  Centurion's first couple of challenges need no melee move - it should
  seem it's all shooting down drones and sentries. Melee challenges come
  after, found by trial and error or by reading the game manual (to be
  written, included when Josh puts the game online; players read it or
  struggle through).
- **The solo paths, first slice (Josh, 2026-12-23):**
  - Door slams: after the cut scene, Ace's first room opens with his door
    slamming behind him. Switching to Jake or Max for the first time shows
    no slam - from then on a door slams only when a Centurion passes into
    a new room.
  - Size: not decided in advance - room complexity per difficulty level,
    the 15-minute countdown and how much the whole game (all four phases)
    leaves for Dominion all bear on it, and the heroes move fast, so thin
    rooms go quickly. First slice: **four playable rooms per Centurion
    (12)**, challenges mixed across them, harder room by room; Josh plays
    the 12 for a baseline, then we iterate.
  - Content: each path is mainly about destroying or neutralising Doc
    Terror's drones and machines - varying mixes of enemies in variously
    built rooms - with melee challenges from time to time, each suited to
    that path's Centurion (a conceit Josh accepts).
- **New enemies and sentries (Josh, 2026-12-23):**
  - (References come one machine at a time, not all for Dominion; each is
    filed under the phase Josh names - the Strafer: Stratosphere Strike.)
  - New enemies are welcome, each from a concept mock-up first - but
    evocative of the show: Josh is gathering reference images of Doc
    Terror's typical machines as the starting point.
  - **The Traumatizer (Josh, 2026-12-24; refs `docs/reference/
    traumatizer_1-3.png`: the Kenner toy front and back, and its box).**
    A walking Doom Drone - for Dominion and for Desert Intercept. Green
    (lighter body, dark-green clawed feet with spikes), a squat head with
    orange slit eyes and a sensor box on top, a U-shaped frame body with a
    red-and-orange cone (a gun or drill) hanging in the middle, two long
    arms each with a gun barrel, spiked shoulders and knees; coloured
    decals (orange, yellow, red, blue). The box art shows it striding and
    firing from both arm guns, in groups. **Size (Josh, 2026-12-24):** a
    bit taller than Doc Terror or Hacker, not filling a whole level - with
    the villains at about 30 px (1.5x a Centurion's 20), Claude's starting
    point for the mock-up is ~34-36 px.
  - Shots stay *directly* useless against sentries; they can be beaten
    *indirectly*. Josh's ideas: shoot down something hanging from the
    ceiling so it falls on one; shoot a mine as a sentry rattles past it;
    set off a timed mine to blow as it passes; push a crate into one so it
    is knocked into an electric pool and fries. (So rooms 1-2 of a path
    can have sentries, beaten without melee.)
  - Claude's additions, approved (Josh: use as many as we can, against
    monotony): shoot a lift down onto a sentry patrolling under it; shoot
    a floor hatch open as it crosses (it drops into a pit); shoot a power
    switch that turns on a stretch of electric floor as it crosses; shoot
    a bomb out of a drone's grip onto it.
- **Crystal Kane reference (Josh, 2026-12-19):** `docs/reference/
  crystal_kane_1-3.png` (stills from the show; 3 is her on a Sky Vault
  monitor - the briefing's framing). Long orange-red hair, swept over one
  shoulder; fair skin, blue eyes, red lips; navy uniform with a high
  collar under white/light-grey shoulder armour.
- **Cut scene dialogue (Josh, 2026-12-18):** caption text.
- **Cut scene mock-ups, hardware-true (2026-12-22; awaiting Josh):**
  tools/cutscene/cut_hw.py puts every beat through the hardware's rules
  and reports what can't be drawn (docs/mockups/cuthw_board.png, 12
  beats). All 12 draw with no pixel recoloured. Findings: the outside
  needs 2 character sets (173 different cells; the DLI switches set per
  row), the hub 1 (122). The middle door moved 3 px right and the doors'
  alarm lights up into the character row above the frames (a cell's
  4-colour limit). The countdown can't be ANTIC 2 text - on black its
  letters can only be white or grey - so it is an ANTIC 6 line (20
  columns, big, red) at the top. Sprites: each Centurion is 3 layers;
  standing at different depths they share players; the high-five puts
  Max 6 rows in front of Jake (Jake's hand out, Max's up) so their skin
  layers share one player - 5 of the 5 used. Captions on two ANTIC 2
  lines; Max's long line split over two beats.
- **Josh (2026-12-22): build it** - one change: no "SELF-DESTRUCT
  SEQUENCE ACTIVATED" caption; the players hear the alarm, see something
  is wrong, and learn it from the Centurions' own words.
- **v77: the breach-and-hub cut scene built** (`src/cut.s`,
  `tools/cutscene/cut_assets.py`; C in the test hall plays it alone; it
  follows the briefing's last page). 16 shots, ~24 s: beams grow, shrink
  to the three (beam shimmer sound); Max charges; the wall gives (crash);
  they head in, Max through the hole; the hub: alarm (walls and lamps
  flash red, a siren), the countdown from 15:00 (stand-in), the four
  lines of dialogue, Ace waves and goes through his door, the high-five,
  Jake and Max to their doors, a door slam; then back to the game as it
  was (Dominion's own rooms, where Ace's play starts, don't exist yet).
  How: code and tables in bank 9, copied to RAM $6900 (where the
  briefing's screen was) by CutGo (fixed bank); the scenery in banks 8
  and 10, read by ANTIC there (the broken outside at the outside's
  addresses in bank 10: switching the bank is the cut). A DLI per
  character row sets its colours, character set and its players' places
  and colours from tables the main loop fills.
  Hardware lessons (emulator, checked pixel by pixel against the
  mock-ups in tests/test_cutscene.py): ANTIC's DMA takes nearly all of a
  character row's first line, so only the 3 stores right after WSYNC land
  before it is drawn. So the asset tool plans every scene's registers so
  that at most 3 of the 6 (CHBASE, BAK, PF0-PF3) change from row to row,
  and the DLI's 3 quick stores are patched (CutStage) to be exactly those
  registers; the first row's other registers are set in the vertical
  blank. BAK also colours the borders, so it takes the colour at the
  picture's edges where it can (the scene seems to carry on, no bars).
  A screen must not cross a 4 KB boundary (the hub's at $9000); the
  captions and countdown are copied into a buffer at $7F8C-$7FEF. The
  beams are drawn only where they change (a whole redraw each frame
  overran the frame and flickered); heroes are drawn again only when a
  frame changes. A blank line ($10) before the captions gives their
  colours time to be set.
- **v81: Josh's 800XL notes on v80, and a clean-up** (2026-12-22):
  - The hub's siren blipped at every shot change: channel 1 was silenced
    at each shot's start (most of a frame - ~17 ms - before the sound
    routine set it again). Now only the sound routine touches it, quiet
    only when neither the siren nor the beams play.
  - A fast garbled flash going from the briefing (or C) into the beam-in:
    the briefing's display list stayed on while the cut scene's code was
    copied from another bank, and then a frame of the first row's blue
    filled the screen while the picture was off. Now BrBlank, at the
    vertical blank, turns DLIs, DMA, the border colour and the sound off
    and the briefing's VBI back to the OS's; the cut scene's VBI keeps the
    border black while its picture is off. Game (or briefing), black, the
    beam-in.
  - (Josh) the H key's hub breach test removed, and with it everything
    only it used: the together rooms (outside the hub, the hub; tog.s,
    rm_tog, TogFollow), the waiting heroes drawn into a room (DrawHero,
    the standby images, CHARRAM3) and its tests; the model mirrors it. The
    room transfer's two steps that drew them are kept, so its timing is
    unchanged. T (the test hall) stays: B, C and J work from there.
- **v80: the walk to the hole** (Josh after v79: Jake and Ace only
  sidestepped, stopped well short, and the hub came after a pause). Max
  walks in first (26 frames, the others still walking right); then Jake
  heads down-right and Ace up-right toward the hole (45 degrees, 1 px a
  step each way), and the hub cuts in mid-stride (56 frames). Hardware
  limit: two heroes can't share a character row (the players), so Jake
  stops coming down at y 88 and Ace going up at 114 - from there they walk
  straight on. (A shot's walk may now be cut off by the next scene: cut.)
- **v79: polish after Josh's notes on v78** (mock-ups approved 2026-12-22):
  - The outer wall runs off the screen's right edge: outside, P3 (unused
    there) sits four times wide just past the picture (HPOS 208), solid
    down the wall's rows, coloured per character row from a tenth scene
    table (the rim's light grey, then the face) - the wall carried on into
    the border. Its colour changes two lines into a row (the DLI writes it
    after its quick stores): the rim is 3 lines thicker in the border.
  - The border colour (BAK) prefers the picture's left edge only: the
    left border follows the sky and snow (no dark bars).
  - POWER XTREME! is one ANTIC 7 line (20 columns, 16 lines - the two
    caption lines' place) outside; its letters take PF0-PF3 in turn, run
    through the beams' rainbow while they come down, then hold still. It
    stays up through the charge and the breach; the hub has none (its
    captions stay ANTIC 2).
  - Sounds: the high-five's clap is a short full-volume crack (and the
    thud louder); each door hisses on channel 3 while it slides open and
    shut, over the siren (channel 1), the thud at shut (channel 2).
  - Players pass from one hero to the next as late as they can (a row
    nobody reaches stays with the hero above): the hand-over no longer
    moves with a pose - Max's charge pose had shown a row of skin at Ace's
    place for a frame. The row tables are also updated before heroes are
    redrawn.
- **v78: the cut scene reworked after Josh's notes on v77** (doubled
  heroes, flicker at shot changes, Max below the door and charging at
  walking speed, a flash at the break, the room's flashing wrecking the
  hub - doubled heroes, scrambled captions, red over the text, a pink line
  under the countdown - and teleports to the doors). Causes and fixes:
  - The VBI copied a scene's tables (~20 lines) and only then reset the
    DLI's row: a DLI in the middle left the whole frame's rows one off.
    Now the VBI resets the row first and copies nothing; a scene change
    (outside to hub, once) is done by the main loop with the picture off
    for a frame - a clean cut (two blank frames).
  - The DLI ran ~6 of its 8 lines: each row's three quick stores are now
    worked out once per scene (CutPrep), and the DLI writes all six
    registers only where it has time (the first row, the captions).
  - (Josh) the room no longer flashes: only the lamps over the doors (one
    colour register's values flipped every 16 frames); the siren stays.
  - Shot changes no longer clear all sprite memory: heroes keep their
    slots (Jake, Ace, Max), only the rows a hero leaves are cleared, and
    the layout changes right after the vertical blank. When the beams end,
    the sprites are hidden for that one frame and the heroes appear whole
    on the next.
  - Max lands and charges at the hole's depth (top to bottom outside:
    Jake, Max, Ace) at 2 px a frame; the broken wall is a variant (a few
    rows' LMS changed) applied first thing in its frame. Every picture row
    has its own LMS, so the broken wall and the doors' states are rows
    swapped in the display list.
  - (Josh: no teleports; doors clearly; one at a time) the hub is laid out
    so they walk: Ace behind (52,90), Jake (70,114), Max 6 rows in front of
    Jake (110,120, the fifth player). Ace waves, walks to the near left
    door; it opens over 12 frames, he steps through, it shuts over 12 with
    a thud. Max walks over to Jake for the high-five; Jake walks up to the
    middle door, through; then Max to the right door, through - each door
    on its own.
  - Doors moved 1 px each (27, 94, 135) so their open states fit the
    cells' colours; a sliver of each leaf stays when open. The hole in the
    broken wall is $02, not black (so both walls share registers).
  - Data both scenes' code reads (frames, captions, shots, owners) sits
    at $9400 in both banks 8 and 10, so RAM holds only code and tables.
- **The switch order (Josh, 2026-12-18): Ace, then Jake, then Max** - the
  order play takes after the hub (Ace first through a door), and the order
  Space switches through all of Dominion (Ace -> Jake -> Max -> Ace; the
  code today goes Jake -> Ace -> Max). To change when Dominion's play is
  built.
- **Open (Josh, 2026-12-18): what energy cells give.** Recorded so far
  (Josh, 2026-12-12): cells pad the energy bar (+2, up to 12). But Kane's
  "replenish them if you can" is about the shields - so something must
  refill shields: the cells too, a separate pickup, or both. Extra lives
  from cells: not decided either.
  **Josh (2026-12-19): leaning to option 1** - cells pad the energy bar
  only; shields come back from a separate, rarer pickup (what it is: Josh
  thinking). Extra lives: Josh has competing thoughts - open.
- **The hub, decided (Josh, 2026-12-12, before step 5):** its third
  door is up top, reached by a lift (the other two in the side walls).
  The doors are theatre: any Centurion may take any door, one each (a
  door takes one and seals behind him), and each Centurion's own path
  through Dominion is the same whichever door he took. A door sealing
  before a Centurion is through it: game over, then the Continue screen
  (see Lives, game over and continues - cumulative continues; none
  left: back to the title). Outside the hub the player makes the
  breach: switch to Max and charge its cracked wall. Build plan: v69
  three Centurions in one room (the waiting two drawn as background
  characters in the room's own character set, their shields shown), the
  room outside the hub and Max's breach into the hub; v70 the hub - the
  countdown starting, the three doors sealing, all three through; v71
  the briefing (placeholder text). Until step 6's Continue screen, a
  sealed-out Centurion ends on a plain game-over placeholder.
- **Three in one room, v70 (Claude, per the build plan above):** the
  waiting two as background characters in the room's colours, in the
  together rooms only. No shields there (no enemies; Claude's reading -
  Josh to confirm). **Not approved (Josh, 2026-12-12, after v70): he never
  agreed to the waiting Centurions in the room's blue - and the notes
  already had his earlier decision "waiting heroes go grey, not blue" and
  the three-on-one-screen question still open. Claude built it anyway: a
  mistake. To be decided by Josh before the hub build.**
- **Open (Josh, 2026-12-12): three Centurions on one screen** - before
  v69, and for the Doc Terror battle (Josh is brainstorming it). Limit:
  4 one-colour players; each Centurion is 3 overlaid, so one fits as
  sprites; characters can't take each Centurion's own colours (they share
  the room's colour registers). Options: (1) re-use the players down the
  screen (DLIs, as the test hall's bands) - all three in full colour if
  each holds his own tier (lines no other uses); (2) multicolour players
  (two overlapped give three colours) - two Centurions in full colour
  anywhere, the third from the missiles in one colour; (3) one colour
  each (3 players), anywhere; (4) flicker - 20 Hz with three, not for
  heroes. v69 waits on Josh's picture of the Doc Terror battle (all three
  at once with switching? something else?); the hub may use (1) too.
- **Doc Terror battle, Josh's draft (2026-12-12; not decided, more to
  come from Josh):** (1) each Centurion's path ends on one of three levels
  of the battle room; (2) Doc Terror, drawn in background characters,
  teleports erratically between levels, dissolving and reappearing like
  the crumble animation; (3) the player controls whichever Centurion
  shares his level; (4) the others are paralysed by a machine on each
  level, which shuts down while Doc Terror is on its level (so he isn't
  paralysed) - freeing that Centurion to fight him. Claude's notes: fits
  the hardware (each Centurion full colour on his own level - players
  re-used down the screen; Doc Terror uses no players; player 3 is free
  on each level for a smooth detail on him). Limits: each level must hold
  a full jump inside its own lines - ~7 rows + a floor row, 8 rows a
  level, the whole 24-row screen; Doc Terror up to ~7 rows tall (~2.5x a
  Centurion). To settle: telegraph each teleport (the target level's
  machine powering down first; ~0.5 s); paralysed mid-jump = frozen in
  place with a visible shimmer; "erratic" within rules (never the same
  level twice running, everyone a turn); can his attacks hit paralysed
  Centurions; how he's beaten (one shared health, a share each, attacks
  only one Centurion's melee answers); do the machines matter to the win;
  his attacks; is Hacker there.
  **Josh, later 2026-12-12:** telegraph each teleport - yes; randomness
  within rules - yes. Doc Terror has a health meter that drops with every
  laser hit, more with a melee hit; empty, he explodes - bigger than any
  other explosion in the game - and he's finished. The paralysis machines
  don't matter to the win; after he explodes they're left in ruins. His
  attacks: to be found by trying them. Hacker: whenever Doc Terror is
  badly hurt he teleports off screen and summons Hacker, healing somewhat
  while away; Hacker's attacks are simpler, he takes less damage to beat,
  and he doesn't heal. The two come and go; once Hacker is beaten, Doc
  Terror can't flee any more - the final fight. Claude's notes: the
  levels - 1 ceiling row + 3 floor rows leave 20 rows of space (7, 7, 6),
  so a level can be a little lower than a full jump (it just bumps the
  ceiling); no rows to spare for banners or a health row - the health
  meters go in the status line. Paralysed mid-jump: suggest the beam
  lowers him to the floor under him (a set drift, no physics) rather
  than letting physics run for two Centurions. Hacker: small enough to be
  player 3 on a level (smooth, one colour); Doc Terror flees at set
  health marks and heals back at most to the last mark, so every return
  is weaker (the fight always moves forward).
  **Josh, 2026-12-12 (evening):** paralysed mid-jump - the machine's beam
  catches him and lowers him to the floor (Claude's suggestion, taken).
  Health meter: how it drains, decided later. Doc Terror's healing: flee
  at set marks, heal back at most to the last mark (taken). Hacker:
  background characters too, his own colours - a "boss 1a": smaller than
  Doc Terror but clearly bigger than a Centurion. Doc Terror and Hacker
  never fight at the same time (no synchronised teleports, no crowded
  levels). Mock-ups (Claude, at the game's real scale, placeholder boss
  figures): three levels of 7, 7, 6 open rows with the health meter in
  the status line; a boss's own colours change his level's walls, floor
  and machine with him (the colour registers are per screen line);
  Hacker 4 x 5 characters; a 2-row banner would shrink the levels to 6
  rows and cut Doc Terror's head off.
  **Josh (2026-12-12, after the mock-ups):** mock 1's room. Doc Terror
  only a little taller than a Centurion and twice as wide (his cyborg
  exoframe; true to the cartoon) - 4 x 3 characters, 16 px x 24 lines;
  Hacker the same size, his own colours. (Mock-ups 5, 6: each boss's own
  colour as the accent only - PF2 on his level's lines - so walls keep
  the room's colours; their bodies in the room's steel and ice blend
  with the walls a little - alternatives: his own body colours on his
  level, walls changing with him, as mock 2.)
  **Josh (2026-12-12): final battle levels - Jake on the ground floor,
  Max in the middle, Ace on the upper floor** (each one's path ends on
  his level).
  **Josh (2026-12-12, with reference art):** the bosses in colours close
  to the show - Doc Terror crimson, dark grey secondary, skin in his face
  (half machine, half human); Hacker turquoise, navy secondary (bald head,
  bare chest and arm). The machines must not take the bosses' colours:
  **each level's machine hangs from its ceiling** (decided). Method
  (mock-ups 7, 8): the boss stands on the floor, 3 character rows; on
  just those 3 rows PF1 = his secondary and PF2 = his primary (display-
  list interrupts at the row boundaries, moved with him when he
  teleports); his skin is player 3 (that level's spare player). Nothing
  else on those rows may use PF1 or PF2: the side walls there use a
  steel-only character; the floor's end lights are on the floor row,
  outside. Black (BAK) gives his outlines; laser yellow (PF3) stays the
  shots'. No silver or light grey left for Terror's claw (drawn dark grey).
  Open: Hacker's turquoise ($A6) is near Max's green; a true blue ($96)
  would blend with the room's blue walls.
  **Josh (2026-12-12): bosses' drawings and colours booked** (mock-ups
  7, 8). He asked to show how each ceiling machine is fixed up there;
  mock-ups 9, 10: a mount in the 2 empty lines under the walkway above
  plus the top 3 lines of the machine's top row (its body 3 lines
  shorter) - twin hangers on a plate, or one central pylon. No level
  gets taller; about 6 more characters. **Josh picked the twin
  hangers** (mock 10).
  **Josh (2026-12-12): health and attacks.** Doc Terror's and Hacker's
  meters each hold 40 hits (Terror still heals partly while away, as
  decided). Laser to the body -1, melee -2, **head shot -3** (hardest to
  land with the controls, so the biggest reward). Head = the top 6 lines
  of his 24 (the head rows of mock 7 / 8): a straight shot from a
  standing Centurion meets the body, so a head shot means firing at the
  right moment of a jump.
  Doc Terror attacks: electric charges (the jammer's charge, via the
  enemy-shot missile), lunges, spinning claw slashes. Hacker attacks:
  lunging club-hammer swings; launching his club arm as a retractable
  projectile (the fist flies out along his rows on a cable and comes
  back - drawn in characters, so in his colours: his colours cover the
  whole width of his 3 rows).
  Notes: lunges and the flying fist move in 4-px steps (fine at those
  speeds); each pose (claw spin, hammer swing) is another 4 x 3
  character drawing (12 characters each).
  **Tells (Josh, 2026-12-12):** before each Doc Terror attack, one of his
  eyes flashes briefly, with a sound (cyborg). Before each Hacker attack,
  he vibrates in place briefly.
  **Boss hits cost a Centurion double a drone's or sentry's** (Josh).
  Open: today a drone bomb or sentry hit kills outright (one life), and
  there is no energy meter - so "double" needs one (see Energy cells).
- **Energy cells (Josh, 2026-12-12; an early idea, not in these notes
  until now):** throughout the game the Centurions can pad their
  life/energy by collecting energy cells. Bake them into **every phase**
  (hero missions, Dominion Descent, solo paths) so they can enter the
  final battle with a healthy cushion. Open: how energy relates to lives.
  Correction (Josh): a drone or sentry hit doesn't kill outright - a hero
  takes two (HERO_HP = 2), the next zaps him. (The Gemini document in the
  repo, "centurions game.pdf", is the FastBasic debugging chat; its only
  trace of cells is a "CELLS 0/3" counter in that attempt's status line.)
  **Josh: energy meters, one per Centurion, with energy cells** (agreed).
  Status-line mock-ups (status0-2): (1) one line, a 3-character bar after
  each name - the line is then full, bars in the text colour; (2) a second
  status line of 6-character bars in each hero's colour (sprites under
  them, as under the hearts today) - 8 more screen lines at the bottom
  (228 -> 236 lines; within what ANTIC can show, but near the edge of
  what a TV shows). Both: a tick at the normal maximum (8 in the mock-ups),
  cells padding past it (to 12). Josh to pick; numbers still open.
  **Josh picked the two-line status bar (status3):** energy bars in the
  text's light blue (not the heroes' colours), and the shields no longer
  yellow - light blue too (drops the missiles under them, and their faint
  box). [Correction, Claude: the shields have been light blue since
  v52 - mock-ups 0-2 wrongly showed them yellow; redrawn.] The red
  hearts are the only colour on the status bar besides
  shades of blue - except the countdown, which keeps flashing red in its
  last minute (Josh: it stays).
  **Energy numbers (Josh, 2026-12-12; to retune once the whole game
  plays):** normal maximum 8 units; a drone or sentry hit -2, a boss hit
  -4 (Centurions twice as tough as before: four drone hits, not two);
  each energy cell +2, padding up to 12. Bar empty = a life lost (as the
  zap today); other deaths (long falls, the shut barrier, lift crushes,
  the live floor in Ace's room - Josh) stay instant.
- Shields last a limited time; near expiry a warning along the top or
  bottom of the screen says another Centurion is about to be exposed and
  should be switched to.
- Shielding is limited to a set number of uses for all of Dominion
  Descent (no exploiting).
- **Josh's answers (2026-12-02):**
  1. A shield runs out before the player switches back: that Centurion
     at once takes the equivalent of a hit; still not switched back to
     after a further interval (5 s to start with), he dies.
  2. No shields left: space still switches, and the vulnerability timer
     doubles (Claude's reading: the left-behind Centurion is unshielded,
     and the interval before he dies doubles to 10 s; confirmed by Josh). May be
     revisited if scenarios make it unplayable.
  3. Numbers to start from (Claude's: 15 min clock, 45 s shields, 5
     shields) are fine as *game* time, not real minutes: today's test
     challenges are far too simple to justify them; they get tuned once
     real, harder challenges exist.
- **Status line: at the bottom** of the screen (Josh, 2026-12-04) - keeps
  the play area's verified geometry as is.
- **Lives, game over and continues (Josh, 2026-12-04):**
  - **Lucy (Easy):** unlimited lives; the countdown is the only limit -
    time runs out: game over.
  - **Traumatizer (Intermediate):** 5 lives *per Centurion* + the
    countdown; game over when time runs out OR any one Centurion loses
    his last life.
  - **Uniborg (Hard):** 3 lives per Centurion + the countdown, same rule.
  - Every death costs a life (an exposed Centurion's death included) and
    respawns him in the room (see "Death in a room").
  - **Game over -> a Continue screen:** continuing restarts the *phase*
    (e.g. Dominion Descent from its start, or a hero mission from its
    start), not a checkpoint inside it - full time, full lives.
    Continues: **Lucy 5, Traumatizer 3, Uniborg 1**; none left: back to
    the title.
  - Lives aren't the only difference between the levels: challenges
    escalate too (harder puzzles, savvier drones and sentries, ...).
  - The status line therefore shows: the countdown, shields left, and
    each Centurion's lives (not on Lucy).
  - (Josh, 2026-12-04) Status line look: Claude mocks one up, Josh
    reacts. Continue screen: an arcade "CONTINUE? 9... 8..." countdown,
    showing the continues left. **Lives and continues are cumulative
    across the whole game**, not per mission - and there will be ways to
    earn extra lives along the way.

**Next build (Josh, 2026-12-02): remove the waiting (inactive)
Centurions from the test rooms** - the design is moving away from them
and they get in the way of testing. Space still switches meanwhile
(Josh: option A): the hero left behind just isn't drawn; the next one
appears where he was last left. Built in v37.

**Max's melee (Josh, 2026-12-02): a shoulder charge that doubles as a
push.** ~~Triggered (down + fire) with a gap of more than a set number of
pixels between Max and the object: a shoulder charge; inside that gap: a
push (large objects).~~ Superseded 2026-12-03 (Josh): two moves, two inputs:
1. **Shoulder charge:** fire held, then the stick back-then-forward: to
   charge right, left then right; to charge left, right then left (the
   back push turns him - it reads as the wind-up). Claude's default, to
   tune: the forward push must come within 12 frames of the back one.
2. **Power push:** fire held + the stick towards a movable object he's
   up against: he pushes it. In open space the same input only turns him
   (as aiming does now). Letting go of fire after a push fires no shot
   (Josh, after v71; a press with no push still shoots on release).

**Ace's melee (Josh, 2026-12-03): the jet hop kick.** In the air, fire
held + stick left or right; when he lands, he boosts off the floor
forward and up in a long, low arc the way he pushed, foot out: it
knocks enemies over and carries him across gaps the others can't jump.
Claude's default: once armed in the air it goes off on landing even if
fire is let go (it commits, like Jake's dive). Arc height/length: to
tune in the test room.

## Memory budget (64 KB cartridge, first estimate)

| Bank use | Estimate |
|---|---|
| Fixed bank: core (input, sound/SFX driver, bank switching, text) | 8 KB |
| Title screen (bitmap + logo color tables + theme music) | ~10 KB |
| Start screen + four Crystal Kane briefings (portrait + text) | ~6 KB |
| Each of the 4 missions (code + graphics + level data) | ~9–10 KB each |
| **Total** | **~62 KB** |

The 800XL's 64 KB RAM (including RAM under the OS ROM, with the OS switched
out) is available at runtime for decompressed assets and buffers.

**Reality check (2026-12-02):** the Dominion test build alone (4 rooms,
sounds, the oof) already uses about 21 KB of the 64 KB - twice the ~10 KB
first guessed for a whole mission - and Dominion has grown (a breach
room, three mini-missions, the finale). Missions 1-3 are still planned
(Josh confirmed). Claude's recommendation: move to a bigger cartridge of
the same kind before building much more - the XEGS family goes to 128 KB,
256 KB, 512 KB and 1 MB (.car types 14, 23, 24, 25 in atari800's list),
switching banks the same way. To verify on the emulator and decide.

## Technical approach

- 6502 assembly (ca65/ld65). No FastBasic.
- Behavior is verified by automated tests running the real 6502 code in an
  emulator *before* Josh tests in Altirra. Josh judges look and feel.
- Small deliverables, one at a time. See `CLAUDE.md` for working rules.

## Title screen method (Proposed, preview `previews/title_redraw_v1.png`)

- Art directions tried: the globe logo
  (`docs/reference/title_reference_globe.png`) — gradient "CENTURIONS",
  3D sides, rays, "POWER XTREME", glowing figure in a globe. The three-hero
  poster (`title_reference.png`) is the alternative.
- Automatic conversion of either picture garbles at 160 px wide (previews
  v1–v3, `title_globe_v1.png`). So the title is **redrawn natively**
  (`tools/title/title_redraw.py`): each element (letter face, 3D side, ray,
  subtitle, globe, figure) is drawn at Atari resolution and given a
  deliberately chosen color.
- **Decided (Josh): the three-hero poster.** Current preview:
  `previews/title_redraw_poster_v9.png`: "CENTURIONS" in simple 3D (short
  straight extrusion, no zoom toward a vanishing point), no rays,
  "POWER XTREME" on plain blue (Josh, v3). Heroes traced from the poster and
  re-colored with a 3-tone palette per hero, color registers reloaded per
  hero column; Max's arm haze removed in v2). v4: "POWER XTREME" flat and
  raised clear of the heads. v6 (current): heroes traced from
  the hero cel art Josh supplied (`docs/reference/heroes_reference.png`:
  Jake left, Max center, Ace right, running), brown background removed,
  each in his own palette (black / main / second suit color / skin) plus
  per-hero hair color (Jake brown, Max black, Ace blond) on the hair rows.
  The banner is slightly more compact to give the heroes ~110 rows.
  v7: one-pixel outline everywhere. v8/v9 (Josh): Jake keeps his traced
  right eye and gets a mirrored left eye on the same row, and a 1-pixel
  mouth set low and toward his right;
  Ace a 1-pixel mouth set low; Max's face left as traced (no mouth slit);
  green strip dangling from Max's right elbow removed. **Direction locked.**. The globe redraw
  (`title_redraw_v1.png`) is kept for reference.
- **v10 (Josh, 2026-12-13, for the new name):** `previews/title_redraw_poster_v10.png`.
  Subtitle "DOMINION X DESCENT": the big X as before (yellow, larger than
  the words); the words in bold block letters (14 rows, drawn at Atari
  resolution), red between fire-engine red and maroon (GTIA $42), with a
  thin yellow outline matching the X; counters stay background. Ace's
  trunk: the light pixels that read as "IF" replaced by one light V down
  the middle of blue briefs, as in the cel art. The logo is copied pixel
  for pixel from v9 (its font isn't on this machine). Render:
  `LOGO_FROM=previews/title_redraw_poster_v9.png python3 tools/title/title_redraw.py
  poster <any bold font> <out.png> docs/reference/heroes_reference.png`
  (TITLE_SUB=power: the old subtitle). First iteration - Josh to judge.
- **v11 (Josh):** `previews/title_redraw_poster_v11.png`. The subtitle
  smaller, the X too (letters 12 rows, the X 18; were 14 and 24), centred
  on row 65 - even space between the logo's bottom over the middle (row
  50) and the top of Max's head (row 80); the counters inside the Ds and
  Os lined in yellow as well.
- **v12 (Josh: the two words' different lengths unbalanced the line):**
  `previews/title_redraw_poster_v12.png`. DOMINION, the X and DESCENT
  stacked, each centred: DOMINION rows 57-68, the X rows 71-86 (taller
  than the letters, upright), DESCENT rows 89-100 (outlines 2 rows around
  each word); 4 rows of space above (below the logo's middle) and below.
  For the room the heroes moved down 27 rows, drawn exactly as before:
  their legs now run off the bottom of the screen at about the knee.
  (The alternative: shrink the heroes to fit whole - a re-trace, the
  v8/v9 face fixes redone.)
- **v13 (Josh: no cropping the Centurions at the knees - back to one
  line, and no X):** `previews/title_redraw_poster_v13.png`. "DOMINION
  DESCENT" on one line, centred as a whole (5 px between the words),
  v11's letters and spacing (centred on row 65, even between the logo and
  Max's head); the heroes back where they were, whole. **Booked (Josh,
  2026-12-13): the title screen.**
- Final-art pass still to do: small cleanup of suit noise.
- Hardware model: ANTIC mode 4 characters, 160×192, background + 4 colors
  per scanline (each 4-pixel cell uses PF2 or PF3), colors rewritten every
  scanline so the letter faces get a yellow→orange→red gradient.

## Characters

Heroes: Ace McCloud (air, blue/white), Jake Rockwell (land, gold), Max Ray
(sea, green); Shadow (Jake's dog, rocket pack). Briefings: Crystal Kane.
Villains: Doc Terror (final boss), Hacker (preliminary boss, Dominion
Descent only), Doc Terror's robot forces (common enemies and the bosses
of missions 1–3).

### Villain size (Decided, Josh)
Hacker and Doc Terror are bigger than the Centurions, with a looming
presence, but smaller than the robot bosses of missions 1–3 (they are
still part human). Proposed (Claude): about 1.5x Jake's height (~30 px
tall vs his 20) and up to twice his width. Hardware note: Jake already
uses 3 of the 4 sprites and the lift the 4th, so the boss rooms have no
lift, and a villain is built from double-width sprites and/or parts drawn
into the room's own graphics. To work out when the boss fights are built.

### Doc Terror look (Decided, Josh; refs `docs/reference/doc_terror_toy_*.png`)
- Toy reference: dark brick-red / maroon armour with black panel
  inserts; one side human, one side machine (bulky mechanical arm and
  shoulder with a silver cylinder, mechanical leg, splayed foot).
- **No helmet (Josh):** his bare cyborg face is iconic and must show,
  however small: half human (flesh, dark swept hair), half metal.
- **Claw (Josh):** give him the grey mechanical arm ending in a black
  pincer claw (second reference) as his signature weapon.
- At sprite size, keep what reads (art rule): maroon body, black panels,
  the half-and-half face, the grey claw arm.

### Hacker look (refs `docs/reference/hacker_toy_*.png`)
- Toy reference: slate/steel-blue armour; the machine half is a bulky
  block body with an orange cap on the shoulder, a grey mechanical arm,
  and a mechanical leg with a splayed foot; the human half shows a bare
  muscular chest and arm (skin) and a black trouser leg.
- Weapons on the toy: a spiked grey mace head on the mechanical arm, and
  a grey triangular grappling tool. Both are candidates for his attacks
  in his one fight (Dominion Descent), e.g. the mace first, the
  grappling tool added as he takes damage.
- **Bare head, no helmet (Decided, Josh):** bald, with a grimace (first
  ref). He is only fought in Dominion Descent, on foot.
- At sprite size, keep what reads: blue body, skin chest and arm, orange
  shoulder cap, grey weapon arm.

## Power Xtreme transformations (Decided: required; look TBD)

Each hero, at points in his mission, calls down his weapon-system upgrade,
beamed from Sky Vault (as in the show). Needs a short in-game sequence per
hero plus an upgraded sprite and weapon behavior.

Hardware-friendly approach (Proposed, to refine once reference art arrives):
- **Beam:** a vertical column of light from the top of the screen to the
  hero, drawn with a stretched hardware player/missiles; its color cycles
  each frame (and per scanline where the display allows) — no extra
  graphics memory.
- **Flash:** the background color pulses for a few frames while the hero's
  colors flicker, with a rising POKEY sweep sound.
- **Reveal:** the hero's sprite swaps to his armored/weapon version (a spare
  hardware player carries the weapon pieces), then gameplay resumes with
  the new weapon.
- Per mission: Ace's upgrade fits a ship/flight sprite, Max's a sea craft,
  Jake's the on-foot sprite (Shadow too?), so each needs its own art.

**Action item (Josh):** pictures of each hero from the original cartoon
with his weapon upgrades attached, for reference.
- ✅ Ace — **Sky Bolt** (`docs/reference/ace_skybolt.png`): back-mounted
  flight system; big white swept wings, red missile pods on top and on the
  wings, blue fins/engines with yellow stripes at the base; Ace in blue and
  lavender at the center. Josh: "perfect for a high-octane scrolling
  shoot-'em-up" → Stratosphere Strike's player craft.
  Proposed: seen from above as a ~12–16 px wide sprite (white wings, blue
  Ace at the center, red pods), built from 2–3 hardware players; forward
  fire plus red missiles. The Power Xtreme beam-in plays at the start of
  the mission (after Kane's briefing), then the scrolling begins.
- ✅ Max — **Depth Charger** (`docs/reference/max_depth_charger_toy.png`,
  the toy, not the cartoon; Josh: it conveys the idea): a submersible Max
  wears — his head under a clear dome, his green legs sticking out the
  bottom. Orange-red hull with yellow trim, twin dark-slate torpedo noses
  pointing forward, dark-slate pontoons below, a yellow periscope and a
  yellow spiked sphere on top, small swept fins → Tidal Siege's player craft.
  Proposed: seen from the side, facing the direction of travel (R-Type
  style), ~16–20 px wide × 12–16 px tall: hull, yellow trim and dome,
  slate torpedo noses, Max's head in the dome and green legs below, built
  from 2–3 hardware players. Forward torpedoes as the main weapon; the
  spiked sphere is the rear-mounted **Hydro Mine** (per Josh's notes).
  Beam-in at mission start, like Ace.
- ✅ Jake — **Detonator** (`docs/reference/jake_detonator_toy.png`, toy): a
  two-legged walker Jake rides inside, his yellow/orange suit and helmet
  showing at the center. Grey-green armored frame and splayed feet, twin
  tan Freeze Ray cannons pointing forward, a tan radar-guided Sonic Ray
  cannon on a mast overhead, yellow missile pods on the sides → Desert
  Intercept's player vehicle. Proposed: seen from above (Commando view),
  ~16 px wide: grey frame, tan twin cannons pointing the way he faces,
  Jake's yellow helmet at the center, legs stepping.

### Mission opening: briefing → Sky Vault → mission (Proposed, for Josh)
Josh's problem: Ace and Max can't be in the sky or the sea before their
weapon systems arrive. Proposed answer: the hero never travels there on
his own. Every mission starts on Sky Vault, and Crystal Kane beams him
straight into the battle zone already wearing his system. The beam-in
*is* the mission start.
1. **Briefing on Sky Vault:** Kane's mission text (as already decided).
2. **"POWER XTREME!":** the hero's call, shown on screen with a rising
   POKEY sweep. Kane locks the transporter on.
3. **Beam-in at the battle zone:** the beam column (the same effect as
   the supply capsules) drops into the play field. The hero materialises
   inside it with his weapon system assembling around him, then play
   starts:
   - **Ace:** materialises at altitude, the Sky Bolt locks on, and the
     vertical scroll begins at full speed.
   - **Max:** materialises on the sea surface, the Depth Charger closes
     around him, and he dives. The first seconds of scroll take him from
     the surface down into the water: a short dive intro.
   - **Jake:** materialises on the sand. The Detonator assembles, and
     Shadow beams in at his side a moment later.
- Cost: one shared routine with a per-hero art and sound table.
- After this, Sky Vault's only role in the mission is the supply
  capsules, which already reuse the beam.
- **Final operation on foot (Decided, Josh):** Doc Terror's fortress
  jams the transporter. Kane can only put the three heroes down outside
  it, without their weapon systems. That explains why the finale is on
  foot (the platformer). It also gives a payoff later, if wanted: a
  system restored for the Doc Terror fight.

### Final operation: Dominion (Josh, after v10)
- **The fortress is Dominion**, Doc Terror's HQ in the show: underground,
  hidden beneath the Arctic (the fan wiki places it under the mountains
  of Greenland). It has a manufacturing facility that builds his robot
  troops, power generators, an energy shaft, and an escape tunnel (D-46).
  In one two-part episode the Centurions finally break in.
  These are all ready-made room ideas.
- **Name (Decided, Josh): Dominion Descent** (replaces the working title "Terror Citadel").
  Code, files and tests keep the internal name "citadel"; only what the
  player sees uses the new name.
- **Naming rule (Decided, Josh):** nothing in the game is named verbatim
  from the show (no episode titles, places' minor names, etc.) apart from
  the obvious: character names, Sky Vault, Dominion, the weapon systems.
  Show details are inspiration for rooms, not labels.

### Backgrounds and parallax (Josh asked; Claude's answers)
- **Textured backgrounds: yes.** The background behind a room is made of
  the same 8x8 tiles as the platforms, so it can be patterned (plates,
  rock, ice). It just has to stay darker and quieter than anything Jake
  can stand on, so platforms read at a glance. Which tiles are solid is a
  separate table, so a textured wall behind him is pure scenery (like the
  lift pipe). Colour changes partway down the screen (display list
  interrupts) can add gradients or a different tint per band.
- **Parallax: possible, and the sea mission is the right place for it.**
  The Atari can scroll each horizontal band of the screen at its own
  speed. Plan for Tidal Siege, to prove early in that mission's build:
  - sky above the waterline: still, or very slow clouds;
  - distant underwater ridges: slow;
  - the seabed and the action band: full speed.
  It costs little processor time and only the map data for each band.
  The catch: a band can't overlap another, so it reads as layered strips
  (classic 16-bit-style horizon layers), not see-through layers.
  Stratosphere Strike could use the same trick vertically (slow cloud
  layer) if it's wanted.
- **Look (Decided, Josh, after his own search confirmed it):** the purple
  brick of the test room was a placeholder. Dominion is cold steel greys
  and icy blues, riveted plates and grating rather than brick, dark rock
  where the base meets the mountain, and one hot accent colour for
  energy, warning lights and the generators.
  - First pass, v11 (for Josh to judge): riveted steel-blue plates
    ($94 face, $9A ice highlight), grating walkways with a lit top edge
    and red warning lights ($46) at each end, dark speckled rock (grey
    $08 + steel + black) around the room's border, a faint rivet-mark
    panel texture on the background, and the lift shaft left black.
    Room layout and solidity unchanged; the build checks that the look
    never changes which cells are solid.
  - Josh on v11: likes the rock border, the walkways and their lights.
    The background's regular grid of specks was too uniform ("what is
    this surface?"). **Background must be irregular (Decided, Josh).**
    Options in `previews/dominion_background_options.png` (code:
    `tools/citadel/backgrounds.py`): A bulkhead panels of varied sizes,
    B raw rock thinning towards the middle, C rock near the walls giving
    way to panels. Conduits were tried and dropped: long horizontal
    pipes read as platforms.
  - **Decided (Josh, after v12):** A and B both, by depth: raw rock (B)
    in the outer rooms cut into the mountain, bulkhead panels (A) deeper
    inside the base. Each room names its style in `rooms.py`. C dropped
    (the mix looked odd). Rock: keep the heavier texture near the walls,
    but no larger diagonal bits (they read as glitches) - only single
    specks and small horizontal clumps. v13: test room in rock;
    `previews/dominion_backgrounds.png` shows both. **Approved by Josh
    after v13.**
  - Room tiles use 4 colours plus the background, so the palette is
    small. Each wing (checkpoint section) can shift it, e.g. outer ice
    caves → factory → reactor core.

**Art rule (Decided, Josh):** at sprite sizes, keep only the parts of each
vehicle that read at that size; drop the rest.

Josh supplied fan-wiki descriptions of all three systems; their weapons and
modes feed the combat brainstorm below.

## Combat brainstorm (Proposed — for Josh to react to)

Source: the show's weapon systems (Josh's references and wiki notes),
filtered through two hard limits: **one fire button** (CX40) and roughly
**9–10 KB per mission**. So each craft gets a small, readable kit rather
than every gadget: a **main gun**, one **special**, and one **defense**,
plus a mission-specific twist.

### Controls shared by all three missions (Decided, Josh)
- **Tap fire:** one main-gun shot per press (no auto-fire — holding fire is
  reserved for charging, as in R-Type).
- **Hold fire, then release:** a charge meter fills; releasing launches the
  **mid special**.
- **Space bar:** the **heavy special**.
- Pairings (Proposed): Ace — heat-seeking missiles (mid), Galactic
  Missiles (heavy); Max — Hydro Mine dropped behind (mid), Aqua Cannon
  spread (heavy); Jake — radar-guided Sonic Ray (mid), Splicer Missiles that
  clear the screen (heavy).
- **Specials are limited** (icons in the status bar).

### Sky Vault supply capsules (Decided, Josh)
- A short beam comes down from the top of the screen (reusing the Power
  Xtreme beam effect) and leaves a capsule; flying/walking into it
  collects it — no button.
- Capsules either **refill specials** or hold a **defense** that switches on
  at once and lasts a fixed time (~8 s, shrinking bar in the status line):
  Ace's cloak (enemy shots pass through), Jake's Sonic Screen shield, a
  shield-type defense for Max (TBD).
- **Rule (Josh): drops must never feel random.** Each one is placed by
  hand at a set point and framed as a moment of heightened danger, so the
  player understands that grabbing it is critical:
  - **Telegraphed:** Kane's warning on the status line and a distinct
    sound a few seconds ahead ("Incoming from Sky Vault — grab it!").
  - **Contested:** the capsule lands where it's dangerous to reach —
    under fire, guarded, or drifting toward the edge of the screen and
    gone if ignored.
  - **Needed right after:** the section that follows is built around it —
    a dense flak barrage right after a cloak, a minefield after a shield, a
    heavy wave or mini-boss after a refill.
  - **No dead ends:** missing one makes the next stretch much harder, not
    impossible (a second, riskier chance or a costly route through), so a
    player is never stuck.

### Stratosphere Strike — Ace in Sky Bolt (vertical shooter, 1942)
- **Main gun:** pulse laser, straight ahead.
- **Special:** heat-seeking missiles (2 per load) that steer to the nearest
  target; maybe the Galactic Missiles as a single big shot later.
- **Defense:** cloaking device — a few seconds where enemy shots pass
  through Ace (sprite flickers/shimmers), then a cooldown.
- **Twist — the climb:** the mission climbs from low cloud to the edge of
  space. The sky color is changed per scanline, so the background shifts
  blue → deep violet → black with stars over the mission at almost no
  memory cost. Late enemies can come from behind (bottom of the screen),
  which is where the show's "backfire" mode comes in: a short rear-firing
  burst.
- **Feel:** 8-direction flight, tight with a touch of momentum (lighter
  than Jake, never floaty); booster pods as a brief speed burst (maybe tied
  to the special).
- **Enemy: the Strafer (Josh, 2026-12-24; refs `docs/reference/
  strafer_1-3.png`: two show stills and the Kenner toy box).** A Doom
  Drone fighter - must appear in this mission. White/light-grey, with a
  tall pointed nose and a robot-like upright body, swept wings with
  missile pods and small guns, two big boot-like feet below, an orange
  "1"-shaped panel on its chest (the toy: blue-grey trim, yellow stripes).
  Flies in groups, nose first. Concept mock-up before it's drawn.
- **Boss: the flying Cybervore Shark** (Josh, 2026-12-24; refs
  `docs/reference/cybervore_shark_1-2.png`, the Kenner toy). A robot shark
  in gold and purple-grey armour, a gaping mouth of white teeth, a red eye,
  grey fins and tail; a black cannon on its back firing an orange
  fish-shaped missile, more orange fish missiles under its fins, a blue
  jet thruster at the rear (the toy's blue wheeled base is left out - it
  flies). The stage's final boss (replacing the command craft).

### Tidal Siege — Max in Depth Charger (side-scrolling sea shooter)
- **Main gun:** the two forward Sea Torpedoes (a pair of shots, slower but
  heavier than Ace's laser).
- **Special:** the rear-mounted **Hydro Mine**, dropped behind — perfect
  for enemies chasing him (especially if the stage scrolls both ways,
  Defender-style).
- **Defense or second gun:** the rotating Aqua Cannons — angled shots up
  or down at diagonal targets (e.g. while diving).
- **Twist — surface vs. deep:** the screen has a waterline. On the surface
  Max skims on his pontoon legs (fast, can't go above the waterline,
  attacked by aircraft and boats); push down to dive (slower, heavier,
  subs and mines). Matches the show's "Surface Dive" mode, and the two
  layers give the level variety cheaply.
- **Feel:** underwater movement glides a little (water drag) and he drifts
  slowly up when idle (buoyancy); on the surface it's quick and bouncy.

- **Enemy: the Seaborg** (Josh, 2026-12-24; refs `docs/reference/
  seaborg_1-2.png`, show stills). A Doom Drone that swims at the surface:
  a blue-grey whale-like hull with dark gill stripes on its rounded head,
  orange-yellow jet intakes at the back, red-tipped missile pods on short
  side arms and small red-tipped guns on jointed mounts. Leaves a wake;
  comes in pairs or groups, firing red and white beams.
- **Boss: Mako; enemy: battle sharks** (Josh, 2026-12-24; ref
  `docs/reference/mako_battle_sharks_1.png`, comic art). Mako: a green
  fish-man - finned crest and gills, yellow eyes, fanged mouth - in dark
  grey armour with a big arm cannon; probably the stage's final boss
  (replacing the earlier robot-shark boss). Battle sharks: real
  light-blue sharks in grey harness bands with mounted gear on their
  backs and flanks; they swim in schools.

### Desert Intercept — Jake in Detonator (overhead run-and-gun, Commando)
- **Main gun:** twin Freeze Ray cannons, rapid fire in the direction he
  faces; frozen enemies stop for a moment and shatter on a second hit.
- **Special:** the two **Splicer Missiles** — high-yield, clear most of the
  screen (the classic smart bomb), only two per load.
- **Defense:** **Sonic Screen** shield — short invulnerability, cooldown.
- **Radar-guided Sonic Ray (overhead cannon):** could auto-fire at the
  nearest enemy every few seconds, hitting enemies behind cover.
- **Twist — Shadow:** at marked spots Jake sends Shadow (his dog, rocket
  pack) through gaps the walker can't fit, to fetch keys, cut wires or open
  gates; control switches to Shadow until the task is done.
- **Feel:** heavier than the others — the walker's steps are visible, top
  speed a bit lower, but turning stays instant (no tank controls). Holding
  fire locks the facing so he can strafe.

- **Enemy: the Traumatizer** (Josh, 2026-12-24): also here - see Dominion's
  new enemies (refs `docs/reference/traumatizer_1-3.png`).
- **Enemy: the Groundborg** (Josh, 2026-12-24; ref `docs/reference/
  groundborg_1.png`, a show still). Grey robot torso on six orange wheels
  (the still hides them - Josh), a big chest screen with a green waveform,
  two round yellow eyes on top, a pink mouth light, heavy clawed arms, two
  shoulder guns firing pink-red beams. Comes in groups over rough ground.
- **Enemy: the Cybervore Panther** (Josh, 2026-12-24; refs `docs/reference/
  cybervore_panther_1-2.png`: the toy and a show still). A black robot
  panther in gold armour plates (shoulders, haunches, legs, a gold collar),
  red eyes, white fangs, pink/purple missiles along its flanks and a
  purple launcher on its back. Prowls and pounces - a fast hunter.
- **Boss: Gog** (Josh, 2026-12-24; ref `docs/reference/gog_1.png`, a
  show still). A giant blocky grey robot - a tall slab of a body with a
  narrow head-block on top and one red eye, square shoulders, long arms
  ending in clawed hands; seen towering against a red sky. The stage's
  final boss (replacing the treaded robot).

### Dominion Descent — all three on foot (platformer)
- **Each Centurion's journey is linear: forward only, no backtracking**
  (Decided, Josh, 2026-12-04). Once through a door, the way back is shut.
  Why: crate puzzles (and the like) can be botched - pushing a crate the
  wrong way - and rather than game logic for that rare, self-inflicted
  case (room resets, breakable crates, supply chutes were all discussed
  and set aside: Josh wants players fully subject to the world, and no
  hero swapping in for another), the paths simply never ask a hero to
  come back through a room. Consequences:
  - each room only needs its exit reachable from its entrance (no way
    back up behind a window etc.); the reachability check changes to
    match when the Dominion rooms are built;
  - a room's state (a pushed crate, broken walls) never needs to survive
    a return visit;
  - room design still avoids the obvious traps where cheap to do so (a
    crate can't be pushed left of where it starts - v48).
  The v20-v48 test rooms keep their two-way doors for now (testing).
- **Death in a room (Decided, Josh, 2026-12-04):** the hero respawns in
  that room. If he hadn't yet completed the room's fundamental challenge,
  the room resets to how he found it (crate back, broken walls whole,
  enemies back). If he had (how that can happen before dying: TBD - e.g.
  hit after the barrier opened, or after the crate is in place), the room
  stays done and he only has to go on through the door. Each room will
  name its challenge and what counts as completing it (rooms.py), and the
  game keeps one "done" flag per room (as the barrier rooms already do,
  rsolved). Today's test rooms don't do this yet (a death keeps every
  change): to build with the Dominion rooms.
- Fire = each hero's hand weapon (signed-off physics; jump on stick up).
- **Down = duck/squat** (Decided, Josh): collision box shrinks from 20 to
  12 px tall, so challenges can use low passages and head-height shots.
  Ducking only on the ground; slow shuffle at 0.5 px/frame (vs 1.25
  walking); can't jump while ducked; under a low roof he stays down after
  letting go and stands as soon as there's room. **Signed off by Josh after
  v6** (shuffle kept, speed fine): moving while ducked is meant to be a
  required combination in some Citadel puzzles.
  Squat art: v6's squat shrank Jake's head; v7 keeps his full-size head and
  folds the body under it instead (Josh: head shouldn't shrink, nor take
  over the body). **Squat art signed off by Josh after v7.**
- **Space bar = switch heroes** (Decided, Josh).
- **Elevators run on fixed timed cycles** (Decided, Josh): challenges come
  from learning their patterns and hopping on/off at the right moment.
  Built in test room v6: a 16 px lift (hardware player 3) on a fixed cycle
  — wait 60 frames, move 1 px/frame, wait 60, return; Jake rides it, steps
  or jumps off. **The lift is solid on all sides (Josh, v8):** walking into
  its side stops him flush; jumping into its underside bumps his head.
  **Straddling (Josh, v9):** half on the lift and half on a ledge, the
  ledge holds him when the lift sinks (he never sinks into brick); the lift
  coming back up picks him up again. Carried up with his head under a
  ledge, he is crushed against it; his remains are squeezed onto the lift
  (centred, clear of the brick) and ride it until he respawns.
  **Crush grace (Josh, v12):** if a crush (descending lift onto him, or
  a ledge's underside on the way up) would catch only 1–2 px of his
  edge, he is nudged clear instead (out from under the lift, or onto
  the lift's open side); 3 px or more still kills. A pixel-perfect kill
  looked like a glitch. **Signed off by Josh after v13.** The
  reachability check tries waiting for it and riding it through its whole
  cycle. **Speed and pauses signed off by Josh after v6.**
  - **Varied timing** (Josh): lifts must not all share one pause length, to
    make the patterns harder. Each lift has its own `wait_bottom` /
    `wait_top` (v7); speeds/ranges per lift too.
  - **Several lifts per room** (needed for that): two per room since v18
    (player 3, and the missiles as a fifth player). More than two would
    need lifts drawn as background characters moving 1 px at a time (same
    trick as the pipe).
  - **Hydraulic pipe** (Josh, v7): a pipe half the lift's width rises out
    of the floor under it so the lift doesn't float; scenery drawn as
    background characters in metal grey with shading along one edge (Josh)
    for depth. No purple (Josh, v8). **Shaded edge = grey/black
    checkerboard over the pipe's right 2 px (Decided, Josh after v9)**: he
    asked for tiny X's; a 3x3 X doesn't fit 2 px, and he chose the checker
    over widening the shade. **Locked in for every elevator in the game**
    (Josh, after v10).
  - **Squash death** (Josh, v7/v8): standing on the ground under a
    descending lift kills Jake. In mid-air he is knocked down ahead of it
    and then crushed on landing: being under a lift is deadly; only
    avoidance and memorised timing protect him (Josh, v8).
  - **Death animation, all Citadel deaths** (Josh, v8: more visual weight,
    some blood, melt into the ground rather than vanish): squashed in two
    steps, splat with blood spatter, a pool spreading, the body dissolving
    into the floor row by row, the pool fading; respawn at the room's start
    after 1½ s. Blood is player 1 recoloured red ($44) and doubled in width
    so it spreads past his 8 px. Lives/game over: TBD.
- **Role switching — direction (Proposed; Josh asked Claude to adapt the
  genre):** not turn-based (it would replace the signed-off platforming and
  cost menus/text memory). Instead the *Lost Vikings* model: three heroes
  in the room at once, switch anytime, rooms are puzzles needing all
  three: Ace (air) jumps higher / glides briefly, Jake (land) pushes heavy
  blocks and breaks weak walls, Max (sea) swims flooded channels. Light
  RPG flavor: health per hero, keys/items carried between rooms, upgrades.
  Hardware note: waiting heroes stand still, so they're drawn into the
  background cheaply; only the active hero is a full sprite.

### The first 12 rooms (Proposed, Claude, 2026-12-24 - for Josh)
**Josh on the A1-A4 mock-ups (2026-12-27) - rules every room must meet
before Josh sees it (Claude checks them itself):**
- Nothing placed where it makes no sense: no wall gun in a lift shaft or
  on anything that isn't a wall; no prop (crusher, mine, switch) there
  only for convenience - each needs a reason to be in the room.
- The energy barrier is always red. (A1's was grey: rooms with lifts set
  PF2 to the machinery grey, and the barrier is drawn in PF2 - a real
  conflict, to be fixed in the engine, not only in mock-ups.)
- No hazard or enemy near where a Centurion comes in (the cushion rule
  holds for mines and cannons too).
- No pointless hazards: live floor that nobody can reach or fall onto is
  just decoration in the way - leave it out.
- Fights need room: a big enemy gets a stretch it can move on and the
  Centurion space to meet it at range - never a landing on top of it.
Four rooms per Centurion, harder room by room (normal difficulty). Rooms
1-2 of each path need no melee; 3-4 bring in his melee move. Each path's
room 4 ends on a big machine from the show. Every sentry trap appears
once. Each room's main challenge opens its exit barrier (the room resets
on a death until then). No unsupported platforms (walls, supports, hung
from the ceiling, or a door behind). Mock-ups of every room before code.

Ace (agile; the hop kick crosses wide gaps, kicks sentries over):
- **A1 The lift shaft.** Play starts here: Ace's door slams behind him.
  (Doors are at floor level, as the engine has them - so not a drop
  shaft.) A bulkhead blocks the floor: a lift up beside it, a drone over
  its top, three steps down its far side, a drone by the exit; a wall
  cannon in the bulkhead fires back at the door. Exit when both drones
  are down. Teaches lifts, shooting, ducking a cannon bolt.
  (Mock-ups of A1-A4: `docs/mockups/ace_rooms.png`; maps in
  tools/citadel/ace_rooms_draft.py, checked with reach.py: A1-A2 need no
  kick, A3-A4 can't be done without it.)
- **A2 The mine gallery.** Two long levels joined by stairs; floor mines
  along the lower one; a hover probe overhead. A sentry patrols past a
  mine: shoot the mine as it passes (trap: the mine). Exit when the
  sentry and the probe are gone.
- **A3 The chasm.** Ledges across a deep drop, gaps only the hop kick
  crosses; ceiling crawlers under the ledges; a clinger over one gap; a
  sentry on a landing to kick over (melee). Exit when the sentry is down.
- **A4 Traumatizer hall.** The Traumatizer strides the floor level; a
  crusher hangs over the walkway where a sentry patrols (trap: the
  crusher); a drone; a kick gap on the way up. Exit when the Traumatizer
  is destroyed.

Jake (strong; the dive breaks cracked plates, knocks sentries over):
- **J1 Low corridors.** Low passages to duck through, wall cannons firing
  along them (duck their bolts or wreck them), one drone. Exit when the
  drone is down.
- **J2 The lift trap.** A lift on a timed cycle, a sentry patrolling the
  floor beneath it: shoot the lift's control as it passes under and the
  lift comes down on it (trap: the lift). A hover probe; timed lift rides
  up to the exit. Exit when the sentry is crushed and the probe down.
  (Hardware: the lift and the sentry share a band - one of them drawn as
  characters, or the sentry on the fifth player: to settle in its
  mock-up.)
- **J3 The cracked floors.** Three levels of cracked plates; dive through
  them down to the exit; a sentry on each of two levels, knocked out by
  the dive (melee); a ceiling crawler; a clinger. Exit (bottom) when both
  sentries are down.
- **J4 The panther's den.** A Cybervore Panther (from the show) prowls the
  lowest level and pounces; a floor hatch over a pit with a sentry on it
  (trap: the hatch); drones; cracked plates down to the den. Exit when
  the panther is destroyed.

Max (heavy; the charge breaks walls, he pushes crates):
- **M1 The stepped bay.** Stepped ledges up and across; two drones and a
  clinger. Exit when both drones are down.
- **M2 The bomb run.** A drone carries a bomb back and forth over a
  sentry's beat: shoot the bomb out of its grip onto the sentry (trap:
  the bomb); a fatal drop to jump; a wall cannon. Exit when the sentry
  and the drone are gone.
- **M3 The breach walls.** Walls to charge through (melee); a crate to
  push into a sentry, knocking it into an electric pool where it fries
  (trap: Josh's crate idea); a ceiling crawler over the crate's path; a
  floor mine by the pool. Exit when the sentry is down.
- **M4 The Groundborg yard.** A Groundborg (from the show) rolls along the
  floor level firing its shoulder guns; a crate to push and climb, a wall
  to charge, the power switch and electric floor to fry a sentry (trap:
  the switch); a hover probe. Exit when the Groundborg is destroyed.

Notes: the Panther and the Groundborg need concept mock-ups (sideways,
Dominion size) first; the Strafer, Seaborg and battle sharks belong to
the air and sea missions and stay out of the fortress. Sprite budget per
room follows "Enemy numbers per room" (player 3 band by band; one fifth
player; lifts take sprites).

### Bosses
**Revised (Josh, Dec 1):** the show gives no precedent for Hacker
fighting in the air or at sea, so Hacker no longer ends missions 1–3.
The earlier plan (Hacker in every mission, fleeing twice, dying the
third time, escalating per encounter) is retired.

- **Missions 1–3 (Decided, Josh):** each ends in a fight with one of
  Doc Terror's specialised robot forces, matched to the environment.
  Which unit for which mission (Decided, Josh confirmed Claude's proposal):
  - Tidal Siege (Max): ~~a giant robot shark, the leader of the aquatic
    drones Max fights through the level.~~ **Mako** (Josh, 2026-12-24,
    "probably"): the show's green fish-man in grey armour - see Tidal
    Siege's enemies. (The battle sharks are his robot-harnessed sharks.)
  - Stratosphere Strike (Ace): ~~a heavy flying command craft that
    launches the jet drones of the level.~~ **The flying Cybervore Shark**
    (Josh, 2026-12-24) - see Stratosphere Strike's enemies.
  - Desert Intercept (Jake + Shadow): ~~a giant treaded ground-assault
    robot.~~ **Gog** (Josh, 2026-12-24): the show's giant grey robot - see
    Desert Intercept's enemies.
  Each boss is the "big version" of the mission's common enemy, so it
  can reuse that enemy's art style and behaviour code.
- **Dominion Descent: two-stage boss battle (Decided, Josh).**
  1. Hacker first: a preliminary boss, bare-headed (no helmet).
  2. Doc Terror after him: the final boss (claw arm, bare cyborg face).
  Reaching the last checkpoint starts the Hacker fight. A death during
  Doc Terror restarts Doc Terror only, not Hacker (Decided, Josh).
  **Uniborg (Josh, 2026-12-24, asked: possible? - Claude: yes; shape to
  settle):** refs `docs/reference/uniborg_1-3.png` (the toy, two show
  stills): the two machine halves of Doc Terror and Hacker joined - one
  side blue (Hacker's), one red (Terror's), a dome head-piece on each
  half, mismatched arms (a grey grabber / a claw), spiked feet. Josh's
  idea: when Terror and Hacker are each worn down far enough they vanish
  and Uniborg appears in their place, with their remaining energy
  combined - the last-gasp end of the final battle.
  **Decided (Josh, 2026-12-24): three stages - Hacker, Terror, Uniborg.**
  Hacker is worn down but escapes into the background; Terror fights
  alone; when Terror is low, Hacker comes back, the two merge (a flash or
  static burst), and Uniborg is the finale with their remaining energy
  added together. Built like the villains: mostly from the room's own
  character graphics (blocky, blue half / red half), a few chunky poses.
  (Still open: whether a death during Uniborg restarts Uniborg only.)
- **Dominion's own enemies (Josh, 2026-12-24):** made up freely - many of
  Doc Terror's best-known machines don't fit inside the fortress.
  **Concepts batch 1 approved (Josh, 2026-12-24; `docs/mockups/
  enemies1_room.png`, `enemies1_board.png`, tools/citadel/enemy_mockups.py):**
  the Traumatizer (player 3 at double width, green, 36 lines; the fifth
  player for orange eyes, chest cone and muzzle flashes - both spare
  sprites in its band), the clinger (player 3, violet, hangs on a cable
  under a walkway, drops on a Centurion; shoot the cable to drop it), the
  floor mine (characters, blinking light; shot, it blows up with any
  sentry beside it) and the wall cannon (characters in a wall, a bolt
  along its floor, muzzle flash first).
  **Batch 2 approved (Josh, 2026-12-24; `docs/mockups/enemies2_*.png`,
  tools/citadel/enemy_mockups2.py):** the ceiling crawler (player 3,
  magenta), the hover probe (player 3, yellow), the crusher, the floor
  hatch, the power switch (lever shaded for a pseudo-3D look, Josh) and
  the electric floor.
  **No floating platforms (Josh, 2026-12-24):** in real rooms every
  walkway or ledge is visibly held up - joined to a wall, on supports or
  hung from the ceiling - and never a sentry on an unexplained floating
  one. (The mock-ups' free-floating walkways were only for show.)
  **The Cybervore Panther approved (Josh, 2026-12-27; `docs/mockups/
  enemies3_board.png`, tools/citadel/enemy_mockups3.py):** player 3 at
  double width (charcoal, 14 lines, arched back, a cat's face, open mouth)
  plus the fifth player (gold eye, collar/shoulder and haunch plates);
  prowl and pounce frames.
  **The Groundborg approved (Josh, 2026-12-27; same files):** player 3 at
  double width (grey, front-on, 28 lines: shoulder guns, dark chest
  screen, clawed arms) on three solid orange wheels (missiles at double
  width, 4 px each, 5 lines), an orange mouth light (the fifth player).
  Exception (Josh, 2026-12-24): a raised platform away from the walls is
  fine with a door in the back wall behind it - it reads as a landing
  fixed to the back wall.
- Source note: the list of Doc Terror's robot forces came via Gemini
  (Josh); it is used as inspiration only, under the naming rule.

## Build order (Proposed)

1. Toolchain + test harness. ✅ toolchain; harness next.
2. Title screen preview → approval. ✅ poster direction approved; final art later.
3. One Dominion Descent room: Jake walks, jumps, handles ledges; physics tests pass.
   ✅ Done. Josh signed off physics and controls after v2. v3
   (`dist/citadel_room_test_v3.car`, 26 tests): Jake's nose pixel removed,
   grey suit accents (chest/belly/hip ports, gloves, knees, soles), reachability
   check added. Placeholder room.
   v4: temporary suit-color picker ($2A, $2C, $2E, $1A, $1C, $1E). **Josh
   kept $2A** (Decided). v5 (`dist/citadel_room_test_v5.car`, 27 tests):
   picker removed, fire does nothing again.
4. Ducking + one timed elevator in the test room. v6
   (`dist/citadel_room_test_v6.car`, 38 tests): low tunnel (duck through),
   ledge D (lift only). Josh signed off ducking, shuffle and lift timing.
   v7 (`dist/citadel_room_test_v7.car`, 45 tests): full-size head when
   squatting, lift pipe with a shaded edge, squash death + respawn, separate
   top/bottom lift pauses. Josh approved the squat.
   v8 (`dist/citadel_room_test_v8.car`, 48 tests): lift solid underneath and
   at the sides, striated grey pipe shadow, blood-and-melt death. Josh: all
   checks out; blood colour stays.
   v9 (`dist/citadel_room_test_v9.car`, 52 tests): straddling a ledge on
   the lift (held by the ledge going down, picked up again, crushed going
   up). Josh approved the ledge behaviour and the remains sliding onto the
   lift. v10 (`dist/citadel_room_test_v10.car`, 52 tests): checkerboard
   pipe shadow (option B in `previews/pipe_shadow_options.png`).
   v11–v13: Dominion look, crush grace, rock/panel backgrounds by depth
   (all signed off by Josh).
5. Flip-screen rooms. v14 (`dist/citadel_room_test_v14.car`, 60 tests):
   a door at the bottom right of the test room (room 0, "outer cave",
   rock) leads to room 1 ("inner hall", panels: deeper in) and back.
   Going through a door: the picture goes dark for 4 frames (1/15 s)
   while the new room is drawn, with play paused; Jake keeps his height
   and comes out at the other room's edge. Each room has its own lift
   (room 1: mid-room, across the walkway from the door, short wait at
   the bottom and long at the top). Dying respawns Jake where he came
   into the current room. The reachability check now covers every room
   from every way in, and every door must be reachable.
   Josh: loves how fast the next room draws; lift timing fine.
   v15 (`dist/citadel_room_test_v15.car`, 62 tests):
   - **Grace nudge needs room (Josh, v14):** the nudge out from under a
     lift no longer pushes Jake's head into a low walkway: where he
     wouldn't fit standing he squats; if he wouldn't fit even squatting
     there's no grace (crushed). Same check for the nudge on a rising lift.
   - **Fall damage (Decided, Josh):** a fall longer than half the
     playfield (96 lines; 90 from v16), measured from the highest point of the jump
     or drop, kills on landing (same death sequence). In the test rooms:
     ledge D to the floor (104) and ledge E to the floor (112) are fatal.
     The reachability check counts such a landing as a failed move.
   v16 (`dist/citadel_room_test_v16.car`, 63 tests): **fall limit 90 lines
   (Decided, Josh)**, still measured from the peak: a full jump from
   room 1's middle walkway to the floor (93) now kills; stepping off its
   lift at the top onto the low walkway (88) just survives.
   **Josh signed off v14–v16: doors and room transfer, grace squat, fall
   damage at 90.**
6. Three heroes and switching. v17 (`dist/citadel_room_test_v17.car`,
   70 tests):
   - **Space bar switches** Jake -> Ace -> Max -> Jake. The next hero takes
     over where he waits; the one in control waits where he stands. Only
     standing on solid ground (not on a lift, not squatting, not with his
     drawing over a lift's shaft). Play pauses 2 frames while the waiting
     two are redrawn.
   - **The hero in control is a full-color sprite** (Jake orange/grey,
     Ace blue-lavender/white, Max green/black; Ace and Max reuse Jake's
     body for now, their own art later). **The two waiting heroes are
     drawn into the room** in its own cool tones (steel blue and ice), each
     hero's tones arranged differently so they can be told apart: the
     hardware has only Jake's 3 sprites plus the lift's. They are not
     obstacles (the one in control walks through them).
   - **All three travel together (Josh) - superseded in v55:** each hero
     now goes through doors alone (three heroes, three places). Was: when the hero in control goes
     through a door, the other two follow him, single file; they arrive
     lined up by the door (leader first). Josh's two versions of the
     trigger: the hero in control "summons" them on reaching the door, or
     they "come running" once the room's challenge is solved. v17 does the
     simple form (they always follow through the door); once rooms have
     challenges, a door opens only when the room is solved.
   - **Open (Josh, for later): are waiting heroes safe?** (1) safe while
     waiting, with challenges built so that doesn't feel convenient, or
     (2) not safe, with switching in time part of the challenge. In v17
     nothing can reach them yet: the only hazard is the lift, and a hero
     can't be left waiting under one.
   - Test room: the tunnel moved 3 cells left so three heroes fit by the
     door.
   - Josh on v17: works as described. Ace's walk looked bowlegged: same
     drawing as Jake's, but the knee pixels in the stride sit at the
     outer edge of the legs; Jake's and Max's trim is near-black so the
     knees vanish, Ace's is white so they show and widen the stride.
     **Josh: leave it; see how it changes with Ace's own drawing.**
   - **Standby look later (Decided, Josh):** once Ace and Max have their
     own drawings, waiting heroes go grey, not blue (blue is confusing
     with Ace being the blue hero). Hardware note: one grey is free (the
     pipe/rock grey); a second shade costs one of the room's colors.
     Which color gives way: TBD (Josh).
   - **Summoning (Josh: fine as proposed; judge it in practice):** the sprites limit how many
     heroes can move at once, so when a room is solved the two waiting
     heroes rally one at a time: the hero at the door is drawn into the
     room like a waiting one, and each follower in turn takes the
     sprites and runs a route laid down for that room (played back like
     a recording, so no path-finding), then joins the line. The lift's
     sprite isn't needed for this.
7. Two lifts in a room. v18 (`dist/citadel_room_test_v18.car`, 73 tests):
   room 1 (inner hall) gets lift B on the right (x 132..147), floor to a
   new high ledge H (top 32), on its own timing (30 frames at the bottom,
   70 at the top; lift A: 45/90). Ledge F shortened and the low block by
   the right wall removed to make room for its shaft.
   - The second lift is drawn with the four missiles side by side (the
     hardware's "fifth player"), so it moves as smoothly as the first;
     it takes the grey of the pipes (PF3). Both lifts and all pipes now
     share one grey ($0A; was $0C lifts, $08 pipes) so the two lifts
     look alike.
   - Every lift rule (riding, landing, solid sides, head bumps, crushing,
     grace, ceiling crush, switching clear of shafts) runs for each lift.
   - A third lift in one room would need the lift-as-background trick
     (moving 1 px by redrawing characters). **Josh: a 3-lift room is
     wanted if the 2-lift challenges call for it.**
   - Josh signed off v18.
   - **Combat in Dominion (Josh): some challenges must involve shooting,
     not only patterns and puzzles.** Hardware budget (Open, Claude's
     proposal): the hero in control uses players 0-2, lift 1 player 3,
     lift 2 the missiles. Bullets can still be had (drawn as background
     characters in any room; or the missiles reused on other screen lines
     than lift 2's; or plain missiles in rooms with one lift). The real
     limit is enemies (they need sprites), so rooms get a budget:
     timing/puzzle rooms up to 2 (or 3) lifts and no enemies; combat rooms
     at most 1 lift, freeing sprites/missiles for an enemy and shots
     (simple enemies like turrets can also be drawn as background
     characters); boss rooms no lifts. Hand-to-hand combat (Josh's
     fallback idea) doesn't free enemy sprites but saves the shot budget;
     worth having as a design choice (e.g. a melee move per hero).
   - **Decided (Josh): every hero has one gun and one melee move.**
     Build order: a shooting challenge room first, refined with Josh;
     melee after.
   - **Melee trigger decided (Josh, 2026-12-02): down + fire**, the same
     input for every hero, each doing his own move. It replaces the
     kneeling shot (Claude's v21 addition, never asked for) when melee is
     built. **Decided (Josh, 2026-12-02): Jake - A, the ground slam; Ace -
     A, the jet kick. Max: shoulder charge / push (see "The waiting
     heroes")** (Josh wasn't keen on the heave or the
     slide; he's thinking on it). The proposals as made -
     Jake: A ground slam (shockwave; breaks cracked floors) or B shoulder
     charge; Ace: A jet kick (boost forward-up; crosses gaps others can't)
     or B spin kick; Max: A heave (shoves enemies; pushes heavy blocks) or
     B sweep slide. Claude recommends the A moves (each gives a hero a job
     only he can do in a room - bears on the waiting-heroes question).
     Melee needs a walking enemy to test against (e.g. a patrolling sentry
     robot in a new room).
   - **Melee triggers may differ per hero (Josh, 2026-12-03).** Jake: as
     built (in the air, down + fire: the dive, the strike on landing).
     **Ace: in the air, fire held + stick left or right (either way); the
     jet kick starts when he lands**, the way he pushed - the same
     jump-then-combo rhythm as Jake's. (Pushing sideways in the air still
     steers his jump as now: the push both steers and arms the kick.)
     The kick: a jet hop forward-up (Josh's pick of two). **Max: fire held
     + back-then-forward = shoulder charge; fire held + towards a movable
     object = push** (see "Max's melee").
8. First shooting room. v19 (`dist/citadel_room_test_v19.car`, 80 tests):
   room 2, the **guard post** (panels), now sits between the cave and the
   inner hall (cave -> guard post -> inner hall).
   - **Fire (tap) shoots** the hero's gun: one shot at a time, 3 px/frame,
     the way he faces, from gun height (lower when squatting); stopped by
     walls. Shown with missile 0 in his suit color. (Hold-fire specials
     come later.)
   - **A Doom drone** (player 3, rust red, 8 x 8) patrols left-right at a
     fixed height and drops a bomb every second (missile 3). A bomb kills
     on contact (same death sequence). 3 hits destroy it (it flashes when
     hit, then explodes).
   - **The room's challenge gates the exit:** the right door is barred by a
     red energy barrier until the drone is destroyed; the room stays solved
     (drone gone, door open) when you come back.
   - Layout: a stepped tower in the middle; its top (the perch) is level
     with the drone; a step down on the far side (dropping straight from
     the perch is a deadly fall). The drone's patrol is over the far
     floor, so crossing it while the drone lives means dodging bombs.
   - Combat budget in force: a room with a drone has no lifts; in a
     2-lift room fire does nothing yet (the missiles are the second lift).
   - Checks: the planned run on the movement model climbs, shoots the drone
     down in 3 hits and leaves through the opened door, and the cartridge
     matches it frame by frame; a bomb death; reachability with the drone
     down.
   - **v20 (`dist/citadel_room_test_v20.car`, 84 tests), Josh's v19 notes:**
     1. One laser colour for every shot, his and the enemy's (yellow $1E,
        Claude's pick; easy to change). Done with missiles as a fifth
        player and a per-room PF3 colour.
     2. The drone flies a 7-point loop over the whole room (high and low,
        both sides), so no spot is safe, the perch included. The far side
        is now stairs (3 steps back up), so going down is no longer a trap.
     3. Stick up + fire shoots straight up.
     4. Shots leave from an extended arm: arm-out, arm-raised and
        squatting-shot poses.
     5. The drone's attacks: a bomb when he's below it, an aimed shot when
        he's level with it, and touching it hurts. Still 3 hits. The
        planner proves it's beatable with real moves; standing on the perch
        gets him killed (test).
     6. See 2: no fixed height or area.
     7. The barrier dissolves away over half a second (3 break-up stages).
     8. Two enemy hits (1 s blink between), then the zap death: a white
        flash, then a yellow/orange cloud of pixels drifting up and fading.
        Falls and lifts keep the blood-and-melt death.
   - Still to come for this room: an incentive to go down (Josh's point 2:
     e.g. a pickup or a switch on the far floor). Sound: Josh has ideas.
   - **v21 (`dist/citadel_room_test_v21.car`, 85 tests): shooting
     controls, decided by Josh after v20** (this changes the signed-off
     controls only as he asked; everything else stays):
     - Fire pressed = arm out (aiming). Fire let go = the shot leaves the
       fist and the arm recoils. The arm is always out at least 4 frames
       before the shot, so even a quick tap shows it.
     - Fire held + stick pushed up = a shot straight up at that moment
       (the arm swings up). While fire is held, up never jumps.
     - If the last shot is still flying when he pushes up, the up-shot
       goes as soon as it's gone (fire and up still held).
     - Claude's call, for Josh to judge: while aiming on the ground he is
       planted (the stick only turns him); in the air he keeps his air
       control. Squatting + fire = kneeling aim.
     - Art: 8 px can't hold a body plus a straight arm, so the aiming
       frames are drawn 2 px further forward, body turned side-on; the arm
       reaches 2 px past his usual outline. The v20 "arm out" frame is now
       the recoil.
     - Dissolving door and zap death: approved by Josh, kept.
     - Josh has a further proposal to help the arm action read; pending.
   - **v22 (`dist/citadel_room_test_v22.car`, 85 tests), Josh after v21:**
     while fire is held, up never jumps, in any room. After an up-shot the
     arm stays raised; each new push up (fire still held) shoots up again.
     Letting go after shooting up just lowers the arm (no sideways shot).
   - **Signed off by Josh after v22:** the controls feel good; the guard
     post is a lower-level combat challenge, right for an early room of
     the Citadel. Harder rooms come later (more drones, other enemies).
   - **ROM nearly full** (about 1.2 KB left in the 16 KB test cartridge):
     the next big step needs the bank-switched cartridge.
   - **v23: the 64 KB cartridge** (`dist/citadel_room_test_v23.car`, 86
     tests). XEGS 64 KB (.car type 13): eight 8 KB banks; $A000-$BFFF is
     always bank 7, $8000-$9FFF is the bank written to $D500.
     - Bank 7 (fixed): code, display list, small tables, header. ~2.3 KB free.
     - Bank 0 (switched in during play): character set, room maps,
       standby images. ~1.4 KB free.
     - Bank 1: hero frames, copied to RAM ($3800) at power-on, so the
       VBI can draw him whatever bank is switched in.
     - Banks 2-6 (40 KB): empty - sound samples, more rooms, the title.
     - Rule: anything the display reads lives in the fixed bank or RAM;
       the VBI may also read bank 0 (since v41: the sound-effect tables),
       because bank 0 is in whenever the VBI is on. Other banks are
       switched in only with the VBI off (boot, before the VBI is
       installed; the oof sample), then bank 0 again before it comes back.
     - Same game as v22: nothing should look or play differently.
   - **v24: the first sound, Josh's "oof"** (`dist/citadel_room_test_v24.car`,
     87 tests). Josh recorded 4 takes (`assets/audio/oof_takes_josh.m4a`);
     `tools/citadel/make_sound.py` cuts them, filters, boosts the quiet
     parts and turns each into 2002 4-bit samples (0.26 s at 7850 Hz,
     1001 bytes) with a short fade in and out. The game uses take 3 (the
     shortest); previews of all four as the Atari plays them:
     `previews/oof_take<N>_atari.wav`.
     - Plays on the first enemy hit (the one that starts the blink),
       through POKEY channel 1 in volume-only mode, one sample every 2
       scanlines (WSYNC). Play pauses for exactly 16 frames (a hit-stop),
       VBI off meanwhile; the model counts the same pause.
     - Sample lives in bank 2 (switched in only while it plays).
     - Josh (after v24): no verdict on the oof until it sits among the
       other sounds - alone in silence it sounds goofy.
   - **v25: the sound palette** (`dist/citadel_room_test_v25.car`, 91
     tests): Josh's list 1, 2, 4, 5, 6, 7, defined in
     `tools/citadel/sfx.py` (one AUDC/AUDF pair per frame), played by the
     VBI (VSound). Channels: 1 hero body (jump whoosh, landing thud,
     squish, zap), 2 hero gun (pew), 3 drone (gritty shot, falling bomb
     whistle, "whaaa" when hit, explosion), 4 room (energy door buzz
     fading over the dissolve). Every sound stops for the oof.
     Tests check each effect starts where it should and that the game is
     audible (the emulator's sound is recorded: `a8run rec`).
   - **v26, Josh's notes on v25** (`dist/citadel_room_test_v26.car`, 94 tests):
     - Landing thud, shots, zap, drone hits, explosion: approved as is.
     - Jump lift-off: subtler, a short muffled pulse of wind (low, quiet
       noise swelling and dying in 6 frames).
     - Squish: less metallic (noise only, wobbling volume).
     - **The door now waits 1.25 s after the explosion** (DOOR_DELAY 75
       frames), then dissolves with its sound - heard clearly and seen.
       The barrier stays solid until then (model and tests follow).
     - New: footsteps (a soft tick each time the legs change, walking or
       crawling; never over another of his sounds) and the lifts' hum
       (very quiet low tone wavering slowly, only while a lift moves,
       slightly higher going up).
     - **Test build only: keys 1-8 pick the "oof" and play it at once**:
       1-4 Josh's four takes, 5-8 the same takes pitched about 4 semitones
       down (a preview of a lower register). Starts on take 3. Josh may
       re-record lower.
   - **v27, Josh's notes on v26** (`dist/citadel_room_test_v27.car`, 97 tests; reachability now starts each room with its challenge done, as its notes say):
     - Footsteps and the new lift-off: approved, kept.
     - **The "oof" is take 4** (Josh: a little goofy, but it has the most
       character). The 1-8 picker is gone; only take 4 is in the ROM.
     - Two lifts: one hum jumped between them (their cycles drift apart).
       Now each lift has its own voice (lift 2 on channel 3, free in 2-lift
       rooms), a fifth above the first: a steady cold chord.
     - Squish: v26's was too close to the zap and the explosion. Now a
       short crunch, then a low wet gurgle sliding down with fluttering
       volume.
     - Energy door sound: swells up first (no punch), then fades.
     - Bug: back in the cleared guard post, switching heroes by the door
       redrew the barrier (the waiting heroes' cells were restored from the
       room map). Fixed: the barrier's cells stay empty once it's open.
     - **New rule (Josh): touching the shut energy barrier kills, like a
       second shot** (the zap death), whatever hits he has left.
   - **v28, Josh's notes on v27** (`dist/citadel_room_test_v28.car`, 99 tests):
     - Lift chord, door dissolve sound, barrier zap, barrier redraw fix:
       approved.
     - Bug: leaving the 2-lift room mid-hum left lift 2's tone ringing
       (its channel was only updated in 2-lift rooms). Fixed: channel 3 is
       silenced in rooms with fewer than 2 lifts unless an effect plays.
     - The shut barrier's energy now crawls: its glyph (in RAM) turns one
       row up every 4 frames, so the jags climb the door. Stops when open.
     - Squish, last try before going back to v25's tinny one: crackling,
       like matchsticks slowly crushed - irregular pops (5-bit-gated
       noise, $00) at random volumes, thinning out over 2/3 s.
   - **Booked by Josh after v28** (`dist/citadel_room_test_v29.car`): the
     crawling barrier energy; the lift-hum fix; and the squish goes back
     to v25's tinny one (noise and buzz in turn, sliding down) - the most
     distinct from the other death and explosion sounds.
   - **v30: diagonal shooting** (Josh, after v29: "let's see if we can make
     it happen"; `dist/citadel_room_test_v30.car`, 102 tests).
     - Fire held + stick pushed up-right / up-left = a shot diagonally up
       that way, 2 px across and 2 up a frame, from the fist up by his face
       (px+10 / px-4, py). Pure up is still straight up. No jump either way.
     - The up push fires on its 3rd frame, so a diagonal whose side reaches
       the stick a frame or two after the up still goes diagonally (costs
       straight-up shots 2 frames, ~1/30 s).
     - New pose: arm raised at 45 degrees, drawn 2 px forward like the
       aiming frames; it stays while fire is held, each new push shoots
       again (as straight up does); letting go lowers it.
     - The shot is drawn as a slanted 4 x 4 streak leaning the way it flies.
     - Down-diagonals: not now - down + fire is the melee.
   - Josh (morning after v30): everything fine; diagonal shooting liked.
   - **v31: the drone's hum** (Josh: a mechanical hum, a different profile
     from the lifts'; `dist/citadel_room_test_v31.car`, 103 tests). While a
     drone lives, channel 4 plays a rotor: the raspy 4-bit buzz, low, its
     volume fluttering every frame (15 Hz "wub-wub"), its pitch labouring
     between two notes every 8 frames; quiet (peak volume 3). Gone when the
     drone is destroyed. (Lifts: soft pure tones; drone: buzzy rotor.)
   - **v32:** Josh likes the drone hum's level; its two notes now a minor
     third apart (AUDF 25 / 30: 164 / 137 Hz, 3.0 semitones). Found on the
     way: the 4-bit buzz only keeps its pitch when AUDF + 1 shares no factor
     with 15 (else the note jumps up); sfx.py checks it.
   - **v33:** Josh: the minor third is better; now an augmented fourth /
     diminished fifth (the tritone, 6 semitones): AUDF 21 / 30, 194 / 137 Hz
     (5.94 semitones), the low note kept. **Booked by Josh.**
   - **v34: Jake's ground slam and the sentry hall**
     (`dist/citadel_room_test_v34.car`, 110 tests).
     - **New room 3, the sentry hall,** between the guard post and the
       inner hall (guard post right -> sentry hall -> inner hall). A sentry
       robot (player 3, 8 x 16, brass) walks the floor by the left door:
       armoured (shots clank off it), it hurts to touch. Up two stairs, the
       roof over a chamber has 4 cracked plates; the chamber holds the way
       on (the right door) and two small ledges under the hole to climb
       back out (crawl under the lower one to reach its far side).
     - **The slam (down + fire, Jake only for now):** on the ground - fists
       up 8 frames, then the strike: a punch into the ground - crouched
       forward, the front fist driven straight down into the floor, the
       other cocked back (Josh, after v71: one knee and both fists read as
       a squat); a shockwave runs out both ways along the floor (missiles 1
       and 2, 2 px a frame for 12 frames, 24 px each way; stops at a wall
       or an edge); planted 20 frames in all. In the air - a dive, feet
       first at full speed; the strike on landing, a longer wave (36 px).
       Falls still count from the jump's peak.
     - The wave knocks the sentry over (it explodes, stays down). A strike
       on cracked plates breaks all the room's plates at once; they stay
       broken.
     - Down + fire no longer kneels to aim (it's the melee); while aiming,
       down doesn't duck. Ace and Max: down + fire does nothing yet.
     - Sounds: the strike (heavy low boom), the plates (gritty crumble), a
       shot off the armour (short clank).
     - Under the hood: the charset moved to bank 1 (copied at power-on);
       new code runs from bank 0 (CODE0, in during all of play).
     - Reachability: every room's challenge taken as done (now also the
       sentry down and the plates broken); a new move: jump straight up,
       then steer (up past a ledge's edge).
   - **v35, Josh's notes on v34** (`dist/citadel_room_test_v35.car`, 112 tests):
     - Kept (Josh): shots don't affect the sentry; touching it hurts; the
       sentry's look; the jump-dive feel (**booked**).
     - **Jake's melee only from a jump:** down + fire on the ground does
       nothing; in the air it's the dive.
     - **The landing decides what happens:** on cracked plates they break
       (no wave, he drops through); anywhere else the shockwave.
     - **Diving onto a sentry knocks it over** (no hurt); a plain jump onto
       it (no dive) still hurts.
     - **The shockwave redrawn** (Josh: two pairs of parentheses, electric
       blue): characters on the row above the floor, "))" running right
       and "((" running left, in the ice blue (PF1) - 6 glyphs (each pair
       whole in a cell, or split over two when 2 px in). The missiles are
       no longer used for it.
     - **Arrival cushion (Josh):** arriving through a door, no enemy right
       on top of the heroes - at least in the early rooms of Dominion
       Descent (harsher drops may come later). rooms.py checks it: a
       sentry's whole stretch and a drone's starting point stay CUSHION
       (32) px clear of the arrival spots. The sentry hall's stairs and
       chamber moved right to give the sentry its stretch (x 56-70); the
       guard post's drone already starts far from the left door (its right
       door is barred while it flies).
     - Found on the way: a space press during the oof's pause is kept by
       the keyboard and switches heroes right after; the model now does
       the same (test).
   - **Josh on real hardware (after v35):** v35 runs on his original
     800XL from his AVGCart; physics, mechanics and room flow all as in
     Altirra. Sounds on channels 1 and 2 matched; channels 3 and 4 (lift
     hums, drone hum, drone shots and hits, sometimes the door) came out
     wrong - a toneless rumble, a whistle, odd pops - except after an oof.
     Cause: a loader leaves POKEY's channels 3 and 4 joined, as for serial
     I/O (AUDCTL $28; in the emulator that turns the lift's 135 Hz hum into
     15 Hz), and only PlayOof reset it.
   - **v36** (`dist/citadel_room_test_v36.car`, 114 tests): POKEY reset at power-on
     (AUDCTL 0, SKCTL 3) and AUDCTL 0 every frame (test: a stray $28,
     even mid-play, leaves the hum right). New (Josh): the patrolling
     sentry's sound - a quiet servo whine (pure tone ~430-500 Hz)
     warbling with its stride on channel 4, and a gritty clank every
     other step; gone once it's knocked over.
   - **Josh tested v36 on the 800XL: the sound problems are all fixed.**
     Next for the sentry (a later build): give its patrol some
     irregularity (pauses, varied stride) so its clanks aren't so
     rhythmic.
   - **v37** (`dist/citadel_room_test_v37.car`, 114 tests): the waiting heroes are
     no longer drawn (SHOW_WAITING = 0 in src/citadel.s; the drawing code
     stays for now). Space still switches: the next hero appears where
     he was last left. Josh: fine; the switching itself isn't worth polishing - the
     shield-and-switch replaces it.
   - **v38: the 128 KB cartridge** (`dist/citadel_room_test_v38.car`).
     XEGS 128 KB (.car type 14, `src/cart128.cfg`): sixteen 8 KB banks,
     bank 15 fixed at $A000, the four low bits written to $D500 pick the
     bank at $8000 (atari800 DOC/cart.txt; on real hardware the bank at
     power-on is random, so every switchable bank keeps $9FFC free and the
     game picks its own). Same layout as before; banks 3-14 free (96 KB).
     Same game as v37. Josh's AVGCart supports type 14.
   - **v39: the sentry's patrol, less rhythmic** (`dist/citadel_room_test_v39.car`, 115 tests).
     Its patrol is a loop of legs in rooms.py (`sentry["path"]`: where it
     walks to, then how many frames it stands there), still 1 px a frame
     on its stretch (x 56-70): to 70, stand 20; back to 63, stand 40; to
     67, stand 12; to 56, stand 28; to 61 and at once back to 59 (a
     double-take), stand 16; to 70 without stopping; to 56, stand 36;
     round again (about 4 s a loop). The clank comes every 8 px it walks.
     Touching it hurts standing or walking. Mirrored in the model (sn_leg,
     sn_wait). Josh: the movement is good.
   - **v40** (`dist/citadel_room_test_v40.car`): the servo whine is constant
     again (Josh, after v39: v39 cut it while the sentry stood still, which
     sounded like a glitch); only the clank follows its steps.
   - **v41: a third death - fried on a live energy door**
     (`dist/citadel_room_test_v41.car`; Josh, after v39). Walking into a
     shut energy barrier no longer uses the zap (the zap stays for the
     last enemy hit). Instead (dtype 2):
     - sound: a sizzle (sfx.py "sizzle", ~1.4 s) - high hiss with its
       level jittering like fat in a pan, gritty pops now and then, dying
       away;
     - picture: two beats of electric flicker (white / pale blue), then he
       goes up in a pixelated cloud of smoke in three greys (P0 $06, P1
       $0A, P2 $0C; a shade lighter, $08/$0C/$0E, once it billows out):
       his body breaking into puffs, then a cloud drawn double width
       (wider than him, centred; puffs 4 rows tall so they don't read as
       streaks) that rises and thins to wisps (frames smoke1-4,
       make_assets.py). Respawn as before.
     - Memory: the fixed bank was full, so the sound-effect tables moved
       to bank 0 (in whenever the VBI plays them), and the unused waiting-
       hero images moved out of bank 0 to bank 3 (the code asserts
       SHOW_WAITING = 0 until they're moved back).
     - Josh, after v41: the sizzle is **booked**. The smoke looked oddly
       clumpy: v43 makes the evaporation exactly the zap's, in greys.
   - **v42** (`dist/citadel_room_test_v42.car`): the sentry's whine *and*
     its wobble are steady (Josh, after v40: v40 kept the whine on but its
     wobble still followed its steps, so it stalled whenever the sentry
     stopped - still glitchy). The wobble now steps one value a frame
     (RTCLOK2 & 7), the same 8-frame swing as when it walked; only the
     clank follows its steps.
   - **v43** (`dist/citadel_room_test_v43.car`): the fried death's
     evaporation is now exactly the zap's (frames zap1-4, rising; Josh,
     after v41: the v41 smoke looked oddly clumpy), only coloured medium
     grey (P0/P2 $08) and white (P1 $0E), after the same electric flicker.
     The smoke frames and the double-width drawing are gone. Sizzle as booked.
     **Josh, after v43: the energy-door death is booked; the sentry's sound
     (v42) checks out.**
   - **v44: Ace's jet hop kick, and a room that needs it**
     (`dist/citadel_room_test_v44.car`, 126 tests; Josh, 2026-12-03).
     - **Input:** Ace in the air, fire held + stick left or right (not up:
       fire + up is still the up / diagonal shot) arms it - no shot leaves
       the gun. It commits: it goes off as he lands, even if fire is let go.
       Jake and Max: fire + sideways in the air is still a plain shot.
     - **The hop:** as he lands he boosts off the floor the way he pushed,
       at a set 2 px a frame, up at 1.75 px a frame with its own light
       gravity ($18): ~16 px high, ~74 px long, ~37 frames (a running jump:
       42 px). No steering, jumping or ducking until he lands again (or a
       wall stops him). Pose: leaning back, one leg out straight, the other
       tucked, a white jet exhaust behind the back boot. Sound: a jet's
       burst (sfx "jet"). Numbers: KICK_VX / KICK_VY / KICK_G in
       src/citadel.s and the model - to tune by feel.
     - **The kick:** hopping into a sentry knocks it over (like Jake's
       dive onto it); he isn't hurt. Try it in the sentry hall.
     - **Room 4, "live floor"** (new; sentry hall -> live floor -> inner
       hall): a 56 px strip of live floor ('Z', 14 cells) in the middle of
       the floor - electrified plating, ice-blue arcs crawling over black
       (the barrier's trick). Standing or landing on it fries a hero (the
       booked energy-door death: sizzle, grey/white evaporation). Too wide
       for any jump; Ace's hop crosses it either way. The reachability
       check now tries Ace's hop in rooms with live floor, and proves the
       far side is out of reach without it (from either door).
     - Why a live strip and not a pit: every door sits at floor level
       (rows 19-21) so the rooms line up, and there's no screen below the
       floor - a pit can't be deep. A live strip works as the gap.
     - **Josh, after v44: the jet hop's mechanics and animation are
       booked.** Nitpick: the kicking leg looked stubby in flight - v45
       leans him further back so the leg reaches 4 px past his body (the
       sprite is 8 px wide). (`dist/citadel_room_test_v45.car`) Josh: looks good.
   - **v46: Jake's dive in Ace's order** (`dist/citadel_room_test_v46.car`;
     Josh, after v45: Jake's melee was down-then-fire, backwards of Ace's).
     Now both melee moves are one rule: **jump, fire held, then push the way
     the move goes** - down for Jake's dive, sideways for Ace's hop. As with
     Ace's, the push counts whenever fire is held in the air (down already
     held as fire goes down still dives). On the ground, down + fire is no
     longer "nothing": it's an ordinary shot (aiming plants him; down
     doesn't duck). Ace / Max: fire + down in the air is an ordinary shot.
     Josh, after v46: everything looks good.
   - **Drone sounds (Josh, after v46): not menacing enough.** Two new
     candidates each for the lateral shot and the bomb (recorded through
     the game's own sound player; `tools/citadel/audition.py`): shot A
     "snarl", B "growl"; bomb A "doom whistle", B "siren drop". Josh leans
     to one of the bomb candidates (undecided which), less keen on the new
     shots - to listen again, then decide.
     **Bomb: A "doom whistle" booked (Josh, 2026-12-04).** Lateral shot:
     neither A nor B; Josh asked for a second pair - tinny, unpleasant,
     somewhat staccato: C "tin rattle" (three clipped bursts of a high
     harsh buzz, two clashing notes), D "tin chatter" (four needle-thin
     high ticks a clashing interval apart, gaps between).
   - **v49: the drone's new sounds** (`dist/citadel_room_test_v49.car`, 135 tests):
     lateral shot "tin rattle" (Josh: love it), bomb "doom whistle" - both
     booked. (sfx.py "eshot", "bomb".)
     Josh, after testing v49: booked.
   - **The Dominion structure: build plan (Claude, approved by Josh
     2026-12-04)**, one build each, tests first (timers fast-forwarded):
     1. the status line (bottom): countdown, shields, lives - display only;
     2. three heroes, three places: each in his own room; space jumps to
        the next hero where he was left; other rooms frozen meanwhile;
     3. shield + switch: shield animation, per-shield timer, warning,
        expiry -> hit -> death after 5 s (10 s with no shields left);
        switching back: the shield shows briefly, then dissolves;
     4. the rules of the way through: forward-only doors, room reset on
        death unless done, per-room "done" flags, reachability = exit
        from entrance;
     5. briefing (placeholder text); all three outside the hub, Max's
        breach, all three in the hub (three exits); the self-destruct
        starts and the doors begin to seal: all three through in time;
     6. three short solo paths to the citadel door; all three there:
        placeholder final-battle screen; time out / lives out: game over
        -> Continue screen.
   - **v50: step 1, the status line** (`dist/citadel_room_test_v50.car`, 139 tests).
     Under the room (after 2 blank lines), one line of mode 2 text in the
     OS's own font (ROM, page $E0) - the game's charset holds only room
     graphics: `TIME 15:00  SHIELD 5  JAKE 5 ACE 5 MAX 5` (40 characters,
     RAM at $2400), light text (COLPF1 $0C) on deep blue (COLPF2 $90); the
     hero in control's name in inverse. A display list interrupt on the
     room's last row switches font and colours for that line (the OS VBI's
     shadows put the room's back each frame). The countdown (placeholder
     15:00, game time) ticks a second every 60 frames and stops at 00:00;
     shields and lives are placeholders (nothing uses them yet). Lessons:
     - nothing may sit between the boot code and Main - the boot runs on
       into it (the first try put the DLI routine there: the boot fell
       into its RTI and crashed; found with a new harness command, "pc");
     - memory: banks 0 and 15 were full - the sound-effect tables now
       live in bank 3 and are copied to RAM ($2C00) at power-on, like the
       hero frames. Next squeeze: the room maps (a RAM copy per room).
     **Josh, after v50:** colours, the stock Atari font (an authentic
     8-bit feel) and the inverse highlight: keep. Changes asked:
     - no "SHIELD" section: right of the clock, the three names in turn,
       each with **his own** heart (lives) and shield icons and a number
       for each - i.e. shields counted per Centurion, not one shared pool
       (to confirm);
     - hearts continuously red (asked whether that's possible);
     - **one cumulative mission clock only** - no per-room timers (never
       recorded; any such idea is scrapped);
     - the status line for the three hero missions: to rethink when we
       get there.
     The red "flash" Josh saw on a hit was not a feature: the "oof"
     sample plays with interrupts off (~1/4 s), so the status line lost
     its own font and colours and showed in the room's (red PF2).
     Josh's answers (2026-12-04): an **hourglass** icon instead of "TIME";
     the clock **flashes red from 60 seconds left**; no red flash on a hit
     (fix the oof glitch); **3 shields per Centurion** for now (per hero,
     not a shared pool; numbers to tune once Dominion is playable); the
     shield icon **yellowish**, like the shields themselves.
   - **v51: the status line, Josh's layout** (`dist/citadel_room_test_v51.car`, 142 tests):
     `⧗15:00  JAKE ♥5 ⛨3  ACE ♥5 ⛨3  MAX ♥5 ⛨3` (40 characters).
     - Font: the OS's, copied to RAM ($2400) at power-on, with two icons
       drawn into it (hourglass, shield; the heart is the font's own).
     - Colours: a hi-res text pixel takes its brightness from the text
       colour and its hue from whatever is beneath it - so a sprite under
       an icon colours it (verified in the emulator). The status line's
       DLI moves the sprites under the icons for that line only: hearts =
       players 0-2 (red), shields = missiles 0-2 as the 5th player (PF3,
       yellow), the clock = player 3 at quad width (red, flashing twice a
       second from 1:00 left). The VBI puts every sprite back for the room.
       Side effect: around each shield a faint olive box (the missile is
       coarser than the icon - 2 blocks across); hearts barely show one.
     - The oof (interrupts off ~1/4 s) now waits for the frame's end, then
       shows the room with a blank bar (a second display list, no status
       line) and clears the icon sprites; the next frame brings it back. No
       red flash.
       It so pauses play 17 frames instead of 16 (model: OOF_FRAMES).
   - **v52** (`dist/citadel_room_test_v52.car`, 142 tests; Josh, after v51: no yellow
     shields - the olive boxes, and too many colours along the bottom):
     **the bar is all shades of blue except the hearts.** Shields drawn in
     the text's light blue, with a cross on them (dark, cut out of the
     shield); their sprites are gone (missiles untouched by the DLI). The
     clock's last-minute red flash stays (Josh: keep it).
   - **v53: two bugs in v51/v52 (Josh found them in Altirra)**
     (`dist/citadel_room_test_v53.car`, 144 tests):
     1. *On a hit, the whole screen turned to symbols for the oof.* Since
        v51 the oof starts at the frame's end - after the status line's
        DLI had set its font, colours and sprite positions - and with
        interrupts off nothing put the room's back: the room was drawn in
        the OS font. Fix: the oof now restores everything the DLI changed
        (font, colours, priority, sprite positions/sizes - the VBI keeps
        copies, sv_*).
     2. *Numbers and symbols in the status bar after changing rooms.*
        Drawing a room copies whole 256-byte pages ($2000-$23FF); the
        status line's text sat just after the 960-byte screen ($23C0) and
        was overwritten by the next room's map. Fix: the text lives at
        $3000 (unused PMG memory).
     Lesson: the status line tests never hit or changed rooms. New tests
     do both (and fail on v52). Josh also saw a ~4 s freeze when the
     drone died after an oof: not reproduced (an oof just before/at the
     drone's death: the door opens 75 frames after it dies, as always;
     the only pause is the oof's 17 frames) - to watch for in v53.
     Josh, after v53: much better; the freeze not seen again. Asked: the
     bar vanishing during the oof - can it stay?
   - **v54: the status bar stays up through the oof**
     (`dist/citadel_room_test_v54.car`, 145 tests). The oof plays with interrupts off,
     one sample every 2 lines (WSYNC), so no DLI can set the bar up. Now
     the playback loop does the DLI's and VBI's work itself in its idle
     lines: each idle line reads VCOUNT and, inside the next job's window,
     sets the status line up (just above it) or puts the room back (top
     blank lines, in two halves). Windows, not exact lines: the original
     loop already runs a line late on the busiest lines, so its position
     drifts (a first try that counted lines landed them 10-14 lines off).
     The bar moved down 2 lines (4 blank lines above it, not 2) so its
     set-up window can't be missed. Result (emulator): the room and the
     bar pixel-identical all through the oof; the oof 0.75% longer than
     booked (11308 samples vs 11224 - about 1/8 of a semitone lower, if
     audible at all; any extra work in the loop shifts some samples - two
     thirds of a v54 draft's 1% came just from drawing the text line).
     Josh to judge by ear; fallback: v53's blank bar.
     Barrier moved to bank 0 (fixed bank full again).
   - **v71: Crystal Kane's briefing** (`dist/citadel_room_test_v71.car`).
     B on the keyboard shows it (in the game it will come before the
     beam-in and the breach-and-hub cut scene; for now it returns to the
     game). The portrait as in the approved mock-up (brief2/3), on a Sky
     Vault comm screen on black; the heading "SKY VAULT: MISSION
     BRIEFING", the script in 6 pages broken between sentences (40
     columns, white on black, up to 7 lines). Fire speeds the typing (one
     letter every second frame, four a frame held) and, a page out, a new
     press turns it; no skipping the whole. Her lips (player 1: open, half,
     shut) move while letters are typed; a soft click per letter. No music
     yet (to come with the music engine). How: tools/briefing/brief_assets.py
     makes the data (2 character sets, per-row colours, the pages) into bank
     7; src/brief.s copies it to RAM ($6900-$7FFF) and runs its own display
     list (16 mode-4 rows, a DLI each, then 8 mode-2 lines) with the game's
     VBI off; the comm screen's side bars are missiles 2 and 3. Colours keep
     their register from row to row where they can (a row's DLI lands after
     its first line has begun). Tests: Briefing (6).
   - **v72: briefing fixes, Jake's ground punch, Max's push** (Josh, after
     v71). Her lips half as fast - a new mouth every 8 frames; they had
     been snapping shut on every frame without a letter, a flicker. The
     typing sound a dry tick: one frame of quiet noise per letter, not a
     tone. 2 blank lines between the portrait and the text, so the text's
     colours and font change there ("SKY VAULT" had its tops cut off).
     The blue streaks above her hair cleared. Her hair's swept end: it
     ran down over her suit, where its character row had no colour
     register left for brown, so it showed in the suit's colours - now it
     narrows to a curved point over her shoulder, ending in the last row
     that can hold brown (portrait row 87; the suit's colours fill the
     row below), and that row keeps brown over the shoulder's white. Jake's slam strike: a punch
     into the ground. Max: no shot when fire is let go after a push.
   - **v73** (Josh, after v72): Jake's ground punch booked; Max's push,
     her hair and her lips approved. Her neck and shoulders redrawn the
     same on both sides of her neck (the trace was lopsided, with odd
     blocks and hard right angles on her right and a straight blue edge at
     the base of her neck): a high collar, a light seam and a V of piping
     down the chest, a strap across it, and round white shoulder pads with
     a grey rim and a seam. The typing sound: the 800XL's own key click
     (the OS's: the console speaker bit flipped every 8 lines for 128
     lines), at most one a frame and on about 2 letters in 3, unevenly;
     none on spaces. Josh's fallback if he doesn't like it: the old beep,
     but irregular, like Morse code.
   - **Rule (Josh, after v73): mock-ups before code for any imagery
     change.** The v73 shoulders were rejected: too plain, not evocative of
     her look in the show. Josh wants the traced suit back as in the
     approved mock-up (brief3_portrait_zoom.png). Proposed for v74
     (brief4_shoulders_compare.png, awaiting approval): the v73 redraw
     taken out; the portrait 2 rows down in its bands, as in that mock-up
     (its character rows fell 2 rows lower, and which colours share a cell
     decides the suit's look); her hair's tip down to row 93 (its band's
     end); under it the suit's texture from the other side of her neck,
     mirrored, where the mock-up had black.
     Josh on that mock-up: lips lost their colour and black bars at the
     frame's sides (both drawn by sprites, which that preview left out -
     tools/briefing/portrait_preview.py now draws them), and stray black
     and navy pixels: cleaned (brief_assets.clean_specks: small black or
     navy patches inside her - not her eyes or mouth - take the colour
     around them). Revised mock-up: brief5_portrait.png. Josh: close, but
     her left eyebrow had faded to specks - both brows drawn the same
     weight, either both hair-brown or both blue (brief6_brows.png, A or B).
     Josh instead: her eyes and brows as an earlier mock-up had them (the
     trace's blue and brown), with no blue touching her hair - the speck
     clean-up skips her eyes and brows (brief_assets.EYES), and black or
     navy there next to her hair becomes skin. Mock-up: brief7_portrait.png
     and brief7_eyes_zoom.png.
   - **v74: Crystal's portrait LOCKED** (Josh: "Perfect. Lock her in"):
     mock-up 7 exactly. Her pixels are stored in
     tools/briefing/crystal_locked.txt and the briefing is built from that
     file, not the trace (the trace's clean-up broke ties in Python's
     per-run hash order, so a rebuild could move a few pixels).
     tests/test_portrait_locked.py fails on any change, and checks the
     cartridge's drawing against brief7_portrait.png. A change needs an
     approved mock-up first. Also in v74: the portrait 2 rows down in its
     bands; the v73 key click; Jake's ground punch (booked).
   - **v75** (Josh, after v74): the key click out - its 128 lines of
     WSYNC made the colour changes between the portrait's bands land a
     line late now and then, so lines along the frame and her shoulder
     blinked, as if the screen shook. The typing sound is the old beep
     (AUDF1 $18, AUDC1 $A4) in a Morse-code rhythm, not one per letter:
     dits of 3 frames and, 1 in 3, dahs of 7; gaps of 3-6 frames and,
     about 1 in 4, 10-17; only while a page types. Test: nothing in the
     picture but her mouth changes while text types.
   - **Briefing booked** (Josh, 2026-12-21, after v75): look and sound.
   - **v76 proposal** (mock-up brief8_cleanup.png, from the emulator;
     awaiting Josh): (1) the stray brown lines on her chest and right
     shoulder and the navy line through the bottom bar's corners were
     not in her picture but timing: each band's DLI started in the band's
     last line, whose DMA leaves the CPU about half of it, and with the
     table lookups before WSYNC it missed the line's end - so its colours
     came a line late and each band's first line showed the band above's.
     Now the DLI only does three zero-page loads before WSYNC; the next
     band's colours are staged by the DLI before (BrStage). (2) Her collar:
     its band has no skin colour, so the skin there showed brown - made
     grey (armsh), as Josh asked (tools/briefing/crystal_v76_proposed.txt;
     it replaces crystal_locked.txt once approved).
     Josh: all booked (2026-12-21). His final touch-up: a skin-coloured
     strip in her hair left of her face, under her eye - v74's "no blue
     next to her hair" rule reached 2 px left of her face and turned the
     screen's navy there to skin; it now starts at her face's edge (3
     pixels change). Portrait locked again from mock-up 9
     (brief9_portrait.png; test_portrait_locked compares against it).
     Josh: done touching up Crystal.
   - **v70: the picture 8 lines higher; outside the hub; Max's breach**
     (`dist/citadel_room_test_v70.car`). Josh (after v69, on his 800XL and
     Sony TV): the status bar's second line was cut off at the bottom
     right - one big build with this, three Centurions in one room, the
     room outside the hub and Max's breach. (1) The display list starts
     with 2 x $70 (16 blank lines, was 24): everything 8 lines higher, the
     spare space split top and bottom. Player memory row = 24 + y (VOFF;
     CLAUDE.md's verified fact updated, the screenshot test re-checks it);
     the oof's set-up windows, the test hall's DLI line and ST_ROW follow.
     (Removed in v81 - the cut scene replaced them - with H: points 2-3.)
     (2) Together rooms (rooms.py "together"; tog.s): outside the hub (room
     8) and the hub (room 9, a placeholder). H puts all three outside the
     hub (H again: back where the game starts them). The two waiting
     Centurions are drawn into the room as background characters, in the
     room's colours (the old standby drawing, DrawHero - back from bank 3,
     its images copied to RAM at power-on), into the room's own copy of
     the character set (CHARRAM3, made at power-on; codes 72-95, the lifts'
     - a together room has no lifts). Claude's reading, for Josh to
     confirm: no enemies in these rooms (the perimeter drones are down),
     so a switch there is at once - no shield forms, none is used, no
     timer runs for the one left waiting. (3) The breach: the hub's outer
     wall has a cracked lower part (C, 6 rows: only Max's charge breaks
     it); the door into the hub is beyond it. Through it all three go in
     together (TogFollow: the other two TOG_GAP = 24 px behind him); the
     breach shuts behind them (the hub's back door). The hub itself - its
     three doors, the lift, the countdown and the doors sealing - is next.
     Mirrored in the model (TOG_GAP, together switching and following);
     reach tests for the new rooms (outside: Max; hub: all three).
     Housekeeping: per-room arrays 16 slots (were 8; the model's fields
     too); page 6 was full - the variables after the model's block moved to
     BSS2 ($6800); the waiting heroes' drawing code moved from the fixed
     bank to bank 0 (play only) to make room. Josh (800XL, Sony TV): the
     status bar is fully visible now.
   - **v69: the two-line status bar and energy** (`dist/citadel_room_test_v69.car`).
     (1) The status line gets a second line (display list: one more mode 2
     line, STATUS2 = STATUS + 40; 228 -> 236 screen lines, to check on
     Josh's 800XL and TV): under each name his energy bar, 6 characters
     of 2 units (new font characters $43-$4B: outline, fill, a tick at 8,
     the end at 12), in the text's light blue. (2) Energy: a hero's bar
     holds 8 (HERO_HP); a drone's or sentry's hit takes 2 (HIT_E) - four
     hits to the zap, not two; a hero away whose shield runs out loses 2
     too. Empty = the zap, a life fewer, as before; a fresh life refills
     it. Boss hits (4) and energy cells (+2, to 12) come later. Mirrored
     in the model; tests: bars under the names, bars follow each hero's
     energy, the bar characters, the line on screen in light blue, four
     hits zap.
   - **v68: Dominion step 4, the way through** (`dist/citadel_room_test_v68.car`).
     (1) Doors one way: each room has a forward door (rooms.py FORWARD;
     today all go right, the order the rooms were built in) and its other
     door, its back door, is shut - 'D' cells, solid in the map (so in the
     game, the model and the checker alike), drawn as a shutter (character
     127, steel ribs and a band of the room's accent colour). A hero coming
     through it arrives 18 px in as before; the door shows open a moment,
     then slams shut behind him (10 frames; sound "shut") - the look and
     the sound only. Consequences: the outer cave (room 0) is off every
     path now (behind the guard post's shut back door; CAVE_START still
     puts Jake there for tests); a start room's back door is shut from the
     start. (2) Death in a room: each room names its challenge (CHALLENGE:
     guard post - its drone; sentry hall - its sentry; breach - the crate
     under the window; jammer room - its machine) and keeps a done flag
     (rdone, set the moment it's done). A hero respawning in a room whose
     challenge isn't done gets it as he found it: flags cleared (rsolved,
     rbroke, rcoff, rjd), set up and drawn afresh as on entering - enemies
     back, cracked plates whole, the crate where it started, a jammer's
     shield up; done, it stays done. (3) The checker: a room needs only its
     forward door reached, from where he comes in (its back door, or his
     start). Mirrored in the model; the model also now takes its solid map
     symbols from rooms.py (it had its own list). Space: the fixed bank
     has ~60 bytes left - new code goes to RAM code (~270) or a bank.
   - **v67: each Centurion proven separately; the jammer room fixed; a
     second room bank** (`dist/citadel_room_test_v67.car`). (1) The reach
     checker (tools/citadel/reach.py, a build-time tool - never in the
     game) now proves each room once per Centurion who must get through it
     (rooms.py ROOM_HEROES: J / A / M), from where he can come in
     (hero_starts), with his own moves only: Ace's jet hop only for Ace;
     cracked plates broken only by whoever breaks them (one row: floor
     plates, Jake's dive; stacked: a wall, Max's charge); the crate pushed
     only by Max; a floor under an unbroken cracked wall is two places.
     That enforces Josh's solo paths: a room on Jake's path that needed
     Ace's hop would fail the build. The tests are made from the room list
     (v66's jammer room had no test at all - that's how its pocket got
     through). Controls: Jake alone can't cross the live floor; only Max
     gets through the breach; v66's jammer room trapped Jake and Ace. (2)
     The jammer room: its walkway stops short of the step (a clear jump
     onto the step from the floor) - all three proven. (3) Rooms in more
     than one bank: each room's map has a bank (room_bank: the path's
     rooms bank 0, 8 per bank, then 6, 7, ...; the test rooms bank 5) and
     is copied into RAM (MAPRAM, $5400) a page a frame as the room is
     drawn (MapPage, Transfer) - play reads the RAM copy. Bank 0 now has
     ~2.3 KB free; 8 more banks after it for rooms.
   - **After v66 (Josh, 2026-12-11): booked** - the jammer machine's look,
     its shield, its charges and their sound. To do: in real rooms its
     charges need more speed and angle variety. Bug: in the example room
     Jake and Ace start in the pocket under the walkway, left of the step,
     and can't get out (only Max, starting right of it, can play the room)
     - not meant; and the reach checker didn't catch it (it proves a room
     with every hero's moves together; per-hero proof is needed). Music:
     Josh takes the suggestion - full 4-channel music on the title,
     briefing and game-over screens; in boss battles 2-channel music with
     the effects trimmed to the essentials (tried on the first boss).
   - **v66: the jammer as a mini-boss** (`dist/citadel_room_test_v66.car`;
     Josh after v65, Altirra and 800XL). The jammer room (room 7, J) is now
     its own room: the machine (v65's box and lamp colours, kept) hangs
     from the ceiling at the top centre on a pole - commanding the room -
     and is solid. Round it a thin yellow shield (Josh picked characters
     over missiles: door-like, the same dissolve and sound, no clash with
     the heroes' switching shield): 'B' cells, solid while the room is
     locked, its energy crawling. While it's up the guns are jammed: fire
     gives the dud and the lamps flash fast, and the arm still comes out
     (Josh: it makes the jam plainer). The room's other challenge - here
     its sentry, knocked over with a melee move - done, the shield
     dissolves DOOR_DELAY later with the door's sound (Josh's option A:
     the jam goes with it), and the machine starts dropping electric
     charges (Josh: an incentive to shoot it; dodged): the enemy shot slot
     (missile 3), falling 2 px a frame and drifting 1 px a frame the
     hero's way, zig-zagging and crackling ("spark"), one at a time, 40
     frames apart. 5 shots destroy it (a drone takes 3): its lamps go
     dark. Gone (Josh): the status line's jam icon (it told the player too
     much) and the two sparks (random, confusing - freed-up enemies need a
     reason to be there; the charges are the machine's own). The room has
     its own copy of the character set (CHARRAM2, $5000, made at power-on)
     with the shield and pole in place of the lifts' characters - so a
     jammer room has no lifts. Rules mirrored in the model (jam, shield,
     unlock, charges, hits); the fight is checked frame by frame.
     Space: RAM code ~450 bytes free, the fixed bank ~170, bank 0 (rooms)
     ~400 - the next room needs a second room bank.
     Music (Josh's question): ROM is plentiful (11 of 16 banks unused);
     the limits are POKEY's 4 channels (all used by effects now) and VBI
     time. Josh: music at least on title, briefing, game-over screens and
     in every boss battle; in-game music on 2 channels to be weighed.
   - **v65: the wall guns' sound; the first jammer room** (`dist/citadel_room_test_v65.car`).
     (1) The wall guns' shot: Josh picked "E dunk-ting" (a low punch, then
     a high ring wavering as it dies; tools/citadel/gun_candidates.py) -
     sfx "gshot", in place of the drone's shot. (2) The jammer hall (room
     7; J on the keyboard, J again back): the test hall's floors, guns and
     player-3 enemies, plus - the machine: background characters (3 x 3
     cells on the ground floor), in the room's light grey (the guns'
     colour: enemy machinery, not wall plating), a vented top and base and
     a panel of round lamps, yellow (PF3) and white-grey (PF2), blinking by
     turns (their glyphs rewritten in the character set). Red isn't
     possible in the characters here (PF2 is the guns' grey); the red is
     the jam icon's. - The heroes' guns jammed (rm_jam; ShotFree offers no
     shot, mirrored in the model): fire gives a dud (sfx "dud", a choked
     buzz), no arm, and the machine's lamps flash fast for a moment - its
     doing, plain to see. Jake's dive, Ace's hop, Max's charge and push
     still work. - A red jam icon (a little gun) blinking by the clock
     (column 6), coloured like the hearts: player 3 at normal width under
     its lit colour clocks; in the clock's last minute it stays plain. -
     The shots' missiles, free here: two yellow energy sparks bouncing
     round their boxes (look only, like the hall's other enemies). Open:
     whether the machine can be destroyed (and by what), the jammer rooms'
     dangers (the enemies do nothing yet), the hum/sound of the machine.
     Space: bank 0 (rooms) has ~400 bytes left - the next room needs
     another bank; RAMCODE ~280 bytes.
   - **v64: Max's legs, the wall breaking apart** (`dist/citadel_room_test_v64.car`).
     (1) Josh: Max's legs froze while he pushed the crate. The charge pose
     now alternates with a second one (front knee driving up, back leg
     shoving off its toe), 4 frames each, while he pushes and through the
     charge's rush. (2) Josh: a break-apart on what the charge breaks. The
     cracked plates go through three crumble glyphs (CRUMBLE, 124-126), 4
     frames a stage, each row 2 frames after the one above (24 frames in
     all: the wall comes down from the top). Jake's dive through cracked
     floor plates gets it too. Screen only (`src/crumble.s`): the plates
     are open the moment they break, as before - the model is unchanged.
   - **v63: two shots, a new walk, the hearts** (`dist/citadel_room_test_v63.car`).
     (1) Two of his shots on screen at once: the second in missile 1
     (`src/shots.s`; two slots s_* / s2_*, the model mirrors them). It
     isn't offered while a shield dissolves round him (the shield's
     outline uses missile 1) and isn't drawn while the shield shows. Fire
     pressed with both flying: no arm out (the arm moves only when a shot
     can go), nothing fires. (2) The walk (Josh: a crab walk): side-on like
     the aiming pose, four poses of 4 frames - stride (near arm forward),
     passing (back leg swinging through, knee up), stride (arm back),
     passing; the strides a row lower, so he dips as each heel lands;
     footsteps on the strides, every 8 frames as before. (3) Josh on the
     800XL: a black box behind each heart in the status line. The heart is
     a font character over a red sprite; the OS heart has half-lit colour
     clocks, and under the sprite their unlit half takes the sprite's own
     colour ($40, near black). Redrawn in whole colour clocks (smaller,
     3 clocks wide) - only red heart or the bar's blue now.
   - **v62: fixes after v61** (`dist/citadel_room_test_v62.car`; Josh in
     Altirra). (1) Nobody could shoot in the two-lift room: a rule from
     when the second lift was the missiles - gone (cartridge and model).
     (2) Coming back to a room someone waits in, its lifts are mid-shaft
     (kept), and their pipes were broken till each lift had been all the
     way up and down: the room's drawing (Transfer) wiped them after the
     lifts were drawn, and only the rows by each lift were redrawn - now
     while a room is being drawn the lifts are redrawn whole once it's
     done. (3) Josh: Jake can't reach the two-lift room - as designed now
     (each Centurion his own path): it's past the live floor (Ace's hop)
     and the breach (Max's charge). But the reach checker proves each room
     with every hero's moves; with the per-Centurion paths (steps 4-6) it
     must prove each room with its own Centurion's moves only.
   - **v61: the lifts as character graphics** (`dist/citadel_room_test_v61.car`, 171 tests).
     Each lift is a slab of characters (16 px, 4 lines, bottom corners
     off) drawn in fixed glyphs, one set per line its top can be at in its
     cell (44 glyphs from LIFTG, some in the waiting heroes' old slots) -
     the VBI only writes screen codes (src/lifts.s); its pipe as before.
     Player 3 and the missiles are no longer the lifts': in lift rooms
     player 3 is free and the hero's shots and the shield outline work in
     the two-lift room too. **Colours:** PF3 is the laser yellow in every
     room (shots, the shield); the pipes, the lifts and the cave's rock
     are PF2 - the room's machinery grey ($0A) in rooms with lifts or rock
     (their walkways' end lights grey there too, as in the test hall) -
     so the shield's yellow no longer lights the shafts. At the bottom
     (top level with the floor) the slab is drawn over the floor's top 4
     lines (4 more glyphs); for the 3 frames it reaches 1-3 lines into
     the floor row as it starts up, only its part above shows. The VBI
     draws the lifts first, each cell once a frame with its final code,
     and only the rows that can have changed (where it is and was, 2 below).
     Lessons (each caught by the tests): filling 8 glyphs per lift each
     frame made the VBI too long - the game missed a step at a door; old
     cells put back, then pipe, then lift, left a row empty when the beam
     showed it between; redrawing all 21 rows each frame still missed a
     step switching out of a lift room.
   - **v60: fixes from the 800XL** (`dist/citadel_room_test_v60.car`, 169 tests).
     The guns' bolts glide 2 px every frame (no more doubled look), in the
     laser yellow (PF3 - the test hall's PF3 is the laser yellow now, as
     in the combat rooms), whole in a cell or split over two like the
     waves; a bolt puts back the room's own cells, where they're still
     the bolt's - no more stuck pieces of wave. The waves draw over any
     cell (the cave's rock too: both ways, all the way out). The left
     crawler's route starts after the step; make_assets checks every
     band enemy's route stays off scenery.
     Josh asked (2026-12-10): could the top floor's (green) skimmer - more
     room overhead there - fly a more irregular path, rising and dipping too - more erratic with the
     difficulty (Lucy calm, Traumatizer, Uniborg wild)? Yes: within its
     band's lines (a band enemy can't leave its band), driven by the
     random numbers (rng) - speed changes, pauses, dips and climbs - with
     a per-difficulty table of how often and how far. Not built yet.
     Josh (Altirra, 2026-12-10): yellow bolts good; waves fine in the cave
     now; the crawler stops at the step; a band enemy staying in its band
     is fine. Found: rapid fire from a step, facing the far wall - every
     other press gives the arm's shot pose but no shot. Cause: one hero
     shot at a time (missile 0), 3 px a frame: across the test hall's long
     open floors a shot is still flying when fire is pressed again, and
     the press is lost while the arm still moves. Not a band glitch (the
     same anywhere with a long clear line). Options put to Josh.
   - **v59: the test hall** (`dist/citadel_room_test_v59.car`, 166 tests; Josh
     2026-12-07: a room to judge the enemy tricks before they become
     rules). T on the keyboard puts the three heroes in it (room 6, no
     doors); T again, back to the game's start. Three floors joined by
     steps. **Player 3 reused in three bands** (top walkway, middle
     walkway, ground): the display list now runs from RAM (dlram,
     src/testhall.s) so a room can have DLIs of its own - one on the row
     above each new band sets player 3's position and colour for it; a
     skimmer above the top walkway (green), two crawlers on the middle
     walkway sharing player 3 by turns, a frame each (**the flicker
     sample**, orange), a skimmer over the ground (purple). **Coarse
     enemies:** three wall guns set in the walls, light grey (PF2 is $0C
     in this room - so the walkways' end lights are grey here too), each
     firing a bolt along its floor every 2 s that moves a cell (4 px)
     every 2 frames, its muzzle flashing. All harmless for now: for the
     look. Lifts as character graphics: not yet (next). Code: the old
     bank-0 code (CODE0) now runs from RAM too, making room in bank 0
     for more rooms.
     Josh (Altirra, 2026-12-10; the 800XL test pending): no glitches where
     the bands meet; the flicker is inoffensive and tolerable; speed fine;
     the guns' size is right - keep it. Rule: a walking enemy stays off
     scenery - its route ends where its floor meets a wall or step (Josh
     prefers that to passing behind it); the left crawler's route crosses
     the step: to fix (it also shows the flicker more, over the step's
     bright cells). Decided (Josh, 2026-12-10): patrolling enemies stop at
     steps; the guns' bolts in the laser yellow (PF3, as every shot - one
     colour for all fire, kept simple and cheap). Both for v60.
     Josh on the real 800XL (2026-12-10): no glitches where the bands
     meet; speed and flicker as in Altirra. Found: (a) the guns' bolts
     look doubled, flickering, as they cross the screen (moving 4 px every
     2nd frame: on a CRT the eye sees each position twice - to move them
     every frame, 2 px at a time, as the dive's waves do); (b) the dive's
     waves leave stuck pieces, on all three floors - the guns fire along
     the very rows the waves run on (the row above each floor), and a
     bolt put back the screen code it had covered, a piece of wave among
     them (to put back the room's own cell instead, as the waves do);
     (c) in the outer cave the waves show on one side only and vanish
     early - a bug since the waves came in (v35): they're never drawn over
     a cell with a code from 96 up (meant to spare a waiting hero's
     drawing, v34), and the cave's rock background is all such codes
     (inverse): to drop that check (waiting heroes aren't drawn since v37).
     A hero playing on with 0 lives: step 6 (game over, the Continue
     screen).
   - **v58: the dissolving shield's sound; lives keep going** (`dist/citadel_room_test_v58.car`, 159 tests; Josh after
     v57). "unshield" is now tonal - the forming shimmer's mirror: a pure
     tone gliding down with the same warble, fading in and out like the
     energy door's dissolving (30 frames) - not a dry crack. A hero who
     dies away is no longer safe till switched to: back at his room's
     entrance and exposed again, he loses another life every LOSS_S = 10
     seconds (placeholder) till he's switched to, his name flashing fast.
     (The grey-to-blue border of v57 went unnoticed - fine.)
     Josh, 2026-12-09: the dissolving sound is booked; the off-screen
     death behaviour is liked. Known: a hero with 0 lives plays on (game
     over comes with step 6); in a lift room the lifts' pipes turn yellow
     while a shield shows (they're PF3) - to go with the lift rework
     (lifts and pipes as character graphics, off PF3).
   - **v57: shield polish** (`dist/citadel_room_test_v57.car`, 159 tests; Josh's
     questions after v56). (1) The shield is a thin outline round the
     hero - a rounded box 12 px wide, 23 lines tall, pixel-aligned to him
     - drawn with three missiles in the VBI (VShotsSh, src/heroes.s): M1
     its left side, M0 its right side, M2 at quad width its top and
     bottom; dashes marching round it every 4 frames; it flickers in as
     it forms and out as it dissolves. While the hero's own shot is out
     (M0), the right side isn't drawn; rooms with 2 lifts (missiles = the
     second lift) show no outline - lifts become characters next. (A
     first try drew it into 16 glyphs laid over the room's cells: too
     slow - the game fell behind a frame - and it tore.) (2) The room
     borders no longer use PF3 (the ice speckle in every room, as in the
     combat rooms - the grey mountain border is gone), so turning PF3 the
     laser yellow for the shield lights only the shield (and, in a lift
     room, its pipe). (3) Sounds: "shield", a rising shimmer as it forms;
     "unshield", a short falling crackle as it dissolves (tools/citadel/
     sfx.py). RAM code now $0800-$1FFF.
   - **v56: step 3, shields and switching** (`dist/citadel_room_test_v56.car`, 156 tests).
     Space: a shield forms round the hero in control (16 frames, play
     paused; yellow - PF3 set to the laser yellow while it shows - its
     glyph's rows turning like the energy door's; only on the room's open
     cells), then the next hero takes over. Shields: 3 per hero, counted
     on the status line; lives (hearts) 5 per hero, a life fewer at each
     death. While a hero is away: shielded 30 s (placeholder, game time),
     his name flashing on the status line the last 10 s; then a hit, and
     exposed 5 s (name flashing fast); then he dies away - a life fewer,
     back at his room's entrance (rooms.ARRIVE left spot), his room as
     new; he stays safe till switched to. No shields left: space switches
     at once and the hero left is exposed 10 s. Switching back to a
     shielded hero: his shield dissolves over 30 frames (half a second),
     no hits meanwhile; he can move at once. **Rooms someone waits in**
     (replacing v55's frozen rooms, Josh 2026-12-05): they keep only
     their lifts, door countdown and which enemies are left (and the
     drone's damage); coming back, the drone and the sentry are put back
     at a point of their own route chosen then (random start, at least
     40 px from the hero, heading his way if one is; else the first that
     far) - nothing runs off screen. Code: src/heroes.s, run from RAM
     ($1000, copied from bank 4 at power-on: bank 0 and the fixed bank
     were full - new code goes there from now on); the status line's
     Status moved there too. A random number (rng) steps every frame of
     play, in the model too. Same-room switches (the hub, later): the
     shield forms and goes; shields drawn round heroes waiting in the
     same room come with step 5.
   - **v55: step 2, three heroes, three places**
     (`dist/citadel_room_test_v55.car`, 149 tests). The game starts with Jake (in
     control) in the guard post, Ace by the live floor (room 4, x 40) and
     Max in the breach room (room 5) - rooms.START. Each hero has his own
     room (hroom). Space jumps to the next hero, in his room, exactly where
     he was left: the room is drawn as through a door (picture off for 6
     frames); a switch to a hero in the same room is as before (2 frames).
     Doors: the hero in control goes through alone; the others stay put.
     **Frozen rooms:** a room someone waits in is kept as he left it - its
     lifts, drone, shots and bomb, sentry and the door's countdown (30
     bytes a room, in PMG's unused page $3100; the list is snap_a in
     src/citadel.s = SNAP in the model) - and put back when anyone comes
     into it again. A room nobody waits in is set up afresh on entry, as
     before (its done flags, broken plates and the crate's place kept).
     Shots and waves of the hero being left are frozen with his room
     (waves stop). Tests: the start layout; switching across rooms (model =
     cartridge frame by frame; the guard post's drone exactly where it was
     on coming back); the screen (each room drawn, the picture off then
     on, the hero's colours, the status line's inverse name). For the
     tests the cartridge has a "Place" routine (poked by the harness: the
     heroes anywhere, Jake in control) - the game never calls it; most
     tests place Jake in the first room (rooms.TEST_START) and the
     switching tests all three there (CAVE_START), as up to v54. Lesson:
     the harness must wait for the game loop before placing - power-on
     takes ~25 frames and clears page 6; a first try placed too early and
     every test silently ran from the game's own start.
   - **v47: Max's melee, and a room that needs it**
     (`dist/citadel_room_test_v47.car`, 133 tests; Josh, 2026-12-03).
     - **Shoulder charge:** on the ground, fire held, the stick one way then
       the other within 12 frames (CHARGE_WIN): he charges the second way
       at 3 px a frame for 24 frames (~70 px), shoulder down (pose
       "charge"), with a heavy rush (sfx "charge"). Ends early if he leaves
       the ground or hits something solid. Knocks a sentry over (he isn't
       hurt); a cracked wall just ahead gives way (all the room's cracked
       cells, with the crumble). A side already held when fire goes down
       doesn't count as the first push.
     - **Power push:** fire held, pressed flat against a crate on its
       floor, the stick towards it: every 8 frames (PUSH_FR) the crate
       moves a cell (4 px) and he with it (sfx "scrape"; the charge pose
       while pushing) - if the cells it moves into are open, with floor
       under them. In open space the same input only turns him.
     - **The crate:** 2 x 2 cells (8 x 16 px), solid all round (stand on
       it), drawn as characters (glyphs CRATE..+3: an X-braced steel
       crate). One per room, on the floor; back where it starts whenever
       the room is entered (no dead ends).
     - **Room 5, "breach"** (new; live floor -> breach -> inner hall): a
       cracked lower wall (rows 16-21) only Max's charge breaks; then a
       window high in the next wall, its sill 32 px up (a jump reaches 30):
       push the crate under it, climb it, and through. A step on the far
       side leads back up. The reachability check assumes the crate pushed
       into place (like the other finished challenges) and proves the
       window is out of reach with the crate where it starts (it caught
       the first layout: from there a running jump off the crate made it).
     - Cracked areas can now span rows (OpenCracks: rm_cracks + rm_crackn).
     - **Josh, after v47: the mechanics feel and look great.** Two changes:
   - **v48** (`dist/citadel_room_test_v48.car`, 134 tests):
     - **Shorter charge** (Josh: some scenarios will make Max charge past
       an enemy - no charging from a safe distance): 14 frames (~42 px)
       instead of 24 (~70).
     - **The crate stays where Max left it** (Josh: leaving the breach and
       coming back put it back - not in the final game). Per room, the
       cells it's been pushed are remembered (rcoff, next to rbroke). To
       keep that safe from dead ends, a crate can't be pushed left of
       where it starts, so Max can always get behind it again; and a hero
       can always hop over it (16 px).
     - **Bug fix:** pushing the crate *left* never worked in v47 - the
       check for "flat against its right side" was a pixel off (found by
       the new crate test).
     - **Josh, after v44: the live floor's look stays.** It can read as
       water at first glance - and that's wanted: some dangers should be
       ambiguous enough to catch a player out the first time (die once,
       learn). Not more "jittery" (that would make it unmistakable).
     - Josh's aside: brainstorm enemies that need a mix of shooting and
       melee to beat - see the conversation of 2026-12-02.
9. Then the missions, one at a time.
