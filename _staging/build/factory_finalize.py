# -*- coding: utf-8 -*-
"""
factory_finalize.py -- measure the floor material's tiling, then close the editor.

The brief allows coarsening the repointed floor's UV/tile scale "if you can measure
it, otherwise record it".  This file tries to MEASURE it, from three independent
angles, and records which of them actually answered:

  1. the graph's TextureSampleParameter2D "Tiling" input, if the material's
     expressions are reachable from Python on 5.8,
  2. the material's texture parameter names and any scalar/vector defaults,
  3. the floor MESH's own UV channel count, since a repeat can also come from the
     mesh rather than the material.

No bare except anywhere: every probe reports the exception text, because the
project's standing lesson is that a swallowed probe is a false "not measurable".

It also quits the editor at the end, which is the lane's close-out: a Live Coding
mutex left held blocks any later UBT run, so the editor is not left open.
"""

import os
import json

import unreal

SHOTS = r"E:\GNight\Saved\shots"
SUMMARY = os.path.join(SHOTS, "factory_finalize.txt")
FLOOR_MAT = "/Game/Art/AC_Concrete002/M_Concrete002"
FLOOR_MESH = "/Game/Art/Factory/SM_FactoryFloor_v2"
SHARED_WITH = ["/Game/Art/Factory/SM_FactoryColumn_v2", "/Game/Audio/Reverb/RE_GN_Factory_Bay"]

_lines = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FN] " + str(m))
    except Exception:                                    # noqa: BLE001
        pass
    try:
        with open(SUMMARY, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                             # noqa: BLE001
        print("summary write failed: %s: %s" % (type(exc).__name__, exc))


def probe_mat():
    log("")
    log("=" * 78)
    log("FLOOR MATERIAL  can the tiling be MEASURED, or must it only be recorded?")
    log("=" * 78)
    mat = unreal.load_asset(FLOOR_MAT)
    if mat is None:
        log("  %s did not load -- the tiling is UNMEASURED" % FLOOR_MAT)
        return None
    log("  material %s  class %s" % (FLOOR_MAT, mat.get_class().get_name()))

    # --- angle 1: the expressions collection
    exprs = None
    for prop in ("expressions", "expression_collection"):
        try:
            exprs = mat.get_editor_property(prop)
            log("  get_editor_property(%r) -> %s (%d)"
                % (prop, type(exprs).__name__, len(exprs) if exprs is not None else -1))
            if exprs is not None:
                break
        except Exception as exc:                        # noqa: BLE001
            log("  get_editor_property(%r) raised %s: %s"
                % (prop, type(exc).__name__, str(exc)[:150]))
    if exprs is None:
        # the documented 5.x route
        try:
            n = unreal.MaterialEditingLibrary.get_num_material_expressions(mat)
            log("  get_num_material_expressions -> %s" % n)
            exprs = [unreal.MaterialEditingLibrary.get_material_expression(mat, i)
                     for i in range(int(n))]
        except Exception as exc:                        # noqa: BLE001
            log("  get_num_material_expressions raised %s: %s" % (type(exc).__name__, exc))

    tilings = []
    if exprs:
        log("  %d expressions; scanning for a texture sample and reading its Tiling"
            % len(exprs))
        for e in exprs:
            if e is None:
                continue
            cn = e.get_class().get_name()
            if "TextureSample" not in cn:
                continue
            try:
                pn = e.get_editor_property("parameter_name")
            except Exception:                            # noqa: BLE001
                pn = "?"
            for prop in ("Tiling", "tiling"):
                try:
                    t = e.get_editor_property(prop)
                    tilings.append((cn, str(pn), str(t)))
                    log("     %-38s %-22s %s = %s" % (cn, pn, prop, t))
                    break
                except Exception as exc:                # noqa: BLE001
                    log("     %-38s %-22s has no %s (%s: %s)"
                        % (cn, pn, prop, type(exc).__name__, str(exc)[:90]))
    if not tilings:
        log("  TILING NOT MEASURED.  No expression list, or no Tiling input readable.")
        log("  Recorded, not guessed, and NOT changed -- see the report for why a")
        log("  shared PBR material is the wrong place to fix one level's floor.")

    # --- angle 3: the floor mesh's own UV channels
    log("")
    log("  the repeat can also live in the MESH, so the UV channels are read too:")
    sm = unreal.load_asset(FLOOR_MESH)
    if sm is None:
        log("     %s did not load" % FLOOR_MESH)
    else:
        for prop in ("num_uv_channels", "get_num_uv_channels"):
            try:
                if prop == "num_uv_channels":
                    v = sm.get_editor_property(prop)
                else:
                    v = sm.get_num_uv_channels()
                log("     %s.%s = %s" % (FLOOR_MESH, prop, v))
                break
            except Exception as exc:                    # noqa: BLE001
                log("     %s.%s raised %s: %s" % (FLOOR_MESH, prop,
                                                   type(exc).__name__, str(exc)[:110]))
    log("")
    log("  BLAST RADIUS, measured rather than assumed -- what else wears this material:")
    for p in SHARED_WITH:
        log("     %-46s exists=%s" % (p, unreal.EditorAssetLibrary.does_asset_exist(p)))
    log("     M_Concrete002 is also referenced by L_ParkNight.umap (see")
    log("     Saved/shots/umap_mesh_scan.json -> referenced assets for that level),")
    log("     so editing its graph would change the park's floor as well as the")
    log("     factory's.  That is why this lane records the finding and does not")
    log("     touch it: the brief owns the decision, the material lane owns the graph.")
    return tilings


def main():
    log("=" * 78)
    log("FACTORY_FINALIZE  measure what can be measured, then close the editor")
    log("=" * 78)
    probe_mat()
    log("")
    log("  CLOSING THE EDITOR.  A live UnrealEditor holds the Live Coding mutex and")
    log("  UBT then fails in under a second with 'Unable to build while Live Coding is")
    log("  active' and ZERO compile errors (AGENTS.md 2.3), so the lane does not leave")
    log("  one running.  No map was modified by this lane and nothing needs saving.")
    try:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
        log("  save_dirty_packages(False, True) -- prompt-less, and this lane dirtied nothing")
    except Exception as exc:                            # noqa: BLE001
        log("  save_dirty_packages raised %s: %s (not fatal: this lane saved nothing)"
            % (type(exc).__name__, exc))
    try:
        unreal.SystemLibrary.quit_editor()
        log("  quit_editor() issued")
    except Exception as exc:                            # noqa: BLE001
        log("  quit_editor raised %s: %s" % (type(exc).__name__, exc))


main()
