# w99 B6 — UI product lane — final implementation report

**Lane:** B6 (UI product), wave 2. **Date:** 2026-12-07.
**Sources:** `_staging/w99_review_RV15.md` (13), `RV16.md` (11), `RV09.md` (11),
`RV03.md` (11), `RV17.md` L9 (1). Registry rev-2: B6 owns **45 unique findings**
(47 rows across the four reports plus RV17-L9, minus RV03-F7 ≡ RV17-L9 dedupe,
minus RV16-F11 which rev-2 reassigns to B2).

**Result: 42 FIXED / 0 STALE / 0 REJECTED / 3 DEFERRED; RV16-F11 reassigned to B2**
(not counted in the 45).

**Limits honoured:** no build, no editor, no render, no suite, no commit. Every
runtime/appearance consequence below is a static conclusion and is marked
UNVERIFIED where it needs a render. Every line number in this report was read
from the current on-disk tree in this session, not inherited from the review.

**Files changed: 18, +967 / −584** (`git -c core.safecrlf=false diff --stat`).

---

## 1. Per-finding status

### 1.1 RV15 — `GNMenuButtonAnim` / `GNMenuStyle` (13 findings)

| # | Sev | Status | Final evidence |
|---|---|---|---|
| F1 | HIGH | **FIXED** | `GNMenuWidget.h:440` `SetBand(EGNMenuButtonBand)` writes `Anim.Band`; `GNMenuWidget.cpp:3014-3022` — `AttachRow` is the single mapping point `EGNMenuRowBand::Destructive -> EGNMenuButtonBand::Destructive` (comment records that before this call every shipped row stayed Primary) |
| F2 | HIGH | **FIXED** | `GNMenuWidget.cpp:1966-1975` — blocked rows stay Slate-enabled (`SetIsEnabled(true)` at `:1974`, refused style at `:1975`); `:2189-2199` — `HandleClicked` refuses activation and calls `GNMenuButtonAnim::TriggerRefusal(Anim)` (`:2197`), which covers the keyboard path too; `GNMenuButtonAnim.cpp:141-150` — armed-from-observed-press rationale rewritten |
| F3 | MEDIUM | **FIXED (documentation)** | `GNMenuButtonAnim.h:153-157` — `StaggerStep` now marked "NOT THE LIVE STAGGER", names `UGNMenuWidget::RevealRowStagger` (35 ms/item, uncapped) and defers API removal to the test lane; `GNMenuWidget.cpp:3506-3519` documents the live per-page stagger. No behaviour change |
| F4 | MEDIUM | **FIXED** | `GNMenuStyle.h:169-186` — retracts 1.73:1 and 12.18:1 as instrument errors (double-linearisation; byte-domain luminance), restores the measured table: old opaque `#242830` 4.758:1, live backdrop 4.955:1, pure-black maximum 6.762:1; states 4.955:1 is the figure to quote. `GNMenuButtonAnim.h:198-202` cross-references the same figure |
| F5 | MEDIUM | **FIXED** | `GNMenuButtonAnim.h:388-394` — eyebrow is now bone `#C8C2B4` at 0.55 (`SpecSRGB`), measured 5.22:1 composited over the live backdrop; comment records the old `TitleRule` 2.855:1 and its 4.373:1 full-alpha ceiling. `GNMenuWidget.cpp:2610-2612` paints `Palette.Eyebrow` (the old line used `Palette.TitleRule`) |
| F6 | MEDIUM | **FIXED** | `GNMenuButtonAnim.h:198-202` — the "unreachable at any alpha" text is explicitly marked as quoting the OLD accent and superseded by the palette block at `:341-346` (which now carries the correct 2.93 -> 3.39 derivation) |
| F7 | MEDIUM | **DEFERRED** | `FGNMenuStyle` and its generator remain. Deleting `GNMenuStyle.{h,cpp}` requires editing `Tests/GNMenuButtonAnimTests.cpp` (not this lane) and `_staging/build/author_ui_style.py` (outside the lane's file list); the dead-code decision belongs to a wave that owns both |
| F8 | MEDIUM-LOW | **FIXED** | `GNMenuStyle.h:15-19` (live palette `FGNMenuButtonPalette`; brushes `GNMenuWidget.cpp:276-293`; animated colours `:1991-2010`; type scale `GNMenuWidget.h:179`), `:113`, `:217`; test roots corrected to `GrandpaNight.Menu.ButtonAnim.*` (`:157-158`, `:184-185`); the deleted `EGNMenuFontSize` references are gone (`:144` explains the removal) |
| F9 | LOW-MEDIUM | **FIXED (production)** | One constant: `GNMenuButtonAnim.h:145` `BackdropColor(0.02, 0.02, 0.03, 0.88)`; `GNMenuWidget.h:902-905` default member initialised from it; `GNMenuStyle.cpp:28-33` `Backdrop()` returns it. Residual: `Tests/GNMenuButtonAnimTests.cpp:504` still holds a private copy — test file, B7 |
| F10 | LOW-MEDIUM | **DEFERRED** | `FAppearance.Slab` / `Entrance` / `ShakeOffsetPx` still exist and `GNMenuButtonAnim.cpp:344-350` still documents `Slab` as REFERENCE ONLY. Removing fields changes a struct the WCAG test consumes (`RowPaletteMeetsWCAAG`) — test-file edit, B7. Note `ShakeOffsetPx` remains unread, so the refusal's only visible channel is the accent flash (documented at `GNMenuButtonAnim.h:171-176`) |
| F11 | LOW | **DEFERRED** | With F7: `GNMenuStyle.cpp:106` still carries `FMargin Pad(18.0f, 8.0f, 18.0f, 8.0f)` in the dead `ButtonStyle()`. No call sites, so no painted effect |
| F12 | LOW | **FIXED** | `GNMenuButtonAnim.h:137` `inline constexpr float InvGolden = 1.0f / Golden;`; `GNMenuWidget.cpp:320` multiplies by `GNMenuButtonAnim::InvGolden` — the reciprocal literal is gone |
| F13 | LOW | **FIXED** | Lane-file pointers re-read and re-pointed: `GNMenuButtonAnim.h:26` (ApplyAppearance `GNMenuWidget.cpp:1991-2010`), `:29` (brushes `:276-293`, applied `:1688`/`:1975`), `:83-84` (render test `AdvanceAppearance(0.5f, 30)` at `GNMenuWidgetRenderTests.cpp:862`), `:216` (wash-alpha test `GNMenuWidgetTests.cpp:1272`), `:326`, `:361` (wash added first `GNMenuWidget.cpp:1715-1716`), `:499-501` (SmoothAlpha callers `GNMenuWidget.cpp:3623`/`:3638`), `:642` (cross-lane contrast test `GNMenuWidgetTests.cpp:1197-1198`); `GNMenuWidget.cpp:2042` (tick contract `UserWidget.cpp:2388-2393`); `GNMenuButtonAnim.cpp:344-346` (slab brushes `:276-293`) |

### 1.2 RV16 — UI support classes (11 findings)

| # | Sev | Status | Final evidence |
|---|---|---|---|
| F1 | HIGH | **FIXED** | `GNUIStatics.cpp:416-422` — `TArray<FString>& Keys = KeysByAction.FindOrAdd(ActionName)` with the crash rationale in the comment; `:423-426` adds the action to `ActionOrder` only on first sighting, which also kills the duplicate-name defect. `FindChecked` no longer occurs in this file (grep: 0). **Choice: `FindOrAdd`, not deletion** — the function is `BlueprintPure` with a documented Controls-tab contract, deleting it would remove a Blueprint surface, and `GNCharacter::ControlLegend()` covers the shipped legend but not the Blueprint node |
| F2 | MAJOR | **FIXED** | `GNUIStatics.cpp:126-141` — resolves the character and returns `GetFlashlightBatteryNormalized()`, `1.0f` when absent; `:143-148` — `IsBatteryDataAvailable` is `ResolvePlayerCharacter(...) != nullptr`. Header block rewritten at `GNUIStatics.h:63-88`; the file-header bullet at `:9` corrected in this session ("exists on AGNCharacter, not from a world context") |
| F3 | MEDIUM | **FIXED** | `GNHudWidget.cpp:30-39` — the three colours are `FLinearColor::FromSRGBColor(FColor(...))` for `#C8C2B4`, `#D8C89A`, `#B0AA9C`; applied at `:90`, `:118`, `:291-292`. ⚠ Definite suite red downstream: `Tests/GNHudWidgetTests.cpp:38-46` still compares against raw `byte/255` linear fractions — see §3 |
| F4 | MEDIUM (latent) | **FIXED** | `GNShotDirector.h:40-53` — `FGNShotAttachedActorState` saves actor, original parent, socket and original world transform; `GNShotDirector.cpp:553-588` `RestoreAttachedActors()` detaches/restores (`:567`, `:574`), called from `StopCutscene` (`:223`) and `EndPlay` (`:602`); header `:121` states the restore contract. Stale view target now logs and falls back to the controller's pawn (`:625-636`) |
| F5 | LOW | **FIXED** | `GNMenuPlayerController.h:30-31` cites the public getter `PlayerController.h:2184`; `:82` `bool TicksWhilePaused() const { return ShouldPerformFullTickWhenPaused(); }`; the `bTicksWhilePaused` mirror is deleted and `GNMenuPlayerController.cpp:14-17` keeps only the constructor assignment |
| F6 | LOW | **FIXED** | `GNSubtitleWidget.h:10-17` — VoxCPM2 / Apache-2.0 legal block with the XTTS/CPML claim withdrawn; `:19-32` — packaging block states the WAVs are staged via `Config\DefaultGame.ini:70` and explains the mandatory `..` (DefaultGame.ini:34-51), with "do not drop the `..`" stated. Residual cross-lane: `Config/DefaultGame.ini:45-46` still cites `GNSubtitleWidget.h:35` as a source of the naive path — see §3 |
| F7 | LOW | **FIXED** | `GNSubtitleWidget.h:83-93` — recomputed from the shipped manifest: RU mean 2236 / min 870 / max 3882 ms, EN mean 2479 / min 1258 / max 3706, gap mean 486 / max 1667 (grandma_03: 2.039 vs 3.706), EN longer on 16 of 22 rows; `GNSubtitleWidget.cpp:7-9` repeats the corrected figure. The old "RU is longer across the board" claim and the grandpa_04 figures are gone |
| F8 | LOW | **FIXED** | Every row of the review's table re-pointed in the lane files: `GNUIStatics.h:66-67` (`GNCharacter.h:228-247`, impl `GNCharacter.cpp:1938-1952`), `:94`/`:97` (stamina `GNCharacter.h:567`, `GNCharacter.cpp:1752-1761`), `:101` (`OnStaminaChanged` `GNCharacter.h:770`), `:144` (`GetActiveSubtitle` `GNVoiceSubsystem.h:156`), `:157` (`IsPlaying` `:152`), `:182` (`GetThreatState` `GNThreat.h:173`); `GNUIStatics.cpp:57` (shared character resolver), battery call sites; `GNShotDirector.cpp:16-19` (`VoiceIdToKey` `GNVoiceSubsystem.cpp:208-236`, manifest `:340-488`), `:34-35` (ActiveIndex comment `:327`/`:782`), `:293` (GDD `:225`/`:226`); `GNSubtitleWidget.h:24-25` (`LoadFileToArray` `GNVoiceSubsystem.cpp:496`; paths `:358-359`/`:533`), `:79`/`:92` (`GetSubtitleFade` `:707-721`), `:81-82` (`SetLanguage` `:302-338`), `:37` (`GNGameTypes.h:37-42`), `:64-69` (`UserWidget.cpp:2379`/`:2392`, `WidgetBlueprint.cpp:1563`); `GNSubtitleWidget.cpp:135-137` (`GNVoiceSubsystem.h:152`, `GNVoiceSubsystem.cpp:623-629`); `GNMenuPlayerController.h:30-31` (`PlayerController.h:2184`); `GNShotDirector.h:11-14` (three Sequencer assets exist under `Content/GrandpaNight/Cutscenes` — path corrected in this session — and the class is the maintained alternative, not the shipping path) |
| F9 | LOW | **FIXED** | `GNShotDirector.cpp:232-239` — `SkipCutscene` guards `!bPlaying || !ActiveShotList || Shots.Num() == 0`; the dead `NextShotIndex = LastIndex + 1` store is gone (`:241-253` now starts the last beat and stops) |
| F10 | LOW | **FIXED** | `GNHudWidget.h:99` `ObjectiveOpacityAt(float Seconds, float LifetimeSeconds = 4.0f)`; `GNHudWidget.cpp:295-318` scales the 15 / 70 / 15 percent curve from the lifetime; the clear at `:215` and the fade at `:204` use the same property (`GNHudWidget.h:173`) |
| F11 | LOW | **REASSIGNED to B2** (registry rev-2) | Not edited by this lane. `GrandpaNightGameMode.cpp/.h` were never in B6's edit set; the finding is a GameMode clock-opacity policy question and belongs with B2 |

### 1.3 RV09 — loading screen (11 findings)

| # | Sev | Status | Final evidence |
|---|---|---|---|
| 1 | HIGH | **FIXED** | `GNLoadingScreen.cpp:1112-1113` — `SetPosition(FVector2D(LockupInsetLeft, -LockupInsetBottom))`; the sign is explained at `:1085-1098`. The bar and percentage row are no longer off-screen |
| 2 | HIGH | **FIXED** | `GNLoadingScreen.cpp:999-1016` — the streak slot is a point anchor whose X is the 0..1 fraction (`SetAnchors(FAnchors(XJitter, 0, XJitter, 0))` at `:1012`) with zero position; the comment records the old 1-px-column defect |
| 3 | HIGH | **FIXED** | `GNLoadingScreen.cpp:2067-2071` — `AtmospherePhase * RainSpeeds[Streak] * Span + GNLoadingPrivate::RainTop * Span`; both terms are now viewport fractions |
| 4 | HIGH | **FIXED** | `GNLoadingScreen.cpp:1577-1589` — entering `Complete` resets `SecondsInState` on the entry edge only (the comment states the 2.3 s-load failure it prevents); other resets at `:1408` and `:1509`; header `:772-774` now describes the clock as "seconds since the clock was last reset", which is true |
| 5 | MEDIUM | **FIXED** | `GNLoadingScreen.cpp:161` — `Pool(0.0378, 0.0335, 0.0287, 0.045)`: alpha 0.045 admits the documented seven-step accumulation instead of an opaque slab. Surrounding claims corrected (`:156`, `:314`, `:339`) |
| 6 | MEDIUM | **FIXED** | `GNLoadingScreen.cpp:197-199` — `ColumnWidth = 600.0f` (was 460), with the comment naming the English Factory hero overflow it fixes; `GNLoadingMinimumViewportWidth()` at `:635-639` follows the same constant |
| 7 | MEDIUM | **FIXED** | `GNLoadingScreen.cpp:245` — `ColumnHeight = 220.0f` (was 210), above the measured ~217 px content |
| 8 | LOW | **FIXED** | `GNLoadingScreen.cpp:2011-2015` — `ApplyAtmosphere()` is called from the tick's animated branch, so the pool sway now animates; `:880` is the function. The comment's "ring slots are moved" claim is corrected — the code changes brush colour |
| 9 | LOW | **FIXED** | `bDwellRunning` deleted. A repo-wide grep over `Source/GrandpaNight` (including Tests) returns **0** hits |
| 10 | LOW | **FIXED** | Non-existent test names `GNLoadingRectsOverlap` / `TextNeverSitsOnTheLight` are gone (grep: 0); "three parallel arrays", "174 rather than", "Private and not a UFUNCTION", "never from the tick" and the false significance-threshold claims were corrected (`GNLoadingScreen.cpp:156`, `:314`, `:339`; header `:772-774`) |
| 11 | LOW | **FIXED** | `GNLoadingScreen.cpp:546-552` — both the English and Russian formats are `"{0} · 1979"`, so the menu title argument is used in both languages |

### 1.4 RV03 — `GNMenuWidget` (11 findings) and RV17-L9

| # | Sev | Status | Final evidence |
|---|---|---|---|
| F1 | HIGH | **FIXED** | `GNMenuWidget.cpp:1318` — `const int32 Value = Row.OptionValues[OptionIndex];`; `:1330-1335` — `FString::Printf(TEXT("%d%%"), Value)` with the 0.01-scale error recorded in the comment. The row now reads 70 / 80 / 90 / 100 instead of 0.7 … 1 |
| F2 | MEDIUM | **FIXED** | `GNMenuWidget.cpp:3030-3038` — top-only `FMargin(0, SlotTopPaddingFor(Band), 0, 0)`; the comment names the two-arg `FMargin` double-application. `PageContentHeight` counts the same single gap (`:502-512`), so model and paint now agree: ordinary gaps 2 px (was 4), destructive gap 8 px (was 10) |
| F3 | LOW (latent) | **FIXED** | `GNMenuWidget.cpp:1895-1912` — `ETextOverflowPolicy::MiddleEllipsis` on the value with the engine explanation corrected (right-justified Ellipsis trims the head) |
| F4 | LOW (latent) | **FIXED** | `GNMenuWidget.cpp:1835`, `:1853` — label right padding is `ValueColumnWidth() + RowValueInsetX`, so the label band ends at `W - 668` and the value band starts at `W - 668`; the old 20 px cross is closed |
| F5 | LOW | **FIXED** | `GNMenuWidget.cpp:3363-3414` — controller null guard, `GetCachedWidget().IsValid()` check and `bFocusRequestPending` record; `:3641-3649` — `NativeTick` retries once the Slate tree exists; header `:878` documents the flag |
| F6 | LOW | **FIXED (documentation)** | `GNMenuWidget.cpp:2592-2600` — the Settings furniture branch is documented as unreachable on the shipped route, with the `NewObject`-without-`CreateWidget` entry point named; `GNMenuWidget.h:590` and `:598` now say `ShowPage` rebuilds the ROWS (not the tree). The structural duplication is retained deliberately and documented; it has no visible effect today |
| F7 | LOW | **FIXED** — ≡ RV17-L9 | `GNMenuWidget.cpp:1436` — `const bool bPageChanged = (Page != InPage);` captured before the assignment; `:1442` `bShapeChanged = bPageChanged || ...` |
| F8 | LOW | **FIXED** | `GNMenuWidget.cpp:3580-3606` — `ApplyReveal` fades `GNMenuControlsHeading`, `GNMenuControlsLegend`, `GNMenuObjectiveHeading`, `GNMenuObjectiveLine` by name from the current tree |
| F9 | LOW | **FIXED** | 24-row page documented at `GNMenuWidget.cpp:2436`, `:2445`, and the 1120 figure is marked HISTORY at `:3667-3670`; `GNMenuWidget.h:264-267`, `:311`, `:724` corrected. The old 18-row / 55 px / 1120 px claims are gone |
| F10 | INFO | **FIXED** | `GNMenuWidget.cpp:1781-1787` — the inert 16 px accent-slot padding is removed and the comment states that the gutter belongs to `RowLabelInsetX` (AccentWidth + 16) |
| F11 | LOW | **FIXED** | `GNMenuWidget.cpp:481-500` — `PageContentHeight` adds the title's bottom padding (`TitleToSubtitle` or `EyebrowToTitle`) and the rule's real 1 px; the old "rule lives inside the intervals" claim is corrected |
| RV17-L9 | LOW | **FIXED** | Same edit as RV03-F7: `GNMenuWidget.cpp:1436-1442`. Duplicate finding — fixed once |

---

## 2. Files changed and diffstat

`git -c core.safecrlf=false diff --stat` over the lane's exclusive files:

```
 Source/GrandpaNight/GNHudWidget.cpp            |  48 ++--
 Source/GrandpaNight/GNHudWidget.h              |  25 +-
 Source/GrandpaNight/GNLoadingScreen.cpp        | 266 ++++++++++---------
 Source/GrandpaNight/GNLoadingScreen.h          |  53 ++--
 Source/GrandpaNight/GNMenuButtonAnim.cpp       |  20 +-
 Source/GrandpaNight/GNMenuButtonAnim.h         | 106 +++++---
 Source/GrandpaNight/GNMenuPlayerController.cpp |   6 +-
 Source/GrandpaNight/GNMenuPlayerController.h   |  28 +-
 Source/GrandpaNight/GNMenuStyle.cpp            |  35 +--
 Source/GrandpaNight/GNMenuStyle.h              |  83 +++---
 Source/GrandpaNight/GNMenuWidget.cpp           | 346 ++++++++++++++++++-------
 Source/GrandpaNight/GNMenuWidget.h             | 103 +++++---
 Source/GrandpaNight/GNShotDirector.cpp         | 111 ++++++--
 Source/GrandpaNight/GNShotDirector.h           |  47 +++-
 Source/GrandpaNight/GNSubtitleWidget.cpp       |   6 +-
 Source/GrandpaNight/GNSubtitleWidget.h         |  73 +++---
 Source/GrandpaNight/GNUIStatics.cpp            |  80 +++---
 Source/GrandpaNight/GNUIStatics.h              | 115 ++++----
 18 files changed, 967 insertions(+), 584 deletions(-)
```

No file outside this list was edited. The two edits made during report
assembly (both inside lane files, comment-only) are `GNUIStatics.h:9` — the
file-header battery bullet still said "no data source exists at all" after F2 —
and `GNShotDirector.h:12` — the cutscene path is `Content/GrandpaNight/Cutscenes`,
not `Content/Cutscenes`.

## 2.1 Additional stale claims corrected beyond the findings

- `GNUIStatics.h:9` — the header's own summary bullet for the battery contradicted
  F2's fix; it said no data source exists. Rewritten. (Found while assembling this
  report; the F2 block itself was already correct.)
- `GNShotDirector.h:12` — the "assets exist" sentence now names the real folder.
- `GNMenuButtonAnim.cpp:344-346` — slab-brush pointer corrected to `GNMenuWidget.cpp:276-293`
  (was `:172-189`, a window-mode label table).
- `GNMenuPlayerController.h:14-31` / `.cpp` — the pause-tick comment chain rewritten
  around the public getter; the false "the engine's flag cannot be read from outside"
  claim is gone with the mirror.

---

## 3. UNVERIFIED, residuals, and expected B7 test work

### 3.1 UNVERIFIED (static-only lane)

No build, render, PIE or suite ran. The following are static conclusions only and
need a render/suite receipt before they are claimed as observed:

- The destructive row now draws `AccentDestructive` / `WashDestructive` (RV15-F1)
  and the refused row flashes (RV15-F2). `ShakeOffsetPx` is still unread, so the
  refusal's visible half is the accent flash only.
- Eyebrow 5.22:1 is arithmetic from the composited backdrop, not a measured pixel
  (RV15-F5); the old 2.855:1 render remains the last visual evidence.
- HUD clock/objective displayed RGB after `FromSRGBColor` (RV16-F3) — predicted
  from the colour-space chain, not photographed.
- Loading-screen lockup position, rain field, pool steps, and completion hold
  (RV09-1/2/3/4/5) — the review's own PNG is the pre-fix evidence; a fresh
  capture is the acceptance step.
- The shot-director attach/restore path (RV16-F4) has no product caller; the fix
  is statically correct but unexercised.

### 3.2 Expected B7 test updates (tests are not this lane's files)

Definite reds after these product fixes:

1. `Tests/GNHudWidgetTests.cpp:38-46` — `SpecBone` / `SpecAmber` still hold raw
   `byte/255` fractions and `ColoursAgree` compares them with 0.002 tolerance
   against the product constants, which are now `FromSRGBColor` linear values.
   This test will fail until the fixtures become
   `FLinearColor::FromSRGBColor(FColor(0xC8, 0xC2, 0xB4, 255))` (and amber).
2. `Tests/GNMenuWidgetTests.cpp:3942` and `:3978` — assert the value's overflow
   policy is `ETextOverflowPolicy::Ellipsis`; the product is now `MiddleEllipsis`
   (`GNMenuWidget.cpp:1912`). The label assertion at `:3945` stays Ellipsis.
3. `Tests/GNLoadingScreenTests.cpp:197` — `ExpectedLockupHeight = 210.0f`;
   the product constant is 220 (`GNLoadingScreen.cpp:245`). Re-derive the
   pool/contrast expectations too: the pool alpha and colour changed
   (`:161`), so the rendered cluster and ratio move.

Recommended (not compile-breaking):

- `Tests/GNMenuButtonAnimTests.cpp:504` can use `GNMenuButtonAnim::BackdropColor`
  (the single constant added for RV15-F9); `:1560-1569` comments still describe
  the retracted contrast case and should quote 4.955:1.
- `Tests/GNMainMenuGateTests.cpp:205-229` — the engine-CDO comparison the test
  says it wants can now be restored (`GetDefault<APlayerController>()->ShouldPerformFullTickWhenPaused()`),
  with the VR-HMD caveat the review names.
- `Tests/GNMenuWidgetTests.cpp:1186` / `:1292` hand-feed `bPress=true, bEnabled=false`;
  that state is now actually reachable through the widget, so the fixtures can be
  rewritten to drive the real press path (RV15-F2).
- Once those tests are edited, delete the dead entrance-stagger API
  (`EntranceDelayFor` / `EntranceCountdown` / `StaggerStep` / `MaxEntranceWindow`)
  as RV15-F3 records; until then the header says loudly that it is not the live stagger.

### 3.3 Residual cross-lane staleness (not this lane's files, not edited)

- `Source/GrandpaNight/Character/GNCharacter.h:228-237` — the comment still says
  `GNUIStatics::GetBatteryNormalized()` returns a hard-coded `0.0f` and
  `IsBatteryDataAvailable()` false. That bridge is now live; the comment is stale.
  Owned by B4/gameplay.
- `Config/DefaultGame.ini:45-46` — still names `GNSubtitleWidget.h:35` as one of
  the three source comments carrying the naive `Path="Audio/Voice"` advice. That
  advice is gone from the header (RV16-F6). `Config/**` is denylisted for B6;
  route to the config lane.
- Pre-existing engine/plugin citations in untouched blocks of these files were not
  re-audited; only citations added or changed by this lane's diff were re-read
  against `E:\fortnite\UE_5.9` / the current project tree.
- `GNMenuStyle.{h,cpp}` remain (F7/F10/F11 deferred); the generator
  `_staging/build/author_ui_style.py` is unchanged and would still revert the
  palette if run.
