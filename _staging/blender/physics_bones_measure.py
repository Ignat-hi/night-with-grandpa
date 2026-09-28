# physics_bones_measure.py -- measure the 24-bone rest skeleton, for the physics table.
#
# usage: blender --background --factory-startup --python physics_bones_measure.py
#
# PHYSICS_REBUILD.md:86-98 derives its capsule radii and lengths from
# anthropometric fractions of an ASSUMED 189 cm stature, and its §3.1 rule says
# Center/Length should be MEASURED at runtime because "no coordinate in this
# document is a magic number". This script is that measurement, offline: the
# armature in the .blend carries every bone's rest head/tail in the same units
# the FBX exports, so the spine/limb segment lengths can be read instead of
# estimated, and the table can be authored against real numbers.
#
# It also does the Blender->UE bone-name mapping explicitly. Blender calls the
# sides ".L"/".R" (clavicle.L); the UE skeleton package calls them "_L"/"_R"
# (clavicle_L, per the FName table decoded in PHYSICS_REBUILD.md:23-36). A table
# written against the wrong spelling silently creates no body at all, because
# CreateNewBody keys on the UE name.

import bpy
import json
import math
import os
import sys

SRC = r"E:\GNight\Art\WIP\GN_Endo_v46_ClothPrep.blend"
OUT = r"E:\GNight\_staging\blender\out\bone_rest_measurements.json"

# UE-side ordering, taken from the skeleton package FName table
# (PHYSICS_REBUILD.md:23-36). Index 0..23.
UE_ORDER = [
    "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head", "jaw",
    "clavicle_L", "upperarm_L", "forearm_L", "hand_L", "fingers_L",
    "thigh_L", "shin_L", "foot_L",
    "thigh_R", "shin_R", "foot_R",
    "clavicle_R", "upperarm_R", "forearm_R", "hand_R", "fingers_R",
]


def p(s=""):
    for ln in str(s).split("\n"):
        print("## " + ln, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def to_ue(name):
    if name.endswith(".L"):
        return name[:-2] + "_L"
    if name.endswith(".R"):
        return name[:-2] + "_R"
    return name


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bones = list(arm.data.bones)
    p("  armature: %s  bones=%d" % (arm.name, len(bones)))
    p("  scene unit scale = %s  (1 Blender unit = 1 m)" % arm.data.unit_scale[0] if hasattr(arm.data, "unit_scale") else "n/a")

    by = {b.name: b for b in bones}
    ue = {to_ue(b.name): b for b in bones}

    rule("NAME MAPPING -- Blender -> UE")
    missing = [n for n in UE_ORDER if n not in ue]
    extra = [n for n in ue if n not in UE_ORDER]
    p("  UE names resolved: %d / %d" % (len(UE_ORDER) - len(missing), len(UE_ORDER)))
    p("  MISSING from the armature: %s" % (missing or "none"))
    p("  on the armature but not in the UE list: %s" % (extra or "none"))
    if missing or extra:
        p("  !! the two lists disagree -- DO NOT author the table against this run")
    p("")
    p("  %-14s -> %-14s %s" % ("BLENDER", "UE", "parent (UE)"))
    for b in sorted(bones, key=lambda x: x.name):
        pn = to_ue(b.parent.name) if b.parent else None
        p("  %-14s -> %-14s %s" % (b.name, to_ue(b.name), pn))

    rule("REST TRANSFORMS in ARMATURE space (metres)")
    p("  %-3s %-14s %-9s %-9s %-26s %-26s %s"
      % ("#", "bone(UE)", "head.x", "head.z", "head (x,y,z)",
         "tail (x,y,z)", "head->tail len m"))
    rows = []
    for i, n in enumerate(UE_ORDER):
        if n not in ue:
            continue
        b = ue[n]
        h, t = b.head_local, b.tail_local
        ln = (t - h).length
        p("  %-3d %-14s %-9.4f %-9.4f (%7.4f,%7.4f,%7.4f) (%7.4f,%7.4f,%7.4f) %.4f"
          % (i, n, h.x, h.z, h.x, h.y, h.z, t.x, t.y, t.z, ln))
        rows.append(dict(idx=i, ue=n, blender=b.name,
                         head=[round(h.x, 6), round(h.y, 6), round(h.z, 6)],
                         tail=[round(t.x, 6), round(t.y, 6), round(t.z, 6)],
                         length_m=round(ln, 6),
                         parent=(to_ue(b.parent.name) if b.parent else None)))

    rule("CHAIN SPANS -- head to the FIRST CHILD's head")
    p("  This is the span a capsule actually covers. For a leaf bone there is no")
    p("  child, so the head->tail length under-reports the visible limb and the")
    p("  row is flagged LEAF (a design decision is required, not a measurement).")
    p("")
    p("  %-14s %-14s %-9s %s" % ("bone(UE)", "first child", "span m", "note"))
    spans = {}
    for n in UE_ORDER:
        if n not in ue:
            continue
        b = ue[n]
        kids = sorted([to_ue(c.name) for c in b.children])
        if kids:
            # UE builds the chain along +Y of the bone; the first child is the one
            # nearest along the bone axis. With one child this is unambiguous.
            c = ue[kids[0]]
            span = (c.head_local - b.head_local).length
            note = "" if len(kids) == 1 else "BRANCHES into %s" % kids
        else:
            span = (b.tail_local - b.head_local).length
            note = "LEAF - head->tail only, under-reports"
        spans[n] = dict(span_m=round(span, 6), leaf=(not kids), note=note,
                        children=kids)
        p("  %-14s %-14s %-9.4f %s" % (n, (kids[0] if kids else "-"), span, note))

    rule("STATURE -- measured, to replace the 182/189/190 argument")
    zs = [b.tail_local.z for b in bones] + [b.head_local.z for b in bones]
    feet = [b for b in bones if b.name.startswith("foot")]
    crown = [b for b in bones if to_ue(b.name) in ("head", "jaw")]
    zmin = min(feet, key=lambda b: b.head_local.z) if feet else None
    zmax = max(crown, key=lambda b: b.tail_local.z) if crown else None
    stature = (zmax.tail_local.z - zmin.head_local.z) if (zmin and zmax) else 0.0
    p("  lowest  bone head : %s at z=%.4f m" % (to_ue(zmin.name), zmin.head_local.z))
    p("  highest bone tail : %s at z=%.4f m" % (to_ue(zmax.name), zmax.tail_local.z))
    p("  MEASURED STATURE  : %.4f m = %.1f cm" % (stature, stature * 100.0))
    p("  AGENTS.md 3.2 says 189 cm, GDD says 182 cm, DOCS_TRUTH_AUDIT says 190 cm.")
    p("  -> the physics table below is derived from %.1f cm, and says so."
      % (stature * 100.0))

    rule("DERIVED CAPSULE TABLE INPUTS (per bone, in PARENT bone space)")
    p("  FKSphylElem is a cylinder of Length capped by two hemispheres of Radius,")
    p("  so total height = Length + 2*Radius, and the axis is bone-local +Z.")
    p("  A one-per-bone body therefore wants:")
    p("     Center = (0, 0, span/2) in the BONE's own space, so the capsule runs")
    p("              from this joint to the next one, centred on the bone")
    p("     Length = max(0, span - 2*Radius)")
    p("  and that is what the table in the plan file carries.")
    p("")
    p("  %-14s %-9s %-7s %-9s %s" % ("bone(UE)", "span m", "is_leaf", "children", "cap note"))
    for n in UE_ORDER:
        if n not in spans:
            continue
        s = spans[n]
        p("  %-14s %-9.4f %-7s %-9s %s"
          % (n, s["span_m"], "LEAF" if s["leaf"] else "", len(s["children"]),
             "needs a hand-set overhang" if s["leaf"] else "measurable"))

    data = dict(source=SRC, armature=arm.name, bone_count=len(bones),
                stature_m=round(stature, 6), stature_cm=round(stature * 100, 2),
                ue_order=UE_ORDER, missing=missing, extra=extra,
                rows=rows, spans=spans)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(data, fh, indent=1)
    p("")
    p("  -> %s" % OUT)
    return 0


rc = main()
print("## EXIT %d" % rc, flush=True)
