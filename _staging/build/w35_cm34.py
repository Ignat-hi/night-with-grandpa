"""W35 cm34/35/36: restore the -90 deg X that the repair stripped from the two top-level
Model nodes, on top of cm33 (which already fixed the units: cm verts, cm joint locals,
all pose/cluster basis at 1.0).

MEASURED (w35_rawmodels.json) - this is the whole remaining defect:

  node        | ORIG                                  | cm33
  GN_Endo     | Lcl Rotation=[-90,0,0]  Scaling=100   | Rotation~0  Scaling=1
  GN_Grandpa  | Lcl Rotation=[-90,0,0]  Scaling=100   | Rotation~0  Scaling=1

The ORIG FBX carries the axis fix AND the unit fix on those two nodes and keeps joint
translations in metres. The repair moved the x100 into the vertex/joint data (correct - it
is why all 25 bones now import at scale 1.0) but also dropped the -90X, which is why cm33's
imported bounds come back Y/Z swapped (SkeletalMesh.cpp:548-571: CalculateExtendedBounds =
GetImportedBounds, i.e. raw, NOT ref-pose-derived).

Variants (scale stays 1, verts stay cm - only the rotation is restored):
  cm34 : -90X on GN_Endo AND GN_Grandpa   (byte-faithful to ORIG)
  cm35 : -90X on GN_Endo only
  cm36 : -90X on GN_Grandpa only

JSON node shape (measured by w35_inspect.py):
  node = [id, props, "<type codes>", [children...]]
  Model props      = [uid, "GN_Endo::Model", "Null"]
  P     = ["P", [key, key, "", "A", v1, v2, v3], "SSSSDDD", []]

Writes <out>/GN_Grandpa_v43_cm3{4,5,6}.json then runs json2fbx on each.
Usage: python w35_cm34.py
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
SRC = os.path.join(OUT_DIR, "GN_Grandpa_v43_cm33.json")
ROT = [-90.0, 0.0, 0.0]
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


def find_objects(tree):
    for n in tree:
        if isinstance(n, list) and n and n[0] == "Objects":
            return n
    return None


def model_label(m):
    props = m[1] if isinstance(m[1], list) else [m[1]]
    for v in props:
        if isinstance(v, str) and v.endswith("::Model"):
            return v
    return None


def p_entries(elem):
    p70 = sub(elem, "Properties70")
    return [] if p70 is None else [
        p for p in kids(p70) if isinstance(p, list) and p and p[0] == "P"]


def p_get(elem, key):
    for p in p_entries(elem):
        if isinstance(p[1], list) and p[1] and p[1][0] == key:
            return p[1][4:]
    return None


def set_p_vector(elem, key, values):
    """Overwrite P entry `key`; raises if absent (a silent no-op would read as a fix)."""
    for p in p_entries(elem):
        if isinstance(p[1], list) and p[1] and p[1][0] == key:
            before = list(p[1][4:])
            for i, v in enumerate(values):
                idx = 4 + i
                if len(p[1]) > idx:
                    p[1][idx] = v
                else:
                    p[1].append(v)
            return before, list(p[1][4:])
    raise RuntimeError("key %r not found; have %s" % (
        key, [p[1][0] for p in p_entries(elem)]))


def find_model(objs, want):
    for m in kids(objs):
        if isinstance(m, list) and m and m[0] == "Model" and model_label(m) == want:
            return m
    return None


with open(SRC, encoding="utf-8") as fh:
    base = json.load(fh)
print("source: %s (%d bytes)" % (os.path.basename(SRC), os.path.getsize(SRC)))

objs0 = find_objects(base)
mods0 = [c for c in kids(objs0) if isinstance(c, list) and c and c[0] == "Model"]
print("Model nodes: %d -> %s" % (len(mods0), [model_label(m) for m in mods0]))
for want in ("GN_Endo::Model", "GN_Grandpa::Model"):
    m = find_model(objs0, want)
    print("  BEFORE %-18s rot=%s scale=%s" % (want, p_get(m, "Lcl Rotation"),
                                              p_get(m, "Lcl Scaling")))

PLAN = [
    ("cm34", ["GN_Endo::Model", "GN_Grandpa::Model"], "-90X on BOTH top-level nodes"),
    ("cm35", ["GN_Endo::Model"], "-90X on GN_Endo only"),
    ("cm36", ["GN_Grandpa::Model"], "-90X on GN_Grandpa only"),
]

for name, targets, desc in PLAN:
    tree = json.loads(json.dumps(base))
    objs = find_objects(tree)
    print("\n=== %s  (%s)" % (name, desc))
    for want in targets:
        m = find_model(objs, want)
        if m is None:
            raise RuntimeError("%s: model %r not found" % (name, want))
        before, after = set_p_vector(m, "Lcl Rotation", ROT)
        print("   %-18s rot %s -> %s   scale kept %s" % (
            want, before, after, p_get(m, "Lcl Scaling")))
    path = os.path.join(OUT_DIR, "GN_Grandpa_v43_%s.json" % name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(tree, fh)
    json2fbx(path)
    fbx = os.path.splitext(path)[0] + ".fbx"
    print("   wrote %s (%d B) -> %s (%d B)" % (
        os.path.basename(path), os.path.getsize(path), os.path.basename(fbx),
        os.path.getsize(fbx) if os.path.exists(fbx) else -1))

print("\nDONE")
