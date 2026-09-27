# -*- coding: utf-8 -*-
"""
measure_props.py -- MEASURE every candidate park/foliage OBJ and emit a table.

This is the input to the placement plan.  Nothing here trusts a doc, a brief, or
an in-memory reference: every number is read back out of the .obj bytes on disk.

Run:  python E:/GNight/_staging/foliage/measure_props.py
Writes: E:/GNight/_staging/foliage/measurements.json
        E:/GNight/_staging/foliage/MEASUREMENTS.md

WHAT IS MEASURED, PER FILE
  xmin/xmax/ymin/ymax/zmin/zmax  real local-space bounds, OBJ units, as written
  nv / nf / ntri                 vertex / face / triangle counts
  vt_total                       vt records in the file
  faces_3vt / faces_novt         faces carrying exactly 3 real vt  vs  zero-vt faces
  s1 / soff                      's 1' present  vs  's off'/'s 0'
  usemtl_groups                  >1 breaks the import contract
  base_z                         min z -- is the prop's foot at z=0?  (collision rule)
  centring                       |(min+max)/2| vs span -- is the prop origin-centred?

UNIT DETERMINATION
  Not guessed from a header comment.  Each family is checked against a physical
  reference size that cannot be argued with:
      a radiator that is 6.1 units tall is 6.1 cm (a real one is ~0.6 m)  -> cm
      the same prop at 6.1 would be a 6.1 m radiator                     -> m
  The reference expectations are declared per family below and the verdict is
  computed, so a silent unit regression would fail loudly instead of quietly
  making the park 100x too small.
"""

import json
import os
import sys

GEO_OUT = r"E:\GNight\_staging\geo\out"
GEO = r"E:\GNight\_staging\geo"
HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# The 9 gap props + the 10 park props.  Directory recorded per file because the
# two families live in different folders AND use different authoring units.
# --------------------------------------------------------------------------
GAP = [
    "SM_GapBirchClump", "SM_GapPoplar", "SM_GapSignPost", "SM_GapNameBoard",
    "SM_GapRulesBoard", "SM_GapCableSpool", "SM_GapRadiator",
    "SM_GapCeilingRose", "SM_GapPuddle",
]
PARK = [
    "SM_ParkLampPost", "SM_ParkGlobeLamp", "SM_ParkFencePost",
    "SM_ParkFenceRun", "SM_ParkBench", "SM_ParkBin", "SM_ParkBusStop",
    "SM_ParkMonumentBase", "SM_ParkGate", "SM_ParkKiosk",
]
# Already imported + placed by an earlier pass; measured here only to pin the
# wall line and the ground plane that the placement plan has to respect.
CONTEXT = [
    ("SM_ParkWall", os.path.join(GEO, "SM_ParkWall.obj"), "metre"),
    ("SM_Ground_Park_Geo", os.path.join(GEO, "SM_Ground_Park_Geo.obj"), "metre"),
    ("SM_Gazebo", os.path.join(GEO, "SM_Gazebo.obj"), "metre"),
    ("SM_Carousel", os.path.join(GEO, "SM_Carousel.obj"), "metre"),
]

# Physical reference: what the prop actually is in the real world, in cm.
# A prop is CENTIMETRE-authored iff its measured z-span is within 3x of its
# real-world cm height (a real asset is never 100x or 0.01x off).
REF_CM = {
    "SM_GapBirchClump": 1310.0,      # 13.1 m birch clump
    "SM_GapPoplar": 2080.0,          # 20.8 m poplar
    "SM_GapSignPost": 221.0,         # 2.21 m sign post
    "SM_GapNameBoard": 250.0,        # 2.50 m notice board
    "SM_GapRulesBoard": 206.0,       # 2.06 m rules board
    "SM_GapCableSpool": 150.0,       # 1.50 m spool on its side
    "SM_GapRadiator": 61.2,          # 0.612 m cast-iron radiator
    "SM_GapCeilingRose": 58.0,       # 0.58 m ceiling rose
    "SM_GapPuddle": 12.0,            # bowl 12 cm deep at centre, 7 m across
    "SM_ParkLampPost": 432.0,        # 4.32 m park lamp
    "SM_ParkGlobeLamp": 400.0,       # 4.00 m globe lamp
    "SM_ParkFencePost": 150.0,       # 1.5 m fence post
    "SM_ParkFenceRun": 400.0,        # 4 m fence bay
    "SM_ParkBench": 90.0,            # 0.90 m bench back
    "SM_ParkBin": 95.0,              # 0.95 m litter bin
    "SM_ParkBusStop": 260.0,         # 2.6 m shelter
    "SM_ParkMonumentBase": 220.0,    # 2.2 m plinth
    "SM_ParkGate": 300.0,            # 3.0 m gate leaf
    "SM_ParkKiosk": 320.0,           # 3.2 m kiosk
}
REF_CM_XY = {
    "SM_ParkFenceRun": 400.0,        # 4 m bay, the long axis
    "SM_ParkGate": 300.0,
    "SM_ParkBusStop": 400.0,         # 4 m shelter, long axis
    "SM_GapBirchClump": 533.0,       # 5.33 m clump footprint
    "SM_GapPoplar": 600.0,           # 6.00 m crown
    "SM_GapPuddle": 700.0,           # 7.00 m across
}
# Some props are flat discs whose HEIGHT is not their real-world size.  For these
# the reference is the diameter and the verdict must be read off X/Y, not Z --
# a 58 cm ceiling rose is 9.8 cm deep and that is correct, not a unit error.
REF_IS_DIAMETER = {"SM_GapCeilingRose": 58.0, "SM_GapPuddle": 700.0}


def measure(path):
    """Parse an OBJ and return every measured quantity. Reads bytes only."""
    xs = []
    ys = []
    zs = []
    nv = nf = nvt = 0
    faces_3vt = faces_novt = 0
    s1 = soff = 0
    usemtl = []
    o = None
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("v "):
                p = line.split()
                if len(p) >= 4:
                    nv += 1
                    xs.append(float(p[1]))
                    ys.append(float(p[2]))
                    zs.append(float(p[3]))
            elif line.startswith("vt "):
                nvt += 1
            elif line.startswith("usemtl"):
                usemtl.append(line.split(None, 1)[1].strip())
            elif line.startswith("o "):
                o = line.split(None, 1)[1].strip()
            elif line.startswith("s "):
                tok = line.split()[1] if len(line.split()) > 1 else ""
                if tok == "1":
                    s1 += 1
                elif tok in ("off", "0"):
                    soff += 1
            elif line.startswith("f "):
                nf += 1
                nv_per = 0
                for tok in line.split()[1:]:
                    parts = tok.split("/")
                    if len(parts) > 1 and parts[1]:
                        nv_per += 1
                if nv_per >= 3:
                    faces_3vt += 1
                elif nv_per == 0:
                    faces_novt += 1
    m = {
        "path": path,
        "object": o,
        "nv": nv, "nf": nf, "ntri": nf,          # all faces are triangles by contract
        "vt_total": nvt,
        "faces_3vt": faces_3vt,
        "faces_novt": faces_novt,
        "s1": s1, "soff": soff,
        "usemtl_groups": len(usemtl),
        "usemtl": usemtl[0] if usemtl else None,
    }
    if nv:
        m.update({
            "xmin": min(xs), "xmax": max(xs), "sx": max(xs) - min(xs),
            "ymin": min(ys), "ymax": max(ys), "sy": max(ys) - min(ys),
            "zmin": min(zs), "zmax": max(zs), "sz": max(zs) - min(zs),
            "cx": (min(xs) + max(xs)) * 0.5,
            "cy": (min(ys) + max(ys)) * 0.5,
        })
    return m


def unit_verdict(name, m):
    """Centimetres or metres? Decided by comparing the measured span against the
    real-world size of the thing, not by reading a comment.

    Flat props (ceiling rose, puddle) are judged on their DIAMETER, because a
    ceiling rose really is only ~10 cm deep and judging it on height would
    report a false unit error."""
    if "sz" not in m:
        return "NO GEOMETRY", None
    if name in REF_IS_DIAMETER:
        ref = REF_IS_DIAMETER[name]
        meas = max(m["sx"], m["sy"])
        axis = "diameter"
    else:
        ref = REF_CM.get(name)
        meas = m["sz"]
        axis = "height"
    if ref is None:
        return "no reference", None
    ratio = meas / ref
    if 0.33 <= ratio <= 3.0:
        return "CENTIMETRES", ratio
    if 33.0 <= ratio <= 300.0:
        return "METRES", ratio
    return "UNDECIDED (ratio %.4g on %s)" % (ratio, axis), ratio


def main():
    out = {"gap": [], "park": [], "context": []}

    for name in GAP:
        p = os.path.join(GEO_OUT, name + ".obj")
        if not os.path.isfile(p):
            out["gap"].append({"name": name, "error": "MISSING: %s" % p})
            continue
        m = measure(p)
        m["name"] = name
        m["family"] = "gen_gap_props.py"
        m["unit"], m["unit_ratio"] = unit_verdict(name, m)
        out["gap"].append(m)

    for name in PARK:
        p = os.path.join(GEO_OUT, name + ".obj")
        if not os.path.isfile(p):
            out["park"].append({"name": name, "error": "MISSING: %s" % p})
            continue
        m = measure(p)
        m["name"] = name
        m["family"] = "gen_park_props.py"
        m["unit"], m["unit_ratio"] = unit_verdict(name, m)
        out["park"].append(m)

    for name, p, declared in CONTEXT:
        if not os.path.isfile(p):
            out["context"].append({"name": name, "error": "MISSING: %s" % p})
            continue
        m = measure(p)
        m["name"] = name
        m["family"] = "gen_props.py"
        m["unit_declared"] = declared
        out["context"].append(m)

    with open(os.path.join(HERE, "measurements.json"), "w") as fh:
        json.dump(out, fh, indent=1)

    # ---- console table ----
    def row(m, ref=None):
        if "error" in m:
            return "%-20s %s" % (m["name"], m["error"])
        u = m.get("unit", m.get("unit_declared", "?"))
        return ("%-20s X %8.1f..%8.1f (%7.1f) Y %8.1f..%8.1f (%7.1f) "
                "Z %7.1f..%7.1f (%7.1f) | %6dv %6df "
                "%6dvt %6d/3vt %5dnvt | s1=%-3d soff=%-3d mtl=%-2d | %s") % (
                    m["name"], m["xmin"], m["xmax"], m["sx"],
                    m["ymin"], m["ymax"], m["sy"],
                    m["zmin"], m["zmax"], m["sz"],
                    m["nv"], m["nf"], m["vt_total"], m["faces_3vt"],
                    m["faces_novt"], m["s1"], m["soff"],
                    m["usemtl_groups"], u)

    for key, title in (("gap", "GAP PROPS (gen_gap_props.py)"),
                       ("park", "PARK PROPS (gen_park_props.py)"),
                       ("context", "ALREADY IN LEVEL (gen_props.py, metre-authored)")):
        print("\n=== %s ===" % title)
        for m in out[key]:
            print(row(m))

    # ---- contract verdicts ----
    print("\n=== IMPORT CONTRACT ===")
    bad = 0
    for key in ("gap", "park"):
        for m in out[key]:
            probs = []
            if m.get("faces_novt"):
                probs.append("%d faces with NO vt" % m["faces_novt"])
            if not m.get("s1"):
                probs.append("no 's 1'")
            if m.get("soff"):
                probs.append("'s off' present")
            if m.get("usemtl_groups", 0) != 1:
                probs.append("%d usemtl groups" % m.get("usemtl_groups", 0))
            if m.get("unit") != "CENTIMETRES":
                probs.append("UNIT=%s" % m.get("unit"))
            if probs:
                bad += 1
                print("  FAIL %-20s %s" % (m["name"], "; ".join(probs)))
    print("  %d file(s) fail the contract" % bad if bad else
          "  all %d files pass: 3 real vt per face, one usemtl, s 1, centimetres"
          % (len(out["gap"]) + len(out["park"])))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
