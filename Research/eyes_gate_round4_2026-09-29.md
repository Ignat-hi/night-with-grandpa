# EYES GATE — Round 4 — 2026-09-29 — **THE GATE DID NOT RUN. ZERO IMAGES.**

**Lane:** sole editor lane. **Verdict: `capture_eyes_gate.py` cannot produce a frame in this
environment. The three visual questions are UNANSWERED, not answered-well.**

No `gate_*.png` was written by this wave. The 6 files in `Saved\shots` are stale artifacts
from **06:15:37**, ~1h40m before this wave, and must not be cited as current.

---

## 1. What was attempted, in order

| # | Launch | Mode | MCP :8000 | Outcome |
|---|---|---|---|---|
| 1 | `UnrealEditor-Cmd` `-unattended` | REAL | **never bound** | Ran 994 s, wrote ledger, `shots: []`, 1 failure. Exit 0. |
| 2 | `UnrealEditor-Cmd` `-unattended` + `-ExecCmds=ModelContextProtocol.StartServer 8000` | REAL | **never bound** | Died at 565 s before the ledger. Exit −1. |
| 3 | `UnrealEditor.exe` (GUI) + same `-ExecCmds` | REAL | **BOUND** | **DEADLOCK.** Editor `Responding=False`, 922 s CPU, log frozen 13 min, zero inbound MCP requests. Killed. |

Run 3's own log is the proof the server *can* bind:
`LogModelContextProtocol: Starting MCP server on port 8000 (override with -ModelContextProtocolPort=N).`
…and `TcpTestSucceeded = True` on `127.0.0.1:8000` while it lived.

---

## 2. ROOT CAUSE — two independent defects, both structural

### 2a. The MCP server never auto-starts

`ModelContextProtocolModule.cpp:237-241`

```cpp
void FModelContextProtocolModule::StartupModule()
{
    check(Tools.IsEmpty());
    check(ResourceProviders.IsEmpty());
}
```

**The body is empty.** The server is started only by the registered console command at
`ModelContextProtocolModule.cpp:31-56`, and that command is registered **`ECVF_Cheat`**
(line 56). So:

* headless `-unattended` does not honour it → `WinError 10061` connection-refused, which is
  exactly what run 1's ledger records;
* there is **no non-cheat entry point** in this engine build;
* `FModelContextProtocolModule::ShutdownModule():243-246` calls `StopServer()` — so the port
  is *never* listening unless something explicitly started it.

Anyone expecting the documented `http://127.0.0.1:8000/mcp` to be live on boot is wrong.

### 2b. Self-deadlock — the fatal one

`capture_eyes_gate.py` runs **inside** the editor (`-ExecutePythonScript`, `:43-45`) and then
reaches back into **the same editor** over HTTP for every frame, via the MCP `CaptureViewport`
tool. The editor's main thread is occupied executing the script, so the HTTP handler can never
run to answer the request the script is blocked waiting on.

Evidence from run 3 — the script printed its banner at `03:32`, then:

* log `LastWriteTime` froze at **08:35:26** while the clock read **08:48:17**;
* the ledger was never rewritten (still the run-1 file, mtime 08:18:19);
* `UnrealEditor.exe` → `Responding = False`, `CPU = 922.2 s` over ~17 min wall — a **spin**,
  not an idle block;
* **zero** inbound MCP request lines in the log.

The script's MCP contract list (ledger `mcp_contracts_applied`) is real and correct, but every
one of those contracts is unreachable from inside the process being driven.

**This is not a tuning problem. The harness is single-process and must be split into two
processes: editor serving MCP on :8000, script in a separate interpreter.** The script imports
`unreal` (`U` is initialised in-editor, `U = None` at module scope, `:400`), so a plain
`mp-venv` run cannot simply take over — the editor-side work (level load, camera placement,
`set_actor_transform`-free `SetCameraTransform`, actor roster) still needs to live in the
editor. The capture itself has to move out, or the request handling has to.

---

## 3. The three questions — all still UNANSWERED

| Question | Status | Why |
|---|---|---|
| Does the checkerboard survive? | **UNKNOWN** | No frame rendered. Materially encouraging but *not* visual proof — see §4. |
| Is the Tower shaft still open to the sky? | **UNKNOWN** | `SM_Tower_ShaftShell_W3.uasset` exists (80,398 B) and the level references it, but it has never been seen. The pre-import 17/24→0/24 ray test is **pre-import**. |
| Does the Home still float? | **UNKNOWN** | `SM_Home_Ground_W3.uasset` exists (77,103 B), referenced, never seen. The 8000×8000 ground is real *on disk*, unverified *on screen*. |

---

## 4. Why I am not letting the material result stand in for a visual one

Step 2 proved the material graphs are now clean, and that is a real win — but it is **byte
evidence, not pixels**, and the two must not be conflated:

* `M_Tower_Metal.uasset` 26,515 B → **20,264 B**, `T_T_` 1 → **0**, and the
  `/Engine/EngineResources/DefaultTexture` object path — the actual checkerboard source — is
  **gone**, leaving only the engine property name `ReferencedDefaultTextures`, identical to the
  known-good ambientCG control `M_MetalPlates006.uasset`.
* The graphs *were* dirty: the run logged `graph emptied: 40 expressions before` → `19 after` →
  `per-node removal: 0 expressions left` for a graph that should hold ~20 nodes.

So the checkerboard's most plausible cause is removed. "Plausible" is the operative word.
`Research/CAPTURE_EXPOSURE_ARTIFACT.md` is the standing precedent that a measured artefact in
this project has already been mistaken for a defect once; the reverse mistake — clean bytes
declared a clean screen — would be the same error pointing the other way.

**The gate's own design agrees with me:** its header states it refuses to emit a temporal frame
rather than lie. It did exactly that. It failed honestly. That is the script working, not failing.

---

## 5. Config integrity

`Config/DefaultEngine.ini` was **not modified**. The brief permitted editing lines 269 / 270 /
391 / 485 but did not require it, and the script self-neutralises those cvars at runtime with
read-back verification (`neutralise_cvars` `:853`, `restore_cvars` `:876`) plus a restore
report at `:1520-1530`. Editing the ini would also have corrupted the script's `before`
baseline, which is read live from the console.

```
sha256 before : BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
sha256 after  : BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
```

Unchanged. Nothing to restore. The four cvars were confirmed present and correct anyway:
`:269 r.TemporalAA.Upsampling=True`, `:270` and `:391 r.AntiAliasingMethod=4`,
`:485 r.NGX.DLSS.Enable=1`. `:584-586` is indeed only the `[/Script/DLSS.DLSSSettings]`
plugin block, as the brief stated.

---

## 6. The only file this lane changed

`E:\GNight\_staging\build\capture_eyes_gate.py:245` — `MODE = "DRY"` → `MODE = "REAL"`.

Left at `REAL` on purpose: the constant exists only to be flipped, and reverting it would make
the next run silently dry. **No `.uasset`, `.umap`, `Source/` or `Config/` file was edited by
this lane.** `ingest_level_materials.py` was **not** modified — see the step-2 verdict, the
markers went to zero and its 2b fix condition was never met.

---

## 7. What unblocks this, concretely

1. Split the harness. Editor owns level/camera/roster and serves MCP; a **separate** process
   issues `CaptureViewport`. The self-call must go.
2. Give the MCP server a non-cheat, boot-time entry point (auto-`StartServer` from
   `StartupModule`, or an `-ModelContextProtocolPort` + autostart flag), so headless runs stop
   dying on `WinError 10061`.
3. Only then re-run, and re-run `L_HomeDawn` too — run 3 never got past `L_TowerNight`.
4. Keep the exposure discipline: `SETTLE_FRAMES=6`, last frame kept, ramp printed
   (`:265`). A single frame remains unmeasurable.

Until at least one frame exists from this harness, **no visual claim about the Tower shell or
the Home ground may be recorded as verified**, in this file or any other.
