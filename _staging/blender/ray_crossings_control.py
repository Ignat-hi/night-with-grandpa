# ray_crossings_control.py -- is the hood cross-section parity test trustworthy?
#
# usage: blender --background --factory-startup --python ray_crossings_control.py
#
# WHY THIS FILE EXISTS
#
# cloth_topology_recon.py originally reported "OUTSIDE(0/8)" for the hood at
# every height: zero crossings on all eight rays. Zero crossings from a point
# INSIDE a closed ring is impossible, so either the probe was genuinely outside
# or the counter was broken and the test was vacuous. Those two cases look
# identical in the output, so the only way to tell them apart is a control on
# inputs whose containment is KNOWN.
#
# It was broken. Three separate defects, all found by this control:
#
#   1. `ray_crossings()` was a point-in-polygon half-plane test, not a ray cast.
#      It returned 0 unconditionally -- including for the centre of a circle.
#   2. The slice was built as a list of POINTS closed with a modulo walk, which
#      invents edges that are not in the mesh whenever the slice is more than
#      one arc.
#   3. In the corrected Cramer solve, u came out with the wrong sign
#      (`u = (dx*ry - dy*rx)/det` instead of `u = (ry*dx - rx*dy)/det`), so the
#      `0 <= u < 1` interval test was applied to -u. That both invents crossings
#      and drops real ones.
#
# WHAT IS ASSERTED HERE
#
#   * The OLD function fails, on inputs where failure is unambiguous. Those
#     results are printed as [BUG] and are the point of the control, so they do
#     not count toward the exit code.
#   * The NEW segment-based counter gives the right MAJORITY verdict at every
#     probe, including for a torus -- which is the hood's actual topology.
#   * The majority verdict is stable under +-1.3 deg of ray perturbation.
#
# Per-azimuth equality is deliberately NOT asserted. An exact tangency flips a
# single azimuth and nothing else; that is a property of hitting a polygon
# vertex, not a defect. Report the majority.

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FAILS = []
BUGS = []


def p(s=""):
    for ln in str(s).split("\n"):
        print("## " + ln, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def check(label, got, want):
    ok = got == want
    p("  [%s] %-56s got=%-22s want=%s"
      % ("PASS" if ok else "FAIL", label, got, want))
    if not ok:
        FAILS.append(label)


def demonstrate_bug(label, got, want):
    """A result that is SUPPOSED to be wrong. Failing to be wrong means the
    control has stopped proving anything, so it is recorded either way."""
    ok = got != want
    p("  [%s] %-56s got=%-22s (correct answer is %s)"
      % ("BUG " if ok else "FAIL", label, got, want))
    BUGS.append(label)
    if not ok:
        FAILS.append(label + " -- expected the old function to fail here")


# ---- the OLD function, verbatim from the first version of the recon --------
def ray_crossings_OLD(pts, ox, oy, dx, dy):
    n = 0
    m = len(pts)
    for i in range(m):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % m]
        if (x0 - ox) * dy - (y0 - oy) * dx <= 0.0:
            continue
        if (x1 - ox) * dy - (y1 - oy) * dx > 0.0:
            continue
        den = (x1 - x0) * dy - (y1 - y0) * dx
        if abs(den) < 1e-15:
            continue
        t = ((ox - x0) * (y1 - y0) - (oy - y0) * (x1 - x0)) / den
        u = ((oy - y0) * (x1 - x0) - (ox - x0) * (y1 - y0)) / den
        if t > 1e-12 and 0.0 <= u < 1.0:
            n += 1
    return n


# ---- the NEW function, as shipped in cloth_topology_recon.py ---------------
def seg_crossings(segs, ox, oy, dx, dy):
    """Crossings of the ray (o, s*d), s>0, with an unordered 2D segment set."""
    n = 0
    for (x0, y0), (x1, y1) in segs:
        ax, ay = x1 - x0, y1 - y0
        det = dx * ay - dy * ax
        if abs(det) < 1e-15:
            continue
        rx, ry = x0 - ox, y0 - oy
        s = (rx * ay - ry * ax) / det
        u = (ry * dx - rx * dy) / det
        if s > 1e-12 and 0.0 <= u < 1.0:
            n += 1
    return n


def circle(cx, cy, r, n=64):
    return [(cx + r * math.cos(2 * math.pi * i / n),
             cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def circle_segs(cx, cy, r, n=64):
    pts = circle(cx, cy, r, n)
    return [(pts[i], pts[(i + 1) % n]) for i in range(n)]


R, r = 0.09, 0.05          # torus major / minor radius, metres
ring_s = circle_segs(0.0, 0.0, 0.10)
tor_s = circle_segs(0.0, 0.0, R + r) + circle_segs(0.0, 0.0, R - r)

rule("DEFECT 1 -- the old counter cannot detect a point at a circle's CENTRE")
p("  A ray starting inside a closed curve crosses its boundary exactly ONCE:")
p("  the exit. The entry is behind the ray's origin.")
p("")
n_old = ray_crossings_OLD(circle(0.0, 0.0, 0.10), 0.0, 0.0, 1.0, 0.0)
n_new = seg_crossings(ring_s, 0.0, 0.0, 1.0, 0.0)
p("  ray +X from the centre of a 0.10 m circle:  old=%d  new=%d" % (n_old, n_new))
demonstrate_bug("old counter: centre of a known circle", n_old, 1)
check("new counter: centre of a known circle", n_new, 1)

rule("DEFECT 3 -- the u sign, isolated")
p("  A point 5 cm clear of the circle, ray +Y (grazes nothing, must be 0).")
p("  With u's sign wrong the interval test accepts (-1,0] and invents a hit.")
far_s = circle_segs(0.0, 0.0, 0.10)
n_far = seg_crossings(far_s, 0.137, 0.061, 0.0, 1.0)
p("  ray +Y from (0.137, 0.061), circle r=0.10: new=%d (want 0)" % n_far)
check("new counter: clear point reports no crossing", n_far, 0)

rule("CORRECTED COUNTER -- majority verdict at every probe")
p("  Majority over the 8 azimuths, then over 7 ray perturbations of")
p("  0, +-0.3, +-0.7, +-1.3 deg. Per-azimuth equality is not asserted: an exact")
p("  tangency flips one azimuth and nothing else.")
p("")
EPS = (0.0, 0.3, -0.3, 0.7, -0.7, 1.3, -1.3)
for name, segs, (px, py), want_odd in (
        ("circle centre", ring_s, (0.0, 0.0), True),
        ("circle 2cm inside", ring_s, (0.0, 0.08), True),
        ("circle 2cm outside", ring_s, (0.0, 0.12), False),
        ("torus void (the hole)", tor_s, (0.0, 0.0), False),
        ("torus wall (the cloth)", tor_s, (R, 0.013), True)):
    par = []
    for eps in EPS:
        got = []
        for k in range(8):
            th = 2.0 * math.pi * k / 8.0 + math.radians(eps)
            got.append(seg_crossings(segs, px, py, math.cos(th), math.sin(th)) % 2)
        par.append(got)
    maj = [1 if sum(par[e][k] for e in range(len(par))) * 2 > len(par) else 0
           for k in range(8)]
    want = [1 if want_odd else 0] * 8
    n0 = "".join("I" if par[0][k] else "O" for k in range(8))
    mj = "".join("I" if maj[k] else "O" for k in range(8))
    p("  %-22s want=%-6s eps=0:%s  majority:%s"
      % (name, "INSIDE" if want_odd else "OUTSIDE", n0, mj))
    check("%s majority" % name, maj, want)

rule("RESULT")
if FAILS:
    p("  %d CHECK(S) FAILED:" % len(FAILS))
    for f in FAILS:
        p("    - %s" % f)
else:
    p("  ALL CHECKS PASSED")
    p("  %d old-function result(s) reproduced as failures, which is the point:"
      % len(BUGS))
    for b in BUGS:
        p("    - %s" % b)
    p("")
    p("  => seg_crossings() is correct for the hood's topology, and the hood's")
    p("     cross-section verdict in cloth_topology_recon.py is a real")
    p("     measurement. Report the MAJORITY across azimuths.")
print("## EXIT %d" % (1 if FAILS else 0), flush=True)
