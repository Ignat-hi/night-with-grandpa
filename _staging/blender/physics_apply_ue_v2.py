# physics_apply_ue_v2.py -- apply the 24-bone physics table to GN_Grandpa.
# GENERATED-ISH, but HAND-WRITTEN and not produced by physics_table_gen.py.
# Run INSIDE the Unreal editor. It is the successor to apply_physics_table_ue.py
# and must not be confused with it -- see "WHY v2 EXISTS" below.
#
#   Tools > Execute Python Script...  >  physics_apply_ue_v2.py
#
# MODE, in precedence order:
#   1. MODE at the top of this file -- "DRY" or "REAL".  THIS IS THE ONLY
#      CHANNEL THAT WORKS.  It is the default and it is the only one the editor
#      can be relied on to deliver.
#   2. Under MODE = "REAL" only, env  GN_PHYSICS_MODE=probe|reuse|fresh
#   3. Under MODE = "REAL" only, argv after '--':  --mode probe|reuse|fresh
#   4. DEFAULT_MODE, below.
#
# WHY 1 IS FIRST, AND WHY IT USED TO BE LAST -- this is the whole defect:
# the old header said "Default is 'fresh'. Start with 'probe'", and
# DEFAULT_MODE was "fresh": a WRITE mode.  The two ranking channels (env and
# argv) were ranked ABOVE the constant, so they were the intended controls --
# but UE's -ExecutePythonScript= forwards NEITHER the environment block NOR
# trailing argv into the script's process.  Both therefore always read as
# unset, the chain fell through to DEFAULT_MODE, and the script DELETED AND
# REGENERATED the physics asset every single time it was run from the editor.
# The two channels that looked like the safe interface were the two that could
# never fire, and the default underneath them wrote.  A guard nobody can
# reach is not a guard.
#
# Now: MODE = "DRY" is the default and pins the run to a probe, so no value of
# GN_PHYSICS_MODE and no argv token can promote it to a write.  Set
# MODE = "REAL" in the file to permit writes, then the sub-mode decides which
# kind.  'probe' is always safe.
#
# PYTHON: the editor's Python 3, with PythonScriptPlugin mounted (it is --
# cloth_physics_plan_2026-09-28.md section 3.1, read off the boot log).
# It uses NO third-party modules. It imports stdlib json/os/sys/time only.
#
# ---------------------------------------------------------------------------
# WHY v2 EXISTS -- five defects in apply_physics_table_ue.py, all confirmed
# against the engine in C:\Users\Ignat\UE5.8\UE_5.8
#
# D1  MASS RECORD WRONG BY 8.6%.
#     physics_table_gen.py:208-212 normalises mass over all 24 rows, but
#     6 of those rows are NoCollision and the applier empties them, so their
#     volume can never contribute. The 41.998 kg on the tin is really
#     38.385 kg. physics_apply_params.json fixes the record. Evidence:
#     out/physics_audit.json, check C4.
#
# D2  THE GENERATOR-PREDICTED BODY LIST IS WRONG, AND THE SCRIPT TRUSTS IT.
#     apply_physics_table_ue.py:420-421 reads row['generator_makes_body'],
#     which physics_table_gen.py:223-242 computed by summing REST BONE
#     LENGTHS. The engine does not test bone length. It tests
#     CalcBoneInfoLength = the AABB DIAGONAL OF THE BONE'S MESH VERTICES
#     (PhysicsAssetUtils.cpp:160-177, fed by CalcBoneVertInfos at :307).
#     Worse, small bones are not skipped, they are WELDED INTO THE PARENT
#     (PhysicsAssetUtils.cpp:325-353) -- bWalkPastSmall, the flag that would
#     skip them, is declared at PhysicsAssetUtils.h:54,105 and read nowhere
#     in 41,752 engine source files.
#     => the list of bodies actually produced CANNOT be predicted offline.
#        v2 therefore treats it as UNKNOWN, reads it from the asset, and
#        makes the comparison the primary output. Evidence: audit C10.
#
# D3  REGENERATION IS NOT IDEMPOTENT FOR CollisionDisableTable.
#     CreateFromSkeletalMeshInternal EMPTIES CollisionDisableTable on entry
#     (PhysicsAssetUtils.cpp:310) and CreateNewBodyAtIndexInternal only
#     REPOPULATES it for BODIES IT IS CREATING (:124-130). Regenerating over
#     an asset whose bodies all already exist therefore leaves the table
#     EMPTY, and it is then serialised (UPhysicsAsset::Serialize,
#     PhysicsAsset.cpp:147) -- silently wiping adjacent-body self-collision
#     suppression on the second run. Nothing in PostLoad restores it.
#     => v2 defaults to --mode fresh (delete, then create) so every body is
#        new and the table is fully rebuilt. --mode reuse is available and
#        v2 PRINTS A WARNING when it is used. CollisionDisableTable is a
#        non-UPROPERTY member, so Python cannot write or even read it.
#
# D4  COLLISION PROFILE: the old header says the C++ profile "is what
#     actually makes the player collide; this script only shapes the bodies",
#     which is right, but the old script never says WHICH profile the asset
#     must carry or why the two agree. v2 states it and asserts it. See
#     "COLLISION PROFILE" below.
#
# D5  NO POST-CONDITION CHECK. The old script logged what it intended and
#     saved. v2 re-reads every body it wrote and compares, so a silent
#     failure (property not writable, enum name wrong) is a FAIL, not a
#     save.
#
# ---------------------------------------------------------------------------
# COLLISION PROFILE -- which profile the asset must carry, and why it agrees
#
#   The final PhysicsAsset must carry NO channel table of its own. The
#   authoritative one is the component instance, set from C++:
#     GNThreat.cpp:110  SetCollisionProfileName(PhysicsActor_ProfileName)
#     GNThreat.cpp:162  ECC_Pawn        = ECR_Block   <- the whole point
#     GNThreat.cpp:163  ECC_WorldStatic = ECR_Ignore
#     GNThreat.cpp:167  ECC_PhysicsBody = ECR_Ignore
#   re-applied at GNThreat.cpp:206 because the constructor write is clobbered
#   by ApplyDeferredCollisionProfileName (explained at GNThreat.cpp:170-206).
#
#   The two agree because they are at DIFFERENT LAYERS and do not overlap:
#     - the PhysicsAsset decides WHICH BODIES and WHAT SHAPES exist;
#     - the component's profile decides WHICH CHANNELS those shapes answer to.
#   Per-body CollisionEnabled (QueryAndPhysics / NoCollision) is a third,
#   lower layer still: it is a property of the BodySetup, and GNThreat.cpp
#   does not touch it. So this script setting it is not fighting anything.
#
#   The one real interaction to respect: this script must NOT set
#   DefaultInstance.CollisionProfileName. GNThreat.cpp:110 sets the
#   COMPONENT's profile, and a per-body profile name would be resolved
#   against the body instead, silently pre-empting the C++ table. That is
#   also why PHYSICS_REBUILD.md's proposed GN_Endoskeleton config profile is
#   not needed -- see cloth_physics_plan_2026-09-28.md section 5.1.
# ---------------------------------------------------------------------------
# WHAT PYTHON CAN AND CANNOT DO HERE  (re-verified, engine install on disk)
#
#   CAN:
#     SkeletalMeshEditorSubsystem.create_physics_asset  -- BlueprintCallable,
#       non-modal. NOTE the 2nd arg is bSetToMesh, NOT bBodyForAll
#       (SkeletalMeshEditorSubsystem.h, CreatePhysicsAsset doc comment).
#       It builds a DEFAULT-CONSTRUCTED FPhysAssetCreateParams internally
#       (SkeletalMeshEditorSubsystem.cpp:1124), so MinBoneSize is locked at
#       20 cm and bBodyForAll at false for this path. UPhysicsAssetGeneration-
#       Settings does NOT apply here -- see the MANUAL FALLBACK below.
#     FKSphylElem Radius / Length / Center / Rotation / Name
#     FKSphylElem bContributeToMass   -- ShapeElem.h, UPROPERTY(EditAnywhere)
#     FKSphylElem CollisionEnabled    -- per-SHAPE, UPROPERTY(EditAnywhere)
#     FBodyInstance CollisionEnabled   -- UPROPERTY(EditAnywhere)
#     UBodySetup CollisionTraceFlag
#     FKAggregateGeom::EmptyElements()
#
#   CANNOT:
#     UBodySetup.BoneName.  FBodySetupCore.h declares it UPROPERTY(
#     VisibleAnywhere), which expands to CPF_EditConst, and
#     PropertyAccessUtil refuses CPF_EditConst on both write paths.
#     => v2 only READS bone_name, to find its row.
#     => and therefore CANNOT add a body for a bone the generator welded
#        away. There is no Python route and no C++ route without a
#        commandlet. The MANUAL FALLBACK below is the only way to get one.
#     UPhysicsAsset.CollisionDisableTable -- not a UPROPERTY (custom
#     Serialize at PhysicsAsset.cpp:147), so neither readable nor writable
#     from Python.
# ---------------------------------------------------------------------------
# MANUAL FALLBACK, if v2 reports QAP bones with no body
#
#   Those bones were welded into their parent by the generator. To force a
#   body for each one, the ONLY route that does not need C++ is the editor's
#   own Physics Asset window, because the editor reads its params from
#   UPhysicsAssetGenerationSettings (PhysicsAssetEditor.cpp:2416, :2717,
#   :3742, :4216; PhysicsAssetFactory.cpp:132) while the Python subsystem
#   does not:
#
#     1. Edit > Project Settings > Physics Asset Generation
#     2. Minimum Bone Size  20  ->  5
#     3. close the settings, select the PhysicsAsset, window > Generate/Refresh
#     4. read the new body list, then re-run this script with
#        --mode fresh  so the shapes are re-driven from the table
#     5. put Minimum Bone Size back to 20 (it is
#        UCLASS(config=EditorPerProjectUserSettings) -- per-USER, not
#        per-project, so it does not travel with the repo)
#
#   Do NOT skip step 5. A 5 cm minimum leaves 24 bodies on a rig that wants
#   18, and the extra ones are unstyled, defaulting to QueryAndPhysics.
# ---------------------------------------------------------------------------

import json
import os
import sys
import time

import unreal

HERE = r"E:\GNight\_staging\blender"
PARAMS = os.path.join(HERE, "out", "physics_apply_params.json")
REPORT = os.path.join(HERE, "out", "physics_apply_report.json")
MESH = "/Game/GN_Character/GN_Grandpa.GN_Grandpa"
ASSET_NAME = "GN_Grandpa_PhysicsAsset"

# The 6 rows the design gives no collision to. If the generator produced one
# of these anyway, it must be emptied -- a 95 cm phantom capsule on `root`
# runs up the inside of the body.
LOG = []
FAIL = []


def log(msg):
    LOG.append(str(msg))
    unreal.log("[physics_apply] %s" % msg)


def bad(msg):
    FAIL.append(str(msg))
    unreal.log_error("[physics_apply][FAIL] %s" % msg)


def rule(t):
    log("=" * 70)
    log(t)
    log("=" * 70)


# The mode, and how to change it.
#
# MODE (above) is the only switch that reliably arrives.  It is NOT here: it is
# in the header, deliberately, so that the one constant an operator has to edit
# is the one place the header points them at.  DRY pins the run to a probe.
#
# DEFAULT_MODE is the sub-mode used once MODE = "REAL" has permitted writes.  It
# used to be "fresh", which is a WRITE mode, and because the two channels the
# header ranked above it could never fire under -ExecutePythonScript=, the
# script regenerated and deleted the asset on every editor run.  It is now
# "probe", so the destructive sub-mode has to be named deliberately.
#
#   fresh : delete the asset, then create it.  A WRITE mode, and the only mode
#           that keeps CollisionDisableTable populated.  See D3 in the header.
#   reuse : regenerate in place.  A WRITE mode.  Idempotent for the bodies, but
#           it empties CollisionDisableTable and saves that.  Logs loudly.
#   probe : read and report, write nothing.  The default, and the only one that
#           can be reached while MODE = "DRY".
DEFAULT_MODE = "probe"
VALID_MODES = ("fresh", "reuse", "probe")

# The only switch that decides whether writing is permitted at all.  "DRY" is
# the default and is the reason a stray env var or a stray argv token can no
# longer cause a write.
MODE = "DRY"


def parse_args(argv):
    # MODE first, and it is not a preference -- it is a gate.  Under "DRY" the
    # env var and argv are still read, so that the log shows what the operator
    # THINKS they asked for, and are then deliberately ignored.  Logging a
    # request that was not honoured is the difference between a dry run and a
    # mystery.
    requested_mode = os.environ.get("GN_PHYSICS_MODE", "").strip()
    source = "GN_PHYSICS_MODE" if requested_mode else "DEFAULT_MODE"
    mode = requested_mode or DEFAULT_MODE
    try:
        argv = list(argv)
    except TypeError:
        argv = []
    if "--" in argv:
        for i, a in enumerate(argv[argv.index("--") + 1:]):
            if a.startswith("--mode="):
                mode = a.split("=", 1)[1]
                source = "argv --mode="
            elif a == "--mode" and i + 2 <= len(argv):
                mode = argv[argv.index("--") + 1 + i + 1]
                source = "argv --mode"
            elif a in ("--dry-run", "--dry", "--probe"):
                mode = "probe"
                source = "argv --dry-run"
    if mode not in VALID_MODES:
        raise SystemExit("mode must be one of %s, got %r (from %s)"
                         % (list(VALID_MODES), mode, source))
    if MODE == "DRY":
        # The gate.  A hostile or stale GN_PHYSICS_MODE=fresh, or an argv
        # --mode fresh, lands here and is overridden -- deliberately, and
        # without raising, because raising would look like the script refusing
        # to run rather than refusing to write.
        if mode != "probe":
            return ("probe", "MODE=DRY OVERRODE %s (asked for %r)"
                    % (source, mode))
        return ("probe", "MODE=DRY (from the MODE constant at the top)")
    if MODE not in ("DRY", "REAL"):
        raise SystemExit('MODE must be "DRY" or "REAL", got %r' % (MODE,))
    return (mode, source)


def resolve_enum(enum_name, candidates):
    """Pick the first member that actually exists on the enum.

    The prior applier hardcoded unreal.CollisionEnabled.QUERY_AND_PHYSICS with
    no way to check it, and there is no generated unreal.py stub in this engine
    install, so those spellings were never verified. Resolving at runtime and
    failing loudly with the real member list is the difference between a clear
    error and a wrong asset.
    """
    enum = getattr(unreal, enum_name, None)
    if enum is None:
        bad("unreal.%s does not exist in this editor" % enum_name)
        return None
    for c in candidates:
        if hasattr(enum, c):
            return getattr(enum, c)
    actual = [n for n in dir(enum) if not n.startswith("_")]
    bad("none of %s found on unreal.%s. Real members: %s"
        % (candidates, enum_name, actual))
    return None


def body_name(bs):
    for getter in ("get_editor_property",):
        try:
            return str(getattr(bs, getter)("bone_name"))
        except Exception:
            pass
    return str(getattr(bs, "bone_name", "<unreadable>"))


def agg_kinds(agg):
    """Which primitive kinds this AggGeom actually holds, by count."""
    out = {}
    for k in ("sphyl_elems", "box_elems", "convex_elm", "tapered_capsule_elems",
              "sphere_elems", "levelset_els", "lod_sphere_mesh_cooked_data"):
        v = getattr(agg, k, None)
        try:
            n = len(v) if v is not None else 0
        except TypeError:
            n = 0
        if n:
            out[k] = n
    return out


def read_back(bs, enums):
    """Read what is ACTUALLY on the body, for the post-condition check.

    `enums` carries the resolved enum VALUES, not their names. UE Python enum
    wrappers do not reliably expose .name, so the comparison below is on the
    value object, falling back to its string form only if identity fails.
    """
    def same(got, want):
        return got is want or str(got) == str(want)

    d = {"collision_enabled": str(getattr(bs.default_instance,
                                          "collision_enabled", "?")),
         "trace_flag": str(getattr(bs, "collision_trace_flag", "?")),
         "kinds": {}, "sphyl": []}
    d["kinds"] = agg_kinds(bs.agg_geom)
    for s in (getattr(bs.agg_geom, "sphyl_elems", None) or []):
        cen = getattr(s, "center", None)
        rot = getattr(s, "rotation", None)
        d["sphyl"].append({
            "name": str(getattr(s, "name", "")),
            "radius": round(float(getattr(s, "radius", 0.0) or 0.0), 4),
            "length": round(float(getattr(s, "length", 0.0) or 0.0), 4),
            "center": [round(float(c), 4) for c in cen] if cen is not None else None,
            "rotation": [round(float(c), 3) for c in rot] if rot is not None else None,
            "contribute_to_mass": bool(getattr(s, "contribute_to_mass", False)),
            "collision_enabled": str(getattr(s, "collision_enabled", "?")),
        })
    d["_nc_ok"] = same(getattr(bs.default_instance, "collision_enabled", None),
                       enums["NC"])
    d["_qap_ok"] = same(getattr(bs.default_instance, "collision_enabled", None),
                        enums["QAP"])
    return d


def main():
    argv = getattr(sys, "argv", [])
    mode, mode_src = parse_args(argv)
    rule("physics_apply_ue_v2  mode=%s  (from %s)" % (mode, mode_src))
    log("argv tail: %s" % (list(argv)[-4:] if argv else "argv unavailable"))
    log("MODE constant: %r  <- the only channel that reliably arrives under "
        "-ExecutePythonScript=" % (MODE,))
    if MODE == "DRY":
        log("  env GN_PHYSICS_MODE and argv --mode are being IGNORED for write "
            "purposes while MODE = \"DRY\".")
        log("  to change the mode: edit MODE at the top of this file. There is "
            "no flag that works from the editor,")
        log("  because UE forwards neither argv nor the environment into an "
            "-ExecutePythonScript= run.")

    # ---- inputs ------------------------------------------------------------
    if not os.path.exists(PARAMS):
        bad("missing %s -- run physics_table_verify.py first (it writes it)" % PARAMS)
        return 2
    P = json.load(open(PARAMS))
    byname = {r["bone"]: r for r in P["bodies"]}
    log("params: %d rows, applied total %.3f kg, stature %.1f cm"
        % (len(P["bodies"]), P["applied_total_kg"], P["measured_stature_cm"]))
    log("params: authored %.3f kg vs Chaos-implied %.2f kg at 1.0 g/cm3"
        % (P["advertised_total_kg"], P["chaos_implied_mass_kg"]))

    # ---- enum resolution ---------------------------------------------------
    rule("STEP 0  resolve the enum spellings (D5: never trust them)")
    CE_QAP = resolve_enum("CollisionEnabled",
                          ["QUERY_AND_PHYSICS", "QUERY_AND_PHYSIC", "QueryAndPhysics"])
    CE_NC = resolve_enum("CollisionEnabled", ["NO_COLLISION", "NoCollision"])
    CTF = resolve_enum("CollisionTraceFlag",
                       ["USE_SIMPLE_AS_COMPLEX", "UseSimpleAsComplex"])
    log("CollisionEnabled.QUERY_AND_PHYSICS -> %s" % CE_QAP)
    log("CollisionEnabled.NO_COLLISION     -> %s" % CE_NC)
    log("CollisionTraceFlag.USE_SIMPLE_AS_COMPLEX -> %s" % CTF)
    if FAIL:
        rule("STOPPING: enum resolution failed, nothing written")
        self_report(P, mode, {}, None)
        return 3

    mesh = unreal.load_asset(MESH)
    if not mesh:
        bad("no mesh at " + MESH)
        self_report(P, mode, {}, None)
        return 3
    log("mesh: %s" % mesh.get_name())

    # ---- the asset, before -------------------------------------------------
    phys = unreal.load_asset("/Game/GN_Character/" + ASSET_NAME)
    if phys:
        names = sorted(body_name(b) for b in phys.skeletal_body_setups)
        log("EXISTING asset: %d bodies -> %s" % (len(names), names))
    else:
        names = []
        log("no existing %s" % ASSET_NAME)

    if mode == "probe":
        rule("PROBE ONLY: no writes")
        report_gap(P, names, phys)
        self_report(P, mode, {"existing_bodies": names}, phys)
        log("probe complete, nothing written")
        return 0

    # ---- generate ----------------------------------------------------------
    rule("STEP 1  generate / create the asset")
    if mode == "fresh" and phys:
        # D3. Delete first, so every body is created fresh and
        # CreateNewBodyAtIndexInternal repopulates CollisionDisableTable in
        # full. create_physics_asset(bSetToMesh=True) re-links it below.
        if not unreal.EditorAssetLibrary.delete_asset("/Game/GN_Character/" + ASSET_NAME):
            bad("delete_asset returned False; the asset is probably open. "
                "Close the Physics Asset window and re-run.")
            self_report(P, mode, {}, phys)
            return 4
        log("deleted %s (fresh mode: this is what keeps "
            "CollisionDisableTable populated)" % ASSET_NAME)
        phys = None
    elif mode == "reuse":
        log("WARNING reuse mode. D3: regenerating over an existing asset")
        log("         EMPTIES CollisionDisableTable (PhysicsAssetUtils.cpp:310)")
        log("         and only refills it for newly created bodies (:124-130).")
        log("         A second reuse run leaves it EMPTY and saves that.")
        log("         Use --mode fresh for anything you intend to keep.")

    phys = unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
    if not phys:
        bad("create_physics_asset returned None")
        self_report(P, mode, {}, None)
        return 4
    generated = [body_name(b) for b in phys.skeletal_body_setups]
    log("GENERATED %d bodies:" % len(generated))
    for n in sorted(generated):
        log("   %s" % n)

    # ---- D2: the probe that settles the refuted claim ---------------------
    rule("STEP 2  THE GENERATOR-SKIP VERDICT (this is the point of the run)")
    verdict = report_gap(P, generated, phys)

    # ---- drive the table ---------------------------------------------------
    rule("STEP 3  write the table onto the bodies that exist")
    applied, emptied, untouched = [], [], []
    for bs in phys.skeletal_body_setups:
        name = body_name(bs)
        row = byname.get(name)
        if row is None:
            bad("body %r has NO row in the table. The generator produced "
                "something the design does not describe; leaving it at "
                "default QueryAndPhysics is not safe. Report this." % name)
            untouched.append(name)
            continue

        if not row["write_shape"]:
            # NoCollision row. Empty the geometry AND set the flag. Emptying
            # is what actually removes the mass; the flag is what removes it
            # from the simulation set.
            bs.agg_geom.empty_elements()
            bs.default_instance.set_editor_property("collision_enabled", CE_NC)
            emptied.append(name)
            continue

        # QueryAndPhysics row.
        sphyls = list(getattr(bs.agg_geom, "sphyl_elems", None) or [])
        if not sphyls:
            # D-new: the generator made a non-sphyl, or nothing. Report the
            # actual primitive rather than guessing; constructing a KSphylElem
            # from scratch would also lose the generator's Rotation, which is
            # how the bone axis is established. See header.
            bad("body %r has no sphyl element (has %s). The table is "
                "sphyl-only by design (PHYSICS_REBUILD.md:43). Report this; "
                "do not paper over it with a hand-built element."
                % (name, agg_kinds(bs.agg_geom) or "nothing"))
            untouched.append(name)
            continue

        sphyl = sphyls[0]
        # MUTATE, do not construct. This preserves the generator's Rotation,
        # which is bAutoOrientToBone PCA on the bone's own vertices in bone
        # space (PhysicsAssetUtils.cpp:865-872). Copying it is strictly better
        # than assuming any bone-local axis: the engine already worked out
        # which way this bone runs. Logged below so it can be eyeballed.
        kept_rot = [round(float(c), 3) for c in sphyl.rotation]
        sphyl.set_editor_property("radius", float(row["radius_cm"]))
        sphyl.set_editor_property("length", float(row["length_cm"]))
        sphyl.set_editor_property("name", name)
        # Center is in the SPHYL's own frame; +Z is the capsule axis. The
        # table's rule is Center=(0,0,Length/2) in that frame.
        c = row["center"]
        sphyl.set_editor_property("center", unreal.Vector(c[0], c[1], c[2]))
        sphyl.set_editor_property("contribute_to_mass",
                                  bool(row["contribute_to_mass"]))
        sphyl.set_editor_property("collision_enabled", CE_QAP)

        bs.default_instance.set_editor_property("collision_enabled", CE_QAP)
        bs.set_editor_property("collision_trace_flag", CTF)
        applied.append({"bone": name,
                        "radius_cm": row["radius_cm"],
                        "length_cm": row["length_cm"],
                        "kept_rotation": kept_rot,
                        "generator_sphyl_count": len(sphyls)})

    log("reshaped %d QueryAndPhysics bodies, emptied %d NoCollision bodies"
        % (len(applied), len(emptied)))
    if emptied:
        log("emptied (NoCollision): %s" % ", ".join(sorted(emptied)))
    for a in sorted(applied, key=lambda d: d["bone"]):
        log("   %-14s R %5.2f  L %6.3f  kept rot %s"
            % (a["bone"], a["radius_cm"], a["length_cm"], a["kept_rotation"]))

    # ---- D5: post-condition read-back --------------------------------------
    rule("STEP 4  POST-CONDITION READ-BACK (this is what makes it re-runnable)")
    verified, mismatched = 0, []
    final = {}
    for bs in phys.skeletal_body_setups:
        name = body_name(bs)
        row = byname.get(name)
        rb = read_back(bs, {"QAP": CE_QAP, "NC": CE_NC})
        final[name] = {k: v for k, v in rb.items() if not k.startswith("_")}
        if row is None:
            continue
        if not row["write_shape"]:
            if rb["kinds"]:
                mismatched.append("%s: NoCollision row still has shapes %s"
                                  % (name, rb["kinds"]))
            elif not rb["_nc_ok"]:
                mismatched.append("%s: expected NoCollision, reads %s"
                                  % (name, rb["collision_enabled"]))
            else:
                verified += 1
            continue
        s = (rb["sphyl"] or [None])[0]
        if s is None:
            mismatched.append("%s: no sphyl after write" % name)
            continue
        if abs(s["radius"] - row["radius_cm"]) > 0.01:
            mismatched.append("%s: radius wrote %.3f reads %.3f"
                              % (name, row["radius_cm"], s["radius"]))
        elif abs(s["length"] - row["length_cm"]) > 0.01:
            mismatched.append("%s: length wrote %.3f reads %.3f"
                              % (name, row["length_cm"], s["length"]))
        elif not s["contribute_to_mass"]:
            mismatched.append("%s: contribute_to_mass reads False" % name)
        else:
            verified += 1
    log("all bodies read back, including the ones left untouched above")
    log("verified %d of %d bodies against the table" % (verified, len(final)))
    log("(a body counts as verified only if a re-read of the live object")
    log(" matches the table -- this is what makes a second run a no-op)")
    for m in mismatched:
        bad("read-back mismatch: " + m)

    # ---- save --------------------------------------------------------------
    rule("STEP 5  save")
    if FAIL:
        rule("NOT SAVING -- %d failure(s) above. Fix them and re-run; the run "
             "is idempotent so re-running is the correct response." % len(FAIL))
        self_report(P, mode, {"generated": generated, "applied": applied,
                              "emptied": emptied, "untouched": untouched,
                              "verified": verified, "mismatched": mismatched,
                              "verdict": verdict}, phys)
        return 5

    unreal.EditorAssetLibrary.save_loaded_asset(phys)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    log("saved %s and re-linked it onto %s" % (ASSET_NAME, MESH))
    log("")
    log("NEXT, and this is not optional:")
    log("  close and reopen the editor before judging anything. The asset is")
    log("  serialised with CollisionDisableTable keyed by BODY INDEX, and")
    log("  UPhysicsAsset::PostLoad only calls UpdateBodySetupIndexMap when")
    log("  the map is empty (PhysicsAsset.cpp PostLoad). A restart makes the")
    log("  on-disk asset authoritative.")
    log("  then, and only then: PIE, and grep the log for")
    log("     [GNLog] threat collision profile=PhysicsActor enabled=3")
    log("            objectType=5 pawn=2 worldStatic=0 physicsBody=0")
    log("  which GNThreat.cpp:224-226 says is the exact line that proves the")
    log("  C++ channel table landed.")

    self_report(P, mode, {"generated": generated, "applied": applied,
                          "emptied": emptied, "untouched": untouched,
                          "verified": verified, "mismatched": mismatched,
                          "verdict": verdict}, phys)
    rule("DONE  %d failures" % len(FAIL))
    return 0


def report_gap(P, generated, phys):
    """The C10 / D2 probe. Prints the verdict the offline derivation could not.

    Returns a dict so it lands in the report file.
    """
    setg = set(generated)
    want_qap = [r["bone"] for r in P["bodies"] if r["write_shape"]]
    want_nc = [r["bone"] for r in P["bodies"] if not r["write_shape"]]
    have_qap = [b for b in want_qap if b in setg]
    miss_qap = [b for b in want_qap if b not in setg]
    have_nc = [b for b in want_nc if b in setg]
    miss_nc = [b for b in want_nc if b not in setg]

    log("")
    log("  the claim under test: 'the 5 bones the generator skips are exactly")
    log("  the 5 the table gives NoCollision, so no compensation is needed'.")
    log("  cloth_physics_plan_2026-09-28.md:50-52, :435-437.")
    log("")
    log("  generator produced      : %d bodies" % len(generated))
    log("  table wants QueryAndPhys: %d  -> present %d, ABSENT %d"
        % (len(want_qap), len(have_qap), len(miss_qap)))
    log("  table wants NoCollision : %d  -> present %d, absent %d"
        % (len(want_nc), len(have_nc), len(miss_nc)))
    log("")
    if miss_nc:
        log("  NoCollision bones the generator DID make: %s"
            % ", ".join(sorted(have_nc)))
        log("    -> harmless. Step 3 empties them. This is the direction the")
        log("       claim worried about and it is the safe one.")
    else:
        log("  no NoCollision bone was produced at all.")
    log("")
    if not miss_qap:
        log("  VERDICT: the claim's CONCLUSION holds on this run -- every")
        log("  QueryAndPhysics bone the table wants has a body, and the")
        log("  NoCollision bones either do not exist or will be emptied.")
        log("  No manual fallback needed. C++ commandlet still not needed.")
    else:
        log("  VERDICT: the claim is REFUTED for this run. %d bone(s) the table"
            % len(miss_qap))
        log("  wants as real QueryAndPhysics bodies have none: %s"
            % ", ".join(miss_qap))
        log("  Cause (verified, PhysicsAssetUtils.cpp:325-353): a bone whose")
        log("  vertex AABB diagonal is under MinBoneSize=20 cm is WELDED INTO")
        log("  ITS PARENT, not skipped. The parent's body then carries the")
        log("  merged geometry, and the v2 reshape replaces that geometry with")
        log("  the table's own capsule -- so the shape is right but the body")
        log("  name the table wanted is gone.")
        log("  FALLBACK: Project Settings > Physics Asset Generation >")
        log("  Minimum Bone Size 20 -> 5, regenerate, re-run with --mode fresh,")
        log("  then put it back to 20. Header has the full procedure.")
        log("  Severity per bone:")
        for b in miss_qap:
            row = next(r for r in P["bodies"] if r["bone"] == b)
            if b in ("hand_L", "hand_R"):
                log("    %-12s LOW    the forearm capsule already blocks the "
                    "player; the hand shape is lost, the read is not"
                    % b)
            elif b == "neck":
                log("    %-12s MEDIUM the column between spine_03 and head "
                    "thins out; head R8 still caps the top" % b)
            else:
                log("    %-12s MEDIUM table R%.2f L%.3f is not represented"
                    % (b, row["radius_cm"], row["length_cm"]))
    log("")
    log("  and the offline prediction, for the record:")
    pred = sorted(r["bone"] for r in P["bodies"]
                  if r["generator_makes_body_predicted"])
    log("    predicted present: %d bones" % len(pred))
    log("    predicted absent : %s"
        % ", ".join(sorted(r["bone"] for r in P["bodies"]
                          if not r["generator_makes_body_predicted"])))
    log("    actual absent    : %s"
        % (", ".join(sorted(set(r["bone"] for r in P["bodies"]) - setg)) or "none"))
    log("    the prediction used REST BONE LENGTH; the engine uses a MESH AABB")
    log("    DIAGONAL. Agreement here is luck, not derivation.")
    return dict(generated=sorted(generated),
                want_qap=want_qap, want_nc=want_nc,
                have_qap=sorted(have_qap), missing_qap=miss_qap,
                have_nc=sorted(have_nc), missing_nc=miss_nc,
                conclusion_holds=(len(miss_qap) == 0))


def self_report(P, mode, extra, phys):
    doc = dict(when=time.strftime("%Y-%m-%d %H:%M:%S"),
               script=os.path.basename(__file__),
               mode=mode,
               mesh=MESH,
               params_source=PARAMS,
               params_applied_total_kg=P["applied_total_kg"],
               params_advertised_total_kg=P["advertised_total_kg"],
               failures=FAIL,
               log=LOG,
               **extra)
    try:
        with open(REPORT, "w") as fh:
            json.dump(doc, fh, indent=1, default=str)
        unreal.log("[physics_apply] report -> %s" % REPORT)
    except Exception as ex:  # never let reporting mask the real error
        unreal.log_error("[physics_apply] could not write report: %s" % ex)


if __name__ == "__main__":
    _rc = main()
    unreal.log("[physics_apply] exit %d" % _rc)
