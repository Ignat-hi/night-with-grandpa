"""W35 probe8: separate two questions probe7 could not.

probe7 measured, in one session with import_animations=False:
  cm36    half=(35.62,25.83,96.03) origin=(1.27,0.53,93.54) PASS  scales_ok=True
  cm29    half=(35.62,96.03,25.83) origin=(1.27,93.54,-0.53)      bad=[['root',100]]
  cmanim  half=(49.22,66.17,162.55) origin=(0,18.68,172.03)       scales_ok=True
  cmanim2 half=(49.22,162.55,66.17) origin=(0,172.03,-18.68)      scales_ok=True
  cmanim3 half=(49.22,66.17,162.55) origin=(0,18.68,172.03)       scales_ok=True

Two facts and one doubt:
  * every anim-bearing file has all 25 ref-bone scales 1.0 and composed spine_02 118.12
    -- which IS the defect criterion the cloth fix has to meet;
  * cmanim3 (GN_Endo NODE R -> -90) is byte-for-byte-equivalent in its READING to cmanim
    (node R ~0), so the node R is IGNORED wherever animation data is present;
  * the doubt: `SkeletalMesh.get_bounds()` semantics for an ANIMATION-BEARING import are
    not pinned in this project. The three anim variants are each "bigger" than the live
    control by a DIFFERENT factor (49.22/35.62, 162.55/96.03 ...), which is what a union
    over an animation's motion range looks like, not what a single rotated pose looks like.

So probe8 stops trusting get_bounds() and asks the questions the defect actually turns on:

  Q1  does the file's animation data become ASSETS with import_animations=False?  (list)
  Q2  with import_animations=True, what are the anim assets CALLED?  (naming rule)
  Q3  does every imported anim's FRAME-0 POSE agree with the skeleton's REF POSE?
      This is the semantic gate: an anim that disagrees with its own ref pose in SCALE is
      exactly the 100x defect, and one that disagrees in TRANSLATION is the metre/cm half.

GATE (per anim): max |frame0_scale - 1.0| <= 0.01  AND  max |frame0_scale - ref_scale| <= 0.01
Reported, not gated: max |frame0_translation - ref_translation| per anim, per watched bone
(a locomotion cycle legitimately moves the limbs; a REST pose does not move root/GN_Endo).

save=False.  Nothing persists.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe8.json"
DEST = "/Game/TempW35h"
B = r"E:\GNight\_staging\blender\out"

LIVE_BONES = ["GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03",
              "neck", "head", "jaw", "clavicle_L", "upperarm_L", "forearm_L",
              "hand_L", "fingers_L", "clavicle_R", "upperarm_R", "forearm_R",
              "hand_R", "fingers_R", "thigh_L", "shin_L", "foot_L", "thigh_R",
              "shin_R", "foot_R"]
WATCH = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")

VARIANTS = [
    ("cm36", B + r"\GN_Grandpa_v43_cm36.fbx", "GOOD mesh+skeleton control, no anim data"),
    ("cmanim", B + r"\GN_Grandpa_v43_cmanim.fbx",
     "ORIG anims, Endo R curve=-90 S=1 T=cm; node R ignored"),
    ("cmanim2", B + r"\GN_Grandpa_v43_cmanim2.fbx",
     "ORIG anims, Endo R curve->0 (cm36-consistent)"),
    ("cmanim3", B + r"\GN_Grandpa_v43_cmanim3.fbx",
     "ORIG anims, Endo NODE R->-90 (expected: ignored)"),
]

res = {"variants": {}, "errors": []}


def out(m):
    unreal.log("[W38] " + str(m))
    print("[W38] " + str(m), flush=True)


def ivec(v, n=3):
    try:
        return [round(float(getattr(v, a)), 4) for a in ("x", "y", "z")[:n]]
    except Exception:  # noqa: BLE001
        return None


def props_of(o):
    p = {}
    try:
        s = o.get_editor_property("model")
        return s
    except Exception:  # noqa: BLE001
        return p


def do_import(fbx, name, with_anims):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", with_anims)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    smi = ui.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        try:
            smi.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s.%s: %s" % (name, prop, type(exc).__name__))
    try:
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    except Exception:  # noqa: BLE001
        pass
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])


def refpose_read(skel):
    v = {}
    rp = skel.get_reference_pose()
    names = [str(x) for x in rp.get_bone_names()]
    v["bone_count"] = len(names)
    v["names_match_live"] = (names == LIVE_BONES)
    v["ref"] = {}
    bad = []
    chain = 0.0
    for bn in names:
        try:
            t = rp.get_ref_bone_pose(bn)
            s = t.scale3d if hasattr(t, "scale3d") else t.scale
            smax = max(abs(s.x), abs(s.y), abs(s.z))
            if abs(smax - 1.0) > 0.01:
                bad.append((str(bn), round(smax, 4)))
            if str(bn) in WATCH:
                v["ref"][str(bn)] = {"t": ivec(t.translation), "s": ivec(s)}
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("refpose.%s: %s" % (bn, type(exc).__name__))
    v["bad_scales"] = bad
    for b in ("pelvis", "spine_01", "spine_02"):
        if b in v["ref"] and v["ref"][b]["t"]:
            chain += abs(v["ref"][b]["t"][1])
    v["composed_spine02_cm"] = round(chain, 2)
    return v


def anim_read(anim, ref):
    a = {"name": str(anim.get_name()), "path": str(anim.get_path_name())}
    try:
        a["length"] = round(float(anim.get_play_length()), 4)
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("length.%s: %s" % (a["name"], type(exc).__name__))
    try:
        a["frames"] = int(anim.get_editor_property("number_of_sampled_frames"))
    except Exception:  # noqa: BLE001
        pass
    try:
        opts = unreal.AnimPoseEvaluationOptions()
        pose = unreal.AnimationLibrary.get_anim_pose_at_frame(anim, 0, opts)
        dS, dT = 0.0, {}
        for bn in WATCH:
            try:
                p = pose.get_ref_bone_pose(bn)
            except Exception:  # noqa: BLE001
                continue
            s = p.scale3d if hasattr(p, "scale3d") else p.scale
            smax = max(abs(s.x), abs(s.y), abs(s.z))
            dS = max(dS, abs(smax - 1.0))
            if bn in ref and ref[bn]["s"]:
                dS = max(dS, abs(smax - max(abs(ref[bn]["s"][i]) for i in range(3))))
            if bn in ref and ref[bn]["t"] and p.translation:
                dt = [round(float(p.translation.__getattribute__(ax))
                            - ref[bn]["t"][i], 4)
                      for i, ax in enumerate(("x", "y", "z"))]
                dT[bn] = {"f0_t": ivec(p.translation), "ref_t": ref[bn]["t"], "delta": dt}
        a["max_scale_delta"] = round(dS, 6)
        a["translation_vs_ref"] = dT
        a["gate_scales_agree"] = (dS <= 0.01)
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("pose.%s: %s: %s" % (a["name"], type(exc).__name__, exc))
    return a


def mesh_bounds(mesh):
    try:
        b = mesh.get_bounds()
        e, o = b.box_extent, b.origin
        return {"half": (round(e.x, 2), round(e.y, 2), round(e.z, 2)),
                "origin": (round(o.x, 2), round(o.y, 2), round(o.z, 2))}
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("bounds: %s" % type(exc).__name__)
        return None


try:
    live = unreal.load_asset("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")
    res["live_control"] = mesh_bounds(live)
    out("LIVE CONTROL half=%s origin=%s" % (res["live_control"]["half"],
                                            res["live_control"]["origin"]))
except Exception as exc:  # noqa: BLE001
    res["errors"].append("live: %s: %s" % (type(exc).__name__, exc))

ead = unreal.EditorAssetLibrary

for tag, fbx, desc in VARIANTS:
    for with_anims in (False, True):
        label = "%s_a%d" % (tag, 1 if with_anims else 0)
        name = "Probe_W35H_" + label
        out("--- %s anims=%s : %s" % (tag, with_anims, desc))
        v = {"desc": desc, "fbx": fbx, "with_anims": with_anims}
        try:
            do_import(fbx, name, with_anims)
            paths = [str(x) for x in ead.list_assets(DEST, True, False)]
            mine = [p for p in paths if ("." + name) in p or name + "_Skeleton" in p]
            mesh = skel = None
            anims = []
            for p in mine:
                o = ead.load_asset(p)
                if p.endswith("." + name):
                    mesh = o
                elif o is not None and isinstance(o, unreal.SkeletalMesh):
                    mesh = o
                elif o is not None and isinstance(o, unreal.Skeleton):
                    skel = o
                elif o is not None and isinstance(o, unreal.AnimSequence):
                    anims.append(o)
            v["mesh"] = mesh is not None
            v["skel"] = skel is not None
            v["anim_count"] = len(anims)
            v["anim_names"] = sorted(str(a.get_name()) for a in anims)
            v["assets_seen"] = sorted(mine)
            if mesh is not None:
                v["bounds"] = mesh_bounds(mesh)
            if skel is not None:
                v.update(refpose_read(skel))
                v["anims"] = [anim_read(a, v.get("ref", {})) for a in anims]
            out("  anims_imported=%d names=%s" % (v["anim_count"], v["anim_names"]))
            out("  scales_ok=%s composed=%s bounds=%s" % (
                not v.get("bad_scales"), v.get("composed_spine02_cm"), v.get("bounds")))
            for a in v.get("anims", []):
                out("    %-34s len=%-7s frames=%-4s max_dscale=%-10s gate=%s" % (
                    a.get("name"), a.get("length"), a.get("frames"),
                    a.get("max_scale_delta"), a.get("gate_scales_agree")))
                for bn, d in (a.get("translation_vs_ref") or {}).items():
                    out("       %-10s f0=%s ref=%s delta=%s" % (bn, d["f0_t"],
                                                                 d["ref_t"], d["delta"]))
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s import: %s: %s" % (label, type(exc).__name__, exc))
            out("  %s FAILED %s" % (label, exc))
        res["variants"][label] = v

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("PROBE_W35H_DONE wrote %s" % OUT)
