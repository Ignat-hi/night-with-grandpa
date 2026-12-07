# W17 JOB 1 step 1: prove the w13_park_census.json parse on a known-positive control
# BEFORE trusting any number from it. Instrument rules (mount plan section 1):
#  - positive control: 17/17 ParkWall_* bounds_origin inside its OWN aabb;
#    (-1440,1500,110) IS inside ParkWall_N0, (-1440,1400,110) is NOT.
#  - negative control: (0,0,5000) inside 0 meshes once the 4 giant dead trunks are
#    excluded (it is inside 3 of them if they are not -- that IS finding 5).
# Neither control reads the network and neither is allowed to be skipped.
import json, math, sys

C = json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))
meshes = C["meshes"]
walls  = C["walls"]

def inside(rec, p):
    # records store loc/rot/aabb_* as LISTS of 3 floats, not dicts
    lo, hi = rec["aabb_min"], rec["aabb_max"]
    return all(lo[i] - 1e-6 <= p[i] <= hi[i] + 1e-6 for i in range(3))

out = {"records": len(meshes), "wall_records": len(walls), "errors": []}

# ---- integrity: every record must carry a full AABB, and aabb must agree with bounds
miss = [m.get("label") for m in meshes
        if not all(k in m for k in ("aabb_min","aabb_max","bounds_origin","bounds_extent"))]
out["missing_aabb"] = miss
dis = []
for m in meshes:
    if "aabb_min" not in m: continue
    for i in range(3):
        c = m["bounds_origin"][i]
        h = m["bounds_extent"][i]
        if abs((c - h) - m["aabb_min"][i]) > 0.2 or abs((c + h) - m["aabb_max"][i]) > 0.2:
            dis.append((m["label"], i)); break
out["aabb_disagrees_with_bounds"] = dis

# ---- POSITIVE CONTROL -------------------------------------------------------
pos = []
for w in walls:
    p = w["bounds_origin"]
    pos.append((w["label"], inside(w, p)))
out["positive_control_wall_origin_in_own_aabb"] = pos
n0 = [w for w in walls if w["label"] == "ParkWall_N0"][0]
out["positive_control_probe_inside_N0"]  = inside(n0, (-1440.0, 1500.0, 110.0))   # expect True
out["positive_control_probe_outside_N0"] = inside(n0, (-1440.0, 1400.0, 110.0))   # expect False

# ---- identify the giant trunks (the AABB-poisoners) -------------------------
GIANT = []
for m in meshes:
    ex = m["aabb_max"][0] - m["aabb_min"][0]
    ey = m["aabb_max"][1] - m["aabb_min"][1]
    ez = m["aabb_max"][2] - m["aabb_min"][2]
    if max(ex, ey, ez) > 10000.0:
        GIANT.append({"label": m["label"], "mesh": m["mesh"],
                      "size_cm": [round(ex,1), round(ey,1), round(ez,1)],
                      "loc": m["loc"], "rot": m["rot"], "scale": m.get("scale")})
out["giants"] = GIANT

# ---- NEGATIVE CONTROL (excludes giants AND the ground slab) ------------------
gi_lab = {g["label"] for g in GIANT}
def non_giant(ms):
    return [m for m in ms if m["label"] not in gi_lab and m["mesh"] != "SM_Ground_Park_Geo"]
out["neg_control_hits_all"]     = [m["label"] for m in meshes if inside(m, (0.0, 0.0, 5000.0))]
out["neg_control_hits_filtered"]= [m["label"] for m in non_giant(meshes) if inside(m, (0.0, 0.0, 5000.0))]

# ---- THE 11 LAMPS ------------------------------------------------------------
lamps = [m for m in meshes if m["label"].startswith("AAA_Lamp_")]
out["lamp_count"] = len(lamps)
for m in sorted(lamps, key=lambda r: r["label"]):
    ex = m["aabb_max"][0] - m["aabb_min"][0]
    ey = m["aabb_max"][1] - m["aabb_min"][1]
    ez = m["aabb_max"][2] - m["aabb_min"][2]
    out.setdefault("lamps", []).append({
        "label": m["label"], "mesh": m["mesh"], "loc": m["loc"], "rot": m["rot"],
        "scale": m.get("scale"), "size_cm": [round(ex,1), round(ey,1), round(ez,1)],
        "aabb_min": m["aabb_min"], "aabb_max": m["aabb_max"],
    })

# ---- the two playerstarts ---------------------------------------------------
out["starts"] = C["starts"]

# ---- VERDICT ON THE INSTRUMENT ---------------------------------------------
checks = {
 "289 records":                out["records"] == 289,
 "0 missing aabb":             len(miss) == 0,
 "0 aabb/bounds disagreement": len(dis) == 0,
 "pos control 17/17":          all(v for _, v in pos) and len(pos) == 17,
 "probe inside N0 == True":    out["positive_control_probe_inside_N0"] is True,
 "probe outside N0 == False":  out["positive_control_probe_outside_N0"] is False,
 "neg control 0 hits (filtered)": out["neg_control_hits_filtered"] == [],
 "11 lamps":                   out["lamp_count"] == 11,
}
out["instrument_checks"] = checks
out["INSTRUMENT_TRUSTED"] = all(checks.values())
for k, v in checks.items():
    print(("PASS " if v else "FAIL ") + k)
print("giants:", [(g["label"], g["size_cm"]) for g in GIANT])
print("INSTRUMENT_TRUSTED =", out["INSTRUMENT_TRUSTED"])
json.dump(out, open(r"E:\GNight\_staging\w17_census_parse.json", "w"), indent=1, default=str)
if not out["INSTRUMENT_TRUSTED"]:
    print("REFUSING TO USE THIS FILE"); sys.exit(1)