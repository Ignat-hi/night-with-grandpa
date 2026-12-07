"""W20 JOB 2 step 3: save L_ParkNight and prove BP_Threat did not move.

`save_assets` with an EXPLICIT path. The empty list means "save all dirty"
(AssetTools.save_assets, asset_paths), which is the call that could write
BP_Threat -- the one file this lane must not touch.
"""
import hashlib
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

ASSET = "editor_toolset.toolsets.asset.AssetTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"
UMAP = r"E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
OUT = r"E:\GNight\_staging\w20_save.json"
EXPECT_BP = "109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().upper()


m = MCP()
m.connect()
res = {"bp_threat_sha_before": sha(BP), "bp_threat_size_before": os.path.getsize(BP),
       "umap_size_before": os.path.getsize(UMAP), "umap_sha_before": sha(UMAP)}
assert res["bp_threat_sha_before"] == EXPECT_BP, "BP_Threat already moved: %s" % res["bp_threat_sha_before"]
print("BP_Threat before :", res["bp_threat_sha_before"], res["bp_threat_size_before"])
print("umap    before  :", res["umap_sha_before"], res["umap_size_before"], "B")

ok = m.call(ASSET, "save_assets", {"asset_paths": [MAP]})
print("save_assets return:", ok["result"]["content"][0]["text"][:300])
time.sleep(4)

res["bp_threat_sha_after"] = sha(BP)
res["bp_threat_size_after"] = os.path.getsize(BP)
res["umap_size_after"] = os.path.getsize(UMAP)
res["umap_sha_after"] = sha(UMAP)
print("BP_Threat after  :", res["bp_threat_sha_after"], res["bp_threat_size_after"])
print("umap    after    :", res["umap_sha_after"], res["umap_size_after"], "B")
res["BP_UNCHANGED"] = res["bp_threat_sha_after"] == EXPECT_BP
res["UMAP_CHANGED"] = res["umap_sha_after"] != res["umap_sha_before"]
print("\nBP_UNCHANGED =", res["BP_UNCHANGED"], "| UMAP_CHANGED =", res["UMAP_CHANGED"])
json.dump(res, open(OUT, "w"), indent=1)
if not (res["BP_UNCHANGED"] and res["UMAP_CHANGED"]):
    raise SystemExit("save gate failed")