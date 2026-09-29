# Why `L_HomeDawn` Never Bakes Its Navmesh

**Date:** 2026-09-29
**Lane:** read-only diagnostic. No editor, no build, no MCP. One new file created; nothing else touched.
**Engine source read:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\NavigationSystem\` (present on disk — 105 `.cpp`/`.h`).

---

## 1. ROOT CAUSE

`L_HomeDawn`'s `RecastNavMesh-Default` actor has **`bForceRebuildOnLoad = false`**, because that
property is **not serialized in the package at all** — its name-table entry and its tagged
`BoolProperty` are both absent from `L_HomeDawn.umap`, so the actor keeps the class default from
`NavigationData.cpp:181` (`bForceRebuildOnLoad(false)`). The Recast bake on level load is gated by
exactly that flag: `NavigationSystem.cpp:4860` computes
`bShouldRebuildAll = (!bIsLoadTime || NavData->NeedsRebuildOnLoad()) && (!bIsInGame || NavData->SupportsRuntimeGeneration()) && (BuildBounds.IsValid == 0)`,
and `NavigationData.h:680` defines `NeedsRebuildOnLoad() { return bForceRebuildOnLoad || bRequiresInitialRebuild; }`.
On a map load `bIsLoadTime == true`, so the first clause is `false || NeedsRebuildOnLoad()` → **false**,
and the build is skipped. The skip is **silent**: the "not rebuilding" branch at
`NavigationSystem.cpp:4874` logs at **`Verbose`**, not `Display`, so the only line that would explain
the absence is invisible at default verbosity. That is precisely why the symptom is *zero*
`LogNavigationDataBuild` lines rather than a failed build. `bRequiresInitialRebuild` cannot rescue it —
it is a **non-UPROPERTY** runtime field (`NavigationData.h:590`), initialised `false`
(`NavigationData.cpp:186`) and only set by `MarkRequiresInitialRebuild()` at
`NavigationSystem.cpp:4677` for nav data *spawned at runtime*, which is not the case for a nav data
actor that is serialized in the level.

**The evidence that distinguishes this from every alternative** is a 4-for-4 correlation with no
exceptions. Decoding the actual serialized bytes:

| Level | `bForceRebuildOnLoad` in package | Decoded value | Bakes on load? |
|---|---|---|---|
| `L_ParkNight` | tagged `BoolProperty` at byte **126721** | Flags `0x10` = `BoolTrue` → **TRUE** | **YES** |
| `L_FactoryNight` | tagged `BoolProperty` at byte **174212** | Flags `0x10` = `BoolTrue` → **TRUE** | **YES** |
| `L_TowerNight` | **absent** | CDO default → **FALSE** | **NO** |
| `L_HomeDawn` | **absent** | CDO default → **FALSE** | **NO** |

The byte-level decode is not a guess. The tagged-property layout was confirmed from
`CoreUObject/Private/UObject/PropertyTag.cpp:457-490`: `Size` (int32), then `PropertyTagFlags`
(uint8), and — critically — **a `BoolProperty` carries no payload bytes at all**; its value is the
`BoolTrue = 0x10` bit inside that flags byte (`PropertyTag.cpp:34`, set at `:484-487`, read back at
`:499`). The name table record layout was confirmed empirically against a known name
(`int32 length` *including* the null terminator, chars, `0x00`, 4-byte hash; e.g. `bCanWalk` =
len 9 at byte 1397, `bForceRebuildOnLoad` = len 20 at byte 1469).

**This corrects a premise in the brief.** The brief states Tower and Factory "both DO bake". The
log evidence shows **Tower does not bake either** — see the table in §2. Tower and Home are the same
defect, and the fix must be applied to both. The brief's Tower reading (`Recast bounds z[-20,2210]`)
came from a session where Tower was baked by some other trigger, not from load-time behaviour.

---

## 2. EVIDENCE TABLE

| | `L_ParkNight` | `L_FactoryNight` | `L_TowerNight` | `L_HomeDawn` |
|---|---|---|---|---|
| `.umap` size | 216 250 B | 263 119 B | 156 333 B | 145 245 B |
| `RecastNavMesh-Default` in package | yes | yes | yes | yes |
| `NavMeshBoundsVolume` count | 1 | 1 | 1 | 1 |
| Bounds volume name | `NavMeshBounds_Park` | `NavMeshBounds_Factory` | `NavMeshBoundsVolume_Tower` | `NavMeshBoundsVolume_Home` |
| `bForceRebuildOnLoad` serialized | **yes, byte 126721** | **yes, byte 174212** | **no** | **no** |
| Decoded value | **TRUE** | **TRUE** | **FALSE** (CDO) | **FALSE** (CDO) |
| `RuntimeGeneration` serialized | no | no | no | **yes, `ERuntimeGenerationType::Dynamic`** |
| Build attempted on load | **YES** | **YES** | **NO** | **NO** |
| Bake time on load | 0.03 s load / 9.58 s tiles | 0.00 s load / 8.87 s tiles | — | — |

**Per-load build evidence — `Saved/Logs/NightWithGrandpa-backup-2026.09.29-14.28.43.log`**, one
editor session, all four maps opened in sequence. Every `MAP LOAD` is paired with what followed:

| log line | map loaded | `RebuildAll building NavData` followed? |
|---|---|---|
| `:2996` | `L_ParkNight` | **yes — `:3024`**, `agent radius 44.0`; `:3025` load 0.03 s; `:3251` tiles 9.58 s |
| `:3222` | `L_FactoryNight` | **yes — `:3241`**, `:3244` load 0.00 s; `:3251` tiles 9.58 s |
| `:3272` | `L_TowerNight` | **no** — only `:3274` `LogCrowdFollowing` |
| `:3303` | `L_HomeDawn` | **no** |
| `:3361` | `L_TowerNight` | **no** — only `:3363` |
| `:3436` | `L_HomeDawn` | **no** |
| `:3515` | `L_FactoryNight` | **yes — `:3525`**, `:3526` load 0.00 s; `:3533` tiles 8.87 s |
| `:3544` | `L_TowerNight` | **no** — only `:3546` |
| `:3570` | `L_HomeDawn` | **no** |
| `:3593` | `L_ParkNight` | **yes — `:3603`**, `:3604` load 0.00 s; `:3611` tiles 8.87 s |
| `:3627` | `L_HomeDawn` | **no** |

Park 3/3, Factory 2/2, Tower 0/3, Home 0/4. This is a controlled A/B inside one process — same
engine, same config, same session.

**The dedicated Home boot** — `NightWithGrandpa-backup-2026.09.29-14.30.22.log` (3253 lines) was
launched *directly onto* Home: `:33` and `:590` show
`/Game/GrandpaNight/Maps/L_HomeDawn -ModelContextProtocolStartServer -ModelContextProtocolPort=8000`,
`:2997` `Cmd: MAP LOAD FILE="E:/GNight/Content/GrandpaNight/Maps/L_HomeDawn.umap"`. It contains
**zero** lines matching `LogNavigationDataBuild` **and zero** matching `LogNavigation` — not even
`UNavigationSystemV1::Build started...` from `NavigationSystem.cpp:4445`, which is emitted before
any gate is evaluated. Confirmed by line-hit count (not `.Matches.Count`) over
`[System.IO.File]::ReadAllLines`, per the machine's known `Select-String` trap.

**Config state — `Config/DefaultEngine.ini`:**
- `:772` `[/Script/NavigationSystem.NavigationSystemV1]`
- `:775` `bAutoCreateNavigationData=True`
- `:777` `bAllowClientSideNavigation=False`
- `:800` `bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=True` (deliberate, per the
  comment at `:780-799`; not a differentiator — it is global and Park bakes under it)
- `:801` `bInitialBuildingLocked=False`
- `:817` `!SupportedAgents=ClearArray`
- `:818` `+SupportedAgents=(Name="Default",...,AgentRadius=44.000000,AgentHeight=192.000000,...)`
- `:766-770` `[/Script/NavigationSystem.RecastNavMesh]` — Agent values only; **no**
  `bForceRebuildOnLoad` line, so the config default is unset and the CDO default (`false`) stands.
- No `RuntimeGeneration` line anywhere in the config.

These are all **global**, so none can explain a per-level difference. `Config/DefaultGame.ini` (11
lines) contains only `AssetManagerSettings` and `ProjectPackagingSettings` — no map or nav overrides.
`DefaultEngine.ini:2-3` set `GameDefaultMap` and `EditorStartupMap` both to `L_ParkNight`; `:4`
`GlobalDefaultGameMode=/Script/GrandpaNight.GrandpaNightGameMode`.

---

## 3. RANKED ALTERNATIVES — RULED OUT

1. **Enclosed geometry (walls + ceiling + roof sealing the courtyard).** *The most plausible story,
   and wrong.* Checked: Recast voxelisation is a *downstream* consequence of the build running. The
   gate at `NavigationSystem.cpp:4860` returns **before** `NavData->RebuildAll()` is ever called, so
   no geometry is ever examined. Also, a fully-enclosed interior is exactly what a navmesh is *for* —
   that it produces 0 tiles would still leave a `RebuildAll building NavData` line at `:4863`. The
   observed symptom is the *absence of the attempt*, which geometry cannot cause. Not the cause.

2. **`RecastNavMesh-Default` missing or orphaned in Home's package.** Checked by decoding all four
   `.umap` name tables: `RecastNavMesh`, `RecastNavMesh-Default`, `Default__RecastNavMesh`,
   `NavigationSystemV1`, `NavigationSystemConfig`, `NavMeshBoundsVolume`, `NavMeshResolutionParams`
   are present in **all four**. Home has exactly one bounds volume, `NavMeshBoundsVolume_Home`, and
   one `RecastNavMesh-Default`. Structurally Home is identical to Park. Not the cause.

3. **The `NavMeshBounds_Park` vs `NavMeshBoundsVolume_Home` naming difference.** Checked: this is
   purely cosmetic. `ANavMeshBoundsVolume` registration is by class, not by name
   (`NavigationSystem.cpp:4404` iterates `TActorIterator<ANavMeshBoundsVolume>`), and
   `PostRegisterAllComponents` is the hook (`NavMeshBoundsVolume.h:29`). All four volumes have a
   non-empty brush — Home's measured `x[-3900,4700] y[-4300,4300] z[-200,700]` covers the threat
   spawn at (700,700,92). Not the cause.

4. **Stale or missing baked navmesh cache.** Checked: `Glob Content/**/*BuiltData*` → **no files
   anywhere in `Content/`**, and byte-scan for `NavMeshTiles` / `TileBounds` / `PolyRefs` → **0 hits
   in all four** `.umap` files. No level carries a persisted navmesh, so all four bake purely from
   geometry at load time. There is no cache that Home is missing. Not the cause.

5. **Navigation build lock (`AsyncLoadLock`, flag 0x20).** Checked the code at
   `NavigationSystem.cpp:4456-4462`. This is a genuine early-return that also produces no
   `LogNavigationDataBuild` output — but it logs under `LogNavigation` at **Warning**, and it is
   *global*, held only during async load. Park baked repeatedly in the very same session
   (`14.28.43` `:3024`, `:3241`, `:3525`, `:3603`), so no lock was in force for those. Also, the
   lock path is `Build()`, not the `RebuildAll(bIsLoadTime=true)` path that is the load-time
   trigger (`NavigationSystem.cpp:1511-1515`). Not the cause — though note it is the one *other*
   silent path, and the fix below should be verified against it.

6. **`SupportedAgents` array / agent size.** Checked: authored correctly at
   `DefaultEngine.ini:817-818` (44/192, with the mandatory `!ClearArray`). The successful bakes in
   the same session log `agent radius 44.0` (`:3024`, `:3241`, `:3525`, `:3603`), proving the
   agent config resolves. A per-level agent mismatch could not exist — it is global. Not the cause.

7. **`RuntimeGeneration` serialized as `Dynamic` in Home only.** Checked and confirmed present, but
   **this makes Home *more* permissive, not less**: `ARecastNavMesh::SupportsRuntimeGeneration()`
   returns `(RuntimeGeneration != Static) || RequiresInitialRebuild()`
   (`Private/NavMesh/RecastNavMesh.cpp:4382`), and `Dynamic != Static`, so it returns **true** —
   the clause `!bIsInGame || SupportsRuntimeGeneration()` at `:4860` **passes**. It also cannot
   affect the editor load path, where `bIsInGame` is false and that clause is short-circuited true
   regardless. A red herring worth recording, because it is the only other per-level nav difference
   in the packages. Not the cause.

8. **A `NavModifierVolume` in Home blocking the bake.** Checked: Home uniquely contains
   `NavModifierVolume`, `Default__NavModifierVolume` and `NavModifier_Well_Null`. A nav-modifier
   volume nulls an area *after* the generator runs; it cannot prevent the build from starting, and
   cannot suppress the `RebuildAll building NavData` line. Not the cause. (It may still matter
   *after* the fix, by excluding area around the well — see §6.)

9. **Missing `bAutoCreateNavigationData` or a per-map config exclusion.** Checked: `:775` is `True`;
   a scan of every `.ini` in `Config/` for map-specific or navigation sections returned only
   `DefaultEngine.ini:766` and `:772`. No per-level override exists. Not the cause.

---

## 4. THE FIX

**This is a level edit, not a config edit.** The value lives on the `RecastNavMesh-Default` actor
inside `L_HomeDawn.umap` and cannot be set per-level from `.ini` (there is no
`[/Script/NavigationSystem.RecastNavMesh.L_HomeDawn]`-style per-level override mechanism for an
actor's non-CDO instance). Setting it globally in `DefaultEngine.ini` would change the CDO for all
four levels and would be a heavier, riskier change than the two-checkbox fix.

**In the editor, for each of `L_HomeDawn` and `L_TowerNight`:**

1. Open the map.
2. Select the `RecastNavMesh-Default` actor (World Outliner → search `RecastNavMesh`; it has empty
   bounds, so `P` / F2 selection is the reliable way — do not try to click it in the viewport).
3. In the **Details** panel, expand **Runtime**.
4. Tick **`Force Rebuild On Load`** (`bForceRebuildOnLoad`).
5. Save the level (`Ctrl+S`).
6. Reopen the level and confirm the log now contains
   `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`

This is the minimal change: it flips the single flag that `NavigationData.h:680` reads and that
`NavigationSystem.cpp:4860` gates on, bringing both levels to byte-level parity with
`L_ParkNight` and `L_FactoryNight`, which is the configuration already proven to work four times in
one session.

**Optional, only if a bake still does not start after the flag is set** (it should not be needed):
the editor's Build Paths (`Build → Build Paths`, or the `Ctrl+Shift+B` nav rebuild) bypasses the
load-time gate entirely by calling `Build()` directly.

**Do NOT** set `bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=False` at
`DefaultEngine.ini:800`. That is the obvious one-key config "fix" and it is explicitly wrong — the
rationale is documented in the file's own comment at `:780-799`: the lock is only released once
`FAssetCompilingManager` finishes, so a bake can run against a half-compiled level and, because
levels are saved right after baking, the stale result gets written to the `.umap` and outlives the
session.

---

## 5. UNVERIFIED

- **PIE behaviour after the fix.** `14.28.43` contains **no** PIE markers at all (searched for
  `PlayInEditor|PIE: |LogPlayLevel|Play in editor` → 0 hits), so all evidence above is from
  **editor map loads**, not from PIE. The brief's PIE observations
  (`no-polygon-within-max-ladder-extent`, `attempt 1/10` → `attempt 2/10`) are consistent with an
  empty navmesh but I could not independently confirm them, and I could not verify that PIE
  navigation for Home will recover once the editor load bakes. In PIE the build is additionally
  reachable via `NavigationSystem.cpp:1436` and gated by
  `IsAllowedToRebuild()` (`:5419-5424`, requires `DoesAnyNavDataSupportRuntimeGeneration()`), which
  is a **second, separate** path. Home's `RuntimeGeneration = Dynamic` satisfies it, so PIE should
  follow — but that is inference, not measurement. **Verify in PIE separately.**
- **The exact serialized value for Tower and Home** is *inferred* from absence of the property
  (→ CDO default `false`, `NavigationData.cpp:181`). For Park and Factory I decoded the value
  directly (`Flags = 0x10` = `BoolTrue`). I did not locate a tag to decode for Home/Tower because
  no tag exists to decode. The inference is sound but is an inference.
- **Whether Home's geometry will actually produce tiles once the build runs.** The build has never
  run for Home, so its geometry has never been voxelised. If the bake starts and yields 0 tiles,
  the cause is a *second, independent* defect (geometry eligibility) and the brief's
  `Home_Walls` + `Home_Ceiling` + `Home_Roof` enclosure theory would become live. `SM_Home_Ground`
  (`x[-3600,4400] y[-4000,4000] z[-24,-4]`) is the only large ground surface and should be
  sufficient, and the park's equivalent single large ground mesh does bake — but this is untested
  for Home.
- **`NavModifier_Well_Null` may remove walkable area** once the bake runs. Not investigated; it is
  downstream of the current defect.
- **The live `NightWithGrandpa.log` was unreadable** (locked by the editor, which another lane
  owns). All log evidence is from the 13 `*-backup-*.log` files, which are stable on disk.
- **Line numbers in log citations are from this session's reads** of those backup files, which are
  not rotated. The project's standing rule that `NightWithGrandpa.log` rotates on every launch
  does not apply to these files, but they can still be deleted mid-session by the editor.

---

## 6. NOTE FOR THE NEXT LANE

`L_TowerNight` has the same defect and was **not** in the original brief's scope. Its reported
`Recast bounds z[-20,2210]` is misleading — it reflects a bake triggered by something other than
load. If Tower's gameplay is believed to work, that belief rests on a non-load-time trigger, and
Tower should be fixed alongside Home and re-verified.
