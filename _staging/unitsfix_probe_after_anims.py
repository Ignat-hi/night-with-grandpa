import io, json, sys, unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)

TAG  = "after_anims"                  # overwritten per run: before / after_mesh / after_anims
MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton"
OUT  = r"E:/GNight/_staging/unitsfix_probe_%s.json" % TAG
ANIMS = ["/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge",
         "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab",
         "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle",
         "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk"]
PARENT = {"root": None, "pelvis": "root", "spine_01": "pelvis", "spine_02": "spine_01",
          "spine_03": "spine_02", "neck": "spine_03", "head": "neck", "jaw": "head",
          "clavicle.L": "spine_03", "upperarm.L": "clavicle.L", "forearm.L": "upperarm.L",
          "hand.L": "forearm.L", "fingers.L": "hand.L",
          "clavicle.R": "spine_03", "upperarm.R": "clavicle.R", "forearm.R": "upperarm.R",
          "hand.R": "forearm.R", "fingers.R": "hand.R",
          "thigh.L": "pelvis", "shin.L": "thigh.L", "foot.L": "shin.L",
          "thigh.R": "pelvis", "shin.R": "thigh.R", "foot.R": "shin.R"}
EAL = unreal.EditorAssetLibrary
R = {"tag": TAG, "phase": "run", "errors": [], "data": {}}

def L(m): unreal.log("[UFX] " + str(m))

def vec(v): return [round(v.x, 6), round(v.y, 6), round(v.z, 6)]

try:
    mesh = EAL.load_asset(MESH)
    b = mesh.get_bounds()
    d = R["data"]
    d["mesh_height_cm"] = round(b.box_extent.z * 2.0, 4)
    d["mesh_origin_z_cm"] = round(b.origin.z, 4)
    d["mesh_skeleton"] = (mesh.get_editor_property("skeleton").get_path_name()
                          if mesh.get_editor_property("skeleton") else None)
    d["materials"] = [s.material_interface.get_path_name() if s.material_interface else None
                      for s in mesh.get_editor_property("materials")]
    try:
        pa = mesh.get_editor_property("physics_asset")
        d["physics_asset"] = pa.get_path_name() if pa else None
    except Exception as exc:
        d["physics_asset"] = "read error: " + str(exc)[:120]
    d["clothing"] = [c.get_path_name()
                     for c in (mesh.get_editor_property("mesh_clothing_assets") or [])]

    skel = EAL.load_asset(SKEL)
    rp = skel.get_reference_pose()
    names = [str(n) for n in rp.get_bone_names()]
    d["bone_count"] = len(names)
    d["bone_names"] = sorted(names)
    d["parent_map_matches"] = (set(names) == set(PARENT))
    local, trans = {}, {}
    for n in names:
        t = rp.get_ref_bone_pose(n)
        local[n] = vec(t.scale3d)
        trans[n] = vec(t.translation)
    d["local_scale"] = local
    d["local_translation_cm"] = trans

    def composed(name):
        s = [1.0, 1.0, 1.0]
        while name is not None:
            v = local[name]
            s = [s[i] * v[i] for i in range(3)]
            name = PARENT[name]
        return [round(x, 6) for x in s]

    if d["parent_map_matches"]:
        d["composed_scale"] = {n: composed(n) for n in names}
        d["worst_local_dev"] = max(abs(c - 1.0) for s in local.values() for c in s)
        d["worst_composed_dev"] = max(abs(c - 1.0)
                                      for s in d["composed_scale"].values() for c in s)
        d["root_local"] = local["root"]
        d["spine02_composed"] = d["composed_scale"]["spine_02"]

    d["anim_lengths"] = {}
    for p in ANIMS:
        try:
            a = EAL.load_asset(p)
            d["anim_lengths"][p] = (round(a.get_play_length(), 6) if a else None)
        except Exception as exc:
            d["anim_lengths"][p] = "error: " + str(exc)[:120]

    d["census"] = {}
    for sec in (0, 1, 2):
        try:
            r = unreal.GNClothAuthorLibrary.census_cloth_binding(
                "/Game/GN_Character/GN_Grandpa_v43", 0, sec)
            d["census"]["s%d" % sec] = repr(r)
        except Exception as exc:
            d["census"]["s%d" % sec] = "EXC " + str(exc)[:300]
    L("DATA " + json.dumps(d, default=str)[:3000])
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-800:])

R["phase"] = "done"
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
L("WROTE " + OUT)
