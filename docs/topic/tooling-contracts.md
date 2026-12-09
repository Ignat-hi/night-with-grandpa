# Tooling and MCP contracts

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved where it still resolves; superseded
> claims are preserved as retractions, not as silence.
> **Truth pass 2026-12-09 (lane `docs-topic-tooling`): re-verified against UE 5.9 at
> `E:\fortnite\UE_5.9`.** Every engine pointer below was re-read in this session; 5.8-era
> observations are kept as history and stamped as such. Contract list of record:
> `AGENTS.md` §2.5. UE 5.9 engine-pointer set: `docs/ROADMAP.md` §3.1 and §6.3, re-derived in
> `_staging/roadmap/v_59.md`. Lane receipt:
> `_staging/roadmap/w19_docs_topic_tooling_receipt.md`.
> Related: [`build-and-toolchain.md`](build-and-toolchain.md) · [`known-false-claims.md`](known-false-claims.md)

## 1. The five MCP tool contracts

> ⚠ **Status 2026-12-09: 5.8-era observations, carried forward in `AGENTS.md` §2.5, NOT
> re-measured on 5.9.** UE 5.9 replaced the Python toolset layer that defined these calls.
> The 5.8 file `Engine/Plugins/Experimental/Toolsets/EditorToolset/Content/Python/editor_toolset/toolsets/actor.py`
> **does not exist** in the 5.9 tree; its `Content/Python/editor_toolset/toolsets/` holds only
> `blueprint.py`, `blueprint_diff.py`, `blueprint_dsl.py`, `blueprint_node.py` and
> `python_scripting.py` (directory listing, 2026-12-09). The 5.9 plugin ships **C++ toolsets**
> instead — `.../EditorToolset/Source/EditorToolset/Private/ActorToolset.{h,cpp}`,
> `ObjectToolset`, `EditorAppToolset`, `LevelToolset`, and others — and the engine ships
> `Engine/Plugins/Experimental/ModelContextProtocol`. **Re-probe tool names and schemas on 5.9
> before scripting against them.** The five below remain the checklist because each failure
> mode was measured once and a schema re-probe is cheap.
>
> The 5.8 dispatch evidence was a set of ~40 line numbers in `NightWithGrandpa.log`, a log
> that rotates on every editor launch and no longer holds them (`AGENTS.md` §2.4). They are
> compressed here rather than kept as unverifiable pointers.

| # | Contract | Why it costs hours |
|---|---|---|
| **1** | **`set_properties`: `values` is a JSON *string*, not an object — and the call is all-or-nothing** | A dict is accepted-shaped and silently ignored, or throws far from the call site. The failure reads as "the property did not change", which is **indistinguishable from a read-only property**. A partial batch does not partially apply — it is accepted whole or refused whole, so one bad entry silently takes down the other 26. (*5.8 MCP observation; the old `BUILD_REPORT.md §0.13.4` citation no longer resolves — 0 matches, 2026-12-09.*) |
| **2** | **Array arguments are mangled on direct tool calls; the programmatic toolset is required** | The 5.8 log showed **every** MCP dispatch going through `editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script`, with **zero direct `ActorTools.*` / `ObjectTools.*` dispatches**. Use the toolset; do not fight the marshalling. (*5.8 observation; on 5.9 the whole toolset layer is C++ — re-probe.*) |
| **3** | **`CaptureViewport` requires all six `annotations` keys** | A partial object fails the schema, and **the returned image is a *different frame* than the one you asked for.** `Research/GAMEPLAY_LOOP.md:895` — *"**requires** both `captureTransform` **and** `annotations`; zero the annotations for a clean frame; parse `content[0].text` as JSON → `returnValue.image.data`"*. (Verified pointer 2026-12-09; the call is `EditorAppToolset.CaptureViewport` in 5.8/5.9 naming.) |
| **4** | **Light properties live on the COMPONENT, not the actor** | `DirectionalLight_0` has no `Intensity`; `DirectionalLightComponent_0` does. The 5.8 log showed actor-level reads failing on three `StaticMeshActor` components for exactly this class of property, and the MCP honestly reporting `ForwardShadingPriority` as unreadable **on the actor**. |
| **5** | **Both levels' `PostProcessVolume` are `bUnbound`, so brush size is irrelevant** | The instinct is to resize the brush; the flag makes the volume apply everywhere and the size is a red herring. The 5.8 live check recorded `bUnbound = true, bEnabled = true` in PIE. **Touching the brush changes nothing and looks like it did.** |

> **`get_properties` is the same contract as `set_properties` in both directions:** it returns a
> **JSON string, not a dict**, and it is **all-or-nothing per call**. A caller that treats the
> return as a mapping either raises far from the call site or silently reads `None` for every
> field — which then looks like "the property is unset", a different and equally wrong
> conclusion. **Parse it; do not index it.** (*5.8-era; not re-measured on 5.9.*)

## 2. Two contracts that behave differently

### 2.1 ⛔ `set_actor_transform` — the "omitted fields are IDENTITY" rule is REFUTED; the parameter was `xform`

**The old rule is retracted in full. Do not cite it, and do not explain the 27-actor incident
with it.**

The refutation is `Research/standing_rule_corrections_2026-10-07.md` §1 (re-read 2026-12-09),
from the 5.8 tree, on three independent legs:

- the 5.8 signature had **no per-component parameters** to omit:
  `def set_actor_transform(actor, xform, worldspace=True)` (`actor.py:122-123`, 5.8);
- every argument is pre-seeded from the **declared C++ default** before Python fills it
  (`PyGenUtil::ApplyParamDefaults`; 5.8 call site `PyWrapperStruct.cpp:476`, **5.9 `:641`**),
  and `MakeTransform`'s `Scale` defaults to `FVector(1,1,1)` (`KismetMathLibrary.h:3945` in 5.9);
- it is Epic's plugin, not project code, so no project-side default can be the cause either.

**What actually happened in 5.9 is stronger than a refutation — the current API documents the
opposite semantics.** `UActorToolset::SetActorTransform` (`ActorToolset.h:85-98`) is:

```cpp
UFUNCTION(meta = (AICallable, AIAccessMode = "Write"), Category = "ActorToolset")
static void SetActorTransform(
    AActor* Actor, TOptional<FVector> Translation, TOptional<FRotator> Rotation, TOptional<FVector> Scale,
    bool bWorldSpace = true);
```

and its own comment reads *"Updates the position, rotation, and/or scale of an actor. Anything
not provided keeps its current value."* The implementation reads the current transform first,
then replaces only the fields that are set (`ActorToolset.cpp:143-161` `WithOverrides`,
`:164-181`). **On 5.9, an omitted field is a merge, by design.**

> ⛔ **RETRACTED 2026-12-10 — the "27 factory actors zeroed" story has no primary evidence, and
> its earliest written form says the opposite of "zeroed".** This supersedes both the original
> §2.1 text and the interim "`UNEXPLAINED` / MCP/resource layer is the remaining candidate" line
> that stood here; the old wording is kept as history:
>
> > The tool does not merge: a field you leave out is **not** "leave it alone", it is **"set it
> > to identity"** — location (0,0,0), rotation 0, scale 1.
> >
> > **A scale-only call therefore silently zeroed 27 factory actors' locations and rotations.**
> > The call returned success. Nothing in the log said otherwise.
>
> **The first record says "scale 1", and it was `UNVERIFIED` at birth.** The earliest written
> form is commit `2857d31` (2026-09-28 03:36:49 +0500), `BUILD_REPORT.md` §0.13.2 — at
> `:1080-1086` **in that commit's blob** — and it reads **"27 factory actors set to scale 1"**
> (with "19 park actors set to scale 100"), explicitly marked `UNVERIFIED` because every MCP
> call of that session went through `ProgrammaticToolset.execute_tool_script`, whose arguments
> are never written to the log. Scale **1** is this project's own correct factory value, so as
> written the sentence describes the rule being *applied*, not violated. **"Zeroed" and its
> mechanism entered six hours later in `b010e56`** (09:23:34 the same day), and the two texts
> contradict each other about *which* field was affected — this file said **locations and
> rotations**, `AGENTS.md` implied **scale**. Under the definition the same sentence gives, that
> is fatal: *identity* is location `(0,0,0)`, rotation `0`, **scale `1`** — scale's identity is
> **1**, never 0. A scale-only call that "set identity" would therefore have written scale
> **1**, which is exactly what the birth record reports — not a zero.
>
> **Nothing is left to explain: there is zero evidence that any zeroing happened.** The
> corpus-wide scale-zero search returns **0 hits** (controls: **19** and **47**); no census of
> the 27 actors exists; no log from the incident day survives, and one that had would carry no
> MCP arguments. **Disposition: `UNEXPLAINED` is retired in favour of "no evidence of an
> incident" — do not supply a cause, and do not revive the MCP/resource-layer candidate, which
> was invented rather than measured.** Full derivation:
> `Research/investigate_27_actor_zeroing_2026-10-07.md` §0-§3, §5-§6; the standing retraction
> block is `docs/topic/known-false-claims.md:109-133`; commit `a2c685c` (2026-10-08 08:44:19).
> ⚠ **Pointer drift:** at current HEAD `BUILD_REPORT.md:1081` is v43 physics-asset text, not
> this claim. The anchor is the commit blob `2857d31:BUILD_REPORT.md` §0.13.2, not a live line.
>
> **What survives unchanged:** `set_actor_transform` is **refuted as the cause** (the 5.8
> signature `(actor, xform, worldspace)` has no per-component field to omit), and the
> operational rule **"always send the complete transform"** is still sound. Its engine-confirmed
> form is about an omitted **argument**, not an omitted transform field: an argument is
> pre-seeded from the **declared C++ default** (`PyWrapperStruct.cpp:641`; `ApplyParamDefaults`
> at `PyGenUtil.cpp:1514-1523` seeds only parameters whose `ParamDefaultValue.IsSet()`), and
> `SetActorScale3D(FVector NewScale3D)` has **no C++ default** (`Actor.h:1706`) — it cannot be
> omitted at all, let alone silently become zero.

**The part that survives — and its version boundary:**

- **5.8:** the Python parameter was **`xform`, not `transform`**. A call using `transform`
  failed outright. This is why the diagnostic light never moved and a blown-white blob was
  mis-read as "the face" (`Research/CLAIMS_LEDGER.md:1319-1322`, re-read 2026-12-09).
- **5.9:** the Python `actor.py` toolset is **gone** (see §1), and the C++ tool has no `xform`
  parameter — it takes separate `Translation` / `Rotation` / `Scale` optionals. Any project
  script that still calls the 5.8 Python name targets an API that no longer ships; expect an
  attribute error, not a silent no-op. **Whether the installed `unreal` MCP server exposes its
  own `set_actor_transform` was not probed in this lane** (`UNVERIFIED`; the server was not
  reachable during this pass).
- **Operational rule that survives unchanged:** keep sending the complete transform. It is
  correct hygiene — note the honest reason is hygiene, **not** the refuted omission semantics.

### 2.2 ⛔ Actor paths must use the world's real outer name, or you get `null` — not an error

Reading `/Game/GrandpaNight/Maps/L_ParkNight.PersistentLevel.StaticMeshActor_8` returned, **for
every actor in the level**, `Не удалось найти объект 'Object /Game/GrandpaNight/Maps/
L_ParkNight.PersistentLevel'` followed by `… is not valid Actor for property 'actor'` —
~60 consecutive failures in the 5.8 log, including `RecastNavMesh-Default`,
`NavMeshBoundsVolume_0`, `PlayerStart_0` and every `StaticMeshActor_0..39`. **The tool returns
`null`, not an error.** (*5.8 editor-MCP observation; not re-measured on 5.9. The general
contract — resolve the outer name, and treat null as failure — stands.*)

The form that works is the PIE one recorded in `BUILD_REPORT.md` §0.9:
`…UEDPIE_0_L_ParkNight…GNCharacter_0`.

> **A batch that "succeeds" with nulls is not a batch that worked.** If you are about to write 19
> or 27 actor transforms through this path, check the return value of the **first** call before
> letting the batch run.

## 3. Capture correctness — the exposure trap

`CaptureViewport` renders **one instantaneous frame**. `r.DefaultFeature.AutoExposure` is ON and
both `PostProcessVolume_0`s override nothing tonal, so the eye has not converged and the frame
reflects the eye's history, not the scene.

**Any brightness or "is it too dark" judgement requires: hold the camera still → let the editor
tick (sleep ≥10 s, or take 3+ successive captures) → use the LAST capture → only then read.**
Cheap programmatic settle check: capture the same pose three times and compare byte sizes; if
they differ materially, exposure is still moving.

This is what invalidates the "park sky is 86.7-89% pure black" and "factory ~95% black" figures.
Full table and A/B: [`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](../../Research/CAPTURE_EXPOSURE_ARTIFACT.md)
(re-verified 2026-12-09: the rule is at `:46-56`, the measured A/B at `:19-35`).

**Second capture rule:** `CaptureViewport` returns the **editor** level viewport — an axis gizmo
is visible in its output — so it **can never show UMG**. Evidence about gameplay must come from
`CaptureEditorImage` with the Message Log window closed, because the log reopens on the material
warnings and covers the lower viewport. Two "no subtitle" readings were capture framing, not
code; the `[GNSubtitle] line bound: bound=1 chars=25` log line is what actually settled it.
(*5.8-era observation.*)

## 4. Parameter-name traps found the same way

The same class of error, three times, and each produced fake evidence:

- **`set_actor_transform` — the 5.8 parameter was `xform`, not `transform`.** Full history and
  the 5.9 replacement API are in §2.1. Do not restore the refuted "omitted fields" explanation.
- **`AssetTools.get_dependencies` — the parameter is `asset_path`, not `assetPath`.** (*5.8-era
  editor-MCP observation; not re-probed on 5.9 — `UNVERIFIED`.*)
- **Sketchfab API — the fields are `isDownloadable` / `isProtected` / `price` / `source` /
  `pbrType`**, not `downloadable` / `isFree`. A first probe with the wrong names returned
  nothing, which reads as "no such asset". Re-verified 2026-12-09 in
  [`levels-and-art.md`](levels-and-art.md) `:319-322`. See §5.4 there.

**General rule: a tool call that returns an empty result has more often been called with the
wrong parameter name than asked a question the data cannot answer.** Check the name before
concluding anything from the silence.

## 5. Two wrong-camera readings that cost real time

Re-read 2026-12-09 from `Research/CLAIMS_LEDGER.md:1313-1319`:

- **Look-at yaw computed backwards.** `yaw = atan2(dx, dy)` is used; UE is
  `yaw = atan2(dy, dx)` (yaw 0 = +X). For about six captures the camera was aimed *away* from
  Grandpa and the frames were near-black (mean luminance 3.5–4.0). Twice the operator told
  themselves "he's too dark" when in fact **he was not in the shot at all.** Fixed with an
  explicit `SetCameraTransform` + `GetCameraTransform` read-back and a correct look-at helper.
- **Lesson, generalised: a dark frame is not evidence of a dark object.** Combined with §3, the
  rule is: *an odd capture is a camera bug until proven otherwise, and a brightness reading is
  meaningless until exposure has settled.*

## 6. Blender sandbox

`execute_blender_code` blocks `os`, `subprocess`, `open()`. Scripts are **bpy / bmesh /
mathutils / math / json only**. Generate meshes with primitives positioned by bone coordinates
(`pts(bone)` → head/tail_local) rather than by file IO.

> ⚠ **One Blender 5.2 gotcha worth keeping:** `key()` must apply the pose **before**
> `keyframe_insert` — otherwise every fcurve comes out zero (slotted actions). This cost a pass.

Server: `127.0.0.1:9876`, registered as `blend-ai`. See
[`build-and-toolchain.md`](build-and-toolchain.md) §5 and
[`ai-and-npc.md`](ai-and-npc.md) §3.

*Status 2026-12-09: sandbox rules not re-probed in this lane; re-check them against the current
Blender/MCP build before relying on the blocklist.*

## 7. The VLM gate — retired as a gate, still available as a tool

**Since 2026-09-25 the orchestrator judges renders with native vision via `read`.**
`ask-eyes.ps1` / `llama-server` are no longer the mandatory image gate. The owner's rule *"use
eyes after every iteration"* is stronger than and above any stand — it is satisfied by native
vision, and a render must **not** be wrapped in a third-party VLM just to "pass the gate": the
gate is now the orchestrator.

**Before any render goes on trial: `view_selected` + MATERIAL shading.** This rule did **not**
expire with the gate — the first qwen3-vl look at `viewport_v5` returned garbage because it was
an unframed viewport, not because the scene was bad.

Setup, launch command, VRAM policy and the Ollama limitation are in
[`build-and-toolchain.md`](build-and-toolchain.md) §5.

## 8. Agent coordination — see `AGENTS.md` §2.1

The **10-agents-per-wave** rule, single-owner file paths, the single editor lane, the
build-green gate, and the no-abandoned-lane rule are all in `AGENTS.md` §2.1. They belong at the
top because they govern every wave, not because they are a tooling detail. (The rule was
**8 agents** when this file was written; `AGENTS.md` §2.1 was revised to **10 in one wave, with
the main thread as orchestrator** on 2026-09-29. This file said 8 until the 2026-12-09 pass.)

**The failure they exist to prevent, recorded so it is not repeated:** two agents concurrently
edited `GNCharacter.*` and `GrandpaNightGameMode.*`; and a PowerShell batch edit collapsed a
nested array and destroyed two test files. **Ownership is not ceremony — it is the whole rule.**

## 9. `unreal` Python contracts that silently lie

These are the Python-API traps the project has measured. Each row states its evidence status;
**carried** means the pointer is in `AGENTS.md` §2.5 and was not re-opened in the 2026-12-09
pass.

| Contract | Status / evidence |
|---|---|
| **`project_point_to_navigation(query_extent=…)` defaults to `(0,0,0)`, and a zero extent matches nothing** — "matches nothing" and "nothing is there" are the same sentence. Pass an explicit extent | Carried (`AGENTS.md` §3 trap 6; `_staging/homecol_final2.json:5`). Measured 2026-10-01 |
| **`find_actors(name=…)` filters on LABEL, not actor name** — it reported "PlayerStart count 0" for a level with two. Any actor count that will justify a level edit must come from a full census with the actor's own name enumerated | **Verified 2026-12-09**: `_staging/commit_msg_three_levels.txt:59-63` |
| **`line_trace_single` returns `null` at 0/5 points in the park**, whose navmesh is 441/441 and whose floor is at z=20. `impact_normal.z` is unverifiable through it | Carried (`_staging/homecol_truth.json`) |
| **`find_path_to_location_synchronously` links 0/840 grid-adjacent pairs in the park**, where adjacency is 840/840. **Any island count derived from it is an artefact** (this is what `ISLANDS=418` was) | Carried (`_staging/homecol_close.py:31-36`) |
| **`get_simple_collision_count` and `get_convex_collision_count` contradict each other**, and a deliberately collision-free mesh reports `convex=1`. Neither is evidence; use Recast's own bake | Carried (`_staging/homecol_apply.json`) |
| **`get_can_ever_affect_navigation` does not exist in 5.8 Python** — all 19 Home meshes raised `'StaticMeshComponent' object has no attribute …`. Not re-checked on 5.9 | Carried; 5.8 measurement |
| **`unreal.StaticMesh` has no `bounds` via `get_editor_property`; `get_bounds()` returns one `BoxSphereBounds`, not a 2-tuple. And a bare `except: return None` turns a crash into a silent "bounds unreadable"** | Carried (`AGENTS.md` §2.5) |
| **`AssetTools.create_asset` wants a factory INSTANCE, not the class** — passing `unreal.MaterialFactoryNew` raises `Cannot nativize ... as 'Factory' (ObjectProperty)`; `unreal.MaterialFactoryNew()` works | **Verified 2026-12-09** in the current script: `_staging/build/ingest_level_materials.py:2537-2540` (the old `:1846-1849` pointer has moved with the file) |
| **ambientCG zip members are named `<Set>_1K-JPG_<Map>.jpg` — the separator before the resolution block is an UNDERSCORE.** `-1K-JPG_` finds 0 of 5 in `Asphalt002_1K-JPG.zip`; `_1K-JPG_` finds all 5 | **Verified 2026-12-09**: `_staging/build/art_pass_home_v2.py:125-131` |
| **`TextureSampleParameter2D`'s coordinate input is `UVs` in 5.8, not `Coordinates`** — `in='Coordinates'` returns `False`, `in='UVs'` returns `True`. ⛔ **The script itself calls this the "MEASURED 5.8 spelling"; it is NOT re-checked on 5.9 — probe the pin names once per session and print them** | Verified as 5.8-measured: `ingest_level_materials.py:1929-1932`, `:2257` |
| **`connect_material_expressions` returns a bare `False` on a pin-name miss, with no diagnostic** — it never says which names it looked for. That silence blocked 14 PBR materials and reads exactly like "the build did not apply" | Carried (`AGENTS.md` §2.5; `ingest_level_materials.py:1227`, `:1293` at the time of measurement) |

## 10. UE 5.9 engine deltas that change tooling behaviour

Re-read 2026-12-09 under `E:\fortnite\UE_5.9`; cross-checked against
`_staging/roadmap/v_59.md` (2026-12-07). These are the facts a lane is most likely to
re-derive wrongly.

### 10.1 Chaos Cloth — no `bShouldTick`; the gates are CVars

- ⛔ **`bShouldTick` does not exist in UE 5.9 Chaos Cloth.** Re-measured 2026-12-09:
  **0 hits** across `Engine/Plugins/ChaosClothAsset`, with a control that must return > 0 —
  `bSimulationDataCheckFinite` gives **5 hits** in the same tree. (The project has a long
  history of phantom zeros from wrong paths; this zero is controlled.)
- **The tick gate is the CVar `p.ClothPhysics`**, default `1`:
  `Engine/Source/Runtime/Engine/Private/SkeletalMeshComponentPhysics.cpp:59`
  `TAutoConsoleVariable<int32> CVarEnableClothPhysics(TEXT("p.ClothPhysics"), 1, …)`.
  A related gate on the same page: `p.ClothPhysics.LODThreshold` default `-1` at `:60`.
- **The finite-check guard is `bSimulationDataCheckFinite`**, default `true`:
  `Engine/Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine/Private/ChaosClothAsset/ClothSimulationProxy.cpp:55-56`
  (`p.ChaosClothAsset.SimulationDataCheckFinite`). **Off ⇒ silent**: the warning
  (`:1005`) *and* the `ensure` (`:1006`) both sit inside `if (bSimulationDataCheckFinite)`
  (`:1003-1011`). The transform-only `else` arm (`:994-1001`) performs no check and emits no
  log. There is no "quiet but still asserting" state.
- **`NumSubsteps` is a solver property key, not a Project Settings field.** It is written
  through the facade at
  `Engine/Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine/Private/ChaosClothAsset/ClothAssetSKMClothingSimulation.cpp:276`
  (`SolverPropertyFacade->SetValue(FClothingSimulationSolver::NumSubstepsName, NumSubsteps)`)
  and populated by a Dataflow node at
  `Engine/Plugins/ChaosClothAssetDataflowNodes/Source/ChaosClothAssetDataflowNodes/Private/ChaosClothAsset/SimulationSolverConfigNode.cpp:23`.

### 10.2 Physics assets — the 5.9 Python write channel is dead

- `UPhysicsAsset::SkeletalBodySetups` is **`UPROPERTY(instanced)` with no specifier**:
  `Engine/Source/Runtime/Engine/Classes/PhysicsEngine/PhysicsAsset.h:212-213`.
  `ConstraintSetup` has the same shape at `:219-220`.
- `IsScriptExposedProperty` requires `CPF_BlueprintVisible | CPF_BlueprintAssignable` **or**
  Python metadata (`Engine/Plugins/Experimental/PythonScriptPlugin/Source/PythonScriptPlugin/Private/PyGenUtil.cpp:2083-2087`,
  re-read 2026-12-09). An `instanced`-only property has neither, so **`get_editor_property`
  cannot see the array**.
- Measured, not inferred: the editor run aborted at rc=4 before saving, with
  `[rebuild_physics_v2] ABORT post-create read failed: skeletal_body_setups unreadable`
  (`_staging/roadmap/editor_wave_receipt.md:356-371`); diagnosis at `:378-389`. **Nothing was
  written** — target asset absent, live assets byte-identical to backups.
- Consequence: the 5.8 plain-attribute write route is **not available on a 5.9-created asset**.
  Do not rewrite the importer by guesswork; the warranted next step is a read-only probe, and
  the C++ fallback (`Source/GrandpaNight/GNPhysicsAssetLibrary.{h,cpp}`, working tree,
  uncompiled) exists for that reason.

### 10.3 Python struct keyword contracts — Rotator and Transform

Same mechanism in both: a `USTRUCT` with a native make function short-circuits the generic
reflection-order path in Python.

- **`unreal.Rotator` positional order is `(roll, pitch, yaw)`**, even though the reflected
  `UPROPERTY` order is `Pitch, Yaw, Roll`
  (`Engine/Source/Runtime/CoreUObject/Public/UObject/NoExportTypes.h:851` USTRUCT,
  `:855-864` fields in 5.9). The reason is the meta tag on `:851`
  (`HasNativeMake="/Script/Engine.KismetMathLibrary.MakeRotator"`) plus the short-circuit in
  `PyWrapperStruct.cpp:471-474` (re-read 2026-12-09). `MakeRotator`'s own parameter order is
  `(Roll, Pitch, Yaw)`.
- **`unreal.Transform` keywords are `location` / `rotation` / `scale` — NOT
  `translation` / `scale3d`.** The reflected fields really are `Translation` / `Scale3D`
  (`NoExportTypes.h:2145` / `:2149` in 5.9), but `:2136` carries
  `HasNativeMake="/Script/Engine.KismetMathLibrary.MakeTransform"`, and `MakeTransform`'s
  parameters are `Location` / `Rotation` / `Scale`, with `Scale = FVector(1,1,1)`
  (`KismetMathLibrary.h:3945`).
- **Keywords are accepted and are the safe form**:
  `PyGenUtil::ParseMethodParameters` at `PyGenUtil.cpp:1525`, the favor-keywords loop at
  `:1541`, and the invalid-keyword raise at `:1597` (all re-read 2026-12-09).
- ⛔ **Do not "fix" call sites by transposing to `(pitch, yaw, roll)`.** Those call sites are
  currently correct; transposing swaps one real bug for another. The keyword form removes the
  ambiguity entirely.

### 10.4 `EncroachingBlockingGeometry` pointers (5.8 → 5.9)

The function is **`UWorld::`, not `AActor::`**. 5.9 pointers, re-read 2026-12-09:

| Claim | 5.8 pointer | 5.9 pointer |
|---|---|---|
| declaration | `World.h:3942` | **`World.h:3943`** (doc comment `:3942`) |
| implementation | `LevelActor.cpp:1443` | **`LevelActor.cpp:1462`** |
| pawn's own object channel | `LevelActor.cpp:1271` | **`LevelActor.cpp:1290`** (inside helper at `:1282`) |
| `p.EncroachEpsilon` = 0.15 cm | `LevelActor.cpp:37-42` | **`LevelActor.cpp:37-42`** (unchanged) |
| `pawn_fits=0` demotes, never rejects | `GameModeBase.cpp:1116-1123` | **`GameModeBase.cpp:1116-1123`** (unchanged) |

Consequences that matter to any tool/level lane: the trace runs on the pawn's **own** object
channel (`:1290`) and shrinks the shape by 0.15 cm before the test (`:37-42`); it is
**blocking-only** (verified on 5.8; the 5.9 code path is the same helper family). And a lone
`pawn_fits=0` **cannot explain a fallback spawn** — it only moves the start into
`OccupiedStartPoints`, from which the selection still draws.

## 11. The stale-UHT cascade — clangd diagnostics are not compile truth after a header edit

**This is the contract every lane must know before "fixing" a red squiggle.**

UHT bakes **header line numbers into generated macro IDs**. In this project, the 5.9 generated
header carries:

```
Intermediate/Build/Win64/UnrealEditor/Inc/GrandpaNight/UHT/GNCharacter.generated.h
  :109  #define FID_GNight_Source_GrandpaNight_Character_GNCharacter_h_122_PROLOG
  :110  #define FID_GNight_Source_GrandpaNight_Character_GNCharacter_h_125_GENERATED_BODY
  :113-116  FID_..._h_125_RPC_WRAPPERS_NO_PURE_DECLS / CALLBACK_WRAPPERS / INCLASS / ENHANCED_CONSTRUCTORS
```

(re-read 2026-12-09; the FID name embeds `<module>_<path>_h_<LINE>_<SECTION>`). Edit the header
— insert an include, move `GENERATED_BODY()` — and those anchors no longer match the header the
compiler will actually see until UHT reruns. While the generated header is stale, **clangd
reports**:

- `unknown type name 'FID_..._PROLOG'` — the first, decisive symptom;
- a cascade from the class failing to declare: `'AGNCharacter' is not a class`,
  `CreateDefaultSubobject` / `GetCharacterMovement` unresolved, object-parameter type errors;
- for classes whose generated header does not exist yet, includes of `*.generated.h` that
  cannot be found;
- the same class of mismatch can surface as `UCFS_FChecker` undeclared or a `SaveConfig`
  signature mismatch in generated code. (Those two exact strings were **not** re-observed in
  the 2026-12-09 scan of the project's UHT output and engine headers; treat them as the same
  diagnosis, not as separate source errors.)

**Measured example** (`_staging/roadmap/clangd_config_receipt.md:118-143`, re-read
2026-12-09): `GNCharacter.h` mtime 14:59:45 against generated header 09:16:06; the generated
header defined `FID_..._GNCharacter_h_119_PROLOG` / `..._122_GENERATED_BODY` while the header
had `GENERATED_BODY()` elsewhere — 22 diagnostics (21 + fatal cutoff), **all downstream of the
stale UHT output**, plus `GNHideVolume.generated.h` missing entirely. A control run with
`--enable-config=0` showed the separate "no compile database" storm (`CoreMinimal.h` not
found, `TEXT` undeclared), which the `.clangd` file fixes.

**Rules:**

1. **Compile truth is the build log only** — `Result: Succeeded` / `Result: Failed` from UBT,
   not an editor squiggle. Run the build through `_staging/rebuild_and_launch.ps1`
   (kill → build → relaunch) and read its log (`AGENTS.md` §2.3).
2. **Never edit source to silence a stale-FID diagnostic.** If the FID line in the error does
   not match the current header's `GENERATED_BODY()` line, the diagnosis is stale UHT, full
   stop.
3. **After a build, regenerate the lint database before gating.** `.buildfix/lint.ps1` reads
   UBT's `compile_commands.json`; a stale DB makes clang-tidy parse old flags
   (`AGENTS.md` §4 lint row). `.clangd` points clangd at the same `_staging/lint` database and
   is editor-only/passive (`.clangd:1-21`, re-read 2026-12-09; clangd receipt §6-§7).
4. A missing or empty database is not a clean tree: clangd falls back to flag-less parsing and
   floods `CoreMinimal.h` / `TEXT` errors. Regenerate, then re-read.
