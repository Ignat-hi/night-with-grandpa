# W22 receipt — CS_03_Dawn rim light (L_HomeDawn)

## Change
- One actor added to `Content/GrandpaNight/Maps/L_HomeDawn.umap`: spotlight
  `Rim_CS03_Dawn` (tag `W22_RimLight`), per `_staging/w22_author_rim.json`
  (loc 400/1400/700, yaw −47.18, pitch −38.36, Intensity 800, warm white,
  cone 65°/30°, Stationary, CastShadows).
- Byte-scan of the saved map confirms the actor is in the file:
  `Rim_CS03 ×1`, `W22_RimLight ×1`, `SpotLight ×5`. Nothing else was
  intentionally authored in this pass.

## Why
- CS_03's subject (Grandpa on the tower deck at dawn) was unlit: the camera
  and aim were correct but the figure rendered black-on-amber. Root cause is
  lighting, not camera — so neither pre-declared option (lower filmres to
  640×360, or lower the acceptance bar) was taken.

## Evidence (420 s PIE night, AFTER1, 640×360, 32 frames)
- `_staging/w22_eyecounts.json`: **24 clearly / 5 sliver / 2 empty / 1 clipped**
  of 32 labeled — bar was `eyes_clearly >= 17 AND incl_slivers >= 20`. Met as
  written: 24 ≥ 17, 29 ≥ 20.
- `_staging/w22_luma_AFTER1.json` (frame g000): subject max 246, p99 197,
  sky max 116, **margin 130** — the rim separates figure from sky.
- Orchestrator eyes-gate (native vision, this session): `w22_sheet_AFTER1.png`
  full sheet plus full-res `_staging/w16_pie/AFTER1_W22_g000.png` and
  `.../g020.png`. Subject renders (chrome figure, raised thin arms, long deck
  shadow), rim-lit edge against amber sky. Two middle-sheet rows are abstract
  closeups (camera passes through/against geometry) — consistent with the 2
  empty + 1 clipped labels, not a contradiction of the 24 clearly.

## Still open
- Fresh-process confirmation night (map reloaded in a new editor session)
  has not run; the AFTER1 night ran under a held editor. Optional second
  night, same standing as the cloth-r0 baseline question.
- `BP_Threat.uasset` untouched (SHA256 verified separately, still
  `109D…4D3D`, 77,735 B).
