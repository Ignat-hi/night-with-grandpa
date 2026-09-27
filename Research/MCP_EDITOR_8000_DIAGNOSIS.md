# MCP_EDITOR_8000_DIAGNOSIS.md — UE editor MCP: SOLVED

## ✅ ROOT CAUSE AND FIX (found 2026-09-26, verified 3x by A/B/A testing)

**The editor was stalling in UE's package-restore-on-startup, before its tick loop
ever began.** The fix is one flag, and **no autosave data was deleted**:

```
E:\GNight\Saved\Autosaves\PackageRestoreData.json
    "RestoreEnabled": true   ->   "RestoreEnabled": false
```

The original file is backed up at
`E:\GNight\_staging\PackageRestoreData.json.orig`.

### Proof (A/B/A, same probe each time)

| State | Result |
|---|---|
| `RestoreEnabled: true`, all 54 autosave files present | **reset** — connection forcibly closed, no HTTP response |
| `RestoreEnabled: false`, all 54 autosave files **still present** | **ALIVE — 133 bytes, `HTTP/1.1 200`, `Mcp-Session-Id: a2107e...`** |
| `RestoreEnabled: true` again (files untouched) | **reset** — confirms causation, not correlation |

The autosave `.uasset`/`.umap` files are all still on disk. Only the *attempt to
restore them at boot* was disabled.

### The mechanism

`PackageRestoreData.json` listed a package to restore:

```json
{
  "RestoreEnabled": true,
  "Packages": [ { "PackagePathName": "/Game/LS_EditorProbe_EventTrack",
                  "AutoSavePath": "Game/LS_EditorProbe_EventTrack_Auto2.uasset" } ]
}
```

On startup UE tried to restore that package (and reconcile the other 53 autosaves
against their source assets) **on the game thread, during init**. That work never
completed, so the editor never reached `FEngineLoop::Tick()`. Because
`FHttpServerModule::Tick()` is what accepts and services MCP connections, the socket
was bound by the OS but never processed — which produced the whole misleading
symptom set: `http=000` with zero headers, the `CloseWait` socket, the frozen log
after Slate font loading, and a window that still answered `WM_NULL` (Win32 pumps
messages on its own thread).

The 54 autosaves include three ~77 MB copies of `GN_Grandpa` and ~74 MB copies of
`antag_face_4k` / `antag_eye_mask_4k`, plus five `L_ParkNight_Auto*.umap` level
autosaves. Rehydrating that much data on the game thread at boot is what wedged it.

### Confirmed working after the fix

- `tools/list` returns **1966 chars** through the real client
  (`E:\GNight\_staging\unreal_mcp_lib.ps1`) on `127.0.0.1:8000`.
- The editor now **auto-loads the startup map**, which is the line that was absent
  from every failed session:
  ```
  LogUnrealEdMisc: Loading editor; pre map load, took 11.602
  Cmd: MAP LOAD FILE="E:/GNight/Content/GrandpaNight/Maps/L_ParkNight.umap"
  LogAudio: Display: Audio Device (ID: 1) registered with world 'L_ParkNight'
  LogLoad: (Engine Initialization) Total time: 12.61 seconds
  ```
- `postInitActivity` went from `0` to `12`.

### If it ever regresses

`Saved\Autosaves` is rewritten by the editor, so a future session can re-enable
restore. Check this file first. To clear it permanently instead of disabling it,
delete `Saved\Autosaves` (the autosaves are transient editor state, not project
content — the real assets are in `Content\`).

Note: the vanilla control project never showed this bug because it had no
`Saved\Autosaves` directory at all — which is exactly why it worked.

---

# Historical record — the diagnosis path (kept so it is not repeated)

Six plausible theories were tested and eliminated before the real cause was found.
Each was tested directly rather than assumed.

## Symptom (as originally observed)

The UE 5.8 editor starts, fully initialises, and binds the MCP port. Nothing ever
answers an MCP request.

- `LogModelContextProtocol: Starting MCP server on port 8000` ✅
- `LogHttpListener: Created new HttpListener on 127.0.0.1:8000` ✅
- `LogHttpServerModule: All listeners started` ✅
- `Engine is initialized. Leaving FEngineLoop::Init()` ✅
- All 25 MCP toolsets register, ending at `(25 toolsets discoverable via list_toolsets)` ✅
- `Test-NetConnection 127.0.0.1 -Port 8000` → `TcpTestSucceeded = True` ✅
- `Get-NetTCPConnection -LocalPort 8000` → owned by the editor's own PID ✅

But every request gets **HTTP 000 — zero response headers, zero body bytes.**
`initialize` never returns a session id, so no MCP tool can be called.

## What the editor is doing (all verified)

- The process stays **alive**, `Responding=True`, and burns ~27-30% of one core.
- Thread dump: exactly **one** thread `Running`, all others `Wait / UserRequest`.
  That is a busy game thread, not a deadlock.
- No modal dialog: window enumeration over the process finds only
  `UnrealWindow` (visible, enabled) plus hidden `MSCTFIME UI` / `IME` windows.
- The log stops growing (byte delta 0 across 10 s). Its final line is always
  `LogDerivedDataCache: Maintenance finished in +00:01:09.049` about 3 min after
  start. An idle editor goes quiet here, so this is not a crash point.
- No `Fatal error`, no `RequestExit`, no `LogExit`, no new crash bundle, no GPU
  crash, no `LogRHI` fault.
- Not out of memory: 21.7 GB of 31.7 GB RAM free. No `Resource-Exhaustion-Detector`
  events. No Application-log errors in the window.
- The session survives: it is not killed externally.

## The decisive experiment (raw TCP, no HTTP client)

`E:\GNight\_staging\raw_mcp2.ps1` opens a `System.Net.Sockets.TcpClient` to
127.0.0.1:8000, writes a **complete, valid** MCP `initialize` request with a
matching `Content-Length`, and reads raw bytes. This bypasses curl, the WinINET
proxy, and any HTTP library.

Result:

```
TCP connect OK
sent 316 bytes (headers+body)
read threw: ... existing connection was forcibly closed by the remote host
*** STILL nothing back ***
```

**The editor accepts the TCP connection and then forcibly closes it.** It is not
an HTTP-layer or client-side problem: the socket is reset by the remote host before
any response byte is written.

Note: an earlier probe of mine was invalid — it declared `Content-Length: 118` but
truncated the JSON body, so the reset it produced was correct server behaviour. The
conclusion above rests only on the **well-formed** request in `raw_mcp2.ps1`.

## Control test — the host and loopback are fine

Zen DDC (`[::1]:8558`, which the log confirms is up) answers raw HTTP immediately
from the same script and the same shell:

```
Zen DDC: GOT 114 bytes -> HTTP/1.1 404 NOT FOUND | Content-Length: 23 | Content-Type: te
```

A `404` for `/` is a perfectly valid response. So:

- raw sockets work,
- loopback works,
- the PowerShell raw-socket code is correct,
- and **only UE's MCP listener resets.**

## Theories tested and ELIMINATED (do not repeat these)

1. **"The editor hangs before map load."** Wrong. In the healthy logs
   (`MAP LOAD` count 5-10) the map was loaded by an explicit `Cmd: MAP LOAD FILE=...`
   — i.e. **by an MCP call**, not at startup. Every session with `MAPLOAD=0` simply
   never had a map opened, because MCP never answered. Missing `MAP LOAD` is a
   *symptom* of this bug, not its cause. An empty `Untitled` world at startup is
   normal.
2. **"`-ExecCmds=...` wedged it."** Wrong. The sessions that never answered MCP had
   **no** `-ExecCmds`; the sessions that did answer had none either. `-ExecCmds` is
   irrelevant. (Launching without it changed nothing.)
3. **"DLSS / Streamline caused it."** Wrong. `DLSS`, `Streamline` and
   `DLSSMoviePipelineSupport` were all set `"Enabled": false` in the `.uproject`,
   the editor relaunched, and MCP was still dead. Plugins have since been restored
   to `Enabled: true`.
4. **"A proxy is intercepting 127.0.0.1."** Wrong. `NO_PROXY=127.0.0.1,localhost,::1`
   and `ProxyEnable=0`. (The engine also logs `bUseHttpProxy = false`.)
5. **"My MCP client library is broken."** Wrong for the current failure. The library
   at `E:\GNight\_staging\unreal_mcp_lib.ps1` fails, but so does a hand-rolled raw
   socket and so does the direct `unreal_list_toolsets` tool (`fetch failed`). The
   client is not the variable.

## ✅ BISECTED 2026-09-26 (third pass) — it is the PROJECT, not the engine

A vanilla UE 5.8 control project was created and MCP was tested in it. This is the
turning point: **the MCP server works perfectly in a control project on this exact
machine and engine build.**

```
C:\Users\Ignat\AppData\Local\Temp\opencode\MCPCtrl   (vanilla, zero GN code)
  + ModelContextProtocol only        -> HTTP/1.1 200, Mcp-Session-Id: a2107e3a4bf5...
  + AllToolsets                      -> HTTP/1.1 200, Mcp-Session-Id: 51599d9b46b9...
```

Same engine, same plugin binary, same machine, same raw-socket client. **So the
engine install, the MCP plugin, `AllToolsets`, the HTTP stack and the client are all
exonerated.** The fault is inside the NightWithGrandpa project.

### What was eliminated, by direct experiment on GNight itself

Each row: the change was made, the editor relaunched, and the same raw-socket
`initialize` was sent. "reset" = the GNight symptom reproduced.

| # | Change | Result | Conclusion |
|---|---|---|---|
| 1 | `"Modules": []` in the `.uproject` (no `GNCharacter`/`GNThreat`/`GNGameUserSettings`/`GNVoiceSubsystem` at all) | reset | **Not my C++ code** |
| 2 | **All 5 `Config/*.ini` moved aside** (engine defaults only) | reset | **Not the config** |
| 3 | **All 16 `Content/*.uasset` moved aside** (0 assets, full config) | reset | **Not the content** |
| 4 | Plugin list cut to `ModelContextProtocol` + `AllToolsets` only (dropped NVDECElectra, NVCodecs, RivermaxMedia, RivermaxSync, OptiXDenoise, DLSS, Streamline, DLSSMoviePipelineSupport, ExternalGPUStatistics) | reset | **Not the media/NVIDIA plugin set** |
| 5 | DLSS + Streamline enabled *in the control project* | control never finished starting | **Confounded — see below** |

Every one of 1-4 independently reproduced the failure with the other variables left
intact. Together they eliminate the module, the config, the content and the plugin
set. What remains is the project *directory* itself.

### ⚠ Row 5 is a FALSE POSITIVE — do not trust it

Enabling `DLSS`+`Streamline` in the control project appeared to "prove" DLSS was the
cause: the control stopped starting entirely, log frozen at
`LogPluginManager: Looking for enabled plugins target receipt`, CPU pinned at 1.0 s.

That is **not** a DLSS bug. The control project has no compiled `Binaries/` folder and
no `.target` receipt, and the log line it dies on is the plugin module-receipt lookup
itself. The hang is the missing receipt, not the NVIDIA plugin. This was my error:
I changed two variables at once and attributed the failure to the interesting one.

`DLSS` and `Streamline` are **cleared**, on the evidence of row 4 (GNight worked
identically with them disabled).

### The remaining suspect, and the honest state

GNight fails and a vanilla project in the same temp tree succeeds, with the same
plugins, after eliminating module/config/content/plugin-set. The untested differences
between them are:

1. **The `E:\GNight` directory itself** — path length, a stale lock, or a
   `Saved/`/`Intermediate/` state problem. Note GNight *does* have a valid
   `Binaries\Win64\UnrealEditor.modules` (`BuildId 55116800`, mapping
   `GrandpaNight -> UnrealEditor-GrandpaNight.dll`) and a 993 KB
   `GrandpaNightEditor.target`, so the manifests exist.
2. **A plugin that is enabled by default rather than by the `.uproject`** — e.g.
   something in `Config/` was eliminated, but engine-level defaults for a project
   *named* differently, or a `.uprojectdirs`/plugin-search-path difference, was not.
3. **Something in `Saved/`** — the previous sessions' state, recovery data, or an
   autosave/crash-recovery prompt that only GNight has.

Also worth noting: copying only the DLL (no `.modules`) into the control project
produced `LogInit: Warning: Incompatible or missing module: GrandpaNight` and the same
freeze. So a **module that cannot be resolved appears to produce this exact symptom**.
GNight's own manifest is valid, but this raises the strongest single hypothesis yet:

> **Hypothesis (untested): GNight's module fails to initialise at load time, and the
> editor stalls while loading it — before the tick loop starts.** This is consistent
> with every observation, including the `CloseWait` socket (accepted, never serviced)
> and the frozen log immediately after Slate font loading.

### Cheapest next probes for that hypothesis (in order)

1. **Move `E:\GNight\Saved` aside** and relaunch. Recovery state and autosaves are
   per-project and would not exist in the control. This is one `Move-Item`.
2. **Copy the whole project to a short path** (e.g. `E:\GN`) and launch there. Rules
   out path length and any `E:\GNight`-specific path assumption in a plugin.
3. **Bisect the module by disabling classes**: temporarily rename
   `GNCharacter`'s constructor body (the `InitializeInputBootstrap()` call added today
   is the newest code in the module and the only recent structural change to a
   constructor) and relaunch. If the editor starts, that call is the trigger — note it
   runs `CreateDefaultSubobject` in a constructor, which is legal but is the newest
   thing in the module.
4. **Build with the module emptied** (keep the module declared, delete every
   `.cpp` body) to confirm the module is the trigger rather than the project dir.
5. Install WinDbg or `procdump` and read the stalled thread's stack. Everything above
   is inference; a stack would settle it outright.

### Reproduction scripts added this pass

- `E:\GNight\_staging\ctrl_test.ps1` — vanilla control project, MCP probe (the proof
  the engine is fine).
- `E:\GNight\_staging\nohooks_test.ps1` — kills RTSS/Afterburner/ThrottleStop/
  FanControl then probes (negative; hooks exonerated).
- `E:\GNight\_staging\verbose_mcp.ps1` — verbose HTTP log categories + raw probe
  (showed the connection produces zero log lines).
- Control project lives at
  `C:\Users\Ignat\AppData\Local\Temp\opencode\MCPCtrl` — safe to delete.

### Housekeeping after the bisection

GNight was verified fully restored afterwards: 12 `"Name"` entries in the
`.uproject` with `GrandpaNight` present, 5 `Config/*.ini`, 16 `Content` assets,
`UnrealEditor-GrandpaNight.dll` 622,592 bytes, and both ini edits from this session
intact (`AudioMaxChannels=32` at line 26, `DefaultAudioCompressionType=PCM` at
line 423).

## What is still open

### ⚠ NARROWED FURTHER 2026-09-26 (second pass): the game thread never ticks

Two further experiments, both with negative results for the theories they tested, but
which produced a hard fact.

**Experiment A — verbose HTTP logging.** Relaunched with
`-ExecCmds="LogHttpServerModule Verbose, LogHttpConnection Verbose, LogHttp Verbose"`,
then opened a raw TCP connection and sent a valid `initialize` request.

- The verbose categories took effect (the module logged its normal
  `Starting all listeners...` / `All listeners started` at `Verbose`).
- The connection produced **ZERO new log lines** — not even an accept.
- Conclusion: the reset happens **below** `LogHttpConnection`'s threshold, i.e. the
  game thread never reaches the listener's accept loop at all.

**Experiment B — the window message pump is alive.** `SendMessageTimeout(WM_NULL)`
to the editor's main window **responded within 3 s** (`result=0`). So the process is
not frozen and Win32 is pumping messages for it.

**The decisive observation — thread states and the frozen log.** Sampled repeatedly,
with the editor sitting idle after `Engine is initialized`:

- **Every** thread is `Wait`. The busiest (`tid=31628`, `PriorityLevel=AboveNormal`)
  is `Wait / ExecutionDelay` (a Win32 **Sleep**) and holds the most CPU.
- The rest are `Wait / UserRequest` — blocked on a wait handle.
- **The log is frozen**: over a 30 s window, `NightWithGrandpa.log` grew by
  **0 bytes / 0 lines**, while the process still burned **~4.4 s of CPU per 15 s
  (~29 % of one core)**.
- The audio mixer *did* start (`LogAudioMixer: Starting AudioMixerPlatformInterface::RunInternal()`,
  `FAudioDevice initialized with ID 1`) — but that runs on its **own** audio thread, so
  it is not evidence that the main loop is turning.

**Conclusion.** The engine completes `FEngineLoop::Init()` (the log's last lines are
Slate font loads on the game thread) and then **never enters `FEngineLoop::Tick()`**.
Because the HTTP listener is only serviced from that tick
(`FHttpServerModule::Tick()` → `HttpListener.cpp:173-175` state machine), the MCP
socket is accepted by the OS but never processed. That single fact explains every
symptom at once: no MCP replies, no map load, no `Tick`/`Render thread`/`FScene` log
lines, no frames, and a window that still answers `WM_NULL`.

The CPU that keeps accruing while every thread is asleep belongs to a
timer-driven `ExecutionDelay` loop (DDC maintenance and/or a Zen/shader worker),
**not** to the stalled game thread. It is a symptom of the idle editor, not the cause.

`FHttpServerModule::Tick()` (`HttpServerModule.cpp:187`) is gated on
`Impl->bHttpListenersEnabled`; that flag is only cleared by `StopAllListeners()` from
`ShutdownModule()`. The log never shows the stop lines, so the module looks alive —
but this could not be confirmed at runtime: **no `cdb`/`procdump` on this machine and
no `Windows Kits\10\Debuggers` directory**, so the flag and the game thread's stack
cannot be read directly.

### Theories tested and ELIMINATED (do not repeat these)

Six now, not five. Each was tested directly and each is disproven:

1. **"The editor hangs before map load."** Wrong. In the healthy logs
   (`MAP LOAD` count 5-10) the map was loaded by an explicit `Cmd: MAP LOAD FILE=...`
   — i.e. **by an MCP call**, not at startup. Every session with `MAPLOAD=0` simply
   never had a map opened, because MCP never answered. Missing `MAP LOAD` is a
   *symptom* of this bug, not its cause. An empty `Untitled` world at startup is
   normal.
2. **"`-ExecCmds=...` wedged it."** Wrong. The sessions that never answered MCP had
   **no** `-ExecCmds`; the sessions that did answer had none either. Relaunching both
   with and without it changed nothing.
3. **"DLSS / Streamline caused it."** Wrong. `DLSS`, `Streamline` and
   `DLSSMoviePipelineSupport` were all set `"Enabled": false` in the `.uproject`,
   the editor relaunched, and MCP was still dead. Plugins have since been restored
   to `Enabled: true`.
4. **"A proxy is intercepting 127.0.0.1."** Wrong. `NO_PROXY=127.0.0.1,localhost,::1`
   and `ProxyEnable=0`. (The engine also logs `bUseHttpProxy = false`.)
5. **"My MCP client library is broken."** Wrong for the current failure. The library
   at `E:\GNight\_staging\unreal_mcp_lib.ps1` fails, but so does a hand-rolled raw
   socket and so does the direct `unreal_list_toolsets` tool (`fetch failed`). The
   client is not the variable.
6. **"RTSS / Afterburner / ThrottleStop / FanControl are hooking and suspending the
   editor."** Wrong, though this was the most plausible theory yet. A desktop-wide
   window sweep found `ThrottleStop 9.7.3` holding a hidden `#32770` dialog, and the
   whole stack was running from `RTSSHooksLoader64` (a DLL injector into GPU apps):
   `MSIAfterburner` 6592, `RTSS` 7272, `RTSSHooksLoader64` 7864, `ThrottleStop` 7036,
   `FanControl` 12228. **All five were killed and the editor relaunched** — it still
   initialised and still never ticked (`postInitActivity=0`), and MCP stayed dead.
   The same symptom persists with no hook utility running at all.

### What the process is *not* doing

- Not OOM: 21.7 GB of 31.7 GB RAM free, no `Resource-Exhaustion-Detector` events, no
  Application-log errors.
- Not externally killed: no crash bundle, no `Fatal error`, no `RequestExit`, no
  `LogExit`, and the process survives indefinitely.
- Not blocked by a modal: window enumeration finds only the main `UnrealWindow`
  (visible, enabled) plus hidden `MSCTFIME UI` / `IME` helpers — for the editor
  process *and* desktop-wide.
- Not socket interception: `Get-NetTCPConnection` shows **only** the editor PID bound
  to `127.0.0.1:8000`, no other listener in 7999-8010, and Zen DDC answers raw HTTP
  from the same script and shell.

### A detail worth knowing: the socket goes to `CloseWait`

While a probe is connected, the accepted socket shows as `CloseWait` on the editor
side. `CloseWait` means **the remote end closed first and the local side never called
`close()`** — i.e. UE accepted the connection into its queue and then never processed
or reaped it. That is exactly what "the tick loop that would service the listener never
runs" looks like from the OS side, and it is independent confirmation of the
conclusion above.

## Consequence for the rest of the project

PIE verification is blocked: no map can be opened, no PIE session started, no
screenshot taken, and no `SearchCVars`/slate tool called. That gates the evidence for
goal items 2, 5, 6, 7 and the Grandpa visual work.

Work that is **not** blocked and was completed anyway:
- `AGNCharacter` input-ordering fix (constructor-time `CreateDefaultSubobject`).
- `UGNGameUserSettings` master loudness, plus the `RevertHDROutputCalibration`
  `bSaved*` compile error. See `Research/AUDIO_MASTERING.md`.

## Reproduction scripts

- `E:\GNight\_staging\raw_mcp2.ps1` — raw TCP probe, well-formed request. The key one.
- `E:\GNight\_staging\raw_mcp.ps1` — same, but the original (truncated-body) version.
  Kept only to document the invalid earlier probe; do not trust its conclusion.
- `E:\GNight\_staging\probe_mcp.ps1` — launches the editor, polls engine init, then
  enumerates all top-level and child windows looking for a blocking modal.
- `E:\GNight\_staging\isolate_dlss.ps1` — the DLSS-disabled experiment (negative).
- `E:\GNight\_staging\cmdtest.ps1` — commandlet smoke test. Note: it left a stray
  `UnrealEditor-Cmd.exe` holding the game DLL and causing link failures; kill it
  before building.
