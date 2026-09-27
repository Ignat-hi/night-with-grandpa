# Capture artifact: auto-exposure makes single-frame screenshots unmeasurable

Date: 2026-09-27. Author: orchestrator, main thread.
Status: VERIFIED by A/B with settled exposure. Applies to EVERY level verdict.

## The trap

`r.DefaultFeature.AutoExposure` is ON (default). The `PostProcessVolume_0` in
both levels is `bUnbound: true` but overrides nothing tonal — every
`bOverride_*` in its `Settings` is `false`. So the eye adapts at runtime.

`EditorToolset.EditorAppToolset.CaptureViewport` renders **one instantaneous
frame**. The exposure system has not converged yet. The first frames after a
camera move or a light change render the PREVIOUS adaptation state.

Consequence: a dark scene captures as pure black, and a dim scene captures as
if floodlit. The reading reflects the eye's history, not the scene.

## Measured proof (L_ParkNight, identical camera pose, eye level)

| State | Directional | Skylight | Point lights | Captures taken | PNG size | Verdict it suggests |
|---|---|---|---|---|---|---|
| Unadapted (authored values) | 7 lux | 2.2 | 700 | 1 | 934 004 B | "black void" |
| Authored values, settled | 7 lux | 2.2 | 700 | 3 after 12 s sleep | 2 336 564 B | readable night |
| Boosted, settled | 15 lux | 3.0 | 900 | 3 after 12 s | 2 393 672 B | near-identical |
| Boosted, unadapted | 45 lux | 8.0 | 2200 | 1 | 2 359 016 B | "blown out" |

Key readings:
- Authored (7 lux) settled and boosted (15 lux) settled are visually
  indistinguishable. The park lighting was **never broken**.
- A 6.4x intensity change (7 -> 45 lux) was needed to make the unadapted frame
  look blown out. That is the eye still being at the old adaptation point.
- Three successive captures at one pose differ in byte size
  (2 379 288 / 2 397 540 / 2 393 672) — the image is still converging. This
  size spread is a cheap programmatic tell that exposure has not settled.

## What this invalidates

- "Park sky is 86.7-89.0% pure black looking up" — NOT a defect. Unadapted.
- "Park centre luminance 0.17-0.19, ~40% pure-black pixels" — NOT a defect.
- "Factory interior ~95% black at eye level" — same artifact, almost certainly.
- My own 45/15 lux boost, applied while chasing those numbers, then reverted.

None of these should be cited as evidence of a lighting defect.

## The rule

Any brightness or "is it too dark" judgement from this project requires:

1. Hold the camera still.
2. Let the editor tick — sleep >=10 s, or take 3+ successive captures.
3. Use the LAST capture.
4. Only then read brightness.

Cheap programmatic settle check: capture the same pose 3 times and compare byte
sizes. If they differ materially, exposure is still moving.

## Follow-up (not yet done)

For a night-survival horror game, auto-exposure is arguably the wrong default
anyway: the player's view brightening as they walk into a dark corner is both a
horror-genre and a gameplay defect. Disabling it project-wide
(`r.DefaultFeature.AutoExposure=False` in `DefaultEngine.ini`, applied at
startup, so it needs a restart window) would make every future capture
deterministic and linear. Queued for the next build/restart window.
