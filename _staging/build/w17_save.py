"""W17: save L_ParkNight ONLY. Explicit path, never the empty-list 'save all dirty'
which could write an asset this lane does not own (BP_Threat is forbidden).
Hashes BP_Threat either side as the receipt requires."""
import sys, json, hashlib, os, time
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

ASSET = "editor_toolset.toolsets.asset.AssetTools"
LEVEL_PKG = r"E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"
LEVEL_ASSET = "/Game/GrandpaNight/Maps/L_ParkNight"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest().upper(), os.path.getsize(p)


before = sha(BP)
lb = sha(LEVEL_PKG)
mtime_b = os.path.getmtime(LEVEL_PKG)
print("BP_Threat  BEFORE:", before)
print("L_ParkNight BEFORE:", lb, "mtime", time.strftime("%H:%M:%S", time.localtime(mtime_b)))

r = m = MCP(); m.connect()
res = m.call(ASSET, "save_assets", {"asset_paths": [LEVEL_ASSET]})
print("\nRAW:", res["result"]["content"][0]["text"][:600])

after = sha(BP)
la = sha(LEVEL_PKG)
mtime_a = os.path.getmtime(LEVEL_PKG)
print("\nBP_Threat   AFTER:", after, "UNCHANGED" if after == before else "*** CHANGED ***")
print("L_ParkNight AFTER:", la, "mtime", time.strftime("%H:%M:%S", time.localtime(mtime_a)))
print("umap changed:", la != lb)
json.dump({"bp_before": before, "bp_after": after,
           "level_before": lb, "level_after": la,
           "umap_changed": la != lb},
          open(r"E:\GNight\_staging\w17_save.json", "w"), indent=1)