# -*- coding: utf-8 -*-
r"""w20 levelmats fix lane, PART C -- persistence proof in a fresh editor process.

Loads each of the 14 `/Game/Art/LevelMats/M_*` assets and reads every
TextureSampleParameter2D node's `texture` + `sampler_type` from the SAVED asset.

Verdict PASS only if, for every node with a readable non-null texture:
  * texture name contains "_normal"                 -> sampler == SAMPLERTYPE_NORMAL
  * texture name contains _metalness/_roughness/
    _ambientocclusion/_displacement/_height         -> sampler == SAMPLERTYPE_LINEAR_COLOR
  * otherwise                                       -> sampler == SAMPLERTYPE_COLOR
and no node has a missing texture, and every material loads, and at least one node exists.

The mapping is byte-identical to `sampler_type_for` in
`_staging/build/ingest_level_materials.py` and `_staging/roadmap/w20/fix_levelmat_samplers.py`.

Run through `_staging/roadmap/w19/w19_run.ps1` with
  -Stage level_frames -ScriptPath <this> -Tag w20_lmats_verify
  -Marker 'W20 VERIFY DONE' -PassPattern 'W20 VERIFY VERDICT:\s*PASS' -Env @{ W20_VERIFY = '1' }
"""

import json
import os
import traceback

import unreal

MATERIALS = [
    "M_Home_Ceiling",
    "M_Home_Courtyard",
    "M_Home_Curtain_Fabric",
    "M_Home_Floor",
    "M_Home_Floor_Wet",
    "M_Home_Metal",
    "M_Home_Metal_Brass",
    "M_Home_Metal_Painted",
    "M_Home_Roof",
    "M_Home_Walls",
    "M_Home_Well",
    "M_Home_Wood",
    "M_Tower_Concrete",
    "M_Tower_Metal",
]

MAT_ROOT = "/Game/Art/LevelMats"
OUT_JSON = "E:/GNight/_staging/roadmap/w20/verify_result.json"


def log(msg=""):
    line = str(msg)
    try:
        unreal.log(line)
    except Exception:                                     # noqa: BLE001
        print(line)


def sampler_type_for(texture_name):
    name = str(texture_name).lower()
    if "_normal" in name:
        return unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    if any(token in name for token in ("_metalness", "_roughness", "_ambientocclusion",
                                       "_displacement", "_height")):
        return unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    return unreal.MaterialSamplerType.SAMPLERTYPE_COLOR


def enum_name(value):
    try:
        return str(value).split(".")[-1].split(":")[-1].strip(" <>")
    except Exception:                                     # noqa: BLE001
        return str(value)


def main():
    mel = unreal.MaterialEditingLibrary
    records = []
    nodes = 0
    bad = 0
    missing_texture = 0
    unreadable = 0
    load_failures = []

    for name in MATERIALS:
        path = "%s/%s" % (MAT_ROOT, name)
        rec = {"material": name, "loaded": False, "nodes": [], "load_error": None}
        try:
            mat = unreal.load_asset(path)
        except Exception as exc:                          # noqa: BLE001
            mat = None
            rec["load_error"] = "%s: %s" % (type(exc).__name__, exc)
        if mat is None:
            load_failures.append(name)
            rec["load_error"] = rec["load_error"] or "load_asset returned None"
            log("asset=%s LOAD FAILED %s" % (name, rec["load_error"]))
            records.append(rec)
            continue
        rec["loaded"] = True

        try:
            expressions = mel.get_material_expressions(mat)
        except Exception as exc:                          # noqa: BLE001
            log("asset=%s GET EXPRESSIONS FAILED %s: %s"
                % (name, type(exc).__name__, exc))
            unreadable += 1
            records.append(rec)
            continue

        for i, expr in enumerate(expressions):
            try:
                tex = expr.get_editor_property("texture")
            except Exception:                             # noqa: BLE001
                continue
            try:
                sampler = expr.get_editor_property("sampler_type")
            except Exception:                             # noqa: BLE001
                continue
            if tex is None:
                missing_texture += 1
                bad += 1
                log("asset=%s expr=%d texture=None sampler=%s BAD"
                    % (name, i, enum_name(sampler)))
                rec["nodes"].append({"expr": i, "texture": None,
                                     "sampler": enum_name(sampler), "ok": False})
                continue
            try:
                tex_name = str(tex.get_name())
            except Exception:                             # noqa: BLE001
                tex_name = str(tex)
            desired = sampler_type_for(tex_name)
            ok = (sampler == desired)
            if not ok:
                bad += 1
            nodes += 1
            log("asset=%s expr=%d texture=%s sampler=%s desired=%s %s"
                % (name, i, tex_name, enum_name(sampler), enum_name(desired),
                   "OK" if ok else "BAD"))
            rec["nodes"].append({"expr": i, "texture": tex_name,
                                 "sampler": enum_name(sampler),
                                 "desired": enum_name(desired), "ok": ok})
        records.append(rec)

    payload = {
        "script": "verify_levelmat_samplers.py",
        "materials_expected": len(MATERIALS),
        "materials_loaded": len(MATERIALS) - len(load_failures),
        "load_failures": load_failures,
        "nodes": nodes,
        "bad": bad,
        "missing_texture": missing_texture,
        "unreadable_materials": unreadable,
        "records": records,
    }
    try:
        with open(OUT_JSON, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
        log("wrote %s" % OUT_JSON)
    except Exception as exc:                              # noqa: BLE001
        log("JSON WRITE FAILED %s: %s" % (type(exc).__name__, exc))

    ok = (not load_failures and unreadable == 0 and bad == 0 and nodes > 0)
    verdict = "PASS" if ok else "FAIL"
    log("W20 VERIFY VERDICT: %s nodes=%d bad=%d missing_texture=%d load_failures=%d"
        % (verdict, nodes, bad, missing_texture, len(load_failures)))
    log("W20 VERIFY DONE")
    return 0 if ok else 1


if __name__ == "__main__" or os.environ.get("W20_VERIFY"):
    try:
        main()
    except Exception:                                     # noqa: BLE001
        log("FATAL " + traceback.format_exc())
        log("W20 VERIFY VERDICT: FAIL fatal=1")
        log("W20 VERIFY DONE")
