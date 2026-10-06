"""
homecol_api.py -- which collision API EXISTS in this 5.8 build, and did the
probe import actually produce collision?

TWO MEASURED API ABSENCES so far (both must not be called blindly again):
  1. get_can_ever_affect_navigation  -- absent (aborted the prior lane)
  2. get_num_simple_collision        -- absent, AttributeError on UStaticMesh
     (this run, PHASE1 and PHASE4, 19/19 actors)
So neither of the two obvious metrics is available. This script ENUMERATES what
is actually there instead of guessing, then verifies the 19 probe assets
(SM_Home_*__COL, imported WITH auto_generate_collision=True) against their
originals (imported WITHOUT it) using whatever surface does exist.

Nothing is written except this report. The probe folder is left in place for
one more measurement round, then deleted.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/homecol_api.json"
PROBE_DIR = "/Game/Art/Home/_COLPROBE"
REAL_DIR = "/Game/Art/Home"

R = {"notes": []}


def L(m):
    unreal.log("[HCOLAPI] " + str(m))
    R["notes"].append(str(m))


def api_surface(cls):
    out = []
    for n in dir(cls):
        low = n.lower()
        if any(k in low for k in ("collision", "body_setup", "agg_geom",
                                  "convex", "bounds", "extent")):
            out.append(n)
    return sorted(out)


def agg_counts(sm):
    """Walk whatever path this build actually offers."""
    rec = {}
    # path A: UStaticMesh -> UBodySetup -> FKAggregateGeom element arrays
    try:
        bs = sm.get_body_setup()
        rec["body_setup"] = "present" if bs is not None else "None"
        if bs is not None:
            rec["body_setup_class"] = bs.get_class().get_name()
            rec["body_setup_surface"] = api_surface(bs.get_class())
            try:
                rec["collision_trace_flag"] = str(
                    bs.get_editor_property("collision_trace_flag"))
            except Exception as e:
                rec["collision_trace_flag"] = "ERR %s" % type(e).__name__
            try:
                ag = bs.get_editor_property("agg_geom")
                rec["agg_geom"] = "present"
                if ag is not None:
                    rec["agg_surface"] = api_surface(ag.get_class())
                    for el in ("box_elems", "convex_elems", "sphere_elems",
                               "tapered_capsule_elems", "level_set_elems"):
                        try:
                            v = ag.get_editor_property(el)
                            rec[el] = len(v) if v is not None else 0
                        except Exception as e:
                            rec[el] = "ERR %s" % type(e).__name__
                    total = 0
                    for el in ("box_elems", "convex_elems", "sphere_elems",
                               "tapered_capsule_elems"):
                        v = rec.get(el)
                        if isinstance(v, int):
                            total += v
                    rec["SIMPLE_ELEMENTS_TOTAL"] = total
            except Exception as e:
                rec["agg_geom"] = "ERR %s" % type(e).__name__
    except Exception as e:
        rec["body_setup"] = "ERR %s" % type(e).__name__
    return rec


def run():
    L("hasattr unreal.EditorStaticMeshLibrary: %s"
      % hasattr(unreal, "EditorStaticMeshLibrary"))
    L("hasattr unreal.StaticMeshEditorSubsystem: %s"
      % hasattr(unreal, "StaticMeshEditorSubsystem"))
    if hasattr(unreal, "StaticMeshEditorSubsystem"):
        L("StaticMeshEditorSubsystem surface: %s"
          % api_surface(unreal.StaticMeshEditorSubsystem))
    if hasattr(unreal, "EditorStaticMeshLibrary"):
        L("EditorStaticMeshLibrary surface: %s"
          % api_surface(unreal.EditorStaticLibrary))
    R["unreal_StaticMesh_surface"] = api_surface(unreal.StaticMesh)
    R["unreal_StaticMeshComponent_surface"] = api_surface(
        unreal.StaticMeshComponent)
    L("unreal.StaticMesh collision-ish surface: %s"
      % R["unreal_StaticMesh_surface"])
    L("unreal.StaticMeshComponent collision-ish surface: %s"
      % R["unreal_StaticMeshComponent_surface"])

    names = ["Bed", "Floor", "Ground", "Walls", "Table", "Stove"]
    rows = []
    for n in names:
        real = unreal.EditorAssetLibrary.load_asset(
            "%s/SM_Home_%s.SM_Home_%s" % (REAL_DIR, n, n))
        probe = unreal.EditorAssetLibrary.load_asset(
            "%s/SM_Home_%s__COL.SM_Home_%s__COL" % (PROBE_DIR, n, n))
        row = {"mesh": n,
               "REAL(autocollide OFF)": agg_counts(real) if real else "load fail",
               "PROBE(autocollide ON)": agg_counts(probe) if probe
               else "load fail"}
        try:
            rb = real.get_bounds()
            pb = probe.get_bounds()
            row["real_size"] = [round(rb.box_extent.x * 2, 2),
                                round(rb.box_extent.y * 2, 2),
                                round(rb.box_extent.z * 2, 2)]
            row["probe_size"] = [round(pb.box_extent.x * 2, 2),
                                 round(pb.box_extent.y * 2, 2),
                                 round(pb.box_extent.z * 2, 2)]
        except Exception as e:
            row["bounds"] = "ERR %s" % type(e).__name__
        rows.append(row)
        ra = row["REAL(autocollide OFF)"]
        pa = row["PROBE(autocollide ON)"]
        L("SM_Home_%-7s REAL simple=%s   PROBE simple=%s   sizes %s / %s"
          % (n,
             ra.get("SIMPLE_ELEMENTS_TOTAL") if isinstance(ra, dict) else ra,
             pa.get("SIMPLE_ELEMENTS_TOTAL") if isinstance(pa, dict) else pa,
             row.get("real_size"), row.get("probe_size")))
        if isinstance(pa, dict):
            L("    probe agg_geom detail: box=%s convex=%s sphere=%s flag=%s"
              % (pa.get("box_elems"), pa.get("convex_elems"),
                 pa.get("sphere_elems"), pa.get("collision_trace_flag")))
        if isinstance(ra, dict):
            L("    real  agg_geom detail: box=%s convex=%s sphere=%s flag=%s"
              % (ra.get("box_elems"), ra.get("convex_elems"),
                 ra.get("sphere_elems"), ra.get("collision_trace_flag")))
    R["pairs"] = rows


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
finally:
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as e:
        L("report write failed: " + str(e)[:200])
