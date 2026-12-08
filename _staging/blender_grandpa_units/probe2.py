"""Probe 2: connection graph + animation + pose targets for the shipped FBX.

Run with Blender's bundled python (needs numpy for the addon's encode_bin).
Writes _staging/blender_grandpa_units/probe2.json
"""
import array
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ADDON = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core\io_scene_fbx"
sys.path.insert(0, ADDON)


def load_addon_module(name):
    if name in sys.modules:
        return sys.modules[name]
    path = os.path.join(ADDON, name + ".py")
    src = open(path, encoding="utf-8").read()
    src = re.sub(r"from \.(\w+) import", r"from \1 import", src)
    src = re.sub(r"from \. import (\w+)", r"import \1", src)
    g = {"__name__": name, "__file__": path}
    sys.modules[name] = g
    exec(compile(src, name + ".py", "exec"), g)
    return g


for _dep in ("encode_bin", "data_types", "fbx_utils_threading"):
    load_addon_module(_dep)
parse = load_addon_module("parse_fbx")["parse"]

PATH = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\blender_grandpa_units\probe2.json"


def s(v):
    return v.decode("ascii", "replace") if isinstance(v, bytes) else v


root, ver = parse(PATH, use_namedtuple=True)

models = {}       # uid -> {name,type,props}
curvenodes = {}   # uid -> {props, curves: {chan: {uid, n, first, last}}}
stacks = []
layers = []
poses = {}        # uid -> matrix
geom_arrays = {}
conns = []


def P(v):
    if isinstance(v, array.array):
        return list(v)
    return v


def props70(elem):
    out = {}
    for ch in elem.elems or []:
        if s(getattr(ch, "id", "")) == "Properties70":
            for p in ch.elems or []:
                if s(getattr(p, "id", "")) == "P":
                    out[s(p.props[0])] = [P(v) for v in p.props[1:]]
    return out


def walk(e, parent=None):
    nm = s(getattr(e, "id", ""))
    if nm == "Model":
        uid = int(e.props[0])
        models[uid] = {"name": s(e.props[1]), "type": s(e.props[2]), "props": props70(e)}
    elif nm == "AnimationCurveNode":
        uid = int(e.props[0])
        curvenodes[uid] = {"props": props70(e), "curves": {}}
    elif nm == "AnimationCurve":
        uid = int(e.props[0])
        n = None
        kt = None
        kv = None
        for ch in e.elems or []:
            cid = s(getattr(ch, "id", ""))
            if cid == "KeyTime":
                kt = [int(v) for v in P(ch.props[0])]
            elif cid == "KeyValueFloat":
                kv = [float(v) for v in P(ch.props[0])]
        # store temporarily in a global registry by uid
        CURVES[uid] = {"n": len(kv) if kv is not None else 0,
                       "first": kv[0] if kv else None, "last": kv[-1] if kv else None,
                       "kt_first": kt[0] if kt else None, "kt_last": kt[-1] if kt else None}
    elif nm == "AnimationStack":
        stacks.append({"uid": int(e.props[0]), "name": s(e.props[1]) if len(e.props) > 1 else "?",
                       "props": props70(e)})
    elif nm == "AnimationLayer":
        layers.append({"uid": int(e.props[0]), "name": s(e.props[1]) if len(e.props) > 1 else "?"})
    elif nm == "Pose":
        for ch in e.elems or []:
            if s(getattr(ch, "id", "")) != "PoseNode":
                continue
            nn, mat = None, None
            for g in ch.elems or []:
                gid = s(getattr(g, "id", ""))
                if gid == "Node":
                    nn = int(g.props[0])
                elif gid == "Matrix":
                    mat = [P(v) for v in g.props[0]]
            if nn is not None and mat is not None:
                poses[nn] = mat
    elif nm == "Geometry":
        uid = int(e.props[0])
        arrays = {}
        for ch in e.elems or []:
            if not getattr(ch, "props", None):
                continue
            v = P(ch.props[0])
            try:
                arrays[s(getattr(ch, "id", ""))] = len(v)
            except TypeError:
                arrays[s(getattr(ch, "id", ""))] = "scalar:%r" % (v,)
        geom_arrays[uid] = {"name": s(e.props[1]) if len(e.props) > 1 else "?", "arrays": arrays}
    elif nm == "Connections":
        for ch in e.elems or []:
            if s(getattr(ch, "id", "")) == "C":
                conns.append([P(v) for v in ch.props])
    for ch in getattr(e, "elems", []) or []:
        walk(ch)


CURVES = {}
walk(root)

# ---- resolve connections ----------------------------------------------------
# C: (kind, child, parent, [prop])
by_child = {}
for c in conns:
    kind = s(c[0])
    child = int(c[1])
    parent = int(c[2])
    prop = s(c[3]) if len(c) > 3 else None
    by_child.setdefault(child, []).append((kind, parent, prop))

# curve uid -> curve node uid + channel
curve_to_node = {}
for c in conns:
    if s(c[0]) == "OP" and len(c) > 3:
        cu, pu, prop = int(c[1]), int(c[2]), s(c[3])
        if cu in CURVES and pu in curvenodes:
            curve_to_node[cu] = (pu, prop)
            curvenodes[pu]["curves"][prop] = CURVES[cu]

# curve node -> model + property
node_target = {}
for uid, node in curvenodes.items():
    tgt = None
    for kind, parent, prop in by_child.get(uid, []):
        if kind == "OP" and parent in models:
            tgt = (models[parent]["name"], prop)
    node_target[uid] = tgt

# model hierarchy
hier = {}
for uid, m in models.items():
    par = None
    for kind, parent, prop in by_child.get(uid, []):
        if kind == "OO" and parent in models:
            par = models[parent]["name"]
    hier[m["name"]] = par

# ---- report -----------------------------------------------------------------
print("MODELS: uid/name/type/parent")
for uid, m in models.items():
    print("  %-12d %-16s %-9s parent=%s" % (uid, m["name"], m["type"], hier.get(m["name"])))
print()
print("POSE (%d):" % len(poses))
for uid, mat in list(poses.items()):
    nm = models[uid]["name"] if uid in models else "?"
    print("  %-16s basis_max=%.3f trans=(%.4f, %.4f, %.4f)"
          % (nm, max(abs(v) for v in mat[:12]), mat[12], mat[13], mat[14]))
print()
print("ANIM STACKS: %s" % [st["name"] for st in stacks])
print("ANIM LAYERS: %d" % len(layers))
print()
print("CURVE NODES: %d" % len(curvenodes))
for uid, node in curvenodes.items():
    tgt = node_target.get(uid)
    chans = sorted(node["curves"].keys())
    print("  node %-12d target=%-30s chans=%s" % (uid, str(tgt), chans))
    for ch in chans:
        cv = node["curves"][ch]
        print("      %-4s n=%-4d first=%-12.6s last=%-12.6s" % (ch, cv["n"], cv["first"], cv["last"]))
print()
print("GEOMETRY ARRAYS:")
for uid, g in geom_arrays.items():
    print("  %s %s" % (g["name"], json.dumps(g["arrays"])))

R = {"models": {str(k): v for k, v in models.items()},
     "model_hier": hier,
     "poses": {str(k): v for k, v in poses.items()},
     "stacks": stacks,
     "curve_nodes": {str(k): {"target": node_target.get(k), "curves": v["curves"],
                              "props": v["props"]} for k, v in curvenodes.items()},
     "geom_arrays": {str(k): v for k, v in geom_arrays.items()},
     "connections": conns}
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
print("\nWrote %s" % OUT)
