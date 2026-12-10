# CS_03 eyes count — receipt (lead's by-eye labels, computed by instrument)

**Date:** 2026-12-10 (after the w19 editor pack's `cs03_reshoot` stage).
**Frames:** `_staging/roadmap/w19/shots/cs03/RS1_cs03_g000.png` … `g043.png` (44 PNGs, 640×360).
**Sidecar:** `_staging/roadmap/w19/cs03_reshoot_result.json` (capture validity, 41 022 B).
**Labels:** `_staging/roadmap/w19/cs03_labels.json` — authored by the lead by opening every PNG
with the `Read` tool, per `design_cs03.md` §2.3 ("the counts are MINE, from opening every PNG").
**Instrument:** `_staging/roadmap/w19/eyes_count.py` (offline; de-dups by PNG bytes, applies the
sidecar validity gates, computes the bar arithmetic; it never classifies).

## Verdict (the instrument's own final line)

```
EYES_COUNT VERDICT: PASS eyes_clearly=43 eyes_incl_slivers=43 N_unique=44 bar=17/20 validity=OK reason=eyes_clearly 43 >= 17 and eyes_incl_slivers 43 >= 20
```

- `EYES_COUNT VALIDITY: OK (sidecar validity gates met)` — map asserted, cut reached,
  `cine_span_s=10.91 ≥ 10.5`, 44 frames written, lens all OK (37.225 mm / FOV 35.4), containment
  `0.0 cm`, staged hold true on every sample, no cue-refused line.
- `EYES_COUNT FRAMES: found=44 unique=44 duplicates=0` — every captured frame is a unique frame,
  so N=44 is the true population, not a sample count.
- TOTALS: `clearly=43 clipped=0 sliver=0 empty=1`; fractions `43/44` (98 %) on both sums.

## Labels

All 43 `clearly` labels: the hooded figure stands on the roof ledge in full frame, hood + cloak
silhouette readable against the dawn sky; the staged hold's pose drifts subtly (hood angle, some
frames frontal with the face catching the dawn light under the hood) but the figure is
unambiguously readable AS A FIGURE in every one. The single `empty`:

- `RS1_cs03_g043.png` (t=10.955 s, the last sample at the cut's end): the camera has cut to the
  post-cut rooftop with a window well; **no part of the figure is in frame**. Occlusion reason
  required by the instrument's projection-shadow guard (s2.4 guard 2): the sidecar's
  `threat_loc=[624.0,1197.0,348.2]` is the staged hold's CONSTANT position and its
  `threat_screen` record is a tag-time estimate; this frame's camera is past the sequence
  camera, so the recorded projection is not what this frame shows — the figure is outside this
  camera's view, not hidden by an in-frame occluder. The instrument's own luma cross-check
  agrees the frame is real (47.3 mean vs 54.7 across the hold — not blown, not black).

## Cross-checks recorded, never used to compute the count

- Mean luma per frame (Pillow): 54.9 → 54.7 across the hold, 47.3 on the empty post-cut frame —
  no exposure artifact (the 2026-09-26 single-frame black-frame trap does not apply here).
- `on_screen_est=yes` and az/el `−6.3°/+1.6°` constant on every sample — the staged hold held.

## What this verdict proves, and does not

- **Proves:** over every unique frame of the 11 s CS_03_Dawn cut, the antagonist is readable as a
  figure in 43 of 44 (98 %), against the pre-declared bar (clearly ≥ 17, incl-slivers ≥ 20,
  N_unique ≥ 20). The framing-quality question ROADMAP §4 P1-4 carried since 2026-10-13 now has
  its measurement.
- **Does not prove:** anything about the OTHER two cutscenes' framing; anything about in-game
  (non-cutscene) framing; and it is not a verdict on the HomeDawn actor rotation (the staged hold
  authors yaw −50.8 at the mark, so the pose is the product's, not the map actor's editor yaw).
- ⚠ The metric ambiguity the instrument states in its own output (clipped counts toward
  `eyes_incl_slivers`, the `eyes_incl_clipped` intermediate is not read by the bar) is unchanged
  and changes nothing here: with `clipped=0` every reading gives the same two sums.
