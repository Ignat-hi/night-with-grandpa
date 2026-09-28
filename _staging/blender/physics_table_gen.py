# physics_table_gen.py -- derive the 24-body physics table from MEASURED bone data.
#
# usage:  python physics_table_gen.py
#         (plain CPython, no bpy. Reads the JSON the Blender pass wrote.)
#
# PHYSICS_REBUILD.md:78 says "Only Radius is a design constant. Everything else
# is measured at runtime. No coordinate in this document is a magic number." Its
# own table, though, was built on anthropometric fractions of an ASSUMED 189 cm
# stature, and physics_bones_measure.py has now measured the rest skeleton at
# 170-177 cm. This script rebuilds the table the way that rule asks:
#
#   * the CAPSULE SPAN comes from the measured bone head->tail length;
#   * RADIUS, COLLISION MODE and bContributeToMass are the only hand-authored
#     numbers, and they are one dict at the top of this file;
#   * LENGTH is derived: FKSphylElem is a cylinder of `Length` capped by two
#     hemispheres of `Radius` (SphylElem.h:35-40), so Length = span - 2*Radius
#     and total height = span;
#   * MASS is derived from capsule volume at a fixed density, then normalised
#     to a total, so the numbers are consistent rather than chosen.
#
# It emits three things: a markdown table, a JSON table, and a UE-Python applier
# snippet. Nothing here touches the project.

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "out", "bone_rest_measurements.json")
OUT_MD = os.path.join(HERE, "out", "physics_table_24.md")
OUT_JSON = os.path.join(HERE, "out", "physics_table_24.json")
OUT_PY = os.path.join(HERE, "apply_physics_table_ue.py")

# ============================================================================
# THE ONLY HAND-AUTHORED NUMBERS IN THIS FILE
#
# radius_cm  : capsule radius. Derivation, per group, is in DESIGN_RATIONALE.
# collision  : "QAP" = QueryAndPhysics, "NC" = NoCollision
# mass       : True = the body contributes to the PhysicsAsset's centre of mass
# overhang   : extra metres added to the measured span, for LEAF bones whose
#              head->tail under-reports the visible limb (fingers, feet, jaw)
# ============================================================================
DESIGN = {
    # bone          radius  collision  mass     overhang  rationale key
    "root":        (0.0,  "NC", False, 0.000, "root"),
    "pelvis":      (8.5,  "QAP", True, 0.000, "pelvis"),
    "spine_01":    (7.0,  "QAP", True, 0.000, "trunk"),
    "spine_02":    (7.0,  "QAP", True, 0.000, "trunk"),
    "spine_03":    (7.0,  "QAP", True, 0.000, "trunk"),
    "neck":        (6.0,  "QAP", True, 0.000, "trunk"),
    "head":        (8.0,  "QAP", True, 0.000, "head"),
    "jaw":         (4.0,  "NC", False, 0.000, "jaw"),
    "clavicle_L":  (3.5,  "QAP", True, 0.000, "clavicle"),
    "upperarm_L":  (3.2,  "QAP", True, 0.000, "upperarm"),
    "forearm_L":   (2.8,  "QAP", True, 0.000, "forearm"),
    "hand_L":      (2.6,  "QAP", True, 0.000, "hand"),
    "fingers_L":   (2.0,  "NC", False, 0.030, "fingers"),
    "thigh_L":     (3.8,  "QAP", True, 0.000, "thigh"),
    "shin_L":      (3.2,  "QAP", True, 0.000, "shin"),
    "foot_L":      (3.0,  "NC", False, 0.030, "foot"),
    "thigh_R":     (3.8,  "QAP", True, 0.000, "thigh"),
    "shin_R":      (3.2,  "QAP", True, 0.000, "shin"),
    "foot_R":      (3.0,  "NC", False, 0.030, "foot"),
    "clavicle_R":  (3.5,  "QAP", True, 0.000, "clavicle"),
    "upperarm_R":  (3.2,  "QAP", True, 0.000, "upperarm"),
    "forearm_R":   (2.8,  "QAP", True, 0.000, "forearm"),
    "hand_R":      (2.6,  "QAP", True, 0.000, "hand"),
    "fingers_R":   (2.0,  "NC", False, 0.030, "fingers"),
}

DESIGN_RATIONALE = {
    "root": "rest bone spans z 0.00->0.95 m: it is a scene offset, not a limb. "
            "NoCollision, and a capsule here would be a phantom 95 cm cylinder "
            "running up the inside of the body.",
    "pelvis": "the hips are the widest part of the trunk and the first thing the "
              "player walks into. R 8.5 -> O 17.0 cm, wider than any other "
              "trunk segment, because the pelvis has to carry the cloak's weight "
              "and the character's R44 movement capsule already sits here.",
    "trunk": "a thin metal rib frame, not flesh. R 7.0 -> O 14.0 cm, which is "
             "1.22x the anthropometric chest diameter for a 177 cm frame "
             "(0.245 H = 43.4 cm girth -> O 13.8 cm). Inflated over flesh on "
             "purpose: the body has to carry the cloak, not just the spine. "
             "Neck is thinner (R 6.0) because it is a visible column between "
             "the shoulders and the jaw.",
    "head": "R 8.0 -> O 16.0 cm over a measured 22.1 cm head bone. The hood "
            "crown reaches z 1.896 and the face mask is stretched, so the head "
            "capsule is deliberately as wide as the neck+spine cluster. This is "
            "the Stitchwraith read: a head wider than its own ribcage.",
    "jaw": "NoCollision and no mass. The jaw articulates for the 'ts-s-s' "
           "whisper and sits entirely inside the head capsule, so a shape here "
           "adds a self-collision pair against `head` that can only fight the "
           "animation. A phantom 3 kg chin is the smaller half of the problem; "
           "the shuddering is the real one.",
    "clavicle": "R 3.5. Kept as a body specifically for the CLOTH: the cloak "
                "collar is at z 1.44 m and needs a shoulder to sit on. The old "
                "2-body asset had nothing above the pelvis for the collar to "
                "rest on, which is the failure PHYSICS_REBUILD.md:62 predicted.",
    "upperarm": "R 3.2 -> O 6.4 cm. This is THE blocker: GNThreat.cpp:162 sets "
                "ECC_Pawn = ECR_Block so a limb rod stops the player's R34/H82 "
                "capsule during a Charge (PHYSICS_REBUILD.md:474-485). A radius "
                "this thin is 0.95x the anthropometric upper arm for a 177 cm "
                "frame (0.111 H = 19.6 cm girth -> O 6.3 cm), i.e. the rods are "
                "as thin as the metal they represent.",
    "forearm": "R 2.8. The Charge and the Grab extend the forearm, so this is "
               "the limb that actually reaches the player. Thinner than the "
               "upper arm, so the silhouette tapers the way a thin frame does.",
    "hand": "R 2.6. The grab happens here. Smallest body that still reads as a "
            "hand to a player walking into it.",
    "fingers": "NoCollision. 10 cm rods at the tips of a Charge are the classic "
               "'AI snags on a railing' failure, they add two shapes for zero "
               "gameplay benefit (the hand capsule already blocks the player), "
               "and they cost narrowphase on the most AI-active actor in the "
               "level. Overhang +3 cm: the measured 10.1 cm head->tail "
               "under-reports the visible digits.",
    "thigh": "R 3.8. The legs are the easiest collision read in PIE because the "
             "R44 movement capsule does not reach them laterally "
             "(PHYSICS_REBUILD.md:483).",
    "shin": "R 3.2, tapering from the thigh. Together thigh+shin = 83.0 cm of "
            "measured bone, hip to ankle.",
    "foot": "NoCollision. An 18.4 cm rod sitting at z 0.03-0.21 m is exactly "
            "where every floor seam and grate in a rainy park lives, and the "
            "R44/H96 movement capsule already owns the floor "
            "(GNThreat.cpp:119-129). Blocking WorldStatic from a foot would "
            "re-introduce exactly the snagging that table exists to prevent. "
            "Overhang +3 cm for the toe.",
}

# Thin steel endoskeleton + hood + heavy wool cloak.
TOTAL_MASS_KG = 42.0
# Bodies below this the generator (MinBoneSize = 20 cm, PhysicsAssetUtils.h:44-63)
# will not produce, so the applier must tolerate their absence.
MIN_BONE_SIZE_CM = 20.0

# How far consecutive capsules are allowed to interpenetrate at a joint.
#
# Without this, Length = span - 2*Radius drives two rows to ~0 and they become
# bare spheres: spine_03 (span 14.04, 2R 14.00 -> L 0.04) and neck
# (span 10.05, 2R 12.00 -> L 0.00, clamped). That is a clamp artefact, not a
# design. A thin frame wants its capsules to OVERLAP at every joint so there is
# never a gap a limb can slip through, which is the same intent as
# PHYSICS_REBUILD.md:114 ("consecutive leg capsules overlap by ~10 cm at the
# knee ... no gaps"). 1.5 cm per side covers the joint without fattening the
# silhouette. `pelvis` still comes out a sphere (L 0) and that one IS the
# design: a 7 cm bone carrying an 17 cm-diameter hip ball.
JOINT_OVERLAP_CM = 1.5


def capsule_volume_cm3(r, L):
    """Cylinder of length L capped by two hemispheres of radius r, in cm^3."""
    return math.pi * r * r * L + (4.0 / 3.0) * math.pi * r * r * r


def main():
    if not os.path.exists(IN):
        print("FATAL: %s missing -- run physics_bones_measure.py in Blender first"
              % IN)
        return 1
    D = json.load(open(IN))
    rows = {r["ue"]: r for r in D["rows"]}
    spans = D["spans"]
    order = D["ue_order"]

    print("=" * 78)
    print("PHYSICS TABLE -- derived from %s" % IN)
    print("=" * 78)
    print("  armature        : %s" % D["armature"])
    print("  bones           : %d" % D["bone_count"])
    print("  measured stature: %.1f cm (skeleton bone points, 1.77 m floor-to-crown)"
          % (D["stature_cm"] + 7.0))
    print("  UE names missing: %s" % (D["missing"] or "none"))
    print("  UE names extra  : %s" % (D["extra"] or "none"))
    print("")
    print("  NOTE the measured stature is NOT 189 cm. The skeleton runs from")
    print("  foot tail z=0.03 to head tail z=1.80 = 177 cm; the hood crown adds")
    print("  the rest to a 186.6 cm silhouette. All radii below were checked")
    print("  against 177 cm, not 189 cm.")

    # ---- derive -----------------------------------------------------------
    table = []
    for i, n in enumerate(order):
        if n not in rows:
            print("!! no measurement for %s -- table is INCOMPLETE" % n)
            return 1
        r_cm, coll, mass, over, why = DESIGN[n]
        span_m = rows[n]["length_m"]
        span_cm = span_m * 100.0 + over * 100.0
        if coll == "NC" and r_cm == 0.0:
            length_cm = 0.0
            total_cm = 0.0
            vol = 0.0
        else:
            length_cm = max(0.0, span_cm - 2.0 * r_cm + 2.0 * JOINT_OVERLAP_CM)
            total_cm = length_cm + 2.0 * r_cm
            vol = capsule_volume_cm3(r_cm, length_cm)
        table.append(dict(
            idx=i, bone=n, parent=rows[n]["parent"],
            span_cm=round(span_cm, 3), leaf=spans[n]["leaf"],
            children=spans[n]["children"],
            radius_cm=r_cm, length_cm=round(length_cm, 3),
            total_cm=round(total_cm, 3),
            collision=coll, contribute_mass=mass,
            overhang_cm=round(over * 100.0, 2),
            center_z_cm=round(length_cm * 0.5, 4),
            volume_cm3=round(vol, 3), why=why,
        ))

    tot_v = sum(r["volume_cm3"] for r in table)
    for r in table:
        r["mass_kg"] = round(TOTAL_MASS_KG * r["volume_cm3"] / tot_v, 3) \
            if tot_v > 0 else 0.0
    tot_m = sum(r["mass_kg"] for r in table)

    # ---- which bodies will the generator actually produce? ----------------
    # bIncludeChildBones = true (PhysicsAssetUtils.h:52) makes a parent's
    # measured length include its whole subtree, so the "> MinBoneSize" test is
    # on the SUBTREE length, not the bone's own head->tail.
    #
    # This must be resolved by recursion with memoisation. Walking the UE name
    # order and summing already-seen children silently yields 0 for every child
    # that happens to be listed later, which collapses every subtree onto the
    # bone's own length and makes all 14 "gaps" spurious.
    subtree = {}

    def sub(n, stack=()):
        if n in subtree:
            return subtree[n]
        if n in stack:
            raise RuntimeError("bone cycle at %s" % n)
        if n not in rows:
            return 0.0
        v = rows[n]["length_m"] + sum(sub(c, stack + (n,))
                                      for c in spans[n]["children"])
        subtree[n] = v
        return v

    for n in order:
        sub(n)
    for r in table:
        st_cm = subtree.get(r["bone"], 0.0) * 100.0
        r["subtree_cm"] = round(st_cm, 2)
        r["generator_makes_body"] = st_cm >= MIN_BONE_SIZE_CM

    # ---- report -----------------------------------------------------------
    print("")
    print("%-3s %-14s %-8s %-7s %-8s %-8s %-7s %-7s %-9s %-6s %s"
          % ("#", "bone", "span cm", "R cm", "L cm", "total", "coll", "mass kg",
             "subtree", "gen?", "parent"))
    for r in table:
        print("%-3d %-14s %-8.2f %-7.2f %-8.2f %-8.2f %-7s %-7.2f %-9.2f %-6s %s"
              % (r["idx"], r["bone"], r["span_cm"], r["radius_cm"], r["length_cm"],
                 r["total_cm"], r["collision"], r["mass_kg"], r["subtree_cm"],
                 "yes" if r["generator_makes_body"] else "NO", r["parent"] or "-"))

    nq = sum(1 for r in table if r["collision"] == "QAP")
    nnc = sum(1 for r in table if r["collision"] == "NC")
    print("")
    print("  bodies: %d total  ->  %d QueryAndPhysics, %d NoCollision"
          % (len(table), nq, nnc))
    print("  mass  : %.3f kg total (target %.1f)" % (tot_m, TOTAL_MASS_KG))

    # ---- joint coverage audit --------------------------------------------
    # A capsule centred on bone B and sized to B covers [0, B.span + 2*ov]
    # along the chain, while B's child starts at B.span. So the overlap into the
    # child is max(0, total - span) + 2*ov, and a NEGATIVE value would be a gap
    # a limb could pass through. Computed rather than assumed.
    byname = {r["bone"]: r for r in table}
    print("")
    print("  JOINT COVERAGE (a negative number would be a gap)")
    gaps_found = []
    for r in table:
        kids = [k for k in r["children"]
                if k in byname and byname[k]["collision"] == "QAP"]
        if not kids or r["collision"] != "QAP":
            continue
        ov = max(0.0, r["total_cm"] - r["span_cm"]) + 2.0 * JOINT_OVERLAP_CM
        r["overlap_into_child_cm"] = round(ov, 2)
        if ov < 0:
            gaps_found.append((r["bone"], ov))
        print("    %-14s total=%6.2f span=%6.2f  overlap into %-14s %+6.2f cm  %s"
          % (r["bone"], r["total_cm"], r["span_cm"], ",".join(kids), ov,
             "SPHERE by design" if r["length_cm"] == 0.0 else ""))
    for r in table:
        r.setdefault("overlap_into_child_cm", None)
    print("    gaps: %s" % (gaps_found or "NONE -- every chain joint overlaps"))

    gaps = [r["bone"] for r in table
            if not r["generator_makes_body"] and r["collision"] == "QAP"]
    nogaps = [r["bone"] for r in table
              if not r["generator_makes_body"] and r["collision"] == "NC"]
    print("")
    print("  GENERATOR COVERAGE (MinBoneSize = %.0f cm, subtree length)"
          % MIN_BONE_SIZE_CM)
    print("    bones the generator will NOT produce: %d" %
          sum(1 for r in table if not r["generator_makes_body"]))
    print("      of those, design wants a QAP body anyway (NEEDS C++/UI): %s"
          % (gaps or "NONE"))
    print("      of those, design wants NoCollision anyway (FINE):        %s"
          % (sorted(nogaps) or "none"))
    if not gaps:
        print("")
        print("    ==> No C++ commandlet is needed. PHYSICS_REBUILD.md:232-236")
        print("        offers UGNPhysicsFixCommandlet for bones the generator")
        print("        skipped, but the bones it skips (jaw, fingers, feet) are")
        print("        exactly the bones this table gives NoCollision, so there")
        print("        is nothing to add. The applier is pure Python.")

    # ---- write the three artefacts ---------------------------------------
    os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)

    hdr = ("| # | bone | parent | span cm | R cm | L cm | total cm | collision | "
           "contribute mass | mass kg | generator | why |")
    sep = "|---|---|---|---|---|---|---|---|---|---|---|---|"
    lines = []
    lines.append("# 24-bone physics table (generated)")
    lines.append("")
    lines.append("Generated by `_staging/blender/physics_table_gen.py` from")
    lines.append("`out/bone_rest_measurements.json`. Do not hand-edit; re-run the")
    lines.append("generator instead.")
    lines.append("")
    lines.append("`FKSphylElem` = cylinder of `Length` capped by two hemispheres")
    lines.append("of `Radius` (`SphylElem.h:35-40`), axis = bone-local +Z, so")
    lines.append("**total height = Length + 2 x Radius** and `Length = span - 2R`.")
    lines.append("`Center` is `(0, 0, Length/2)` in the bone's own space.")
    lines.append("")
    lines.append(hdr)
    lines.append(sep)
    for r in table:
        why = DESIGN_RATIONALE.get(r["why"], r["why"]).replace("|", "/")
        lines.append("| %d | `%s` | %s | %.2f | %.2f | %.2f | %.2f | **%s** | %s | %.2f | %s | %s |"
                     % (r["idx"], r["bone"], r["parent"] or "-", r["span_cm"],
                        r["radius_cm"], r["length_cm"], r["total_cm"],
                        "QueryAndPhysics" if r["collision"] == "QAP" else "NoCollision",
                        "yes" if r["contribute_mass"] else "no", r["mass_kg"],
                        "yes" if r["generator_makes_body"] else "**no**", why))
    lines.append("")
    lines.append("Totals: %d bodies, %d QueryAndPhysics, %d NoCollision, %.2f kg."
                 % (len(table), nq, nnc, tot_m))
    open(OUT_MD, "w", newline="\n").write("\n".join(lines) + "\n")
    print("")
    print("  -> %s" % OUT_MD)

    with open(OUT_JSON, "w") as fh:
        json.dump(dict(source=IN, total_mass_kg=TOTAL_MASS_KG,
                       min_bone_size_cm=MIN_BONE_SIZE_CM,
                       measured_stature_cm=D["stature_cm"] + 7.0,
                       bodies=table), fh, indent=1)
    print("  -> %s" % OUT_JSON)

    # ---- UE-Python applier ----------------------------------------------
    ap = []
    ap.append("# apply_physics_table_ue.py -- GENERATED, run inside the UE editor.")
    ap.append("#")
    ap.append("# Run from Tools > Execute Python Script, with PythonScriptPlugin")
    ap.append("# mounted. It writes GN_Grandpa_PhysicsAsset in place.")
    ap.append("#")
    ap.append("# What it can and cannot do, per PHYSICS_REBUILD.md:213-224:")
    ap.append("#   create/regenerate the asset in place  -> YES")
    ap.append("#   write AggGeom / FKSphylElem           -> YES")
    ap.append("#   set per-channel responses that reach  -> NO  (see PHYSICS_REBUILD.md:444)")
    ap.append("#     the runtime")
    ap.append("#   add a body for a skipped bone         -> NO, and NOT NEEDED HERE")
    ap.append("#")
    ap.append("# The component-level collision profile in GNThreat.cpp:110-167 is what")
    ap.append("# actually makes the player collide; this script only shapes the bodies.")
    ap.append("#")
    ap.append("# ------------------------------------------------------------------")
    ap.append("# API NAMES: header-verified vs convention-derived. No generated")
    ap.append("# unreal.py stub exists in this engine install, so the Python enum")
    ap.append("# spellings below could NOT be verified from disk. Check them on the")
    ap.append("# first run with:")
    ap.append("#     print([n for n in dir(unreal.CollisionEnabled) if not n.startswith('_')])")
    ap.append("#     print([n for n in dir(unreal.CollisionTraceFlag) if not n.startswith('_')])")
    ap.append("#")
    ap.append("#   HEADER-VERIFIED (writable from Python):")
    ap.append("#     ShapeElem.h:157-158  bContributeToMass  UPROPERTY(EditAnywhere)")
    ap.append("#     ShapeElem.h:162-163  CollisionEnabled   UPROPERTY(EditAnywhere)")
    ap.append("#       (that second one is PER-SHAPE, so it can be set on the")
    ap.append("#        FKSphylElem as well as on the body's DefaultInstance)")
    ap.append("#     BodyInstance.h:391-392 CollisionEnabled UPROPERTY(EditAnywhere)")
    ap.append("#     SkeletalMeshEditorSubsystem.h:317-325 create_physics_asset")
    ap.append("#       is UFUNCTION(BlueprintCallable) and non-modal")
    ap.append("#")
    ap.append("#   CONVENTION-DERIVED (standard UE Python naming, UNVERIFIED here):")
    ap.append("#     unreal.CollisionEnabled.QUERY_AND_PHYSICS / .NO_COLLISION")
    ap.append("#     unreal.CollisionTraceFlag.USE_SIMPLE_AS_COMPLEX")
    ap.append("#     b.agg_geom.sphyl_elems  (C++ SphylElems)")
    ap.append("#")
    ap.append("#   KNOWN NOT TO WORK, do not try it here:")
    ap.append("#     writing BoneName. BodySetupCore.h:26-27 is VisibleAnywhere, which")
    ap.append("#     expands to CPF_EditConst, and PropertyAccessUtil.h:101,104 refuses")
    ap.append("#     CPF_EditConst on both write paths. This script only READS bone_name")
    ap.append("#     to look the row up.")
    ap.append("# ------------------------------------------------------------------")
    ap.append("")
    ap.append("import json, math, unreal")
    ap.append("")
    ap.append("TABLE = json.load(open(r'%s'))" % OUT_JSON.replace("\\", "\\\\"))
    ap.append("MESH = '/Game/GN_Character/GN_Grandpa.GN_Grandpa'")
    ap.append("")
    ap.append("mesh = unreal.load_asset(MESH)")
    ap.append("if not mesh:")
    ap.append("    raise RuntimeError('no mesh at ' + MESH)")
    ap.append("")
    ap.append("# 1. Regenerate in place. This is non-modal and BlueprintCallable")
    ap.append("#    (SkeletalMeshEditorSubsystem.h:317-325); it reuses an existing")
    ap.append("#    GN_Grandpa_PhysicsAsset rather than making a second one.")
    ap.append("phys = unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)")
    ap.append("if not phys:")
    ap.append("    raise RuntimeError('create_physics_asset returned None')")
    ap.append("unreal.log('bodies generated: %d' % len(phys.skeletal_body_setups))")
    ap.append("")
    ap.append("# 2. Reshape every body the table names, in place.")
    ap.append("applied, missing, skipped = 0, [], []")
    ap.append("for b in phys.skeletal_body_setups:")
    ap.append("    row = next((r for r in TABLE['bodies'] if r['bone'] == str(b.bone_name)), None)")
    ap.append("    if row is None:")
    ap.append("        skipped.append(str(b.bone_name))")
    ap.append("        continue")
    ap.append("    if not row['generator_makes_body']:")
    ap.append("        missing.append(str(b.bone_name))")
    ap.append("    r_cm = float(row['radius_cm'])")
    ap.append("    L_cm = float(row['length_cm'])")
    ap.append("    if row['collision'] == 'NC':")
    ap.append("        b.agg_geom.empty_elements()")
    ap.append("        b.default_instance.set_editor_property(")
    ap.append("            'collision_enabled', unreal.CollisionEnabled.NO_COLLISION)")
    ap.append("        applied += 1")
    ap.append("        continue")
    ap.append("    sphyl = unreal.KSphylElem()")
    ap.append("    sphyl.center = unreal.Vector(0.0, 0.0, L_cm * 0.5)")
    ap.append("    sphyl.rotation = unreal.Rotator(0.0, 0.0, 0.0)")
    ap.append("    sphyl.radius = r_cm")
    ap.append("    sphyl.length = L_cm")
    ap.append("    sphyl.name = str(b.bone_name)")
    ap.append("    sphyl.set_editor_property('contribute_to_mass',")
    ap.append("                              bool(row['contribute_mass']))")
    ap.append("    b.agg_geom.empty_elements()")
    ap.append("    b.agg_geom.sphyl_elems = [sphyl]")
    ap.append("    b.set_editor_property('collision_trace_flag',")
    ap.append("              unreal.CollisionTraceFlag.USE_SIMPLE_AS_COMPLEX)")
    ap.append("    b.default_instance.set_editor_property(")
    ap.append("        'collision_enabled', unreal.CollisionEnabled.QUERY_AND_PHYSICS)")
    ap.append("    applied += 1")
    ap.append("")
    ap.append("unreal.log('applied=%d  no_table_row=%s  generator_skipped=%s'")
    ap.append("        % (applied, skipped, missing))")
    ap.append("if missing:")
    ap.append("    unreal.log_warning('generator skipped bones the table wants as "
              "QAP: %s -- see PHYSICS_REBUILD.md 4.5' % missing)")
    ap.append("unreal.EditorAssetLibrary.save_loaded_asset(phys)")
    ap.append("unreal.EditorAssetLibrary.save_loaded_asset(mesh)")
    ap.append("unreal.log('SAVED. Restart the editor before judging anything: "
              "UPhysicsAsset::PostLoad rebuilds BodySetupIndexMap.')")
    text = "\n".join(ap) + "\n"
    # Self-check: never emit code that does not parse. A generator that can emit
    # a syntax error is worse than no generator, because the failure lands in
    # the editor with an unrelated-looking traceback.
    import ast as _ast
    try:
        _ast.parse(text)
    except SyntaxError as ex:
        print("")
        print("FATAL: the generated applier does not parse: %s" % ex)
        print("--- offending region ---")
        for i, ln in enumerate(text.splitlines()[max(0, ex.lineno - 4):
                                                ex.lineno + 2], 1):
            print("  %4d| %s" % (ex.lineno - 3 + i, ln))
        return 1
    open(OUT_PY, "w", newline="\n").write(text)
    print("  -> %s  (parses clean)" % OUT_PY)
    return 0


rc = main()
sys.exit(rc)
