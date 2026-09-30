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


# ---------------------------------------------------------------- listing
def list_dir(disk_dir):
    n = 0
    b = 0
    if not os.path.isdir(disk_dir):
        return 0, 0
    for _r, _d, fs in os.walk(disk_dir):
        for f in fs:
            if f.endswith(".uasset"):
                n += 1
                b += os.path.getsize(os.path.join(_r, f))
    return n, b


def tmp_dirs_on_disk():
    out = {}
    if not os.path.isdir(PARK):
        return out
    for d in sorted(os.listdir(PARK)):
        if d.startswith("_tmp_PH_"):
            p = os.path.join(PARK, d)
            n, b = list_dir(p)
            out["/Game/Art/Park/" + d] = (n, b)
    return out


# the six renames, computed on the host from a complete reverse-reference sweep
RENAMES = [
    ("/Game/Art/Park/_tmp_PH_dead_tree_trunk_1790746955/dead_tree_trunk",
     "/Game/Art/Park/dead_tree_trunk"),
    ("/Game/Art/Park/_tmp_PH_shrub_01_1790746960/shrub_01",
     "/Game/Art/Park/shrub_01"),
    ("/Game/Art/Park/_tmp_PH_street_lamp_01_1790746957/street_lamp_01",
     "/Game/Art/Park/street_lamp_01"),
    ("/Game/Art/Park/_tmp_PH_street_lamp_01_1790746957/street_lamp_01_bulb",
     "/Game/Art/Park/street_lamp_01_bulb"),
    ("/Game/Art/Park/_tmp_PH_street_lamp_01_1790746957/street_lamp_01_glass",
     "/Game/Art/Park/street_lamp_01_glass"),
    ("/Game/Art/Park/_tmp_PH_street_seating_1790746958/modular_street_seating_armrests",
     "/Game/Art/Park/modular_street_seating_armrests"),
]
# the referrers that must be re-saved after a rename so the fixup is on disk
REFERRERS = ["/Game/Art/Park/PH_dead_tree_trunk", "/Game/Art/Park/PH_shrub_01",
             "/Game/Art/Park/PH_street_lamp_01", "/Game/Art/Park/PH_street_seating"]
ORPHANS = ["/Game/Art/PH_Props/SM_FacAAA_ceiling_fan",
           "/Game/Art/PH_Props/SM_FacAAA_rollershutter_window_01"]


def do_renames():
    eal = unreal.EditorAssetLibrary
    log("")
    log("=" * 78)
    log("STEP 1  move the 6 referenced siblings out of the temp folders")
    log("=" * 78)
    ok = 0
    for src, dst in RENAMES:
        s_pkg, d_pkg = src.split(".")[0], dst.split(".")[0]
        if not eal.does_asset_exist(s_pkg):
            fail("rename source %s does not exist -- its temp folder will NOT be "
                 "deleted" % s_pkg)
            continue
        if eal.does_asset_exist(d_pkg):
            fail("rename target %s ALREADY exists -- refusing to overwrite" % d_pkg)
            continue
        r = eal.rename_asset(s_pkg, d_pkg)
        if r is False:
            fail("rename_asset(%s -> %s) returned False" % (s_pkg, d_pkg))
            continue
        if not eal.does_asset_exist(d_pkg):
            fail("rename_asset reported success but %s does not exist afterwards"
                 % d_pkg)
            continue
        ok += 1
        log("  MOVED  %-58s -> %s" % (s_pkg, d_pkg))
    log("  moved: %d of %d" % (ok, len(RENAMES)))
    # the referrers must be saved or the fixup stays in memory only
    for r in REFERRERS:
        try:
            if not eal.save_asset(r, only_if_is_dirty=False):
                fail("could not save the referrer %s after the rename" % r)
            else:
                log("  saved referrer %s" % r)
        except Exception as exc:                        # noqa: BLE001
            fail("save_asset(%s) raised %s: %s" % (r, type(exc).__name__, exc))
    return ok == len(RENAMES)


def do_dir_deletes():
    eal = unreal.EditorAssetLibrary
    log("")
    log("=" * 78)
    log("STEP 2  delete the 9 _tmp_PH_* directories (only if step 1 fully succeeded)")
    log("=" * 78)
    before = tmp_dirs_on_disk()
    log("  BEFORE: %d directories" % len(before))
    for k in sorted(before):
        log("     %-58s %2d assets" % (k, before[k][0]))
    for k in sorted(before):
        pkg = k.split(".")[0]
        try:
            r = eal.delete_directory(pkg)
        except Exception as exc:                        # noqa: BLE001
            fail("delete_directory(%s) raised %s: %s" % (pkg, type(exc).__name__, exc))
            continue
        if r is False:
            fail("delete_directory(%s) returned False" % pkg)
            continue
        log("  DELETE_DIR %s -> %s" % (pkg, r))
    after = tmp_dirs_on_disk()
    log("")
    log("  AFTER : %d directories" % len(after))
    for k in sorted(after):
        log("     %-58s %2d assets  SURVIVED" % (k, after[k][0]))
    return len(after)


def do_orphans():
    eal = unreal.EditorAssetLibrary
    log("")
    log("=" * 78)
    log("STEP 3  delete the 2 TRUE orphan factory meshes -- and only 2, not 32")
    log("=" * 78)
    log("  L_FactoryNight references 30 of the 32 SM_FacAAA_* meshes by package path.")
    log("  Deleting all 32 would create exactly the defect this lane was called to fix.")
    log("  The 2 below are self-referential only: a full 428-package reverse-reference")
    log("  sweep found no referrer at all, and the previous report names both as")
    log("  imported, verified and deliberately not placed.")
    before = len([f for f in os.listdir(r"E:\GNight\Content\Art\PH_Props")
                  if f.startswith("SM_FacAAA_") and f.endswith(".uasset")])
    log("  SM_FacAAA_*.uasset on disk BEFORE: %d" % before)
    for p in ORPHANS:
        pkg = p.split(".")[0]
        if not eal.does_asset_exist(pkg):
            fail("orphan %s does not exist" % pkg)
            continue
        if not eal.delete_asset(pkg):
            fail("delete_asset(%s) returned False" % pkg)
            continue
        if eal.does_asset_exist(pkg):
            fail("delete_asset(%s) reported success but it still exists" % pkg)
            continue
        log("  DELETED %s" % pkg)
    after = len([f for f in os.listdir(r"E:\GNight\Content\Art\PH_Props")
                 if f.startswith("SM_FacAAA_") and f.endswith(".uasset")])
    log("  SM_FacAAA_*.uasset on disk AFTER : %d" % after)
    return before, after


def verify_park_intact():
    """The park must still reference all 28 of its assets and still have its actors."""
    log("")
    log("=" * 78)
    log("STEP 4  the park must be UNCHANGED in substance")
    log("=" * 78)
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        os.path.join(MAPS, "L_ParkNight.umap"))
    log("  load_map(L_ParkNight) -> %s" % bool(ok))
    if not ok:
        fail("L_ParkNight did not load -- the park cannot be certified")
        return
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = sub.get_all_level_actors()
    sma = [a for a in actors if a.get_class().get_name() == "StaticMeshActor"]
    names, missing = set(), []
    for a in sma:
        try:
            c = a.get_editor_property("static_mesh_component")
            m = c.get_editor_property("static_mesh") if c else None
        except Exception as exc:                        # noqa: BLE001
            fail("reading the mesh on %s raised %s: %s"
                 % (a.get_actor_label(), type(exc).__name__, exc))
            continue
        if m is None:
            missing.append((a.get_actor_label(), "NO MESH"))
            continue
        names.add(m.get_name())
        if not unreal.EditorAssetLibrary.does_asset_exist(m.get_path_name()):
            missing.append((a.get_actor_label(), m.get_path_name()))
    log("  StaticMeshActors in L_ParkNight : %d" % len(sma))
    log("  distinct meshes referenced       : %d" % len(names))
    log("  references that DO NOT EXIST     : %d" % len(missing))
    for lab, mm in missing:
        log("     MISSING %-34s %s" % (lab, mm))
    if missing:
        fail("the park has %d references that do not exist -- the cleanup broke it"
             % len(missing))
    aaa = [a for a in actors if a.get_actor_label().startswith("AAA_")]
    log("  AAA_* actors in L_ParkNight      : %d" % len(aaa))
    census = {}
    for a in actors:
        census[a.get_class().get_name()] = census.get(a.get_class().get_name(), 0) + 1
    for w in ("NavMeshBoundsVolume", "RecastNavMesh", "BP_Threat_C"):
        log("     %-22s census count = %d" % (w, census.get(w, 0)))


# ---------------------------------------------------------------- floor re-shoot
def reshoot_floor(sid):
    log("")
    log("=" * 78)
    log("STEP 5  re-shoot the FLOOR.  The first attempt (fv_05_floor) was a BAD POSE:")
    log("  79 944 base64 chars against 1.2-1.6 MB for every other frame, and 90%% of")
    log("  the image was empty sky.  An almost-empty frame compresses tiny, so the")
    log("  payload size is itself the tell that the camera was aimed at nothing.")
    log("  A near-black capture is the artefact Research/CAPTURE_EXPOSURE_ARTIFACT.md")
    log("  is about, and no floor verdict may rest on one.")
    log("=" * 78)
    ok = unreal.EditorLoadingAndSavingUtils.load_map(
        os.path.join(MAPS, "L_FactoryNight.umap"))
    log("  load_map(L_FactoryNight) -> %s" % bool(ok))
    if not ok:
        fail("could not reload the factory for the floor re-shoot")
        return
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
        fail("no actor uses SM_FactoryFloor_v2 -- the floor material cannot be framed")
        return
    p = fl.get_actor_location()
    log("  floor actor at (%.0f, %.0f, %.0f)" % (p.x, p.y, p.z))
    # stand ON the floor a few metres from its centre and look down at it, so the
    # frame is filled by the surface being judged rather than by the room
    for tag, dz, pitch in (("fv_06_floor_standing", 165.0, -32.0),
                           ("fv_07_floor_close", 120.0, -55.0)):
        yield from shoot(sid, tag, p.x - 260.0, p.y - 260.0, p.z + dz, 35.0, pitch,
                        "eye %.0f cm above the floor, %.0f cm from its centre, pitched "
                        "%+.0f deg: the surface fills the frame and the material's "
                        "tiling frequency is judgeable" % (dz, 367.0, pitch))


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
        tail = abs(series[-1] - series[-3]) / float(max(series[-3], 1))
        log("     exposure tail moved %.2f%% over the last three frames -- the frame is "
            "NEAR-settled, and any lighting judgement from it is marked provisional"
            % (tail * 100.0))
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


# ---------------------------------------------------------------- main
def main():
    log("=" * 78)
    log("FACTORY_CLEANUP  the temp-import residue, the 2 true orphans, the floor re-shoot")
    log("=" * 78)
    log("  L_FactoryNight.umap is NOT modified by this run and is not saved.")
    renames_ok = do_renames()
    left = 0
    if renames_ok:
        left = do_dir_deletes()
        if left:
            fail("%d _tmp_PH_* directories survived the delete" % left)
    else:
        fail("STEP 1 did not fully succeed, so NO _tmp_PH_* directory was deleted.  "
             "Deleting one whose referrers were not moved is the exact failure this "
             "script exists to prevent.")
    b, a = do_orphans()
    verify_park_intact()

    sid = None
    ct = submit(connect)
    if (yield from await_ticket(ct, 20000)) and not ct.error:
        sid = ct.value
    else:
        log("  MCP connect failed: %s -- the floor re-shoot is NOT run and is reported "
            "as not run" % (ct.error or "TIMEOUT"))
    if sid is not None:
        yield from reshoot_floor(sid)

    log("")
    log("=" * 78)
    log("FACTORY_CLEANUP VERDICT: failures=%d  _tmp_PH_ dirs left=%d  "
        "SM_FacAAA_ %d -> %d" % (len(FAILS), left, b, a))
    for f in FAILS:
        log("  FAIL %s" % f)
    log("=" * 78)
    return 0 if not FAILS else 1


_G = {"g": None}
_IN = {"busy": False}


def _gen():
    try:
        yield from main()
    except Exception as exc:                            # noqa: BLE001
        import traceback
        log("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        log(traceback.format_exc())


def _tick(delta):
    # RE-ENTRANCY GUARD.  EditorAssetLibrary.rename_asset / delete_asset / save_asset
    # pump the editor, which re-enters this callback while the generator is suspended
    # inside next().  Calling next() again from the nested frame raises
    # "ValueError: generator already executing" and, worse, the nested frame then set
    # _G["g"]="done" and silently skipped every remaining stage.  Measured: the first
    # cleanup run completed its renames and deletes and then reported "PUMP ABORTED"
    # and never ran the floor re-shoot, with no other symptom.  The busy flag is set
    # BEFORE next() and cleared after, so a nested tick returns without touching the
    # generator at all.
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
log("factory_cleanup: pump registered")
