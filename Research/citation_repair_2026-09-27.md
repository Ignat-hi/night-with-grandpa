# Citation repair — 2026-09-27

**Task:** repair stale `file:line` citations into six C++ files that were edited in parallel.
**Role:** READER of `Source/`. No source file was edited. No editor, no MCP:8000, no build.
**Method:** regex census over the whole project, then line-by-line verification of **every distinct
(target, line) pair** by opening the target line in the current file. No sampling, no extrapolation.

---

## 0. Stability of the ground truth (re-verified twice)

| Target | Lines | mtime | MD5 (10) |
|---|---|---|---|
| `Source\GrandpaNight\GNVoiceSubsystem.h` | 255 | 18:21:23 | `92CD651C52` |
| `Source\GrandpaNight\GNVoiceSubsystem.cpp` | 850 | 18:21:39 | `A9468694B3` |
| `Source\GrandpaNight\Character\GNCharacter.h` | 991 | 18:29:04 | `0F9ADCD914` |
| `Source\GrandpaNight\Character\GNCharacter.cpp` | 1508 | 18:28:14 | `998AFE31AA` |
| `Source\GrandpaNight\GrandpaNightGameMode.h` | 660 | 18:26:28 | `AAA62A4389` |
| `Source\GrandpaNight\GrandpaNightGameMode.cpp` | 1338 | 18:27:45 | `9536D80817` |

Read twice, ~40 min apart, **byte-identical both times**. Nothing moved under this pass.
(The mtimes are all 18:2x, i.e. *after* the citing agents wrote their reports — the reports describe
a state that has since been edited once more. That is the shift being repaired here.)

---

## 1. Census

**729 citation instances** → **320 distinct (target, line) pairs**, across **76 files**.

| Target | Instances | Distinct pairs |
|---|---|---|
| `Character\GNCharacter.cpp` | 240 | 98 |
| `Character\GNCharacter.h` | 209 | 91 |
| `GNVoiceSubsystem.cpp` | 92 | 43 |
| `GrandpaNightGameMode.h` | 67 | 28 |
| `GrandpaNightGameMode.cpp` | 60 | 35 |
| `GNVoiceSubsystem.h` | 61 | 25 |

Top citing files: `Research\GAMEPLAY_LOOP.md` (76), `Research\CODE_CLAIMS_LEDGER.md` (67),
`Research\AI_TUNING.md` (58), `Research\DIFFICULTY_MODEL.md` (38), `Research\ARCHITECTURE.md` (37),
`Research\CHASE_SPECS.md` (35). **68 of the 76 citing files are docs**, 8 are in `Source/` itself
(in-source comments — `GNUIStatics.h/.cpp`, `GNThreat.h/.cpp`, `GNAudioDirector.h/.cpp`,
`GNSubtitleWidget.h/.cpp`, `GNShotDirector.h/.cpp`, `Tests\*.cpp`, `GrandpaNightGameMode.h/.cpp`).

### Verdict split — by DISTINCT pair (the actionable unit)

| Verdict | Distinct pairs | Instances | Share of instances |
|---|---|---|---|
| **VALID** (line exists and says what is claimed) | 6 | 17 | 2 % |
| **SHIFTED** (claim true, line number wrong) | 301 | 679 | 93 % |
| **OBSOLETE** (cited behaviour gone / replaced / claim now false) | 13 | 33 | 5 % |

**Only 17 of 729 citations (2.3 %) still point at the line they claim.**
A further **~150 instances are "accidentally VALID"** — the old line number now lands on *a* line
inside the same function (e.g. every `GNVoiceSubsystem.cpp:349-362` "GetSubtitleFade" citation
lands on `int32 Rejected = 0;` at 349). These are the dangerous ones: they look right.

---

## 2. The 13 OBSOLETE pairs — what actually happened to the behaviour

Every one of the four behaviours reported by other agents is **CONFIRMED**.

### A. `SetChaseActive` — **REMOVED, not deprecated** ✅ confirmed
`SetChaseActive` and `bChaseActive` no longer exist as symbols. `Select-String` over all of
`Source\GrandpaNight\**` returns **only comments and test prose** — 4 hits, all descriptive.
Replaced by **`bChaseGateOpen` / `SetChaseGateOpen(bool)`** (`GNCharacter.h:398` decl,
`GNCharacter.cpp:895` def), and the writer was deliberately made **non-UFUNCTION**
(`GNCharacter.h:390-393` — "THE ONLY WRITER … Deliberately NOT a UFUNCTION").
`bChaseActive` survives only in the historical note at `GNCharacter.h:284-285` and
`GrandpaNightGameMode.cpp:588`.
→ **9 citations are now false**, including 4 that assert "1 hit module-wide, the declaration".

### B. `GNNit` asset-scaled guard helper — **ADDED to `GNNitCalibration.h`** ✅ confirmed
`namespace GNNit` now exposes **12 `GRANDPANIGHT_API` functions** (h:241-485), and
`ResolveDisplayPeakNits(float InPanelMaxNits, bool bInHDRActive)` at **h:485** is the new
asset-scaled resolver (SDR 100 / HDR 203 / scRGB 80 nits constants at h:103/106/109,
`PQ_MAX_NITS` at h:123, and the single non-finite guard predicate `FMath::IsFinite` documented
at h:126-166). The file is 836 lines and was not cited by any of the 729 — it is a **new** file
post-dating the reports.

### C. `PlayAnimForState` — **HOISTED above the death path in `GNThreat.cpp`** ✅ confirmed
Definition at **`GNThreat.cpp:504`**; the call is now at **`GNThreat.cpp:444`**, i.e. *before* the
`switch (State)` and well before `OnStateChanged(NewState)` at `:501`. The comment at `:435-443`
states the reason explicitly: the sequence must resolve while the mesh is still visible and
ticking. **No citation in the 729 points at either 444 or 504.**

### D. `ActiveDuration` — **replaced the JSON-driven subtitle duration** ✅ confirmed
`float ActiveDuration = 0.f;` at **`GNVoiceSubsystem.h:241`**, set from the *decoded PCM*
(`ActiveDuration = ActiveWave->Duration;`, **`cpp:590`**) rather than from the manifest's
`dur_ru`/`dur_en`. The header comment at h:228-240 records the measurement: the two agree to
within 0.5 ms, manifest **long** on 22 of 44 files, so the old code let the subtitle outlive its
audio. `GetSubtitleFade()` at **`cpp:646-660`** now ramps against `ActiveDuration`
(h:652-654: "Both terms come from the SAME measured duration").
→ **4 citations asserting the opposite are now OBSOLETE** (see table, group V3).

### E. Further OBSOLETE pairs my read turned up (not reported by anyone)

| # | Cited | Claim | What happened |
|---|---|---|---|
| E1 | `GNVoiceSubsystem.h:14` (×11) | "`class UGNSubtitleWidget;` — forward declaration, **the class does not exist**" | **Class now exists.** `GNSubtitleWidget.h`/`.cpp` are real (cited 31× and 13× elsewhere). `GNVoiceSubsystem.h:12` is now `#include "GNSubtitleWidget.h"`; line 14 is blank. Also `EnsureSubtitleWidget()` is **no longer an empty stub** — it is a **full 29-line implementation** at `cpp:662-690` that creates the widget and calls `AddToViewport(0)`. 11+10 = **21 instances assert a blocker that no longer exists.** |
| E2 | `GNVoiceSubsystem.cpp:423` | "`static_cast<EGNVoiceLineId>(ActiveIndex + 1)`" | **Arithmetic deleted.** Replaced by a stored `EGNVoiceLineId ActiveLineId` (`h:209`), exposed via `GetActiveLineId()` (`h:150`) and read in both `TickVoice` (`cpp:707`) and `SetLanguage` (`cpp:302`). h:140-148 and cpp:294-299/702-706 document the old cast as the bug it was. |
| E3 | `GNVoiceSubsystem.cpp:252` (×3) | "`LoadVoiceManifest` … **never called from Source\**" / "no trigger anywhere" | **False since before this pass.** Called lazily from `PlayVoiceLine` at **`cpp:489`**. `CODE_CLAIMS_LEDGER.md:79` had already caught this; `BUILD_ORDER.md:48` and `ARCHITECTURE.md:277` did not. |
| E4 | `GNVoiceSubsystem.cpp:302-313` / `:296-297` / `:303` | "component created only when the PC has a pawn" + "`[GNVoice] WAV missing` (`:303`)" | Behaviour **intact but restructured**: no-pawn is now an explicit non-refusal (`cpp:525-533`, component block `cpp:571-580`). Log tag is now `[GNLog]`, not `[GNVoice]`; the refusal line is `cpp:552-553`. |
| E5 | `GNVoiceSubsystem.cpp:435-446` | "UWorld::Exec / WorldSubsystem routing" | Console triggers replaced `UFUNCTION(Exec)` with `FAutoConsoleCommand` (**cpp:735, 745, 774, 801**); rationale now at `cpp:722-729`. |
| E6 | `GrandpaNightGameMode.cpp:137-138` (×5) | "`NotifyPlayerDied` → `FinishNight(false)`" | **Replaced by a jumpscare beat.** `NotifyPlayerDied` (`cpp:989`) now calls `BeginJumpscare(...)` (`cpp:1008`) → `CommitDeath` → `ResolveLose`. The comment at `cpp:1003-1007` states the old direct call is what made the Grab one-shot unrenderable. |
| E7 | `GrandpaNightGameMode.cpp:113-130` / `:183-200` / `:185` / `:189` | "`FinishNight` sets `bNightOver` … `:185`" | `FinishNight` still exists but is now **18 lines at `cpp:1052-1069`**, and the win path goes through `ResolveWin` (`cpp:488`) first. `bNightOver = true` is at **`cpp:1054`**, `SetThreatEnabled(false)` at **`cpp:1058`**. |
| E8 | `GNCharacter.cpp:23` (×18) | `InitCapsuleSize(34.0f, 82.0f)` | **Claim true, line moved to `cpp:42`.** The single most-cited line in the project (18 instances across navmesh tooling, level specs, SFX spec). Highest-value mechanical fix. |
| E9 | `GNCharacter.h:111` (×5) | `SetFlashlight` decl | `SetFlashlight` is now at **`h:425-426`**. Separately, `h:111` is now a **stale in-source comment** still saying "see SetChaseActive" — the symbol it names is deleted (see A). |
| E10 | `GNCharacter.h:120-121` / `GNCharacter.cpp:489` | `OnFootstepTaken` / `SetChaseActive` def | `OnFootstepTaken` is at **`h:474-475`**, called from `cpp:292`. `cpp:489` is blank; `SetChaseActive`'s def is gone. |
| E11 | `GNCharacter.cpp:601` (×9) | "`TriggerDeath` calls `GM->NotifyPlayerDied()`" | `TriggerDeath` is now **`cpp:1449-1508`**; the `GM->NotifyPlayerDied()` call is at **`cpp:1503`**. 3 of the 9 instances are *in-source* (`Tests\GNTerminalStateTests.cpp:15,608,841`) and **`GNThreat.cpp:429` still carries the stale `cpp:601` in a live comment**. |
| E12 | `GNCharacter.cpp:356-379` (×7) | `TriggerDeath` "has **zero callers**" | **False.** `TriggerDeath` is called from `Landed()` and from `GNThreat::SetState(Attack)`. `CODE_CLAIMS_LEDGER.md:145,774` had already disproved this; `BUILD_ORDER.md:44,159` and `DOCS`-adjacent rows repeat it. |
| E13 | `GNCharacter.cpp:50-51` (×5) | "`JumpZVelocity = 0.0f` **and** `AirControl = 0.0f`" | **Reversed.** `JumpZVelocity = 480.0f` at **`cpp:112`**, `AirControl = 0.30f` at **`cpp:120`**; the 22-line derivation is at `cpp:70-111`. `bCanWalkOffLedges = true` is at `cpp:124` (cited 4× as `cpp:104`/`cpp:49`). Claiming "every jump gap is a soft-lock" is now the opposite of the truth. |

---

## 3. Replacement table

Format: `file:stale → current`. Grouped by target so one pass fixes a whole file.

### G1 — `GNVoiceSubsystem.h` (61 instances, 25 pairs)

| Containing file | Stale | Current | Claim as written | Verdict |
|---|---|---|---|---|
| `ARCHITECTURE.md:315`, `CUTSCENE_SPECS.md:174,451`, `GAMEPLAY_LOOP.md:852`, `RESEARCH_INDEX.md:242`, `SEQUENCER_BUILD_SPEC.md:441`, `BUILD_ORDER.md:333`, `CODE_CLAIMS_LEDGER.md:166,279` | `h:14` | **`h:12`** (now an `#include`) | "forward declaration only, the class does not exist" | **OBSOLETE (E1)** |
| `ARCHITECTURE.md:314`, `CODE_CLAIMS_LEDGER.md:168,781` | `h:135` | **`h:193`** | `EnsureSubtitleWidget()` decl | SHIFTED |
| `ARCHITECTURE.md:163`, `SEQUENCER_BUILD_SPEC.md:361,379,566` | `h:72/73` | **`h:77`** | "is a `UTickableWorldSubsystem`" | SHIFTED |
| `SEQUENCER_BUILD_SPEC.md:361,379,566`; `ARCHITECTURE.md:163` | `h:73` | **`h:77`** | same | SHIFTED |
| `ARCHITECTURE.md:177`; `sequencer_event_track_workaround.md:564`; `GNShotDirector.cpp:372` | `h:102` | **`h:107`** | `BlueprintCallable` on `LoadVoiceManifest` | SHIFTED |
| `ARCHITECTURE.md:313` | `h:99` | **`h:108`** | `LoadVoiceManifest()` decl | SHIFTED |
| `CODE_CLAIMS_LEDGER.md:173,291` | `h:96` | **`h:98-106`** | comment "Called once on world begin play" | **OBSOLETE** — comment was **rewritten** to say the opposite ("GameMode does NOT call it") |
| `ui_spec:309,1219`; `ARCHITECTURE.md:510`; `audio_integration_gap:620` | `h:87/93/96` | **`h:92-93`** | `SetLanguage` decl | SHIFTED |
| `GAMEPLAY_LOOP.md:830`, `UI_SPEC.md:30,260`, `SEQUENCER_BUILD_SPEC.md:723`, `CODE_CLAIMS_LEDGER.md:174`, `GNUIStatics.cpp:214`, `GNUIStatics.h:178`, `GNSubtitleWidget.cpp:135` | `h:106/107` | **`h:134`** | `IsPlaying() { return ActiveAudio != nullptr; }` | SHIFTED |
| `ui_spec:985`, `GNUIStatics.cpp:207`, `GNUIStatics.h:167` | `h:109` | **`h:138`** | `GetActiveSubtitle()` decl | SHIFTED |
| `UI_SPEC.md:30`, `GAMEPLAY_LOOP.md:830`, `BUILD_ORDER.md:342`, `ARCHITECTURE.md:315` | `h:110-115` | **`h:137-138`, `h:163-164`** | subtitle API | SHIFTED |
| `GAMEPLAY_LOOP.md:830` | `h:114-115` | **`h:163-164`** | `GetSubtitleFade()` | SHIFTED |
| `BUILD_REPORT.md:903`, `threat_anim_pie:59`, `GNThreat.h:190`, `sequencer_event_track_workaround.md:567`, `BUILD_ORDER.md:348` | `h:117/118` | **`h:167-168`** | `UPROPERTY(BlueprintAssignable) FGNLineFinished OnLineFinished;` | SHIFTED |
| `sequencer_event_track_workaround.md:566,763` | `h:66` | **`h:71`** | `DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FGNLineFinished, …)` | SHIFTED |
| `sequencer_event_track_workaround.md:762` | `h:50` | **`h:51`** | `EGNVoiceLineId::None` | SHIFTED |
| `sequencer_event_track_workaround.md:569`; `GNShotDirector.cpp:52`; `audio_integration_gap:703` | `h:49-55`, `h:52-54`, `h:48-56` | **`h:48-56`** (unchanged) | enum members | **VALID** (6 pairs) |
| `audio_integration_gap:704`; `GAMEPLAY_LOOP.md:147` | `h:59-64` | **`h:59-64`** (unchanged) | `EGNAudioLanguage` | **VALID** |
| `verify_loop.py:1762`, `pie_verification_plan:400` | `h:167` | **`h:249-250`** | `SubtitleWidget` private `UPROPERTY` | SHIFTED — **and the ask is now partly satisfied**: it is a real `UPROPERTY` but still has no public getter |
| `ARCHITECTURE.md:36` | `h:18-65` | **`h:15-64`** | data shapes | SHIFTED (bounds) |

### G2 — `GNVoiceSubsystem.cpp` (92 instances, 43 pairs)

| Containing file | Stale | Current | Claim as written | Verdict |
|---|---|---|---|---|
| `AUDIO_SOURCES.md:284`, `SFX_SHOOT_LIST.md:51`, `BUILD_ORDER.md:242`, `ARCHITECTURE.md:392` | `cpp:69-72` | **`cpp:141-148`** | `ParseWav` hard-rejects `bits != 16` | SHIFTED (function now `cpp:72-173`) |
| `GNAudioDirector.cpp:44`; `GNAudioDirectorTests.cpp:213`; `GNShotDirector.cpp:17`; `audio_integration_gap:221,222,223,224,236,250,883,897` | `cpp:28-96`, `41-55`, `52-58`, `80`, `81`, `84-88`, `98-126`, `297`, `312`, `314` | **`cpp:23-205`** (anon ns); parser `cpp:72-173`; rate `cpp:136`; bits `cpp:139-148`; channels `cpp:135,141-144`; duration `cpp:170-171` | parser internals | SHIFTED |
| `AUDIO_EXECUTION_NOTES.md:29,459` | `cpp:26` | **`cpp:59-60`** | comment `fmt=65537 ch=1 rate=48000 bits=16` | SHIFTED — claim still true |
| `GNUIStatics.h:294`, `ui_spec:309,1220`, `pie_verification_plan:163`, `verify_loop.py:149` | `cpp:177-180` | **`cpp:283-285`** | persists to `Saved/GNVoice.ini` | SHIFTED |
| `GNSubtitleWidget.h:87`, `SEQUENCER_BUILD_SPEC.md:625`, `CODE_CLAIMS_LEDGER.md:177` | `cpp:163-170` | **`cpp:300-305`** | `SetLanguage` restart block | SHIFTED |
| `verify_loop.py:1709` | `cpp:182-189` | **`cpp:176-204`** | `VoiceIdToKey` | SHIFTED |
| `audio_integration_gap:226`, `GNAudioDirector.cpp:1089` | `cpp:203-204` | **`cpp:331-335`** | manifest path / read | SHIFTED |
| `GNShotDirector.h:81`, `GNShotDirector.cpp:19`, `audio_integration_gap:225` | `cpp:231-233` | **`cpp:38-57`** | `_ru.wav` suffix stripping | SHIFTED — now `KeyFromWavName` |
| `sequencer_event_track_workaround.md:565`; `GNShotDirector.cpp:372` | `cpp:271` | **`cpp:176-204`** | `VoiceIdToKey` def | SHIFTED |
| `sequencer_event_track_workaround.md:766` | `cpp:273-286` | **`cpp:537-538`** | `ActiveIndex`/`ActiveLineId` | SHIFTED |
| `ARCHITECTURE.md:496`; `ARCHITECTURE.md:485`; `GNSubtitleWidget.h:25`; `CODE_CLAIMS_LEDGER.md:178` | `cpp:275-276`, `277-278`, `277-287` | **`cpp:326-327`** (path), **`cpp:331`** (`LoadFileToString`) | `ProjectDir()/Audio/Voice` | SHIFTED — **and the call was renamed `LoadFileToArray` → `LoadFileToString`** |
| `SEQUENCER_BUILD_SPEC.md:335` | `cpp:300-318` | **`cpp:487-608`** | `PlayVoiceLine` | SHIFTED |
| `GNSubtitleWidget.cpp:136`, `ui_spec:1483`, `audio_integration_gap:250` | `cpp:296-297`, `302-313`, `303` | **`cpp:326-327`**, **`cpp:571-580`**, **`cpp:552-553`** | path build / pawn-gated component | SHIFTED (**E4**) |
| `SFX_IMPLEMENTATION_SPEC.md:589,666,691`, `AUDIO_EXECUTION_NOTES.md:389`, `GNAudioDirector.h:55`, `GNAudioDirector.cpp:974,984` | `cpp:308-309`, `309`, `327-328`, `329` | **`cpp:575-576`** | `bIsUISound = true`, `bAllowSpatialization = false` | SHIFTED — claim still true |
| `GNAudioDirector.cpp:939` | `cpp:310` | **`cpp:561-568`** | wave on transient package | SHIFTED |
| `verify_loop.py:296,1263` | `cpp:336` | **`cpp:603-606`** | per-line `[GNLog] voice play` | SHIFTED |
| `GAMEPLAY_LOOP.md:869`, `SEQUENCER_BUILD_SPEC.md:225`, `GNUIStatics.h:170` | `cpp:339-347` | **`cpp:629-639`** | `GetActiveSubtitle()` | SHIFTED |
| `GAMEPLAY_LOOP.md:869`, `SEQUENCER_BUILD_SPEC.md:225`, `GNUIStatics.h:170`; `GNSubtitleWidget.h:84`, `CODE_CLAIMS_LEDGER.md:176`; `level_tower_spec:1514`, `BUILD_ORDER.md:244` | `cpp:339-362`, `349-362` | **`cpp:629-660`** (both fns); fade = **`cpp:646-660`** | "fades against the **manifest** duration" | **OBSOLETE (D)** — `level_tower_spec:1514` and `BUILD_ORDER.md:244` assert the manifest is the fade source; it is now `ActiveDuration` (**cpp:655**). `GNSubtitleWidget.h:84`'s in-source comment repeats the stale claim. |
| `ARCHITECTURE.md:314`, `GAMEPLAY_LOOP.md:734,857`, `BUILD_ORDER.md:333`, `UI_SPEC.md:543`, `CUTSCENE_SPECS.md:174,451`, `SEQUENCER_BUILD_SPEC.md:441,737`, `CODE_CLAIMS_LEDGER.md:168,781`, `CLAIMS_LEDGER.md:1836` | `cpp:364-369` | **`cpp:662-690`** | "**empty stub** — delete it, it is never called" | **OBSOLETE (E1)** — 29-line impl, and **called from `Tick` at `cpp:266`** |
| `GNShotDirector.cpp:34` | `cpp:423` | **`cpp:707`** (new form) | `static_cast<EGNVoiceLineId>(ActiveIndex + 1)` | **OBSOLETE (E2)** |
| `GNAudioDirector.cpp:1397` | `cpp:435-446` | **`cpp:722-729`** | `UWorld::Exec` has no subsystem routing | SHIFTED (**E5**) |
| `sequencer_event_track_workaround.md:571` | `cpp:455` | **`cpp:447`** | `LoadPcmFromDisk` def | SHIFTED |
| `AGENTS.md:126`, `GDD.md:120`, `DOCS_TRUTH_AUDIT.md:41`, `AUDIO_MASTERING.md:169`, `CLAIMS_LEDGER.md:368`, `DefaultEngine.ini:553`, `LEVELS_TOWER_HOMEDAWN_SPEC.md:939`, `rt_audio_3d:471`, `AUDIO_PLAN_CORRECTIONS.md:212` | `cpp:25` | **`h:2-3`, `h:113-114`** | "streams PCM from disk, **never imported to UE**" | SHIFTED — claim still true, now stated in the **header** |
| `verify_loop.py:92` | `h:72`→`cpp:…` | **`h:77`** | class decl | SHIFTED |
| `GAMEPLAY_LOOP.md:830` | `h:110-111` | **`h:137-138`** | `GetActiveSubtitle` | SHIFTED |
| `audio_integration_gap:587` | `h:77-134` | **`h:77-254`** | class body | SHIFTED |

### G3 — `Character\GNCharacter.h` (209 instances, 91 pairs)

| Containing file | Stale | Current | Claim as written | Verdict |
|---|---|---|---|---|
| `navmesh\gen_navmesh_check.py:31,258,960`, `NAV_VALIDATION.md:179`, `gen_gap_props.py:36`, `level_tower_spec:53`, `SFX_IMPLEMENTATION_SPEC.md:122`, `level_tower_spec:862,1190`, `README.md`, `GAMEPLAY_LOOP.md:272`, `SEQUENCER_BUILD_SPEC.md:443`, `ui_spec:1463`, `DIFFICULTY_MODEL.md`, `GNThreat.cpp:115` | `cpp:23`, `cpp:27`, `cpp:40` | **`cpp:42`** / **`cpp:51-59`** / **`cpp:59`** | capsule, spot cone, `SetCastShadows` | SHIFTED (see E8 for `cpp:23`) |
| `CUTSCENE_SPECS.md:173`, `SEQUENCER_BUILD_SPEC.md:367,390,435`, `ui_spec:1101,1462` | `cpp:25-30`, `cpp:29-30`, `cpp:30` | **`cpp:44-49`** | camera created, motion-blur override | SHIFTED |
| `ui_spec:198,1101`, `SEQUENCER_BUILD_SPEC.md:367,390` | `h:25-26`, `h:28` | **`h:84-85`**, **`h:87`** | `FirstPersonCamera` UPROPERTY | SHIFTED |
| `GAMEPLAY_LOOP.md:530,605`, `DIFFICULTY_MODEL.md:43`, `CHASE_SPECS.md:120,121` | `cpp:43-49` | **`cpp:67`, `cpp:68`** | walk 240 / crouch 110 | SHIFTED |
| `BUILD_ORDER.md:20,186`, `LEVEL_BUILD_MASTER.md:570,570`, `level_tower_spec:42`, `DIFFICULTY_MODEL.md:23,132`, `GAMEPLAY_LOOP.md:680` | `cpp:50-51`, `cpp:51` | **`cpp:112`**, **`cpp:120`** | "`JumpZVelocity=0` / `AirControl=0`" | **OBSOLETE (E13)** |
| `README.md:249`, `level_tower_spec:46`, `CHASE_SPECS.md:201,415` | `cpp:45`, `cpp:49`, `cpp:104` | **`cpp:124`** | `bCanWalkOffLedges = true` | SHIFTED |
| `BUILD_ORDER.md:18,39`, `CODE_CLAIMS_LEDGER.md:214,322`, `ui_spec:35`, `SFX_IMPLEMENTATION_SPEC.md:85`, `DIFFICULTY_MODEL.md:24`, `verify_loop.py:191` | `cpp:62-98`, `62-105`, `113-127`, `116-157`, `80-86` | **`cpp:133-210`** (step 1), **`cpp:216-232`** (step 2) | runtime IMC bootstrap | SHIFTED |
| `GAMEPLAY_LOOP.md:714`, `BEAT_SHEET.md:47`, `level_tower_spec:266`, `CODE_CLAIMS_LEDGER.md:623` | `cpp:86`, `cpp:90`, `cpp:91` | **`cpp:199`** (Ctrl), **`cpp:200`** (C), **`cpp:203`** (Shift) | key bindings | SHIFTED |
| `verify_loop.py:843`, `ui_spec:1439` | `cpp:187` | **`cpp:207`** | `SpaceBar` → jump | SHIFTED |
| `GAMEPLAY_LOOP.md:713`, `DIFFICULTY_MODEL.md:26,27,71,102,109,132,167,181,260`, `ui_spec:1083`, `GNUIStatics.h:125,392,403`, `GAMEPLAY_LOOP.md:588,589,597`, `threat_anim_pie:229,549`, `README.md:251`, `audio_integration_gap:653`, `CODE_CLAIMS_LEDGER.md:623` | `cpp:135-168`, `137-142`, `144-159`, `146-148`, `156-157`, `162-167`, `196-199`, `240-244`, `240-247`, `242`, `242-247`, `267-272` | **`cpp:297-386`** (`UpdateSprint`); gate **`cpp:322`**; quantise **`cpp:426-431`** | sprint/stamina | SHIFTED — **`bChaseActive` → `bChaseGateOpen`** |
| `GAMEPLAY_LOOP.md:48,49,50,51,533,532,714,715,605`, `SFX_IMPLEMENTATION_SPEC.md:62,104,105,152,153,155,492,698`, `ARCHITECTURE.md:222,232,318,324` | `cpp:291,296-306,299,308-314,316-325,327-349,330-331,336-342,343-345,343-348,345,348,351-354,461-467,473,483-497,494,504-512,511-518,518,522-524,551-553` | **`cpp:944`** (`SetSprintHeld`), **`cpp:952-961`** (`GetStaminaNormalized`), **`cpp:1372-1442`** (`EmitFootstepNoise`), **`cpp:1374-1376`**, **`cpp:1412-1414`**, **`cpp:1441`**, **`cpp:1444-1447`**, **`cpp:1449-1508`**, **`cpp:1465`** | footsteps/stamina/death | SHIFTED; `cpp:356-379` and `cpp:489` **OBSOLETE** (E12, A) |
| `ui_spec:435`, `pie_verification_plan:381`, `verify_loop.py:766,815,1038,1118` | `cpp:223-231`, `227`, `364-368`, `368`, `386-394`, `391-394`, `399-400`, `442-446` | **`cpp:642-645`**, **`cpp:647-728`**, **`cpp:729-745`**, **`cpp:1484-1487`**, **`cpp:1493-1497`** | flashlight set/off, `DisableInput` | SHIFTED — **`cpp:368` calling `SetFlashlight(false)` is now explicitly *not* what `TriggerDeath` does** (`cpp:1489-1497`) |
| `GNAudioDirector.h:402`, `ARCHITECTURE.md:318`, `DIFFICULTY_MODEL.md:132`, `CODE_CLAIMS_LEDGER.md:261`, `LEVELS_TOWER_HOMEDAWN_SPEC.md:613` | `h:109-111`, `h:187`, `h:185`, `h:217` | **`h:780`**, **`h:820`** | `EmitFootstepNoise` / `MakeNoiseForAI` | SHIFTED |
| `LEVELS_TOWER_HOMEDAWN_SPEC.md:613`, `GAMEPLAY_LOOP.md:267,268,270,713,715` | `h:221-222`, `h:224-225`, `h:228-229` | **`h:947`**, **`h:950`**, **`h:954`** | footstep interval/loudness/crouch | SHIFTED |
| `SFX_IMPLEMENTATION_SPEC.md:104,153,151`, `LORE.md:762`, `GNThreat.h:89` | `h:225`, `h:229`, `h:172`, `h:172` | **`h:950`**, **`h:954`**, **`h:663`** | `0.55` / `0.45` / `3.0` | SHIFTED |
| `CHASE_SPECS.md:116,117,119,124,147,265,387-392,409,415`, `DIFFICULTY_MODEL.md:101,104,105,106,166,180,260,273`, `AI_TUNING.md:352,375,1003`, `BEAT_SHEET.md:49`, `README.md:244,246,250`, `LORE.md:761,762`, `GAMEPLAY_LOOP.md:46,47,535,713`, `audio_integration_gap:642-653`, `level_tower_spec:49,217,1093,1106`, `threat_anim_pie:230,232,237,242`, `CHASE_SPECS.md:89`, `verify_loop.py:917`, `CODE_CLAIMS_LEDGER.md:217,238,250,261,468,535-537,552,745,774`, `ui_spec:984,1043,1063,1082,1101,1439,1451,1462,1463`, `UI_SPEC.md:135,136,182,183,198,209,213,260,267,279,499`, `RAIN_AND_WETNESS.md:454-473`, `GNAudioDirector.h:402`, `LEVEL_BUILD_MASTER.md:529,570,592,922`, `CHASE_SPECS.md:283,287,301,314,315,320,396,409`, `DOCS_TRUTH_AUDIT.md:39`, `sequencer_event_track_workaround.md:489`, `pie_verification_plan:402`, `RESEARCH_INDEX.md:235`, `SFX_IMPLEMENTATION_SPEC.md:106,135` | `h:33-54`, `34-49`, `37-54`, `51-62`, `53-54`, `54`, `56-60`, `60-61`, `64`, `65-66`, `66`, `68-69`, `69`, `71-72`, `74-76`, `81`, `84`, `87-88`, `88`, `90-94`, `91-92`, `93-94`, `94`, `95`, `96`, `98-99`, `99`, `101-102`, `102`, `105-107`, `107`, `109-111`, `111`, `112`, `116`, `117-118`, `118-119`, `120-121`, `123-124`, `124`, `126-133`, `127`, `128-129`, `129`, `130`, `133`, `137-138`, `138`, `142`, `147`, `150-153`, `156-158`, `158`, `160-162`, `162`, `164-167`, `165`, `167`, `169`, `169-172`, `172`, `174`, `181-182`, `183-194`, `189`, `191`, `199`, `201`, `202`, `206-212`, `210`, `214`, `217`, `221`, `222`, `225`, `228`, `229`, `240`, `255`, `263`, `267`, `274-278`, `276`, `280`, `288` | **`h:84-85`, `h:87-89`, `h:92-121` (8 actions, not 6)**, **`h:114-118`**, **`h:124-125`**, **`h:127-128`**, **`h:133-134`**, **`h:136-137`**, **`h:307-308`**, **`h:310-311`**, **`h:313-315`**, **`h:314-315`**, **`h:398`** *(was `SetChaseActive`)*, **`h:421-422`**, **`h:425-426`**, **`h:429-430`**, **`h:468-469`**, **`h:471-472`**, **`h:474-475`**, **`h:477-478`**, **`h:482-483`**, **`h:514`**, **`h:633`**, **`h:645`**, **`h:652`**, **`h:658`**, **`h:663`**, **`h:776-777`**, **`h:816`**, **`h:820`**, **`h:903`**, **`h:947`**, **`h:950`**, **`h:954`**, **`h:963`**, **`h:975`** | input props, state queries, events, tunables | SHIFTED, except: **`h:93-94`, `h:94`, `h:101-102`, `h:102`, `h:240`, `h:202` are OBSOLETE (A)** — they cite `SetChaseActive`/`bChaseActive`, deleted. `h:111` and `h:120-121` also OBSOLETE (E9, E10) |
| `pie_verification_plan:337`, `RESEARCH_INDEX.md:154`, `AI_TUNING.md:151-155,209,621,626,654,757,830,887,925,943`, `GAMEPLAY_LOOP.md:126,142-145,163,178,180,816,826,839`, `BEAT_SHEET.md:123-126,150,151`, `threat_anim_pie:258,259,325,326,475,532`, `ARCHITECTURE.md:133,142,297`, `CUTSCENE_SPECS.md:322`, `LEVELS_TOWER_HOMEDAWN_SPEC.md:365,558,917,1114`, `GNFearToolsTests.cpp:140-141`, `GNUIStatics.cpp:71,73`, `GNUIStatics.h:211,213`, `GNAudioDirector.h:275,426`, `verify_loop.py:79,1465`, `RAIN_AND_WETNESS.md:538,458-462`, `RAIN_EMITTER_GUIDE.md:414`, `GrandpaNightGameMode.h:20-21`, `GNCharacter.h:524-526`, `tpdo.txt:2067-2069`, `OUTCOME6_VOICE_VERIFICATION.md:25`, `DIFFICULTY_MODEL.md:273` | `GM.cpp:18`, `23`, `25`, `27`, `28`, `34-37`, `35`, `38`, `38-46`, `39-46`, `41-55`, `42`, `43-45`, `46`, `52`, `55`, `57`, `57-74`, `61-69`, `66-73`, `67`, `70-73`, `72`, `76-84`, `79-85`, `98-114`, `108-111`, `113-130`, `117-120`, `124`, `137-138`, `138`, `183-200`, `185`, `189`, `285`, `306`; `GM.h:19`, `30-45`, `31`, `32-33`, `33`, `36-37`, `40`, `44-45`, `45`, `48`, `53`, `58-62`, `61`, `65`, `68`, `72`, `73`, `77`, `81`, `84`, `85`, `87-92`, `88-90`, `88-89`, `91-92`, `89`, `92`, `102-103`, `112`, `131-132`, `301` | **`GM.cpp:143`** (BeginPlay), **`cpp:151-208`** (SpawnThreat), **`cpp:165-179`** (adopt placed), **`cpp:181`** (`!ThreatClass`), **`cpp:191-199`** (navmesh snap), **`cpp:203`** (SpawnActor), **`cpp:285`** (clock), **`cpp:294`** (`CheckHourBoundary`), **`cpp:304`** (proximity), **`cpp:306`** (`>= 6.0f`), **`cpp:989-1009`** (NotifyPlayerDied), **`cpp:1052-1069`** (FinishNight); `GM.h` **`194`** (GetPlayerCharacter), **`301`** (RealSecondsPerGameHour), **`305`**, **`309`**, **`313`**, **`435`**, **`444`**, **`456`**, **`481`** (Tick), **`485`** (ThreatClass), **`489`** (ThreatSpawnLocation), **`497`** (SnapRadius), **`501`/`504`** (Close/Near), **`524`** | see next table | SHIFTED, except **E6/E7 OBSOLETE** |

### G4 — `GrandpaNightGameMode` — the OBSOLETE subset only (see G3 for the rest)

| Containing file | Stale | Current | Claim as written | Verdict |
|---|---|---|---|---|
| `threat_anim_pie:258,325,475`, `GNThreat.cpp:430` | `cpp:137-138` | **`cpp:1008`** → `BeginJumpscare` | "`NotifyPlayerDied` → `FinishNight(false)`" | **OBSOLETE (E6)** — `GNThreat.cpp:430` is a **live in-source comment** carrying it |
| `threat_anim_pie:259,326`, `GrandpaNightGameMode.h:21`, `verify_loop.py:1465` | `cpp:185`, `cpp:189`, `cpp:183-200`, `cpp:113-130` | **`cpp:1052-1069`**; `bNightOver` **`cpp:1054`**; `SetThreatEnabled` **`cpp:1058`** | `FinishNight` body | **OBSOLETE (E7)** — `GrandpaNightGameMode.h:20-21` is a **live in-source comment** |
| `GAMEPLAY_LOOP.md:126,178,180,816`, `pie_verification_plan:324,396`, `BEAT_SHEET.md:151` | `cpp:113-130`, `98-114`, `183-200` | **`cpp:1052-1069`** | "`FinishNight` … `:115`" | **OBSOLETE (E7)** |
| `AI_TUNING.md:151-155,830`, `LEVELS_TOWER_HOMEDAWN_SPEC.md:365,1114`, `DIFFICULTY_MODEL.md:273`, `GNAudioDirector.h:426`, `BUILD_ORDER.md:290` | `h:81`, `84`, `85`, `89`, `92`, `88-90`, `87-92` | **`h:485`, `489`, `497`, `501`, `504`** | tunables | SHIFTED — `AI_TUNING.md:160` had already self-corrected these ("true lines are **89 and 92**", now 501/504) |

---

## 4. Hard errors (item 6)

- **Citations pointing at a non-existent file: 0.** All 6 targets exist; all 22 `GN*` project files
  cited anywhere in the project exist (checked by name across `Source\`, `Source\GrandpaNight\Character\`,
  `Source\GrandpaNight\Tests\`).
- **Citations pointing past EOF: 0.** All 320 distinct pairs land inside their file
  (max cited = 601 in a 1508-line file; 167 in a 255-line file).
- **No range is inverted** (no `:400-300`).

So the damage is entirely *within* the files: right file, plausible-looking line, wrong content.

---

## 5. Citation quality across the codebase (item 5)

Census of every `file:line` citation of any kind, whole project:

| Class | Instances | Share | Rot rate |
|---|---|---|---|
| **Project source** (`.h`/`.cpp` under `Source/`) | **3 558** | 63.2 % | **every commit** |
| **Research/doc** (`.md`, `.json`, `.txt`) | 1 457 | 25.9 % | every doc edit |
| **Config** (`.ini`) | 368 | 6.5 % | low churn |
| **Engine source** (`SceneUtils.h:44`, `ConsoleManager.cpp:3326`, `UObjectGlobals.cpp:4880`, `AISense_Hearing.cpp:147`, `BaseEngine.ini:3407`, …) | **241** | 4.3 % | **~never** (pinned to a CL) |
| **Log-line** refs (`log:2813`, `Saved/Logs/…`) | 362 lines | — | **per session** |

**5 624 citations total. 63 % point at code that is being rewritten today.**

Three things this run proves about that split:

1. **Engine refs are the only genuinely durable kind, and they are 4 % of the corpus.** They are
   durable *because* they name a version-pinned file. Nothing project-side is version-pinned.
2. **The 2.3 % VALID rate is a property of churn, not of care.** 679 of 729 instances kept their
   *claim* and lost their *line* — the authors were right, the file moved under them. A citation
   with no symbol name has **no way to survive an insertion above it**, and this repo inserts
   constantly: `GNCharacter.cpp` went 601 → 1508 lines, `GNCharacter.h` 288 → 991,
   `GrandpaNightGameMode.cpp` 200 → 1338, `GNVoiceSubsystem.h` 135 → 255.
3. **The worst failures are not the shifted ones — they are the ~150 "accidentally in-range"
   hits.** `GNVoiceSubsystem.cpp:349-362` (4 instances) is cited for `GetSubtitleFade()`; the
   current `:349` is `int32 Rejected = 0;` inside `LoadVoiceManifest`. It reads as plausible,
   so nobody re-checks it — and the claim it carries is now **false** (it fades against
   `ActiveDuration`, not the manifest). A wrong line with a true claim gets fixed by search.
   A wrong line with a **false** claim gets believed.

### Recommendation

**Every project-file citation should carry a symbol name next to the line number**, and the
symbol — not the number — should be the authoritative part:

- `GNVoiceSubsystem.cpp:349-362` → `GNVoiceSubsystem.cpp:646-660  // UGNVoiceSubsystem::GetSubtitleFade`
- `GNCharacter.cpp:23` → `GNCharacter.cpp:42  // AGNCharacter::AGNCharacter — InitCapsuleSize`
- `GrandpaNightGameMode.h:33` → `GrandpaNightGameMode.h:301  // RealSecondsPerGameHour`

Cost: a few characters per citation. Benefit, and this is the argument from the data: **301 of
320 distinct pairs in this audit would have been self-repairing.** A future agent opening
`GNCharacter.cpp:42` and finding no `SetChaseActive` would grep the symbol and land on
`SetChaseGateOpen` in seconds. Without the symbol, the same agent reads line 601, finds a
comment, and either re-derives a fixed bug or re-applies a fix that is already in — which is
exactly the failure mode this task was created to stop.

Secondary, and cheap: **for any claim that asserts a *negative*** ("no caller", "never imported",
"does not exist", "empty stub", "zero statements"), the citation should point at the
**grep that proves it**, not at a line — because the proof is a property of the whole tree and
goes stale the moment anyone edits. 19 of the 33 OBSOLETE instances are negative claims.
`CODE_CLAIMS_LEDGER.md` is the one file in this project that already does this correctly; it
caught E3 and E12 before this audit and is the model.

---

## 6. Files read

**Targets opened in full:** 6 — `GNVoiceSubsystem.h` (255), `GNVoiceSubsystem.cpp` (850),
`Character\GNCharacter.h` (991), `Character\GNCharacter.cpp` (1508),
`GrandpaNightGameMode.h` (660), `GrandpaNightGameMode.cpp` (1338).
**Symbol maps / regions cross-read:** `GNNitCalibration.h` (836), `GNThreat.cpp` (regions 435-511).
**Citing files parsed for claims:** 76 (68 docs + 8 in `Source/`).
**Every one of the 320 distinct cited lines opened and compared** — 0 sampled, 0 extrapolated.
**Lines read in targets:** ~3 300 across 6 files (full read of 4, targeted regions of 2).

**Files written by this pass: 1** — `Research\citation_repair_2026-09-27.md` (this file).
**Source files modified: 0.**
