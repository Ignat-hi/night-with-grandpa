"""w156c: correct line-based parse of the ASCII FBX sim sheet.

The first attempt used a non-greedy regex to a literal "\\n}" and over-captured: it reported
13,758 declared vertices but 86,650 parsed numbers, and "bounds" reaching 14,100,000 -- which
is not a garment, it is a neighbouring array (skin weights / UVs) leaking into the capture.

An ASCII FBX writes each array as:
    <Name>: *<count> {
        a: v,v,v,...
        ...
    }
so the terminator is the brace on ITS OWN line, and the numbers accumulate across "a:" lines.
This walks lines, one array at a time, and reports every block separately.

Writes _staging/w156c_sheet.json
"""
import json

SHEET = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.fbx"
OUT = r"E:\GNight\_staging\w156c_sheet.json"

with open(SHEET, "r", encoding="utf-8", errors="replace") as fh:
    lines = fh.read().splitlines()

blocks = []
i = 0
while i < len(lines):
    s = lines[i].strip()
    if ": *" in s and s.endswith("{"):
        head = s.split(":", 1)[0].strip()
        try:
            declared = int(s[s.index("*") + 1:s.index("{")].strip())
        except ValueError:
            declared = None
        vals = []
        j = i + 1
        while j < len(lines):
            t = lines[j].strip()
            if t == "}":
                break
            if t.startswith("a:"):
                t = t[2:]
            for tok in t.replace(",", " ").split():
                try:
                    vals.append(float(tok))
                except ValueError:
                    pass
            j += 1
        blocks.append({"name": head, "declared": declared, "parsed": len(vals),
                       "line": i + 1})
        i = j + 1
        continue
    i += 1

print(f"{'array':>22} {'declared':>10} {'parsed':>10} {'line':>7}")
for b in blocks:
    print(f"{b['name']:>22} {str(b['declared']):>10} {b['parsed']:>10} {b['line']:>7}")

out = {"file": SHEET, "arrays": blocks}

# The geometry array: the Vertices block whose parsed length is 3x its declared count.
geo = [b for b in blocks if b["name"] == "Vertices" and b["declared"]
       and b["parsed"] == b["declared"] * 3]
if geo:
    g = geo[0]
    # re-read that block's numbers
    i = g["line"] - 1
    vals = []
    j = i + 1
    while j < len(lines):
        t = lines[j].strip()
        if t == "}":
            break
        if t.startswith("a:"):
            t = t[2:]
        for tok in t.replace(",", " ").split():
            try:
                vals.append(float(tok))
            except ValueError:
                pass
        j += 1
    xs, ys, zs = vals[0::3], vals[1::3], vals[2::3]
    out["geometry"] = {
        "verts": g["declared"],
        "bounds": {"x": [round(min(xs), 2), round(max(xs), 2)],
                   "y": [round(min(ys), 2), round(max(ys), 2)],
                   "z": [round(min(zs), 2), round(max(zs), 2)]},
    }
    hist = {}
    for z in zs:
        band = int(z // 20) * 20
        hist[band] = hist.get(band, 0) + 1
    out["geometry"]["z_hist_20"] = {str(k): hist[k] for k in sorted(hist)}
    print("\nGEOMETRY bounds:", out["geometry"]["bounds"])
    print("z bands:", len(hist), "from", min(hist), "to", max(hist))

    # polys
    pv = [b for b in blocks if b["name"] == "PolygonVertexIndex" and b["declared"]
          and b["parsed"] == b["declared"]]
    out["geometry"]["poly_index_entries"] = pv[0]["declared"] if pv else None
    print("polygon index entries:", out["geometry"]["poly_index_entries"])
else:
    print("\nno clean Vertices block found")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)
print("WROTE", OUT)
