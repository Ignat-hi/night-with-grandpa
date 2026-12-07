# w99 wave 3 — implementer dispatch (orchestrator, 2026-12-06)

**Gate: wave 3 does not launch until the wave-2 build gate reports `Result: Succeeded` AND the
`-nullrhi` suite is green except the known-by-design `EscapeAndLoseGatesResolveAgainstRealLevels`.**
Wave 2 is B1–B6, B8a, B8b. This file is preparation, not a launch order.

**Gate amendment 2026-12-07 (suite run `_staging/testrun_w99e_nullrhi.log`, 269 found / 263
success / 6 fail, vs baseline `testrun_w99_nullrhi.log` 3 fail):**
build is GREEN (`_staging/w99_wave2_build2.log`, `Result: Succeeded`, 0 errors). Of the six reds,
two are by design (`EscapeAndLoseGatesResolveAgainstRealLevels`,
`Cloth.SimConstraintsAreAuthored` — the cloak re-author has not run). Three are wave-2
regressions — a MIXER-parser off-by-one (`dB]` ends at `DbAt + 2`, the guard demanded `+3`:
`GNAudioDirectorTests.cpp:1060`), the missing `!bAtEnd` term on Cancel's `SetIsEnabled`
(`GNNitCalibrationWidget.inl:657`), and a PaperWhite NaN-floor assertion expecting 100 from
`ClampPaperWhiteNits(250, NaN, …)` which is 250 by the header's own contract — and are fixed by
lanes G1–G3; wave 3 waits for their rebuild + re-run. The sixth, **`MenuRowsEmitCVarReceipts`, is
the pre-existing D3 baseline red** (it failed at baseline too, at `GNReflexRowTests.cpp:952`, now on
the stricter `changed=` assertion `:1209`: GI row `changed-lines=0 of 4` because the persisted
`GIMode` and the live cvars disagree). It is **assigned to B12/D9**, whose outcome requirements
already name this contract; B12 must turn it green or report the engine-evidence case that
prevents it. The gate passes on the three-red set and on all three G-lane fixes being verified by a
re-run.

Sources: `_staging/w99_review_RV02.md` (10 findings), `_staging/w99_review_RV06.md` (15),
`_staging/w99_review_RV29.md` (20), `RV30` (16), `RV31` (15), and the level-content rows of
`RV22`/`RV21`/`RV28`/`RV13` recorded in `w99_review_REGISTRY.md` §6.

Batch numbering continues the registry: B10/B11 already name the plugin batches. New batches are
**B12–B15**. B7 (UI/menu tests) stays **wave 4** — B12/B13 change the settings and Esc semantics
its assertions must measure. **Amendment 2026-12-07:** a wave-2 addendum lane **B7a** was
dispatched to sync three mechanical fixtures B6 reddened (`GNHudWidgetTests.cpp` colour
fixtures, `GNMenuWidgetTests.cpp:3942/:3978` overflow policy, `GNLoadingScreenTests.cpp:197`
lockup height). B7 must re-read those three files before editing — B7a changed them after the
RV15/RV17/RV09 reports were written — and B7 still owns the loading-screen pool/contrast
re-derivation, which needs a fresh render and was explicitly out of B7a's scope.

## Roster

| Batch | Objective | Exclusive files |
|---|---|---|
| B12 | Settings: launch-apply contract, tier verification, RR invariant, defaults, stale claims (RV02 01–10) | `Source/GrandpaNight/GNGameUserSettings.cpp`, `GNGameUserSettings.h` |
| B13 | MenuSystem: Esc routing, pause verification, pending-state, calibration lifetime, dead code, stale pointers (RV06 01–15) | `Source/GrandpaNight/GNMenuSystem.cpp`, `GNMenuSystem.h`; `Character/GNCharacter.cpp` — **`HandleMenuToggle` only**, and only after B4 releases it |
| B10 | StreamlineCore/NIS/feature plugin fixes (RV30, RV31 — D1 dedupe) | `Plugins/StreamlineCore/**`, `Plugins/NIS/**`, `Plugins/Streamline{DLSSG,DeepDVC,NGXCommon,Reflex}/**`, `Plugins/Streamline/**` |
| B11 | DLSS/DLSSMoviePipelineSupport plugin fixes (RV29) | `Plugins/DLSS/**`, `Plugins/DLSSMoviePipelineSupport/**` |
| B14 | Three remaining RV32-L-18 comment bullets in Config | `Config/DefaultEngine.ini` — **comments only, no key/value edits**; `Config/DefaultDeviceProfiles.ini` — the third bullet |

B14 anchors, measured 2026-12-06, with what the comment claims vs what is true:
- `Config/DefaultEngine.ini:369-373` — the DLSS block says "Installed … from the official UE 5.8
  plugin package … Plugin descriptors declare EngineVersion 5.8.0 = exact match." The nine
  `.uplugin` manifests were bumped to 5.9.0 during the migration, so the "exact match" sentence is
  now false. Keep the package provenance (the zip *is* a 5.8 package) and correct the manifest
  statement to the measured 5.9.0.
- `Config/DefaultEngine.ini:913` — "the guard is editor-session-only on 5.8.3". Re-read the cited
  `NavigationSystem.cpp:1059-1070` in `E:\fortnite\UE_5.9` and re-point/restate for 5.9; do not
  carry the 5.8 sentence.
- `Config/DefaultDeviceProfiles.ini:196-198` — comments claim
  "`r.Lumen.HardwareRayTracing.LightingMode` … project DefaultEngine.ini:90 sets 0". Measured:
  `DefaultEngine.ini:90` is a comment line, and **no `LightingMode` key exists anywhere in
  `Config/`** — the only occurrence is this comment itself. State what the project actually does
  (nothing) and keep the cvar explanation as reference only.
- **Fourth bullet (added 2026-12-07 from B6 RV16-F6):** `Config/DefaultGame.ini:45-46` still
  cites the old `GNSubtitleWidget.h:35` advice; B6 rewrote that header block (`GNSubtitleWidget.h:10-32`,
  VoxCPM2 + staged `../Audio/Voice`). Re-point or restate the comment. Comments only — no key/value edits.
| B15 | Level-content tests: replace assertions that cannot fail (RV22 24, RV21-4..9/14..17 10, RV28-4..7/9 + GNPhysicalMaterial 2 + ModuleBoundary 2, RV13-14/17/19/20 4) | `Tests/GameplayParkTests.cpp`, `Tests/GameplayFactoryTests.cpp`, `Tests/GameplayHomeTests.cpp`, `Tests/GameplayTowerTests.cpp`, `Tests/GNPhysicalMaterialTests.cpp`, `Tests/GNModuleBoundaryTests.cpp`, `GNPhysicalMaterialAuthor.cpp/.h` |

## Decisions

- **D9 (RV02-01/02 — the launch-apply contract).** The persisted AA/RR choice must be what the
  runtime holds at every launch, and the menu must never show a mode the cvars do not hold. The
  current latch produces both failure modes: a fresh profile gets TSR with DLSS off (SetToDefaults
  latches before the outer apply), and a returning player who chose TSR gets the ini's DLSS on.
  The class's own UPROPERTY default is `AAMode = TSR` (`GNGameUserSettings.h:1361`) while the ini
  ships DLSS on with preset 12 — B12 must reconcile those two halves and state the resulting
  contract in both files. **Outcome requirements, not a mechanical patch:**
  1. Fresh profile on a DLSS-capable machine boots into the project's shipped default (DLSS SR +
     RR on, preset 12), matching `Config/DefaultEngine.ini`.
  2. A persisted choice is honoured on every launch: runtime cvars equal the persisted fields on a
     capable machine.
  3. On a machine without DLSS, the fallback is coherent — the AA row tells the truth about what is
     running, and a refusal is recorded, not swallowed.
  4. Every outcome is observable: the log names requested vs applied for each of these paths.
  If B12 finds a case that makes requirement 2 wrong (e.g. a mode the engine cannot select), it
  reports the case with engine evidence and does not force a fix.

- **D10 (RV02-05 — RR invariant).** Ray Reconstruction cannot run without DLSS upscaling. Enforce
  the invariant in both directions at the settings-class boundary: RR On while AA is not DLSS
  selects DLSS AA in the same act; selecting a non-DLSS AA forces RR Off. Both latch and both are
  recorded, so the row is never "On" while `r.NGX.DLSS.DenoiserMode=0`. The implementer may choose
  the exact mechanism; the invariant is the requirement.

- **D11 (RV06-01 — Esc semantics).** Esc on **Settings** routes through `BackFromSettings()` (pause
  origin → PauseMenu, main-menu origin → MainMenu) instead of `CloseMenu()`. Esc on **PauseMenu**
  keeps closing (resume). Esc on the **MainMenu** keeps its current behaviour — dismissing the
  front end starts the night, the same outcome as Play — but that becomes documented at the toggle
  and covered by a test, because it is currently undocumented. Esc on **NightResult** stays inert
  (the result page requires a choice; it is the one UIOnly screen). The policy lives in one place;
  `HandleMenuToggle` must not grow a second copy of it.

- **D12 (RV06-02/03 — pause).** After `SetPause`, require `PC->IsPaused() == bPauseRequested`;
  on mismatch keep `bStatePending`, log the observed state, and keep retrying. Apply the input
  mode independently of pause success (an open screen derives its input mode from being open).
  The timeout line carries the last failure reason instead of always naming a missing controller.

- **D13 (RV32 H-1/H-2 — audio content).** B9's generator fixes are **code-only by design**. The
  three silent layers and the gear-train imbalance remain baked into the shipped WAVs until the
  generators are re-run and re-imported. That is a content change (87 WAVs), needs a listening
  gate and an import lane, and is **not part of any wave** — it happens only if the owner asks.
  No wave-3 lane may execute a generator.

- **D14 (RV32 Config).** Five of six Config findings were already applied before wave 3 (M-6, M-7,
  M-8, L-17, L-19 — verified by triage). Only L-18's three comment bullets remain, and B14 owns
  exactly those. Do not re-dispatch the five.

- **D15 (RV32 R-1..R-5).** Verified DONE by B9 this session: the five `_staging` generators were
  retargeted to `E:\fortnite\UE_5.9` (incl. R-2's ResonanceAudio SADIE path at
  `gen_folddown.py:60`). Diff +6/−6, comments untouched.

## Standing constraints (unchanged from wave 2)

- Exclusive ownership: edit ONLY your batch's files. Two agents never share a file.
- Global denylist regardless of batch: `Config/**` (except B14's comment-only scope), `*.uplugin`,
  `NightWithGrandpa.uproject`, `.buildfix/**`, `_staging/*.ps1`, and any file owned by a running
  lane. `GNGameUserSettings.*` and `GNMenuSystem.*` are now free — their CVar-migration owner
  finished; B12/B13 own them for this wave.
- Re-verify every finding at the current on-disk line before editing. The tree moved under the
  reports (UE 5.9 migration, wave-2 edits). Mark STALE/REJECTED with evidence rather than forcing
  a fix. RV02/RV06 line numbers in the reports predate the CVar migration's +46-line shift; the
  anchor symbols, not the numbers, are authoritative.
- No builds, no editor, no suite. Static verification only; the orchestrator runs one build gate
  after the wave lands.
- No commits or pushes.
- Report per finding: FIXED (final line numbers) / STALE / REJECTED / DEFERRED; plus files
  changed, `git diff --stat`, and residual runtime claims marked UNVERIFIED. For plugin batches:
  every engine citation re-read against `E:\fortnite\UE_5.9` first (D8), and one finding per shared
  line with the more severe lane's severity (D1).
