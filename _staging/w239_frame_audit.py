"""w239_frame_audit.py -- WHERE did the sheet's Y get negated?

Measured this session in-engine: the bound section's vertices and the cloth sim model's rest
positions are the SAME vertex set when the sim model's Y is negated -- nearest-neighbour max
= 0.000 cm over 5 153 sheet vertices, against 32.89 cm in the identity frame. The sheet is a
mirror image of the garment, and a bounding-box test reads 97.5 % in both frames, which is why
this shipped.

The chain that produces the sheet has four handoffs, and the flip is introduced at exactly one
of them:

  1. Art/GN_Grandpa_v43.fbx            the garment the section is skinned from
  2. w162_extract_cape_sheet.py        Blender -> GN_CloakCloth_sim.cape_sheet.json
  3. gen_cloak_cloth_sim_from_cape.py  -> GN_CloakCloth_sim.fbx (ASCII) + .pin.json
  4. ImportClothSimSheet / AuthorClothAsset in the editor -> CA_GN_Cloak

This script reads (1), (2) and (3) directly and prints each one's y range, so the flip is
localised to a single arrow instead of guessed at. (4)'s answer is the in-engine measurement
above: y -21.9..25.3.

Read-only. Writes _staging/w239_frame_audit.json.
"""

import json
import re
import sys

OUT = r"E:\GNight\_staging\w239_frame_audit.json"

GARMENT_FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
SHEET_JSON = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.cape_sheet.json"
SIM_FBX = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.fbx"


def fbx_vertex_y_range(path):
    """Read an ASCII FBX's Geometry Vertices array without importing anything."""
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    m = re.search(r"Vertices:\s*\*(\d+)\s*\{\s*a:\s*([^}]*)\}", text)
    if not m:
        return None
    vals = [float(t) for t in m.group(2).replace("\n", " ").split(",") if t.strip()]
    if len(vals) % 3:
        return None
    ys = vals[1::3]
    zs = vals[2::3]
    xs = vals[0::3]
    return {
        "vertices": len(vals) // 3,
        "x": [min(xs), max(xs)],
        "y": [min(ys), max(ys)],
        "z": [min(zs), max(zs)],
    }


report = {"note": "y ranges at each handoff; the mirrored one is the defect"}

# 1. the garment
try:
    report["1_garment_fbx"] = fbx_vertex_y_range(GARMENT_FBX)
except Exception as e:  # noqa: BLE001 - a missing file is a fact to report
    report["1_garment_fbx"] = f"ERROR {e}"

# 2. the extractor's sheet json. Keys are read defensively because the file is 967 KB of
#    numbers and a guessed schema is exactly how a wrong reading gets accepted.
with open(SHEET_JSON, "r", encoding="utf-8") as fh:
    sheet = json.load(fh)
report["2_sheet_json_keys"] = sorted(sheet.keys())[:20]
verts = None
for key in ("verts_cm", "vertices", "verts", "positions"):
    if key in sheet:
        verts = sheet[key]
        report["2_sheet_json_vertex_key"] = key
        break
if verts is not None:
    ys = [float(v[1]) for v in verts]
    xs = [float(v[0]) for v in verts]
    zs = [float(v[2]) for v in verts]
    report["2_sheet_json"] = {
        "vertices": len(verts),
        "x": [min(xs), max(xs)],
        "y": [min(ys), max(ys)],
        "z": [min(zs), max(zs)],
    }
else:
    report["2_sheet_json"] = "vertex array not found under a known key"

# 3. the generator's FBX
try:
    report["3_sim_fbx"] = fbx_vertex_y_range(SIM_FBX)
except Exception as e:  # noqa: BLE001
    report["3_sim_fbx"] = f"ERROR {e}"

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2)

for k, v in report.items():
    print(k, "=", v)