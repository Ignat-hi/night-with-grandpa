# Cloth post-M4 runtime night — 2026-10-18 (lane W44)

## Why this run

The M4 lane fixed the Grandpa bind chain (100x rotation scale on 128 infinite-mass pins;
`GN_Grandpa_v43` re-saved with all bone scales = 1.0; `Test 9
GrandpaNight.Cloth.SimStaysFiniteAndBounded` green). Item 5 of the backlog asked to accept
the r0 = 6 non-finite write-backs (`ClothSimulationProxy.cpp:988`) as baseline, or add a
second instrumented night. A prior note claimed the post-M4 signal was `:988 = 0`. That
claim is **not reproduced here**.

## What was run

`_staging/w21_night.ps1 -NightSeconds 400` — one instrumented 360 s PIE night on
`L_ParkNight` from a **fresh** editor process (the harness kills and relaunches; no build).
Receipt log: `_staging/w44_cloth_postM4_night.log` (= `w21_pie_L_ParkNight_003228.log`).

The run is **post-M4** — verified from disk, not assumed:

| Asset | SHA256 on disk | Expected (M4) |
|---|---|---|
| `Content/GN_Character/GN_Grandpa_v43.uasset` | `F802BDFAFD99B523DD15ACCAFD6845B1138042A6066236FE4895DD646DECC23` | ✅ match |
| `Content/GN_Character/CA_GN_Cloak.uasset` | `1DEAC80224577033E0422614F6A3C9D0DA9BC3877F67E6989E35DB9C49226A21` | ✅ match |

## Result: the non-finite write-backs PERSIST

```
:988 'Failed to write back clothing simulation data' : 6
:989 ensure(bSimDataIsFinite)                        : 2   (dedupes - not counted)
```

Exact line text (`w44_cloth_postM4_night.log:3475` and five peers):

```
LogChaosClothAsset: Warning: Failed to write back clothing simulation data for component
CharacterMesh0 as simulation contains non-finite values.
```

So M4 did **not** eliminate the runtime non-finite values. The signal is reproducible across
nights, and it is intermittent (which is why a single 0-night is not evidence):

| Night | Date | `:988` count | M4? |
|---|---|---|---|
| `pie_L_ParkNight_102539.log` | 07.10 | **6** (the objective's r0) | pre |
| `w21_pie_L_ParkNight_140611.log` | 11.10 | 10 | pre |
| `w21_pie_L_ParkNight_210605.log` | 17.10 | 0 | pre |
| `w44_cloth_postM4_night.log` | 18.10 | **6** | **post** |

## Where in the night (points the root-cause lane)

The six events cluster `19:33:49` → `19:38:39`, i.e. from ~45 s after PIE start, roughly
every 45–60 s. They do **not** line up with the chase windows (Config chase 1 ran
`19:34:06–19:34:09`, chase 2 `19:36:06–19:36:08` in the same log). The first event
(`19:33:49`) lands **before** chase 1. So the instability is periodic and independent of
Charge/Sprint locomotion — it looks like a solver-side condition in the cloak asset itself
(self-collision, thickness/substep, or gravity vs the pins), not a locomotion artefact.

## Also settled by this same night

- **Backlog item 3 (PlayerStart_0) — CONFIRMED LIVE.** `w44_cloth_postM4_night.log:3396`
  `playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(2100.0,-2100.0,200.0)
  dist_to_centroid=2975.1cm candidates=2 authored_meshes=289
  engine_would_have_picked=PlayerStart_0`; both starts report `pawn_fits=1`; `FindPlayerStart
  / Couldn't spawn : 0`. The pawn is on the authored start, not a fallback.
- **Item 6 (Epic Reflex): record only.** Do not mount — Streamline incompatibility, verified
  negative, not an open item.
- One full night: `night survived state=Win trigger=dawn_timer outcome=Survived
  night_hours=6.002 elapsed_s=360.108 event=OnNightSurvived` (`:3680`), 4 chase beats,
  7 voice plays, 3 threat anim plays.

## Residual / open

- Root cause of the remaining non-finite write-backs is **unmeasured**. A focused lane would
  dump `CA_GN_Cloak`'s solver properties (substeps, collision thickness, gravity, self-contact)
  and drive the threat to a sustained Charge with the cloak isolated.
- Visual impact of the 6 skipped write-backs per night is **unjudged** — each skips one
  write-back, so the cloak may hold its previous pose for a frame. Whether that is visible is a
  render-gate question.
- `Test 9` (synthetic, bounded-span invariant) is green while the real runtime still goes
  non-finite. These are different conditions and do not contradict; Test 9 does not cover the
  runtime solver state that produces `:988`.
