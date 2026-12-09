# -*- coding: utf-8 -*-
r"""w20 levelmats fix lane, PART B -- repair the 14 Content/Art/LevelMats materials.

MEASURED DEFECT (w19 editor wave, 2026-12-10): every TextureSampleParameter2D in the 14
generated LevelMats left `sampler_type` at its Color default, so PCD3D_SM6 refused them
("Sampler type is Color, should be Normal / Linear Color") and the engine substituted the
Default Material in game.  Generator omission proven in
`_staging/build/ingest_level_materials.py` (no sampler_type write anywhere).

This script, per material:
  load -> walk expressions -> read each node's texture + sampler_type ->
  compute the desired sampler type from the texture asset's own name (lowercased) ->
  set only when it differs -> recompile_material -> save_asset -> re-read and record.

The mapping MUST stay byte-identical to `sampler_type_for` in
`_staging/build/ingest_level_materials.py` and to the Part C verifier:
    "_normal"                                  -> SAMPLERTYPE_NORMAL
    _metalness/_roughness/_ambientocclusion/
    _displacement/_height                      -> SAMPLERTYPE_LINEAR_COLOR
    otherwise                                  -> SAMPLERTYPE_COLOR

Run through `_staging/roadmap/w19/w19_run.ps1` with
  -Stage level_frames -ScriptPath <this> -Tag w20_lmats
  -Marker 'W20 LMATS DONE' -PassPattern 'W20 LMATS VERDICT:\s*PASS' -Env @{ W20_LMATS = '1' }
NOTE: part B's in-process recompile is NOT compile proof on its own -- Part C (fresh process
re-read) and Part D (fresh-process level_frames logs, no `Failed to compile Material`) are.
"""

import json
import os
import sys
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
OUT_JSON = "E:/GNight/_staging/roadmap/w20/fix_result.json"


def log(msg=""):
    line = "W20 FIX " + str(msg) if msg and not str(msg).startswith("W20 ") else str(msg)
    try:
        unreal.log(line)
    except Exception:                                     # noqa: BLE001
        print(line)


def sampler_type_for(texture_name):
    """The MaterialSamplerType a TextureSampleParameter2D must declare for this texture.

    Keep this mapping identical to `sampler_type_for` in
    `_staging/build/ingest_level_materials.py` (Part A) and
    `_staging/roadmap/w20/verify_levelmat_samplers.py` (Part C).
    """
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


def node_state(expr):
    """(texture_name_or_None, sampler_name_or_None, sampler_enum_or_None), or None if unreadable."""
    try:
        tex = expr.get_editor_property("texture")
    except Exception:                                     # noqa: BLE001
        return None
    try:
        sampler = expr.get_editor_property("sampler_type")
    except Exception:                                     # noqa: BLE001
        return None
    if tex is None:
        return None
    try:
        tex_name = str(tex.get_name())
    except Exception:                                     # noqa: BLE001
        tex_name = str(tex)
    return (tex_name, enum_name(sampler), sampler)


def main():
    records = []
    total_changed = 0
    fixed_materials = 0
    saved_count = 0
    compiled_failures = []

    mel = unreal.MaterialEditingLibrary
    eal = unreal.EditorAssetLibrary

    for name in MATERIALS:
        path = "%s/%s" % (MAT_ROOT, name)
        rec = {"material": name, "path": path, "loaded": False, "nodes": 0,
               "changed": 0, "compiled_ok": False, "compile_errors": [],
               "saved": False, "nodes_after": []}
        try:
            mat = unreal.load_asset(path)
            if mat is None:
                log("name=%s LOAD FAILED path=%s" % (name, path))
                records.append(rec)
                continue
            rec["loaded"] = True
            errors_before = []
            try:
                expr_list = mel.get_material_expressions(mat)
            except Exception as exc:                      # noqa: BLE001
                log("name=%s GET EXPRESSIONS FAILED %s: %s"
                    % (name, type(exc).__name__, exc))
                records.append(rec)
                continue

            changed = 0
            for expr in expr_list:
                state = node_state(expr)
                if state is None:
                    continue
                tex_name, current_name, current_enum = state
                desired = sampler_type_for(tex_name)
                rec["nodes"] += 1
                if current_enum != desired:
                    try:
                        expr.set_editor_property("sampler_type", desired)
                        changed += 1
                        log("name=%s node=%s sampler %s -> %s"
                            % (name, tex_name, current_name, enum_name(desired)))
                    except Exception as exc:              # noqa: BLE001
                        log("name=%s SET FAILED node=%s %s: %s"
                            % (name, tex_name, type(exc).__name__, exc))
                rec["nodes_after"].append({
                    "texture": tex_name,
                    "sampler_before": current_name,
                    "sampler_desired": enum_name(desired),
                })

            rec["changed"] = changed
            total_changed += changed

            try:
                errs = mel.recompile_material(mat)
                err_list = [str(e) for e in errs] if errs is not None else []
                rec["compile_errors"] = err_list
                rec["compiled_ok"] = len(err_list) == 0
            except Exception as exc:                      # noqa: BLE001
                rec["compile_errors"] = ["EXCEPTION %s: %s" % (type(exc).__name__, exc)]
                log("name=%s RECOMPILE EXCEPTION %s: %s"
                    % (name, type(exc).__name__, exc))

            try:
                rec["saved"] = bool(eal.save_asset(path, only_if_is_dirty=False))
            except Exception as exc:                      # noqa: BLE001
                log("name=%s SAVE EXCEPTION %s: %s" % (name, type(exc).__name__, exc))

            # Re-read the property after the save request, from the same in-memory object.
            after = []
            if rec["loaded"]:
                try:
                    mat2 = unreal.load_asset(path)
                    for expr in mel.get_material_expressions(mat2):
                        state = node_state(expr)
                        if state is None:
                            continue
                        after.append({"texture": state[0], "sampler": state[1]})
                except Exception as exc:                  # noqa: BLE001
                    log("name=%s RE-READ EXCEPTION %s: %s"
                        % (name, type(exc).__name__, exc))
            rec["nodes_after_final"] = after

            if rec["loaded"] and rec["compiled_ok"] and rec["saved"]:
                fixed_materials += 1
            if rec["saved"]:
                saved_count += 1
            if not rec["compiled_ok"]:
                compiled_failures.append(name)

            log("name=%s nodes=%d changed=%d compiled_ok=%s saved=%s errors=%d"
                % (name, rec["nodes"], changed, str(rec["compiled_ok"]).lower(),
                   str(rec["saved"]).lower(), len(rec["compile_errors"])))
            records.append(rec)
        except Exception as exc:                          # noqa: BLE001
            log("name=%s UNHANDLED %s: %s" % (name, type(exc).__name__, exc))
            log(traceback.format_exc())
            records.append(rec)

    payload = {
        "script": "fix_levelmat_samplers.py",
        "materials_expected": len(MATERIALS),
        "fixed_materials": fixed_materials,
        "saved": saved_count,
        "nodes_changed": total_changed,
        "compiled_failures": compiled_failures,
        "records": records,
    }
    try:
        with open(OUT_JSON, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
        log("wrote %s" % OUT_JSON)
    except Exception as exc:                              # noqa: BLE001
        log("JSON WRITE FAILED %s: %s" % (type(exc).__name__, exc))

    ok = (fixed_materials == len(MATERIALS) and saved_count == len(MATERIALS)
          and not compiled_failures)
    verdict = "PASS" if ok else "FAIL"
    log("W20 LMATS VERDICT: %s fixed_materials=%d nodes_changed=%d saved=%d compiled_failures=%d"
        % (verdict, fixed_materials, total_changed, saved_count, len(compiled_failures)))
    if not ok:
        for rec in records:
            if rec["compile_errors"]:
                for e in rec["compile_errors"][:4]:
                    log("  compile error %s: %s" % (rec["material"], e))
    log("W20 LMATS DONE")
    return 0 if ok else 1


if __name__ == "__main__" or os.environ.get("W20_LMATS"):
    try:
        main()
    except Exception:                                     # noqa: BLE001
        log("FATAL " + traceback.format_exc())
        log("W20 LMATS VERDICT: FAIL fatal=1")
        log("W20 LMATS DONE")
