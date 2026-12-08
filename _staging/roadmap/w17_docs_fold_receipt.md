# W17 docs fold — receipt (2026-12-08)

Lane: docs-integration. Scope: `AGENTS.md`, `README.md`, `docs/ROADMAP.md`, `BUILD_REPORT.md`,
`docs/topic/*`. No `Source/`, `Config/`, `Content/`; no build, no suite, no editor; no git
operations. Every pointer below was re-read in this session; nothing is inherited from a brief.

**Status phrase used everywhere:** "implementation landed in working tree; merged build+suite
pending" (12 occurrences in `docs/ROADMAP.md`, 1 in `AGENTS.md`, the block header in
`BUILD_REPORT.md:3`, and the Russian equivalent in `README.md:17`).

**Counts did not move.** `-nullrhi` 302/301/1 (`_staging/testrun_gate_baseline_nullrhi.log.copy`,
banner `:2833`) and RHI 309/308/1 (`_staging/testrun_gate_final_rhi.log.copy`, banner `:3587`)
are gate-lane receipts on the **pre-w17 tree** and are now labelled as such everywhere. The only
forward-looking number is the **+45 expected tests**, explicitly marked arithmetic, not a receipt.

## 1. `docs/ROADMAP.md` (68 ± lines)

| Row / section | Was | Now | Evidence |
|---|---|---|---|
| §0 banner, `:70` | absent | New W17 block: nine lanes, "none compiled/run/rendered", counts do not certify this tree, open items | the nine receipts listed in §7 |
| §2 suite-count scope note | counts presented as current | explicit "measured before w17; do not certify the current tree" | gate receipts above |
| P1-2, `:341` | "Implementation IN PROGRESS 2026-12-08 (retune underway)" | "✅ IMPLEMENTATION LANDED … working tree; merged build+suite pending"; `GrandpaNightGameMode.h:516` `float RealSecondsPerGameHour = 80.0f;` (480 s), verb script t=82, 13 timing assertions, battery 480 units zero headroom; old sentence kept | `w17_gameplay_receipt.md` §Job A, §UNVERIFIED |
| P1-3, `:342` | "Implementation PART-LANDED … AnimSequence/render gate owed" | Staged-hold seam landed: `GNThreat.h:219`/`:225`, impl `GNThreat.cpp:1547`/`:1594`, `GrandpaNightGameMode.h:1381`/`:1385`, `CS03StageMark(624, 1197, 348.2)` yaw −50.8, 4 tests + 9 sabotage recipes; **PIE render gate at the CS_FINALE station still owed**, LIGHT = recorded fallback | `w17_gameplay_receipt.md` §Job B |
| P1-7, `:346` | "BLOCKED at dry preflight — nothing written" | "✅ CLOSED … real ingest PASS": 13 `SM_Tower_*` rows → 47 meshes / 69 actor-slots; `dry_preflight_20261208-091213Z.log:168` `47 … 47`, `:715` PASS; `ingest_real_20261208-091211Z.log.copy:7232` `VERDICT: PASS mode=REAL exit=0`, `:6483` `47/47 meshes repointed`, `:6597` no `/Engine/` slots; `slot_dump_20261208-091211Z.log.copy:4525` PASS. Residuals kept: `affected_mismatch=3` (`StaticMeshActor_37/55/56`), `affected_engine=6`, `run_real.ps1` exit 1 `conformance=NOT-YET`; ruling #10 folded | `w17_materials_receipt.md` §3-§7 |
| P1-9, `:348` | "Plan B-C++ is pending research" | "✅ PLAN B-C++ LANDED … uncompiled": `GNPhysicsAssetLibrary.{h,cpp}` (5 public functions, `#if WITH_EDITOR`, Shipping refusal stubs), `_staging/build/rebuild_physics_v3.py`, **17 headless tests**; why Python is dead: `PhysicsAsset.h:212-213` `UPROPERTY(instanced)`; no `PhysicsUtilities` dependency (`GNModuleBoundaryTests.cpp:368-371`); real-asset rebuild owed | `w17_physlib_receipt.md` §6-§8 |
| P2 audio bullet, `:371` | "Fab/Megascans licences still unread" | Read verdict: Fab Standard License **summary** (`fab.com/eula`; binding full text not served → UNVERIFIED, `:64-66`); Megascans free again 2026-11-05 (`:83-91`); legacy plan table with no-plan DO-NOT-SHIP (`:117-125`); 3/17 sellers Standard License, 13 unread (`:157-175`); shipped tree 672 `.uasset`, 0 vendor strings (`:14`, `:223`) | `w17_licences_receipt.md` |
| W9 row, `:391` | C1/C2/C3 as one wave item | append: C2/C3 actually landed only 2026-12-08 (w17), working-tree only, uncompiled/unrun | `w17_gameplay_receipt.md` |
| Q10, `:412` | HUD bar only, "never rendered" | append: battery gauge / listen vignette / crouch line / stamina scale landed (8 tests, R1-R9); `UI_SPEC.md:156`/`:524` "no data source" note stale; **V5.5 render gate not run** | `w17_hud_receipt.md` |
| §6.5 GAP-5, `:504` | "owner ordered built" | "implementation LANDED … merged build+suite and V5.5 render gate pending" | `w17_hud_receipt.md` |
| §6.5 GAP-6, `:504` | "owner ordered built" | **CORRECTED in §9**: landed 2026-12-08 (w-ui2 lane, working tree; merged build+suite pending), legend handoff on disk (`GNMenuWidgetTests.cpp:4735`/`:5031-5033`) | `w17_ui2_receipt.md` §8 |
| §6.5 GAP-7, `:504` | "owner ordered built" | data layer landed (`GNDifficultyProfile.*`, 4 presets × 22 fields, 4 phase rows, 5 tests); AI consumption / UI / persistence = follow-up, not done | `w17_diff_receipt.md` §6 |
| §6.5 GAP-8, `:504` | "owner ordered built" | notes + phone layer landed (10 files, 2458 lines, 7-note RU/EN table, 4 phone beats, 11 tests); 7 `AGNNoteActor` placements owed by a level lane | `w17_narr_receipt.md` §1.5 |
| §6.5 GAP-13, `:504` | "36 ensure bundles untriaged" | triaged: 84 bundle files / 58 process GUIDs; 81 Ensure / 2 Crash / 1 OutOfMemory / 0 Assert / 0 GPUCrash, all 5.8.4; D1-D7 (D2 OPEN, `GNAudioDirector.cpp:2213`; D3 fixed-in-source `:2130`/`:2163-2170`); inherited 36 "pruned, not triaged" | `_staging/roadmap/ensure_triage_2026-12-08.md:8-15`, `:38-53`, `:162-165`, `:187-216`, `:228-273` |
| §6.5 follow-up paragraph | GAP-5/7/8 unbuilt | rewritten: landed working-tree; GAP-6 and GAP-7 follow-ups not done; GAP-13 triaged with D2 open | rows above |
| §7, `:573-582` | no w17 rows | 11 rows added: `w17_gameplay`, `w17_hud`, `w17_narr`, `w17_diff`, `w17_physlib`, `w17_clothfix`, `w17_materials`, `w17_licences`, `ensure_triage`, `w17_gdd`, `docs_integration` | each receipt file |
| §8, G-1 row, `:604` | ruled, briefing owed | "✅ CLOSED 2026-12-08 — the amendment landed": `GDD.md:95` new death line | `w17_gdd_receipt.md` §1 |
| §8, P1-3 row | "Implementation IN PROGRESS" | "PART-LANDED … staged-hold seam + GDD wording landed; AnimSequence + render gate owed" | `w17_gameplay_receipt.md` §Job B, `w17_gdd_receipt.md` |
| §8, P1-2 row | decision only | "Implementation landed in the working tree; merged build+suite pending" | `w17_gameplay_receipt.md` |
| §8, new ruling row | absent | ruling #10: the three ambiguous material rows follow the live mesh family | `_staging/roadmap/owner_rulings_2026-12-08.md:18` |
| §8, new wave row | absent | the w17 fold row: every status landed-in-working-tree/build+suite-pending; 302/309 predate this tree; OPEN = P2-10, V5.5, CS_03 (G-3 removed in §9 — landed) | this receipt |
| W13 row | — | points at `_staging/roadmap/w17_merged_build_brief.md` as the merged build+suite gate | team brief |
| Push row, `:570` | — | verified earlier this session: landed `58cd0f6fb774a03794477951b0c4a09c8dbfa683`; retry-timeout note kept | `git log` |

## 2. `README.md` (78 ± lines)

| Row / section | Was | Now | Evidence |
|---|---|---|---|
| `:17` header | no w17 note | Russian block: w17 wave в РАБОЧЕЕ ДЕРЕВО, build+suite not run, lane list, open items | the nine receipts |
| Controls table | 9 verbs, no `R` | `R` row: `GNIA_Interact` → `HandleInteract`; file 3044 lines; `GetInteractKey()` `:349` → `EKeys::R` `:354`; legend `:425`; bind `:1015` (all re-read this session) | `GNCharacter.cpp`; `w17_narr_receipt.md` |
| Counts note | "9 actions / 13 binds" | "**11 actions, 15 `BindAction`, 1 context, 18 `MapKey`**": `MakeAction` 11 at `:236-247` + `:343`; `EIC->BindAction(` 15 at `:996-1023`; 18 MapKey = 8 `MapMoveKey` + 10 direct (source's own comments at `:322`/`:324` call Hide 17th and Interact 18th) | `GNCharacter.cpp` re-measured |
| `:328` inventory | 643 | "🚨 2026-12-08 (w17-licences), с диска: **672**" (Art 482 · Audio 78 · Audio_Lossy 61 · GN_Character 27 · GrandpaNight 7 incl. Cutscenes 3 · GN_Debug 6 · TempW35* 11); 643 kept as history | `w17_licences_receipt.md:14` |
| `:341` distribution | "face rights unresolved" | ✅ ruling #4: `antag.png` AI-generated; row verified present, kept | `owner_rulings_2026-12-08.md` #4 |
| `:358` P0-2 receipt | 360 s night unqualified | note: predates the P1-2 retune — 360 s = old `60.0f`; working tree has `GrandpaNightGameMode.h:516` `80.0f` → 480 s, build+suite not run | `w17_gameplay_receipt.md` |
| `:360` Tests row | counts as current | "(замеры гейт-лейна ДО волны w17: `Source/` изменён, 302 и 309 НЕ сертифицируют текущее дерево…)"; both populations kept, never paired | gate receipts |
| `:1824`, `:1850` licence rows | "UNVERIFIED / violates no-login" | licence read: standard-license summary, free again 2026-11-05, legacy plan-dependent DO-NOT-SHIP, 0 Megascans in the shipped tree; acquisition policy separated from licence | `w17_licences_receipt.md:64-66`, `:83-91`, `:117-125` |
| third-party sellers row | unread | 3/17 re-verified Standard License, 13 unread; per-listing verification | `:157-175` |
| `:1828` audit block | absent | new: 672 `.uasset` breakdown; `rg -a` over all 17 seller names + `Quixel|Megascans` = 0 matches; CC0/own work; 0 attribution; EULA binding text not served; repo visibility UNVERIFIED | `:14`, `:223`, `:64-66` |
| `:545` block | 643 | 672 re-measure appended | `:14` |
| `:319` ensure note | 36 untriaged | 84/58/7 triage appended | `ensure_triage_2026-12-08.md:8-15` |

## 3. `AGENTS.md` (31 ± lines)

| Row / section | Was | Now | Evidence |
|---|---|---|---|
| `:95` banner | absent | W17 block: nine lanes, "⛔ none compiled, run or rendered", counts do not certify, open items (P2-10, G-3 w-ui2 NOT landed, V5.5, CS_03), 2 expected menu reds | the nine receipts |
| `:774` Content count | 669 | **672** (Art 482 · Audio 78 · Audio_Lossy 61 · GN_Character 27 · GrandpaNight 7 incl. Cutscenes 3 · GN_Debug 6 · TempW35* 11); 669 and the 10-05 badge kept as history | `w17_licences_receipt.md:14` |
| `:810` PhysicsAsset | "Plan B-C++ is pending research" | appended: Plan B-C++ landed (`GNPhysicsAssetLibrary.{h,cpp}`, `rebuild_physics_v3.py`, 17 tests, `PhysicsAsset.h:212-213`, `PyGenUtil.cpp:2083-2087`, `GNModuleBoundaryTests.cpp:368-371`); real-asset rebuild still owed | `w17_physlib_receipt.md` |
| `:815` Tests | counts without w17 scope | appended: w17 caveat, +45 arithmetic (+4 staging · +8 HUD · +11 narrative · +5 difficulty · +17 physics); the 2 expected reds this row originally named were **removed in §9** after w-ui2 absorbed the legend edits; `EveryVerbHasAKey` landed at 11 actions | `w17_narr_receipt.md` §6-§7; `w17_ui2_receipt.md` §8 |
| `:821` Level materials | "BLOCKED at dry preflight" | appended: CLOSED, real ingest PASS 47/47 with log pointers; residuals `affected_mismatch=3`/`affected_engine=6`; V5.5 not run | `w17_materials_receipt.md` §3-§7 |
| `:799` Chaos Cloth | — | appended: cloth-test hardening Q1-Q4 + S1-S7 (object-anchored tripwire, parsed JSON, live counts, `#endif`); uncompiled | `w17_clothfix_receipt.md` |

## 4. `BUILD_REPORT.md` (39 ± lines)

| Row / section | Was | Now | Evidence |
|---|---|---|---|
| `:3` top | no w17 block | New "W17 IMPLEMENTATION WAVE — 2026-12-08 (working tree, no build, no suite…)" block: 10-row lane table, counts-do-not-move statement, +45 arithmetic, 2 expected menu reds, OPEN list (P2-10, G-3 w-ui2, V5.5, CS_03, PhysicsAsset rebuild, 7 note placements) | the nine receipts |
| `:36` old 2026-12-08 block | read as current | header marked "⛔ SUPERSEDED ON STATUS BY THE W17 BLOCK ABOVE"; its suite numbers remain the counts of record but predate the w17 tree; inline SUPERSEDED markers on the Plan B and materials items | same |

## 5. `docs/topic/build-and-toolchain.md` (45 ± lines)

| Section | Was | Now | Evidence |
|---|---|---|---|
| §3 heading, `:275` | "Crash inventory — 28.09/30.09 snapshot" | "TRIAGED 2026-12-08 (84 bundles / 58 processes / 7 defects); the snapshot below is history" | `ensure_triage_2026-12-08.md` |
| new §3.0, `:277` | absent | current population table (84/58; 81 Ensure / 2 Crash / 1 OutOfMemory / 0 Assert / 0 GPUCrash; all 5.8.4) + D1-D7 table; D2 OPEN (`GNAudioDirector.cpp:2213`/`:2216`, `World.cpp:6277`); D3 fixed-in-source `:2130`/`:2163-2170`; D4/D5 instrument `:228-273`; inherited 36 "pruned, not triaged" `:38-53` | same |
| old snapshot → §3.1, `:314` | §3 | renumbered, kept as history | — |
| decoding → §3.2, `:349` | §3 subsection | renumbered; quick-command comment updated to "84 bundle files / 58 processes on 2026-12-08" | same |

## 6. `docs/topic/licensing-and-provenance.md` (61 ± lines)

| Row / section | Was | Now | Evidence |
|---|---|---|---|
| row 46 `antag.png` | unattributed photograph | "AI-generated (owner ruling #4, 2026-12-08) ✅ CLOSED" | `owner_rulings_2026-12-08.md` #4 |
| rows 55/56 | seller licences unverified | 3/17 Standard License, 13 unread; per-listing | `w17_licences_receipt.md:157-175` |
| host verdict row | — | Megascans 2026-12-08 summary read; policy vs licence separated | `:64-66`, `:83-91`, `:117-125` |
| new §3.1, `:119` | absent | "✅ Read 2026-12-08 — the finder's gap is closed, and the answer splits in two" (5 points) | same |
| §4, `:141` / §4.0, `:148` | open question | CLOSED with the ruling; analysis kept as "§4.0 Historical record" | ruling #4 |
| new §6.1, `:215` | absent | shipped-tree audit: 672 `.uasset`, CC0/own work, 0 vendor strings, 0 attribution, public-repo caveat | `:14`, `:223` |
| standing rule, `:210` | — | "Separate the licence from the acquisition policy" | same |

## 7. Recorded OPEN / RULED-BUT-NOT-BUILT (in all four docs)

- **P2-10 MetaSound wiring** — ruled WIRE (`owner_rulings_2026-12-08.md` #8), **no lane yet**;
  4 orphan assets, cook exclusion `DefaultGame.ini:173-177` still in place.
- **G-3 controls rebind + subtitle scale** — ✅ **CORRECTED in §9: landed in the working tree
  2026-12-08 (w-ui2 lane); merged build+suite pending.** As originally folded this bullet read
  "w-ui2 lane still in flight; NOT landed" — that was stale by the time the fold was written.
- **V5.5 render gates** for the new HUD/menu widgets — editor work, owed; nothing rendered.
- **CS_03 (CS_FINALE) re-shoot / HOOD render gate** — editor work, owed; LIGHT is the fallback.
- **PhysicsAsset real-asset rebuild** (`GN_Grandpa_v43_PhysicsAsset`, 17 QAP bodies) — editor lane owed.
- **7 `AGNNoteActor` placements** — level lane owed.
- **P1-7 residuals** — `affected_mismatch=3` / `affected_engine=6`, a render-gated look decision
  reserved to the owner.

## 8. Verification

- Every `file:line` in this receipt was re-read in this session from the file or log itself.
- `git status --short` (docs scope) at fold end: `M AGENTS.md`, `M BUILD_REPORT.md`, `M README.md`,
  `M docs/ROADMAP.md`, `M docs/topic/build-and-toolchain.md`, `M docs/topic/licensing-and-provenance.md`.
  `docs/topic/horror-mechanics.md` is also dirty in the tree, but that is the **w17 GDD lane's**
  edit (CS_FINALE HOOD row + CS_MIDPOINT mis-attribution, `w17_gdd_receipt.md` §7), not this fold's.
- `git diff --stat` for the six files: **276 insertions / 56 deletions** (re-measured after the §9 corrections; the pre-correction number was 266/56).
- No `Source/`, `Config/`, `Content/`, `_staging` script, build, suite, editor or git operation was
  performed. The only `_staging` write is this file.

## 9. Corrections after the fold — 2026-12-08 (team-lead correction, verified on disk)

Two facts changed after §1-§8 were written; both were corrected in the docs, not left stale.

### 9.1 G-3 landed (was folded as "in flight / NOT landed")

- Receipt: `_staging/roadmap/w17_ui2_receipt.md` — §0: the controls rebind screen + subtitle-scale
  setting exist in source and "have never been compiled"; §8 "Handoff absorbed 2026-12-08"; §9 the
  build-blocker fix. The lane's completion time was reported by the team lead as 17:54; the receipt
  itself carries no timestamp (file mtime 2026-12-08 18:37).
- On-disk pointers re-read this session:
  - `Tests/GNMenuWidgetTests.cpp:4735` — `CDO->InteractAction` inside the hand-listed `Actions`
    array (11 actions).
  - `Tests/GNMenuWidgetTests.cpp:5031-5033` — `TEXT("the legend contributes 336 px for twelve
    lines, not %.1f")` / `FMath::IsNearlyEqual(LegendHeight, 336.0f, 1.0f)`.
  - `GNMenuSystem.h:69` — "an eight-minute night (480 s: 6 game hours x RealSecondsPerGameHour
    80 s, GrandpaNightGameMode.h:516)".
- Docs changed, all now "landed in working tree; merged build+suite pending":
  - `AGENTS.md` banner (`:104-111` region): G-3 moved out of the OPEN list; no-expected-reds sentence.
  - `AGENTS.md` Tests row: the "2 expected reds" paragraph replaced with the absorbed handoff.
  - `docs/ROADMAP.md:415` (owner-decision paragraph), `:504` (GAP-6), `:506` (reclassification
    sentence), `:575` (narrative receipt row), `:609` (w17 wave fold row).
  - `README.md:23-26` (Russian open list).
  - `BUILD_REPORT.md:15` (narrative row), `:27-33` (arithmetic + no-reds + build note),
    `:35-38` (G-3 landed + OPEN list).

### 9.2 The 2 expected reds are gone

`NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings` and
`...SettingsPageCarriesTheControlsLegend` no longer need to be expected reds: the edits they need
are on disk (§9.1 pointers). The third, `...EveryVerbHasAKey`, was already landed by the narrative
lane. No doc now predicts a menu red; the merged suite must still prove it.

### 9.3 Build context recorded, not turned into a status

- The merged build failed once on a real UHT error: `GNGameUserSettings.h(1892): Error:
  'GetSubtitleScaleMultiplier' conflicts with ...` — duplicate reflected name
  (`_staging/roadmap/w17_ui2_receipt.md` §9). The fix is on disk: the parameterless convenience is
  plain C++ with the UHT rule in its comment (`GNGameUserSettings.h:1888-1896`), the static
  overload remains the reflected one.
- The second compile error, `EKeys::MouseLeft`, is also fixed on disk: the only mouse-key reference
  in the module now reads `EKeys::LeftMouseButton` (`Tests/GNMenuWidgetTests.cpp:5346`); a grep for
  `EKeys::MouseLeft` over `Source/GrandpaNight/` returns 0.
- Both fixes are **uncompiled**; status stays "merged build+suite pending".

### 9.4 Counts unchanged

Nothing in §9 moves a suite count. 302/301/1 and 309/308/1 remain gate-lane receipts that predate
this tree and certify nothing here; +45 remains arithmetic only.
