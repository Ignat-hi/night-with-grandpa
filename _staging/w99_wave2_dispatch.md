# w99 wave 2 — implementer dispatch (orchestrator, 2026-12-06)

Source of truth for findings and batch composition: `_staging/w99_review_REGISTRY.md` §3.
This file records the orchestrator's amendments and ownership decisions. Nothing here
overrides the registry's file list except where stated.

## Amendments to the registry (late reports)

The triage inventory globbed before RV03 and RV32 were final and lists them as absent.
Both reports exist and are complete:

- `_staging/w99_review_RV03.md` — 11 findings (1 HIGH, 1 MEDIUM, 9 LOW), all in
  `GNMenuWidget.cpp/.h` (product) and `GNMenuWidgetTests.cpp` (tests).
  → product findings join **B6**; test findings join **B7** (B7 deferred, see below).
- `_staging/w99_review_RV32.md` — 34 findings (29 in assigned surfaces + 5 routed).
  → `.tools/audio/sfx2_gen.py`, `audit_audio.py`, `Art/WIP/paint_eyes_v44.py`,
  `Art/WIP/paint_mouth.py`, and the five `_staging` Python generators = new **B9**.
  → its two `Config/DefaultEngine.ini` findings are routed to W99-Config-Implement
  (Config ownership), not to a wave-2 batch.

## Amendments during the wave (orchestrator, measured 2026-12-06)

- **Registry rev-2 numbers:** 32 reports complete, 468 reported / 463 unique (62 HIGH / 159 MED /
  240 LOW / 2 INFO / 5 routed-ungraded). The v1 "411" is stale; do not quote it.
- **RV16-F11 split corrected:** it is a `GrandpaNightGameMode` finding and belongs to **B2**, not
  B6. Both lanes were messaged to confirm; B6's row is 45 unique findings.
- **D4 sequencing (B3):** B3 additionally owns `Tests/GameplayHomeTests.cpp:1317-1364`
  (`FGNHomePhase4AudioRowsPinnedTest`) — the RV14-02 pin edit only. Measured: the pin compares
  `GetBeatName`/`GetBeatGddRef` for FlatAmbience/HoldTheDoor/PeepholeWatch/DawnWin, so it goes red
  only if RV14-02 renames a row or changes a GddRef. B3 updates those literals in the same wave so
  the Home test is not left red; no other part of that file.
- **B4 addendum:** (see below)

- **B4 addendum: STALE — the lane had already fixed it inside RV07-F11.** The `:865`/`:850`
  pointers the orchestrator measured were from the pre-edit tree. Current disk (re-measured):
  the call is `GNThreat.cpp:890` `InitCapsuleSize(44.0f, 98.0f)`, the block reads
  `:1244` `… -> 196 cm (GNThreat.cpp:890)`, `:1252` `(325.1 -> 196)`, `:1269` `196 cm of
  collision`, the only remaining `192` is the intentional history line `:872`, and
  `GNThreat.cpp:850` has zero references. `Config/DefaultEngine.ini:936` already carries
  44/196, so the navmesh matches. No edit was needed; no lane touched `Config/**`.

## Batch split for wave 2

Registry batch **B8** is split: `B8a` (RV12 cutscene + RV26 subtitle/cutscene rows)
runs now; `B8b` (RV11 NitCalibration + RV24 remaining) is **deferred** until
IMPL-RV24-NitReflex releases `GNNitCalibration*`, `Tests/GNNitMathTests.cpp`,
`Tests/GNReflexRowTests.cpp`.

**B7 (UI/menu TESTS) is deferred to wave 3**, not because of file overlap but because
its duplicate diagnoses (registry D4: RV15-F4/RV25-8, RV15-F10/RV17-H1) require B6's
product behaviour to be final before the tests are rewritten to measure it. Landing
B7 in the same wave would let two agents write assertions against two different
product states.

Wave 2 roster: B1, B2, B3, B4, B5, B6, B8a, B9 (8 implementers, exclusive files).
Running concurrently but owning other files: W99-CVar-Migration (3 settings/menu files
+ queued `Tests/GNReflexRowTests.cpp`), W99-Config-Implement (`Config/*.ini`),
IMPL-RV24-NitReflex (Nit/Reflex/Calibration files).

## Decisions on the registry's D-list

- **D1** (RV30 vs RV31 StreamlineCore, contradictory severities on shared lines):
  one finding per shared line, severity from the more severe lane; all `Plugins/**`
  review fixes are **deferred to a later plugin wave** (migration-owned surface).
- **D2** (RV02/RV06 target CVar-owned files): deferred until W99-CVar-Migration
  finishes; then re-validated at the post-fix lines. Not dispatched blind.
- **D3** (baseline has three reds): the two Settings.CVars reds are being fixed by
  W99-CVar-Migration (production already edited and build-green; test half queued
  behind IMPL-RV24). No implementer may treat the suite as green yet, and none may
  edit those files.
- **D4** (coordinated fixes): B1 lands the cloth weight-map group together; menu
  contrast duplicates are centralised in B6 now and B7 next wave; play-map GDD refs
  stay in B3 (RV14-02) while the Home-test pins are deferred with the level-content wave.
- **D5** (SkipWithReason + return true is suite-wide): **accepted for this wave**.
  `run_suite.ps1` stays off-limits. Individual batches must replace warn-and-pass
  fixture guards with real failures where their report identifies one, but the tally
  itself is not changed mid-migration.
- **D6** (RV13 body count 6H/7L): use the body tags. RV13-1's "delete GNSpatialDownmix"
  is a product decision — B3 must report it, not act on it.
- **D7** (product fixes inside test-lane reports): B6 owns `GNMenuWidget.cpp` (RV17-L9,
  RV03 product); B8a owns the cutscene endpoint clamp (RV26-04).
- **D8** (5.8 engine citations in plugin reports): no plugin work this wave; when it
  runs, every engine citation is re-read against `E:\fortnite\UE_5.9` first.

## Standing constraints for every wave-2 implementer

- Exclusive ownership: edit ONLY the files named for your batch in registry §3 (as
  amended here). Two agents never share a file.
- Global denylist regardless of batch: `Config/**`, `Plugins/**`, `*.uplugin`,
  `NightWithGrandpa.uproject`, `.buildfix/**`, `_staging/*.ps1`,
  `GNGameUserSettings.cpp/.h`, `GNMenuSystem.cpp`, `Tests/GNReflexRowTests.cpp`,
  `Tests/GNNitMathTests.cpp`, `GNNitCalibration*` (owned by lanes named above).
- Re-verify every finding at the current on-disk line before editing. The tree has
  moved under the reports (UE 5.9 migration and other lanes). Mark findings
  STALE/REJECTED with evidence rather than forcing a fix.
- No builds, no editor, no suite. Static verification only; the orchestrator runs one
  build gate after the wave lands.
- No commits or pushes.
- Report per finding: FIXED (final line numbers) / STALE / REJECTED / DEFERRED;
  plus files changed, `git diff --stat`, and residual runtime claims marked UNVERIFIED.
