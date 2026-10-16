# W32 CS_03 decision — 2026-10-16: bar stands, (a) and (b) both rejected,
# 500 cm pullback killed by render, verdict deferred to one post-fix night

## The decision step 4 asked for

- **(b) lower the bar: NO.** The bar's failures are real defects with since-found
  causes (giant chrome = cloth 100× bone scale, root-caused `b57b9e6`; 6/55
  out-of-frame = wander excursion). Lowering it certifies defects.
- **(a) lower filmres for more frames: NO.** Frames are not the blocker — AFTER2
  captured 42 unique frames in one night. More faster frames of an uncontained
  shot is more unreadable frames. Resolution also costs figure pixels (124 px at
  500 cm is already the floor of readability).
- **Verdict DEFERRED to ONE re-shoot night** after (i) the cloth reimport fix and
  (ii) containment, counted against the UNCHANGED bar (≥17 clearly AND ≥20 incl
  slivers). Single-night comparability preserved; no multi-night spread.

## 500 cm pullback: DEAD by render (new measurement this turn)

- The hold-solve priced (1890,-305,443) yaw 133.19 at +3.17° az margin with
  occlusion flagged UNVERIFIED. Rendered from the station this turn
  (`w32_cs03_pullback500.png`): the roof fills the BOTTOM HALF of frame; the
  courtyard is distant and small. Control (`w32_cs03_current.png` from the shipped
  (1550,60,415)): open courtyard with furniture, roof only in the corner — the
  file's own vantage rationale, confirmed.
- This is the exact failure the authoring comments warned about (author_cutscenes.py
  §641-653: a better number that photographs roofing is not a better shot).
- Station geometry for the record (`_staging/w32_homecheck.json`, 58 actors):
  the station itself is open (only the nav volume contains it), but the
  station→aim segment crosses the roof AABB (t 0.30–0.45), and the render shows
  the crossing is MESH, not air. Do NOT author this station.
- Solver mechanics confirmed for the next lane: pullback retreats along -forward
  with pitch HELD and yaw RE-SOLVED per station (`w24_hold_solve.py:103-115`), so
  any new station needs its own yaw solve + its own render, never a blind copy.

## Containment ranking for the next lane (no code changed this turn)

1. **Route constraint (preferred):** hold him on a known line during the cut
   (framing doc option 2, still unpriced). Deterministic — no margin gambling
   against a third unseen wander. AI-side work; must look natural.
2. **250 cm pullback (fallback):** +0.90° margin is certifiably thin AND it needs
   its own render check (same roof geometry, closer). Only with a re-solve.
3. **Re-aim from current station: dead** (best −2.21°, proven `w24_HOLD_SOLVE.md`).
4. Cloth reimport fix is orthogonal and FIRST regardless: it removes the masses
   but cannot move the 22.39° excursion (body position). Order: cloth, containment,
   one re-shoot night, count against the unchanged bar.

## Provenance notes

- No writes, no save: captures + census only. `Content/GrandpaNight/Maps/` untouched
  (verified at commit).
- Captures carry editor chrome (grid, light icons); judged for placement, not beauty.
