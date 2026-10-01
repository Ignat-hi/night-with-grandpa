"""
Why 15 materials fail to compile for PCD3D_SM6, and what they need.

THE PROOF, ALREADY IN THE LOG
    LogMaterial: Warning: ...M_Home_Walls.uasset: Failed to compile Material for
    platform PCD3D_SM6, Default Material will be used in game.

UE substitutes the Default Material when a material fails to compile - and the
Default Material is what renders as the checkerboard.  So every "default
checkerboard" finding in this project, on Home and Tower and the Factory floor, is
one root cause wearing three costumes.  It is NOT a level assignment problem and
NOT a capture artifact.

THE 15, and the pattern
    M_Home_Ceiling, M_Home_Courtyard, M_Home_Courtyard_Gravel, M_Home_Floor,
    M_Home_Floor_Wet, M_Home_Metal, M_Home_Metal_Brass, M_Home_Metal_Painted,
    M_Home_Roof, M_Home_Walls, M_Home_Well, M_Home_Wood,
    M_Tower_Concrete, M_Tower_Metal, M_Concrete002_Ground

A graph probe showed EVERY one of them contains a
MaterialExpressionCollectionParameter, and a byte scan of MPC_TowerWet.uasset
(1 986 B) returned only its own name and a GUID - no parameter names at all.
The park materials, which compile and render correctly, were NOT in the failure
list.

This script reads what the failing materials actually ASK the collection for, so
the fix is driven by the materials rather than guessed.  It also probes whether
the MPC can be edited from Python, because adding the missing scalars is a far
smaller change than rewiring 15 graphs.
"""

import json

import unreal

OUT = r"E:\GNight\_staging\mpc_report.json"
MPC_PATH = "/Game/Art/LevelMats/MPC_TowerWet"

FAILING = [
    "/Game/Art/LevelMats/M_Home_Walls", "/Game/Art/LevelMats/M_Home_Floor",
    "/Game/Art/LevelMats/M_Home_Ceiling", "/Game/Art/LevelMats/M_Home_Roof",
    "/Game/Art/LevelMats/M_Home_Courtyard", "/Game/Art/LevelMats/M_Home_Well",
    "/Game/Art/LevelMats/M_Home_Metal", "/Game/Art/LevelMats/M_Home_Wood",
    "/Game/Art/LevelMats/M_Tower_Concrete", "/Game/Art/LevelMats/M_Tower_Metal",
    "/Game/Art/AC_Concrete002/M_Concrete002_Ground",
    # Control: compiles and renders textured, so it must NOT request the collection.
    "/Game/Art/Park/M_Park_Bark",
]


def say(m):
    unreal.log("[MPC] " + str(m))


say("begin")
report = {"materials": {}, "requested": {}, "mpc": {}}

for path in FAILING:
    mat = unreal.load_asset(path)
    if mat is None:
        report["materials"][path] = {"loaded": False}
        continue
    rec = {"loaded": True}
    try:
        exprs = unreal.MaterialEditingLibrary.get_material_expressions(mat) or []
        cols = []
        for e in exprs:
            if e.get_class().get_name() == "MaterialExpressionCollectionParameter":
                entry = {}
                for prop in ("parameter_name", "collection"):
                    try:
                        v = e.get_editor_property(prop)
                        entry[prop] = str(v)
                        if prop == "parameter_name" and v:
                            report["requested"][str(v)] = \
                                report["requested"].get(str(v), 0) + 1
                    except Exception as exc:
                        entry[prop] = "<unreadable: %s>" % exc
                cols.append(entry)
        rec["collection_parameters"] = cols
        rec["expression_count"] = len(exprs)
    except Exception as exc:
        rec["error"] = str(exc)
    report["materials"][path] = rec
    n = len(rec.get("collection_parameters", []))
    say("%-46s exprs=%-4s collection_params=%d"
        % (path.split("/")[-1], rec.get("expression_count"), n))
    for c in rec.get("collection_parameters", []):
        say("      asks for %r from %s" % (c.get("parameter_name"), c.get("collection")))

say("DISTINCT parameter names requested: %s" % sorted(report["requested"].keys()))

# ---- can the MPC be fixed, or does it have to be rewired? ----
mpc = unreal.load_asset(MPC_PATH)
if mpc is None:
    say("MPC %s DOES NOT LOAD" % MPC_PATH)
    report["mpc"]["loaded"] = False
else:
    report["mpc"]["loaded"] = True
    report["mpc"]["class"] = mpc.get_class().get_name()
    try:
        params = mpc.get_editor_property("scalar_parameters")
        report["mpc"]["scalar_parameters"] = [
            {"name": str(p.get_editor_property("parameter_name")),
             "default": p.get_editor_property("default_value")}
            for p in params]
        say("MPC scalar_parameters currently: %s"
            % [p["name"] for p in report["mpc"]["scalar_parameters"]] or "NONE")
    except Exception as exc:
        report["mpc"]["scalar_error"] = str(exc)
        say("could not read MPC scalar_parameters: %s" % exc)

    try:
        report["mpc"]["members"] = sorted(m for m in dir(mpc) if not m.startswith("_"))
        say("MPC exposes %d members" % len(report["mpc"]["members"]))
    except Exception as exc:
        say("dir() on MPC failed: %s" % exc)

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True, default=str)
say("wrote " + OUT)
say("DONE")
