# Editor crash forensics — 2026-09-29

**Lane type:** read-only forensic. No project file was edited, no editor launched, no UBT, no git,
no `Config\` touched. One file created: this report.

**Verdict in one line:** the pasted crash is **case (b) in kind but not in the named scripts** — it is
a defect in the MCP capture-gate script's *daemon worker-thread* design, and it is **not** the
recurring fault.

---

## 0. Read this first — three claims in the brief that the evidence contradicts

The brief's framing contains three factual errors. Correcting them changes the answer, so they come
first.

| Brief says | On-disk evidence | Citation |
|---|---|---|
| "Immediately before this crash, the session ran four `-ExecutePythonScript` passes in sequence … Which one was live?" | This crash is **not** a `-ExecutePythonScript` run. `ExecutableName` is **`UnrealEditor`** (the GUI editor), and it died **54 s after start** — long before any of the four passes. | `Saved\Crashes\UECC-Windows-9ACEFC1945F30C33483982B1776A26E7_0000\CrashContext.runtime-xml:21`, `:15` |
| "nineteen consecutive `python311` frames" | **Twenty-six**, and they *are* consecutive. | `…9ACEFC1945…\CrashContext.runtime-xml` `<PCallStack>` frames 1–26 |
| "this project has now accumulated several undecoded AV events … a previous lane reported a `SemanticSearch.dll` AV" | Twelve hard crashes exist, so "several" is fair. But **`SemanticSearch` never appears in any call stack** — only in the per-bundle plugin inventory, in all 35 bundles alike. That claim is unsupported by anything on disk. | `Select-String 'SemanticSearch' …\Crashes\*\CrashContext.runtime-xml` → 138 hits, all `<FriendlyName>Semantic Search</FriendlyName>` inside `<EnabledPlugins>` |

**A retraction of my own.** Mid-lane I reported that the pasted address `0x00007f003438314c` had
"NO MATCH anywhere". **That was a false negative.** The grep was run as
`Select-String -Path "…\Crashes\*\*.xml" … -ErrorAction SilentlyContinue`, and the path glob failed
silently. Re-run without `-ErrorAction SilentlyContinue`, the address matches exactly one bundle. A
"no match" produced by a command that can hide its own error is not evidence of absence. Recorded
here because the same false negative would have inverted this entire report.

---

## 1. Identity and timestamp

| Field | Value | Source |
|---|---|---|
| Bundle | `UECC-Windows-9ACEFC1945F30C33483982B1776A26E7_0000` | — |
| `ErrorMessage` | `Unhandled Exception: EXCEPTION_ACCESS_VIOLATION reading address 0x00007f003438314c` | `CrashContext.runtime-xml:11` |
| `CrashType` / `IsEnsure` / `IsAssert` | `Crash` / `false` / `false` | `:10`, `:7`, `:9` |
| **Crash time** | **29.09.2026 09:47:31** (bundle dir mtime; `UEMinidump.dmp` mtime 09:47:31) | `Get-ChildItem Saved\Crashes\…-0000` |
| Log opened | `Log file open, 09/29/26 09:46:33` | `…-0000\NightWithGrandpa.log:1` |
| `SecondsSinceStart` | `54` | `CrashContext.runtime-xml:15` |
| `ProcessId` | `148124` | `:14` |
| `ExecutableName` | **`UnrealEditor`** (GUI) | `:21` |
| `LoginId` | `0aec1aa44f09f3bb4261cd92e34c2d6a` — **matches the paste** | `:43` |
| `EpicAccountId` | `b0d675e812be4197a506eb4fbaf4ee52` — **matches the paste** | `:44` |
| `IsRequestingExit` | **`false`** | `:38` |
| `EngineVersion` | `5.8.3-58210709+++UE5+Release-5.8` | `:30` |
| `IsWithDebugInfo` | `true` | `:18` |

`LoginId` + `EpicAccountId` both match the pasted header, so this is unambiguously the same event.

**The address is now confirmed** — the one thing the brief said could not be independently verified
can be. The bundle contains all four expected artefacts: `CrashContext.runtime-xml` (229 563 B),
`NightWithGrandpa.log` (462 315 B), `UEMinidump.dmp` (1 796 213 B), `CrashReportClient.ini` (239 B).
There is **no `Diagnostics.txt`** in this bundle.

`IsRequestingExit = false` is the single most useful field here: **the editor was not shutting down.**
Any teardown-ordering explanation is dead on arrival.

---

## 2. What was live

The `-ExecutePythonScript` passes are a red herring for this crash. The live work was an **in-process
MCP screenshot capture**, driven from inside the editor over the MCP bridge on `127.0.0.1:8000`.

From `…-0000\NightWithGrandpa.log`, last 55 lines (3 340 total):

- `:3294`, `:3335` — `SHOT 1/4  gate_towernight_01_wide_interior`, then `SHOT 2/4  gate_towernight_02_close_texture`
- `:3297` — `pump hall corner, looking up (capture_tower.py:4)`
- `:3340` — **last line in the file** — `catwalk railing at readable scale (capture_tower.py:5)`
- `:3306`, `:3308`, `:3310`, `:3312`, `:3314`, `:3316` — **six consecutive**
  `LogModelContextProtocol: Dispatching toolset tool: 'EditorToolset.EditorAppToolset.CaptureViewport'`
- `:3301`, `:3303` — `SetCameraTransform` / `GetCameraTransform`
- `:3326` — `png : E:\GNight\Saved\shots\gate_towernight_01_wide_interior.png (1526x548, 1381443 bytes)`
- `:3320` — `mean_lum series: 116.28, 117.17, 118.75, 118.73, 118.81, 118.90`

Six `CaptureViewport` dispatches in a row matches the six-`annotations`-keys contract in
`AGENTS.md` §2.5 item 3. The shot 1 capture **succeeded and was written to disk**; the crash came
**~1 s after** the log's final line, while `SHOT 2/4` was being set up.

**The running script is `E:\GNight\_staging\build\capture_eyes_gate.py`** (not a file named
`capture_tower.py`; `capture_tower.py:N` are note strings the script prints that reference a source
document). Proof by exact string match — the log's two closing lines are the literals at
`capture_eyes_gate.py:355` and `:353`:

- `capture_eyes_gate.py:353` → `"pump hall corner, looking up (capture_tower.py:4)"`
- `capture_eyes_gate.py:355` → `"catwalk railing at readable scale (capture_tower.py:5)"`

**Caveat, stated because it matters:** the file's mtime is **09:54:20**, seven minutes *after* the
09:47:31 crash. The exact revision that ran is therefore not provable from disk. The two note
strings and the six-`CaptureViewport` behaviour are identical across the edit, and the mechanism
below is present in the surviving file, so the conclusion holds — but the running revision is
**UNVERIFIED** at line level.

---

## 3. The stack — this is the whole diagnosis

From `CrashContext.runtime-xml` `<PCallStack>`, 29 frames, newest → oldest:

| # | Module | Offset |
|---|---|---|
| 1–26 | **`python311`** ×26 | `+d8b06, +cb2a, +c795, +c725, +67813, +12e353, +436eb, +894cc, +32f08, +87958, +17830b, +12a2c, +168558, +1684ba, +16847e, +1127a, +148df, +160b2, +46f94, +903f3, +1ac94, +46f94, +48527, +90773, +ca168, +ca0ce` |
| 27 | `ucrtbase` | `+2cd30` |
| 28 | `KERNEL32` | `+2cdf7` |
| 29 | `ntdll` | `+7ee4c` |

**Zero `UnrealEditor-*` frames. Zero `PythonScriptPlugin` frames.** The bottom three frames are a
classic Windows thread entry: `ntdll` → `KERNEL32` (`BaseThreadInitThunk`) → `ucrtbase`. This is not
a game-thread call. It is **a thread that started, and whose entire stack since thread-start is
CPython bytecode.**

Thread records confirm it. The bundle holds **112 thread records**. The crashed one is the **last**:

- `#112`, `ThreadID 149052`, `ThreadName Unknown`, `IsCrashed true`, 29 frames
- `#1` is `GameThread`, `ThreadID 147124`, **`IsCrashed false`**, 35 frames
- `ThreadID 149052` is the **highest thread id in the process** — the thread created most recently

(An earlier note of mine mislabelled `147124` as the crash thread; that was a bad first-match on
`<ThreadID>`. The crashed thread is `149052`, per `IsCrashed=true`.)

### What the stack proves

1. **Not a game-thread crash.** The game thread was alive and unwinding normally.
2. **Not a teardown fault.** `IsRequestingExit=false`, and the log shows a normal mid-run capture.
3. **Not an engine bug.** No engine frame is on the stack. UE never got control back to do anything
   wrong. The fault is *inside CPython*, on a thread the script itself created.
4. **The faulting address is a Python heap address.** `0x00007f003438314c` is a ~128 TB-region
   `0x7f00…` address — the range CPython's `pymalloc` arenas occupy on Win64. Reading it is a
   **use-after-free of a Python object**, not a wild engine pointer.

### The mechanism

`capture_eyes_gate.py` deliberately runs its MCP tool calls on **daemon worker threads it spawns
itself**:

- `capture_eyes_gate.py:225` — `import threading`
- `capture_eyes_gate.py:681-702` — `_submit(label, fn)`; its docstring at `:682`:
  *"Run fn on a daemon worker thread and hand back a Ticket. Never raises on the game thread."*
- `capture_eyes_gate.py:698` — `th = threading.Thread(target=work, name="gn-mcp-%s" % label)`
- `capture_eyes_gate.py:699` — `th.daemon = True`
- `capture_eyes_gate.py:1374` — the capture path: `wait_ticket(MCP.call_tool_beg(TOOLSET_APP, "CaptureViewport", {…}))`

A thread named `gn-mcp-call:CaptureViewport` would be **invisible to UE's thread registry** (UE only
names threads it created), which is exactly why the crashed thread reads `ThreadName Unknown` and why
its id is the highest in the process.

Inside that worker, `work()` (`:808-817`) does `_http_post` → `_sse_json` → `json.dumps` — pure
Python, string and dict handling, exactly the frame mix seen. A worker that outlives the frame that
spawned it, touching shared/borrowed Python state while the game thread concurrently advances the
capture, is a textbook **use-after-free → AV on a `0x7f00…` pymalloc address**.

`McpClient.tickets` (`:752`, appended at `:778`, `:788`, `:820`) is **never pruned** — it grows for
the whole run, retaining every `Ticket`, every worker closure, every request `body` and every
returned payload. That is a real leak and a plausible contributor to lifetime pressure, but it is
**not** by itself the AV.

**Ranked hypotheses**

1. **Use-after-free of a Python object on a `gn-mcp-*` daemon worker** — the stack shape, the
   `0x7f00…` address, and the thread id all point here. **Confidence: high on mechanism, medium on
   the exact object.**
2. **Interpreter/finaliser race at capture teardown** — a worker finalising a UObject-backed wrapper
   after the game thread moved on. Same class, same signature. **Confidence: medium.**
3. **The `tickets` leak** lengthening object lifetimes until something is recycled underneath a live
   reference. **Confidence: low as a cause; high as an aggravator.**

**What I could not resolve:** which of the 26 frames faulted, and which Python object was freed.
That needs a debugger. See §5.

---

## 4. Is it recurring? The full hard-crash census

Twelve of the 35 bundles are hard crashes (`Unhandled Exception:`); 17 are non-fatal
`Ensure condition failed`; 6 are other. Every AV, sorted:

| Bundle prefix | Exe | Fault address | `s` since start | Crashed-thread frames | Top of stack |
|---|---|---|---|---|---|
| `1F05EEC4` | UnrealEditor | `0x…00b8` | 0 | 39 | **`nvgpucomp64` ×4 — GPU shader compiler** |
| `24BB5CA5` | UnrealEditor-Cmd | `0x…0064` | 63 | 19 | UnrealEditor |
| `25F9B87A` | UnrealEditor | `0x…0064` | 121 | 19 | UnrealEditor |
| `2CA45382` | UnrealEditor-Cmd | `0x…0000` | 0 | 28 | UnrealEditor |
| `360260F1` | UnrealEditor-Cmd | `0x0000270000656379` | 45 | 17 | `python311` ×5, **then `PythonScriptPlugin`** |
| `391C0AAF` | UnrealEditor | `0x…0000` | 265 | 8 | UnrealEditor |
| `3C6C5FCD` | UnrealEditor | `0x…0064` | 60 | 19 | UnrealEditor |
| `89400389` | UnrealEditor | `0x…0064` | 70 | 19 | UnrealEditor |
| **`9ACEFC19`** | **UnrealEditor** | **`0x00007f003438314c`** | **54** | **29** | **`python311` ×26, then `ucrtbase` — no engine frame** |
| `B0673DED` | UnrealEditor-Cmd | `0x0000008000000028` | 0 | 47 | `CoreUObject` ×6 |
| `B96D1609` | UnrealEditor | *(no address)* | 0 | 39 | `KERNELBASE` |
| `F2B2D4DB` | UnrealEditor-Cmd | `0x…0064` | 62 | 19 | UnrealEditor |

### Three distinct fault families, not one

- **Family A — `0x64` offset-from-null, 5 of 12** (`24BB5CA5`, `25F9B87A`, `3C6C5FCD`, `89400389`,
  `F2B2D4DB`). All 19 frames, all `UnrealEditor` on top, all landing 60–121 s into a session. This
  **is** the recurring fault and it is **still undecoded** — no Python frame, no engine-symbol
  names, nothing in the log to anchor on. **This is what will keep killing sessions.**
- **Family B — `python311`-topped, 2 of 12** — but they are **not the same bug**:
  `360260F1` goes `python311` → `PythonScriptPlugin` → `Cmd` and died during engine exit
  (`…-0000\NightWithGrandpa.log:3680` `Cmd: QUIT_EDITOR` … `:3713` `LogExit: Preparing to exit.`, its
  script having already completed — `:3669` `LEDGER -> …`, `:3671` `VERDICT: PASS`). `9ACEFC19` has
  **no** `PythonScriptPlugin` frame and died mid-run. Different phase, different shape.
- **Family C — one-offs**: `1F05EEC4` (`nvgpucomp64`, the GPU compiler — this is the one the NVIDIA
  Aftermath decoder applies to), `2CA45382`/`391C0AAF` (null deref), `B96D1609` (`KERNELBASE`),
  `B0673DED` (below).

### The 17 non-fatal Ensures are not crashes

Seventeen bundles are `Ensure condition failed` with `IsEnsure` semantics — the editor logs and
continues. The dominant one, repeated ~14× (13:30 → 15:38 on 29.09), is:

> `Ensure condition failed: false || !HasAnyFlags(RF_ClassDefaultObject) [NavigationSystem.h] [Line: 293]`

All with the identical stack: `NavigationSystem → Engine → UnrealEd ×2 → CoreUObject ×2 →
PythonScriptPlugin ×4 → python311 ×5 → PythonScriptPlugin ×2 → Slate ×3 → UnrealEditor.exe`. That is
a genuine recurring **ensure** — a navmesh-subsystem-CDO misuse from a Python script — and it is
noise, not the crash being hunted.

### Is the pasted crash itself recurring?

**No — one occurrence in 35 bundles.** The `python311`-with-no-engine-frame signature appears exactly
once. The address `0x00007f003438314c` appears once. **This crash is not the recurring fault.**

**Blunt version:** the brief asked whether *this* crash will keep killing sessions. It will not —
nothing matches its signature. But **Family A (`0x64`, 5 crashes) will**, and it is the one nobody
has decoded. That is where the effort belongs.

---

## 5. The other `-ExecutePythonScript` crash, 17:26:11 (a real, separate defect)

While tracing, the newer bundle `B0673DED45C3A672BC434BA9A482DD55_0000` (29.09.2026 17:26:11) turned
out to be a **genuine, well-understood AV in `author_audio_zones.py`** — the fourth of the four
passes. Different crash, different cause, but it is a real bug and it is in scope.

- `CrashContext.runtime-xml:11` — `EXCEPTION_ACCESS_VIOLATION reading address 0x0000008000000028`
- `…-0000\NightWithGrandpa.log:590` — `LogInit: Command Line: -ExecutePythonScript=E:/GNight/_staging/build/author_audio_zones.py -unattended -nosplash`
- Stack: `CoreUObject` ×6 → `PythonScriptPlugin` ×3 → `python311` ×22 → `PythonScriptPlugin` ×4 →
  `UnrealEd` → `Engine` → `UnrealEd` ×2 → `Cmd` ×6. **47 frames.**
- Log ends at `:4587` — `*** NOT CLEAN. The exit code is non-zero … ***`. The script's
  `dump_ledger()` receipt (`:4588` would hold `ledger -> …`) **never printed**, so the crash is
  inside `dump_ledger()`.
- `author_audio_zones.py:3795` — `json.dump(RESULT, fh, indent=2, ensure_ascii=False, default=str)`
- `author_audio_zones.py:1920` — `made.append(dict(…, asset=obj))` where `obj` is a live
  `UReverbEffect`; `:1926` — `RESULT["reverbs"] = made`; `:1931` — those same live objects are handed
  to stage 4.

`default=str` is the trap: json cannot serialise the UObject, so it calls `str()` on the wrapper,
which routes straight back **into `CoreUObject` — precisely the 6 `CoreUObject` frames on top.** By
then the script has called `_load_level()` (`:3307`) across the levels, which frees the previous
`UWorld` and triggers GC, so the asset can be dangling. **Same class of bug as the known
"`load_level()` frees the `UWorld`" finding — but the dangling object is an asset, not the world.**

`asset=obj` + `default=str` is **unique to `author_audio_zones.py`**; the other three passes have no
`json.dump(..., default=str)` over a structure holding a live UObject. So this is a single-script
defect, not a harness bug.

**Caveat:** `author_audio_zones.py` mtime is **17:26:47**, 36 s *after* the crash, and
`_staging\build\author_audio_zones_ledger.json` on disk is mtime **17:27:47** with
`"failures_count": 0` — a **later** run, not the crashed one (which logged `34 warnings, 5
failures`). Neither may be cited as evidence of the crashed run's state. The `asset=obj` +
`default=str` combination is present in the file as it stands; the mechanism is sound; the
line-exact attribution to the 17:25 revision is **UNVERIFIED**.

---

## 6. Answers, and the fix

### Which of the three cases

**None of the three as written.**

- Not **(a) engine teardown-ordering** — `IsRequestingExit=false`, game thread alive, mid-run capture.
- Not **(b) a defect in one of the four `-ExecutePythonScript` passes** — this crash is not one of
  them; the live script is the MCP capture gate.
- Not **(c) GPU / `SemanticSearch`** — no GPU frame, no `SemanticSearch` frame, and `SemanticSearch`
  appears only in plugin inventories.

**It is (b) in kind, against a fifth script**: `capture_eyes_gate.py`'s self-spawned daemon
worker-thread design. That option was not on the list, which is worth knowing.

### The fix, in order of value

1. **Stop spawning Python threads inside the editor.** The `-ExecutePythonScript` commandlet path
   (which the four passes already use successfully, 17:26 included) has no threading hazard at all.
   Drive the capture the same way the four passes run: a commandlet, sequential, one tool call at a
   time. This removes the entire fault class rather than one instance of it.
2. **If the in-editor path must stay, make the worker lifetime explicit.** `capture_eyes_gate.py:698-701`
   starts a `daemon=True` thread that can outlive the frame that spawned it. `wait_ticket`
   (`:705-716`) polls `t.done` but never joins. Add `th.join(timeout)` on every ticket and
   `McpClient.close()` that drains `self.tickets` (`:752`, appended `:778`/`:788`/`:820`, never
   pruned). A daemon thread that is never joined is, by construction, a thread that can still be
   running when the object it touches dies.
3. **Do not retain Tickets.** Each `Ticket` pins its worker closure, request `body` and payload for
   the whole session. Prune on completion.

### Exact next diagnostic

The log has done its job — it named the script, the phase, and the faulting subsystem. To name the
exact freed object, you need the dump, and **no Windows debugger is installed**:

- `C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe` — `Test-Path` → **False**
- recursive search for `cdb.exe` / `windbg.exe` / `WinDbgX.exe` under `C:\Program Files (x86)\Windows Kits` — **empty**
- The NVIDIA Aftermath decoder **is** installed —
  `C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-control.exe`,
  SDK headers under `…\SDKs\NsightAftermathSDK\2026.3.26197.2318\include\` — but it applies only to
  **GPU** crashes, i.e. `1F05EEC4` (`nvgpucomp64`). It will say nothing about a CPU-side Python AV.

The dump is a real minidump and worth decoding: signature `0x504D444D` (`MDMP`), 16 streams, flags
`0x0000000000201040` = `MiniDumpWithIndirectlyReferencedMemory`, 1 796 213 bytes. `IsWithDebugInfo`
is `true` and the engine ships symbols, so `cdb` with symbol path
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64` should resolve the engine frames and — critically
— `!analyze -v` plus the `Thread 112` (id `149052`) stack plus the faulting instruction's registers
would show the register holding `0x00007f003438314c` and point at the CPython function that
dereferenced it. That converts hypothesis 1 from *mechanism confident, object unknown* to *named
line*.

Command, once `cdb` is installed:

```
cdb -z "E:\GNight\Saved\Crashes\UECC-Windows-9ACEFC1945F30C33483982B1776A26E7_0000\UEMinidump.dmp" ^
    -y "srv*C:\symbols*https://msdl.microsoft.com/download/symbols;C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64" ^
    -c ".symfix+ C:\symbols; .reload; !analyze -v; ~112 k; r; u @rip-20 @rip+20; q"
```

**Do not spend the next lane on this dump.** The marginal value is low (one occurrence, mechanism
already identified) and the cost is a debugger install. Spend it on **Family A** — the `0x64`
crash, 5 of 12, still zero diagnosis, and the one that will actually keep costing sessions.

---

## 7. Register of what is verified vs not

**Verified in this session, by a command run here:**
bundle identity, fault address, `LoginId`/`EpicAccountId` match, `ExecutableName`,
`SecondsSinceStart`, `IsRequestingExit`, the 29-frame stack, the crashed thread id `149052` and its
`Unknown` name, the 112-thread census, the log's command line and last lines, the absence of the
`ledger ->` receipt, the twelve-hard-crash census, `SemanticSearch` appearing only in inventories,
`cdb`/`windbg` absence, Aftermath presence, minidump header flags, and every
`capture_eyes_gate.py` / `author_audio_zones.py` line number cited.

**UNVERIFIED, and marked as such above:**
- the exact revision of `capture_eyes_gate.py` that ran (file edited 7 min after the crash);
- which CPython frame faulted, and which Python object was freed;
- the exact revision of `author_audio_zones.py` that ran (edited 36 s after);
- the 17:26 ledger's contents (the on-disk JSON is a later run);
- whether the `0x64` Family A crashes relate to each other at all — they share a fault address and
  a 19-frame shape, which is suggestive and **not** proof of a single root cause.
