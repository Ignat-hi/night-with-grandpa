"""W95: repair CA_GN_Cloak's solver constraints in place.

Calls UGNClothAuthorLibrary.repair_cloth_sim_constraints on the shipped cloak asset.
The library prints its own BEFORE / per-LOD / readback / save stages through LogGNCloth,
and returns FGNClothAuthorResult; this script prints the raw result so the receipt
carries the numbers the library computed rather than a summary of them.
"""
import io
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ASSET = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"
HEM_CM = 60.0

lib = unreal.GNClothAuthorLibrary
print("[w95cloth] lib=%s" % (lib,))
fn = getattr(lib, "repair_cloth_sim_constraints", None)
print("[w95cloth] fn=%s" % (fn,))
if fn is not None:
    print("[w95cloth] doc: %s" % ((fn.__doc__ or "").strip()[:600]))
    try:
        raw = fn(ASSET, HEM_CM)
        print("[w95cloth] RAW type=%s" % type(raw).__name__)
        print("[w95cloth] RAW %.4000r" % (raw,))
    except Exception as exc:
        print("[w95cloth] EXC %s: %s" % (type(exc).__name__, str(exc)[:800]))
print("[w95cloth] DONE")
