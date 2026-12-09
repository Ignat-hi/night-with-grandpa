# w19 — docs topic truth pass: `tooling-contracts.md`

**Lane:** `docs-topic-tooling`. **Date:** 2026-12-09. **HEAD at start:** `820b5bf` (working tree dirty from the w17/w18 lanes; not touched).
**Owned / written:** `docs/topic/tooling-contracts.md` (rewritten), this receipt. Nothing else written.
**Rules honoured:** read-only otherwise; no editor, no UBT, no MCP, no git commit/push. Windows host, absolute paths, bounded commands.
**Engine root used for every engine pointer:** `E:\fortnite\UE_5.9` (no 5.8 sources are available — `C:\Users\Ignat\UE5.8` is at most an empty directory per `AGENTS.md` §2.4, and `_staging/roadmap/v_59.md` §Unresolved records the same).

## 1. What changed in the doc

1. **§2.1 rewritten.** The standing rule "`set_actor_transform` treats OMITTED fields as IDENTITY" is replaced by the 2026-10-07 refutation (`Research/standing_rule_corrections_2026-10-07.md` §1) **plus the 5.9 API's opposite-by-design semantics** (`UActorToolset::SetActorTransform` takes `TOptional` components; `WithOverrides` keeps current values for unset fields). The 27-actor incident is recorded as **UNEXPLAINED**, with an explicit "do not invent a replacement cause".
2. **Surviving rule re-scoped.** The `xform` parameter is now labelled a **5.8 Python** fact. The 5.9 Python toolset that defined it is gone (see §1 of the doc); the C++ replacement has no `xform` argument.
3. **§1 lead added.** The five MCP contracts are stamped **5.8-era, carried in AGENTS §2.5, not re-measured on 5.9**; the 5.9 C++ toolset rework is named. The 5.8 log-line list was compressed: the rotating `NightWithGrandpa.log` no longer holds those lines (AGENTS §2.4), and keeping ~40 stale pointers would repeat the project's documented anti-pattern.
4. **§8 corrected 8 → 10 agents**, matching `AGENTS.md` §2.1 ("RUN 10 AGENTS IN PARALLEL, EVERY WAVE").
5. **§9 added** — `unreal` Python contracts that silently lie, each with an explicit status (`verified 2026-12-09` / `carried` / `5.8-measured`).
6. **§10 added** — UE 5.9 engine deltas: Chaos Cloth CVars (no `bShouldTick`), PhysicsAsset Python write channel, Rotator/Transform keyword contracts, `EncroachingBlockingGeometry` pointer set.
7. **§11 added** — the stale-UHT cascade contract (`FID_...` anchors, clangd vs build-log truth).
8. Dated stamps added throughout; every kept pointer below was re-read this session.

## 2. Verification table — contract → status → evidence

| # | Contract | Status | Evidence (all re-read 2026-12-09 unless noted) |
|---|---|---|---|
| 1 | Omitted fields on transform set are IDENTITY | **REFUTED** | `Research/standing_rule_corrections_2026-10-07.md:28-92`; 5.9 API `ActorToolset.h:85-98`, `ActorToolset.cpp:143-181` |
| 2 | 5.8 Python param is `xform`, not `transform` | **VALID (5.8 only)** | `Research/CLAIMS_LEDGER.md:1319-1322`; `actor.py` absent from 5.9 tree (listing) |
| 3 | 5.9 replacement API merges unset optional fields | **VERIFIED** | `ActorToolset.h:85-98` doc comment; `ActorToolset.cpp:143-161` `WithOverrides`, `:164-181` |
| 4 | Five MCP tool contracts (set_properties JSON string/all-or-nothing; arrays mangled; CaptureViewport six annotations; light props on component; PP volumes unbound) | **CARRIED — 5.8-era; not re-measured on 5.9** | `AGENTS.md` §2.5; §3 of the doc for each original observation |
| 5 | `get_properties` also returns a JSON string and is all-or-nothing | **CARRIED — 5.8-era** | `AGENTS.md` §2.5 adjacent; not re-probed |
| 6 | Actor path needs the real outer name; failure is `null`, not an error | **CARRIED — 5.8 observation** | 5.8 log evidence; general contract stands |
| 7 | `CaptureViewport` requires all six `annotations` keys | **VERIFIED pointer** | `Research/GAMEPLAY_LOOP.md:895` |
| 8 | Auto-exposure invalidates single-frame brightness readings | **VERIFIED** | `Research/CAPTURE_EXPOSURE_ARTIFACT.md:8-17`, A/B `:19-35`, rule `:46-56` |
| 9 | Second capture rule (`CaptureEditorImage` for UMG) | **CARRIED — 5.8-era** | original log evidence; not re-measured |
| 10 | `AssetTools.get_dependencies(asset_path=…)` | **UNVERIFIED on 5.9** | 5.8 observation only |
| 11 | Sketchfab fields `isDownloadable`/`isProtected`/`price`/`source`/`pbrType` | **VERIFIED pointer** | `docs/topic/levels-and-art.md:319-322` |
| 12 | Look-at yaw `atan2(dy, dx)`; dark frame ≠ dark object | **VERIFIED** | `Research/CLAIMS_LEDGER.md:1313-1319` |
| 13 | Blender sandbox blocklist + `key()` before `keyframe_insert` | **NOT RE-PROBED this pass** | doc §6 kept as carried |
| 14 | 10 agents per wave (was documented as 8) | **CORRECTED** | `AGENTS.md` §2.1 |
| 15 | `project_point_to_navigation` default `query_extent=(0,0,0)` matches nothing | **CARRIED** | `AGENTS.md` §3 trap 6; `_staging/homecol_final2.json:5` (not re-opened) |
| 16 | `find_actors(name=…)` filters LABEL | **VERIFIED** | `_staging/commit_msg_three_levels.txt:59-63` |
| 17 | `line_trace_single` returns null in the park | **CARRIED** | `_staging/homecol_truth.json` (not re-opened) |
| 18 | `find_path_to_location_synchronously` 0/840 in the park | **CARRIED** | `_staging/homecol_close.py:31-36` (not re-opened) |
| 19 | Collision-count tools contradict; negative control non-empty | **CARRIED** | `_staging/homecol_apply.json` (not re-opened) |
| 20 | `get_can_ever_affect_navigation` absent in 5.8 Python | **CARRIED — 5.8 measurement; not re-checked on 5.9** | `AGENTS.md` §2.5 |
| 21 | `StaticMesh` has no `bounds` property; `get_bounds()` returns one `BoxSphereBounds`; never swallow exceptions | **CARRIED** | `AGENTS.md` §2.5 |
| 22 | `create_asset` wants a factory INSTANCE | **VERIFIED** | `_staging/build/ingest_level_materials.py:2537-2540` ⚠ the old `:1846-1849` pointer has moved |
| 23 | ambientCG zip members use `_1K-JPG_` | **VERIFIED** | `_staging/build/art_pass_home_v2.py:125-131` |
| 24 | `TextureSampleParameter2D` coordinate input is `UVs` (5.8) | **VERIFIED as 5.8-measured; 5.9 UNVERIFIED** | `ingest_level_materials.py:1929-1932`, `:2257` (file's own words: "MEASURED 5.8 spelling") |
| 25 | `connect_material_expressions` returns bare `False` on pin miss | **CARRIED** | `AGENTS.md` §2.5 |
| 26 | `bShouldTick` absent in Chaos Cloth | **VERIFIED 5.9** | 0 hits in `Engine/Plugins/ChaosClothAsset`; control `bSimulationDataCheckFinite` = 5 hits. Matches `v_59.md` row 5a |
| 27 | `p.ClothPhysics` default 1 | **VERIFIED 5.9** | `SkeletalMeshComponentPhysics.cpp:59`; sibling gate `p.ClothPhysics.LODThreshold` `-1` at `:60` |
| 28 | `bSimulationDataCheckFinite` default true; warning + ensure inside the guard | **VERIFIED 5.9** | `ClothSimulationProxy.cpp:55-56`, guard `:1003`, warning `:1005`, ensure `:1006`, unchecked else arm `:994-1001` |
| 29 | `NumSubsteps` is a solver property key | **VERIFIED 5.9** | `ClothAssetSKMClothingSimulation.cpp:276`; Dataflow node `SimulationSolverConfigNode.cpp:23` |
| 30 | `SkeletalBodySetups` is `UPROPERTY(instanced)` with no specifier | **VERIFIED 5.9** | `PhysicsAsset.h:212-213`; `ConstraintSetup` same shape `:219-220` |
| 31 | `IsScriptExposedProperty` requires Blueprint flags or Python metadata → array invisible | **VERIFIED 5.9** | `PyGenUtil.cpp:2083-2087`; measured editor abort `_staging/roadmap/editor_wave_receipt.md:360-362`, diagnosis `:378-389` |
| 32 | `unreal.Rotator` order `(roll, pitch, yaw)`; keywords safe | **VERIFIED 5.9** | `NoExportTypes.h:851`, fields `:855-864`; `PyWrapperStruct.cpp:471-474`; `PyGenUtil.cpp:1525`, `:1541`, `:1597` |
| 33 | `unreal.Transform` keywords `location`/`rotation`/`scale`; `MakeTransform` scale default `(1,1,1)` | **VERIFIED 5.9** | `NoExportTypes.h:2136`, fields `:2145`/`:2149`; `KismetMathLibrary.h:3945` |
| 34 | `ApplyParamDefaults` call site (5.9) | **VERIFIED 5.9** | `PyWrapperStruct.cpp:641` |
| 35 | `EncroachingBlockingGeometry` is `UWorld::`; own channel; blocking-only; 0.15 cm shrink; `pawn_fits` demotes only | **VERIFIED 5.9 pointers moved** | `World.h:3943` (comment `:3942`), impl `LevelActor.cpp:1462`, channel `:1290`, epsilon `:37-42`, `GameModeBase.cpp:1116-1123` |
| 36 | Stale-UHT cascade: FID macros embed header line numbers; clangd diagnostics are not compile truth | **VERIFIED (FID mechanism + measured example)** | `Intermediate/.../UHT/GNCharacter.generated.h:109-116`; `_staging/roadmap/clangd_config_receipt.md:118-143` |
| 37 | `BUILD_REPORT.md §0.13.4` as the MCP-contract evidence | **PHANTOM** | 0 matches for `0.13.4` in `BUILD_REPORT.md` (2026-12-09) |

## 3. Findings that outlive the doc edit

1. **The 5.9 EditorToolset is C++, and the Python `actor.py` is gone.** The 5.8 rewrite of the transform contract is therefore not just "5.8-era" — the API it describes no longer ships. Any project script still calling `set_actor_transform` by that name targets a removed module.
2. **The 5.9 API documents merge semantics**, so the refuted rule is doubly dead: no mechanism in 5.8, and an explicit "anything not provided keeps its current value" contract in 5.9.
3. **`SkeletalBodySetups` invisibility is source-confirmed**, not merely measured: `UPROPERTY(instanced)` + `IsScriptExposedProperty`'s flag requirement. The editor rc=4 abort is the confirmation, not the premise.
4. **The 5.9 pointer set has real drift** for `EncroachingBlockingGeometry` (+1 header line, +19 implementation lines, +19 channel line) while `GameModeBase.cpp:1116-1123` and `p.EncroachEpsilon:37-42` are unchanged. The 10-07 correction file's 5.8 pointers are therefore unsafe to quote on 5.9.
5. **`BUILD_REPORT.md §0.13.4` does not resolve.** The doc used it as the log citation for the five MCP contracts; the section number is gone. The doc now marks the contracts as carried rather than citing a phantom.
6. **`UCFS_FChecker` / `No matching SaveConfig` strings were not found** in the project UHT output, one engine generated header, or the repo receipts. The stale-UHT *class* is verified (FID anchors + 22-diagnostic cascade); those two literal shapes are documented in the doc as the same diagnosis with an explicit "not re-observed 2026-12-09" caveat.

## 4. UNVERIFIED — listed rather than guessed

- Whether the installed external `unreal` MCP server maps onto the 5.9 C++ Toolsets, and what its 5.9 tool names/schemas are (no MCP access this lane; the server was not reachable).
- Runtime Python behaviour of the 5.9 `unreal` struct keyword forms (static source only, no editor/Python run — same residual as `v_59.md` §Unresolved 2).
- `TextureSampleParameter2D` `UVs` on 5.9 (5.8-measured only).
- `AssetTools.get_dependencies` parameter name on 5.9.
- Blender sandbox blocklist on the current Blender/MCP build.
- The literal `UCFS_FChecker` and `SaveConfig` diagnostic strings (see §3.6).
- ~~The 27-actor incident's actual cause (explicitly open; no replacement cause proposed).~~ **SUPERSEDED 2026-12-10 — see §6: the "zeroed" story is retracted; no evidence of an incident survives.**

## 5. Not done

- No editor launch, no UBT build, no suite run, no MCP call. This lane is documentation truth only.
- No `git add` / `commit` / `push`. The two owned files are working-tree changes.
- No edits to `AGENTS.md`, `docs/ROADMAP.md`, `Research/standing_rule_corrections_2026-10-07.md`, or any engine file.

## 6. Addendum 2026-12-10 — §2.1 retraction of the "27 factory actors zeroed" story

**Task:** bounded follow-up — add a dated retraction block at doc §2.1 for the "zeroed /
locations and rotations" claim, keep the old wording as history, state the `a2c685c` finding,
and correct the identity claim. Scope held to doc §2.1 + this receipt.

**Change.** In `docs/topic/tooling-contracts.md` §2.1, the interim paragraph ("The
27-zeroed-actors incident is UNEXPLAINED … the MCP/resource layer is the remaining candidate")
is replaced by a dated retraction block that:

- quotes the original wording as history — identity "location (0,0,0), rotation 0, scale 1" and
  "**A scale-only call therefore silently zeroed 27 factory actors' locations and rotations.**";
- records that the earliest record is `2857d31` (2026-09-28 03:36:49 +0500),
  `BUILD_REPORT.md` §0.13.2 at `:1080-1086` **in that commit's blob**, reading "**27 factory
  actors set to scale 1**" and marked `UNVERIFIED` at birth (every MCP call went through
  `ProgrammaticToolset.execute_tool_script`, whose arguments are never logged);
- records that "zeroed" + its mechanism entered six hours later in `b010e56` (09:23:34), and
  that the two texts disagree about *which* field was affected (this file: locations and
  rotations; `AGENTS.md`: scale) — impossible under their own identity definition;
- corrects the identity claim: identity is location `(0,0,0)`, rotation `0`, **scale `1`**;
  scale's identity is 1, never 0, so a scale-only identity write would produce scale **1** —
  exactly what the birth record reports — not a zero;
- records the corpus-wide **0** zero-scale hits (controls **19** and **47**), no census, no
  incident-day log (and an incident-day log could not have carried MCP arguments), and retires
  the invented MCP/resource-layer candidate;
- keeps the surviving rule "always send the complete transform" in its engine-confirmed form:
  an omitted **argument** is pre-seeded from the declared C++ default (`PyWrapperStruct.cpp:641`;
  `PyGenUtil.cpp:1514-1523` seeds only `ParamDefaultValue.IsSet()` parameters), and
  `SetActorScale3D(FVector NewScale3D)` has no default (`Actor.h:1706`), so it cannot be omitted.

**Evidence re-read this session (2026-12-10), not inherited:**

| Pointer | What it says (verified) |
|---|---|
| `git show 2857d31:BUILD_REPORT.md`, `:1080-1086` | `⚠ UNVERIFIED — the two actor counts …` → "**27 factory actors set to scale 1** and **19 park actors set to scale 100**", "**I could not confirm the counts or the on-disk actor scales from a file**", "arguments are **not written to the log**" |
| `git show -s a2c685c` | `2026-10-08 08:44:19 +0500` — "the 27-actor incident was scale 1 at birth, and 'zeroed' arrived six hours later" |
| `git show -s 2857d31` / `b010e56` | `2026-09-28 03:36:49 +0500` / `2026-09-28 09:23:34 +0500` |
| `docs/topic/known-false-claims.md:109-133` | standing retraction block; birth text; six-hour corruption; field contradiction; 0 hits with controls 19/47; `Actor.h:1706` |
| `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\GameFramework\Actor.h:1706` | `ENGINE_API void SetActorScale3D(FVector NewScale3D);` — no default argument |
| `E:\fortnite\UE_5.9\Engine\Plugins\Experimental\PythonScriptPlugin\Source\PythonScriptPlugin\Private\PyWrapperStruct.cpp:641` | `PyGenUtil::ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);` |
| `…\Private\PyGenUtil.cpp:1514-1523` | `ApplyParamDefaults` seeds only parameters with `ParamDefaultValue.IsSet()` |
| `Research/investigate_27_actor_zeroing_2026-10-07.md` §0-§3, §5-§6 | full derivation; headings re-read, quoted lines re-grepped this session |

**Pointer drift found and handled.** The brief's `BUILD_REPORT.md:1081` does **not** hold the
claim at current HEAD — `:1081` there is v43 physics-asset text
(`GN_Grandpa.mesh_physics_asset = GN_Grandpa_PhysicsAsset`). The birth sentence is at `:1081`
only **inside the `2857d31` blob**. The doc now anchors to the commit blob explicitly.

**Residual.** What actually happened to the 27 actors (if anything) remains unrecoverable: no
census and no incident-day log survive. The doc no longer calls it an incident with an unknown
cause; it records that no evidence of any zeroing exists. No build, editor, MCP, or git write
was performed for this addendum.
