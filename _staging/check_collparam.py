"""
Why do exactly 14 materials fail to compile for PCD3D_SM6?

A HYPOTHESIS WORTH ONE CHEAP RUN BEFORE ANOTHER 30-MINUTE GATE RUN
Every failing material holds a MaterialExpressionCollectionParameter pointing at
MPC_TowerWet. A collection parameter node carries its OWN declared type
(parameter_type: Vector or Scalar), independent of the collection. If the node
says Vector and the MPC defines Wetness as a Scalar - or the reverse - the
material cannot translate, and UE substitutes the Default Material, which is the
checkerboard.

That would explain the failure and the symptom together, and it is testable in one
short run instead of another gate run.

It also has to survive the objection that M_Concrete002_Ground was counted as
having ZERO collection parameters and still fails. That count came from an earlier
probe reading only parameter_name and collection. If the probe missed nodes, the
objection dissolves - so this run counts nodes per material again, by TYPE rather
than by a string match, and reads the full property set of each one.

The MPC's own parameter declarations are read at the same time so the two sides
can be compared directly rather than inferred.
"""

import json

import unreal

OUT = r"E:\GNight\_staging\collparam_report.json"
MPC = "/Game/Art/LevelMats/MPC_TowerWet"

FAILING = [
    "/Game/Art/LevelMats/M_Home_Walls", "/Game/Art/LevelMats/M_Home_Floor",
    "/Game/Art/LevelMats/M_Home_Ceiling", "/Game/Art/LevelMats/M_Home_Roof",
    "/Game/Art/LevelMats/M_Home_Metal", "/Game/Art/LevelMats/M_Home_Wood",
    "/Game/Art/LevelMats/M_Home_Courtyard", "/Game/Art/LevelMats/M_Home_Well",
    "/Game/Art/LevelMats/M_Tower_Concrete", "/Game/Art/LevelMats/M_Tower_Metal",
    "/Game/Art/AC_Concrete002/M_Concrete002_Ground",
    "/Game/Art/AC_Concrete002/M_Concrete002",
    # Controls: these compile.
    "/Game/Art/Park/M_Park_Bark", "/Game/Art/Park/M_Park_Conifer",
    "/Game/Art/Park/M_Park_Shrub",
]


def say(m):
    unreal.log("[COLLPARAM] " + str(m))


say("begin")
report = {"materials": {}, "mpc": {}}

# ---- the MPC's own declarations, read directly -------------------------------
mpc = unreal.load_asset(MPC)
if mpc is None:
    say("MPC DID NOT LOAD")
    report["mpc"]["loaded"] = False
else:
    report["mpc"]["loaded"] = True
    report["mpc"]["class"] = mpc.get_class().get_name()
    for coll in ("scalar_parameters", "vector_parameters"):
        try:
            vals = []
            for p in mpc.get_editor_property(coll):
                rec = {}
                for f in ("parameter_name", "default_value"):
                    try:
                        rec[f] = str(p.get_editor_property(f))
                    except Exception:
                        rec[f] = "<unreadable>"
                vals.append(rec)
            report["mpc"][coll] = vals
            say("MPC %-18s -> %s" % (coll, [v["parameter_name"] for v in vals] or "NONE"))
        except Exception as exc:
            report["mpc"][coll + "_error"] = str(exc)
            say("MPC %s unreadable: %s" % (coll, exc))

# ---- every collection-parameter node, by type, with all its properties -------
for path in FAILING:
    mat = unreal.load_asset(path)
    if mat is None:
        report["materials"][path] = {"loaded": False}
        continue
    rec = {"loaded": True}
    try:
        exprs = unreal.MaterialEditingLibrary.get_material_expressions(mat) or []
        rec["expression_count"] = len(exprs)
        nodes = []
        for e in exprs:
            cn = e.get_class().get_name()
            if cn == "MaterialExpressionCollectionParameter":
                node = {}
                for f in dir(e):
                    if f.startswith("_") or f in ("get_class", "cast", "copy",
                                                 "static_struct", "to_dict", "to_tuple",
                                                 "get_name", "get_outer", "get_world"):
                        continue
                    try:
                        v = getattr(e, f)
                        if callable(v):
                            continue
                        node[f] = str(v)
                    except Exception:
                        pass
                nodes.append(node)
            elif "TextureSample" in cn:
                rec.setdefault("texture_samples", []).append(cn)
        rec["collection_parameter_nodes"] = nodes
        rec["collection_node_count"] = len(nodes)
    except Exception as exc:
        rec["error"] = str(exc)
    report["materials"][path] = rec
    n = rec.get("collection_node_count", 0)
    say("%-46s exprs=%-4s collection_nodes=%d"
        % (path.split("/")[-1], rec.get("expression_count"), n))
    for nd in rec.get("collection_parameter_nodes", []):
        say("     parameter_name=%r  parameter_type=%s  collection=%s"
            % (nd.get("parameter_name"), nd.get("parameter_type"),
               str(nd.get("collection"))[:70]))

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True, default=str)
say("wrote " + OUT)
say("DONE")
