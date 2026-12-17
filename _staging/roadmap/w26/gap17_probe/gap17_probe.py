# -*- coding: utf-8 -*-
r"""
gap17_probe.py -- w26 GAP-17 residual probe (READ-ONLY, one editor session).

WHY THIS EXISTS
---------------
GAP-17's warning triage (_staging/roadmap/w24/audits/gap17_warning_triage.md) and the
w25 level-frame verdicts (_staging/roadmap/w25/w25_level_frames_verdicts.md section 4)
leave five measurements open that only the live editor can take, because they are
about the PLACED actors and the live asset properties rather than about source or a
log:

  1. L_FactoryNight grey floor -- WHICH actor(s) can be the visible floor, what mesh
     do they draw, what material does each mesh slot carry, and what per-actor
     component override_materials entries sit on top of them.  The 2026-10 w17
     attribution to `affected_engine=6` was never tied to a floor actor, and
     author_factory_materials.py itself records that the floor "demonstrably has"
     override_materials which no asset-only audit can see.
  2. M_Tower_Glass_Grime on Nanite -- the material's blend mode / shading model /
     two-sided flag, and the two meshes that produce the 38 x
     `Invalid material [M_Tower_Glass_Grime] used on Nanite static mesh ... Only
     opaque or masked blend modes are currently supported` LogStaticMesh warning:
     do these meshes actually carry Nanite enabled, and which slot index holds
     M_Tower_Glass_Grime?
  3. L_HomeDawn BP_Threat_C_0 rotation -- live roll/pitch/yaw/scale against the
     w19 finding (roll=180.0, pitch=0.0, yaw=180.0 vs intent_stage_yaw=-50.8).
  4. L_FactoryNight six spotlights -- live rotation + LightComponent properties of
     every `AAA_Task_*` actor, to judge whether pitch=-62 is the authored downward
     aim and whether intensity/cone/colour match art_pass_factory_v2.py.
  5. L_ParkNight rotator census -- EVERY actor, non-zero pitch/roll reported, to
     replace the w19 "scanned=0" vacuous scan; plus PlayerStart_0/1 labels and
     locations.

Everything is READ-ONLY: no save API is called, no actor/asset is modified, and the
only file this script writes is `gap17_probe_result.json` beside itself.

HOW IT RUNS
-----------
Under `-ExecutePythonScript=<this file>` (w23_run.ps1's `file` route:
EditorPythonExecuter.cpp:71-78 quits the editor when the script ends).  The script
is fully synchronous -- it registers no slate callback and sets no keep-alive -- so
the editor exits by itself after `main()` returns and the wrapper's marker poll /
kill step only has to collect the log.

MAP IDENTITY -- THREE INDEPENDENT ASSERTS PER MAP
-------------------------------------------------
Config/DefaultEngine.ini:3 sets EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight,
so the park is ALREADY current at boot and is NOT reloaded.  L_FactoryNight and
L_HomeDawn are loaded explicitly, once each, with
unreal.EditorLoadingAndSavingUtils.load_map (BlueprintCallable, FileHelpers.h:63-64;
same call proven at w23/editor/park_census_w23.py:912 and probe_actor_slots.py:150),
never swapping worlds back and forth.  For each map:
  way 1   LevelEditorSubsystem.get_current_level().get_path_name()
  way 2   GameplayStatics.get_current_level_name(editor_world, False) -- the
          documented Python wrapper for UWorld::GetMapName
          (GameplayStatics.cpp:1014-1026; engine-world equivalent of w10a
          level_probe.check_identity's way 2)
  way 2b  a direct `world.get_map_name()` call, PROBED with hasattr, not assumed.
          UWorld::GetMapName is not a UFUNCTION in UE 5.9 (World.h:3014), so on
          this build hasattr is expected False and the note records why.
  way 3   the editor world's own get_name() / get_path_name()
  way load the UWorld returned by EditorLoadingAndSavingUtils.load_map(), by its
          own path (only when a reload was needed).
`all_ok` is true only when way1/way2/way3 agree with the requested map name (and
the load return agrees when a load happened).  If `all_ok` is false the section is
not measured -- never report data about an unverified world.

API FORMS (each verified against E:\fortnite\UE_5.9 source or an existing repo script)
-------------------------------------------------------------------------------------
* all level actors   UnrealEditorSubsystem / EditorActorSubsystem:
                     EditorActorSubsystem.get_all_level_actors (BlueprintCallable,
                     EditorActorSubsystem.h:167-168) with EditorLevelLibrary fallback;
                     find_actors is NOT used (it filters LABEL only).
* actor reads        get_actor_location / get_actor_rotation / get_actor_scale3d /
                     get_actor_bounds / get_actor_label / get_name -- all used by
                     w23/editor/park_census_w23.py:275-365.
* static mesh        via the COMPONENT, never the actor: AStaticMeshActor::
                     StaticMeshComponent (StaticMeshActor.h:26-27) ->
                     UStaticMeshComponent::StaticMesh (:135-136); the actor's own
                     `static_mesh` reads None silently (park_census_w23.py:292-320).
                     Mesh bounds via mesh.get_bounds() (origin / box_extent), not a
                     `bounds` property (probe_actor_slots.py:221-229).
* mesh slots         mesh.get_editor_property("static_materials") -> FStaticMaterial
                     with material_slot_name / material_interface (probe_actor_slots.py:
                     231-250; author_factory_materials.py:2254).
* component slots    comp.get_editor_property("override_materials") -> list of
                     MaterialInterface or None (probe_actor_slots.py:252-254;
                     author_factory_materials.py:2254).
* mobility           comp.get_editor_property("mobility") (author_factory_materials.py
                     uses the same reflected property; value is a ComponentMobility).
* material props     get_editor_property("blend_mode" / "shading_model" / "two_sided")
                     -- w300_material.py:158-160, w110_probe.py:131.
* light component    actor.get_components_by_class(unreal.SpotLightComponent) first
                     (art_pass_factory_v2.py:1681-1711 -- 5.8 has no
                     `spotlight_component` editor property on ASpotLight), then
                     get_components_by_class(unreal.LightComponent), then the
                     candidate property names.  Properties read: Intensity /
                     LightColor / CastShadows (LightComponentBase.h:36-58),
                     AttenuationRadius (LocalLightComponent.h:45-46),
                     InnerConeAngle / OuterConeAngle (SpotLightComponent.h:22-27),
                     Temperature / bUseTemperature (LightComponent.h:56-69).
                     unreal.Color exposes r/g/b/a (fm_diag2_2026_09_30.py:370-371).
* nanite             UStaticMeshEditorSubsystem::GetNaniteSettings is a
                     BlueprintPure UFUNCTION (StaticMeshEditorSubsystem.h:216-217;
                     UCLASS UEditorSubsystem at :24-25), exposed as
                     `unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
                     .get_nanite_settings(mesh)` (listed in _staging/meshmat_report.json:
                     694).  Fallback: mesh.get_editor_property("nanite_settings")
                     (UStaticMesh::NaniteSettings is UPROPERTY(EditAnywhere),
                     StaticMesh.h:762-765; FMeshNaniteSettings fields EngineTypes.h:
                     3289-3392).  Field names are Pythonized per PyGenUtil.cpp:
                     2582-2612 (strip leading `b` before an uppercase letter, snake
                     case), hence `bEnabled` -> `enabled`; every other field is
                     read through a candidate list because the camel-case acronym
                     split (e.g. bLerpUVs) is not re-measured here.
* assets             EditorAssetLibrary.load_asset(path) with unreal.load_asset fallback
                     (probe_actor_slots.py:612, probe_cs03_keys.py:104).

OUTPUT
------
  E:\GNight\_staging\roadmap\w26\gap17_probe\gap17_probe_result.json
  log lines `[w26] GAP17PROBE ...`, final line `[w26] GAP17PROBE DONE ok=<0|1> ...`

VERDICT RULE (declared before the run)
  PASS     every measurement step completed with zero errors, every map identity
           check passed, errors == [].
  PARTIAL  at least one step ran but errors is non-empty; the JSON still carries
           every reading that succeeded.
  FAIL     fatal exception before the JSON was written (or no map was verifiable).
  ok=1 only for PASS.  `verdict` and `ok` are written before the DONE line is
  printed, and the JSON is written atomically (tmp + os.replace).
"""

import json
import math
import os
import re
import sys
import time
import traceback

import unreal

# --------------------------------------------------------------------------- config
PROBE_VERSION = "w26-gap17-1"
HERE_FALLBACK = r"E:\GNight\_staging\roadmap\w26\gap17_probe"


def _here():
    try:
        p = os.path.dirname(os.path.abspath(__file__))
        if p:
            return p
    except Exception:
        pass
    return HERE_FALLBACK


HERE = _here()
OUT_JSON = os.path.join(HERE, "gap17_probe_result.json")

MAP_PATHS = {
    "L_ParkNight": "/Game/GrandpaNight/Maps/L_ParkNight",
    "L_FactoryNight": "/Game/GrandpaNight/Maps/L_FactoryNight",
    "L_HomeDawn": "/Game/GrandpaNight/Maps/L_HomeDawn",
}
MAP_ORDER = ["L_ParkNight", "L_FactoryNight", "L_HomeDawn"]

MATERIAL_PATH = "/Game/Art/LevelMats/M_Tower_Glass_Grime"
NANITE_MESHES = [
    "/Game/Art/PH_Props/SM_industrial_wall_lamp",
    "/Game/Art/PH_Industrial/SM_modular_factory_facade",
]

FACTORY_TASK_PREFIX = "AAA_Task_"
FACTORY_LIGHT_EXPECTED = ["AAA_Task_%02d" % i for i in range(6)]

# Declared w19 rules, reused so the readings are directly comparable
# (_staging/roadmap/w19/level_frames.py:148-153).
STAGE_YAW_DEG = -50.8
STAGE_YAW_TOL_DEG = 10.0
STAGE_MARK = (624.0, 1197.0, 348.2)
W6_ANCHOR = (624.0, 1197.0)
W6_PAWN = (700.0, 400.0)
W6_PAWN_FACING_YAW_DEG = round(
    math.degrees(math.atan2(W6_PAWN[1] - W6_ANCHOR[1], W6_PAWN[0] - W6_ANCHOR[0])), 3)

# Floor-candidate thresholds (declared before the run; see README "what each field decides").
FLOOR_XY_SPAN_MIN_CM = 1000.0
FLOOR_Z_SPAN_MAX_CM = 100.0
FLOOR_NEAR_MARGIN_CM = 500.0
FLOOR_BELOW_SLACK_CM = 250.0

# Rotation "non-zero" epsilon for the park rotator census.
ROT_EPS_DEG = 0.01

DONE_MARKER = "[w26] GAP17PROBE DONE"
PREFIX = "[w26] GAP17PROBE "

# ----------------------------------------------------------------------------- R
R = {
    "probe_version": PROBE_VERSION,
    "editor_pid": None,
    "started_utc": None,
    "finished_utc": None,
    "engine_version": None,
    "command_line": None,
    "rhi_mode": None,
    "out_json": OUT_JSON,
    "maps": {},
    "steps": {},
    "errors": [],
    "meta_errors": [],
    "verdict": None,
    "ok": 0,
}

# ------------------------------------------------------------------------- logging


def iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def say(msg):
    line = PREFIX + str(msg)
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def emit_done(ok, extra=""):
    line = "%s ok=%d%s" % (DONE_MARKER, int(ok), (" " + extra) if extra else "")
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, default=str)
    os.replace(tmp, path)


# ------------------------------------------------------------------------- helpers
_UEDPIE = re.compile(r"^UEDPIE_\d+_")


def short_map(s):
    if not s:
        return None
    t = str(s).replace("\\", "/").rsplit("/", 1)[-1]
    if "." in t:
        t = t.split(".", 1)[0]
    return _UEDPIE.sub("", t)


def package_of(path):
    """'/Game/X/SM_Y.SM_Y' -> '/Game/X/SM_Y'; anything without an object suffix passes through."""
    if not path:
        return None
    p = str(path)
    base = p.rsplit("/", 1)[-1]
    if "." in base:
        p = p.rsplit(".", 1)[0]
    return p


def vec3(v):
    return {"x": round(float(v.x), 3), "y": round(float(v.y), 3), "z": round(float(v.z), 3)}


def rot3(r):
    # Reading fields only.  Constructing a Rotator positionally would be (roll, pitch,
    # yaw); this script never constructs one.
    return {"roll": round(float(r.roll), 3), "pitch": round(float(r.pitch), 3),
            "yaw": round(float(r.yaw), 3)}


def angle_delta(a, b):
    """Signed smallest difference a-b in degrees, in [-180, 180]."""
    d = (float(a) - float(b)) % 360.0
    if d > 180.0:
        d -= 360.0
    return d


def plain(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    try:
        return str(v)
    except Exception:
        return repr(v)


def enum_fields(prefix, v):
    """Return {prefix, prefix_name, prefix_int} for an enum-valued property."""
    out = {prefix: None, prefix + "_name": None, prefix + "_int": None}
    try:
        out[prefix] = str(v)
    except Exception:
        out[prefix] = repr(v)
    name = getattr(v, "name", None)
    if isinstance(name, str):
        out[prefix + "_name"] = name
    try:
        val = getattr(v, "value", None)
        if isinstance(val, int):
            out[prefix + "_int"] = int(val)
    except Exception:
        pass
    return out


def read_prop(obj, names, errs, label):
    """Read the first readable name from a reflected object.  Records one error if none work."""
    if isinstance(names, str):
        names = (names,)
    last = None
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception as exc:
            last = exc
        try:
            return getattr(obj, n)
        except Exception as exc:
            last = exc
    errs.append("%s: no readable property among %s (%s)" % (label, list(names), last))
    return None


def read_struct_field(st, candidates, errs, label, required=False):
    """-> (ok, value).  Reads an FMeshNaniteSettings field through candidate Python names."""
    if isinstance(candidates, str):
        candidates = [candidates]
    last = None
    for n in candidates:
        try:
            return True, st.get_editor_property(n)
        except Exception as exc:
            last = exc
    if required:
        errs.append("%s: no readable field among %s (%s)" % (label, candidates, last))
    return False, None


def editor_world(errs):
    last = None
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if ues is not None:
            w = ues.get_editor_world()
            if w is not None:
                return w
            last = "get_editor_world returned None"
    except Exception as exc:
        last = "UnrealEditorSubsystem: %s" % exc
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
        if w is not None:
            return w
        last = (last or "") + "; EditorLevelLibrary returned None"
    except Exception as exc:
        last = (last or "") + "; EditorLevelLibrary: %s" % exc
    errs.append("editor world unavailable: %s" % last)
    return None


def all_level_actors(errs):
    last = None
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if eas is not None:
            acts = eas.get_all_level_actors()
            if acts is not None:
                return list(acts), "EditorActorSubsystem.get_all_level_actors"
    except Exception as exc:
        last = "EditorActorSubsystem: %s" % exc
    try:
        acts = unreal.EditorLevelLibrary.get_all_level_actors()
        if acts is not None:
            return list(acts), "EditorLevelLibrary.get_all_level_actors"
    except Exception as exc:
        last = (last or "") + "; EditorLevelLibrary: %s" % exc
    errs.append("all_level_actors failed: %s" % last)
    return [], "NONE"


def actor_basic(actor, errs):
    d = {"name": None, "label": None, "class": None, "class_path": None}
    try:
        d["name"] = str(actor.get_name())
    except Exception as exc:
        errs.append("get_name: %s" % exc)
    try:
        d["label"] = str(actor.get_actor_label())
    except Exception as exc:
        errs.append("get_actor_label: %s" % exc)
    try:
        cls = actor.get_class()
        d["class"] = str(cls.get_name())
        try:
            d["class_path"] = str(cls.get_path_name())
        except Exception as exc:
            errs.append("class.get_path_name: %s" % exc)
    except Exception as exc:
        errs.append("get_class: %s" % exc)
    return d


def static_mesh_component(actor, b, errs):
    comp = None
    try:
        comp = actor.get_editor_property("static_mesh_component")
    except Exception:
        comp = None
    if comp is None:
        try:
            comp = actor.static_mesh_component
        except Exception:
            comp = None
    if comp is None:
        try:
            comp = actor.get_component_by_class(unreal.StaticMeshComponent)
        except Exception:
            comp = None
    if comp is None and str(b.get("class") or "").startswith("StaticMeshActor"):
        errs.append("%s (%s): no StaticMeshComponent readable"
                    % (b.get("name"), b.get("label")))
    return comp


def component_mesh(comp, b, errs):
    last = None
    try:
        m = comp.get_editor_property("static_mesh")
        if m is not None:
            return m
    except Exception as exc:
        last = exc
    try:
        m = comp.static_mesh
        if m is not None:
            return m
    except Exception as exc:
        last = exc
    if last is not None:
        errs.append("%s component.static_mesh: %s" % (b.get("name"), last))
    return None


def actor_bounds(actor, b, errs):
    """-> dict(origin, extent, aabb_min, aabb_max, span_x, span_y, span_z) or None."""
    try:
        res = actor.get_actor_bounds(False)
    except Exception as exc:
        errs.append("%s get_actor_bounds: %s" % (b.get("name"), exc))
        return None
    origin = extent = None
    if isinstance(res, (tuple, list)) and len(res) >= 2:
        origin, extent = res[0], res[1]
    else:
        try:
            origin = res.origin
            extent = res.box_extent
        except Exception:
            errs.append("%s get_actor_bounds unexpected shape: %r" % (b.get("name"), res))
            return None
    try:
        ox, oy, oz = float(origin.x), float(origin.y), float(origin.z)
        ex, ey, ez = float(extent.x), float(extent.y), float(extent.z)
    except Exception as exc:
        errs.append("%s bounds fields: %s" % (b.get("name"), exc))
        return None
    return {
        "origin": {"x": round(ox, 3), "y": round(oy, 3), "z": round(oz, 3)},
        "extent": {"x": round(ex, 3), "y": round(ey, 3), "z": round(ez, 3)},
        "aabb_min": {"x": round(ox - ex, 3), "y": round(oy - ey, 3), "z": round(oz - ez, 3)},
        "aabb_max": {"x": round(ox + ex, 3), "y": round(oy + ey, 3), "z": round(oz + ez, 3)},
        "span_x": round(2.0 * ex, 3),
        "span_y": round(2.0 * ey, 3),
        "span_z": round(2.0 * ez, 3),
    }


def load_asset(path, errs, label):
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is not None and hasattr(eal, "load_asset"):
        try:
            a = eal.load_asset(path)
            if a is not None:
                return a, "EditorAssetLibrary.load_asset"
        except Exception as exc:
            errs.append("%s EditorAssetLibrary.load_asset(%s): %s" % (label, path, exc))
    try:
        a = unreal.load_asset(path)
        if a is not None:
            return a, "unreal.load_asset"
    except Exception as exc:
        errs.append("%s unreal.load_asset(%s): %s" % (label, path, exc))
    errs.append("%s could not load asset %s" % (label, path))
    return None, None


def color_dict(c):
    if c is None:
        return None
    d = {"str": plain(c)}
    for k in ("r", "g", "b", "a"):
        try:
            v = getattr(c, k)
            if isinstance(v, (int, float)):
                d[k] = round(float(v), 4)
            else:
                d[k] = plain(v)
        except Exception:
            pass
    return d


# ----------------------------------------------------------------- map identity
def ensure_map(short):
    """Load (unless already current) + assert identity 3 ways; store in R['maps'][short].

    -> (world_or_None, ident_dict, errs_list).  world is None unless all_ok.
    """
    errs = []
    expected = short
    path = MAP_PATHS[short]
    ident = {
        "expected": expected,
        "asset_path": path,
        "checked_utc": iso(),
        "map_before": None,
        "reloaded": False,
        "load_form": None,
        "load_returned_path": None,
        "way1_current_level_path": None,
        "way1_short": None,
        "way2_get_current_level_name": None,
        "way2_short": None,
        "way2b_world_has_get_map_name": None,
        "way2b_world_get_map_name": None,
        "way2b_note": None,
        "way3_world_name": None,
        "way3_world_path": None,
        "way3_world_path_short": None,
        "checks": None,
        "all_ok": False,
        "map_name_assert": None,
    }
    # The pre-load world read is informational only: if it is unavailable here the
    # post-load editor_world(errs) below records the error; we still try load_map.
    _pre_errs = []
    w0 = editor_world(_pre_errs)
    before = None
    if w0 is not None:
        try:
            before = short_map(unreal.GameplayStatics.get_current_level_name(w0, False))
        except Exception as exc2:
            try:
                before = short_map(unreal.GameplayStatics.get_current_level_name(w0))
            except Exception as exc3:
                errs.append("before get_current_level_name: %s / %s" % (exc2, exc3))
    ident["map_before"] = before

    if before == expected:
        ident["load_form"] = "already current -- not reloaded"
    else:
        loaded_world = None
        try:
            loaded_world = unreal.EditorLoadingAndSavingUtils.load_map(path)
        except Exception as exc:
            errs.append("load_map(%s) raised: %s" % (path, exc))
        if loaded_world is None:
            if not any("load_map" in e for e in errs):
                errs.append("load_map(%s) returned None" % path)
        else:
            ident["reloaded"] = True
            ident["load_form"] = "EditorLoadingAndSavingUtils.load_map(%s)" % path
            try:
                ident["load_returned_path"] = str(loaded_world.get_path_name())
            except Exception as exc:
                errs.append("load_map return get_path_name: %s" % exc)

    w = editor_world(errs)
    if w is not None:
        # way 1: the current ULevel's own path
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            lvl = les.get_current_level() if les is not None else None
            if lvl is not None:
                p = str(lvl.get_path_name())
                ident["way1_current_level_path"] = p
                ident["way1_short"] = short_map(p)
            else:
                errs.append("way1: LevelEditorSubsystem.get_current_level returned None")
        except Exception as exc:
            errs.append("way1 get_current_level: %s" % exc)

        # way 2: GameplayStatics.get_current_level_name == documented World->GetMapName wrapper
        n = None
        try:
            n = unreal.GameplayStatics.get_current_level_name(w, False)
        except Exception as exc2:
            try:
                n = unreal.GameplayStatics.get_current_level_name(w)
            except Exception as exc3:
                errs.append("way2 get_current_level_name: %s / %s" % (exc2, exc3))
        if n is not None:
            ident["way2_get_current_level_name"] = str(n)
            ident["way2_short"] = short_map(str(n))

        # way 2b: literal World->GetMapName(), probed not assumed
        if hasattr(w, "get_map_name"):
            ident["way2b_world_has_get_map_name"] = True
            try:
                v = w.get_map_name()
                ident["way2b_world_get_map_name"] = None if v is None else str(v)
                ident["way2b_note"] = "called directly -- this build exposes it"
            except Exception as exc:
                ident["way2b_world_get_map_name"] = None
                ident["way2b_note"] = "hasattr true but call failed: %s" % exc
        else:
            ident["way2b_world_has_get_map_name"] = False
            ident["way2b_note"] = (
                "not exposed: UWorld::GetMapName is not a UFUNCTION in UE 5.9 (World.h:3014); "
                "way2 GameplayStatics.get_current_level_name is the documented wrapper "
                "(GameplayStatics.cpp:1014-1026)")

        # way 3: the world object's own name and path
        try:
            ident["way3_world_name"] = str(w.get_name())
        except Exception as exc:
            errs.append("world.get_name: %s" % exc)
        try:
            wp = str(w.get_path_name())
            ident["way3_world_path"] = wp
            ident["way3_world_path_short"] = short_map(wp)
        except Exception as exc:
            errs.append("world.get_path_name: %s" % exc)
    else:
        errs.append("way1/way2/way3: no editor world after load")

    load_short = short_map(ident.get("load_returned_path")) if ident.get("load_returned_path") else None
    checks = {
        "way1_get_current_level": ident["way1_short"] == expected,
        "way2_get_current_level_name": ident["way2_short"] == expected,
        "way3_world_name": short_map(ident["way3_world_name"]) == expected,
        "way3_world_path": ident["way3_world_path_short"] == expected,
        "load_return_path": (load_short == expected) if ident["reloaded"] else None,
    }
    ident["checks"] = checks
    all_ok = bool(
        checks["way1_get_current_level"]
        and checks["way2_get_current_level_name"]
        and checks["way3_world_name"]
        and checks["way3_world_path"]
        and (checks["load_return_path"] is None or checks["load_return_path"] is True))
    ident["all_ok"] = all_ok
    ident["map_name_assert"] = expected if all_ok else None
    if not all_ok:
        errs.append("map identity assert failed for %s: checks=%s" % (expected, checks))
    if errs:
        ident["errors"] = list(errs)
    R["maps"][expected] = ident
    say("MAP %s identity_ok=%s map_name_assert=%s load_form=%s way1=%s way2=%s way3_name=%s way3_path=%s way2b_attr=%s"
        % (expected, all_ok, ident["map_name_assert"], ident["load_form"],
           ident["way1_short"], ident["way2_short"], ident["way3_world_name"],
           ident["way3_world_path_short"], ident["way2b_world_has_get_map_name"]))
    return (w if all_ok else None), ident, errs


# ---------------------------------------------------------------- section 5: park
def section_park_rotators():
    errs = []
    sec = {
        "map": "L_ParkNight",
        "map_identity_ok": False,
        "actor_source": None,
        "scanned": 0,
        "rot_eps_deg": ROT_EPS_DEG,
        "pitch_nonzero_count": 0,
        "roll_nonzero_count": 0,
        "nonzero_pitch_or_roll_count": 0,
        "nonzero_actors": [],
        "playerstarts": [],
        "playerstart_0": None,
        "playerstart_1": None,
        "errors": errs,
    }
    world, ident, ierrs = ensure_map("L_ParkNight")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec
    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    sec["scanned"] = len(actors)
    for actor in actors:
        b = actor_basic(actor, errs)
        try:
            rot = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s get_actor_rotation: %s" % (b.get("name"), exc))
            continue
        p = rot["pitch"]
        ro = rot["roll"]
        pn = abs(p) > ROT_EPS_DEG
        rn = abs(ro) > ROT_EPS_DEG
        if pn:
            sec["pitch_nonzero_count"] += 1
        if rn:
            sec["roll_nonzero_count"] += 1
        if pn or rn:
            sec["nonzero_pitch_or_roll_count"] += 1
            sec["nonzero_actors"].append({
                "name": b.get("name"),
                "label": b.get("label"),
                "class": b.get("class"),
                "rotation": rot,
                "pitch_nonzero": bool(pn),
                "roll_nonzero": bool(rn),
            })
        nm = b.get("name") or ""
        lbl = b.get("label") or ""
        cls = b.get("class") or ""
        cpath = b.get("class_path") or ""
        if ("PlayerStart" in cls or "PlayerStart" in cpath
                or nm in ("PlayerStart_0", "PlayerStart_1")
                or lbl in ("PlayerStart_0", "PlayerStart_1")):
            ps = {"name": nm, "label": lbl, "class": cls, "class_path": cpath,
                  "rotation": rot}
            try:
                ps["location"] = vec3(actor.get_actor_location())
            except Exception as exc:
                errs.append("%s playerstart location: %s" % (nm, exc))
                ps["location"] = None
            sec["playerstarts"].append(ps)
    sec["nonzero_actors"].sort(key=lambda x: (x.get("name") or "", x.get("label") or ""))
    sec["playerstarts"].sort(key=lambda x: (x.get("name") or "", x.get("label") or ""))
    for ps in sec["playerstarts"]:
        if ps.get("name") == "PlayerStart_0" or ps.get("label") == "PlayerStart_0":
            sec["playerstart_0"] = ps
        if ps.get("name") == "PlayerStart_1" or ps.get("label") == "PlayerStart_1":
            sec["playerstart_1"] = ps
    say("PARK_ROTATORS scanned=%d pitch_nonzero=%d roll_nonzero=%d nonzero=%d playerstarts=%d"
        % (sec["scanned"], sec["pitch_nonzero_count"], sec["roll_nonzero_count"],
           sec["nonzero_pitch_or_roll_count"], len(sec["playerstarts"])))
    for row in sec["nonzero_actors"][:60]:
        r = row["rotation"]
        say("PARK_ROTATOR_NONZERO name=%s label=%s class=%s roll=%.2f pitch=%.2f yaw=%.2f"
            % (row.get("name"), row.get("label"), row.get("class"),
               r["roll"], r["pitch"], r["yaw"]))
    for ps in sec["playerstarts"]:
        loc = ps.get("location") or {}
        say("PARK_PLAYERSTART name=%s label=%s loc=(%.1f, %.1f, %.1f)"
            % (ps.get("name"), ps.get("label"),
               float(loc.get("x", 0.0)), float(loc.get("y", 0.0)), float(loc.get("z", 0.0))))
    return sec


# ------------------------------------------------------ section 2: material/Nanite
def read_nanite(mesh, errs, tag):
    nan = {"route": None, "enabled": None, "fields": {},
           "fields_missing": [], "route_attempts": []}
    st = None
    try:
        smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        if smes is not None and hasattr(smes, "get_nanite_settings"):
            try:
                st = smes.get_nanite_settings(mesh)
                if st is not None:
                    nan["route"] = "StaticMeshEditorSubsystem.get_nanite_settings"
                    nan["route_attempts"].append("subsystem: ok")
                else:
                    nan["route_attempts"].append("subsystem: returned None")
            except Exception as exc:
                nan["route_attempts"].append("subsystem: failed: %s" % exc)
        else:
            nan["route_attempts"].append("subsystem: unavailable")
    except Exception as exc:
        nan["route_attempts"].append("subsystem: lookup failed: %s" % exc)
    if st is None:
        try:
            st2 = mesh.get_editor_property("nanite_settings")
            if st2 is not None:
                st = st2
                nan["route"] = "mesh.get_editor_property('nanite_settings')"
                nan["route_attempts"].append("property: ok")
            else:
                nan["route_attempts"].append("property: returned None")
        except Exception as exc:
            nan["route_attempts"].append("property: failed: %s" % exc)
    if st is None:
        errs.append("%s nanite_settings unreadable (%s)"
                    % (tag, "; ".join(nan["route_attempts"])))
        return nan

    fields = [
        ("enabled", ["enabled", "b_enabled", "bEnabled"], True),
        ("explicit_tangents", ["explicit_tangents"], False),
        ("lerp_uvs", ["lerp_uvs", "lerp_u_vs"], False),
        ("separable", ["separable"], False),
        ("voxel_ndf", ["voxel_ndf"], False),
        ("voxel_opacity", ["voxel_opacity"], False),
        ("shape_preservation", ["shape_preservation"], False),
        ("position_precision", ["position_precision"], False),
        ("normal_precision", ["normal_precision"], False),
        ("tangent_precision", ["tangent_precision"], False),
        ("bone_weight_precision", ["bone_weight_precision"], False),
        ("target_minimum_residency_in_kb", ["target_minimum_residency_in_kb"], False),
        ("keep_percent_triangles", ["keep_percent_triangles"], False),
        ("trim_relative_error", ["trim_relative_error"], False),
        ("generate_fallback", ["generate_fallback"], False),
        ("fallback_target", ["fallback_target"], False),
        ("fallback_percent_triangles", ["fallback_percent_triangles"], False),
        ("fallback_relative_error", ["fallback_relative_error"], False),
        ("max_edge_length_factor", ["max_edge_length_factor"], False),
        ("num_rays", ["num_rays"], False),
        ("voxel_level", ["voxel_level"], False),
        ("ray_back_up", ["ray_back_up"], False),
        ("displacement_uv_channel", ["displacement_uv_channel", "displacement_u_v_channel"], False),
    ]
    bool_fields = ("enabled", "explicit_tangents", "lerp_uvs", "separable", "voxel_ndf", "voxel_opacity")
    for key, cands, required in fields:
        ok, val = read_struct_field(st, cands, errs, "%s nanite.%s" % (tag, key), required=required)
        if not ok:
            if not required:
                nan["fields_missing"].append(key)
            continue
        if key in bool_fields:
            try:
                val = bool(val)
            except Exception:
                val = plain(val)
        elif not isinstance(val, (bool, int, float, str)) and val is not None:
            val = plain(val)
        nan["fields"][key] = val
    if "enabled" in nan["fields"]:
        nan["enabled"] = nan["fields"]["enabled"]
    return nan


def section_materials_nanite():
    errs = []
    sec = {
        "material": {"asset_path": MATERIAL_PATH},
        "meshes": [],
        "errors": errs,
    }
    mat, route = load_asset(MATERIAL_PATH, errs, "material")
    mrec = sec["material"]
    mrec["load_route"] = route
    if mat is not None:
        try:
            mrec["object_path"] = str(mat.get_path_name())
        except Exception as exc:
            errs.append("material.get_path_name: %s" % exc)
        try:
            mrec["class"] = str(mat.get_class().get_name())
        except Exception as exc:
            errs.append("material.get_class: %s" % exc)
        try:
            v = mat.get_editor_property("blend_mode")
            mrec.update(enum_fields("blend_mode", v))
            mrec["blend_mode"] = plain(v)
        except Exception as exc:
            errs.append("material.blend_mode: %s" % exc)
        try:
            v = mat.get_editor_property("shading_model")
            mrec.update(enum_fields("shading_model", v))
            mrec["shading_model"] = plain(v)
        except Exception as exc:
            errs.append("material.shading_model: %s" % exc)
        try:
            mrec["two_sided"] = bool(mat.get_editor_property("two_sided"))
        except Exception as exc:
            errs.append("material.two_sided: %s" % exc)
    say("MATERIAL path=%s blend_mode=%s blend_mode_name=%s shading_model=%s two_sided=%s"
        % (MATERIAL_PATH, mrec.get("blend_mode"), mrec.get("blend_mode_name"),
           mrec.get("shading_model"), mrec.get("two_sided")))

    for mpath in NANITE_MESHES:
        me = {
            "asset_path": mpath,
            "object_path": None,
            "load_route": None,
            "nanite": None,
            "num_slots": None,
            "materials": [],
            "grime_slot_indices": [],
        }
        mesh, mroute = load_asset(mpath, errs, "mesh")
        me["load_route"] = mroute
        if mesh is None:
            sec["meshes"].append(me)
            continue
        try:
            me["object_path"] = str(mesh.get_path_name())
        except Exception as exc:
            errs.append("%s get_path_name: %s" % (mpath, exc))
        nan = read_nanite(mesh, errs, mpath)
        me["nanite"] = nan

        slots = None
        try:
            slots = mesh.get_editor_property("static_materials")
        except Exception as exc:
            errs.append("%s static_materials: %s" % (mpath, exc))
        if slots is not None:
            me["num_slots"] = len(slots)
            for i, sl in enumerate(slots):
                row = {"slot_index": i, "slot_name": None,
                       "material_path": None, "material_package_path": None}
                try:
                    row["slot_name"] = str(sl.get_editor_property("material_slot_name"))
                except Exception as exc:
                    try:
                        row["slot_name"] = str(sl.material_slot_name)
                    except Exception:
                        errs.append("%s slot %d material_slot_name: %s" % (mpath, i, exc))
                mi = None
                try:
                    mi = sl.get_editor_property("material_interface")
                except Exception as exc:
                    try:
                        mi = sl.material_interface
                    except Exception:
                        errs.append("%s slot %d material_interface: %s" % (mpath, i, exc))
                mp = None
                if mi is not None:
                    try:
                        mp = str(mi.get_path_name())
                    except Exception as exc:
                        errs.append("%s slot %d material path: %s" % (mpath, i, exc))
                row["material_path"] = mp
                row["material_package_path"] = package_of(mp)
                me["materials"].append(row)
                if mp and "M_Tower_Glass_Grime" in mp:
                    me["grime_slot_indices"].append(i)
        sec["meshes"].append(me)
        say("NANITE_MESH path=%s nanite_route=%s nanite_enabled=%s slots=%s grime_slots=%s"
            % (mpath, nan.get("route"), nan.get("enabled"), me["num_slots"],
               me["grime_slot_indices"]))
    return sec


# -------------------------------------------------------- section 1: factory floor
def section_factory_floor():
    errs = []
    sec = {
        "map": "L_FactoryNight",
        "map_identity_ok": False,
        "actor_source": None,
        "scanned_actors": 0,
        "static_mesh_actors": 0,
        "criteria": {
            "mesh_path_substrings": ["floor", "ground"],
            "label_or_name_substrings": ["floor", "ground"],
            "xy_span_both_min_cm": FLOOR_XY_SPAN_MIN_CM,
            "z_span_max_cm": FLOOR_Z_SPAN_MAX_CM,
            "near_margin_cm": FLOOR_NEAR_MARGIN_CM,
            "below_slack_cm": FLOOR_BELOW_SLACK_CM,
        },
        "playerstarts": [],
        "wide_thin_near_below_count": 0,
        "floor_candidates": [],
        "errors": errs,
    }
    world, ident, ierrs = ensure_map("L_FactoryNight")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec
    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    sec["scanned_actors"] = len(actors)

    inspected = []
    for actor in actors:
        b = actor_basic(actor, errs)
        cls = b.get("class") or ""
        cpath = b.get("class_path") or ""
        if "PlayerStart" in cls or "PlayerStart" in cpath:
            ps = {"name": b.get("name"), "label": b.get("label"),
                  "class": b.get("class"), "class_path": b.get("class_path"),
                  "location": None, "rotation": None}
            try:
                ps["location"] = vec3(actor.get_actor_location())
            except Exception as exc:
                errs.append("PlayerStart %s location: %s" % (b.get("name"), exc))
            try:
                ps["rotation"] = rot3(actor.get_actor_rotation())
            except Exception as exc:
                errs.append("PlayerStart %s rotation: %s" % (b.get("name"), exc))
            sec["playerstarts"].append(ps)
            continue
        comp = static_mesh_component(actor, b, errs)
        if comp is None:
            continue
        sec["static_mesh_actors"] += 1
        mesh = component_mesh(comp, b, errs)
        bounds = actor_bounds(actor, b, errs)
        inspected.append((actor, b, comp, mesh, bounds))

    sec["playerstarts"].sort(key=lambda x: (x.get("name") or "", x.get("label") or ""))
    player_points = []
    for ps in sec["playerstarts"]:
        loc = ps.get("location")
        if loc:
            player_points.append((ps.get("label") or ps.get("name"),
                                  float(loc["x"]), float(loc["y"]), float(loc["z"])))
    if not player_points:
        errs.append("L_FactoryNight: no PlayerStart with readable location -- "
                    "the bounds-based floor criterion has no reference point")

    for (actor, b, comp, mesh, bounds) in inspected:
        mesh_path = None
        if mesh is not None:
            try:
                mesh_path = str(mesh.get_path_name())
            except Exception as exc:
                errs.append("%s mesh.get_path_name: %s" % (b.get("name"), exc))
        blob_mesh = (mesh_path or "").lower()
        label_blob = ((b.get("label") or "") + " " + (b.get("name") or "")).lower()
        mesh_name_match = ("floor" in blob_mesh) or ("ground" in blob_mesh)
        label_name_match = ("floor" in label_blob) or ("ground" in label_blob)
        wide_thin = False
        near_below = False
        near_detail = []
        if bounds is not None:
            wide_thin = bool(
                bounds["span_x"] > FLOOR_XY_SPAN_MIN_CM
                and bounds["span_y"] > FLOOR_XY_SPAN_MIN_CM
                and bounds["span_z"] < FLOOR_Z_SPAN_MAX_CM)
            for (plabel, px, py, pz) in player_points:
                mn, mx = bounds["aabb_min"], bounds["aabb_max"]
                near_xy = bool(
                    mn["x"] - FLOOR_NEAR_MARGIN_CM <= px <= mx["x"] + FLOOR_NEAR_MARGIN_CM
                    and mn["y"] - FLOOR_NEAR_MARGIN_CM <= py <= mx["y"] + FLOOR_NEAR_MARGIN_CM)
                below_or_at = bool(mx["z"] <= pz + FLOOR_BELOW_SLACK_CM)
                near_detail.append({
                    "playerstart": plabel,
                    "player_xyz": [round(px, 3), round(py, 3), round(pz, 3)],
                    "near_xy": near_xy,
                    "below_or_at": below_or_at,
                })
                if near_xy and below_or_at:
                    near_below = True
        wide_thin_near = bool(wide_thin and near_below)
        if wide_thin_near:
            sec["wide_thin_near_below_count"] += 1

        reasons = []
        if mesh_name_match:
            reasons.append("mesh_path_floor_ground")
        if label_name_match:
            reasons.append("label_or_name_floor_ground")
        if wide_thin_near:
            reasons.append("wide_thin_xy_bounds_near_below_playerstart")
        if wide_thin and not player_points:
            reasons.append("wide_thin_xy_bounds_no_playerstart_found")
        if not reasons:
            continue

        rec = {
            "label": b.get("label"),
            "name": b.get("name"),
            "class": b.get("class"),
            "class_path": b.get("class_path"),
            "mesh_asset_path": package_of(mesh_path),
            "mesh_object_path": mesh_path,
            "mesh_name": (mesh_path.rsplit("/", 1)[-1].split(".")[0] if mesh_path else None),
            "actor_location": None,
            "actor_rotation": None,
            "actor_scale": None,
            "bounds": bounds,
            "component_class": None,
            "component_name": None,
            "component_mobility": None,
            "mesh_materials": [],
            "override_materials": [],
            "effective_materials": [],
            "wide_thin": bool(wide_thin),
            "near_below_playerstart": bool(near_below),
            "playerstart_proximity": near_detail,
            "reasons": reasons,
        }
        try:
            rec["actor_location"] = vec3(actor.get_actor_location())
        except Exception as exc:
            errs.append("%s actor_location: %s" % (rec["name"], exc))
        try:
            rec["actor_rotation"] = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s actor_rotation: %s" % (rec["name"], exc))
        try:
            rec["actor_scale"] = vec3(actor.get_actor_scale3d())
        except Exception as exc:
            errs.append("%s actor_scale: %s" % (rec["name"], exc))
        try:
            rec["component_class"] = str(comp.get_class().get_name())
        except Exception as exc:
            errs.append("%s comp.get_class: %s" % (rec["name"], exc))
        try:
            rec["component_name"] = str(comp.get_name())
        except Exception as exc:
            errs.append("%s comp.get_name: %s" % (rec["name"], exc))
        try:
            mob = comp.get_editor_property("mobility")
            rec["component_mobility"] = plain(mob)
        except Exception as exc:
            errs.append("%s comp.mobility: %s" % (rec["name"], exc))

        slot_paths = []
        if mesh is not None:
            slots = None
            try:
                slots = mesh.get_editor_property("static_materials")
            except Exception as exc:
                errs.append("%s mesh.static_materials: %s" % (rec["name"], exc))
            if slots is not None:
                for i, sl in enumerate(slots):
                    row = {"slot_index": i, "slot_name": None,
                           "material_path": None, "material_package_path": None}
                    try:
                        row["slot_name"] = str(sl.get_editor_property("material_slot_name"))
                    except Exception as exc:
                        try:
                            row["slot_name"] = str(sl.material_slot_name)
                        except Exception:
                            errs.append("%s slot %d material_slot_name: %s"
                                        % (rec["name"], i, exc))
                    mi = None
                    try:
                        mi = sl.get_editor_property("material_interface")
                    except Exception as exc:
                        try:
                            mi = sl.material_interface
                        except Exception:
                            errs.append("%s slot %d material_interface: %s"
                                        % (rec["name"], i, exc))
                    mp = None
                    if mi is not None:
                        try:
                            mp = str(mi.get_path_name())
                        except Exception as exc:
                            errs.append("%s slot %d material path: %s"
                                        % (rec["name"], i, exc))
                    row["material_path"] = mp
                    row["material_package_path"] = package_of(mp)
                    rec["mesh_materials"].append(row)
                    slot_paths.append(mp)

        ov = None
        try:
            ov = comp.get_editor_property("override_materials")
        except Exception as exc:
            errs.append("%s comp.override_materials: %s" % (rec["name"], exc))
        overrides = []
        if ov is not None:
            for i, m in enumerate(ov):
                mp = None
                if m is not None:
                    try:
                        mp = str(m.get_path_name())
                    except Exception as exc:
                        errs.append("%s override[%d] path: %s" % (rec["name"], i, exc))
                overrides.append({
                    "slot_index": i,
                    "material_path": mp,
                    "material_package_path": package_of(mp),
                    "is_null": bool(m is None),
                })
        rec["override_materials"] = overrides

        n_slots = max(len(slot_paths), len(overrides))
        for i in range(n_slots):
            eff = None
            source = "none"
            if i < len(overrides) and overrides[i]["material_path"] is not None:
                eff = overrides[i]["material_path"]
                source = "component_override"
            elif i < len(slot_paths) and slot_paths[i] is not None:
                eff = slot_paths[i]
                source = "mesh_slot"
            elif i < len(overrides) and overrides[i]["is_null"]:
                source = "component_override_null"
            elif i < len(slot_paths):
                source = "mesh_slot_null"
            rec["effective_materials"].append({
                "slot_index": i,
                "material_path": eff,
                "material_package_path": package_of(eff),
                "source": source,
                "is_engine_material": bool(eff and eff.startswith("/Engine/")),
                "is_empty_or_null": bool(eff is None),
            })
        sec["floor_candidates"].append(rec)

    sec["floor_candidates"].sort(key=lambda x: (x.get("name") or "", x.get("label") or ""))
    say("FACTORY_FLOOR scanned=%d sm_components=%d candidates=%d playerstarts=%d wide_thin_near=%d"
        % (sec["scanned_actors"], sec["static_mesh_actors"], len(sec["floor_candidates"]),
           len(sec["playerstarts"]), sec["wide_thin_near_below_count"]))
    for c in sec["floor_candidates"]:
        eff = []
        for e in c["effective_materials"]:
            eff.append("%s:%s" % (e.get("slot_index"), e.get("material_path") or "NULL"))
        say("FACTORY_FLOOR_CANDIDATE label=%s mesh=%s slots=%d overrides=%d reasons=%s effective=[%s]"
            % (c.get("label"), c.get("mesh_asset_path"), len(c["mesh_materials"]),
               len(c["override_materials"]), ",".join(c["reasons"]), "; ".join(eff)))
    return sec


# ------------------------------------------------------- section 4: factory lights
def light_components_of(actor):
    """-> (list_of_components, last_error_note)."""
    last = None
    for cls_name in ("SpotLightComponent", "LightComponent"):
        cls = getattr(unreal, cls_name, None)
        if cls is None:
            continue
        try:
            found = actor.get_components_by_class(cls)
        except Exception as exc:
            last = "get_components_by_class(%s): %s" % (cls_name, exc)
            found = None
        if found:
            return list(found), None
    for prop in ("spotlight_component", "spot_light_component", "point_light_component", "light_component"):
        try:
            c = actor.get_editor_property(prop)
        except Exception as exc:
            last = "%s: %s" % (prop, exc)
            c = None
        if c is not None:
            return [c], None
    return [], last


def section_factory_lights():
    errs = []
    sec = {
        "map": "L_FactoryNight",
        "map_identity_ok": False,
        "actor_source": None,
        "scanned_actors": 0,
        "expected_labels": list(FACTORY_LIGHT_EXPECTED),
        "matched_labels": [],
        "missing_expected_labels": [],
        "lights": [],
        "errors": errs,
    }
    world, ident, ierrs = ensure_map("L_FactoryNight")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec
    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    sec["scanned_actors"] = len(actors)

    for actor in actors:
        try:
            label = str(actor.get_actor_label())
        except Exception as exc:
            errs.append("get_actor_label: %s" % exc)
            continue
        if not label.startswith(FACTORY_TASK_PREFIX):
            continue
        sec["matched_labels"].append(label)
        b = actor_basic(actor, errs)
        rec = {
            "label": label,
            "name": b.get("name"),
            "class": b.get("class"),
            "class_path": b.get("class_path"),
            "location": None,
            "rotation": None,
            "scale": None,
            "light_components": [],
        }
        try:
            rec["location"] = vec3(actor.get_actor_location())
        except Exception as exc:
            errs.append("%s location: %s" % (label, exc))
        try:
            rec["rotation"] = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s rotation: %s" % (label, exc))
        try:
            rec["scale"] = vec3(actor.get_actor_scale3d())
        except Exception as exc:
            errs.append("%s scale: %s" % (label, exc))

        comps, why_not = light_components_of(actor)
        if not comps:
            errs.append("%s: no LightComponent found (%s)" % (label, why_not))
        for comp in comps:
            lrec = {"component_name": None, "component_class": None,
                    "properties": {}, "read_errors": []}
            try:
                lrec["component_name"] = str(comp.get_name())
            except Exception as exc:
                lrec["read_errors"].append("get_name: %s" % exc)
            try:
                lrec["component_class"] = str(comp.get_class().get_name())
            except Exception as exc:
                lrec["read_errors"].append("get_class: %s" % exc)
            props = [
                ("intensity", ["intensity"]),
                ("attenuation_radius", ["attenuation_radius"]),
                ("inner_cone_angle", ["inner_cone_angle"]),
                ("outer_cone_angle", ["outer_cone_angle"]),
                ("light_color", ["light_color"]),
                ("temperature", ["temperature"]),
                ("use_temperature", ["use_temperature"]),
                ("cast_shadows", ["cast_shadows"]),
                ("mobility", ["mobility"]),
            ]
            for key, cands in props:
                ok = False
                val = None
                last = None
                for n in cands:
                    try:
                        val = comp.get_editor_property(n)
                        ok = True
                        break
                    except Exception as exc:
                        last = exc
                if not ok:
                    lrec["read_errors"].append("%s: %s" % (key, last))
                    errs.append("%s %s: %s" % (label, key, last))
                    continue
                if key == "light_color":
                    lrec["properties"][key] = color_dict(val)
                elif key in ("use_temperature", "cast_shadows"):
                    try:
                        lrec["properties"][key] = bool(val)
                    except Exception:
                        lrec["properties"][key] = plain(val)
                elif key == "mobility":
                    lrec["properties"][key] = plain(val)
                else:
                    try:
                        lrec["properties"][key] = float(val)
                    except Exception:
                        lrec["properties"][key] = plain(val)
            rec["light_components"].append(lrec)
        sec["lights"].append(rec)

    sec["matched_labels"].sort()
    sec["missing_expected_labels"] = [
        l for l in FACTORY_LIGHT_EXPECTED if l not in sec["matched_labels"]]
    sec["lights"].sort(key=lambda r: (r.get("label") or "", r.get("name") or ""))
    say("FACTORY_LIGHTS matched=%d missing_expected=%s"
        % (len(sec["lights"]),
           ",".join(sec["missing_expected_labels"]) if sec["missing_expected_labels"] else "none"))
    for lr in sec["lights"]:
        rot = lr.get("rotation") or {}
        loc = lr.get("location") or {}
        for lc in lr.get("light_components") or []:
            p = lc.get("properties") or {}
            col = p.get("light_color") or {}
            say("FACTORY_LIGHT label=%s loc=(%.1f,%.1f,%.1f) rot=(roll=%.2f,pitch=%.2f,yaw=%.2f) "
                "intensity=%s radius=%s inner=%s outer=%s temp=%s use_temp=%s shadows=%s "
                "color=(%s,%s,%s)"
                % (lr.get("label"),
                   float(loc.get("x", 0.0)), float(loc.get("y", 0.0)), float(loc.get("z", 0.0)),
                   float(rot.get("roll", 0.0)), float(rot.get("pitch", 0.0)), float(rot.get("yaw", 0.0)),
                   p.get("intensity"), p.get("attenuation_radius"),
                   p.get("inner_cone_angle"), p.get("outer_cone_angle"),
                   p.get("temperature"), p.get("use_temperature"), p.get("cast_shadows"),
                   col.get("r"), col.get("g"), col.get("b")))
    return sec


# --------------------------------------------------------- section 3: home threat
def section_home_threat():
    errs = []
    sec = {
        "map": "L_HomeDawn",
        "map_identity_ok": False,
        "actor_source": None,
        "scanned_actors": 0,
        "matched_count": 0,
        "intent_stage_yaw_deg": STAGE_YAW_DEG,
        "stage_yaw_tol_deg": STAGE_YAW_TOL_DEG,
        "stage_mark": list(STAGE_MARK),
        "w6_anchor": list(W6_ANCHOR),
        "w6_pawn": list(W6_PAWN),
        "w6_pawn_facing_yaw_deg": W6_PAWN_FACING_YAW_DEG,
        "threat_actors": [],
        "errors": errs,
    }
    world, ident, ierrs = ensure_map("L_HomeDawn")
    errs.extend(ierrs)
    sec["map_identity_ok"] = bool(ident.get("all_ok"))
    if world is None:
        return sec
    actors, src = all_level_actors(errs)
    sec["actor_source"] = src
    sec["scanned_actors"] = len(actors)

    for actor in actors:
        b = actor_basic(actor, errs)
        blob = " ".join([
            b.get("label") or "", b.get("name") or "",
            b.get("class") or "", b.get("class_path") or "",
        ]).lower()
        if "threat" not in blob:
            continue
        rec = {
            "label": b.get("label"),
            "name": b.get("name"),
            "class": b.get("class"),
            "class_path": b.get("class_path"),
            "location": None,
            "rotation": None,
            "scale": None,
            "yaw_delta_vs_intent_stage_deg": None,
            "yaw_delta_vs_w6_pawn_facing_deg": None,
            "mis_rotated": None,
        }
        try:
            rec["location"] = vec3(actor.get_actor_location())
        except Exception as exc:
            errs.append("%s location: %s" % (b.get("name"), exc))
        try:
            rec["rotation"] = rot3(actor.get_actor_rotation())
        except Exception as exc:
            errs.append("%s rotation: %s" % (b.get("name"), exc))
        try:
            rec["scale"] = vec3(actor.get_actor_scale3d())
        except Exception as exc:
            errs.append("%s scale: %s" % (b.get("name"), exc))
        if rec["rotation"] is not None:
            yaw = rec["rotation"]["yaw"]
            d_int = angle_delta(yaw, STAGE_YAW_DEG)
            rec["yaw_delta_vs_intent_stage_deg"] = round(d_int, 3)
            rec["mis_rotated"] = bool(abs(d_int) > STAGE_YAW_TOL_DEG)
            rec["yaw_delta_vs_w6_pawn_facing_deg"] = round(
                angle_delta(yaw, W6_PAWN_FACING_YAW_DEG), 3)
        sec["threat_actors"].append(rec)

    sec["threat_actors"].sort(key=lambda r: (r.get("name") or "", r.get("label") or ""))
    sec["matched_count"] = len(sec["threat_actors"])
    say("HOME_THREAT scanned=%d matched=%d w6_pawn_facing_yaw=%.3f"
        % (sec["scanned_actors"], sec["matched_count"], W6_PAWN_FACING_YAW_DEG))
    for r in sec["threat_actors"]:
        rot = r.get("rotation") or {}
        loc = r.get("location") or {}
        sc = r.get("scale") or {}
        say("HOME_THREAT_ACTOR name=%s label=%s class=%s loc=(%.1f,%.1f,%.1f) "
            "rot=(roll=%.2f,pitch=%.2f,yaw=%.2f) scale=(%.3f,%.3f,%.3f) "
            "delta_intent=%s mis_rotated=%s"
            % (r.get("name"), r.get("label"), r.get("class"),
               float(loc.get("x", 0.0)), float(loc.get("y", 0.0)), float(loc.get("z", 0.0)),
               float(rot.get("roll", 0.0)), float(rot.get("pitch", 0.0)), float(rot.get("yaw", 0.0)),
               float(sc.get("x", 0.0)), float(sc.get("y", 0.0)), float(sc.get("z", 0.0)),
               r.get("yaw_delta_vs_intent_stage_deg"), r.get("mis_rotated")))
    return sec


# ------------------------------------------------------------------- step runner
def run_step(name, fn):
    say("STEP %s BEGIN" % name)
    try:
        sec = fn()
    except Exception:
        tb = traceback.format_exc()
        lines = tb.strip().splitlines()
        short = lines[-1] if lines else "exception"
        msg = "step %s failed: %s" % (name, short)
        R["errors"].append(msg)
        R["steps"][name] = {"ok": False, "error_count": 1, "traceback": tb}
        R[name] = {"ok": False, "error": msg, "errors": [short]}
        say("STEP %s FAIL %s" % (name, short))
        return
    if not isinstance(sec, dict):
        sec = {"value": sec}
    local = list(sec.get("errors") or [])
    for e in local:
        R["errors"].append("%s: %s" % (name, e))
    sec["ok"] = len(local) == 0
    R[name] = sec
    R["steps"][name] = {"ok": bool(sec["ok"]), "error_count": len(local)}
    say("STEP %s %s errors=%d" % (name, "OK" if sec["ok"] else "PARTIAL", len(local)))


def run():
    R["started_utc"] = iso()
    R["editor_pid"] = os.getpid()
    R["out_json"] = OUT_JSON
    try:
        R["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception as exc:
        R["meta_errors"].append("engine_version: %s" % exc)
    try:
        R["command_line"] = str(unreal.SystemLibrary.get_command_line())
    except Exception as exc:
        R["meta_errors"].append("command_line: %s" % exc)
        try:
            R["command_line"] = " ".join(str(a) for a in sys.argv)
            R["meta_errors"].append("command_line: fell back to sys.argv")
        except Exception:
            pass
    cmd = (R.get("command_line") or "").lower()
    if "-nullrhi" in cmd:
        R["rhi_mode"] = "nullrhi"
    elif cmd:
        R["rhi_mode"] = "rhi"
    else:
        R["rhi_mode"] = "UNVERIFIED"
    say("BEGIN version=%s pid=%s rhi=%s here=%s"
        % (PROBE_VERSION, R["editor_pid"], R["rhi_mode"], HERE))

    # Park is the EditorStartupMap -> identity check with NO reload; then asset probes
    # (map-independent), then Factory (load once; second section sees it current),
    # then Home (load once).
    run_step("park_rotators", section_park_rotators)
    run_step("materials_nanite", section_materials_nanite)
    run_step("factory_floor", section_factory_floor)
    run_step("factory_lights", section_factory_lights)
    run_step("home_threat", section_home_threat)

    maps_ok = True
    for m in MAP_ORDER:
        mi = R["maps"].get(m)
        if not mi or not mi.get("all_ok"):
            maps_ok = False
    R["all_maps_identity_ok"] = bool(maps_ok)
    R["finished_utc"] = iso()

    if R["errors"]:
        any_ok = any((v or {}).get("ok") for v in R["steps"].values())
        R["verdict"] = "PARTIAL" if any_ok else "FAIL"
    else:
        R["verdict"] = "PASS" if maps_ok else "FAIL"
    R["ok"] = 1 if R["verdict"] == "PASS" else 0

    wrote = False
    try:
        write_json(OUT_JSON, R)
        wrote = True
    except Exception as exc:
        R["errors"].append("write_json: %s" % exc)
    say("VERDICT %s ok=%d errors=%d all_maps_identity_ok=%s wrote_json=%s json=%s"
        % (R["verdict"], R["ok"], len(R["errors"]), R["all_maps_identity_ok"],
           wrote, OUT_JSON))
    emit_done(R["ok"], "json=%s verdict=%s errors=%d"
              % (OUT_JSON, R["verdict"], len(R["errors"])))


def main():
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        lines = tb.strip().splitlines()
        short = lines[-1] if lines else "exception"
        try:
            R["errors"].append("fatal: " + short)
            R["fatal_traceback"] = tb
            R["finished_utc"] = iso()
            R["verdict"] = "FAIL"
            R["ok"] = 0
            write_json(OUT_JSON, R)
        except Exception:
            pass
        try:
            unreal.log_error("[w26] GAP17PROBE FATAL\n" + tb)
        except Exception:
            pass
        try:
            print("[w26] GAP17PROBE FATAL: " + short)
            sys.stdout.flush()
        except Exception:
            pass
        emit_done(0, "json=%s verdict=FAIL" % OUT_JSON)


try:
    main()
except Exception:
    _tb = traceback.format_exc()
    try:
        unreal.log_error("[w26] GAP17PROBE FATAL\n" + _tb)
    except Exception:
        pass
    try:
        print("[w26] GAP17PROBE FATAL")
    except Exception:
        pass
    try:
        emit_done(0, "verdict=FAIL")
    except Exception:
        pass
