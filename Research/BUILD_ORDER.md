# BUILD ORDER — Night with Grandpa

> **Owner:** Agent 7 (architecture lane), 2026-09-25. **Writes:** `Research\` only.
> **Purpose:** the dependency order for finishing the game. What must happen before what,
> and *why*. This is the artefact that stops lanes colliding.
>
> **Basis:** the real disk state, not the todo list. Corrections to inherited assumptions are
> called out in §1 — **four of the six premises I was handed turned out to be wrong or
> partly wrong, and I verified each myself.**

---

## 1. Six premises corrected before ordering anything

| # | Premise as handed to me | Verdict | Evidence |
|---|---|---|---|
| 1 | `GNGameUserSettings` "is now registered in ini", so the settings menu and HDR are unblocked | ✅ **TRUE, and stronger than stated** | `DefaultEngine.ini:384` `GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` in `[/Script/Engine.Engine]`. On disk **and compiled** — the 22:56:36 DLL (515 072 B) post-dates `GNGameUserSettings.cpp` (22:55:14) and is loaded by the running editor (`log:2031`). |
| 2 | Controls work via a C++ runtime bootstrap; **no `IMC_*`/`IA_*` assets needed** | ✅ **TRUE, fully verified** | `GNCharacter.cpp:62-98` builds a transient `UInputMappingContext` + 6 `UInputAction`s only `if (!DefaultMappingContext)`, then `:105` `Subsystem->AddMappingContext(DefaultMappingContext, 0)`. `Content\` contains **no** `IMC_*` or `IA_*` asset (full 16-asset roster in `ARCHITECTURE.md` §6.1). So todo #0 ("bind the controls") **is done** and is superseded by a different task. |
| 3 | A C++ lane found **three AI bugs** that only bite vertically | ✅ **TRUE — and they are already FIXED in source** | See §2. `LEVELS_TOWER_HOMEDAWN_SPEC.md` §4.4 BUG-T1/T2/T3, all three closed by the 25.09 22:04 rewrite. Its Phase 1 items 1.1/1.2/1.3 are complete; the spec is behind its own source. |
| 4 | `JumpZVelocity=0` / `AirControl=0` makes every jump gap a soft-lock | ✅ **TRUE, and it is in the shipped constructor** | `GNCharacter.cpp:50-51`. `GNThreat.cpp:35` sets `JumpZVelocity = 0.0f` too. Consequence: the character **cannot jump at all** — the 2.2 m gaps the Tower spec §3.2 requires are unjumpable, and `bCanWalkOffLedges=false` (`GNCharacter.cpp:49`) means those same gaps are also unwalkable. **Not a soft-lock: a hard wall.** |
| 5 | `L_TowerNight` and `L_HomeDawn` do not exist as `.umap`; Tower spec is thorough; Home depends on Tower | ✅ **TRUE** | Full 16-file `Content\` roster: 13 `.uasset` (all Grandpa) + 3 `.umap`, and the 3 are `GrandpaNight\Maps\L_ParkNight`, `GrandpaNight\Maps\L_FactoryNight`, and an orphan `L_ParkNight` at the `Content\` root. `LEVELS_TOWER_HOMEDAWN_SPEC.md` is 119 702 B and self-declares *"`L_HomeDawn` … `blockedBy` #4"*. |
| 6 | The Blender mesh was rebuilt to v43 and **has not been re-exported or re-imported** | ✅ **TRUE, and I found the live scene is newer than stated** | `Art\WIP\GN_Endo_v43.blend` 1 242 976 B **25.09 23:41**. `Art\GN_Grandpa.fbx` 11 941 484 B **14.09 23:01** — mtime identical to `GN_Endo_v39.blend`, so the export is v39-era. `Content\GN_Character\GN_Grandpa.uasset` 77 400 936 B **14.09 23:04**, three minutes after the FBX. v41/v42/v43 are ~7 MB *smaller* than v40, so the mesh was rebuilt rather than tweaked. |

**One more finding the brief did not list:** the player is never told they died.
`AGNThreat::SetState(Attack)` calls `GM->NotifyPlayerDied()` (`GNThreat.cpp:136`) and **never**
`Player->TriggerDeath()`, which has **zero callers**. The GameMode fires `OnNightFailed()` and
the night ends correctly, but `bDead` never latches, input is never disabled, footstep noise
keeps emitting and `OnDeath()` never plays. This is §2.1 and it is on the critical path.

---

## 2. State of play, per subsystem

### 2.1 The night loop (C++)

| Beat | State | Where |
|---|---|---|
| Boot → settings class registered | ✅ on disk, ✅ compiled, ✅ PIE-loaded | `DefaultEngine.ini:384`; DLL 21:25 < source 22:55 |
| Controls | ✅ on disk, ✅ compiled, ✅ 4 PIE sessions | `GNCharacter.cpp:62-105` |
| Level load → `GameDefaultMap` | ✅ | `DefaultEngine.ini:2` |
| GameMode `BeginPlay` → `SpawnThreat` | ✅ on disk, ✅ compiled, ✅ PIE-loaded | `GameMode.cpp:18-55` |
| Perception → `Stalk` | ⚠ works, but loudness is discarded | `GNThreat.cpp:154-176`; `:164` hard-codes `1.0f` |
| State machine → BP events | ⚠ dispatched, no BP implements them | `GNThreat.cpp:151`; only `BP_Threat.uasset` exists |
| **Death reaches the player** | ❌ **BROKEN** | `GNCharacter.cpp:356` has no caller; `ARCHITECTURE.md` §4 row 1 |
| Clock → 6 AM → `OnNightSurvived` | ✅ | `GameMode.cpp:67-73` |
| Chase gate `SetChaseActive` | ⚠ Blueprint-only, no caller in C++ | `GNCharacter.h:93-94`, 1 hit module-wide |
| Sprint gate + stamina | ✅ correct, one path only | `GNCharacter.cpp:135-168` |
| Voice / subtitles | ⚠ plumbing complete, **no trigger anywhere** | `GNVoiceSubsystem.cpp:252` never called from `Source\`; no subtitle widget class exists |

### 2.2 The three vertical AI bugs — all three already closed in source

| Bug | Spec's site | Current source | Status |
|---|---|---|---|
| **BUG-T1** beam test is 2-D → standing on the deck above with the light on is a scripted kill | `GNThreat.cpp:279-281`, `:287` | `GNThreat.cpp:330` `GetSafeNormal()` (3-D) + `:341-342` `VerticalDelta <= FlashlightVerticalLethalRange` | ✅ **fixed, better than the spec's fix** (the spec itself warned at `:933` that the naive swap is insufficient) |
| **BUG-T2** `Retreat` walks 24 m straight off a 5 m deck | `GNThreat.cpp:252-260` | `GNThreat.cpp:272-304`, 3-scale ladder `:283`, reject-if-drifted `:296` | ✅ **fixed** |
| **BUG-T3** `Stalk` acceptance radius (440 cm) exceeds the deck width | `GNThreat.cpp:238` `AttackDistance * 2.0f` | `GNThreat.cpp:238` `StalkAcceptanceRadius`, new tunable `GNThreat.h:54` (*"L_TowerNight wants ~120"*) | ✅ **fixed** |

⚠ **None has been observed in PIE.** `LEVELS_TOWER_HOMEDAWN_SPEC.md:934` says so, and it is
still true. The spec's re-verification step (`:434`, *"RE-VERIFY: 24 bones + 21 skin
groups"*) has never run.

### 2.3 The levels and the mesh

| Item | State |
|---|---|
| `L_ParkNight` | ✅ 103 678 B, re-saved 25.09 20:01. ⚠ plus an orphan duplicate at `Content\` root (41 103 B) |
| `L_FactoryNight` | ✅ 75 180 B, 13.09 — **not touched in 12 days** |
| `L_TowerNight` | ❌ does not exist. Spec complete (119 KB) |
| `L_HomeDawn` | ❌ does not exist. `blockedBy` #4 |
| `GN_Grandpa` in UE | ⚠ **v39-era.** Blender is at v43. 3 days / 15 revisions stale |
| Chaos Cloth weights | ❌ not painted — so a re-import is currently **free** |

### 2.4 Content and data

| Item | State |
|---|---|
| Textures in the project | **0.** `Content\` has 3 tiny material assets and no textures |
| Megascans/Fab list | 239 rows specced, **0 downloaded** |
| Level 1 + level 2 art | ❌ no imported art anywhere (13 `.uasset`, all Grandpa) |
| Voice | ✅ 44 WAV + `subtitles.json` on disk; ❌ no trigger, no widget class |
| Ambience | 3 FLAC in `Audio\Raw\` (provenance open), 4 quarantined |
| UMG | ❌ nothing. No HUD, no menu, no subtitles widget |
| Sequencer | ❌ nothing. 3 cutscenes + 2 chases specced, 0 built |
| Sound design | ❌ nothing in `Content\`. 13 `.rpp` + 47 `.reapeaks` are raw session files |

---

## 3. The topological order

Read top to bottom. Each node lists what **must precede it** and why. Nodes marked
**[P]** are parallelisable and **[E]** need the editor.

### TIER 0 — unblock the compiler and the truth. Nothing below is verifiable without this.

**T0.1 — Revert the `gc.AssetClusteringEnabled` regression.**
*Precedes:* everything. *Why:* asset clustering is currently **off** because of a "fix" that
made it worse. `DefaultEngine.ini:366` writes `gc.AssetClusteringEnabled`, which has **0 hits
in 41 752 engine source files**; the real cvar is `gc.AssetClustreringEnabled`
(`UObjectClusters.cpp:34-40`, Epic's own spelling). Owner: the `Config\` lane, not me.
*Cost:* one line. *Verify:* boot log shows `Set CVar [[gc.AssetClustreringEnabled:1]]`.

**T0.2 — Move `r.NGX.Enable` and `r.Streamline.UnregisterReflexPlugin` out of `[SystemSettings]`.**
*Precedes:* any DLSS bring-up. *Why:* both are `ECVF_ReadOnly`
(`DLSS.cpp:66-70`, `StreamlineReflex.cpp:34-39`) and **cannot be set from any ini**. The second
one's *default is `true`* (= unregister the Epic Reflex plugin) and the ini's `=0` is exactly
what the project wants — it is the one line that cannot take effect
(`ARCHITECTURE.md` §5.4). *Verify:* a boot log line, or the cvar's own value via `SearchCVars`.

**T0.3 — Delete or annotate `r.Shadow.Virtual.ResolutionLevel=2` (`DefaultEngine.ini:262`).**
*Why:* 0 hits in engine source; the project's own `DefaultDeviceProfiles.ini:75-78` already
says it is inert. VSM is on with no working resolution override.

**T0.4 — Change `r.NGX.DLSS.Preset=Default` → `=0` (`:273-274`).**
*Why:* both are `TAutoConsoleVariable<int32>` (`DLSSUpscaler.cpp:48`, `:69`) where `0` means
"use default". The string `Default` parses to 0 with a config warning. Type error in the file.

**T0.5 — ✅ ALREADY DONE. A rebuild ran at 25.09 22:56:36 and succeeded.**
*This was TIER 0's critical item when I started. It is closed.* Measured evidence:

| Field | Value |
|---|---|
| `UnrealEditor-GrandpaNight.dll` | **515 072 B @ 25.09 22:56:36** (was 459 264 B @ 21:25:39) |
| `GrandpaNightEditor.target` | 994 284 B @ 22:56:50 — UBT writes this only on success |
| Newest source file | `GNGameUserSettings.cpp` @ 22:55:14 → **no source file is newer than the DLL** |
| Running editor loads it | `log:2031` `LogModuleManager: InternalLoadLibrary: 'GrandpaNight'` |
| PIE with it | **4 sessions** — `log:3468`, `:3782`, `:3874`, `:4021` |

`BUILD_REPORT.md:97-138` §1.1a ("seven of ten source files uncompiled") and
`BUILD_REPORT.md:833` ("highest-value single check outstanding") are **both now stale —
the check came back clean.** The controls, the BUG-T1/T2/T3 AI fixes, the navmesh snap and
`UGNGameUserSettings` are compiled, loaded and PIE-exercised.

**What replaced T0.5 as the top build risk — T0.6:**

**T0.6 — ⭐ VERIFY THE 4 PIE SESSIONS ON BEHAVIOUR, NOT ON STARTUP.**
*Precedes:* every claim that the 25.09 work functions. *Why:* a PIE session that starts is
not a PIE session that was observed. `BUILD_ORDER.md` §2.1 lists six items that are on disk,
compiled and loaded but **behaviourally unproven**:
1. do the runtime-bound controls actually move the pawn? (`GNCharacter.cpp:62-105`)
2. does the chase sprint gate on `bChaseActive` and refuse outside a chase? (`:135-168`)
3. is BUG-T1 really closed — beam sideways from the deck above and survive?
4. is BUG-T2 really closed — blind him on a small deck and he stays on it?
5. does `UGNGameUserSettings` apply on settings-apply now that it is registered?
6. is `r.Streamline.UnregisterReflexPlugin` actually `0`? (needs `SearchCVars`, §5 of
   `ARCHITECTURE.md` — the boot log cannot answer it)
*Cost:* one PIE session with a checklist. *Owner:* whoever has the editor.
**There is no synthetic-input tool in this project**, so items 1-4 need a human at the
keyboard or a lane that can inject input. That is the real blocker on T0.6, and it is why
the checklist must be explicit.

> ### ⚠ TIER 0 GATE
> T0.1-T0.4 are config edits that are cheap, unverified and still wrong on disk.
> T0.5 is closed. **T0.6 is the open item**: nothing in the 25.09 work has been *observed*
> to work, only observed to *start*.

### TIER 1 — correctness of the loop. Cheap, and each item is a single-line-class fix.

**T1.1 — Wire `TriggerDeath()` into the attack.**
*Precedes:* any playtest of the loop. *Why:* `GNCharacter.cpp:356-379` has **zero callers**;
`GNThreat.cpp:136` notifies the GameMode but not the player. Result today: the game-over BP
fires, but the player keeps walking, keeps making noise, and `OnDeath()` never plays.
*Fix shape:* in the `Attack` case of `SetState`, before `GM->NotifyPlayerDied()`, resolve the
player via `GM->GetPlayerCharacter()` and call `TriggerDeath()`. *Verify:* in PIE, the input
locks, the pawn stops, `OnDeath` fires.

**T1.2 — Give the dead player a real state: fix `TriggerDeath` order.**
*Precedes:* T1.1's verification. *Why:* `GNCharacter.cpp:368` calls `SetFlashlight(false)`
**after** `DisableInput` (`:366`), and `SetFlashlight` early-returns on `bDead` (`:219-222`) —
which is fine here because `bDead` is already true, but it means the `OnFlashlightToggled`
event and the `GM->NotifyFlashlightToggled` hop (`:230-236`) do **not** fire on death. Decide
deliberately whether the light should snap off audibly. *Small, but it is a real ordering
coupling.*

**T1.3 — Give the AI its hearing thresholds back (or delete them).**
*Precedes:* difficulty tuning, and `AI_TUNING.md`. *Why:* `LastNoiseLoudness = 1.0f` is
hard-coded at `GNThreat.cpp:164`, so `StalkHearingThreshold` (`GNThreat.h:45`) and
`ChargeHearingThreshold` (`:58`) are **read by nobody** and `LastNoiseLoudness` (`:168`) is
write-only. The sprint multiplier (3.0×) is emitted but cannot change any decision
(`GNCharacter.cpp:336-342` documents this as a known gap). *Two legitimate options:* (a) read
`Stimulus.StimulusStrength` into `LastNoiseLoudness` and honour both thresholds; (b) delete
all three. (a) is what the design wants — crouching and sprinting currently differ only in
whether Grandpa hears you at all, not in how urgently.

**T1.4 — Restore jumping, or delete the jump gaps from the Tower spec.**
*Precedes:* `L_TowerNight` Phase 3.2 (*"the 2.2 m gaps need a jump"*) and any chase with
verticality. *Why:* `GNCharacter.cpp:50-51` sets `JumpZVelocity = 0.0f` **and**
`AirControl = 0.0f`, with `bCanWalkOffLedges = false` (`:49`). The character cannot jump and
cannot fall off — so a 2.2 m gap is impassable, not soft-locked. `LEVELS_TOWER_HOMEDAWN_SPEC.md`
§3.2 and CHASE_2 both assume a jump. *Decide before blockout, not after* — the blockout
geometry depends on the answer.

**T1.5 — Decide the `r.PathTracing` / duplicate-cvar habit.**
*Precedes:* TIER 4 (settings menu). *Why:* `r.RayTracing=True` sits at both
`DefaultEngine.ini:100` and `:259`; `r.AntiAliasingMethod=4` at `:138`, `:258`,
`DefaultDeviceProfiles.ini:172` **and** `GNGameUserSettings.h:293`. Four authorities, one
value. Not a bug today; a trap for the next editor. Same owner as T0.1.

### TIER 2 — the mesh, and the one hard ordering constraint in the project

> ### ⚠ THE CONSTRAINT
> **Re-export + re-import must happen BEFORE any Chaos Cloth weight painting.**
> Cloth stiffness weights live on the SkeletalMesh asset and are bound to the import that
> was current when they were painted (`aaa_detail_execution_plan.md:103`, `:323-325`;
> `CAP_HOOD_RULING.md:106-108`). **Today the re-import is free — #15 has not been done, so
> there are no weights to lose. After the first paint it is not.** Paint first and you throw
> the paint away; re-import after painting and you throw it away. There is no order in which
> both survive except: re-import, then paint.

**T2.1 — Export `GN_Endo_v43.blend` → `Art\GN_Grandpa.fbx`. [E]**
*Precedes:* T2.2. *Why:* the FBX on disk is v39-era (14.09 23:01); the scene is v43 (25.09
23:41). FBX export settings for a skeletal mesh with 24 bones / 21 skin groups are documented
nowhere in `Research\` — **this is the one deliverable with no spec and no brief.**

**T2.2 — Re-import to `Content\GN_Character\GN_Grandpa`. [E]**
*Precedes:* T2.3, T2.4, and *everything* visual. *Why:* the live SkeletalMesh is 3 days stale.
*Verify, in this order, and do not skip:* 24 bones · 21 skin groups · 3 material slots
(`GN_Face` / `GN_Metal` / `GN_Cloth`) · 4 AnimSequences still bind · PhysicsAsset still valid ·
`antag_face_4k` still projects onto the face · **`mats=[]` on the face mask** — the known
import failure mode, documented in `AGENTS.md` §3.2.

**T2.3 — Re-run the eyes gate on the re-imported mesh. [E]**
*Precedes:* T2.4. *Why:* LO's rule is *use eyes after every iteration*, and the gate is the
orchestrator's native vision (`GRANDPA_VISUAL_QA.md:3-9`). No render or export before the
verdict. Frame from inside the play space, not the origin.

**T2.4 — Chaos Cloth weight painting. [E]** — **todo #15**
*Precedes:* nothing. *Must follow:* T2.3. *Why:* max stiffness on shoulders/chest, zero at
hem/hood edge, Cloth Config on the SkeletalMesh section, LOD0 only, frustum motion gate
(`aaa_detail_execution_plan.md:348`).
**⚠ And note the second landmine on this edge:** the hood has **no bone** and is **not a
separate object in UE** (`CAP_HOOD_RULING.md:96`). Any hood-specific motion needs a new bone
→ a re-export → **re-opens #15**. So the cap/hood ruling (T4.1) must land **before** T2.4, or
T2.4 may have to be redone.

**T2.5 — The material passes M / C / F / E. [E]**
*Precedes:* T2.4 per `aaa_detail_execution_plan.md:348` (*"All of M/C/F/E done BEFORE #15"*).
*Why:* materials cannot break the 4 AnimSequences or the PhysicsAsset; cloth config can
(sim-vs-PhysicsAsset conflicts). Materials first gives a stable base.

**T2.6 — [P] Fabricate the sound design.** No UE dependency; needs REAPER only.
*Precedes:* T4.3. ⚠ **Constraint:** output must stay **48 kHz / 16-bit / mono** —
`GNVoiceSubsystem.cpp:69-72` hard-rejects anything else — and any trim desyncs subtitles
unless `subtitles.json` durations are regenerated, because the fade curve uses the *manifest*
duration (`GNVoiceSubsystem.cpp:349-362`) while the audio length is computed correctly
(`:295`).

### TIER 3 — the two missing levels

**T3.1 — `L_TowerNight` Phase 0 preflight. [E]**
*Precedes:* everything in the Tower. *Why:* create from the **Empty** template and dump the
actor roster; assert no `Brush_0` / `TargetPoint_0` / `StaticMeshActor_N`
(`LEVELS_TOWER_HOMEDAWN_SPEC.md:801`). Then place one `NavMeshBoundsVolume` (centre
`(400,0,250)` cm, extent `(1600,1400,450)` cm, §2.8), confirm `RecastNavMesh-Default`,
place `BP_Threat_C_0` on Z0, add a `TargetPoint` per deck.
*Note:* `ThreatSpawnNavSnapRadius` already snaps the spawn onto the navmesh
(`GameMode.cpp:38-46`), so the spawn is forgiving — but the rest of his movement is not.

**T3.2 — [P] Source and licence the Tower's textures. No editor.**
*Precedes:* T3.3. *Why:* `megascans_asset_list.md` rows for §4.2/§4.3, plus the per-family
licence strings, which are the **#1 legal gap in the project**.
**⚠ Read `CLAIMS_LEDGER.md` row 8 first:** Fab Standard Licence ships in a commercial game
but **object-code-only**, Personal tier has a **$100 000 / 12-month revenue ceiling**, and
**CC-BY listings require attribution**. And row 8's §6.a landmine: Standard-Licence content
must not be combined with **CC BY-SA** — which the project's *believed* silero fallback is
(row 13, `UNVERIFIABLE`).

**T3.3 — Import textures + build the Substrate masters. [E]**
*Precedes:* T3.4. *Why:* §10.2 resolutions (tiling 1K, hero 2K, background 512, foliage 1K),
Nanite on for statics, `r.Substrate.ProjectClosuresPerPixel=4`
(`DefaultEngine.ini:198`), and `r.Substrate.EnableLayerSupport=False` (`:204`) → **one master
per family, no layer blends.** **Create the `MaterialParameterCollection` here** — this is
the Home's dependency.

**T3.4 — Blockout → real geometry → navmesh bake. [E]**
*Precedes:* T3.3. *Also gated on T1.4* (the jump decision) because §3.2's gap traversal is
part of blockout. *Why:* every blockout actor named `BLOCKOUT_*` so the scaffold is auditable
(§3.1), all replaced by §3.3, and a **non-zero `BLOCKOUT_*` count is a violation** (§3.3).
Bake with **no navmesh within 45 cm of any deck edge** and `Z0` as the highest deck he can
reach (§3.4) — that constraint is what BUG-T2's fix protects.

**T3.5 — Lighting + audio in the Tower. [E]**
*Precedes:* T3.6. *Why:* 7 lamps + 1 spot + sky + skylight + fog, **no fill** (§4.1) — the
Z0-lamp-up-the-shaft read is the level's image. Then `MS_Ambience` + 7 `ReverbVolume`s
(§4.3), with the bed and VO **dry** and only `SC_Footstep` / `SC_Whisper` sending. Then the 3
footstep surfaces + the vertical `MetalRattle` layer (§4.4).

**T3.6 — `BP_GrandpaNightGameMode_Tower`. [E]**
*Precedes:* T3.7. *Why:* set the 5 properties from §4.3 and make it the level override.
*Note:* `CloseProximityDistance` / `NearProximityDistance`
(`GrandpaNightGameMode.h:88-89` / `:91-92`) and `EGNProximity` (`GNGameTypes.h:29-35`) are
**dead code today** — they were built for exactly this audio-tier mixer and nothing reads
them. T3.5 is where they get wired. **Wire, do not delete** — `AI_TUNING.md:794-795` rules
explicitly, on the grounds that the level spec instructs designers to set them, so deleting
them makes the spec wrong. The proposed shape is `AI_TUNING.md:854`:
`EGNProximity GetProximityTier() const;` reading both properties.

**T3.7 — Tower PIE: the full climb. [E]**
*Precedes:* T3.8. *Why:* check the 4.5-min clock, proximity tiers at the intended decks, and
**that BUG-T1/T2/T3 are actually gone in play** — the first observation of fixes that have
only ever been read off the source. Then `stat GPU` / `unit` / `streaming` / `RHI` (§5.4):
**the first real measurement in the project**, replacing Megascans §7's `[INFERENCE]` VRAM
numbers.

**T3.8 — Tower eyes gate. [E]** — §7.1's 5 framings, from inside the play space.
*Precedes:* T3.9. *Why:* LO's rule. No render or export before the verdict.

**T3.9 — `L_HomeDawn`. [E]**
*Precedes:* **T3.8 must pass.** *Also precedes it:* T3.3's `MaterialParameterCollection`.
*Why:* the Tower spec self-declares `blockedBy` #4, and Phase 8 is gated on the Tower's Phase
7. Re-run the §0.1 placeholder audit (T3.1) on the new map.

### TIER 4 — the presentation layer. Largely parallel, one hard external blocker.

**T4.1 — ⭐ LO RULING: the cap/hood contradiction. [E]**
*Precedes:* **T2.4** (a hood bone would re-open the cloth paint) and **`SEQ_CS_FINALE`**.
*Why:* `GDD.md` §10 and §11 build the finale on Grandpa removing an object that `GDD.md` §8
deleted. `CAP_HOOD_RULING.md` is a 30 KB analysis reaching **Option A** (a `head`-bone
keyframe + a lighting cue, **no re-import, no cloth, no new asset**) and explicitly declines
to decide. **It is the reason `SEQ_CS_FINALE` cannot be authored.** Chase it first: it is one
line from LO and it has a large technical tail.

**T4.2 — UMG: HUD, settings menu, subtitles. [E]**
*Precedes:* T0.6 item 5 (settings must actually apply), and T4.6 for the subtitle widget.
*Why:* the settings menu is unblocked the moment `GNGameUserSettings` is in the binary —
`ApplyNonResolutionSettings` is an engine hook (`GNGameUserSettings.h:275`), so settings go
live with no game-side caller. *Wire the capability probes*: `IsDLSSAvailable()`,
`IsSelectedAAModeAvailable()`, `IsRayReconstructionAvailable()`, `IsHDRAvailable()` —
these exist precisely so the menu can grey out rows honestly.

**T4.3 — Wire the voice + subtitle layer. [E]**
*Precedes:* T4.2. *Why:* `PlayVoiceLine` has **no caller anywhere in `Source\`**
(`GNVoiceSubsystem.cpp:252`), and `UGNSubtitleWidget` **does not exist** — only a forward
declaration at `GNVoiceSubsystem.h:14`. `EnsureSubtitleWidget()` is an empty stub
(`:364-369`) that nothing calls.

⚠ **Amended after cross-lane review — take `GAMEPLAY_LOOP.md`'s option (a), it is better
than what I first wrote here.** `GAMEPLAY_LOOP.md:875-876` rules: build the subtitle widget
as a **`WBP_Subtitle` in UMG**, bound to `GetActiveSubtitle()` + `GetSubtitleFade()`, and
**`DELETE` `EnsureSubtitleWidget()` rather than filling it in.** Their reasoning: filling it
means `CreateWidget<UGNSubtitleWidget>` plus a whole new C++ class, which re-couples the
subsystem to UMG for no gain, whereas `GetActiveSubtitle()` / `GetSubtitleFade()`
(`GNVoiceSubsystem.h:110-115`) already expose everything a widget needs. I agree — my
original text said "build a subtitle widget class" and that was the worse call.

The four things to do: (1) **delete** `EnsureSubtitleWidget()` (`:135` decl, `:364-369` def);
(2) author `WBP_Subtitle` in UMG bound to the two BlueprintPure getters;
(3) give `PlayVoiceLine` at least one caller; (4) bind `OnLineFinished`
(`GNVoiceSubsystem.h:118-119`) — it currently has no subscriber anywhere in `Source\`.
Also decide whether the 13 non-`Voice\` WAVs under `Audio\SFX\` are reachable at all — they
are not, through this subsystem.

**T4.4 — Sound design + 7.1.4. [E]**
*Precedes:* T2.6. *Why:* config is **binary Resonance Audio** today
(`DefaultEngine.ini:28,30`); 7.1.4 is the goal, not the fact. `AudioMixerMaxChannels=96` and
`AudioSettings.MaxChannels=96` (`:312,328`) are already there; `AudioMaxChannels=32` (`:26`)
is the contested platform cap — see §5.

**T4.5 — HDR calibration screen. [E]**
*Precedes:* T0.6 item 5. *Why:* the whole API is on the parent class
(`GameUserSettings.h:598-620`, per `GNGameUserSettings.h:196-204`) and this class adds the
clamp policy (`MinPeakNits=300` … `MaxPeakNits=4000`, `GNGameUserSettings.h:318-321`) plus
the confirm/revert snapshot — which **must** exist, because a swapchain colorspace change can
black-flash.
⚠ **Blocker:** `IsHDRAvailable()` is expected **false** on this box — both attached panels
report no HDR (`GNGameUserSettings.h:206-209`). The calibration screen cannot be tested here.
`hdr_execution_plan.md`'s title also still says UE 5.8.2 and it cites a brief
(`hdr_nits_ue58.md`) that does not exist in `Research\`.

**T4.6 — Sequencer: `CS_INTRO` + `CS_MIDPOINT` + the Tower's own `SEQ_CHASE_2`. [E]**
*Precedes:* T4.1 **only for `CS_FINALE`**. *Why:* `CUTSCENE_SPECS.md:297` — shots 1, 2, 4, 5,
6, 7, 8 of the finale are independent of the ruling and can be authored now. Shot 3 is 8 s
of 90 s and is the one that waits. CHASE_2 is independent of the ruling entirely.

**T4.7 — CHASE_1 + CHASE_2 implementation. [E]**
*Precedes:* T1.4 (verticality) and T2.2 (the re-imported mesh must carry the animations).
*Why:* `SetChaseActive` is Blueprint-only with no C++ caller; the sprint block itself is
correct and single-path (`GNCharacter.cpp:135-168`) and needs only the gate opened from the
level. *Note the known gap:* the 3.0× sprint noise multiplier is emitted but cannot change
Grandpa's behaviour until T1.3 lands.

### TIER 5 — the art pass on the shipped levels. Last, because it is the most expensive and
depends on everything above.

**T5.1 — Source + import art for `L_ParkNight` and `L_FactoryNight`. [P] download, [E] import**
*Precedes:* T0.6, T3.2/T3.3's *method* (not the Tower), T4.4's SoundClasses.
*Why:* `Content\` holds **zero** imported art. This is a from-zero procurement, not an
upgrade. The two states the list must cover: **phases 1-3 rain/wet, phase 4 dawn/dry**
(`megascans_asset_list.md` §0) — the most commonly forgotten item in a rain-horror pass.
*Constraint:* 4566 MB texture pool on an 8 GB card, and `bGenerateNaniteFallbackMeshes=True`
(`DefaultEngine.ini:20`) is what makes it survivable.

**T5.2 — Retire the `L_ParkNight` template residue. [E]**
*Precedes:* nothing, but do it **before** T5.1 so the art lands on clean geometry.
*Why:* project rule §5 forbids greyboxes in shippable content, and
`LEVELS_TOWER_HOMEDAWN_SPEC.md:72` records the dispute. ⚠ **This is the one item I could not
settle from disk** — see §6.

**T5.3 — Delete the orphan `Content\L_ParkNight.umap`. [E]**
*Precedes:* an explicit decision from LO. *Why:* 41 103 B, 13.09, shadowing the live
103 678 B map. `GameDefaultMap` points at the right one (`DefaultEngine.ini:2`), so this is
not a load failure — it is a trap for whoever opens the wrong file
(`BUILD_REPORT.md:627-638`).

### TIER 6 — ship gates

**T6.1 — Full-loop PIE verification. [E]** — todo #12. *Precedes:* TIERs 1-4.
**T6.2 — First beta build + playthrough + LO's hand on it. [E]** — todo #13.
*Precedes:* T6.1, and **the licence work, which is not on this list because it is a different
lane's.**

---

## 4. The critical path to first playable beta

Everything on it is a hard predecessor of something else. Ignore the parallel work and this
is the shortest chain from "nothing runs" to "a human can play 0→1 of a night and see 6 AM".

```
T0.1 revert gc.AssetClustreringEnabled          ─┐  Config lane
T0.2 move 2 ECVF_ReadOnly cvars to launch flags  │
T0.3 drop r.Shadow.Virtual.ResolutionLevel       │
T0.4 r.NGX.DLSS.Preset=0                         │
                                                 ▼
T0.5 ✅ DONE 22:56:36 (was: highest-value action)
                                                 │
        ┌────────────────────────────────────────┼────────────────────────────┐
        ▼                                        ▼                            ▼
   T1.1 wire TriggerDeath()              T1.4 fix or delete jump     T2.1 export v43 FBX
        │                                        │                            │
        ▼                                        ▼                            ▼
   T3.1 L_TowerNight preflight [E]       T3.4 blockout (gated on T1.4)  T2.2 re-import [E]
        │                                        │                            │
        │                                        │                            ▼
        │                                        │                       T2.3 eyes gate [E]
        │                                        │                            │
        │                                        │                            ▼
        │                                        │                       T2.4 Chaos Cloth paint
        │                                        │                       (gated on T4.1 ruling)
        │                                        │                            │
        ▼                                        ▼                            │
   T3.3 import + Substrate masters ◄──────────────┘                            │
        │                                                                         │
        ▼                                                                         │
   T3.5 lighting + audio [E]                                                       │
        │                                                                         │
        ▼                                                                         │
   T3.6 BP_GrandpaNightGameMode_Tower [E]                                         │
        │                                                                         │
        ▼                                                                         │
   T3.7 Tower PIE: full climb  ←── FIRST OBSERVATION of BUG-T1/T2/T3 being fixed    │
        │                                                                         │
        ▼                                                                         │
   T3.8 Tower eyes gate [E]                                                        │
        │                                                                         │
        ▼                                                                         │
   T3.9 L_HomeDawn [E]                                                             │
        │                                                                         │
        └─────────────────────────────────────────────────────────────────────────┘
                                                 ▼
              T4.2 UMG  →  T4.3 voice/subtitles  →  T4.4 sound  →  T4.6 Sequencer
                                                 ▼
                                    T6.1 full-loop PIE  →  T6.2 beta + LO's hand
```

### 4.1 The three edges with the most teeth

1. **~~`T0.5` REBUILD → everything.~~ ✅ CLOSED at 25.09 22:56:36.** DLL 515 072 B, newer
   than every source file, loaded by the running editor, 4 PIE sessions on it. The
   `BUILD_REPORT.md:97-138` warning is stale. **The live edge is now `T0.6`:** nothing in the
   25.09 work has been *observed to work*, only *observed to start* — and there is no
   synthetic-input tool in this project to close items 1-4 of that checklist.
2. **`T2.3` eyes gate → `T2.4` cloth paint.** One-way, and irreversible in the wrong order.
   Paint first, re-import after, and the weights are gone. Re-import is free *today* only
   because #15 is unbuilt — that window closes the moment someone paints.
3. **`T4.1` LO's cap/hood ruling → `T2.4`.** If the ruling is "add a hood bone", the mesh
   needs a new bone, which needs a re-export, which **re-opens #15**. Get the ruling before
   the cloth paint, not after.

### 4.2 Longest pole, honestly

`T4.1` — one line of LO's decision, and it gates the ending *and* potentially the cloth
paint. It is also the cheapest thing on this list. **Chase it first.**

---

## 5. Parallelisable work

Safe to run concurrently with the critical path, given a lane each:

| Work | Why it parallelises | Owner boundary |
|---|---|---|
| **T0.1-T0.4** config fixes | No UE session needed to edit; verification needs a boot | `Config\` lane |
| **T3.2** download + licence the 239 assets | Pure network + reading. **The #1 legal gap in the project and it can run the whole time** | research/licensing lane |
| **T2.6** REAPER sound design | REAPER only, no editor | audio lane |
| **T4.1** the cap/hood ruling | Ask LO. Zero compute | any lane |
| **T4.6 / `CUTSCENE_SPECS.md` shots 1,2,4-8** | Sequencer authoring, independent of the ruling | Sequencer lane |
| **`LORE.md` → dialogue** | No UE dependency | writing lane |
| **T2.5 materials** after T2.2 | Editor, but no dependency on the Tower | art lane |
| **Licence clearance of the 44 voice lines** | The XTTS-v2 output is **CPML, non-commercial** (`CLAIMS_LEDGER.md` row 12 — the restriction reaches *outputs*, and the licence text is only on the Wayback Machine). Not a beta blocker; **is** a shipping blocker | legal/provenance lane |
| **`hdr_nits_ue58.md`** | Does not exist and `hdr_execution_plan.md` cites it. Either write it or strike the citation | research lane |

---

## 6. Open questions I could not answer from disk

| Question | Status |
|---|---|
| Is `L_ParkNight`'s world-origin sector greybox or built park? | **UNRESOLVED, and it is LO's call.** `rt_evidence.md:152-160` says template leftovers; LO says hand-built park. The only artifact is `Research\.actors_raw.txt` dated **15.09 03:45**, ten days before the live map was re-saved (25.09 20:01). T5.2 cannot be scoped until this is answered. |
| Does the 25.09 source snapshot compile? | ✅ **YES — answered at 22:56:36.** DLL 515 072 B, no source file newer than it, 4 PIE sessions. Whether it *behaves* is still `UNVERIFIED` (T0.6). |
| What are the correct FBX export settings for this rig? | **No spec exists.** `Research\` has no Blender→UE export brief (`AGENTS.md` §4 item 4 says so). T2.1 has to be written as it is done. |
| `AudioMaxChannels` — 32 or 96? | **Unresolved disagreement between two live documents.** Shipped 32 (`DefaultEngine.ini:26`); `audio_execution_plan.md` §2.4/R1 says 96 and marks its own reasoning `[UNCITED]`. `BUILD_REPORT.md:640-676` declines to settle it. One of them is wrong. |
| Does the GTX 1080 Low tier work? | **No.** `DefaultEngine.ini:15-18` targets SM6 only, `:18` removes D3D11 SM5. `SCALABILITY_TIERS.md` §1 says no config value changes it; `CLAIMS_LEDGER.md` row 17 marks that absolute **`UNVERIFIED`** and corrects the framing to *"the project* targets SM6 only — UE 5.8 still ships an SM5 platform with Nanite and RT stripped". **The Low tier is dead either way. LO should either re-scope it or stop listing it.** |
| What is the actual cause of the 14.09 GPU crashes? | **`UNVERIFIED`.** `.nv-gpudmp` never opened. `gpu_crash_rt_stability_audit.md` §1 is `Outcome-2-CONDITIONAL`; its RT-off control run has never happened, so there is no A/B. What it *did* settle: VRAM is conclusively not the cause. |
