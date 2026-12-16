# w24 audit — closure pass on carried `UNVERIFIED` rows (lane L16)

Scope: `docs/ROADMAP.md` §6.4 (carried `UNVERIFIED`, lines 605–719) plus the Q9/§5.1 readiness row.
Read-only study, 2026-12-17, branch `main`, HEAD `b8efc36` with the uncommitted w24 working tree.
Only this file was written. Every claim below was measured in this session; anything not measured is
marked `UNVERIFIED`.

## Summary

| Item | Question | Status |
|---|---|---|
| A | Loading-screen streamable-handle stall reachability | **CLOSED-BY-MEASUREMENT (source mechanism)** / **STILL-UNVERIFIED (runtime reachability — needs PIE/packaged forced-stall run)** |
| B | Credits page `bIsFocusable` + input-mode re-apply | **CLOSED-BY-MEASUREMENT (source path)** / **STILL-UNVERIFIED (live keyboard focus/Enter, packaged run)**; also corrects the false "w19/w73 mouse-reachable" parenthetical |
| C | What removed the 100× bone scale between 2026-10-16 and 2026-11-07 | **CLOSED-BY-MEASUREMENT** — commit `626d964` (2026-11-07) + `Research/w94_anim_fix_2026-11-07.md` |
| D | Q9 rain replacements readiness | **READY — OWNER APPROVAL OWED** (9 candidates + licences + REAPER preview on disk and measured; old files untouched) |
| E | Other §6.4 carried rows settleable read-only | **1 FIXED-BY-MEASUREMENT** (other three maps carry no carousel prop) + 1 contradicted parenthetical (credits w19/w73) + several current rows re-verified; 1 stays `UNVERIFIED` |

---

## A — loading-screen streamable-handle stall (ROADMAP §6.4 line 644)

**Status: CLOSED-BY-MEASUREMENT for the source question (no timeout arm, only two dismiss arms, no
cancel path, production path loads the already-resident map); STILL-UNVERIFIED / NEEDS-RUNTIME for
whether a valid, never-completing, never-cancelled handle can actually occur in a packaged/PIE run.**

### `CanDismissNow` — exact shipped predicate (`Source/GrandpaNight/GNLoadingScreen.cpp:1918-1958`)

```cpp
const bool bCompleteAndHeld =
    (ProgressState == EGNLoadingProgressState::Complete)
    && (GetCompletionDwellRemaining() <= 0.0f);
const bool bRefusedAndHeld =
    (ProgressState == EGNLoadingProgressState::NoSource)
    && bLoadAttempted
    && (SecondsInState >= FMath::Max(0.0f, MinimumDwellSeconds));
return bCompleteAndHeld || bRefusedAndHeld;
```

- Two arms only; **no timeout arm** (comment at `:1920` describes the two arms; `:1939-1940` says a
  never-asked screen returns false; `:1942-1946` "not a self-destruct").
- Header has no timeout property: `GNLoadingScreen.h:825` (`TSharedPtr<FStreamableHandle> StreamableHandle`),
  `:847` (`MinimumDwellSeconds = 0.75f`), `:857` (`bLoadAttempted`), `:678` (`CanDismissNow` declaration).
- The only removal request is `GrandpaNightGameMode.cpp:1034-1041`:
  `if (NightStartLoadingScreen->CanDismissNow()) { RemoveFromParent(); NightStartLoadingScreen = nullptr; ... }`
  in `TickNightStartLoadingScreen` (`:1004-1042`, called from `Tick` `:1894`).

### Why it can (only) stall

- `PollProgress` (`GNLoadingScreen.cpp:1674-1704`): invalid handle → `SetProgressState(NoSource)` + return
  (`:1680-1684`); `StreamableHandle->HasLoadCompleted()` → `SetProgressState(Complete)` +
  `ApplyReportedProgress(1.0f)` + return (`:1693-1698`); otherwise `SetProgressState(Streaming)` +
  `ApplyReportedProgress(StreamableHandle->GetProgress(...))` (`:1700-1703`). Called each tick at `:2258`.
- `SetProgressState` (`:1721-1748`): refuses `Complete` without a valid handle (`:1728-1731`); entry to
  `Complete` resets `SecondsInState = 0` (`:1741-1745`).
- `BeginLoadForArea` (`:1535-1595`): resets handle (`:1540`), `NoSource` (`:1546`), `SecondsInState = 0`
  (`:1551`), `bLoadAttempted = true` (`:1557`); null path / `!UAssetManager::IsInitialized()` → return false
  (`:1567-1571`); `RequestAsyncLoad(...)` with `bManageActiveHandle=false`, `bStartStalled=false`, tag
  `"GNLoadingScreen"` (`:1573-1579`); invalid handle → `NoSource` + false (`:1581-1587`); valid →
  `Streaming` (`:1592`).
- `AdvancePhase` (`:1637-1668`) resets handle/state (`:1648`, `:1650`, `:1658`, `:1665`).
- **No cancellation path exists**: grep across `Source/GrandpaNight` for `CancelHandle|CancelAsyncLoad`
  gave 0 hits; `StreamableHandle.Reset()` appears only at `GNLoadingScreen.cpp:1540` and `:1648`.
- Engine: `StreamableManager.cpp:1299-1339` (`CompleteLoad`): logs the error if `Error.IsSet()`
  (`:1301-1311`), then `if (IsActive()) { bLoadCompleted = true; ... }` (`:1313-1315`). `IsActive()` is
  `!bCanceled && !bReleased` (`StreamableManager.h:221-224`); `HasLoadCompleted()` returns `bLoadCompleted`
  only (`:203-206`). So even an errored load completes **when active**; only a handle that is cancelled or
  released, or whose async completion never runs, can stay `Streaming` forever.
- Production caller: `PresentNightStartLoadingScreen` (`GrandpaNightGameMode.cpp:1044-1124`) builds
  `PackageName = UWorld::RemovePIEPrefix(World->GetOutermost()->GetName())` (`:1103`) and calls
  `Widget->BeginLoadForArea(Phase, FSoftObjectPath(PackageName))` (`:1104`); the comment at `:1098-1102`
  records that the Play path's package is the map the night is already running in, "so it is resident and
  the handle completes on the first poll". A null/refused path is covered by the `NoSource` arm.
- Tests (`Tests/GNLoadingScreenTests.cpp`): `HoldsAtCompletion` `:1365-1610` (two-arm policy + refusal
  arm), `MakesNoNumberWithoutASource` `:1015`, `SeamLevelNameMapsToTheAuthoredArea` `:2832`,
  `SeamInstantiatesDrivesAndDismisses` `:2889` (`LoadSynchronous(ResidentPath)` then Complete, false
  during dwell `:2955-2963`), `SeamRefusedSourceStillDismisses` `:2968-3007` (null path). **No test drives
  a valid-but-never-completing handle.**
- Prior verification: `_staging/roadmap/w22/w22_engine_verify.md` §2.7 `:393-434` and residual table
  `:472-480` reached the same engine-level conclusion; its "Force a load that never completes … and
  observe the screen" task remains unexecuted.

**Exact one-line ROADMAP §6.4 edit (replace the loading-screen clause on line 644):**
`**whether a loading-screen streamable handle can stall** — ✅ **source half CLOSED 2026-12-16 (w24 audit):** \`CanDismissNow\` has only two arms (\`GNLoadingScreen.cpp:1918-1958\`: Complete+dwell, NoSource+bLoadAttempted+dwell), no timeout arm, and no cancel path exists in the module (0 \`CancelHandle|CancelAsyncLoad\`; \`StreamableHandle.Reset()\` only at \`:1540\`/\`:1648\`); the sole production caller requests the already-resident current map package (\`GrandpaNightGameMode.cpp:1103-1104\`) and dismisses only at \`:1034-1041\`; engine \`CompleteLoad\` sets \`bLoadCompleted\` on error too when active (\`StreamableManager.cpp:1299-1315\`, \`StreamableManager.h:203-206,221-224\`); **runtime reachability of a valid never-completing handle stays \`UNVERIFIED\`** (no test drives one; needs a forced-stall PIE/packaged run) (\`_staging/roadmap/w24/audits/unverified_closure.md\` §A)`

---

## B — credits page `bIsFocusable` + input-mode re-apply (ROADMAP §6.4 line 644)

**Status: CLOSED-BY-MEASUREMENT for the source question asked (the shipped credits page is a page of
the single `UGNMenuWidget`, does not set `bIsFocusable` / override `NativeSupportsKeyboardFocus`, places
focus on the Back row's `UButton`, and input mode IS re-applied on screen change); STILL-UNVERIFIED for
live keyboard focus / Enter activation in a running packaged build. The ROADMAP parenthetical "the page
was verified mouse-reachable in w19/w73" is contradicted by the receipts on disk.**

- **No `bIsFocusable` / keyboard override on the menu widget**: grep across `Source/GrandpaNight` for
  `bIsFocusable|NativeSupportsKeyboardFocus|NativeOnKeyDown|SetIsFocusable|SetUserFocus` returns only:
  `SetIsFocusable(true)` at `GNMenuWidget.cpp:1713` (inside `UGNMenuRowWidget::ConfigureRebindRow`,
  rebind rows only; comment `:1707-1712`), `UGNMenuRowWidget::NativeOnKeyDown` `:2276-2310` (rebind
  capture only), and `RowButton->SetUserFocus(OwningPlayer)` at `:3953` inside
  `UGNMenuWidget::ApplySlateFocus` (`:3899-3967`; guarded by `GetOwningPlayer()` `:3943` and
  `GetCachedWidget().IsValid()` `:3951`, else sets `bFocusRequestPending` retried in `NativeTick`
  `:4192-4200`). `GNMenuWidget.h:386` (`UGNMenuRowWidget`), `:647` (`UGNMenuWidget`), `:823`
  (`GetCreditsLineCount`), `:996` (`CreditsLineCount`) carry no focus declarations.
- **The credits page is text blocks + one Back row**: `AddCreditsSection` `GNMenuWidget.cpp:3385-3456`
  (heading + body `UTextBlock`s, deliberately no focus stops); credits page build `:3214-3220`; the row's
  button is a `UButton` (`:1908-1909`, `OnClicked.AddDynamic(this, &UGNMenuRowWidget::HandleClicked)`
  `:2175`), and Slate `SButton` is focusable (`SButton.h:241`, `SButton.cpp:271`). `ShowPage`
  `:3646-3750` rebuilds rows (`:3705`) and arms selection with `SelectedRowIndex = INDEX_NONE;
  MoveSelection(0);` `:3733-3734`, which calls `ApplySlateFocus()` (`:3999`/`:4017`).
- **Esc route**: `UGNMenuSystem::ToggleMenuFromEscape` `GNMenuSystem.cpp:1175-1259`, Credits arm
  `:1212-1221` logs `menu escape screen=Credits action=BackFromCredits` and calls `BackFromCredits()`.
  It is not a widget-level `NativeOnKeyDown`.
- **Input-mode re-apply on close/open**: `BackFromCredits` (`GNMenuSystem.cpp:1157-1173`) calls
  `OpenMainMenu()` (`:850-860`); `OpenCredits()` is `:946-960`. `SetScreen` (`:1333-1479`) sets
  `bInputModeDirty = true` on a changed screen (`:1348-1352`) and calls `RequestPause` (`:1378-1379`,
  defined `:1918-1923`) → `TryApplyPendingState` (`:2018-2045`) runs `if (bInputModeDirty) {
  ApplyInputMode(*PC); bInputModeDirty = false; }` (`:2041-2045`). `ApplyInputMode` (`:1940-2016`):
  `FInputModeGameOnly` when no menu input (`:1944-1950`); `FInputModeUIOnly` when `WantsUiOnlyInput()`
  (`:1967-1987`); otherwise `FInputModeGameAndUI` with `Mode.SetWidgetToFocus(FocusTarget->TakeWidget())`
  (`:2005-2010`) and `PC.SetInputMode(Mode)` (`:2012`); `FocusTarget = CalibrationWidget ? ... :
  PresentedWidget.Get()` (`:1995-2015`). `PresentScreen` also sets `bInputModeDirty = true` (`:1794-1795`);
  `Deinitialize` removes the widget (`:773-777`).
- **Tests**: `Tests/GNMenuWidgetTests.cpp:5816-5916` `CreditsPageIsReachableFromTheMainMenu` drives
  selection via `HandleClickedForAutomation()` (`:5869`/`:5887`) and `Menu->ToggleMenuFromEscape()`
  (`:5897`), asserts the Back row (`:5875-5880`), MainMenu return by click (`:5889-5890`) and Esc
  (`:5898-5899`), one-screen rule (`:5901-5912`); `CreditsPageIsBilingual` `:5918`;
  `CreditsComeFromTheProvenanceRegister` `:5996` (9 register rows `:6030`, "NO NEW FOCUS STOPS" `:6048`).
  `SelectionStartsOnAPrimaryRow` `:2436-2494` explicitly asserts the selection INDEX, not a Slate side
  effect (comment `:2455-2459`: "There is no player controller in a commandlet or in any test in this
  file, so SetUserFocus does nothing here"). No test asserts Slate focus on Credits.
- **The w19/w73 parenthetical is wrong**: `_staging/roadmap/w19/credits_capture.py:293`
  (`C.attempt("menu.open_credits", lambda: m.open_credits())`) and `:357`
  (`C.attempt("menu.back_from_credits", lambda: m.back_from_credits())`) call UFUNCTION APIs, not mouse or
  keyboard input; the capture ended `"verdict": "UNVERIFIED"` (`_staging/roadmap/w19/credits/credits_capture.json:7`)
  with `verdict_detail: reason=no-umg-image page=Credits back=MainMenu umg_reason='CaptureViewport:
  returned no image payload ...'` (`:336`). `w73` is the Settings Back fix
  (`Research/w73_settings_back_fix_2026-11-01.md`; `_staging/w73_packaged_run.log`) and contains **0**
  `credits` hits (grep this session). So no packaged mouse or keyboard receipt for Credits exists.
- Prior verification: `_staging/roadmap/w22/w22_engine_verify.md` §2.6; `_staging/roadmap/w22/w22_credits_receipt.md`
  §0 (`:13` credits shipped by w19), §4 (`:214-236`, pointers).
- Source receipt: `_staging/roadmap/w19_credits_receipt.md:8-21` (page in existing menu, no new widget),
  `:65-68` (text block, not rows), `:78-79` (Escape policy one place), `:142-144` (render gate owed).

**Exact one-line ROADMAP §6.4 edit (replace the credits clause on line 644):**
`**whether the shipped credits page sets \`bIsFocusable\` and re-applies the input mode on close** — ✅ **CLOSED-BY-MEASUREMENT (source) 2026-12-16 (w24 audit):** credits is a page of the single \`UGNMenuWidget\` (\`GNMenuWidget.cpp:3214-3220\`, \`AddCreditsSection\` \`:3385-3456\`) and does NOT set \`bIsFocusable\` or override \`NativeSupportsKeyboardFocus\`; focus lands on the single Back row's \`UButton\` via \`ApplySlateFocus\` (\`RowButton->SetUserFocus\` \`:3953\`, armed in \`ShowPage\` \`:3733-3734\`), Esc routes through \`UGNMenuSystem::ToggleMenuFromEscape\` Credits arm (\`GNMenuSystem.cpp:1212-1221\`), and input mode IS re-applied on close/open via \`SetScreen\` → \`bInputModeDirty=true\` (\`:1348-1352\`) → \`ApplyInputMode\` \`FInputModeGameAndUI\` + \`SetWidgetToFocus(PresentedWidget)\` (\`:1995-2015\`, \`:2041-2045\`), Back returning to MainMenu (\`:1157-1173\`); ⛔ the w19 capture was API-driven (\`w19/credits_capture.py:293,357\`) and UNVERIFIED (\`w19/credits/credits_capture.json:7,336\`), and w73 is the Settings page (0 credits references) — no mouse/keyboard Credits receipt exists; **live keyboard focus/Enter activation in a running build stays \`UNVERIFIED\`** (\`_staging/roadmap/w24/audits/unverified_closure.md\` §B)`

---

## C — what removed the 100× bone scale between 2026-10-16 and 2026-11-07 (ROADMAP §6.4 lines 643–644)

**Status: CLOSED-BY-MEASUREMENT.** It was removed on **2026-11-07** by commit **`626d964`**
("w94: fix Grandpa 100x bone-scale defect (cmanim3 reimport + materials/cloth rebind)"), whose receipt is
`Research/w94_anim_fix_2026-11-07.md` (tracked, 100 lines). The then-`editor_wave_receipt.md` §Stage C
"UNVERIFIED" simply missed that commit.

- `git log --format='%h %ad %s' --date=short -- Content/GN_Character/GN_Grandpa_v43.uasset` (measured this
  session):
  `6950778 2026-12-09` · `ce1fa9e 2026-12-07` · `b7f214f 2026-11-22` · `d675e87 2026-11-14` ·
  **`626d964 2026-11-07 w94: fix Grandpa 100x bone-scale defect (cmanim3 reimport + materials/cloth rebind)`** ·
  `8c9dd12 2026-10-06` · `ef9cb23 2026-10-04` · `2857d31 2026-09-28`.
- `git show --stat --format=fuller 626d964`: commit `626d964904b560647c5347944c767b8147b851d5`, date
  **Sat Nov 7 12:06:52 2026 +0500**. Message root cause: "The FBX carried metre->cm baked as GN_Endo
  scale 100 (Model + all 4 anim stacks), so every composed bone transform carried 100x and Chaos stripped
  it to 1 (w30 mechanism). Reimported the family from cmanim3 (cm vertices, GN_Endo scale -> 1, anim
  translations x100, authored -90 rotation kept) in load-safe order (anims->mesh->skeleton), renamed to
  GN_Grandpa_Skeleton + GN_Grandpa_Anim_GN_Endo_GN_*. ... Verified: 25 bones bad_scales=[], suite
  259/258/1 ..., packaged PIE Idle/Charge/Grab with normal proportions ... Cloth span 5934->628cm".
  10 files changed: `Content/GN_Character/CA_GN_Cloak.uasset` 1 241 007→1 244 571;
  `GN_Grandpa_Anim_GN_Endo_GN_{Charge,Grab,Idle,Walk}.uasset`; `Content/GN_Character/GN_Grandpa_Skeleton.uasset`
  6 794→11 333; `Content/GN_Character/GN_Grandpa_v43.uasset` 7 475 717→7 547 913;
  `Research/evidence/w94_cmanim3_{grab_jumpscare,reference_pose}.png`;
  `Research/w94_anim_fix_2026-11-07.md` (+100).
- Receipt `Research/w94_anim_fix_2026-11-07.md`: root cause `:7-20` (FBX metres `UnitScaleFactor=1.0`,
  Blender baked metre→cm as `GN_Endo` scale 100, all other bones 1.0; runtime `spine02 s=(100,100,100)`);
  fix `:22-40` (cmanim3 lineage rebuild, reimport anims → mesh → skeleton, renamed skeleton/anim assets,
  shipped import `GN_Grandpa_v43_cmanim3.fbx`); verification `:60-81` (25 bones `bad_scales=[]`, cold
  reload `_staging/w94_final4.json`, suite 259/258/1 `_staging/testrun_w94v4_full_nullrhi.log`, builds/cook
  green, packaged PIE, cloth span 5934.4→627.7 cm); file list `:94-100`.
- The shipped source FBX `Art/GN_Grandpa_v43.fbx` itself was **not** touched by `626d964`:
  `git log -- Art/GN_Grandpa_v43*.fbx` shows only `58cd0f6 2026-12-08`, `b7f214f 2026-11-22`,
  `d675e87 2026-11-14`, `2857d31 2026-09-28`. w94 imported the cm-lineage `GN_Grandpa_v43_cmanim3.fbx`
  (not located on disk by `fd` this session; `_staging/blender/out/GN_Grandpa_v43_cmanim3.json` and
  `_staging/backup_cmanim3/` exist).
- Corroboration: `_staging/unitsfix_probe_before.json:6-7` (mesh height 181.8651 cm, origin_z 90.9326),
  `:20` (`bone_count: 25`), `:49-175` (all 25 `local_scale [1.0,1.0,1.0]`), `:48` (`parent_map_matches: false`);
  `Research/w98_grandpa_artifacts_2026-11-08.md:256` ("that is the w94 reimport, not this pass");
  `_staging/roadmap/design_physicsasset.md:17-18` cites `626d964`.
- Why it was recorded UNVERIFIED: `_staging/roadmap/editor_wave_receipt.md` §Stage C `:409-478`
  (STOPPED at positive control: expected root ≈ (100,100,100), measured (1,1,1), `:427-431`;
  "what removed it, and when, is `UNVERIFIED`" `:456-459`, `:475`) never checked `git log` for the asset
  or `Research/w94_anim_fix_2026-11-07.md`. The ROADMAP history-log row line 826 also still says
  "what removed the 100× is `UNVERIFIED`" and should be corrected if the log is edited.

**Exact one-line ROADMAP §6.4 edit (lines 643–644 — replace the bare clause "what removed the 100× bone scale between 2026-10-16 and 2026-11-07"):**
`~~what removed the 100× bone scale between 2026-10-16 and 2026-11-07~~ ✅ **CLOSED 2026-12-16 (w24 audit): commit \`626d964\` (2026-11-07 12:06:52 +0500, "w94: fix Grandpa 100x bone-scale defect (cmanim3 reimport + materials/cloth rebind)") reimported the cmanim3 lineage — \`GN_Endo\` scale 100→1, anim translations ×100, anims/mesh/skeleton reimported (\`git show --stat 626d964\`; receipt \`Research/w94_anim_fix_2026-11-07.md:7-40,60-81\`); the old §Stage C "UNVERIFIED" missed that commit, and \`Art/GN_Grandpa_v43.fbx\` itself was never in it (\`git log -- Art/GN_Grandpa_v43*.fbx\`)**

---

## D — Q9 rain replacements readiness (ROADMAP §5.1 line 551)

**Status: READY — OWNER APPROVAL OWED.** Research, downloads, licence reads and the REAPER preview are
done and measured on disk; nothing in `Audio/` was moved or changed; the remaining gate is an owner
decision plus human listening, not more read-only measurement.

### On disk (measured this session, `E:\GNight\_staging\audio_replacements\`)

9 licence-clean CC0/PDM candidates, total **872 789 891 B** (matches receipt's 872 789 891 B / 873 MB):

| Item | File | Bytes |
|---|---|---|
| 1 rain on window | `item1_rain_on_window/corrugated_iron/corrugated_iron.ogg` | 1 508 202 |
| 1 rain on window | `item1_rain_on_window/quebec_storm/Storm_in_Quebec_2023-08-10.flac` | 155 729 858 |
| 1 rain on window | `item1_rain_on_window/tin_roof/Rainonatinroof.ogg` | 1 615 978 |
| 2 splash detail | `item2_splash_detail/droplets/Rain_droplets_on_surface.flac` | 38 000 620 |
| 2 splash detail | `item2_splash_detail/rain_pipe/1748kelmechurchtube.flac` | 13 707 471 |
| 2 splash detail | `item2_splash_detail/urban_street/Urban_Street_on_a_Rainy_Afternoon.flac` | 91 187 572 |
| 3 storm bed | `item3_storm_bed/light_rain_distant_thunder/Light_Rain_Distant_Thunder.wav` | 42 295 240 |
| 3 storm bed | `item3_storm_bed/tempete_quebec/Tempete_Quebec_ville_2023-08-12.flac` | 520 295 050 |
| 3 storm bed | `item3_storm_bed/thunder_gentle_rain/ThunderGentleRain.ogg` | 8 449 900 |

- Recommendations (`_staging/roadmap/audio_replacements_receipt.md` §4 `:103-113`):
  (1) `Storm_in_Quebec_2023-08-10.flac` CC0 48 kHz/16-bit FLAC 1563.842 s;
  (2) `Rain_droplets_on_surface.flac` PDM 1.0 96 kHz/24-bit FLAC 91.308 s;
  (3) `Tempete_Quebec_ville_2023-08-12.flac` CC0 44.1 kHz/24-bit FLAC 4190.417 s.
  Honest gap: no free 20-min rain-on-window (`:113`).
- Licence basis: 3 `REPLACE` rows (`Audio\Raw\PuddleSplash_60s.flac`, `RainOnBlinds_16min.flac`,
  `RainStorm_Night_Poland.flac`) have UNKNOWN/UNRECOVERABLE licence (encoder vendor string only;
  receipt §0 `:16-22`); candidates are Wikimedia Commons CC0 (`P275=Q6938433`) and Internet Archive
  APOREE PDM 1.0 (`licenseurl` publicdomain/mark/1.0), deeds fetched verbatim `:51-61`, attribution not
  required `:61`, Freesound not used (needs login), Sonniss/Pixabay not used `:63`.
- Preview artifacts in `_staging/audio_replacements/reaper_preview/`: `gn_rain_preview.rpp` (5 807 B),
  `gn_rain_preview_mix.wav` (17 280 690 B) plus copies of the 3 finalists (38 000 620 / 155 729 858 /
  520 295 050 B), `Backups/`, peaks.
- `Audio/Raw/` still holds the old sources (three files, 11 341 284 / 279 259 091 / 30 530 216 B) and
  `Audio/REAPER/gn_mix_7_1_4.rpp` still points at them at lines `:1391` (`RainOnBlinds_16min.flac`),
  `:1440` (`PuddleSplash_60s.flac`), `:1489` (`RainStorm_Night_Poland.flac`) — checked this session.
  `Audio/QUARANTINE_NONSHIPPABLE/` holds the 4 Sangam tracks (NO — must not ship), not these three.
- Nothing was moved, repointed, re-rendered or re-imported.

### Pre-gate passed (`_staging/roadmap/reaper_rain_preview_receipt.md`)

- Preview render: `gn_rain_preview_mix.wav` 48 000 Hz / 24-bit / 2 ch / 60.000 s, 17 280 690 B (§0
  `:12-23`); measured REAPER −27.01 LUFS / −8.74 dBTP, file instrument −26.99 LUFS / −8.75 dBTP,
  LRA 9.15 LU, 0 samples over 0 dBFS (`:86-103`).
- PASS/FAIL table §2 `:107-113`: true-peak ceiling ≤ −4.00 dBTP **PASS** (−8.75 dBTP, 4.75 dB margin);
  clipping **PASS** (0); format **PASS** (48k/24/2); duration **PASS** (60 s); bed-role loudness **PASS**
  numerically (−34.99 LUFS effective) **with caveat** it is a premix, not a delivered cue (`:115-118`).
- Chain §4 `:143-151`/`:163-167`: ReaLimit copied from destination (`Threshold 0.8, Ceiling 0.8,
  Release 0.35481339693069`), ceiling measured −4.809 dBTP; Pro-L 2 preset could not be applied.
- Mix finding §5 `:176-202`: a straight swap changes the balance (RAIN +26.30 dB, PUDDLE +13.93 dB,
  STORM −10.07 dB); preservation trims RAIN −36.30 dB, PUDDLE −23.93 dB, STORM +0.07 dB — re-authoring
  gains is an owner decision (`:201-202`).

### What owner approval is still needed for (§6 `:206-225`; §5 `:130-163`; §7 `:204-210`, §8 `:288-306`)

1. Accept (or reject) the three recommended replacements and their CC0/PDM basis.
2. **Human listening** — no one has auditioned the candidates or the premix (`UNVERIFIED`; §7 `:204-210`).
3. Choose the balance strategy (preserve old per-layer levels via the trims, or re-author gains).
4. Then the follow-up actions: quarantine old originals, offline convert to 48 kHz/24-bit stereo,
   repoint `.rpp` `:1391`/`:1440`/`:1489`, re-render the 12-channel bed + stereo fold, re-import into
   `Content/`, update `AUDIO_SOURCES.md` rows `:205-207` / summary `:113-118` / `:291-292`, regenerate
   `Audio/audio_audit.json`, and **do not run `build_audio_sources.py --force`** (lossy; `:141`).

**Exact one-line ROADMAP §5.1 Q9 edit (line 551; Q9 is in §5.1, not §6.4 — no §6.4 row carried it):**
`| Q9 | **Rain / water replacements (OWNER APPROVAL)** | 3 \`REPLACE\` rows researched; 9 licence-clean CC0/PDM candidates on disk (**872 789 891 B**, re-measured 2026-12-16 w24 audit) with licences read from metadata; one recommendation per row; REAPER preview rendered and pre-gated PASS (48 kHz/24-bit/2 ch/60 s, −26.99 LUFS, −8.75 dBTP, 0 clipped; \`reaper_rain_preview_receipt.md\` §2) — **nothing changed** (originals still in \`Audio/Raw\`, \`.rpp\` still at \`:1391\`/\`:1440\`/\`:1489\`); owner approval owed on the 3 picks, human listening, and the per-layer balance; \`_staging/roadmap/w24/audits/unverified_closure.md\` §D | \`_staging/roadmap/audio_replacements_receipt.md\` §0, §4, §5; \`_staging/roadmap/reaper_rain_preview_receipt.md\` §2, §5, §6 |`

---

## E — other §6.4 carried rows settleable by read-only check

### E1. FIXED-BY-MEASUREMENT — the other three maps carry no carousel prop (ROADMAP §6.4 line 631–632)

ROADMAP line 632 still asks: "whether `L_FactoryNight` / `L_TowerNight` / `L_HomeDawn` carry a carousel
prop at all (only the park was tagged)". Read-only byte scan of the four map files this session
(`Content/GrandpaNight/Maps/`, sizes/mtimes from `ls -la`):

- `L_ParkNight.umap` (597 245 B): **5** occurrences of `Carousel`;
- `L_FactoryNight.umap` (449 064 B): **0**;
- `L_TowerNight.umap` (246 340 B): **0**;
- `L_HomeDawn.umap` (201 263 B): **0**.

So the prop exists only in the park (the one tagged actor is `SM_Carousel` — `_staging/roadmap/w18/w18_wave_receipt.md:797-808`
`census: actors=314 carousel_actors=1`). Caveat: a binary substring count proves the name table lacks
`Carousel`/`SM_Carousel` in the three maps; it cannot see a Blueprint-spawned actor, but no level receipt
suggests one.

**Exact one-line ROADMAP §6.4 edit (replace the clause on line 632):**
`~~whether \`L_FactoryNight\` / \`L_TowerNight\` / \`L_HomeDawn\` carry a carousel prop at all (only the park was tagged)~~ ✅ **CLOSED 2026-12-16 (w24 audit, read-only byte scan): \`Carousel\` occurs 5× in \`L_ParkNight.umap\` and 0× in \`L_FactoryNight.umap\`, \`L_TowerNight.umap\`, \`L_HomeDawn.umap\` — no other level carries the prop (\`_staging/roadmap/w24/audits/unverified_closure.md\` §E1)**`

### E2. FIXED-BY-MEASUREMENT (correction) — "verified mouse-reachable in w19/w73" is contradicted by the receipts

Covered in item B above: `_staging/roadmap/w19/credits_capture.py:293,357` uses API calls
`m.open_credits()` / `m.back_from_credits()`, the capture verdict is `UNVERIFIED`
(`_staging/roadmap/w19/credits/credits_capture.json:7,336`, no-umg-image), and w73 is the Settings Back
receipt with 0 `credits` hits (`Research/w73_settings_back_fix_2026-11-01.md`,
`_staging/w73_packaged_run.log`). The correction is folded into the item-B one-line edit above.

### E3. Re-verified rows (no ROADMAP edit needed)

- **GAP-19 attempt 11 (ROADMAP line 652)** — matches disk: `_staging/roadmap/w24/gap19/gap19_pie_result.json`
  `"verdict": "INSTRUMENT FAILED"` (`:974`), `arm_verdicts` (`:1029-1040`), `counts` `PASS 5 / FAIL 1 /
  VOID 5 / PARTIAL 0` (`:1041-1046`), `finished` `2026-12-10 23:29:54` (`:1047`); receipt
  `_staging/roadmap/w24/w24_gap19_receipt.md` exists (28 431 B). ROADMAP's "no `gap19_pie_result.json`
  exists on disk" wording has already been superseded by attempt 11's row. Nothing to change.
- **Voice-language persistence (ROADMAP line 652, FIXED 2026-12-16)** — consistent with source:
  `Source/GrandpaNight/GNVoiceSubsystem.cpp:357` `GConfig->SetFile(IniPath, &Persisted);` and test
  `GrandpaNight.Voice.LanguagePersistsToAnIniFile` at `Source/GrandpaNight/Tests/GNSubtitleTests.cpp:1127`.
- **P1-8 plan line count (ROADMAP line 653)** — `_staging/roadmap/w23/w23_p1_8_plan.md` is **699 lines**
  (`wc -l` this session).
- **Night length constant pointer (ROADMAP line 663)** — `git show 6950778:Source/GrandpaNight/GrandpaNightGameMode.h`
  line 516 is `float RealSecondsPerGameHour = 80.0f;` (verified).
- **`_staging/roadmap/w22_engine_verify.md` §2.7 engine quote** — `StreamableManager.cpp:1299-1339`
  confirmed (`CompleteLoad`; `:1313-1315` `if (IsActive()) { bLoadCompleted = true; }`).

### E4. Pointer imprecision found (minor; claim still holds)

- ROADMAP line 665 cites `Source/GrandpaNight.Target.cs:37` for "Shipping compiles logging out". Line 37
  is the **comment** `// ⛔ bUseLoggingInShipping = true is NOT usable in this project...`; the file (53
  lines) has no `bUseLoggingInShipping` assignment, only `bOverrideBuildEnvironment = true;` at `:35`. The
  claim holds by the engine default (the comment itself cites `Build.h:323`: `NO_LOGGING` is
  `(!USE_LOGGING_IN_SHIPPING)`), so the edit is a pointer range (`:37-48`), optional.
- ROADMAP line 624 still says "until the W10 pack exists, every runtime claim in §3 is a 5.8-era receipt";
  the W10 pack exists (ROADMAP §4 P0-2, `_staging/roadmap/editor_wave_receipt.md` §A3). Stale wording, not
  a carried UNVERIFIED row; optional cleanup.

### E5. Remains UNVERIFIED (not settleable read-only)

- ROADMAP line 624 "`unreal.WidgetBlueprintLibrary` is **absent** in 5.9 Python": the expected stub path
  `E:/fortnite/UE_5.9/Engine/Intermediate/PythonStub/unreal.py` does not exist on disk (`ls`: no such file),
  so absence in the 5.9 Python namespace could not be re-verified without the editor; stays `UNVERIFIED`.
- The other still-open §6.4 rows are runtime/owner items, not read-only checkable: the widget-repaint leg
  of RU/EN (needs editor Python), GAP-19 certification (needs PIE run), P1-8 owner decisions D1–D7, and
  evasive play in the packaged night (needs input-driven packaged run).

---

*Method: all file reads, `rg`, `git log`/`git show`, `wc`, `ls` and `sed` checks were run in this session
with bounded timeouts; no build, editor, UBT, Blender or REAPER was launched; no tracked file was modified.*
