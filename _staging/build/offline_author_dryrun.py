# offline_author_dryrun.py -- exercise eyes_flicker_author_e5.py's node IDENTIFICATION offline.
#
# WHY THIS EXISTS.  eyes_flicker_author_e5.py writes to a shipped asset.  A mis-identified node
# there does not raise, it corrupts GN_Face -- and GN_Face is the material on the antagonist's face.
# The identification logic is pure (walk the graph, match by structure and by the authored constant
# values), so it can be exercised against a SYNTHETIC graph shaped like the measured one, with no
# editor and no asset at risk.  The synthetic graph reproduces the real chain exactly as the probe
# read it off disk:
#
#   Time -> Multiply(const_b=1.382, B=Time) -> Sine -> Multiply(const_b=0.2, B=Sine)
#        -> Add(const_b=1.0, B=breath)
#   Time -> Multiply(const_b=45.87, B=Time) -> Sine -> Multiply(const_b=0.03, B=Sine)
#   Add(A=breathAdd, B=micro) -> Clamp
#   Emissive = Multiply( Multiply(A=Texture, B=EyeEmissive), B=Clamp )
#
# and it asserts the script picks the 0.2 node as the breath amplitude -- NOT the 0.03, and NOT the
# 1.382 frequency node.  Those three are the only Multiply constants in range that could be confused.

import math
import types

SRC = r"E:\GNight\_staging\build\eyes_flicker_author_e5.py"


def load_helpers():
    src = open(SRC, encoding="utf-8").read()
    head = src[:src.index("import json")]
    body = src[src.index("def num("):src.index("# --- 0. read the BEFORE state")]
    m = types.ModuleType("author_helpers")
    exec(compile(head + body, SRC, "exec"), m.__dict__)
    return m


class N:
    def __init__(self, cls, props):
        self._c, self._p = cls, dict(props)

    def get_editor_property(self, n):
        if n in self._p:
            return self._p[n]
        raise RuntimeError("no property %s on %s" % (n, self._c))


def F(cls, **props):
    """A node AS THE REAL SCRIPT SEES IT.  walk() returns plain dicts and collect/find_all only
    ever read n["class"] and n.get(...), so the fixture must be dicts too -- handing them objects
    is a fixture bug that would not reproduce the real code path."""
    d = {"class": cls}
    d.update(props)
    return d


def build(m, breath_amp=0.2, micro_amp=0.03, breath_w=1.382, eye=8.0):
    """Nested one step at a time, because a literal nested tuple of this shape is unreadable and
    one missing bracket costs a syntax error instead of a wrong answer."""
    t1 = F("MaterialExpressionTime")
    f1 = F("MaterialExpressionMultiply", const_b=breath_w, const_a=0.0)
    s1 = F("MaterialExpressionSine")
    a1 = F("MaterialExpressionMultiply", const_b=breath_amp, const_a=0.0)
    ad1 = F("MaterialExpressionAdd", const_b=1.0, const_a=0.0)
    t2 = F("MaterialExpressionTime")
    f2 = F("MaterialExpressionMultiply", const_b=45.87, const_a=0.0)
    s2 = F("MaterialExpressionSine")
    a2 = F("MaterialExpressionMultiply", const_b=micro_amp, const_a=0.0)
    ad2 = F("MaterialExpressionAdd", const_b=0.0, const_a=0.0)
    cl = F("MaterialExpressionClamp")
    tex = F("MaterialExpressionTextureSample")
    eyn = F("MaterialExpressionScalarParameter", parameter_name="EyeEmissive", default_value=eye)
    inner = F("MaterialExpressionMultiply", const_b=1.0, const_a=1.0)
    root = F("MaterialExpressionMultiply", const_b=1.0, const_a=1.0)

    breath_branch = (ad1, [(a1, [(s1, [(f1, [(t1, [])])])])])
    micro_branch = (a2, [(s2, [(f2, [(t2, [])])])])
    clamp_branch = (cl, [(ad2, [breath_branch]), micro_branch])
    emissive_branch = (inner, [(tex, []), (eyn, [])])
    return (root, [emissive_branch, clamp_branch])


def select(m, rf, rk):
    """The EXACT selection the authoring script performs, against the SAME pair-taking predicate
    contract the script now uses."""
    is_time = m.is_cls("MaterialExpressionTime")
    freq = [(f, k) for f, k in
            m.find_all(rf, rk, m.is_cls("MaterialExpressionMultiply"))
            if m.find_all(f, k, is_time)]
    breath_mul = micro_mul = None
    for f, k in freq:
        w = m.num(f.get("const_b"))
        if w is None:
            continue
        if abs(w - 1.382) < 0.01:
            breath_mul = f
        elif w > 10.0:
            micro_mul = f
    amp = m.find_all(rf, rk,
                     lambda p: p[0]["class"] == "MaterialExpressionMultiply"
                     and m.is_fed_by("MaterialExpressionSine")(p))
    breath_amp = micro_amp = None
    for f, k in amp:
        cb = m.num(f.get("const_b"))
        if cb is None or cb >= 1.0:
            continue
        sub = m.find_all(f, k, m.is_cls("MaterialExpressionMultiply"))
        has_breath_w = any(abs(m.num(g.get("const_b"), -1.0) - 1.382) < 0.01 for g, _ in sub)
        if has_breath_w and breath_amp is None:
            breath_amp = f
        elif abs(cb - 0.03) < 1e-6 and micro_amp is None:
            micro_amp = f
    return breath_mul, micro_mul, breath_amp, micro_amp, amp


m = load_helpers()
results = {}

print("=" * 78)
print("CASE 1 -- the graph exactly as the probe read it off disk")
print("=" * 78)
tree = build(m)
flat = []
m.collect(tree[0], tree[1], flat)
print("  flat nodes: %d   classes: %s" % (len(flat), sorted(set(n["class"] for n in flat))))
bm, mm, ba, ma, amp = select(m, tree[0], tree[1])
print("  frequency multiplies: breath=%s micro=%s" % (bm.get("const_b"), mm.get("const_b")))
print("  amp multiplies seen : %s" % [f.get("const_b") for f, _ in amp])
print("  SELECTED breath amp = %s   micro amp = %s" % (ba.get("const_b"), ma.get("const_b")))
ok1 = (m.num(bm.get("const_b")) == 1.382 and m.num(mm.get("const_b")) == 45.87
       and m.num(ba.get("const_b")) == 0.2 and m.num(ma.get("const_b")) == 0.03)
print("  EXPECT breath amp 0.2 and micro amp 0.03  ==> %s" % ("PASS" if ok1 else "FAIL"))
results["case1"] = ok1

print()
print("=" * 78)
print("CASE 2 -- someone already set the breath amplitude to 0.42 (the target)")
print("  the script's assertion 'expected the authored 0.2' must REFUSE, not silently accept")
print("=" * 78)
tree2 = build(m, breath_amp=0.42)
bm2, mm2, ba2, ma2, _ = select(m, tree2[0], tree2[1])
got = m.num(ba2.get("const_b"))
refuses = abs(got - 0.2) > 1e-6
print("  selected breath amp = %s -> the pre-write assertion trips: %s" % (got, refuses))
results["case2"] = refuses

print()
print("=" * 78)
print("CASE 3 -- someone changed the breath frequency away from the authored 1.382")
print("  2.0 rad/s is neither the authored 1.382 nor the micro's >10, so the script cannot")
print("  identify a breath frequency Multiply at all and must REFUSE rather than rewrite the")
print("  period silently.  Refusal is the correct outcome, not a failure to find.")
print("=" * 78)
tree3 = build(m, breath_w=2.0)
bm3, _, ba3, _, _ = select(m, tree3[0], tree3[1])
refuses = bm3 is None
print("  breath frequency Multiply identified = %s -> the script refuses: %s"
      % (("None" if bm3 is None else bm3.get("const_b")), refuses))
print("  ==> %s" % ("PASS" if refuses else "FAIL"))
results["case3"] = refuses

print()
print("=" * 78)
print("CASE 3b -- a NEAR-MISS frequency (1.40) must also refuse, not round to the authored value")
print("=" * 78)
tree3b = build(m, breath_w=1.40)
bm3b, _, _, _, _ = select(m, tree3b[0], tree3b[1])
refuses_b = bm3b is None
print("  breath frequency Multiply identified = %s -> refuses: %s"
      % (("None" if bm3b is None else bm3b.get("const_b")), refuses_b))
print("  ==> %s" % ("PASS" if refuses_b else "FAIL"))
results["case3b"] = refuses_b

print()
print("=" * 78)
print("CASE 4 -- the arithmetic the authored numbers imply")
print("=" * 78)
lo = 1.0 - (0.42 + 0.03)
hi = 1.0 + (0.42 + 0.03)
clo, chi = max(0.55, lo), min(1.45, hi)
per = 2 * math.pi / 1.382
print("  multiplier unclamped : [%.4f, %.4f]" % (lo, hi))
print("  multiplier clamped   : [%.4f, %.4f]" % (clo, chi))
print("  emissive at base 4.0 : [%.4f, %.4f]" % (4.0 * clo, 4.0 * chi))
print("  breath period        : %.4f s  (%.4f Hz)" % (per, 1.0 / per))
ok4 = abs(clo - 0.55) < 1e-9 and abs(chi - 1.45) < 1e-9 and abs(4.0 * clo - 2.2) < 1e-9
print("  the clamped window is EXACTLY [0.55,1.45] and emissive [2.20,5.80] -- the pair the")
print("  breath-pair probe measured at candidate (4.00, 0.45), which read c1 = 0.2948")
print("  ==> %s" % ("PASS" if ok4 else "FAIL"))
results["case4"] = ok4

print()
print("SUMMARY")
for k in sorted(results):
    print("   %-8s %s" % (k, "PASS" if results[k] else "FAIL"))
raise SystemExit(0 if all(results.values()) else 1)