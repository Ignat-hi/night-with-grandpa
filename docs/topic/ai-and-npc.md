# AI and NPC

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`build-and-toolchain.md`](build-and-toolchain.md)

## 1. `GNThreat` — the state machine

`Source/GrandpaNight/GNThreat.cpp`. States:
`Wander → Stalk → Charge → Attack / Retreat`. Hearing runs on **AI Perception**.

**Capsule:** `GNThreat.cpp:44` `InitCapsuleSize(44.0f, 96.0f)` → **radius 44, height 192**.
Player capsule: `GNCharacter.cpp:42` `InitCapsuleSize(34.0f, 82.0f)` → **34 / 164**.

Two closed defects in this class, both the same shape as a wider project pattern:
- `IsAlreadyBound` guard, `GNThreat.cpp:51-57` — closes the 15.09 `Ensure` crash
  (`ScriptDelegates.h:1551`). **Compiled 25.09, never verified in PIE.**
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

### 2.4 What is still `UNVERIFIED`

⚠ **That any agent value is currently correct in the running build.** The earlier "fix" was
reported as applied with 35/190, but no log line or file records it, and the readable `.umap`
still shows nothing serialised — consistent with §2.3, where such a write would have been
discarded anyway. Nothing is authored in `NavigationSystemV1 > SupportedAgents` yet.
This is `BUILD_REPORT.md` §0.13.9 item 4.

### 2.5 Four further navmesh defects, all open, none of them this one

From `NAV_VALIDATION.md` §11, all measured, all unfixed:
1. The **tower's** `NavMeshBoundsVolume` is short the yard by **400 cm in X**.
2. The **house's** volume tops out at **z 700** against a **900 cm** stairwell — so the
   **corridor spine, the level's backbone, is outside the navmesh entirely**, and every internal
   `TargetPoint` hangs in empty space. **This is the worst of the four.**
3. Six `NavLinkProxy` are **60 cm wide against a 70 cm agent**, so `bEnabled` is a no-op for
   everyone.
4. Those same links are registered at r35/h190 when they exist **only for Grandpa**, who is
   r44/h192.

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
  A `GN_Grandpa_v43.uasset` also appeared on 27.09 alongside it.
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

Also open: `GN_Cloth` is still `BLEND_Opaque` and must become `BLEND_Masked` + Two Sided.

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
