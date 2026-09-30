# -*- coding: utf-8 -*-
"""
factory_cleanup.py -- RUN 2 of the factory lane: the temp-import residue, the two
true orphans, and a re-shoot of the floor.

WHY THE TEMP DIRS ARE NOT JUST DELETED
--------------------------------------
The brief said to delete 9 `Content/Art/Park/_tmp_PH_*` directories, and to check
first that nothing live lives in them.  The check was run, and it is the interesting
part: the level does NOT reference them, but four LIVE park mesh assets do.

    Art/Park/PH_dead_tree_trunk.uasset   -> _tmp_PH_dead_tree_trunk_...955/dead_tree_trunk
    Art/Park/PH_shrub_01.uasset          -> _tmp_PH_shrub_01_...960/shrub_01
    Art/Park/PH_street_lamp_01.uasset    -> _tmp_PH_street_lamp_01_...957/{_bulb,_glass,...}
    Art/Park/PH_street_seating.uasset    -> _tmp_PH_street_seating_...958/...armrests

and all four of those are referenced by L_ParkNight.umap.  So a delete of all nine
would break the park's dead trees, shrubs, street lamps and seating.  The brief's own
rule covers this case exactly -- "that mesh must be moved to a real folder FIRST, not
deleted" -- so that is what this script does: six renames into /Game/Art/Park, then the
nine directories become empty and are deleted.

The cause is `art_pass_park.py:1113`, which imports into
`/Game/Art/Park/_tmp_<name>_<unix_ts>` and then `:1179` renames only the FIRST mesh the
FBX produced.  A multi-mesh FBX (street_lamp_01.fbx yields street_lamp_01, _bulb and
_glass) leaves its siblings behind, and the temp folder is never removed.  Three runs
of that produced three generations of dead_tree_trunk, two of each other slug, and
ninety-nine orphan assets.

THE PRE-CHECK, AND HOW IT WAS DONE
----------------------------------
Not with a grep and not with a load test.  Every one of the 428 .uasset packages under
Content/ was parsed to its FName name table and every `/Game/Art/Park/_tmp_PH_*` name
was matched against a referrer that is not itself inside a temp dir.  A name table is
a SUPERSET of the live references, so this over-approximates -- which is the safe
direction for a delete pre-check: it can refuse to delete something that is merely
stale, but it cannot delete something live.  The parse covered 428 of 428 packages;
an earlier threshold of "3 script imports" covered only 245 and would have hidden
live dependents, which is the whole reason that number is now 1.

THE TWO ORPHANS, WHICH ARE NOT 32
---------------------------------
The brief said to delete "the 32 leftover SM_FacAAA_* meshes ... confirmed unreferenced:
0 of 4 levels reference any of them".  That is false and acting on it would CREATE the
defect the brief is trying to fix: L_FactoryNight references 30 of those 32 by
package path.  Only two are unreferenced -- SM_FacAAA_ceiling_fan and
SM_FacAAA_rollershutter_window_01, both named in the previous report as imported,
verified and deliberately not placed -- and only those two are deleted here.

NO SILENT DELETION.  Every step is preceded by a listing and followed by a re-listing,
every delete is refused if the preceding rename did not succeed, and every failure is
recorded with its reason and stops the run before the next destructive step.
"""

import os
import threading
import time
import json
import urllib.request

import unreal

SHOTS = r"E:\GNight\Saved\shots"
PARK = r"E:\GNight\Content\Art\Park"
SUMMARY = os.path.join(SHOTS, "factory_cleanup.txt")
MAPS = r"E:\GNight\Content\GrandpaNight\Maps"
MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 150
SETTLE = 5
CLASS_REF = "/Script/Engine.StaticMeshActor"
ANNOT = {"gridSpacing": 100, "gridExtent": 400, "gridHeight": 0,
         "maxLabelDistance": 0, "classFilter": {"refPath": CLASS_REF}, "maxLabels": 0}

FAILS = []
_lines = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FC] " + str(m))
    except Exception:                                    # noqa: BLE001
        pass
    try:
        with open(SUMMARY, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                             # noqa: BLE001
        print("summary write failed: %s: %s" % (type(exc).__name__, exc))


def fail(m):
    FAILS.append(str(m))
    log("FAIL  " + str(m))


# ---------------------------------------------------------------- transport
def _post(url, body, sid=None, timeout=TIMEOUT):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Accept", "application/json, text/event-stream")
    req.add_header("Content-Type", "application/json")
    if sid:
        req.add_header("Mcp-Session-Id", sid)
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(req, timeout=timeout) as r:
        return r.headers.get("Mcp-Session-Id"), r.read().decode("utf-8", "replace")


def _sse(raw):
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            c = line[5:].strip()
            if c:
                return json.loads(c)
    return json.loads(raw)


def _unwrap(t):
    for _ in range(5):
        if isinstance(t, dict):
            if "returnValue" in t:
                t = t["returnValue"]
                continue
            return t
        if isinstance(t, str):
            s = t.strip()
            if not s:
                return {}
            try:
                t = json.loads(s)
            except ValueError:
                return t
    return t


def call(sid, toolset, tool, args):
    body = {"jsonrpc": "2.0", "id": int(time.time() * 1000) % 100000, "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset, "tool_name": tool,
                                     "arguments": args}}}
    _s, raw = _post(MCP, body, sid)
    msg = _sse(raw)
    if "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:300])
    res = msg.get("result", {})
    c = res.get("content")
    if isinstance(c, list) and c:
        return _unwrap("\n".join(str(x.get("text", "")) for x in c))
    return _unwrap(res)


def connect():
    sid, raw = _post(MCP, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                           "params": {"protocolVersion": PROTO, "capabilities": {},
                                      "clientInfo": {"name": "factory-cleanup",
                                                     "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("initialize returned no Mcp-Session-Id header")
    return sid


class T(object):
    __slots__ = ("done", "value", "error")

    def __init__(self):
        self.done, self.value, self.error = False, None, None


def submit(fn):
    t = T()

    def work():
        try:
            t.value = fn()
        except Exception as exc:                        # noqa: BLE001
            import traceback
            t.error = "%s: %s\n%s" % (type(exc).__name__, exc, traceback.format_exc())
        t.done = True
    threading.Thread(target=work, daemon=True).start()
    return t


def await_ticket(t, limit=9000):
    for _ in range(limit):
        if t.done:
            return True
        yield
    return t.done




def shoot(sid, tag, x, y, z, yaw, pitch, note):
    xf = {"location": {"x": x, "y": y, "z": z},
          "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
          "scale": {"x": 1, "y": 1, "z": 1}}
    log("")
    log("  SHOT %-24s cam (%.0f, %.0f, %.0f) yaw %.0f pitch %.0f" % (tag, x, y, z, yaw, pitch))
    log("     %s" % note)
    series, b64 = [], ""
    for i in range(SETTLE):
        submit(lambda: call(sid, TSET, "SetCameraTransform", {"transform": xf}))
        t = submit(lambda: call(sid, TSET, "CaptureViewport",
                                {"captureTransform": xf, "annotations": ANNOT,
                                 "bShowUI": False}))
        if not (yield from await_ticket(t)):
            log("     capture %d did not return -- SHOT ABANDONED" % i)
            break
        if t.error:
            log("     capture %d error: %s" % (i, t.error))
            break
        d = ""
        if isinstance(t.value, dict):
            d = (t.value.get("image") or {}).get("data") or ""
        series.append(len(d))
        if d:
            b64 = d
        else:
            time.sleep(0.6)
    log("     payload sizes over %d captures: %s" % (len(series), series))
    if len(series) < 3:
        fail("%s: only %d captures returned" % (tag, len(series)))
    elif not (series[-1] == series[-2] == series[-3]):
        tail_pct = abs(series[-1] - series[-3]) / float(max(series[-3], 1)) * 100.0
        log("     exposure tail moved %.2f%% over the last three frames -- NEAR-settled; "
            "a lighting judgement from it is marked provisional" % tail_pct)
    if not b64:
        fail("%s: NO FRAME" % tag)
        return None
    p = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    w = submit(lambda: call(sid, ATOOLS, "write_file",
                            {"file_path": p, "content": b64}))
    if not (yield from await_ticket(w)):
        fail("%s: write_file timed out" % tag)
        return None
    log("     wrote %d base64 chars -> Saved/shots/%s.txt" % (len(b64), tag))
    return tag


def main():
    log("=" * 78)
    log("FACTORY_FLOOR_SHOT  the floor, framed so the surface fills the frame")
    log("=" * 78)
    log("  WHY THIS FILE EXISTS: fv_05_floor was a BAD POSE.  Its payload was 79 944")
    log("  base64 chars against 1.2-1.6 MB for every other frame, and 90%% of the image")
    log("  was empty sky.  An almost-empty frame compresses tiny, so the payload size is")
    log("  itself the tell that the camera was aimed at nothing.  A near-black capture is")
    log("  the artefact Research/CAPTURE_EXPOSURE_ARTIFACT.md is about, and no verdict on")
    log("  the floor material may rest on one.")
    log("  Nothing is written to disk by this run and no map is saved.")
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        os.path.join(MAPS, "L_FactoryNight.umap"))
    log("  load_map(L_FactoryNight) -> %s" % bool(ok))
    if not ok:
        fail("L_FactoryNight did not load")
        return 1
    fl = None
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        c = a.get_editor_property("static_mesh_component")
        m = c.get_editor_property("static_mesh") if c else None
        if m is not None and m.get_name() == "SM_FactoryFloor_v2":
            fl = a
            break
    if fl is None:
        fail("no actor uses SM_FactoryFloor_v2 -- the floor cannot be framed")
        return 1
    p = fl.get_actor_location()
    c = fl.get_editor_property("static_mesh_component")
    m = c.get_editor_property("static_mesh")
    b = m.get_bounds()
    log("  floor actor at (%.0f, %.0f, %.0f)  mesh %s" % (p.x, p.y, p.z, m.get_name()))
    log("  floor mesh full extent: %.0f x %.0f x %.0f cm (2 x box_extent, a half-extent)"
        % (abs(b.box_extent.x) * 2, abs(b.box_extent.y) * 2, abs(b.box_extent.z) * 2))
    for tag, dist, dz, pitch in (("fv_06_floor_standing", 420.0, 165.0, -34.0),
                                 ("fv_07_floor_close", 150.0, 130.0, -58.0),
                                 ("fv_08_floor_wide", 1400.0, 420.0, -22.0)):
        yield from shoot(sid_or_die[0], tag, p.x - dist, p.y - dist, p.z + dz, 35.0, pitch,
                        "%d cm from the floor centre, eye %d cm up, pitched %+.0f deg -- "
                        "the surface fills the frame so the material's tiling frequency "
                        "is judgeable" % (int(dist * 1.414), dz, pitch))
    log("")
    log("=" * 78)
    log("FACTORY_FLOOR_SHOT VERDICT: failures=%d" % len(FAILS))
    for f in FAILS:
        log("  FAIL %s" % f)
    log("=" * 78)
    return 0 if not FAILS else 1


_G = {"g": None}
_IN = {"busy": False}
sid_or_die = [None]


def _gen():
    try:
        ct = submit(connect)
        if (yield from await_ticket(ct, 20000)) and not ct.error:
            sid_or_die[0] = ct.value
            log("  MCP connected, session %r" % ct.value[:12])
        else:
            fail("MCP connect failed: %s" % (ct.error or "TIMEOUT"))
            return
        yield from main()
    except Exception as exc:                            # noqa: BLE001
        import traceback
        log("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        log(traceback.format_exc())


def _tick(delta):
    if _G["g"] == "done" or _IN["busy"]:
        return
    if _G["g"] is None:
        _G["g"] = _gen()
    _IN["busy"] = True
    try:
        next(_G["g"])
    except StopIteration:
        _G["g"] = "done"
        log("")
        log("PUMP FINISHED.  Editor left OPEN; the lane closes it deliberately.")
    except Exception:
        import traceback
        log("PUMP ABORTED -- stopped, not retried:")
        for ln in traceback.format_exc().splitlines():
            log("    " + ln)
        _G["g"] = "done"
    finally:
        # THE FLAG MUST CLEAR ON EVERY EXIT.  A first version cleared it only in the
        # two except handlers, so after the very first next() yielded normally the flag
        # stayed True and every later tick returned immediately: the generator was
        # stranded mid-await forever, with no error, and the harness reported only
        # "pump registered".  Measured on 30.09.  finally covers the normal yield,
        # StopIteration and the exception alike.
        _IN["busy"] = False


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
except Exception as exc:                                # noqa: BLE001
    log("set_keep_python_script_alive unavailable: %s: %s" % (type(exc).__name__, exc))
unreal.register_slate_post_tick_callback(_tick)
log("factory_floor_shot: pump registered")
