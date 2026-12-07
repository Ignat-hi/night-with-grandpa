import json
import unreal

OUT = r"E:\GNight\_staging\w13_probe.json"
res = {}

ell = unreal.EditorLevelLibrary
loaded = unreal.EditorLoadingAndSavingUtils.load_map(
    "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight")
actors = list(ell.get_all_level_actors())
sma = [a for a in actors if a.get_class().get_name() == "StaticMeshActor"]
res["count"] = len(sma)

a = sma[0]
res["class_name"] = a.get_class().get_name()
res["dir_staticmeshattrs"] = sorted(
    [d for d in dir(a) if "mesh" in d.lower() or "static" in d.lower()])

# candidate reads, each in its own try so one failure does not kill the rest
for expr, fn in [
    ("a.static_mesh_component", lambda: a.static_mesh_component),
    ("a.static_mesh_component.static_meshes",
     lambda: a.static_mesh_component.static_meshes),
    ("a.get_editor_property('static_mesh')",
     lambda: a.get_editor_property("static_mesh")),
    ("a.get_editor_property('StaticMesh')",
     lambda: a.get_editor_property("StaticMesh")),
    ("a.get_component_by_class(StaticMeshComponent)",
     lambda: a.get_component_by_class(unreal.StaticMeshComponent)),
]:
    try:
        v = fn()
        res[expr] = repr(v)[:400]
    except Exception as e:
        res[expr] = "ERR " + repr(e)[:200]

try:
    c = a.static_mesh_component
    res["dir_component_meshattrs"] = sorted(
        [d for d in dir(c) if "mesh" in d.lower()])
except Exception as e:
    res["dir_component_meshattrs"] = "ERR " + repr(e)

with open(OUT, "w") as fh:
    json.dump(res, fh, indent=1, default=str)
print("[W13PROBE] " + json.dumps(res, default=str)[:3000])
