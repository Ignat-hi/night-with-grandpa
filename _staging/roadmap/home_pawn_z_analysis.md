# Home pawn z — "334.2 vs marker z 81.0": analysis

Lane: `home-pawn-z`. Read-only log/evidence analysis, 2026-12-09. No editor, no build, no MCP.
Owned path: this file. Nothing else was written.

Claim under test — `docs/ROADMAP.md:442`: "**Home pawn z 334.2 vs marker z 81.0**
unexplained (`v_todos.md` R2 residual)", and `_staging/roadmap/v_todos.md:36`: residual only,
"no 5.9 Home run … Neither reopens the fallback claim."

## 0. Verdict

**EXPLAINED.** The two numbers were never measured against the same floor. `81.0` is not a
map value: it is `homecol_close.py`'s `LIFT = 81.0` added to a navmesh projection that read
**0.0** on 2026-10-01, saved into the working tree, read back "from disk" six minutes later, and
overwritten before any commit — **no `.umap` revision has ever contained 81.0**. The shipped
`PlayerStart_0` is at **342.0** (three live censuses, every committed revision), and the pawn's
334.2 is a normal floor-relative standing height: **250.0 (floor trace) + 82 (player capsule
half-height) + 2.2 (engine floor band)**. The headline subtraction decomposes exactly:
`334.2 − 81.0 = 253.2 = 252.2 + (82 − 81)` — one courtyard floor (≈252.2 capsule bottom) plus the
1 cm by which the script's 81 undershoots the real half-capsule.

Residuals that remain UNVERIFIED are bookkeeping, not the discrepancy: the unrecorded authoring
action that set 342; the exact startup tick that let the pawn settle 7.803562 cm; the navmesh
height at (700,400) on 2026-10-11 (inferred); and the absence of a 5.9 Home PIE run.

## 1. Receipt audit — the three receipts the brief named hold no Home pawn z

| Receipt | Actual path | What it actually contains |
|---|---|---|
| three-levels commit message | `E:\GNight\_staging\commit_msg_three_levels.txt` (5 136 B) | Its Home claim is "Home has no floor at all" (later refuted by measurement). No pawn-z line. |
| w18 receipt | `E:\GNight\_staging\w18_RECEIPT.md` (18 420 B) | §JOB 3 is the **park** `PlayerStart`/`AAA_Treeline_05` work. `L_HomeDawn` appears only in a "not written, by design" line. |
| W10a night receipts | `E:\GNight\_staging\roadmap\w10a\` (2026-12-08) | `L_ParkNight` PIE night. `level_probe.json`'s Home entry is a 51-actor census with a three-way map assert; it records **no PlayerStart location at all**. |

The two receipts that actually carry the numbers are `E:\GNight\_staging\homecol_pie.json`
(the 81.0) and `E:\GNight\_staging\w21_sweep_L_HomeDawn_143020.log` plus
`E:\GNight\_staging\w21_result_L_HomeDawn.json` (the 334.2).

A prior full write-up exists: `E:\GNight\_staging\roadmap\home_pawn_z_receipt.md` (2026-12-07,
15 675 B). This analysis re-derived its load-bearing claims independently and agrees with its
conclusion. What this pass adds: the **threat cross-check on the same floor** (§4), the
`342 = 260 + 82` decomposition tied to Recast's default cell height (§3), the explanation of
*why* the 0.0 projection was real in its own navmesh epoch (§2), and the corrected player capsule
(82, not 98).

## 2. "Marker z 81.0" — a script constant from a superseded navmesh epoch, never a map value

Timeline, each line measured:

| When | What happened | Evidence |
|---|---|---|
| 2026-10-01 ~04:12 | Map saved with `PlayerStart_0` at **z = 0.0** | `E:\GNight\Saved\Logs\runT_home.log:2665` `playerstarts_before=[["PlayerStart_0", 700.0, 400.0, 0.0]]`, `:2668` same after, `:2670` `save_asset(...) -> True` |
| 2026-10-01 ~07:0x | `homecol_close.py` projects (700,400,0) onto the navmesh with an explicit `EXT = (300,300,300)` → **0.0**; sets `z = 0.0 + LIFT (81.0)`; saves | `_staging/homecol_close.py:55` `LIFT = 81.0`; `:60` EXT; `:109-114` the projection; `:171-172` `floor_z = pj[2]; z_ps = round(floor_z + LIFT, 1)`; `:179-182` rationale "park precedent … PlayerStart z=101 on ground z=20 -> +81 = half the 164 cm player capsule"; `:195` `set_actor_location(700,400,81)`; the same projection result is preserved at `_staging/homecol_final4.json:32` `authored_700_400 … "proj": {"ok": true, "x": 700.0, "y": 400.0, "z": 0.0}` |
| 2026-10-01 07:23 | A second script reads it back **from disk**: 81.0 | `_staging/homecol_pie1.log:3269` `[HCLOAD] READY … playerstart=[('PlayerStart_0', 700.0, 400.0, 81.0)]`; `_staging/homecol_pie.json` `"PlayerStart FROM DISK: … "loc": [700.0, 400.0, 81.0]` |
| 2026-10-01 13:52 | First commit after that: `PlayerStart_0` = **342.0**. 81.0 is in **no** revision | commit `e88fe37`, `Content/GrandpaNight/Maps/L_HomeDawn.umap` (195 999 B) |
| 2026-10-05 | Live editor census: 342.0 | `_staging/w6_census.log.copy:2725` `[W6] START name=PlayerStart_0 label=PlayerStart_Home loc=[700.0, 400.0, 342.0]`; `_staging/w6_home_census.json` same |
| 2026-10-11 | PIE: pawn at 334.2; floor trace 250.0 | `_staging/w21_sweep_L_HomeDawn_143020.log:3262`, `:3278` |
| 2026-12-09 | UE 5.9 editor census: 342.0 | `_staging/roadmap/w18/w18_e7_probes.json` (L_HomeDawn, `PlayerStart_Home`, z 342.0); log `_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2878`, `:2889` `home_starts=1` |

**Map byte scan (the proof that 81.0 never shipped).** All 12 revisions of
`L_HomeDawn.umap` were read from git as blobs and searched for the little-endian f64 and f32
encodings of candidate coordinate triples at (700, 400, z), with positive controls:

- `(700, 400, 81.0)` — **0 hits in every revision, both widths.**
- Control: `(700, 400, 0.0)` — present in `7f88fe9` (matches the 04:12 save).
- Control: `(700, 400, 342.0)` — present in every revision from `e88fe37` (195 999 B) through
  `HEAD`/working tree (`0ada07f` 200 583 B → `ce1fa9e` 201 263 B), i.e. the shipped map.
- Curiosity: `(700, 400, 334.196438)` as an f64 triple is present in `e88fe37` and `d220efd`
  only, and gone from `b9cef4a` onward — see §8.

Working tree today: `E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap`, 201 263 B,
mtime 2026-12-06 19:58, `git status` clean.

**Why the projection read 0.0, and why that was not an instrument fault.** On 2026-10-01 the
whole Home navmesh sat at z ≈ 0 — the same sweep measured **418/441 on-mesh at z = 0.0**
(`_staging/homecol_final4.json:10`). So `0.0 + 81` was coherent against the navmesh *of that
day*. By 2026-10-11 the courtyard navmesh measures **260** over a floor of **250.0**
(`w21_sweep_L_HomeDawn_143020.log:3213`, `:3286`): the navmesh had been rebuilt over the
courtyard surface in between (the Home floor fix). The 81 was left standing on a floor datum
that no longer existed.

## 3. What the shipped marker actually is: 342.0

`L_HomeDawn` has exactly **one** `PlayerStart`: `PlayerStart_0`, label `PlayerStart_Home`, at
`(700, 400, 342.0)` (evidence table above). Its decomposition uses only measured level
constants:

```
342.0 − 82 (player capsule half-height, GNCharacter.cpp:55) = 260
260 = the courtyard navmesh plane, measured in the same 10-11 run at (624,1197)   [w21:3213, :3286]
260 − 250.0 (the courtyard floor, visibility trace)          = 10
10 = Recast's default CellHeight (E:\fortnite\UE_5.9\Engine\Source\Runtime\NavigationSystem\Public\NavMesh\RecastNavMesh.h:566 `float CellHeight = 10.f;`);
     Config/DefaultEngine.ini carries no CellHeight override (0 matches in 979 lines).
```

So the authored start is "navmesh + half the player capsule" — the same standing convention the
game code itself uses for the threat (`GrandpaNightGameMode.cpp:1792-1793`
`StandingLocation = Projected + GetSimpleCollisionHalfHeight()`). **No script on disk computes
342** (every `homecol_*` script uses `LIFT = 81` or `zf + 44 + 2`); whichever edit set it is not
preserved — residual in §8. The value is nevertheless proven shipped by the censuses and the
committed blobs.

## 4. What the pawn does: 334.2, floor-relative, with the threat as the control

The engine spawns the default pawn **at the start actor's location, with no offset**:
`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\GameModeBase.cpp:1214-1231`
(`FVector StartLocation = StartSpot->GetActorLocation();` at `:1219`). The default
`SpawnCollisionHandlingMethod` is `AdjustIfPossibleButDontSpawnIfColliding`
(`...\Private\Pawn.cpp:93`), and `UWorld::FindTeleportSpot` returns immediately unless the spawn
is encroaching (`...\Private\LevelActor.cpp:1155`, adjustment at `:1202`). The `PlayerStart`
capsule itself is `NoCollision` (`...\Private\NavigationObjectBase.cpp:19-27`), and nothing
occupies z 260–424 at (700,400) — the courtyard's top is 250 and the roof/ceiling do not reach
y = 400 (`_staging/homecol_final4.json`, per-mesh bounds). **No engine path can move the spawn
off 342 at spawn time.** The pawn must therefore settle after spawning.

Measured, 2026-10-11 PIE (`_staging/w21_sweep_L_HomeDawn_143020.log`):

- `:3262` `[W7CAM] pawn at start = {… "loc": [700.0, 400.0, 334.2]}`, read while the menu had
  the world paused (`:3217` `menu world paused=1`; pause lifted at `:3264`).
- `:3278` `character floor probe ARMED floor_z=250.0 pawn_origin_z=334.2 gap=84.2cm`.
- `:3279` `character floor datum latched floor_z=334.2 … floor_under_pawn=1`.
- `_staging/w21_result_L_HomeDawn.json`: 82 samples, **one distinct location**
  `(700.0, 400.0, 334.2)` across t = 13.5 … 419.5 s — stable for the whole night.

The z is floor-relative:

```
334.196438 (exact value, see note below) − 82 (GNCharacter.cpp:55 InitCapsuleSize(34.0, 82.0))
  = 252.196438 capsule bottom
252.196438 − 250.0 (same-run floor trace) = 2.196438
2.196438 ∈ [MIN_FLOOR_DIST 1.9, MAX_FLOOR_DIST 2.4]
  (E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\Components\CharacterMovementComponent.cpp:98-99;
   AdjustFloorHeight only moves a character outside that band, :6313-6377)
```

**The independent control is the threat, on the same floor, in the same run.** Its live capsule
bottom is **252.2** (`:3286` and 20+ identical move lines: `capsule_bottom_z=252.2` against
`floor_impact_z=250.0`), computed from the actual component
(`GNThreat.cpp:525` `GetComponentLocation().Z - GetScaledCapsuleHalfHeight()`), while its actor z
is **348.2** (un-rounded LIVE sample `:3288` `threat=[625.1, 1196.4, 348.2]`) and its half-height
is **96**, read live via `GetSimpleCollisionHalfHeight()` (`GrandpaNightGameMode.cpp:1792`,
logged at `:1805`; value printed at `:3213` `capsule_half_height=96cm standing=(624,1197,356)`).
348.2 − 96 = 252.2. **Two different actors rest with their capsule bottoms on the same 252.2 cm
datum over the same 250.0 floor.** That is what "the pawn z is a normal standing height" means,
and it is the strongest single piece of evidence in this report.

Note on precision: the log prints `334.2` (one decimal). The six-decimal `334.196438` is the
f64 triple stored in two map revisions (§2); it agrees with the log to 0.0036 cm. The whole-
centimetre claim holds on the log alone (`334.2 = 250.0 + 82 + 2.2`); the extra digits only
sharpen the clearance to 2.196438, inside the same band either way.

Side observation, not this lane's question: the threat constructor says
`InitCapsuleSize(44.0f, 98.0f)` (`GNThreat.cpp:893`) but the live instance measures **96** —
the Blueprint instance overrides the C++ default (`GrandpaNightGameMode.cpp:1761`'s comment still
says 96 and points at an older line). Anyone re-deriving threat geometry from the constructor
alone will be 2 cm out.

## 5. The arithmetic, decomposed in both directions

Forward (against the 81):

```
334.196438 − 81.0      = 253.196438
253.196438 − 252.196438 = 1.0            <- the script's 81 is half-capsule minus one (82 − 1)
252.196438 − 0.0        = 252.196438     <- the pawn's capsule bottom above the datum the script used
```

The script's datum was a navmesh at z = 0.0; the pawn's is a floor at 250.0 with a 2.2 cm rest
gap. The difference is the courtyard floor, plus the 1 cm constant. There is no 253 cm "lift"
anywhere: the pawn never had anything to do with 81.

Backward (against the authored start):

```
342.0 − 334.196438     = 7.803562
260 (navmesh) − 252.196438 (rest bottom) = 7.803562
7.803562 = 10 (navmesh above floor) − 2.196438 (rest gap)
```

i.e. the authored start is 10 cm above the physical floor (it stands on the navmesh plane), and
the character's rest position is 2.2 cm above that floor, so the spawn has 7.8 cm to settle.
Both terms are measured in the same run; only the tick that applied the fall is unlogged (§8).

## 6. Candidate explanations, tested

| # | Hypothesis | Verdict |
|---|---|---|
| A | 81.0 is the authored marker and the engine lifted the pawn 253.2 cm | **REJECT.** 81.0 is in no `.umap` revision (§2); every census reads 342.0; the pawn's XY is the authored (700,400), and its z is floor-relative (§4). |
| B | `334.2 = floor + capsule half-height + rest gap` | **FIT.** 250.0 + 82 + 2.196 = 334.196; stable for 419.5 s; the threat shows the identical rest datum on the same floor. |
| C | `334.2 = 342 − 7.803562` (a settle from the authored start) | **FIT, with the mechanism unlogged.** The arithmetic uses measured terms (§5); the start's 342 is itself `260 + 82`; the engine cannot offset at spawn (§4), so the settle is post-spawn. Which startup tick applied it is UNVERIFIED. |
| D | The engine's fallback spawn at (−94,−10,80) + 254.2 | **REJECT.** `:3208` `engine_pick=PlayerStart_0`; the pawn's XY is (700,400), not (−94,−10); `80 + 254.2 = 334.2` is a fit built from two invented terms, and nothing in the run logs a fallback. The fallback claim for Home was already retired. |
| E | A stored `(700,400,334.196438)` vector in the map is the runtime source | **REJECT for the shipped tree.** The triple exists only in `e88fe37`/`d220efd` and is gone from `b9cef4a` onward, yet the pawn still lands on 334.2 on 2026-10-11. It is a stored copy of the rest position, not its cause. |

## 7. Corrections to the brief's premises

1. **"capsule half-height 98 cm"** is the *threat's* constructor constant (`GNThreat.cpp:893`).
   The player is `InitCapsuleSize(34.0f, 82.0f)` (`E:\GNight\Source\GrandpaNight\Character\
   GNCharacter.cpp:55`, working tree; the prior receipt cited `:54`). The floor arithmetic uses
   **82**.
2. The suggested "(−94,−10,80) + 254.2" chain is not supported by anything logged in the Home
   run: the start selection chose `PlayerStart_0` and the pawn's XY is the authored one.
3. The R2 residual is real but mis-scoped: it compares a value from an **uncommitted,
   superseded navmesh epoch** with a runtime measurement from the rebuilt level. Both numbers
   are internally correct; they are not commensurable.

## 8. Residual UNVERIFIED (explicit)

1. **The authoring action that set 342.0.** No script on disk produces it; the first commit that
   carries it is `e88fe37` (2026-10-01 13:52), ~6.5 h after 81 was read back. Presumably a
   manual/editor placement following the navmesh rebuild, but that is an inference.
2. **The tick that applied the 7.803562 cm settle.** The world was paused 18 ms (wall clock)
   after the start selection, so at most one or two startup ticks ran before the pause; a long
   first delta can cover 7.8 cm of fall, but no log line records the pawn's z before the settle
   or the tick delta. (`:3217` pause, `:3262` read, `:3264` unpause.)
3. **The navmesh height at (700,400) on 2026-10-11.** 260 is measured at (624,1197) in the same
   courtyard and 342 − 82 = 260 fits exactly, but the only direct projection at the start XY is
   the 2026-10-01 one at 0.0 — a different navmesh epoch. Not re-projected since.
4. **No 5.9 Home PIE run.** The pawn measurement is UE 5.8 (`:3211` loads modules from
   `C:/Users/Ignat/UE5.8/UE_5.8/Engine/Binaries/Win64`). The 2026-12-09 5.9 probe only censuses
   the marker (342.0) and does not run PIE. The same engine code path predicts the same settle,
   but it is not re-measured on 5.9.
5. **The identity of the stored `(700,400,334.196438)` f64 vector** in `e88fe37`/`d220efd`. No
   census names an actor there (the eight authored TargetPoints are enumerated at
   `w18_e7_probes_20261209-112931Z.log.copy:2879-2886`, none at that point). It does not affect
   the verdict: the value is regenerated at runtime after the vector is gone.

## 9. The probe that would close the residuals (not run)

In a PIE session on `L_HomeDawn`, load the level **once** and print, in one script:

1. `PlayerStart_0` actor location via `get_actor_location()` — expect `(700.0, 400.0, 342.0)`.
2. The controlled pawn's location at the first available tick **and** again after the menu
   releases the pause — expect the first to be `z = 342.0` (spawn) or `334.2` (already settled),
   and the second `334.2`. This is the only line that settles residual 2.
3. A `LineTraceSingleByChannel` with `ECC_Visibility` from `(700, 400, 400)` downward — print the
   hit actor name and `ImpactPoint.Z` — expect `SM_Home_Courtyard`, **250.0**.
4. `GetCapsuleComponent()->GetScaledCapsuleHalfHeight()` on the pawn — expect **82**.
5. `project_point_to_navigation` at `(700, 400, 300)` with an explicit
   `query_extent = (300, 300, 300)` (never the default zero extent) — expect **260**; this settles
   residual 3.
6. Pass condition to print: `pawn_z − half_height − floor_z ∈ [1.9, 2.4]` and `nav_z − floor_z = 10`.

## 10. Evidence index

Level/log evidence:
- `E:\GNight\_staging\homecol_close.py:55, :60, :109-114, :171-172, :179-182, :195`
- `E:\GNight\_staging\homecol_pie.json`, `E:\GNight\_staging\homecol_pie1.log:3269`
- `E:\GNight\_staging\homecol_final4.json:10` (navmesh 418/441 at z=0.0), `:32` (projection 0.0)
- `E:\GNight\Saved\Logs\runT_home.log:2665, :2668, :2670`
- `E:\GNight\_staging\w6_census.log.copy:2725`, `E:\GNight\_staging\w6_home_census.json`
- `E:\GNight\_staging\w21_sweep_L_HomeDawn_143020.log:3208, :3213, :3217, :3262, :3264, :3278, :3279, :3286, :3288`
- `E:\GNight\_staging\w21_result_L_HomeDawn.json`
- `E:\GNight\_staging\roadmap\w18\w18_e7_probes.json`; `...\w18\logs\w18_e7_probes_20261209-112931Z.log.copy:2878, :2879-2886, :2889`
- `E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap` (201 263 B, clean); git revisions
  `7f88fe9`, `e88fe37` (195 999 B), `d220efd` (147 135 B), `b9cef4a` (147 520 B),
  `db97363` (147 622 B), `0ada07f` (200 583 B), `ce1fa9e` (201 263 B)

Source:
- `E:\GNight\Source\GrandpaNight\Character\GNCharacter.cpp:55`
- `E:\GNight\Source\GrandpaNight\GNThreat.cpp:525, :893`
- `E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp:560-565, :1761, :1792-1793, :1805`

Engine (`E:\fortnite\UE_5.9`):
- `Engine\Source\Runtime\Engine\Private\GameModeBase.cpp:1214-1231` (`:1219` the spawn location)
- `Engine\Source\Runtime\Engine\Private\Pawn.cpp:93`
- `Engine\Source\Runtime\Engine\Private\LevelActor.cpp:1155, :1202`
- `Engine\Source\Runtime\Engine\Private\NavigationObjectBase.cpp:19-27`
- `Engine\Source\Runtime\Engine\Private\Components\CharacterMovementComponent.cpp:98-99, :6313-6377`
- `Engine\Source\Runtime\NavigationSystem\Public\NavMesh\RecastNavMesh.h:566` (`CellHeight = 10.f`)

## Verdict

**EXPLAINED.** 81.0 was a script constant (`LIFT = 81.0`) applied to a navmesh that lay at z = 0
on 2026-10-01, saved only in the working tree and overwritten before any commit; the shipped
marker is 342.0 = navmesh 260 + player half-height 82. The pawn's 334.2 is the normal rest
height on the courtyard floor (250.0 + 82 + 2.2), proven by 82 stable samples and by the threat
resting on the identical 252.2 cm datum in the same run. `334.2 − 81.0 = 253.2 = 252.2 + (82 − 81)`.
The residuals in §8 do not reopen the discrepancy.
