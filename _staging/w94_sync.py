"""W94 sync: call UGNClothAuthorLibrary.sync_mesh_ref_skeleton_to_skeleton on the
rebuilt mesh (Skeleton arg first, per the out-param order), print the full raw
result. Writes nothing else; the library saves the mesh itself on success.
"""
import io
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton"

lib = unreal.GNClothAuthorLibrary
print("[w94sync] lib=%s" % (lib,))
f = getattr(lib, "sync_mesh_ref_skeleton_to_skeleton", None)
print("[w94sync] fn=%s" % (f,))
if f is not None:
    print("[w94sync] doc: %s" % ((f.__doc__ or "").strip()[:500]))
    for args in ((MESH, SKEL), (MESH,)):
        try:
            raw = f(*args)
            print("[w94sync] args=%r -> type=%s repr=%.2500r" % (args, type(raw).__name__, raw))
            break
        except Exception as exc:
            print("[w94sync] args=%r EXC %s: %s" % (args, type(exc).__name__, str(exc)[:300]))
print("[w94sync] DONE")
