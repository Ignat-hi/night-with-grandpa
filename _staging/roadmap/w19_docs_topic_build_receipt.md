# W19 docs lane — truth pass: `docs/topic/build-and-toolchain.md` (2026-12-09)

**Lane:** docs-topic-build. **HEAD:** `820b5bf`. **Scope:** read-only except two paths.
**Files written:**
- `E:\GNight\docs\topic\build-and-toolchain.md` (rewritten in place)
- `E:\GNight\_staging\roadmap\w19_docs_topic_build_receipt.md` (this file)

No build, no editor, no MCP, no suite, no commit/push. Every number below came from a command or
a file read in this session; a claim that could not be re-measured is marked `UNVERIFIED` and was
written that way in the topic file too. Status of record cross-checked:
`docs/ROADMAP.md` (2026-12-09 fold).

## 0. Result

The topic file was rewritten to the measured 2026-12-09 state. It keeps every retraction as a
retraction, keeps the 5.8-era receipts explicitly labelled history, and adds three sections the
old file lacked or had wrong: the measured LTO split on the **current** link response file, the
cook command with its two host switches and the exact failures they fix, and the hardened lint
gate. Two sections were re-dated because their central artefacts no longer exist: the GPU-crash
decode is **DONE** (the `.nv-gpudmp` files are gone; the JSON is the evidence), and the crash
inventory moved from 84/58 to **92/66** with the eight-bundle delta classified.

## 1. Corrections — claim → old → new → evidence

| # | Claim | Old text | New text | Evidence |
|---|---|---|---|---|
| 1 | Engine / CL / project | UE 5.9, `++UE5+Release-5.9`, CL 60738873 | **Confirmed** (no change needed) | `E:\fortnite\UE_5.9\Engine\Build\Build.version` (Major 5, Minor 9, Patch 0, CL 60738873, `++UE5+Release-5.9`); `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`; `Binaries/Win64/GrandpaNightEditor.target` embeds 5/9/0/60738873 + `BuildSettingsVersion V8` |
| 2 | Test file count | 30 test `.cpp` (2026-12-07) | **39** (2026-12-09) | `ls Source/GrandpaNight/Tests/*.cpp \| wc -l` → 39 |
| 3 | Suite counts | `-nullrhi` 287/286/1; RHI 294/291/3 and "**NOT green**" | **`-nullrhi` 356/355/1, RHI 363/362/1, both MISSING 0**, only the by-design chase red; older counts kept as history | `docs/ROADMAP.md` §2; runner logs `_staging/w18merged_nullrhi_runner2.log:27-34` / `_staging/w18merged_rhi_runner2.log:43-50`; log copies banners `:2842` / `:3646`, reds `:5792` / `:6637` |
| 4 | LTO object count | "count is 1 254" (2026-12-07 receipt) | **Current rsp (Dec 9 16:58) = 1 213 unique `.obj`**; **33 project-owned, all 33 `/GL`**; **1 180 engine-tree objects UNKNOWN**; 1 254 is the **Dec 6 snapshot**, kept as history | `Intermediate/Build/Win64/x64/GrandpaNight/Shipping/GrandpaNight-Win64-Shipping.exe.rsp`: 1 434 lines, 1 213 obj (657 engine mod + 523 engine plugin + 24 project plugin + 9 project tree), 129 lib tokens / 105 unique, `/LTCG` `:15`, `/O2` 0, engine import libs 0, sha256 `e7cae92b…78dea`; per-object sweep 33/33 `/GL`; `_staging/roadmap/lto_count_receipt.md` for the Dec 6 analysis |
| 5 | Editor link "22 libs" | "the 22 belongs to the Editor link" | **Measured today: 13 `.obj`, 59 libs, 34 `UnrealEditor-*.lib`, `/LTCG` `:14`** — a moving target, never paired with Shipping | `Intermediate/Build/Win64/x64/UnrealEditor/Development/GrandpaNight/UnrealEditor-GrandpaNight.dll.rsp` (Dec 9 16:44, 7 320 B) |
| 6 | Toolchain string | "MSVC 14.44.35207 (`cl` 19.44.35228)" | MSVC toolset **14.44.35207**, SDK **10.0.26100.0**, quoted from the build banner; the unverifiable `cl` sub-version was dropped | `_staging/w18_build_editor_w1.log:26` (`Using Visual Studio 2022 14.44.35230 toolchain (…14.44.35207) and Windows 10.0.26100.0 SDK`); `cl.exe` file ProductVersion is 14.44.35230.0, not 19.x |
| 7 | `Target.cs` pointers | `:13` / `:13` for `bAllowLTCG` | **`GrandpaNight.Target.cs:23` / `GrandpaNightEditor.Target.cs:18`**; V8 at `:21` / `:16` | `grep -n "BuildSettingsVersion\|bAllowLTCG" Source/*.Target.cs` |
| 8 | V8 engine pointers | `TargetRules.cs:179-190` | **`:180-189`** (comment `:180-182`, `Latest = V8` `:189`), derived getter `:689`; lint preflight 60 TUs then, **73** now | engine file re-read; `_staging/lint/lint_report.txt:17-18` |
| 9 | `rebuild_and_launch.ps1` table | `:18-22`, `:24-32` | **`:19-22`, `:24-33`, launch `:36-51`** | `grep -n` on the script (kill `:9-10`, build `:14`, DLL write `:21`, subscribe/launch `:36`) |
| 10 | Latest green build | 5.8 `ubt_direct.log`; "fresh Shipping of HEAD is owed" | **Editor `_staging/w18_build_editor_w1.log:178` `Result: Succeeded`; Shipping exe 191 000 064 B sha256 `a47b7fe9…2e99f`, Dec 9 16:59; release `_ship\W18`**; 5.8 receipt kept as history | log line; `ls -la`; `sha256sum` on built + staged exe (identical) |
| 11 | DLL size | 5 411 328 B, 2026-12-07 09:57 | **6 339 072 B, 2026-12-09 16:47** | `ls -la Binaries/Win64/UnrealEditor-GrandpaNight.dll` |
| 12 | Cook pipeline | absent from the topic file | **Added §2.4b**: `-AdditionalCookerOptions=-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal) -SkipZenStore`; failures fixed: `DerivedDataCacheFactory.cpp:357` "graph 'Installed' has no writable nodes" (ZenLocal unreachable at `[::1]`) and `ZenStoreWriter.cpp:497` oplog delete (ZenServer at `[::1]:8558`); attempt 3 `BUILD SUCCESSFUL`/`EXITCODE=0` | `_staging/roadmap/w10a/cook_pack.ps1:81-105`; UAT log `_staging/roadmap/w10a/cook_w10a_Shipping.log:36` (both switches on the cooker line), `:2722` `BUILD SUCCESSFUL`, `:2725` `EXITCODE=0 at 2026-12-09T18:08:54`, `BuildCookRun time: 2299.17 s`; `_staging/w18_cook_w3.log` `RESULT cook=ok artifacts=ok smoke_alive=True menu_lines=0` |
| 13 | Release artifacts | `_ship\Roadmap` waypoint | **`_ship\W18`**: launcher 174 080 B; staged exe 191 000 064 B sha256 `a47b7fe9…2e99f` byte-identical; pak 12 544 539 B; `.ucas` 737 215 904 B; `.utoc` 507 016 B, all four maps 1 grep hit each; smoke only proves start+60 s, packaged night owed | `ls -la` on all five; `sha256sum` both exes; `grep -c -a <map>` on the `.utoc`; `_staging/roadmap/w18/w18_wave_receipt.md:882-921` |
| 14 | Crash inventory | 84 bundles / 58 processes / 7 defects; "Saved/Crashes now holds 3" | **92 bundles / 66 processes** (`Saved/Crashes` now **11**); the +8 are all 2026-12-09, engine **5.9.0-60738873**, and are environment failures, not product defects: 4 × DDC:357 assert, 1 × ZenStoreWriter:497 assert, 3 × `EXCEPTION_ACCESS_VIOLATION writing 0x24` in the w18 E8 fresh-DDC bursts. Type totals now 81 Ensure · 5 Assert · 5 Crash · 1 OOM · 0 GPUCrash | `find . -path ./.git -prune -o -name 'CrashContext.runtime-xml' -print` → 92 files, 66 distinct GUIDs; per-bundle `<CrashType>/<EngineVersion>/<ExecutableName>` reads; locations 78/2/11/1; `_staging/roadmap/ensure_triage_2026-12-08.md` for the 84 |
| 15 | GPU crash decode | "highest-value unblocked step"; commands pending | **DONE 2026-10-01**: `Error_DMA_PageFault`, WRITE, GPU VA 0, driver 616.92, GA104-A; JSON `_staging/aftermath/dump_4FB_0000.json` 54 716 B / `dump_802_0000.json` 54 712 B; **0 `.nv-gpudmp` remain**, so the commands are the production record, not a pending step | `Research/gpu_crash_decode_2026-10-01.md`; `ls -la _staging/aftermath/`; `find Saved _staging _ship -name '*.nv-gpudmp'` → 0 |
| 16 | Git recovery exclusions | "`.tools/`, `.tts/` — ~26 GB of re-fetchable weights"; NVIDIA record at `DefaultEngine.ini:372` | `.tts/` is **raw TTS output** (`.gitignore:43`, still labelled XTTS-v2 — stale name; the model is VoxCPM2); `.tools/` is the re-fetchable tool tree; NVIDIA zip+SHA record now at **`Config/DefaultEngine.ini:389-392`**; header still says "Unreal Engine 5.8 project" (stale label) | `.gitignore:14-16,36-37,42-43,48,81-93,189`; `grep -n "NVIDIA\|SHA256" Config/DefaultEngine.ini`; `_staging/animfix/BP_WIRING_PLAN.md:475` re-read |
| 17 | ask-eyes / VLM | llama.cpp b10950 CUDA 13.3 + Qwen3-VL-8B at `E:\GNight\.tools\llamacpp` | Runtime was switched (2026-11-26) to **server b12728 at `C:\Users\Ignat\.tools\llamacpp\b12728`**, **Qwen3.5-9B-UD-Q5_K_XL** + `mmproj-Qwen3.5-9B-BF16`; hot-path script sends `qwen3.5-9b`; skill docs stale/owner-deprioritized; **port 8081 closed at this session's check**; in-repo `.tools/ask-eyes.ps1:29` is the old `qwen3-vl` copy | `_staging/roadmap/host_1_askeyes.md:7-29`; `ls` on b12728 exe + both GGUF paths; `Test-NetConnection`/`/dev/tcp` :8081 closed |
| 18 | Host tooling additions | none | LiteLLM proxy + **PYTHONUTF8/PYTHONIOENCODING** launcher trap added (cp1252 console kills LiteLLM's banner before it binds); Blender **5.2** confirmed installed; MediaPipe **0.10.35** confirmed; proxy `:4444` measured open | `C:\Users\Ignat\.config\litellm\litellm-proxy.ps1:50-51`; `ls "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"`; `.tools/mp-venv/Scripts/python.exe -c "import mediapipe; print(mediapipe.__version__)"` → 0.10.35; port 4444 open |
| 19 | Asset count in quick commands | 669 `.uasset` + 4 `.umap` (2026-12-07) | **684 `.uasset` + 4 `.umap`** (2026-12-09) | `find Content -name '*.uasset' \| wc -l` → 684; `*.umap` → 4 |
| 20 | Crash D2 status | "OPEN, no fix attempted" | **Fixed-in-source (`29ec890`, w20 wave 3), packaged verification owed.** Director now subscribes `GNAudioDirector.cpp:492-493`, handler `:556`, unsubscribe `:549`; `Tests/GNAudioWorldCleanupTests.cpp` (373 lines) landed with it | `git show --stat 29ec890`; `grep -n "OnWorldCleanup" Source/GrandpaNight/GNAudioDirector.*` |
| 21 | Editor boot-map contract | absent from the topic file | **Added the `-ExecutePythonScript` boot-map rule**: `EditorStartupMap` is the park (`Config/DefaultEngine.ini:3`), so a level script must load explicitly and assert the map three ways, and load once | `Config/DefaultEngine.ini:1-3` re-read; rules already in `docs/AGENTS` §3 trap 7 / `known-false-claims.md` §45, pointed to |
| 22 | Lint gate | absent from the topic file | **Added §2.7**: path-scoped verdict; rsp-staleness walk (145 roots / 171 expanded → 184 response files today); BROKEN-DB guard exit 5 (engine-header flood ≥ 10, mid-run DB rewrite); kernel mutex `Local\NightWithGrandpa.LintGate`; fail-closed exit 2; exit codes 0-5; `-RefreshDb` mandatory; guard_final PASS 0 findings 60/60 `BrokenDb: False` (2026-12-07), latest real-tree PASS 0 findings 73/73 (2026-12-09T11:44:31Z); script sha256 `131adfe5…` unchanged | `_staging/roadmap/lint_gate_fix_receipt.md` §0/§3/§4/§8; `_staging/roadmap/lintfix/guard_final.report.txt:3-22`; `_staging/lint/lint_report.txt:3-22`; `sha256sum .buildfix/lint.ps1`; `grep -n "RefreshDb\|LintGate"` |

## 2. New measurements produced by this lane

| Measurement | Value | Command |
|---|---|---|
| Current Shipping link rsp | 1 434 lines, **1 213** unique `.obj`, 129 lib tokens / 105 unique, `/LTCG` `:15`, `/O2` 0, engine import libs 0, sha256 `e7cae92b…78dea`, mtime Dec 9 16:58 | `wc -l`; `grep -cE '\.obj"?$'`; `grep -oE '[^" ]+\.obj' \| sort -u \| wc -l`; `grep -n '^/LTCG$'`; `sha256sum` |
| Per-object compile rsp split | **33 project-owned / 33 with rsp / 33 `/GL`**; **1 180 engine objects with no compile rsp → UNKNOWN** | per-token existence test of `<obj>.rsp`, then `/GL` in the rsp or its `@`-included `.Shared.rsp` |
| Editor link rsp | 13 `.obj`, 59 unique libs, **34 `UnrealEditor-*.lib`**, `/LTCG` `:14`, mtime Dec 9 16:44 | same counting on the Editor rsp |
| Release byte-identity | built and staged exe both sha256 `a47b7fe9…2e99f`, 191 000 064 B | `sha256sum` on both paths |
| Crash population | **92 files / 66 processes / 11 in `Saved/Crashes`**; 8 new 5.9-era bundles classified | `find` on the exact filename; directory-name dedup of `_NNNN`; per-bundle XML reads |
| Asset count | 684 `.uasset`, 4 `.umap` | `find Content` |
| Lint gate hash | `131adfe5a4c8f515833c338d0e3b16cdc8a68b948817ec7eca47d8bb477fda88`, 52 920 B, mtime 2026-12-07 20:10 | `sha256sum`; `ls -la` |
| DLL | 6 339 072 B, 2026-12-09 16:47 | `ls -la` |
| Map presence in `.utoc` | `L_ParkNight`=1, `L_FactoryNight`=1, `L_TowerNight`=1, `L_HomeDawn`=1 | `grep -c -a` on `pakchunk0-Windows.utoc` |

## 3. UNVERIFIED / residual

- **Per-object `/GL` for 1 180 engine-tree objects** — no compile response file survives. The
  topic file says UNKNOWN, not non-LTCG. The structural claim (LTO does not cross the engine
  boundary) does not depend on it.
- **The rsp numbers die at the next Shipping link.** The file is build state, gitignored; the
  receipt is the persistence.
- **Packaged night over `_ship\W18`** — the smoke proves start + 60 s + GUI subsystem only.
- **The lint `LOCKED` path** was implemented but not exercised by two genuinely concurrent runs
  (`lint_gate_fix_receipt.md` §6). The BROKEN-DB path is proven.
- **ask-eyes runtime**: the Qwen3.5-9B/b12728 state is the 2026-11-26 receipt; port 8081 was
  closed at this session's check, so the live process could not be re-confirmed.
- **`cl` 19.44.35228** — dropped from the file; the on-disk `cl.exe` ProductVersion is
  14.44.35230.0 and the build banner names 14.44.35230-in-14.44.35207. Nothing depends on it.

## 4. Findings outside this lane's write scope

1. **`docs/ROADMAP.md` GAP-13 is stale on crash D2.** It still reads "D2 OPEN product defect …
   no fix attempted", but `29ec890` ("w20 wave 3: carousel cues + D2 world-cleanup fix") landed
   the `OnWorldCleanup` subscription and `Tests/GNAudioWorldCleanupTests.cpp`. The topic file
   carries the measured state; ROADMAP is not this lane's file.
2. **`_staging/roadmap/w18/w18_wave_receipt.md:922` says "no crash bundle was created by this
   cook (newest `Saved/Crashes` bundles are 15:46-15:48, before attempt 1)".** On disk there are
   four `UnrealEditor-Cmd` crash bundles at **16:49, 16:50, 17:00 and 17:12** — the DDC:357 and
   ZenStoreWriter:497 asserts of cook attempts 1 and 2 (plus concurrent lanes). The sentence is
   contradicted by the files; the topic file reports the files.
3. **Plaintext Hugging Face token in `docs/topic/build-and-toolchain.md` §5.** This lane did not
   alter the value (not its call to revoke), but the repo is pushed to GitHub. Recommend rotation
   and replacing the literal with a pointer. The same value is already in git history, so
   redaction alone does not un-publish it.

## 5. Verification performed on the edited file

- All engine/CL/project facts re-read from `Build.version`, `.uproject`, and
  `GrandpaNightEditor.target`.
- All log-line citations re-opened this session (`sed -n` on the UAT log, the w18 build log, the
  cook wrapper, the lint reports, the runner logs' existence via ROADMAP §2).
- All counts produced by a command in this session, not inherited.
- The one claim that was not independently re-derived is the **suite arithmetic**: 356/355/1 and
  363/362/1 are quoted from `docs/ROADMAP.md` §2, which states it counted each runner's own
  `Test Completed` lines; the log copies and runner logs named there exist on disk. This lane ran
  no suite.
- No commit or push was made.
