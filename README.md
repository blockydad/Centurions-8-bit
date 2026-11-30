# Centurions: Power Xtreme (working title)

An Atari 8-bit (800XL, 64KB) action game written in **FastBasic 4.8**, with a
Python asset pipeline and a PowerShell build script, tested in **Altirra**.

Born from a failed first attempt (built with an AI assistant via regex-patch
iterations). This repo starts from the post-mortem: see
[docs/postmortem.md](docs/postmortem.md) for what went wrong and
[docs/design_contract.md](docs/design_contract.md) for the rules that prevent
it from happening again.

## Layout

```
engine/     FastBasic source (the game itself)
tools/      Python asset generators + build helpers
gen/        Generated output (DATA include files, binary assets) - not edited by hand
previews/   PNG previews of generated sprites/tiles - view these to approve art
docs/       Design contract, milestones, feedback protocol, post-mortem
build.ps1   One-command build: assets -> compile -> launch Altirra
```

## Quick start (Windows)

1. Install [FastBasic 4.8](https://github.com/dmsc/fastbasic/releases) (the
   Windows cross-compiler), e.g. to `C:\Tools\fastbasic\fb.exe`.
2. Install [Altirra](https://www.virtualdub.org/altirra.html), e.g. to
   `C:\Tools\Altirra\Altirra64.exe`.
3. Have Python 3 on PATH.
4. Run:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -RunAltirra
```

The build script fails loudly: every step asserts its own output, and nothing
is ever patched in place by string substitution.

## Getting updates (no git required)

The dev machine does not have git installed - updates arrive as zip
downloads:

1. Download the working branch as a zip:
   <https://github.com/blockydad/Centurions-8-bit/archive/refs/heads/vibe/skeleton-92b331.zip>
2. Extract it to a **fresh folder** (the extracted folder name already
   matches the branch). If an old folder of the same name exists, delete
   it first - mixing old and new files in one folder silently rebuilds
   stale code.
3. Run the build from the new folder.

To confirm a build really is the latest code, check the `Build tag:`
line printed at the start of every build - it must match the tag quoted
in the latest assistant message. Asset log counts (e.g. the
`[title] glyph codes used:` line) are a second fingerprint: the
generators are deterministic, so the same code always prints the same
counts.

## Current status

**Milestone 0 (vertical slice)** - see [docs/milestones.md](docs/milestones.md).
The engine skeleton targets: boot to one playable test room, walk + jump,
one sprite, one SFX, one music loop. Nothing bank-switched, no attract mode,
no 36 rooms - until the slice is stable.
