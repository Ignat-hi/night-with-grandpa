# CS_03 hold options, priced offline (no engine)

Solver: `_staging/w24_hold_solve.py` (pure python). Angle arithmetic copied
verbatim from `author_cutscenes.py:839-919` (`_look_at`, `_rot_forward`,
`_angle_triple`) so solver and certification share one math. Position set: 111
live threat positions from the two committed HomeDawn nights (AFTER2 55 +
NOTHREAT2 56). NOT included: the authored CS_03 subject_path (lives in a
module that imports unreal) and any wander not yet observed — the set is two
behaviors, not a bound.

## Re-aim from the current station is arithmetically INSUFFICIENT
- Current aim (-4.19, 135.44): worst 22.39° over the set.
- Best static aim (-3.19, 132.94): worst 19.88°, az margin **-2.21°**.
  Vertical fits with +9.53 to spare; the problem is purely horizontal spread.
- Option (1) as pure re-aim is dead. Killed by arithmetic, not taste.

## Pullback along -forward (same lens): priced containment
| dolly | station | yaw | worst | az margin | nearest fig |
|---|---|---|---|---|---|
| 250 cm | (1720,-123,429) | 132.94 | 16.78° | +0.90° | ~147 px |
| **500 cm** | **(1890,-305,443)** | **133.19** | **14.51°** | **+3.17°** | **~124 px** |
| 750 cm | (2060,-488,457) | 133.19 | 12.72° | +4.96° | ~107 px |
- 250 cm is certifiably thin (+0.9°); rejected as the pick, kept as the bound.
- 500 cm is the recommended authoring: +3.17° az margin, figure ~124 px at
  nearest approach vs ~150 today (-26 px). El margin +9.69°.
- UNVERIFIED statically: occlusion from the new stations (deck house, railing),
  and any third night's wander. The engine lane authors the 500 cm station,
  re-shoots, and re-runs this solver on the new positions — the bar is the
  same arithmetic, not a new argument.

## Unchanged by this note
- Cloak-first ordering stands (`w24_NOTHREAT_RECEIPT.md`, `w24_CLOTH_TRIAGE.md`):
  the binding fix may move the masses but cannot move the 22.39° excursion,
  which is body position. Re-shoot order: cloth fix, then this station.
- Route constraint (option 2) remains unpriced — AI-side work, no numbers here.
