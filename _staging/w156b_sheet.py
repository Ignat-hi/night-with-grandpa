"""w156b: parse the ASCII FBX sim sheet without Blender.

Blender 5.2 refuses ASCII FBX ("ASCII FBX files are not supported"), and this file IS one.
The only questions that matter are cheap to answer from the text:

  * how many vertices and polygons does it really have (the header claims ~4,586 used verts);
  * what is its bounding box, and does it reach the hood (z > 150 cm)?

An ASCII FBX states counts explicitly ("Vertices: *N") and then writes the numbers, so a
direct parse is more exact than any importer.

Writes _staging/w156b_sheet.json
"""
import json
import re

SHEET = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.fbx"
OUT = r"E:\GNight\_staging\w156b_sheet.json"

with open(SHEET, "r", encoding="utf-8", errors="replace") as fh:
    text = fh.read()

print("bytes:", len(text))
print("first line:", text.splitlines()[0][:120])

out = {"file": SHEET, "bytes": len(text)}


def grab(label):
    """Return (declared_count, [floats]) for the first `label: *N { a: ... }` block."""
    m = re.search(re.escape(label) + r"\s*:\s*\*\s*(\d+)\s*\{(.*?)\n\}", text, re.S)
    if not m:
        return None, None
    count = int(m.group(1))
    body = m.group(2)
    body = body.split("a:", 1)[1] if "a:" in body else body
    nums = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", body)
    return count, nums


for label in ("Vertices", "PolygonVertexIndex"):
    count, nums = grab(label)
    if count is None:
        print(label, "-> not found")
        out[label] = None
        continue
    print(f"{label}: declared={count} parsed={len(nums)}")
    out[label] = {"declared": count, "parsed": len(nums)}

# bounds from the Vertices array
count, nums = grab("Vertices")
if nums:
    vals = [float(v) for v in nums]
    xs = vals[0::3]
    ys = vals[1::3]
    zs = vals[2::3]
    # FBX default unit is cm; report as-is and also the raw range
    b = {"x": [round(min(xs), 2), round(max(xs), 2)],
         "y": [round(min(ys), 2), round(max(ys), 2)],
         "z": [round(min(zs), 2), round(max(zs), 2)]}
    out["bounds_raw"] = b
    print("bounds (raw units):", b)
    hist = {}
    for z in zs:
        band = int(z // 20) * 20
        hist[band] = hist.get(band, 0) + 1
    out["z_hist_20"] = {str(k): hist[k] for k in sorted(hist)}
    print("z histogram (raw units, 20 wide):")
    for k in sorted(hist):
        print(f"   {k:6d} .. {k+20:6d} : {hist[k]}")

# useful context: does the file mention the hood / a skeleton?
for token in ("Hood", "hood", "Armature", "LimbNode", "Skeleton", "cloth"):
    out["mentions_" + token] = text.count(token)
print("mentions:", {k[9:]: v for k, v in out.items() if k.startswith("mentions_")})

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)
print("WROTE", OUT)
