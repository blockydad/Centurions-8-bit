# Feedback Protocol

The loop is: agent produces -> human verifies in Altirra -> human reports ->
agent changes one thing. These conventions keep that loop fast and unambiguous.

## Bug / visual reports

For anything that looks wrong, use this format:

```
SCREEN:   title | demo | play room N
EXPECTED: (one sentence)
ACTUAL:   (one sentence)
SCREENSHOT: <paste, if visual>
```

Screenshots: describe or paste. For geometry-precise issues ("sprite is 2px
too high relative to the ladder"), draw on the screenshot or name the pixels -
a red arrow beats a paragraph.

## Debugger reports (preferred for "impossible" bugs)

When something makes no sense from the screen, grab Altirra's debugger instead:
`View -> Debug` (or F8). Useful one-liners to paste:
- Memory window on a buffer address (charset, PMG, screen RAM).
- Break on write to `$D500` (bank reg) or any suspicious register.
- The full screen + register pane after a freeze.

## Art feedback

- Sprites: react to `previews/*.png` in the repo *before* we build. Vocabulary:
  silhouette, proportions, pose, readability at 1x. Changes are pixel-level;
  "broader shoulders, longer leading leg" is a complete work order.
- Music: react after hearing in Altirra. Useful vocabulary: tempo (faster/
  slower), density (busier/sparser), timbre (warmer/sharper/buzzier), register
  (too high/too low), feel per section (verse/loop point).
- Every art iteration = one asset, one change, re-preview.

## Pacing of changes

One behavior change per build. If a build changes three things and something
breaks, we've learned nothing. The build script enforces this culturally: each
commit is one change; each report maps to one commit.
