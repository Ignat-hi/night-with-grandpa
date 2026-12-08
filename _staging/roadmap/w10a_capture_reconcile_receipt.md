# W10a capture reconcile — `render_capture.py` vs measured UE 5.9 (lane: capture reconcile)

**Date:** 2026-12-07 · **File written:** `E:\GNight\_staging\roadmap\w10a\render_capture.py` (rewritten in place; it was untracked, `git status` = `??`) · **Receipt:** this file.
**Nothing else was written.** No `Source/`, `Config/`, `Content/`, editor, build or git write. `w10a_master.py`, `pie_night.py`, `w10a_common.py` and the rest of `_staging/roadmap/w10a/` were read only, not modified.

**Trigger:** `_staging/roadmap/park_census_prep_receipt.md` §3 measured that the 5.8 capture contract (`MCP EditorAppToolset.CaptureViewport`, six annotation keys) does not exist in UE 5.9, that its successors are AICallable-only and not Python-callable, and that an in-script MCP call is a game-thread dispatch. The old `render_capture.py` still called `CaptureViewport` as its PRIMARY route and raised into the pack when it failed.

---

## 1. What changed — old → new pointers

Old pointers are from the file as it stood before this lane (read in full this session; the file is untracked so there is no `git diff` to quote). New pointers are measured from the rewritten file with `grep -n`.

| Concern | Old | New |
|---|---|---|
| Route documentation | docstring `:1-29`, calling `CaptureViewport` "proven to return a PNG" | docstring `:1-99`, three routes with citations, UMG explicitly unverified on 5.9 |
| Dry mode | none (import fails outside the editor) | `_dry_requested` `:104`, `print_plan` `:109`, gate + `SystemExit(0)` `:138-140` — **above** the `unreal`/`w10a_common` imports |
| Bounds | frame counts (`await_ticket(t, 9000)` at old `:111`) | wall-clock seconds `:169-171`, `await_for` `:201-207` |
| MCP connect | `ensure_mcp` `:64-69` → `C.MCP.gconnect()` (frame-limited 20 000) | `ensure_mcp` `:188-198`, submitted to a worker, 30 s wall bound |
| JSON-RPC plumbing | only `C.MCP.gcall`/`gcall_opt` | `rpc_raw` `:219`, `call_toolset_raw` `:230`, `_value_from_msg` `:247`, `rpc_tool` `:264`, `mcp_tool_opt` `:276` — all worker-thread + wall-clock bounded |
| PNG extraction | `_vp_worker` `:96-104`, only `{"image":{"data":…}}` | `_find_png_string` `:287`, `_first_png_b64` `:309` — image content blocks, JSON return values, recursive fallback |
| Toolset enumeration | none | `_tool_names_from_list` `:337`, `_toolset_tools` `:350`, `ensure_probe` `:374-545` |
| Probe | none | `ensure_probe` `:374` — `tools/list` `:409-428`, `list_toolsets` `:430-458`, `describe_toolsets` `:460-488`, bounded `CaptureViewport` attempt `:490-508`, conditional `CaptureGameViewport` attempt `:510-540` |
| Probe summary / marker | none | `probe_summary` `:548`, `umg_unverified_reason` `:568`, `UMG_CAPTURE_UNVERIFIED` set at `:885`, `:915`, `:919`, `:921` |
| Native route | `capture_hires` `:213-235` only, `take_high_res_screenshot(0, 0, path)` at old `:222`, then waited for **that exact path** (old `:227-233`) | `_set_viewport_camera` `:617-655` (UnrealEditorSubsystem call `:636`, recorded 5.8 `EditorLevelLibrary` fallback `:644-648`), `_harvest_native` `:713-741`, `_decode_offthread` `:743`, `capture_native` `:755-836`, `take_high_res_screenshot` `:783` — engine-chosen destination, harvested by prefix |
| `shot()` | `:133-210`; raised on any capture failure; `path` = CaptureViewport image | `:840-959`; never raises; route 1 probed, route 2 native always, route 3 window always; `path` only from a route-1 image |
| `capture_hires` | `:213-235` | `:962-975`, reimplemented on the native route |
| `capture_hud` | `:417-429` | `:1155-1171`, `hires` = `shot.native_3d` (one native capture per beat, not two) |
| `run_all` | `:433-470` | `:1173-1212`, embeds `probe` at `:1205` |
| Entry block | `:487-491` | `:1228-1232` (unchanged shape) |

**Public API, unchanged:** `capture_menu()`, `capture_settings()`, `capture_loading()`, `capture_hud(tag="night_hud")`, `run_all(pie_already_running=False)` are generators with the same names/signatures; `shot(tag, note, cam=None, b_show_ui=True, settle=SETTLE, retries=2, min_mean=0.0)`, `capture_hires(tag, wait_s=45.0)`, `camera_xf`, `menu_state`, `menu_ref`, `_count_pngs` remain. Verified by grep: `w10a_master.py:144-146` and `pie_night.py:207,306-308` reference exactly those symbols.

---

## 2. The probe — semantics

Runs **once**, at the first `shot()`, cached in the module global `PROBE`; every later frame reuses it. Never raises.

1. **Connect** (`ensure_mcp`, 30 s wall bound). Failure ⇒ `verdict=NO_MCP`, `mcp_error` exact; route 1 is skipped for the whole pack.
2. **`tools/list`** (raw JSON-RPC; up to 3 cursor pages, 30 s each). Stores the **exact** names in `PROBE.tools_list`. On 5.9 with the default `bEnableToolSearch = true` (`ModelContextProtocol.h:57`) this should be exactly the four meta-tools (`list_toolsets`, `describe_toolsets`, `describe_tools`, `call_tool`), which is itself the finding.
3. **`list_toolsets`** (top-level via `call_tool`, no `toolset_name`; `ModelContextProtocolToolSearch.cpp` / adapter `:697-700`). The catalog text is `- <Toolset>: <description>` lines (`ModelContextProtocolToolsetRegistryAdapter.cpp:812-828`), parsed to exact toolset names. If tool search is off, the toolset names are recovered from the flat `tools/list` prefixes instead (recorded as `catalog_source`).
4. **`describe_toolsets`** for `EditorToolset.EditorAppToolset` plus up to 3 catalog entries whose name contains `capture`/`scenecapture` (`include_schemas: false`, so only names/descriptions). Stores exact tool names per toolset. If a requested name is missing, the returned map's real keys are recorded under `toolsets_missing` — a guessed name must not read like an empty toolset.
5. **Attempt `CaptureViewport`** on `EditorToolset.EditorAppToolset`, bounded at 30 s, with the real six-key annotation args. Recorded as `{"ok": true, "has_image": …}` or `{"ok": false, "error": "<exact>"}`.
6. **Attempt `CaptureGameViewport`** on the SceneCapture toolset **only if step 4 enumerated it** (`SceneCaptureToolset.h:478-479`; it is the 5.9 PIE capture that composites UMG). Args `{"MaxResolution": 1920}`; `World` is optional and left unset so the engine resolves the PIE world. If not enumerated, the reason is recorded as `not attempted: toolset=…, CaptureGameViewport enumerated=…`.
7. **Verdict:** `UMG_ROUTE_FOUND` (which toolset/tool answered is in `umg_route`) or `UMG_ROUTE_UNAVAILABLE`.

Every probe line is written to the live `-abslog` as `[w10a] RENDER PROBE …` with the exact names, so the receipt can quote the log rather than the JSON alone.

**Frame behaviour on failure:** `shot()` does **not** raise. The frame gets
`"umg_status": "UMG_CAPTURE_UNVERIFIED"` and `"umg_reason": "<exact error> | <enumeration context>"`, then route 2 (native 3D) and route 3 (window) still run. `"path"` is set **only** to a route-1 image, so a render gate cannot mistake a HUD-less 3D frame for the UMG screen; the native companion is `native_3d.path`, the window candidate is `window.path`.

---

## 3. Failure modes, each recorded rather than thrown

| Mode | What the JSON/log says | What still runs |
|---|---|---|
| MCP server not reachable (editor launched without `-ModelContextProtocolStartServer`) | `verdict=NO_MCP`, `mcp_error` | native 3D + window attempt (which fails fast-ish, bounded) |
| `CaptureViewport` absent (the measured 5.9 state) | `capture_viewport.ok=false`, exact `"Tool '…' not found"` / toolset error | native 3D; UMG frame marked `UMG_CAPTURE_UNVERIFIED` |
| MCP call accepted but never returns (game-thread dispatch) | `"… never returned within 30/40 s"`; the daemon worker is left to its own urllib timeout and cannot block process exit | native 3D |
| Tool answers but returns no image | `ok=true, has_image=false`; frame reason `"returned no image payload"` | native 3D |
| `unreal.AutomationLibrary` not exposed | `native_3d.error` names it | window route |
| `take_high_res_screenshot` writes nothing in 12 s | `"no PNG with prefix <prefix> under E:\GNight\Saved\Screenshots within 12 s"` | window route; the request may still land later, and that is not claimed |
| `CaptureEditorImage` refuses both `{}` and `{"bShowUI": true}` | `window.errors` carries both exact errors | nothing further — the frame is still in the JSON |
| PNG is not 8-bit RGB/RGBA | `metrics = {"error": "unsupported PNG …"}`; the file is still saved | — |

---

## 4. Verification performed in THIS session (no editor)

```
python -I -m py_compile _staging/roadmap/w10a/render_capture.py     -> exit 0
python -I _staging/roadmap/w10a/render_capture.py --dry             -> prints the plan, exit 0
```

`--dry` output (exact): the plan block naming the three routes, the probe sequence, the four output paths and the UNVERIFIED list — reproduced in the command log of this session; it ran with **no `unreal` module present**, which is the point of placing the gate above the imports.

Grep evidence (`grep -n` over the new file) for the API set actually used:
- native: `set_level_viewport_camera_info` at `:636` (call) / `:638` (recorded `via`), `EditorLevelLibrary` fallback `:644-648`, `take_high_res_screenshot` at `:783`;
- probed MCP only: `CaptureViewport` attempt `:494`, `CaptureGameViewport` `:520`, `CaptureEditorImage` `:698`, `tools/list` `:416`, `list_toolsets` `:435`, `describe_toolsets` `:468`;
- marker: `UMG_CAPTURE_UNVERIFIED` `:885`, `:915`, `:919`, `:921` (plus docstring/plan).

Static name scan (AST, `python -c`): the only hits were known false positives — `except … as exc` bindings (not `Name` store nodes), one lambda argument, and `NATIVE_W`/`NATIVE_H`, which are defined by the tuple assignment at `:174`. `ast.parse` OK. `ruff` and `pyflakes` are not installed in `C:\Program Files\Python313`, so no third-party lint was run; the compile + AST parse is the whole static gate here, and it does not prove a single `unreal.*` call.

---

## 5. What remains UNVERIFIED without an editor (the editor lane's checklist)

1. Does `tools/list` answer at all, and what are the exact names? → `render_capture.json` `probe.tools_list` / the `[w10a] RENDER PROBE tools/list` log line.
2. Are `EditorToolset.EditorAppToolset` and a `SceneCapture*` toolset offered to unattributed clients (`IsOfferedToClients` = `AnswersUnattributedCalls`, adapter `:42-45`)? → `probe.catalog`, `probe.toolsets`, `probe.toolsets_missing`.
3. Does the runtime `CaptureViewport` attempt fail, and with what exact error? → `probe.capture_viewport`.
4. Does any in-script MCP call return, or does the game-thread dispatch deadlock? → a `never returned within N s` string in the probe is the deadlock measurement; a real value is the counter-example.
5. Does `UnrealEditorSubsystem.set_level_viewport_camera_info` accept the call in PIE (the game view may override the editor camera)? → `frames.*.shot.native_3d.camera_set.via/ok`.
6. Does `take_high_res_screenshot(1920, 1080, <stem>)` write a PNG into `Saved/Screenshots` on 5.9, and within 12 s? → `native_3d.attempts[].source/bytes/mean`.
7. Does `CaptureEditorImage` answer, and with which argument shape? → `window.args/errors`.
8. The render-gate verdicts themselves (does it render / can the player leave / can the player read) — still the orchestrator's native Read of the PNGs.

**No UMG frame is claimed by this script on 5.9.** Its in-editor UMG route is a probe; the UMG pixel evidence remains the suite's `FWidgetRenderer` tests (`GNMenuWidgetRenderTests.cpp:371`, `GNLoadingScreenTests.cpp:486`), as the docstring now states.

---

## 6. Known inconsistency left for the orchestrator (not editable by this lane)

`w10a_master.py:226-228` still prints
`SUMMARY UNVERIFIED unless measured above: UMG in CaptureViewport, CaptureEditorImage schema, …`.
That line is now stale in one respect: `CaptureViewport` is not "unverified" on 5.9, it is **absent** (measured in `park_census_prep_receipt.md` §3 and re-verified against `SceneCaptureToolset.h` / `PyGenUtil.cpp` this session). The master is owned by the pack lane, so it was not touched; the render JSON now carries the authoritative `probe` block and the per-frame `umg_status`/`umg_reason`.

Similarly, `w10a_prep_receipt.md` §5 row 2 ("Open `menu_main_vp.png`") does not match either the old code (which wrote `menu_main.png`) or the new file (`menu_main.png` only when route 1 returns an image; otherwise `menu_main_native.png` and `menu_main_win.png`). The JSON paths are the authority.
