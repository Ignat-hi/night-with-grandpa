# W19 docs-topic-ai — truth pass of `docs/topic/ai-and-npc.md`

Date: 2026-12-09. HEAD `820b5bf`. Lane: `docs-topic-ai`. Read-only except the two owned files.
No editor, no UBT, no MCP, no commit. Status of record consulted: `docs/ROADMAP.md`.

**Files written**
- `E:\GNight\docs\topic\ai-and-npc.md` — full truth pass, old pointers kept as history where they
  were wrong, retractions preserved as retractions.
- This receipt.

**Method.** Every `file:line` in the new document was produced by a command run in this session:
`Read` / `Grep` on the project tree, `sed`/`grep` on the UE 5.9 engine tree, `ls -la` for sizes,
and `grep`/`sed` on the named logs and receipts. No citation was inherited from a brief, from
`AGENTS.md`, or from the previous version of the file. Where a fact could not be re-measured it is
marked `UNVERIFIED` or `history` in the document.

⚠ **The worktree moved during this pass.** `GNThreat.cpp` was edited by other lanes while this
lane measured it (e.g. the capsule line shifted `:891` → `:892`, the perception handler
`:2090` → `:2092`, then again by the end of the pass). The document therefore cites **HEAD
`820b5bf`** numbers as the stable anchor and marks live-worktree snapshots as such. The table
below gives the HEAD value first and the worktree snapshot in parentheses where they differ.

---

## 1. Required corrections

| # | Claim | Old value (before this pass) | New value (measured 2026-12-09) | Evidence |
|---|---|---|---|---|
| 1 | Navmesh config pointers | `Config/DefaultEngine.ini` **938 lines**; header `:890`, `!SupportedAgents=ClearArray` `:935`, `+SupportedAgents` `:936`, `bForceRebuildOnLoad` `:888`, wrong Recast pair `:841-843` | **979 lines**; header **`:931`**, ClearArray **`:976`**, entry **`:977`**, `bForceRebuildOnLoad=True` **`:929`**, right-section Recast header **`:872`** + pair **`:873-874`**, section comment **`:864`** | `Grep` on `E:\GNight\Config\DefaultEngine.ini`; `wc -l` = 979 |
| 2 | Threat capsule line | `GNThreat.cpp:891` | **worktree `:892`; HEAD `:891`** (one line of staged-hold code moved it) | `grep -n InitCapsuleSize Source/GrandpaNight/GNThreat.cpp` → `892`; `git show HEAD:…GNThreat.cpp` → `891` |
| 3 | Player capsule line | `Character/GNCharacter.cpp:54` (worktree; HEAD `:47`) | **`:55` at HEAD and worktree** (file unmodified in this tree) | `git show HEAD:…GNCharacter.cpp` and worktree grep both → `55` |
| 4 | Cloth asset state | "E1 repair exists only in the working tree; committed blob still pre-E1 1 401 344 B"; `SimConstraintsAreAuthored` red at HEAD | **1 406 888 B on disk, mtime 2026-12-07 11:52; `git status Content/GN_Character/` is clean** — the repair is committed; fresh-process `Result={Success}` | `ls -la Content/GN_Character/CA_GN_Cloak.uasset`; `_staging/roadmap/e1_cloth_receipt.md` §2-§4; `_staging/testrun_w99e1_nullrhi.log.copy:3864`/`:3866` |
| 5 | Cloth pre-state counts | `tethers=3023 untethered=693 bad_anchor=3023` (quoted, not read) | Same numbers, now read directly at `_staging/testrun_w99w5_nullrhi.log:3878`, `Result={Fail}` at `:3876` | `sed -n '3874,3880p'` |
| 6 | Mesh scale wording | "the 325.1 cm asset is unchanged and the 0.5906 → 0.60289 factor absorbs it" treated as current | **1.0777 = 196 / 181.8651**; the `325.1 cm` / `0.5906` / "1.7x oversized" wording is marked **HISTORY** (it survives in stale source comments at `GNThreat.cpp:878` and `:1242` at HEAD) | `_staging/testrun_gate_final_rhi.log.copy:4832` `threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm`; `_staging/unitsfix_probe_before.json` data `mesh_height_cm=181.8651`, `bone_count=25` |
| 7 | PhysicsAsset | "2 bodies (`pelvis`, `spine_03`) on 24 bones; `CharacterMesh` is `QueryOnly`; a `GN_Endoskeleton` profile in `Config/` is required" | **v43 asset exists: `GN_Grandpa_v43_PhysicsAsset.uasset`, 32 699 B, 18 bodies / 17 constraints, saved + fresh-process `READBACK-PASS`**; old 2-body asset remains 5 183 B; **collision now `QueryAndPhysics` + `Pawn → Block` at runtime**; `GN_Endoskeleton` absent but no longer required (engine `PhysicsActor` base + six-channel table in code) | `ls -la`; `_staging/roadmap/w18/w18_wave_receipt.md:466-480`, `:497-505`; `GNThreat.cpp:1020`/`:1056`/`:1108-1113` (HEAD); `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3709`; 6 tests Success `_staging/testrun_w18merged_nullrhi.log.copy:6925`/`:6932`/`:6955`/`:6976`/`:6986`/`:7004` |
| 8 | AI ladder | No ladder status in the doc; `AGENTS.md` carried "only `Wander` is reachable at runtime" | **Observed**: Charge **58.1 s**, Stalk **82.4 s** in the 5.9 PIE night; Charge from one real sprint footstep in the packaged build | `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3885`/`:3965`; `_staging/w92_runC.log:2055` → `:2059` → `:2071` |
| 9 | Ladder coverage caveat | none | **Stalk in a real run + hearing range/occlusion remain `UNVERIFIED`** (w92's walk step at 0.5500 did not promote; the line has no distance) | `_staging/w92_runC.log:2025` |
| 10 | Derivation (35/144 fallback, wrong-section no-op) | present | **Kept verbatim in substance**, engine anchors re-read: `NavigationTypes.cpp:26-27`, `NavigationTypes.h:540`, `NavigationSystem.h:423`, `RecastNavMesh.cpp:4776-4782`, `NavMeshBoundsVolume.h:22`; `GetNavDataForProps` re-pointed to `NavigationSystem.cpp:2344` (definition) + `:2362-2417` (`BestFitNavAgent`) | engine reads this session |

## 2. Additional corrections found (not in the brief)

| # | Claim | Old | New | Evidence |
|---|---|---|---|---|
| 11 | v43 mesh swap pointers | `GNThreat.cpp:1171-1172`, `:1187`, `:1191` (the old doc's set) | **HEAD is the same set** (`:1171-1172` path, `:1187` load, `:1191` `SetSkeletalMesh`); the live worktree read `:1172-1173`/`:1188`/`:1192` | grep at HEAD and worktree |
| 12 | `IsAlreadyBound` guard | `:1495-1497` (old doc, labelled worktree) | **correct at HEAD** (`:1495` `IsAlreadyBound`, `:1497` `AddDynamic`); the live worktree read `:1516-1519` | `git show HEAD` + worktree grep |
| 13 | `bHasEnteredState` | described, no line | **HEAD `:1690` / `:1694`, header `:413`** (worktree snapshot `:1825`/`:1829`/`:555`) | `git show HEAD` + worktree grep |
| 14 | `bLooping` Charge row | "already `true` at `GNThreat.cpp:1706`" | **HEAD: Charge arm `:1821`, Attack `:1826`, `PlayAnim` `:1840`; Wander loop call `:1587`** (worktree snapshot `:1956`/`:1961`/`:1975`/`:1722`) | `git show HEAD` + read of the resolver |
| 15 | Perception site / thresholds | (AGENTS-level) `:1759` etc. | **HEAD: `OnPerceptionUpdated` `:1955`; gates `:1988-1989`; thresholds `GNThreat.h:50`/`:66`/`:99`; noise sites `GNCharacter.cpp:2957`/`:2962`** | `git show HEAD` + grep |
| 16 | Test count | "270 tests found at HEAD" | **356 found / 355 Success / 1 Fail (`-nullrhi`)** and **363/362/1 (RHI)**, merged w18 tree, 2026-12-09 | `docs/ROADMAP.md` §2 |
| 17 | `.blend` count | 43 | **52** in `Art/WIP` | `ls Art/WIP/*.blend | wc -l` |
| 18 | `GN_Grandpa_v43.uasset` size | 8 135 357 B, mtime Dec 6 19:56 | **8 135 374 B, mtime 2026-12-09 14:48** (E4 re-saved the mesh to link the new physics asset) | `ls -la` |
| 19 | `GN_Grandpa.uasset` size | 77 400 936 B | **77 400 998 B, mtime Dec 6 19:56** | `ls -la` |
| 20 | Tower/Home coverage | "coverage fraction and island count remain `UNVERIFIED` for both levels" | **Measured, with sampling bands: park 441/441 islands 1 adjacency 840 at `z=[20.0..290.0]`; home 418/441 islands 1 adjacency 792 at `z=[0.0..260.0]`; tower 441/441 islands 1 adjacency 840 on ONE sampled plane `z=[-20.0..-20.0]`.** Tower coverage is **z-dependent and NOT closed** — see row 21 | `_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:3696` / `:4199` / `:4231`, summaries `:4235`-`:4237` (re-opened this session); `_staging/roadmap/editor_wave_receipt.md:308-321`, `:334` |
| 21 | Tower z=1050 probe | not in the doc | **`tested=441 on_mesh=0` with `query_extent=300`** against 441/441 at the single plane `z=-20.0` — recorded as **z-dependent coverage, a conflict awaiting the w19 multi-plane nav probe**, not a closure | `_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843`; `_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:4199` |
| 22 | 5.9 nav bake receipt | only the 5.8-era `Saved\Logs\…:3024` text | **`_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3288`** `RebuildAll building NavData … agent radius 44.0.` in the PIE world | grep |
| 23 | Physics tests | "uncompiled" (w17 receipt §8) | **17 `GrandpaNight.PhysicsAsset.*` tests, all Success** in the merged w18 run | `grep -c` = 17 on `_staging/testrun_w18merged_nullrhi.log.copy`; 0 `Result={Fail}` |
| 24 | Staged hold | absent | HEAD `GNThreat.h:219` (`BeginStagedHold`) / `:225` (`EndStagedHold`) / `:439` (`bool bStagedHold`); impl `GNThreat.cpp:1547`/`:1594`; gates `OnPerceptionUpdated` at `:1962` | `git show HEAD` + grep |

## 3. Retractions preserved (not deleted)

- §2.1 "no agent value serialised" — kept as the **pre-2026-09-29 state**, with the
  `NAV_VALIDATION.md:563-566` measurement quoted as history.
- §2.4 "Nothing is authored yet" — retracted, with the four-generation pointer history preserved.
- §2.5 "Tower and Home bake no navmesh" — retracted, both bake on 5.9.
- §2.5 `both-on-navmesh-but-no-path` / "he never moves" — kept as retracted diagnoses.
- §5.2 "no cloth simulation asset exists" — kept as the 2026-09-30 record.
- §5.2a "Chaos Cloth is NOT STARTED" — kept as the 2026-10-03 record.
- §5.3 hood seam and blend-mode impossibility — kept as the historical geometry argument, with
  the 2026-12-07 correction that the hood exists in the character mesh.
- §5.4 pin-weight/vertex-colour measurements — kept as history, explicitly superseded by E1.
- §6 "PIE has never run" — kept as the retracted method note.

## 4. Reported, not edited (outside this lane's ownership)

1. **`docs/ROADMAP.md` §6.1 navmesh pointer set is stale.** It says the ini is **938 lines** with
   `:888` `bForceRebuildOnLoad`, `:890` header, `:935-936`, Recast `:841-843`. Measured now:
   **979 lines**, `:929`, `:931`, `:976-977`, Recast `:872-874`. The values are unchanged; the
   file grew.
2. **`docs/ROADMAP.md` P1-9's closing sentence is stale.** It says *"the `GN_Endoskeleton`
   collision-profile line in `Config/` and the `GNThreat.cpp` profile-name flip —
   `CharacterMesh` remains `QueryOnly` and would still ignore the player"*. At HEAD the profile
   flip is **done**: `ApplyEndoskeletonCollision()` (`GNThreat.cpp:1020` at HEAD) sets the engine
   `PhysicsActor` base and narrows `ECC_Pawn → Block` (`:1108`); PIE logs
   `enabled=3 objectType=5 pawn=2` (`w10a_night2…:3709`); `MeshBlocksPawnOnly` and five siblings
   are **Success** in the merged suite. The `GN_Endoskeleton` profile is absent but the
   implemented route replaced it. **The brief's item 3 ("CharacterMesh QueryOnly→Pawn still
   owed") is refuted by the same evidence.**
3. **The source comments at `GNThreat.cpp:878` and `:1242` (HEAD) still carry the pre-reimport
   `325.1 cm` / `0.5906` arithmetic.** The runtime measurement is 1.0777 (181.9 cm). The doc now
   cites the log, not the comments; the comments are a source-lane fix, not a docs fix.

## 5. UNVERIFIED left in the document

- The Blender-side rig inventory (§3.1-§3.2) — last measured 2026-09/10, no Blender run this
  session. Section banner says so.
- `AnimationData.AnimToPlay` behaviour on 5.9 — the 5.8 measurement stands, 5.9 not re-checked.
- Stalk in a real run, hearing range/occlusion (§1.3).
- Tower coverage above the ground plane — the 441/441 survey sampled only `z=[-20.0..-20.0]`, and
  a z=1050 probe reads 0/441; the w19 multi-plane nav probe is owed.
- The four `NAV_VALIDATION.md` §11 volume defects — recorded, not re-measured on 5.9.

## 6. Verification performed

- `wc -l Config/DefaultEngine.ini` = **979**; all navmesh pointers re-derived by `Grep`.
- Engine anchors re-read from `E:\fortnite\UE_5.9`: `NavigationTypes.cpp:26-27`,
  `NavigationTypes.h:540`, `NavigationSystem.h:423`, `NavigationSystem.cpp:2344`/`:2362-2417`,
  `RecastNavMesh.cpp:4776-4782`, `NavMeshBoundsVolume.h:22`.
- Source pointers re-derived by `grep -n` on `GNThreat.cpp`, `GNThreat.h`, `GNCharacter.cpp`;
  HEAD-vs-worktree delta checked with `git show HEAD:…` and `git diff --stat` (GNThreat.cpp
  +149 lines in the worktree).
- Log lines quoted were read in this session (`sed`/`grep`), not inherited: `w10a_night2` `:3288`,
  `:3709`, `:3885`, `:3965`; `w10a_editor_20261208-034657.log.copy:3696`, `:4199`, `:4231`,
  `:4235`-`:4237`; `testrun_gate_final_rhi.log.copy:4832`; `w92_runC.log:2025`,
  `:2055`, `:2059`, `:2071`; `testrun_w99e1_nullrhi.log.copy:3864`/`:3866`;
  `testrun_w99w5_nullrhi.log:3876`/`:3878`; `w18_e7_probes_…:2843`.
- Suite receipts read from the logs: 17/17 `GrandpaNight.PhysicsAsset.*` Success, 0 Fail;
  6/6 `NightWithGrandpa.GNThreat.Collision.*` Success.
- File sizes measured with `ls -la`: `CA_GN_Cloak.uasset` 1 406 888 B; `GN_Grandpa_v43_PhysicsAsset`
  32 699 B; `GN_Grandpa_PhysicsAsset` 5 183 B; `GN_Cloth` 11 921 B; `GN_Grandpa_v43` 8 135 374 B;
  `GN_Grandpa` 77 400 998 B.
