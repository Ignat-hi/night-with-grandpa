# Build and toolchain

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`tooling-contracts.md`](tooling-contracts.md) · [`known-false-claims.md`](known-false-claims.md)

## 1. Engine and project

- **UE 5.8.3**, `++UE5+Release-5.8`, CL **58210709** (`Engine/Build/Build.version`).
  Corroborated from inside the project: `Binaries/Win64/GrandpaNightEditor.target:13-24`
  embeds `"PatchVersion": 3`, `"Changelist": 58210709`, `"BranchName": "++UE5+Release-5.8"`.
- **Install:** `C:\Users\Ignat\UE5.8\UE_5.8`. Upgraded by the Epic Launcher on **2026-09-20**,
  after which several docs were not updated — see the `5.8.2` retraction in
  [`known-false-claims.md`](known-false-claims.md). **Do not write "5.8.2".**
- **Editor process:** `UnrealEditor.exe`. Editor MCP server: HTTP **`http://127.0.0.1:8000/mcp`**,
  started with flags `-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`.
  The `AllToolsets` plugin must be enabled in the `.uproject`.
- **C++ classes:** `GNCharacter`, `GNThreat`, `GNGameUserSettings`, `GNVoiceSubsystem`,
  `GrandpaNightGameMode`, `GNGameTypes.h`, plus `GNShotDirector`, `GNAudioDirector`,
  `GNNitCalibration`, `GNUIStatics`, `GNSubtitleWidget`, `GNMenuWidget` / `GNMenuSystem` /
  `GNMenuPlayerController`, `GNNitCalibrationWidget` (`GNNitCalibrationWidget.inl`), and
  **11** test `.cpp` files under `Source/GrandpaNight/Tests/`.

### 1.2 The test denominator — 85 declared, 68 run

**Both targets build green.** Editor `Result: Succeeded`; Shipping `Result: Succeeded`, producing
`Binaries\Win64\GrandpaNight-Win64-Shipping.exe` — **180 350 976 B, 30.09 2:09:47**.

**The automation suite has a denominator problem, and it is a prefix filter.**

| | Count | Where |
|---|---:|---|
| Tests declared in `Source/GrandpaNight/Tests/` (11 files) | **85** | re-counted from the `IMPLEMENT_*_AUTOMATION_TEST` macros, this session |
| Rooted `NightWithGrandpa.*` | **69** | — |
| Rooted **`GrandpaNight.*`** — a typo'd prefix | **16** | 8 in `GNAudioDirectorTests.cpp`, 8 in `GNSubtitleTests.cpp` |
| Found by `Automation RunTests NightWithGrandpa` | **68** | `_staging\testrun_pc.log:596` `Found 68 automation tests based on 'NightWithGrandpa'` |
| Completed / passed / failed | **68 / 68 / 0** | counted from that file's own `Test Completed` lines |

**So 17 of 85 do not run under the standard filter.** Of those 17, **16 are the mis-rooted ones
and have never executed at all** — they are the entire audio and voice verification surface. The
17th, `NightWithGrandpa.Menu.Widget.SettingsRenders`, is correctly rooted and *was* run — on
its own, in `testrun_settings_render.log:3086` `Result={Success} … SettingsRenders`.

> ⛔ **`RunTests` matches by prefix and a mismatched prefix is a silent skip.** A skipped test
> does not fail, does not warn, and does not appear in any count. **A green automation run is a
> statement about the tests that were found, never about the tests that exist.** Renaming the 16
> is a pure string edit in two files and needs no engine launch to author. Until it happens,
> "68/68 green" is a statement about 68 of 85.

### 1.1 ⚠ The editor MCP silent-reset fix (SOLVED 2026-09-26)

> **If MCP goes silent again, check this file first.**

The editor would start, bind port 8000, and never enter `FEngineLoop::Tick()` — so it never
served HTTP. Cause: `Saved/Autosaves/PackageRestoreData.json` contained `"RestoreEnabled": true`,
and UE tried to restore **54 autosaved packages on the game thread at startup** and never got
there. Fix: `"RestoreEnabled": false` (autosave files themselves were not deleted; original
backed up to `_staging/PackageRestoreData.json.orig`).

**Proven by A/B/A:** `true` → reset, `false` → `HTTP 200` + `Mcp-Session-Id`, `true` → reset.

Full analysis with six refuted hypotheses: `Research/MCP_EDITOR_8000_DIAGNOSIS.md`.
`rebuild_and_launch.ps1:24-32` re-arms this on every relaunch.

## 2. Build

### 2.1 Toolchain — MSVC is the only working path

MSVC 14.44.35207 (`cl` 19.44.35228), Windows SDK 10.0.22621.0, `/Ox /Ot /GL` compile +
`/LTCG` link, with `bAllowLTCG = true` in **both** `Target.cs` (`GrandpaNight.Target.cs:13`,
`GrandpaNightEditor.Target.cs:13`).

> ⛔ **RETRACTED 2026-10-03 — "full LTO" is REFUTED, not merely unproven.** The earlier wording
> here ("**UNPROVEN** — *no log line shows LTCG running*") is withdrawn and replaced, because the
> question has since been answered against the claim in both directions:
>
> 1. **The project module IS whole-program optimised.** `/GL` appears in **26 of the 98**
>   `.rsp` response files under `Intermediate\Build\Win64\x64\`, `/LTCG` in **3**, `/Ox` and `/Ot`
>   in **25** each.
> 2. **But LTO does not cross the engine boundary.** Of the **1161** objects entering the Shipping
>   link, **1126 are non-LTCG and only 35 are LTCG.** Engine code arrives as those `.obj`, not as
>   libraries, so it is outside the whole-program unit.
> 3. ⚠ **`/O2` appears in ZERO of the 98 response files.** The optimisation flags are `/Ox /Ot`.
>   **"Whole-program optimised" therefore does not mean `/O2` and must never be quoted as if it
>   did.**
>
> **Write it as: "the project module is whole-program optimised; LTO does not span the engine."**
> That is the measured claim. The bare phrase "full LTO" is not to travel into a summary as a
> fact.

> ⛔ **RETRACTED 2026-10-03 — "the Shipping link consumes 22 prebuilt engine import libraries" was
> attributed to the WRONG link.** The Shipping link consumes **123 libraries, of which ZERO are
> engine modules.** The **22** figure belongs to the **Editor** link (`UnrealEditor-*.lib`).
> Pointed at the wrong link, it read as proof that prebuilt third-party code blocks LTO — and that
> inference is exactly what item 2 above replaces with a measurement.

**Clang is a dead end — do not spend time on it.** Both installed versions (19.1.5 from VS2022,
23.1.1 standalone) fail at link time for the same reason: the engine is built with MSVC, and
the symbol `Windows::GetCurrentThreadId` does not exist in the C++ mangling. Analysis:
`BUILD_REPORT.md` §3.1.

### 2.2 The command

```powershell
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat" `
    GrandpaNightEditor Win64 Development `
    -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
```

Or the wrapper `E:\GNight\.buildfix\build-msvc.ps1`, or
**`E:\GNight\_staging\rebuild_and_launch.ps1`**, which is the canonical path.

### 2.3 🔨 THE PROCESS TRAP — a live editor holds the Live Coding mutex

This is the most expensive habit in the project and it will be re-hit otherwise.

A running `UnrealEditor.exe` holds the Live Coding mutex, and **every** UBT invocation after it
fails **in under a second**:

```
Unable to build while Live Coding is active. Exit the editor and game, or press Ctrl+Alt+F11
if iterating on code in the editor or game

Result: Failed (OtherCompilationError)
Total execution time: 0.95 seconds
```
<sub>`_staging/build/ubt_full.log:7`, `:9`, `:10`</sub>

**Read that failure mode carefully, because it is actively misleading:**

- It fails in **under a second** (0.95 s measured) — a real compile never is.
- It reports **zero compile errors**. Nothing is wrong with the code.
- It reports `Result: Failed (**OtherCompilationError**)` — a bucket, not a diagnosis.
- The **exit code 6** quoted in an older session briefing is shell-level; **UBT's log does not
  carry exit codes**, so it could not be confirmed from disk. Treat the log text as the
  verified part.

**Why it happens.** A running `UnrealEditor.exe` holds the mutex. Any UBT invocation issued
while it is alive refuses at the top of the run, before the action graph is built.

**⚠ The trap is the *hand-rolled* build issued after the guarded script, not the script.**
`_staging/rebuild_and_launch.ps1` already does the right thing in the right order:

| Step | Line | What it does |
|---|---|---|
| 1 | `:9-10` | `Get-Process UnrealEditor \| Stop-Process -Force`, then `Start-Sleep -Seconds 6` |
| 2 | `:14` | **then** runs the build |
| 3 | `:18-22` | prints `DLL <n> bytes <date>` — free measurement |
| 4 | `:24-32` | pre-arms `PackageRestoreData.json` to `RestoreEnabled: false` (UTF-16LE, no BOM) |
| 5 | `:35-37`, `:39-51` | relaunches the editor with MCP flags, then polls for a real `HTTP 200` |

**The order, in full: kill → build → relaunch.** Do not use Live Coding for a change that
touches `Build.cs` or module dependencies — a dependency change cannot be hot-patched, and the
editor refuses the whole UBT run rather than doing the part it could.

**Read the result line, not the exit code alone.** `Result: Succeeded` + a plausible wall time
(single digits for a link, tens of seconds for a full compile) is a build. `Failed
(OtherCompilationError)` in under a second means step 1 was skipped.

### 2.4 Latest green build

`_staging/build/ubt_direct.log:53` `Result: Succeeded`; `:54` `Total execution time: 11.17
seconds`. A **link-only** pass: `[1/2] Link [x64] UnrealEditor-GrandpaNight.dll`,
`[2/2] WriteMetadata GrandpaNightEditor.target` — the makefile was invalidated because
`GrandpaNight.Build.cs` had been modified (`ubt_direct.log:7`).

⚠ **This log alone does not prove the new code compiled.** The proof that all four new pairs
(`GNShotDirector`, `GNAudioDirector`, `GNNitCalibration`, `GNUIStatics`) compile *and link* is a
separate 42-second pass that reported `Generated code is up to date.` / `Target is up to date` /
0 actions (`C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:41-43`).

⚠ **`Log.txt` is overwritten by every UBT run.** The link pass's own log did not survive.
`ubt_direct.log` and `ubt_full.log` are stdout redirections and are all that is left.
**Always redirect UBT output to a file.**

### 2.5 Seven build defects — the traps

From `BUILD_REPORT.md` §0.12.3. The two *opposite* rules are the whole lesson:

- **`TObjectPtr` is a STRONG handle — test it as a pointer.** It has no `IsValid()`; `if (Comp)`
  is the test. (row c)
- **`TWeakObjectPtr::operator bool` is DELETED in 5.8** — `WeakObjectPtr.h:276`,
  `explicit operator bool() const = delete;` — so it needs **`.IsValid()`**. (row d)
- **A missing `Build.cs` entry is a LINK error, not a compile error.** (row g) Every `.cpp`
  compiles clean, IntelliSense is silent, header review is silent, and the only instrument that
  ever finds it is the linker reporting `LNK2001`. **This is the row to remember** — it escapes
  source review entirely.

### 2.6 DLL size — retired figures

⛔ **1 007 616 B, mtime 2026-09-27 14:33:13** is the current figure. **Retired, do not cite:**
`700 416` (26.09 13:41:18) and `701 440` (no source at all). Also retired: `459 264`
(25.09 21:25:39). Provenance: `BUILD_REPORT.md` §0.12.2.

⚠ **The bytes themselves were not re-measured** in that pass — no filesystem-metadata tool was
available (third pass running). mtime is confirmed by two logs; size is not. Close it with
`Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select Length, LastWriteTime`
— or just read it from the next `rebuild_and_launch.ps1` run, which prints `DLL <n> bytes <date>`
itself (`:18-22`).

## 3. Crash inventory — 7 bundles on 28.09, 15 by 30.09

`Saved/Crashes/` held **7 real bundles** when this section was written
(`glob Saved/Crashes/*/CrashContext.runtime-xml` → exactly 7). **By 30.09 the count was
re-measured at 15, each with a `.dmp`.** The honest formulation is **"stable AFTER the startup
crashes of 14.09"**, not "there were no crashes."

⚠ **The two counts are both correct for their dates and the heading now says so.** Do not
inherit either number — recount. `AGENTS.md` §4 currently says 15 and carries this warning.

| Time | `CrashType` | Message / artefact |
|---|---|---|
| 14.09 02:27 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` reading `0x0b8` |
| 14.09 02:38 | `Assert` | `Fatal error: PipelineStateCache.cpp] [Line: 730]` |
| 14.09 02:51 | **`GPUCrash`** | `D3D12.0.2026.09.14-02.51.07.nv-gpudmp`, `D3DDeviceRemovedReason -2005270522` |
| 14.09 03:02 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` reading `0x0` |
| 14.09 03:14 | **`GPUCrash`** | `D3D12.0.2026.09.14-03.14.52.nv-gpudmp`, `-2005270522` |
| 15.09 10:07 | `Ensure` | `InvocationList[ CurFunctionIndex ] != InDelegate` — `ScriptDelegates.h:1551` |
| **26.09 05:03** | **`Assert`** | the seventh, newest, and the only one after 15.09 |

> ⚠ **The seventh bundle changes the diagnosis, not just the count.** It has `RHI.DRED=true`,
> whereas **both** GPU dumps were taken **with Aftermath but without DRED**
> (`RHI.DREDHasBreadcrumbData=false`) — which is exactly why there are no command-list
> breadcrumbs and no allocation history, and why the cause is undetermined after 12 days. The
> old claim "DRED was never enabled" is **wrong**; what is true is that **the two dumps that
> would have settled it were taken before DRED was enabled**, and that the later session
> enabled it and did not crash.
> Both dumps read as **`DEVICE_HUNG`** (`-2005270522` = `0x887A0006` as unsigned 32-bit), not
> as a page fault.
>
> The 15.09 `Ensure` is closed by the `IsAlreadyBound` guard at `GNThreat.cpp:51-57`, which
> **compiled 25.09 but has never been verified in PIE** (`BUILD_REPORT.md` §1.3).
> The 17-hour session in `rt_evidence.md` §45/§73 is real, and it began **after** the GPU
> crashes.

### 3.1 Decoding the two `.nv-gpudmp` — the highest-value unblocked step

The decoder was believed missing for eleven days. **It is installed:**

```powershell
$af = 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe'
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000\D3D12.0.2026.09.14-03.14.52.nv-gpudmp"
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp"
```

**Two commands, two minutes, no engine launch, no config change.** Until this runs, the
17-hour stability session rests on "stable after the startup crashes", not "no crashes".

## 4. The git recovery repo

**`E:\GNight` is a git repository.** Its `.gitignore` states its own purpose in its header:
recovery of authored work — C++, config, cooked content, docs, and the scripts that generated
the content. It is **not** an archive of every byte on the machine; everything excluded is
either regenerated by a command in the repo or downloadable from a source the docs already
record.

**"If you add a path, put the reason next to it. 'Excluded' is a claim that someone can
reconstruct it; without a reason it is just data loss."**

Notable exclusions and their stated reasons:
- `Saved/` — editor runtime state, with `!Saved/shots/` kept deliberately as visual evidence.
- `.tools/`, `.tts/` — ~26 GB of re-fetchable llama.cpp / Qwen / Ollama weights.
- `Plugins/**/Binaries/`, `*.dll`, `*.zip` — re-installable from the NVIDIA package recorded
  at `DefaultEngine.ini:308-311`.
- `Audio/Rendered/*.wav`, `Audio/Raw/`, `Audio/QUARANTINE_NONSHIPPABLE/` — the `.md` reports
  that *measure* the masters stay tracked, so the evidence survives without ~740 MB of bulk.
  **The four `NO`-status commercial tracks must not be in the repo either — the repo is shared.**
- `Audio/Voice` WAVs **are** tracked (the TTS output is the source of truth, not an
  intermediate).

⚠ `Content/` is **not** independently restorable: `_staging/animfix/BP_WIRING_PLAN.md:475` records
that there is no `git checkout` for it and the backup is the only restore point.

## 5. Other tooling

- **Blender 5.2 + blend-ai MCP:** TCP server on `127.0.0.1:9876`. The `execute_blender_code`
  sandbox blocks `os`, `subprocess`, `open()` — scripts are bpy/bmesh/mathutils/math/json only.
  Scene files: `E:\GNight\Art\WIP\GN_Endo_v*.blend`. See
  [`ai-and-npc.md`](ai-and-npc.md) for the current scene.
- **VLM gate — status changed 2026-09-25.** `ask-eyes.ps1` / `llama-server` are **out of the
  role of mandatory image gate.** The orchestrator now looks at renders with **native vision via
  `read`**. The tool remains available and is described here, but it is no longer blocking.
  - llama.cpp b10950 CUDA 13.3 in `E:\GNight\.tools\llamacpp\`.
  - Launch: `llama-server -m "...Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf" --mmproj "...mmproj-BF16.gguf" -ngl 32 -c 8192 --host 127.0.0.1 --port 8081 --jinja --no-warmup`
  - Request: `E:\GNight\.tools\ask-eyes.ps1 -Image <png/jpg> -Prompt "..."` — it frames the
    image itself (≥1024 px long side, cap 1600), compresses to JPEG q88, POSTs to
    `:8081/v1/chat/completions`, prints the reply.
  - **⚠ Lesson worth keeping:** the first qwen3-vl look at `viewport_v5` showed garbage
    because it was an **unframed viewport** (small model in a corner, random angle), not
    because the scene was bad. **Before any render goes on trial: `view_selected` + MATERIAL
    shading.** This rule did not expire with the gate.
  - **VRAM policy:** 8 GB. With UE5 open, llama.cpp offloads the layer tail to RAM (32/36 on
    GPU) and works. Heavy inference → close UE5.
  - Ollama is kept as a fallback for text LLMs (`E:\GNight\.tools\ollama\`), but **vision via
    Ollama does not work in v0.34** — the Modelfile does not support mmproj. Vision = llama.cpp only.
- **MediaPipe venv:** `E:\GNight\.tools\mp-venv\Scripts\python.exe` (mediapipe 0.10.35;
  import `from mediapipe.tasks.python import vision`; `.task` model at
  `E:\GNight\.tools\face_landmarker.task`). Used for 478 landmarks of `antag.png` →
  `Art\WIP\antag_landmarks.txt`.
- **TTS — ⛔ the model label was wrong.** The 44 voice lines in `E:\GNight\.tts\` / `Audio\Voice`
  are **VoxCPM2, not XTTS-v2** (established by SHA256). Streamed WAV from disk in
  `GNVoiceSubsystem`. Do not regenerate without reason, and **do not cite the XTTS licence**
  — see `licensing-and-provenance.md`.
- **Proxy:** `http://127.0.0.1:4444` for all external downloads (`curl -x`). GitHub/HF/PyPI work
  through it.
- **HF token, if needed:** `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` (access to unsloth repos).

## 6. Quick commands

```powershell
# Blender (via MCP blend-ai) — is the TCP port alive?
(Test-NetConnection 127.0.0.1 -Port 9876).TcpTestSucceeded

# UE5 editor MCP (should be listening on :8000)
(Test-NetConnection 127.0.0.1 -Port 8000).TcpTestSucceeded

# AUDIT: cvar live? — a boot log CANNOT establish this in either direction.
#         The only correct method is SearchCVars <name> in the editor console.
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'Set CVar \[\[t\.Streamline|dummy variable created'

# AUDIT: the real NVIDIA plugin picture (evidence for rendering-and-dlss.md)
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'PluginBaseDir|DLSS supported|lowLatencyAvailable|NGX DLSS Feature'

# AUDIT: how many assets actually exist (306 .uasset + 4 .umap)
Get-ChildItem E:\GNight\Content -Recurse -Include *.uasset,*.umap -File | Measure-Object

# AUDIT: how many crash bundles (7 on 28.09, 15 on 30.09 - RECOUNT, do not inherit)
Get-ChildItem E:\GNight\Saved\Crashes -Directory | Measure-Object

# Decode the two .nv-gpudmp — TWO COMMANDS, TWO MINUTES, no engine launch (§3.1)
$af = 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe'
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000\D3D12.0.2026.09.14-03.14.52.nv-gpudmp"
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp"

# BUILD — kill the editor FIRST (Live Coding mutex: 0.95 s, zero compile errors)
& "E:\GNight\_staging\rebuild_and_launch.ps1"   # kill -> build -> relaunch, the canonical path
# manual equivalent: Stop-Process -Name UnrealEditor -Force; Start-Sleep 6; then Build.bat … -WaitMutex -2022

# llama-server eyes (if it died)
Start-Process -FilePath "E:\GNight\.tools\llamacpp\llama-server.exe" -ArgumentList "-m","E:\GNight\.tools\ollama\gguf\Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf","--mmproj","E:\GNight\.tools\ollama\gguf\mmproj-BF16.gguf","-ngl","32","-c","8192","--host","127.0.0.1","--port","8081","--jinja","--no-warmup" -WindowStyle Hidden

# Download / state
Get-Content E:\GNight\.tools\ollama\dl-status.txt -ErrorAction SilentlyContinue
Get-Content E:\GNight\.tools\llamacpp\server.log -Tail 12 -ErrorAction SilentlyContinue
```
