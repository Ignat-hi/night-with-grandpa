# Docs integration — 2026-12-08 (editor wave · gate lane)

Lane: docs-integration. Sole writer of `AGENTS.md`, `README.md`, `docs/ROADMAP.md`,
`BUILD_REPORT.md` for this pass. No `Source/`, `Config/`, `Content/` or other `_staging` file was
touched. No build, editor or test run was performed by this lane; every number is quoted from a
log/receipt another lane produced, and each pointer below was re-read in this session.

Sources of record consumed: `_staging/roadmap/editor_wave_receipt.md` (40 184 B measured
2026-12-08 11:24:50), `_staging/roadmap/w10a/w10a_night2.json`, its log copy
`_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy` (665 429 B),
`_staging/roadmap/gate_receipt.md` + `gate_ledger.md`, `_staging/roadmap/w12_render_fix_receipt.md`,
`_staging/roadmap/materials/logs/dry_preflight_20261208-055534Z.log`, `_staging/unitsfix_probe_before.json`.

## Measured pointers used (all re-read this session)

| Fact | Pointer | Exact text (quoted portion) |
|---|---|---|
| Night outcome | `w10a_night2_20261208-053516.log.copy:4607` | `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.010 event=OnNightSurvived` |
| Pawn | same log `:3678`, `:3729` | `playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(0.0,-1000.0,103.1) … engine_would_have_picked=PlayerStart_1`; `PIE pawn GNCharacter_0 at [0.0, -1000.0, 101.3] (dist_xy=0.0 cm from PlayerStart_0, dz=-1.8)` |
| Nav gate race | same log `:3563`, `:3612`, `:3728` | `ok=False None (point is off the navmesh)` → `ok=True [-0.0, -1000.0, 20.0]` → `nav gate PIE-world … ok=True` |
| Live Stalk/Charge | same log `:3885`, `:3965` | `PIE evasion chase ON at 58.1 s (state:charge)`; `… at 82.4 s (state:stalk)` |
| Chases | same log `:3864`, `:3941`, `:4251`, `:4324` | CHASE_1 contact 4007→1588 cm; CHASE_2 contact 5227→7490 cm |
| Evasion stats | `w10a_night2.json`; log `:4643`-area `NIGHT2 evasion` | `move_ticks=28465 walk_ticks=19939 sprint_ticks=8526 idle_ticks=0 min_dist_cm=336.3` |
| Wrapper | `w10a_night2_wrapper_run2.log:150` | `driver_finished=True night_ok=True` |
| Suite `-nullrhi` | `_staging/testrun_gate_baseline_nullrhi.log.copy:2833`, `:5359` | `Found 302 automation tests …`; only red `Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels}` |
| Suite RHI | `_staging/testrun_gate_final_rhi.log.copy:3587`, `:6131` | `Found 309 automation tests …`; only red = same test |
| Refbone gate | `_staging/testrun_gate_final_rhi.log.copy:4752`, `:4755`, `:4832` | `runtime spine02: s=(1.00,1.00,1.00)`; `refbone scale gate: max_abs_scale_minus_one=2.384e-07 bones_not_one=0 of 25`; `threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm` |
| Gate build | `_staging/gate_final_build.log:7`, `:210` | `LINT: PASS - 0 findings across 61 translation units.`; `Result: Succeeded` |
| Materials preflight | `dry_preflight_20261208-055534Z.log:155`, `:156-168`, `:681`, `:693`, `:697`, `:699` | `47 SM_*.obj on disk, 34 in the tables above`; 13 `MISSING FROM THE TABLES: SM_Tower_…`; `PREFLIGHT COMPLETE  --  0 warnings, 13 failures`; `It wrote no .uasset, no .umap and no Config.`; `*** 13 FAILURES -- do NOT run --real until they are fixed ***`; `INGEST_LEVEL_MATERIALS VERDICT: FAIL  mode=DRY exit=1 failures=13 unfilled=0 engine_slots=0 -- dry run: 13 preflight failure(s)` |
| PhysicsAsset abort | `_staging/roadmap/editor_wave_receipt.md:360` | `[rebuild_physics_v2] ABORT post-create read failed: skeletal_body_setups unreadable` |
| 5.9 header | `E:\fortnite\UE_5.9\...\PhysicsEngine\PhysicsAsset.h:212-213` | `UPROPERTY(instanced)` / `TArray<TObjectPtr<USkeletalBodySetup>> SkeletalBodySetups;` |
| Units probe | `_staging/unitsfix_probe_before.json` | `mesh_height_cm=181.8651`, `mesh_origin_z_cm=90.9326`, `bone_count=25`, every `local_scale` `[1.0,1.0,1.0]` |

## Edits — `AGENTS.md`

1. **Header, engine banner.** Old: `⛔ **5.9 runtime verification has NOT been run** — runtime receipts here are 5.8-era.` New: that sentence kept and marked SUPERSEDED, followed by a `✅ **P0-2 RUNTIME ACCEPTANCE — DELIVERED 2026-12-08 (editor wave, night run 2).**` block: 360.010 s night, authored pawn (`:3678`, `:3729`), evasion stats, both chases vs a moving threat (4 628.8 / 3 124.4 cm), first live Charge 58.1 s / Stalk 82.4 s, nav gate `:3563`→`:3612`→`:3728`, cutscene `:3801` `mirrored_events=7`, run 1 kept as degenerate history; paths JSON / log copy / wrapper / receipt.
2. **§4 PhysicsAsset row.** Appended: `⛔ **2026-12-08 editor attempt: BLOCKED at rc=4, nothing written.**` — asset created in memory, aborted before save (`editor_wave_receipt.md:360`), `PhysicsAsset.h:212-213` quote, target asset absent, live assets byte-identical to backups, Plan B-C++ pending research.
3. **§4 new row `Units (FBX reimport)`** inserted between PhysicsAsset and PIE. Content: reimport STOPPED at its own positive control; live root and all 25 bones local scale 1.0; mesh 181.8651 cm; RHI gates `:4752`/`:4755`/`:4832`; import NOT owed; what removed the 100× stays `UNVERIFIED`.
4. **§4 PIE row.** Appended `✅ **2026-12-08 — 5.9 PIE ACCEPTANCE DELIVERED (run 2).**` with the run numbers and pointers; the older 5.8-era receipts kept as history.
5. **§4 Tests row.** Prepended: counts stand because no `Source/` change; `-nullrhi` **302/301/1** and RHI **309/308/1** counted separately from each log's own `Test Completed` lines, only red the by-design chase test.
6. **§4 Level-materials row.** Appended the Stage D block: dry preflight FAIL, `47 vs 34`, the correct 13 `SM_Tower_*` names (`AntennaMast, CableDrum, CableTray, ConduitRun, Gauge, Insulator, Plinth, ServicesBracket, SignPlate, ValveWheel, VentCap, VentLouvre, Winch`), log pointers, `run_real.ps1` not run, all 13 `.uasset` exist, origin of the extra objs `UNVERIFIED`.

## Edits — `docs/ROADMAP.md`

1. **§0 one-sentence state:** nullrhi 302/301/1, P0-2 delivered on 5.9, release WAYPOINT with recook in progress.
2. **§2 `Suite (-nullrhi)` row:** 302/301/1 with `gate_baseline_nullrhi.log.copy`; 287/286/1 kept as prior history.
3. **§2 `Suite (RHI)` row:** appended final gate re-confirmation 309/308/1 (`gate_final_rhi.log.copy`); populations never paired.
4. **§2 `5.9 runtime` row:** ✅ DELIVERED — the Stage A/run-2 numbers and what is still owed.
5. **P0-2 section:** replaced the `🚧 PARTIALLY DELIVERED 2026-12-07` block with `✅ DELIVERED 2026-12-08` — 360.010 s night, pawn, evasion, chases, Stalk/Charge firsts, nav gate, cutscene mirror, Stage A map/nav/render outcomes, run 1 as history, still-owed list.
6. **P1-7:** appended the dry-preflight block with exact quotes and the 13 correct mesh names; `run_real.ps1` not run; 2026-10-17 34/34 explained; objs' origin `UNVERIFIED`.
7. **P1-9:** appended `⛔ 2026-12-08 editor attempt: BLOCKED at rc=4, nothing written` with the 5.9 header fact and Plan B-C++ pending research.
8. **W10 row:** appended the delivered P0-2 run-2 summary, Stage A renders PARTIAL, Stage B/C/D outcomes.
9. **W11 row:** appended A0 STOPPED (unitsfix not owed) and A1 attempted/blocked.
10. **W12 row:** appended recook IN PROGRESS; release stays a WAYPOINT; gate lane closed with 43 arms / 41 red / 0 unproven.
11. **§7 receipts:** added rows for `editor_wave_receipt.md` (size measured this session), the w10a night-2 JSON + log copy, and `gate_receipt.md` + `gate_ledger.md`.
12. **§8 decisions log:** added the 2026-12-08 row (P0-2 delivered, gate closed, blocked items, release WAYPOINT).

## Edits — `BUILD_REPORT.md`

1. **New top block** `SESSION RECEIPT OF 2026-12-08 (editor wave · gate lane · docs integration) — THIS BLOCK IS NEWEST`, inserted directly under the title: P0-2 delivered (night run 2 + pointers), Stage A, both suite populations, the three blocked items with measured causes, release WAYPOINT, still-owed list.
2. **2026-12-07 truth-pass header** amended: marked `⛔ SUPERSEDED BY THE 2026-12-08 SESSION RECEIPT ABOVE; kept in full as history` and its 270/269/1 count marked superseded.
3. **§0.3 session ledger:** appended the 2026-12-08 row; the 2026-10-04 (21:34) row's "Still true?" cell marked `figures superseded by the blocks above` — its content untouched.
4. `§0.13` and `§0.13.9` untouched.

## Edits — `README.md`

1. **Header horizon (lines 7-11):** the sentence `и **рантайм-проверки на 5.9 ещё не было**: ни PIE, ни запечки навмеша, ни кука, ни кадра` replaced with a dated `⛔ ПРАВКА 2026-12-08: … БОЛЬШЕ НЕВЕРНО` paragraph citing the PIE night, navmesh 44/196 across three levels, cook/pak and frames; 5.8 runtime receipts re-labelled history.
2. **Kороткая таблица, PIE:** added a `✅ ПРАВКА 2026-12-08` row after the 2026-10-01 amendment — run-2 outcome, authored pawn, evasion stats, chase travel, first live Stalk/Charge, nav gate, run 1 as degenerate history; paths.
3. **Тесты row:** prepended the 2026-12-08 current receipts (`-nullrhi` 302/301/1, RHI 309/308/1, both MISSING 0, only red by-design chase test, 43/41/0 gate arms, populations never paired) and marked the 287 entry as history.

## Corrections made during this pass (self-caught)

- An initial draft of the ROADMAP P1-7 list named the wrong 13 `SM_Tower_*` meshes. Re-read
  `dry_preflight_20261208-055534Z.log:156-168` and replaced them with the measured names.
- The `:681` and `:699` quotes were whitespace-collapsed; re-quoted exactly.
- The editor receipt's size grew between the brief (39 101 B) and this pass (40 184 B,
  mtime 11:24:50); the doc now says "measured this session; owner may still append" instead of
  quoting the inherited size.

## Left `UNVERIFIED`

- What removed the 100× bone scale between 2026-10-16 and 2026-11-07.
- Origin of the 13 extra `SM_Tower_*.obj` in `_staging/geo/out`.
- Settings-bottom render and loading-screen instantiation (both NOT PROVEN in the receipt).
- A human listen (voice/music/subtitle counts are log fields, not ears).
- Release state — a build lane is recooking; no partial log was read as a fact.
