# physics_apply_ue_v2_control.py -- CONTROL for physics_apply_ue_v2.py.
#
# usage:  python physics_apply_ue_v2_control.py
#
# WHY THIS EXISTS
#   physics_apply_ue_v2.py can only run inside the Unreal editor, and this wave
#   does not own the editor. So its logic is untested until some future window
#   opens one -- which is exactly the situation this repo has been bitten by
#   twice (Research/cloth_physics_plan_2026-09-28.md section 1.4: a broken
#   measurement that looked like a strong one; and a PowerShell batch edit that
#   destroyed two test files).
#
#   This file installs a FAKE `unreal` module and drives the applier end to end
#   without an editor. It is a control, not a mock of the engine: it
#   deliberately models the two engine behaviours the applier's correctness
#   actually depends on, taken from the source lines cited in the applier's
#   header, and it gets those deliberately WRONG in a negative case to prove
#   the applier notices.
#
#   It shares no code with physics_table_verify.py and none with the applier
#   beyond importing it.
#
# THE TWO ENGINE BEHAVIOURS MODELLED
#   M1  the weld rule.  PhysicsAssetUtils.cpp:325-353 -- walk bones leaves-up,
#       a bone whose CalcBoneInfoLength (the AABB DIAGONAL of its dominant-
#       weight MESH vertices, :160-177) is under MinBoneSize=20 (:46 of the
#       header) is welded into its parent, and gets no body of its own.
#       ShouldMakeBone (:379-398) only makes one when merged > 20.
#   M2  the disable-table asymmetry.  CreateFromSkeletalMeshInternal empties
#       CollisionDisableTable on entry (:310); CreateNewBodyAtIndexInternal
#       refills it ONLY for bodies it creates (:124-130). So regenerating over
#       a complete asset leaves it empty. That is defect D3.

import importlib.util
import io
import json
import math
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
APPLIER = os.path.join(HERE, "physics_apply_ue_v2.py")
PARAMS = os.path.join(HERE, "out", "physics_apply_params.json")

MIN_BONE_SIZE = 20.0
RES = []


def check(cid, name, ok, detail=""):
    RES.append((cid, name, bool(ok)))
    print("  [%s] %-5s %s" % ("PASS" if ok else "FAIL", cid, name))
    for ln in str(detail).split("\n"):
        if ln.strip():
            print("         %s" % ln)
    return ok


# --------------------------------------------------------------------------
# Synthetic skeleton for the fake generator.
# box_cm is the AABB DIAGONAL the generator measures for that bone. Chosen to
# straddle MinBoneSize so the weld branch is exercised in both directions,
# and so the offline bone-length prediction in physics_table_24.json is shown
# to be wrong: `hand_L` has a 12.06 cm bone (short) and a 14 cm box (welds),
# while `foot_L` has an 18.38 cm bone and a 21 cm box (survives) -- the same
# order the table predicted, for the wrong reason. `spine_03` is the case that
# breaks the prediction outright: 14.04 cm bone, 31 cm box, survives.
# --------------------------------------------------------------------------
SKELETON = [
    # name,        parent,       box_cm,  has_vertices
    ("root",        None,          9.0,  False),   # degenerate -> no body
    ("pelvis",      "root",       24.0,  True),    # > 20, and forced root
    ("spine_01",    "pelvis",     28.0,  True),
    ("spine_02",    "spine_01",   28.0,  True),
    ("spine_03",    "spine_02",   31.0,  True),    # short BONE, big BOX
    ("neck",        "spine_03",   19.0,  True),    # borderline -> welds
    ("head",        "neck",       31.0,  True),
    ("jaw",         "head",       15.0,  True),    # welds into head
    ("clavicle_L",  "spine_03",   22.0,  True),
    ("upperarm_L",  "clavicle_L", 34.0,  True),
    ("forearm_L",   "upperarm_L", 31.0,  True),
    ("hand_L",      "forearm_L",  14.0,  True),    # welds into forearm
    ("fingers_L",   "hand_L",      9.0,  True),    # welds into hand
    ("thigh_L",     "pelvis",     45.0,  True),
    ("shin_L",      "thigh_L",    46.0,  True),
    ("foot_L",      "shin_L",     21.0,  True),    # borderline -> survives
    ("thigh_R",     "pelvis",     45.0,  True),
    ("shin_R",      "thigh_R",    46.0,  True),
    ("foot_R",      "shin_R",     21.0,  True),
    ("clavicle_R",  "spine_03",   22.0,  True),
    ("upperarm_R",  "clavicle_R", 34.0,  True),
    ("forearm_R",   "upperarm_R", 31.0,  True),
    ("hand_R",      "forearm_R",  14.0,  True),
    ("fingers_R",   "hand_R",      9.0,  True),
]


class FakeSphyl(object):
    def __init__(self, name, radius=1.0, length=1.0, rot=(0.0, 0.0, 0.0)):
        self.name = name
        self.radius = radius
        self.length = length
        # The generator's PCA rotation is NOT identity. If the applier dropped
        # it, H1 fails below.
        self.rotation = rot
        self.center = [0.0, 0.0, 0.0]
        self.contribute_to_mass = True
        self.collision_enabled = "QueryAndPhysics"

    def set_editor_property(self, k, v):
        setattr(self, k, v)

    def get_editor_property(self, k):
        return getattr(self, k)


class FakeAgg(object):
    def __init__(self, sphyls):
        self.sphyl_elems = list(sphyls)
        self.box_elems = []
        self.convex_elm = []
        self.tapered_capsule_elems = []
        self.sphere_elems = []
        self.levelset_els = []
        self.lod_sphere_mesh_cooked_data = []

    def empty_elements(self):
        self.sphyl_elems = []
        self.box_elems = []


class FakeBodyInstance(object):
    def __init__(self):
        self.collision_enabled = "QueryAndPhysics"

    def set_editor_property(self, k, v):
        setattr(self, k, v)


class FakeBodySetup(object):
    def __init__(self, bone):
        self.bone_name = bone
        self.agg_geom = FakeAgg([FakeSphyl(bone, 3.0, 10.0,
                                           rot=(0.0, 0.0, 17.5))])
        self.default_instance = FakeBodyInstance()
        self.collision_trace_flag = "UseDefault"

    def set_editor_property(self, k, v):
        setattr(self, k, v)


class FakePhys(object):
    def __init__(self):
        self.skeletal_body_setups = []
        self.collision_disable_table = {}

    def add(self, bs):
        # PhysicsAssetUtils.cpp:124-130 -- only NEWLY created bodies get their
        # pairs added to the disable table.
        for i in range(len(self.skeletal_body_setups)):
            self.collision_disable_table[(i, len(self.skeletal_body_setups))] = True
        self.skeletal_body_setups.append(bs)


class Engine(object):
    """The whole fake editor, as module-level state we can inspect."""

    def __init__(self):
        self.assets = {}
        self.saved = []
        self.deleted = []
        self.log = []


def generate(phys, skeleton=SKELETON):
    """Replicate CreateFromSkeletalMeshInternal's body-selection rule.

    PhysicsAssetUtils.cpp:325-353, transcribed:

        for (BoneIdx = NumBones-1; BoneIdx >= 0; --BoneIdx)     // leaves up
        {   MyMergedSize = MergedSizes[BoneIdx] += CalcBoneInfoLength(...);
            if (MyMergedSize < MinBoneSize && MyMergedSize >= MinWeldSize)
            {   MergedSizes[ParentIndex] += MyMergedSize;   ... weld ... }
        }

    Two things this transcription has to get right, and a first attempt got
    both wrong:

      * a bone that DOES get a body contributes nothing to its parent -- only
        WELDED bones do (the += on the parent is inside the if);
      * a bone's own box is added ONCE. Pre-seeding MergedSizes with the own
        box and then adding it again in the loop double-counts and makes
        every borderline bone look 2x too big.

    And the disable-table rule, PhysicsAssetUtils.cpp:310 + :124-130: the table
    is emptied on entry and refilled only for bodies that are CREATED. A bone
    that already has a body is reshaped in place and never re-added
    (:1242-1246, "We already have an existing bone. Don't replace it."), so
    regenerating over a complete asset ends with the table EMPTY.
    """
    byname = {n: (p, box, hv) for n, p, box, hv in skeleton}
    order = [n for n, _, _, _ in skeleton]
    preexisting = {str(b.bone_name) for b in phys.skeletal_body_setups}

    phys.collision_disable_table = {}          # :310, every single run

    merged = {n: 0.0 for n in order}
    made = []
    for n in reversed(order):
        parent, box, has_verts = byname[n]
        own = box if has_verts else 0.0
        size = merged[n] + own
        if size < MIN_BONE_SIZE:
            if parent is not None and size >= 1.0e-4:      # MinWeldSize
                merged[parent] += size                     # weld upward
            continue
        made.append(n)
    made = set(made)

    # Forced root: two or more bodies sharing a parent -> that parent becomes
    # a body whatever its size. PhysicsAssetUtils.cpp:358-377.
    parents = [byname[n][0] for n in made if byname[n][0] is not None]
    for par in parents:
        if parents.count(par) >= 2:
            made.add(par)

    for n in order:
        if n not in made:
            continue
        if n in preexisting:
            # existing body: reshaped in place, NOT re-added to the table
            continue
        phys.add(FakeBodySetup(n))
    return sorted(made)


def make_unreal_module(eng):
    u = types.ModuleType("unreal")

    class Vector(object):
        def __init__(self, x=0.0, y=0.0, z=0.0):
            self.v = [float(x), float(y), float(z)]

        def __iter__(self):
            return iter(self.v)

    class Rotator(object):
        def __init__(self, pitch=0.0, yaw=0.0, roll=0.0):
            self.v = [float(pitch), float(yaw), float(roll)]

        def __iter__(self):
            return iter(self.v)

    class CollisionEnabled(object):
        NO_COLLISION = "NoCollision"
        QUERY_AND_PHYSICS = "QueryAndPhysics"

    class CollisionTraceFlag(object):
        USE_SIMPLE_AS_COMPLEX = "UseSimpleAsComplex"
        USE_DEFAULT = "UseDefault"

    class SkeletalMeshEditorSubsystem(object):
        @staticmethod
        def create_physics_asset(mesh, b_set_to_mesh=True, lod=0):
            # SkeletalMeshEditorSubsystem.cpp:1112-1119 -- if an object of the
            # right name already exists, CreateNewObject is NOT called and the
            # EXISTING asset is regenerated in place. A fake that always
            # allocated a new one could not model the reuse path at all, which
            # is precisely the path defect D3 lives on.
            path = "/Game/GN_Character/GN_Grandpa_PhysicsAsset"
            p = eng.assets.get(path)
            fresh = p is None
            if fresh:
                p = FakePhys()
            generate(p)
            eng.assets[path] = p
            p._was_created_fresh = fresh
            return p

    class EditorAssetLibrary(object):
        @staticmethod
        def delete_asset(path):
            eng.deleted.append(path)
            return eng.assets.pop(path, None) is not None

        @staticmethod
        def save_loaded_asset(a):
            eng.saved.append(a)
            return True

    class _Mesh(object):
        def get_name(self):
            return "GN_Grandpa"

    u.Vector = Vector
    u.Rotator = Rotator
    u.CollisionEnabled = CollisionEnabled
    u.CollisionTraceFlag = CollisionTraceFlag
    u.SkeletalMeshEditorSubsystem = SkeletalMeshEditorSubsystem
    u.EditorAssetLibrary = EditorAssetLibrary
    u._mesh = _Mesh()
    u.log = lambda m: eng.log.append(("log", m))
    u.log_error = lambda m: eng.log.append(("err", m))
    u.log_warning = lambda m: eng.log.append(("warn", m))

    def load_asset(path):
        if path.endswith("PhysicsAsset"):
            return eng.assets.get(path)
        return u._mesh

    u.load_asset = load_asset
    return u


def run_applier(eng, mode):
    sys.modules["unreal"] = make_unreal_module(eng)
    for m in list(sys.modules):
        if m == "physics_apply_ue_v2":
            del sys.modules[m]
    spec = importlib.util.spec_from_file_location("physics_apply_ue_v2", APPLIER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    os.environ["GN_PHYSICS_MODE"] = mode
    old = sys.argv
    sys.argv = ["physics_apply_ue_v2.py"]
    buf = io.StringIO()
    so = sys.stdout
    sys.stdout = buf
    try:
        rc = mod.main()
    finally:
        sys.stdout = so
        sys.argv = old
        os.environ.pop("GN_PHYSICS_MODE", None)
    return rc, buf.getvalue(), mod


def snapshot(phys):
    out = {}
    for bs in phys.skeletal_body_setups:
        s = (bs.agg_geom.sphyl_elems or [None])[0]
        out[str(bs.bone_name)] = dict(
            radius=(None if s is None else round(s.radius, 4)),
            length=(None if s is None else round(s.length, 4)),
            center=(None if s is None else [round(c, 4) for c in s.center]),
            rotation=(None if s is None else [round(c, 3) for c in s.rotation]),
            mass=(None if s is None else s.contribute_to_mass),
            enabled=str(bs.default_instance.collision_enabled),
            n_sphyl=len(bs.agg_geom.sphyl_elems),
        )
    return out


def main():
    print("=" * 78)
    print("CONTROL: physics_apply_ue_v2.py driven against a fake editor")
    print("=" * 78)
    if not os.path.exists(APPLIER):
        print("FATAL: %s missing" % APPLIER)
        return 2
    P = json.load(open(PARAMS))
    byname = {r["bone"]: r for r in P["bodies"]}

    # -- M1: does the fake generator's body set differ from the table's guess? -
    print("\n-- M1  weld rule vs the offline bone-length prediction")
    fake = FakePhys()
    made = generate(fake)
    pred = set(r["bone"] for r in P["bodies"]
               if r["generator_makes_body_predicted"])
    absent_fake = set(n for n, _, _, _ in SKELETON) - set(made)
    absent_pred = set(n for n, _, _, _ in SKELETON) - pred
    print("   generator produced : %s" % ", ".join(made))
    print("   actually absent    : %s" % ", ".join(sorted(absent_fake)))
    print("   table predicted absent: %s" % ", ".join(sorted(absent_pred)))
    print("   prediction wrong about: %s"
          % ", ".join(sorted(absent_fake ^ absent_pred)))
    check("M1", "offline prediction differs from the real rule (proves the "
                "prediction is not a substitute for reading the asset)",
          absent_fake != absent_pred,
          "differs on %d bone(s). This is exactly why the applier reads the\n"
          "         real body list instead of trusting the table's column."
          % len(absent_fake ^ absent_pred))

    # -- M2: the disable-table asymmetry the applier's fresh mode exists for --
    print("\n-- M2  CollisionDisableTable: fresh vs reuse")
    e1 = Engine()
    e1.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"] = FakePhys()
    generate(e1.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"])
    n1 = len(e1.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"].skeletal_body_setups)
    rc, out, _ = run_applier(e1, "reuse")
    after_reuse = len(e1.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"]
                      .collision_disable_table)
    e2 = Engine()
    e2.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"] = FakePhys()
    rc2, out2, _ = run_applier(e2, "fresh")
    after_fresh = len(e2.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"]
                      .collision_disable_table)
    print("   bodies: %d" % n1)
    print("   reuse -> disable table has %d pairs" % after_reuse)
    print("   fresh -> disable table has %d pairs" % after_fresh)
    check("M2", "defect D3 is real: reuse empties the disable table, fresh "
                "rebuilds it",
          after_fresh > after_reuse,
          "reuse %d pairs vs fresh %d pairs. The applier defaults to fresh\n"
          "         for exactly this reason. reuse also logged a WARNING:\n"
          "         %s"
          % (after_reuse, after_fresh,
             "yes" if any("WARNING reuse mode" in m for _, m in e1.log) else "NO"))

    # -- H1: fresh mode shapes every body correctly, first time -------------
    print("\n-- H1  fresh mode: shapes, flags, masses")
    snap1 = snapshot(e2.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"])
    qap_rows = [r for r in P["bodies"] if r["write_shape"]]
    nc_rows = [r for r in P["bodies"] if not r["write_shape"]]
    errs = []
    for r in qap_rows:
        b = r["bone"]
        if b not in snap1:
            continue                       # missing: the verdict path, tested in H3
        s = snap1[b]
        if abs(s["radius"] - r["radius_cm"]) > 1e-6:
            errs.append("%s radius %s != %s" % (b, s["radius"], r["radius_cm"]))
        if abs(s["length"] - r["length_cm"]) > 1e-6:
            errs.append("%s length %s != %s" % (b, s["length"], r["length_cm"]))
        if s["enabled"] != "QueryAndPhysics":
            errs.append("%s enabled %s" % (b, s["enabled"]))
        if not s["mass"]:
            errs.append("%s contribute_to_mass False" % b)
    for r in nc_rows:
        b = r["bone"]
        if b not in snap1:
            continue
        if snap1[b]["n_sphyl"] != 0:
            errs.append("%s NoCollision row still has %d shape(s)"
                        % (b, snap1[b]["n_sphyl"]))
        if snap1[b]["enabled"] != "NoCollision":
            errs.append("%s enabled %s" % (b, snap1[b]["enabled"]))
    check("H1", "every present body matches the table", not errs,
          "errs: %s\n         %d QAP + %d NC rows checked"
          % (errs or "none", len(qap_rows), len(nc_rows)))

    # -- H2: idempotency, the property the brief actually asks for ----------
    print("\n-- H2  IDEMPOTENCY: run fresh three more times, compare")
    snaps = []
    for i in range(3):
        e = Engine()
        e.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"] = FakePhys()
        generate(e.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"])
        r, o, _ = run_applier(e, "fresh")
        snaps.append((r, snapshot(e.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"])))
    same = (snaps[0][1] == snaps[1][1]) and (snaps[1][1] == snaps[2][1])
    counts = [len(s[1]) for s in snaps]
    check("H2a", "three consecutive fresh runs produce identical state", same,
          "body counts across runs: %s" % counts)
    check("H2b", "body count does not accumulate", len(set(counts)) == 1,
          "counts: %s (a generator that appended would climb)" % counts)
    check("H2c", "every run exits 0", all(s[0] == 0 for s in snaps),
          "return codes: %s" % [s[0] for s in snaps])

    # -- H3: the refuted claim, exercised on a real missing QAP bone --------
    print("\n-- H3  the gap verdict fires when a QAP bone is missing")
    e3 = Engine()
    e3.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"] = FakePhys()
    generate(e3.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"])
    rc3, out3, _ = run_applier(e3, "probe")
    text = "\n".join(m for _, m in e3.log)
    has_verdict = "VERDICT" in text
    mentions_hand = "hand_L" in text
    mentions_fallback = "FALLBACK" in text
    check("H3", "probe mode reports the verdict without writing",
          rc3 == 0 and has_verdict and mentions_hand and mentions_fallback,
          "rc=%d verdict=%s names the missing QAP bone=%s fallback text=%s"
          % (rc3, has_verdict, mentions_hand, mentions_fallback))
    check("H3b", "probe mode wrote no asset and saved nothing",
          not e3.saved and not e3.deleted,
          "saved=%d deleted=%d" % (len(e3.saved), len(e3.deleted)))
    for ln in text.split("\n"):
        if "VERDICT" in ln or "wants as real" in ln or "wants QueryAndPhys" in ln \
           or "wants NoCollision" in ln:
            print("         | %s" % ln.strip())

    # -- H4: a negative case. Break the fake so the applier must NOTICE. ----
    print("\n-- H4  negative control: make a write silently fail")
    u = make_unreal_module(Engine())
    orig = FakeSphyl.set_editor_property

    def broken(self, k, v):
        if k == "radius":
            return                      # property silently refuses the write
        return orig(self, k, v)

    FakeSphyl.set_editor_property = broken
    e4 = Engine()
    e4.assets["/Game/GN_Character/GN_Grandpa_PhysicsAsset"] = FakePhys()
    rc4, out4, _ = run_applier(e4, "fresh")
    FakeSphyl.set_editor_property = orig
    refused = any("read-back mismatch" in m for _, m in e4.log)
    not_saved = len(e4.saved) == 0
    check("H4", "a silent write failure is caught and blocks the save",
          rc4 != 0 and refused and not_saved,
          "rc=%d (expect non-zero) read-back flagged=%s saved=%d (expect 0)\n"
          "         This is the whole point of STEP 4. Without it the old\n"
          "         applier would have saved a wrong asset and said nothing."
          % (rc4, refused, len(e4.saved)))

    # -- H5: the generator's rotation must survive ------------------------
    print("\n-- H5  the generator's capsule rotation is preserved")
    kept = [v["rotation"] for v in snap1.values() if v["rotation"] is not None]
    distinct = set(tuple(k) for k in kept)
    check("H5", "rotation kept, not reset to identity",
          len(distinct) == 1 and tuple(sorted(distinct)[0]) == (0.0, 0.0, 17.5),
          "rotations present: %s. The fake generator wrote (0,0,17.5); if the\n"
          "         applier had rebuilt the element it would be (0,0,0), and\n"
          "         every capsule would point the wrong way in bone space."
          % sorted(distinct))

    print("\n" + "=" * 78)
    npass = sum(1 for _, _, o in RES if o)
    print("CONTROL: %d checks, %d PASS, %d FAIL" % (len(RES), npass, len(RES) - npass))
    print("This validates the applier's LOGIC only. It does not prove any UE")
    print("Python API spelling, and it cannot: the fake is mine, not Epic's.")
    print("The enum spellings are resolved at runtime by physics_apply_ue_v2.py")
    print("and a miss is a loud stop, not a wrong asset.")
    return 0 if npass == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
