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

## Current status

**Milestone 0 (vertical slice)** - see [docs/milestones.md](docs/milestones.md).
The engine skeleton targets: boot to one playable test room, walk + jump,
one sprite, one SFX, one music loop. Nothing bank-switched, no attract mode,
no 36 rooms - until the slice is stable.
