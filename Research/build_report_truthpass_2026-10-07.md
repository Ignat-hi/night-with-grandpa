# Build Report Truth Pass — 2026-10-07

Read-only audit of the session's closed commits against repo evidence. Each item:
what the commit actually changed (from `git show`), what it proves, what it does
NOT prove, and flags where the message over-claims or evidence contradicts.

## 1. `ba7981c` — Make the HDR nits calibration reachable from a player

Diff: `GNMenuWidget.cpp` (+30/-8), `GrandpaNightGameMode.cpp` (+14), two test
files (+30). Message states `UGNMenuSystem::CalibrationWidgetClass` was
`UPROPERTY(Transient)` (claimed `GNMenuSystem.h:806`), so no asset could name it,
`OpenNitsCalibration` always refused at `GNMenuSystem.cpp:734`, and
`SetCalibrationWidgetClass` had zero callers. Fix: `PresentMainMenu` sets the
class (pure C++ `StaticClass()`, no Widget BP exists), and the row goes on the
Settings page (behind the existing `Menu != nullptr` guard, ahead of Back) rather
than MainMenu because that avoided moving six test sites / wrap-around walk.

- PROVES: a code path now sets CalibrationWidgetClass at menu presentation; a
  Settings-page row is authored; suite claim is "178 -nullrhi / 184 RHI".
- DOES NOT PROVE: that the screen actually opens and applies at runtime (no PIE
  receipt in the message); the Settings soft-lock's scrollbar remains visually
  unverified per AGENTS.md §4 render gate. The later
  `Research/green_vs_runtime_2026-10-07.md` (commit `519d909`) itself says the
  HDR calibration sweep has "no PIE-runtime proof" — so reachability is now
  real in code but runtime-proven is still UNVERIFIED.
- FLAG: the "+14 lines in GameMode" agrees with the message; the choice of
  Settings-over-MainMenu is a justified test-cost tradeoff, documented.

## 2. `ffc5f5c` — GN_Face: EyeEmissive default back to authored 8.0

Diff: `Content/GN_Character/GN_Face.uasset` 19824 -> 19897 bytes. Message:
shipped at 64.0 (8x authored); the E4 gate's sanity range assumed 8.0; no
Python setter exists on this build (`MaterialEditingLibrary.h:296` getter only,
`MaterialExpressionScalarParameter.h:28-29,77`), so the writable
`DefaultValue` UPROPERTY was the handle; verified COLD in a fresh editor
process: 8.0 via the gate's own getter, one ScalarParameter node, slot 0 is the
material itself (no per-instance override).

- PROVES: the asset binary changed and a cold re-read returns 8.0.
- DOES NOT PROVE: a visible eye flicker — the same message admits criterion 1
  is "currently unmeasurable rather than failing" because the 60x60 rect lands
  on the vertebral stack, not the eyes, and the gate's detector returned no
  candidates at either value. Evidence cited:
  `_staging/build/eye_emissive_cold_verify.json`, `_staging/build/e4_instrument_check.json`.
- NOTE: base value was later retuned to 4.0 by `04ce2dd` — the shipped value at
  HEAD is 4.0, so "8.0" is historical. Also retracted by `a8b9494` as a shipped
  value that saturates (coreMax 251); the GN_Face in-flight probe was reverted
  byte-exact per that message.

## 3. `a3f2e7b` — Chaos Cloth collection author, and make it compile

Diff: new `GNClothCollectionAuthor.h/.cpp` (1012 lines),
`Tests/GNClothAssetTests.cpp` (728), `GrandpaNight.Build.cs` (+23/-1: Chaos,
ChaosClothAsset, ChaosClothAssetEngine, UnrealEd). Message records SIX compile
fixes: illegal default-arg order on `AuthorClothAsset` (out-param moved third),
wrong include `GameFramework/SkeletalMeshActor.h` ->
`Animation/SkeletalMeshActor.h`, `*kMaterialPath` char& vs pointer (UE 5.8
`TCheckFormatString` deduction, `FormatStringSan.h:84`), missing `%d` in
`ImportClothSimSheet`'s message, and `ConstColls()` taking 0 args at three call
sites. It explicitly does NOT commit a cloth asset ("CA_GN_Cloak has never been
authored" at this commit).
- PROVES: buildable authoring tool + 6 tests; suite 184/190 found, 5 red.
- DOES NOT PROVE: cloth simulation — 5 intentional reds, 2 of which are real
  defects the commit itself admits (census returns "cast PASSING" for a
  UMaterial, `GNClothCollectionAuthor.cpp:168-178`; `SuspensionFlagRoundTrips`
  contradicts its own precondition comment at `:414-415`).
- FLAG vs the task summary: the summary's "EClothCollectionExtendedSchemas
  namespace, GetLODRenderData(0) absent in 5.8, FString::operator/ gone" are
  NOT the six fixes recorded in this message — those are absent here. Either
  they were fixed in a different commit (search: no match in log subjects
  listed) or the summary conflates lanes. UNVERIFIED as attributed to `a3f2e7b`.
- NOTE: CA_GN_Cloak DOES exist later (`8c9dd12`, `0904ed0`) — the "never been
  authored" line is historical and was superseded.

## 4. `49dede3` — Repair three test files (one crashed the editor on test one)

Diff: `GNAudioDirectorTests.cpp` (+512), `GameplayFactoryTests.cpp` (+122/-),
`GameplayHomeTests.cpp` (+253). Message: six previously-unfailable assertions
now read live state. Crash: `FString::Find` overloads in 5.8 bind the second
arg to `InSubStrLen`, and `if (!Line.Find(...))` is inverted on an index return
(`UnrealString.h.inl:1069/:1093/:1116/:1140`, callstack
`GNAudioDirectorTests.cpp:243` -> `:1817`, `Assertion failed: SubStrLen >= 0
[String.cpp.inl:466]`). `FString::LeftWhile` gone; `ReadIntAfter` same binding
bug. `SurfaceVariants` filter searched for `"Footstep_Footstep_WetConcrete_"`
(`Entry.Prefix` already carries the stem, `GExpectedFootsteps` :550-555) — one
token fix `"%s_"` not `"Footstep_%s_"`.
`UEnum::GetValueAsString` on int64 static-asserts; both sites replaced with
`BeatEnum->GetNameStringByValue`. Six assertions include two reading live cap /
registry (32 vs 18 planned; 61 = 49+12).
- PROVES: the crash-on-first-test mechanism and the filter typo; suite after:
  184/190 found, +6 tests, 5 fails (all cloth), 0 regressions.
- DOES NOT PROVE: any product fix — this is test-code repair only.

## 5. `66236f2` -> `e1b2a49` — Face yaw

`66236f2`: `GNThreat.cpp` +110. Claimed the rig faced 90 deg off +X and added
`GNApplyFaceYawCompensation()` with `AddLocalRotation(+90)` in the constructor,
deliberately NOT in BeginPlay (idempotency of AddLocalRotation).
`e1b2a49`: `GNThreat.cpp` +139/-, plus verdict doc and committed PNGs.
Measured the rig face at +90.000 deg via two routes — Route B (orientation
only, 24 bones, min purity 0.9999, 19/19 agreement) and Route A (Blender->UE
map, Y-mirror, psi=0, residual 0.00000 cm, 5.06e9x winner separation) — controls
pelvis->head 63.00 cm / pelvis->jaw 78.50 cm. Also measured BP_Threat_C's
rel_yaw reads 180.0 vs a bare AGNThreat's 90.0 (constructor write discarded by
BP re-init), so the +90 never reached the shipping actor. Fix: `90.0f -> -90.0f`,
ABSOLUTE assignment in BeginPlay (idempotent), readback log
`[GNLog] threat face yaw applied=1 rel_yaw=-90.000`, PIE pawn spawned by
GameMode shows `relative_rotation = (0,-90,0)`, two glowing eyes at az 000 with
a negative control.
- PROVES: the +90-off-nose rig measurement (two routes, 0.000 deg agreement),
  the constructor-write being discarded by BP_Threat, and the shipped rel_yaw
  now -90 in PIE.
- DOES NOT PROVE: that 66236f2's az-270 "two rows of teeth" was eyes (later
  measurements in the same commits confirm teeth were the dental arcade) — and
  e1b2a49 explicitly RETRACTS 66236f2's "gate chasing teeth" and "face-on is
  45-135" claims.
- FLAG: the task summary says "rig measured at +90.000 deg off-nose (two
  routes)" — correct, and both routes are documented in the e1b2a49 message.

## 6. `b15fbe9` / `04ce2dd` / `cc9b89c` / `a8b9494` — Eye breath

- `b15fbe9`: eye spawn sets POSE_OVERRIDE to az 0.0 (`:160`), `eye_patch_rect`
  deleted. Pair patch criterion 1 = 0.378 PASS, criterion 4 = 1.50114 FAIL
  (ceiling 1.5, by 0.076%); on-eye patch c1 = 0.00300 FAIL. Declared "objective
  #7 still FALSE" — the 60x60 pair patch passes via the mask field, not emissive.
- `04ce2dd`: `GN_Face.uasset` 19897 -> 21187. Root cause: Clamp Min/Max BOTH
  UNCONNECTED -> UMaterialExpressionClamp constructor defaults 0/1 crushed every
  crest to 1.0. Fixed by naming them as scalar parameters `FlickerMin 0.55`,
  `FlickerMax 1.45` wired into the Clamp pins. Base 8.0 -> 4.0, BreathAmp 0.2
  -> 0.42, period unchanged 4.5464 s; displayed c1 = 0.2948 (in E4's 0.15-0.45
  band), max/min 1.3567 <= 1.5. Cold-read: 21 expressions, clamp_connected_count
  3, emissive envelope [0.5502, 1.4500], root f(0)=4.0 vs f(T/4)=5.793.
- `cc9b89c`: graph walk now reads CONSTANTS (previous walk returned None for
  non-Constant nodes), evaluates the emissive chain numerically as f(t), staged
  because `get_material_expression_input_names` native-crashes the editor. 28
  samples at 1.075 s, 6.38 cycles; c1 = 0.02406 FAIL, c4 = 1.0245. Remaining
  defect: the material's Time node evaluates CONSTANT in this render — UNVERIFIED
  why; engine-side.
- `a8b9494`: the paused-clock mechanism. `is_game_paused(world) -> True`;
  `GetTimeSeconds()` exactly 0.0 on 30/30 samples while wall clock advances
  33.16 s; both MaterialExpressionTime nodes carry `bIgnorePause=False`.
  Controlled comparison: clock stopped c1 = 0.02/0.04/0.05/0.05 all FAIL; clock
  running c1 = 0.31/0.285/0.261 all IN BAND; ~6x change in relative variation,
  three runs each side. Objective #7 "flicker chain wired" TRUE. EyeEmissive 4.0
  saturates (coreMax 251, clipped_px 1 on 30/30) — owner decision, probed at
  0.8, GN_Face reverted byte-exact.
- PROVES: the wired Clamp (3 connections), the absolute numbers from the
  summary (FlickerMin 0.55 / FlickerMax 1.45 / base 4.0 / amp 0.42 / period
  4.5464 s), and criterion 1 = 0.285 IN BAND with the clock running vs 0.02-0.05
  FAIL stopped.
- DOES NOT PROVE: a player-visible flicker at shipped values (4.0 saturates;
  the reproducible band numbers are on the two-eye statistic the brief ruled
  out as the verdict; single-eye E4 verdict UNVERIFIED; a constant-Time defect
  remains UNVERIFIED why).
- FLAG: summary matches the message evidence. "Flicker chain wired" is TRUE per
  the message's own verdict block.

## 7. Hardening: `1d51631`, `519d909`, `fb47eef`

- `1d51631`: `GNCharacter.cpp` +327, `GNCharacter.h` +205,
  `GrandpaNightGameMode.cpp` +330, `.h` +63, `GameplayParkTests.cpp` +676,
  `_staging/build/author_cutscenes.py`, `_staging/run_level_pie.ps1`. Adds
  `UpdateFloorContainment` (prevention + tripo + restore) and
  `ChoosePlayerStart_Implementation` picking the start nearest the
  authored-geometry centroid, replacing the RandRange roll. Message says both
  shipped UNCOMPILED and this commit fixed the missing includes
  (`Components/CapsuleComponent.h`, `Engine/OverlapResult.h`). Suite: 228 found,
  one intentional red, zero regressions.
  - PROVES: compile fix + the two features' presence in C++.
  - DOES NOT PROVE: runtime behavior of the floor guard beyond tests binding to
    the duplicate `GNVerbDriver::EnforceFloorGuard`.
- `519d909`: docs only — new `Research/navmesh_agent_cause_2026-10-07.md` (170
  lines) and `Research/green_vs_runtime_2026-10-07.md` (302). Re-derives the
  defaults as 35/144, shows via git blame `+SupportedAgents` sat under the
  wrong `[/Script/NavigationSystem.RecastNavMesh]` section since `2857d31`
  until `b010e56` moved it — so "no value was ever serialised" is false at the
  ini level; only shipped-era bake proof is agent radius 44.0 at 10-01; green
  build proves nothing about the freeze. Also fences: HDR/settings sweeps lack
  PIE-runtime proof, eye breath measured at 0.8 not shipped 4.0 and saturated,
  GNThreat ladder affiliation root cause fixed in `993471b`.
  - PROVES: documentation only. The corrected navmesh statement below is
    grounded in this file's claims.
- `fb47eef`: `Config/DefaultEngine.ini` +21. `DefaultPhysMaterial` is not a
  config key (appears once in 45,303 engine files as an asset-name comparison);
  the real key is `FSoftObjectPath DefaultPhysMaterialName` and it belongs in
  `[/Script/Engine.Engine]`, not `[/Script/Engine.PhysicsSettings]` — inert in
  two ways. Unset logs an Error every boot and substitutes a bare NewObject with
  SurfaceType 0, which is why footsteps resolved to WetConcrete. `PM_GN_Default`
  carries `SurfaceType_Default` already mapped to WetConcrete, so audio is
  identical before/after.
  - PROVES: key-name and section fix in one 21-line ini addition (matches the
    later observation that everything at/below old `:785` moved +21).
  - DOES NOT PROVE: any new surface — explicitly none added.
  - Follow-ups `1fa5a9f` and `cc1a80d` note the physical-material surfaces were
    authored but never committed, so `fb47eef` shipped a config promise nothing
    fulfilled — i.e. fb47eef's promise was only fulfilled after those.

## LTO — corrected BUILD_REPORT claim (evidence: this session's docs, AGENTS.md §4)

> "Full LTO" is REFUTED, not merely unproven: of the 1161 objects entering the
> Shipping link, 1126 are non-LTCG and only 35 are (`/GL` is on the compile
> line, `/LTCG` on the link line — keep both). `/O2` never appears anywhere in
> the flags (they are `/Ox /Ot`). The 22 prebuilt engine import libraries
> belong to the EDITOR link (`UnrealEditor-*.lib`), not the Shipping link —
> Shipping links 123 libs of which ZERO are engine modules. Honest claim: the
> project module is whole-program optimised, and LTO does not cross the engine
> boundary.

## Navmesh — corrected BUILD_REPORT claim

> The silent AI blocker is that the engine defaults AgentRadius/AgentHeight to
> 35/144 while the player capsule needs 44/192. The project's `+SupportedAgents`
> entry sat under the wrong `[/Script/NavigationSystem.RecastNavMesh]` section
> from `2857d31` until `b010e56` moved it to
> `[/Script/NavigationSystem.NavigationSystemV1]` — so the earlier claim that
> "no agent value was ever serialised" is false at the ini level (the values
> existed on disk, in the wrong section where they were inert). Only shipped-era
> bake proof of the 44.0 radius is the 10-01 receipt; Tower's bake remains
> UNVERIFIED and a green build proves nothing about the movement freeze.

## Could NOT verify from repo evidence (UNVERIFIED)

- The task summary's three "not in the brief" blockers for `a3f2e7b`
  (`EClothCollectionExtendedSchemas` namespace, `GetLODRenderData(0)` absent in
  5.8, `FString::operator/` removed) — no such fixes are recorded in that
  commit's message or diff. UNVERIFIED as attributed.
- The `EClothCollectionExtendedSchemas` namespace name, `GetLODRenderData`, and
  `FString::operator/` absence: not searchable from repo evidence here; would
  need the engine source tree, which is not on this machine.
- Runtime proof that the HDR calibration screen applies at PIE (no receipt in
  this session's repo evidence).
- A shipped-value eye-breath verdict: the band-passing numbers were measured at
  0.8, not at the shipped 4.0, and 4.0 saturates the render.
