# W9 ENGINE IMPLEMENTOR — receipt

Engine UE 5.8.3, CL 58210709. Editor 3,195 lines at frame [36] (known-good band; the
frame-[0]/~2,894 stall signature never appeared). All counts below carry `completed == found`
and `missing == 0`, verified by `_staging\run_suite.ps1`'s own arithmetic, never asserted.

---

## JOB 1 — COMPILE + TEST THE FOOTSTEP FIX: **DONE**

### 1a. The compile error (it did not compile, exactly as briefed)

```
Module.GrandpaNight.1.cpp.obj : error LNK2001: unresolved external symbol
  "__declspec(dllimport) ... UPhysicalMaterial::DetermineSurfaceType(UPhysicalMaterial const*)"
fatal error LNK1120: 1 unresolved externals        Result: Failed (OtherCompilationError)
```

**Cause.** `PhysicsCore` was in neither dependency list of `GrandpaNight.Build.cs`. Engine is a
public dep and names PhysicsCore, so `PhysicalMaterials/PhysicalMaterial.h` resolved through
Engine's propagated include paths and the declaration compiled as `__declspec(dllimport)` —
but nothing is exported without a link. The author's own note at `GNAudioDirector.h:151`
reasoned the *include* through correctly and the link still broke.

**Not an assumption.** The mangled name
`?DetermineSurfaceType@UPhysicalMaterial@@SA?AW4EPhysicalSurface@@PEBV1@@Z`
is present in `UnrealEditor-PhysicsCore.dll`'s export-name table, in a contiguous run of
mangled names. Declared `PHYSICSCORE_API` at
`PhysicsCore/Public/PhysicalMaterials/PhysicalMaterial.h:242`.

**Fix.** `"PhysicsCore"` added to `PublicDependencyModuleNames` — **Public**, not private,
because `GNAudioDirector.h:159` includes the header and `:653` declares
`SurfaceTypeToFootstepSurface(EPhysicalSurface)` on this class's interface. Runtime module, so
the Shipping target is unaffected (enforced by `Tests/GNModuleBoundaryTests.cpp`).

DLL rebuilt: 4,191,232 B @ 01:00:22 → 4,228,608 B @ 03:26:31. Sources were newer than the DLL
on arrival (02:00–02:01 vs 01:00), which is the independent confirmation that `a2dfbaa` was
committed uncompiled.

### 1b. Two red footstep tests — and they were the FIXTURE, not the product

First green run: **223 found / 223 verdict / 222 Success / 3 Fail**. One was the known
red-on-purpose `GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`; the other two were
new. Stopping per instructions and diagnosing rather than reporting a count.

Bisected with a temporary probe (added, run under a scratch tag, then deleted — no probe string
survives in the source). The probe measured:

| probe | value | meaning |
|---|---|---|
| `pc / local / pawn_is_char / dead` | `1 / 1 / 1 / 0` | fixture already correct after fix 1 |
| `cam_mgr` | **0** | `APlayerController::PostInitializeComponents` never ran |
| `numPCs`, `iterator_count` | **0** | `UWorld::AddController` never ran |
| `direct PlaySurfaceStep` | **1** | the audio path itself is completely healthy |

**Root cause.** `AActor::PostActorConstruction` (`Actor.cpp:4430`) computes
`bActorsInitialized = World->AreActorsInitialized()` (`:4436`) and guards
`InitializeComponents()`, the collision pass and **`PostInitializeComponents()` (`:4501`)** on it.
`UGameInstance::InitializeStandalone` builds and `InitWorld()`s a world but never takes that
last step, so **every** spawned actor skipped `PostInitializeComponents`. For a controller that
skip is fatal: `AController::PostInitializeComponents` (`Controller.cpp:303-309`) is the only
normal-spawn caller of `GetWorld()->AddController(this)`, and `GetPlayerControllerIterator` is a
bare `CreateConstIterator` over `PlayerControllerList` (`World.cpp`, no filtering).
`ResolveLocalPlayerController` gates on that iterator (`GNAudioDirector.cpp:2708`), so
`EmitPlayerFootsteps` returned at its `if (!Pawn)` guard **with no log line at all**.

**Two fixture fixes**, neither touching product behaviour:
1. `PC->SetAsLocalPlayerController()` at all three spawn sites — public at
   `PlayerController.h:2242→2279`, and the engine's own sequence in
   `AGameModeBase::Login` (`GameModeBase.cpp:757-763`) does exactly this.
2. `World->InitializeActorsForPlay(FURL())` in the fixture, asserted with
   `TestTrue(AreActorsInitialized())` so it cannot silently regress.

**A third test was passing for the wrong reason.** `RefusesAnUnknownPawnRatherThanInventingACadence`
was green while the emitter never ran — it asserted "a non-AGNCharacter pawn is silent" but
returned at the `!PC` guard, so it would have passed with the whole emitter deleted. Fix 1 makes
it exercise the branch it names.

### 1c. Suite counts (both populations, `completed == found`, `missing == 0`)

| population | found | completed | Success | Fail | missing | sole failure |
|---|---|---|---|---|---|---|
| `-nullrhi` | **223** | 223 | **222** | 1 | **0** | `EscapeAndLoseGatesResolveAgainstRealLevels` |
| RHI up | **229** | 229 | **228** | 1 | **0** | same |

Baseline was nullrhi 219/219/218/1 and RHI 225/225/224/1. **+4 tests in both** = the four new
footstep tests, all green. No other test moved. `render` 1 / 7, consistent with the documented
-nullrhi-vs-RHI roster difference; both rows are from the same build and neither count is paired
with the other's delta.

Receipts: `testrun_w9_nullrhi.log`, `testrun_w9_rhi.log`.

### 1d. Load-bearing proof

Deleted the single `EmitPlayerFootsteps();` from `Tick` (`GNAudioDirector.cpp:544`), rebuilt, ran:

- guard removed → **223 found / 223 completed / 220 Success / 3 Fail**, `missing=0`
- the two extra failures are exactly `FiresOnPlayerMovement` and `RePrimesTheCadenceOnAPawnSwap`
- restored → **222 Success / 1 Fail**

`GNAudioDirector.cpp` is byte-identical to `a2dfbaa` afterwards (verified: empty `git diff`).
The other two footstep tests correctly stay green — they assert a *negative* (no step for a
foreign pawn; a table mapping), which the emitter's absence cannot break.

### 1e. Bonus: the fix is confirmed in-game, not only in tests

The JOB 3 PIE night's own mixer log carries `player_steps=0` → `6` → `12` → `23`. The director is
emitting real player footsteps in a live night.

Receipts: `w9_build*.log`, `w9_suite_nullrhi_final.out`, `w9_suite_rhi_final.out`,
`w9_guard_removed.out`, `w9_restored.out`.

---

## JOB 2 — BIND `CA_GN_CLOAK`: **binding DONE and verified; the cloak is NOT visible**

### 2a. The third write, and why order is everything

The prior lane's symptom — array `0->1`, `BindToSkeletalMesh` returned **true**, then
`GetSectionClothingAsset(0,2)` **NULL** — has one cause. There are two copies of the binding:

- `FSkeletalMeshLODModel::Sections[i]` — a **cache**
- `FSkeletalMeshLODModel::UserSectionsData[Key]` — the **truth**

`FSkeletalMeshLODModel::SyncronizeUserSectionsDataArray` (`SkeletalMeshLODModel.cpp:1207`) copies
`:1220-1222` **userdata → section**, never the reverse except on a re-import (`:1225` says so).

**And that sync runs *inside* `BindToSkeletalMesh`.** `ClothAssetSKMClothingAsset.cpp:271` opens
`FScopedSkeletalMeshPostEditChange`, whose **destructor** (`SkeletalMeshTypes.h:271-275`)
triggers the post-edit change — while `BindToSkeletalMesh` is still on the stack. So the guid it
wrote at `:286` is overwritten before the call returns. `USkeletalMesh::Build()` then syncs again
via `BuildLODModel`'s `else` branch for a legacy imported model (`SkeletalMesh.cpp:6971`), and
`FSkelMeshRenderData::Cache` does it too (`SkeletalMeshRenderData.cpp:478`).

My own guard caught this by measurement, reading the section after a successful bind:
`"the section's ClothingData.AssetGuid is not a valid FGuid after BindToSkeletalMesh"` — while
`Binding->GetAssetGuid()` is valid, because the ctor assigns it
(`ClothAssetSKMClothingAsset.cpp:129`, under `if (!IsTemplate())`). Born valid, arrived invalid.

**Fix:** write `UserSectionsData` **before** the bind, so the sync propagates the binding
*forward* instead of destroying it. New stage `[5b]`, inserted between `[5]` and `[6]`. The three
values are read back off the engine's own section, not re-derived. Keyed by
`OriginalDataSectionIndex`, not `SectionIndex` (`SkeletalMeshLODModel.h:301-303`: bone chunking
makes the map a different size from `Sections`; Epic indexes it the same way at `:59`/`:63`).

`TransferSkinWeights` was **not** used, per the round-6 refutation. `BindToRootBone` was not used
(it defaults both `bBindSimMesh` and `bBindRenderMesh` true, collapsing both meshes to bone 0).

### 2b. The target mesh was wrong, and the log said so

I first bound `GN_Grandpa` — the mesh `BP_Threat` references. Then a PIE log line:

```
[GNLog] threat mesh swapped GN_Grandpa -> GN_Grandpa_v43; physics bodies now 2
```

**The runtime mesh is `GN_Grandpa_v43`.** This refutes `AGENTS.md` §4's claim that
`GN_Grandpa_v43` is unused. `GN_Grandpa` was restored to the committed blob (77,400,936 B, clean)
and the bind redone on **v43**, with its section index discovered rather than assumed.

Note the section table differs between the two meshes, which is why assuming the brief's
"4,868 tris" would have been wrong for the real target:

| mesh | §0 GN_Face | §1 GN_Metal | §2 GN_Cloth |
|---|---|---|---|
| `GN_Grandpa` | 463,536 t | 14,824 t | 4,868 t / 2,430 v |
| `GN_Grandpa_v43` | 3,452 t | 14,824 t | 32,662 t / 16,738 v |

### 2c. Verification — the required non-null check PASSES

`GetSectionClothingAsset(0,2) -> ChaosClothAssetSKMClothingAsset_0`,
`resolves=1.0 resolves_to_our_wrapper=1.0`, saved to
`GN_Grandpa_v43.uasset`, 6,403,631 → **7,475,717 B**. All eight stages passed
(`target_section, wrapper, clothing_array, user_sections_data, bind, engine_lookup, save`).
BEFORE census `UNBOUND` / `clothing_array_len 0`; AFTER `BOUND` /
`clothing_array_len 1` → `wrapper -> CA_GN_Cloak (1 sim model(s))`. Reproduced twice.

Supporting, all independent of the binder:
- the cloth asset has **valid drawable render geometry** — `render_verts=4586`,
  `render_faces=9000`, `render_patterns=1`, `render_empty=0`, `render_degenerate_root=0`,
  `render_data_valid=1`, `sim_skinned_to_nonzero=4586`
  (`_staging\build\cloth_author_receipt.json`)
- it is skinned to **12 real bones**, and **all 12 exist in v43** (25-bone skeleton read via
  `SkeletalMeshTools.get_bone_names`): `pelvis, spine_01, spine_02, spine_03, clavicle_L,
  clavicle_R, upperarm_L, upperarm_R, thigh_L, thigh_R, shin_L, shin_R`

### 2d. ⛔ THE CLOAK IS NOT VISIBLE — and the binding provably changes nothing on screen

`Research\evidence\cloth_w9\ab_*_{BOUND,UNBOUND}.png`, five matched poses, identical camera
(from `get_actor_bounds`, not the spawn point), identical light, ~20 s settle per pose because
auto-exposure is temporal.

A/B made by `git checkout`-ing v43 back to the committed unbound bytes, re-rendering, then
re-binding. Per-pixel diff after a full PNG decode (all five filter types, no dependencies):

| pose | differing px (>8) | in subject box | **strong (>40) in box** | outside |
|---|---|---|---|---|
| T1_front | 0.38 % | 0.97 % | **0.00 %** | 0.12 % |
| T2_3q | 0.00 % | 0.00 % | **0.00 %** | 0.00 % |
| T3_side | 0.00 % | 0.01 % | **0.00 %** | 0.00 % |
| T4_back | 0.00 % | 0.00 % | **0.00 %** | 0.00 % |
| T6_torso | 0.02 % | 0.03 % | **0.00 %** | 0.02 % |

Actor bounds are also **identical** bound vs unbound: 290.7 × 160 × 225.8 cm.

**Verdict: bound and unbound are the same picture. The cloak does not appear.**
A naive byte comparison said 3.9–21.9 %; that was PNG **compression** noise, not pixels — which
is why the decode was necessary rather than optional.

**What this does and does not prove.** It proves the binding has no *visual* effect here. It does
not distinguish "the garment cannot draw" from "this instrument cannot see cloth":
`CaptureViewport` renders `GCurrentLevelEditingViewportClient` (`EditorAppToolset.cpp:1089`),
where no `UClothingAssetInteractor`/cloth component is ticking. A cloth render normally also
wants the asset's derived render data built for the running platform; `render_data_valid=1` was
measured at author time on 2026-10-04 and the asset has not been rebuilt since.
**So: the binding is correct and verified by the engine's own accessor; the garment is not yet
visible; and closing that gap needs a PIE run with cloth ticking, not another editor-viewport
frame.** BP_Threat and the silhouette were not at risk and are untouched.

Also worth recording: `CaptureAssetImage` rejects Blueprints
(`Asset type does not support image capture`), and light properties live on the **component** —
setting them on the actor returns `the following properties could not be set: intensity ...`
and applies nothing, while the same call on `...LightComponent0` returns `{"returnValue":true}`.

Receipts: `pyscript_w9bind_v43.log`, `pyscript_w9rebind.log`, `w9_ab_bound.out`,
`w9_ab_unbound.out`, `w9_ab_diff.py`, `w9_cloth_ab.ps1`.

---

## JOB 3 — REVERB-PROOF RUN: **DONE**

Enabled with **`-LogCmds="Log LogAudio Verbose"`**, the engine's own documented switch
(`LogSuppressionInterface.cpp:665-666`). **`Config/DefaultEngine.ini` was never edited** — one
fewer thing to revert. Verbosity receipt is the engine's own command-line echo:

```
ENGINE SAW : ... -ExecCmds=gn.night.autoplay,gn.night.verbdriver -LogCmds="Log LogAudio Verbose" ...
```

**The reverb log line, `AudioEffect.cpp:408`, `UE_LOGF(LogAudio, Log, ...)` — 3 hits:**

```
FAudioDevice::SetReverbSettings(): Old - None                   New - RE_GN_Park_Outdoor:0.180000 (1.500000)
FAudioDevice::SetReverbSettings(): Old - RE_GN_Park_Outdoor      New - RE_GN_Park_Gazebo:0.550000 (0.800000)
FAudioDevice::SetReverbSettings(): Old - RE_GN_Park_Gazebo      New - RE_GN_Park_Outdoor:0.180000 (1.500000)
```

**Yes — an `AudioVolume` send is audible at runtime.** The player walked outdoor → into the
gazebo → back out, and the wet mix moved 0.18 → **0.55** → 0.18 with 0.8 s / 1.5 s fades. Volume
0.55 is plainly audible, not a silent send. The audit's "reverb audible sends have NEVER been
measured" is closed: the absence was the missing flag, and with the flag the sends are there.

Same run: `UEDPIE_0_L_ParkNight` confirmed, `autoplay OK: front end dismissed, world unpaused`,
`threat mesh swapped GN_Grandpa -> GN_Grandpa_v43`, footsteps live (`player_steps` 0→6→12→23),
`MIXER state=EGNThreatAudioState::Charge` with `MUS_Chase_1@-8.0dB`. No night outcome inside the
300 s window (`OUTCOME: 0`) — the budget was spent on reverb evidence and the capture burst, not
on clocking a full 360 s night, and no night claim is made.

Receipts: `w9_reverb_run.out`, `w9_reverb_pie.ps1`, `pie_w9reverb_*.log`.

---

## Files changed (source + the one intended asset)

```
Source/GrandpaNight/GrandpaNight.Build.cs            +43   PhysicsCore dependency
Source/GrandpaNight/Tests/GNAudioFootstepTests.cpp   +85   fixture: local PC + actors-initialized world
Source/GrandpaNight/GNClothCollectionAuthor.cpp     +102   stage [5b]: UserSectionsData before bind
Content/GN_Character/GN_Grandpa_v43.uasset          bound 6,403,631 -> 7,475,717 B
```

Untouched and verified: `BP_Threat.uasset` = `109DEDAC…C4D3D`, 77,735 B, start **and** end.
`GNAudioDirector.*` byte-identical to `a2dfbaa`. `Config/DefaultEngine.ini` never edited.
`GN_Grandpa.uasset` restored to the committed blob. No `.umap` modified by this wave (the
`L_HomeDawn.umap` entry in `git status` predates it). `antag_eye_mask_4k.uasset` was already
modified on arrival and was not touched. No commit made.