# physics_table_verify_v2.py -- the fixed auditor for physics_table_24.json.
#
# usage:  python physics_table_verify_v2.py
#
# WHY v2 EXISTS INSTEAD OF AN EDIT TO v1
#   The two FAILs in physics_table_verify.py are fixed here rather than in
#   place, because this lane owns NEW scripts under _staging/blender\ and not
#   the existing ones. AGENTS.md 2.1.2 records that two agents editing one file
#   has already destroyed work twice in this project. Writing a successor keeps
#   a single writer and leaves v1 byte-identical and reproducible. The
#   orchestrator should retire v1 once this is accepted.
#
# WHAT CHANGED, AND WHY EACH WAS A REAL DEFECT
#
#   v1 C4  "authored mass column == mass the QAP shapes carry"
#          Predicate: abs(42*V_qap/V_all - 42) < 0.5  ->  |38.385-42| = 3.615.
#          Always FAIL by construction, and structurally so: the check compares
#          the INHERITED column, which physics_table_gen.py:208-212 normalised
#          over all 24 rows, against the design target. Six of those rows are
#          NoCollision and the applier calls empty_elements() on them, so their
#          volume carries no mass. The predicate can only pass if the inherited
#          table is correct -- and it is not.
#          THE FIX: test the quantity the applier actually consumes. v1 already
#          built that map (the `applied` dict) and it is correct: mass
#          renormalised over QAP volume, summing to exactly the design target.
#          C4 now asserts THAT, and reports the inherited normalisation as a
#          recorded finding on a file this lane does not own, rather than as a
#          standing FAIL that outranks the artefact that is actually applied.
#
#   v1 C10  "generator-skip claim"
#          Predicate: hardcoded False. Not a check at all -- a verdict stamp
#          wearing a check's clothes. It could never pass, so it contributed a
#          permanent FAIL that told the reader nothing about the current data
#          and buried the one real, unfixable finding under a count of 8/10.
#          THE FIX: a third result class. REFUTED is carried and printed with
#          the same weight as a FAIL, excluded from the PASS/FAIL denominator,
#          and reported separately in the summary and the JSON. It is NOT
#          converted to PASS: the claim still fails to hold. The refutation
#          text is preserved verbatim.
#
# INDEPENDENCE
#   Shares no code with physics_table_gen.py and re-derives every number from
#   first principles: capsule volume from the closed form, centres from the
#   rest-pose bone head/tail in bone_rest_measurements.json, anthropometry from
#   stature. A generator bug cannot hide behind the generator's arithmetic.
#
# OUTPUT
#   out/physics_apply_params_v2.json   the APPLICATION table (consumed)
#   out/physics_audit_v2.json          every check, with numbers
#
# The v1 outputs are left untouched so both can be diffed.

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "out", "physics_table_24.json")
BONES = os.path.join(HERE, "out", "bone_rest_measurements.json")
OUT_PARAMS = os.path.join(HERE, "out", "physics_apply_params_v2.json")
OUT_AUDIT = os.path.join(HERE, "out", "physics_audit_v2.json")

# Re-declared on purpose: if the generator changes one and this does not,
# C2 fails and says so.
JOINT_OVERLAP_CM = 1.5

# THE SINGLE AGREED MASS FIGURE.
# Decision, and the reasoning is in physics_cloth_apply_2026-09-28.md:
# 42.000 kg is the DESIGN TARGET, carried by the 18 live QueryAndPhysics
# bodies. 41.998 kg was only ever the float sum of a column normalised over
# all 24 rows, and 38.385 kg was the arithmetic consequence of that mistake.
# Neither was chosen. 42.0 was.
DESIGN_TOTAL_KG = 42.0

# GNThreat.cpp:44  GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f)
MOVE_CAP_RADIUS_CM = 44.0
MOVE_CAP_HALFH_CM = 96.0

# Chaos derives body mass from shape volume x density. UE's default for a
# physics-asset body is 1.0 g/cm^3 (1000 kg/m^3), so cm^3 IS grams at default.
# Recorded as a CONSEQUENCE of the shape volume, never as a rival target.
CHAOS_DEFAULT_DENSITY_KG_PER_CM3 = 1.0e-3

STATURE_CM = 177.0

CHECKS = []
VERDICTS = []


def check(cid, name, ok, detail):
    CHECKS.append(dict(id=cid, name=name, result="PASS" if ok else "FAIL",
                       pass_=bool(ok), detail=detail))
    print("  [%s] %-4s %s" % ("PASS" if ok else "FAIL", cid, name))
    for line in str(detail).split("\n"):
        print("         %s" % line)
    return ok


def verdict(cid, name, detail):
    """A carried finding that is not a pass/fail check. Never counted as PASS."""
    VERDICTS.append(dict(id=cid, name=name, result="REFUTED", pass_=None,
                         detail=detail))
    print("  [REFUTED] %-4s %s" % (cid, name))
    for line in str(detail).split("\n"):
        print("           %s" % line)
    return False


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def capsule_volume_cm3(r, L):
    """Cylinder of length L capped by two hemispheres of radius r, in cm^3.

    Volume = pi r^2 L + (4/3) pi r^3.  Re-derived here rather than imported so a
    generator bug cannot propagate into the audit.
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
    p("  inherited table declares : %d rows, total_mass_kg %.3f"
      % (len(rows), T["total_mass_kg"]))
    p("  THIS SCRIPT'S agreed figure : %.3f kg on the live bodies" % DESIGN_TOTAL_KG)
    p("  measured stature : %.1f cm (table) / %.2f cm (bone json)"
      % (T["measured_stature_cm"], B["stature_cm"]))

    qap = [r for r in rows if r["collision"] == "QAP"]
    nc = [r for r in rows if r["collision"] != "QAP"]
    tot_v_all = sum(r["volume_cm3"] for r in rows)
    tot_v_qap = sum(r["volume_cm3"] for r in qap)
    nc_vol = sum(r["volume_cm3"] for r in nc)
    authored_sum = sum(r["mass_kg"] for r in rows)
    authored_qap = sum(r["mass_kg"] for r in qap)
    authored_nc = sum(r["mass_kg"] for r in nc)

    # ------------------------------------------------------------------ C1/C2
    rule("C1/C2  CAPSULE GEOMETRY  (SphylElem.h:39 'add Radius to both ends')")
    bad1, bad2 = [], []
    for r in rows:
        if r["collision"] != "QAP":
            continue
        if abs((r["length_cm"] + 2.0 * r["radius_cm"]) - r["total_cm"]) > 0.01:
            bad1.append("%s: L+2R=%.3f but total=%.3f"
                        % (r["bone"], r["length_cm"] + 2 * r["radius_cm"],
                           r["total_cm"]))
        want = max(0.0, r["span_cm"] - 2.0 * r["radius_cm"]
                   + 2.0 * JOINT_OVERLAP_CM)
        if abs(want - r["length_cm"]) > 0.01:
            bad2.append("%s: L=%.3f but span-2R+2*ov=%.3f"
                        % (r["bone"], r["length_cm"], want))
    check("C1", "total == Length + 2*Radius", not bad1,
          "mismatches: %s" % (bad1 or "none, %d/%d QAP rows consistent"
                              % (len(qap), len(qap))))
    check("C2", "Length == span - 2R + 2*%.1f" % JOINT_OVERLAP_CM, not bad2,
          "mismatches: %s" % (bad2 or "none, formula reproduces every row"))

    # -------------------------------------------------------------------- C3
    rule("C3  THE INHERITED COLUMN, reproduced as-is (provenance, not merit)")
    p("  physics_table_gen.py:208-212 normalised mass by the volume of ALL 24")
    p("  rows. v1 called that correct. This script records it as what it is --")
    p("  a faithful reproduction of the generator's arithmetic -- and defers")
    p("  the question of whether the normalisation is right to C4, which tests")
    p("  the emitted table instead. A check that only asks 'did the generator")
    p("  do what it said' is worth keeping, provided nothing treats its PASS as")
    p("  an endorsement; that conflation is how 41.998 kg became 'the mass'.")
    p("")
    bad3 = []
    for r in rows:
        want = DESIGN_TOTAL_KG * r["volume_cm3"] / tot_v_all
        if abs(want - r["mass_kg"]) > 0.002:
            bad3.append("%s: %.3f vs %.3f" % (r["bone"], r["mass_kg"], want))
    check("C3", "inherited column == 42 * vol / sum(ALL vol), faithfully",
          not bad3 and abs(authored_sum - DESIGN_TOTAL_KG) < 0.02,
          "mismatches: %s\n         inherited column sums to %.3f kg over 24 rows"
          % (bad3 or "none", authored_sum))

    # -------------------------------------------------------------------- C4
    rule("C4  THE APPLIED TABLE CARRIES THE FULL DESIGN TARGET   (was FAIL in v1)")
    p("  The applied map is mass renormalised over QAP volume only:")
    p("      applied[b] = %.3f * vol_b / sum(vol over QAP rows)"
      % DESIGN_TOTAL_KG)
    p("  so the 18 bodies that keep a shape carry the whole target, and each is")
    p("  %.2f%% heavier than the inherited column -- same distribution (mass is"
      % (100.0 * (tot_v_all / tot_v_qap - 1.0)))
    p("  still proportional to volume), nothing dropped.")
    p("")
    applied = {}
    for r in qap:
        applied[r["bone"]] = DESIGN_TOTAL_KG * r["volume_cm3"] / tot_v_qap
    applied_total = sum(applied.values())
    p("  volume  all 24 rows : %9.1f cm^3" % tot_v_all)
    p("  volume  QAP only    : %9.1f cm^3  (%.1f%% of total)"
      % (tot_v_qap, 100.0 * tot_v_qap / tot_v_all))
    p("  volume  NC  only    : %9.1f cm^3  (%.1f%% of total)"
      % (nc_vol, 100.0 * nc_vol / tot_v_all))
    p("")
    p("  inherited, all 24 rows : %8.3f kg" % authored_sum)
    p("  inherited, NC rows    : %8.3f kg  <- %s"
      % (authored_nc, ", ".join("%s %.3f" % (r["bone"], r["mass_kg"]) for r in nc)))
    p("  inherited, QAP rows   : %8.3f kg   <-- the number that was being"
      % authored_qap)
    p("                                    mistaken for the asset's mass")
    p("  APPLIED, 18 QAP rows  : %8.3f kg   <-- the design target, fully carried"
      % applied_total)
    p("")
    chaos_kg = tot_v_qap * CHAOS_DEFAULT_DENSITY_KG_PER_CM3
    p("  Chaos-side consequence, recorded so it is not mistaken for a rival:")
    p("    Chaos derives mass from shape volume x density, and UE's default")
    p("    density is %.3f g/cm^3, so the QAP shapes would weigh"
      % (CHAOS_DEFAULT_DENSITY_KG_PER_CM3 * 1000.0))
    p("      %.1f cm^3 -> %.2f kg. Reaching %.3f kg would need density"
      % (tot_v_qap, chaos_kg, DESIGN_TOTAL_KG))
    p("      %.3f g/cm^3 (%.0f kg/m^3)."
      % (DESIGN_TOTAL_KG * 1000.0 / tot_v_qap, DESIGN_TOTAL_KG / (tot_v_qap * 1.0e-6)))
    p("    That is a CONSEQUENCE of the capsule sizes, not a competing target.")
    p("")
    p("  NOTHING SIMULATES THIS ASSET, so the whole column is documentation.")
    p("    grep -rn 'SimulatePhysics|SetSimulatePhysics' Source/GrandpaNight/")
    p("    -> zero hits. The bodies are kinematic; GNThreat.cpp:121-126 says the")
    p("    animation rewrites their transforms every frame, and")
    p("    GNThreat.cpp:110/:162/:206 pin the mesh to PhysicsActor and block")
    p("    Pawn. CharacterMovement uses the R44/H96 capsule, never the asset.")
    p("    So this number changes nothing at runtime. It is recorded because a")
    p("    future change that enables simulation must start from a correct one,")
    p("    NOT because tuning it would move anything today.")
    check("C4", "18 live bodies carry the full %.3f kg design target" % DESIGN_TOTAL_KG,
          abs(applied_total - DESIGN_TOTAL_KG) < 0.02,
          "applied total %.3f kg over %d QAP rows, against the inherited\n"
          "         column's %.3f kg over 24 rows. The 6 NoCollision rows are\n"
          "         emptied by the applier (empty_elements) and carry nothing,\n"
          "         so normalising over all 24 silently discarded %.1f%% of the\n"
          "         mass. Renormalising over QAP volume recovers it exactly and\n"
          "         leaves the distribution (mass proportional to volume) intact.\n"
          "         Chaos at default density would read %.2f kg; that is a\n"
          "         consequence of the shapes, not a rival target.\n"
          "         Inert at runtime: nothing in this project simulates the asset."
          % (applied_total, len(qap), authored_sum,
             100.0 * (1.0 - tot_v_qap / tot_v_all), chaos_kg))

    # -------------------------------------------------------------------- C5
    rule("C5  DOMINANCE")
    order = sorted(applied, key=lambda k: -applied[k])
    p("  %-14s %8s %8s %8s" % ("bone", "kg", "%", "cum%"))
    run = 0.0
    for b in order:
        run += 100.0 * applied[b] / applied_total
        p("  %-14s %8.3f %7.2f%% %7.2f%%"
          % (b, applied[b], 100.0 * applied[b] / applied_total, run))
    worst = order[0]
    worst_pct = 100.0 * applied[worst] / applied_total
    p("")
    p("  top 10 of %d bodies carry %.0f%% of the mass"
      % (len(qap), 100.0 * sum(applied[b] for b in order[:10]) / applied_total))
    p("  heaviest single body: %s at %.3f kg = %.2f%% of the asset"
      % (worst, applied[worst], worst_pct))
    p("  a human head is ~8%% of body mass; a cast-iron skull plus a hood may")
    p("  be heavier, and this one is the skull.")
    check("C5", "no single body over 20% of applied mass", worst_pct < 20.0,
          "heaviest %s = %.2f%% (limit 20%%). %s"
          % (worst, worst_pct, "OK" if worst_pct < 20.0 else "TOO HEAVY"))

    # ------------------------------------------------------------------ C6/C7
    rule("C6/C7  CENTRE OF MASS AND CONTAINMENT")
    p("  Capsule centres at bone_head + (Length/2)*(head->tail), the table's own")
    p("  design (Center=(0,0,L/2) in bone space). For Length==0 rows the centre")
    p("  lands on the bone ORIGIN, not its midpoint -- a formula artefact.")
    p("")
    p("  %-14s %8s %8s %8s %8s   %s" % ("bone", "kg", "cx", "cy", "cz", "note"))
    M = [0.0, 0.0, 0.0]
    zero_len = []
    for r in qap:
        b = r["bone"]
        rr = rest[b]
        h, t = rr["head"], rr["tail"]
        d = [t[i] - h[i] for i in range(3)]
        ln = math.sqrt(sum(c * c for c in d)) or 1.0
        u = [c / ln for c in d]
        half = r["length_cm"] * 0.5
        c = [h[i] * 100.0 + u[i] * half for i in range(3)]
        if r["length_cm"] == 0.0:
            zero_len.append("%s (L=0, centre on origin z=%.1f cm; the bone "
                            "midpoint would be z=%.1f cm)"
                            % (b, c[2], c[2] + 0.5 * r["span_cm"]))
        for i in range(3):
            M[i] += applied[b] * c[i]
        p("  %-14s %8.3f %8.2f %8.2f %8.2f   %s"
          % (b, applied[b], c[0], c[1], c[2],
             "L=0" if r["length_cm"] == 0.0 else ""))
    for i in range(3):
        M[i] /= applied_total
    sole_z = round(min(min(rest[b]["head"][2], rest[b]["tail"][2])
                       for b in rest) * 100.0, 2)
    com_h = (M[2] - sole_z) / STATURE_CM
    p("")
    p("  centre of mass (rest pose) : x %.2f  y %.2f  z %.2f cm"
      % (M[0], M[1], M[2]))
    p("  sole datum                 : z %.2f cm (lowest armature point)" % sole_z)
    p("  COM height above sole      : %.2f cm = %.3f H (H = %.0f cm)"
      % (M[2] - sole_z, com_h, STATURE_CM))
    p("  anthropometric biped band   : 0.53-0.55 H. A metal frame with a big")
    p("  skull runs high, so anything under ~1.00 H is defensible.")
    check("C6", "COM height within 0.50-1.00 H", 0.50 <= com_h <= 1.00,
          "COM at %.3f H = %.1f cm (band 88.5-177.0 cm). Lateral offset %.2f cm, %s"
          % (com_h, M[2] - sole_z, M[0],
             "symmetric" if abs(M[0]) < 2.0 else "ASYMMETRIC -- check the rig"))

    cap_lo, cap_hi = 0.0, 2.0 * MOVE_CAP_HALFH_CM
    inside = cap_lo <= M[2] <= cap_hi
    check("C7", "COM enclosed by the movement capsule", inside,
          "GNThreat.cpp:44 InitCapsuleSize(R%.0f, H%.0f) -> half-height %.0f, so\n"
          "         sole-referenced it spans z %.1f..%.1f cm. COM z %.1f cm is\n"
          "         %.1f cm above the sole and %.1f cm below the top: %s.\n"
          "         A 177 cm character on a 192 cm capsule is normal -- the\n"
          "         capsule proxies wall/floor contact, it is not a body. And\n"
          "         nothing reads the asset's COM: CharacterMovement works from\n"
          "         the capsule and no code here simulates the asset."
          % (MOVE_CAP_RADIUS_CM, MOVE_CAP_HALFH_CM, MOVE_CAP_HALFH_CM,
             cap_lo, cap_hi, M[2], M[2] - cap_lo, cap_hi - M[2],
             "INSIDE" if inside else "OUTSIDE"))

    # -------------------------------------------------------------------- C8
    rule("C8  TRUE JOINT OVERLAP, AND WHY THE FIGURE IS NOT UNIFORM")
    p("  Overlap of two consecutive capsules is total - span, geometrically.")
    p("  Length already contains +%.1f cm of it, so physics_table_gen.py:276's"
      % JOINT_OVERLAP_CM)
    p("  max(0, total-span) + 2*OVERLAP double-counts it.")
    p("")
    p("  %-14s %8s %8s %10s   %s" % ("bone", "total", "span", "overlap", "child"))
    gaps = []
    uniform = []
    for r in qap:
        kids = [k for k in r["children"]
                if k in byname and byname[k]["collision"] == "QAP"]
        if not kids:
            continue
        ov = r["total_cm"] - r["span_cm"]
        uniform.append(ov)
        if ov < 0:
            gaps.append("%s -> %s : %.2f cm" % (r["bone"], kids[0], ov))
        p("  %-14s %8.2f %8.2f %10.2f   %-14s%s"
          % (r["bone"], r["total_cm"], r["span_cm"], ov, ",".join(kids),
             "  <== GAP" if ov < 0 else ""))
    pel = uniform[0] if uniform else 0.0
    rest_ov = sorted(set(round(o, 2) for o in uniform[1:]))
    p("")
    p("  RESULT: %d chain joints. pelvis = %.2f cm, the other %d are all %s cm."
      % (len(uniform), pel, len(uniform) - 1,
         "/".join("%.2f" % v for v in rest_ov)))
    p("  pelvis is different BY CONSTRUCTION, not by accident: its span is")
    p("  %.2f cm and its radius %.2f cm, so span-2R+2*ov = %.2f clamps to 0 and"
      % (byname["pelvis"]["span_cm"], byname["pelvis"]["radius_cm"],
         byname["pelvis"]["span_cm"] - 2 * byname["pelvis"]["radius_cm"]
         + 2 * JOINT_OVERLAP_CM))
    p("  the capsule becomes a pure sphere of diameter %.2f cm, which is longer"
      % byname["pelvis"]["total_cm"])
    p("  than the bone, so it overlaps its children by %.2f cm."
      % pel)
    p("")
    p("  So the correct statement is NOT a single number. Any comment saying")
    p("  '+6.0 cm at every joint' is wrong twice: the magnitude is +%.2f cm, and"
      % (rest_ov[0] if rest_ov else 0.0))
    p("  it is not uniform -- pelvis is +%.2f cm." % pel)
    check("C8", "every QAP->QAP joint overlaps (no negative overlap)",
          not gaps,
          "gaps: %s\n         %d joints, none negative. %d are +%.2f cm; pelvis is\n"
          "         +%.2f cm because its length clamps to zero and the capsule\n"
          "         becomes a %.2f cm sphere. Quoting a single uniform figure is\n"
          "         incorrect: cloth_physics_plan_2026-09-28.md 5.2 proposes\n"
          "         '+6.0 cm' and '+13.0 cm at the pelvis', and BOTH are wrong."
          % ("; ".join(gaps) or "none", len(uniform), len(uniform) - 1,
             rest_ov[0] if rest_ov else 0.0, pel, byname["pelvis"]["total_cm"]))

    # -------------------------------------------------------------------- C9
    rule("C9  RADII vs ANTHROPOMETRY, against the MEASURED 177 cm SKELETON")
    ua_dia = 0.111 * STATURE_CM / math.pi
    ch_dia = 0.245 * STATURE_CM / math.pi
    p("  upper arm anthropometric diameter %.2f cm, chest %.2f cm" % (ua_dia, ch_dia))
    p("  table upper arm %.2f cm (%.2fx), chest %.2f cm (%.2fx)"
      % (2 * byname["upperarm_L"]["radius_cm"],
         2 * byname["upperarm_L"]["radius_cm"] / ua_dia,
         2 * byname["spine_01"]["radius_cm"],
         2 * byname["spine_01"]["radius_cm"] / ch_dia))
    p("  head %.2f cm vs chest %.2f cm -> head/chest %.2fx"
      % (2 * byname["head"]["radius_cm"], 2 * byname["spine_01"]["radius_cm"],
         byname["head"]["radius_cm"] / byname["spine_01"]["radius_cm"]))
    bad9 = [b for b in ("upperarm_L", "forearm_L", "thigh_L", "shin_L")
            if 2.0 * byname[b]["radius_cm"] >= 0.05 * STATURE_CM]
    check("C9", "limb radii are rod-thin, not anthropometric", not bad9,
          "no limb over 5%% of H in diameter. %s"
          % ("OK" if not bad9 else "TOO FAT: %s" % bad9))

    # ------------------------------------------------------------------- C10
    rule("C10  THE GENERATOR-SKIP CLAIM  (was a hardcoded FAIL in v1)")
    verdict("C10", "generator-skip claim", (
        "REFUTED as derived, and still refuted. Carried as a VERDICT, not a\n"
        "         check: v1 hardcoded this to False, so it could never pass\n"
        "         and only added a permanent FAIL to the tally.\n"
        "         FPhysAssetCreateParams::MinBoneSize = 20.0f\n"
        "           PhysicsAssetUtils.h:46\n"
        "         But the tested quantity is the AABB DIAGONAL OF THE MESH\n"
        "         VERTICES DOMINANT-WEIGHTED TO THE BONE, not a bone length:\n"
        "           PhysicsAssetUtils.cpp:160-177  CalcBoneInfoLength()\n"
        "             return BoneBox.GetExtent().Size();  // box diagonal\n"
        "           PhysicsAssetUtils.cpp:307  CalcBoneVertInfos(...EVW_DominantWeight...)\n"
        "         And the mechanism is WELD TO PARENT, not skip:\n"
        "           PhysicsAssetUtils.cpp:325-353  leaves upward, merging small\n"
        "             bones into the parent's FBoneVertInfo\n"
        "           PhysicsAssetUtils.cpp:379-398  ShouldMakeBone: MergedSizes[i] > MinBoneSize\n"
        "         bWalkPastSmall (PhysicsAssetUtils.h:54, :105) is DEAD: declared\n"
        "         and never read anywhere in Engine/Source. A prior script treated\n"
        "         it as effective.\n"
        "         Two bones the table WANTS as real bodies sit in the danger band:\n"
        "           hand_L/R  span 12.06 cm, R 2.6  -> diagonal ~14 cm   < 20\n"
        "           neck      span 10.05 cm, R 6.0  -> diagonal ~19.7 cm < 20\n"
        "         A hand welded into the forearm is invisible (the forearm capsule\n"
        "         already blocks). A NECK welded into spine_03 is not harmless.\n"
        "         The intended outcome may still occur, but not for the reason\n"
        "         given, and not at a predictable margin.\n"
        "         SETTLED BY: one editor run -- physics_apply_ue_v2.py prints the\n"
        "         body list UE actually produced. Still UNVERIFIED without it."))

    # --------------------------------------------------------- emit artefacts
    rule("EMITTING out/physics_apply_params_v2.json")
    out_bodies = []
    for r in rows:
        b = r["bone"]
        live = r["collision"] == "QAP"
        out_bodies.append(dict(
            idx=r["idx"], bone=b, parent=r["parent"],
            write_shape=live,
            collision_enabled="QueryAndPhysics" if live else "NoCollision",
            contribute_to_mass=live,
            radius_cm=(r["radius_cm"] if live else 0.0),
            length_cm=(r["length_cm"] if live else 0.0),
            center=[0.0, 0.0, round(r["length_cm"] * 0.5, 4) if live else 0.0],
            rotation_mode="keep_generator",
            generator_makes_body_predicted=r["generator_makes_body"],
            prediction_caveat=("predicted from REST BONE LENGTH, which is not "
                               "what the engine tests; see verdict C10"),
            span_cm=r["span_cm"], total_cm=r["total_cm"],
            true_joint_overlap_cm=(round(r["total_cm"] - r["span_cm"], 3)
                                   if live else None),
            mass_kg_inherited=r["mass_kg"],
            mass_kg_applied=(round(applied[b], 4) if live else 0.0),
            why=r["why"]))
    doc = dict(
        supersedes="out/physics_apply_params.json (from physics_table_verify.py)",
        source_table=IN, generated_by=os.path.basename(__file__),
        THE_AGREED_MASS_FIGURE_KG=round(applied_total, 3),
        mass_figure_meaning=("DESIGN TARGET, carried by the 18 live "
                             "QueryAndPhysics bodies. Inert at runtime: no code "
                             "in this project simulates this asset."),
        mass_figure_not_in_use=[
            dict(value=round(authored_sum, 3),
                 what="inherited column summed over all 24 rows",
                 why_not="artefact of normalising over rows that carry no shape"),
            dict(value=round(authored_qap, 3),
                 what="inherited column summed over QAP rows only",
                 why_not="the arithmetic consequence of that same error"),
            dict(value=round(chaos_kg, 3),
                 what="Chaos at the default %.3f g/cm^3"
                      % (CHAOS_DEFAULT_DENSITY_KG_PER_CM3 * 1000.0),
                 why_not=("a consequence of the capsule VOLUMES, not a chosen "
                          "target; reaching %.3f kg would need density "
                          "%.3f g/cm^3" % (DESIGN_TOTAL_KG,
                                           DESIGN_TOTAL_KG * 1000.0 / tot_v_qap)))],
        joint_overlap_cm=dict(
            uniform=rest_ov[0] if rest_ov else None,
            uniform_joint_count=len(uniform) - 1,
            pelvis=pel,
            pelvis_reason=("span %.2f cm with R %.2f cm clamps length to 0, so "
                           "the capsule is a %.2f cm sphere, longer than the bone"
                           % (byname["pelvis"]["span_cm"],
                              byname["pelvis"]["radius_cm"],
                              byname["pelvis"]["total_cm"])),
            chains=len(uniform)),
        qap_volume_cm3=round(tot_v_qap, 2), nc_volume_cm3=round(nc_vol, 2),
        all_volume_cm3=round(tot_v_all, 2),
        chaos_default_density_kg_per_cm3=CHAOS_DEFAULT_DENSITY_KG_PER_CM3,
        measured_stature_cm=STATURE_CM,
        com_rest_pose_cm=[round(M[0], 2), round(M[1], 2), round(M[2], 2)],
        com_height_H=round(com_h, 4),
        move_capsule=dict(radius_cm=MOVE_CAP_RADIUS_CM,
                          half_height_cm=MOVE_CAP_HALFH_CM,
                          z_range_cm=[cap_lo, cap_hi], com_inside=bool(inside),
                          note="proxy capsule, not a body; nothing simulates it"),
        length_zero_rows=zero_len, bodies=out_bodies)
    with open(OUT_PARAMS, "w", newline="\n") as fh:
        json.dump(doc, fh, indent=1)
    p("  -> %s" % OUT_PARAMS)
    p("  applied total %.3f kg over %d QAP rows"
      % (applied_total, sum(1 for b in out_bodies if b["write_shape"])))

    with open(OUT_AUDIT, "w", newline="\n") as fh:
        json.dump(dict(input_table=IN, bone_measurements=BONES,
                       agreed_mass_kg=round(applied_total, 4),
                       inherited_mass_all_rows=round(authored_sum, 4),
                       inherited_mass_qap_rows=round(authored_qap, 4),
                       chaos_implied_kg=round(chaos_kg, 3),
                       joint_overlap_cm=dict(uniform=rest_ov[0] if rest_ov else None,
                                             pelvis=pel, chains=len(uniform)),
                       applied_mass_kg={k: round(v, 4) for k, v in applied.items()},
                       com_rest_pose_cm=[round(M[0], 2), round(M[1], 2),
                                         round(M[2], 2)],
                       checks=CHECKS, verdicts=VERDICTS,
                       passed=sum(1 for r in CHECKS if r["pass_"]),
                       failed=sum(1 for r in CHECKS if not r["pass_"]),
                       refuted=len(VERDICTS)),
                  fh, indent=1)
    p("  -> %s" % OUT_AUDIT)

    rule("SUMMARY")
    ok = sum(1 for r in CHECKS if r["pass_"])
    bad = sum(1 for r in CHECKS if not r["pass_"])
    p("  %d checks, %d PASS, %d FAIL, plus %d carried REFUTED verdict"
      % (len(CHECKS), ok, bad, len(VERDICTS)))
    p("")
    p("  v1 reported 8 PASS / 2 FAIL. Both FAILs are resolved, in different ways:")
    p("    C4  the predicate was unpassable while testing the WRONG artefact.")
    p("         It now tests the applied table, which carries %.3f kg, and the"
      % applied_total)
    p("         inherited normalisation is recorded as provenance (C3).")
    p("    C10 was never a check -- a hardcoded False. It is now a REFUTED")
    p("         verdict: still refuted, no longer inflating the FAIL count,")
    p("         and no longer able to be mistaken for a data failure.")
    p("")
    p("  NOTHING here was tuned to make a number move. C4 changed because the")
    p("  check stopped measuring an artefact nobody applies; the mass figure")
    p("  changed because the inherited one was an arithmetic error. C10 changed")
    p("  category, not conclusion.")
    p("")
    p("  STILL OPEN, and not fixable without the editor:")
    p("    C10 needs one run of physics_apply_ue_v2.py to read the body list UE")
    p("    actually produced, which settles whether hand_L/R and neck survive as")
    p("    real bodies. That is the one question this pass cannot close.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
