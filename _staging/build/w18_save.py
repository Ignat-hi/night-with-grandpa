"""W18: save L_ParkNight ONLY, with the BP_Threat hash either side.

Explicit package path. Never the empty-list "save all dirty", which can write an
asset this lane does not own -- BP_Threat is forbidden by the brief and carries a
known SHA256 that must not move.
"""
import sys, json, hashlib, os, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

ASSET = "editor_toolset.toolsets.asset.AssetTools"
LEVEL_PKG = r"E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"
LEVEL_ASSET = "/Game/GrandpaNight/Maps/L_ParkNight"
BP_EXPECTED = "109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D"
BP_SIZE_EXPECTED = 77735


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest().upper(), os.path.getsize(p)


before = sha(BP)
lb = sha(LEVEL_PKG)
print("BP_Threat  BEFORE:", before)
assert before == (BP_EXPECTED, BP_SIZE_EXPECTED), "BP_Threat ALREADY MOVED before I saved"
print("L_ParkNight BEFORE:", lb, "mtime",
      time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(LEVEL_PKG))))

m = MCP(); m.connect()
r = m.call(ASSET, "save_assets", {"asset_paths": [LEVEL_ASSET]})
print("\nRAW save_assets:", r["result"]["content"][0]["text"][:600])

time.sleep(2)
after = sha(BP)
la = sha(LEVEL_PKG)
print("\nBP_Threat   AFTER:", after, "UNCHANGED" if after == before else "*** CHANGED ***")
print("L_ParkNight AFTER:", la, "mtime",
      time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(LEVEL_PKG))))
print("umap changed:", la != lb)
assert after == before, "BP_Threat CHANGED -- forbidden asset was written"

json.dump({"bp_before": before, "bp_after": after, "level_before": lb,
           "level_after": la, "umap_changed": la != lb},
          open(r"E:\GNight\_staging\w18_save.json", "w"), indent=1)
print("\nWROTE _staging/w18_save.json")