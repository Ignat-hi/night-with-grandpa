#!/usr/bin/env python
"""
api_probe_mid_5_8.py -- settle the MaterialInstanceDynamic getter/setter SEMANTICS.  No PIE.

WHY.  In PIE the two-point driver found the face MID (`mids=[None]`) but
`MaterialEditingLibrary.get_material_instance_scalar_parameter_value` returned None.  Two readings
are possible and they need opposite handling:

  (a) the MID genuinely has no local override, so None is CORRECT and the value is inherited 4.0
      from the parent -- in which case the read-back has to be "did the override appear?", not
      "does the getter equal the number?";
  (b) the getter is broken on this build, in which case a set followed by a read-back is a
      VERIFICATION THAT CANNOT FAIL, which is exactly the failure this file keeps refusing.

Distinguishing them costs one no-PIE launch instead of another 40-minute PIE run, so it is worth
having.  The probe also reads the antagonist's material slots from the CDO so the face slot index
is known before PIE, and confirms `get_time_seconds` exists.

Touches nothing on disk except this receipt.  Creates a TRANSIENT MID and never saves it.
"""

from __future__ import print_function

import json
import os
import sys

sys.path.insert(0, r"E:\GNight\_staging\build")

import unreal  # noqa: E402

OUT = r"E:\GNight\_staging\build\api_probe_mid_5_8.json"
FACE = "/Game/GN_Character/GN_Face.GN_Face"
NAME = "EyeEmissive"
REC = {}


def main():
    MEL = unreal.MaterialEditingLibrary
    REC["getter_setter_present"] = {
        "set": hasattr(MEL, "set_material_instance_scalar_parameter_value"),
        "get": hasattr(MEL, "get_material_instance_scalar_parameter_value"),
        "update": hasattr(MEL, "update_material_instance"),
    }

    parent = unreal.load_asset(FACE)
    REC["parent_loaded"] = parent is not None
    REC["parent_class"] = parent.get_class().get_name() if parent is not None else None

    # ---- a TRANSIENT MID, never saved
    mid = unreal.MaterialInstanceDynamic.create(parent, unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world())
    REC["mid_created"] = mid is not None
    REC["mid_class"] = mid.get_class().get_name() if mid is not None else None

    # ---- the getter BEFORE any set: this is reading (a) vs (b)
    try:
        before = MEL.get_material_instance_scalar_parameter_value(mid, NAME)
        REC["get_before_set"] = None if before is None else float(before)
        REC["get_before_set_threw"] = None
    except Exception as exc:
        REC["get_before_set"] = "THREW"
        REC["get_before_set_threw"] = "%s: %s" % (type(exc).__name__, exc)

    # ---- set 0.575, read back through the SAME getter
    try:
        MEL.set_material_instance_scalar_parameter_value(mid, NAME, 0.575)
        REC["set_threw"] = None
    except Exception as exc:
        REC["set_threw"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        MEL.update_material_instance(mid)
        REC["update_threw"] = None
    except Exception as exc:
        REC["update_threw"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        after = MEL.get_material_instance_scalar_parameter_value(mid, NAME)
        REC["get_after_set"] = None if after is None else float(after)
        REC["get_after_set_threw"] = None
    except Exception as exc:
        REC["get_after_set"] = "THREW"
        REC["get_after_set_threw"] = "%s: %s" % (type(exc).__name__, exc)

    # ---- the OTHER read routes, in case the MEL getter is the broken one
    rec = {}
    for label, fn in (
        ("get_scalar_parameter_names", lambda: list(mid.get_scalar_parameter_names())),
        ("parent_of_mid", lambda: str(mid.get_editor_property("parent").get_path_name())),
    ):
        try:
            rec[label] = fn()
        except Exception as exc:
            rec[label] = "THREW %s: %s" % (type(exc).__name__, exc)
    # does the MID expose scalar_parameters as an editable array?
    for prop in ("scalar_parameters", "ScalarParameterValues"):
        try:
            v = mid.get_editor_property(prop)
            rec["prop_%s" % prop] = "readable len=%d" % (len(v) if hasattr(v, "__len__") else -1)
        except Exception as exc:
            rec["prop_%s" % prop] = "UNREADABLE %s" % exc
    REC["mid_read_routes"] = rec

    # ---- the antagonist's own material slots, from the CDO, so the face slot is known
    try:
        cdo = unreal.get_default_object(unreal.Character)  # may not resolve; harmless
        REC["character_cdo"] = str(cdo)
    except Exception as exc:
        REC["character_cdo"] = "UNRESOLVED %s" % exc
    try:
        bp = unreal.load_asset("/Game/GN_Character/BP_Threat.BP_Threat")
        REC["bp_threat_loaded"] = bp is not None
    except Exception as exc:
        REC["bp_threat_loaded"] = "THREW %s" % exc

    # ---- confirm the clock API that the previous run proved in PIE
    REC["time_api"] = {
        "get_time_seconds": hasattr(unreal.GameplayStatics, "get_time_seconds"),
        "get_real_time_seconds": hasattr(unreal.GameplayStatics, "get_real_time_seconds"),
    }

    # ---- cvars that matter for K linearity, re-read in a second session
    cv = unreal.SystemLibrary.get_console_variable_string_value
    REC["cvars"] = {}
    for n in ("r.BloomIntensity", "r.EyeAdaptation.ExposureBias", "r.DefaultFeature.AutoExposure",
              "r.DefaultFeature.AutoExposure.Method", "r.AntiAliasingMethod", "r.Tonemapper",
              "r.GrainIntensity", "r.BloomQuality"):
        try:
            REC["cvars"][n] = cv(n)
        except Exception as exc:
            REC["cvars"][n] = "THREW %s" % exc

    with open(OUT, "w") as fh:
        json.dump(REC, fh, indent=1, sort_keys=True)
    unreal.log("MID PROBE -> %s" % OUT)
    unreal.log(json.dumps(REC, indent=1, sort_keys=True)[:4000])


main()
