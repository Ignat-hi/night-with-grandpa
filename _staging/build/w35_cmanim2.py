"""W35 cmanim2 / cmanim3 -- the GN_Endo-rotation bisect.

WHAT IS MEASURED (this session, offline, w35_endo dump + w35_animvsnode):
  ORIG    GN_Endo node R=-90.000009 S=100   anim R curve=-90.000008 const  anim S curve=100 const
            -> node and curves AGREE  -> imports GOOD
  cm36    GN_Endo node R=-9.3e-06   S=1     (no anims)                    -> imports GOOD
  cm35    GN_Endo node R=-90                (no anims)                    -> TALL
  cmanim  GN_Endo node R=-9.3e-06   S=1     anim R curve=-90.000008 const  anim S curve=1.0
            -> the ONLY disagreement is the ROTATION, by -90 about X      -> TALL

So cmanim is internally inconsistent on exactly one channel class, and two opposite
repairs both remove the inconsistency.  This script builds BOTH so one UE import run
can say which pairing the importer accepts:

  cmanim2  curves changed  : GN_Endo R curves -> 0   (node path wins; cm36's design, 0/0)
  cmanim3  node changed    : GN_Endo node R    -> -90 (anim path wins; ORIG's design, -90/-90)

Everything else is byte-identical to the verified cmanim.json (900/900 curves checked by
w35_cmverify.py), so each file tests ONE hypothesis.

Usage: python w35_cmanim2.py
Out: _staging/blender/out/GN_Grandpa_v43_cmanim{2,3}.{json,fbx}
"""
import copy
import io
import json
import os
import re
import sys
import types

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ADDON = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core\io_scene_fbx"
OUT_DIR = r"E:\GNight\_staging\blender\out"
SRC = os.path.join(OUT_DIR, "GN_Grandpa_v43_cmanim.json")
ENDO_R_X = -90.000008


def load_addon_module(name):
    if name in sys.modules:
        return sys.modules[name]
    path = os.path.join(ADDON, name + ".py")
    src = open(path, encoding="utf-8").read()
    src = re.sub(r"from \.(\w+) import", r"from \1 import", src)
    src = re.sub(r"from \. import (\w+)", r"import \1", src)
    mod = types.ModuleType(name)
    mod.__file__ = path
    sys.modules[name] = mod
    exec(compile(src, name + ".py", "exec"), mod.__dict__)
    return mod


sys.path.insert(0, ADDON)
for _dep in ("encode_bin", "data_types"):
    if _dep not in sys.modules:
        load_addon_module(_dep)
json2fbx = load_addon_module("json2fbx").json2fbx


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def sub(n, name):
    for c in kids(n):
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def sect(tree, name):
    for n in tree:
        if isinstance(n, list) and n and n[0] == name:
            return n
    return None


def props(e):
    p = e[1]
    return p if isinstance(p, list) else [p]


def label_of(e):
    for v in props(e):
        if isinstance(v, str) and "::" in v:
            return v.split("::", 1)[0]
    return None


def p_entries(elem):
    p70 = sub(elem, "Properties70")
    if p70 is None:
        return []
    return [p for p in kids(p70)
            if isinstance(p, list) and p and p[0] == "P"
            and isinstance(p[1], list) and p[1]]


def resolve(tree):
    """curveId -> (bone, channel); curveNodeId -> (bone, mprop)."""
    objs, conns = sect(tree, "Objects"), sect(tree, "Connections")
    cn_chan = {props(o)[0]: label_of(o) for o in kids(objs)
               if o[0] == "AnimationCurveNode"}
    models = {props(o)[0]: label_of(o) for o in kids(objs) if o[0] == "Model"}
    curve_ids = set(props(o)[0] for o in kids(objs) if o[0] == "AnimationCurve")
    cn_model, curve_cn = {}, {}
    for c in kids(conns):
        if not (isinstance(c, list) and len(c) > 1 and c[0] == "C"
                and isinstance(c[1], list)):
            continue
        p = c[1]
        if p[0] != "OP":
            continue
        src, dst, prop = p[1], p[2], (p[3] if len(p) > 3 else None)
        if src in cn_chan:
            cn_model[src] = (dst, prop)
        elif src in curve_ids:
            curve_cn[src] = (dst, prop)
    out = {}
    for cid, cn in curve_cn.items():
        tgt = cn_model.get(cn[0] if isinstance(cn, tuple) else cn)
        if not tgt:
            continue
        out[cid] = (models.get(tgt[0]), cn_chan.get(cn[0] if isinstance(cn, tuple) else cn))
    return out, cn_chan, models


def keyvals(o):
    k = sub(o, "KeyValueFloat")
    if k and k[1] and isinstance(k[1][0], list):
        return k[1][0]
    return None


def endo_r_curves(tree):
    res, _, _ = resolve(tree)
    out = []
    for o in kids(sect(tree, "Objects")):
        if o[0] != "AnimationCurve":
            continue
        t = res.get(props(o)[0])
        if t and t[0] == "GN_Endo" and t[1] == "R":
            out.append(o)
    return out


def build(mode):
    tree = copy.deepcopy(json.load(open(SRC, encoding="utf-8")))
    objs = kids(sect(tree, "Objects"))
    curves = endo_r_curves(tree)
    print("  GN_Endo R curves found: %d" % len(curves))
    assert len(curves) == 12, "expected 12 (4 stacks x 3 channels), got %d" % len(curves)
    if mode == "r0":
        n = 0
        for o in curves:
            vals = keyvals(o)
            assert vals, "curve has no KeyValueFloat"
            uniq = sorted(set(round(v, 6) for v in vals))
            # 4 stacks x 1 X channel carry -90; the 8 Y/Z channels are already 0.
            assert uniq in ([ENDO_R_X], [0.0]), "unexpected key values %s" % uniq
            if uniq == [ENDO_R_X]:
                for i in range(len(vals)):
                    vals[i] = 0.0
                n += 1
        print("  REWROTE %d X curves -> 0.0 (Y/Z already 0; total R curves %d)"
              % (n, len(curves)))
        assert n == 4, "expected 4 non-zero (-90) curves, got %d" % n
    else:
        node = None
        for o in objs:
            if o[0] == "Model" and label_of(o) == "GN_Endo":
                node = o
                break
        assert node is not None, "GN_Endo Model not found"
        pe = [p for p in p_entries(node) if p[1][0] == "Lcl Rotation"]
        assert len(pe) == 1, "expected 1 Lcl Rotation P record, got %d" % len(pe)
        p = pe[0]
        before = [round(v, 6) for v in p[1][4:7]]
        p[1][4], p[1][5], p[1][6] = ENDO_R_X, 0.0, 0.0
        print("  GN_Endo node Lcl Rotation %s -> [%s, 0.0, 0.0]" % (before, ENDO_R_X))
    return tree


def main():
    print("SRC: %s (%d B)" % (os.path.basename(SRC), os.path.getsize(SRC)))
    for mode, tag in (("r0", "cmanim2"), ("rneg90", "cmanim3")):
        print("\n=== building %s (%s) ===" % (tag, mode))
        tree = build(mode)
        out = os.path.join(OUT_DIR, "GN_Grandpa_v43_%s.json" % tag)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(tree, fh)
        print("  wrote %s (%d B)" % (out, os.path.getsize(out)))
        json2fbx(out)
        fbx = os.path.splitext(out)[0] + ".fbx"
        print("  wrote %s (%d B)" % (fbx, os.path.getsize(fbx) if os.path.exists(fbx) else -1))
        back = json.load(open(out, encoding="utf-8"))
        node = [o for o in kids(sect(back, "Objects"))
                if o[0] == "Model" and label_of(o) == "GN_Endo"][0]
        rp = [p for p in p_entries(node) if p[1][0] == "Lcl Rotation"]
        print("  READBACK node R = %s" % ([round(v, 6) for v in rp[0][1][4:7]] if rp else None))
        for o in endo_r_curves(back):
            vals = keyvals(o)
            print("  READBACK curve uniq = %s" % sorted(set(round(v, 6) for v in vals)))
            break
    print("\nDONE")


main()
