# NOTHREAT arbiter night — the chrome masses are pawn-attached (the cloak)

Run: `_staging/w24_sweep.ps1 -MapName L_HomeDawn -RunTag NOTHREAT2`, fresh editor,
full 420 s night. First attempt (RunTag NOTHREAT) is void as an arbiter: the
hide hook went into legacy `sample()`, which never executes — `threat_hidden`
null, no log line. Hook moved to live `sweep_tick`, fix committed in `832fed4`,
re-ran as NOTHREAT2. The void run's files stay on disk (visible-threat night,
43 PNGs) but carry no claim.

## Control: PASS
- `THREAT HIDDEN BP_Threat_C_0` logged once at group 0 (first cut frame);
  `threat_hidden.actor=BP_Threat_C_0` in `w24_result_L_HomeDawn_NOTHREAT.json`.
- Row 1's known-good figure (AFTER2 g000) is GONE in every NOTHREAT2 frame —
  the hide demonstrably worked. If it had persisted, this run would be
  inconclusive by construction.

## Verdict: the masses are pawn-attached
- All 43 NOTHREAT2 frames: empty deck + amber sky + vent. No figure, no chrome
  masses, no sails. Sheet: `_staging/w22_sheet_NOTHREAT2.png`.
- With the whole threat actor hidden, everything pawn-attached vanishes and
  everything static stays. The masses vanished with it.
- Cloak-vs-body split rests on the independent leg: capsule→camera distance is
  1256–1505 cm on every AFTER2 sample while the masses subtend 4–5x a 1.9 m
  body at that range and lens. The body cannot be the masses; the cloak is
  what remains. Non-finite write-backs correlate (2 this night, 2 on AFTER2,
  6 on the park r0) but are not the proof — the hide is.

## Night integrity with a hidden threat (render-only hide, as designed)
- Full Win (`OnNightSurvived`), both chases Timeout at full duration, 106 move
  requests `cause=ok`. Hiding disturbs nothing but pixels — expected, now
  measured.

## What this means for CS_03 (two defects, not one)
1. **Cloak binding** (outcome #9): the cloak renders as giant near-lens chrome
   and owns the middle-block abstracts on both AFTER nights. Load-bearing fix.
2. **Static-camera excursion** (`w23_CS03_FRAMING.md`): 22.39° max, 6/55 out —
   body position, unreachable by any cloth fix. Still needs the hold/route
   decision.
Ordering: (1) first — re-shooting the cut after the binding fix may change
what (2) needs.
