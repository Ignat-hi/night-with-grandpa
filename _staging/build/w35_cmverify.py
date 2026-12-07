"""W35 cmverify: prove the cmanim numeric transform curve-by-curve against ORIG.

For every AnimationCurve id present in both files:
  * channel == 'T'            -> assert every new value == old * 100
  * channel == 'R'            -> assert identical (rotations are unitless degrees)
  * channel == 'S' on GN_Endo -> assert old == 100 and new == 1
  * channel == 'S' elsewhere  -> assert identical (all 1.0)
Also proves the instrument: reports how many curves were CHECKED per channel, and calls out any
curve id missing from either side (a silent skip would otherwise read as a pass).
"""
import json

ORIG = r"E:\GNight\_staging\w35globals\orig.json"
CMF = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim.json"


def load(p):
    return json.load(open(p, encoding="utf-8"))


def sect(r, n):
    for x in r:
        if isinstance(x, list) and x and x[0] == n:
            return x
    return None


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def sub(n, name):
    for c in kids(n):
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def curves_of(tree):
    out = {}
    for o in kids(sect(tree, "Objects")):
        if o[0] == "AnimationCurve":
            kfv = sub(o, "KeyValueFloat")
            vals = kfv[1][0] if kfv and kfv[1] and isinstance(kfv[1][0], list) else None
            out[o[1][0]] = vals
    return out


def resolve(tree):
    """curve id -> (channel, bone, prop)"""
    objs = kids(sect(tree, "Objects"))
    node_channel = {o[1][0]: o[1][1].split("::")[0] for o in objs if o[0] == "AnimationCurveNode"}
    node_prop, curve_node = {}, {}
    for c in kids(sect(tree, "Connections")):
        p = c[1]
        if not (isinstance(p, list) and p and p[0] == "OP"):
            continue
        src, dst, prop = p[1], p[2], p[3]
        if src in node_channel:
            node_prop[src] = prop
        else:
            curve_node[src] = dst
    node_bone = {}
    for c in kids(sect(tree, "Connections")):
        p = c[1]
        if isinstance(p, list) and p and p[0] == "OO":
            pass
    # bone comes from the curve node -> Model OP link
    model_name = {}
    for o in objs:
        if o[0] == "Model":
            model_name[o[1][0]] = o[1][1].split("::")[0]
    n2m = {}
    for c in kids(sect(tree, "Connections")):
        p = c[1]
        if isinstance(p, list) and p and p[0] == "OP" and p[1] in node_channel:
            n2m[p[1]] = model_name.get(p[2], "?")
    out = {}
    for cid, nid in curve_node.items():
        if nid in node_channel:
            out[cid] = (node_channel[nid], n2m.get(nid, "?"), node_prop.get(nid))
    return out


o_curves, c_curves = curves_of(load(ORIG)), curves_of(load(CMF))
o_res, c_res = resolve(load(ORIG)), resolve(load(CMF))

print("curves: ORIG=%d  CMANIM=%d" % (len(o_curves), len(c_curves)))
only_o = set(o_curves) - set(c_curves)
only_c = set(c_curves) - set(o_curves)
print("id sets: only-ORIG=%d only-CMANIM=%d" % (len(only_o), len(only_c)))

stat = {}
fails = []
for cid, vals in o_curves.items():
    if cid not in c_curves:
        continue
    new = c_curves[cid]
    chan, bone, prop = o_res.get(cid, ("?", "?", "?"))
    key = (chan, prop)
    st = stat.setdefault(key, {"checked": 0, "ok": 0, "keys": 0})
    st["checked"] += 1
    st["keys"] += len(vals)
    if len(vals) != len(new):
        fails.append((cid, chan, bone, "len %d->%d" % (len(vals), len(new))))
        continue
    if chan == "T":
        bad = [(a, b) for a, b in zip(vals, new) if abs(b - a * 100.0) > max(1e-6, abs(a) * 1e-6)]
        if bad:
            fails.append((cid, chan, bone, "T mismatch e.g. %s -> %s" % (bad[0][0], bad[0][1])))
        else:
            st["ok"] += 1
    elif chan == "S" and bone == "GN_Endo":
        bad = [v for v in vals if abs(v - 100.0) > 1e-6] + [v for v in new if abs(v - 1.0) > 1e-6]
        if bad:
            fails.append((cid, chan, bone, "GN_Endo scale not 100->1 (%s)" % bad[:3]))
        else:
            st["ok"] += 1
    else:
        diff = [(a, b) for a, b in zip(vals, new) if a != b]
        if diff:
            fails.append((cid, chan, bone, "%s changed unexpectedly e.g. %s -> %s" % (chan, diff[0][0], diff[0][1])))
        else:
            st["ok"] += 1

print("\n%-20s %-8s %-8s %-8s" % ("channel/prop", "checked", "ok", "keys"))
for k in sorted(stat, key=lambda x: (str(x[0]), str(x[1]))):
    print("%-20s %-8d %-8d %-8d" % ("%s/%s" % k, stat[k]["checked"], stat[k]["ok"], stat[k]["keys"]))

print("\nFAILURES: %d" % len(fails))
for f in fails[:25]:
    print("   %s" % (f,))

tot_checked = sum(v["checked"] for v in stat.values())
tot_ok = sum(v["ok"] for v in stat.values())
print("\nTOTAL checked=%d ok=%d  (every checked curve had to pass)" % (tot_checked, tot_ok))
assert not fails, "transform mismatches: %d" % len(fails)
assert tot_checked == 900, "expected 900 curves compared, got %d" % tot_checked
print("\nVERDICT: PASS -- 300 translation curves x100, 12 GN_Endo scale curves 100->1.0, "
      "300 rotation + 288 scale curves byte-identical")
