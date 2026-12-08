# W8b — Shipping build + cook/pak/stage/archive + packaged smoke

Status: **COMPLETE — final artifact built, archived and smoke-tested on a frozen tree.**
Lane: W8b release build (single build slot). Date: 2026-12-07, 17:18-20:08 local.

Tree of record: HEAD `b0cb55ecc8d3f10fdeb224076471c386a3904ced` + dirty working tree,
fingerprint `_staging/w8b_tree_before3.txt` (2 061 files under Source/Config/Content/Audio,
mtime+size per file). The gate, the build, the cook and the smoke all ran on that fingerprint;
`w8b_tree_final3.txt` diffs **0** against it, so the archive corresponds to the gated tree.

## 1. Verdict

| Item | Result |
|---|---|
| Lint gate | **PASS**, 0 findings, 60/60 TUs, exit **0** (`_staging/lint/lint_report.txt:4-6`) |
| Shipping build | **Succeeded**, 4 actions, 51.65 s (`_staging/w8b_build3.log:33`) |
| Cook/pak/stage/archive | **BUILD SUCCESSFUL**, exit **0**, 123.04 s (`_staging/w8b_cook.log:1058`, `:1060`) |
| Archive | `E:\GNight\_ship\Roadmap` — exe, pak, IoStore, loose Audio (347 files) |
| Archived exe == built exe | **Yes** — `EF5596A4…4137` both |
| Archived menu music == live | **Yes** — `95ABF9EA…210E` both |
| Four maps in IoStore | **Yes** — `w8b_utoclist_final.txt:3119,3351,3415,3457` |
| Packaged smoke | menu renders; Play -> night (`00:03` -> `00:15`); full night loop proven on attempt 1 |

The earlier attempt-1 archive (exe `A2B10367…9EAC`) is preserved at
`E:\GNight\_ship\Roadmap_attempt1`; it predates `GNLoadingScreen.cpp`'s lint fix and must not ship.

## 2. Preconditions verified

1. W9 DEFEND gate build: `_staging/w9_build_final.log:207` `Result: Succeeded`.
2. W9 gate suite: `_staging/w9_suite_final.log:28-33` found **287**, Success **286**, Fail **1**
   (by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`,
   `:45`), MISSING **0**.
3. RHI suite finished before I took the slot: `_staging/w9_suite_final_rhi.log:54`
   `STATE : COMPLETE-FAILED`, found **294** / **291** Success / **3** Fail (`:43`, `:60-62`).
   Beyond the by-design chase test it carries `Loading.Widget.RendersWithMeasuredContrast` and
   `Menu.Widget.RendersPixels`; both were red in the RHI population BEFORE this lane and were not
   fixed by it.
4. No `UnrealEditor.exe` / `UnrealEditor-Cmd.exe` / UBT process at build start (checked repeatedly,
   `Get-CimInstance Win32_Process`).

## 3. Tree movement during the pass (why there are two archives)

The working tree was NOT frozen when this lane started, despite the brief. Measured:
`GNHudWidget.h` 17:19:08, `GNHudWidget.cpp` 17:20:13, `Tests/GNSubtitleTests.cpp` 17:26:33 — all
AFTER the 17:03 gate build, and the HUD lane then built and re-ran the suite itself
(`_staging/w9_suite_final2.log:28` found 287 / Success 286 / Fail 1, MISSING 0). My first Shipping
build (18:07) included those changes.

Then, while attempt-2's cook ran, further edits landed:
`Config/DefaultEngine.ini` 18:27, `Config/DefaultGame.ini` 18:35, `Config/DefaultScalability.ini`
18:26 (config lane), `Tests/GNNThreatCollisionTests.cpp` 19:05, `GNLoadingScreen.cpp` 19:24.
The last one briefly carried a deliberate lint-gate sabotage probe
(`int32 GNLintGateSabotageProbe()`, a null-pointer write, present at line 63 when I checked at
19:32, and again during the 19:45 build). My in-build lint caught it —
`_staging/w8b_build2.log:9-10` `LINT: FAIL - 1 finding(s) … clang-analyzer-core.NullDereference`
at `GNLoadingScreen.cpp:66:11` — and the build was blocked, which is the gate working as designed.
The probe was removed at ~19:35 and again at 19:49; after 19:49 the tree stayed quiet.

Final sequence: probe absent + no Source/Config/Content/Audio change for 5+ minutes
(19:49-19:55) -> lint `-RefreshDb` PASS at 19:58:45 -> build 20:00 -> cook 20:01-20:04 -> smoke
20:05-20:08, with `Compare-Object` = 0 between the gated fingerprint and the final one.

## 4. Lint gate — and the `@rsp` coupling trap

Final gate run (`_staging/lint/lint_report.txt`): `GeneratedUtc 2026-12-07T14:58:45Z`,
`DbTimestampUtc 14:55:38Z`, `Verdict PASS`, `ExitCode 0`, `Findings 0`, `FilesLinted 60`,
`SourceFiles 60`.

⛔ **Operational defect found in the gate, worth fixing in `lint.ps1`:** the compile database
points at `clang-cl.exe @"…/<TU>.cpp.obj.rsp"`, and those rsp files are SHARED with the MSVC build
of the same target. `UBT -Mode=GenerateClangDatabase` writes them in Clang form
(`/clang:-MD …`, 555 B); the next MSVC build of `GrandpaNightEditor Win64 Development` rewrites
them in MSVC form (`/experimental:log`, `/sourceDependencies`, 1 054 B). A lint run that reuses a
database generated before an MSVC build feeds the MSVC rsp to clang-tidy and gets 0.1 s/TU
failures producing bogus findings (observed: 45 findings, 37 of them
`clang-diagnostic-invalid-constexpr` on `Runtime/Core/Public/UObject/NameTypes.h:377`).
`-RefreshDb` immediately before linting is mandatory; the staleness check (Source mtime vs DB
mtime) does not catch this. Evidence note: that failed attempt's log was overwritten by the
successful rerun of the same wrapper (same log path) — each attempt should get its own log file.
The 45-finding run is therefore transcript-only evidence; the mechanism is reproducible and the
refreshed rsp is on disk at
`Intermediate/Build/Win64/x64/UnrealEditor/Development/GrandpaNight/GNThreat.cpp.obj.rsp`
(555 B, `@"…GrandpaNight.Shared.rsp"`, `/clang:-MD`).

## 5. Shipping build (final)

Command (`_staging/w8b_build3.log:2`):
`E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat GrandpaNight Win64 Shipping
"-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022`

- Launched through `E:\GNight\.buildfix\build-shipping.ps1 -SkipLint` (the wrapper's own lint was
  skipped because the gate had just run standalone on the same fingerprint; `:1` records the
  bypass). The build itself is the same UBT invocation the brief specifies.
- Result: `Result: Succeeded` (`:33`), 4 actions (`:19`), 51.65 s (`:30`):
  `[1/4] Compile GNLoadingScreen.cpp`, `[2/4] Compile Module.GrandpaNight.3.cpp`,
  `[3/4] Link GrandpaNight-Win64-Shipping.exe` (`:25`), `[4/4] WriteMetadata` (`:28`).
- Output: `E:\GNight\Binaries\Win64\GrandpaNight-Win64-Shipping.exe`,
  **190 890 496 B**, mtime 2026-12-07T20:00:00+05:00,
  sha256 `EF5596A4C4E22CFD3F4F4CC7B72E85FFCC5D1B58F894B08DAD61EA4384C84137`.

**V8 proof (this lane's reason to exist).** In the Shipping action list there are **ZERO**
`Tests\` compile actions: the 4 actions above and the adaptive-unity exclusion list
(`:17`) name only the 15 game sources. Contrast the Editor build, which compiles the test TUs
(`_staging/w9_build_final.log:44-65` lists `GNAudioDirectorTests.cpp` … `GNThreatAnimHysteresisTests.cpp`).
No `[Upgrade] Using backward-compatible build settings` block appears anywhere in the Shipping log;
the makefile line reads `Creating makefile for GrandpaNight (command line arguments changed)`
(`w8b_build3.log:9`), not an upgrade notice. `Source/GrandpaNight.Target.cs:21` sets
`DefaultBuildSettings = BuildSettingsVersion.V8`.

## 6. Cook + pak + stage + archive (final)

Invocation (`_staging/w8b_cook.log:2`): RunUAT `BuildCookRun` with
`-project=E:\GNight\NightWithGrandpa.uproject -noP4 -platform=Win64 -clientconfig=Shipping
-build -cook -stage -pak -archive -archivedirectory=E:\GNight\_ship\Roadmap
-map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight+/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn
-unattended -utf8output -nocompileeditor
-AdditionalCookerOptions=-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=10`
(engine path `E:\fortnite\UE_5.9\...\RunUAT.bat`; proxy env cleared, `NO_PROXY=127.0.0.1,localhost,::1,[::1]`;
the additional option is a memory guard, see §8).

Result: `BUILD SUCCESSFUL` (`:1058`), `AutomationTool exiting with ExitCode=0 (Success)` (`:1060`),
`EXITCODE=0` (`:1061`), `BuildCookRun time: 123.04 s` (`:1057`).
The cook commandlet itself: `Took 66,85s … ExitCode=0` (`:764`).

Archive `E:\GNight\_ship\Roadmap`: **395 files, 1 845 358 436 B (1 759.8 MiB)** total.
Contents of `Windows\NightWithGrandpa\Content\Paks`:
`pakchunk0-Windows.pak` **12 562 971 B**, `pakchunk0-Windows.ucas` **743 704 672 B**,
`pakchunk0-Windows.utoc` **511 706 B**, `global.ucas` 3 877 776 B, `global.utoc` 914 B.
The 12.5 MB `.pak` carries only the legacy non-IoStore part; the cooked content is in the
**.ucas** indexed by the **.utoc** — checking only the `.pak` is a false negative.
`UnrealPak.exe <utoc> -List` (4 745 entries) contains all four maps:
`L_HomeDawn.umap` (`:3119`), `L_ParkNight.umap` (`:3351`), `L_FactoryNight.umap` (`:3415`),
`L_TowerNight.umap` (`:3457`) in `_staging/w8b_utoclist_final.txt`.
Staged loose audio: **347 files** under `Windows/NightWithGrandpa/Audio/`.

## 7. Integrity checks

| Check | Built / live | Archived |
|---|---|---|
| `GrandpaNight-Win64-Shipping.exe` sha256 | `EF5596A4C4E22CFD3F4F4CC7B72E85FFCC5D1B58F894B08DAD61EA4384C84137` | identical |
| `Audio/Music/MUS_Menu_Title.wav` sha256 | `95ABF9EA57298CA2B0343E7375C6AB5D679319CB839F14ECFCC346D84DF7210E` (`E:\GNight\Audio\Music\MUS_Menu_Title.wav`) | identical |
| Audio tree | 61 clips in `Content/Audio` + masters in `Audio/` | 347 staged files incl. `Generated/` SFX |

## 8. Packaged smoke

Per-frame detail, launch commands, kill PIDs and the TCP-1985 / no-log verdicts live in
`_staging\roadmap\w8c_packaged_smoke_receipt.md`.

Shipping writes **no log** — `bUseLoggingInShipping = true` is unusable in this project
(`Source/GrandpaNight.Target.cs:37-49`, LNK2001 against the shared engine build environment), and
the archive contains no `Saved/` directory. The smoke is therefore judged on frames (native vision),
not on log lines.

Attempt 1 (archive `Roadmap_attempt1`), full loop, no input automation beyond one click:
1. `Research/evidence/w8b_packaged_menu.png` — main menu: "Ночь с Дедом / Night with Grandpa",
   1979, rows Играть / Настройки / Выход.
2. `Research/evidence/w8b_packaged_after_click.png` — night running: clock `00:12`, objective
   "Дождись рассвета. Не дай Деду найти тебя.", carousel park with lit lamps.
3. `Research/evidence/w8b_packaged_caught.png` — terminal outcome reached unprompted by an idle
   player: "Вас поймали / Дед догнал вас." at clock `03:03`, rows "В главное меню" / "Выход",
   footer "Шесть утра? Не дождёшься."
4. `Research/evidence/w8b_packaged_back_to_menu.png` — clicking "В главное меню" returns to the
   main menu (result page is leaveable; no soft-lock).

Attempt 2 (final archive `Roadmap`): `Research/evidence/w8b_final_menu.png` (menu renders),
`w8b_final_loading.png` (transition to the world, clock `00:03` — exercises the changed
`GNLoadingScreen.cpp`), `w8b_final_night.png` (clock `00:15`, park rendering, game alive).
Processes were killed by exact PID after each smoke (`33296`/`11664`, then `22548`/`19444`);
`Get-CimInstance Win32_Process` reports no `GrandpaNight*` process afterwards.

## 9. Incidents during the pass (each cost time; all are reproducible)

1. **Lint gate vs MSVC rsp coupling** — §4. A `-RefreshDb` before every lint is mandatory.
2. **Sabotage-probe race** — the lint lane's add/remove probe loop made the tree non-shippable at
   19:24-19:35 and 19:45-19:49. The 19:45 build was correctly blocked by it (§3). The final build
   ran only after 5+ quiet minutes and the probe gone.
3. **Cook attempt 1 died of commit exhaustion** (`_staging/w8b_cook_attempt1_oom.log`):
   `Ran out of memory allocating 3154123 (3.0 MiB) bytes` (`:1475`),
   `VirtualMemoryAvailable=165MiB` (`:1483`), 707/861 packages, callstack in
   `UnrealEditor-ShaderPreprocessor/ShaderCompilerCommon`, `ExitCode=25` (`:1528`).
   Cause: 16 `ShaderCompileWorker` processes on a machine whose commit charge was near its
   ~62.5 GB limit (llama-server alone held ~12 GB private). Attempt 2 (successful, 17m08s,
   `_staging/w8b_cook_attempt2_prefix.log:2188`) added
   `NumUnusedShaderCompilingThreadsDuringGame=10` (10 workers instead of 16) and ran after the
   first pass had persisted the shader code libraries to `Saved/Shaders` (PCD3D_SM5/SM6,
   SF_VULKAN_SM6). The final cook reused them and took 2m03s.
4. **Tree not frozen at lane start** — §3. The orchestrator's precondition (last wave green) was
   satisfied on paper at 17:04, but four later edits landed before and during the pass.

## 10. UNVERIFIED / caveats

- The RHI suite was **not re-run** on the final tree. Its last receipt is 17:15, pre-HUD-change
  (`w9_suite_final_rhi.log`), with 3 reds (by-design chase + 2 render tests). The final tree was
  validated in `-nullrhi` only (`w9_suite_final2.log`, 287/286/1).
- I did not run the suite myself; `w9_suite_final2` belongs to the HUD lane, and I verified its
  verdict lines from the log, not by re-executing it.
- No human has listened to the archived audio; the byte-identity check proves the seam-fixed
  masters were staged, not that they sound right.
- The packaged run's internal state is unobservable (Shipping has no log); the smoke proves the
  menu, the loading transition, the night render and one full terminal loop on attempt 1 —
  not gameplay correctness, audio playback, or the settings/calibration pages.
- The full night (menu -> caught -> menu) was proven on the **attempt-1** archive, not on the final
  one; the final archive was smoke-tested to the first seconds of the night. The only binary delta
  between them is the `GNLoadingScreen.cpp` lint fix (dead local + sabotage probe removed), and
  the loading transition is exactly the path the final smoke exercised.
- The four maps' presence is proven by the IoStore listing; their runtime loadability from the
  final pak was not separately tested beyond `L_ParkNight` starting.

## 11. Artifacts

| Path | What |
|---|---|
| `_ship\Roadmap` | **FINAL** Shipping archive (this build) |
| `_ship\Roadmap_attempt1` | earlier archive, exe `A2B10367…`, do not ship |
| `_staging\w8b_build3.log` | final Shipping build log |
| `_staging\w8b_build.log` / `w8b_build2.log` | 18:07 build / 19:45 probe-blocked build |
| `_staging\w8b_cook.log` | final cook (123 s) |
| `_staging\w8b_cook_attempt1_oom.log` | OOM failure |
| `_staging\w8b_cook_attempt2_prefix.log` | first successful cook (1027.81 s) |
| `_staging\w8b_utoclist_final.txt` | IoStore listing with the four maps |
| `_staging\w8b_tree_before3.txt` / `w8b_tree_final3.txt` | gated vs final tree fingerprint (diff 0) |
| `_staging\lint\lint_report.txt` | PASS, 0 findings, 60/60 |
| `Research\evidence\w8b_packaged_*.png`, `w8b_final_*.png` | smoke frames |
