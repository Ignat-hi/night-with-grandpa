"""
Does M_Home_Walls actually BIND its textures, or only name them?

THE CHAIN OF REASONING SO FAR
1. The visual audit reported Home rendering as the default checkerboard.
2. The map references zero materials.
3. I re-pointed 49 meshes; 49/49 applied, read back, 20 files changed on disk.
4. The eyes gate's own per-actor census, resolved through `unreal` inside the
   editor, shows every Home actor carrying the right material:
       Home_Walls -> /Game/Art/LevelMats/M_Home_Walls   slots=1
5. The render is unchanged.

So the assignment is not the fault. The gate's own comment names the remaining
candidate: "If every actor is wrong the same way, the fault is the MATERIAL graph."

THIS SCRIPT TESTS THE GRAPH, AND ONLY THE GRAPH.

The trap it avoids: a name-table scan found the paths
/Game/Art/LevelMats/T/PaintedPlaster017/T_PaintedPlaster017_Color inside
M_Home_Walls.uasset, and the file exists on disk at 390 KB.  Neither fact means
the material's TextureSample input is CONNECTED to it.  A material whose samples
are unconnected compiles, runs, and renders the default surface - which is the
checkerboard.  That is precisely the "name-table hit is not an assignment" mistake
that produced the phantom bindings=1 on the cutscene assets.

So: enumerate the material's texture parameters through `unreal` and report what
each one actually resolves to, with a positive control so a zero is trustworthy.
"""

import json

import unreal

OUT = r"E:\GNight\_staging\matgraph_report.json"
TARGETS = [
    "/Game/Art/LevelMats/M_Home_Walls",
    "/Game/Art/LevelMats/M_Home_Floor",
    "/Game/Art/LevelMats/M_Home_Ceiling",
    "/Game/Art/LevelMats/M_Home_Roof",
    # Control: a material the project says is real and in use elsewhere.
    "/Game/Art/AC_Concrete002/M_Concrete002_Ground",
]
CONTROL = "/Game/Art/AC_Concrete002/M_Concrete002_Ground"


def say(m):
    unreal.log("[MATGRAPH] " + str(m))


def read_textures(mat):
    """Every texture-valued parameter this material exposes, and what it binds."""
    found = {}
    names = []
    try:
        params = mat.get_all_scalar_parameter_names and None
    except Exception:
        params = None
    # 5.x exposes TextureParameter values through the editor subsystem's parameter
    # iteration; fall back to walking the property accessors if that is absent.
    try:
        res = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_values(mat)
        for v in res:
            found[str(v.parameter_name)] = str(v.texture_value)
        names.append("get_material_instance_texture_parameter_values")
    except Exception as exc:
        names.append("instance_texture_params unavailable: %s" % exc)
    try:
        exprs = unreal.MaterialEditingLibrary.get_material_expressions(mat)
        found["__expression_count__"] = len(exprs) if exprs is not None else -1
        kinds = {}
        for e in (exprs or []):
            k = e.get_class().get_name()
            kinds[k] = kinds.get(k, 0) + 1
        found["__expression_kinds__"] = kinds
        names.append("get_material_expressions")
    except Exception as exc:
        names.append("expressions unavailable: %s" % exc)
        found["__expression_count__"] = -1
    return found, names


say("begin")
report = {"targets": {}, "routes": {}}

for path in TARGETS:
    rec = {"path": path}
    mat = unreal.load_asset(path)
    if mat is None:
        rec["result"] = "MATERIAL DID NOT LOAD"
        say("%-46s DID NOT LOAD" % path)
        report["targets"][path] = rec
        continue

    rec["class"] = mat.get_class().get_name()
    tex, routes = read_textures(mat)
    rec["routes_used"] = routes
    rec["textures"] = tex

    # Also read the scalar/vector params, since the MPC reference in every one of
    # these materials may be where the graph dies.
    scalars = {}
    try:
        for v in unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_values(mat):
            scalars[str(v.parameter_name)] = v.parameter_value
    except Exception as exc:
        scalars["<error>"] = str(exc)
    rec["scalars"] = scalars

    say("%-46s class=%s exprs=%s" % (path.split("/")[-1], rec["class"],
                                     tex.get("__expression_count__")))
    if "__expression_kinds__" in tex:
        say("    expression kinds: %s" % tex["__expression_kinds__"])
    unbound = [k for k, v in tex.items()
               if not k.startswith("__") and v in ("None", "<null>", "None ")]
    rec["unbound_texture_params"] = unbound
    if unbound:
        say("    UNBOUND TEXTURE PARAMS: %s" % unbound)
    report["targets"][path] = rec

# The control's own numbers make a "no textures" reading trustworthy.
ctl = report["targets"].get(CONTROL, {})
say("CONTROL %s exprs=%s unbound=%d"
    % (CONTROL.split("/")[-1], ctl.get("textures", {}).get("__expression_count__"),
       len(ctl.get("unbound_texture_params", []))))
report["control"] = {"path": CONTROL,
                     "expression_count": ctl.get("textures", {}).get("__expression_count__"),
                     "unbound": ctl.get("unbound_texture_params", [])}

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True, default=str)
say("wrote " + OUT)
say("DONE")
