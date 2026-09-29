# Eyes gate — round 6, 2026-09-29

**Outcome: first reliable pixels in this project.** 8 shots, 2 levels, one editor session, every
frame with a sidecar. The structural bug behind nine failed sessions is fixed and measured.

Everything below is measured. Where something is not established it says so.

---

## 1. The deadlock: measured, not inferred

### 1.1 What was ruled out first

| Hypothesis | Verdict | Evidence |
|---|---|---|
| "The bridge does not bind under `-Cmd`" | **REFUTED** | `_probe2/result.json` → `tcp_listen_after_s: 0.0`. The port accepted a TCP connection **before the script had even started running**. |
| "Use the plugin-internal `execute_tool()`" | **MEASURED UNAVAILABLE** | `_probe/02_result.json` → `has_execute_tool_global: false`. It is a global only inside a script the *plugin* dispatches. |
| "So run the harness inside `execute_tool_script`" | **IMPOSSIBLE** | `ProgrammaticToolset.get_execution_environment` → allowed modules are exactly `frozenset({'json','copy','math','datetime','time','re'})`. No `os`, `base64`, `zlib`, `struct`, `argparse`. The harness cannot run there, and there is no console-exec tool in it, so cvar neutralisation is impossible there too. |

The 05:10 captures on 29.09 that *did* work used `Saved\shots\capture_tower.py:15-19`, which calls
the bare global `execute_tool()` — dispatched from **outside** the editor by `Saved\shots\mcp.ps1`.
That is why they worked and why `-ExecutePythonScript` never could.

### 1.2 The proof that the listener is pumped from the game thread

`Saved\shots\probe_http.py`, run under `-ExecutePythonScript`:

```
tcp_listen_after_s : 0.0
initialize         : TimeoutError: timed out        (20 s)
```

Then, in `Saved\Logs\NightWithGrandpa.log`, **on frame [3]** — the first frame after the script
stopped blocking:

```
[04.20.25:492][3] LogModelContextProtocol: Display: Client requested protocol version '2025-06-18' …
[04.20.25:492][3] LogModelContextProtocol: Initializing new session: a0dca82a49cfd0ca2dc14eaf1e4649f0
[04.20.25:492][3] LogHttpConnectionResponseWriteContext: Warning: WriteBytes sent -1/279 bytes
[04.20.25:492][3] LogHttpConnection: Error: errors.com.epicgames.httpserver.socket_send_failure
```

The request was received, processed and answered **20 seconds late**, one frame after the block
cleared, and the 279-byte response was lost because the client had already hung up. That is the
self-deadlock, in four log lines.

### 1.3 The fix

Two parts, and both are required.

1. **The POST runs on a worker thread.** Only the socket wait leaves the game thread. `urllib`
   releases the GIL for the whole wait.
2. **The game thread waits by ticking.** A blocking `join()` would be the same deadlock with a
   smaller stack trace, so the wait is a generator that `yield`s once per editor frame, pumped from
   `unreal.register_slate_post_tick_callback`.

Consequence: the REAL path in `capture_eyes_gate.py` is now a **generator state machine**
(`real_run` → `run_pass` → `set_camera` / `capture_settled` → `wait_ticket` / `wait_seconds`).
The settle gap is a tick-driven wait rather than `time.sleep`, for a reason that matters: with the
game thread blocked the renderer does not tick either, so a sleep would let wall-clock pass while
auto-exposure advanced not at all, and the 6-frame ramp would measure nothing.

**One more blocker, found on the first live run:** `EditorPythonExecuter.cpp:71-78` calls
`QUIT_EDITOR` on the first tick after the script returns unless
`UEditorPythonScriptingLibrary::GetKeepPythonScriptAlive()` is true. The Python binding is
`unreal.EditorPythonScripting` (the class carries `meta=(ScriptName="EditorPythonScripting")`) —
asking for `EditorPythonScriptingLibrary` raises `AttributeError`. Without
`set_keep_python_script_alive(True)` the editor closes before the first capture is even requested.

### 1.4 The cheap proof the new path does not deadlock

First live tick-driven run, first line after the handshake:

```
NOTE  MCP session bd6b3a714d7e... at http://127.0.0.1:8000/mcp (attempt 1, handshake 0.07s on a worker thread)
```

**0.07 s**, against 120 s and no answer before. A 6-frame settle ramp then completed per shot and
8 shots were written.

---

## 2. Three real bugs found on the way, all of which had been silently producing wrong runs

### 2.1 `probe()` walked up from the module, but four of the calls were instance methods

`probe(name, *dotted)` starts at the `unreal` **module**. Correct for a static UFUNCTION
(`unreal.SystemLibrary.get_engine_version`), wrong for a subsystem method. Four call sites did the
wrong thing and recorded `MISSING`, then raised `'NoneType' object is not callable` one line later:

- `get_editor_world` (an `UnrealEditorSubsystem` method)
- `load_level` (a `LevelEditorSubsystem` method)
- `get_all_level_actors` (an `EditorActorSubsystem` method)
- `get_path_name` (a `UObject` method)

New `probe_attr(name, obj, attr)` probes a single attribute of an instance and records the same
OK/MISSING line. All four now go through it.

### 2.2 The cvar neutral set silently did nothing, and the refusal check could not see it

`SystemLibrary.execute_console_command`'s first parameter is a `WorldContextObject`. Handing it the
`UWorld` from `get_editor_world()` fails to nativize:

```
TypeError: Cannot nativize 'World' as 'WorldContextObject' (ObjectProperty)
```

So `apply_neutral()` wrote nothing, and the first run's report read:

```
CVAR NEUTRALISATION
r.AntiAliasingMethod               4            (not applied)
r.TemporalAA.Upsampling            1            (not applied)
r.NGX.DLSS.Enable                  1            (not applied)
```

while the run went on to capture **TSR + DLSS temporal frames**. The predicate that decides refusal
was `r.get("applied") and not r.get("ok")` — it could only see a cvar that was *applied and then
refused*, so a console path that no-ops was invisible to it. The gate was reporting a handled
confound it had not handled.

Fixed on both sides: `console_cmd` now takes a real **actor** as the context object (with fallbacks
to the world, then `None`), and the refusal is now total — if we meant to neutralise and a cvar is
not verifiably at its neutral value, that is a failure whether or not the set was applied.

After the fix, every one of the eight sidecars reads `temporal_neutralised : True`, with the
read-back in the file:

```
r.AntiAliasingMethod             before=4     want=1     after=1     OK
r.TemporalAA.Upsampling          before=1     want=0     after=0     OK
r.NGX.DLSS.Enable                before=1     want=0     after=0     OK
r.TSR.History.ScreenPercentage   before=200   want=100   after=100   OK
```

**`Config/DefaultEngine.ini:269, 270, 391, 485` are the four that matter and all four took.**
`:584-586` is the `[/Script/DLSS.DLSSSettings]` block (`bEnableDLSSIn[Editor|PlayInEditor]Viewports`)
and was correctly not treated as load-bearing; `r.NGX.DLSS.Enable=0` already covers it for the gate.

### 2.3 `--level` on the editor command line does not reach the script

`-ExecutePythonScript=` forwards neither argv nor the environment. A pass launched with
`--level L_HomeDawn` came back as `gate_id=towernight_20260929_r3` and wrote four **tower** frames.
This is the constraint the file already documents for `MODE`, so `RUN_LEVELS` is now a constant
alongside it, and one pass covers both levels over a single MCP session.

### 2.4 Two crashes, and an artifact-ordering fix

The first two live runs died with `EXCEPTION_ACCESS_VIOLATION reading address 0x00007f003438314c`
(`Saved\Crashes\UECC-Windows-9ACEFC1945F30C33483982B1776A26E7_0000`), no Python frame, 54 s in,
during the second shot. The engine log in the same session carries
`kFeatureDLSS_G, Result::eErrorNoSupportedAdapterFound` — and this run's cvars had **not** been
neutralised (2.2), so every frame was a DLSS+TSR reconstruction on a machine reporting no
supported adapter for DLSS-G. The neutralisation fix removes that exposure. The PNG is now written
**immediately** after it decodes, before the census and the verdict, so a later crash cannot lose a
frame that is already in hand; the material census is computed once per level instead of per shot,
since it is level data and the per-shot repetition was duplicated work and duplicated exposure.

---

## 3. PART 2 — dangling references

### 3.1 Before

On disk, the un-suffixed names existed nowhere in `Content/`; only the `_W3` variants did
(`SM_Tower_Ground_W3`, `SM_Tower_ShaftShell_W3`, `SM_Home_Ground_W3`) — the fresh-name
import-verification convention was never renamed back. `L_TowerNight` had two `StaticMeshActor`s
whose mesh reference resolved to nothing, `L_HomeDawn` had one.

**Honest caveat:** the before-census numbers come from the asset listing plus the level state, not
from a captured census. The first repoint pass ran the census, then died on an unrelated exception
before writing its report, and the pre-fix state no longer exists to re-measure. I did not revert
to obtain it.

### 3.2 Order used: repoint → **save** → rename

1. Load the `_W3` asset, set it on the null component, **save the level**.
2. *Only then* rename the asset package back to the un-suffixed name.

Renaming first leaves two import entries on one package, and a reference that was `nullptr` at
level-load time is not revived by a later rename — the map stores a resolved pointer, and it is
already null. **No duplicate asset was created**; that is the one workaround this deliberately
avoids, because it hides an unfinished import and leaves two meshes in sync forever.

### 3.3 After — measured, by reloading each level from disk

| Level | Actors | StaticMeshActors | **Dangling** |
|---|---|---|---|
| `L_TowerNight` | 50 | 23 | **0** (was 2) |
| `L_HomeDawn` | 44 | 19 | **0** (was 1) |

The repointed rows now resolve:

```
[L_TowerNight] SM_Tower_ShaftShell -> /Game/Art/Tower/SM_Tower_ShaftShell.SM_Tower_ShaftShell
[L_TowerNight] SM_Tower_Ground     -> /Game/Art/Tower/SM_Tower_Ground.SM_Tower_Ground
[L_HomeDawn]    SM_Home_Ground     -> /Game/Art/Home/SM_Home_Ground.SM_Home_Ground
```

The three `_W3.uasset` files that remain are **1,375–1,424 byte redirectors** left by
`rename_asset`, not duplicates. A 1.4 KB file cannot be a mesh. Clearing them is the editor's
"Fix Up Redirectors" action, not a scripted step, and it was left alone.

---

## 4. The re-run ray test — and a correction to my own first attempt

The pre-import figure was 17/24 escaping → 0/24, and the brief flagged it as suspect because it
passed against a mesh the level could not reference. Re-run after the repoint, in
`Saved\shots\rays2.py`, aimed **by mesh path** at `/Game/Art/Tower/SM_Tower_ShaftShell`
(confirmed 1040.2 × 1040 × 1442 cm, centre `(-520, -520, 270)`), not by label:

> **My first attempt at this matched the wrong object and I am recording that rather than
> quietly fixing it.** It selected the first actor whose *label* contained "shaft" or "shell" and
> found `Tower_Shaft`, whose mesh is `/Game/Art/Tower/SM_TowerShaft` — a different asset — and
> reported 24/24 escaping about that. That is the same category of error as the test it was
> correcting.

| Test | Result |
|---|---|
| 24 Fibonacci-sphere rays from the shell's own centre, 4000 cm | **24/24 escaped, 0 hit** |
| 9 vertical rays up the shaft axis, z = 100 → 3300, 3000 cm each, **nothing ignored** | **0/9 found a ceiling** |
| Straight up from z = 3800 (above the stack), +3000 cm | **no hit** |

A sphere test at one height cannot decide "open to the sky" on its own: the enclosure is several
meshes (`ShaftShell` 1442 cm, `TowerShaft` 3200 cm, `TowerDecks` 3442 cm, `RoofDeck` 4340 cm), and a
gap between two of them is invisible from a single origin. Hence the column test, which has no such
blind spot.

**Scope, stated plainly:** `line_trace_single` on `TRACE_TYPE_QUERY1` measures **collision**, not
rendered geometry. If a mesh has no collision enabled it will not block a trace no matter how solid
it looks. So this establishes that nothing *blocks* the shaft; the image in §5.2 is what
establishes that nothing *covers* it. They agree.

---

## 5. The four questions

Eight shots, `gate_id` per level, all with `temporal_neutralised : True`:

| Shot | Verdict | mean_lum | ramp (6 frames) | clip |
|---|---|---|---|---|
| `towernight_01_wide_interior` | **OK** | 119.02 | 116.28, 117.18, 118.81, 118.85, 118.94, 119.02 | 0.337 % |
| `towernight_02_close_texture` | OK-BUT-DRIFTING | 140.27 | 166.94, 154.60, 147.33, 143.52, 141.37, 140.27 | 0.000 % |
| `towernight_03_void_check` | **OK** | 138.80 | 146.50, 142.71, 140.49, 139.44, 138.80, 138.80 | 0.032 % |
| `towernight_04_catwalk_void` | **EXPOSURE-NOT-SETTLED (refused)** | 133.51 | 90.32, 104.27, 114.91, 122.75, 128.79, 133.51 | 0.153 % |
| `homedawn_01_wide_interior` | **EXPOSURE-NOT-SETTLED (refused)** | 142.52 | 129.30, 129.28, 129.59, 132.75, 132.24, 142.52 | 0.000 % |
| `homedawn_02_close_texture` | **OK** | 138.64 | 138.89, 138.88, 138.63, 138.64, 138.64, 138.64 | 0.000 % |
| `homedawn_03_void_check` | **OK** | 143.27 | 143.30, 143.30, 143.24, 143.27, 143.28, 143.27 | 1.334 % |
| `homedawn_04_exterior` | **OK** | 152.13 | 152.03, 152.03, 152.07, 152.09, 152.09, 152.13 | 0.000 % |

Exit code **1**, and correctly so: the gate refused two frames. The refusal behaviour is intact and
it is the reason this project has never been fooled by a bad capture.

`shot 01` and `shot 04` are the interesting ramps. `towernight_04` climbs 90 → 133 and is *still
climbing* at frame 6 — six frames is genuinely not enough there, and the harness says so instead of
handing over the frame. Note also the two refused frames' neighbours reproduce to **0.07** mean
luminance across independent runs (`towernight_01`: 119.00 then 119.02), which is why the sky
finding in §5.2 is not a one-off.

### (a) Does the checkerboard appear? — **YES. It is real, and it is a material, not a filter.**

This is the finding that matters, and it contradicts the byte-scan conclusion.

`towernight_02_close_texture` at readable scale shows a **textured, two-scale checker**: a large
checker with a visibly finer checker nested inside each cell, and UV tiling seams running across the
walls where the pattern repeats at a different phase. That is a placeholder diffuse on a real
texture — a **post-process or temporal-reconstruction lattice cannot do this.** It has no UVs, no
tiling seams and no per-surface scale.

Three independent facts fix it as per-material rather than per-scene or per-filter:

1. `towernight_02`: the catwalk **railing is clean** while every wall and the floor are checkered,
   in the same frame, under the same lights, at the same instant.
2. `towernight_04`: the right-hand wall is a clean rust-streak material and the walkway is
   black/white stripes — no checker anywhere in that frame.
3. `homedawn_04`: the ground and the house wall are checkered, the roof coping is clean.

**And the frames are provably non-temporal**, so the "temporal reconstruction lattice" explanation
is not merely unlikely, it is excluded by the read-back in every sidecar
(`r.AntiAliasingMethod=1`, `r.NGX.DLSS.Enable=0` at capture time).

**Therefore the byte-scan was measuring the wrong thing.** "T_T_ is present in zero files across
Content/" is consistent with everything above: a checkerboard **material graph** (a two-colour lerp
or a `Checker`/`Texture` node) contains no `T_T_` texture asset at all. The scan proved no
*placeholder texture asset* is referenced. It did not and could not prove the *materials* are clean.
`T_T_` absence and a visible checker are not in conflict — they are the same fact seen from two
sides, and the material graphs are where this lives.

### (b) Is the tower shaft still open to the sky? — **YES.**

`towernight_04_catwalk_void`, camera `(400, 0, 2000)` yaw 0 pitch 0: the left half of the frame is
**open pale-blue sky**, with a railing and a walkway and nothing beyond them. No wall, no ceiling,
no enclosure on that side.

Caveat, and it is the gate's own: this frame is one of the two it **refused**
(`EXPOSURE-NOT-SETTLED`, delta 4.72), so it is not a certified capture. But an exposure ramp cannot
invent a railing silhouetted against sky, the same verdict was reached on an independent earlier
run, and the column test in §4 agrees independently (0/9 ceilings, z = 100 → 3300). Three
independent lines, one conclusion.

`homedawn_03` and `towernight_03` are, by contrast, properly enclosed — walls, ceiling, beams. The
enclosure works at the bottom of the tower and in the house. It fails **up the shaft**.

### (c) Does the Home still float? — **NO. And the frame that was supposed to show it does not.**

`homedawn_04_exterior`, the transcribed "ground shot" at `(780, -900, 400)` yaw 0 pitch −22, **does
not contain the house.** It is a camera aimed away from the subject, at an empty checkered plain
running to a blown horizon, with a corner of wall at the right edge. Read as a verdict it would
have been a verdict about nothing — the exact failure mode the shot-note convention exists to
prevent, and a live instance of it.

So (c) is answered by measurement instead, from `rays2.json` world bounds:

| Mesh | origin (cm) | size (cm) | z span |
|---|---|---|---|
| `SM_Home_Ground` | (−3600, −4000, −24) | 8000 × 8000 × 20 | **−34 … −14** |
| `Home_Walls` | (−26.2, −666.6, −7) | 3173.2 × 372.4 × 500 | −257 … +243 |
| `Home_Floor` | (0, −640, 0) | 3120 × 320 × 440 | −220 … +220 |
| `Home_Roof` | (−24, −664, 270) | 3168 × 368 × 840 | −150 … +690 |
| `Home_Ceiling` | (0, −640, 230) | 3120 × 320 × 500 | −20 … +480 |

The ground's top surface is at **z = −14**. The lowest house geometry (`Home_Walls`) reaches
**z = −257**, i.e. **243 cm below the ground surface**. The house is embedded in the ground, not
hovering over it. It does not float.

**Action:** `homedawn_04_exterior` needs a new pose. The house occupies roughly
x ∈ [−1650, +1560], y ∈ [−855, −457] on the bounding figures, so a camera at roughly
`(2400, −1600, 350)` looking back at `(0, −650, 120)` would put the whole thing in frame. That is a
proposal from the bounds, **not a captured frame** — per this project's own rule, a fabricated pose
does not get a verdict until it has been shot.

### (d) Legible, or blown out? — **Legible. Monochrome and hot, but not clipped.**

Clipping is 0.000 % on five of eight frames, 0.337 % / 0.153 % / 0.032 % / 1.334 % on the rest.
Nothing is blown out.

The real problem is **hue, not exposure**: every interior frame collapses into a single orange.
`homedawn_02` and `towernight_02` are the worst — the whole frame is one amber channel with almost
no hue separation, so material and form read only through value. That is a lighting/grade fault,
not a capture fault, and it is a separate piece of work.

The settle ramp, which had never executed before, is what makes this readable at all. It shows three
distinct behaviours — instantly converged (`homedawn_02/03/04`, last four frames within 0.05),
converging (`towernight_01/03`), and **genuinely still moving** (`towernight_04`, +43 mean
luminance over six frames and still climbing). Any of these would have been unreadable from a single
frame, which is precisely what `Research/CAPTURE_EXPOSURE_ARTIFACT.md` predicted.

---

## 6. The stale-PNG trap

`Saved\shots\` contains six PNGs named `gate_tower_01..03` / `gate_home_01..03` (29.09 06:15) with
**no sidecars at all**. No verdict in this note is read off them, and no stale file was substituted
for a capture. They also cannot collide: this harness names artifacts from
`level.lower().replace("l_","")`, so it writes `gate_towernight_*` / `gate_homedawn_*` while the
stale set is `gate_tower_*` / `gate_home_*`.

---

## 7. Config untouched

```
SHA256 before : BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
SHA256 after  : BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
mtime         : 2026-09-29 01:25:24   (predates this session; first editor launch 09:15)
```

`:269 r.TemporalAA.Upsampling=True`, `:270 r.AntiAliasingMethod=4`, `:391 r.AntiAliasingMethod=4`,
`:485 r.NGX.DLSS.Enable=1` — all unchanged on disk. Cvar writes are session-scoped and restored
before the script returns; the neutralisation lives for the length of the capture and no longer.

---

## 8. What is still open

1. **The checkerboard is in the material graphs, and the next scan has to look there.** The
   `T_T_` byte-scan is not wrong, it is aimed at texture assets. A per-material expression dump for
   the 18 tower/home materials, looking for a two-colour lerp or a `Checker` node, is the actual
   next step. The sidecar's per-actor census column is already in place to split per-actor from
   per-material.
2. **`towernight_04` needs more settle frames, not a waiver.** Six is not enough up the shaft
   (+43 and climbing). `SETTLE_FRAMES` is a constant; raising it is the fix, and the ramp says how
   far.
3. **The tower shaft has no collision and no covering geometry above z ≈ 100.** Both measurements
   agree; the geometry, not the collision, is the visible half.
4. **The two `EXCEPTION_ACCESS_VIOLATION` crashes are not root-caused.** No Python frame, and a
   `.dmp` is on disk. AGENTS.md's standing item — decode the two `DEVICE_HUNG` bundles — now has a
   third and fourth data point to compare against. Worth doing before the next long capture run.
5. **`homedawn_04_exterior` needs a real pose** (§5c).
6. **`L_ParkNight` and `L_FactoryNight` still have no shot table** and the gate refuses to invent
   one. That refusal is correct and still in force.

---

### Files

| Path | What |
|---|---|
| `_staging/build/capture_eyes_gate.py` | the fix: worker-thread transport, tick pump, `probe_attr`, `console_cmd` context object, total cvar refusal, `RUN_LEVELS`, PNG-before-census |
| `Saved/shots/gate_towernight_0{1..4}.{png,txt}` | tower captures + sidecars |
| `Saved/shots/gate_homedawn_0{1..4}.{png,txt}` | home captures + sidecars |
| `Saved/shots/_gate_run_done.json` | run record: frames, exit code, per-shot verdicts, failures |
| `Saved/shots/_repoint/verify.json` | before/after dangling census + asset existence |
| `Saved/shots/_repoint/rays2.json` | world bounds per mesh + the re-run ray tests |
| `Saved/shots/_probe/02_result.json` | `execute_tool` is not a global under `-ExecutePythonScript` |
| `Saved/shots/_probe2/result.json` | the deadlock measurement |
| `Saved/shots/probe_http.py`, `probe_internal.py`, `rays2.py`, `repoint_meshes.py`, `verify_repoint.py` | the probes and passes, kept so the measurements are re-runnable |
