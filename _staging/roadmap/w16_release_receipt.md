# W16 — release waypoint refresh: Shipping build + cook/pak/stage/archive + packaged smoke

Status: **COMPLETE.** Lane: W16 release build (sole build slot). Date: **2026-12-08**,
11:12–11:36 local (+05:00). Tree: `E:\GNight`, HEAD `b0cb55ecc8d3f10fdeb224076471c386a3904ced`
plus the dirty shared worktree. Engine: `E:\fortnite\UE_5.9`.

No git commit/push/stash/checkout was run. No file under `Source/`, `Config/`, `Content/`,
`Binaries/`, `Intermediate/` was edited by hand. No Unreal **editor** was launched (only the
cook commandlet). Everything below was measured in this lane, except the two inherited
precondition receipts marked as such.

## 1. Verdict

| Step | Result | One-line evidence |
|---|---|---|
| Preconditions | **PASS** | no editor/UBT running; llama-server absent; tree quiet since 02:38; shader cache warm |
| Lint gate (standalone, `-RefreshDb`) | **PASS**, 0 findings, 61 TUs | `_staging/w16_lint_refresh.log` tail: `LINT: PASS - 0 findings across 61 translation units.`; report `GeneratedUtc 2026-12-08T06:20:01Z` |
| Shipping build (full lint preflight, **no bypass**) | **Succeeded**, 20 actions, 86.70 s | `_staging/w16_build.log:7` `LINT: PASS … 61 translation units`; `:29` `20 action(s)`; `:56` `86.70 seconds`; `:59` `Result: Succeeded` |
| Cook/pak/stage/archive | **BUILD SUCCESSFUL**, exit **0**, 117.74 s | `_staging/w16_cook_Shipping.log:1059` `BUILD SUCCESSFUL`; `:1061` `ExitCode=0 (Success)`; `:1062` `EXITCODE=0 at 2026-12-08T11:30:45` |
| Archive | `_ship\Roadmap` — **395 files / 1 845 437 860 B** | counted this lane; exe, pak, IoStore, loose Audio |
| Archived exe == built exe | **Yes** | `609f23315e6a1e4828df60e2b14b24deb786dbe51eeb5c34db8eaf8646202de8`, 190 896 128 B, both |
| Four maps in IoStore | **Yes** | `_staging/w16_utoclist.txt:3119/3351/3415/3457` (4 745 entries) |
| Cooked content vs w8b | **byte-identical** | utoc listings diff = 4 lines, all the UnrealPak self-timing line (§6.3) |
| Packaged smoke | **PASS** | menu → «Играть» click → night clock `00:09` → `00:34`; frames `Research/evidence/w16_{menu,after_click,night2}.png` |

## 2. Preconditions (measured 11:12–11:17)

1. **Git snapshot:** `_staging/w16_git_status_before.txt`, **206** porcelain lines
   (71 ` M` + 135 `??`) at 11:17:42, HEAD `b0cb55e`.
   The tree fingerprint below proves nothing under Source/Config/Content/Audio moved afterwards;
   the final porcelain count is 220 (71 ` M` + 149 `??`) — the +14 are markdown/research files
   from the two concurrent docs lanes, outside the build inputs.
2. **No Unreal processes:** `Get-CimInstance Win32_Process` name/commandline filter for
   `Unreal|Build.bat|UBT|GrandpaNight` returned only `clangd.exe` (LSP). No `UnrealEditor*`,
   no `UnrealEditor-Cmd*`, no UBT.
3. **llama-server: NOT running** — `Get-Process llama-server` returned nothing. The w8b cook-OOM
   trap (llama-server's ~12 GB private commit, `_staging/w8b_release_receipt.md` §9.3) is
   therefore absent on this machine right now.
4. **Commit headroom freed for the cook (recorded stop):** `clangd.exe` PID **12924** held
   **17.13 GB** private memory (commit free was 10.23 GB of 51.32 GB). It was stopped at
   **2026-12-08T11:28:04**; commit free rose to **23.08 GB**. **Left stopped** — it is an
   LSP background indexer that respawns on demand; it was not restarted by this lane.
5. **Shader cache warm:** `Saved/Shaders` **524 MB**, three libraries (PCD3D_SM5, PCD3D_SM6,
   SF_VULKAN_SM6), written by the w8b cook 2026-12-07 20:03.
6. **Tree quiet:** no file under Source/Config/Content/Audio newer than **2026-12-08 02:38:22**
   (`GrandpaNightGameMode.cpp`). Checked again at 11:17 (`-newermt 11:00` → 0 files).
7. **Inherited (not re-run by this lane):** the final gate's Editor build
   `_staging/gate_final_build.log` (mtime 03:00) ends `Result: Succeeded`; the gate's RHI suite
   `_staging/gate_final_suite_runner_post_followups.log` (03:02) reports found 309 /
   Success 308 / Fail 1 (by-design chase geometry) / MISSING 0. Both postdate the last source edit.

**Tree fingerprint (the archive corresponds to this tree):** every file under
`Source/ Config/ Content/ Audio/` with mtime+size+path → `_staging/w16_tree_before.txt`
(**2 062** files, md5 `d7c1c3c7cf8a9c9f5d0d4b68ec970b26`). Re-generated after the smoke →
`_staging/w16_tree_after.txt`, **diff 0** (same md5). So the build, the cook and the smoke all
ran on one frozen tree.

## 3. Lint gate

**Standalone refresh (mandatory, w8b §4):** started 11:17:44 as a detached pwsh 7.6 process.

```
pwsh -NoProfile -File E:\GNight\.buildfix\lint.ps1 -RefreshDb
```

- Log: `_staging/w16_lint_refresh.log`; stderr empty (`_staging/w16_lint_refresh.err.log`, 0 B).
- `LINT: generating compile database (-RefreshDb given)` → `61 project translation units, all
  present` → `LINT: PASS - 0 findings across 61 translation units.`
- Receipt at the time: `_staging/lint/lint_report.txt`, `GeneratedUtc 2026-12-08T06:20:01Z`,
  `Verdict PASS`, `Findings 0`, `OutOfScope 0`, `FilesLinted 61`, `ExitCode 0`.

**Inside the build (full preflight — `-SkipLint` was NOT used):** the same gate ran again
against the fresh database; `_staging/w16_build.log:1-7` is the gate section, `:7`
`LINT: PASS - 0 findings across 61 translation units.`, and `grep -c "SkipLint|EMERGENCY"` = **0**.
`_staging/lint/lint_report.txt` now carries that second run: `GeneratedUtc
2026-12-08T06:23:32Z`, `Verdict PASS`, `Findings 0`, `FilesLinted 61`, `ExitCode 0`.

> Brief said `.buildfix\build-msvc.ps1`; that script's UBT target is
> `GrandpaNightEditor Win64 Development`, which is not the release binary. The Shipping sibling
> `.buildfix\build-shipping.ps1` carries the **same lint preflight and exit-code contract** and
> builds `GrandpaNight Win64 Shipping`. Per the brief's own "Shipping target is what the release
> uses — follow w8b", the Shipping sibling was used, without bypass.

## 4. Shipping build

```
pwsh -NoProfile -File E:\GNight\.buildfix\build-shipping.ps1
  -> E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat GrandpaNight Win64 Shipping
     "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
```

- Log `_staging/w16_build.log` (3 650 B, closed **11:25:03**); stderr empty
  (`_staging/w16_build.err.log`, 0 B). Wrapper started 11:21:15.
- `[1/20]` … `[20/20]` (`:29` `20 action(s)`): **13 game TUs compiled individually**
  (GNAudioDirector, GNAudioPlayMap, GNCharacter, GNHideVolume, GNHudWidget, GNLoadingScreen,
  GNMenuSystem, GNPuddleVolume, GNThreat, GNUIStatics, GNVerbDriver, GNVoiceSubsystem,
  GrandpaNightGameMode) + 5 `Module.GrandpaNight.*` unity actions (carrying GNClothCollectionAuthor,
  GNShotDirector, GNSpatialDownmix) + Link + WriteMetadata.
- **TU count from the log's own line:** `LINT: 61 project translation units` (`:3`/`:7`).
  **Zero `Tests` compile actions** in the Shipping action list (`grep -c Tests` = 0), as in w8b's
  V8 evidence — the test sources exist in the tree but are not part of Shipping.
- `Total time in Unreal Build Accelerator local executor: 86.70 seconds` (`:56`);
  `Result: Succeeded` (`:59`).
- Output `E:\GNight\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` —
  **190 896 128 B**, mtime **2026-12-08 11:25**, sha256
  **`609f23315e6a1e4828df60e2b14b24deb786dbe51eeb5c34db8eaf8646202de8`**
  (w8b's exe was 190 890 496 B / `EF5596A4…4137`).

## 5. Cook + pak + stage + archive

**Previous archive preserved first:** `_ship\Roadmap` (w8b's, 395 files / 1 845 358 436 B,
exe `EF5596A4…`) was renamed to **`_ship\Roadmap_w8b`** at 11:28. `_ship\Roadmap_attempt1`
is untouched. The fresh archive was then created into a new `_ship\Roadmap`.

Wrapper `_staging/w16_cook.ps1` (w10a's launcher shape + w8b's exact argv). Invocation
(`_staging/w16_cook_Shipping.log:2`):

```
RunUAT.bat BuildCookRun -project=E:\GNight\NightWithGrandpa.uproject -noP4 -platform=Win64
  -clientconfig=Shipping -build -cook -stage -pak -archive
  -archivedirectory=E:\GNight\_ship\Roadmap
  -map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight
      +/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn
  -unattended -utf8output -nocompileeditor
  -AdditionalCookerOptions=-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=10
```

Proxy env cleared in the wrapper, `NO_PROXY=127.0.0.1,localhost,::1,[::1]`.

- Started **11:28:24.933**; `EXITCODE=0 at 2026-12-08T11:30:45.133` (`:1062`).
- Cook commandlet: `Took 64,81s to run UnrealEditor-Cmd.exe, ExitCode=0` (`:764`).
- Stage completed `:1053`; archive completed `:1057`; `BuildCookRun time: 117.74 s` (`:1058`);
  `BUILD SUCCESSFUL` (`:1059`).
- **Memory:** cook diagnostics `VirtualMemoryAvailable=20218MiB` / `18916MiB` (`:403`, `:423`) —
  no OOM; contrast w8b attempt 1's `165MiB` failure (`_staging/w8b_cook_attempt1_oom.log:1483`).
- One warning, non-fatal: `LogWebSockets: Warning: Lws(Error): http_proxy needs to be ads:port`
  (`:104`) — libwebsockets complaining about the deliberately emptied `HTTP_PROXY`; the run
  summary says `Success - 0 error(s), 1 warning(s)` (`:737`).

**Archive `E:\GNight\_ship\Roadmap`:** **395 files, 1 845 437 860 B**.
`Windows\NightWithGrandpa\Content\Paks`:

| File | Bytes |
|---|---|
| `pakchunk0-Windows.pak` | 12 562 971 |
| `pakchunk0-Windows.ucas` | 743 704 672 |
| `pakchunk0-Windows.utoc` | 511 706 |
| `global.ucas` | 3 877 840 |
| `global.utoc` | 914 |

Staged loose audio: **347 files** under `Windows/NightWithGrandpa/Audio/` (same count as w8b).
Launcher `Windows\GrandpaNight.exe` 174 080 B.

**All four maps in the IoStore:** `UnrealPak.exe <utoc> -List` → `_staging/w16_utoclist.txt`
(4 745 entries), exit 0:
`L_HomeDawn.umap` `:3119`, `L_ParkNight.umap` `:3351`, `L_FactoryNight.umap` `:3415`,
`L_TowerNight.umap` `:3457` — same line numbers, and the same offsets/sizes/hashes as w8b's
listing (see §6.3).

## 6. Integrity / what changed vs w8b

### 6.1 Exe

| | Built (`Binaries\Win64`) | Archived |
|---|---|---|
| Size | 190 896 128 B | 190 896 128 B |
| sha256 | `609f23315e6a1e4828df60e2b14b24deb786dbe51eeb5c34db8eaf8646202de8` | identical |

### 6.2 Archive file-by-file vs `Roadmap_w8b`

`_staging/w16_archive_files.txt` vs `_staging/w16_archive_w8b_files.txt` (size + relative path),
diff = 10 lines, i.e. **three files changed and nothing was added or removed**:

| File | w8b | w16 | delta |
|---|---|---|---|
| `…/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` | 190 890 496 | 190 896 128 | +5 632 B |
| `…/Binaries/Win64/GrandpaNight-Win64-Shipping.pdb` | 290 557 952 | 290 631 680 | +73 728 B |
| `…/Content/Paks/global.ucas` | 3 877 776 | 3 877 840 | +64 B |

The `.pak`, `.ucas`, `.utoc` and every staged asset/audio file are byte-size-identical to w8b's.

### 6.3 Cooked content is unchanged

`_staging/w8b_utoclist_final.txt` is UTF-16; after decoding to UTF-8
(`_staging/w8b_utoclist_final_utf8.txt`) the two 4 745-line listings diff in **4 lines**, all one
line: UnrealPak's own `executed in … seconds` timing. Every package path, offset, size and hash
matches, including all four maps. Combined with §6.2, the only thing that changed in this release
is the game binary (and its PDB): **the C++ delta, not the content**.

### 6.4 Tree delta since the w8b build (19:50, 2026-12-07)

`_staging/w16_changed_since_w8b.txt` — **16 files, all under `Source/`, ZERO under
Config/Content/Audio**:

`GNCharacter.{cpp,h}`, `GNAudioDirector.{cpp,h}`, `GNAudioPlayMap.{cpp,h}`, `GNHudWidget.cpp`,
`GNLoadingScreen.cpp`, `GNThreat.cpp`, `GrandpaNightGameMode.{cpp,h}`, and five test files
(`GNAudioDirectorTests.cpp`, `GNHudWidgetTests.cpp`, `GNLoadingScreenTests.cpp`,
`GNMenuWidgetRenderTests.cpp`, `GNVoiceTriggerTests.cpp` — tests are not compiled into Shipping).

So vs w8b this archive carries the w12/DEFEND/HUD/audio/verb work that landed after 2026-12-07
20:04, on an otherwise unchanged content tree.

## 7. Packaged smoke

Method: w8c's (launcher exe, real input, frames as the only instrument — the Shipping target
compiles logging out, `Source/GrandpaNight.Target.cs:37-49`) plus w45/w300's window control
(EnumWindows matched by process name; a shot is refused unless `GetForegroundWindow()` is the
game window). Driver: `_staging/w16_smoke.ps1`.

| Time | Observation |
|---|---|
| 11:33:59 | Launcher `_ship\Roadmap\Windows\GrandpaNight.exe` started (PID 14292); child game PID 33236; visible window `0x920624`, 1920×1080 at (0,0); activation proven `True` |
| 11:34:19 | `Research/evidence/w16_menu.png` — main menu: «1979», «Ночь с Дедом / Night with Grandpa», rows **Играть / Настройки / Выход**, accent stripes drawn (focused «Играть» highlighted); one NVIDIA overlay toast top-right (driver overlay, not the game) |
| 11:34:47 | Real mouse click at screen (960,222), the «Играть» row |
| 11:34:57 | `Research/evidence/w16_after_click.png` — world running: HUD clock **00:09**, objective «Дождись рассвета. Не дай Деду найти тебя.», carousel park with lit lamps |
| 11:35:22 | `Research/evidence/w16_night2.png` — clock **00:34**, different camera (intro/attract sequence under way), park still rendering. **Clock advanced 25 game-minutes in ~25 s**, so the night is live, not a frozen frame |
| 11:35:4x | Killed PIDs 14292 and 33236; `Get-CimInstance` → **no GrandpaNight processes remain**; `status` → `pids= window=0x0` |

Answers: **menu reached — YES; Play click transitions into the night — YES; night runs and the
clock advances — YES.** The smoke was ended by kill after ~50 s of night, not by an outcome.

**Not observable in this smoke (Shipping writes no log; `-abslog` produces no file):** exact
night duration, threat state, audio playback, settings/calibration pages, the other three maps,
whether TCP-1985 is opened by the packaged exe. None of these is claimed.

## 8. Incidents / notes

1. **clangd memory stop** (§2.4): recorded above. Nothing else was stopped; llama-server was
   already absent and was not touched.
2. **Build wrapper choice** (§3): `build-shipping.ps1`, not `build-msvc.ps1` — Editor vs
   Shipping target. Same lint gate; no bypass.
3. **Nothing failed in this lane.** No step was retried; there is one build, one cook, one smoke.
4. The tree was **not** frozen by this lane — it was already quiet for 8.5 h and stayed quiet
   (fingerprint diff 0 across build/cook/smoke). The 14 new untracked files in the final
   `git status` are docs-lane outputs outside the build inputs.

## 9. UNVERIFIED / caveats

- **No human has listened to the archived audio.** Byte-identity to the w8b staged files is
  proven by size (and by the utoc for cooked content), not by listening.
- The suite was **not re-run** by this lane. The last suite receipts are inherited:
  RHI 309/308/1 at 03:02 (`_staging/gate_final_suite_runner_post_followups.log`), nullrhi
  302/301/1 baseline (`_staging/roadmap/gate_baseline_verdict.txt`). Both predate this build by
  ~8 h but postdate the last source edit; this lane verified their verdict lines, not the runs.
- The cooked content is proven identical to w8b's **by the IoStore listing and pak sizes**;
  runtime loadability of `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn` is not separately tested
  (only `L_ParkNight` started in the smoke).
- `_ship\Roadmap` is a **waypoint**: any future Source/Content change requires a new recook.
  The final recook must follow all write lanes.
- The smoke ran on a machine whose desktop had an NVIDIA overlay toast visible; it did not
  interfere with the click (the night started on the same click).
- TCP-1985/Unreal-Insights listener state of the packaged exe was not polled; no Windows
  Firewall prompt was observed (the click reached the game, which is the indirect negative
  evidence w8c used).

## 10. Artifacts

| Path | What |
|---|---|
| `_ship\Roadmap` | **NEW release waypoint** (w16): 395 files / 1 845 437 860 B, exe `609f2331…2de8` |
| `_ship\Roadmap_w8b` | previous waypoint (2026-12-07 20:04), exe `EF5596A4…4137`, preserved |
| `_ship\Roadmap_attempt1` | older archive, do not ship |
| `E:\GNight\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` | built binary, identical to archived |
| `_staging/w16_lint_refresh.log` / `.err.log` | standalone `-RefreshDb` gate run |
| `_staging/lint/lint_report.txt` | gate receipt (second, in-build run: PASS 0/61) |
| `_staging/w16_build.log` / `.err.log` | full Shipping build log |
| `_staging/w16_cook.ps1` / `_staging/w16_cook_Shipping.log` / `_staging/w16_cook_stdout.log` | cook wrapper and cook log |
| `_staging/w16_utoclist.txt`, `_staging/w8b_utoclist_final_utf8.txt` | IoStore listings (w16 / decoded w8b) |
| `_staging/w16_tree_before.txt` / `_staging/w16_tree_after.txt` | frozen-tree fingerprint (diff 0) |
| `_staging/w16_git_status_before.txt`, `_staging/w16_changed_since_w8b.txt`, `_staging/w16_archive_files.txt`, `_staging/w16_archive_w8b_files.txt`, `_staging/w16_archive_before.txt` | snapshots and diffs |
| `_staging/w16_smoke.ps1` | packaged smoke driver |
| `Research/evidence/w16_menu.png`, `w16_after_click.png`, `w16_night2.png` | smoke frames (1 344 409 / 3 508 001 / 1 146 503 B) |
