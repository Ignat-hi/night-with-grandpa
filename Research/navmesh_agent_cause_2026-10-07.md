# Navmesh agent root-cause re-derivation — 2026-10-07

Lane W15-3, READ-ONLY except this file. Everything below was measured from engine
source on disk, git history, and `_staging` receipts **in this session**, or marked
`UNVERIFIED`. Engine source tree: **present** at `C:\Users\Ignat\UE5.8\UE_5.8`
(AGENTS.md:211's "the engine source tree is not on this machine" is FALSE).

## 1. Settled: the engine-default agent values

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Private\AI\Navigation\NavigationTypes.cpp`:
- `:26` `const float FallbackAgentRadius = 35.f;`
- `:27` `const float FallbackAgentHeight = 144.f;`

So the defaults are **radius 35 / height 144** — NOT "144/35". The AGENTS.md §2.4
sentence "The live value was 144 / 35" has the two numbers **swapped**; the correct
reading is radius=35, height=144, i.e. a 70 cm-wide, 144 cm-tall capsule. The
fixed-height-below-player (164 cm) premise matches: agent height 144 < 164.

The fallback is the empty-array last resort in
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\NavigationSystem\Private\NavigationSystem.cpp:282-286`
(`GetFallbackNavDataConfig()`, `static FNavDataConfig FallbackNavDataConfig(FallbackAgentRadius, FallbackAgentHeight)`),
and it also seeds the default
`UNavigationSystemV1::ApplySupportedAgentsFilter` fallback at
`NavigationSystem.cpp:6421` (`SupportedAgents.Add(UE::Navigation::Private::GetFallbackNavDataConfig());`)
when the ini leaves the array empty.

## 2. Settled: was a value ever serialised? — blame table

Current `Config\DefaultEngine.ini` (919 lines):

| Line | Content | Origin (git blame, this session) |
|---|---|---|
| `:822` `AgentRadius=44.000000` | `[/Script/NavigationSystem.RecastNavMesh]` section | `^2857d31` 2026-09-28 03:36 |
| `:823` `AgentHeight=192.000000` | same (wrong-location pair) | `^2857d31` 2026-09-28 03:36 |
| `:916` `!SupportedAgents=ClearArray` | `[/Script/NavigationSystem.NavigationSystemV1]` | blame follows lineage: `^2857d31` — but at baseline it sat under `[/Script/NavigationSystem.RecastNavMesh]` (see below) |
| `:917` `+SupportedAgents=(... AgentRadius=44.000000, AgentHeight=192.000000 ...)` | NavigationSystemV1 section | `b010e56` 2026-09-28 09:23 |
| `:869` `bForceRebuildOnLoad=True` | under RecastNavMesh section, CDO key | `e377e577` 2026-09-29 20:09 |

Baseline `2857d31` ini (`git show 2857d31:Config/DefaultEngine.ini`):
- Its `[/Script/NavigationSystem.RecastNavMesh]` section already carried
  `AgentRadius=44` / `AgentHeight=192` / `AgentStepHeight=45` / `AgentMaxSlope=44`
  (baseline lines 709-713) — **so "no agent value was ever serialised" is FALSE
  for the RecastNavMesh section**: 44/192 were authored there from baseline.
- Its `!SupportedAgents=ClearArray` and `+SupportedAgents=(...)` (baseline
  `:714-715`) also lived under the RecastNavMesh header — a section `ARecastNavMesh`
  cannot read (§3), so those two lines were silently ignored from 09-28 03:36 to
  09-28 09:23, when `b010e56` created the
  `[/Script/NavigationSystem.NavigationSystemV1]` section and put
  `+SupportedAgents=...` at current `:917` (ClearArray follows by git lineage).

**Consequence:** the project's AGENTS.md claim that the fix "authored values 44/192
under the correct section" is right about the *section* becoming correct at
`b010e56`, but the "no value was ever serialised" premise is refuted at the ini
level — 44/192 were serialised under the wrong (ignored) RecastNavMesh section
from baseline. What was never serialised is **44/192 in the section the engine
actually reads**, before `b010e56`. Whether per-instance (`.umap`) navdata carried
an explicit agent is `UNVERIFIED` — but it is moot: the instance's config is
force-set from `SupportedAgents[0]` on registration (§3).

## 3. Settled: which section the engine reads

- `UNavigationSystemV1::SupportedAgents` is a real config UPROPERTY:
  `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\NavigationSystem\Public\NavigationSystem.h:417-418`
  (`UPROPERTY(config, EditAnywhere, Category = Agents) TArray<FNavDataConfig> SupportedAgents;`).
  The V1 runtime resets it from the CDO in `ApplySupportedAgentsFilter`
  (`NavigationSystem.cpp:6413-6421`) — the CDO is populated from the
  `[/Script/NavigationSystem.NavigationSystemV1]` ini section.
- On navdata registration, `NavigationSystem.cpp:2871-2875` (`NavConfig.IsValid() == false && SupportedAgents.Num() == 1`)
  calls `NavData->SetConfig(SupportedAgents[0])`, and `:2920` calls
  `NavData->SetConfig(SupportedAgents[AgentIndex])` on the equivalent-config
  path. So **`SupportedAgents[0]` of the NavigationSystemV1 section is the source
  of truth** — the ini comment at `DefaultEngine.ini:909-915` says exactly that.
- `ARecastNavMesh::SetConfig` (`RecastNavMesh.cpp:1405-1428`):
  `:1420` `AgentHeight = NavDataConfig.AgentHeight;`
  `:1421` `AgentRadius = NavDataConfig.AgentRadius;` — instance agent size is
  **derived from the NavDataConfig pushed down from V1**, not held on the actor.
- `ARecastNavMesh` has **no `SupportedAgents` member** — verified: zero matches
  for `SupportedAgents` in
  `...\NavigationSystem\Public\NavMesh\RecastNavMesh.h` (this session).
- The only `SupportedAgents` near navmesh is `NavMeshBoundsVolume.h:22`
  `FNavAgentSelector SupportedAgents;` — an agent-*index* selector mask on the
  bounds volume, a different thing entirely (verified this session).
- The engine warns about exactly this trap:
  `RecastNavMesh.cpp:4246`
  `"Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use Project Settings > NavigationSystem > SupportedAgents to change AgentRadius"`
  (with the discard rationale at `:4240-4244`).
- `bForceRebuildOnLoad` is real: `NavigationData.h:562`
  `uint32 bForceRebuildOnLoad : 1;` and
  `NavigationData.h:680` `bool NeedsRebuildOnLoad() const { return bForceRebuildOnLoad || bRequiresInitialRebuild; }`
  (`:590` `bRequiresInitialRebuild` exists but is a plain bitfield, set only via
  `MarkRequiresInitialRebuild()`, `:660` — not serialised).

**Verdict:** the live agent for every `RecastNavMesh` in the project is
`NavigationSystemV1 > SupportedAgents[0]`. The RecastNavMesh ini section's
`AgentRadius`/`AgentHeight` (current `:822-823`) are correct-value placeholders
that the engine overwrites at registration; they are inert documentation.

## 4. Shipped-level receipt — the open verification

- Shipped `Content\GrandpaNight\Maps\L_ParkNight.umap` = **666,675 B**, blob at
  `d0fe322` (2026-10-01 08:17), matching HEAD `1d51631`. Commit blob sizes:
  `d0fe322`=666,675 · `71b6b5b`=585,866 · `e315635`=287,096 · `426eb69`=216,250 ·
  `d02e9ee`=**191,663** · `180aa7f`=191,515 · `0e650c1`=191,663 · `b010e56`=161,146 ·
  `2857d31`=148,836.
- The navmesh health receipt (`_staging\nav_island_report.txt`, content from the
  09-29 session: `on-mesh=441/441`, `ISLANDS=1`, `agent_radius=44.0; agent_height=192.0`,
  `threat ... CharMoveComp.nav_agent_props agent_radius=44.0; agent_height=192.0`)
  underlies a 09-29-era map blob of **191,663 B** — a **different map** than the
  shipped 666,675 B. **There is no committed receipt of the 441/441 / ISLANDS=1 /
  44-192 park probe run against the shipped blob.**
- The only shipped-era bake evidence this session found:
  `_staging\H_runH_allgn.log:2907` —
  `[2026.10.01-02.13.16:976] LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`
  — i.e. the 10-01 night's bake ran with **agent radius 44.0**. That line prints
  radius, not height; confirming **192** from a live bake of the current map is
  the missing half.
- Also `HomeDawn`/`TowerNight` verified bake states remain partial per AGENTS.md
  §4 (Home 418/441 via `homecol_nav.json`; Tower `UNVERIFIED`). Not re-derived
  here beyond noting the receipt mix-up applies to the park receipt too.

**Plain answer:** the committed 44/192 + 441/441 + ISLANDS=1 receipt is **stale by
map blob**. What the shipped park proves today is only "agent radius 44.0 at bake
on 10-01". The open verification: re-run the `_staging` nav probe
(`homecol_nav.py` pattern, 07.10 copies under `_staging\nav_island_report.txt`)
against the HEAD blob and capture `nav_agent_props` on `BP_Threat_C_0` =
`agent_radius=44.0; agent_height=192.0` plus `on-mesh` and `ISLANDS=1`.

## 5. What a green build actually says

- If the 09-29 AI-freeze was *solely* the nav agent (144 < 164 capsule), then the
  `b010e56` config fix plus `bForceRebuildOnLoad` (09-29 `e377e577`) is the fix,
  and the green 10-01 bake line (`agent radius 44.0`) is consistent. **But green
  then proves nothing about causation** — the same 10-01 success window also
  contains `d0fe322`'s PlayerStart fix and the build-lock adjudication
  (`bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=True`,
  `4c56aaf8` 09-29). Three candidate causes were fixed in overlapping windows;
  the receipt evidence cannot separate them.
- **Decision boundary the engine lane can measure:** revert **only** the
  NavigationSystemV1 `+SupportedAgents` entry (drop it, keep everything else,
  including the RecastNavMesh-section placeholders and bForceRebuildOnLoad),
  rebake, boot a PIE night with a player pawn, and read
  `BP_Threat_C_0.CharMoveComp.nav_agent_props`.
  - If the props read `agent_radius=35.0; agent_height=144.0` **and** movement
    regresses (threat `dist=` across move requests flat), the 44/192 authored
    value is the causal fix → cause settled.
  - If the props read 35/144 **and** the threat still walks (move requests
    succeed, chase resolves), the agent height was **not** the freeze cause →
    the freeze was the missing PlayerStart (`d0fe322`) and/or the build lock,
    and §2.4's "silent AI blocker" story must be downgraded to a latent
    misconfiguration.
  - If the props still read 44/192 with the entry dropped, the CDO cached the
    value and the ini section-vs-instance question is dead — also a result.

## 6. Corrections to carry forward (do not edit existing docs)

1. AGENTS.md §2.4 "The live value was 144 / 35" — numbers swapped; it is
   `FallbackAgentRadius=35.f`, `FallbackAgentHeight=144.f`
   (`NavigationTypes.cpp:26-27`, this session).
2. AGENTS.md §2.4 "no agent value was ever serialised" — **false as written**:
   `AgentRadius=44`/`AgentHeight=192` were serialised under the (ignored)
   `[/Script/NavigationSystem.RecastNavMesh]` section from baseline `2857d31`.
   True version: 44/192 existed in the ini from baseline but only reached the
   engine-read section at `b010e56` (09-28 09:23); the RecastNavMesh-section
   values are overwritten by `SupportedAgents[0]` on registration.
3. AGENTS.md:211 "the engine source tree is not on this machine" — **false**;
   the tree is at `C:\Users\Ignat\UE5.8\UE_5.8`.
4. The park navmesh health receipt underlying AGENTS.md's "441/441, ISLANDS=1"
   was taken against a 191,663 B map (09-29), not the shipped 666,675 B. The
   only shipped-era bake evidence proves agent **radius 44.0**; height **192**
   and on-mesh==441 on the shipped blob are the open verification.
