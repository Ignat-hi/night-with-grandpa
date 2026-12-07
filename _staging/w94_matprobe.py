"""W94 matprobe: discover how to assign SkeletalMesh materials in this build.

Writes nothing to Content/. Prints everything to the editor log.
"""
import io
import sys
import traceback

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

EAD = unreal.EditorAssetLibrary
mesh = EAD.load_asset("/Game/GN_Character/GN_Grandpa_v43")
print("[w94probe] mesh=%s class=%s" % (mesh, mesh.get_class().get_name() if mesh else None))
attrs = [a for a in dir(mesh) if not a.startswith("_")]
print("[w94probe] mesh attrs (%d): %s" % (len(attrs), sorted(attrs)))
print("[w94probe] material-ish: %s" % sorted([a for a in attrs if "material" in a.lower() or "cloth" in a.lower() or "slot" in a.lower()]))
for cand in ("set_material", "get_material", "set_editor_property", "get_editor_property"):
    print("[w94probe] has %s: %s" % (cand, hasattr(mesh, cand)))
    if hasattr(mesh, cand):
        try:
            print("[w94probe]   doc: %s" % ((getattr(mesh, cand).__doc__ or "").strip()[:400]))
        except Exception as exc:
            print("[w94probe]   doc exc: %s" % exc)

slots = mesh.get_editor_property("materials")
print("[w94probe] slots type=%s len=%s" % (type(slots).__name__, len(slots) if slots else 0))
if slots:
    s0 = slots[0]
    print("[w94probe] slot0 type=%s class=%s" % (type(s0).__name__, type(s0)))
    print("[w94probe] slot0 dir: %s" % sorted([a for a in dir(s0) if not a.startswith("_")]))
    print("[w94probe] slot0 repr: %.600r" % (s0,))
    for cand in ("material_interface", "material", "imported_material_slot_name", "material_slot_name"):
        try:
            v = s0.get_editor_property(cand)
            print("[w94probe] slot0 get %s -> %r" % (cand, v))
        except Exception as exc:
            print("[w94probe] slot0 get %s EXC %s: %s" % (cand, type(exc).__name__, str(exc)[:300]))

# What struct types exist?
for name in ("SkeletalMaterial", "FSkeletalMaterial", "SkeletalMeshMaterial", "MaterialSlot"):
    print("[w94probe] unreal.%s: %s" % (name, hasattr(unreal, name)))
    if hasattr(unreal, name):
        try:
            print("[w94probe]   doc: %s" % ((getattr(unreal, name).__doc__ or "").strip()[:500]))
        except Exception as exc:
            print(exc)

# Toolset callables?
for name in ("SkeletalMeshTools", "EditorToolset", "ToolsetRegistry", "GNClothAuthorLibrary"):
    print("[w94probe] unreal.%s: %s" % (name, hasattr(unreal, name)))

# Try the toolset bridge the same way w17 scripts did (MCP client is separate;
# check if a python-side registry exists)
try:
    print("[w94probe] unreal attrs with toolset: %s" % sorted([a for a in dir(unreal) if "toolset" in a.lower() or "registry" in a.lower()]))
except Exception as exc:
    print(exc)

# Probe set_editor_property('materials') round-trip on a COPY (no write):
try:
    import copy
    print("[w94probe] materials prop type: %s" % type(slots))
except Exception:
    traceback.print_exc()

print("[w94probe] DONE")
