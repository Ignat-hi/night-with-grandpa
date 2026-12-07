"""W35 raw FBX scan - what did json2fbx change vs the original?

Reads the FBX binary directly with Blender's parse_fbx (loaded through a shim for its
`from . import encode_bin`), and prints, per file:
  * GlobalSettings axis + unit properties
  * the raw Geometry Vertices min/max per axis  (this is the importer-independent answer
    to "are the verts Z-up or Y-up?")
  * the Pose node list with the basis scale of each T matrix
  * the Skin Cluster list with the basis scale of each TransformLink

Run with system python; no editor.
"""
import importlib.util
import json
import os
import sys

ADDON = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core\io_scene_fbx"
sys.path.insert(0, ADDON)

import re


def load_addon_module(name):
    """Load an io_scene_fbx module with its `from . import X` imports flattened."""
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
parse_fbx = load_addon_module("parse_fbx")["parse"]


def as_str(v):
    if isinstance(v, bytes):
        return v.decode("ascii", "replace")
    return v


def basis_scale(props):
    """max |basis element| of a row-major 3x4 matrix property array."""
    if len(props) < 12:
        return None
    m = props[:12]
    # 3x3 basis = rows -> indices 0..8
    return round(max(abs(x) for x in m[:9]), 6)


def scan(path):
    root, ver = parse_fbx(path, use_namedtuple=True)
    out = {"version": ver, "size": os.path.getsize(path), "globals": {}, "geom": {},
           "pose_basis": [], "cluster_basis": [], "models": 0, "pose_nodes": 0,
           "clusters": 0}

    def walk(e, depth=0):
        nm = as_str(getattr(e, "id", ""))
        if nm == "GlobalSettings":
            for ch in e.elems:
                cn = as_str(getattr(ch, "id", ""))
                if cn == "Properties70":
                    for p in ch.elems:
                        if as_str(getattr(p, "id", "")) == "P":
                            key = as_str(p.props[0])
                            if key in ("UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign",
                                       "CoordAxis", "CoordAxisSign", "OriginalUpAxis",
                                       "UnitScaleFactor", "OriginalUnitScaleFactor",
                                       "OriginalUpAxisSign"):
                                out["globals"][key] = p.props[4] if len(p.props) > 4 else None
        elif nm == "Geometry":
            for ch in e.elems:
                if as_str(getattr(ch, "id", "")) == "Vertices":
                    v = ch.props[0]
                    out["geom"] = {
                        "n": len(v) // 3,
                        "x": [round(min(v[0::3]), 3), round(max(v[0::3]), 3)],
                        "y": [round(min(v[1::3]), 3), round(max(v[1::3]), 3)],
                        "z": [round(min(v[2::3]), 3), round(max(v[2::3]), 3)],
                    }
        elif nm == "Model":
            out["models"] += 1
        elif nm == "Pose":
            out["pose_nodes"] += 1
            for ch in e.elems:
                if as_str(getattr(ch, "id", "")) == "PoseNode":
                    for g in ch.elems:
                        if as_str(getattr(g, "id", "")) == "Matrix":
                            out["pose_basis"].append(basis_scale(g.props[0]))
        elif nm == "Deformer":
            for ch in e.elems:
                if as_str(getattr(ch, "id", "")) == "TransformLink":
                    out["clusters"] += 1
                    out["cluster_basis"].append(basis_scale(ch.props[0]))
        for ch in getattr(e, "elems", []) or []:
            walk(ch, depth + 1)

    walk(root)
    for k in ("pose_basis", "cluster_basis"):
        vals = [v for v in out[k] if v is not None]
        out[k + "_distinct"] = sorted(set(vals))[:8]
        out[k + "_n"] = len(vals)
    return out


FILES = [
    ("ORIG", r"E:\GNight\Art\GN_Grandpa_v43.fbx"),
    ("CM28", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx"),
    ("CM29", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm29.fbx"),
    ("CM33", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.fbx"),
]
res = {}
for tag, p in FILES:
    try:
        res[tag] = scan(p)
        r = res[tag]
        print("=== %s  (%s B, v%d)" % (tag, r["size"], r["version"]))
        print("   globals: %s" % json.dumps(r["globals"], sort_keys=True))
        print("   geom   : %s" % json.dumps(r["geom"]))
        print("   models=%d pose_nodes=%d clusters=%d" % (r["models"], r["pose_nodes"], r["clusters"]))
        print("   pose basis distinct=%s (n=%d)" % (r["pose_basis_distinct"], r["pose_basis_n"]))
        print("   clus basis distinct=%s (n=%d)" % (r["cluster_basis_distinct"], r["cluster_basis_n"]))
    except Exception as exc:  # noqa: BLE001
        print("=== %s FAILED %s: %s" % (tag, type(exc).__name__, exc))
        res[tag] = {"error": "%s: %s" % (type(exc).__name__, exc)}

with open(r"E:\GNight\_staging\w35_rawscan.json", "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
print("\nwrote E:\\GNight\\_staging\\w35_rawscan.json")

