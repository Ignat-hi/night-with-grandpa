"""Independent minimal binary-FBX reader -- no Blender addon code, no numpy.

Purpose: re-derive, from the raw bytes, the facts behind the 100x bone-scale
diagnosis, and simulate the UE 5.9 reference-skeleton algorithm
(FbxSkeletalMeshImport.cpp:1246-1318) on both the shipped file and candidates:

    global_link  = Pose matrix (bind pose)
    local        = parent_global^-1 * link_global   (root: local = global)
    bone scale   = FbxAMatrix::GetS() = row lengths of the 3x3 part

Usage:
    python fbxprobe2.py <file.fbx> [out.json]
Prints a summary and writes JSON.
"""
import json
import math
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- binary FBX
def parse_fbx(path):
    f = open(path, "rb")
    magic = f.read(23)
    if not magic.startswith(b"Kaydara FBX Binary"):
        raise SystemExit("not a binary FBX: %r" % magic[:24])
    version = struct.unpack("<I", f.read(4))[0]

    def read_prop():
        t = f.read(1)
        if t == b"Y":
            return ("Y", struct.unpack("<h", f.read(2))[0])
        if t == b"C":
            return ("C", f.read(1)[0])
        if t == b"I":
            return ("I", struct.unpack("<i", f.read(4))[0])
        if t == b"F":
            return ("F", struct.unpack("<f", f.read(4))[0])
        if t == b"D":
            return ("D", struct.unpack("<d", f.read(8))[0])
        if t == b"L":
            return ("L", struct.unpack("<q", f.read(8))[0])
        if t == b"S":
            n = struct.unpack("<I", f.read(4))[0]
            return ("S", f.read(n))
        if t == b"R":
            n = struct.unpack("<I", f.read(4))[0]
            return ("R", f.read(n))
        if t in b"fdlibc":
            count, enc, comp_len = struct.unpack("<III", f.read(12))
            raw = f.read(comp_len)
            if enc == 1:
                raw = zlib.decompress(raw)
            fmt = {b"f": "f", b"d": "d", b"l": "q", b"i": "i", b"b": "B", b"c": "B"}[t]
            itemsize = struct.calcsize(fmt)
            if count * itemsize != len(raw):
                raise SystemExit("array size mismatch at %d: count=%d itemsize=%d len=%d"
                                 % (f.tell(), count, itemsize, len(raw)))
            return (t.decode(), list(struct.unpack("<%d%s" % (count, fmt), raw)))
        raise SystemExit("unknown property type %r at %d" % (t, f.tell()))

    def read_node():
        end_offset, num_props, _plen = struct.unpack("<III", f.read(12))
        name_len = f.read(1)[0]
        name = f.read(name_len) if name_len else b""
        if end_offset == 0:
            return None
        props = [read_prop() for _ in range(num_props)]
        children = []
        while f.tell() < end_offset:
            ch = read_node()
            if ch is None:
                break
            children.append(ch)
        return (name, props, children)

    nodes = []
    while True:
        n = read_node()
        if n is None:
            break
        nodes.append(n)
    f.close()
    return version, nodes


def iter_nodes(nodes):
    for name, props, children in nodes:
        yield name, props, children
        yield from iter_nodes(children)


def sval(tv):
    t, v = tv
    if t == "S":
        return v.decode("utf-8", "replace").split("\x00")[0]
    return v


def p70(model_children):
    """P record -> [type, subtype, flags, value0, value1, ...] (name dropped)."""
    out = {}
    for name, props, children in model_children:
        if name == b"Properties70":
            for pname, pprops, _pc in children:
                if pname == b"P":
                    out[sval(pprops[0])] = [sval(p) for p in pprops[1:]]
    return out


def vec3(p, key, default=None):
    if key not in p:
        return default
    vals = [float(v) for v in p[key][3:6]]
    if len(vals) != 3:
        raise SystemExit("%r has %d values" % (key, len(vals)))
    return vals


def pvalue(entry, default=None):
    """First value of a P record (stored list starts at type/subtype/flags)."""
    if entry is None or len(entry) < 4:
        return default
    return entry[3]


# ---------------------------------------------------------------- matrix math
def eye():
    return [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]


def mat16(vals):
    return [float(v) for v in vals]


def m3_inv(m):
    """Inverse of a row-major 9-element 3x3."""
    a, b, c = m[0], m[1], m[2]
    d, e, f = m[3], m[4], m[5]
    g, h, i = m[6], m[7], m[8]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    if abs(det) < 1e-12:
        raise ZeroDivisionError("singular 3x3 (det=%g)" % det)
    inv = [
        (e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det,
        (f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det,
        (d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det,
    ]
    return inv


def m3_mul(A, B):
    out = [0.0] * 9
    for r in range(3):
        for c in range(3):
            out[r * 3 + c] = sum(A[r * 3 + k] * B[k * 3 + c] for k in range(3))
    return out


def local_from_parent(parent16, child16):
    """local = parent^-1 * child, row-vector affine convention."""
    Lp = [parent16[0], parent16[1], parent16[2],
          parent16[4], parent16[5], parent16[6],
          parent16[8], parent16[9], parent16[10]]
    Lc = [child16[0], child16[1], child16[2],
          child16[4], child16[5], child16[6],
          child16[8], child16[9], child16[10]]
    tp = parent16[12:15]
    tc = child16[12:15]
    Lip = m3_inv(Lp)
    Lloc = m3_mul(Lip, Lc)
    # t_local = t_c - t_p * (Lp^-1 Lc), row-vector convention
    tloc = [tc[k] - sum(tp[j] * Lloc[j * 3 + k] for j in range(3)) for k in range(3)]
    return Lloc, tloc


def row_lengths(m9):
    return [math.sqrt(m9[r * 3 + 0] ** 2 + m9[r * 3 + 1] ** 2 + m9[r * 3 + 2] ** 2)
            for r in range(3)]


def mat3_of(m16):
    return [m16[0], m16[1], m16[2], m16[4], m16[5], m16[6], m16[8], m16[9], m16[10]]


def max_abs(m9):
    return max(abs(v) for v in m9)


# ---------------------------------------------------------------- extract
def probe(path):
    version, nodes = parse_fbx(path)
    R = {"path": path, "size": os.path.getsize(path), "version": version}

    globals70 = {}
    models = {}
    for name, props, children in iter_nodes(nodes):
        if name == b"GlobalSettings":
            globals70.update(p70(children))

    # models: uid -> dict
    for name, props, children in iter_nodes(nodes):
        if name != b"Model" or len(props) < 3:
            continue
        uid = props[0][1]
        models[uid] = {
            "uid": uid,
            "name": sval(props[1]),
            "type": sval(props[2]),
            "props": p70(children),
        }

    # connections
    parent_of = {}
    op_links = []
    for name, props, children in iter_nodes(nodes):
        if name != b"Connections":
            continue
        for cname, cprops, _cc in children:
            if cname != b"C" or len(cprops) < 3:
                continue
            kind = sval(cprops[0])
            a, b = cprops[1][1], cprops[2][1]
            if kind == "OO" and a in models and b in models:
                parent_of[a] = b
            elif kind == "OP":
                op_links.append((a, b, sval(cprops[3]) if len(cprops) > 3 else ""))

    # pose matrices
    poses = {}
    pose_total = 0
    cluster_tl = {}
    clusters = []
    for name, props, children in iter_nodes(nodes):
        if name == b"Pose":
            for cname, cprops, cchildren in children:
                if cname != b"PoseNode":
                    continue
                pose_total += 1
                uid = None
                m = None
                for gname, gprops, _gc in cchildren:
                    if gname == b"Node":
                        uid = gprops[0][1]
                    elif gname == b"Matrix":
                        m = mat16(gprops[0][1])
                if uid is not None and m is not None:
                    poses[uid] = m
        elif name == b"Deformer" and len(props) >= 3 and sval(props[2]) == "Cluster":
            rec = {"name": sval(props[1]), "Transform": None,
                   "TransformLink": None, "TransformAssociateModel": None}
            for gname, gprops, _gc in children:
                if gname in (b"Transform", b"TransformLink", b"TransformAssociateModel"):
                    rec[gname.decode()] = mat16(gprops[0][1])
            clusters.append(rec)
            # map cluster -> link uid via Connections handled below? not needed

    # cluster -> link mapping from connections (Deformer connected to Model)
    cluster_uid_to_link = {}
    for name, props, children in iter_nodes(nodes):
        if name != b"Connections":
            continue
        for cname, cprops, _cc in children:
            if cname != b"C" or len(cprops) < 3:
                continue
            if sval(cprops[0]) != "OO":
                continue
            a, b = cprops[1][1], cprops[2][1]
            # one side is a Deformer uid, other is a Model uid
            if b in models and a not in models:
                cluster_uid_to_link[a] = b
    deformers = {}
    for name, props, children in iter_nodes(nodes):
        if name == b"Deformer" and len(props) >= 3:
            deformers[props[0][1]] = props
    for cid, link in cluster_uid_to_link.items():
        if cid in deformers and sval(deformers[cid][2]) == "Cluster":
            pass  # mapping kept in cluster_uid_to_link

    # geometry
    geoms = {}
    for name, props, children in iter_nodes(nodes):
        if name != b"Geometry":
            continue
        verts = None
        polys = None
        for gname, gprops, _gc in children:
            if gname == b"Vertices":
                verts = [float(v) for v in gprops[0][1]]
            elif gname == b"PolygonVertexIndex":
                polys = len(gprops[0][1])
        if verts is not None:
            xs, ys, zs = verts[0::3], verts[1::3], verts[2::3]
            geoms[sval(props[1])] = {
                "verts": len(verts) // 3, "poly_index_len": polys,
                "bbox_raw": {"x": [min(xs), max(xs)],
                             "y": [min(ys), max(ys)],
                             "z": [min(zs), max(zs)]},
            }

    # animations
    anim_curve_nodes = 0
    anim_curves = 0
    anim_stacks = 0
    anim_layers = 0
    pelvis_first_key = None
    endo_scale_defaults = []
    # curve node -> (model, property)
    cn_target = {}
    for a, b, prop in op_links:
        if a in models and b not in models:
            cn_target[b] = (a, prop)
        elif b in models and a not in models:
            cn_target[a] = (b, prop)
    # curve uid -> (curve node uid, channel)
    curve_chan = {}
    curve_uid = {}
    for name, props, children in iter_nodes(nodes):
        if name == b"AnimationCurveNode":
            anim_curve_nodes += 1
            uid = props[0][1]
            p = p70(children)
            R.setdefault("_curve_nodes", {})[uid] = {"props": p, "target": cn_target.get(uid)}
        elif name == b"AnimationCurve":
            anim_curves += 1
            uid = props[0][1]
            kv = None
            for gname, gprops, _gc in children:
                if gname == b"KeyValueFloat":
                    kv = [float(v) for v in gprops[0][1]]
            curve_uid[uid] = kv
        elif name == b"AnimationStack":
            anim_stacks += 1
        elif name == b"AnimationLayer":
            anim_layers += 1
    for a, b, prop in op_links:
        if a in curve_uid and b in R.get("_curve_nodes", {}):
            curve_chan[a] = (b, prop)
        elif b in curve_uid and a in R.get("_curve_nodes", {}):
            curve_chan[b] = (a, prop)

    for cur_uid, (node_uid, chan) in curve_chan.items():
        node = R["_curve_nodes"].get(node_uid)
        if not node or not node["target"]:
            continue
        model_uid, prop = node["target"]
        mname = models[model_uid]["name"]
        if mname == "pelvis" and prop == "Lcl Translation" and chan == "d|Y":
            kv = curve_uid.get(cur_uid)
            if kv:
                pelvis_first_key = kv[0]
        if mname == "GN_Endo" and prop == "Lcl Scaling" and chan in ("d|X", "d|Y", "d|Z"):
            endo_scale_defaults.append(float(pvalue(node["props"].get(chan), "nan")))
    R.pop("_curve_nodes", None)

    # ------------------------------------------------------------ UE simulation
    limb = {u: m for u, m in models.items() if m["type"] == "LimbNode"}

    def bone_parent(uid):
        p = parent_of.get(uid)
        while p is not None and p not in limb:
            p = parent_of.get(p)
        return p

    ue_bones = {}
    for uid, m in limb.items():
        gp = poses.get(uid)
        if gp is None:
            # fallback: cluster TransformLink for the link
            gp = None
            for cid, link in cluster_uid_to_link.items():
                if link == uid:
                    for cl in clusters:
                        if cl.get("TransformLink") and cl["name"] == models[uid]["name"]:
                            gp = cl["TransformLink"]
                            break
        if gp is None:
            continue
        par = bone_parent(uid)
        if par is None:
            local_m9 = mat3_of(gp)
            local_t = gp[12:15]
        else:
            par_pose = poses.get(par)
            if par_pose is None:
                continue
            local_m9, local_t = local_from_parent(par_pose, gp)
        ue_bones[m["name"]] = {
            "parent": models[par]["name"] if par is not None else None,
            "local_scale_rowlen": row_lengths(local_m9),
            "local_translation_cm": local_t,
            "composed_scale_rowlen": row_lengths(mat3_of(gp)),
            "pose_basis_maxabs": max_abs(mat3_of(gp)),
            "pose_translation": gp[12:15],
        }

    # model Lcl props
    def model_lcl(m):
        p = m["props"]
        return {
            "Lcl Translation": vec3(p, "Lcl Translation", [0.0, 0.0, 0.0]),
            "Lcl Rotation": vec3(p, "Lcl Rotation", [0.0, 0.0, 0.0]),
            "Lcl Scaling": vec3(p, "Lcl Scaling", [1.0, 1.0, 1.0]),
        }

    R["globals"] = {k: pvalue(v) for k, v in globals70.items()
                    if k in ("UnitScaleFactor", "OriginalUnitScaleFactor", "UpAxis",
                             "UpAxisSign", "FrontAxis", "FrontAxisSign",
                             "CoordAxis", "CoordAxisSign")}
    R["unit_scale_factor"] = pvalue(globals70.get("UnitScaleFactor"))
    R["original_unit_scale_factor"] = pvalue(globals70.get("OriginalUnitScaleFactor"))
    R["models"] = {m["name"]: {"type": m["type"], **model_lcl(m)}
                   for m in models.values()}
    R["pose_nodes"] = pose_total
    R["pose_entries"] = len(poses)
    R["pose_basis_maxabs_set"] = sorted({round(max_abs(mat3_of(m)), 3)
                                         for m in poses.values()})
    R["ue_bones"] = ue_bones
    R["cluster_count"] = len(clusters)
    R["cluster_transformlink_basis_maxabs_set"] = sorted(
        {round(max_abs(mat3_of(c["TransformLink"])), 3)
         for c in clusters if c.get("TransformLink")})
    R["cluster_transform_basis_maxabs_set"] = sorted(
        {round(max_abs(mat3_of(c["Transform"])), 3)
         for c in clusters if c.get("Transform")})
    R["cluster_tam_basis_maxabs_set"] = sorted(
        {round(max_abs(mat3_of(c["TransformAssociateModel"])), 3)
         for c in clusters if c.get("TransformAssociateModel")})
    R["geometry"] = geoms
    R["anim"] = {"curve_nodes": anim_curve_nodes, "curves": anim_curves,
                 "stacks": anim_stacks, "layers": anim_layers,
                 "pelvis_translation_first_key_Y": pelvis_first_key,
                 "endo_scaling_defaults": endo_scale_defaults}

    # world bbox of the mesh through the Lcl chain (row-vector)
    def local16(m):
        lcl = model_lcl(m)
        sc, ro, tr = lcl["Lcl Scaling"], lcl["Lcl Rotation"], lcl["Lcl Translation"]
        # FBX default euler order XYZ, SRT composition (row-vector: S*R*T)
        cx, sx = math.cos(math.radians(ro[0])), math.sin(math.radians(ro[0]))
        cy, sy = math.cos(math.radians(ro[1])), math.sin(math.radians(ro[1]))
        cz, sz = math.cos(math.radians(ro[2])), math.sin(math.radians(ro[2]))
        Rx = [1, 0, 0, 0, cx, sx, 0, -sx, cx]
        Ry = [cy, 0, -sy, 0, 1, 0, sy, 0, cy]
        Rz = [cz, sz, 0, -sz, cz, 0, 0, 0, 1]
        Rm = m3_mul(m3_mul(Rx, Ry), Rz)
        S = [sc[0], 0, 0, 0, sc[1], 0, 0, 0, sc[2]]
        L = m3_mul(S, Rm)
        return [L[0], L[1], L[2], 0, L[3], L[4], L[5], 0, L[6], L[7], L[8], 0,
                tr[0], tr[1], tr[2], 1]

    def compose(uid):
        m = local16(models[uid])
        p = parent_of.get(uid)
        if p is not None and p in models:
            pm = compose(p)
            # m @ pm (row-vector)
            out = [0.0] * 16
            for r in range(4):
                for c in range(4):
                    out[r * 4 + c] = sum(m[r * 4 + k] * pm[k * 4 + c] for k in range(4))
            return out
        return m

    mesh_uid = next((u for u, m in models.items() if m["type"] == "Mesh"), None)
    if mesh_uid is not None and geoms:
        gname = next(iter(geoms))
        g = geoms[gname]
        M = compose(mesh_uid)
        # bbox transform: 8 corners
        lo = [g["bbox_raw"][a][0] for a in "xyz"]
        hi = [g["bbox_raw"][a][1] for a in "xyz"]
        pts = []
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    v = [x, y, z, 1.0]
                    pts.append([sum(v[k] * M[k * 4 + c] for k in range(4)) for c in range(3)])
        R["mesh_world_bbox_raw_units"] = {
            "min": [min(p[c] for p in pts) for c in range(3)],
            "max": [max(p[c] for p in pts) for c in range(3)],
        }
        R["mesh_world_dims_raw_units"] = [R["mesh_world_bbox_raw_units"]["max"][c]
                                          - R["mesh_world_bbox_raw_units"]["min"][c]
                                          for c in range(3)]
    return R


def summarize(R):
    print("FILE %s  %d B  FBX %s" % (R["path"], R["size"], R["version"]))
    print("GLOBALS %s" % json.dumps(R["globals"], sort_keys=True))
    print("MODELS %d" % len(R["models"]))
    for n in sorted(R["models"]):
        m = R["models"][n]
        if m["type"] in ("Null", "Mesh"):
            print("  %-12s %-8s T=%s R=%s S=%s"
                  % (n, m["type"], [round(v, 6) for v in m["Lcl Translation"]],
                     [round(v, 3) for v in m["Lcl Rotation"]],
                     [round(v, 6) for v in m["Lcl Scaling"]]))
    print("POSE nodes=%d entries=%d basis_maxabs=%s"
          % (R["pose_nodes"], R["pose_entries"], R["pose_basis_maxabs_set"][:6]))
    print("UE-SIM bones (local scale rowlen | composed scale rowlen | local T cm):")
    for n in sorted(R["ue_bones"]):
        b = R["ue_bones"][n]
        print("  %-12s par=%-10s localS=(%.4f,%.4f,%.4f) compS=(%.4f,%.4f,%.4f) T=(%.3f,%.3f,%.3f)"
              % (n, b["parent"], *b["local_scale_rowlen"], *b["composed_scale_rowlen"],
                 *b["local_translation_cm"]))
    print("CLUSTERS %d  TL basis=%s  T basis=%s  TAM basis=%s"
          % (R["cluster_count"], R["cluster_transformlink_basis_maxabs_set"][:5],
             R["cluster_transform_basis_maxabs_set"][:5],
             R["cluster_tam_basis_maxabs_set"][:5]))
    for gname, g in R["geometry"].items():
        print("GEOM %-22s verts=%d polyidx=%d raw_bbox=%s"
              % (gname, g["verts"], g["poly_index_len"], json.dumps(g["bbox_raw"])))
    if "mesh_world_dims_raw_units" in R:
        print("MESH WORLD dims (file units) = %s"
              % [round(v, 6) for v in R["mesh_world_dims_raw_units"]])
    print("ANIM %s" % json.dumps(R["anim"], sort_keys=True))
    worst_root = [(n, b["local_scale_rowlen"]) for n, b in R["ue_bones"].items()
                  if b["parent"] is None]
    print("UE-SIM ROOT bone(s): %s" % worst_root)


if __name__ == "__main__":
    path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    R = probe(path)
    summarize(R)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(R, fh, indent=1)
        print("wrote %s" % out)
