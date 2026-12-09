# -*- coding: utf-8 -*-
r"""
slot_dump.py -- read-only per-slot material dump for the level-materials job (P1-7).

WHY THIS FILE EXISTS
--------------------
ingest_level_materials.py stage 5 writes the MESH asset's FStaticMaterial[0]
MaterialInterface.  Stage 5b re-reads every table mesh asset.  Neither can see
per-actor OverrideMaterials, and a DRY report makes no slot claim at all.  This
script is the instrument the design calls V5.3 + V5.4:

  * MESH ASSET TABLE -- every FStaticMaterial of every SM_* asset in
    /Game/Art/Tower and /Game/Art/Home, with the material actually in each slot.
    This covers every pipeline mesh in the ingest tables and the extra Tower
    props the ingest does not own (SM_Tower_ShaftShell_V2 is the remaining one
    after the 2026-12-08 table extension).
  * ACTOR TABLE -- every StaticMeshComponent slot of every actor in all four
    levels, with the component override resolved first.  That is the V5.4 blind
    spot: a correctly assigned mesh can still be overridden per actor.
  * PHYSICAL MATERIAL TABLE (added 2026-12-08) -- the four floor meshes the
    surface contract names, resolved through each slot's MATERIAL ASSET with the
    engine's own getter.  The 2026-12-08 ingest repointed SM_Home_Ground from
    M_Home_Courtyard_Gravel (which carries PM_GN_WetConcrete) to
    M_Home_Courtyard (which carries none), silently turning ordinal 1 into 0
    while every slot-PATH check in this file stayed green.  The expected roster
    is parsed out of the C++ test, not duplicated here.

EXPECTED MATERIAL
-----------------
Not duplicated here.  ASSIGN / BORROW / FABRIC_ASSIGN / CONTENT_ROOT are parsed
out of E:/GNight/_staging/build/ingest_level_materials.py with `ast`, so this
script cannot drift from the pipeline.  A parse failure is a hard FAIL, never a
silent "expected = ?".  The expected path follows stage 5 exactly:
BORROW[obj] + "/" + material-name, otherwise /Game/Art/LevelMats + "/" + name.
Fabric expectation follows GN_MATERIALS_FABRIC (the same env channel the real
runner sets); launch the dump with the same intent as the ingest.

READ-ONLY CONTRACT
------------------
This file never writes a .uasset, .umap or Config entry.  It writes one JSON
report under this directory and nothing else.  A module-level AST self-scan
prints the count of write-ish call sites and must report zero.

API TRAPS HONOURED (each measured somewhere in this project)
------------------------------------------------------------
  * LevelEditorSubsystem.load_level / get_current_level -- EditorLoadingAndSavingUtils.load_level
    does NOT exist in 5.8 (_staging/w6_home_census.py:34-38).  Map name is
    asserted three independent ways (id.:50-66).
  * ONE load per level, sequential.  No world swapping inside a tick callback
    (_staging/homecol_pie.py:9-14: it produced a world leak and killed the run).
  * FULL CENSUS via EditorActorSubsystem.get_all_level_actors().
    find_actors() filters on LABEL and fails toward manufacturing work
    (AGENTS.md section 2.5), so it is deliberately not used.
  * get_components_by_class(StaticMeshComponent) -- _staging/build/art_pass_park.py:132,473.
  * static_materials / material_interface / material_slot_name --
    _staging/build/probe_actor_slots.py:231-250; UE 5.9 StaticMesh.h:505-542
    (FStaticMaterial::MaterialInterface :525-526, MaterialSlotName :529-530).
  * override_materials -- probe_actor_slots.py:252; UE 5.9 MeshComponent.h:31
    (UMeshComponent::OverrideMaterials).
  * get_actor_location()/get_actor_rotation()/get_actor_scale3d() --
    w6_home_census.py:117-119.  NOTE: get_actor_transform().rotation is a Quat
    in this build (_staging/build/eyes_flicker_gate_e4.py:784), so only the
    direct getters are used.
  * Rotator / Transform keyword forms are documented but NOT constructed here:
    this dump writes no transform.  If one ever is: unreal.Rotator(roll=,
    pitch=, yaw=) and unreal.Transform(location=, rotation=, scale=).  The MCP
    tool form is set_actor_transform(actor, xform, worldspace=True); the
    in-process method form is set_actor_transform(xform, sweep, teleport).
  * No bare except.  Every handler records the exception type, text and subject.
  * sys.stdout write_through=True -- _staging/w99_e1_clothfix.py:23-27; without
    it prints sit in an 8 KB block buffer until process exit and the runner's
    log poll sees nothing.

RUN (later, one editor lane; UBT must not be running)
------------------------------------------------------
  UnrealEditor-Cmd.exe E:\GNight\NightWithGrandpa.uproject -unattended -nopause
      -nosplash -log -NoLiveCoding -nullrhi
      -ExecutePythonScript=E:/GNight/_staging/roadmap/materials/slot_dump.py
      -abslog=E:/GNight/_staging/roadmap/materials/logs/slot_dump_<stamp>.log

VERDICT LINES
-------------
  SLOT_DUMP VERDICT: PASS|FAIL ...      -- did the MEASUREMENT complete?
  SLOT_DUMP CONFORMANCE: PASS|NOT-YET   -- are engine / null / mismatch all
                                           zero on L_TowerNight + L_HomeDawn
                                           and on the mesh assets, and does
                                           every floor mesh still resolve to
                                           its authored surface ordinal?
A PRE-run baseline is expected to read CONFORMANCE: NOT-YET with the four
documented deltas (design_materials.md 4.3).  POST-run acceptance requires
CONFORMANCE: PASS plus the run's own INGEST_LEVEL_MATERIALS VERDICT: PASS.
"""

import ast
import io
import json
import os
import re
import sys
import time
import traceback
from typing import Any

import unreal

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() \
    else r"E:\GNight\_staging\roadmap\materials"
INGEST = r"E:\GNight\_staging\build\ingest_level_materials.py"
PHYSMAT_TEST = r"E:\GNight\Source\GrandpaNight\Tests\GNPhysicalMaterialTests.cpp"

MESH_FOLDERS = ("/Game/Art/Tower", "/Game/Art/Home")
LEVELS = (
    ("L_ParkNight", "/Game/GrandpaNight/Maps/L_ParkNight"),
    ("L_FactoryNight", "/Game/GrandpaNight/Maps/L_FactoryNight"),
    ("L_TowerNight", "/Game/GrandpaNight/Maps/L_TowerNight"),
    ("L_HomeDawn", "/Game/GrandpaNight/Maps/L_HomeDawn"),
)
AFFECTED_LEVELS = ("L_TowerNight", "L_HomeDawn")
FABRIC_TRUE = ("1", "true", "TRUE", "yes", "YES")
WRITE_PREFIXES = ("set_", "save_", "delete_", "destroy_", "spawn_", "import_",
                  "create_", "rename_", "duplicate_")
MISSING = object()

PROBLEMS = []
ROWS_MESH = []
ROWS_ACTOR = []
ROWS_PHYSMAT = []
LEVEL_INFO = {}
STATS = {
    "mesh_assets": 0, "mesh_slots": 0, "mesh_engine": 0, "mesh_null": 0,
    "mesh_extra": 0, "pipeline_meshes_listed": 0, "pipeline_slot0_read": 0,
    "pipeline_ok": 0, "pipeline_mismatch": 0, "pipeline_engine": 0,
    "pipeline_null": 0, "actor_slots": 0, "actor_engine": 0, "actor_null": 0,
    "actor_mismatch": 0, "actor_ok": 0, "actor_extra": 0,
    "override_actors": 0, "override_engine": 0, "unreadable": 0,
    "levels_ok": 0, "actor_path_fallback": 0, "location_unreadable": 0,
    "physmat_roster": 0, "physmat_targets": 0, "physmat_ok": 0,
    "physmat_fail": 0, "physmat_unreadable": 0,
}

# ------------------------------------------------------------------ stdout


def _set_write_through():
    """E1 pattern: unbuffered prints so the -abslog poll sees progress."""
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                                      errors="replace", write_through=True)
        return True
    except (AttributeError, ValueError, OSError) as exc:
        print("[SLOTS] stdout wrapper failed: %s: %s" % (type(exc).__name__, exc))
        return False


WRITE_THROUGH = _set_write_through()


def P(msg=""):
    print("[SLOTS] " + str(msg))


def problem(where, what):
    rec = {"where": str(where), "what": str(what)}
    PROBLEMS.append(rec)
    P("PROBLEM %s: %s" % (where, what))


def read_prop(obj, prop, where) -> Any:
    """get_editor_property that returns MISSING instead of raising."""
    try:
        return obj.get_editor_property(prop)
    except Exception as exc:  # noqa: BLE001 -- the exception text is the receipt
        problem(where, "get_editor_property(%r) raised %s: %s"
                % (prop, type(exc).__name__, exc))
        return MISSING


def object_path(obj):
    if obj is None:
        return None
    try:
        return str(obj.get_path_name())
    except Exception as exc:  # noqa: BLE001
        problem("object_path", "%s: %s" % (type(exc).__name__, exc))
        return None


def short_name(path):
    if not path:
        return ""
    return str(path).rsplit("/", 1)[-1].split(".", 1)[0]


def package_path(path):
    """`/Game/A/B.B` -> `/Game/A/B`; used for path comparison only."""
    if not path:
        return None
    text = str(path)
    head, sep, tail = text.rpartition("/")
    leaf = tail.split(".", 1)[0]
    return (head + "/" + leaf) if sep else leaf


def classify(material_path, expected_path):
    if material_path is None:
        return "NULL"
    pkg = package_path(material_path)
    if pkg and pkg.startswith("/Engine/"):
        return "ENGINE"
    if expected_path:
        return "OK" if pkg == package_path(expected_path) else "MISMATCH"
    return "EXTRA"


def bump(bucket, key, amount=1):
    bucket[key] = bucket.get(key, 0) + amount


# ------------------------------------------------------- expected from ingest


def parse_ingest_tables(path):
    """Parse the literal tables out of ingest_level_materials.py.  No import.

    Executing the module would drag in its `unreal`-dependent code and all of
    its module-level state; ast.literal_eval reads only the four data tables.
    """
    errors = []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        tree = ast.parse(source, filename=path)
    except (OSError, SyntaxError) as exc:
        return None, ["could not read/parse %s: %s: %s"
                      % (path, type(exc).__name__, exc)]

    namespace = {}

    def literal(node, what):
        try:
            return ast.literal_eval(node)
        except (ValueError, SyntaxError) as exc:
            errors.append("%s is not a literal: %s" % (what, exc))
            return MISSING

    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if isinstance(target, ast.Name) and target.id in (
                "ASSIGN", "BORROW", "FABRIC_ASSIGN", "CONTENT_ROOT",
                "TOWER_MESHES", "HOME_MESHES"):
            value = literal(node.value, target.id)
            if value is not MISSING:
                namespace[target.id] = value
        elif (isinstance(target, ast.Subscript)
              and isinstance(target.value, ast.Name)
              and target.value.id in ("ASSIGN", "FABRIC_ASSIGN", "BORROW")):
            key_node = target.slice
            index_cls = getattr(ast, "Index", None)
            if index_cls is not None and isinstance(key_node, index_cls):
                # ast.Index is gone on 3.9+; kept for the 3.8 compat shim.  getattr
                # keeps pyright quiet about a narrowing it cannot see through a
                # dynamic class; the isinstance above is the only path here.
                key_node = getattr(key_node, "value", key_node)
            key = literal(key_node, "%s key" % target.value.id)
            value = literal(node.value, "%s[%s]" % (target.value.id, key))
            if key is not MISSING and value is not MISSING:
                namespace.setdefault(target.value.id, {})[key] = value
    return namespace, errors


def expected_table():
    """-> (EXPECTED, D_MAT) or (None, None) with PROBLEMS recording why."""
    namespace, errors = parse_ingest_tables(INGEST)
    if namespace is None:
        for err in errors:
            problem("expected_table", err)
        return None, None
    for err in errors:
        problem("expected_table", err)

    assign = namespace.get("ASSIGN") or {}
    borrow = namespace.get("BORROW") or {}
    fabric_assign = namespace.get("FABRIC_ASSIGN") or {}
    content_root = namespace.get("CONTENT_ROOT")
    # The expected mesh count is the ingest's own inventory (TOWER_MESHES + HOME_MESHES),
    # not a literal: the 2026-12-08 table extension moved it 34 -> 47 and a hardcoded
    # number here would print a stale notice on every green run.
    tower_meshes = namespace.get("TOWER_MESHES") or []
    home_meshes = namespace.get("HOME_MESHES") or []
    expected_mesh_count = len(tower_meshes) + len(home_meshes)
    if not assign:
        problem("expected_table", "ASSIGN parsed empty -- expected %d meshes from the ingest "
                "inventory" % expected_mesh_count)
        return None, None
    if not content_root:
        problem("expected_table", "CONTENT_ROOT parsed empty -- cannot resolve D_MAT")
        return None, None
    d_mat = str(content_root) + "/LevelMats"

    fabric = (os.environ.get("GN_MATERIALS_FABRIC") or "").strip() in FABRIC_TRUE
    effective = dict(assign)
    if fabric and fabric_assign:
        effective.update(fabric_assign)

    expected = {}
    malformed = []
    for obj, entry in effective.items():
        try:
            mat_name, slot_name, declared = entry
        except (TypeError, ValueError):
            malformed.append(str(obj))
            continue
        folder = borrow.get(obj) or d_mat
        expected[str(obj)] = {
            "path": "%s/%s" % (folder, mat_name),
            "slot_name": str(slot_name),
            "declared": int(declared),
        }
    if malformed:
        problem("expected_table", "malformed ASSIGN entries: %s" % ", ".join(malformed))
    P("EXPECTED_TABLE source=%s ASSIGN=%d BORROW=%d FABRIC_ASSIGN=%d D_MAT=%s fabric=%s"
      % (INGEST, len(assign), len(borrow), len(fabric_assign), d_mat,
         "1" if fabric else "0"))
    if expected_mesh_count and len(assign) != expected_mesh_count:
        P("EXPECTED_TABLE_NOTE ASSIGN=%d (TOWER_MESHES+HOME_MESHES=%d);"
          " the table is the authority, this is a notice" % (len(assign), expected_mesh_count))
    return expected, d_mat


# ----------------------------------------------------------- read-only proof


def scan_write_calls(path):
    """AST-scan this file for write-ish call sites; must be zero."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
    except (OSError, SyntaxError) as exc:
        return [], "could not scan own source: %s: %s" % (type(exc).__name__, exc)
    hits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute):
            name = str(func.attr)
        elif isinstance(func, ast.Name):
            name = str(func.id)
        else:
            continue
        if name.startswith(WRITE_PREFIXES):
            hits.append((getattr(node, "lineno", 0), name))
    return hits, None


# ------------------------------------------------------------- mesh assets


def load_mesh(path):
    try:
        mesh = unreal.load_asset(path)
    except Exception as exc:  # noqa: BLE001
        problem(path, "load_asset raised %s: %s" % (type(exc).__name__, exc))
        bump(STATS, "unreadable")
        return None
    if mesh is None:
        problem(path, "load_asset returned None")
        bump(STATS, "unreadable")
        return None
    return mesh


def slot_fields(slot, where):
    name = read_prop(slot, "material_slot_name", where)
    material = read_prop(slot, "material_interface", where)
    return name, material


# ------------------------------------------------------- physical materials


def parse_physmat_roster(path):
    """Parse the expected-surface table out of the C++ test.  No import, no copy.

    The test's `Targets[]` is the single roster of (mesh, expected surface).  A
    second hand-written copy here would be the "the help screen lies" defect
    this project keeps re-finding, so the roster is read from its owner.
    """
    try:
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
    except OSError as exc:
        return None, ["could not read %s: %s: %s" % (path, type(exc).__name__, exc)]
    start = source.find("static const FTarget Targets[]")
    if start < 0:
        return None, ["%s has no `static const FTarget Targets[]` block" % path]
    end = source.find("};", start)
    if end < 0:
        return None, ["the Targets[] block in %s has no closing `};`" % path]
    pattern = re.compile(
        r'\{\s*TEXT\("([^"]+)"\)\s*,\s*EGNSurfaceSlot::(\w+)\s*,\s*(-?\d+)\s*\}')
    roster = []
    for match in pattern.finditer(source[start:end]):
        roster.append({"mesh_path": match.group(1),
                       "slot": match.group(2),
                       "expected_ordinal": int(match.group(3))})
    if not roster:
        return [], ["the Targets[] block in %s yielded no entries" % path]
    return roster, []


def read_physmat(material, where):
    """Resolve a slot material's physical material OBJECT through the ENGINE getter.

    UMaterialInterface::GetPhysicalMaterial() is UFUNCTION(BlueprintCallable,
    Engine/Public/Materials/MaterialInterface.h:757-758).  It is the same call
    the C++ census makes, and it applies the two rules a raw field read would
    miss: a UMaterialInstance with bOverridePhysMaterial=0 reports its parent's
    surface (MaterialInstance.h:686-687, :751-753), and a null PhysMaterial
    reports GEngine->DefaultPhysMaterial, i.e. ordinal 0.

    ⛔ The ORDINAL is NOT read here.  get_editor_property("surface_type") on a
    UPhysicalMaterial CANNOT convert in this build: the field is
    TEnumAsByte<EPhysicalSurface> (a ByteProperty) and the Python glue's
    PythonizeEnumEntry path raises TypeError before any value is returned
    (PyConversion.cpp:1363-1372 getter branch -> PyConversion.cpp:837-858;
    measured 2026-12-09: four `<mesh>[0].physmat: get_editor_property(
    'surface_type') raised TypeError: Failed to convert property 'SurfaceType'
    (ByteProperty)` problems, one per roster target, operator note
    _staging/roadmap/w18/logs/w18_e6_slotdump_20261209-110533Z.log.copy).
    The ordinal comes from census_ordinal() below, which is the C++ route the
    C++ test itself trusts.
    """
    if material is MISSING or material is None:
        return None
    getter = getattr(material, "get_physical_material", None)
    if not callable(getter):
        problem(where, "%s exposes no get_physical_material()"
                % type(material).__name__)
        return None
    try:
        phys = getter()
    except Exception as exc:  # noqa: BLE001 -- the exception text is the receipt
        problem(where, "get_physical_material raised %s: %s"
                % (type(exc).__name__, exc))
        return None
    return phys


def struct_field(obj: Any, *candidates: str) -> Any:
    """Read a USTRUCT field by whichever name this build exposes.  Never raises.

    Same pattern as fix_home_ground_physmat.py:86-96, which this editor has
    already run green: a USTRUCT from a UFUNCTION answers get_editor_property()
    for one of the `bLoaded` / `b_loaded` spellings and getattr() for some of
    the others, and which one varies per field.
    """
    for name in candidates:
        try:
            return obj.get_editor_property(name)
        except Exception:  # noqa: BLE001 -- wrong spelling is the expected miss
            pass
    for name in candidates:
        try:
            return getattr(obj, name)
        except AttributeError:
            pass
    return MISSING


def census_ordinal(mesh_path, slot_index):
    """Resolve a mesh slot's EPhysicalSurface integer through the PROJECT census.

    UGNAudioDirector's own surface plumbing already reads the ordinal in C++
    through the ENGINE resolver -- FBodyInstance::GetComplexPhysicalMaterials
    then UPhysicalMaterial::DetermineSurfaceType then SurfaceTypeToFootstepSurface
    (GNPhysicalMaterialAuthor.h:170-211) -- so this is a stronger claim than a
    private field read, not a weaker one.  The roster above is parsed from the
    C++ test; the ordinal is read through the same library the test calls.

    Returns (ordinal, error_text).  ordinal is an int >= 0 or None; error_text
    is None iff ordinal is not None.
    """
    lib = getattr(unreal, "GNPhysicalMaterialAuthorLibrary", None)
    if lib is None:
        return None, "unreal.GNPhysicalMaterialAuthorLibrary is not exposed"
    try:
        census = lib.census_mesh_surfaces(mesh_path)
    except Exception as exc:  # noqa: BLE001 -- the exception text is the receipt
        return None, "census_mesh_surfaces(%s) raised %s: %s" % (
            mesh_path, type(exc).__name__, exc)
    if census is None:
        return None, "census_mesh_surfaces(%s) returned None" % mesh_path
    loaded = struct_field(census, "bLoaded", "b_loaded")
    if loaded is not True:
        failures = struct_field(census, "Failures", "failures")
        return None, "census did not load: %s" % (
            "MISSING" if failures is MISSING else repr(failures))
    slots = struct_field(census, "Slots", "slots")
    if slots is MISSING or slots is None:
        return None, "census exposes no Slots array"
    for slot in list(slots):
        index = struct_field(slot, "SlotIndex", "slot_index")
        if index is MISSING or index != slot_index:
            continue
        raw = struct_field(slot, "SurfaceOrdinal", "surface_ordinal")
        try:
            ordinal = int(raw)
        except (TypeError, ValueError):
            return None, "slot %d SurfaceOrdinal unreadable: %r" % (slot_index, raw)
        if ordinal < 0:
            return None, "slot %d SurfaceOrdinal is the INDEX_NONE sentinel" % slot_index
        return ordinal, None
    return None, "census carries no slot %d" % slot_index


def dump_physmat_targets():
    P("")
    P("=== PHYSICAL MATERIAL TABLE (V5.5, added 2026-12-08) ===")
    roster, errors = parse_physmat_roster(PHYSMAT_TEST)
    if roster is None:
        for error in errors:
            problem("physmat_roster", error)
        return
    STATS["physmat_roster"] = len(roster)
    P("PHYSMAT_ROSTER source=%s targets=%d" % (PHYSMAT_TEST, len(roster)))
    for entry in roster:
        mesh_path = entry["mesh_path"]
        where = short_name(mesh_path)
        mesh = load_mesh(mesh_path)
        if mesh is None:
            bump(STATS, "physmat_unreadable")
            continue
        slots_raw = read_prop(mesh, "static_materials", where)
        if slots_raw is MISSING or slots_raw is None:
            if slots_raw is not MISSING:
                problem(where, "static_materials read None")
            bump(STATS, "physmat_unreadable")
            continue
        slots = list(slots_raw)
        if not slots:
            problem(where, "no render slot -- the floor-surface contract cannot resolve")
            bump(STATS, "physmat_unreadable")
            continue
        slot_name, material = slot_fields(slots[0], "%s[0]" % where)
        material_path = object_path(material) if material is not MISSING else None
        phys = read_physmat(material, "%s[0].physmat" % where)
        phys_path = object_path(phys) if phys is not None else None
        ordinal, ord_err = census_ordinal(mesh_path, 0)
        if ordinal is None and ord_err:
            problem("%s[0].ordinal" % where, ord_err)
        expected = entry["expected_ordinal"]
        bump(STATS, "physmat_targets")
        if ordinal is None:
            verdict = "UNREADABLE"
            bump(STATS, "physmat_unreadable")
        elif ordinal == expected:
            verdict = "OK"
            bump(STATS, "physmat_ok")
        else:
            verdict = "MISMATCH"
            bump(STATS, "physmat_fail")
            P("PHYSMAT_FAIL %s slot 0 material=%s physmat=%s resolves ordinal %d,"
              " expected %d (%s) -- the slot may have been repointed to a material"
              " that does not carry the authored physical material"
              % (mesh_path, material_path or "<null>",
                 phys_path or "<engine default>", ordinal, expected, entry["slot"]))
        ROWS_PHYSMAT.append({
            "mesh": mesh_path,
            "slot_index": 0,
            "material_path": material_path,
            "slot_name": None if slot_name is MISSING else str(slot_name),
            "physmat_path": phys_path,
            "resolved_ordinal": ordinal,
            "expected_ordinal": expected,
            "expected_surface": entry["slot"],
            "verdict": verdict,
        })
        P("PHYSMAT %s | 0 | %s | %s | %s | ordinal=%s expected=%d | %s"
          % (mesh_path, material_path or "<null>",
             phys_path or "<engine default>",
             "?" if slot_name is MISSING else slot_name,
             "?" if ordinal is None else ordinal, expected, verdict))
    measured = STATS["physmat_targets"]
    if measured != len(roster):
        problem("physmat_table", "measured %d of %d roster targets"
                % (measured, len(roster)))
    P("PHYSMAT_TOTAL targets=%d/%d ok=%d fail=%d unreadable=%d"
      % (measured, len(roster), STATS["physmat_ok"], STATS["physmat_fail"],
         STATS["physmat_unreadable"]))


def dump_mesh_assets(expected):
    P("")
    P("=== MESH ASSET TABLE (V5.3) ===")
    P("MESH_HEADER mesh_path | slot_index | material_path | expected_material |"
      " slot_name | expected_slot_name | verdict")
    listed = set()
    for folder in MESH_FOLDERS:
        try:
            names = sorted(str(x) for x in (
                unreal.EditorAssetLibrary.list_assets(
                    folder, recursive=False, include_folder=False) or []))
        except Exception as exc:  # noqa: BLE001
            problem(folder, "list_assets raised %s: %s" % (type(exc).__name__, exc))
            continue
        P("LISTED %s assets=%d" % (folder, len(names)))
        for full in names:
            short = short_name(full)
            if not short.startswith("SM_"):
                continue
            listed.add(short)
            mesh = load_mesh(full)
            if mesh is None:
                continue
            slots_raw = read_prop(mesh, "static_materials", short)
            if slots_raw is MISSING or slots_raw is None:
                if slots_raw is not MISSING:
                    problem(short, "static_materials read None")
                bump(STATS, "unreadable")
                continue
            slots = list(slots_raw)
            exp = expected.get(short)
            bump(STATS, "mesh_assets")
            for index, slot in enumerate(slots):
                where = "%s[%d]" % (short, index)
                slot_name, material = slot_fields(slot, where)
                material_path = object_path(material) if material is not MISSING else None
                exp_path = exp["path"] if (exp and index == 0) else None
                exp_slot = exp["slot_name"] if (exp and index == 0) else None
                is_pipeline_slot0 = bool(exp and index == 0)
                if material is MISSING:
                    verdict = "UNREADABLE"
                    bump(STATS, "unreadable")
                else:
                    verdict = classify(material_path, exp_path)
                bump(STATS, "mesh_slots")
                if is_pipeline_slot0:
                    bump(STATS, "pipeline_slot0_read")
                if verdict == "ENGINE":
                    bump(STATS, "mesh_engine")
                    if is_pipeline_slot0:
                        bump(STATS, "pipeline_engine")
                elif verdict == "NULL":
                    bump(STATS, "mesh_null")
                    if is_pipeline_slot0:
                        bump(STATS, "pipeline_null")
                elif is_pipeline_slot0:
                    if verdict == "OK":
                        bump(STATS, "pipeline_ok")
                    elif verdict == "MISMATCH":
                        bump(STATS, "pipeline_mismatch")
                else:
                    bump(STATS, "mesh_extra")
                row = {
                    "mesh": full,
                    "short": short,
                    "slot_index": index,
                    "material_path": material_path,
                    "expected_material": exp_path,
                    "slot_name": None if slot_name is MISSING else str(slot_name),
                    "expected_slot_name": exp_slot,
                    "pipeline_member": bool(exp),
                    "verdict": verdict,
                }
                ROWS_MESH.append(row)
                P("MESH %s | %d | %s | %s | %s | %s | %s"
                  % (full, index, material_path or "<null>", exp_path or "-",
                     row["slot_name"] or "<none>", exp_slot or "-", verdict))

    STATS["pipeline_meshes_listed"] = len(sorted(listed & set(expected)))
    missing = sorted(set(expected) - listed)
    if missing:
        problem("mesh_table", "pipeline meshes not listed in %s: %s"
                % (" / ".join(MESH_FOLDERS), ", ".join(missing)))
    if STATS["pipeline_slot0_read"] != len(expected):
        problem("mesh_table", "pipeline slot 0 read on %d of %d meshes"
                % (STATS["pipeline_slot0_read"], len(expected)))
    P("MESH_TOTAL assets=%d pipeline_listed=%d/%d pipeline_slot0_read=%d slots=%d"
      " engine=%d null=%d mismatch=%d extra=%d unreadable=%d"
      % (STATS["mesh_assets"], STATS["pipeline_meshes_listed"], len(expected),
         STATS["pipeline_slot0_read"], STATS["mesh_slots"], STATS["mesh_engine"],
         STATS["mesh_null"], STATS["pipeline_mismatch"], STATS["mesh_extra"],
         STATS["unreadable"]))


# ---------------------------------------------------------------- levels


def map_assert(les, ues, tag):
    way1 = way2 = way3 = None
    try:
        level = les.get_current_level()
        way1 = str(level.get_path_name()) if level is not None else None
    except Exception as exc:  # noqa: BLE001
        problem(tag, "get_current_level raised %s: %s" % (type(exc).__name__, exc))
    try:
        world = ues.get_editor_world()
        way2 = str(world.get_path_name()) if world is not None else None
        way3 = str(world.get_name()) if world is not None else None
    except Exception as exc:  # noqa: BLE001
        problem(tag, "get_editor_world raised %s: %s" % (type(exc).__name__, exc))
    ok = bool(way1 and way2 and way3
              and tag in way1 and tag in way2 and tag in way3)
    P("MAP_ASSERT level=%s way1=%s way2=%s way3=%s ok=%s"
      % (tag, way1, way2, way3, ok))
    return ok, {"way1": way1, "way2": way2, "way3": way3}


def dump_level(les, ues, eas, tag, map_path, expected):
    P("")
    P("=== LEVEL %s ===" % tag)
    info = {"map_path": map_path, "counts": {
        "actors": 0, "mesh_components": 0, "slots": 0, "overrides": 0,
        "engine": 0, "null": 0, "mismatch": 0, "ok": 0, "extra": 0}}
    LEVEL_INFO[tag] = info

    try:
        les.load_level(map_path)
    except Exception as exc:  # noqa: BLE001
        problem(tag, "load_level raised %s: %s" % (type(exc).__name__, exc))
        return
    ok, ways = map_assert(les, ues, tag)
    info.update(ways)
    info["map_ok"] = ok
    if not ok:
        problem(tag, "map assert failed -- refusing to census this world")
        return
    bump(STATS, "levels_ok")

    try:
        actors = list(eas.get_all_level_actors())
    except Exception as exc:  # noqa: BLE001
        problem(tag, "get_all_level_actors raised %s: %s" % (type(exc).__name__, exc))
        return
    info["counts"]["actors"] = len(actors)
    P("ACTOR_CENSUS level=%s actors=%d source=EditorActorSubsystem.get_all_level_actors()"
      % (tag, len(actors)))

    P("ACTOR_HEADER actor_path | slot_index | material_path | expected_material |"
      " level | class | label | mesh_asset | slot_name | override | verdict")
    for actor in actors:
        try:
            cls = str(actor.get_class().get_name())
        except Exception as exc:  # noqa: BLE001
            problem(tag, "actor.get_class raised %s: %s" % (type(exc).__name__, exc))
            continue
        try:
            label = str(actor.get_actor_label())
        except Exception as exc:  # noqa: BLE001
            problem(tag, "%s.get_actor_label raised %s: %s"
                    % (cls, type(exc).__name__, exc))
            label = "?"
        try:
            actor_name = str(actor.get_name())
        except Exception as exc:  # noqa: BLE001
            problem(tag, "%s.get_name raised %s: %s" % (cls, type(exc).__name__, exc))
            actor_name = "?"
        try:
            actor_path = str(actor.get_path_name())
        except Exception as exc:  # noqa: BLE001
            actor_path = "%s:%s" % (map_path, actor_name)
            bump(STATS, "actor_path_fallback")
            P("ACTOR_PATH_FALLBACK %s %s: %s" % (tag, actor_name, exc))
        try:
            comps = list(actor.get_components_by_class(unreal.StaticMeshComponent) or [])
        except Exception as exc:  # noqa: BLE001
            problem(tag, "%s.get_components_by_class raised %s: %s"
                    % (actor_name, type(exc).__name__, exc))
            continue
        if not comps:
            continue
        try:
            loc = actor.get_actor_location()
            loc_text = "(%.0f,%.0f,%.0f)" % (loc.x, loc.y, loc.z)
        except Exception as exc:  # noqa: BLE001
            loc_text = "?"
            bump(STATS, "location_unreadable")
            P("LOCATION_UNREADABLE %s %s: %s" % (tag, actor_name, exc))

        for comp in comps:
            mesh = read_prop(comp, "static_mesh", "%s/%s" % (tag, actor_name))
            if mesh is MISSING or mesh is None:
                if mesh is not MISSING:
                    continue
                bump(STATS, "unreadable")
                continue
            mesh_path = object_path(mesh)
            mesh_short = short_name(mesh_path)
            slots_raw = read_prop(mesh, "static_materials", mesh_short)
            if slots_raw is MISSING or slots_raw is None:
                if slots_raw is not MISSING:
                    problem(mesh_short, "static_materials read None")
                bump(STATS, "unreadable")
                continue
            slots = list(slots_raw)
            overrides_raw = read_prop(comp, "override_materials",
                                      "%s/%s" % (tag, actor_name))
            if overrides_raw is MISSING:
                overrides = []
                bump(STATS, "unreadable")
            else:
                overrides = list(overrides_raw or [])
            info["counts"]["mesh_components"] += 1
            if overrides:
                bump(STATS, "override_actors")
                info["counts"]["overrides"] += 1
            exp = expected.get(mesh_short)
            total = max(len(slots), len(overrides))
            for index in range(total):
                where = "%s/%s[%d]" % (tag, actor_name, index)
                slot_name = None
                if index < len(slots):
                    name_raw = read_prop(slots[index], "material_slot_name", where)
                    slot_name = None if name_raw is MISSING else str(name_raw)
                    mesh_mat = read_prop(slots[index], "material_interface", where)
                    if mesh_mat is MISSING:
                        mesh_method_path = MISSING
                    else:
                        mesh_method_path = object_path(mesh_mat)
                else:
                    mesh_method_path = None
                override_defined = index < len(overrides)
                override = overrides[index] if override_defined else None
                override_path = object_path(override) if override is not None else None
                if override_path is not None:
                    effective = override_path
                    override_col = "override"
                elif override_defined and override is None:
                    effective = mesh_method_path if mesh_method_path is not MISSING else None
                    override_col = "null-override"
                else:
                    effective = mesh_method_path if mesh_method_path is not MISSING else None
                    override_col = "-"
                override_pkg = package_path(override_path) if override_path else None
                if override_pkg and override_pkg.startswith("/Engine/"):
                    bump(STATS, "override_engine")
                exp_path = exp["path"] if (exp and index == 0) else None
                if mesh_method_path is MISSING and override_path is None:
                    verdict = "UNREADABLE"
                    bump(STATS, "unreadable")
                else:
                    verdict = classify(effective, exp_path)
                bump(STATS, "actor_slots")
                info["counts"]["slots"] += 1
                bucket_key = {"ENGINE": "engine", "NULL": "null",
                              "MISMATCH": "mismatch", "OK": "ok"}.get(verdict, "extra")
                if bucket_key == "extra":
                    bump(info["counts"], "extra")
                    bump(STATS, "actor_extra")
                else:
                    bump(info["counts"], bucket_key)
                    bump(STATS, "actor_" + bucket_key)
                row = {
                    "actor_path": actor_path,
                    "slot_index": index,
                    "material_path": effective,
                    "expected_material": exp_path,
                    "level": tag,
                    "class": cls,
                    "label": label,
                    "location": loc_text,
                    "mesh_asset": mesh_path,
                    "slot_name": slot_name,
                    "override": override_col,
                    "pipeline_member": bool(exp),
                    "verdict": verdict,
                }
                ROWS_ACTOR.append(row)
                P("ACTOR %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s"
                  % (actor_path, index, effective or "<null>", exp_path or "-",
                     tag, cls, label, mesh_path, slot_name or "<none>",
                     override_col, verdict))

    counts = info["counts"]
    if counts["slots"] == 0:
        problem(tag, "0 static-mesh slots enumerated -- the instrument measured nothing")
    P("LEVEL_TOTAL level=%s actors=%d mesh_components=%d slots=%d overrides=%d"
      " engine=%d null=%d mismatch=%d extra=%d"
      % (tag, counts["actors"], counts["mesh_components"], counts["slots"],
         counts["overrides"], counts["engine"], counts["null"],
         counts["mismatch"], counts["extra"]))


# ------------------------------------------------------------------ main


def main():
    P("slot_dump.py -- READ-ONLY per-slot material dump (V5.3 + V5.4)")
    P("stdout write_through=%s" % ("True" if WRITE_THROUGH else "False"))
    P("script=%s" % (os.path.join(HERE, "slot_dump.py")))

    hits, scan_error = scan_write_calls(os.path.join(HERE, "slot_dump.py"))
    if scan_error:
        problem("read_only_scan", scan_error)
        P("READ_ONLY_SCAN UNKNOWN")
    else:
        P("READ_ONLY_SCAN write_api_calls=%d %s"
          % (len(hits), hits if hits else "(none)"))
        if hits:
            problem("read_only_scan", "write-ish call sites present: %s" % hits)

    expected, d_mat = expected_table()
    if expected is None:
        P("SLOT_DUMP VERDICT: FAIL expected-table parse failed; no measurement")
        P("DONE")
        return

    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    P("SUBSYSTEMS LevelEditorSubsystem=%s UnrealEditorSubsystem=%s EditorActorSubsystem=%s"
      % (les is not None, ues is not None, eas is not None))
    if les is None or ues is None or eas is None:
        P("SLOT_DUMP VERDICT: FAIL a required editor subsystem is unavailable")
        P("DONE")
        return

    dump_mesh_assets(expected)
    dump_physmat_targets()

    # ONE load per level, sequential; no back-and-forth world swapping.
    for tag, map_path in LEVELS:
        dump_level(les, ues, eas, tag, map_path, expected)

    affected_engine = sum(LEVEL_INFO.get(t, {}).get("counts", {}).get("engine", 0)
                          for t in AFFECTED_LEVELS)
    affected_null = sum(LEVEL_INFO.get(t, {}).get("counts", {}).get("null", 0)
                        for t in AFFECTED_LEVELS)
    affected_mismatch = sum(LEVEL_INFO.get(t, {}).get("counts", {}).get("mismatch", 0)
                            for t in AFFECTED_LEVELS)

    conformance_ok = (
        STATS["mesh_engine"] == 0
        and STATS["mesh_null"] == 0
        and STATS["pipeline_mismatch"] == 0
        and STATS["pipeline_engine"] == 0
        and STATS["pipeline_null"] == 0
        and STATS["pipeline_slot0_read"] == len(expected)
        and affected_engine == 0
        and affected_null == 0
        and affected_mismatch == 0
        and STATS["override_engine"] == 0
        and STATS["physmat_fail"] == 0
    )

    measurement_ok = (
        STATS["levels_ok"] == len(LEVELS)
        and STATS["pipeline_meshes_listed"] == len(expected)
        and STATS["pipeline_slot0_read"] == len(expected)
        and STATS["mesh_assets"] >= len(expected)
        and STATS["unreadable"] == 0
        and STATS["physmat_roster"] > 0
        and STATS["physmat_targets"] == STATS["physmat_roster"]
        and STATS["physmat_unreadable"] == 0
        and len(PROBLEMS) == 0
    )

    stamp = time.strftime("%Y%m%d-%H%M%SZ", time.gmtime())
    out_path = os.path.join(HERE, "slot_dump_%s.json" % stamp)
    payload = {
        "generated_utc": stamp,
        "script": os.path.join(HERE, "slot_dump.py"),
        "ingest_table_source": INGEST,
        "d_mat": d_mat,
        "fabric_expected": (os.environ.get("GN_MATERIALS_FABRIC") or "").strip()
                            in FABRIC_TRUE,
        "levels": list(LEVELS),
        "affected_levels": list(AFFECTED_LEVELS),
        "stats": STATS,
        "problems": PROBLEMS,
        "levels_info": LEVEL_INFO,
        "mesh_rows": ROWS_MESH,
        "actor_rows": ROWS_ACTOR,
        "physmat_rows": ROWS_PHYSMAT,
        "measurement_ok": measurement_ok,
        "conformance_ok": conformance_ok,
    }
    try:
        with open(out_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=1, default=str)
        P("JSON -> %s" % out_path)
    except OSError as exc:
        problem("json", "could not write %s: %s: %s"
                % (out_path, type(exc).__name__, exc))
        measurement_ok = False

    P("TOTAL levels=%d/%d mesh_assets=%d pipeline=%d/%d mesh_slots=%d"
      " actor_slots=%d engine=%d null=%d mismatch=%d overrides=%d override_engine=%d"
      " unreadable=%d physmat=%d/%d physmat_fail=%d problems=%d"
      % (STATS["levels_ok"], len(LEVELS), STATS["mesh_assets"],
         STATS["pipeline_meshes_listed"], len(expected), STATS["mesh_slots"],
         STATS["actor_slots"], STATS["mesh_engine"] + STATS["actor_engine"],
         STATS["mesh_null"] + STATS["actor_null"],
         STATS["pipeline_mismatch"], STATS["override_actors"],
         STATS["override_engine"], STATS["unreadable"],
         STATS["physmat_targets"], STATS["physmat_roster"],
         STATS["physmat_fail"], len(PROBLEMS)))
    P("SLOT_DUMP VERDICT: %s levels=%d/%d mesh_assets=%d pipeline=%d/%d"
      " actor_slots=%d engine=%d null=%d mismatch=%d unreadable=%d"
      " physmat=%d/%d problems=%d"
      % ("PASS" if measurement_ok else "FAIL", STATS["levels_ok"], len(LEVELS),
         STATS["mesh_assets"], STATS["pipeline_meshes_listed"], len(expected),
         STATS["actor_slots"],
         STATS["mesh_engine"] + STATS["actor_engine"],
         STATS["mesh_null"] + STATS["actor_null"], STATS["pipeline_mismatch"],
         STATS["unreadable"],
         STATS["physmat_targets"], STATS["physmat_roster"], len(PROBLEMS)))
    P("SLOT_DUMP CONFORMANCE: %s scope=%s mesh_engine=%d mesh_null=%d"
      " pipeline_mismatch=%d pipeline_slot0_read=%d/%d affected_engine=%d"
      " affected_null=%d affected_mismatch=%d override_engine=%d"
      " physmat_fail=%d physmat=%d/%d"
      % ("PASS" if conformance_ok else "NOT-YET", "+".join(AFFECTED_LEVELS),
         STATS["mesh_engine"], STATS["mesh_null"], STATS["pipeline_mismatch"],
         STATS["pipeline_slot0_read"], len(expected), affected_engine,
         affected_null, affected_mismatch, STATS["override_engine"],
         STATS["physmat_fail"], STATS["physmat_targets"],
         STATS["physmat_roster"]))
    P("DONE")


try:
    main()
except SystemExit:
    P("exiting on SystemExit")
except Exception:  # noqa: BLE001 -- the traceback is the receipt, and DONE must print
    for line in traceback.format_exc().splitlines():
        P(line)
    P("SLOT_DUMP VERDICT: FAIL unhandled exception")
    P("DONE")
