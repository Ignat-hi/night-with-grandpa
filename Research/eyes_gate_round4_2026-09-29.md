# Eyes Gate, Round 4 — 2026-09-29

> **Verdict up front: THE GATE DID NOT RUN. Zero shots were captured.**
> The Tower shaft and the Home ground plane are still **never seen**. No material
> verdict, no enclosure verdict and no legibility verdict may be read from this
> wave. The harness refused to emit a frame rather than emit a lying one — which is
> the one behaviour it was built to guarantee, so this is the gate working, not
> the gate failing. But the project gets no new pixels out of it.

---

## 1. What ran

| | |
|---|---|
| Script | `E:\GNight\_staging\build\capture_eyes_gate.py` (1828 lines, never previously executed) |
| `MODE` | `"REAL"` — `capture_eyes_gate.py:245` |
| Invocation | `UnrealEditor-Cmd.exe … -ExecutePythonScript=<script> -unattended -nosplash` |
| Level selected | `L_TowerNight` (`DEFAULT_LEVEL`, `capture_eyes_gate.py:384`) |
| `gate_id` | `towernight_20260929_r1` |
| Shots planned | 4 (`wide_interior`, `close_texture`, `void_check`, `catwalk_void`) |
| **Shots captured** | **0** |
| Wall clock | **994.3 s** (16 min 34 s), exit code 1 |
| Ledger | `E:\GNight\_staging\build\capture_eyes_gate_ledger.json` |

## 2. The single failure

```
FAIL  MCP endpoint http://127.0.0.1:8000/mcp never answered after 10 attempts:
      URLError: <urlopen error [WinError 10061] ...>
```

`WinError 10061` is `ECONNREFUSED` — nothing is listening on the port. All 10
reach attempts were spent before the first retry backoff expired, which is where
the 994 s went.

### Why it is not a missing plugin

The MCP plugin **is** enabled for this project. From
`E:\GNight\Saved\Config\EditorPerProjectUserSettings.ini`:

- `:3280 ModelContextProtocolSettings.Server=True`
- `:3281 ModelContextProtocolSettings.Tools=True`
- `:3763 ModelContextProtocolSettings=True` (plugin enabled)
- `:3886 ModelContextProtocolSettings.ServerUrlPath=/mcp`
- `:1636-1647` modules compiled 2026.09.25

`Engine\Plugins\Experimental\ModelContextProtocol\ModelContextProtocol.uplugin` is
on disk. So this is a **bind failure under the `UnrealEditor-Cmd` process**, not a
configuration gap. The editor-side HTTP server does not come up in the `-Cmd`
commandlet path the way it does in a full `UnrealEditor.exe` session.

### Where it dies, and why the second level was not attempted

`run_pass()` at `capture_eyes_gate.py:1301` does, in this order:

- `:1304` `next_gate_id(level)` — builds the gate id from the level name
- `:1319` `MCP = McpClient()` — constructs the client
- `:1324-1326` the `MCP_REACH_ATTEMPTS` connect loop — **this is where it died**
- everything else — cvar read/neutralise, level load, capture

The MCP handshake is therefore **level-independent and strictly first**. The ledger
proves the ordering: `cvars_before`, `cvars_neutral`, `cvars_after`, `temporal`
and `level_load` are all empty objects `{}`, and `shots` is `0`.

Because the failure precedes any level-dependent code, running the harness with
`DEFAULT_LEVEL = "L_HomeDawn"` would repeat the identical 10-attempt refusal and
identical 994 s burn. It was therefore **not run**, deliberately, on that evidence
rather than on an assumption. This is a decision to record, not a skipped step to
apologise for — but it does mean **`L_HomeDawn` is not captured either**.

## 3. The stale PNGs in `Saved\shots\` are NOT this gate's output

Six files matching `gate_*` exist in `E:\GNight\Saved\shots\`:

```
gate_home_01_wide_interior.png     522 720 B   2026-09-29 06:15:37
gate_home_02_wall_close.png        711 439 B   2026-09-29 06:15:37
gate_home_03_ground_check.png      641 292 B   2026-09-29 06:15:37
gate_tower_01_wide_interior.png  1 119 403 B   2026-09-29 06:15:37
gate_tower_02_catwalk_close.png  1 530 857 B   2026-09-29 06:15:37
gate_tower_03_void_check.png    1 051 463 B   2026-09-29 06:15:37
```

They are **not** artefacts of this run, on three independent grounds:

1. **Timestamp.** All are `06:15:37`, which is *before* the 07:39 build that this
   wave confirmed. Nothing this wave ran produced a file stamped 06:15.
2. **Naming scheme.** This script writes `gate_<level>_<NN>_<slug>.png`
   (`capture_eyes_gate.py:53`, and `:1309-1310` builds it from
   `level.lower().replace("l_", "")`), i.e. `gate_towernight_*` / `gate_homedawn_*`.
   The files on disk are `gate_tower_*` / `gate_home_*` — a **different scheme**,
   from a different harness.
3. **Slugs.** `wall_close` and `ground_check` are not slugs in this script's
   `LEVELS` table. Its Home table (`:361-370`) is `wide_interior`, `close_texture`,
   `void_check`, `exterior`; its Tower table (`:348-357`) is `wide_interior`,
   `close_texture`, `void_check`, `catwalk_void`.

Per `capture_eyes_gate.py:331-332` those files trace to `Saved/shots/capture_tower.py`
and `capture_home.py` — an earlier ad-hoc pair. **Do not cite them as gate output,
and do not read a verdict off them.** They are pre-build, unsourced as to cvar
state, and carry no sidecar `.txt` with a `frame_verdict`.

## 4. Cvar neutralisation — not attempted, and the ini was never touched

The brief authorised editing `Config\DefaultEngine.ini:269, 270, 391, 485` and
required restoration with a before/after hash. **The edit proved unnecessary**, and
the proof is in the script's own design:

- `capture_eyes_gate.py:56-57` — "Never: Config/, any .uasset, any .umap, any
  Source/ file. The only cvar writes are `r.AntiAliasingMethod` etc. via the
  console, and every one is restored before the script exits."
- `:291-305` — the neutralisation table is applied through the **console** with
  read-back, not through the ini.
- `:165` — "CVAR PRIORITY -- WHY READ-BACK IS MANDATORY", which is precisely why
  an ini edit is the wrong instrument: a cvar written in the ini is overridden by
  scalability-tier precedence at runtime.

So the file was left alone. Proof:

```
Config\DefaultEngine.ini  sha256  BEFORE = BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
Config\DefaultEngine.ini  sha256  AFTER  = BD1A947F9E046842EA1152C00E1E97E4CDC2A300FA65EDEADFDAD56F921E72A9
                           MATCH          = True
                           mtime          = 2026-09-29 01:25:24  (unchanged — never written)
```

The four named lines, re-read after the run, are untouched:

```
269: r.TemporalAA.Upsampling=True
270: r.AntiAliasingMethod=4
391: r.AntiAliasingMethod=4
485: r.NGX.DLSS.Enable=1
```

The brief's line numbers are correct — `269`, `270`, `391`, `485` are exactly the
four load-bearing cvar lines, and `584-586` really is only the DLSS plugin block.
But because the run died before the cvar stage, **temporal neutralisation was
never attempted and no claim about it can be made in either direction.**

## 5. The four questions, unanswered

| Question | Status |
|---|---|
| (a) does the checkerboard survive? | **UNANSWERED.** No frame was captured. See §6 — the byte scan says the material graphs are clean, which is a different and weaker kind of evidence than a render. |
| (b) is the Tower shaft still open to the sky? | **UNANSWERED, and still unknown.** The `SM_Tower_ShaftShell_W3` import has never been seen in a render. The pre-import ray test moving 17/24 → 0/24 escaping rays is still the only evidence, and a ray test is not an image. |
| (c) does the Home still float? | **UNANSWERED.** `SM_Home_Ground_W3` (8000×8000) has never been seen either. |
| (d) is `L_HomeDawn` legible at all through the blown exposure? | **UNANSWERED**, and now doubly so — the harness's entire answer to this question is the 6-frame settle ramp with an `EXPOSURE-NOT-SETTLED` fail, and the ramp was never captured. |

## 6. Material cleanliness — from bytes, not from pixels

Independently of the failed capture, the byte scan in this wave's step 2 is
evidence about the checkerboard, and it is strong. Recorded here because it is the
only material evidence this wave produced:

- `T_T_` (the doubled prefix that `texture_object_name` is supposed to raise on):
  **0 occurrences across all 26 `.uasset` under `Content/Art/LevelMats/`, and 0
  across the entire `Content/` tree.**
- `/Engine/EngineResources/DefaultTexture`: **0 files, absent from the entire
  `Content/` tree.** `EngineResources` as a literal: 0.
- The 14 apparent `DefaultTexture` hits are **all** the UMaterial header field
  `ReferencedDefaultTextures` (14 files × 1 = 14, standalone count 0). A scan for
  the bare literal produces a false positive on every material in the project.
- The 8 `Metallic` hits are the `MPC_TowerWet` collection-defaults block
  (`MaterialParameterInfo → Metallic → Metalness → MPC_TowerWet`), not a scalar
  created by the PBR builder.
- `Rust004` **is** present, 12 references in each of `M_Tower_Metal`, `M_Home_Metal`,
  `M_Home_Metal_Brass`, `M_Home_Metal_Painted`, with a **single** `T_` prefix, and
  the four texture assets exist as `T_Rust004_Color` / `_Metalness` / `_NormalDX` /
  `_Roughness` under `Content/Art/LevelMats/T/Rust004/`.

So the material graphs are clean as binaries. That is **not** a substitute for the
render: a byte scan cannot see a material that is graph-correct but visually wrong
(wrong tiling scale, wrong exposure, blown highlights), which is exactly the class
of defect question (d) asks about.

## 7. What has to happen before the gate can produce a pixel

The blocker is one thing, and it is not in this lane's ownership:

1. **Get the editor-side MCP server listening on `127.0.0.1:8000` in the same
   process that runs the script.** The plugin is enabled and compiled; it does not
   bind under `UnrealEditor-Cmd`. Either run the harness against a **full
   `UnrealEditor.exe`** session with the MCP server up (the `unreal-mcp` skill's
   documented flow — meta-tool discovery, then the AllToolsets plugin), or add a
   non-MCP capture path. Note `capture_eyes_gate.py:1617`: "There is no MCP cvar
   setter to fall back on" — the cvars are already console-based, so only the
   *capture* call is MCP-bound.
2. Once it binds, re-run **twice** — `L_TowerNight` and `L_HomeDawn`. `DEFAULT_LEVEL`
   is a constant at `capture_eyes_gate.py:384` and `--level` does not survive
   `-ExecutePythonScript=`, so each level needs its own invocation with the
   constant flipped, then flipped back.
3. Only then may (a)–(d) be answered.

Until step 1 is done, the honest status of every visual claim in the project is
unchanged from before this wave: **the Tower enclosure and the Home ground plane
have never been seen.**
