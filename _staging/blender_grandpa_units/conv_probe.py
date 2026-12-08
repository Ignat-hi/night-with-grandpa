"""Determine the exact matrix convention the FBX file uses, by brute force
against the file's own Pose (bind) matrices.

Tries: storage order, euler order, angle sign, local matrix order, chain order.
Prints the top candidates by mean |chain - Pose| over the 24 bones.
"""
import array
import io
import itertools
import math
import os
import re
import sys

import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ADDON = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core\io_scene_fbx"
sys.path.insert(0, ADDON)


import types


def load(name):
    if isinstance(sys.modules.get(name), types.ModuleType):
        return sys.modules[name].__dict__
    path = os.path.join(ADDON, name + ".py")
    src = open(path, encoding="utf-8").read()
    src = re.sub(r"from \.(\w+) import", r"from \1 import", src)
    src = re.sub(r"from \. import (\w+)", r"import \1", src)
    mod = types.ModuleType(name)
    mod.__file__ = path
    sys.modules[name] = mod
    exec(compile(src, name + ".py", "exec"), mod.__dict__)
    return mod.__dict__


for d in ("encode_bin", "data_types", "fbx_utils_threading"):
    load(d)
parse = load("parse_fbx")["parse"]

PATH = r"E:\GNight\Art\GN_Grandpa_v43.fbx"


def s(v):
    return v.decode("ascii", "replace") if isinstance(v, bytes) else v


def props70(e):
    out = {}
    for ch in e.elems or []:
        if s(getattr(ch, "id", "")) == "Properties70":
            for p in ch.elems or []:
                if s(getattr(p, "id", "")) == "P":
                    out[s(p.props[0])] = [v for v in p.props[4:]]
    return out


def P(v):
    return list(v) if isinstance(v, array.array) else v


root, ver = parse(PATH, use_namedtuple=True)

models = {}
for node in root.elems:
    if s(node.id) != "Objects":
        continue
    for e in node.elems:
        if s(e.id) == "Model":
            models[int(e.props[0])] = {"name": s(e.props[1]), "type": s(e.props[2]),
                                       "props": props70(e)}
parents = {}
poses = {}
for node in root.elems:
    if s(node.id) == "Connections":
        for c in node.elems:
            if s(c.id) == "C" and s(c.props[0]) == "OO":
                a, b = int(c.props[1]), int(c.props[2])
                if a in models and b in models:   # Model->Model only; a later OO to a
                    parents[a] = b                 # non-model must not overwrite the parent
    if s(node.id) == "Objects":
        for e in node.elems:
            if s(e.id) == "Pose":
                for ch in e.elems:
                    if s(ch.id) != "PoseNode":
                        continue
                    uid, m = None, None
                    for g in ch.elems:
                        if s(g.id) == "Node":
                            uid = int(g.props[0])
                        elif s(g.id) == "Matrix":
                            m = [float(v) for v in g.props[0]]
                    if uid is not None and m is not None:
                        poses[uid] = m

bones = [u for u, m in models.items() if m["type"] == "LimbNode"]


def R(axis, deg, sign):
    r = math.radians(deg * sign)
    c, sn = math.cos(r), math.sin(r)
    m = np.eye(4)
    if axis == 0:
        m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, sn, -sn, c
    elif axis == 1:
        m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, -sn, sn, c
    else:
        m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, sn, -sn, c
    return m


def euler(e, order, sign):
    ms = [R(0, e[0], sign), R(1, e[1], sign), R(2, e[2], sign)]
    if order == "xyz":
        return ms[0] @ ms[1] @ ms[2]
    return ms[2] @ ms[1] @ ms[0]


def local(m, order, sign, comp):
    p = m["props"]
    sc = [float(v) for v in p.get("Lcl Scaling", [1, 1, 1])[:3]]
    ro = [float(v) for v in p.get("Lcl Rotation", [0, 0, 0])[:3]]
    tr = [float(v) for v in p.get("Lcl Translation", [0, 0, 0])[:3]]
    S = np.eye(4)
    S[0, 0], S[1, 1], S[2, 2] = sc
    T = np.eye(4)
    T[3, :3] = tr
    Rm = euler(ro, order, sign)
    return (S @ Rm @ T) if comp == "SRT" else (T @ Rm @ S)


def np_pose(m16, storage):
    M = np.array(m16, dtype=float).reshape(4, 4)
    return M if storage == "row" else M.T


results = []
for storage, order, sign, comp, chain in itertools.product(
        ("row", "col"), ("xyz", "zyx"), (1, -1), ("SRT", "TRS"), ("localparent", "parentlocal")):
    glob = {}

    def build(uid):
        if uid in glob:
            return glob[uid]
        L = local(models[uid], order, sign, comp)
        if storage == "col":
            L = L.T
        par = parents.get(uid)
        if chain == "localparent":
            glob[uid] = L @ build(par) if par in models else L
        else:
            glob[uid] = build(par) @ L if par in models else L
        return glob[uid]

    errs = []
    for uid in bones:
        if uid not in poses:
            continue
        g = build(uid)
        errs.append(float(np.max(np.abs(g - np_pose(poses[uid], storage)))))
    results.append((float(np.mean(errs)), storage, order, sign, comp, chain, float(np.max(errs))))

results.sort()
for mean, storage, order, sign, comp, chain, mx in results[:8]:
    print("mean=%.6g max=%.6g storage=%s order=%s sign=%+d comp=%s chain=%s"
          % (mean, mx, storage, order, sign, comp, chain))
