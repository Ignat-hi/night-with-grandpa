# Pointer audit — GameMode + menu citation sets (INDEX §3.1–§3.2)

**Lane:** read-only pointer verification. No builds, no editor, no git writes. This file is the
lane's only write.
**HEAD:** `b0cb55e`. **Worktree snapshot pinned by hash** (2026-12-07, DEFEND lane live):
`GrandpaNightGameMode.cpp` `d004296055d8a761`, `GrandpaNightGameMode.h` `ac6639657df0a618`
(both identical to `hud_spec_audit.md` §0's pins), `GNMenuSystem.cpp` `651f2e18eb177c92`,
`GNMenuSystem.h` `9920ee46d0c9eb7d`, `GNMenuWidget.cpp` `5095b9cf6ce87392`,
`GNMenuWidget.h` `e454947fb14b4b3b`.
**Method:** every line number was read in this session — `git show HEAD:<file>` piped through an
`awk` line-range dump for HEAD, direct worktree reads for the working tree, and content greps to
locate a symbol when a pointer missed. A verdict names the quoted text, never a remembered pointer.
**Line counts:** GameMode.cpp HEAD 3608 / WT 3633 · GameMode.h 1248 / 1278 · GNMenuSystem.cpp
3280 / 3280 · GNMenuSystem.h 1165 / 1170 · GNMenuWidget.cpp 3729 / 3729 · GNMenuWidget.h 990 / 990.

## 0. Worktree drift map (measurable, not guessed)

`git diff -U0` over the six files produces hunks in only three of them:

| File | Hunks | Net | Effect |
|---|---|---|---|
| `GrandpaNightGameMode.cpp` | `@@ -692,0 +693,8 @@`, `@@ -724,0 +733,14 @@`, `@@ -1004 +1026,5 @@`, `@@ -1007 +1032,0 @@` | **+25** after :1007 | +8 in :693–:733, +22 in :734–:1004, +25 after :1007; nothing before :693 |
| `GrandpaNightGameMode.h` | `@@ -212,0 +213,30 @@` | **+30** after :212 | every cited member moves +30 |
| `GNMenuSystem.h` | `@@ -116,0 +117,5 @@` | **+5** after :116 | adds `#include "Templates/SubclassOf.h"` + 4 comment lines (needed by a `TSubclassOf<>` use at :1150) |
| `GNMenuSystem.cpp`, `GNMenuWidget.cpp`, `GNMenuWidget.h` | none | 0 | HEAD text at identical line numbers |

Every drift mapping in the tables below was spot-checked by grepping the worktree for the quoted
symbol, not computed only from the hunk arithmetic: WT :864 `SetDestinationLevelName(ShortName)`,
:884 `SetCalibrationWidgetClass`, :1564 `GetSimpleCollisionHalfHeight`, :1812
`ResolveWin(FName(TEXT("dawn_timer")))`, :2618 `SetChaseGateOpen(true)`, :2658 the lure gate,
:3176 `CreateWidget<UGNHudWidget>`. The DEFEND edits are expected; what the INDEX does not record
is which of its §3.2 rows are HEAD-stamped and which are worktree-stamped.

## 1. `Source/GrandpaNight/GrandpaNightGameMode.cpp`

| Cited | Claim (source) | HEAD verdict — quote | Worktree |
|---|---|---|---|
| `:862` | calibration class set (`docs_verify`, `docs_2`, `docs_1`; INDEX §3.1) | **VALID** — `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());` | **VALID at :884** (same text) |
| `:104-171` | both chase rules (`docs_4_spec` line 34) | **VALID range, one caveat** — :104 `// CHASE_1 — …`, :152 `ChaseBeatRules.SetNum(2);`, :157 `Yard.ExpectedThreatState = EGNThreatState::Charge;`, :160 `Yard.EscapeRadiusCm = 6000.0f;`, :168 `Tower.ExpectedThreatState = EGNThreatState::Stalk;`. ⚠ `Tower.EscapeHeightCm = 1960.0f;` is at **:255**, 84 lines below the range; the range holds "1960" only as prose at :146 | **VALID** at :104-171 (before every hunk) |
| `:842` | "Play restarts the current level" (`docs_4_spec` line 12) | **VALID** — `Menu->SetDestinationLevelName(ShortName);`, with `ShortName` = `FPaths::GetCleanFilename(ThisLevel)` and `ThisLevel` = `GetCurrentLevelName(this, true)` (:796-797) | **WRONG-LINE, drift +22 → :864** (verified) |
| `:1787` | the only win is `dawn_timer` (`docs_4_spec` lines 11/45/46) | **VALID** — `ResolveWin(FName(TEXT("dawn_timer")));` | **WRONG-LINE, drift +25 → :1812** (verified; a summary comment at :1993 also contains the string — the operative line is :1812) |
| `:3151` | HUD created here (`docs_4_spec` line 29) | **VALID** — `UGNHudWidget* const Widget = CreateWidget<UGNHudWidget>(PC, UGNHudWidget::StaticClass());` | **WRONG-LINE, drift +25 → :3176** (verified) |
| `:1539-1548` | threat projection standing-location + `TeleportPhysics` (`design_cs03` line 235) | **VALID** — :1539 `const float CapsuleHalfHeight = InThreat.GetSimpleCollisionHalfHeight();`, :1540 `StandingLocation(Projected.X, Projected.Y, Projected.Z + CapsuleHalfHeight);`, :1548 `SetActorLocation(StandingLocation, /*bSweep*/ false, nullptr, ETeleportType::TeleportPhysics);` | **WRONG-LINE, drift +25 → :1564-1573** (verified :1564) |
| `:2536` | `StartChaseBeat` definition (`docs_verify`) | **VALID** — `bool AGrandpaNightGameMode::StartChaseBeat(EGNChaseBeat Beat)` | **VALID at :2561** (brief's pair; verified) |
| `:2593` | GameMode is the only caller of the opening edge (`design_defend` lines 283/628) | **VALID** — `PlayerCharacter->SetChaseGateOpen(true);` | **WRONG-LINE, drift +25 → :2618** (verified) |
| `:2611` | `Rule->ExpectedThreatState` only picks the log string (`AGENTS` §4) | **VALID** — `GNThreatStateLabel(Rule->ExpectedThreatState),`; the `expectedState=%s` literal is in the format string at :2601 | **VALID at :2636** (brief's pair; verified) |
| `:2633-2649` | the beat emits its lure at the player's position (`design_defend` lines 27/69/266) | **VALID** — :2633 `if (bChaseEmitsLure && PlayerCharacter && Threat && Threat->HearingRange > 0.0f)`, :2649 `PlayerCharacter->ReportChaseLureNoise(LureLoudness);` | **WRONG-LINE, drift +25 → :2658-2674** (verified :2658) |
| `:2645` | reads `Threat->HearingRange` live (`design_defend` line 364) | **VALID** — `const float HearingRangeCm = Threat->HearingRange;` | **VALID at :2670** (brief's pair; verified) |
| `:3185` | `Widget->SetClockOpacity(HudClockOpacity);` (`design_night_length` line 57, `hud_spec_audit` line 50) | **WRONG-LINE** — :3185 is the SpawnCutsceneEndpoint comment `// cache field would be null in exactly the case that matters.`; the push is at **:3160** | **VALID at :3185** (the citing receipts say the number moved with DEFEND's additions) |
| `:950-961` | "the win resolves on the clock" (`AGENTS` §4 `L_ParkNight` pawn row) | **WRONG-LINE** — :950-961 is the `GetAudioDirector` helper (`:952 if (IsValid(AudioDirector))`, then the two-step game-instance fallback). Real dawn gate **:1763**, win **:1787**. `docs_pointer_audit.md:161` already recorded this as WRONG-LINE (its then-current `:1812` = HEAD `:1787`) | **WRONG-LINE at :972-983** as well; real :1788/:1812 |
| `:1500` | "`expectedState=Charge` in the chase log" (`AGENTS` §4) | **WRONG-LINE** — :1499-1501 is `[GNLog] threat nav projection: retrying every %.1fs …`. Real `expectedState=%s` **:2601**; `docs_pointer_audit.md:252` already corrected this line to `:2601` | **WRONG-LINE at :1525**; real :2626 |
| `:1709` | `CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;` (`design_night_length` line 51) | **WRONG-LINE, +3** — :1709 is `// line can report a real elapsed figure …`; the assignment is **:1706** | **WRONG-LINE at :1734**; real :1731 |
| `:1766` | `if (CurrentGameHour >= 6.0f)` (`design_night_length` line 50) | **WRONG-LINE, +3** — :1766 is `// and the second is the load-bearing one:`; the test is **:1763** | **WRONG-LINE at :1791**; real :1788 |
| `:1790` | `ResolveWin(FName(TEXT("dawn_timer")));` (`design_night_length` line 50) | **WRONG-LINE, +3** — :1790 is a blank line (`ResolveWin` is :1787, `}` :1788-1789) | **WRONG-LINE at :1815**; real :1812 |
| `:2262` | `return FMath::Clamp(CurrentGameHour / 6.0f, 0.0f, 1.0f);` (`design_night_length` line 54) | **WRONG-LINE, +3** — :2262 is `EGNNightOutcome AGrandpaNightGameMode::GetNightOutcome() const`; the clamp is **:2259** | **WRONG-LINE at :2287**; real :2284 |

## 2. `Source/GrandpaNight/GrandpaNightGameMode.h`

| Cited | Claim (source) | HEAD verdict — quote | Worktree |
|---|---|---|---|
| `:279-287` | w93 review: worst opening 6 883 cm (`oc_2_recent` line 103) | **VALID** — the `ChaseLureReachCm` doc block; :287 `*  the WORST opening measured across the two packaged runs is 6 883 cm` | **WRONG-LINE, drift +30 → :309-317** (verified: :317 carries 6 883) |
| `:416` | `RealSecondsPerGameHour = 60.0f` (`docs_4_spec` lines 48/71) | **VALID** — `float RealSecondsPerGameHour = 60.0f;` | **WRONG-LINE, drift +30 → :446** (verified) |
| `:668` | `HudClockOpacity = 0.5f` (`design_night_length` lines 57/264, `hud_spec_audit` lines 50/114) | **WRONG-LINE** — :668 is `bool bObjectiveDeferredLogged = false;`; the property is **:638** | **VALID at :668** — `float HudClockOpacity = 0.5f;` (the receipts are worktree-stamped for this pair) |
| `:536-542` | the `HudClockOpacity` doc block (`AGENTS` §4, w92-era) | **WRONG-LINE** — :534-542 is the **ResolveWin** doc block ("The only legal source of a win is the dawn timer…"), :543 `void ResolveWin(FName Trigger);`. The clock's doc block is **:620-636** (`/**` … `*/`), property :637, value :638. `hud_spec_audit.md:116` already flags the w92 pair as pre-5.9 | **WRONG-LINE at :566-572** (same ResolveWin doc); clock doc is :650-666 |
| `:544` | `HudClockOpacity` (`AGENTS` §4, w92 `Research/w92_end_of_night_2026-11-05.md:284-285`) | **WRONG-LINE** — :544 is a **blank line** (ResolveWin ends :543). Real **:638** | **WRONG-LINE** — WT :574 is blank; real :668 |
| `:268` | `bChaseEmitsLure` (`AGENTS` §4, w93 row) | **WRONG-LINE, +5** — :268 is doc prose `*  sprint-class noise is the rule the player already lives under.`; the declaration is **:273** `bool bChaseEmitsLure = true;` | **WRONG-LINE at :298**; declaration :303 |
| `:296` | `ChaseLureReachCm = 8000` (`AGENTS` §4, w93 row) | **WRONG-LINE, +5** — :296 is doc prose `*  rather than falling back to a copy of GNThreat's default. Pinned by`; the declaration is **:301** `float ChaseLureReachCm = 8000.0f;` | **WRONG-LINE at :326**; declaration :331 |

## 3. `Source/GrandpaNight/GNMenuSystem.cpp` (HEAD == worktree, no diff)

| Cited | Claim (source) | Verdict — quote |
|---|---|---|
| `:891` | refusal names `None`, no phantom verb (`oc_2_recent` line 105) | **VALID** — `LogRefusal(EGNMenuAction::None, TEXT("OpenNightResult"), TEXT("no-result"));` |
| `:898` | result recorded before it is presented (`docs_2`/`oc_2` set) | **VALID (content)** — `// ResolveLose set bNightOver and then call FinishNight, which is where the` / `// game mode calls this.` (:897-899). Per-line claim text not re-located verbatim in `docs_2_registry.md`; verified by content |
| `:906-927` | NightResult early return; conflicting result refused (`oc_2_recent` line 105) | **VALID** — :906 `if (ActiveScreen == EGNMenuScreen::NightResult)`, :923 `LogRefusal(… TEXT("result-already-shown"));`, :927 `}` |
| `:966-974` | sanctioned-exit RAII depth counter (result-screen review) | **VALID (content)** — :966 `int32 GNSanctionedResultExitDepth = 0;`, :968 `struct FGNScopedResultExit`, :974 `};` |
| `:992-997` | `CloseMenu` refuses on NightResult without a sanctioned exit | **VALID (content)** — :992 `if (ActiveScreen == EGNMenuScreen::NightResult && GNSanctionedResultExitDepth == 0)`, :994-995 `LogRefusal(EGNMenuAction::Resume, TEXT("CloseMenu"), TEXT("result-page-owns-the-frame"));` |
| `:1010` | `BackFromSettings` definition (`docs_verify`, INDEX §3.1) | **VALID** — `void UGNMenuSystem::BackFromSettings()` |
| `:1053` | main-menu arm now calls `OpenMainMenu()` (`docs_verify`; `AGENTS` §4 Settings row) | **VALID** — :1053 `OpenMainMenu();`, closing the `bReturnToPause` false path; :1033-1034 `// ⛔ BACK LANDS ON THE MAIN MENU. It used to call CloseMenu() here…` |
| `:1149-1152` | `NitsCalibration` dispatch (`docs_verify`, INDEX §3.1) | **VALID** — :1149 `case EGNMenuAction::NitsCalibration:`, :1152 `OpenNitsCalibration();` |
| `:1424-1428` | `LeaveNight` closes under a sanctioned exit | **VALID (content)** — :1424 `if (IsMenuOpen())`, :1426 `const FGNScopedResultExit SanctionedExit;`, :1427 `CloseMenu();` |
| `:1458-1462` | `ConfirmQuit` closes under a sanctioned exit | **VALID (content)** — same shape as :1424-1428 at :1458-1462 |
| `:1775-1810` | UIOnly on NightResult (`oc_2_recent` line 105) | **VALID** — :1775 `// ⛔ THE RESULT SCREEN IS THE ONE MENU SCREEN OVER A LIVE, CONTROLLABLE WORLD`, :1789 `if (WantsUiOnlyInput())`, :1791 `FInputModeUIOnly UiMode;` |

## 4. `Source/GrandpaNight/GNMenuSystem.h` — mixed baselines in one row

The `docs_4`/`oc_2` numbers are HEAD-stamped; the `ui_recount` numbers are **worktree-stamped**
(its own line 35 says so; the +5 include at :117 shifts everything below it). Both sets are
content-correct once the baseline is fixed; none is a content error.

| Cited | Claim (source) | HEAD verdict | Worktree |
|---|---|---|---|
| `:183-205` | the menu has no level select (`docs_4_spec` line 12) | **VALID** — `enum class EGNMenuAction : uint8` :183 … `};` :205; actions None/Play/OpenSettings/Quit/Resume/AbandonNight/Back/NitsCalibration/ReturnToMenu | **WRONG-LINE, drift +5 → :188-210** |
| `:274-332` | `EGNSettingKind`, 17 discrete rows (`ui_recount` line 17) | **WRONG-LINE** — at HEAD :274 is `Resolution` (mid-enum), :327 is the enum's `};`, :332 is `enum class EGNScalarKind`; the enum is **:269-327** | **VALID** — `enum class EGNSettingKind : uint8` :274 … `};` :332 |
| `:303-331` | +3 discrete rows Reflex/Nanite/PathTracing (`ui_recount` line 111) | **WRONG-LINE** — at HEAD :303 is doc prose, :331 is `UENUM(BlueprintType)`; the block is **:298-326** (Reflex :307, Nanite :317, PathTracing :326) | **VALID** — :303 comment start … :331 PathTracing |
| `:337-360` | `EGNScalarKind`, 5 scalar rows (`ui_recount` line 18) | **WRONG-LINE** — the enum is **:332-355**; :337 is `r.HDR.UI.Level…` prose, :355 is `};` | **VALID** — enum :337 … `};` :360 |
| `:345-359` | +2 scalar rows MusicVolume/MasterVolume (`ui_recount` line 112) | **WRONG-LINE** — the block is **:340-354** (MusicVolume :348, MasterVolume :354) | **VALID** — :345 MusicVolume comment … :359 MasterVolume |
| `:596-600` | "no `already left` latch" documented (`oc_2_recent` line 105) | **VALID** — `*  There is deliberately NO "already left" latch. Returning to the front end …` | **WRONG-LINE, drift +5 → :601-605** |

## 5. `Source/GrandpaNight/GNMenuWidget.cpp` (HEAD == worktree, no diff)

| Cited | Claim (source) | Verdict — quote |
|---|---|---|
| `:2755-2762` | page builder loops both setting arrays (`ui_recount` line 21) | **VALID** — :2755 `for (const EGNSettingKind Kind : Menu->GetDiscreteSettingRows())` … :2759 `for (const EGNScalarKind Kind : Menu->GetScalarSettingRows())` … :2762 `}` (the two action rows follow at :2780/:2797, outside the range) |
| `:2780` | `Nits Calibration` row (`ui_recount` line 20, `docs_verify` INDEX §3.1) | **VALID** — `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);` |
| `:2795` | controls legend call (`ui_recount` line 126) | **VALID** — `AddControlsLegendSection();` |
| `:2797` | `Back` row (`ui_recount` line 20) | **VALID** — `AddRow(EGNMenuAction::Back, EGNMenuRowBand::Secondary);` |
| `:2813` | legend is a text section, not a row (`ui_recount` line 25) | **VALID** — `void UGNMenuWidget::AddControlsLegendSection()` |

`GNMenuWidget.h`: **not listed** in INDEX §3.2 (the `ui_recount` fileset there is
`GNMenuSystem.cpp` + `GNMenuWidget.cpp`), so there is nothing to audit in this lane.

## 6. Counts

47 citation entries, each judged in both baselines (94 cells).

| File | HEAD VALID | HEAD WRONG-LINE | WT VALID | WT WRONG-LINE |
|---|---:|---:|---:|---:|
| GrandpaNightGameMode.cpp (18) | 11 | 7 | 6 | 12 |
| GrandpaNightGameMode.h (7) | 2 | 5 | 1 | 6 |
| GNMenuSystem.cpp (11) | 11 | 0 | 11 | 0 |
| GNMenuSystem.h (6) | 2 | 4 | 4 | 2 |
| GNMenuWidget.cpp (5) | 5 | 0 | 5 | 0 |
| **Total (47)** | **31** | **16** | **27** | **20** |

Of the 16 HEAD WRONG-LINEs, **6 are worktree-stamped citations that are correct in their own
baseline** (`:3185`, `.h:668`, and the four `ui_recount` enum ranges). Of the 20 worktree
WRONG-LINEs, **10 are pure drift** from the DEFEND +25/+30 and the `SubclassOf.h` +5 — expected,
not receipt defects. Genuine errors in both baselines: **10**.

## 7. Key corrections (the five that matter)

1. **`design_night_length.md`'s four mid-file GameMode pointers are off by exactly +3 and its
   clock pair is worktree-stamped — one receipt, two baselines, neither HEAD.** Claimed
   `:1709`/`:1766`/`:1790`/`:2262`; real at HEAD `:1706`/`:1763`/`:1787`/`:2259`, and real in the
   current worktree `:1731`/`:1788`/`:1812`/`:2284`. The same receipt's `GrandpaNightGameMode.h:668`
   and `.cpp:3185` ARE worktree-valid (HEAD `:638`/`:3160`). The +3 offset matches no file on disk
   today; the receipt says "HEAD `b0cb55e` … read in this session", so the claim as written is false.
2. **`AGENTS.md` §4's "win resolves on the clock (`GrandpaNightGameMode.cpp:950-961`)" and
   "`expectedState=Charge` … (`:1500`)" are WRONG-LINE at HEAD** — :950-961 is the
   `GetAudioDirector` helper and :1500 is the threat nav-projection retry warning. Real lines
   `:1787` and `:2601`. `docs_pointer_audit.md:161`/`:252` already corrected both; the brief's set
   still carried the old numbers.
3. **The `HudClockOpacity` pointers `:544` / `:536-542` hit nothing that belongs to the clock in
   either baseline.** HEAD :544 is a blank line and :536-542 is the `ResolveWin` doc block; the
   property is HEAD :638 (doc :620-636) and worktree :668 (doc :650-666). `hud_spec_audit.md:116`
   flags the w92 pair as pre-5.9, but the numbers are wrong at HEAD too, not merely old.
4. **`bChaseEmitsLure:268` and `ChaseLureReachCm:296` (AGENTS §4) land inside the doc comments,
   exactly 5 lines above the declarations** — HEAD :273/:301, worktree :303/:331. This is the
   "points inside the right member's comment" failure mode: it reads as verified to anyone who
   checks the surrounding prose but never shows the value.
5. **INDEX §3.2's `GNMenuSystem.h` row mixes HEAD and worktree baselines without saying so.**
   `docs_4`'s `:183-205` and `oc_2`'s `:596-600` are HEAD-stamped; `ui_recount`'s `:274-332`,
   `:303-331`, `:337-360`, `:345-359` are worktree-stamped behind the `SubclassOf.h` +5 include at
   :117. All six resolve correctly once tagged; every one is a WRONG-LINE read literally in the
   other baseline.

Plus one range caveat: `docs_4_spec`'s `GrandpaNightGameMode.cpp:104-171` covers the rule table's
declaration but **cannot support its own "escape height 1960 cm" clause** — `Tower.EscapeHeightCm
= 1960.0f;` is assigned at :255. The range is valid for the rules; the value lives outside it.

## 8. UNVERIFIED / not covered

- **Exact per-line claim text for `GNMenuSystem.cpp:898`, `:966-974`, `:992-997`, `:1424-1428`,
  `:1458-1462`** was not re-located verbatim in `docs_2_registry.md` or `oc_2_recent.md`; the INDEX
  attributes the set to `docs_2`/`oc_2`/`docs_verify` as a group. Those five are **VALID by
  content**, not by matched claim sentence.
- **Which snapshot produced `design_night_length.md`'s +3 offset** — UNVERIFIED. No current file
  (HEAD or worktree) has that layout; it may have read a transient worktree while DEFEND edited.
- **`GNMenuWidget.h`** has no entry in INDEX §3.2, so no citation was audited.
- **The `ui_recount` tail for `GNMenuSystem.cpp` (`:1997-3060`)** is listed in INDEX §3.2 but was
  outside this brief's enumerated set and was not audited here.
- **`hud_spec_audit.md:50`'s "doc block `:645-666`"**: measured worktree doc block is **:650-666**
  (:650 is the opening `/**`); the closing line and the property line are right. Minor, recorded
  rather than silently corrected.
- **`INDEX.md` §3.1 F13** is confirmed, not contradicted: `:862`→`:884`, `:2536`→`:2561`,
  `:2611`→`:2636`, `:2645`→`:2670` all hold, and the underlying hunks are the +8/+14/+4/−1 listed
  in §0 above.
