# offline_probe_selftest.py -- exercise eyes_graph_probe.py's evaluator with NO editor.
#
# WHY: a crash inside the editor costs four minutes and a relaunch.  This builds SYNTHETIC graphs
# whose answers are known by hand and asserts the probe reports them.  A probe that cannot tell a
# breathing chain from a dead one is not an instrument.
#
# IT FOUND A REAL BUG.  Case 1 originally hung the frequency constant on the Multiply's pin A with
# the Time node on pin B -- which is how §E2 specifies it -- and the probe reported the clamp as
# static-free but wrong, because the evaluator assumed "first connected child == pin A".  With
# only pin B wired, get_inputs_for_material_expression returns one entry and it is pin B.  The
# evaluator now resolves pins BY NAME and, where it cannot, returns an envelope instead of a guess.
import itertools
import json
import math
import os
import sys
import types

SRC = r"E:\GNight\_staging\build\eyes_graph_probe.py"
RESULT_PATH = r"E:\GNight\_staging\build\eyes_graph_probe_result.json"
TMP_OUT = r"C:\Users\Ignat\AppData\Local\Temp\opencode\eyes_probe_selftest.json"


# ------------------------------------------------------------------ a tiny fake unreal + graph
def make_node_class(cls_name):
    """type(node).__name__ must equal the UE class name -- the probe reads the class that way."""
    def _init(self, _kw=None, _n=cls_name):
        object.__setattr__(self, "_kw", _kw or {})
        object.__setattr__(self, "_n", _n)
    return type(cls_name, (object,), {
        "__init__": _init,
        "get_class": lambda self: type("C", (), {"get_name": staticmethod(lambda: self._n)})(),
        "get_name": lambda self: self._n,
        "get_editor_property": lambda self, n: (
            self._kw[n] if n in self._kw else (_ for _ in ()).throw(KeyError(n))),
    })


def Node(cls_name, **kw):
    return make_node_class(cls_name)(kw)


class FakeMEL:
    """MaterialEditingLibrary stand-in.

    `naming` selects which regime we are testing:
      "exact"   -- get_input_node_output_name_for_material_expression works (the hoped-for case)
      "broken"  -- it raises, so the probe must fall back to the envelope path
    """

    def __init__(self, roots, exprs, naming="exact"):
        self.roots = roots
        self.exprs = exprs
        self.naming = naming

    def get_material_expressions(self, mat):
        return list(self.exprs)

    def get_material_expression_input_names(self, node):
        return list(node._kw.get("_pins", []))

    def get_inputs_for_material_expression(self, mat, node):
        return list(node._kw.get("_children", []))

    def get_input_node_output_name_for_material_expression(self, node, child, *a):
        if self.naming == "broken":
            raise RuntimeError("output name unavailable in this build")
        for i, c in enumerate(node._kw.get("_children", [])):
            if c is child:
                return node._kw["_childpins"][i]
        raise RuntimeError("child not found")

    def get_material_property_input_node(self, mat, prop):
        return self.roots.get(str(prop))

    def get_scalar_parameter_names(self, mat):
        return list(mat._kw.get("_scalars", []))

    def get_material_default_scalar_parameter_value(self, mat, name):
        return float(mat._kw["_defaults"][name])

    def get_material_used_textures(self, mat):
        return []


class FakeMaterialProperty:
    MP_EMISSIVE_COLOR = "MP_EMISSIVE_COLOR"
    MP_BASE_COLOR = "MP_BASE_COLOR"
    MP_ROUGHNESS = "MP_ROUGHNESS"


def build_graph(freq_a=1.382, amp=0.2, micro_freq=45.87, micro_amp=0.03,
                clamp_min=0.8, clamp_max=1.2, base=1.0, lay_out=True):
    """E2's chain, EXACTLY as aaa_detail_execution_plan.md:275-283 specifies it:

      [Time] -> [Multiply ConstA=freq_a, B=Time] -> [Sin] -> [Multiply ConstA=amp, B=Sin]
             -> [Add ConstA=1.0, B=breath]
      [Time] -> [Multiply ConstA=micro_freq, B=Time] -> [Sin] -> [Multiply ConstA=micro_amp, B=Sin]
      [Add A=breath, B=micro] -> [Clamp Input=add, ConstMin=0.8, ConstMax=1.2]   = Flicker
      Emissive = Multiply( Multiply(A=Texture, B=EyeEmissive), B=Flicker )

    `freq_a` is the breath frequency in rad/s.  E2 authored 1.382 ( = 6.283 x 0.22 ).

    `lay_out` gives every node an editor X consistent with where the material editor draws its
    wires -- left-hand pins take a wire from the left, right-hand pins from the right.  That is
    what the probe's xy_heuristic tier reads, so the synthetic graph has to carry it to be a fair
    test of that tier.
    """
    nodes = {}

    def N(cls, x=None, **kw):
        n = Node(cls, **kw)
        if lay_out:
            n._kw["material_expression_editor_x"] = x
            n._kw["material_expression_editor_y"] = 0
        nodes[id(n)] = n
        return n

    time1 = N("MaterialExpressionTime", 0, period=1.0, override_period=0.0, ignore_pause=1.0,
              _pins=[], _children=[])
    m1 = N("MaterialExpressionMultiply", 200, const_a=freq_a, const_b=1.0,
           _pins=["A", "B"], _children=[time1], _childpins=["B"])
    s1 = N("MaterialExpressionSine", 400, _pins=["Input"], _children=[m1], _childpins=["Input"])
    a1 = N("MaterialExpressionMultiply", 600, const_a=amp, const_b=1.0,
           _pins=["A", "B"], _children=[s1], _childpins=["B"])
    base_add = N("MaterialExpressionAdd", 800, const_a=base, const_b=0.0,
                 _pins=["A", "B"], _children=[a1], _childpins=["B"])

    time2 = N("MaterialExpressionTime", 0, period=1.0, override_period=0.0, ignore_pause=1.0,
              _pins=[], _children=[])
    m2 = N("MaterialExpressionMultiply", 200, const_a=micro_freq, const_b=1.0,
           _pins=["A", "B"], _children=[time2], _childpins=["B"])
    s2 = N("MaterialExpressionSine", 400, _pins=["Input"], _children=[m2], _childpins=["Input"])
    a2 = N("MaterialExpressionMultiply", 600, const_a=micro_amp, const_b=1.0,
           _pins=["A", "B"], _children=[s2], _childpins=["B"])

    add = N("MaterialExpressionAdd", 1000, const_a=0.0, const_b=0.0,
            _pins=["A", "B"], _children=[base_add, a2], _childpins=["A", "B"])
    clamp = N("MaterialExpressionClamp", 1200, const_min=clamp_min, const_max=clamp_max,
              _pins=["Min", "Max", "Input"], _children=[add], _childpins=["Input"])

    tex = N("MaterialExpressionTextureSample", 0,
            texture="/Game/GN_Character/antag_eye_mask_4k",
            _pins=["Coordinates"], _children=[])
    eye = N("MaterialExpressionScalarParameter", 0, parameter_name="EyeEmissive",
            default_value=8.0, _pins=[], _children=[])
    inner = N("MaterialExpressionMultiply", 400, const_a=1.0, const_b=1.0,
              _pins=["A", "B"], _children=[tex, eye], _childpins=["A", "B"])
    root = N("MaterialExpressionMultiply", 1400, const_a=1.0, const_b=1.0,
             _pins=["A", "B"], _children=[inner, clamp], _childpins=["A", "B"])

    exprs = [time1, m1, s1, a1, base_add, time2, m2, s2, a2, add, clamp, tex, eye, inner, root]
    return {"MP_EMISSIVE_COLOR": root}, exprs


def run_probe(naming="exact", pin_api=True, **gkw):
    fake = types.ModuleType("unreal")
    fake.MaterialProperty = FakeMaterialProperty
    roots, exprs = build_graph(**gkw)
    fake.MaterialEditingLibrary = FakeMEL(roots, exprs, naming=naming)
    fake.log = lambda m: None
    fake.log_error = lambda m: None
    fake.load_asset = lambda p: Node("Material", _scalars=["EyeEmissive"],
                                     _defaults={"EyeEmissive": 8.0})
    fake.AssetRegistryHelpers = types.SimpleNamespace(get_asset_registry=lambda: None)
    fake.EditorAssetLibrary = types.SimpleNamespace(load_asset=lambda p: None)
    fake.SkeletalMeshComponent = type("S", (), {})
    fake.SkeletalMesh = type("M", (), {})
    sys.modules["unreal"] = fake

    src = open(SRC, encoding="utf-8").read().replace(RESULT_PATH, TMP_OUT)
    src = src.replace(r"E:\GNight\_staging\build\eyes_graph_probe_checkpoint.json",
                      r"C:\Users\Ignat\AppData\Local\Temp\opencode\eyes_probe_ckpt.json")
    src = src.replace("TRY_PIN_NAME_API = False",
                      "TRY_PIN_NAME_API = %s" % ("True" if pin_api else "False"))
    mod = types.ModuleType("selftest_probe_mod")
    mod.__dict__["__file__"] = SRC
    exec(compile(src, SRC, "exec"), mod.__dict__)
    with open(TMP_OUT, encoding="utf-8") as fh:
        return json.load(fh)


def show(tag, r):
    c = r["eval"]["clamps"][0]
    print("   clamp const_min=%s const_max=%s  tier_used=%s" % (c["const_min"], c["const_max"], c.get("pin_tier_used")))
    print("   n_candidates_per_t = %s" % c["n_candidates_per_t"])
    print("   t=0.0000 -> %s" % (c["curve_first_9"][0],))
    print("   ENVELOPE over 2 cycles = %s   n_distinct=%d"
          % (c["envelope"], c["n_distinct"]))
    print("   spread/mean=%s   TIME_DRIVEN=%s   %s"
          % (("%.6f" % c["spread_over_mean"]) if c.get("spread_over_mean") is not None else "n/a",
             c.get("is_time_driven"), c.get("verdict")))
    print("   ROOT f(0)=%s  f(T/4)=%s  TIME_DRIVEN=%s"
          % (r["eval"]["root_at_t0"], r["eval"]["root_at_quarter_period"],
             r["eval"]["root_is_time_driven"]))
    return c


results = {}

print("=" * 78)
print("CASE 1 -- HEALTHY, E2 as written: freq 1.382 rad/s, amp 0.2, clamp 0.8..1.2")
print("  hand answer: clamp rides between 0.8 and 1.2 (base 1.0 +-0.2 +-0.03, hard-clamped)")
print("=" * 78)
r = run_probe()
assert r["done"] and not r["failures"], r["failures"]
c = show("c1", r)
ok1 = (abs(c["envelope"][0] - 0.8) < 1e-6 and abs(c["envelope"][1] - 1.2) < 1e-6
       and c["is_time_driven"] is True and r["eval"]["root_is_time_driven"] is True)
# hand-check one instant: t=0 -> breath = 1.0 + sin(0)*0.2 = 1.0 ; micro = sin(0)*0.03 = 0.0
# -> add = 1.0 -> clamp(1.0, 0.8, 1.2) = 1.0
hand_t0 = 1.0
ok1 = ok1 and abs(c["curve_first_9"][0][0] - hand_t0) < 1e-9
print("   hand check: clamp(1.0, 0.8, 1.2) at t=0 = %.6f (expect %.6f)  ==> %s"
      % (c["curve_first_9"][0][0], hand_t0, "PASS" if abs(c["curve_first_9"][0][0] - hand_t0) < 1e-9 else "FAIL"))
# half period t=2.275 -> sin(1.382*2.275)=sin(3.1441)~=0.0 -> breath ~1.0 again (1.382*2.275=pi*1.0007)
print("   EXPECT envelope 0.8..1.2, time driven, f(0)=1.0  ==> %s" % ("PASS" if ok1 else "FAIL"))
results["case1"] = ok1

print()
print("=" * 78)
print("CASE 2 -- BREATH FROZEN: breath frequency constant zeroed to 0")
print("  hand answer: sin(0*t) = 0, so E2's '[Add 1.0]' base survives and the breath term is")
print("               frozen at 0.  add = 1.0 +- micro(0.03) -> clamp is never reached, so the")
print("               output rides [0.97, 1.03]  -> spread/mean = 0.06/1.0 = 0.06")
print("  THIS IS THE DEAD-LED CASE.  A zeroed frequency does not flatten the output to a single")
print("  value; it leaves the +-0.03 micro wiggle, which is 20x below E4's 0.15 floor.")
print("=" * 78)
r2 = run_probe(freq_a=0.0)
c2 = show("c2", r2)
hand2 = (1.0 - 0.03, 1.0 + 0.03)
ok2 = (abs(c2["envelope"][0] - hand2[0]) < 1e-4 and abs(c2["envelope"][1] - hand2[1]) < 1e-4
       and c2["spread_over_mean"] < 0.10)
print("   hand envelope = [%.4f, %.4f]  measured = %s  spread/mean=%.4f (< 0.10)"
      % (hand2[0], hand2[1], c2["envelope"], c2["spread_over_mean"]))
print("   EXPECT a ~0.06 breath: far below E4's 0.15 floor  ==> %s" % ("PASS" if ok2 else "FAIL"))
results["case2"] = ok2

print()
print("=" * 78)
print("CASE 3 -- CLAMP PINNED: const_min == const_max == 1.0 (a plausible authoring slip)")
print("  hand answer: output is exactly 1.0 forever")
print("=" * 78)
r3 = run_probe(clamp_min=1.0, clamp_max=1.0)
c3 = show("c3", r3)
ok3 = (c3["envelope"] == [1.0, 1.0] and c3["is_time_driven"] is False)
print("   EXPECT a single value 1.0, NOT time driven  ==> %s" % ("PASS" if ok3 else "FAIL"))
results["case3"] = ok3

print()
print("=" * 78)
print("CASE 4 -- PIN-NAME API OFF, editor X/Y present: the xy_heuristic tier")
print("  This is the configuration the REAL run uses: the naming API native-crashes on this")
print("  build, so the probe falls back to the declared pin order plus the editor layout.  The")
print("  test that matters is that this tier returns the SINGLE CORRECT reading, not an")
print("  envelope -- a tier that silently guessed would be worse than no tier at all.")
print("=" * 78)
r4 = run_probe(naming="broken", pin_api=False)
c4 = show("c4", r4)
ok4 = (c4.get("pin_tier_used") == "xy_heuristic"
       and abs(c4["envelope"][0] - 0.8) < 1e-6 and abs(c4["envelope"][1] - 1.2) < 1e-6)
print("   EXPECT xy_heuristic and the exact single reading [0.8, 1.2]  ==> %s"
      % ("PASS" if ok4 else "FAIL"))
results["case4"] = ok4

print()
print("=" * 78)
print("CASE 4b -- PIN-NAME API OFF and NO editor X/Y: the envelope path")
print("  With nothing to disambiguate, the probe cannot pick a wiring, so it enumerates all of")
print("  them.  The CORRECT property to test is therefore NOT 'the envelope equals the truth'")
print("  but 'the envelope CONTAINS the truth' -- a guaranteed over-approximation, never a")
print("  silent guess.  Asserting equality here would assert the bug this path exists to avoid.")
print("=" * 78)
r4b = run_probe(naming="broken", pin_api=False, lay_out=False)
c4b = show("c4b", r4b)
ok4b = (c4b.get("pin_tier_used") == "envelope"
        and c4b["envelope"][0] <= 0.8 + 1e-9 and c4b["envelope"][1] >= 1.2 - 1e-9)
print("   truth is [0.8, 1.2]; envelope %s must BRACKET it" % (c4b["envelope"],))
print("   EXPECT the envelope tier and a bracketing envelope  ==> %s" % ("PASS" if ok4b else "FAIL"))
results["case4b"] = ok4b

print()
print("=" * 78)
print("CASE 5 -- MODERATE BREATH: amp 0.15, base 1.0, clamp 0.8..1.2")
print("  hand answer: 1.0 +-0.15 +-0.03 -> [0.82, 1.18] inside the clamp, so it never clamps")
print("              spread/mean = 0.36/1.0 = 0.36")
print("=" * 78)
r5 = run_probe(amp=0.15)
c5 = show("c5", r5)
hand = (1.0 - 0.15 - 0.03, 1.0 + 0.15 + 0.03)
ok5 = (abs(c5["envelope"][0] - hand[0]) < 1e-3 and abs(c5["envelope"][1] - hand[1]) < 1e-3)
print("   hand envelope = [%.4f, %.4f]  measured = %s" % (hand[0], hand[1], c5["envelope"]))
print("   tolerance 1e-3, not 1e-6: the envelope is a 1024-step NUMERICAL sweep, and the 45.87")
print("   rad/s micro term reaches its extremes only between samples, so the sweep sits ~5e-5")
print("   inside the analytic bound.  The residual is sweep resolution, not a graph difference.")
print("   ==> %s" % ("PASS" if ok5 else "FAIL"))
results["case5"] = ok5

print()
print("=" * 78)
print("CASE 6 -- THE ROOT MUST CARRY THE BREATH: texture is a PASSTHROUGH of 1.0")
print("  Emissive root = Multiply( Multiply(Texture, EyeEmissive=8), Flicker ).")
print("  At t=0 the flicker is 1.0, so the root must read exactly 8.0.  At t=T/4 the breath is")
print("  at its crest (1.2), so the root must be HIGHER there -- which is why the drive test")
print("  compares t=0 with T/4 and never with T/2, where a breath sits on its own mean.")
print("  This case exists because the evaluator's texture neutral was once written as 0.0, which")
print("  silently zeroed the WHOLE emissive while the clamp still read correctly beside it.")
print("=" * 78)
r6 = run_probe()
hand_root0 = 8.0 * 1.0
got0 = r6["eval"]["root_at_t0"][0]
got_hp = r6["eval"]["root_at_quarter_period"][0]
ok6 = (abs(got0 - hand_root0) < 1e-6 and r6["eval"]["root_is_time_driven"] is True
       and got_hp > got0 + 1.0)
print("   f(0.0000) = %.6f  (expect %.4f = 8.0 x 1.0)" % (got0, hand_root0))
print("   f(T/4)     = %.6f  (the crest: breath = 1.0 + 0.2 = 1.2, so this must EXCEED f(0))" % got_hp)
print("   EXPECT root = 8.0 at t=0 and TIME_DRIVEN True  ==> %s" % ("PASS" if ok6 else "FAIL"))
results["case6"] = ok6

print()
print("SELFTEST SUMMARY")
for k in sorted(results):
    print("   %-8s %s" % (k, "PASS" if results[k] else "FAIL"))
sys.exit(0 if all(results.values()) else 1)