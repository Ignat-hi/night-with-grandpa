# AI and NPC

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`build-and-toolchain.md`](build-and-toolchain.md)

## 1. `GNThreat` — the state machine

`Source/GrandpaNight/GNThreat.cpp`. States:
`Wander → Stalk → Charge → Attack / Retreat`. Hearing runs on **AI Perception**.

**Capsule:** `GNThreat.cpp:582` `InitCapsuleSize(44.0f, 96.0f)` → **radius 44, height 192**.
Player capsule: `GNCharacter.cpp:42` `InitCapsuleSize(34.0f, 82.0f)` → **34 / 164**.

> ⚠ **This line number has been cited two different wrong ways**: as `GNThreat.cpp:44` (here
> until 30.09) and as `GNThreat.cpp:563` (`AGENTS.md` §2.4). Measured 30.09, it is **`:582`**.
> The **value** 44/192 was never in doubt — only the pointer. Re-derive it.

Two closed defects in this class, both the same shape as a wider project pattern:
- `IsAlreadyBound` guard, `GNThreat.cpp:51-57` — closes the 15.09 `Ensure` crash
  (`ScriptDelegates.h:1551`). **Compiled 25.09; PIE has since run twice, but this guard has not
  been the subject of a dedicated check** — do not upgrade it to "verified".
- `bHasEnteredState` — `State` already defaults to `Wander`, so `BeginPlay`'s
  `SetState(Wander)` hit the `if (State == NewState) return;` early-out and never reached the
  `MaxWalkSpeed` assignment. He patrolled the first night at the `ACharacter` default of
  **600 cm/s** while `wanderSpeed` is documented as **170**.

## 2. 🧭 The navmesh agent — corrected three ways

### 2.1 What was actually true

**The live value was 144 / 35**, and 144 is the **engine** default, not an authored project
value:

```
Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26-27
  const float FallbackAgentRadius = 35.f;
  const float FallbackAgentHeight = 144.f;
```
That is the `FNavDataConfig` default-argument pair
(`NavigationTypes.h:539` — `FNavDataConfig(float Radius = FallbackAgentRadius, float Height = FallbackAgentHeight)`).

**So no agent value was ever serialised on either `RecastNavMesh`.** Both levels ran on the
constructor default. Corroborating: the 514-byte export block for `RecastNavMesh-Default` in
`L_ParkNight.umap` contains **exactly one float32 in the 1–1000 range (32.0)** and no 34.0, 35.0,
144.0 or 190.0 (`_staging/navmesh/NAV_VALIDATION.md:563-566`).

### 2.2 Why it matters more than either number

**A navmesh agent shorter than the pawn is a silent AI blocker that presents as "the AI is
dumb."** Nothing warns. The pawn walks a corridor the AI has no polygons for, `MoveToLocation`
resolves to nothing, and the only visible symptom is an agent that appears lazy. No error, no
log line, no assert.

Three consequences fall out of `144 < 164`:
1. **Navmesh under a 150 cm gap the player cannot pass** — the AI is given a route the player is
   not, which is worse than the reverse: it looks like a broken level, not a dumb AI.
2. **Navmesh straight through the 178 cm service-slot band** — the Tower's central mechanic
   (`Research/level_tower_spec_2026-09-27.md:1600` — *"The level's one real mechanic is a 178 cm
   gap"*). A 144 cm agent generates through it and the mechanic silently stops existing.
3. **Grandpa's 192 cm capsule is never represented**, so the gap between what the AI may traverse
   and what his body may traverse is unmanaged by anyone.

### 2.3 ⛔ Where a fix must and must not go

**Correct authored value: `AgentRadius 44` / `AgentHeight 192`** — matched to `BP_Threat`'s
collision capsule. The navmesh must represent the **largest** agent that must traverse it; the
player's 34/164 is the smaller one, and `FNavigationSystem` picks nav data by the biggest agent
(`NavigationSystem.cpp:6332`).

**Correct config location: `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents`.**
That is `UNavigationSystemV1::SupportedAgents`, a `TArray<FNavDataConfig>`
(`NavigationSystem.h:418`), the array Project Settings › Navigation System › Supported Agents edits.

> ⛔ **`ARecastNavMesh` has no `SupportedAgents` property at all.** Writing one there produces
> **two lines of silent no-op that read exactly like a fix** — the ini parses, the file is
> edited, nothing happens, and there is no error to notice.
>
> The only nearby `SupportedAgents` is on **`ANavMeshBoundsVolume`**
> (`NavMeshBoundsVolume.h:22`) — and it is a **`FNavAgentSelector`, an agent-*index selector***:
> it says *which* supported agent this volume applies to, not what its radius is. A different
> thing entirely, and an easy one to mistake for the right one.

> ⛔ **And the engine says so in plain text.** `RecastNavMesh.cpp:4246`, verbatim:
> ```
> Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use
> Project Settings > NavigationSystem > SupportedAgents to change AgentRadius
> ```
> The comment above it (`:4240-4245`) explains why: a navmesh built on a hand-edited
> `AgentRadius` **gets discarded during registration with the navigation system.** The value
> set on the actor is not merely cosmetic — it is discarded, which is why the older "35/190
> serialised on the actor" rule could not have worked even if it had been executed.

**The rule, corrected:**
1. Author agent values in **`NavigationSystemV1 > SupportedAgents`** — never on the
   `RecastNavMesh` actor.
2. Re-bake the navmesh after any art pass.
3. Verify with `showdebug navigation` in PIE, and read the live values off
   `RecastNavMesh-Default` (`nav_data_config.agent_radius` / `agent_height`) —
   the exact procedure is `_staging/navmesh/NAV_VALIDATION.md:596-613`.

### 2.4 ✅ CLOSED 2026-09-29 — and the values are now authored

⛔ **"Nothing is authored in `NavigationSystemV1 > SupportedAgents` yet" is RETRACTED.**
The values are authored and baked. Re-measured against `Config\DefaultEngine.ini` 2026-09-30:

- `[/Script/NavigationSystem.NavigationSystemV1]` header at **`:816`**
- `!SupportedAgents=ClearArray` at **`:861`**
- `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)` at **`:862`**
- `bForceRebuildOnLoad=True` at **`:814`**, so the bake follows geometry instead of going stale

> ⚠ **The line numbers this section used to cite were stale, and the failure is instructive.**
> `AGENTS.md` carried `:817-818` and a `:772` header. Both are **wrong** — a block of explanatory
> comments was added to the file and pushed everything down by ~44 lines. The *values* never
> moved. **This is exactly the "wrong pointer, not a missing value" failure the project's own
> citation rule warns about, caught in the project's own rule.** Also note the trap still
> standing at `:766-768`: that is the `RecastNavMesh` section, and its `AgentRadius=44` /
> `AgentHeight=192` are the **wrong lines**, as the file's own comment at `:762` says.
>
> **Cite the value and the section name. Re-derive the line.**

**Bake receipt:** `Saved\Logs\NightWithGrandpa.log:3024` `LogNavigationDataBuild: Display:
RebuildAll building NavData: … agent radius 44.0.` (the live log rotates on every launch — never
cite it by line number). **The park navmesh is healthy:** `441/441` samples on-mesh, `840/840`
adjacency, `ISLANDS=1`, and he demonstrably walks.

### 2.5 ⛔ The open items are Tower and Home, and they bake nothing

`NAV_VALIDATION.md` §11 lists four unfixed volume defects. **Two of them have since been
confirmed to be total, not partial:**

1. **`L_TowerNight` and `L_HomeDawn` bake no navmesh at all** (measured across 15 logs, 30.09).
   This is a *coverage* failure, not a tuning one, and it is worse than anything left in the park.
2. The **tower's** `NavMeshBoundsVolume` is short the yard by **400 cm in X** — which is very
   likely the whole reason for (1).
3. The **house's** volume tops out at **z 700** against a **900 cm** stairwell — so the
   **corridor spine, the level's backbone, is outside the navmesh entirely**, and every internal
   `TargetPoint` hangs in empty space. **This is the worst of the four**, and again explains (1).
4. Six `NavLinkProxy` are **60 cm wide against a 70 cm agent**, so `bEnabled` is a no-op for
   everyone.
5. Those same links are registered at r35/h190 when they exist **only for Grandpa**, who is
   r44/h192.

**Fix the two volumes, then confirm a bake appears.** Tuning the agent again will not help —
the agent is already correct.

> ⛔ **Two diagnoses that both looked like this one and were wrong, now retracted:** the
> `cause=both-on-navmesh-but-no-path` string has **0 occurrences in 15 logs** (the real string
> is `cause=ok`), and "he never moves" came from **one 90-second frozen PIE sample**, which
> cannot distinguish *stuck* from *had not started yet*. He walks. `AGENTS.md` §2.4.

### 2.6 Why no test ever caught a level with no navmesh

**There is no test that asserts a navmesh exists.** That is the reason (2) above survived
several passes, and it is the same reason the 16 dead tests matter: **16 of 85 declared tests
never execute** because they are rooted `GrandpaNight.*` instead of `NightWithGrandpa.*`, so
`Automation RunTests NightWithGrandpa` silently skips them. Half of those 16 are the audio and
voice suites. `build-and-toolchain.md` §1.2.

`NAV_VALIDATION.md` §12 holds a copy-paste block of the intended per-level values and bounds
volumes. Note that it too proposes **35/190** — see the correction above.
`Research/LEVELS_TOWER_HOMEDAWN_SPEC.md:730` additionally recommends a
`UNavigationSystemV1::ProjectPointToNavigation` call inside `SpawnThreat()` (~5 lines, works on
all four levels, same class of fix as the `IsAlreadyBound` guard), because a spawn point even
slightly inside geometry resolves unpredictably and makes `MoveToLocation` fail from an
off-navmesh start. And `BUG-T2` in the same file: `Retreat` targets 24 m straight-line off a 5 m
deck, which is a no-op on the Tower and freezes Grandpa in the player's face for the full 8 s
`RetreatDuration`.

## 3. Grandpa — the Blender rig

### 3.1 Scene inventory

- **Armature `GN_Endo`:** 24 bones (root / pelvis / spine_01-03 / neck / head / jaw, plus
  `.L`/`.R` clavicle, upperarm, forearm, hand, fingers, thigh, shin, foot). Height ~1.82 m,
  proportions audited (arms 0.80 m, head reduced to ~7 figure-heads).
- **Metal body:** ~55 primitive meshes (bars, joints, rib rings, pelvis plate, shoemaker's
  hooks) — all rigid-parented to bones (`parent_type = BONE`).
- **Jaw:** the `jaw` bone is correctly oriented (head at the temple `(0,-0.062,1.735)`, tail at
  the chin); `ChinPlate` / `JawRod` follow.
- **Face:** `GN_FaceMask` — a 30 × 38 grid from 478 MediaPipe landmarks of `antag.png`, UVs
  pixel-exact (0..1 over the face bbox), depth from the z-channel. Material `GN_Face` uses
  `antag.png` (1080 × 1080, from `E:\GNight\antag.png`).
  ⚠ **The mask's material can be lost on OBJ import** — it was reassigned by hand once. **Check
  `mats=[]` on the mask after any rebuild.**
  ⛔ **Measured constraint on this material, 2026-10-03 — pore detail and SSS are UNREACHABLE, and
  no amount of tuning changes that.** Byte scan of `Content\GN_Character\GN_Face.uasset`: it
  references **exactly two textures** (`antag_face_4k`, `antag_eye_mask_4k`), contains **no
  normal-map expression input**, and its shading model is **`MSM_DefaultLit`** (the only `MSM_`
  token present). So: **no Normal input ⇒ no normal-driven pore detail; `MSM_DefaultLit` ⇒ no
  subsurface scattering.** Both require re-authoring the material, not editing a value.
  **The bullet above describes only what the material *is* and does not itself claim pores or SSS
  — this is a constraint to cite before anyone plans that work, not a correction of the sentence.**
- **Hood / cloak:** `GN_Hood` (open at the front, cutout above the face) + `GN_Cloak`
  (sinusoidal folds, heavy drape to the hem), material `GN_Cloth` (black, roughness 0.85).
- **Jaw deformation:** the mask has an Armature modifier + `head`/`jaw` vertex groups (gradient
  along the mouth line at z ≈ 1.645), so the chin part of the mask moves when the mouth opens.
- **Animation verification:** `GN_Walk` fcurves are live — `thigh.L`: f1 = −0.419 / −24°,
  f11 ≈ 0.007, f21 = +0.331 / +19°, numbers checked.

### 3.2 Current scene — `Art/WIP/GN_Endo_v44.blend`

⚠ **`GN_Endo_v40.blend` is stale** (15.09 04:46; `Research/ARCHITECTURE.md:552` already called
v43 LIVE on 25.09 23:41, and v44 is newer than both). On disk there are **43** `.blend` files
(v1…v44 with gaps, plus `_join` variants v33/v34).

⚠ Exact mtimes and sizes are `UNVERIFIED` in that pass — close with
`Get-Item E:\GNight\Art\WIP\*.blend | Sort-Object LastWriteTime -Descending | Select -First 3`.

Separately: the eye/mouth texture work reached **v45**
(`antag_face_4k_v45eyes.png`, `antag_eye_mask_1024_v45.png`) while the last saved `.blend` is
still **v44**.

⛔ **`Art\GN_Grandpa.blend` DOES NOT EXIST. `GN_Endo_v5.blend` DOES NOT EXIST** (nearest is
`GN_Endo_v5rc1.blend`). Do not cite either as a file.

**Render family, by date (not by number):** `viewport_v7` 14.09 07:21 → `endo_v30_pov/front`
10:52 → `joined_*` 20:21 (first join) → `joined2_*` 21:10 → `joined2_grab_f14_sym` /
`joined2_pov_rest` 21:21 → `jaw_open` / `jaw_whisper` 22:39 → `jaw2_*` 22:43 → `jaw3_*` 22:52
(+crop) → `jaw4_*` 23:01 (+crop) → **`jaw5_closed` / `jaw5_whisper` / `jaw5_open` 23:09,
`jaw5_open_crop` + `jaw5_whisper_crop` 23:10, `jaw5_gameplay` 23:13** — the freshest pair.

> **v7 is the START of that chain, not the end.** The formula "viewport_v7 is the next frame for
> the gate" hung in `AGENTS.md` for twelve days. It is 14.09 07:21; the render family moved far
> past it. **The final visual verdict is owed on `jaw5_*`, not on v7.**

### 3.3 Already imported into UE — this is not a plan

- **14.09 23:04**, `Content/GN_Character/`: `GN_Grandpa.uasset` (77 400 936 B, skeletal mesh),
  `GN_Grandpa_Skeleton`, `GN_Grandpa_PhysicsAsset`, 4 AnimSequences
  (`GN_Grandpa_Anim_GN_Endo_GN_Idle` / `Walk` / `Charge` / `Grab`), 3 materials
  (`GN_Face` / `GN_Metal` / `GN_Cloth`), `antag_face_4k.uasset` (12 448 667 B),
  `antag_eye_mask_4k.uasset`. Blueprint `BP_Threat.uasset` (79 202 B, 25.09 20:01).
  A `GN_Grandpa_v43.uasset` also appeared alongside it — **26.09**, not 27.09
  (6 410 524 B, `Content\GN_Character\`, mtime `26.09.26 01:27`).

> ⛔ **`GN_Grandpa_v43` is UNUSED, and that is the fact that matters.** The date above was cited
> wrong, but the omission was the real defect: nothing ever claimed the newer mesh *ships*.
> **MEASURED by byte scan of `BP_Threat.uasset`: it contains `/Game/GN_Character/GN_Grandpa` and
> zero occurrences of `GN_Grandpa_v43`.** So `BP_Threat` still points at the **14.09** mesh
> (`GN_Grandpa.uasset`, 77 400 936 B), and the two worst visual defects v43 was built to fix — the
> jaw rod bisecting the face, and the mask reading as a flat photo card — **are still on screen.**
> **Both defects shipping is the finding; the file's existence was never the fix.**
- 271k verts, 24 bones, 21 skin groups, 3 slots, 189 cm, import scale 1:1
  (`Research/aaa_detail_execution_plan.md`).

**Old docs claimed the opposite** — that getting Grandpa to export was still pending. It was
already done. See [`known-false-claims.md`](known-false-claims.md).

## 4. ⛔ The PhysicsAsset

**2 bodies** (`pelvis`, `spine_03`, both `KSphylElem`) **on 24 bones** — no head, no arms, no
legs. Cloth has nothing to hang from, limbs do not collide
(`_staging/build/PHYSICS_REBUILD.md:40-46`, §5 for the run order).

**And 11 perfect bodies still would not stop the player:** `CharacterMesh` is `QueryOnly` and
`Pawn` ignores `Pawn`. A collision profile `GN_Endoskeleton` in `Config/` is required — a
**config** change, not an asset change.

## 5. ⛔ The hood cannot drape — cut the seam first

Measured on the face-adjacency graph: the hood sheet has **12 744 faces / 6 372 verts /
0.4066 m² and — 0 boundary edges.** A closed dome has no free rim, so **there is nothing to
hang it from.** It also **shares no vertices with the cloak**: all 840 boundary edges belong to
the cloak (824) and a 14-triangle orphan (16).

> ⚠ **`HOOD_FIX.md` read the same 0 boundary edges as good news** — "it proved the apex was not
> a hole." **Both readings are correct and they are in conflict.** The geometry has to change
> before `chaos_cloth_setup_spec` (which assumes a hanging sheet) can mean anything.

> ⛔ **UPGRADED 2026-10-03 — the blend-mode line is not "an open task", it is STRUCTURALLY
> IMPOSSIBLE until the geometry changes.** The previous wording — *"`GN_Cloth` is still
> `BLEND_Opaque` and must become `BLEND_Masked` + Two Sided"* — understated it, because it reads
> as a two-value edit anyone could make in ten minutes.
>
> **The Masked tatter pass needs 2 bakes over 14 hole rims.** **Zero hole rims exist.** A blend
> mode cannot conjure a cut edge: flip `BLEND_Opaque` → `BLEND_Masked` today and you get **no
> tatter at all**, i.e. the flip yields nothing. Byte scan of `GN_Cloth.uasset` confirms the
> starting state: `BLEND_Opaque` with shading model `MSM_Cloth`.
>
> **So the dependency order is: geometry (cut the seam, §5) → then blend mode.** The blend-mode
> edit is the *last* step of a job that has not started, not the whole of it.

### 5.1 ⛔ `GN_Cloth.uasset` is a MATERIAL, and there are zero cloth assets

**Confirmed on disk 2026-09-30.** `GN_Cloth.uasset` is **13 797 B** and sits beside four
textures it obviously owns — `T_GNCloth_BaseColor` (1 576 057 B), `T_GNCloth_Normal`
(3 240 473 B), `T_GNCloth_ORM` (3 004 673 B), `T_GNCloth_BaseColor_Dark` (1 066 182 B). That
file set is a **material and its maps.** A `ChaosClothAsset` / `ClothingAsset` would not ship
with its own four 1–3 MB textures under the same stem.

**There is no cloth simulation asset in this project at all.** So every line above that reads
"the cloak must drape", "the cape is a cloth sim", or "`chaos_cloth_setup_spec` assumes a
hanging sheet" is a plan against a **non-existent asset**, not a defect in an existing one.
**The cloth lane starts from nothing.**

### 5.1a ⛔ Chaos Cloth is NOT STARTED — any wording implying partial progress is RETRACTED

The single most repeated overstatement in this file's history was "the cloth is partly wired".
**It is not.** Four measurements, all 2026-10-03:

| Claim | Measured |
|---|---|
| "Cloth assets exist" | **No `UChaosClothAsset` exists anywhere.** A name sweep of `Content\` returns **5** files matching `Cloth`/`Clothing`/`Chaos` — `GN_Cloth.uasset` plus its **four** `T_GNCloth_*` textures. Four textures and one material, zero sim assets |
| "`GN_Cloth.uasset` is a cloth asset" | It is a **`UMaterial`** (13 797 B), byte-scanned: `BLEND_Opaque` / `MSM_Cloth`, and it carries a `T_GNCloth_Normal` map. §5.1's 30.09 finding stands |
| "The cloth lane is staged" | `_staging\build\GNCloth*` — `GNClothAssetTests.cpp`, `GNClothCollectionAuthor.cpp/.h`, `GNClothGateTick.cpp` — is **uncompiled and untracked** (`git status` reports all four as `??`), with **7 documented blockers** |
| "The hood/cloak cloth sim is half-delivered" | The authored geometry is a **CLOAK only. There is no hood geometry to simulate.** §5's 12 744-face dome has **0 boundary edges** — it is a closed shell with nothing to hang |

**Outcome #9's "hood/cloak" is therefore half-delivered at best, and "delivered" for the hood is
not reachable from the current geometry at all.**

### 5.2 ⛔ The sim mesh is a quarter pinned, and the exporter writes no vertex colours

Two measurements that decide whether the sim is even runnable, both 2026-09-30:

- **The cloak sim mesh is 26.7 % pinned — 2 757 of 10 330 vertices.** Just over a quarter. A
  cloth sim that is pinned across a quarter of its surface is pinned enough to be a shell, not
  enough to hang from; the free 73 % will still pass through the pinned quarter.
- **`obj_text` writes no vertex colours at all.** Chaos Cloth imports pin weights from **vertex
  colour R** (`GNAttribute...VertexColor.R`, the UE convention). With no `v` components in the
  OBJ, **the export step cannot have written a single pin weight.** This is upstream of every
  number in §5 and §5.1.

**Read the two together: the pinning is not merely incomplete, it is very likely absent from
the file and the 2 757 figure is coming from something else — re-measure before tuning it.**
Fix the exporter to emit vertex colours *first*; a pin-weight pass over a file with no channel
to write into is a no-op that will look like a success.

> **`PythonScriptPlugin` and `ChaosClothAsset` are already mounted — transitively.**
> `ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin` is a non-optional chain, so a
> grep of the `.uproject` text cannot see it; it mounts at `log:203` and its modules load at
> `log:424` and `log:1802`. `ChaosClothAsset` arrives via `MovieRenderPipeline`. **The only
> genuinely absent plugin is `ChaosClothAssetDataflowNodes`** (and `MeshResizing` with it).
> The "exit 3" that proved otherwise was a bug in our own check, which asked the `.uproject`
> instead of the engine. `_staging/build/UPROJECT_PATCH.md`.

## 6. ⛔ Animation in PIE — the diagnosis is inverted

> **The single most valuable finding: PIE has never run on this machine.** Across **all 12
> `.log` files**, a 6-marker sweep (`PIE:`, `PlayInEditor`, `LogPlayLevel`,
> `RunUnderOneProcess`, `bIsRunningPIE`, `PIEInstance`) returns **hits = 0** — including the
> 17-hour session and the current one. Every claim of the form "it fails in PIE" is really a
> **never-PIE** observation. `Research/threat_anim_diagnosis_2026-09-28.md` §2.
>
> ⛔ **RETRACTED 2026-09-30 — this finding is dead.** PIE has run, repeatedly and successfully:
> 28.09 10:22 (7 PIE markers, `UEDPIE_0_L_ParkNight`, a full six-hour night to
> `event=OnNightSurvived` at 360.214 s) and again 29.09 12:58 (`night_hours=6.006
> elapsed_s=360.330`). The 12-log sweep was accurate about **the logs it scanned** and wrong
> about the world. It is kept above because the *method* note matters: a sweep of a sample of
> logs is a claim about the sample. `known-false-claims.md` §12, §31.

What the 28.09 pass settled, and what it refuted:

| Claim | Verdict |
|---|---|
| One root cause identified | **NO — and it cannot be, from a read-only pass** |
| `BlueprintAssignable` is the cause | **REFUTED**, and the declaration is now quoted |
| `IsAlreadyBound` (`:304-307`) a live suspect | **REFUTED on mechanism** — it gates a *perception* delegate, not anim |
| `bLooping=false` still freezing Charge | **STALE — already `true`** at `GNThreat.cpp:538` |
| The Grab hide racing the sequence | C++ ordering already fixed; residual hide is a BP task |
| Is the C++ anim path correct? | **Yes, and the log proves it** |

**And the field everyone reaches for is a dead measurement:**
`AnimationData.AnimToPlay` **returns `None` both when the animation is broken and when it is
working** in UE 5.8 — the value lives on the `SingleNodeInstance`, and
`USkeletalMeshComponent::SetAnimation()` writes it there. **Never cite `animToPlay` as
evidence of anything.** Any future diagnosis that trusts that field is reading noise.

⚠ 🚨 **`NightWithGrandpa.log:4215-4217` cannot be cited — it does not exist as a reachable
range** (that log was 3646 lines on 29.09; it has never reached 4215), and `live='None'`
appears in **0 of the 13** logs in `Saved\Logs\`. That claim, and the "it came from a harness
probe" reading built on it, are **`UNVERIFIED`**. **The real, citable animation evidence is
`NightWithGrandpa_2.log:3304`** — `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle'
looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'` — the only `threat anim
play` line in the retained set, and its `live=` **is** populated.

**Consequence for the plan:** the highest-value next action is not a code change. It is **one
PIE session** with the already-built instrumentation live. The runtime-only suspects the
earlier briefs listed (`IsValid` on a component, `HasActorBegendPlay`, CDO-vs-instance,
editor-only delegate binding) remain **legitimate hypotheses that cannot be evaluated from what
is on disk**, because the code path they would break has never executed in a recorded session.
