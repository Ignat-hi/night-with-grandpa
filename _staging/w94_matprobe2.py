"""W94 matprobe2: test material-assignment routes on a disposable probe mesh.

Imports cm36 into /Game/TempW94matprobe, then tries, in order:
  A) mutate slot structs in place + set_editor_property('materials')
  B) construct new unreal.SkeletalMaterial structs + set_editor_property
  C) mesh.modify() + A
Each try is save + RELOAD + readback. Then deletes the probes.
Writes nothing else to Content/.
"""
import io
import sys
import traceback

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

EAD = unreal.EditorAssetLibrary
PROBE_DIR = "/Game/TempW94matprobe"
FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm36.fbx"

FACE = EAD.load_asset("/Game/GN_Character/GN_Face")
print("[w94probe2] FACE=%s" % (FACE.get_path_name() if FACE else None))

# import probe mesh
name = "Probe94_MatTest"
ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", PROBE_DIR)
task.set_editor_property("destination_name", name)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
listed = [str(x) for x in EAD.list_assets(PROBE_DIR, True, False)]
print("[w94probe2] listed: %s" % listed)
mesh_path = [p for p in listed if p.endswith("." + name)][0]
mesh = EAD.load_asset(mesh_path)
print("[w94probe2] mesh: %s" % mesh.get_path_name())

def report(label, m):
    slots = m.get_editor_property("materials")
    out = []
    for i, s in enumerate(slots):
        mi = s.get_editor_property("material_interface")
        sn = s.get_editor_property("material_slot_name")
        out.append("%d:%s=%s" % (i, str(sn), mi.get_path_name() if mi else None))
    print("[w94probe2] %s: %s" % (label, " | ".join(out)))
    return out

report("initial", mesh)

# --- Route A: mutate in place, no modify ---
try:
    slots = mesh.get_editor_property("materials")
    slots[0].set_editor_property("material_interface", FACE)
    slots[1].set_editor_property("material_interface", FACE)
    slots[2].set_editor_property("material_interface", FACE)
    mesh.set_editor_property("materials", slots)
    report("A inproc", mesh)
    EAD.save_asset(mesh_path, only_if_is_dirty=False)
    report("A cold", EAD.load_asset(mesh_path))
except Exception:
    traceback.print_exc()
    print("[w94probe2] Route A EXC above")

# --- Route B: construct new structs ---
try:
    SM = unreal.SkeletalMaterial
    print("[w94probe2] SkeletalMaterial doc: %s" % (SM.__doc__ or "")[:600])
    # try constructor shapes
    for args, kw in (((), ()), ((FACE, "GN_Face"), ()), ((), (("material_interface", FACE), ("material_slot_name", "GN_Face")))):
        try:
            obj = SM(*args, **dict(kw))
            print("[w94probe2] ctor args=%r kw=%r -> %r dir=%s" % (args, kw, obj, sorted([a for a in dir(obj) if not a.startswith("_")])))
        except Exception as exc:
            print("[w94probe2] ctor args=%r EXC %s: %s" % (args, type(exc).__name__, str(exc)[:300]))
except Exception:
    traceback.print_exc()

# --- Route C: modify + in-place ---
try:
    mesh2 = EAD.load_asset(mesh_path)
    mesh2.modify()
    slots = mesh2.get_editor_property("materials")
    slots[0].set_editor_property("material_interface", FACE)
    mesh2.set_editor_property("materials", slots)
    report("C inproc", mesh2)
    EAD.save_asset(mesh_path, only_if_is_dirty=False)
    report("C cold", EAD.load_asset(mesh_path))
except Exception:
    traceback.print_exc()

# --- mesh_clothing_assets probe (read-only check, no write) ---
try:
    ca = mesh.get_editor_property("mesh_clothing_assets")
    print("[w94probe2] mesh_clothing_assets type=%s len=%s value=%.400r" % (type(ca).__name__, len(ca) if ca is not None else None, ca))
except Exception as exc:
    print("[w94probe2] mesh_clothing_assets read EXC %s: %s" % (type(exc).__name__, str(exc)[:300]))
try:
    print("[w94probe2] is_section_using_cloth(0): %s" % mesh.is_section_using_cloth(0))
except Exception as exc:
    print("[w94probe2] is_section_using_cloth EXC %s: %s" % (type(exc).__name__, str(exc)[:300]))

# cleanup
for p in [str(x) for x in EAD.list_assets(PROBE_DIR, True, False)]:
    print("[w94probe2] delete %s -> %s" % (p, EAD.delete_asset(p)))
print("[w94probe2] after delete: %s" % EAD.list_assets(PROBE_DIR, True, False))
print("[w94probe2] DONE")
