"""Offline inspector v4 — the FILE-side animation curves of Art/GN_Grandpa_v43.fbx.

All shapes MEASURED (w35_animfile.py v1-v3 + raw dumps):
  node              = [name:str, props:list, type_codes:str, children:list]; top level = 11 sections
  classes           = NodeAttribute 25, Geometry 1, Model 26, Pose 1, Deformer 25, Material 3,
                      AnimationStack 4, AnimationLayer 4, AnimationCurveNode 300, AnimationCurve 900
  AnimationStack    = "GN_Endo|GN_<Name>::AnimStack"     (Blender "<armature>|<action>")
  AnimationLayer    = "GN_Endo|GN_<Name>::AnimLayer"  --OO--> its stack
  AnimationCurveNode= 'T|R|S'::AnimCurveNode             channel in the name prefix
  AnimationCurve    -> children include KeyTime + KeyValueFloat (the value array)
  OP links          = ['OP', src, dst, prop]
        curve -> curve node  : prop 'd|X' | 'd|Y' | 'd|Z'        (900 of them)
        curve node -> Model  : prop 'Lcl Translation|Rotation|Scaling'  (300 of them; 100 per prop)
  OO links          = ['OO', src, dst]:  curveNode -> layer (300), layer -> stack (4), plus
                      Model/NodeAttribute/Geometry/Deformer wiring.

Question answered here: does the FILE carry the x100 root scale, and are the file's anim
translations metre-valued?
"""
import json

SRC = r"E:\GNight\_staging\w35globals\orig.json"
OUT = r"E:\GNight\_staging\w35_animfile.json"
WATCH = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "head", "thigh_L", "foot_R")

r = json.load(open(SRC, encoding="utf-8"))


def sec(name):
    for n in r:
        if n[0] == name:
            return n
    return None


objs, conn = sec("Objects")[3], sec("Connections")[3]
cls_of, name_of = {}, {}
stacks, layers, curve_nodes, curves = {}, {}, {}, {}
for o in objs:
    c = o[0]
    cls_of[o[1][0]] = c
    if c == "Model":
        name_of[o[1][0]] = o[1][1].split("::")[0]
    elif c == "AnimationStack":
        stacks[o[1][0]] = o[1][1]
    elif c == "AnimationLayer":
        layers[o[1][0]] = o[1][1]
    elif c == "AnimationCurveNode":
        curve_nodes[o[1][0]] = o
    elif c == "AnimationCurve":
        curves[o[1][0]] = o

node2model, curve2node = {}, {}
oo_curve2layer, layer2stack = {}, {}
for c in conn:
    p = c[1]
    if not isinstance(p, list) or not p:
        continue
    if p[0] == "OP" and len(p) >= 4:
        src, dst, prop = p[1], p[2], p[3]
        if src in curve_nodes:
            node2model.setdefault(src, []).append((dst, prop))
        elif src in curves:
            curve2node.setdefault(src, []).append((dst, prop))
    elif p[0] == "OO" and len(p) >= 3:
        src, dst = p[1], p[2]
        if src in curve_nodes and dst in layers:
            oo_curve2layer[src] = dst
        elif src in layers and dst in stacks:
            layer2stack[src] = dst

node2stack, node2curves = {}, {}
for cnid, cn in curve_nodes.items():
    lid = oo_curve2layer.get(cnid)
    node2stack[cnid] = layers.get(lid, "?") if lid else "?"
    chans = {}
    for cid, links in curve2node.items():
        for d, prop in links:
            if d == cnid:
                chans[prop] = cid
    node2curves[cnid] = chans

def child(cn_obj, key):
    """Props are nested one level: 'KeyValueFloat' has props=[[f,f,...]] -> return the inner array."""
    for ch in cn_obj[3]:
        if ch[0] == key:
            props = ch[1]
            if len(props) == 1 and isinstance(props[0], list):
                return props[0]
            return props
    return None


rows = []
for cnid, cn in curve_nodes.items():
    chan = cn[1][1].split("::")[0]
    tgt = node2model.get(cnid)
    if not tgt:
        continue
    model_id, prop = tgt[0]
    for cprop, cid in sorted(node2curves.get(cnid, {}).items()):
        cv = curves.get(cid)
        if cv is None:
            continue
        vals = child(cv, "KeyValueFloat")   # KeyValueFloat lives on the AnimationCurve
        times = child(cv, "KeyTime")
        if not vals:
            continue
        n = len(vals)
        rows.append({
            "layer": node2stack.get(cnid), "bone": name_of.get(model_id, "?"), "channel": chan,
            "sub": cprop, "prop": prop, "keys": n,
            "channels_present": sorted(node2curves.get(cnid, {}).keys()),
            "first": [round(float(v), 6) for v in vals[:3]],
            "mid": [round(float(v), 6) for v in vals[n // 2:n // 2 + 3]],
            "last": [round(float(v), 6) for v in vals[-3:]],
            "min": round(min(float(v) for v in vals), 6),
            "max": round(max(float(v) for v in vals), 6),
            "max_abs": round(max(abs(float(v)) for v in vals), 6),
            "keytime0": times[0] if times else None, "keytimen": times[-1] if times else None,
        })

print("rows=%d" % len(rows))
print("channel prefixes: %s" % sorted(set(x["channel"] for x in rows)))
print("OP props        : %s" % sorted(set(x["prop"] for x in rows)))
print("layers          : %s" % sorted(set(x["layer"] for x in rows)))

for prop in ("Lcl Scaling", "Lcl Translation", "Lcl Rotation"):
    print("\n=== %s : watched bones ===" % prop)
    for x in rows:
        if x["prop"] == prop and x["bone"] in WATCH:
            print("  %-16s %-9s keys=%-4d first=%-30s mid=%-30s max|v|=%-11s |v|range=%s..%s" %
                  (x["layer"], x["bone"], x["keys"], x["first"], x["mid"], x["max_abs"],
                   x["min"], x["max"]))

print("\n=== GN_Endo, every channel, every stack ===")
for x in rows:
    if x["bone"] == "GN_Endo":
        print("  %-16s %-14s keys=%-4d first=%-30s max|v|=%-11s" %
              (x["layer"], x["prop"], x["keys"], x["first"], x["max_abs"]))

print("\n=== SCALING census: which bones have a scale curve, and what values ===")
sc = [x for x in rows if x["prop"] == "Lcl Scaling"]
print("scaling curve nodes: %d (expected 100 = 25 bones x 4 stacks)" % len(sc))
bad = [x for x in sc if abs(x["max_abs"] - 1.0) > 1e-4]
print("scaling curves whose value is NOT ~1.0: %d" % len(bad))
for x in bad[:20]:
    print("   %-16s %-9s first=%s max|v|=%s" % (x["layer"], x["bone"], x["first"], x["max_abs"]))

print("\n=== per-stack census ===")
for lay in sorted(set(x["layer"] for x in rows)):
    for prop in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling"):
        sub = [x for x in rows if x["layer"] == lay and x["prop"] == prop]
        print("  %-20s %-16s nodes=%-3d max|v|=%.6f  span=%s..%s" %
              (lay, prop, len(sub), max([x["max_abs"] for x in sub], default=0.0),
               min([x["keytime0"] for x in sub], default=None),
               max([x["keytimen"] for x in sub], default=None)))

json.dump({"rows": rows}, open(OUT, "w", encoding="utf-8"), indent=1)
print("\nwrote %s" % OUT)
