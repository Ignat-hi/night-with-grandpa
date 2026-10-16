import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = json.load(open(r"E:\GNight\_staging\w32_homecheck.json", encoding="utf-8"))
recs = [r for r in d["actors"] if "error" not in r and "min" in r]
bylabel = {r["label"]: r for r in recs}
for lab in ["Home_Roof", "Home_Walls", "Home_Ceiling", "Home_Floor", "SM_Home_Ground"]:
    r = bylabel.get(lab)
    if r:
        print(lab, "| loc=", tuple(round(v) for v in r["loc"]))
        print("   min=", tuple(round(v) for v in r["min"]),
              "max=", tuple(round(v) for v in r["max"]))


def seg_hits_aabb(p0, p1, mn, mx):
    t0, t1 = 0.0, 1.0
    for i in range(3):
        dd = p1[i] - p0[i]
        if abs(dd) < 1e-9:
            if p0[i] < mn[i] or p0[i] > mx[i]:
                return None
        else:
            ta = (mn[i] - p0[i]) / dd
            tb = (mx[i] - p0[i]) / dd
            t0 = max(t0, min(ta, tb))
            t1 = min(t1, max(ta, tb))
            if t0 > t1:
                return None
    return (t0, t1)


OLD_S, OLD_A = (1550.0, 60.0, 415.0), (900.0, 700.0, 348.2)
NEW_S, NEW_A = (1890.0, -305.0, 443.0), (866.0, 788.0, 360.0)
for name, r in [("roof", bylabel["Home_Roof"]), ("walls", bylabel["Home_Walls"])]:
    print(name, "OLD segment:", seg_hits_aabb(OLD_S, OLD_A, r["min"], r["max"]),
          "NEW segment:", seg_hits_aabb(NEW_S, NEW_A, r["min"], r["max"]))
