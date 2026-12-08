"""Raw FBX probe for Art/GN_Grandpa_v43.fbx -- dumps the binary FBX element tree
facts needed to diagnose the 100x bone-scale defect, without Blender import.

Uses Blender 5.2's own pure-python io_scene_fbx parser (parse_fbx.py), so the
reading matches what Blender's importer consumes.

Writes: _staging/blender_grandpa_units/raw_probe.json
Run:    python probe_fbx.py
"""
import array
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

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

PATH = sys.argv[1] if len(sys.argv) > 1 else r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = sys.argv[2] if len(sys.argv) > 2 else r"E:\GNight\_staging\blender_grandpa_units\raw_probe.json"


def s(v):
    return v.decode("ascii", "replace") if isinstance(v, bytes) else v


def P(v):
    if isinstance(v, array.array):
        return list(v)
    if isinstance(v, bytes):
        return s(v)
    return v


def props70(elem):
    out = {}
    for ch in elem.elems or []:
        if s(getattr(ch, "id", "")) == "Properties70":
            for p in ch.elems or []:
                if s(getattr(p, "id", "")) != "P":
                    continue
                key = s(p.props[0])
                out[key] = [P(v) for v in p.props[1:]]
    return out


VECKEYS = ("Lcl Translation", "Lcl Rotation", "Lcl Scaling", "PreRotation", "PostRotation",
           "GeometricTranslation", "GeometricRotation", "GeometricScaling",
           "RotationOffset", "RotationPivot", "ScalingPivot", "ScalingOffset", "InheritType")


def rnd(x, n=6):
    if isinstance(x, bytes):
        return s(x)
    try:
        return round(float(x), n)
    except Exception:  # noqa: BLE001
        return x


R = {"path": PATH, "size": os.path.getsize(PATH), "version": None,
     "globals": {}, "models": [], "pose": [], "clusters": [], "geoms": [],
     "deformers": [], "anim": {}, "connections": [], "counts": {}}

root, ver = parse(PATH, use_namedtuple=True)
R["version"] = ver


def walk(e):
    nm = s(getattr(e, "id", ""))
    elems = getattr(e, "elems", None) or []
    if nm == "GlobalSettings":
        for ch in elems:
            if s(getattr(ch, "id", "")) == "Properties70":
                for p in ch.elems or []:
                    if s(getattr(p, "id", "")) == "P":
                        k = s(p.props[0])
                        R["globals"][k] = [rnd(v) for v in p.props[4:]]
    elif nm == "Model":
        name = s(e.props[1]) if len(e.props) > 1 else "?"
        typ = s(e.props[2]) if len(e.props) > 2 else "?"
        pr = props70(e)
        keep = {k: [rnd(v) for v in vals] for k, vals in pr.items() if k in VECKEYS}
        R["models"].append({"name": name, "type": typ, "props": keep})
    elif nm == "Geometry":
        geo = {"name": s(e.props[1]) if len(e.props) > 1 else "?", "verts": None,
               "bbox": None, "polys": None}
        for ch in elems:
            cid = s(getattr(ch, "id", ""))
            if cid == "Vertices":
                vals = P(ch.props[0])
                n = len(vals)
                xyz = [float(v) for v in vals]
                xs, ys, zs = xyz[0::3], xyz[1::3], xyz[2::3]
                geo["verts"] = n // 3
                geo["bbox"] = {"x": [rnd(min(xs)), rnd(max(xs))],
                               "y": [rnd(min(ys)), rnd(max(ys))],
                               "z": [rnd(min(zs)), rnd(max(zs))]}
            elif cid == "PolygonVertexIndex":
                geo["polys"] = len(P(ch.props[0]))
        R["geoms"].append(geo)
    elif nm == "Pose":
        for ch in elems:
            if s(getattr(ch, "id", "")) != "PoseNode":
                continue
            nn, mat = None, None
            for g in ch.elems or []:
                gid = s(getattr(g, "id", ""))
                if gid == "Node":
                    nn = int(g.props[0])
                elif gid == "Matrix":
                    mat = [rnd(v) for v in P(g.props[0])]
            if mat:
                R["pose"].append({"node": nn, "matrix16": mat})
    elif nm == "Deformer":
        d = {"name": s(e.props[1]) if len(e.props) > 1 else "?",
             "type": s(e.props[2]) if len(e.props) > 2 else "?"}
        if d["type"] == "Cluster":
            for ch in elems:
                cid = s(getattr(ch, "id", ""))
                if cid in ("Transform", "TransformLink"):
                    d[cid] = [rnd(v) for v in P(ch.props[0])]
        R["deformers"].append(d)
    elif nm == "AnimationCurveNode":
        R["counts"]["anim_curve_nodes"] = R["counts"].get("anim_curve_nodes", 0) + 1
    elif nm == "AnimationCurve":
        R["counts"]["anim_curves"] = R["counts"].get("anim_curves", 0) + 1
    elif nm == "AnimationStack":
        R["counts"]["anim_stacks"] = R["counts"].get("anim_stacks", 0) + 1
    elif nm == "AnimationLayer":
        R["counts"]["anim_layers"] = R["counts"].get("anim_layers", 0) + 1
    elif nm == "Skin":
        R["counts"]["skins"] = R["counts"].get("skins", 0) + 1
    elif nm == "Connections":
        for ch in elems:
            if s(getattr(ch, "id", "")) == "C":
                R["connections"].append([P(v) for v in ch.props])
    for ch in elems:
        walk(ch)


walk(root)

# ---- readable summary -------------------------------------------------------
print("FILE %s %d B  FBX version %s" % (PATH, R["size"], ver))
print("GLOBALS: %s" % json.dumps(R["globals"], sort_keys=True))
print("COUNTS: %s" % json.dumps(R["counts"], sort_keys=True))
print()
print("MODELS (%d):" % len(R["models"]))
for m in R["models"]:
    print("  %-22s %-8s %s" % (m["name"], m["type"], json.dumps(m["props"], sort_keys=True)))
print()
print("GEOMETRY (%d):" % len(R["geoms"]))
for g in R["geoms"]:
    print("  %-22s verts=%s polys=%s bbox=%s" % (g["name"], g["verts"], g["polys"],
                                                 json.dumps(g["bbox"])))
print()
print("POSE (%d nodes):" % len(R["pose"]))
for p in R["pose"][:4]:
    m = p["matrix16"]
    print("  node=%s matrix=%s" % (p["node"], [rnd(v, 3) for v in m]))
if R["pose"]:
    print("  basis_max values: %s" % sorted({rnd(max(abs(v) for v in p["matrix16"][:12]), 2)
                                             for p in R["pose"]})[:10])
print()
clusters = [d for d in R["deformers"] if d.get("type") == "Cluster"]
print("DEFORMERS: %d clusters, %d other" % (len(clusters), len(R["deformers"]) - len(clusters)))
for d in clusters[:3]:
    print("  cluster %-20s Transform=%s" % (d["name"], [rnd(v, 3) for v in d.get("Transform", [])]))
    print("  %-28s TransformLink=%s" % ("", [rnd(v, 3) for v in d.get("TransformLink", [])]))
if clusters:
    def basis_max(m16):
        return rnd(max(abs(v) for v in m16[:12]), 3)
    print("  cluster Transform basis_max set: %s" % sorted({basis_max(d.get("Transform", [0] * 16))
                                                             for d in clusters})[:10])
    print("  cluster TransformLink basis_max set: %s" % sorted({basis_max(d.get("TransformLink", [0] * 16))
                                                                 for d in clusters})[:10])

# node id -> model name
id2name = {}
for c in R["connections"]:
    # C: "OO", child_uid, parent_uid, child_name?
    try:
        if s(c[0]) == "OO" and len(c) >= 3:
            id2name.setdefault(int(c[1]), [])
            id2name.setdefault(int(c[2]), [])
    except Exception:  # noqa: BLE001
        pass
# build child->parent from connections
child2parent = {}
for c in R["connections"]:
    try:
        if s(c[0]) == "OO" and len(c) >= 3:
            child2parent[int(c[1])] = int(c[2])
    except Exception:  # noqa: BLE001
        pass

# Models are identified by uid? FBXElem doesn't carry uid directly. Use Model props[0].
model_uid = {}
for m in R["models"]:
    pass
print()
print("Wrote %s" % OUT)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
