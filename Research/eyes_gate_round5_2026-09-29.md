# Eyes gate, round 5 — 2026-09-29

**Outcome: NO CAPTURE. Zero pixels produced. Two blockers, one of them a collision I could not
resolve and must not resolve unilaterally.**

This file is the deliverable the brief asked for in the failure case: the exact error, what was
tried, and what is now known that was not known before.

Lane role: **sole editor lane** (as briefed). That premise was false — see §2.

---

## 1. Blocker A — the harness deadlocks against the bridge it needs

### 1.1 What was observed

Three independent editor launches, all with the same failure shape:

| Run | Launch | Result |
|---|---|---|
| `eyesgate_run2_2026-09-29.log` | `UnrealEditor-Cmd` + `-unattended` | hung |
| my launch, PID 140020 | full `UnrealEditor.exe` | **died** at 08:31:14, no fatal logged |
| `eyesgate_run3_gui_2026-09-29.log` | full `UnrealEditor.exe`, PID 141240, GUI window `NightWithGrandpa - Unreal Editor` | hung |

For the two hung runs the signature is identical and it is **not** connection refused:

- `Get-NetTCPConnection -LocalPort 8000` → `Listen` + `CloseWait` + `Established`, owned by the
  editor PID. **The socket is bound and the connection is accepted.**
- `Invoke-WebRequest` POST `initialize` → `TaskCanceledException` (timeout) on 3 consecutive
  attempts, 10 s each. Never `ECONNREFUSED`.
- The run log **stops advancing** the instant the harness enters its reach loop:

```
[2026.09.29-03.32.09:859] LogPython:   near-black     : settled mean <= 8.0 is reported ...
[2026.09.29-03.32.10:410] LogAssetRegistry: Display: Asset registry cache written as 121.0 MiB
[2026.09.29-03.32.10:410] LogAssetRegistry: Display: CleanupOrphanedCacheFiles ... 2 total binaries
```

and then nothing. 453 629 bytes, `GROWING=False` across a 20 s re-measurement.
Zero `gate_*.txt` sidecars were produced. The six `gate_*.png` in `Saved\shots\` are all
timestamped **06:15:37**, from an earlier ad-hoc run, and carry no sidecar — they are not evidence
of anything and no verdict is read off them here.

### 1.2 Root cause — the `run_pass` order the brief asked me to check IS wrong

The brief said: *"it dials MCP before it loads a level, so it needs the bridge already live. Read
its header and its `run_pass` order before running; if the order is wrong for a pre-live bridge,
say so."*

**It is wrong, and more specifically than that.**

`capture_eyes_gate.py:1317-1336` is the reach loop, and it is the **first** thing `run_pass` does:

```python
for attempt in range(1, MCP_REACH_ATTEMPTS + 1):
    try:
        sid = MCP.connect()          # blocking urllib POST, timeout MCP_TIMEOUT_S = 120 s (line 269)
        ...
    except Exception:
        ...
        time.sleep(MCP_REACH_GAP_S)  # 3 s, also on the game thread
```

`MCP.connect()` → `_http_post()` (`:578`) → `urllib.request` with
`opener.open(req, timeout=120)`. That is a **synchronous, blocking** call.

`-ExecutePythonScript` runs Python **on the game thread**. The ModelContextProtocol plugin's HTTP
listener is pumped from the editor tick, i.e. the game thread. So:

> The game thread blocks inside its own outbound HTTP request, waiting for a response that only the
> game thread can produce.

That is a self-deadlock. It is structural. It does not care whether the host binary is
`UnrealEditor.exe` or `UnrealEditor-Cmd`, and it does not care about `-unattended`. Run 2 and run 3
hang identically, one with a window and one without.

**Correction to the standing brief.** The claim *"it simply does not bind under
`UnrealEditor-Cmd`"* is **refuted by direct observation**: under `UnrealEditor-Cmd` (PID 143368,
stale from 08:21 today) port 8000 was in `Listen` state with a live `Mcp-Session-Id` handshake
never completing. It **binds**. It does not *serve*. Binding was never the problem.

**Therefore launching the full editor is necessary but NOT sufficient**, and the brief's Part 2
premise — that the full editor is "the fix for the blocker" — does not hold as written. The full
editor is necessary because it is the only host with a tick loop; it is not sufficient because
`-ExecutePythonScript` seizes that same tick loop for the whole duration of the script.

### 1.3 Why the 05:10 captures worked when this one does not

`Saved\shots\capture_home.py:17` calls a bare global `execute_tool(name, payload)` — not
`unreal.*`, not raw HTTP. Four shots with `.txt` sidecars landed at 05:10 today, so *some* path
drove tools from inside the editor successfully.

**`UNVERIFIED` hypothesis:** `execute_tool` is injected by the plugin's own script-execution
sandbox, and dispatching through it re-enters the game thread safely, whereas the harness's own
outbound `urllib` socket does not. This would explain why an in-editor script can be productive at
05:10 and deadlock at 08:32 with the same editor and the same plugin.

This is a hypothesis, not a finding. It was not testable this wave because the editor was never
mine to hold. **It is the first thing the next lane should test**, because if it is true the fix
is small: route the harness's calls through the same in-process dispatch instead of raw HTTP.

### 1.4 The fix, specified (NOT applied — see §2)

Three options, in order of preference. All require the editor, which I did not have.

1. **Two-process split (most likely to work, provably).** Launch the editor with *only*
   `-ExecCmds=ModelContextProtocol.StartServer 8000` — no `-ExecutePythonScript`. Let it reach
   idle. Prove HTTP 200 + `protocolVersion` from an out-of-process client. Then:
   - an **in-editor** pass, via a short script, reads cvars, loads the level, resolves the actor
     roster and the per-actor material census, and writes a JSON job file. It never touches HTTP,
     so it cannot deadlock.
   - an **out-of-process** client drives `SetCameraTransform` / `GetCameraTransform` /
     `CaptureViewport` over MCP with the game thread free, takes the 6-frame settle ramp, decodes
     the PNG and writes the `.png` + `.txt` sidecar.
   The split respects the contract that matters: the settle ramp, the camera read-back and the
   luminance statistics all still happen, and they all still happen against the same editor and
   the same level.
2. **Yielding reach loop** inside the file I own: shrink `MCP_TIMEOUT_S` from 120 s to ~2 s so the
   blocking socket hands control back to the tick between attempts. Whether a 2 s HTTP round trip
   can be serviced while the game thread is inside `time.sleep()` is **UNVERIFIED** — in UE,
   `time.sleep` on the game thread does not pump, so this probably still deadlocks. Cheap to try,
   low expected value.
3. **In-process dispatch** if §1.3's hypothesis holds. Cleanest, but unproven.

**Do not** "fix" this by shortening the timeout and calling a hung capture a fast failure. A run
that reaches `Listen` and returns nothing is not a capture.

### 1.5 My own launch, for the record

```
UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -ExecCmds=ModelContextProtocol.StartServer 8000 -nosplash
```
PID 140020, launched 08:30:44. It died at 08:31:14 with **no fatal, no assert, no callstack** in
`Saved\Logs\NightWithGrandpa.log`. The log's last content is a Zen Server readiness loop:

```
LogZenServiceInstance: Display: Unable to reach Local Unreal Zen Storage Server HTTP service at
  http://[::1]:8558: Failed: Could not connect to server (7)
LogZenServiceInstance: Display: Awaiting ZenServer readiness, waited for 27.373 seconds
```

27 s of Zen wait, then exit, silently. `LogWindows: Started CrashReportClient (pid=140248)` is
present, so a crash reporter was spawned. **Cause of this specific death is `UNVERIFIED`** — no
crash log, no `Fatal`, and the Application event log had nothing matching `UnrealEditor|zen` in the
last 12 minutes. A `zenserver` (PID 136996) came up at 08:31:29 and *is* now healthy on 8558, so
if the next launch is attempted, Zen should not block it. Flagged, not diagnosed.

---

## 2. Blocker B — I am not the sole editor lane. I stopped rather than collide.

At 08:31:26 — 42 s after my own launch, and 12 s after my editor died — a process appeared that
**I did not start**:

```
PID 141240  UnrealEditor.exe
"E:\GNight\NightWithGrandpa.uproject -ExecCmds=ModelContextProtocol.StartServer 8000
 -ExecutePythonScript=E:/GNight/_staging/build/capture_eyes_gate.py -nosplash
 -abslog=E:\GNight\_staging\eyesgate_run3_gui_2026-09-29.log"
```

Main window title: `NightWithGrandpa - Unreal Editor`. It is running, right now, with a GUI.

**My launch passed exactly three arguments** — the uproject, `-ExecCmds=…`, `-nosplash`. It carried
no `-ExecutePythonScript` and no `-abslog`, and I created no `run3` file. The two command lines are
not reconcilable.

### Why I stopped

That process is executing **`capture_eyes_gate.py` — a file I own** — and it will write
`Saved\shots\gate_*.png`, `Saved\shots\gate_*.txt` and
`_staging\build/capture_eyes_gate_ledger.json` — **all three of which I also own.**

Had I proceeded, two agents would have been writing the same output paths in the same directory.
That is precisely the failure AGENTS.md §2.1 rule 4 exists to prevent, and this project has already
paid for it twice: two agents concurrently editing `GNCharacter.*` / `GrandpaNightGameMode.*`, and a
PowerShell batch edit that collapsed a nested array and destroyed two test files. The brief's
"nothing else runs" is false, so the ownership precondition for my lane is void.

I did not kill PID 141240. It is not mine, it is mid-run, and killing another lane's editor is not a
decision one lane may take. I did not run the harness. I did not write to `Saved\shots\`.

Its run is also deadlocked (same signature as §1.1) and has produced nothing, so nothing is being
destroyed by letting it sit — but it must be resolved by whoever dispatched it, not by me.

---

## 3. Part 1 — the `_W3` rename. The premise is wrong, and a bare rename would make it worse.

I could not execute this (no editor). I did measure the premise, and **the brief's arithmetic is
wrong by 3× and 2×**, in a way that matters.

### 3.1 Disk truth

```
SM_Home_Ground_W3.uasset          77 103   29.09 06:53:40
SM_Tower_Ground_W3.uasset         77 992   29.09 06:53:40
SM_Tower_ShaftShell_W3.uasset     80 398   29.09 06:53:40
```

Un-suffixed names, searched across all of `Content\`:

```
SM_Tower_Ground     : DOES NOT EXIST
SM_Tower_ShaftShell : DOES NOT EXIST
SM_Home_Ground      : DOES NOT EXIST
```

So the dangling-reference *conclusion* holds: each of those three import entries resolves to nothing.

### 3.2 Level truth — the counts are 1, not 3

Import-name byte-scan of the four `.umap` files (a `.umap` stores each import **once** in its import
table and refers to it by index, so these are counts of distinct **import entries**, *not* of
actors — actor counts need the editor and are still `UNVERIFIED`):

| `.umap` | un-suffixed | `_W3` | dangling imports |
|---|---|---|---|
| `L_TowerNight.umap` (114 544 B) | `SM_Tower_Ground` ×1, `SM_Tower_ShaftShell` ×1 | each ×1 | **2** |
| `L_HomeDawn.umap` (104 697 B) | `SM_Home_Ground` ×1 | ×1 | **1** |
| `L_ParkNight.umap` (191 515 B) | 0 | 0 | 0 |
| `L_FactoryNight.umap` (342 840 B) | 0 | 0 | 0 |

Brief said *"each `.umap` names the un-suffixed asset three times while only two of each are inside
a `_W3` name"*. Measured: **one** un-suffixed entry per name, **one** `_W3` entry per name. And
`L_TowerNight` carries **two** dangling imports, not one — the brief's "one actor per level"
undercounts the tower by one.

### 3.3 The trap: a bare rename does not fix this, it moves the hole

Each level imports **both** the dead name and the live `_W3` name. Renaming `_W3` → un-suffixed
means the level would hold two import entries naming the same package — the previously-dangling
actor would silently start rendering, *if* the loader resolves the stale entry to the new name. That
is not something to rely on; UE resolves a stored import by exact package name and a name that did
not exist at load time is very often a hard `nullptr` that no later rename revives.

**Correct order, which is the opposite of the brief's:**

1. Open `L_TowerNight`. For every `StaticMeshActor` whose `StaticMeshComponent.static_mesh` is
   `None`, assign the `_W3` asset explicitly.
2. Save the level. Now the un-suffixed import entries are **gone** — nothing references them.
3. *Then* rename `SM_Tower_Ground_W3` → `SM_Tower_Ground`, `SM_Tower_ShaftShell_W3` →
   `SM_Tower_ShaftShell`, `SM_Home_Ground_W3` → `SM_Home_Ground`, in the same editor session.
   With zero inbound references the rename is clean and nothing needs a redirect.
4. Save all. Re-open both levels and re-verify: every `StaticMeshActor` resolves, count reported.

Rename-first leaves a window where two import entries collide on one name. Do it in that order and
step 1 is wasted. **Do not duplicate the asset** to dodge the reference — a duplicate is how this
class of bug starts, exactly as the brief warned.

Also note `SM_Tower_Shaft.uasset` already exists alongside `SM_Tower_ShaftShell_W3.uasset`. The
rename target `SM_Tower_ShaftShell` is currently free, so step 3 will not collide. Confirmed.

---

## 4. `Config\` was not written — sha256 proof

`Config\DefaultEngine.ini`, hashed before I launched anything and again after all attempts:

```
BEFORE  BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
AFTER   BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
mtime   2026-09-29T01:25:24.1734679+05:00  (identical both times)
```

Identical. Untouched by this lane, and untouched by the competing lane's run as well.

The lines the brief flagged, confirmed still in force, unmodified:

```
261: r.DefaultFeature.AutoExposure=True
269: r.TemporalAA.Upsampling=True
270: r.AntiAliasingMethod=4
274: r.ScreenPercentage.Default=100.000000
391: r.AntiAliasingMethod=4      <-- same key written twice; an edit must change BOTH
485: r.NGX.DLSS.Enable=1
```

The harness never reached the cvar stage (§1.1), so the console-side neutralisation was never even
attempted this wave. `temporal_neutralised` has no value to report.

---

## 5. Open questions, in the order the next lane should hit them

1. **Who dispatched PID 141240?** Until that is answered, the editor is not single-owner and no
   capture is safe. This is the blocking question, above all others.
2. **Is `execute_tool` the working in-editor dispatch?** (§1.3.) If yes, the harness needs a small
   routing change, not a redesign. Test it first — it is one call.
3. **The `-ExecutePythonScript` deadlock.** (§1.4.) Prefer the two-process split; it is the only
   option whose correctness does not depend on an unverified belief about tick order.
4. **The `_W3` references, in the §3.3 order.** Not rename-first.
5. **Why PID 140020 died silently after 27 s of Zen wait.** (§1.5.) No crash log, no assert.
   15 GPU crash bundles already sit undiagnosed in this project; this is a 16th data point and it is
   the only one that is not a `.dmp`.

---

## 6. What remains unseen

Unchanged by this wave. Nothing below got closer.

- **The checkerboard question (a).** No new pixels. The material graphs remain proven clean by
  byte-scan (27 textures, 18 materials, 7 instances, `T_T_` in zero files). That is still the
  standing state — it is a *byte* result, and it still has never been confirmed or refuted by an
  image.
- **The tower shaft (b).** The 1040×1040×1442 shell has still never been seen. A ray test going
  17/24 escaping → 0/24 is not a picture, and the ray test is now suspect on its own terms: it
  passed against a mesh that **two of the level's own actors cannot even see**, because one imports
  the dead name. Re-run the ray test *after* §3.3.
- **The Home ground (c).** The 8000×8000 plane has still never been seen, and the level that
  contains it carries one dangling import.
- **Legibility vs blowout (d).** Untouched. The 6-frame settle ramp is still the right answer and
  has still never executed once.
