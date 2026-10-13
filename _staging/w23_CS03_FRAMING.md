# CS_03 framing verdict from AFTER2 — the shot is behavior-sensitive

## Bottom line
The static CS_03 camera does not contain the threat's full wander.
AFTER1 passed because he walked the expected route; AFTER2 wandered north
and exited. Same camera, same light, different night, different verdict —
so no count on any single night certifies this shot. The fix is a decision
with numbers, stated at the end.

## Off-axis angles, re-derived this session from live AFTER2 samples
- Source: committed `w22_result_L_HomeDawn.json`, 55 cine samples, per-sample
  `cine_rot`/`cine_loc`/`threat_loc`, forward=(cosP·cosY, cosP·sinY, sinP).
- Range over the cut: **1.44° (g023) → 22.39° (g037/g038)**.
- **6 of 55 samples exceed the calibrated 17.7° half-FOV**, all in t≈6.2–7.2 s
  (g036–g040): 20.58 / 22.39 / 22.39 / 20.74 / 19.04.
- Camera is STATIC all 55 samples: `cine_loc=(1550, 60, 415)` every line.
  The excursion is his wander, not a camera move.
- Spot checks: g000 6.47° (PNG: figure dead-center — convention verified),
  g020 5.06° (PNG: frame-filling chrome — NOT a 150 px body at 14 m),
  g040 19.04° (PNG: black + sail, no figure — consistent, he is out),
  g054 9.08° (PNG: empty deck — inconsistent; occlusion-or-hitch, still open).

## What the chrome masses are (unchanged suspect, stronger arithmetic)
- Capsule→camera distance is 1256–1505 cm on every sample; the g020-class
  masses subtend 4–5x a 1.9 m body at that range and lens. They are near-lens
  material, not the body. The bound, simulating cloak — with 2 non-finite
  write-backs at 21:32:07, just after the 21:31:48–21:31:58 burst — remains
  the prime suspect. The cloak-hidden diagnostic night is still the arbiter.

## Decision for the owner (no code changed this turn)
1. **Widen the hold** to cover the wander envelope (the CS_02-cheat shape:
   spend aim accuracy for envelope containment), or
2. **Constrain his route during the cut** (a beat-level AIrule: the cut plays
   while he holds/walks a known line), or
3. **Cloak first**: if the diagnostic night proves the masses are the cloak,
   fixing the binding may pull the whole shot inside without touching aim —
   the 22.4° excursion is body position, though, so cloth alone cannot fix it.
Only (1) and (2) address the excursion; (3) addresses the masses. Recommend
(3) as the next engine lane (already specified), then (1)/(2) with measurements.
