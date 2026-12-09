# -*- coding: utf-8 -*-
"""render_capture.py -- W10a check E: the frames the native Read gate judges.

WHAT IS CAPTURED, AND BY WHICH ROUTE (reconciled with UE 5.9, measured 2026-12-07)
  THREE routes are attempted per frame, and the JSON names which one produced what.

  1  MCP UMG route -- PROBED at first use, never assumed.
     The 5.8 contract was MCP ``EditorAppToolset.CaptureViewport`` with all six
     ``annotations`` keys. On UE 5.9 that tool DOES NOT EXIST: ``rg CaptureViewport``
     over the engine tree finds no tool function, and a byte scan of
     ``UnrealEditor-EditorToolset.dll`` finds the string 0 times in ASCII and 0 in
     UTF-16, with positive controls for CaptureEditorImage (1/2), CaptureAssetImage
     (1/4), SetCameraTransform (1/1) and GetCameraTransform (1/1). Measured in
     ``_staging/roadmap/park_census_prep_receipt.md`` section 3.
     UE 5.9's capture toolset is a DIFFERENT toolset, and it does have the UMG
     routes: ``USceneCaptureToolset::CaptureEditorViewport``
     (SceneCaptureToolset.h:575-580) and ``CaptureGameViewport``
     (SceneCaptureToolset.h:478-479) -- the latter is documented as "captures the
     current Game or PIE viewport as Slate draws it, with UMG and any other UI".
     Both carry ``meta=(AICallable / AIRuntimeCallable)`` ONLY, so Python cannot
     call them: ``IsScriptExposedFunction`` (PyGenUtil.cpp:2154-2157) exposes a
     UFUNCTION only with ``BlueprintCallable|BlueprintEvent`` or ``PythonCallable``.
     They are reachable only through the MCP server, which dispatches tool calls
     on the GAME THREAD (``ModelContextProtocolServer.cpp:1302``
     ``checkf(IsInGameThread(), ...)``, ``:1433`` ``AsyncTask(GameThread, ...)``)
     while this script already runs there. Every MCP call in this module is
     therefore made on a WORKER thread with a WALL-CLOCK bound
     (``PROBE_LIMIT_S`` / ``CAPTURE_LIMIT_S``); a non-answer is recorded, never
     waited on forever. At first use the probe enumerates the server's real tool
     surface -- ``tools/list``, then the top-level ``list_toolsets`` and
     ``describe_toolsets`` meta-tools for EditorAppToolset and any SceneCapture
     toolset -- logs the exact names found, and ATTEMPTS ``CaptureViewport``
     bounded. If that fails and the enumeration found ``CaptureGameViewport``, it
     attempts that too. A frame whose UMG route returned no image is marked
     ``UMG_CAPTURE_UNVERIFIED`` with the exact error and the enumeration reason;
     the pack CONTINUES. This is a probe, not an assumption.

  2  Native 3D route -- the guaranteed path for 3D frames.
     ``UnrealEditorSubsystem.set_level_viewport_camera_info``
     (UnrealEditorSubsystem.h:41-42) + ``AutomationLibrary.take_high_res_screenshot``
     (UCLASS ``ScriptName="AutomationLibrary"``, AutomationBlueprintFunctionLibrary.h:74,
     function :143-144), SETTLE frames requested on consecutive ticks, the LAST
     kept, harvested from ``Saved/Screenshots`` because the engine chooses the
     destination, not the caller (art_pass_park.py:943-967;
     verify_loop.py:140-143). This route CANNOT see UMG: the high-res screenshot
     path hardcodes ``bShowUI = false`` (UnrealClient.cpp:1806, measured in
     ``_staging/capture_subtitles_ui.py``). During PIE the frame is the game view.
     CONFIRMED IN THE PIXELS 2026-12-08 (orchestrator's Read of the W10a frames):
     the 1920x1080 ``*_native.png`` frames are engine-viewport-only -- no menu, no
     settings page -- which is ``bShowUI=false`` behaving exactly as documented.
     They can never carry UMG; do not read a UMG verdict out of them.

  3  Editor window -- MCP ``CaptureEditorImage`` with ``{}`` then
     ``{"bShowUI": true}``. The whole editor window; if it answers it is the only
     remaining UMG-inclusive candidate, and both attempts' exact errors are kept.
     MEASURED 2026-12-08: this was the ONLY UMG-capable route that produced frames
     in-editor -- the menu and settings are visible in the ``*_win.png`` captures.
     The frames land at 1280x688, the editor window's client area, even though the
     request names 1920x1080; that is the route's own geometry, not a capture
     failure, so do not compare its size with the native frames'.  And the
     "settings bottom" frame is NOT proof of scrolling: with
     ``scroller_found=false`` the fallback never actually moved the list, and the
     resulting frame was near-identical to the top capture.  A bottom-of-list
     claim needs the scroller found and moved, or a real wheel scroll.

  WHY IN-PIE UMG CAPTURE HAS NO VERIFIED 5.9 ROUTE, AND WHAT COVERS UMG
     The Python-callable native route is ``bShowUI=false``, and the AICallable
     tools are reachable only through the same-game-thread MCP dispatch that this
     script can probe but cannot guarantee. So this module never claims a UMG
     frame it did not get. The UMG pixel evidence on 5.9 comes from the SUITE,
     headlessly and deterministically: ``FWidgetRenderer`` tests render the real
     widget trees offscreen -- ``GNMenuWidgetRenderTests.cpp:371`` and
     ``GNLoadingScreenTests.cpp:486`` (FWidgetRenderer draws with no world, no
     camera and no post stack, GNMenuWidgetRenderTests.cpp:31-48). This script
     supplies the in-editor scene companions plus, if the probe ever finds an
     answering route, an in-PIE composited candidate.

  THE THREE QUESTIONS ARE NOT ANSWERED HERE.  This file records pixels and numbers
  (size, mean luminance, crushed-black fraction, a 12x7 block grid). The verdict --
  (1) does it render, (2) can the player leave it, (3) can the player read it -- is
  the orchestrator's native Read of the PNG. Auto-exposure is temporal
  (Research/CAPTURE_EXPOSURE_ARTIFACT.md), so brightness is reported as a CURVE of
  settle frames, never as a single reading.

USAGE
  Inside the W10a pack: imported by w10a_master.py / pie_night.py, which set
  ``C.NO_AUTORUN = True`` before the import, so only their pump runs.
  Standalone plan preview, no editor and no ``unreal`` import::

      python render_capture.py --dry

  The ``--dry`` check is argv-only ON PURPOSE: this module is imported inside the
  editor, and a module-level exit driven by the launch command line could kill the
  pack. A dry run is a plain-Python feature, not an in-editor one.

PUBLIC API (kept stable for w10a_master.py / pie_night.py)
  ``capture_menu()``, ``capture_settings()``, ``capture_loading()``,
  ``capture_hud(tag="night_hud")``, ``run_all(pie_already_running=False)`` --
  all generators. ``shot(...)``, ``capture_hires(tag, wait_s)``, ``camera_xf``,
  ``menu_state`` are also generator/plain helpers used by the same callers.
"""

import base64
import json
import os
import re
import sys
import time
import traceback

# ---------------------------------------------------------------- dry mode
# This block MUST stay above the `unreal` / `w10a_common` imports: the plan has to
# print on a machine with no editor and no unreal module.
HERE_DIR = os.path.dirname(os.path.abspath(__file__))


def _dry_requested(argv=None):
    """True iff --dry is a token in sys.argv (argv-only, see the module docstring)."""
    return "--dry" in (sys.argv if argv is None else argv)


def print_plan():
    print("render_capture.py --dry  (plan only; no editor, no unreal import)")
    print("  frames            : menu_main, menu_settings_top, menu_settings_bottom,")
    print("                      loading_screen, night_hud (capture_hud)")
    print("  route 1 (UMG)     : MCP tools/call -- PROBED once at first use:")
    print("                        tools/list -> list_toolsets -> describe_toolsets")
    print("                        (EditorAppToolset + any SceneCapture toolset),")
    print("                        then a bounded attempt of CaptureViewport")
    print("                        (the 5.8 contract; ABSENT in UE 5.9), then")
    print("                        CaptureGameViewport if the enumeration found it")
    print("                      no image -> frame marked UMG_CAPTURE_UNVERIFIED,")
    print("                      exact error kept; the pack continues")
    print("  route 2 (3D)      : UnrealEditorSubsystem.set_level_viewport_camera_info +")
    print("                      AutomationLibrary.take_high_res_screenshot,")
    print("                      3 settle frames, last kept, harvested from")
    print("                      Saved\\Screenshots (engine-chosen destination)")
    print("  route 3 (window)  : MCP CaptureEditorImage {}, then {bShowUI:true};")
    print("                      whole editor window -- the only remaining")
    print("                      UMG-inclusive candidate if route 1 is absent")
    print("  outputs           : %s" % os.path.join(HERE_DIR, "render_capture.json"))
    print("                      E:\\GNight\\_staging\\shots\\w10a\\<tag>.png")
    print("                      E:\\GNight\\_staging\\shots\\w10a\\<tag>_native.png")
    print("                      E:\\GNight\\_staging\\shots\\w10a\\<tag>_win.png")
    print("  UNVERIFIED here   : whether any MCP route answers from inside the editor")
    print("                      (game-thread dispatch), and whether any frame shows")
    print("                      UMG; headless UMG pixels come from the suite's")
    print("                      FWidgetRenderer tests, not from this script")


if _dry_requested():
    print_plan()
    raise SystemExit(0)

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# See level_probe.py: capture the entry flag, THEN import siblings as libraries.
_ENTRY = not C.NO_AUTORUN
C.NO_AUTORUN = True

import level_probe as LP                                        # noqa: E402

REPORT = os.path.join(C.HERE, "render_capture.json")

# The 5.8 capture contract, kept verbatim for the probe attempt. All six keys were
# required by CaptureViewport; nothing on 5.9 reads them (the tool is absent), and
# CaptureGameViewport takes no annotations, so this dict is inert unless a future
# build resurrects the 5.8 tool.
ANNOT = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
         "maxLabels": 0}

SETTLE = 3          # minimum the capture rule allows; 3 is the default here

# Bounds are SECONDS OF WALL TIME, not frame counts. A frame-count bound becomes a
# different wall time on a slow editor, which is how a "bounded" probe stops being
# one (AGENTS: a verification that can hang is a verification that never runs).
PROBE_LIMIT_S = 30.0
CAPTURE_LIMIT_S = 40.0
NATIVE_WAIT_S = 12.0

# take_high_res_screenshot renders at the requested size; the render gate judges a
# 1080p frame (the HUD clock must be legible at that size).
NATIVE_W, NATIVE_H = 1920, 1080
SCREENSHOT_DIR = r"E:\GNight\Saved\Screenshots"
PNG_B64_MAGIC = "iVBORw0KGgo"

# Set exactly once by ensure_probe(); read by probe_summary()/shot().
PROBE = None


def out(msg):
    C.log("RENDER " + str(msg))


# ------------------------------------------------------------- bounded plumbing
def ensure_mcp(seconds=30.0):
    """Generator. Connect the MCP client once, bounded in WALL time."""
    if C.MCP.sid is not None:
        return C.MCP.sid
    t = C.MCP.submit(C.MCP.connect)
    if not (yield from await_for(t, seconds)):
        raise RuntimeError("MCP connect never returned within %.0f s" % seconds)
    if t.error:
        raise RuntimeError("MCP connect: %s" % t.error)
    out("MCP connected sid=%s" % str(t.value)[:12])
    return t.value


def await_for(ticket, seconds):
    """Generator. Yield until the ticket is done or `seconds` of wall time pass."""
    t0 = time.time()
    while not ticket.done and (time.time() - t0) < float(seconds):
        yield
    return ticket.done


def _next_id():
    return int(time.time() * 1000) % 100000


def _post_sse(body):
    """WORKER THREAD ONLY: one JSON-RPC POST, SSE decoded."""
    _sid, raw = C.MCP._post(body)
    return C.MCP._sse(raw)


def rpc_raw(body, seconds):
    """Generator. A raw JSON-RPC call on a worker, bounded in wall time."""
    t = C.MCP.submit(lambda: _post_sse(body))
    if not (yield from await_for(t, seconds)):
        raise RuntimeError("%s never returned within %.0f s"
                           % (body.get("method"), seconds))
    if t.error:
        raise RuntimeError("%s: %s" % (body.get("method"), t.error))
    return t.value


def call_toolset_raw(toolset, tool, args, seconds):
    """Generator. tools/call -> call_tool(toolset_name, tool_name, arguments).

    Returns the RAW JSON-RPC message, so an image that arrives as an MCP content
    block survives (C.MCP.call joins text blocks only).
    """
    body = {"jsonrpc": "2.0", "id": _next_id(), "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset,
                                     "tool_name": tool,
                                     "arguments": args}}}
    msg = yield from rpc_raw(body, seconds)
    if isinstance(msg, dict) and "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:400])
    return msg


def _value_from_msg(msg):
    """The JSON value of a tools/call response (text content unwrapped).

    Mirrors C.MCP.call's unwrapping, but takes an already-fetched message so the
    raw form is still available to _first_png_b64 for image content blocks.
    """
    if not isinstance(msg, dict):
        return C.MCP._unwrap(msg)
    res = msg.get("result")
    if not isinstance(res, dict):
        res = msg
    content = res.get("content")
    if isinstance(content, list) and content:
        return C.MCP._unwrap("\n".join(str(x.get("text", "")) for x in content))
    return C.MCP._unwrap(res)


def rpc_tool(tool_name, arguments, seconds):
    """Generator. A TOP-LEVEL MCP tool through call_tool (no toolset_name)."""
    body = {"jsonrpc": "2.0", "id": _next_id(), "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"tool_name": tool_name,
                                     "arguments": arguments}}}
    msg = yield from rpc_raw(body, seconds)
    if isinstance(msg, dict) and "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:400])
    return _value_from_msg(msg)


def mcp_tool_opt(toolset, tool, args, seconds):
    """Generator. A toolset call that reports failure instead of raising."""
    try:
        msg = yield from call_toolset_raw(toolset, tool, args, seconds)
        return {"ok": True, "value": _value_from_msg(msg)}
    except Exception as exc:                              # noqa: BLE001
        return {"ok": False, "error": "%s: %s"
                % (type(exc).__name__, str(exc)[:600])}


# --------------------------------------------------------------- result helpers
def _find_png_string(obj, depth=0):
    """First base64 PNG string anywhere in a JSON-shaped value, or ''."""
    if depth > 8:
        return ""
    if isinstance(obj, str):
        s = obj.strip()
        if s.startswith("data:image") and "," in s:
            s = s.split(",", 1)[1]
        return s if s.startswith(PNG_B64_MAGIC) else ""
    if isinstance(obj, dict):
        for v in obj.values():
            r = _find_png_string(v, depth + 1)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_png_string(v, depth + 1)
            if r:
                return r
    return ""


def _first_png_b64(msg):
    """Base64 PNG out of an MCP tools/call response, whatever its envelope.

    (a) ``result.content[]`` blocks of type image -- how the SceneCapture toolset
        media extraction ships a capture;
    (b) a JSON return value carrying ``image.data`` -- the 5.8 CaptureViewport shape;
    (c) a recursive fallback for any string with the PNG base64 magic.
    """
    if not isinstance(msg, dict):
        return ""
    res = msg.get("result")
    if not isinstance(res, dict):
        res = msg
    texts = []
    blocks = res.get("content")
    if isinstance(blocks, list):
        for b in blocks:
            if not isinstance(b, dict):
                continue
            d = b.get("data")
            if isinstance(d, str) and d.strip().startswith(PNG_B64_MAGIC):
                return d.strip()
            if isinstance(b.get("text"), str):
                texts.append(b["text"])
    val = C.MCP._unwrap("\n".join(texts)) if texts else C.MCP._unwrap(res)
    return _find_png_string(val)


def _tool_names_from_list(msg):
    if not isinstance(msg, dict):
        return []
    res = msg.get("result") if isinstance(msg.get("result"), dict) else msg
    names = []
    tools = res.get("tools")
    if isinstance(tools, list):
        for t in tools:
            if isinstance(t, dict) and isinstance(t.get("name"), str):
                names.append(t["name"])
    return names


def _toolset_tools(value, toolset_name):
    """Exact tool names from a describe_toolsets return (tolerant of the envelope)."""
    d = value
    if isinstance(d, str):
        try:
            d = json.loads(d)
        except ValueError:
            return []
    if not isinstance(d, dict):
        return []
    toolsets = d.get("toolsets")
    if not isinstance(toolsets, dict):
        return []
    entry = toolsets.get(toolset_name)
    if not isinstance(entry, dict):
        return []
    tools = entry.get("tools")
    if not isinstance(tools, list):
        return []
    return [t.get("name") for t in tools
            if isinstance(t, dict) and isinstance(t.get("name"), str)]


# -------------------------------------------------------------------- the probe
def ensure_probe():
    """Generator. Run ONCE, at first use; record the real tool surface and the
    bounded CaptureViewport attempt. NEVER raises -- every failure is a datum.

    Shape of PROBE:
      mcp                     True/False, mcp_error
      tools_list              exact names from tools/list (tool search on 5.9 default
                              exposes only the four meta-tools)
      catalog                 exact toolset names from list_toolsets
      toolsets                {name: {"ok": True, "tools": [exact names]} | {"ok": False, "error": ...}}
      capture_viewport        {"ok": True, "has_image": bool} | {"ok": False, "error": "..."}
      capture_game_viewport   same shape, only attempted when enumerated
      umg_route               {"toolset": ..., "tool": ..., "args": {...}} on success
      verdict                 UMG_ROUTE_FOUND | UMG_ROUTE_UNAVAILABLE | NO_MCP
    """
    global PROBE
    if PROBE is not None:
        return PROBE
    P = {"at": C.iso(), "mcp": False, "mcp_error": None,
         "tools_list": None, "tools_list_error": None,
         "catalog": None, "catalog_error": None, "catalog_source": None,
         "toolsets": {},
         "capture_viewport": None, "capture_game_viewport": None,
         "umg_route": None, "verdict": None}
    PROBE = P

    try:
        yield from ensure_mcp()
        P["mcp"] = True
    except Exception as exc:                              # noqa: BLE001
        P["mcp_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        P["verdict"] = "NO_MCP"
        out("PROBE MCP unavailable: %s" % P["mcp_error"])
        return P

    # ---- 1. tools/list (follow at most 3 pages) -----------------------------
    names = []
    try:
        cursor = None
        for _page in range(3):
            params = {"cursor": cursor} if cursor else {}
            msg = yield from rpc_raw({"jsonrpc": "2.0", "id": _next_id(),
                                      "method": "tools/list", "params": params},
                                     PROBE_LIMIT_S)
            names.extend(_tool_names_from_list(msg))
            res = msg.get("result") if isinstance(msg, dict) else None
            cursor = res.get("nextCursor") if isinstance(res, dict) else None
            if not cursor:
                break
        P["tools_list"] = names[:80]
        out("PROBE tools/list n=%d names=%s"
            % (len(names), ", ".join(names[:32]) or "<none>"))
    except Exception as exc:                              # noqa: BLE001
        P["tools_list_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        out("PROBE tools/list FAILED %s" % P["tools_list_error"])

    # ---- 2. list_toolsets (top-level; only registered in tool-search mode) --
    catalog = []
    search_on = (not names) or ("list_toolsets" in names) or ("describe_toolsets" in names)
    if search_on:
        try:
            v = yield from rpc_tool("list_toolsets", {}, PROBE_LIMIT_S)
            if isinstance(v, dict):
                v = v.get("text") or json.dumps(v)
            text = str(v)
            P["catalog_text"] = text[:4000]
            for ln in text.splitlines():
                ln = ln.strip()
                if ln.startswith("- "):
                    catalog.append(ln[2:].split(":", 1)[0].strip())
            P["catalog"] = catalog[:80]
            P["catalog_source"] = "list_toolsets"
            out("PROBE list_toolsets n=%d names=%s"
                % (len(catalog), ", ".join(catalog[:32]) or "<none>"))
        except Exception as exc:                          # noqa: BLE001
            P["catalog_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
            out("PROBE list_toolsets FAILED %s" % P["catalog_error"])
    if not catalog and names:
        # Tool search OFF: every toolset tool is registered natively as
        # "<Toolset>.<Tool>"; the toolset names are recoverable from the prefix.
        catalog = sorted(set(n.rsplit(".", 1)[0] for n in names if "." in n))
        P["catalog"] = catalog[:80]
        P["catalog_source"] = "tools/list (tool search off?)"
        out("PROBE toolset names from tools/list: %s"
            % (", ".join(catalog[:32]) or "<none>"))

    # ---- 3. describe the capture-bearing toolsets ---------------------------
    targets = [C.MCP_TSET]
    for t in catalog:
        low = t.lower()
        if ("scenecapture" in low or "capture" in low) and t not in targets:
            targets.append(t)
    for tset in targets[:4]:
        try:
            v = yield from rpc_tool("describe_toolsets",
                                    {"toolset_names": [tset],
                                     "include_schemas": False},
                                    PROBE_LIMIT_S)
            tools = _toolset_tools(v, tset)
            if not tools and isinstance(v, dict):
                # Not fatal, but the reason matters: the map's real keys are the
                # evidence that the requested name was wrong (a guessed name reads
                # exactly like an empty toolset otherwise).
                P.setdefault("toolsets_missing", {})[tset] = list(
                    (v.get("toolsets") or {}).keys())[:20]
            P["toolsets"][tset] = {"ok": True, "tools": tools[:120]}
            caps = [n for n in tools if "capture" in n.lower()]
            out("PROBE toolset %-38s tools=%-3d capture=%s"
                % (tset, len(tools), ", ".join(caps) or "<none>"))
        except Exception as exc:                          # noqa: BLE001
            P["toolsets"][tset] = {"ok": False,
                                   "error": "%s: %s" % (type(exc).__name__,
                                                        str(exc)[:400])}
            out("PROBE describe_toolsets %s FAILED %s"
                % (tset, P["toolsets"][tset]["error"]))

    # ---- 4. attempt CaptureViewport, bounded -------------------------------
    cam = camera_xf(C.gw())
    vp_args = {"captureTransform": cam, "annotations": ANNOT, "bShowUI": True}
    try:
        msg = yield from call_toolset_raw(C.MCP_TSET, "CaptureViewport",
                                          vp_args, PROBE_LIMIT_S)
        b64 = _first_png_b64(msg)
        P["capture_viewport"] = {"ok": True, "has_image": bool(b64),
                                 "b64_len": len(b64)}
        out("PROBE CaptureViewport OK has_image=%s" % bool(b64))
        if b64:
            P["umg_route"] = {"toolset": C.MCP_TSET, "tool": "CaptureViewport",
                              "args": vp_args}
    except Exception as exc:                              # noqa: BLE001
        P["capture_viewport"] = {"ok": False,
                                 "error": "%s: %s" % (type(exc).__name__,
                                                      str(exc)[:600])}
        out("PROBE CaptureViewport FAILED %s"
            % P["capture_viewport"]["error"][:300])

    # ---- 5. the 5.9 UMG route, only if the enumeration found it ------------
    scene_tset = None
    for t in catalog:
        if "scenecapture" in t.lower():
            scene_tset = t
            break
    gv_tools = (P["toolsets"].get(scene_tset) or {}).get("tools") or []
    # The describe_toolsets names are FULLY QUALIFIED
    # ("SceneCaptureToolset.SceneCaptureToolset.CaptureGameViewport"), which the
    # 2026-12-09 run proved: a bare `"CaptureGameViewport" in gv_tools` test read
    # enumerated=False while the name sat in the same list, and the UMG route was
    # never attempted.  Match on the suffix.
    gv_names = [n for n in gv_tools
                if n == "CaptureGameViewport"
                or str(n).endswith(".CaptureGameViewport")]
    if P["umg_route"] is None and scene_tset and gv_names:
        gv_args = {"MaxResolution": 1920}
        try:
            msg = yield from call_toolset_raw(scene_tset, "CaptureGameViewport",
                                              gv_args, PROBE_LIMIT_S)
            b64 = _first_png_b64(msg)
            P["capture_game_viewport"] = {"ok": True, "has_image": bool(b64),
                                          "b64_len": len(b64),
                                          "enumerated_as": gv_names[0]}
            out("PROBE CaptureGameViewport OK has_image=%s" % bool(b64))
            if b64:
                P["umg_route"] = {"toolset": scene_tset,
                                  "tool": "CaptureGameViewport",
                                  "args": gv_args}
        except Exception as exc:                          # noqa: BLE001
            P["capture_game_viewport"] = {"ok": False,
                                          "error": "%s: %s"
                                          % (type(exc).__name__, str(exc)[:600])}
            out("PROBE CaptureGameViewport FAILED %s"
                % P["capture_game_viewport"]["error"][:300])
    elif P["umg_route"] is None:
        P["capture_game_viewport"] = {
            "ok": False,
            "error": "not attempted: toolset=%s, CaptureGameViewport enumerated=%s "
                     "(tools seen: %s)"
                     % (scene_tset or "<none>", bool(gv_names),
                        ", ".join(str(n) for n in gv_tools[:8]) or "<none>")}

    P["verdict"] = ("UMG_ROUTE_FOUND" if P["umg_route"]
                    else "UMG_ROUTE_UNAVAILABLE")
    out("PROBE VERDICT %s" % P["verdict"])
    return P


def probe_summary(P=None):
    """A JSON-safe condensation of PROBE, embedded in every shot and run_all."""
    P = PROBE if P is None else P
    if not P:
        return None
    return {
        "verdict": P.get("verdict"),
        "mcp": P.get("mcp"),
        "mcp_error": P.get("mcp_error"),
        "umg_route": P.get("umg_route"),
        "capture_viewport": P.get("capture_viewport"),
        "capture_game_viewport": P.get("capture_game_viewport"),
        "tools_list": (P.get("tools_list") or [])[:40],
        "catalog": (P.get("catalog") or [])[:40],
        "catalog_source": P.get("catalog_source"),
        "toolsets": dict((k, (v.get("tools") if v.get("ok") else v.get("error")))
                         for k, v in (P.get("toolsets") or {}).items()),
    }


def umg_unverified_reason(P):
    """The exact reason string stored on a frame whose UMG route produced nothing."""
    parts = []
    cv = P.get("capture_viewport")
    if cv:
        parts.append("CaptureViewport: %s"
                     % (cv.get("error") if not cv.get("ok")
                        else "returned no image payload"))
    else:
        parts.append("CaptureViewport: not attempted (%s)"
                     % (P.get("mcp_error") or P.get("verdict") or "unknown"))
    gv = P.get("capture_game_viewport")
    if gv:
        parts.append("CaptureGameViewport: %s"
                     % (gv.get("error") if not gv.get("ok")
                        else "returned no image payload"))
    if not P.get("mcp"):
        parts.append("no MCP session (tools/list never ran)")
    elif P.get("tools_list") is not None:
        parts.append("tools/list=%s"
                     % (",".join((P.get("tools_list") or [])[:12]) or "<empty>"))
    return " | ".join(parts)


# --------------------------------------------------------------------- cameras
def camera_xf(world):
    """A valid camera: on the player pawn if there is one, else a sane default.

    Built from a READING of the pawn, never from unreal.Rotator(...) positional
    arguments -- AGENTS section 2.5 records that those are (roll, pitch, yaw).
    Nothing here constructs a Rotator.
    """
    pawn = C.attempt("cam.pawn",
                     lambda: unreal.GameplayStatics.get_player_pawn(world, 0))
    if pawn is None:
        out("no player pawn -- camera defaults to (0,0,100) yaw 0")
        return {"location": {"x": 0.0, "y": 0.0, "z": 100.0},
                "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
                "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}
    loc = C.attempt("cam.pawn.loc", lambda: pawn.get_actor_location())
    rot = C.attempt("cam.pawn.rot", lambda: pawn.get_actor_rotation())
    lx = float(getattr(loc, "x", 0.0)); ly = float(getattr(loc, "y", 0.0))
    lz = float(getattr(loc, "z", 0.0))
    rp = float(getattr(rot, "pitch", 0.0)); ry = float(getattr(rot, "yaw", 0.0))
    return {"location": {"x": lx, "y": ly, "z": lz + 80.0},
            "rotation": {"pitch": rp, "yaw": ry, "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}


def _set_viewport_camera(cam):
    """Set the primary level viewport camera. -> {"ok","via","error"}.

    UnrealEditorSubsystem is the 5.9 route (UnrealEditorSubsystem.h:41-42). The
    5.8-era EditorLevelLibrary spelling is a recorded fallback, not the primary.
    Rotator is built with KEYWORDS: positional args follow MakeRotator's
    (roll, pitch, yaw) order (AGENTS section 2.5), and keywords are the safe form.
    Vector has no native-make short-circuit, so positional (x, y, z) is safe.
    """
    loc = cam.get("location") or {}
    rot = cam.get("rotation") or {}
    v = unreal.Vector(float(loc.get("x", 0.0)), float(loc.get("y", 0.0)),
                      float(loc.get("z", 0.0)))
    r = unreal.Rotator(pitch=float(rot.get("pitch", 0.0)),
                       yaw=float(rot.get("yaw", 0.0)),
                       roll=float(rot.get("roll", 0.0)))
    D = {"ok": False, "via": None, "error": None}
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        ues.set_level_viewport_camera_info(v, r)
        D.update(ok=True,
                 via="UnrealEditorSubsystem.set_level_viewport_camera_info")
        return D
    except Exception as exc:                              # noqa: BLE001
        D["error"] = "UnrealEditorSubsystem: %s: %s" % (type(exc).__name__,
                                                        str(exc)[:300])
    ell = getattr(unreal, "EditorLevelLibrary", None)
    if ell is not None and hasattr(ell, "set_level_viewport_camera_info"):
        try:
            ell.set_level_viewport_camera_info(v, r)
            D.update(ok=True,
                     via="EditorLevelLibrary.set_level_viewport_camera_info (5.8 spelling)")
            return D
        except Exception as exc:                          # noqa: BLE001
            D["error"] += " | EditorLevelLibrary: %s: %s" % (type(exc).__name__,
                                                             str(exc)[:300])
    return D


# ------------------------------------------------------------ MCP capture routes
def _route_worker(toolset, tool, args):
    """WORKER THREAD: MCP call + PNG decode, both off the game thread."""
    body = {"jsonrpc": "2.0", "id": _next_id(), "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset,
                                     "tool_name": tool,
                                     "arguments": args}}}
    msg = _post_sse(body)
    if isinstance(msg, dict) and "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:400])
    b64 = _first_png_b64(msg)
    return {"b64": b64, "metrics": C.png_metrics(b64) if b64 else None}


def grab_via_route(route, cam, b_show_ui, seconds=CAPTURE_LIMIT_S):
    """Generator. One call on the PROBED route; raises on failure (bounded)."""
    toolset = route["toolset"]
    tool = route["tool"]
    if tool == "CaptureViewport":
        args = {"captureTransform": cam, "annotations": ANNOT,
                "bShowUI": bool(b_show_ui)}
    else:
        args = {"MaxResolution": NATIVE_W}
    t = C.MCP.submit(lambda: _route_worker(toolset, tool, args))
    if not (yield from await_for(t, seconds)):
        raise RuntimeError("%s.%s never returned within %.0f s"
                           % (toolset, tool, seconds))
    if t.error:
        raise RuntimeError("%s.%s: %s" % (toolset, tool, t.error))
    return t.value


def grab_window(seconds=CAPTURE_LIMIT_S):
    """Generator. CaptureEditorImage, schema unknown -- two attempts, every error kept.

    Raw toolset calls (not C.MCP.call) so an image returned as an MCP content block
    survives, and wall-clock bounded so a missing tool cannot stall the pack.
    """
    errs = []
    for args in ({}, {"bShowUI": True}):
        try:
            msg = yield from call_toolset_raw(C.MCP_TSET, "CaptureEditorImage",
                                              args, seconds)
        except Exception as exc:                          # noqa: BLE001
            errs.append({"args": args,
                         "error": "%s: %s" % (type(exc).__name__, str(exc)[:600])})
            continue
        b64 = _first_png_b64(msg)
        if b64:
            return {"ok": True, "args": args, "b64": b64, "errors": errs}
        errs.append({"args": args,
                     "error": "tool answered but returned no image payload"})
    return {"ok": False, "b64": "", "errors": errs}


# --------------------------------------------------------------- native 3D route
def _harvest_native(prefix, after, wait_s):
    """Generator. The LAST PNG under Saved/Screenshots whose stem starts with
    `prefix` and whose mtime is > `after`, once its size is stable. None on timeout.

    The engine chooses the destination: FPaths::ScreenShotDir(), not the path a
    script passes (art_pass_park.py:943-967, verify_loop.py:140-143).
    """
    deadline = time.time() + float(wait_s)
    while time.time() < deadline:
        cands = []
        for base, _dirs, files in os.walk(SCREENSHOT_DIR):
            for fn in files:
                if not fn.lower().endswith(".png") or not fn.startswith(prefix):
                    continue
                p = os.path.join(base, fn)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                if st.st_mtime > after:
                    cands.append((p, st.st_mtime, st.st_size))
        if cands:
            cands.sort(key=lambda x: x[1])
            p, mt, size = cands[-1]
            if size >= 2000 and (time.time() - mt) >= 0.4:
                return p
        yield
    return None


def _decode_offthread(b64, seconds=30.0):
    """Generator. PNG metrics on a worker thread; None if it does not finish."""
    t = C.MCP.submit(lambda: C.png_metrics(b64))
    if not (yield from await_for(t, seconds)):
        out("png metrics decode never returned within %.0f s" % seconds)
        return None
    if t.error:
        out("png metrics decode failed: %s" % str(t.error)[:300])
        return None
    return t.value


def capture_native(tag, cam, settle=SETTLE, wait_s=NATIVE_WAIT_S, min_mean=0.0):
    """Generator. The native 3D route -- 3D ONLY, no UMG (UnrealClient.cpp:1806).

    set_level_viewport_camera_info + `HighResShot filename=... WxH`, `settle`
    frames requested on consecutive ticks, the LAST kept. During PIE the frame is
    the game view. On a cold editor (shaders compiling) a mean below `min_mean` is
    retried once after 25 s, and the retry is recorded, not hidden.

    REQUEST ROUTE CHANGED 2026-12-08 (editor lane, after w10a run 1 wedged):
    the original `unreal.AutomationLibrary.take_high_res_screenshot(...)` maps to
    `UAutomationBlueprintFunctionLibrary::TakeHighResScreenshot`, which calls
    `FinishLoadingBeforeScreenshot()` -> `FAssetCompilingManager::FinishAllCompilation()`
    SYNCHRONOUSLY ON THE GAME THREAD (AutomationBlueprintFunctionLibrary.cpp:1265).
    Run 1 blocked there 10+ min while every FDebugViewModePS SCW job failed with
    "Crash inside the platform compiler" (w10a_editor.log:3743-3785); the game
    thread never advanced past frame [675], and the pack's wall-clock bounds could
    not fire because nothing was ticking. The console path below
    (UGameViewportClient::HandleHighresScreenshotCommand, GameViewportClient.cpp:4259)
    only QUEUES the request (`Viewport->TakeHighResScreenShot()`) and returns, so
    the harvest wait below is a real bound. `lib` is no longer required.
    """
    R = {"route": "native: UnrealEditorSubsystem.set_level_viewport_camera_info + "
                  "console 'HighResShot filename=<name> WxH' + harvest",
         "ok": False, "settle": settle, "attempts": [], "errors": [],
         "requests": [], "umg": False}
    safe = re.sub(r"[^A-Za-z0-9_]", "_", tag)
    retries = 2 if min_mean > 0 else 1
    for attempt in range(1, retries + 1):
        R["camera_set"] = _set_viewport_camera(cam)
        if not R["camera_set"].get("ok"):
            R["errors"].append("attempt %d camera: %s"
                               % (attempt, R["camera_set"].get("error")))
        stamp = time.strftime("%H%M%S")
        prefix = "w10a_%s_%s_a%d" % (safe, stamp, attempt)
        t0 = time.time()
        for i in range(settle):
            name = "%s_f%d" % (prefix, i)
            cmd = "HighResShot filename=%s %dx%d" % (name, NATIVE_W, NATIVE_H)
            try:
                world = C.gw() or C.ew()
                rv = unreal.SystemLibrary.execute_console_command(world, cmd)
                R["requests"].append({"cmd": cmd, "return": str(rv)[:100]})
            except Exception as exc:                      # noqa: BLE001
                R["errors"].append("attempt %d request %d: %s: %s"
                                   % (attempt, i, type(exc).__name__,
                                      str(exc)[:300]))
            yield
        src = yield from _harvest_native(prefix, t0, wait_s)
        if not src:
            R["errors"].append(
                "attempt %d: no PNG with prefix %s under %s within %.0f s"
                % (attempt, prefix, SCREENSHOT_DIR, wait_s))
            if R.get("ok"):
                break            # an earlier attempt already produced a frame
            if attempt < retries:
                yield from C.wait(5.0)
                continue
            R["error"] = R["errors"][-1]
            return R
        try:
            with open(src, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            R["errors"].append("attempt %d read %s: %s" % (attempt, src, exc))
            if R.get("ok"):
                break
            if attempt < retries:
                yield from C.wait(5.0)
                continue
            R["error"] = R["errors"][-1]
            return R
        b64 = base64.b64encode(data).decode("ascii")
        metrics = yield from _decode_offthread(b64)
        dst = os.path.join(C.SHOTS, tag + "_native.png")
        try:
            with open(dst, "wb") as fh:
                fh.write(data)
        except OSError as exc:                            # noqa: BLE001
            R["errors"].append("attempt %d write %s: %s" % (attempt, dst, exc))
            dst = src
        R["attempts"].append({"attempt": attempt, "source": src,
                              "prefix": prefix, "bytes": len(data),
                              "seconds": round(time.time() - t0, 2),
                              "mean": (metrics or {}).get("mean")})
        R.update(ok=True, path=dst, bytes=len(data), metrics=metrics)
        out("%-24s native %s  %s"
            % (tag, os.path.basename(dst), C.fmt_metrics(metrics)))
        mean = (metrics or {}).get("mean", 0.0) or 0.0
        if mean >= min_mean or attempt == retries:
            return R
        out("%-24s native mean %.2f < %.2f -- waiting 25 s for shaders/exposure"
            % (tag, mean, min_mean))
        yield from C.wait(25.0)
    return R


# ------------------------------------------------------------------------ shots
def shot(tag, note, cam=None, b_show_ui=True, settle=SETTLE, retries=2, min_mean=0.0):
    """Generator. Probe-driven capture. NEVER raises, so a missing route cannot
    cost the packs that follow.

    Route order per frame:
      1  the PROBED MCP UMG route (CaptureViewport, or CaptureGameViewport), with
         `settle` frames and a recorded exposure curve;
      2  the native 3D route (always, guaranteed to exist on 5.9);
      3  the editor-window route (always attempted, bounded).
    A frame whose route 1 produced nothing is marked UMG_CAPTURE_UNVERIFIED with
    `umg_reason` carrying the exact error/enumeration text. `path` is set ONLY to
    a route-1 image; the native companion lives under native_3d.path so a render
    gate can never mistake a HUD-less 3D frame for the UMG screen.
    """
    R = {"tag": tag, "note": note, "started": C.iso(), "attempts": [], "errors": []}
    world = C.gw()
    if cam is None:
        cam = camera_xf(world)
    R["camera"] = cam

    P = yield from ensure_probe()
    R["probe"] = probe_summary(P)
    route = P.get("umg_route")
    R["umg_route"] = route
    R["umg_status"] = None

    # ---- route 1: the probed MCP UMG route ---------------------------------
    if route:
        captured = False
        for attempt in range(1, retries + 1):
            curve = []
            last = None
            t_attempt = time.time()
            try:
                if route["tool"] == "CaptureViewport":
                    s = yield from mcp_tool_opt(C.MCP_TSET, "SetCameraTransform",
                                                {"transform": cam}, 10.0)
                    if not s.get("ok"):
                        R["errors"].append("SetCameraTransform: %s"
                                           % str(s.get("error"))[:300])
                for _i in range(settle):
                    v = yield from grab_via_route(route, cam, b_show_ui)
                    if v.get("metrics"):
                        curve.append(v["metrics"].get("mean"))
                    last = v
            except Exception as exc:                      # noqa: BLE001
                R["errors"].append("attempt %d %s.%s: %s"
                                   % (attempt, route["toolset"], route["tool"],
                                      str(exc)[:600]))
                out("%-24s UMG_CAPTURE_UNVERIFIED (attempt %d): %s"
                    % (tag, attempt, str(exc)[:200]))
                yield from C.wait(2.0)
                continue
            R["attempts"].append({"attempt": attempt, "curve": curve,
                                  "seconds": round(time.time() - t_attempt, 2)})
            if last and last.get("b64"):
                saved = C.save_png(tag, last["b64"])
                R["umg"] = {"path": saved["path"], "bytes": saved["bytes"],
                            "metrics": saved["metrics"], "curve": curve,
                            "route": route}
                R["path"] = saved["path"]
                R["bytes"] = saved["bytes"]
                R["metrics"] = saved["metrics"]
                R["umg_status"] = "CAPTURE_ROUTE_RETURNED_IMAGE"
                captured = True
                out("%-24s umg %s  %s  curve=%s"
                    % (tag, os.path.basename(saved["path"]),
                       C.fmt_metrics(saved["metrics"]),
                       ",".join("%.1f" % x for x in curve if x is not None)))
            else:
                R["errors"].append("attempt %d: route returned no image payload"
                                   % attempt)
            mean = (R.get("metrics") or {}).get("mean", 0.0)
            if mean >= min_mean or attempt == retries:
                break
            out("%-24s mean %.2f < %.2f -- waiting 25 s for shaders/exposure, retrying"
                % (tag, mean, min_mean))
            yield from C.wait(25.0)
        if not captured:
            R["umg_status"] = "UMG_CAPTURE_UNVERIFIED"
            R["umg_reason"] = (R["errors"][-1] if R["errors"]
                               else "route returned no image payload")
    else:
        R["umg_status"] = "UMG_CAPTURE_UNVERIFIED"
        R["umg_reason"] = umg_unverified_reason(P)
        out("%-24s UMG_CAPTURE_UNVERIFIED: %s" % (tag, R["umg_reason"][:220]))

    # ---- route 2: the native 3D route (always) -----------------------------
    try:
        nat = yield from capture_native(tag, cam, settle=SETTLE,
                                        wait_s=NATIVE_WAIT_S, min_mean=min_mean)
    except Exception as exc:                              # noqa: BLE001
        nat = {"ok": False, "error": "%s: %s" % (type(exc).__name__,
                                                 str(exc)[:600])}
        out("%-24s native route EXCEPTION %s" % (tag, str(exc)[:200]))
    R["native_3d"] = nat
    if not R.get("metrics") and nat.get("metrics"):
        R["metrics"] = nat["metrics"]

    # ---- route 3: the whole editor window (bounded, best effort) -----------
    try:
        w = yield from grab_window()
        R["window"] = {"ok": w["ok"], "errors": w["errors"]}
        if w["ok"] and w["b64"]:
            saved = C.save_png(tag + "_win", w["b64"])
            R["window"].update({"path": saved["path"], "bytes": saved["bytes"],
                                "metrics": saved["metrics"],
                                "note": "whole editor window; the only remaining "
                                        "UMG-inclusive candidate if route 1 is absent"})
            out("%-24s window %s %s"
                % (tag, os.path.basename(saved["path"]),
                   C.fmt_metrics(saved["metrics"])))
        elif w["ok"]:
            R["window"]["note"] = "tool answered but returned no image payload"
    except Exception as exc:                              # noqa: BLE001
        R["window"] = {"ok": False, "errors": [str(exc)[:600]]}
        out("%-24s window route failed: %s" % (tag, str(exc)[:200]))

    R["finished"] = C.iso()
    return R


def capture_hires(tag, wait_s=45.0):
    """Generator. 3D-only companion frame via the native route (NO UMG).

    Kept as a public helper even though shot() now always takes the native
    companion itself; the destination is the engine's screenshot dir and the
    harvest is by filename prefix (art_pass_park.py:943-967).
    """
    cam = camera_xf(C.gw())
    R = yield from capture_native(tag + "_hires", cam, settle=SETTLE,
                                  wait_s=wait_s)
    R["tag"] = tag + "_hires"
    return R


# ------------------------------------------------------------------- UI screens
def menu_ref():
    w = C.gw()
    if w is None:
        return None
    return C.attempt("menu.get_system",
                     lambda: unreal.GNMenuSystem.get_menu_system(w))


def menu_state():
    m = menu_ref()
    if m is None:
        return {"ok": False, "error": "no GNMenuSystem on the PIE game instance"}
    return {"ok": True,
            "open": bool(C.attempt("menu.is_open", lambda: m.is_menu_open(), False)),
            "screen": str(C.attempt("menu.screen", lambda: m.get_active_screen())),
            "widget": str(C.attempt("menu.widget",
                                    lambda: m.get_presented_widget().get_name()))}


def capture_menu():
    """Generator.  Main menu frame; opens it if the GameMode has not presented it."""
    R: dict = {"tag": "menu_main"}
    if C.gw() is None:
        R["error"] = ("no PIE game world -- a capture here would show the EDITOR "
                      "world, which is a false frame")
        out("menu_main SKIPPED: no PIE game world")
        return R
    st = menu_state()
    R["state_before"] = st
    m = menu_ref()
    if m is not None and not st.get("open"):
        C.attempt("menu.open_main_menu", lambda: m.open_main_menu())
        yield from C.wait(1.0)
    R["state_after"] = menu_state()
    R["shot"] = yield from shot("menu_main",
                                "main menu, three rows expected (Play / Settings / Quit)",
                                min_mean=1.0)
    return R


def capture_settings():
    """Generator.  Settings top, scrolled to the bottom (Back visible), then Back.

    The scroll is read back as NUMBERS: get_scroll_offset vs get_scroll_offset_of_end
    (ScrollBox.h:293-309).  BackFromSettings' destination is asserted too, because
    the 2026-11-01 defect was exactly that it closed the menu and started the night.
    """
    R: dict = {"tag": "menu_settings"}
    if C.gw() is None:
        R["error"] = "no PIE game world"
        out("menu_settings SKIPPED: no PIE game world")
        return R
    m = menu_ref()
    if m is None:
        R["error"] = "no GNMenuSystem"
        return R
    C.attempt("menu.open_settings", lambda: m.open_settings())
    yield from C.wait(1.0)
    R["state_top"] = menu_state()
    R["shot_top"] = yield from shot("menu_settings_top",
                                    "settings page at the top; check the first rows render")

    sc = None
    wgt = C.attempt("menu.presented", lambda: m.get_presented_widget())
    if wgt is not None:
        # GetPageScroller() is the BlueprintCallable seam: the property itself
        # is UPROPERTY(Transient) and Python refuses to read it ("is protected
        # and cannot be read" -- CanGetPropertyValue needs CPF_Edit/
        # CPF_BlueprintVisible, PropertyAccessUtil.cpp:425-433; measured
        # 2026-12-09). The property spellings are kept as fallbacks for a
        # build that predates the accessor.
        sc = C.attempt("menu.GetPageScroller",
                       lambda: wgt.get_page_scroller())
        if sc is None:
            sc = C.attempt("menu.PageScroller",
                           lambda: wgt.get_editor_property("PageScroller"))
        if sc is None:
            sc = C.attempt("menu.page_scroller",
                           lambda: wgt.get_editor_property("page_scroller"))
    if sc is None and wgt is None:
        # Last resort: the presented menu widget through the widget library
        # (WidgetBlueprintLibrary.h:303, proven at verify_loop.py:1764).
        lib = getattr(unreal, "WidgetBlueprintLibrary", None)
        widgets = (C.attempt("menu.widgets",
                             lambda: lib.get_all_widgets_of_class(
                                 C.gw(), unreal.GNMenuWidget, True))
                   if lib is not None else None)
        for w in (widgets or []):
            sc = C.attempt("menu.widget_scroller",
                           lambda w=w: w.get_editor_property("PageScroller"))
            if sc is not None:
                R["widget_source"] = "get_all_widgets_of_class"
                break
    R["scroller_found"] = sc is not None
    if sc is not None:
        C.attempt("scroll.scroll_to_end", lambda: sc.scroll_to_end())
        yield from C.wait(0.8)
        off = C.attempt("scroll.offset", lambda: sc.get_scroll_offset())
        end = C.attempt("scroll.end", lambda: sc.get_scroll_offset_of_end())
        R["scroll_offset"] = off
        R["scroll_end"] = end
        if off is not None and end is not None:
            R["at_end"] = bool(abs(end - off) <= 2.0)
    else:
        R["scroll_note"] = ("PageScroller unavailable; the fallback is a real wheel "
                            "scroll by the operator, or set_scroll_offset on the widget")
    R["shot_bottom"] = yield from shot("menu_settings_bottom",
                                       "settings scrolled to the bottom; Back must be visible",
                                       min_mean=1.0)

    C.attempt("menu.back_from_settings", lambda: m.back_from_settings())
    yield from C.wait(1.0)
    R["state_after_back"] = menu_state()
    # UENUM members reach Python as UPPER_SNAKE (EGNMenuScreen::MainMenu ->
    # unreal.EGNMenuScreen.MAIN_MENU), so a literal "MainMenu" substring test would
    # report False on a CORRECT product.  Compare case- and underscore-blind.
    scr = str(R["state_after_back"].get("screen", "")).lower().replace("_", "")
    R["back_returns_to_main_menu"] = ("mainmenu" in scr)
    out("SETTINGS back -> %s (%s)"
        % (R["state_after_back"].get("screen"),
           "MainMenu" if R["back_returns_to_main_menu"] else "NOT MainMenu"))
    return R


def capture_loading():
    """Generator.  The loading screen, built synthetically.

    GNLoadingScreen.h records that nothing in the module references it in
    production, so there is no gameplay path that shows it; the render gate still
    needs to see it.  Route A uses WidgetLibrary.create with the real player
    controller (UWidgetBlueprintLibrary::Create, WidgetBlueprintLibrary.h:33-34);
    route B is a transient new_object, which is how _staging/shoot_calib.py built
    the calibration widget.  Which route produced the widget is recorded.
    """
    R: dict = {"tag": "loading_screen", "route": None}
    if C.gw() is None:
        R["error"] = "no PIE game world"
        out("loading_screen SKIPPED: no PIE game world")
        return R
    cls = getattr(unreal, "GNLoadingScreen", None)
    if cls is None:
        R["error"] = "unreal.GNLoadingScreen is not exposed"
        return R
    world = C.gw()
    pc = C.attempt("loading.pc",
                   lambda: unreal.GameplayStatics.get_player_controller(world, 0))
    wgt = None
    # UWidgetBlueprintLibrary::Create is BlueprintInternalUseOnly="true"
    # (WidgetBlueprintLibrary.h:33) and IsScriptExposedFunction excludes that
    # metadata (PyGenUtil.cpp:2160) -- so on 5.9 there is NO Python Create route
    # (measured 2026-12-09: "type object 'WidgetLibrary' has no attribute
    # 'create'").  NewObject is the supported path: the class self-heals a
    # missing WidgetTree in EnsureTree() (GNLoadingScreen.h traps 1-2), and
    # unreal.get_transient_package() does not exist in this build's Python
    # surface (cleanup_orphan_audio_volumes.py:949-950 measured the same).
    # The outer must be a live UObject; the PIE world gives the widget the world
    # AddToViewport resolves through.
    for label, outer_fn in (
            ("new_object(outer=PIE world)",
             lambda: unreal.new_object(cls, outer=world)),
            ("new_object(outer=player controller)",
             lambda: unreal.new_object(cls, outer=pc) if pc is not None else None)):
        wgt = C.attempt(label, outer_fn)
        if wgt is not None:
            R["route"] = "unreal." + label
            break
    if wgt is None:
        R["error"] = "could not instantiate GNLoadingScreen by either outer"
        return R

    C.attempt("loading.ensure_tree", lambda: wgt.ensure_tree())
    R["built_widgets"] = C.attempt("loading.widget_count",
                                   lambda: wgt.get_built_widget_count())
    # AddToViewport is void, so its None return says nothing.  IsInViewport is the
    # only readable answer; if THAT is not exposed, `None` means "unknown" and the
    # capture proceeds -- the frame itself is the evidence.
    C.attempt("loading.add_to_viewport", lambda: wgt.add_to_viewport(60))
    in_vp = C.attempt("loading.is_in_viewport", lambda: wgt.is_in_viewport(), None)
    R["in_viewport"] = in_vp
    if in_vp is False:
        R["error"] = "widget reports not in the viewport after add_to_viewport"
        C.attempt("loading.remove", lambda: wgt.remove_from_parent())
        return R
    yield from C.wait(0.8)

    phase = None
    phase_cls = getattr(unreal, "GNLoadingScreenPhase", None)
    for name in ("TOWER", "FACTORY", "PARK", "HOME"):
        phase = getattr(phase_cls, name, None) if phase_cls is not None else None
        if phase is not None:
            R["phase_enum"] = name
            break
    if phase is not None:
        # SoftObjectPath needs the OBJECT path, not the package path: MAP_PATHS holds
        # /Game/.../L_TowerNight, and the asset inside it is L_TowerNight too, so the
        # resolvable form is /Game/.../L_TowerNight.L_TowerNight.
        soft = C.TOWER + "." + C.TOWER.rsplit("/", 1)[-1]
        C.attempt("loading.begin_load",
                  lambda: wgt.begin_load_for_area(phase, unreal.SoftObjectPath(soft)))
        C.attempt("loading.apply_progress", lambda: wgt.apply_reported_progress(0.35))
    else:
        R["phase_note"] = "GNLoadingScreenPhase not exposed; tree shown at its default state"
    yield from C.wait(0.8)
    R["bar_percent"] = C.attempt("loading.bar", lambda: wgt.get_bar_percent())
    R["shot"] = yield from shot("loading_screen",
                                "loading screen; the 0%%..100%% tick strip must be legible",
                                min_mean=1.0)
    C.attempt("loading.remove", lambda: wgt.remove_from_parent())
    out("LOADING route=%s built=%s bar=%s"
        % (R["route"], R["built_widgets"], R["bar_percent"]))
    return R


def capture_hud(tag="night_hud"):
    """Generator.  One HUD frame during the night + a 3D companion.

    min_mean is 0 on purpose: the night is dark, and a low mean is NOT a defect here
    (CAPTURE_EXPOSURE_ARTIFACT).  The settle curve is recorded so the orchestrator
    can tell "dark scene" from "nothing rendered".  The HUD itself is UMG, so the
    frame carries the same UMG_CAPTURE_UNVERIFIED marker when no route can see it;
    the native companion is 3D only and is exposed under `hires`.
    """
    R = {"tag": tag, "shot": None, "hires": None}
    R["shot"] = yield from shot(tag,
                                "in-game HUD; the clock must be legible at 1080p",
                                settle=5, retries=1, min_mean=0.0)
    R["hires"] = (R["shot"] or {}).get("native_3d")
    return R


# ----------------------------------------------------------------------- driver
def run_all(pie_already_running=False):
    """Generator.  All frames.  Assumes PIE is running unless told otherwise."""
    C.ensure_dirs()
    R = {"started": C.iso(), "frames": {}, "order": [
        "menu_main", "menu_settings_top", "menu_settings_bottom",
        "loading_screen", "night_hud"]}
    started_here = False
    if not pie_already_running:
        ident = yield from LP.check_identity("L_ParkNight", do_load=True)
        R["identity"] = ident
        if not ident.get("pass"):
            R["error"] = "park identity did not pass; refusing to start PIE"
            return R
        R["pie_route"] = yield from C.start_pie()
        started_here = True
    yield from C.wait_game_world(300.0)
    yield from C.wait(3.0)

    steps = (("menu_main", capture_menu),
             ("menu_settings", capture_settings),
             ("loading_screen", capture_loading))
    for name, fn in steps:
        try:
            R["frames"][name] = yield from fn()
        except Exception as exc:                          # noqa: BLE001
            R["frames"][name] = {"error": "%s: %s" % (type(exc).__name__, exc),
                                 "traceback": traceback.format_exc()}
            out("%s EXCEPTION %s: %s" % (name, type(exc).__name__, str(exc)[:400]))

    if started_here:
        R["pie_stop"] = yield from C.stop_pie()
        yield from C.wait_no_game_world(180.0)
    R["probe"] = probe_summary()
    R["finished"] = C.iso()
    C.write_json(REPORT, R)
    ok = _count_pngs(R["frames"])
    out("RENDER_CAPTURE DONE png_paths=%d across %d screens json=%s"
        % (ok, len(R["frames"]), REPORT))
    return R


def _count_pngs(obj):
    n = 0
    if isinstance(obj, dict):
        p = obj.get("path")
        if isinstance(p, str) and p.lower().endswith(".png"):
            n += 1
        for v in obj.values():
            n += _count_pngs(v)
    elif isinstance(obj, list):
        for v in obj:
            n += _count_pngs(v)
    return n


if _ENTRY:
    C.setup_stdout()
    C.ensure_dirs()
    C.log("render_capture: start pid=%s" % os.getpid())
    C.Pump(run_all(), "render_capture").start()
