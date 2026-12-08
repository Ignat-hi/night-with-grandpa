# Docs drift receipt — 2026-12-07 (docs-drift lane)

**Scope.** Two write files: `AGENTS.md` and `docs/ROADMAP.md`. One receipt: this file. Nothing under
`Source/`, `Config/` or `Content/` was written; no build, no editor, no git writes. Every value below
was re-measured in this session by a command run in this session — nothing is inherited from the
preflight (`_staging/roadmap/editor_preflight_report.md`) or from the lane brief.

**Environment note.** The `w-gate` lane was concurrently editing `Source/` between builds. No
`Source/` line number in this receipt is offered as durable; the one Source pointer checked
(`GNThreat.cpp:891`) was read-only and measured at the time of this pass.

---

## A. `AGENTS.md` §2.4 — navmesh pointers

| # | Location (current file) | Was | Now | Command evidence |
|---|---|---|---|---|
| A1 | `AGENTS.md:225-235`, §2.4 blockquote | `Config\DefaultEngine.ini` **938 lines**; header `:890`; `!SupportedAgents` `:935`; `+SupportedAgents` `:936`; `bForceRebuildOnLoad` `:888`; `RecastNavMesh` header `:841`; pair `:842-843`; "THE FIX LIVES" comment `:833` | **979 lines**; `:931`; `:976`; `:977`; `:929`; `:872`; `:873-874`; `:864` | `wc -l Config/DefaultEngine.ini` → `979`; `grep -n "NavigationSystemV1\|SupportedAgents\|bForceRebuildOnLoad\|THE FIX LIVES"` → `931:[/Script/NavigationSystem.NavigationSystemV1]`, `976:!SupportedAgents=ClearArray`, `977:+SupportedAgents=(…AgentRadius=44.000000,AgentHeight=196.000000…)`, `929:bForceRebuildOnLoad=True`, `864:; THE FIX LIVES IN THE NavigationSystemV1 SECTION BELOW`, `872:[/Script/NavigationSystem.RecastNavMesh]`, `873:AgentRadius=44.000000`, `874:AgentHeight=196.000000` |
| A2 | `AGENTS.md:246`, §2.4 | "the comment at `:816` (the 10-06 reading; **`:833` at HEAD**)" | **`:864` at HEAD** | same grep as A1 |
| A3 | `AGENTS.md:251`, §2.4 | "the setting was `:869` then and is **`:888`** at HEAD" | **`:929`** at HEAD | same grep as A1 |
| A4 | `AGENTS.md:270`, §2.4 | "196 at `:936` and `:842-843`" | "196 at **`:977`** and **`:873-874`**" | same grep as A1 |
| A5 | `AGENTS.md:279`, §2.4 | "the ini's own comment block restates it at `Config\DefaultEngine.ini:821`" | **`:852`** | `grep -n "Changing AgentRadius directly" Config/DefaultEngine.ini` → `852` (the comment block runs `:848-858`) |
| A6 | `AGENTS.md:297`, §2.4 bake receipt | "`bForceRebuildOnLoad=True` (`:888` at HEAD; `:869` when this receipt was written)" | **`:929` at HEAD**, `:869` kept as the then-reading | same grep as A1 |
| A7 | `AGENTS.md:765`, §4 Navmesh row | header `Config\DefaultEngine.ini:890`, entries `:935-936`; wrong-section pair `:842-843` | `:931`; `:976-977`; `:873-874` | same grep as A1 |
| A8 | §2.4 engine pointers (no edit needed) | `NavigationTypes.cpp:26-27`; `NavMeshBoundsVolume.h:22`; `RecastNavMesh.cpp:4782` | **unchanged — all three re-verified** | `grep -n "FallbackAgentRadius\|FallbackAgentHeight" E:/fortnite/UE_5.9/Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp` → `26: FallbackAgentRadius = 35.f;`, `27: FallbackAgentHeight = 144.f;`; `grep -n SupportedAgents …/Runtime/NavigationSystem/Public/NavMesh/NavMeshBoundsVolume.h` → `22: FNavAgentSelector SupportedAgents;`; `grep -n "Changing AgentRadius directly" …/Runtime/NavigationSystem/Private/NavMesh/RecastNavMesh.cpp` → `4782` |

History text was kept: the 10-06 table, the `:816`/`:848` readings and the "RE-POINTED" record all
remain, extended to FOUR re-points rather than deleted.

## B. `AGENTS.md` §4 — suite and v43

| # | Location (current file) | Was | Now | Command evidence |
|---|---|---|---|---|
| B1 | `AGENTS.md:35-58`, top truth-pass banner | live claim: "RHI at the same wave: **294 found / 291 Success / 3 Fail** … NOT green at this HEAD" | **309 found / 308 Success / 1 Fail, MISSING 0** at the render-fix wave (`_staging/testrun_renderfix3_rhi.log.copy`); 294/291/3 kept as history with its diagnosis; newest `-nullrhi` = **302 / 301 / 1** gate baseline (`_staging/testrun_gate_baseline_nullrhi.log.copy`) cited as a baseline, not a final gate result | `sed -n '3608p;6152p' _staging/testrun_renderfix3_rhi.log.copy` → `Found 309 automation tests based on 'GrandpaNight+NightWithGrandpa'` / `Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels}`; `grep -c "Result={"` → `309`; `grep -o "Result={[A-Za-z]*}" \| sort \| uniq -c` → `308 Success`, `1 Fail`; `grep -n "Found .* automation tests based on" _staging/testrun_gate_baseline_nullrhi.log.copy` → `2833: Found 302`; its `Result={` count = `302` = `301 Success` + `1 Fail`; `grep -n "Result={Fail}"` → `5359` (same by-design chase test) |
| B2 | `AGENTS.md:735-742`, §4 preamble | "the RHI population is NOT green at this HEAD (294/291/3)" | "green at the render-fix wave (309/308/1, w12)"; the w9 294/291/3 reds kept as the diagnosed history | same receipts as B1 |
| B3 | `AGENTS.md:768`, §4 Tests row | 287 receipt only; RHI paragraph "measured 294 … it is NOT green … Neither red is fixed — … the population stays 294/291/3 until a code change lands"; "Never pair 287 with 294" | 287/286/1 kept as the earlier receipt of record; inserted the **302/301/1 gate-baseline** receipt; RHI paragraph now **309/308/1** with both former render reds **Success** (`:7930`/`:8179`, pool `2.50:1` at `:7948`, sabotage-proven `_staging/testrun_sab1_rhi.log.copy:7952-7953`); 294/291/3 kept as history with its full diagnosis; delta sentence now "never pair a nullrhi count with an RHI count … (287 vs 294 at the w9 wave; 302 vs 309 at the newest runs)" | as B1, plus the w12 receipt `_staging/roadmap/w12_render_fix_receipt.md` (already cited in `docs/ROADMAP.md` §3.2 with the same `:7930`/`:8179`/`:7948`/`:7952-7953` pointers, re-read this session) |
| B4 | `AGENTS.md:722`, §4 v43 row | "`GN_Grandpa_v43.uasset` measured **7 475 717 B**, mtime **06.10.2026 5:57:45** … not the '6 410 524 B, 26.09'" | **8 135 357 B**, mtime **2026-12-06 19:56:49** (5.9 migration resave, committed); 7 475 717 B / 06.10 kept as the pre-5.9 reading, and 6 410 524 B / 26.09 kept behind it | `stat -c '%s %y' Content/GN_Character/GN_Grandpa_v43.uasset` → `8135357 2026-12-06 19:56:49.841513000 +0500`; `git cat-file -s HEAD:Content/GN_Character/GN_Grandpa_v43.uasset` → `8135357`; `git status --porcelain <path>` → empty (committed, not dirty) |

## C. `docs/ROADMAP.md` — §5.1 queue, plus the same stale values elsewhere

| # | Location (current file) | Was | Now | Command evidence |
|---|---|---|---|---|
| C1 | `docs/ROADMAP.md:367`, §5.1 Q1 | "`Config/DefaultGame.ini:144-146` keeps `/Game/Audio/SFX` out of `DirectoriesToAlwaysCook` and the cook list `:150-153` has no MetaSound dir" | "**`:173-177`** records `/Game/Audio/SFX` **and `/Game/Audio/MetaSound`** as deliberately NOT added to `DirectoriesToAlwaysCook`, and the cook list **`:179-182`** has no MetaSound dir" | `grep -n "NOT added on purpose\|DirectoriesToAlwaysCook" Config/DefaultGame.ini` → `173:; NOT added on purpose: …`, `179-182: +DirectoriesToAlwaysCook=(…)` (Music, Cutscenes, GN_Character, PhysicalMaterials); `sed -n '165,185p'` shows the comment names both `/Game/Audio/MetaSound` and `/Game/Audio/SFX`. Substance re-confirmed: neither dir is in the cook list |
| C2 | `docs/ROADMAP.md:373`, §5.1 Q7 | "**No fix-spec file exists** (`_staging/roadmap/loading_screen_fix_spec.md` absent) — fix from the audit's G1-G11" | "**The fix-spec exists** — `_staging/roadmap/loading_screen_fix_spec.md` (42,946 B, 2026-12-07 17:20; four measured findings: `SubFloorClusters == 1` is the wrong side of the seven-ring pool — 6 sub-floor clusters, largest 33,264 px; rain band = gamma instrument, 0 rain px in the upper frame; pool band false-green — 1,255 px of divider/overline/AA; `H:164-168` teardown soft-locks in `NoSource`)" | `stat -c '%s %y' _staging/roadmap/loading_screen_fix_spec.md` → `42946 2026-12-07 17:20:47.855474200 +0500`; `sed -n '1,40p'` confirms the title "Loading screen — fix specification", date 2026-12-07, read-only lane, and the four findings table quoted |
| C3 | `docs/ROADMAP.md:372` (§5.1 Q6) and `:519` (§7 index) | 976 lines | **973 lines** (+ "compiles on Python 3.13") | `wc -l _staging/roadmap/editor/park_census.py` → `973`; `python -c "ast.parse(...)"` → `compiles OK` |
| C4 | `docs/ROADMAP.md:336` (§3.4 audio-bullet) and `:515` (§7 `design_metasound.md` row) | same stale `DefaultGame.ini:144-146` | **`:173-177`** | same command as C1 — the same wrong pointer appeared at two further sites; fixed rather than left stale |
| C5 | `docs/ROADMAP.md:156` (§3.2 Test roster row) | "⚠ `-nullrhi` has not been re-run since 287 — the parity prediction is **302** (287 + 15), arithmetic, not a receipt" | "✅ `-nullrhi` HAS now been re-run since 287 — the gate lane's baseline reads **302 found / 301 Success / 1 Fail, MISSING 0** (`_staging/testrun_gate_baseline_nullrhi.log.copy:2833`; 301/1 counted from `Test Completed`; only red `:5359`), exactly the 287 + 15 prediction — a **baseline, not a final gate result**" | same commands as B1/B3; this row's own prediction (302) was the arithmetic check |

---

## Remaining old-value hit counts (after the edits)

| Stale value | Hits outside history notes | Where the remaining hits are |
|---|---|---|
| `938 lines` (AGENTS) | **0** | — |
| `Config\DefaultEngine.ini:821` | **0** | — |
| bare `:890`/`:935`/`:936`/`:888`/`:841`/`:833` as ini pointers | **0** | the one `:888` left in AGENTS.md is `GNMenuWidgetTests.cpp:888`, an unrelated pre-5.9 test pointer |
| `Config/DefaultGame.ini:144-146` (ROADMAP) | **0** | — |
| `DefaultGame.ini:150-153` | **0** | — |
| `976 lines` (ROADMAP) | **0** | — |
| `has not been re-run since 287` | **0** | — |
| `7 475 717 B` (AGENTS) | **1** | kept deliberately as the superseded pre-5.9 reading inside the v43 correction |
| `294 found / 291 Success / 3 Fail` (AGENTS) | **2** | both explicitly "the earlier w9 wave", kept as history with the diagnosis |
| `294/291/3` (AGENTS) | **3** | all explicitly history ("source is kept as history", "the earlier w9 wave's", "carries the 294/291/3 VERDICT block") |

## Not fixed / not checked

- **`Source/` line numbers are not durable this pass** — the `w-gate` lane edits `Source/` between
  builds. `Source/GrandpaNight/GNThreat.cpp:891` (`InitCapsuleSize(44.0f, 98.0f)`) was verified by
  read-only grep at pass time and left unchanged; a concurrent gate edit could move it.
- **§2.4's log/receipt citations were not re-measured** (`Saved\Logs\NightWithGrandpa.log:3024`,
  `nav_island_report.txt`, `homecol_final4.json:10`, `round4_nav_logpython.txt`, etc.). They are
  historical receipts in a rotating-log regime the document itself describes; re-checking them is a
  separate lane's job, not a pointer fix.
- **`Research/` and `docs/topic/` navigation pointers** (`navmesh_agent_cause_2026-10-07.md`,
  `ai_log_evidence_audit_2026-09-29.md`) were not opened; outside the two owned files.
- **`BUILD_REPORT.md`, `README.md`, `docs/topic/*`** were not touched (not owned by this lane), so any
  stale `:144-146` / `:890`-class pointers they carry remain.
- **The 2026-10-01 "178/178 / 184/184" block in AGENTS.md §3 trap 5** is explicitly a dated history
  receipt ("this is the state as of 2026-10-01") and was left as history.
- **`docs/ROADMAP.md:397-400`** already described the 287 → 309 correction as a later truth pass and
  needed no edit; it was read to confirm it did not contradict the new §3.2/§5.1 text.
- **`w8c`'s loading-screen instantiation claim** (Q7 `UNVERIFIED`) was not investigated — out of scope.
- **`docs/ROADMAP.md` is untracked in git at this pass** (`git ls-files --error-unmatch docs/ROADMAP.md`
  fails; `git status --porcelain` → `?? docs/ROADMAP.md`). The edits above exist on disk only. Not
  committed because this lane makes no git writes; flagged so the orchestrator can commit it with the
  rest of the wave.
