"""W35 offline peek: schema of the json2fbx JSON blobs (no Unreal, no editor).

Prints top-level keys, the object-class census, one full sample Model with its
Properties70, one sample connection row, and every Model name that looks like a
bone in the pelvis..head chain or GN_Endo.  Purely read-only.
"""
import json
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

P = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.json"
NEEDLES = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")

with open(P, encoding="utf-8") as fh:
    d = json.load(fh)

print("TOP", sorted(d.keys()))
objs = d.get("Objects") or {}
print("OBJCLASSES", {k: (len(v) if isinstance(v, list) else type(v).__name__) for k, v in objs.items()})

models = objs.get("Model") or []
print("n_models", len(models))
if models:
    m0 = models[0]
    print("MODEL0_KEYS", sorted(m0.keys()))
    print("MODEL0_RAW", json.dumps(m0, default=str)[:900])

conns = (d.get("Connections") or {}).get("C") or []
print("n_connections", len(conns))
for c in conns[:6]:
    print("  CONN", c)

print("--- model names (id -> name) ---")
names = {}
for m in models:
    raw = m.get("Model")
    if isinstance(raw, dict):
        raw = raw.get("Name") or raw.get("name")
    uid = m.get("UID") or m.get("Id") or m.get("ID")
    names[str(uid)] = raw
    if raw and any(n in str(raw) for n in NEEDLES):
        print("  MODEL uid=%s name=%r" % (uid, raw))
print("census_name_tails", sorted({str(v).split("::")[-1].split("\x00")[0] for v in names.values() if v})[:40])

# Show the Properties70 of the first Model that carries an Lcl Translation, plus its parent.
def props_of(m):
    p70 = m.get("Properties70") or {}
    rows = p70.get("P") if isinstance(p70, dict) else None
    if isinstance(p70, list):
        rows = p70
    out = {}
    for r in rows or []:
        if isinstance(r, dict):
            nm = r.get("Name") or r.get("P")
            out[str(nm)] = r
        elif isinstance(r, list) and r:
            out[str(r[0])] = r
    return out

for m in models:
    pp = props_of(m)
    if "Lcl Translation" in pp:
        nm = m.get("Model")
        print("--- props sample for %r ---" % (nm,))
        for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling", "PreRotation", "RotationOffset",
                  "RotationPivot", "ScalingPivot", "InheritType"):
            if k in pp:
                print("   %-16s %s" % (k, json.dumps(pp[k], default=str)[:160]))
        break

print("PEEK_DONE")
