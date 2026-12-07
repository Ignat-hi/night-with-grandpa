"""W35 raw Model-node scan: why does ORIG import unrotated while cm33 imports rotated?

Dumps each Model node's transform properties (Lcl Translation / Lcl Rotation / Lcl Scaling /
Geometric*) plus the Pose-node T translations, straight from the FBX binary.

ORIG: verts in METRES, pose/cluster basis 100  -> UE imported bounds = verts x100, NO axis swap
CM33: verts in CM,     pose/cluster basis 1.0  -> UE imported bounds = verts with Y<->Z swap
Same GlobalSettings, same Z-up vert layout in both.
"""
import importlib.util
import json
import os
import re
import sys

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


def s(v):
    return v.decode("ascii", "replace") if isinstance(v, bytes) else v


def r(x):
    try:
        return round(float(x), 6)
    except Exception:  # noqa: BLE001
        return x


VECKEYS = ("Lcl Translation", "Lcl Rotation", "Lcl Scaling", "GeometricTranslation",
           "GeometricRotation", "GeometricScaling", "PreRotation", "PostRotation",
           "RotationOffset", "RotationPivot", "ScalingPivot", "ScalingOffset", "InheritType")


def props70(elem):
    out = {}
    for ch in elem.elems or []:
        if s(getattr(ch, "id", "")) == "Properties70":
            for p in ch.elems or []:
                if s(getattr(p, "id", "")) != "P":
                    continue
                key = s(p.props[0])
                if key in VECKEYS:
                    out[key] = [r(v) for v in p.props[4:]]
                elif key in ("DefaultAttributeIndex", "Visibility", "Size", "Shape"):
                    out[key] = [r(v) for v in p.props[4:]]
    return out


def scan(path):
    root, ver = parse(path, use_namedtuple=True)
    res = {"version": ver, "size": os.path.getsize(path), "models": [], "pose": [],
           "global_settings": {}}

    def walk(e):
        nm = s(getattr(e, "id", ""))
        if nm == "GlobalSettings":
            for ch in e.elems or []:
                if s(getattr(ch, "id", "")) == "Properties70":
                    for p in ch.elems or []:
                        if s(getattr(p, "id", "")) == "P":
                            k = s(p.props[0])
                            if k in ("UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign",
                                     "CoordAxis", "CoordAxisSign", "UnitScaleFactor",
                                     "OriginalUnitScaleFactor", "OriginalUpAxis",
                                     "OriginalUpAxisSign"):
                                res["global_settings"][k] = r(p.props[4])
        elif nm == "Model":
            name = s(e.props[1]) if len(e.props) > 1 else "?"
            typ = s(e.props[2]) if len(e.props) > 2 else "?"
            res["models"].append({"name": name, "type": typ, "props": props70(e)})
        elif nm == "Pose":
            for ch in e.elems or []:
                if s(getattr(ch, "id", "")) != "PoseNode":
                    continue
                nn, mat = None, None
                for g in ch.elems or []:
                    gid = s(getattr(g, "id", ""))
                    if gid == "Node":
                        nn = s(g.props[0])
                    elif gid == "Matrix":
                        mat = [round(float(x), 6) for x in (g.props[0] if g.props else [])]
                if mat:
                    res["pose"].append({"node": nn, "basis_max": round(max(abs(v) for v in mat[:9]), 6),
                                        "trans": mat[9:12]})
        for ch in getattr(e, "elems", []) or []:
            walk(ch)

    walk(root)
    return res


FILES = [("ORIG", r"E:\GNight\Art\GN_Grandpa_v43.fbx"),
         ("CM33", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm33.fbx"),
         ("CM34", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm34.fbx"),
         ("CM35", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm35.fbx"),
         ("CM36", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm36.fbx")]
res = {}
for tag, p in FILES:
    r0 = scan(p)
    res[tag] = r0
    print("=== %s (%s B)" % (tag, r0["size"]))
    print("   globals: %s" % json.dumps(r0["global_settings"], sort_keys=True))
    for m in r0["models"]:
        if m["type"] != "Mesh" and not m["props"]:
            continue
        print("   %-28s %-6s %s" % (m["name"], m["type"], json.dumps(m["props"], sort_keys=True)))
    print("   pose[0]: %s" % (json.dumps(r0["pose"][:3]) if r0["pose"] else "none"))

with open(r"E:\GNight\_staging\w35_rawmodels.json", "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
print("\nwrote E:\\GNight\\_staging\\w35_rawmodels.json")
