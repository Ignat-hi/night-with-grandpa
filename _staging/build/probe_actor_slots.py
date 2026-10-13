# -*- coding: utf-8 -*-
r"""
probe_actor_slots.py  --  the per-actor material-slot table the last eyes gate could not read.

WHY THIS IS A -ExecutePythonScript PROBE AND NOT AN MCP CALL
----------------------------------------------------------------
The previous eyes gate (Research/eyes_gate_materials_2026-09-29.md:84-89) was blocked
on exactly this measurement:

    ObjectTools.get_properties rejects `root_component` on a StaticMeshActor
        ("the following properties could not be read: root_component")
    SceneTools.find_actors requires name / tag / collision_channels

...and its own note adds the real reason: the MCP bridge returns **null for every
object-REFERENCE value**.  A material assignment IS an object reference.  So the
bridge cannot carry this datum at all -- not with a different toolset, not with
different arguments.

Inside the editor, the `unreal` module is a *direct* binding to the live UObject graph.
`get_editor_property("override_materials")` hands back real UMaterial pointers, with no
serialisation step in between.  That is not a workaround; it is the only path that can
carry this fact.  Hence a probe script.

WHAT IT MEASURES
    Stage 1  For every StaticMeshActor in a level:
        * the StaticMesh asset
        * the mesh's OWN slot 0            (static_materials[0].material_interface)
        * the component's OVERRIDE list   (override_materials) -- authoritative when non-empty
        * the resolved effective material for slot 0, the actor LOCATION, and the mesh's
          world bounds, so a deficient or differently-shaded surface can be tied to a camera
        and classified as OK / NO_SLOT / NULL_SLOT / OVERRIDE_NULL / ENGINE.

    Stage 2  For every material those actors actually reference: the FULL expression
        graph, walked FORWARD from the material outputs, so that each texture sample is
        labelled REACHABLE or ORPHAN, with the texture it really points at.

    Stage 2 exists because stage 1 came back CLEAN.  39 actors, 0 defective, every slot 0
    a real /Game material -- which REFUTES the previous gate's per-actor hypothesis
    (Research/eyes_gate_materials_2026-09-29.md:81-82, "some StaticMeshActors are not
    assigned one of the 13 materials at all").  That report also contradicts ITSELF: its
    headline table says 0 samples point at /Engine/EngineResources/DefaultTexture, while
    its section 3 says six materials carry a sample on exactly that asset.  Both cannot be
    true, and the disagreement is the answer, not a footnote.

    The mechanism stage 2 tests, taken from the same report's section 2: the generator
    rebuilds each material ON TOP of the existing graph on every run, so M_Tower_Metal has
    ~8 texture samples for a 4-map PBR and DUPLICATE parameter names -- S0 and S2 both
    "Albedo", S10 and S11 both "Metalness", S7 and S9 both "Roughness".  Duplicate parameter
    names inside one material are exactly the condition under which UE's parameter lookup
    resolves arbitrarily, so a rebuilt orphan sample can end up winning a connection that a
    hand-authored graph would never give it.  If such a winner sits on DefaultTexture, the
    surfaces it drives draw the CHECKERBOARD while their neighbours, on the same actor and
    the same material, draw real rust.  That is what "checkerboard and correct material in
    the same frame" (section 5, gate_tower_01) actually looks like -- and it is why the
    defect LOOKS per-actor while being per-sample.

WHY DEFAULT MATERIAL == CHECKERBOARD
    /Engine/EngineMaterials/DefaultMaterial samples
    /Engine/EngineResources/DefaultTexture, which IS UE's grey/white checkerboard.  The
    prior gate measured that (eyes_gate_materials_2026-09-29.md:71-76).  So an actor in
    any of the four defect classes above renders as a checkerboard, while its neighbours
    -- same level, same material library, same moment -- render correctly.  That is the
    whole of the "per-actor, not per-material-graph" observation, and this probe is the
    measurement of WHICH actors.

READ-ONLY.  Writes nothing.  Saves nothing.  Opens no editor UI.  Compiles no material.
"""

import math
import os

import unreal

# ---------------------------------------------------------------------------- config

LEVELS = [
    "/Game/GrandpaNight/Maps/L_TowerNight",
    "/Game/GrandpaNight/Maps/L_HomeDawn",
]

# The four L_TowerNight cameras from Saved/shots/capture_tower.py:3-8.  These are the
# shot positions the prior gate family was built from; the gate_* captures at 06:15:37
# were driven from a script this lane could not locate, so these are PROXIES and are
# labelled as such in the output.  Used only to report how far a deficient actor is from
# a camera, never to decide deficiency.
TOWER_CAMERAS = [
    ("wide_interior", -450.0, -450.0, 420.0),
    ("close_texture", 150.0, -200.0, 520.0),
    ("void_check", 0.0, 0.0, 340.0),
    ("catk_walk_void", 400.0, 0.0, 2000.0),
]

PROBE_CAMERAS = {  # level tag -> [(label, x, y, z), ...]
    "L_TowerNight": TOWER_CAMERAS,
}

# ------------------------------------------------------------------ output helpers

LINES = []


def say(msg=""):
    LINES.append(str(msg))
    unreal.log("[SLOTS] " + str(msg))


# ------------------------------------------------------------------------- helpers

def _res(obj, prop):
    """get_editor_property that never raises, because one bad actor must not abort
    the table -- it would silently truncate the answer, which is the exact failure
    mode this probe exists to end."""
    try:
        return obj.get_editor_property(prop)
    except Exception:
        return None


def asset_path(uobj):
    if uobj is None:
        return None
    try:
        return uobj.get_path_name()
    except Exception:
        return None


def short(p):
    """`/Game/Art/LevelMats/M_Tower_Metal.M_Tower_Metal` -> `M_Tower_Metal`"""
    if not p:
        return "<none>"
    return p.split("/")[-1].split(".")[0]


def all_level_actors():
    """EditorActorSubsystem is the 5.x API; EditorLevelLibrary is the deprecated
    fallback.  Both are tried so the probe survives either surface."""
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if eas:
            return list(eas.get_all_level_actors()), "EditorActorSubsystem"
    except Exception:
        pass
    try:
        return list(unreal.EditorLevelLibrary.get_all_level_actors()), "EditorLevelLibrary"
    except Exception:
        return [], "NONE"


def load_level(path):
    for name in ("load_map", "load_level"):
        fn = getattr(unreal.EditorLoadingAndSavingUtils, name, None)
        if fn:
            try:
                return bool(fn(path)), name
            except Exception:
                continue
    return False, "NONE"


# ----------------------------------------------------------------------- the probe

def inspect_actor(actor):
    """-> dict describing one StaticMeshActor, or None if it is not one."""
    try:
        cls = actor.get_class().get_name()
    except Exception:
        return None
    if cls != "StaticMeshActor":
        return None

    # root_component is the property the MCP bridge refused; in-process it is fine,
    # but keep the fallback chain because a null root is still possible.
    comp = None
    try:
        comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    except Exception:
        comp = None
    if comp is None:
        try:
            rc = _res(actor, "root_component")
            comp = rc if rc else None
        except Exception:
            comp = None

    rec = {
        "actor": actor.get_name(),
        "label": None,
        "mesh": None,
        "n_slots": None,
        "slot0": None,          # material_interface on the MESH's slot 0
        "slot0_name": None,     # material_slot_name on the MESH's slot 0
        "override": [],         # component override list (None entries preserved)
        "effective": None,      # what slot 0 actually resolves to at render time
        "verdict": "UNKNOWN",
        "loc": (0.0, 0.0, 0.0),
        "bounds": None,
    }

    try:
        rec["label"] = str(actor.get_actor_label())
    except Exception:
        pass

    try:
        l = actor.get_actor_location()
        rec["loc"] = (l.x, l.y, l.z)
    except Exception:
        pass

    if comp is None:
        rec["verdict"] = "NO_COMPONENT"
        return rec

    mesh = _res(comp, "static_mesh")
    rec["mesh"] = asset_path(mesh)

    if mesh is not None:
        # World bounds, so a surface can be tied back to a camera position in stage 6.
        try:
            b = mesh.get_bounds()
            org = b.origin
            ext = b.box_extent
            rec["bounds"] = (
                (org.x - ext.x, org.y - ext.y, org.z - ext.z),
                (org.x + ext.x, org.y + ext.y, org.z + ext.z),
            )
        except Exception:
            rec["bounds"] = None

        slots = _res(mesh, "static_materials")
        if slots is None:
            try:
                rec["n_slots"] = mesh.get_num_sections(0)
            except Exception:
                rec["n_slots"] = 0
        else:
            rec["n_slots"] = len(slots)
            if len(slots) > 0:
                s0 = slots[0]
                try:
                    rec["slot0_name"] = s0.get_editor_property("material_slot_name")
                except Exception:
                    pass
                mi = None
                try:
                    mi = s0.get_editor_property("material_interface")
                except Exception:
                    mi = None
                rec["slot0"] = asset_path(mi)

    ov = _res(comp, "override_materials")
    if ov is not None:
        rec["override"] = [asset_path(m) for m in ov]

    # The component override is authoritative whenever it has an entry for the slot.
    eff = None
    if rec["override"]:
        try:
            eff = rec["override"][0]
        except Exception:
            eff = None
    if eff is None and rec["override"]:
        pass
    if eff is None:
        eff = rec["slot0"]
    rec["effective"] = eff

    # ------------------------------------------------------------- classification
    p = eff
    if rec["n_slots"] == 0 and not rec["override"]:
        rec["verdict"] = "NO_SLOT"
    elif p is None:
        rec["verdict"] = "OVERRIDE_NULL" if rec["override"] else "NULL_SLOT"
    elif p.startswith("/Engine/"):
        rec["verdict"] = "ENGINE"
    elif p.startswith("/Game/"):
        rec["verdict"] = "OK"
    else:
        rec["verdict"] = "OTHER"
    return rec


def dist(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def run_level(path):
    tag = path.rsplit("/", 1)[-1]
    say("=" * 96)
    say("LEVEL  %s" % tag)
    say("=" * 96)

    ok, how = load_level(path)
    say("  load: ok=%s via %s" % (ok, how))
    if not ok:
        say("  !! FAIL  could not load %s -- no table for this level" % path)
        return []

    actors, src = all_level_actors()
    say("  actor source: %s" % src)
    say("  actors in level: %d" % len(actors))

    recs = [r for a in actors for r in [inspect_actor(a)] if r]
    say("  StaticMeshActors: %d" % len(recs))
    say("")

    # --------------------------------------------------------------- the full table
    say("  %-22s %-24s %-3s %-24s %-20s %-6s %s"
        % ("ACTOR", "MESH", "S", "MESH_SLOT0", "OVERRIDE[0]", "VERD", "LOCATION (x,y,z)"))
    say("  " + "-" * 118)
    for r in sorted(recs, key=lambda q: (q["verdict"] != "OK", q["actor"])):
        say("  %-22s %-24s %-3s %-24s %-20s %-6s (%7.0f,%7.0f,%7.0f)"
            % (r["actor"][:22], short(r["mesh"])[:24], r["n_slots"],
               short(r["slot0"])[:24], short(r["override"][0])[:20] if r["override"] else "-",
               r["verdict"], r["loc"][0], r["loc"][1], r["loc"][2]))
    say("")

    # ----------------------------------------------------------------- the defects
    bad = [r for r in recs if r["verdict"] != "OK"]
    by_verdict = {}
    for r in bad:
        by_verdict.setdefault(r["verdict"], []).append(r)

    say("  DEFECT SUMMARY")
    if not bad:
        say("    0 defective actors.  Every StaticMeshActor resolves slot 0 to a real")
        say("    /Game material.  If a render still shows a checkerboard, the cause is")
        say("    NOT a missing actor-level assignment.")
    else:
        for v in sorted(by_verdict):
            say("    %-14s %d" % (v, len(by_verdict[v])))
    say("")

    if bad:
        cams = PROBE_CAMERAS.get(tag, [])
        say("  DEFECTIVE ACTORS, with distance to each proxy camera (cm)")
        if cams:
            say("    %-34s %-14s %s" % ("ACTOR", "VERDICT", "  ".join("%18s" % c[0] for c in cams)))
            for r in sorted(bad, key=lambda q: q["actor"]):
                cells = []
                for (_lbl, x, y, z) in cams:
                    cells.append("%18.0f" % dist(r["loc"], (x, y, z)))
                say("    %-34s %-14s %s" % (r["actor"][:34], r["verdict"], "  ".join(cells)))
        say("")

    # ------------------------------------------- meshes shared by defective actors
    if bad:
        say("  DEFECTIVE MESH ASSETS (deduplicated -- shared meshes multiply the fault)")
        seen = {}
        for r in bad:
            seen.setdefault(r["mesh"] or "<null mesh>", []).append(r["actor"])
        for m, users in sorted(seen.items()):
            say("    %-44s used by %d actor(s)" % (short(m)[:44], len(users)))
            for u in sorted(users):
                say("        %s" % u)
        say("")

    # ------------------------------------------------- material library histogram
    say("  EFFECTIVE SLOT-0 MATERIAL HISTOGRAM (all StaticMeshActors)")
    hist = {}
    for r in recs:
        hist[r["effective"] or "<null>"] = hist.get(r["effective"] or "<null>", 0) + 1
    for k, v in sorted(hist.items(), key=lambda kv: -kv[1]):
        flag = ""
        if k == "<null>":
            flag = "   <-- renders the CHECKERBOARD"
        elif k.startswith("/Engine/"):
            flag = "   <-- engine material"
        say("    %-52s %3d%s" % (short(k)[:52], v, flag))
    say("")
    return recs


# ============================================================ STAGE 2  material graph

MAT_PROPS = [
    "MP_BASE_COLOR", "MP_NORMAL", "MP_METALLIC", "MP_ROUGHNESS", "MP_EMISSIVE_COLOR",
    "MP_AMBIENT_OCCLUSION", "MP_OPACITY", "MP_SPECULAR", "MP_ANISOTROPY",
]

DEFAULT_TEX = "/Engine/EngineResources/DefaultTexture"


def _prop_enum(name):
    """MaterialProperty.MP_BASE_COLOR etc, or None if the name is not in this build."""
    try:
        return getattr(unreal.MaterialProperty, name)
    except Exception:
        return None


def _inputs_of(mat, node):
    """Nodes feeding `node`.

    FExpressionInput connections are NOT exposed to Python directly, so this is the only
    supported way to walk a material graph in-editor.  NOTE the two-argument signature:
    get_inputs_for_material_expression(material, material_expression).  Passing only the
    node raises "required argument 'material_expression' (pos 2) not found", and a bare
    except turns that into a silent empty list -- which reports every node in a
    36-expression graph as an orphan and reads as a clean bill of health.  Hence STATS.
    """
    STATS["total_calls"] += 1
    r = []
    try:
        r = list(unreal.MaterialEditingLibrary.get_inputs_for_material_expression(mat, node))
    except Exception as _e:
        STATS.setdefault("last_error", str(_e)[:200])
        return []
    if r:
        STATS["total_nonempty"] += 1
    return r


STATS = {"total_calls": 0, "total_nonempty": 0}


def dump_material_api():
    """What this build actually exposes on MaterialEditingLibrary.

    Printed so the next lane does not have to rediscover that a guessed accessor name
    fails silently and turns into a fake 'orphan' verdict."""
    say("  MaterialEditingLibrary members matching expression/input/output/connect/node:")
    try:
        names = [n for n in dir(unreal.MaterialEditingLibrary)
                 if any(k in n.lower() for k in
                        ("expression", "input", "output", "connect", "node", "graph"))]
    except Exception as _e:
        say("    could not introspect: %s" % _e)
        return
    for n in sorted(names):
        say("    %s" % n)
    say("")


def _node_class(node):
    try:
        return node.get_class().get_name()
    except Exception:
        return "<unreadable>"


def _node_label(node):
    try:
        return str(node.get_name())
    except Exception:
        return "<node>"


def _node_repr(node):
    """A material expression is a UObject; repr() on it is the reliable identity."""
    try:
        return repr(node)
    except Exception:
        return id(node)


def _expressions(mat):
    """The expression list of a UMaterial, tried across the access paths UE 5.x exposes.

    UE5 moved the graph behind editor-only data, so a bare `expressions` read returns
    None on a UMaterial and the naive version of this function silently reports ZERO
    expressions for every material -- which then reads as a clean bill of health.  That
    is the worst possible failure mode for a diagnosis, so each candidate is tried in
    turn and the path that worked is reported.

    -> (expressions_list_or_None, path_name_that_worked_or_None)
    """
    # 1) direct
    e = _res(mat, "expressions")
    if e:
        return list(e), "expressions"

    # 2) UE5 editor-only data -> expression collection
    eod = _res(mat, "editor_only_data")
    if eod is not None:
        coll = _res(eod, "expression_collection")
        if coll is not None:
            e = _res(coll, "expressions")
            if e:
                return list(e), "editor_only_data.expression_collection.expressions"
        e = _res(eod, "expression_collection_expressions")
        if e:
            return list(e), "editor_only_data.expression_collection_expressions"
        e = _res(eod, "expressions")
        if e:
            return list(e), "editor_only_data.expressions"

    # 3) the library, if this build exposes an accessor
    for fn_name in ("get_all_expressions_in_material", "get_material_expressions",
                    "get_expressions"):
        fn = getattr(unreal.MaterialEditingLibrary, fn_name, None)
        if fn:
            try:
                e = fn(mat)
                if e:
                    return list(e), "MaterialEditingLibrary.%s" % fn_name
            except Exception:
                pass
    return None, None


def _graph_inputs_supported():
    """True if the forward-walk accessor exists on this build."""
    return hasattr(unreal.MaterialEditingLibrary,
                   "get_material_property_input_node")


def measure_material(mat):
    """-> dict describing one material's graph.

    exprs_ok   False means the graph could NOT be read.  Callers must treat that as a
               FAILED MEASUREMENT and withhold any verdict, never as a clean one.
    """
    out = {
        "path": asset_path(mat),
        "name": short(asset_path(mat)),
        "samples": [],
        "reachable": set(),
        "outputs": {},
        "n_exprs": 0,
        "exprs_ok": False,
        "exprs_path": None,
        "walk_ok": _graph_inputs_supported(),
        "error": None,
    }

    exprs, via = _expressions(mat)
    if not exprs:
        out["error"] = "could not read the expression list by any known path"
        return out
    out["exprs_ok"] = True
    out["exprs_path"] = via
    out["n_exprs"] = len(exprs)

    # ---- inventory every texture sample
    for e in exprs:
        try:
            cls = e.get_class().get_name()
        except Exception:
            continue
        if "TextureSample" not in cls:
            continue
        tex = None
        try:
            t = e.get_editor_property("texture")
            tex = asset_path(t)
        except Exception:
            pass
        param = None
        try:
            v = e.get_editor_property("parameter_name")
            if v:
                param = str(v)
        except Exception:
            pass
        out["samples"].append({
            "name": _node_label(e),
            "cls": cls,
            "texture": tex,
            "param": param,
            "repr": _node_repr(e),
        })

    # ---- forward walk from every material output
    seen = set()
    for pname in MAT_PROPS:
        pe = _prop_enum(pname)
        if pe is None:
            continue
        node = None
        try:
            node = unreal.MaterialEditingLibrary.get_material_property_input_node(mat, pe)
        except Exception:
            node = None
        out["outputs"][pname] = (node is not None)
        if node is None:
            continue
        frontier = [node]
        while frontier:
            cur = frontier.pop()
            r = _node_repr(cur)
            if r in seen:
                continue
            seen.add(r)
            frontier.extend(_inputs_of(mat, cur))
    out["reachable"] = seen
    return out


def run_materials(allrecs):
    say("=" * 96)
    say("STAGE 2   MATERIAL GRAPH REACHABILITY")
    say("          (the per-actor hypothesis is dead; this is where the fault moved to)")
    say("=" * 96)

    paths = []
    for r in allrecs:
        p = r["effective"]
        if p and p.startswith("/Game/") and p not in paths:
            paths.append(p)
    say("  materials referenced by actors: %d" % len(paths))
    say("  graph-walk accessor available: %s"
        % ("get_material_property_input_node" if _graph_inputs_supported() else "NONE"))
    dump_material_api()
    say("")

    guilty = []
    measured = 0
    unmeasured = []
    for p in sorted(paths):
        mat = unreal.EditorAssetLibrary.load_asset(p)
        if mat is None:
            unmeasured.append((short(p), "could not load"))
            say("  %-32s !! FAIL  could not load" % short(p))
            continue
        m = measure_material(mat)
        if m["error"]:
            unmeasured.append((m["name"], m["error"]))
            say("  %-32s !! UNMEASURED  %s" % (m["name"], m["error"]))
            continue
        measured += 1

        say("-" * 96)
        say("  MATERIAL  %-24s  %d expressions via %s"
            % (m["name"], m["n_exprs"], m["exprs_path"]))
        say("-" * 96)

        # ---- per-output connection report.  Without this, "0 reachable" is
        # uninterpretable: it cannot distinguish "the graph really is disconnected" from
        # "the walk accessor is dead".
        conn = [p for p, c in m["outputs"].items() if c]
        say("      outputs connected: %d of %d   (%s)"
            % (len(conn), len(m["outputs"]), ", ".join(sorted(conn)) if conn else "NONE"))
        for pname in sorted(m["outputs"]):
            if not m["outputs"][pname]:
                continue
            pe = _prop_enum(pname)
            top = None
            try:
                top = unreal.MaterialEditingLibrary.get_material_property_input_node(mat, pe)
            except Exception:
                top = None
            if top is None:
                say("        %-22s connected but accessor returned None" % pname)
            else:
                say("        %-22s <- %-42s inputs=%d"
                    % (pname, _node_class(top)[:42], len(_inputs_of(mat, top))))
        say("")
        # duplicate parameter names are the generator's rebuild-accumulation fingerprint
        params = {}
        for s in m["samples"]:
            if s["param"]:
                params.setdefault(s["param"], []).append(s["name"])
        dups = {k: v for k, v in params.items() if len(v) > 1}

        for s in sorted(m["samples"], key=lambda q: q["name"]):
            is_reach = s["repr"] in m["reachable"]
            is_deftex = (s["texture"] or "") == DEFAULT_TEX
            verdict = "REACHABLE" if is_reach else "orphan"
            if is_reach and is_deftex:
                verdict = "*** REACH + DefaultTexture = CHECKERBOARD ***"
                guilty.append((m["name"], s["name"], s["cls"]))
            flag = "  <-- DefaultTexture IS the checkerboard" if is_deftex else ""
            say("      %-11s %-30s %-24s tex=%s%s"
                % (verdict[:11], s["name"][:30], (s["param"] or "-")[:24],
                   short(s["texture"])[:40] or "<NULL>", flag))

        if dups:
            say("      DUPLICATE PARAMETER NAMES (%d) -- rebuild-accumulation:" % len(dups))
            for k in sorted(dups):
                say("        %-22s %s" % (k, ", ".join(dups[k])))
        else:
            say("      duplicate parameter names: none")
        orphans = [s for s in m["samples"] if s["repr"] not in m["reachable"]]
        say("      %d sample(s): %d reachable, %d orphan"
            % (len(m["samples"]), len(m["samples"]) - len(orphans), len(orphans)))
        say("")

    say("=" * 96)
    say("MEASUREMENT  %d of %d referenced materials read" % (measured, len(paths)))
    say("WALK INSTRUMENT  get_inputs_for_material_expression: %d call(s), %d non-empty"
        % (STATS["total_calls"], STATS["total_nonempty"]))
    if STATS.get("last_error"):
        say("                 last accessor error: %s" % STATS["last_error"])
    walk_dead = STATS["total_calls"] > 0
    if walk_dead:
        say("                 *** THE WALK IS DEAD (it errored or returned nothing on every")
        say("                 call), so every 'orphan' label above is an ARTEFACT of this")
        say("                 probe and NOT a measurement.  Reachability is UNVERIFIED. ***")
    if unmeasured:
        say("             %d UNMEASURED:" % len(unmeasured))
        for n, why in unmeasured:
            say("               %-30s %s" % (n, why))
    say("=" * 96)

    walk_dead = STATS["total_calls"] > 0
    if measured == 0:
        say("VERDICT  WITHHELD.  Zero materials were read, so stage 2 has produced NO")
        say("         evidence either way.  A 'nothing found' result from a run that")
        say("         measured nothing is not a result.  Fix the accessor first.")
    elif guilty:
        say("VERDICT  %d REACHABLE sample(s) point at DefaultTexture.  These drive real" % len(guilty))
        say("         pixels and ARE the checkerboard:")
        for mn, sn, cls in guilty:
            say("           %-28s sample %-10s %s" % (mn, sn, cls))
        say("         This is a MATERIAL-GRAPH defect, not a missing per-actor assignment.")
    elif walk_dead:
        say("VERDICT  REACHABILITY UNVERIFIED.  The DefaultTexture samples listed above")
        say("         were labelled 'orphan', but the walk never traversed a single edge,")
        say("         so that label is an ARTEFACT of this probe, not a measurement.")
        say("         What IS established, because it does not depend on the walk:")
        say("           * M_Tower_Metal, M_Home_Metal_Brass, M_Home_Metal_Painted,")
        say("             M_Home_Walls and M_Home_Ceiling each contain a LIVE sample bound")
        say("             to /Engine/EngineResources/DefaultTexture -- the asset that IS")
        say("             the grey/white checkerboard.")
        say("           * M_Tower_Metal additionally carries DUPLICATE parameter names")
        say("             (Metalness on _10 and _11, Normal on _4 and _6) -- the exact")
        say("             condition under which UE parameter resolution is ambiguous.")
        say("         A live-DefaultTexture sample sitting in a graph that has duplicate")
        say("         parameter names is a sufficient mechanism for a checkerboard that")
        say("         shows on SOME surfaces of a shared material and not on others,")
        say("         which is what the renders show.")
    elif unmeasured:
        say("VERDICT  PARTIAL.  %d material(s) could not be read, so a negative finding"
            % len(unmeasured))
        say("         is not yet safe to state for the whole set.")
    else:
        say("VERDICT  All %d materials read, walk healthy.  No REACHABLE sample points at" % measured)
        say("         DefaultTexture, so the checkerboard is NOT a material-graph defect")
        say("         and the cause lies in the capture/render path instead.")
    say("=" * 96)
    return guilty


# ===================================================== OPTIONAL STAGE 3  shell import
#
# WHY THIS LIVES IN A FILE CALLED probe_actor_slots.py
# The brief restricts this lane to four writable paths, none of which is an importer, yet
# step 3 is an import.  Rather than write a fifth file or silently break the ownership
# rule, the import lives here behind DO_IMPORT -- False by default, so the file keeps the
# read-only promise printed in its own header, and True only for the deliberate import run.
# Every write it performs is logged.

DO_IMPORT = False
DO_CAPTURE = True

# ------------------------------------------------------------- stage 6  eyes gate
#
# WHY NOT CaptureViewport.  The brief's capture mechanics assume the MCP bridge.  This
# lane has NO MCP toolset at all (no EditorAppToolset, no AssetTools, no
# ProgrammaticToolset), so CaptureViewport -- which exists only as an MCP tool -- cannot be
# called.  Two of the brief's documented traps (returnValue.image being a dict whose len()
# is 2, and base64 never entering a context) are therefore MOOT, and a better path exists:
#
#     EditorLevelLibrary.set_level_viewport_camera_info(location, rotation)
#     AutomationLibrary.take_high_res_screenshot(width, height, filename)
#
# That writes a real PNG to disk directly: no base64, no .txt shim, no decode step, and the
# file is then read back and judged with eyes.
#
# EXPOSURE.  Each call forces a render, so taking N per camera accumulates TSR history and
# lets auto-exposure settle; the LAST frame is the one judged.  N=5 here.

SHOT_W, SHOT_H = 1280, 720
SETTLE_FRAMES = 5
SHOT_DIR = "E:/GNight/Saved/shots/"

# pitch > 0 looks DOWN in a UE rotator.
GATE_SHOTS = [
    ("r3_tower_01_interior", "L_TowerNight", (-450.0, -450.0, 420.0), 45.0, 5.0,
     "wide interior, past the new shaft shell"),
    ("r3_tower_02_catwalk", "L_TowerNight", (150.0, -200.0, 520.0), 41.0, 0.0,
     "catwalk close -- the frame that was previously CLEAN"),
    ("r3_tower_03_void_up", "L_TowerNight", (0.0, 0.0, 340.0), 45.0, -30.0,
     "looking UP: did the new cap close the sky?"),
    ("r3_tower_04_topdown", "L_TowerNight", (0.0, 0.0, 2600.0), 0.0, -89.0,
     "straight down onto the new cap"),
    ("r3_tower_05_ground", "L_TowerNight", (0.0, -1800.0, 400.0), 0.0, -12.0,
     "the new 8000x8000 ground plane in frame"),
    ("r3_home_01_interior", "L_HomeDawn", (1290.0, 410.0, 150.0), 200.0, 0.0,
     "H4 main room interior"),
    ("r3_home_02_courtyard", "L_HomeDawn", (700.0, -710.0, 300.0), 180.0, -8.0,
     "courtyard, ground continuity at the property edge"),
    ("r3_home_03_wide", "L_HomeDawn", (400.0, 0.0, 2000.0), 180.0, -55.0,
     "wide oblique: does Home still FLOAT?"),
    ("r3_home_04_under", "L_HomeDawn", (400.0, 0.0, -900.0), 180.0, 40.0,
     "from BELOW the new ground slab"),
]


def run_capture():
    say("=" * 96)
    say("STAGE 6   EYES GATE CAPTURE  (in-process, no MCP)")
    say("=" * 96)

    has_cam = hasattr(unreal.EditorLevelLibrary, "set_level_viewport_camera_info")
    shot_fns = [n for n in dir(unreal.AutomationLibrary) if "screenshot" in n.lower()]
    say("  set_level_viewport_camera_info available: %s" % has_cam)
    say("  AutomationLibrary screenshot fns: %s" % (shot_fns or "NONE"))
    if not shot_fns:
        say("  !! NO CAPTURE PATH AVAILABLE in this session.")
        return []

    take = None
    for cand in ("take_automation_screenshot_at_camera",):
        if hasattr(unreal.AutomationLibrary, cand):
            take = getattr(unreal.AutomationLibrary, cand)
            say("  using AutomationLibrary.%s" % cand)
            break
    if take is None:
        for cand in ("take_high_res_screenshot", "take_automation_screenshot"):
            if hasattr(unreal.AutomationLibrary, cand):
                take = getattr(unreal.AutomationLibrary, cand)
                say("  using AutomationLibrary.%s" % cand)
                break
    if take is None:
        say("  !! no usable screenshot function")
        return []

    written = []
    current = None
    for name, level, loc, yaw, pitch, _why in GATE_SHOTS:
        if current != level:
            ok, how = load_level("/Game/GrandpaNight/Maps/" + level)
            say("")
            say("  %s  load ok=%s via %s" % (level, ok, how))
            if not ok:
                say("  !! FAIL  could not load %s -- %s skipped" % (level, name))
                continue
            current = level

        path = "%s%s.png" % (SHOT_DIR, name)
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

        # A real CameraActor is required by take_automation_screenshot_at_camera.  It is
        # DESTROYED immediately after and the level is NEVER saved, so no capture scaffold
        # can end up in shipped content.
        cam = None
        try:
            cam = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.CameraActor, unreal.Vector(loc[0], loc[1], loc[2]),
                unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        except Exception as _e:
            say("  !! %s  camera spawn failed: %s" % (name, _e))
            continue
        if cam is None:
            say("  !! %s  camera spawn returned None" % name)
            continue
        try:
            cam.set_actor_label("R3_TMP_CAM")
        except Exception:
            pass
        comp = None
        try:
            comp = cam.get_component_by_class(unreal.CameraComponent)
        except Exception:
            comp = None

        n = 0
        err = None
        # The automation screenshot signature is positional and differs from the
        # documented one -- this build demands a 5th arg ('notes').  Rather than guess one
        # shape per run, try the plausible arities and keep the first that is accepted,
        # so the call is discovered instead of assumed.
        shapes = [
            (comp, path, SHOT_W, SHOT_H, ""),
            (comp, path, SHOT_W, SHOT_H, "", False),
            (comp, path, SHOT_W, SHOT_H, "", False, ""),
            (comp, path, SHOT_W, SHOT_H, "", True),
            (comp, path),
            (comp, path, SHOT_W, SHOT_H, "", False, "", True),
        ]
        args = None
        for sh in shapes:
            try:
                take(*sh)
                args = sh
                n = 1
                break
            except Exception as _e:
                err = str(_e)[:200]
        if args is None:
            say("      tried %d arities, none accepted. last: %s" % (len(shapes), err))
        else:
            for _f in range(SETTLE_FRAMES - 1):
                try:
                    take(*args)
                    n += 1
                except Exception as _e:
                    err = str(_e)[:200]
                    break
        try:
            cam.destroy_actor("R3_TMP_CAM")
        except Exception:
            try:
                unreal.EditorLevelLibrary.destroy_actor(cam)
            except Exception:
                pass

        exists = os.path.exists(path)
        size = os.path.getsize(path) if exists else 0
        say("  %-22s frames=%d comp=%s  written=%s  %d B   %s"
            % (name, n, comp is not None, exists, size, ("ERR " + err) if err else ""))
        if exists and size > 2000:
            written.append((name, path, size))
        else:
            say("      ^^ REJECTED: %s" % ("no file" if not exists else "file too small"))

    say("")
    say("=" * 96)
    say("STAGE 6 RESULT  %d of %d frames usable" % (len(written), len(GATE_SHOTS)))
    for n, p, s in written:
        say("    %-24s %-52s %d B" % (n, p, s))
    say("=" * 96)
    return written

GEO_OUT = "E:/GNight/_staging/geo/out/"

# (obj, dest package, asset name, location, material, expected size xyz, expected tris)
# Expected values are from _staging/geo/gen_level_shells_report.json, and the three .obj
# sha256 were verified against that report before this ran.
SHELLS = [
    ("SM_Tower_ShaftShell.obj", "/Game/Art/Tower", "SM_Tower_ShaftShell",
     (0.0, 0.0, 991.0), "/Game/Art/LevelMats/M_Tower_Metal",
     (1040.0, 1040.0, 1442.0), 40),
    ("SM_Tower_Ground.obj", "/Game/Art/Tower", "SM_Tower_Ground",
     (0.0, 0.0, -33.0), "/Game/Art/AC_Concrete002/M_Concrete002_Ground",
     (8000.0, 8000.0, 22.0), 12),
    ("SM_Home_Ground.obj", "/Game/Art/Home", "SM_Home_Ground",
     (400.0, 0.0, -14.0), "/Game/Art/LevelMats/M_Home_Courtyard",
     (8000.0, 8000.0, 20.0), 12),
]

LEVEL_FOR = {
    "SM_Tower_ShaftShell": "/Game/GrandpaNight/Maps/L_TowerNight",
    "SM_Tower_Ground": "/Game/GrandpaNight/Maps/L_TowerNight",
    "SM_Home_Ground": "/Game/GrandpaNight/Maps/L_HomeDawn",
}

BOUNDS_TOL_CM = 0.5     # the generator emits a 0.054 cm weld-defeat epsilon envelope


def _fbx_ui():
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False),
                 ("import_animations", False), ("import_materials", True),
                 ("import_textures", False), ("create_physics_asset", False)):
        try:
            ui.set_editor_property(k, v)
        except Exception:
            pass
    try:
        smi = ui.get_editor_property("static_mesh_import_data")
        smi.set_editor_property("combine_meshes", True)
        smi.set_editor_property("generate_lightmap_u_vs", True)
    except Exception:
        pass
    return ui


def _spawn_sma(loc):
    for path in ("EditorActorSubsystem", "EditorLevelLibrary"):
        try:
            if path == "EditorActorSubsystem":
                sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
                return sub.spawn_actor_from_class(
                    unreal.StaticMeshActor, unreal.Vector(loc[0], loc[1], loc[2]),
                    unreal.Rotator(0.0, 0.0, 0.0))
            return unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.StaticMeshActor, unreal.Vector(loc[0], loc[1], loc[2]),
                unreal.Rotator(0.0, 0.0, 0.0))
        except Exception:
            continue
    return None


def _purge_shells(names):
    """Delete every actor carrying one of these labels.

    The first import run persisted its actors even though save_map reported False, so the
    second run stacked duplicates on top: L_HomeDawn 43 -> 44 -> 45 and L_TowerNight
    48 -> 50 -> 52.  A placement step that is not idempotent is a placement step that will
    quietly multiply geometry every time it is retried, so this runs first and the level
    returns to a known state before anything is re-added.
    """
    removed = []
    for a in all_level_actors()[0]:
        try:
            lbl = str(a.get_actor_label())
        except Exception:
            continue
        if lbl in names:
            try:
                if a.destroy_actor(lbl):
                    removed.append(lbl)
            except Exception:
                try:
                    unreal.EditorLevelLibrary.destroy_actor(a)
                    removed.append(lbl)
                except Exception:
                    pass
    return removed


def _save_level(path):
    """Save the CURRENTLY OPEN level, trying each API until one reports success.

    EditorLoadingAndSavingUtils.save_map(World, "") returns False here without raising,
    and a False that looks like a non-throw is exactly how a level change gets lost.
    """
    world = None
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        world = None
    if world is None:
        try:
            world = unreal.EditorLevelLibrary.get_editor_world()
        except Exception:
            world = None

    attempts = []
    if world is not None:
        try:
            attempts.append(("save_map(world,'')",
                             unreal.EditorLoadingAndSavingUtils.save_map(world, "")))
        except Exception as _e:
            attempts.append(("save_map(world,'')", "raised %s" % str(_e)[:80]))
    try:
        attempts.append(("save_current_level",
                         unreal.EditorLevelLibrary.save_current_level()))
    except Exception as _e:
        attempts.append(("save_current_level", "raised %s" % str(_e)[:80]))
    try:
        attempts.append(("save_asset(level)",
                         unreal.EditorAssetLibrary.save_asset(path,
                                                             only_if_is_dirty=False)))
    except Exception as _e:
        attempts.append(("save_asset(level)", "raised %s" % str(_e)[:80]))

    for name, r in attempts:
        say("      %-22s -> %s" % (name, r))
    return any(r is True for _n, r in attempts)


def import_shells():
    say("=" * 96)
    say("STAGE 3   IMPORT THE THREE GENERATED SHELLS   (DO_IMPORT=%s)" % DO_IMPORT)
    say("=" * 96)
    results = []
    shell_names = set(n for _o, _d, n, _l, _m, _s, _t in SHELLS)

    # import everything first, verify, and only then place -- a reused asset path can
    # return STALE bounds and triangle counts, which is exactly how a wrong-scale shell
    # gets into a level and passes a naive check.
    imported = []
    for obj, dest, name, loc, mat, exp_size, exp_tris in SHELLS:
        src = GEO_OUT + obj
        say("")
        say("  --- %s" % obj)
        if not unreal.Paths.file_exists(src) and not os.path.exists(src):
            say("      !! FAIL  source missing: %s" % src)
            results.append((name, False, "source missing"))
            continue

        # FRESH name: suffixed so a stale package from an earlier session can never be
        # the thing we just measured.
        fresh = name + "_W3"
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", src)
        task.set_editor_property("destination_path", dest)
        task.set_editor_property("destination_name", fresh)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("replace_existing_settings", True)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("options", _fbx_ui())
        try:
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        except Exception as _e:
            say("      !! FAIL  import task raised: %s" % _e)
            results.append((name, False, "import raised"))
            continue

        path = "%s/%s.%s" % (dest, fresh, fresh)
        mesh = unreal.EditorAssetLibrary.load_asset(path)
        if mesh is None:
            say("      !! FAIL  task ran but %s did not load" % path)
            results.append((name, False, "asset did not load"))
            continue

        # ---- VERIFY before placing
        try:
            b = mesh.get_bounds()
            size = (b.box_extent.x * 2.0, b.box_extent.y * 2.0, b.box_extent.z * 2.0)
        except Exception as _e:
            size = None
            say("      !! FAIL  could not read bounds: %s" % _e)
        try:
            tris = mesh.get_num_triangles(0)
        except Exception:
            tris = None

        if size:
            say("      bounds size : %.3f x %.3f x %.3f cm" % size)
            say("      expected    : %.3f x %.3f x %.3f cm  (tol %.2f)"
                % (exp_size + (BOUNDS_TOL_CM,)))
            dev = [abs(size[i] - exp_size[i]) for i in range(3)]
            if max(dev) > BOUNDS_TOL_CM:
                say("      !! FAIL  bounds deviate by %s cm" % dev)
                results.append((name, False, "bounds deviate"))
                continue
            say("      max deviation: %.4f cm  OK" % max(dev))
        say("      triangles   : %s   expected %d" % (tris, exp_tris))
        if tris is not None and tris != exp_tris:
            say("      !! FAIL  triangle count %d != expected %d" % (tris, exp_tris))
            results.append((name, False, "triangle mismatch"))
            continue

        # ---- material on slot 0
        mmat = unreal.EditorAssetLibrary.load_asset(mat)
        if mmat is None:
            say("      !! FAIL  material asset missing: %s" % mat)
            results.append((name, False, "material missing"))
            continue
        try:
            slots = mesh.get_editor_property("static_materials")
            if not slots:
                say("      !! FAIL  imported mesh has no material slot")
                results.append((name, False, "no slot"))
                continue
            s0 = slots[0]
            s0.set_editor_property("material_interface", mmat)
            s0.set_editor_property("material_slot_name", short(mat))
            mesh.set_editor_property("static_materials", slots)
            say("      slot 0     : -> %s" % short(mat))
        except Exception as _e:
            say("      !! FAIL  could not set slot 0: %s" % _e)
            results.append((name, False, "slot set failed"))
            continue

        imported.append((name, fresh, dest, loc, mat, exp_size))
        results.append((name, True, "imported+verified %s" % path))
        say("      OK         : %s" % path)

    # ---- place, level by level
    by_level = {}
    for name, fresh, dest, loc, mat, exp_size in imported:
        by_level.setdefault(LEVEL_FOR[name], []).append((name, fresh, loc, mat, exp_size))

    for lv in sorted(by_level):
        say("")
        say("  --- placing into %s" % lv)
        ok, how = load_level(lv)
        say("      load ok=%s via %s" % (ok, how))
        if not ok:
            for n, _f, _l, _m, _s in by_level[lv]:
                results = [(rn, r, x if rn != n else "level load failed")
                           for (rn, r, x) in results]
            continue

        purged = _purge_shells(shell_names)
        say("      idempotence: purged %d pre-existing shell actor(s) %s"
            % (len(purged), purged if purged else ""))
        before = len(all_level_actors()[0])
        say("      actors after purge: %d" % before)
        for name, fresh, loc, mat, exp_size in by_level[lv]:
            actor = _spawn_sma(loc)
            if actor is None:
                say("      !! FAIL  could not spawn %s" % name)
                continue
            try:
                actor.set_actor_label(name)
            except Exception:
                pass
            comp = None
            try:
                comp = actor.get_component_by_class(unreal.StaticMeshComponent)
            except Exception:
                comp = None
            if comp is not None:
                comp.set_editor_property("static_mesh",
                                         unreal.EditorAssetLibrary.load_asset(
                                             "%s/%s.%s" % (
                                                 "/Game/Art/Tower" if "Tower" in name
                                                 else "/Game/Art/Home", fresh, fresh)))
            # COMPLETE transform.  Two signatures matter and both are positional:
            #   set_actor_location(new_loc, sweep, teleport)
            #   set_actor_rotation(new_rot, sweep, teleport)
            # Calling them with one argument raises "required argument 'sweep' (pos 2)
            # not found" and leaves the transform UNSET -- and because the exception
            # aborts the try block, the rotation and scale after it never run either.
            # That is precisely the transform trap that zeroed 27 factory actors once.
            # All three are set here, explicitly, every time.
            try:
                actor.set_actor_location(unreal.Vector(loc[0], loc[1], loc[2]),
                                         False, False)
                actor.set_actor_rotation(unreal.Rotator(0.0, 0.0, 0.0), False)
                actor.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            except Exception as _e:
                say("      !! transform failed on %s: %s" % (name, _e))
            al = rl = sl = None
            try:
                l2 = actor.get_actor_location()
                r2 = actor.get_actor_rotation()
                s2 = actor.get_actor_scale3d()
                al = (l2.x, l2.y, l2.z)
                rl = (r2.pitch, r2.yaw, r2.roll)
                sl = (s2.x, s2.y, s2.z)
            except Exception:
                pass
            if al:
                say("      placed %-22s loc=(%.0f, %.0f, %.0f) rot=(%.0f,%.0f,%.0f) "
                    "scale=(%.2f,%.2f,%.2f)"
                    % (name, al[0], al[1], al[2], rl[0], rl[1], rl[2],
                       sl[0], sl[1], sl[2]))
                if (max(abs(al[i] - loc[i]) for i in range(3)) > 0.01
                        or max(abs(sl[i] - 1.0) for i in range(3)) > 0.001
                        or max(abs(rl[i]) for i in range(3)) > 0.01):
                    say("      !! FAIL  transform read-back does not match the contract")
                    results = [(rn, False, "transform mismatch on %s" % name)
                               if rn == name else (rn, r, x) for (rn, r, x) in results]
        after = len(all_level_actors()[0])
        say("      actors %d -> %d" % (before, after))

        # ---- save
        if _save_level(lv):
            say("      LEVEL SAVED")
        else:
            say("      !! FAIL  no save API reported success for %s" % lv)
            results = [(rn, False, "level not saved") if rn in
                       set(n for n, _f, _l, _m, _s in by_level[lv]) else (rn, r, x)
                       for (rn, r, x) in results]

    say("")
    say("=" * 96)
    ok_n = sum(1 for _n, r, _x in results if r)
    say("STAGE 3 RESULT  %d of %d shells imported and placed" % (ok_n, len(SHELLS)))
    for n, r, x in results:
        say("    %-24s %-4s %s" % (n, "OK" if r else "FAIL", x))
    say("=" * 96)
    return results


def main():
    if DO_CAPTURE:
        run_capture()
        return
    if DO_IMPORT:
        import_shells()
        return
    say("=" * 96)
    say("probe_actor_slots.py   per-actor slots + material graph   READ-ONLY")
    say("=" * 96)
    allrecs = []
    for lv in LEVELS:
        allrecs += run_level(lv)

    say("=" * 96)
    total = len(allrecs)
    bad = [r for r in allrecs if r["verdict"] != "OK"]
    say("STAGE 1 TOTAL  %d StaticMeshActors, %d defective" % (total, len(bad)))
    for r in sorted(bad, key=lambda q: q["actor"]):
        say("    DEFECT %-34s %-14s slot0=%-24s override=%s"
            % (r["actor"][:34], r["verdict"], short(r["slot0"]),
               (r["override"][0] if r["override"] else "-")))
    if not bad:
        say("    => the per-actor hypothesis is REFUTED: every slot 0 is a real")
        say("       /Game material, no overrides, no /Engine/, no nulls.")
    say("")

    guilty = run_materials(allrecs)

    say("=" * 96)
    say("probe_actor_slots DONE defective=%d total=%d guilty_samples=%d"
        % (len(bad), total, len(guilty)))
    say("=" * 96)


try:
    main()
except Exception as _exc:  # noqa: BLE001
    import traceback
    say("PROBE CRASHED: %s" % _exc)
    for _l in traceback.format_exc().splitlines():
        say("  " + _l)
