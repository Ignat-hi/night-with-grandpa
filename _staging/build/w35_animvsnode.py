"""W35 animvsnode: the FBX invariant test.

INVARIANT (FBX authoring): for a channel whose animation is CONSTANT, the curve's
KeyValueFloat equals the owning node's `Lcl T/R/S` property value.  A file where they
disagree is internally inconsistent: the importer reads the node value for the bind/ref
pose but evaluates the CURVE for the animated pose, so the two 3x3/translation states
differ by exactly that delta.

WHY THIS EXISTS (the open question in the cloth lane):
  cm36 imports GOOD (mesh bound == live, 25 bones, all ref-bone scales 1.0, composed
  spine_02 118.12).  cmanim = cm36 + ORIG's animation objects imports TALL
  ((49.22,66.17,162.55) vs live (35.62,25.83,96.03)), and cm34/cm35 read the same TALL
  class.  Hypothesis: ORIG's anim curves key `GN_Endo` rotation = -90 while cm36's
  `GN_Endo` NODE is 0, and the animated value leaks into the imported pose/bind.

CONTROL: the same test on ORIG must PASS (curves == nodes), which is what licenses the
instrument.  Then the cm36-vs-cmanim comparison is read as a measurement, not a guess.

Usage: python w35_animvsnode.py
Reads: _staging/blender/out/GN_Grandpa_v43_{cm36,cmanim}.json and _staging/w35globals/orig.json
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\blender\out"
FILES = [
    (os.path.join(OUT, "GN_Grandpa_v43_cm36.json"), "cm36", None),
    (os.path.join(OUT, "GN_Grandpa_v43_cmanim.json"), "cmanim", "cm36"),
    (r"E:\GNight\_staging\w35globals\orig.json", "ORIG", None),
]
CHAN_PROP = {"T": "Lcl Translation", "R": "Lcl Rotation", "S": "Lcl Scaling"}


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def find(tree, name):
    for n in tree:
        if isinstance(n, list) and n and n[0] == name:
            return n
    return None


def sub(n, name):
    for c in kids(n):
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def props(e):
    p = e[1]
    return p if isinstance(p, list) else [p]


def label(e):
    for v in props(e):
        if isinstance(v, str) and "::" in v:
            return v.split("::", 1)[0]
    return None


def p_get(e, key):
    p70 = sub(e, "Properties70")
    if p70 is None:
        return None
    for p in kids(p70):
        if isinstance(p, list) and p and p[0] == "P" and isinstance(p[1], list) and p[1] and p[1][0] == key:
            return [float(v) for v in p[1][4:]]
    return None


def node_map(tree):
    """bone-name -> {'T'/'R'/'S': node value} for LimbNode Models."""
    out = {}
    for o in kids(find(tree, "Objects")):
        if o[0] != "Model":
            continue
        pr = props(o)
        if len(pr) < 3 or pr[2] != "LimbNode":
            continue
        d = {}
        for ch, key in CHAN_PROP.items():
            v = p_get(o, key)
            if v:
                d[ch] = v
        out[label(o)] = d
    return out


def curve_map(tree):
    """(bone, channel) -> {axis: first-key value} from the anim subgraph."""
    curve_vals = {}
    for o in kids(find(tree, "Objects")):
        if o[0] != "AnimationCurve":
            continue
        kfv = sub(o, "KeyValueFloat")
        vals = kfv[1][0] if kfv and kfv[1] and isinstance(kfv[1][0], list) else []
        curve_vals[props(o)[0]] = [float(v) for v in vals]
    cn_chan, cn_model = {}, {}
    cn_ids = set(props(o)[0] for o in kids(find(tree, "Objects"))
                 if o[0] == "AnimationCurveNode")
    model_ids = {}
    for o in kids(find(tree, "Objects")):
        if o[0] == "Model":
            model_ids[props(o)[0]] = label(o)
    curve_to_cn = {}
    for c in kids(find(tree, "Connections")):
        if not (isinstance(c, list) and len(c) > 1 and c[0] == "C" and isinstance(c[1], list)):
            continue
        p = c[1]
        if p[0] != "OP":
            continue
        src, dst, prop = p[1], p[2], p[3] if len(p) > 3 else None
        if src in cn_ids:
            cn_model[src] = (dst, prop)
        elif src in curve_vals:
            curve_to_cn[src] = (dst, prop)
    # channel of a curve node = the label before '::' of its props
    cn_label = {}
    for o in kids(find(tree, "Objects")):
        if o[0] == "AnimationCurveNode":
            cn_label[props(o)[0]] = label(o)
    out = {}
    for cid, (cn, axis) in curve_to_cn.items():
        tgt = cn_model.get(cn)
        if not tgt:
            continue
        mid, mprop = tgt
        bone = model_ids.get(mid)
        ch = cn_label.get(cn)
        if bone is None or ch not in CHAN_PROP or axis not in ("d|X", "d|Y", "d|Z"):
            continue
        out.setdefault((bone, ch), {})[axis] = curve_vals[cid]
    return out


def main():
    nodes = {}
    curves = {}
    for path, tag, _ in FILES:
        if not os.path.exists(path):
            print("%-7s MISSING %s" % (tag, path))
            continue
        t = json.load(open(path, encoding="utf-8"))
        nodes[tag] = node_map(t)
        curves[tag] = curve_map(t)
        print("%-7s bones=%d  animated (bone,chan) pairs=%d" % (
            tag, len(nodes[tag]), len(curves[tag])))

    # ---- CONTROL: ORIG curves must equal ORIG nodes (the invariant must hold there)
    def compare(ntag, ctag, title):
        n, c = nodes[ntag], curves[ctag]
        bad = []
        for (bone, ch), axes in sorted(c.items()):
            nv = n.get(bone, {}).get(ch)
            if nv is None:
                bad.append("%s.%s: node has no value" % (bone, ch))
                continue
            for ax, k in (("d|X", 0), ("d|Y", 1), ("d|Z", 2)):
                if ax not in axes or k >= len(nv):
                    continue
                cv = axes[ax][0] if axes[ax] else None
                if cv is None:
                    continue
                if abs(cv - nv[k]) > 1e-3:
                    bad.append("%s.%s %s: curve=%.5f node=%.5f" % (bone, ch, ax, cv, nv[k]))
        print("\n--- %s ---  mismatches: %d" % (title, len(bad)))
        for b in bad[:40]:
            print("   !! " + b)
        if len(bad) > 40:
            print("   ... +%d more" % (len(bad) - 40))
        return bad

    print("\n################ CONTROL: the invariant must HOLD for ORIG ################")
    ctrl = compare("ORIG", "ORIG", "ORIG curves vs ORIG nodes")
    print("\nCONTROL %s" % ("PASS (instrument licensed)" if not ctrl
                            else "*** FAILED: instrument not licensed, do not trust the rest ***"))

    print("\n################ THE MEASUREMENT: cmanim curves vs cm36 nodes ################")
    got = compare("cm36", "cmanim", "cmanim curves vs cm36 nodes")
    if ctrl:
        print("\nVERDICT: %d channel(s) where the animated value contradicts the node value"
              % len(got))
        if got and all("GN_Endo" in g for g in got):
            print("  -> every mismatch is on GN_Endo: consistent with the leak hypothesis.")
        elif not got:
            print("  -> anims AGREE with the node chain: the TALL reading has another cause.")


main()
