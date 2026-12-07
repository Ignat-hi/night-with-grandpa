"""W35 cmanim: inject the ORIG animation data into the verified cm36 tree, converted to cm.

WHY (measured this session, `_staging/w35_animfile.json`):
  * The cm chain (cm25..cm36) shares ZERO ids with ORIG (ids_kept=0/1289) and carries
    animNodes=0 -> it is a Blender round-trip that regenerated ids and DROPPED all animation
    (Objects 1289 -> 81, Connections 1608 -> 104).
  * The ORIG file DOES carry the x100 root scale as REAL keyed animation data: the curve node
    'S' on Model `GN_Endo` has KeyValueFloat == 100.0 constant in all 4 stacks (12 non-1.0
    scaling curves = 4 stacks x 3 channels = GN_Endo ONLY); every other bone scales 1.0.
    Translation curves max |v| = 0.95 (METRE).  Every channel has exactly 2 keys.

So the anim leg of the fix is: re-key the animation in cm (translations x100, the GN_Endo
scale curve -> 1.0), which preserves the composed world transform exactly while making the
runtime reference-bone scale 1 instead of 100 -- i.e. Chaos's `SetScale3D(1)` strip
(ChaosClothingSimulationCloth.cpp:1005-1006) becomes lossless instead of a 100x collapse.

MEASURED shapes used (w35_animfile.py v4):
  node              = [name:str, props:list, type_codes:str, children:list]
  class             = the "::<Class>" suffix of props[1] for Objects children
  AnimationCurve    = children include KeyTime + KeyValueFloat; props are NESTED: [[v,v,..]]
  AnimationCurveNode= props[1] like "T::AnimCurveNode"  (channel = name before "::")
  OP connection     = ['OP', src, dst, prop]
        curve -> curve node : prop 'd|X'|'d|Y'|'d|Z'
        curve node -> Model : prop 'Lcl Translation'|'Lcl Rotation'|'Lcl Scaling'
  OO connection     = ['OO', src, dst] : curveNode -> layer, layer -> stack
  Definitions.Count = total object nodes (+1 in the file's own convention)

Usage: python w35_cmanim.py
Writes _staging/blender/out/GN_Grandpa_v43_cmanim.json then runs json2fbx on it.
"""
import io
import json
import os
import re
import sys
import types

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ADDON = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core\io_scene_fbx"
OUT_DIR = r"E:\GNight\_staging\blender\out"
CM_SRC = os.path.join(OUT_DIR, "GN_Grandpa_v43_cm36.json")
ORIG_SRC = r"E:\GNight\_staging\w35globals\orig.json"
CM_OUT = os.path.join(OUT_DIR, "GN_Grandpa_v43_cmanim.json")
ANIM_CLASSES = ("AnimationStack", "AnimationLayer", "AnimationCurveNode", "AnimationCurve")
sys.path.insert(0, ADDON)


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


for _dep in ("encode_bin", "data_types"):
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


def class_of(obj):
    """Objects child -> its class.  At the Objects level index 0 IS the class name
    ('Model', 'AnimationStack', ...); for nodes reached via sub()/kids() index 0 is the id."""
    if isinstance(obj[0], str):
        return obj[0]
    props = obj[1] if isinstance(obj[1], list) else []
    for v in props:
        if isinstance(v, str) and "::" in v:
            return v.rsplit("::", 1)[-1]
    return None


def oid(obj):
    props = obj[1] if isinstance(obj[1], list) else []
    return props[0] if props and isinstance(props[0], int) else None


def label_of(obj):
    props = obj[1] if isinstance(obj[1], list) else []
    for v in props:
        if isinstance(v, str) and "::" in v:
            return v.split("::", 1)[0]
    return None


def p_entries(elem):
    p70 = sub(elem, "Properties70")
    return [] if p70 is None else [p for p in kids(p70) if isinstance(p, list) and p and p[0] == "P"]


def objs_of(tree):
    return sect(tree, "Objects")


cm = json.load(open(CM_SRC, encoding="utf-8"))
orig = json.load(open(ORIG_SRC, encoding="utf-8"))
print("CM  : %s (%d B)  obj=%d conn=%d" % (os.path.basename(CM_SRC), os.path.getsize(CM_SRC),
                                           len(kids(objs_of(cm))), len(kids(sect(cm, "Connections")))))
print("ORIG: %s (%d B)  obj=%d conn=%d" % (os.path.basename(ORIG_SRC), os.path.getsize(ORIG_SRC),
                                           len(kids(objs_of(orig))), len(kids(sect(orig, "Connections")))))

cm_objs, cm_conn = objs_of(cm), sect(cm, "Connections")
o_objs, o_conn = objs_of(orig), sect(orig, "Connections")

# ---- bone-name -> Model id maps -----------------------------------------------------------------
cm_bone_to_id, o_bone_to_id = {}, {}
for o in kids(cm_objs):
    if class_of(o) == "Model":
        cm_bone_to_id[label_of(o)] = oid(o)
for o in kids(o_objs):
    if class_of(o) == "Model":
        o_bone_to_id[label_of(o)] = oid(o)
assert set(cm_bone_to_id) == set(o_bone_to_id), (
    "bone sets differ: cm-only=%s orig-only=%s" % (set(cm_bone_to_id) - set(o_bone_to_id),
                                                   set(o_bone_to_id) - set(cm_bone_to_id)))
print("Models: %d, names identical cm<->orig" % len(cm_bone_to_id))

# ---- collect the ORIG anim subgraph -------------------------------------------------------------
anim_objs = [o for o in kids(o_objs) if class_of(o) in ANIM_CLASSES]
anim_ids = set(oid(o) for o in anim_objs)
cm_ids = set(oid(o) for o in kids(cm_objs))
clash = anim_ids & cm_ids
print("anim objects: %d  (%s)  id clashes with cm: %d"
      % (len(anim_objs), {c: sum(1 for o in anim_objs if class_of(o) == c) for c in ANIM_CLASSES},
         len(clash)))
assert not clash, "id clash: %s" % sorted(clash)[:10]

# ---- anim connections, with the 300 curveNode->Model links remapped by bone name ---------------
anim_conns, remapped, unmapped = [], 0, 0
for c in kids(o_conn):
    if not (isinstance(c, list) and len(c) > 1 and isinstance(c[1], list)):
        continue
    p = c[1]
    if not p or p[0] not in ("OP", "OO"):
        continue
    src, dst = p[1], p[2]
    if src not in anim_ids and dst not in anim_ids:
        continue
    newp = list(p)
    if p[0] == "OP" and src in anim_ids and dst in o_bone_to_id.values():
        bone = [b for b, i in o_bone_to_id.items() if i == dst][0]
        newp[2] = cm_bone_to_id[bone]
        remapped += 1
    elif dst in o_bone_to_id.values():
        unmapped += 1
    nc = list(c)
    nc[1] = newp
    anim_conns.append(nc)
print("anim connections copied: %d  (curveNode->Model remapped: %d, unexpected: %d)"
      % (len(anim_conns), remapped, unmapped))

# ---- channel + target resolution -----------------------------------------------------------------
node_channel = {oid(o): label_of(o) for o in anim_objs if class_of(o) == "AnimationCurveNode"}
curve_to_node, node_to_model = {}, {}
for c in anim_conns:
    p = c[1]
    if p[0] != "OP":
        continue
    src, dst, prop = p[1], p[2], p[3]
    if src in node_channel:            # curve node -> Model
        node_to_model[src] = (dst, prop)
    else:                              # curve -> curve node
        curve_to_node[src] = (dst, prop)
print("curve nodes resolved to a Model: %d / %d" % (len(node_to_model), len(node_channel)))
assert len(node_to_model) == len(node_channel), "unresolved curve nodes"

# ---- numeric conversion --------------------------------------------------------------------------
X100 = 100.0
changed_scale_curves, changed_trans_curves, trans_nodes = 0, 0, set()
for o in anim_objs:
    cls = class_of(o)
    if cls == "AnimationCurve":
        tgt = curve_to_node.get(oid(o))
        if not tgt:
            continue
        node_id, prop = tgt
        chan = node_channel.get(node_id)
        model_id, model_prop = node_to_model.get(node_id, (None, None))
        bone = [b for b, i in cm_bone_to_id.items() if i == model_id]
        bone = bone[0] if bone else None
        kfv = sub(o, "KeyValueFloat")
        vals = kfv[1][0] if kfv and kfv[1] and isinstance(kfv[1][0], list) else (kfv[1] if kfv else None)
        if not vals:
            continue
        if chan == "T":
            for i in range(len(vals)):
                vals[i] = vals[i] * X100
            changed_trans_curves += 1
            trans_nodes.add(node_id)
        elif chan == "S" and bone == "GN_Endo":
            before = list(vals)
            for i in range(len(vals)):
                vals[i] = 1.0
            changed_scale_curves += 1
            if before[0] != 100.0:
                raise RuntimeError("GN_Endo scale curve was %s, expected 100.0" % before[:2])
# curve node d|X/d|Y/d|Z defaults must track their curves
for o in anim_objs:
    if class_of(o) != "AnimationCurveNode":
        continue
    chan = node_channel.get(oid(o))
    model_id, _ = node_to_model.get(oid(o), (None, None))
    bone = [b for b, i in cm_bone_to_id.items() if i == model_id]
    bone = bone[0] if bone else None
    if chan not in ("T", "S"):
        continue
    for p in p_entries(o):
        if isinstance(p[1], list) and p[1] and isinstance(p[1][0], str) and p[1][0].startswith("d|"):
            if chan == "T":
                p[1][4] = p[1][4] * X100
            elif bone == "GN_Endo":
                p[1][4] = 1.0

print("curves rescaled: translation=%d  GN_Endo-scale->1.0=%d  (trans nodes=%d)"
      % (changed_trans_curves, changed_scale_curves, len(trans_nodes)))
assert changed_scale_curves == 12, "expected 12 GN_Endo scale curves (4 stacks x 3 channels), got %d" % changed_scale_curves
assert changed_trans_curves == 300, "expected 300 translation curves (25 bones x 4 stacks x 3ch), got %d" % changed_trans_curves

# ---- assemble ------------------------------------------------------------------------------------
cm_objs[3] = kids(cm_objs) + anim_objs
cm_conn[3] = kids(cm_conn) + anim_conns
cm[sect(cm, "Takes") and [i for i, n in enumerate(cm) if n[0] == "Takes"][0]] = sect(orig, "Takes")
cm_defs = sect(cm, "Definitions")
o_defs = sect(orig, "Definitions")
have = set()
for d in kids(cm_defs):
    if d[0] == "ObjectType":
        have.add(d[1][0])
added = 0
for d in kids(o_defs):
    if d[0] == "ObjectType" and d[1][0] in ANIM_CLASSES and d[1][0] not in have:
        cm_defs[3].append(d)
        added += 1
total_objs = len(kids(cm_objs))
for d in kids(cm_defs):
    if d[0] == "Count":
        d[1][0] = total_objs + 1
print("assembled: obj=%d conn=%d  ObjectTypes added=%d  Definitions.Count=%d"
      % (total_objs, len(kids(cm_conn)), added, total_objs + 1))

with open(CM_OUT, "w", encoding="utf-8") as fh:
    json.dump(cm, fh)
print("wrote %s (%d B)" % (CM_OUT, os.path.getsize(CM_OUT)))

json2fbx(CM_OUT)
fbx = os.path.splitext(CM_OUT)[0] + ".fbx"
print("wrote %s (%d B)" % (fbx, os.path.getsize(fbx) if os.path.exists(fbx) else -1))

# ---- readback of the watched values ---------------------------------------------------------------
back = json.load(open(CM_OUT, encoding="utf-8"))
bo = objs_of(back)
ch_by_id = {oid(o): label_of(o) for o in kids(bo) if class_of(o) == "AnimationCurveNode"}
print("\n--- readback (bone, channel, stack, keys, first3) ---")
for o in kids(bo):
    if class_of(o) != "AnimationCurve":
        continue
    tgt = curve_to_node.get(oid(o))
    if not tgt:
        continue
    nid = tgt[0]
    model_id, mprop = node_to_model.get(nid, (None, None))
    bone = [b for b, i in cm_bone_to_id.items() if i == model_id]
    bone = bone[0] if bone else "?"
    kfv = sub(o, "KeyValueFloat")
    vals = kfv[1][0] if kfv and kfv[1] and isinstance(kfv[1][0], list) else []
    if bone in ("GN_Endo", "pelvis", "spine_02", "head") and mprop in ("Lcl Translation", "Lcl Scaling"):
        print("   %-9s %-16s %-6s n=%-3d %s" % (bone, mprop, ch_by_id.get(nid), len(vals),
                                                 [round(v, 5) for v in vals[:3]]))
print("\nDONE")
