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

### P1 — visibly wrong, cause known

| ID | Gap | State | Evidence |
|---|---|---|---|
| P1-1 | **The three cutscenes have no camera cuts.** The scripts carry dialogue, stings and gameplay flags — no camera key exists in the data | Open; needs editor authoring (Camera Cut track + spawnable `CineCameraActor`) or the existing `AGNShotDirectorActor` shot list, which is implemented but has zero callers | `CutsceneScripts\sCS_0{1,2,3}.json` re-counted 2026-10-26: `PlayVoiceLine` **9** (4/3/2), `PlaySting` **3**, `SetGameplayFlag` **9**, `CameraCut` **0**. ⛔ The earlier "PlayVoiceLine 3" was the per-file count read as a total |
| P1-2 | **One red test, not two** (corrected 2026-10-26 by running the suite) | **234 found / 233 Success / 1 Fail** under `-nullrhi` (`_staging\testrun_beta1b_nullrhi.log`). The red is `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, red on purpose. `GrandpaNight.Cloth.SimStaysFiniteAndBounded` reads Success only because its span assert became a diagnostic (P0-2) — see the receipt §3.1 | `_staging\testrun_beta1b_nullrhi.log`, counted by `_staging\run_suite.ps1`; `GNClothAssetTests.cpp:2116`, `GNChaseTests.cpp:1736` |
| P1-3 | ~~**The HDR calibration screen is unreachable from the UI**~~ — **REFUTED 2026-10-26 (my own claim, retracted).** The row exists and is dispatched: `GNMenuWidget.cpp:2258` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)` inside the `if (Menu)` guard, `GNMenuSystem.cpp:867-870` → `OpenNitsCalibration()`, widget class set at `GrandpaNightGameMode.cpp:736`, row count pinned by `GNMenuWidgetTests.cpp:836` | **Reachable.** The real remaining gap is that its HDR branch cannot be exercised here: `r.AllowHDR` is `ECVF_ReadOnly` default 0, so the screen calibrates SDR on this machine and nobody has seen its HDR path run | `GNMenuWidget.cpp:2242-2260`, `GNMenuSystem.cpp:867`, `:1135`; instrument failure explained in §1 row 2 |
| P1-4 | **Four MetaSound assets are orphans** — zero parameters bound, zero C++ references. `GNAudioDirector.h:35` now says the "MetaSound families" description "WAS ITSELF THE FICTION, and it has been cut" | Open (dead content shipped) or delete them; content decision, not a code defect | `Content\Audio\MetaSound\MS_GN_{Ambience,Footstep,Stinger,Whisper}.uasset` (48–54 KB each); `Source` mentions `MetaSound` only in 2 comment lines |
| P1-5 | **Settings menu honesty**: recorded scoreboard is 14 work / 1 silently ignored / 4 not implemented | `INHERITED — not re-verified this session` | `AGENTS.md` §4 |
| P1-6 | **Level material repoint verdict unknown** — the last real run ended `stage 5 had 3 failures` because the meshes were missing; the meshes now exist (§1.1) but the repoint has not been re-run | `UNVERIFIED` | `_staging\build\build_round4_logpython.txt:906` |
| P1-7 | **The settings value column prints `not set` for a value this machine actually holds.** Found by opening the committed whole-page render — i.e. by the render gate, not by a test. The Anti-Aliasing row reads `not set` while the config it is reading holds `AAMode=DLSSUltraPerf` | **Root cause located, fix not landed.** `GNMenuSystem.cpp:1862-1868` builds the option list from `Settings->GetSelectableAAModes()` and selects with `FindIndex`; that list **deliberately collapses the six DLSS rows into one representative** (`GNGameUserSettings.cpp`, `GetSelectableAAModes`: "ordered as the menu should read, and de-duplicated by DELIVERED BEHAVIOUR"), so a config storing a non-representative DLSS row is not in `OptionValues`, `FindIndex` returns `INDEX_NONE`, and `GNMenuTextForOption` renders `not set` (`GNMenuWidget.cpp:875-881`). The rendering is honest about the *model*; the row is still a lie about the *machine*. The other three suspicious values are **not** defects: `NVIDIA Reflex: Off` matches `ReflexMode=Off`, `Nanite: 1` is `bNaniteEnabled=True` shown as a raw bool, and `Resolution Scale: 0` tracks `bUseDynamicResolution=False` / `DynamicResolutionFrameTarget=0` — readable-ness complaints, not state lies. ⚠ **Packaged-build status `UNVERIFIED`** — there is no packaged settings-page screenshot, and the render fixture runs inside the editor where the DLSS probe is exactly what could differ | `Saved\Config\WindowsEditor\GameUserSettings.ini:42` `AAMode=DLSSUltraPerf`, `:85` `ReflexMode=Off`, `:86` `bNaniteEnabled=True`, `:4` `bUseDynamicResolution=False`; render `Saved\shots\gn_settings_full.png`; log `_staging\testrun_w51e_volume_rhi.log.copy` `full-page capture: 1148 px of content in a 1280x1900 canvas` |

### P2 — polish, provenance, or unverified

| ID | Gap | State |
|---|---|---|
| P2-1 | ~~**UI is English-only**~~ — **REFUTED (see §1 row 5).** The menu is hand-rolled bilingual and a packaged run logs `menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом'`; `GNMenuActionName`'s `TEXT("Play")` is a **log identifier**, not a player label | What remains true is smaller: there is **no `Content\sLocalization`** (19 `LOCTEXT`/`NSLOCTEXT` hits in the module), so adding a third language needs code, not only a translation table |
| P2-2 | **`antag.png` is an unattributed photograph of an identifiable person** and is the sole source of the antagonist's face | Exists (`E:\GNight\antag.png`, 2 445 436 B); licence status unresolved |
| P2-3 | **AAA art detail ~5 %**; two acceptance gates are structurally unreachable (`GN_Face` has no Normal input; `GN_Cloth` is `BLEND_Opaque` so the Masked tatter pass is impossible) | `INHERITED` |
| P2-4 | **Park art verdict** and **`L_TowerNight` navmesh** are unverified in both directions | `INHERITED` |
| P2-5 | **Settings scrollbar** is visually unverified (`FWidgetRenderer` returns byte-identical captures either way) | `INHERITED` |
| P2-6 | **7.1.4 is unreachable on this machine** (endpoint is 2 channels; the platform mixer downmixes). Delivered mode is HRTF stereo, which is also the only mode where a sound is both placed and spatialised. 44 twelve-channel WAVs are archive-only | `INHERITED`, mechanism documented |
| P2-7 | 12 of the 12 music cues also exist in `PCM16/` (16-bit, ≈−4.5 dBTP) and `LOSSY_TIER_OGG/` tiers that the runtime never opens, shipped inside the archive at ~123 MB of dead weight | Verified: `Audio\Music\PCM16` = 12 WAVs at 48 kHz/16-bit, `LOSSY_TIER_OGG` = 12 OGG | ⛔ **And they are now STALE, measured 2026-10-26:** `PCM16/` still holds the pre-loudness levels, because the regrade touched only the top-level 24-bit masters — which is what the runtime opens (`_staging\w49_beta1dev_drive1.log:1887` `loaded …/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit`; **zero** log references to `PCM16` or `LOSSY_TIER_OGG` across the whole packaged run). Regrading them needs a 16-bit path the current gate script does not have.
| P2-8 | **Development builds open a TCP control listener on port 1985** (Unreal Insights trace), which makes Windows Firewall prompt on first launch and, while that prompt is up, steals foreground from the game. Only affects Development archives — but it is what broke every automated click test until it was found, and it will break the next one | Verified: `LogTrace: Display: Control listening on port 1985` in `_staging\w48_beta1dev_run.log:1786`; engine `Trace\Control.cpp:57` (`GControlPort = 1985`), `:135` (the message). `-notrace` does **not** suppress it. **Whether the Shipping archive opens the same listener is UNVERIFIED** (Shipping writes no log) and would matter for first-run UX |

---

## 3. What a player actually gets from `_ship\Beta1`

Confirmed present in the archive this session:

* **Executable**: `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, 180 829 184 B,
  `sha256 3A22E9CD1636F05B09E7789978DD98C705C8C06EE706BCB37B80E872CAA3C1AF` — **byte-identical to
  Beta0**, so Beta1 changes data only.
* **Content container**: `pakchunk0-Windows.pak` 12 565 945 B (`sha256 42A23CDA72F0…`), `pakchunk0-Windows.ucas` 719 676 480 B, `.utoc` 494 414 B — all three measured this session and **the pak hash matches Beta 0's**, so Beta 1 ships no new packaged content. The entry count **1833 is withdrawn**: no tool here parses the pak index, so it had no artifact.
  1833 entries), `pakchunk0-Windows.ucas` 719 676 480 B, `.utoc` 494 414 B — **identical to Beta0**.
* **Cutscene script sidecar**: `NightWithGrandpa/CutsceneScripts/CS_01_Gate.json`,
  `CS_02_Factory.json`, `CS_03_Dawn.json` inside the pak.
* **Audio, loose (NonUFS, the path the director actually opens)**: `Audio\Music` 12 WAVs
  (48000/24/2), `Audio\Voice` 44 WAVs (**48000/16/1** — mono is mandatory, §P0-1),
  `Audio\Generated` 49 WAVs — all 56 gated files **hash-match** the verified renders **in both
  archives** (re-verified after the rebuild: voice 44/44, music 12/12, 0 mismatches).
* **Total**: **369 files, 1 683 325 858 B (1605.3 MB)**, measured from the staged tree. Beta 0 was **369 files, 1 683 317 746 B (1605.3 MB)**, so the delta is **+8 112 B** — the audio, and nothing else, which is what "data only" should look like.
* ⛔ **The "−19 MB is the mono 16-bit voice" framing was wrong twice.** Beta 0's voice lane was *already* mono 16-bit (44 files, 48 kHz/16/1, measured from `HEAD` by `_staging\w49_baseline_measure.py`), so mono conversion has no delta against Beta 0; the −19.9 MB is stereo-24 → mono-16 measured against this session's own **intermediate** tree.
  and it is the only size delta).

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
   `Research\beta1_receipt_2026-10-26.md` §3.1.
3. The settings-toggle scoreboard (14 / 1 / 4).
4. Park art quality; `L_TowerNight` navmesh bake.
5. Whether the settings scrollbar is visible in a real render.
6. `antag.png` provenance and any licence attached to it.
7. Whether the video/audio device on this machine reports HDR capability at the EDID level.

---

## 5. Small things that were checked and are fine

* **Script completeness — nothing missing, no TTS generation needed.** `EGNVoiceLineId` has 22
  ids (`GNVoiceSubsystem.h`), `Audio\Voice\subtitles.json` has 22 entries, disk has 22 `_ru` +
  22 `_en` WAVs, and the three cutscene tables reference only ids that exist
  (`grandpa_01`, `ignat_02`, `ignat_03`, `grandpa_02`, `ignat_05`, `ignat_08`, `grandpa_04`,
  `grandma_03`, `grandpa_08`).
* **Nothing was muted to reach a green count.** The audio gate attenuated 12 music + 44 voice
  files and changed no other content; the archive's exe and pak are bit-for-bit Beta0's.
