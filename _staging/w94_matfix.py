"""W94 matfix: assign materials + physics + cloth binding to rebuilt GN_Grandpa_v43.

Why this exists
---------------
w94_final3.py imported the new mesh/skeleton/anims but assigned materials via
FSkeletalMaterial struct writes (slots[i].set_editor_property + set_editor_property
("materials", ...)), which do NOT stick in this build: the saved mesh still reads
WorldGridMaterial on every slot (log w94_assign.py run: slots 0-2 all
WorldGridMaterial) and byte-scan of GN_Grandpa_v43.uasset shows WorldGridMaterial x8
vs GN_Face x3 / GN_Metal x3 / GN_Cloth x3, while the pristine mesh had 0 WorldGrid
and GN_Face x6. The working route in this project is the typed setter
(UStaticMesh.set_material / comp.set_material, art_pass_factory_v2.py:1618) -- the
struct-array write does not survive save+reload (w94_assign.py itself proved it).

This script:
  1  probes the mesh (slots, materials, physics, bounds, bone scales)
  2  assigns GN_Face / GN_Metal / GN_Cloth via mesh.set_material(i, mat),
     save, RELOAD, verify cold (in-process success is not evidence)
  3  ensures the PhysicsAsset is assigned, save, reload, verify
  4  re-points CA_GN_Cloak's Skeleton + PhysicsAsset refs if dangling, save, verify
  5  census + bind CA_GN_Cloak to section 2 via UGNClothAuthorLibrary
     (BindClothAssetToSection is the ONLY supported route; MeshClothingAssets is
     read-only from Python -- W6_RECEIPT.md:109-124), census after, save
  6  bounds side-by-side: cm36 vs fix3 with anims on/off, into /Game/TempW94bounds,
     then deletes the probes (no Content drift)

MODE is a constant: -ExecutePythonScript forwards neither argv nor environment.
"""
import io
import json
import sys
import traceback

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

MODE = "REAL"
DEST = "/Game/GN_Character"
MESH_PATH = DEST + "/GN_Grandpa_v43"
SKEL_PATH = DEST + "/GN_Grandpa_Skeleton"
PHYS_PATH = DEST + "/GN_Grandpa_PhysicsAsset"
CLOTH_PATH = DEST + "/CA_GN_Cloak"
OUT = r"E:\GNight\_staging\w94_matfix.json"
PROBE_DIR = "/Game/TempW94bounds"

EAD = unreal.EditorAssetLibrary

R = {"mode": MODE, "errors": [], "bounds_probes": {}}


def log(m):
    print("[w94matfix] %s" % m)


def safe(label, fn, *args, **kw):
    try:
        return True, fn(*args, **kw)
    except Exception as exc:
        log("EXC %s: %s: %s" % (label, type(exc).__name__, str(exc)[:300]))
        traceback.print_exc()
        R["errors"].append("%s: %s: %s" % (label, type(exc).__name__, str(exc)[:300]))
        return False, None


def cold(mesh_path):
    return EAD.load_asset(mesh_path)


def matfix_main():
    log("MODE=%s" % MODE)
    mesh = EAD.load_asset(MESH_PATH)
    if mesh is None:
        log("FATAL: %s did not load" % MESH_PATH)
        return
    mats = [EAD.load_asset(m) for m in (DEST + "/GN_Face", DEST + "/GN_Metal", DEST + "/GN_Cloth")]
    for i, m in enumerate(mats):
        log("mat %d: %s" % (i, m.get_path_name() if m else None))
    phys = EAD.load_asset(PHYS_PATH)
    log("phys: %s" % (phys.get_path_name() if phys else None))
    skel = EAD.load_asset(SKEL_PATH)
    log("skel: %s" % (skel.get_path_name() if skel else None))
    cloth = EAD.load_asset(CLOTH_PATH)
    log("cloth: %s" % (cloth.get_path_name() if cloth else None))
    R["cloth_loaded"] = cloth is not None

    def slot_report(label, m):
        ok, slots = safe(label + " slots", m.get_editor_property, "materials")
        rows = []
        if ok and slots:
            for i, slot in enumerate(slots):
                ok2, mi = safe(label + " slot mi", slot.get_editor_property, "material_interface")
                rows.append(mi.get_path_name() if ok2 and mi else None)
        log("%s slots: %s" % (label, rows))
        return rows

    R["materials_before"] = slot_report("before", mesh)
    ok, b = safe("bounds", mesh.get_bounds)
    if ok and b:
        log("bounds half=[%.2f, %.2f, %.2f] origin=[%.2f, %.2f, %.2f] sphere=%.2f" % (
            b.box_extent.x, b.box_extent.y, b.box_extent.z,
            b.origin.x, b.origin.y, b.origin.z, b.sphere_radius))
        R["bounds_before"] = {
            "half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
            "origin": [b.origin.x, b.origin.y, b.origin.z],
            "sphere": b.sphere_radius,
        }
    ok, pa = safe("physics read", mesh.get_editor_property, "physics_asset")
    log("physics before: %s" % (pa.get_path_name() if ok and pa else None))
    R["physics_before"] = pa.get_path_name() if ok and pa else None
    if skel:
        rp = skel.get_reference_pose()
        names = [str(x) for x in rp.get_bone_names()]
        bad = []
        for bn in names:
            ref = rp.get_ref_bone_pose(bn)
            sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
            if any(abs(c - 1.0) > 1e-3 for c in (sc.x, sc.y, sc.z)):
                bad.append(bn)
        log("bones %d bad_scales %s" % (len(names), bad))
        R["n_bones"] = len(names)
        R["bad_scales"] = bad

    # --- UGNClothAuthorLibrary reflected names ---------------------------------
    lib = getattr(unreal, "GNClothAuthorLibrary", None)
    log("GNClothAuthorLibrary reflected: %s" % (lib is not None))
    if lib is not None:
        for fn in ("bind_cloth_asset_to_section", "census_cloth_binding", "census_cloth_asset"):
            f = getattr(lib, fn, None)
            log("  fn %s: %s" % (fn, (f.__doc__ or "").strip().replace("\n", " ")[:260] if f else "MISSING"))
    R["lib_reflected"] = lib is not None

    # Probe what material setters actually exist on USkeletalMesh in this build.
    # UStaticMesh has set_material; USkeletalMesh does NOT (measured: AttributeError).
    log("mesh methods: %s" % sorted([a for a in dir(mesh) if not a.startswith("_")]))
    log("mesh material attrs: %s" % sorted([a for a in dir(mesh) if "material" in a.lower() or "cloth" in a.lower()]))

    def census(label, mesh_path, lod, section):
        if lib is None:
            return None
        ok, raw = safe("census " + label, lib.census_cloth_binding, mesh_path, lod, section)
        if not ok:
            return None
        log("census %s raw type=%s repr=%.600r" % (label, type(raw).__name__, raw))
        return raw

    # --- 2) materials via the official SkeletalMeshTools route -----------------
    # USkeletalMesh has NO set_material in Python (measured: AttributeError). The
    # FSkeletalMaterial struct-write via get/set_editor_property('materials') is a
    # silent no-op (measured: A inproc still WorldGrid in w94_matprobe2). The
    # engine's own toolset (editor_toolset/toolsets/skeletal_mesh.py:231-249)
    # does: mesh.modify() + new unreal.SkeletalMaterial(...) + mesh.materials = list.
    # Try importing the toolset directly (in-editor sys.path); fall back to inlining.
    mats_by_slot = {"GN_Face": mats[0], "GN_Metal": mats[1], "GN_Cloth": mats[2]}
    tools_mod = None
    try:
        sys.path.append(r"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python")
        from editor_toolset.toolsets import skeletal_mesh as tools_mod
        log("imported SkeletalMeshTools toolset: %s" % tools_mod)
    except Exception as exc:
        log("toolset import failed (will inline): %s: %s" % (type(exc).__name__, str(exc)[:300]))
        tools_mod = None

    def assign_via_tools(m, slot_name, mat):
        return tools_mod.SkeletalMeshTools.set_material(m, slot_name, mat)

    def assign_inline(m, slot_name, mat):
        # exact copy of skeptical_mesh.py:244-249
        mats_list = list(m.materials)
        idx = next(i for i, s in enumerate(mats_list) if str(s.material_slot_name) == slot_name)
        m.modify()
        old = m.materials[idx]
        new_slot = unreal.SkeletalMaterial(
            material_interface=mat,
            material_slot_name=old.material_slot_name,
            uv_channel_data=old.uv_channel_data)
        lock = list(m.materials)
        lock[idx] = new_slot
        m.materials = lock
        return m.materials[idx].material_interface == mat

    assigned = []
    for slot_name, mat in mats_by_slot.items():
        if mat is None:
            continue
        fn = assign_via_tools if tools_mod is not None else assign_inline
        ok, res = safe("set_material %s" % slot_name, fn, mesh, slot_name, mat)
        log("set_material %s/%s ok=%s ret=%s" % (slot_name, mat.get_path_name(), ok, res))
        # read back in-process immediately
        cur = None
        try:
            got = tools_mod.SkeletalMeshTools.get_material(mesh, slot_name) if tools_mod is not None else None
            cur = got.get_path_name() if got else None
        except Exception as exc:
            log("get_material %s exc: %s" % (slot_name, exc))
        log("get_material %s -> %s" % (slot_name, cur))
        assigned.append(bool(ok and res and cur == mat.get_path_name()))
    log("assigned: %s" % assigned)
    R["materials_assigned"] = assigned
    ok, saved = safe("save mesh (materials)", EAD.save_asset, MESH_PATH, only_if_is_dirty=False)
    log("save materials: %s" % (ok,))
    cold_mesh = cold(MESH_PATH)
    R["materials_after_cold"] = slot_report("cold", cold_mesh) if cold_mesh else None
    R["materials_after_inproc"] = slot_report("inproc", mesh)

    # --- 3) physics ----------------------------------------------------------------
    if phys is not None:
        ok, cur = safe("physics cur", cold_mesh.get_editor_property if cold_mesh else mesh.get_editor_property, "physics_asset")
        if not (ok and cur and cur.get_path_name() == phys.get_path_name()):
            ok2, _ = safe("set physics", (cold_mesh or mesh).set_editor_property, "physics_asset", phys)
            log("set physics_asset ok=%s" % ok2)
            safe("save mesh (physics)", EAD.save_asset, MESH_PATH, only_if_is_dirty=False)
            cold_mesh = cold(MESH_PATH)
        ok, pa2 = safe("physics cold", (cold_mesh or mesh).get_editor_property, "physics_asset")
        R["physics_after"] = pa2.get_path_name() if ok and pa2 else None
        log("physics after: %s" % R["physics_after"])

    # --- 4) cloth asset Skeleton + PhysicsAsset refs ---------------------------------
    if cloth is not None and skel is not None and phys is not None:
        ok, cs = safe("cloth skeleton read", cloth.get_editor_property, "skeleton")
        log("cloth skeleton: %s" % (cs.get_path_name() if ok and cs else None))
        R["cloth_skeleton_before"] = cs.get_path_name() if ok and cs else None
        ok2, cp = safe("cloth phys read", cloth.get_editor_property, "physics_asset")
        log("cloth physics: %s" % (cp.get_path_name() if ok2 and cp else None))
        R["cloth_phys_before"] = cp.get_path_name() if ok2 and cp else None
        changed = False
        if not (ok and cs and cs.get_path_name() == skel.get_path_name()):
            ok3, _ = safe("set cloth skeleton", cloth.set_editor_property, "skeleton", skel)
            log("set cloth skeleton ok=%s" % ok3)
            changed = changed or ok3
        if not (ok2 and cp and cp.get_path_name() == phys.get_path_name()):
            ok4, _ = safe("set cloth physics", cloth.set_editor_property, "physics_asset", phys)
            log("set cloth physics ok=%s" % ok4)
            changed = changed or ok4
        if changed:
            safe("save cloth", EAD.save_asset, CLOTH_PATH, only_if_is_dirty=False)
            cloth = EAD.load_asset(CLOTH_PATH)
            ok, cs2 = safe("cloth skeleton cold", cloth.get_editor_property, "skeleton")
            ok2, cp2 = safe("cloth phys cold", cloth.get_editor_property, "physics_asset")
            R["cloth_skeleton_after"] = cs2.get_path_name() if ok and cs2 else None
            R["cloth_phys_after"] = cp2.get_path_name() if ok2 and cp2 else None
            log("cloth skeleton after: %s phys after: %s" % (R["cloth_skeleton_after"], R["cloth_phys_after"]))

    # --- 5) cloth binding -------------------------------------------------------------
    before = census("BEFORE", MESH_PATH, 0, 2)
    R["census_before_raw_type"] = type(before).__name__ if before is not None else None
    if lib is not None and hasattr(lib, "bind_cloth_asset_to_section"):
        # UFUNCTION with out-param Failures (LAST arg). Python binding shape is
        # probed like author_cloak_cloth.py: accept (Result, failures) tuple or Result.
        ok, raw = safe("bind cloth", lib.bind_cloth_asset_to_section, CLOTH_PATH, MESH_PATH, 0, 2, 0)
        log("bind raw type=%s repr=%.800r" % (type(raw).__name__, raw))
        R["bind_raw"] = repr(raw)[:800]
        if isinstance(raw, tuple) and len(raw) >= 2:
            res, failures = raw[0], raw[1]
            log("bind failures=%r passed=%s" % (str(failures)[:300], getattr(res, "passed", getattr(res, "is_passed", "?"))))
            R["bind_failures"] = str(failures)[:500]
            for cand in ("passed", "is_passed"):
                if hasattr(res, cand):
                    R["bind_passed"] = bool(getattr(res, cand))
                    break
        elif raw is not None:
            for cand in ("passed", "is_passed"):
                if hasattr(raw, cand):
                    R["bind_passed"] = bool(getattr(raw, cand))
                    break
            R["bind_failures"] = str(getattr(raw, "failures", ""))[:500]
        # The binder saves the mesh itself; verify cold from disk.
        cold_mesh2 = cold(MESH_PATH)
        after = census("AFTER", MESH_PATH, 0, 2)
        log("bind done; mesh cold load=%s" % (cold_mesh2 is not None))
    else:
        log("bind_cloth_asset_to_section missing -- cloth binding left UNBOUND (blocker)")

    # --- 6) bounds side-by-side ---------------------------------------------------------
    def probe(tag, fbx, anims):
        name = "Probe94_" + tag
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", True)
        ui.set_editor_property("import_animations", anims)
        ui.set_editor_property("import_materials", False)
        ui.set_editor_property("import_textures", False)
        ui.set_editor_property("create_physics_asset", False)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", fbx)
        task.set_editor_property("destination_path", PROBE_DIR)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("replace_existing_settings", True)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", False)
        task.set_editor_property("options", ui)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        listed = [str(x) for x in EAD.list_assets(PROBE_DIR, True, False)]
        files = [p for p in listed if name in p]
        entry = {"files": files, "anims": anims}
        mesh2 = skel2 = None
        for p in files:
            if "Skeleton" in p:
                skel2 = EAD.load_asset(p)
            elif p.endswith("." + name):
                mesh2 = EAD.load_asset(p)
        if mesh2 is not None:
            try:
                b = mesh2.get_bounds()
                entry["bounds"] = {
                    "half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
                    "origin": [b.origin.x, b.origin.y, b.origin.z],
                    "sphere": b.sphere_radius,
                }
                log("probe %s bounds: %s" % (tag, entry["bounds"]))
            except Exception as exc:
                entry["bounds_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:200])
        if skel2 is not None:
            rp = skel2.get_reference_pose()
            names = [str(x) for x in rp.get_bone_names()]
            entry["n_bones"] = len(names)
            bad = []
            for bn in names:
                ref = rp.get_ref_bone_pose(bn)
                sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
                if any(abs(c - 1.0) > 1e-3 for c in (sc.x, sc.y, sc.z)):
                    bad.append(bn)
            entry["bad_scales"] = bad
            for bn in ("pelvis", "head", "GN_Endo"):
                if bn in names:
                    ref = rp.get_ref_bone_pose(bn)
                    entry["ref_" + bn] = [ref.translation.x, ref.translation.y, ref.translation.z]
        return entry

    probes = [
        ("cm36", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm36.fbx", False),
        ("fix3anim", r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx", True),
        ("fix3noanim", r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx", False),
    ]
    for tag, fbx, anims in probes:
        try:
            R["bounds_probes"][tag] = probe(tag, fbx, anims)
        except Exception as exc:
            R["bounds_probes"][tag] = {"error": "%s: %s" % (type(exc).__name__, str(exc)[:300])}
            log("probe %s EXC: %s" % (tag, exc))
            traceback.print_exc()

    # delete probes so Content carries no drift
    try:
        listed = [str(x) for x in EAD.list_assets(PROBE_DIR, True, False)]
        for p in listed:
            log("delete probe %s -> %s" % (p, EAD.delete_asset(p)))
        log("probe dir listing after delete: %s" % EAD.list_assets(PROBE_DIR, True, False))
    except Exception as exc:
        log("probe cleanup EXC: %s" % exc)

    R["ok"] = True
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1)
    log("wrote %s errors=%d" % (OUT, len(R["errors"])))


if __name__ == "__main__":
    matfix_main()
print("w94_matfix done")
