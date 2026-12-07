"""W94 cmp: compare OLD (committed) vs NEW (rebuilt) Grandpa mesh assets.

Loads both meshes + both skeletons, compares imported bounds, LOD/vertex/
section counts, bone names, and the Idle anim's skeleton ref. Then spawns a
SkeletalMeshActor for EACH mesh in the editor world, 300cm apart, with a key
light, and requests one screenshot. Restores nothing (no level save).
"""
import json
import math
import os

import unreal

REPORT = r"E:/GNight/_staging/w94_cmp.json"
OUT = r"E:/GNight/Saved/shots"
NEW_MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
OLD_MESH = "/Game/TempW94cmp/OldV43.OldV43"
NEW_SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton"
OLD_SKEL = "/Game/TempW94cmp/OldSkeleton.OldSkeleton"
IDLE = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"

S = {"errors": [], "phase": "boot"}
_state = {"frame": 0, "phase": "boot", "settle": 0, "actors": []}

SENTINEL = r"E:/GNight/_staging/w94_cmp_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94CMP] second execution ignored")
    raise SystemExit
open(SENTINEL, "w").write("ran")


def save():
    try:
        S["phase"] = _state["phase"]
        with open(REPORT, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def describe(tag, path):
    m = unreal.EditorAssetLibrary.load_asset(path)
    d = {"path": path, "loaded": m is not None}
    if m is None:
        S[tag] = d
        return d
    try:
        b = m.get_bounds()
        d["bounds"] = {"half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
                       "origin": [b.origin.x, b.origin.y, b.origin.z],
                       "sphere": b.sphere_radius}
    except Exception as e:
        d["bounds_exc"] = str(e)[:150]
    try:
        b = m.get_imported_bounds()
        d["imported_bounds"] = {"half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
                                "origin": [b.origin.x, b.origin.y, b.origin.z],
                                "sphere": b.sphere_radius}
    except Exception as e:
        d["imported_exc"] = str(e)[:150]
    for fn, key in (("get_num_lods", "num_lods"), ("get_num_verts", "num_verts"),
                    ("get_num_sections", "num_sections")):
        try:
            if key == "num_verts":
                d[key] = [m.get_num_verts(i) for i in range(m.get_num_lods())]
            elif key == "num_sections":
                d[key] = [m.get_num_sections(i) for i in range(m.get_num_lods())]
            else:
                d[key] = m.get_num_lods()
        except Exception as e:
            d[key + "_exc"] = str(e)[:120]
    try:
        sk = m.get_editor_property("skeleton")
        d["skeleton"] = sk.get_path_name() if sk else None
        rp = sk.get_reference_pose()
        d["bone_names"] = [str(x) for x in rp.get_bone_names()]
    except Exception as e:
        d["skel_exc"] = str(e)[:200]
    try:
        mats = m.get_editor_property("materials")
        d["slots"] = [(str(s.get_editor_property("material_slot_name")),
                       s.get_editor_property("material_interface").get_path_name()
                       if s.get_editor_property("material_interface") else None) for s in mats]
    except Exception as e:
        d["slots_exc"] = str(e)[:200]
    try:
        d["physics"] = m.get_editor_property("physics_asset")
        d["physics"] = d["physics"].get_path_name() if d["physics"] else None
    except Exception as e:
        d["physics_exc"] = str(e)[:150]
    try:
        d["clothing"] = len(m.get_editor_property("mesh_clothing_assets"))
    except Exception as e:
        d["clothing_exc"] = str(e)[:150]
    S[tag] = d
    return d


def on_tick(delta):
    S["frame"] = S.get("frame", 0) + 1
    if _state["phase"] == "boot":
        if S["frame"] < 30:
            save()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        S["editor_world"] = w.get_name() if w else None
        describe("new", NEW_MESH)
        describe("old", OLD_MESH)
        # skeleton comparison
        for tag, p in (("new_skel", NEW_SKEL), ("old_skel", OLD_SKEL)):
            sk = unreal.EditorAssetLibrary.load_asset(p)
            if sk is not None:
                rp = sk.get_reference_pose()
                names = [str(x) for x in rp.get_bone_names()]
                bad = []
                for bn in names:
                    ref = rp.get_ref_bone_pose(bn)
                    sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
                    if any(abs(c - 1.0) > 1e-3 for c in (sc.x, sc.y, sc.z)):
                        bad.append(bn)
                S[tag] = {"bones": len(names), "bad_scales": bad,
                          "names": names,
                          "pelvis": [rp.get_ref_bone_pose("pelvis").translation.x,
                                     rp.get_ref_bone_pose("pelvis").translation.y,
                                     rp.get_ref_bone_pose("pelvis").translation.z] if "pelvis" in names else None}
        # anim skeleton check
        try:
            a = unreal.EditorAssetLibrary.load_asset(IDLE)
            S["idle_skeleton"] = a.get_editor_property("skeleton").get_path_name()
            S["idle_len"] = a.get_play_length()
        except Exception as e:
            S["idle_exc"] = str(e)[:200]
        # spawn both meshes side by side for a render test
        try:
            base = unreal.Vector(0, 4000, 200)
            for tag, path, dx in (("new", NEW_MESH, 0), ("old", OLD_MESH, 400)):
                mesh = unreal.EditorAssetLibrary.load_asset(path)
                act = unreal.EditorLevelLibrary.spawn_actor_from_class(
                    unreal.SkeletalMeshActor, unreal.Vector(base.x + dx, base.y, base.z),
                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
                comp = act.get_component_by_class(unreal.SkeletalMeshComponent)
                comp.set_skeletal_mesh(mesh)
                _state["actors"].append(act)
                S.setdefault("spawned", []).append(tag)
        except Exception as e:
            S["errors"].append("spawn: " + str(e)[:200])
        try:
            light = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PointLight, unreal.Vector(200, 4000, 500), unreal.Rotator(0.0, 0.0, 0.0))
            c = light.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_intensity(3000.0)
            c.set_attenuation_radius(6000.0)
            c.set_cast_shadows(False)
            _state["light"] = light
        except Exception as e:
            S["errors"].append("light: " + str(e)[:150])
        _state["phase"] = "shoot"
        _state["settle"] = 0
        save()
        return

    if _state["phase"] == "shoot":
        _state["settle"] += 1
        if _state["settle"] == 1:
            # camera between the two actors, looking north at both
            cam = unreal.Vector(200, 3700, 250)
            tgt = unreal.Vector(200, 4000, 200)
            rot = unreal.MathLibrary.find_look_at_rotation(cam, tgt)
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            try:
                les.set_level_viewport_camera_info(cam, rot, "")
            except Exception:
                pass
            png = os.path.join(OUT, "w94_cmp.png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shot: " + str(e)[:150])
        pending = os.path.join(OUT, "w94_cmp.png")
        if _state["settle"] > 5 and os.path.exists(pending):
            S["shot_bytes"] = os.path.getsize(pending)
            _state["phase"] = "done"
        elif _state["settle"] > 600:
            S["errors"].append("cmp shot never appeared")
            _state["phase"] = "done"
        save()
        return
    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    import traceback
    print("[W94CMP] register failed: %s" % traceback.format_exc()[:400])
