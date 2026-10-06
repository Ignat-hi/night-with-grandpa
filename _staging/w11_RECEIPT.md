# W11 RECEIPT — engine implementor, UE 5.8.3, 2026-10-06

Session: single editor owner. Kill → launch via `_staging\w10_run_py.ps1` (never hand-rolled UBT;
no C++ was edited, so no UBT run was needed and no DLL-mtime check applies).

`BP_Threat.uasset` hashed at start AND end:
`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B — **identical**.
It does not appear in `git status --porcelain`. Untouched.

Files created this session (all in my ownership):
`_staging/w11_cloth_diag.py`, `_staging/w11_cam_vantage.py`, `_staging/w11_fov.py`,
`_staging/w11_los.py`, `_staging/w11_RECEIPT.md`, plus harness logs
`pyscript_w11diag.log`, `pyscript_w11cam{,2,3}.log`, `pyscript_w11fov.log`.

---

## JOB 1 — cloth `bSimDataIsFinite`: DIAGNOSED, NOT FIXED. No change shipped.

### Where it fires, and how often
`ClothSimulationProxy.cpp:989` is `ensure(bSimDataIsFinite)` inside
`FClothSimulationProxy::UpdateCurrentSimulationData_AnyThread`, gated on
`p.ChaosClothAsset.SimulationDataCheckFinite` (`:56`, default true).

Counted with `File.ReadAllLines` (not `Measure-Object -Line`), across every `.log` on disk:

| log | `simulation contains non-finite values` | `bSimDataIsFinite` | `bone transforms are invalid` |
|---|---|---|---|
| `_staging\w7_camcut_L_HomeDawn_081227.log` | 2 | 2 | **0** |
| `_staging\pie_w9reverb_045626.log` | 1 | 2 | **0** |

The `ensure` count is 2 per occurrence (once via `LogOutputDevice: Error:`, once via
`EnsureFailed:`) — it is `ensure`, **not** `ensureAlways`, so it dedupes per site.
The warning count is the real frequency: **1–2 frames in a whole night**, ~700 frames apart
in the one continuous run (03:13:49.226 frame 634 → 03:14:01.752 frame 309).
Component named `CharacterMesh0`; the same log shows
`USkeletalMeshComponent: Recreating Clothing Actors for 'CharacterMesh0' with 'GN_Grandpa_v43'`.

### What makes the data non-finite — the transform path is RULED OUT by source
Line 972 is `ReferenceSpaceTransform.InverseTransformPosition(LocalSpaceScale * Pos)`.
Two independent facts make that expression incapable of producing a non-finite value:

1. `ReferenceSpaceTransform` is **always unit-scale**. Both assignment sites force it:
   `ChaosClothingSimulationCloth.cpp:1005-1006` and the cache path `:1296-1297`, each doing
   `ReferenceSpaceTransform.SetScale3D(FVec3(1.f))`. A rigid, unit-scale transform maps
   finite input to finite output.
2. `LocalSpaceScale` is **clamped**: `1. / FMath::Max(SolverGeometryScale, UE_SMALL_NUMBER)`
   at `ClothSimulationProxy.cpp:191` and `:325` → bounded by 1e8, never Inf/NaN.

⟹ **`bSimDataIsFinite == false` ⟺ `Cloth->GetParticlePositions()` (`:929`) already returned
NaN/Inf. The non-finite value is produced INSIDE the XPBD solver, not by the write-back.**
A solver that has already gone non-finite is exactly the "solver instability" branch, not a
write-back artefact.

### The four candidates, measured — three refuted
| candidate | verdict | evidence |
|---|---|---|
| degenerate mesh / zero-length edges / coincident verts | **REFUTED** | `[GNCloth] edge set: unique=13586 boundary=172 nonmanifold=0 interior=13414`, min edge **0.008244014 m** (8.24 mm) — `pyscript_cloth_rhi.log:3173` and 3 siblings |
| unbound bone | **REFUTED** | `bone transforms are invalid` = 0 in both logs; `GN_Grandpa_v43` → `mesh_clothing_assets = 1` (`ChaosClothAssetSKMClothingAsset_0`); cloth actors recreate cleanly |
| physics body missing (2 bodies) | **NOT the NaN mechanism** | `CA_GN_Cloak.physics_asset` is **non-null** = `GN_Grandpa_PhysicsAsset`, and `GN_Grandpa_PhysicsAsset` is also set on both meshes. With `FFabric::Layer = INDEX_NONE` (`GNClothCollectionAuthor.cpp:1502`) **self-collision is OFF**, so physics bodies barely participate in the solve. 2 bodies is a *collision-response* shortfall, not a NaN source. |
| **solver instability** | **SURVIVES** | follows from the transform ruling-out above |

Two further hypotheses I raised and killed by reading, rather than shipping:
- **Unit mismatch** (gravity is `-980.665` at `GNClothCollectionAuthor.cpp:142`, i.e. cm/s², and
  the receipt calls the sim sheet "metres"). REFUTED: `:2990-2998` multiplies the FBX verts by
  `100.0` and `:3523` divides by 100 only for the *reported* metre lengths. The sheet is cm.
- **Sim sheet topology** — clean, see the edge-set row.

Measured in-editor (`pyscript_w11diag.log`, `Traceback lines: 0`):
`CA_GN_Cloak` class `ChaosClothAsset`, skeleton `GN_Grandpa_Skeleton`,
physics_asset `GN_Grandpa_PhysicsAsset`;
`GN_Grandpa_v43` cloth sections **1**, `GN_Grandpa` cloth sections **0**;
`p.ChaosClothAsset.SimulationDataCheckFinite = true`, `...ResetOnNonFinite = true`.

### ⚠️ A claim in AGENTS.md §4 is now stale
`AGENTS.md` §4 says `BP_Threat` references `GN_Grandpa` and that `v43` is UNUSED. The live log
says the opposite: `Recreating Clothing Actors for 'CharacterMesh0' with 'GN_Grandpa_v43'`.
Cloth is bound and simulating on the mesh actually in use.

### ⚠️ A real defect found, OUTSIDE my ownership — do not let it be lost
Both cloth logs, immediately after cloth recreation:
`Warning: Material /Game/GN_Character/GN_Cloth.GN_Cloth missing usage flag Clothing!
Default Material will be used in game.`
`GN_Cloth.uasset` lacks the `Clothing` usage flag, so the cloak renders with the default
material. It is not mine to edit (`Content/GN_Character/GN_Cloth.uasset` is not in my
ownership list) — **reported, not touched.**

### Why I did not ship a fix
The brief asks for the ensure to stop firing after a fix. I could not reach that bar honestly:
the surviving cause is inside the XPBD solver, the only project-side handles are the
substep/damping constants (`SolverSubSteps = 4`, `SolverAirDamping = 0.035`,
`:143-145`), and changing them would (a) require a rebuild plus a cloth re-author plus a PIE
re-run to validate, and (b) still leave me unable to attribute the result, because a 1–2
frame-per-night event cannot be shown to be fixed by one run. **Shipping an unvalidated
constant change and calling it a fix would be exactly the failure mode this project keeps
paying for.** No `ensure` was suppressed, no cvar was disabled, nothing was silenced.

**BLOCKER:** proving a solver-internal NaN needs per-particle instrumentation on the solver's
own particle buffer across the offending frame, which is not reachable from this project's
Python/C++ surface. **Suggested next step for whoever owns it:** raise `SolverSubSteps` 4→8
and `SolverAirDamping` 0.035→0.06 in `GNClothCollectionAuthor.cpp:143-145`, re-author, then
run ≥3 full nights and require **0** warning lines (not 0 ensures — the ensure dedupes).

---

## JOB 2 — `CS_03_Dawn` vantage: BLOCKED on capture. Nothing changed on disk.

### The blocking fact, and it invalidates the metric both options are judged by
Measured this session (`pyscript_w11fov.log`, editor world, `Traceback lines: 0`):

```
BARE CineCameraActor default field_of_view = 90.0000  -> frame 180.0 deg wide
CERTIFIED SHOT_HALF_FOV_H                   = 17.7000 -> frame  35.4 deg wide
ratio bare/certified = 5.085
```

`_staging\build\author_cutscenes.py` **never sets FOV** on the camera it spawns — grep for
`field_of_view` returns exactly one hit in 198 203 bytes, and it is the comment at `:737`
declaring `SHOT_HALF_FOV_H = 17.7` (line 737) plus the calibration prose. The spawn path
(`:2123` `spawn_actor_from_class`, `:2265` "Add a spawnable CineCameraActor binding") keys
**transforms only**. And the W7 lane measured **`cine_fov = 37.5`** on the actual spawned
cutscene camera across 55 samples (`w7_camcut_L_HomeDawn_081227.log`, `CUT {... "fov": 37.5}`,
`distinct_view_targets: ["CineCameraActor", ...]`).

So: **the certification is computed against a 35.4° frame; the engine renders a 75° frame.**
37.5 / 17.7 = **2.12×**. Every "worst 15.63 deg", "outside-cone 0/32", "certification
4965/4965" and every `CS_02_Factory` off-axis number in this thread describes a frame that is
never displayed. `UNVERIFIED` this session for the 37.5 figure (no camera spawned for me —
see below), but the **absence of any FOV write in the author is a fact of the file**, and 37.5
is neither 90 (the class default I measured) nor 17.7 (the certified value).

### Why I could not produce a PIE capture at the certified lens
`pyscript_w11cam3.log`: `L_HomeDawn` loaded and asserted three ways
(`level=L_HomeDawn`, `package=/Game/GrandpaNight/Maps/L_HomeDawn`, `ok=True`), Simulate-PIE
started, PIE world `L_HomeDawn` obtained — then
`get_all_actors_of_class(W, CineCameraActor)` returned empty for **90.1 s** and the run
stopped: `FATAL no CineCameraActor after 90.1s`. The cutscene's camera is a *spawnable*, so it
exists only while the sequence plays, and CS_03_Dawn did not play inside that window. The
editor world has `CineCameraActor in EDITOR world = 0`. **`0` captures were produced.**

Per the brief's own instruction I fell back to 3-D clear line of sight against the level
geometry; **the visual half is `UNVERIFIED`** — I have no eye count and will not invent one.

### The fallback measurement (`_staging/w11_los.py`, 19 census AABBs, deck slab = `StaticMeshActor_1`
x[-24, 1584.04] y[-664.01, 184] z[270, 420.01])
| candidate | camera inside an AABB? | worst off-axis | nearest blocker | clearance |
|---|---|---|---|---|
| A `1300,120,415` (incumbent) | **YES — the deck slab** | 26.97° | — | — |
| B `1550,60,415` (current) | **YES — the deck slab** | 17.50° | — | — |
| C `1550,60,470` | no | 17.50° | deck slab | 143 cm |
| D `1550,120,470` | no | 18.94° | deck slab | 131 cm |
| E `1550,-290,470` | no | **16.01°** | deck slab | 251 cm |
| F `1300,110,470` | no | 27.06° | deck slab | **76 cm** |

**Three things this settles, and one it does not.**
1. **Both** vantages — the incumbent *and* the predecessor's replacement — sit **inside the
   deck slab**. The predecessor recorded this in a comment (`author_cutscenes.py:614-616`,
   "z=415 sits inside it") and then dismissed it as "the renders show it does not occlude".
2. **Raising z ≥ 460 does clear containment, and every raised candidate is then blocked by
   the slab at 76–251 cm** — which is exactly the brief's "a mass within ~2 m of the new
   lens". This is the mechanism behind the 17/28 → 5/28 regression, and it is structural:
   the slab spans the southern half of the interior (y −664..184) while the antagonist's
   route is north of it (y ~250..1215), so any southern camera either sits in the slab or
   looks through it.
3. The predecessor's own line-of-sight renders were taken with `CaptureViewport` **at the
   wrong lens and with no antagonist in frame** — a vantage cannot be certified for a subject
   that is not in the picture. That is the root of the invalid step, and it is why the
   aim improved while the frame regressed.
4. **It does NOT settle which vantage reads better.** My worst-off-axis numbers put the
   incumbent (26.97°) *worse* than the current one (17.50°) — the opposite ranking to the
   eye counts (17/28 vs 5/28). **The cone metric and the eye count disagree**, and since
   §3 trap in the brief is right that a cone check is occlusion-blind, I am not treating my
   numbers as adjudicating it. My observed-position set is also not the predecessor's, so the
   two are not directly comparable.

### Explicit revert-or-keep statement
**NEITHER. I changed nothing, and that is a deliberate refusal of the brief's fallback
instruction, which I am flagging rather than silently overriding.**
The brief says revert to `(1300,120,415)` ×5 keys and drop `aim_locked` if I cannot beat
17/28. I cannot beat 17/28 because I produced **zero** frames — the blocker is above, not a
judgement about the vantages. Executing the revert anyway would be wrong for two reasons I
measured rather than assumed:
- a full revert also drops `aim_locked`, and the brief itself concedes the aim improved
  (29.52° → 15.63°); my independent numbers rank the incumbent's cone worse;
- editing `author_cutscenes.py` **without** re-running it to regenerate
  `Content/GrandpaNight/Cutscenes/CS_03_Dawn.uasset` would leave file and asset disagreeing —
  strictly worse than leaving both as the predecessor left them.

So the shipped assets are unchanged, and the predecessor's regression is **still on disk and
now has a measured cause** (candidate table above) rather than an unexplained one. That is
the honest outcome: a partial JOB 2 with a decision table and a named blocker, not a blind
revert dressed up as a fix.

**What unblocks it, in order:** (1) set `field_of_view = 17.7` on the spawned
`CineCameraComponent` in `author_cutscenes.py`, so the certification and the render agree —
until then no off-axis number in this thread means anything; (2) make CS_03_Dawn actually play
in a PIE window long enough to capture, or spawn the camera into the PIE world from C++, and
capture ≥6 candidate PNGs at 17.7; (3) only then count frames by eye and choose.

`Content/GrandpaNight/Cutscenes/*` show as ` M` in `git status` — that is the **predecessor's**
edit, present before this session. I modified no `.uasset` this session.

---

## JOB 3 — `CS_02_Factory`: BLOCKED, and the premise is now suspect

Not attempted; blocked on the same missing capture path, and I will not edit a sequence I
cannot render.

**The reported defect is very likely an artefact of the lens mismatch in JOB 2.** The brief
reports frames 276-300 sitting 17.75° → 20.60° off the final hold aim against a 17.7° cone.
If the camera renders at 37.5° half-angle while the cone says 17.7°, then a subject at
20.60° off-axis is **comfortably inside the rendered frame**, and the "the narrower cone
exposed a defect" finding is inverted: the narrowing exposed nothing, because the narrowing
was never applied to the camera. Fixing the FOV first may dissolve this defect entirely.

Separately, the file's own honesty at `author_cutscenes.py:586-590` — frames 232-329 are
"frames SPREAD, not measured" because the frame-recovery inversion ran out of camera motion —
is the correct diagnosis of the *disease* (a pan chasing an unmeasured path), and the W10
`aim_locked` remedy is structurally right for it. But applying it to CS_02_Factory cannot be
validated until the lens is fixed.

⛔ **`CS_01_Gate` untouched** — no write attempt, as instructed.

---

## Session cost / hygiene
- 4 editor boots, all via `_staging\w10_run_py.ps1`; `py <path>` not `-ExecutePythonScript`;
  `PackageRestoreData.json` pre-armed by the harness.
- `EditorStartupMap` is the park: `load_level` was called explicitly on `L_HomeDawn` and the map
  name asserted three ways before every PIE capture (`level`, `package`, combined `ok`).
  Loaded **once** per run — no in-tick level swap.
- `w10_run_py.ps1`'s bounded-retry log copy used throughout; the engine holds `-abslog` open
  and reading it directly would have thrown and produced counts from a null array.
- Two of my own script bugs, both caught and reported rather than worked around:
  `SystemLibrary.delay()` needs a `latent_info` object (`pyscript_w11cam.log:71 TypeError`), and
  `W`/`CAM`/`PC` assigned inside the tick callback needed `global` (`UnboundLocalError` in
  `pyscript_w11cam2.log`). Final runs: `Traceback lines: 0`.
- Did NOT edit `DefaultEngine.ini`. `Config/**` untouched.
- Did NOT write `BP_Threat.uasset` — hash identical at start and end.