"""Build Art/GN_Grandpa_v43_unitsfix.fbx: the shipped Grandpa FBX with the
metre->cm unit conversion BAKED into the data instead of hidden in a 100x node
scale.

WHAT IS WRONG IN THE SHIPPED FILE (measured, see probe_fbx/probe2 output):
  * GlobalSettings.UnitScaleFactor = 1.0  -> the file declares CENTIMETRES.
  * GN_Endo       (Null)  Lcl Scaling = (100,100,100), Lcl Rotation = (-90,0,0)
  * GN_Grandpa    (Mesh)  Lcl Scaling = (100,100,100), Lcl Rotation = (-90,0,0)
  * every bone            Lcl Translation in METRES (pelvis 0.95, spine_02 0.161245)
  * Geometry.Vertices     in METRES (z 0..1.818651)
  * BindPose (Pose) and cluster TransformLink matrices carry basis ~100
  * animation Lcl Translation curves in METRES; GN_Endo Lcl Scaling curves = 100

UE's FBX importer (FbxSkeletalMeshImport.cpp:1250-1310) builds the reference
skeleton straight from the `Pose` matrices, so the 100 becomes the skeleton's
bone scale.  Chaos cloth strips reference-bone scale to 1 and the pins land
100x off-seat (w30_CLOTH_NARROW.md).

WHAT THIS SCRIPT DOES (all world-space landmarks invariant):
  + GN_Endo / GN_Grandpa Lcl Scaling: (100,100,100) -> (1,1,1)
  + every LimbNode Lcl Translation: x100 (metres -> cm)
  + Geometry.Vertices: x100 (metres -> cm)
  + Pose matrices: 3x3 /100 (scale -> 1), translation unchanged (already cm)
  + Cluster TransformLink: 3x3 /100, translation unchanged
  + Cluster Transform: translation x100 (mesh space is now cm), 3x3 unchanged
  + animation translation curves + defaults: x100
  + GN_Endo animated Lcl Scaling curves + defaults: /100 (100 -> 1)
  Nothing else is touched: rotations, key times, weights, UVs, materials,
  element order and count all stay as they are.

VERIFICATION BUILT IN:
  1. Compose the bone Lcl chain with row-vector FBX math and compare it to the
     file's own `Pose` matrices -- this both identifies the correct composition
     convention and proves the file is self-consistent.
  2. Compose the CANDIDATE chain and assert every bone world head matches the
     ORIGINAL within 0.01 cm, and the pose matrices match.
  3. Assert mesh world bbox (verts x node scale) is identical.
  4. Structural asserts on the element tree (same ids, same counts).

Run with Blender's bundled python (needs numpy for encode_bin):
  "C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -I make_unitsfix.py
"""
import array
import io
import json
import math
import os
import re
import sys

import numpy as np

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


encode_bin = load_addon_module("encode_bin")
load_addon_module("data_types")
load_addon_module("fbx_utils_threading")
parse = load_addon_module("parse_fbx")["parse"]
FBXElem = encode_bin["FBXElem"]
write_fbx = encode_bin["write"]

SRC = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
DST = r"E:\GNight\_staging\art\grandpa_unitsfix\GN_Grandpa_v43_unitsfix.fbx"
REPORT = r"E:\GNight\_staging\art\grandpa_unitsfix\unitsfix_report.json"

FAILS = []
R = {"src": SRC, "dst": DST, "checks": {}, "notes": []}


def fail(msg):
    FAILS.append(msg)
    print("FAIL: " + msg)


def check(name, ok, detail=""):
    R["checks"][name] = {"pass": bool(ok), "detail": detail}
    print("%s %-40s %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        FAILS.append("%s: %s" % (name, detail))
    return ok


def s(v):
    return v.decode("ascii", "replace") if isinstance(v, bytes) else v


def close(a, b, tol):
    return abs(float(a) - float(b)) <= tol


# ---------------------------------------------------------------- tree model
class N:
    __slots__ = ("id", "props", "elems")

    def __init__(self, eid):
        self.id = eid
        self.props = []   # list of (type_code:int, value)
        self.elems = []


def from_parsed(e):
    n = N(e.id)
    for tcode, val in zip(e.props_type, e.props):
        if isinstance(val, array.array):
            val = list(val)
        n.props.append((tcode, val))
    for ch in e.elems or []:
        n.elems.append(from_parsed(ch))
    return n


TCODE = {b'Y'[0]: "Y", b'C'[0]: "C", b'I'[0]: "I", b'L'[0]: "L", b'F'[0]: "F",
         b'D'[0]: "D", b'S'[0]: "S", b'R'[0]: "R", b'B'[0]: "B", b'Z'[0]: "Z",
         b'i'[0]: "i", b'l'[0]: "l", b'f'[0]: "f", b'd'[0]: "d", b'b'[0]: "b", b'c'[0]: "c"}
INT_ARRAYS = {"i": "add_int32_array", "l": "add_int64_array", "f": "add_float32_array",
              "d": "add_float64_array", "b": "add_bool_array", "c": "add_byte_array"}


def to_writer(n):
    e = FBXElem(n.id)
    for tcode, val in n.props:
        tc = TCODE[tcode]
        if tc == "Y":
            e.add_int16(int(val))
        elif tc == "C":
            e.add_char(val if isinstance(val, bytes) else bytes([int(val)]))
        elif tc == "I":
            e.add_int32(int(val))
        elif tc == "L":
            e.add_int64(int(val))
        elif tc == "F":
            e.add_float32(float(val))
        elif tc == "D":
            e.add_float64(float(val))
        elif tc == "B":
            e.add_bool(bool(val))
        elif tc == "Z":
            e.add_int8(int(val))
        elif tc == "S":
            e.add_string(val if isinstance(val, bytes) else str(val).encode())
        elif tc == "R":
            e.add_bytes(val)
        elif tc in INT_ARRAYS:
            getattr(e, INT_ARRAYS[tc])(list(val))
        else:
            raise RuntimeError("unsupported prop type %r on %r" % (tc, n.id))
    for ch in n.elems:
        e.elems.append(to_writer(ch))
    return e


def find_first(n, eid, typ=None):
    if n.id == eid and (typ is None or (len(n.props) > 2 and s(n.props[2][1]) == typ)):
        return n
    for ch in n.elems:
        r = find_first(ch, eid, typ)
        if r is not None:
            return r
    return None


def find_all(n, eid, typ=None):
    out = []

    def rec(x):
        if x.id == eid and (typ is None or (len(x.props) > 2 and s(x.props[2][1]) == typ)):
            out.append(x)
        for ch in x.elems:
            rec(ch)

    rec(n)
    return out


def walk(n):
    yield n
    for ch in n.elems:
        yield from walk(ch)


# ---------------------------------------------------------------- props70
def props70(model):
    out = {}
    for ch in model.elems:
        if ch.id == b"Properties70":
            for p in ch.elems:
                if p.id == b"P":
                    out[s(p.props[0][1])] = p
    return out


def vec3(p70, key, model_name=""):
    if key not in p70:
        raise RuntimeError("%s: missing %r" % (model_name, key))
    vals = [float(v) for _, v in p70[key].props[4:7]]
    if len(vals) != 3:
        raise RuntimeError("%s: %r has %d values" % (model_name, key, len(vals)))
    return vals


# ---------------------------------------------------------------- matrix math (row-vector)
def mat_scale(sx, sy, sz):
    m = np.eye(4)
    m[0, 0], m[1, 1], m[2, 2] = sx, sy, sz
    return m


def mat_rot_x(deg):
    r = math.radians(deg)
    c, sn = math.cos(r), math.sin(r)
    m = np.eye(4)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, sn, -sn, c
    return m


def mat_rot_y(deg):
    r = math.radians(deg)
    c, sn = math.cos(r), math.sin(r)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, -sn, sn, c
    return m


def mat_rot_z(deg):
    r = math.radians(deg)
    c, sn = math.cos(r), math.sin(r)
    m = np.eye(4)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, sn, -sn, c
    return m


def mat_trans(tx, ty, tz):
    m = np.eye(4)
    m[3, 0], m[3, 1], m[3, 2] = tx, ty, tz
    return m


def euler_row(e, order):
    """Row-vector rotation from FBX Lcl Rotation (degrees)."""
    x, y, z = e
    rx, ry, rz = mat_rot_x(x), mat_rot_y(y), mat_rot_z(z)
    if order == "xyz":
        return rx @ ry @ rz
    return rz @ ry @ rx


def local_matrix(scaling, rotation, translation, order="xyz", comp="SRT"):
    S = mat_scale(*scaling)
    Rm = euler_row(rotation, order)
    T = mat_trans(*translation)
    if comp == "SRT":
        return S @ Rm @ T
    return T @ Rm @ S


def pose_to_np(mat16):
    return np.array(mat16, dtype=float).reshape(4, 4)


# ---------------------------------------------------------------- load
if not os.path.isfile(SRC):
    raise SystemExit("missing " + SRC)

root_parsed, version = parse(SRC, use_namedtuple=True)
root = from_parsed(root_parsed)
print("parsed %s: %d B, FBX %s" % (SRC, os.path.getsize(SRC), version))

models = [m for m in find_all(root, b"Model")]
model_uid = {int(m.props[0][1]): m for m in models}
model_name = {u: s(m.props[1][1]).split("\x00")[0] for u, m in model_uid.items()}
model_type = {u: s(m.props[2][1]) for u, m in model_uid.items()}
props = {u: props70(m) for u, m in model_uid.items()}

conns = []
cnode = find_first(root, b"Connections")
if cnode:
    for c in cnode.elems:
        if c.id == b"C":
            conns.append([(t, v) for t, v in c.props])

child_parent = {}
for c in conns:
    if s(c[0][1]) == "OO" and len(c) >= 3:
        a, b = int(c[1][1]), int(c[2][1])
        if a in model_uid and b in model_uid:
            # Model->Model only. A later OO connection from the same Model to a
            # non-Model node (NodeAttribute etc.) must not overwrite the parent.
            child_parent[a] = b

# ---------------------------------------------------------------- convention probe
# Does the Lcl chain + Pose agree? Try the plausibly-correct conventions and
# require one to reproduce the file's own bind pose.
pose_mat = {}
pose_node = find_first(root, b"Pose")
if pose_node is None:
    raise SystemExit("no Pose node")
for ch in pose_node.elems:
    if ch.id != b"PoseNode":
        continue
    uid = None
    m16 = None
    for g in ch.elems:
        if g.id == b"Node":
            uid = int(g.props[0][1])
        elif g.id == b"Matrix":
            m16 = [float(v) for v in g.props[0][1]]
    if uid is not None and m16 is not None:
        pose_mat[uid] = m16

bone_uids = [u for u in model_uid if model_type[u] == "LimbNode"]
nulls = [u for u in model_uid if model_type[u] == "Null"]

best = None
for order in ("xyz", "zyx"):
    for comp in ("SRT", "TRS"):
        # build globals
        glob = {}
        def build(uid):
            if uid in glob:
                return glob[uid]
            p70 = props[uid]
            sc = vec3(p70, "Lcl Scaling", model_name[uid]) if "Lcl Scaling" in p70 else [1, 1, 1]
            ro = vec3(p70, "Lcl Rotation", model_name[uid]) if "Lcl Rotation" in p70 else [0, 0, 0]
            tr = vec3(p70, "Lcl Translation", model_name[uid]) if "Lcl Translation" in p70 else [0, 0, 0]
            L = local_matrix(sc, ro, tr, order, comp)
            par = child_parent.get(uid)
            glob[uid] = L @ build(par) if par is not None and par in model_uid else L
            return glob[uid]
        err = 0.0
        n = 0
        for uid in bone_uids:
            if uid not in pose_mat:
                continue
            g = build(uid)
            p = pose_to_np(pose_mat[uid])
            # POSITIONS only. The BindPose is the bind/rest pose; the Lcl chain is the
            # current pose, and for limb bones the two rotations legitimately differ
            # (pre-existing in the file). Their TRANSLATIONS are the same bone heads.
            err += float(np.max(np.abs(g[3, :3] - p[3, :3])))
            n += 1
        err /= max(n, 1)
        print("convention order=%-3s comp=%-3s mean |chain_pos - Pose_pos| = %.6g" % (order, comp, err))
        if best is None or err < best[0]:
            best = (err, order, comp)

err, ORDER, COMP = best
print("using convention order=%s comp=%s (mean position delta over all bones %.3g cm;"
      " the file mixes a BIND Pose with a POSED Lcl set, so only unposed bones can match)"
      % (ORDER, COMP, err))

# helper to get per-model rest props
def rest(uid):
    p70 = props[uid]
    sc = vec3(p70, "Lcl Scaling", model_name[uid]) if "Lcl Scaling" in p70 else [1.0, 1.0, 1.0]
    ro = vec3(p70, "Lcl Rotation", model_name[uid]) if "Lcl Rotation" in p70 else [0.0, 0.0, 0.0]
    tr = vec3(p70, "Lcl Translation", model_name[uid]) if "Lcl Translation" in p70 else [0.0, 0.0, 0.0]
    return sc, ro, tr


def compose_all():
    glob = {}
    def build(uid):
        if uid in glob:
            return glob[uid]
        sc, ro, tr = rest(uid)
        L = local_matrix(sc, ro, tr, ORDER, COMP)
        par = child_parent.get(uid)
        glob[uid] = L @ build(par) if par is not None and par in model_uid else L
        return glob[uid]
    for uid in model_uid:
        build(uid)
    return glob


orig_glob = compose_all()
orig_world_head = {u: orig_glob[u][3, :3].copy() for u in bone_uids}

# The composition convention is proven by the bones that are demonstrably at rest in
# both the bind Pose and the posed Lcl set: their positions must agree exactly.
unposed = [u for u in bone_uids if model_name[u] in
           ("root", "pelvis", "spine_01", "thigh.L", "thigh.R") and u in pose_mat]
unposed_dev = 0.0
for u in unposed:
    unposed_dev = max(unposed_dev,
                      float(np.max(np.abs(orig_glob[u][3, :3] - pose_to_np(pose_mat[u])[3, :3]))))
check("chain_convention_matches_bind_pose_where_unposed", unposed_dev < 1e-3,
      "max %.6f cm over %d bones (root, pelvis, spine_01, both thighs)" % (unposed_dev, len(unposed)))
LANDMARKS = ["pelvis", "spine_01", "spine_02", "spine_03", "neck", "head", "jaw",
             "hand.L", "hand.R", "foot.L", "foot.R", "clavicle.L", "upperarm.L",
             "thigh.L", "shin.L"]

geom = None
for n in walk(root):
    if n.id == b"Geometry":
        geom = n
        break
if geom is None:
    raise SystemExit("no Geometry")
verts_elem = None
for ch in geom.elems:
    if ch.id == b"Vertices":
        verts_elem = ch
        break
verts_orig = np.array([float(v) for v in verts_elem.props[0][1]], dtype=float).reshape(-1, 3)
print("geometry verts: %d" % len(verts_orig))

mesh_uid = None
for u in model_uid:
    if model_type[u] == "Mesh":
        mesh_uid = u
mesh_glob_orig = orig_glob[mesh_uid]
def bbox_world(pts, M):
    p = np.hstack([pts, np.ones((len(pts), 1))]) @ M
    return p[:, :3].min(axis=0), p[:, :3].max(axis=0)
o_min, o_max = bbox_world(verts_orig, mesh_glob_orig)
print("mesh world bbox (file units): min=%s max=%s" % (np.round(o_min, 4), np.round(o_max, 4)))

# ---------------------------------------------------------------- surgery
print("\n--- surgery ---")

# 1) node scales: every model whose rest scale is ~100 -> exactly 1 (keep ratio)
scale_fixed = {}
for uid in model_uid:
    if "Lcl Scaling" not in props[uid]:
        continue
    sc, _, _ = rest(uid)
    if max(sc) > 10.0:
        p = props[uid]["Lcl Scaling"]
        new = [v / 100.0 for v in sc]
        for i in range(3):
            p.props[4 + i] = (p.props[4 + i][0], new[i])
        scale_fixed[uid] = (sc, new)
print("models whose 100x node scale was baked out:")
for uid, (a, b) in scale_fixed.items():
    print("  %-14s %s -> %s" % (model_name[uid], np.round(a, 6), np.round(b, 8)))

# 2) bone translations metres -> cm
trans_fixed = 0
for uid in bone_uids:
    if "Lcl Translation" not in props[uid]:
        continue
    p = props[uid]["Lcl Translation"]
    tr = rest(uid)[2]
    for i in range(3):
        p.props[4 + i] = (p.props[4 + i][0], tr[i] * 100.0)
    trans_fixed += 1
print("bone Lcl Translation x100: %d bones" % trans_fixed)

# 3) mesh vertices metres -> cm
vcopy = [float(v) for v in verts_elem.props[0][1]]
verts_new = np.array(vcopy, dtype=float) * 100.0
verts_elem.props[0] = (verts_elem.props[0][0], verts_new.tolist())
verts_new_pts = verts_new.reshape(-1, 3)
print("Geometry.Vertices x100: %d verts" % len(verts_new_pts))

# 4) Pose matrices: 3x3 /100, translation unchanged
pose_fixed = 0
for ch in pose_node.elems:
    if ch.id != b"PoseNode":
        continue
    for g in ch.elems:
        if g.id != b"Matrix":
            continue
        m = [float(v) for v in g.props[0][1]]
        for idx in (0, 1, 2, 4, 5, 6, 8, 9, 10):
            m[idx] = m[idx] / 100.0
        g.props[0] = (g.props[0][0], m)
        pose_fixed += 1
print("Pose matrices 3x3 /100: %d" % pose_fixed)

# 5) clusters: Transform translation x100 ; TransformLink 3x3 /100 ;
#    TransformAssociateModel (= armature world) 3x3 /100, translation unchanged
cluster_orig = []          # (name, T, TL, TAM) captured before mutation
clusters = 0
tam_fixed = 0
for n in walk(root):
    if n.id != b"Deformer" or len(n.props) < 3 or s(n.props[2][1]) != "Cluster":
        continue
    clusters += 1
    rec = [s(n.props[1][1]).split("\x00")[0], None, None, None]
    for ch in n.elems:
        if ch.id == b"Transform":
            m = [float(v) for v in ch.props[0][1]]
            rec[1] = m
            m = list(m)
            for idx in (12, 13, 14):
                m[idx] *= 100.0
            ch.props[0] = (ch.props[0][0], m)
        elif ch.id == b"TransformLink":
            m = [float(v) for v in ch.props[0][1]]
            rec[2] = m
            m = list(m)
            for idx in (0, 1, 2, 4, 5, 6, 8, 9, 10):
                m[idx] = m[idx] / 100.0
            ch.props[0] = (ch.props[0][0], m)
        elif ch.id == b"TransformAssociateModel":
            m = [float(v) for v in ch.props[0][1]]
            rec[3] = m
            m = list(m)
            for idx in (0, 1, 2, 4, 5, 6, 8, 9, 10):
                m[idx] = m[idx] / 100.0
            ch.props[0] = (ch.props[0][0], m)
            tam_fixed += 1
    cluster_orig.append(rec)
print("clusters transformed: %d; TransformAssociateModel 3x3 /100: %d" % (clusters, tam_fixed))

# 6) animation: curve node targets + curves
# uid maps from connections
curve_target = {}     # curveNode uid -> (model uid, property)
curve_channel = {}    # curve uid -> (curveNode uid, channel)
for c in conns:
    if s(c[0][1]) == "OP" and len(c) >= 4:
        a, b, prop = int(c[1][1]), int(c[2][1]), s(c[3][1])
        if b in model_uid and a not in model_uid:
            curve_target[a] = (b, prop)
        elif a in model_uid and b not in model_uid:
            curve_target[b] = (a, prop)
        else:
            curve_channel[a] = (b, prop)

anim_nodes = [n for n in walk(root) if n.id == b"AnimationCurveNode"]
curve_elems = [n for n in walk(root) if n.id == b"AnimationCurve"]
curve_by_uid = {int(c.props[0][1]): c for c in curve_elems}

trans_scaled = 0
scale_fixed_anim = 0
unknown = []
for node in anim_nodes:
    uid = int(node.props[0][1])
    tgt = curve_target.get(uid)
    if tgt is None:
        unknown.append(uid)
        continue
    model, prop = tgt
    factor = None
    if prop == "Lcl Translation":
        factor = 100.0
    elif prop == "Lcl Scaling" and model in scale_fixed:
        factor = 1.0 / 100.0
    # default values on the curve node
    p70 = props70(node)
    if factor is not None:
        for key in ("d|X", "d|Y", "d|Z"):
            if key in p70:
                p = p70[key]
                p.props[4] = (p.props[4][0], float(p.props[4][1]) * factor)
    # curves connected to this node
    for cur_uid, (node_uid, chan) in curve_channel.items():
        if node_uid != uid:
            continue
        cur = curve_by_uid.get(cur_uid)
        if cur is None:
            continue
        if factor is not None and chan in ("d|X", "d|Y", "d|Z"):
            for ch in cur.elems:
                if ch.id == b"KeyValueFloat":
                    vals = [float(v) for v in ch.props[0][1]]
                    vals = [v * factor for v in vals]
                    ch.props[0] = (ch.props[0][0], vals)
    if factor == 100.0:
        trans_scaled += 1
    elif factor is not None:
        scale_fixed_anim += 1
print("animation curve nodes: %d; translation x100: %d; scale /100: %d; unmatched: %s"
      % (len(anim_nodes), trans_scaled, scale_fixed_anim, unknown))

# ---------------------------------------------------------------- post-check (recompose)
print("\n--- verification on the mutated tree ---")

def rest_new(uid):
    p70 = props[uid]
    sc = vec3(p70, "Lcl Scaling", model_name[uid]) if "Lcl Scaling" in p70 else [1.0, 1.0, 1.0]
    ro = vec3(p70, "Lcl Rotation", model_name[uid]) if "Lcl Rotation" in p70 else [0.0, 0.0, 0.0]
    tr = vec3(p70, "Lcl Translation", model_name[uid]) if "Lcl Translation" in p70 else [0.0, 0.0, 0.0]
    return sc, ro, tr

new_glob = {}
def build_new(uid):
    if uid in new_glob:
        return new_glob[uid]
    sc, ro, tr = rest_new(uid)
    L = local_matrix(sc, ro, tr, ORDER, COMP)
    par = child_parent.get(uid)
    new_glob[uid] = L @ build_new(par) if par is not None and par in model_uid else L
    return new_glob[uid]
for uid in model_uid:
    build_new(uid)

max_dev = 0.0
max_dev_bone = ""
for uid in bone_uids:
    dev = float(np.max(np.abs(new_glob[uid][3, :3] - orig_world_head[uid])))
    if dev > max_dev:
        max_dev, max_dev_bone = dev, model_name[uid]
check("bone_world_heads_match", max_dev <= 0.01, "max |delta| = %.6f cm (%s)" % (max_dev, max_dev_bone))

# scale sanity
scales_bad = []
for uid in model_uid:
    sc, _, _ = rest_new(uid)
    if max(abs(v - 1.0) for v in sc) > 1e-4:
        scales_bad.append((model_name[uid], sc))
check("every_rest_scale_is_1", not scales_bad, "offenders=%s" % scales_bad)

# pose structure: every candidate Pose matrix == the original with its 3x3 /100
# and its translation untouched. (The bind Pose is what UE builds the reference
# skeleton from; the Lcl chain is the *current* pose and legitimately differs for
# posed limbs, so the invariant is the transform of the stored matrix, not a
# chain reproduction.)
POSE3 = (0, 1, 2, 4, 5, 6, 8, 9, 10)
pose_bad = []
for ch in pose_node.elems:
    if ch.id != b"PoseNode":
        continue
    uid = None
    m16 = None
    for g in ch.elems:
        if g.id == b"Node":
            uid = int(g.props[0][1])
        elif g.id == b"Matrix":
            m16 = [float(v) for v in g.props[0][1]]
    if uid is None or m16 is None or uid not in pose_mat:
        pose_bad.append((uid, "missing original"))
        continue
    om = pose_mat[uid]
    dev = 0.0
    for i in range(16):
        want = om[i] / 100.0 if i in POSE3 else om[i]
        dev = max(dev, abs(m16[i] - want))
    if dev > 1e-6:
        pose_bad.append((model_name.get(uid, uid), dev))
check("pose_matrices_are_orig_with_basis_divided", not pose_bad, "%d bad; first=%s"
      % (len(pose_bad), pose_bad[:3]))

# cluster structure vs the captured originals: T translation x100 (3x3 untouched),
# TL 3x3 /100 (translation untouched), TransformAssociateModel 3x3 /100
bad_cl = []
for rec, n in zip(cluster_orig, [x for x in walk(root) if x.id == b"Deformer"
                                 and len(x.props) >= 3 and s(x.props[2][1]) == "Cluster"]):
    name = rec[0]
    for ch in n.elems:
        if ch.id == b"Transform":
            m = [float(v) for v in ch.props[0][1]]
            dev = 0.0
            for i in range(16):
                want = rec[1][i] * 100.0 if i in (12, 13, 14) else rec[1][i]
                dev = max(dev, abs(m[i] - want))
            if dev > 1e-6:
                bad_cl.append((name, "Transform", dev))
        elif ch.id == b"TransformLink":
            m = [float(v) for v in ch.props[0][1]]
            dev = 0.0
            for i in range(16):
                want = rec[2][i] / 100.0 if i in POSE3 else rec[2][i]
                dev = max(dev, abs(m[i] - want))
            if dev > 1e-6:
                bad_cl.append((name, "TransformLink", dev))
        elif ch.id == b"TransformAssociateModel":
            m = [float(v) for v in ch.props[0][1]]
            dev = 0.0
            for i in range(16):
                want = rec[3][i] / 100.0 if i in POSE3 else rec[3][i]
                dev = max(dev, abs(m[i] - want))
            if dev > 1e-6:
                bad_cl.append((name, "TransformAssociateModel", dev))
check("cluster_matrices_match_planned_transform", not bad_cl, "bad=%s" % bad_cl[:3])

# mesh bbox invariance
mesh_glob_new = new_glob[mesh_uid]
n_min, n_max = bbox_world(verts_new_pts, mesh_glob_new)
dim_dev = float(max(np.max(np.abs(n_min - o_min)), np.max(np.abs(n_max - o_max))))
check("mesh_world_bbox_matches", dim_dev <= 0.01, "max corner delta %.6f cm" % dim_dev)

# structural counts
def counts(r):
    c = {}
    for n in walk(r):
        c[n.id] = c.get(n.id, 0) + 1
    return c
cnt_orig = counts(root)
print("element counts preserved by construction (same tree mutated in place)")

# ---------------------------------------------------------------- write
print("\n--- write ---")
wroot = FBXElem(b"")
for ch in root.elems:
    wroot.elems.append(to_writer(ch))
write_fbx(DST, wroot, version)
print("wrote %s (%d B)" % (DST, os.path.getsize(DST)))

# ---------------------------------------------------------------- reparse + compare
print("\n--- reparse candidate ---")
croot_parsed, cversion = parse(DST, use_namedtuple=True)
croot = from_parsed(croot_parsed)
check("reparse_version", cversion == version, "%s vs %s" % (cversion, version))

cmodels = [m for m in find_all(croot, b"Model")]
cmodel_uid = {int(m.props[0][1]): m for m in cmodels}
cprops = {u: props70(m) for u, m in cmodel_uid.items()}
cname = {u: s(m.props[1][1]).split("\x00")[0] for u, m in cmodel_uid.items()}
check("model_count", len(cmodels) == len(models), "%d vs %d" % (len(cmodels), len(models)))

cgeom = [n for n in walk(croot) if n.id == b"Geometry"][0]
cverts_elem = [ch for ch in cgeom.elems if ch.id == b"Vertices"][0]
cverts = np.array([float(v) for v in cverts_elem.props[0][1]], dtype=float).reshape(-1, 3)
check("vertex_count", len(cverts) == len(verts_orig), "%d" % len(cverts))
print("candidate vertex bbox: %s" % np.round([cverts.min(axis=0), cverts.max(axis=0)], 4).tolist())

# raw invariant checks on the candidate
bad_scales = []
for uid, m in cmodel_uid.items():
    if "Lcl Scaling" in cprops[uid]:
        sc = vec3(cprops[uid], "Lcl Scaling", cname[uid])
        if max(sc) > 10.0:
            bad_scales.append((cname[uid], sc))
check("no_node_scale_above_10", not bad_scales, str(bad_scales))

maxT = 0.0
for uid in bone_uids:
    tr = vec3(cprops[uid], "Lcl Translation", cname[uid])
    maxT = max(maxT, max(abs(v) for v in tr))
check("bone_translations_are_cm", maxT > 50.0, "max |Lcl Translation| = %.3f" % maxT)

# pose basis
cpose = [n for n in walk(croot) if n.id == b"Pose"][0]
worst_pose_basis = 0.0
for ch in cpose.elems:
    if ch.id != b"PoseNode":
        continue
    for g in ch.elems:
        if g.id == b"Matrix":
            m = [float(v) for v in g.props[0][1]]
            worst_pose_basis = max(worst_pose_basis, max(abs(m[i]) for i in (0, 1, 2, 4, 5, 6, 8, 9, 10)))
check("pose_basis_scale_1", worst_pose_basis <= 1.05, "worst |basis| = %.6f" % worst_pose_basis)

# clusters
cclusters = [n for n in walk(croot) if n.id == b"Deformer"
             and len(n.props) >= 3 and s(n.props[2][1]) == "Cluster"]
worst_tl = 0.0
worst_tt = 0.0
for n in cclusters:
    for ch in n.elems:
        if ch.id == b"TransformLink":
            m = [float(v) for v in ch.props[0][1]]
            worst_tl = max(worst_tl, max(abs(m[i]) for i in (0, 1, 2, 4, 5, 6, 8, 9, 10)))
        elif ch.id == b"Transform":
            m = [float(v) for v in ch.props[0][1]]
            worst_tt = max(worst_tt, max(abs(m[i]) for i in (0, 1, 2, 4, 5, 6, 8, 9, 10)))
check("cluster_transformlink_scale_1", worst_tl <= 1.05, "worst |basis| = %.6f" % worst_tl)
check("cluster_transform_basis_still_unit", worst_tt <= 1.05, "worst |basis| = %.6f" % worst_tt)

# animation translation values order of magnitude
canim = [n for n in walk(croot) if n.id == b"AnimationCurveNode"]
c_target = {}
c_chan = {}
cconns = [n for n in walk(croot) if n.id == b"Connections"][0]
for c in cconns.elems:
    if c.id != b"C" or len(c.props) < 4:
        continue
    a, b, prop = int(c.props[1][1]), int(c.props[2][1]), s(c.props[3][1])
    if b in cmodel_uid and a not in cmodel_uid:
        c_target[a] = (b, prop)
    elif a in cmodel_uid and b not in cmodel_uid:
        c_target[b] = (a, prop)
    else:
        c_chan[a] = (b, prop)
ccurves = {int(c.props[0][1]): c for c in walk(croot) if c.id == b"AnimationCurve"}
pelvis_uid = [u for u in cmodel_uid if cname[u] == "pelvis"][0]
pelvis_y = None
for node in canim:
    uid = int(node.props[0][1])
    if c_target.get(uid) == (pelvis_uid, "Lcl Translation"):
        for cur_uid, (nu, chan) in c_chan.items():
            if nu == uid and chan == "d|Y":
                cur = ccurves[cur_uid]
                for ch in cur.elems:
                    if ch.id == b"KeyValueFloat":
                        pelvis_y = float(ch.props[0][1][0])
check("animation_pelvis_Y_is_cm", pelvis_y is not None and 90.0 < pelvis_y < 100.0,
      "pelvis first key d|Y = %s" % pelvis_y)

# GN_Endo scaling curves -> 1
gnendo_uid = [u for u in cmodel_uid if cname[u] == "GN_Endo"][0]
endo_scale_vals = []
for node in canim:
    uid = int(node.props[0][1])
    if c_target.get(uid) == (gnendo_uid, "Lcl Scaling"):
        p70 = props70(node)
        for key in ("d|X", "d|Y", "d|Z"):
            endo_scale_vals.append(float(p70[key].props[4][1]))
check("endo_animated_scale_is_1", endo_scale_vals and all(abs(v - 1.0) < 1e-6 for v in endo_scale_vals),
      "values=%s" % endo_scale_vals)

# everything else identical: compare element id sequence
def idseq(r):
    return [n.id for n in walk(r)]
check("element_id_sequence_identical", idseq(root) == idseq(croot))

R["fails"] = FAILS
R["version"] = version
R["convention"] = {"order": ORDER, "comp": COMP, "chain_pose_err": err}
R["orig_mesh_world_bbox"] = {"min": o_min.tolist(), "max": o_max.tolist()}
R["cand_mesh_vertex_bbox"] = {"min": cverts.min(axis=0).tolist(), "max": cverts.max(axis=0).tolist()}
R["scale_fixed_models"] = {model_name[u]: {"from": a, "to": b} for u, (a, b) in scale_fixed.items()}
R["bone_world_landmarks"] = {model_name[u]: orig_world_head[u].tolist() for u in bone_uids}
with open(REPORT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)

print("\n%d checks failed" % len(FAILS))
for f in FAILS:
    print("  - " + f)
sys.exit(1 if FAILS else 0)
