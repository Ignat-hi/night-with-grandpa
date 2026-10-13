# CS_02_Factory recheck (frames 276–300 vs calibrated 17.7° half-FOV)

## Verdict: no re-aim. The shot is verified; the +25/−5.11° cheat stays unspent.

## Geometry — re-derived this session from the live receipt, not inherited
- Source: `Research/evidence/cutscene_camcut_pie/after_w5/result_L_FactoryNight.json`
  (71 samples, 27 with `view_target_is_cine=true`).
- `cine_rot` convention confirmed at `_staging/build/w7_camcut_pie.py:430`:
  `[pitch, yaw, roll]`. Forward = (cosP·cosY, cosP·sinY, sinP).
- Off-axis angle per cine sample (camera forward vs live `threat_loc`):
  n=0: **0.02°** at 29.8 m → tracks ≤1.1° through n=17 → hold drift
  1.9°→2.9°→2.6°→2.7°→3.1°→4.3°→ **6.48° worst at n=26**, 10.6 m.
- Margin against calibrated 17.7°: **≥11.2° on every live sample**.
- Convention cross-check: n=0 computes 0.02° AND `cut_000.png` shows him
  dead-center; n=0 `cine_loc` == key 0 `(-3243, 3784, 180)` exactly.
- The 25 static-envelope failures (t=0 entry vs hold aim, 17.75→20.60°) are
  combinations that never occur: at t=0 the camera is on key 0, which frames
  the entry at 0.02°. The envelope is declared `"formal"` at
  `author_cutscenes.py:407` under the file's own stated framework, and the
  AUTHOR_ONLY/WARN/PRE-EXISTING machinery already encodes this state.

## Render — eyes-gated with native vision this session
- `cut_000`: speck at 29.8 m, exactly as specced ("he is a speck and that is
  the point"). `cut_013`/`020`/`022`/`024`/`025`: red-lit hooded figure, face,
  ribcage, cloak all readable, growing as the camera pushes 29.8 m → 10.6 m.
  The midpoint beat works as designed.

## Bounded anomaly for the next engine lane (NOT a re-author trigger)
- `cut_026.png` (last cine sample, 6.48°/10.6 m geometry) is an empty wall.
  He is large and clear in `cut_025`, 0.46 s earlier — too fast to walk out of
  frame at that range. Candidates: foreground occlusion on his north drift,
  screenshot-hitch staleness (documented 0.45 s), or end-of-cut view restore
  racing the sample. 26 of 27 cine frames verify; resolving 026 needs a fresh
  instrumented night, not a camera edit.

## Deliberate non-change
- Re-aiming the hold to cover the static t=0-vs-hold combos would spend the
  push-in that makes his stop legible (the beat ignat_08 names) to satisfy
  combinations the measured route says do not occur. Declined with rationale,
  per the standing rule for pre-declared bars.
