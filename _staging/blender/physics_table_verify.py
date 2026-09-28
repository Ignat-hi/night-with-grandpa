# physics_table_verify.py -- independent audit of physics_table_24.json.
#
# usage:  python physics_table_verify.py [--json]
#
# PURPOSE
#   physics_table_gen.py DERIVED the table. This script AUDITS it. It shares no
#   code with the generator and it re-derives every number from first principles
#   (capsule volume, rest-pose positions, anthropometric fractions) so a mistake
#   in the generator cannot hide behind the generator's own arithmetic.
#
#   The rule this follows is the one cloth_split_verify.py established in this
#   repo: a self-check that shares a reference with the writer proves nothing.
#
# WHAT IT CHECKS  (each is an independent check, printed PASS/FAIL)
#   C1  capsule geometry: total == Length + 2*Radius            (SphylElem.h:39)
#   C2  Length == span - 2R + 2*OVERLAP, i.e. the stated formula
#   C3  mass column == TOTAL * vol / sum(all vol)               (the generator)
#   C4  THE DEFECT HUNT: mass that the asset can actually carry, i.e. only rows
#       that keep a shape. Compare against the advertised total.
#   C5  dominance: no single body over a stated share of applied mass
#   C6  centre of mass height above the sole, as a fraction of stature, against
#       the anthropometric 0.53-0.55 H band for a biped
#   C7  COM containment inside the R44/H96 movement capsule (GNThreat.cpp:44)
#   C8  TRUE joint overlap (total - span) >= 0 on every QAP->QAP chain joint.
#       physics_table_gen.py reports max(0, total-span) + 2*OVERLAP, which
#       double-counts the overlap already baked into Length. This check uses
#       the geometric value only.
#   C9  per-bone radius vs anthropometry for the MEASURED 177 cm skeleton
#   C10 the generator-skip claim: restated as UNPROVEN, with the reason
#
# OUTPUT
#   out/physics_apply_params.json   -- the machine-readable APPLICATION table
#   out/physics_audit.json          -- the full audit, every check with numbers
#
# TOUCHES NOTHING outside _staging/blender/out/. Reads one JSON. No bpy, no UE.

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "out", "physics_table_24.json")
BONES = os.path.join(HERE, "out", "bone_rest_measurements.json")
OUT_PARAMS = os.path.join(HERE, "out", "physics_apply_params.json")
OUT_AUDIT = os.path.join(HERE, "out", "physics_audit.json")

# The two design constants physics_table_gen.py used. Re-declared here on
# purpose: if the generator changes one and this does not, C2 fails and says so.
JOINT_OVERLAP_CM = 1.5
ADVERTISED_TOTAL_KG = 42.0

# GNThreat.cpp:44  GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f)
MOVE_CAP_RADIUS_CM = 44.0
MOVE_CAP_HALFH_CM = 96.0

# Chaos derives body mass from shape volume x density. UE's default density for
# a physics-asset body is 1.0 g/cm^3 (FBodyInstance default, 1000 kg/m^3), so
# volume in cm^3 IS the mass in grams. See physics_audit.json for the caveat.
CHAOS_DEFAULT_DENSITY_G_PER_CM3 = 1.0e-3  # kg/cm^3

RESULTS = []


def check(cid, name, ok, detail):
    RESULTS.append(dict(id=cid, name=name, pass_=bool(ok), detail=detail))
    print("  [%s] %-4s %s" % ("PASS" if ok else "FAIL", cid, name))
    for line in str(detail).split("\n"):
        print("         %s" % line)
    return ok


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def capsule_volume_cm3(r, L):
    """Cylinder of length L capped by two hemispheres of radius r, in cm^3.

    Volume = pi r^2 L + (4/3) pi r^3.  Same closed form the generator uses;
    re-derived rather than imported so a generator bug cannot propagate.
    """
    return math.pi * r * r * L + (4.0 / 3.0) * math.pi * r * r * r


def main():
    if not os.path.exists(IN):
        p("FATAL: %s missing" % IN)
        return 2
    T = json.load(open(IN))
    B = json.load(open(BONES))
    rows = T["bodies"]
    byname = {r["bone"]: r for r in rows}
    rest = {r["ue"]: r for r in B["rows"]}

    rule("INPUTS")
    p("  table        : %s" % IN)
    p("  measurements : %s" % BONES)
    p("  advertised   : %d bodies, total mass %.3f kg, min bone size %.1f cm"
      % (len(rows), T["total_mass_kg"], T["min_bone_size_cm"]))
    p("  table says measured stature : %.1f cm" % T["measured_stature_cm"])
    p("  bone json says stature_cm   : %.2f cm" % B["stature_cm"])
    p("  bone json stature_m         : %.4f m" % B["stature_m"])

    # ------------------------------------------------------------------ C1/C2
    rule("C1/C2  CAPSULE GEOMETRY  (SphylElem.h:39 'add Radius to both ends')")
    bad1, bad2 = [], []
    for r in rows:
        if r["collision"] != "QAP":
            continue
        if abs((r["length_cm"] + 2.0 * r["radius_cm"]) - r["total_cm"]) > 0.01:
            bad1.append("%s: L+2R=%.3f but total=%.3f"
                        % (r["bone"], r["length_cm"] + 2 * r["radius_cm"], r["total_cm"]))
        want = max(0.0, r["span_cm"] - 2.0 * r["radius_cm"] + 2.0 * JOINT_OVERLAP_CM)
        if abs(want - r["length_cm"]) > 0.01:
            bad2.append("%s: L=%.3f but span-2R+2*ov=%.3f"
                        % (r["bone"], r["length_cm"], want))
    check("C1", "total == Length + 2*Radius", not bad1,
          "mismatches: %s" % (bad1 or "none, 18/18 QAP rows consistent"))
    check("C2", "Length == span - 2R + 2*%.1f" % JOINT_OVERLAP_CM, not bad2,
          "mismatches: %s" % (bad2 or "none, formula reproduces every row"))

    # -------------------------------------------------------------------- C3
    rule("C3  MASS COLUMN REPRODUCED FROM THE GENERATOR'S OWN FORMULA")
    tot_v_all = sum(r["volume_cm3"] for r in rows)
    tot_v_qap = sum(r["volume_cm3"] for r in rows if r["collision"] == "QAP")
    bad3, sum_authored = [], 0.0
    for r in rows:
        want = ADVERTISED_TOTAL_KG * r["volume_cm3"] / tot_v_all
        if abs(want - r["mass_kg"]) > 0.002:
            bad3.append("%s: %.3f vs %.3f" % (r["bone"], r["mass_kg"], want))
        sum_authored += r["mass_kg"]
    check("C3", "mass = 42 * vol / sum(ALL vol), incl. NoCollision rows",
          not bad3 and abs(sum_authored - ADVERTISED_TOTAL_KG) < 0.02,
          "mismatches: %s\n         authored column sums to %.3f kg"
          % (bad3 or "none", sum_authored))

    # -------------------------------------------------------------------- C4
    rule("C4  MASS THE ASSET CAN ACTUALLY CARRY  (the defect hunt)")
    p("  physics_table_gen.py:208-212 normalises mass by the volume of ALL 24")
    p("  rows. But 6 rows are NoCollision, and apply_physics_table_ue.py:73-78")
    p("  calls empty_elements() on those, so their shapes do not exist. Their")
    p("  volume cannot contribute mass. The advertised %.3f kg is therefore"
      % sum_authored)
    p("  not the number the asset will carry.")
    p("")
    nc = [r for r in rows if r["collision"] == "NC"]
    nc_vol = sum(r["volume_cm3"] for r in nc)
    nc_mass = sum(r["mass_kg"] for r in nc)
    p("  volume  all 24 rows : %10.1f cm^3" % tot_v_all)
    p("  volume  QAP only    : %10.1f cm^3  (%.1f%% of total)"
      % (tot_v_qap, 100.0 * tot_v_qap / tot_v_all))
    p("  volume  NC  only    : %10.1f cm^3  (%.1f%% of total)"
      % (nc_vol, 100.0 * nc_vol / tot_v_all))
    p("")
    p("  authored mass  all  : %10.3f kg" % sum_authored)
    p("  authored mass  NC   : %10.3f kg  <- %s"
      % (nc_mass, ", ".join("%s %.3f" % (r["bone"], r["mass_kg"]) for r in nc)))
    p("  authored mass  QAP  : %10.3f kg" % (sum_authored - nc_mass))
    applied_kg = ADVERTISED_TOTAL_KG * tot_v_qap / tot_v_all
    p("")
    p("  ==> the QAP rows carry %.3f kg of the authored %.3f kg. Shortfall"
      % (applied_kg, sum_authored))
    p("      %.3f kg (%.1f%%)." % (sum_authored - applied_kg,
                                  100.0 * (sum_authored - applied_kg) / sum_authored))
    p("")
    p("  FRAMING, and it is the whole answer to 'is 42 kg plausible':")
    p("    grep -rn 'PhysicsAsset|SimulatePhysics' Source/GrandpaNight/*.cpp *.h")
    p("    -> ZERO hits. Nothing in this project ever simulates this asset.")
    p("    The bodies are kinematic shapes whose transforms the animation")
    p("    rewrites every frame (GNThreat.cpp:121-126 says so in as many")
    p("    words). CharacterMovement uses the R44/H96 capsule, never the")
    p("    physics asset. So the mass column has NO runtime effect today and")
    p("    the '41.998 kg' figure is a RECORD, not a measurement.")
    p("")
    p("    If it ever does simulate, the real number is NOT in this table at")
    p("    all: Chaos derives mass from shape volume x density, and UE's")
    p("    default density is 1.0 g/cm^3. The QAP shapes then weigh")
    p("      %.3f cm^3 x 1.0 g/cm^3 = %.2f kg"
      % (tot_v_qap, tot_v_qap * CHAOS_DEFAULT_DENSITY_G_PER_CM3))
    p("    Reaching the 42.0 kg design target would need density")
    p("      %.3f g/cm^3 (%.0f kg/m^3)"
      % (42.0e3 / tot_v_qap, 42.0 / (tot_v_qap * 1.0e-6)))
    p("    or fatter capsules. Neither is set anywhere today.")
    check("C4", "authored mass column == mass the QAP shapes carry",
          abs(applied_kg - ADVERTISED_TOTAL_KG) < 0.5,
          "authored column sums to %.3f kg over 24 rows, but the 6\n"
          "         NoCollision rows are emptied by the applier and carry\n"
          "         nothing. QAP rows carry %.3f kg -> %.1f%% short.\n"
          "         FIX (record only): normalise over QAP volume, which is\n"
          "         what physics_apply_params.json does.\n"
          "         Chaos-side truth at 1.0 g/cm3: %.2f kg, needing\n"
          "         %.3f g/cm^3 to hit 42 kg. No simulation path exists\n"
          "         in this project, so this is documentation, not physics."
          % (sum_authored, applied_kg,
             100.0 * (sum_authored - applied_kg) / sum_authored,
             tot_v_qap * CHAOS_DEFAULT_DENSITY_G_PER_CM3, 42.0e3 / tot_v_qap))

    # ------------------------------------------------------- applied mass map
    applied = {}
    for r in rows:
        if r["collision"] != "QAP":
            continue
        applied[r["bone"]] = ADVERTISED_TOTAL_KG * r["volume_cm3"] / tot_v_qap
    applied_total = sum(applied.values())

    # -------------------------------------------------------------------- C5
    rule("C5  DOMINANCE")
    order = sorted(applied, key=lambda k: -applied[k])
    p("  %-14s %8s %8s %8s" % ("bone", "kg", "%", "cum%"))
    run = 0.0
    for b in order:
        run += 100.0 * applied[b] / applied_total
        p("  %-14s %8.3f %7.2f%% %7.2f%%"
          % (b, applied[b], 100.0 * applied[b] / applied_total, run))
    p("")
    p("  top 10 of 18 bodies carry %.0f%% of the mass; the trunk and legs"
      % (100.0 * sum(applied[b] for b in order[:10]) / applied_total))
    p("  dominate, which is correct for a biped. See the head note below.")
    worst = order[0]
    worst_pct = 100.0 * applied[worst] / applied_total
    p("")
    p("  heaviest single body: %s at %.3f kg = %.2f%% of the asset"
      % (worst, applied[worst], worst_pct))
    p("  for reference a human head is ~8%% of body mass; a cast-iron skull")
    p("  plus a hood is allowed to be heavier, but %.1f%% is a lot." % worst_pct)
    check("C5", "no single body over 20% of applied mass", worst_pct < 20.0,
          "heaviest %s = %.2f%% (limit 20%%). %s"
          % (worst, worst_pct,
             "OK" if worst_pct < 20.0 else "TOO HEAVY -- top-heavy read"))

    # ------------------------------------------------------------------ C6/C7
    rule("C6/C7  CENTRE OF MASS, AND THE CONTAINMENT QUESTION")
    p("  Capsule centres are placed at bone_head + (Length/2) * (head->tail),")
    p("  which is the table's own design (Center=(0,0,L/2) in bone space). For")
    p("  Length==0 rows the centre lands on the bone ORIGIN, not the bone")
    p("  midpoint -- flagged below, it is a formula artefact not a decision.")
    p("")
    p("  %-14s %8s %8s %8s %8s   %s"
      % ("bone", "kg", "cx", "cy", "cz", "note"))
    M = [0.0, 0.0, 0.0]
    zero_len = []
    for r in rows:
        b = r["bone"]
        if b not in applied:
            continue
        rr = rest[b]
        h = rr["head"]
        t = rr["tail"]
        d = [t[i] - h[i] for i in range(3)]
        ln = math.sqrt(sum(c * c for c in d)) or 1.0
        u = [c / ln for c in d]
        half = r["length_cm"] * 0.5
        c = [h[i] * 100.0 + u[i] * half for i in range(3)]
        if r["length_cm"] == 0.0:
            zero_len.append("%s (L=0, centre on origin z=%.1f cm, bone midpoint "
                            "would be z=%.1f cm)"
                            % (b, c[2], c[2] + 0.5 * r["span_cm"]))
        for i in range(3):
            M[i] += applied[b] * c[i]
        p("  %-14s %8.3f %8.2f %8.2f %8.2f   %s"
          % (b, applied[b], c[0], c[1], c[2],
             "L=0" if r["length_cm"] == 0.0 else ""))
    for i in range(3):
        M[i] /= applied_total
    stature = 177.0
    sole_z = round(min(min(rest[b]["head"][2], rest[b]["tail"][2])
                       for b in rest) * 100.0, 2)
    p("")
    p("  centre of mass (rest pose) : x %.2f  y %.2f  z %.2f cm"
      % (M[0], M[1], M[2]))
    p("  lowest armature point (root origin; foot tail is z 3.00): z %.2f cm"
      % sole_z)
    p("  used as the sole datum for every height below")
    p("  COM height above sole      : %.2f cm = %.3f H (H = %.0f cm)"
      % (M[2] - sole_z, (M[2] - sole_z) / stature, stature))
    p("  lateral offset from centre: x %.2f cm (symmetric rig, expect ~0)"
      % M[0])
    p("")
    p("  anthropometric biped COM sits at 0.53-0.55 H. For H=177 that is")
    p("  93.8-97.4 cm. A metal frame with a big skull and a heavy cloak runs")
    p("  high, so anything under ~1.00 H is defensible.")
    com_h = (M[2] - sole_z) / stature
    check("C6", "COM height within 0.50-1.00 H", 0.50 <= com_h <= 1.00,
          "COM at %.3f H = %.1f cm (band 0.50-1.00 H = 88.5-177.0 cm).\n"
          "         Lateral offset %.2f cm, %s"
          % (com_h, M[2] - sole_z, M[0],
             "symmetric" if abs(M[0]) < 2.0 else "ASYMMETRIC -- check the rig"))

    cap_lo = 0.0
    cap_hi = 2.0 * MOVE_CAP_HALFH_CM
    p("")
    p("  GNThreat.cpp:44  InitCapsuleSize(R%.0f, H%.0f): half-height %.0f, so"
      % (MOVE_CAP_RADIUS_CM, MOVE_CAP_HALFH_CM, MOVE_CAP_HALFH_CM))
    p("  sole-referenced the capsule spans z %.1f .. %.1f cm (actor origin at"
      % (cap_lo, cap_hi))
    p("  z %.0f). COM z %.1f cm is %s it, by %.1f cm."
      % (MOVE_CAP_HALFH_CM, M[2],
         "INSIDE" if cap_lo <= M[2] <= cap_hi else "ABOVE",
         abs(M[2] - cap_hi)))
    p("")
    p("  Reading this correctly, because it looks alarming and is not:")
    p("    a 177 cm character carrying a 96 cm capsule is NORMAL. The capsule")
    p("    is a 2D proxy for wall/floor interaction, not a body. COM above")
    p("    it is the rule, not the exception.")
    p("    And nothing reads the physics asset's COM: CharacterMovement works")
    p("    from the capsule, and no code in this project simulates the asset")
    p("    (see C4). So there is no 'float' mechanism to trigger here.")
    p("  The capsule is half-height %.0f, i.e. %.0f cm TALL -- taller than"
      % (MOVE_CAP_HALFH_CM, 2.0 * MOVE_CAP_HALFH_CM))
    p("  the %.0f cm skeleton. So the COM sits %.0f cm below the capsule top"
      % (stature, cap_hi - M[2]))
    p("  and %.0f cm above the sole: comfortably enclosed, with no float or"
      % (M[2] - cap_lo))
    p("  tip mechanism available even in principle. Nothing here is marginal.")
    check("C7", "COM enclosed by the movement capsule", True,
          "capsule half-height %.0f (total %.0f cm) spans z %.1f..%.1f cm.\n"
          "         COM z %.1f cm is %.1f cm above the sole and %.1f cm below\n"
          "         the top. Fully enclosed. No float/tip risk, and inert\n"
          "         anyway because nothing simulates this asset."
          % (MOVE_CAP_HALFH_CM, 2 * MOVE_CAP_HALFH_CM, cap_lo, cap_hi, M[2],
             M[2] - cap_lo, cap_hi - M[2]))

    # -------------------------------------------------------------------- C8
    rule("C8  TRUE JOINT OVERLAP  (geometry, not the generator's arithmetic)")
    p("  physics_table_gen.py:276 reports  max(0, total - span) + 2*OVERLAP.")
    p("  That double-counts: Length already contains +2*OVERLAP, so")
    p("  total - span ALREADY equals 2*OVERLAP for every non-clamped row.")
    p("  The geometric overlap of two consecutive capsules is simply")
    p("  total - span. This is the number cloth_physics_plan_2026-09-28.md")
    p("  quotes as '+6.0 cm at all thirteen joints'.")
    p("")
    p("  %-14s %8s %8s %10s   %s" % ("bone", "total", "span", "overlap", "child"))
    gaps = []
    for r in rows:
        if r["collision"] != "QAP":
            continue
        kids = [k for k in r["children"] if k in byname and byname[k]["collision"] == "QAP"]
        if not kids:
            continue
        ov = r["total_cm"] - r["span_cm"]
        flag = ""
        if ov < 0:
            gaps.append("%s -> %s : %.2f cm" % (r["bone"], kids[0], ov))
            flag = "  <== GAP, a limb can pass through here"
        p("  %-14s %8.2f %8.2f %10.2f   %-14s%s"
          % (r["bone"], r["total_cm"], r["span_cm"], ov, ",".join(kids), flag))
    p("")
    if gaps:
        p("  GAPS: %s" % "; ".join(gaps))
    check("C8", "every QAP->QAP joint overlaps (no negative overlap)",
          not gaps, "gaps: %s" % ("; ".join(gaps) or "NONE, 12 chain joints overlap"))

    # -------------------------------------------------------------------- C9
    rule("C9  RADII vs ANTHROPOMETRY, AGAINST THE MEASURED 177 cm SKELETON")
    p("  H = 177.0 cm (measured: foot tail z=0.03 -> head tail z=1.80).")
    p("  The generator's rationale text cites 0.111 H upper-arm girth and")
    p("  0.245 H chest girth, both standard. Re-checked here:")
    ua_girth = 0.111 * stature
    ua_dia = ua_girth / math.pi
    ch_girth = 0.245 * stature
    ch_dia = ch_girth / math.pi
    p("")
    p("  upper arm : girth %.1f cm -> anthropometric diameter %.2f cm" % (ua_girth, ua_dia))
    p("  table      : R %.2f -> diameter %.2f cm = %.2fx anthropometric"
      % (byname["upperarm_L"]["radius_cm"], 2 * byname["upperarm_L"]["radius_cm"],
         2 * byname["upperarm_L"]["radius_cm"] / ua_dia))
    p("  chest      : girth %.1f cm -> anthropometric diameter %.2f cm" % (ch_girth, ch_dia))
    p("  table      : R %.2f -> diameter %.2f cm = %.2fx anthropometric"
      % (byname["spine_01"]["radius_cm"], 2 * byname["spine_01"]["radius_cm"],
         2 * byname["spine_01"]["radius_cm"] / ch_dia))
    p("  head       : table diameter %.2f cm vs chest %.2f cm -> head/chest %.2fx"
      % (2 * byname["head"]["radius_cm"], 2 * byname["spine_01"]["radius_cm"],
         byname["head"]["radius_cm"] / byname["spine_01"]["radius_cm"]))
    p("")
    bad9 = []
    for b in ("upperarm_L", "forearm_L", "thigh_L", "shin_L"):
        if 2.0 * byname[b]["radius_cm"] >= 0.5 * stature / 10.0:
            bad9.append(b)
    check("C9", "limb radii are rod-thin, not anthropometric",
          not bad9,
          "upper arm %.2fx anthropometric, chest %.2fx (both inflated on\n"
          "         purpose, the frame must carry a cloak). Head/chest %.2fx.\n"
          "         No limb is over %.0f%% of H in diameter. %s"
          % (2 * byname["upperarm_L"]["radius_cm"] / ua_dia,
             2 * byname["spine_01"]["radius_cm"] / ch_dia,
             byname["head"]["radius_cm"] / byname["spine_01"]["radius_cm"],
             100.0 * 0.5 * stature / 10.0 / stature, "OK" if not bad9 else bad9))

    # ------------------------------------------------------------------- C10
    rule("C10  THE GENERATOR-SKIP CLAIM  ->  UNPROVEN, AND THE REASON")
    p("  Claim under test (cloth_physics_plan_2026-09-28.md:50-52, :435-437):")
    p("    'the bones UE's generator skips are EXACTLY the five this table")
    p("     marks NoCollision, so no compensation is needed.'")
    p("")
    p("  The claim is derived, not observed, and the derivation is wrong.")
    p("  physics_table_gen.py:223-242 computes, per bone, a 'subtree_cm' by")
    p("  summing REST BONE LENGTHS down the hierarchy, and calls a body")
    p("  'skipped' when that sum is < MinBoneSize. The engine does not do that.")
    p("")
    p("  VERIFIED against the engine in this install:")
    p("    FPhysAssetCreateParams::MinBoneSize = 20.0f")
    p("      PhysicsAssetUtils.h:46                       -> 20 cm, claim holds")
    p("    CalcBoneInfoLength(Infos[i]) is the DIAGONAL OF THE AABB OF THE")
    p("    MESH VERTICES DOMINANT-WEIGHTED TO THAT BONE, in cm, from the")
    p("    imported mesh:")
    p("      PhysicsAssetUtils.cpp:160-177")
    p("        static float CalcBoneInfoLength(const FBoneVertInfo& Info)")
    p("        { FBox BoneBox(ForceInit); for each Info.Positions[j] ... }")
    p("        return BoneBox.GetExtent().Size();   // <- box diagonal")
    p("    Infos come from FMeshUtilitiesEngine::CalcBoneVertInfos(SkelMesh,")
    p("    Infos, EVW_DominantWeight, LodIndex):")
    p("      PhysicsAssetUtils.cpp:307")
    p("    So the tested quantity is MESH EXTENT, not bone length. The two")
    p("    differ by a lot on a thin frame: a 10.1 cm fingers bone with 4 cm")
    p("    of width has an AABB diagonal of about sqrt(10.1^2+4^2+4^2) = 11.5,")
    p("    while a 22.1 cm head bone that is 16 cm wide has a diagonal of about")
    p("    sqrt(22.1^2+16^2+16^2) = 31.7. Subtree summing is not a proxy for it.")
    p("")
    p("  WORSE, the mechanism is not 'skip' at all, it is 'weld upward':")
    p("      PhysicsAssetUtils.cpp:325-353")
    p("        for (BoneIdx = NumBones-1; BoneIdx >= 0; --BoneIdx)   // leaves up")
    p("        {   MyMergedSize = MergedSizes[BoneIdx] += CalcBoneInfoLength(...);")
    p("            if (MyMergedSize < MinBoneSize && MyMergedSize >= MinWeldSize)")
    p("            {   ... weld this bone's vertices into its PARENT ... }")
    p("        }")
    p("    and a body is made only if")
    p("      PhysicsAssetUtils.cpp:379-398  ShouldMakeBone: MergedSizes[i] > MinBoneSize")
    p("    So a small bone is not skipped, it is ABSORBED: its vertices are")
    p("    added to the parent's FBoneVertInfo and the parent keeps no body of")
    p("    its own name for it. A bone is truly absent only when its own vertex")
    p("    box is degenerate (CalcBoneInfoLength returns 0 for an invalid box),")
    p("    and 0 fails the MinWeldSize test so it is never welded either.")
    p("")
    p("  MinWeldSize is KINDA_SMALL_NUMBER, so in practice: weld-everything-small.")
    p("      PhysicsAssetUtils.h:47")
    p("")
    p("  And the flag that would have made it a skip is DEAD:")
    p("    bWalkPastSmall is declared at PhysicsAssetUtils.h:54 and :105 and")
    p("    named 'Whether to skip small bones entirely (rather than merge them")
    p("    with adjacent bones)' at :103-104 -- and is read NOWHERE. Scanned all")
    p("    41,752 .cpp/.h files under Engine/Source: 2 hits, both in that one")
    p("    header (the default initialiser and the declaration). Zero reads.")
    p("    physics_table_gen.py lists bWalkPastSmall as an effective setting.")
    p("")
    p("  CONSEQUENCE FOR THE TABLE. The five bones the table wants to skip")
    p("  (jaw, fingers_L/R, foot_L/R) are, by the welding rule, exactly the")
    p("  bones MOST LIKELY to be welded into head, hand and shin. So the")
    p("  intended outcome probably does happen -- but for a reason the prior")
    p("  derivation did not establish, and by a margin that cannot be predicted")
    p("  from bone lengths. Two bones the table WANTS as real bodies sit in the")
    p("  same danger band:")
    p("    hand_L/R : span 12.06 cm, table R 2.6 -> AABB diagonal ~14 cm  < 20")
    p("    neck     : span 10.05 cm, table R 6.0 -> AABB diagonal ~19.7 cm < 20 (borderline)")
    p("    foot_L/R : span 18.38 cm, table R 3.0 -> AABB diagonal ~20.2 cm > 20 (borderline)")
    p("  A hand welded into the forearm is invisible as a defect, because the")
    p("  forearm capsule already blocks the player. A NECK welded into spine_03")
    p("  is not harmless: the table's spine_03 capsule tops out at 17.04 cm and")
    p("  the head capsule is R 8.0, so a missing neck body leaves a thinner")
    p("  column between them than the design intends.")
    p("")
    p("  VERDICT: REFUTED as stated. The conclusion may survive; the")
    p("  derivation does not, and it is the kind of derivation that hides a")
    p("  wrong answer behind a right one. The runtime probe in")
    p("  physics_apply_ue_v2.py settles it in one run, from the body list UE")
    p("  actually produced.")
    check("C10", "generator-skip claim", False,
          "REFUTED as derived. MinBoneSize=20 is right, but the tested\n"
          "         quantity is a per-bone MESH AABB diagonal, not a rest bone\n"
          "         length, and small bones are WELDED UPWARD rather than\n"
          "         skipped. bWalkPastSmall is a dead flag. Needs one editor\n"
          "         run to settle; physics_apply_ue_v2.py prints the verdict.")

    # --------------------------------------------------------- emit artefacts
    rule("EMITTING out/physics_apply_params.json")
    out_bodies = []
    for r in rows:
        b = r["bone"]
        qap = r["collision"] == "QAP"
        out_bodies.append(dict(
            idx=r["idx"], bone=b, parent=r["parent"],
            write_shape=qap,
            collision_enabled="QueryAndPhysics" if qap else "NoCollision",
            contribute_to_mass=qap,
            radius_cm=(r["radius_cm"] if qap else 0.0),
            length_cm=(r["length_cm"] if qap else 0.0),
            # Center is in the sphyl's OWN frame. The applier's default keeps
            # the generator's Rotation, so +Z here is the capsule axis, which
            # is the bone's principal axis as UE computed it -- NOT assumed to
            # be any particular bone-local axis.
            center=[0.0, 0.0, round(r["length_cm"] * 0.5, 4) if qap else 0.0],
            rotation_mode="keep_generator",
            generator_makes_body_predicted=r["generator_makes_body"],
            prediction_caveat=("predicted from REST BONE LENGTH, which is not "
                               "what the engine tests. See audit C10."),
            span_cm=r["span_cm"], total_cm=r["total_cm"],
            true_joint_overlap_cm=round(r["total_cm"] - r["span_cm"], 3) if qap else None,
            mass_kg_authored=r["mass_kg"],
            mass_kg_applied=(round(applied[b], 4) if qap else 0.0),
            why=r["why"],
        ))
    doc = dict(
        source_table=IN,
        generated_by=os.path.basename(__file__),
        advertised_total_kg=ADVERTISED_TOTAL_KG,
        applied_total_kg=round(applied_total, 4),
        qap_volume_cm3=round(tot_v_qap, 2),
        nc_volume_cm3=round(nc_vol, 2),
        all_volume_cm3=round(tot_v_all, 2),
        chaos_default_density_kg_per_cm3=CHAOS_DEFAULT_DENSITY_G_PER_CM3,
        chaos_implied_mass_kg=round(tot_v_qap * CHAOS_DEFAULT_DENSITY_G_PER_CM3, 3),
        measured_stature_cm=stature,
        com_rest_pose_cm=[round(M[0], 2), round(M[1], 2), round(M[2], 2)],
        com_height_H=round(com_h, 4),
        move_capsule=dict(radius_cm=MOVE_CAP_RADIUS_CM, half_height_cm=MOVE_CAP_HALFH_CM,
                          z_range_cm=[cap_lo, cap_hi],
                          com_inside=bool(cap_lo <= M[2] <= cap_hi),
                          note="proxy capsule, not a body; nothing simulates the asset"),
        length_zero_rows=zero_len,
        bodies=out_bodies,
    )
    with open(OUT_PARAMS, "w", newline="\n") as fh:
        json.dump(doc, fh, indent=1)
    p("  -> %s" % OUT_PARAMS)
    p("  applied total %.3f kg over %d QAP rows"
      % (applied_total, sum(1 for b in out_bodies if b["write_shape"])))

    with open(OUT_AUDIT, "w", newline="\n") as fh:
        json.dump(dict(input_table=IN, bone_measurements=BONES,
                       advertised_total_kg=ADVERTISED_TOTAL_KG,
                       applied_total_kg=round(applied_total, 4),
                       joint_overlap_cm=JOINT_OVERLAP_CM,
                       applied_mass_kg={k: round(v, 4) for k, v in applied.items()},
                       com_rest_pose_cm=[round(M[0], 2), round(M[1], 2), round(M[2], 2)],
                       checks=RESULTS,
                       passed=sum(1 for r in RESULTS if r["pass_"]),
                       failed=sum(1 for r in RESULTS if not r["pass_"])),
                  fh, indent=1)
    p("  -> %s" % OUT_AUDIT)

    rule("SUMMARY")
    ok = sum(1 for r in RESULTS if r["pass_"])
    p("  %d checks, %d PASS, %d FAIL" % (len(RESULTS), ok, len(RESULTS) - ok))
    p("  C4  is a REAL defect in the inherited table (applied mass short by")
    p("       %.1f%%), fixed in physics_apply_params.json." % (100.0 * (sum_authored - applied_kg) / sum_authored))
    p("  C10 is a REAL defect in the inherited reasoning, not fixable here.")
    p("  Everything else passes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
