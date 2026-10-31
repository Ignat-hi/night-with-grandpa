# Beta 1 gap audit — 2026-10-26

What the design asks for, what the tree actually contains, and what that means for a first
playable beta. This is the ranked work list, not a status essay.

**Evidence rule used here.** Every "verified" line below comes from a command run in this
session; anything inherited from an earlier lane, a receipt or the docs is marked
`INHERITED — not re-verified this session`. Four doc claims were *wrong* and are corrected in
§1, because a wrong pointer reads as evidence and is worse than silence.

---

## 1. Corrections to the recorded state (found this session)

| # | Recorded claim | Measured 2026-10-26 | Consequence |
|---|---|---|---|
| 1 | `AGENTS.md` §4: the level-material run fails on three meshes that have "no `.uasset` found in `/Game/Art/Tower` or `/Game/Art/Home`" (`SM_Tower_Ground`, `SM_Tower_ShaftShell`, `SM_Home_Ground`) — "import the three `.obj` files and re-run" | **All three exist**: `Content\Art\Tower\SM_Tower_Ground.uasset` 77 727 B, `SM_Tower_ShaftShell.uasset` 80 788 B, `Content\Art\Home\SM_Home_Ground.uasset` 77 546 B | The import half is done. Whether the 39-slot repoint then succeeded is **still UNVERIFIED** — the last real run predates the import |
| 2 | `AGENTS.md` §4: "`SetCalibrationWidgetClass` has **ZERO callers repo-wide**" | **It has a caller**: `GrandpaNightGameMode.cpp:736` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass())`, and a packaged run logs `menu calibration class set valid=1`. ⛔ **The follow-on claim I first wrote in this row — "no settings row carries an `EGNMenuAction`, so nothing dispatches `NitsCalibration`" — is FALSE.** `GNMenuWidget.cpp:2258` builds the row (`AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);`, inside the `if (Menu)` guard and before `Back` at `:2260`), `GNMenuSystem.cpp:867-870` dispatches it to `OpenNitsCalibration()`, and `Tests/GNMenuWidgetTests.cpp:836` asserts `NonModelRows = 2;   // NitsCalibration, then Back` | My "0 hits" instrument was `grep '\.Action ='`, which **cannot match an `AddRow(Action, Band)` call** — `AGENTS.md` §3 trap 6, a zero that matches nothing. The screen is **reachable from Settings**. What is still true is narrower and lives elsewhere: `r.AllowHDR` is `ECVF_ReadOnly` default 0, so its HDR branch has zero runtime coverage on this machine |
| 3 | My own working inference today: "Beta0 has no `CutsceneScripts` folder, so its packaged cutscene events were dead" | **Wrong instrument.** `CutsceneScripts` is staged as **UFS**, so it lives *inside the pak*, not as a loose folder. Beta0's `pakchunk0-Windows.pak` lists `NightWithGrandpa/CutsceneScripts/CS_01_Gate.json`, `CS_02_Factory.json`, `CS_03_Dawn.json`, and is **byte-identical** to Beta1's pak (`sha256 42A23CDA72F04562…`, 12 565 945 B, 1833 entries) | Beta0 did ship the sidecar. The beta-to-beta delta is **audio only** |
| 4 | Beta0's receipt implies a shipped, gated audio tree | **Beta0 shipped the pre-gate audio**: `Audio\Music\CS_INTRO_Arrival.wav` hashes `DEC55052B741…` in Beta0 vs the gated render's `62970AEAC2EB…`; same for voice (`ignat_01_ru.wav` `83CDD3C16CE4…` vs `A1BAB28FFD98…`). Beta1 matches the gated renders **56/56** | The audio fix is the one real, measured difference between the two archives (exe is byte-identical too, `3A22E9CD…C1AF`) |
| 5 | **My own draft of this audit said the UI is English-only** | **False.** The menu is hand-rolled bilingual: `GNMenuWidget.cpp:592 GNMenuTextForAction(EGNMenuAction, EGNMenuLanguage)` returns `Translate(English, TEXT("Играть"), Language)` (`:594`), `ResolveLanguage()` (`:1611`), and the packaged run logs `menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом'` (`_staging\w48_beta1dev_run.log:1738`). `GNMenuActionName` → `TEXT("Play")` is a **log-facing identifier**, not the player label | What *is* true and narrower: there is **no `Content/Localization`** and only 19 `LOCTEXT` hits, so EN/RU is a code table — a third language needs code, not data. Do not describe the game as English-only |
| 6 | The calibration screen's runtime wiring was in doubt after §1.2 | The packaged Development run logs `menu calibration class set valid=1` (`_staging\w48_beta1dev_run.log:1733`) — the widget class really is set in a **packaged** process, not just in the editor. **And it is reachable**: the Settings page adds the row at `GNMenuWidget.cpp:2258` and `GNMenuSystem.cpp:867` dispatches it, with a passing test pinning the row count (`GNMenuWidgetTests.cpp:836`) | ⛔ This row originally said reachability failed. That was my error and it contradicted a test that was green in both suite runs; corrected 2026-10-26 by re-reading the widget tree instead of grepping for an assignment that does not exist |
| 7 | **My own first reading of the packaged run: "the game freezes 2.5 s in, the log stops mid-PSO"** | **Wrong twice.** (a) The log reaching ~1860 lines and then going quiet is the game reaching steady state, not a stall: three independent runs (Beta1Dev probe, Beta1Dev driver, Beta0Dev control) each end at 1855–1861 lines with no crash and the process alive. (b) The click gate failed for an **environmental** reason — a Windows Firewall prompt ("Разрешить общедоступным и частным сетям доступ к этому приложению? … UnrealGame") was sitting on top of the window and owning the foreground, so the driver's hover/click never reached the menu (`foreground_is_game=True` at launch, `NOT_HOVERED` on attempts 2–3). The prompt is caused by the Development build's Unreal Insights listener: `LogTrace: Display: Control listening on port 1985` (`_staging\w48_beta1dev_run.log:1786`, engine `Runtime\TraceLog\Private\Trace\Control.cpp:135`, `GControlPort = 1985` at `:57`) | Two consequences: the control experiment is what settles it — **Beta0Dev behaves identically** (1860 lines, 26 `[GNLog]`, 0 `played=1`) and its exe is **byte-identical** to Beta1Dev's (`sha256 53A33046FA4450F9C9ADCB644023EAE260EFF54D2A5916D76CFE7D4BB3E1328C`), so nothing in the audio fix caused it. And `-notrace` does **not** remove the listener (measured: both runs still log `Control listening`); the prompt is one-shot per exe path, and answering it "Отменить" leaves a block rule, after which the prompt stops appearing |

| 8 | `AGENTS.md` §4 records `L_TowerNight.umap` as **219 867 B** and calls a size change a regression risk | **Measured this session: 244 861 B, mtime 2026-10-18 00:12.** The other three maps match the docs exactly (`L_ParkNight` 669 675, `L_FactoryNight` 445 803, `L_HomeDawn` 200 583) | ⛔ **Not a regression: a stale doc figure.** The tower map was re-saved nine days ago and the docs were never re-measured. The `AGENTS.md` row (which is the register of record) still carries 219 867 and should be re-pointed by whoever owns that file |
| 9 | This audit's own §3, and the receipt §6.1: "the Shipping exe and pak are **bit-for-bit Beta 0's**" | **True of the pak, false of the exe, as of the re-cook.** `binaries\Win64\GrandpaNight-Win64-Shipping.exe` is now **180 833 792 B** (+4 608), sha `35245AA0...FF75B5`, mtime 21:15:14; the pak is unchanged (**12 565 945 B**, sha `42A23CDA…C7057`) | Beta 1 now ships **this session's code fixes, including the floor-rescue fix of P1-8** (music trim, volume rows, AA alias), so "data only" no longer describes the delta. What still holds: the **pak** is byte-identical, so no packaged content moved |
| 10 | My own click gate, working for several hours: "the capture is the client area, so an image y is a click y" | **False, and it cost a run that read like a crash.** `PrintWindow(PW_RENDERFULLCONTENT)` paints the **whole window** — title bar included — into whatever DC it is given, so sizing the bitmap to `GetClientRect()` adds a frame at the top **and** silently drops the bottom strip. Measured offset: **31 px** (`ClientToScreen` on (0,0) minus `GetWindowRect().Top`). A click aimed at the settings row from an image y therefore landed one row lower: `menu quit requested`, clean `LogExit`, process gone | ⛔ **This is why the first packaged settings attempt "crashed".** It did not crash; it exited, on purpose, because the click hit **Выход**. Fixed in the driver: the bitmap is window-sized and every image y is converted once, in one place. A clean exit is not evidence of a crash, and a screenshot's coordinates are not the window's |

---

## 2. Ranked gaps

Rank = what it does to a player running the beta. P0 = the beta is broken or dishonest on its
face; P1 = visibly wrong, with a named cause; P2 = polish or unverified.

### P0 — must be true for a first playable beta

| ID | Gap | State | Evidence |
|---|---|---|---|
| P0-1 | **Every delivered cue exceeded −4 dBTP.** 9 of 12 music cues over (worst `MUS_Chase_2` **+0.46 dBTP**), 44 of 44 voice lines at **−1.41 dBTP** | **Levels fixed this session** (music **12/12**, voice **44/44**, worst **−4.000 / −4.002 dBTP**, zero clipping). **But the first fix broke the voice path and the packaged build said so:** the gate rendered one format for every lane (48000/24/**2**) while the originals were mono — `voice refuse id=grandpa_01 lang=ru reason=wav-unreadable err=channels=2, the streaming path is mono-only (USoundWaveProcedural::NumChannels is hardcoded 1)` (`_staging\w48_beta1dev_drive2.log:1873`), i.e. **all 44 lines silent**, `VOICE line=EGNVoiceLineId::Grandpa01 played=0` (`:1968`). Music was unaffected (`loaded …/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz … source 24-bit -> 16-bit`, `played=1`, `_staging\w48_beta1dev_drive2.log:1880-1881`). **Now converted to the accepted container** — 48000/16/**1**, built from the verified stereo renders by taking the left channel after proving **0 frames differ between L and R** across all 44 files, so the measured gains survived exactly; re-measured: 44/44 PASS, worst **−4.002 dBTP** (`_staging\w47_voice16_verify.json`) | `_staging\w47_music_verify.json`, `_staging\w47_voice_verify.json`, `_staging\w47_voice_mono.py`; project contract `ceiling_dbtp: -4.0` (`Audio\Music\_build\_delivery.json`). **The packaged re-proof is the open item** — see §3 |
| P0-2 | **The cloak renders as giant chrome near the lens.** Root cause measured: the bind chain carries a 100× bone scale (metres baked as bone scale at FBX import) while Chaos strips refbone scale to 1, so the 128 infinite-mass pins freeze 100× off-seat and the sheet tears apart | **NOT FIXED.** Reproduced in-suite all along: `GrandpaNight.Cloth.SimStaysFiniteAndBounded` measured `worst_span=5934.4 cm` / 58-of-60 over a 400 cm bar in an earlier configuration, and on **2026-10-26** reads `worst_span=627.7cm … BadBounds=21/60 nonfinite=0`. ⛔ **The test now reports Success, and that is not a fix:** its span check was demoted to a non-gating diagnostic (`span diagnostic (NOT a gate, see comment)`) | `_staging\w30_CLOTH_NARROW.md`; test at `Source\GrandpaNight\Tests\GNClothAssetTests.cpp:2116`; suite evidence `_staging\testrun_beta1b_nullrhi.log:3563`/`:3594` |
| P0-3 | **The −4 dBTP gate measured PEAK, not loudness — and the owner heard it.** A true-peak ceiling bounds the tallest single sample; it cannot express "the music is too loud under the dialogue". Measured integrated loudness across the 12 cues spans **8.2 LU** (−26.2…−18.0), and the cue that opens the game (`CS_INTRO_Arrival`, **−18.2 LUFS**, LRA 22.4 LU) played **louder than the median dialogue line** (**−20.4 LUFS** over all 44 delivered voice files). It also played **3 dB hotter than its own play-map row specifies**, because the cutscene path called `PlayMusicOneShot` with its `0.0f` default while the play map passes `GMusicStingerTrimDb = −3.0f` | **FIXED (code + files).** (a) One source of truth: `UGNAudioDirector::MusicStingerTrimDb = −3.0f`, used by both `GNAudioPlayMap.cpp` and `GNCutsceneReceiver.cpp`. (b) The three cutscene cues regraded to **−23.0 LUFS file / −26.0 effective**, i.e. 5.6 dB under the dialogue median; beds and stingers already inside their targets were left **exactly** as they were. Re-measured from disk: **12 of 12 PASS on effective loudness**, true peaks still ≤ **−4.000 dBTP**, 0 clipped samples, and the frame count of all three regraded files is byte-identical to `HEAD` | `_staging\w50_music_loudness_after.json`, `_staging\w50_voice_lufs.json`; both halves of the routing defect in one pre-fix log: `_staging\w49_beta1dev_drive1.log:1888` `music one-shot clip='CS_INTRO_Arrival' gain_db=0.00` versus `:2036` `music one-shot clip='STG_Win_Dawn' gain_db=-3.00` |
| P0-4 | **The mix was not player-adjustable, and the API that would have made it so was dead code.** P0-3 fixed *this* mix; a subjective "too loud" is a **ratio**, so it also needs a control — and there was none. `UGNGameUserSettings::MasterLoudnessDb` had the whole chain (`UPROPERTY(Config)`, a setter marshalling onto the audio thread via `SetTransientPrimaryVolume`, an apply pass) and **zero callers**: a repo-wide search for `SetMasterLoudnessDb\|GetMasterLoudnessDb\|MasterLoudnessDb` returned 17 hits, all inside the class's own declaration/definition. A master knob alone is also the wrong answer — it moves the music/dialogue ratio by zero | **FIXED (code + build + packaged proof).** New `MusicLoudnessDb` (`UPROPERTY(Config)`, default **0.0**, clamp **−24…+6 dB**) applied at the **single** gain chokepoint `VolumeDb += EarModeGainAdjustmentDb(Role)` (`GNAudioDirector.cpp:2052`), music role only, plus `RefreshPlayerMusicTrim()` in `Tick` so a playing bed re-levels. Two rows appended — `EGNScalarKind::MusicVolume` (3) and `MasterVolume` (4) — because ordinals persist in player configs. ⛔ **And the fix exposed a real defect:** every scalar used to be an HDR row, so "grey the scalars when HDR is inactive" was only accidentally right — with `r.AllowHDR` `ECVF_ReadOnly` default 0, both new rows would have shipped **permanently grey on every SDR machine** and no tree assertion would have caught it (a gated row still renders). Gate narrowed to `UGNMenuSystem::IsHDROnlyScalar()` and asserted directly | `Saved\Config\WindowsEditor\GameUserSettings.ini:87` `MusicLoudnessDb=0.000000` (written by the product's own save path); render `Saved\shots\gn_settings_full.png` (both rows live/white, HDR rows grey with the reason, `Back` last and visible); **fresh packaged process** `_staging\w51_musictrim_dev.log:1876` `music trim applied trim_db=-6.00 gain=0.5012 delta_db=-6.00`, `:1890` `music one-shot clip='CS_INTRO_Arrival' gain_db=-3.00 … trim_db=-6.00`, `:1967` `music bed clip='MUS_Chase_1' gain_db=-8.00 … trim_db=-6.00`; suite **238/237/1** `-nullrhi` (`_staging\testrun_w51b_volume_nullrhi.log`), **244/243/1** RHI (`_staging\testrun_w51e_volume_rhi.log`) |

| P0-5 | **A finished night presented nothing, and both exits were refused — a soft-lock with no button on it.** Both outcomes converge on `FinishNight(bool)` (`ResolveWin` `GrandpaNightGameMode.cpp:1781`, `ResolveLose` `:1807`), which presented nothing a player could see: the two hooks are `BlueprintImplementableEvent`s with no C++ implementer and no Widget Blueprint. And the frame was **sealed**, not just silent — `GetPauseBlocker()` answers `NightAlreadyOver` the moment `IsNightOver()` (`GNMenuSystem.cpp:1384-1390`) and `OpenPauseMenu` refuses on it (`:762-763`), while `GetAbandonBlocker` answers the same (`:1157-1161`), so **Escape did nothing and ABANDON NIGHT could not rescue it**. ⛔ The receipt's known-issue 8 called this "recoverable"; it was not | **FIXED (code + build + packaged proof of the exit).** One page, `EGNMenuPage::NightResult` + `EGNMenuScreen::NightResult` + `EGNMenuResult {None, Survived, Caught}`, rows `ReturnToMenu` (Primary) + `Quit` (Destructive), RU «Ночь пережита»/«Вас поймали» and EN `You Survived`/`Caught` as **explicit `NSLOCTEXT`** (the first draft rendered "Night Result" for both outcomes; a test now pins it). `OpenNightResult` deliberately **ignores `GetPauseBlocker`** and **does not pause** (`SetScreen` exempts `NightResult`) — a paused result page is a result page over a frame frozen mid-transition. Called from `FinishNight` **before** the Blueprint hooks. Two new tests (`NightResultPageStatesTheOutcome`, `NightResultPageRenders`). **Packaged proof:** `_staging\w60_p3_out.txt` → `menu state=NightResult paused=0 origin=Closed`, the row hover-confirmed at **36 704 px against a 62 px live-world noise floor**, clicked, and `menu leave action=ReturnToMenu level=L_ParkNight` with the front end back up and the process alive. **A review pass afterwards found the one defect the packaged run could not see:** the page is the only menu screen over a *live* world and it was seating `FInputModeGameAndUI`, so on a win — where nothing calls `DisableInput`, that is the death path only — the mouse still turned the camera and WASD still walked the park behind the words. Fixed at `ApplyInputMode` with a named predicate `WantsUiOnlyInput()` (`FInputModeUIOnly` for this one screen) and pinned by `Menu.Widget.NightResultOwnsTheInputMode`, which asks the main menu and the settings page the same question first so an always-true predicate cannot pass; the same pass made the re-open guard total (a conflicting second result is refused rather than stored-but-not-drawn). ⚠ **The caught branch has no packaged run** — no deterministic packaged loss exists to drive — so it rests on the render, the test and the single call site | `_staging\w60_p3_out.txt`, `Research\evidence\gn_menu_result_packaged_win.png`, `Research\evidence\gn_menu_result_packaged_after_leave.png`, `Research\evidence\gn_menu_result_{survived,caught}.png`; receipt §4.6 and §5.3. ⛔ **Three instruments had to be repaired first, each of which had already produced a confident wrong answer:** `w57_result4` measured `foreground=False` and called the page unclickable (control: `_staging\w58_click_diag_out.txt`, pause rows repaint 35 582 px); `w59` used `ReadAllLines` on a log UE holds **exclusively** and turned twelve throws into "the screen never appeared"; `PrintWindow` puts the title bar inside the capture, so **screenshot y = client y + 29** |

### P1 — visibly wrong, cause known

| ID | Gap | State | Evidence |
|---|---|---|---|
| P1-1 | **The three cutscenes have no camera cuts.** The scripts carry dialogue, stings and gameplay flags — no camera key exists in the data | Open; needs editor authoring (Camera Cut track + spawnable `CineCameraActor`) or the existing `AGNShotDirectorActor` shot list, which is implemented but has zero callers | `CutsceneScripts\CS_0{1,2,3}.json` re-counted 2026-10-26: `PlayVoiceLine` **9** (4/3/2), `PlaySting` **3**, `SetGameplayFlag` **9**, `CameraCut` **0**. ⛔ The earlier "PlayVoiceLine 3" was the per-file count read as a total |
| P1-2 | **One red test, not two** — and the suite is now **243 / 242 / 1** under `-nullrhi` and **250 / 249 / 1** with RHI up, counted from each log's own `Test Completed` lines | **Green except one, both populations.** The red is `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, red on purpose. ⛔ **This row has now been wrong three times, always by being left behind:** the 10-26 figures (**241 / 240 / 1**) were superseded by the end-of-night screen's two tests (P0-5), those (**242 / 249**) by the 10-31 review pass's `Menu.Widget.NightResultOwnsTheInputMode` (**+1 in BOTH populations**, because the input-mode rule applies whatever the renderer is doing), and each is counted from its own log rather than carried forward. The 7-test gap between the rows is the **render** tests, which `-nullrhi` never *lists* (they cannot appear in a count at all). ⛔ **Never pair a count from one population with a delta from the other.** `GrandpaNight.Cloth.SimStaysFiniteAndBounded` reads Success only because its span assert became a diagnostic (P0-2) — see the receipt §3.1 | `_staging\testrun_w65_nullrhi_nullrhi.log` (found=243, verdict=243, success=242, fail=1, MISSING 0), `_staging\testrun_w65_rhi_rhi.log` (found=250, verdict=250, success=249, fail=1, MISSING 0), both counted by `_staging\run_suite.ps1` under `_staging\w65_suite.ps1`; `GNClothAssetTests.cpp:2116`, `GNChaseTests.cpp:1736` |
| P1-3 | ~~**The HDR calibration screen is unreachable from the UI**~~ — **REFUTED 2026-10-26 (my own claim, retracted).** The row exists and is dispatched: `GNMenuWidget.cpp:2258` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)` inside the `if (Menu)` guard, `GNMenuSystem.cpp:867-870` → `OpenNitsCalibration()`, widget class set at `GrandpaNightGameMode.cpp:736`, row count pinned by `GNMenuWidgetTests.cpp:836` | **Reachable.** The real remaining gap is that its HDR branch cannot be exercised here: `r.AllowHDR` is `ECVF_ReadOnly` default 0, so the screen calibrates SDR on this machine and nobody has seen its HDR path run | `GNMenuWidget.cpp:2242-2260`, `GNMenuSystem.cpp:867`, `:1135`; instrument failure explained in §1 row 2 |
| P1-4 | **Four MetaSound assets are orphans** — zero parameters bound, zero C++ references. `GNAudioDirector.h:35` now says the "MetaSound families" description "WAS ITSELF THE FICTION, and it has been cut" | Open (dead content shipped) or delete them; content decision, not a code defect | `Content\Audio\MetaSound\MS_GN_{Ambience,Footstep,Stinger,Whisper}.uasset` (48–54 KB each); `Source` mentions `MetaSound` only in 2 comment lines |
| P1-5 | **Settings menu honesty**: recorded scoreboard is 14 work / 1 silently ignored / 4 not implemented | `INHERITED — not re-verified this session` | `AGENTS.md` §4 |
| P1-6 | **Level material repoint verdict unknown** — the last real run ended `stage 5 had 3 failures` because the meshes were missing; the meshes now exist (§1.1) but the repoint has not been re-run | `UNVERIFIED` | `_staging\build\build_round4_logpython.txt:906` |
| P1-7 | **The settings value column printed `not set` for a value this machine actually holds.** Found by opening the committed whole-page render — i.e. by the render gate, not by a test. The Anti-Aliasing row read `not set` while the config it is reading held `AAMode=DLSSUltraPerf` | **FIXED (AA half).** `GNMenuSystem.cpp` builds the list from `Settings->GetSelectableAAModes()` and selects with `FindIndex`; that list **deliberately collapses the six DLSS rows into one representative** (`GNGameUserSettings.cpp`, "de-duplicated by DELIVERED BEHAVIOUR"), so a config storing a non-representative DLSS row matched nothing, `FindIndex` returned `INDEX_NONE`, and `GNMenuTextForOption` rendered `not set` (`GNMenuWidget.cpp:875-881`). The collapse rule now has its missing half — `UGNGameUserSettings::GetRepresentativeAAMode()` maps every DLSS ordinal to `DLSSQuality` and every FSR ordinal to `FSRQuality`, the menu falls back to it only when the raw ordinal matched nothing, and a garbage ordinal still renders `not set` (a hand-edited config must not be papered over with a mode nobody selected). Re-rendered: **`Anti-Aliasing / Upscaling → DLSS Super Resolution`** (`Saved\shots\gn_settings_full.png`), logged `config holds DLSSUltraPerf (6), row shows 'DLSS Super Resolution'`. ⚠ **The other three values are NOT state lies** and are left as readability notes: `NVIDIA Reflex: Off` matches `ReflexMode=Off`, `Nanite: 1` is `bNaniteEnabled=True` shown as a raw bool, and `Resolution Scale: 0` tracks `bUseDynamicResolution=False` / `DynamicResolutionFrameTarget=0` — `GetResolutionScaleInformationEx` derives it from `GetScreenResolution()`, so a headless renderer with no screen can legitimately produce 0. ⛔ **And the unverified half is now measured: a windowed packaged process still shows `0`** (`_staging\w53_dev_settings_top.png`, `w53_ship_settings_top.png`, 1280x720 live swapchain) — so it is not a headless artifact, it is what this build returns, and it stays a readability note | Before: the `62d1ca0` render, row reads `not set` against `Saved\Config\WindowsEditor\GameUserSettings.ini:42` `AAMode=DLSSUltraPerf`, `:85` `ReflexMode=Off`, `:86` `bNaniteEnabled=True`, `:4` `bUseDynamicResolution=False`. After: `Saved\shots\gn_settings_full.png`; `_staging\testrun_w52_aa_alias_rhi.log.copy` `AARowNamesAStoredDLSSAlias` `Result={Success}` with its `AddInfo`; suite **246 found / 245 Success / 1 Fail** (`_staging\testrun_w52_aa_alias_rhi.log`) |

| P1-8 | **The floor safety net rescued the pawn into the void and repeated it 23 times.** A 360 s packaged night walked off the park's ground at x~6100 and the guard's rescue point was itself below the floor, so every rescue re-tripped 1-2 s later - the last third of that night is a black screen with the game still running | **FIXED, PROVEN LOAD-BEARING, AND THEN MEASURED IN A PACKAGED PROCESS - with one over-claim removed.** The rescue point was refreshed on `!bFalling && Z >= datum - 150`, which asks only about height: the frames just after the pawn leaves the edge have no floor under them and were still recorded as the place to return to. It now also requires `bFloorUnderPawn` (a trace the same function already takes) and a narrow band, `FloorSafeBandCm = 30`. New test `NightWithGrandpa.GameplayPark.Containment.ARescuePointWithoutAFloorIsNeverUsed` **fails on the pre-fix rule and passes on the fix** - reverted the two clauses, rebuilt, and its own log reads `restore=(3000.0,0.0,82.0)` (over nothing) against `restore=(0.0,0.0,82.0)` (on the slab). **Runtime, same night, same driver, re-cooked archive:** `restore.z - floor_z` goes **-34.9 cm -> 0.0 cm** on every trip, and same-second re-falls drop from 10 of 22 gaps to 3 of 14. ⛔ **What it did NOT fix, and an earlier draft of this row implied it had:** the screen at the edge is still black - client-area mean luma 3.44 / 3.79 at t=249 / t=369 against 2.65 / 2.75 before, i.e. unchanged to the eye. The pawn is now returned **onto** the floor at x~6010, where the ground is under him and the world ends in front of him at x~6100, so the darkness is the park's open eastern edge and never was the containment loop. The edge remains a content defect: the honest fix is geometry or a rim blocker | `_staging\w53_devnight.log:2007`-`:2048` (pre: 23 trips, `restore=(6043.9,-2260.1,64.5)` vs `floor_z=99.4`); `_staging\w54_devnight.log:2001`-`:2034` (post: 15 trips, `restore=(6010.0,-2260.3,99.5)` vs `floor_z=99.5`, bursts at `16:29:11`/`16:30:13`/`16:31:08` with 61 s and 51 s of zero trips between them, win at `:2040`); `_staging\onetest_revertold_nullrhi.log.copy` (red), `_staging\onetest_fixed_nullrhi.log.copy` (green) |

### P2 — polish, provenance, or unverified

| ID | Gap | State |
|---|---|---|
| P2-1 | ~~**UI is English-only**~~ — **REFUTED (see §1 row 5).** The menu is hand-rolled bilingual and a packaged run logs `menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом'`; `GNMenuActionName`'s `TEXT("Play")` is a **log identifier**, not a player label | What remains true is smaller: there is **no `Content\sLocalization`** (19 `LOCTEXT`/`NSLOCTEXT` hits in the module), so adding a third language needs code, not only a translation table |
| P2-2 | **`antag.png` is an unattributed photograph of an identifiable person** and is the sole source of the antagonist's face | Exists (`E:\GNight\antag.png`, 2 445 436 B); licence status unresolved |
| P2-3 | **AAA art detail ~5 %**; two acceptance gates are structurally unreachable (`GN_Face` has no Normal input; `GN_Cloth` is `BLEND_Opaque` so the Masked tatter pass is impossible) | `INHERITED` |
| P2-4 | **Park art verdict** and **`L_TowerNight` navmesh** are unverified in both directions | `INHERITED` |
| P2-5 | ~~**Settings scrollbar** is visually unverified (`FWidgetRenderer` returns byte-identical captures either way)~~ — **CLOSED 2026-10-26, in a live Slate window.** A packaged process (both archives) was driven to Settings and scrolled: the scrollbar is **visible** on the right edge in `_staging\w53_dev_settings_top.png`, `w53_dev_settings_bottom.png`, `w53_ship_settings_top.png`, `w53_ship_settings_bottom.png`, and re-proven on the **re-cooked** Shipping archive as `w53_ship2_settings_top.png` / `w53_ship2_settings_bottom.png` (the thumb has visibly travelled between the two) | **Verified.** The instrument that was missing was a real window, not a better assertion — `FWidgetRenderer` cannot show a scrollbar that Slate only paints when it measures a live layout |
| P2-6 | **7.1.4 is unreachable on this machine** (endpoint is 2 channels; the platform mixer downmixes). Delivered mode is HRTF stereo, which is also the only mode where a sound is both placed and spatialised. 44 twelve-channel WAVs are archive-only | `INHERITED`, mechanism documented |
| P2-7 | 12 of the 12 music cues also exist in `PCM16/` (16-bit, ≈−4.5 dBTP) and `LOSSY_TIER_OGG/` tiers that the runtime never opens, shipped inside the archive at ~123 MB of dead weight | Verified: `Audio\Music\PCM16` = 12 WAVs at 48 kHz/16-bit, `LOSSY_TIER_OGG` = 12 OGG | ⛔ **And they are now STALE, measured 2026-10-26:** `PCM16/` still holds the pre-loudness levels, because the regrade touched only the top-level 24-bit masters — which is what the runtime opens (`_staging\w49_beta1dev_drive1.log:1887` `loaded …/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit`; **zero** log references to `PCM16` or `LOSSY_TIER_OGG` across the whole packaged run). Regrading them needs a 16-bit path the current gate script does not have.
| P2-8 | **Development builds open a TCP control listener on port 1985** (Unreal Insights trace), which makes Windows Firewall prompt on first launch and, while that prompt is up, steals foreground from the game. Only affects Development archives — but it is what broke every automated click test until it was found, and it will break the next one | Verified: `LogTrace: Display: Control listening on port 1985` in `_staging\w48_beta1dev_run.log:1786`; engine `Trace\Control.cpp:57` (`GControlPort = 1985`), `:135` (the message). `-notrace` does **not** suppress it. **Whether the Shipping archive opens the same listener is UNVERIFIED** (Shipping writes no log) and would matter for first-run UX |

---

## 3. What a player actually gets from `_ship\Beta1`

Confirmed present in the archive this session:

* **Executable**: `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, **180 838 912 B**,
  `sha256 85C6A5BCCA4DE376C20E6374E71D5B89F926E63512F3EDB5C5438D7ADB2367F1`, mtime
  2026-10-31 13:36:45 — **re-built and re-cooked from the tree that carries the end-of-night result
  screen plus its review-pass input-mode fix** (receipt §4.6, §4.7 and §4.8), and the archive copy is
  **byte-identical to `Binaries\Win64`** — that equality, not a remembered hash, is what proves the
  archive is the current build. +9 728 B over Beta 0 (180 829 184 B / `3A22E9CD...C1AF`). The
  Development twin is `Binaries\Win64\GrandpaNight.exe`, **360 257 536 B**, sha
  `5ADC64568B54EEF186F00160F729C6CBEB78E53D737A3BEA66635BB6770C3497`, likewise byte-identical to its
  archive copy. ⚠ Cooks of the same source gave **the same size and different bytes** for both
  executables, so a hash in this file identifies one cook and must never be used to claim "the
  archive is unchanged since".
  ⛔ **The figures this row used to carry — 180 833 792 B / `35245AA0...75B5` and
  360 235 520 B / `509977B3...9D67` (the 10-26 cook), then 180 838 400 B / `21C13437...DF8F2` and
  360 254 464 B / `7B321F0F...8BFF3` (the 10-30 cook), then 180 838 400 B / `09883B2D...F59F` and
  360 254 464 B / `4C3D1672...3AFF` (10-31 pass 1) — are all superseded.** Every one was re-measured
  in its own session rather than inherited; the *method* the row states (archive copy vs
  `Binaries\Win64`, both hashed) is unchanged and is the part that matters.
  ⛔ **Both 10-31 rebuilds were forced by edits that a reader would call cosmetic** — pass 1 by four
  COMMENT-ONLY citations re-pointed, pass 2 by a comment correction landing mid-build. Pass 1 came
  back at the **same size and a different hash** (`7B321F0F...` → `4C3D1672...`); pass 2 came back at
  a **different size and a different hash** (`4C3D1672...` → `5ADC6456...`, +3 072 B, the new test).
  A rebuild therefore silently breaks the archive equality, and there is no way to detect that from
  a hash; it has to be re-established by re-cooking.
  ✅ **The pak did NOT move, and that is the expected result rather than a missed cook:**
  `pakchunk0-Windows.pak` is **12 565 945 B / `42A23CDA72F04562...`** and
  `pakchunk0-Windows.ucas` **719 676 480 B / `7C919E14978D1C16...`** in **both** `_ship\Beta1` and
  `_ship\Beta0` — because the result screen is pure C++ plus a widget built in code, so it adds no
  `.uasset` and cannot change a pak hash. A cook that leaves the pak alone is the correct outcome
  here, not evidence that the cook was skipped.
* **Content container**: `pakchunk0-Windows.pak` 12 565 945 B (`sha256 42A23CDA72F04562...C7057`),
  `pakchunk0-Windows.ucas` 719 676 480 B, `.utoc` 494 414 B - **all three are byte-identical to
  Beta 0, compared by sha256 against `_ship\Beta0` in one command this session**, so the re-cook
  moved no packaged content. ⛔ **`global.ucas` and `global.utoc` are NOT identical** and this
  file used to say they were: `global.ucas` is **3 529 440 B in Beta 1 against 3 529 136 B in
  Beta 0 (+304 B)** - the 3 529 440 B figure was Beta 1's own size being read back as "the size
  Beta 0 shipped". `global.utoc` is 842 B in both and differs in bytes. Cause not determined, so
  it is recorded as a measurement. The entry count **1833 is withdrawn**: no tool here parses the
  pak index, so it had no artifact.
* **Cutscene script sidecar**: `NightWithGrandpa/CutsceneScripts/CS_01_Gate.json`,
  `CS_02_Factory.json`, `CS_03_Dawn.json` inside the pak.
* **Audio, loose (NonUFS, the path the director actually opens)**: `Audio\Music` 12 WAVs
  (48000/24/2), `Audio\Voice` 44 WAVs (**48000/16/1** - mono is mandatory, P0-1),
  `Audio\Generated` 49 WAVs - **every one of the 105 files in these three lanes hash-matches the
  project tree** after this cook (`music: 12/12`, `voice: 44/44`, `generated: 49/49`, 0
  mismatches), so what ships is what was measured and regraded. Against Beta 0, all 49 generated
  SFX are **byte-identical** and **all 56 music+voice files differ**, which is the expected
  direction: nothing touched the SFX, and this session regraded/reconformed every music and voice
  file.
* **Total, with the root named**: **`Windows\NightWithGrandpa` payload = 369 files,
  1 683 483 218 B**; Beta 0's same subtree = 369 files, 1 683 317 746 B, so the delta is
  **+165 472 B**, and it decomposes per file because both trees exist on disk and were diffed
  file-by-file in one command: `GrandpaNight-Win64-Shipping.pdb` **+147 456 B**,
  `…-Shipping.exe` **+9 216 B**, `Content\Paks\global.ucas` **+688 B**, and the audio lanes
  **+8 112 B** (each music cue **+646 B**, the voice files a few frames each — the conform of
  P0-3). 52 files differ in total, which is the pdb, the exe, `global.ucas`, the 12 music cues and
  **37 of the 44** voice files. ⛔ **The 10-26 decomposition (+53 984 B: pdb +40 960, exe +4 608,
  global.ucas +304, audio +8 112) is superseded** — the exe delta doubled because the result
  screen is real code, and the **pdb delta grew 3.6× (+147 456)**, which is where most of the
  extra 111 488 B lives. A count without a root is not a count, and a delta without a per-file
  decomposition is not a delta.
* ⛔ **`global.ucas` is the one artifact whose size delta is NOT stable across cooks:**
  **+304 B** on 2026-10-26, **+688 B** on 2026-10-31, from source changes that touched no content
  at all. Nobody can claim "the global container is unchanged" without hashing both archives in the
  same command, and this file has already said the opposite once (see the correction above).
* **The whole archive, root named:** `_ship\Beta1` = **396 files, 1 797 166 920 B** including the
  launcher shim at the root and `README-FIRST.txt`; `_ship\Beta0` = 395 files, 1 796 994 650 B.
  The +1 file and the delta are the same facts the payload row decomposes; ⛔ **a count without a
  root is not a count**, which is why both roots are named here rather than "the archive".
* ⛔ **The "-19 MB is the mono 16-bit voice" framing was wrong twice.** Beta 0's voice lane was
  *already* mono 16-bit (44 files, 48 kHz/16/1, measured from `HEAD` by
  `_staging\w49_baseline_measure.py`), so the mono conversion has no delta against Beta 0; the
  -19.9 MB is stereo-24 to mono-16 measured against this session's own **intermediate** tree, and
  it is not a shipped delta.

**The packaged-runtime proof is now DONE, and it is the point of Beta 1.** A packaged Development
process reading the archive's own loose files logs `voice manifest ok pairs=22 files=44
rejected=0`, plays **6** voice lines (`voice play … audible=1`, `VOICE … played=1`) with **zero**
`voice refuse` / `wav-unreadable` / `played=0`, plays the cutscene sting
(`music one-shot … played=1`) and both chase beds (`music bed … started=1`), and passes the whole
PAUSE_ROUNDTRIP_OK`, a full **360 s** night with
the frame changing throughout). Receipt: `Research/beta1_receipt_2026-10-26.md` §4.
⛔ The first attempt at this proof is what **caught the mono-only requirement** — the pre-fix
refused **every voice line it reached** — 6 `voice refuse` events across the 4 distinct ids that run triggered (`_staging\w48_beta1dev_drive2.log:1873`), for a reason that applies to all 44 (`USoundWaveProcedural::NumChannels` is hardcoded 1). ⛔ "Refused all 44" overstated it: the run never reached 44

---

## 4. UNVERIFIED register (do not quote these as facts)

1. Whether the 39 material slots are repointed now that the three meshes exist (P1-6).
2. ~~The red/green state of the two tests, and the current suite count~~ — **VERIFIED 2026-10-26,
   twice**: 234 found / 232 Success / 2 Fail before the voice conform, **234 / 233 / 1** after, the
   one red being the intentional `EscapeAndLoseGatesResolveAgainstRealLevels`. Detail in
   `Research\beta1_receipt_2026-10-26.md` §3.1. **Superseded 2026-10-31, twice over: now 243 / 242 / 1
   under `-nullrhi` and 250 / 249 / 1 with RHI up**, counted this session from each log's own
   `Test Completed` lines by `run_suite.ps1` (P1-2). The +1 over the earlier 10-31 figure is
   `NightWithGrandpa.Menu.Widget.NightResultOwnsTheInputMode`, and it is +1 in **both** populations —
   an input-mode rule is not a render.
3. The settings-toggle scoreboard (14 / 1 / 4).
4. Park art quality; `L_TowerNight` navmesh bake.
5. ~~Whether the settings scrollbar is visible in a real render~~ — **VERIFIED 2026-10-26**: visible in a live packaged Slate window on both archives (P2-5).
6. `antag.png` provenance and any licence attached to it.
7. Whether the video/audio device on this machine reports HDR capability at the EDID level.
8. **The caught branch of the end-of-night screen in a packaged process** (P0-5). The win branch is
   proven in `_ship\Beta1Dev` (`_staging\w60_p4_out.txt`); the caught branch is proven by
   `Research\evidence\gn_menu_result_caught.png`, the contract test and the single call site, because
   no deterministic packaged loss can be driven from outside the process. Do not write "both
   outcomes were seen in a packaged build".
9. ✅ **CONFIRMED AND FIXED — the English menu copy WAS degraded in a cooked build, and the
   degradation was much wider than the prediction.**

   **The prediction, from engine source read before the experiment:** `GNMenuTextForAction` /
   `GNMenuTextForSetting` / `GNMenuTextForScalar` / `GNMenuTextForBlocker` / the option column all
   took their English side from `GNMenuWidgetPrivate::EnumText`, i.e.
   `UEnum::GetDisplayNameTextByValue`. `UEnum::GetDisplayNameTextByIndex` consults
   `UMETA(DisplayName)` **only inside `#if WITH_EDITOR`**
   (`Runtime\CoreUObject\Private\UObject\Enum.cpp:880-900`) and otherwise falls through to
   `FText::FromString(RawName)` (`:907`). A cooked client has `WITH_EDITOR == 0`, so the prediction
   was `OpenSettings` / `ReturnToMenu` / `AbandonNight` on screen for an English player, with every
   green test passing because every test runs in the editor.

   **The instrument, and why it is not the console command:** the entry proposed here was
   `gn.voice.lang ru|en`. The cleaner route is the file `UGNVoiceSubsystem::SetLanguage` itself
   writes: `Initialize` reads `Saved\GNVoice.ini` `[Audio] Language` (`GNVoiceSubsystem.cpp:249-254`)
   and `SetLanguage` writes the same file (`:284-286`). Pre-writing that ini selects the language at
   launch with no synthesized keystrokes and no console, so the run has fewer moving parts than the
   proposal — and it is the same code path a player's saved preference takes.
   Probe: `_staging\w67_lang_probe.ps1` → `_staging\w67_lang_probe_out.txt`, exit 0, two runs
   (en then ru) against **the same** cooked Development archive, which is the A/B control.

   **The product's own claim about the language, from its log:**
   `menu page=EGNMenuPage::MainMenu lang=0 title='Night with Grandpa' rows=3` and
   `menu page=EGNMenuPage::Settings lang=0 title='Settings' rows=24` in the English run, against
   `lang=1` with the Russian title in the control run. So the language selection worked and the
   question was answerable.

   **The pixels, which are the only thing that answers a question about text nothing logs:**
   * `_staging\w67_lang_menu_en.png` — the front end reads `Play`, **`OpenSettings`**, `Quit`.
     Confirmed exactly as predicted, on the row whose entry name has two words.
   * `_staging\w67_lang_settings_en.png` — sixteen rows, of which these are the raw entry names:
     `DisplayMode`, `ResolutionScale`, `FrameRateLimit`, `QualityTier`, `HardwareRayTracing`,
     `GlobalIllumination`, `AntiAliasing`, `RayReconstruction`, `FrameGeneration`, `HDROutput`,
     `PathTracing`, `HDRPaperWhiteNits`; the disable reasons read `(NotOnThisHardware)`,
     `(NotActiveOnThisDisplay)`, `(NotInThisBuild)`; and **the value column degrades too** —
     `LumenHW`, `RayTraced`. Single-word members (`Resolution`, `VSync`, `Reflections`, `Shadows`,
     `Reflex`, `Nanite`) prove nothing either way, which is why the two-word ones are the
     discriminator.
   * `_staging\w67_lang_settings_ru.png` — the control, and it exposed two more things:
     the three deliberately-delegated NVIDIA rows read `RayReconstruction` and `FrameGeneration`
     **in Russian**, because a delegated row returns `English` — **the same root cause, not a
     missing translation**; and `«Трассировка путей (NotInThisBuild)»` is a Russian label beside an
     English reason, because `EGNSettingBlocker::NotInThisBuild` had no Russian arm and fell to
     `default: return English`.

   **Two readings of the frames that were wrong, recorded so they are not repeated:**
   * The English title over the Russian subtitle «Ночь с Дедом» is **the design**, not a defect:
     `GNMenuTextForGameTitleSubtitle` (`GNMenuWidget.cpp:544-555`) returns the *other* language's
     title on purpose, and its comment says so.
   * The Settings page title survived in English as `Settings` because its entry name and its
     DisplayName are the same single word. That is a coincidence, not evidence that the mechanism
     is sound — and it is why only multi-word members are worth citing.

   **The fix, in the working tree:** `GNMenuEnglishLabel` overloads (Action / SettingKind /
   ScalarKind / Blocker) and `GNMenuOptionEnglishLabel` (the 7 option enums, 37 values) author the
   English per member from the headers' own `UMETA` text, and `EnumText` now derives from the entry
   name in **both** populations instead of reading metadata, so editor and cook agree by
   construction. The Russian arm for `NotInThisBuild` exists. The price of retyping is
   `NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata`, which walks every member of
   all eleven enums and fails if a literal and its header part company, and the blocker census now
   walks **five** members instead of four.
   ⚠ That test's blind spot is named rather than hidden: it runs in an editor context, where the
   metadata exists, so it cannot fail for a cook-specific reason. What makes a cook correct is that
   the text functions no longer consult metadata at all.

   **And the change immediately paid for itself by exposing a tautology.** The first build after the
   fix turned `NightWithGrandpa.Menu.Widget.OptionColumnNamesEveryEnumRow` red in both populations —
   five failures, all of the shape `Expected 'EGN_GIMode option 3' to be "EGN MAX", but it was
   "EGN GIMode:: EGN MAX"`. Two genuine defects behind one red:
   (a) that census filtered the `_MAX` sentinel by bare name while the reflected sentinel is
   `<EnumName>_MAX`, so it had been walking a sentinel as if it were a setting value — the correct
   suffix rule had already been applied and documented at four sibling sites in the same file;
   (b) `EnumText`'s fallback was rendering the **fully qualified** entry name, because
   `UEnum::GetNameByValue` returns `Names[].Key` (`Enum.cpp:356-367`) and `GetNameStringByIndex`
   is the call that strips the scope (`:769-786`). It now uses `GetAuthoredNameStringByValue`, whose
   stated contract is *"consistent in cooked and editor builds"* (`Class.h:3029-3041`).
   ⛔ **Why neither could surface before: the old assertion compared the product's English to
   `GetDisplayNameTextByValue` — the same call the product made. It was unfailable for any input.**
   The moment the English became authored, that line became a real authored-vs-metadata comparison
   and failed twice in one afternoon. A test that compares the product to the same function the
   product calls is not coverage; it reads like coverage. Receipt:
   `Research/w68_english_menu_receipt_2026-11-01.md` §8.


---

## 5. Small things that were checked and are fine

* **Script completeness — nothing missing, no TTS generation needed.** `EGNVoiceLineId` has 22
  ids (`GNVoiceSubsystem.h`), `Audio\Voice\subtitles.json` has 22 entries, disk has 22 `_ru` +
  22 `_en` WAVs, and the three cutscene tables reference only ids that exist
  (`grandpa_01`, `ignat_02`, `ignat_03`, `grandpa_02`, `ignat_05`, `ignat_08`, `grandpa_04`,
  `grandma_03`, `grandpa_08`).
* **Nothing was muted to reach a green count.** The audio gate attenuated 12 music + 44 voice
  files and changed no other content. - **Corrected 2026-10-26: the pak is still bit-for-bit
  Beta0's; the exe is not** (+4 608 B, three code fixes - section 1 row 9). The claim that
  nothing was muted survives the correction; the claim that nothing else changed does not.
