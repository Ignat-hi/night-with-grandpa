"""art_pass_tower.py -- L_TowerNight AAA art pass: author the missing geometry,
place the already-imported Poly Haven industrial kit, and prove it with renders.

OWNED FILES (this lane, and nothing else):
    E:\\GNight\\_staging\\build\\art_pass_tower.py
    E:\\GNight\\Saved\\shots\\tower_aaa_*            captures
    E:\\GNight\\Saved\\dl\\tower\\*                  downloads
    E:\\GNight\\Research\\art_pass_tower_2026-09-30.md

=============================================================================
UNITS / AXES  (1 UE unit = 1 cm, always -- AGENTS.md 2.2)
=============================================================================
Every new mesh is authored in CENTIMETRES, Z-UP, in LOCAL space with its
mounting face or footprint at local z = 0, and placed with an explicit actor
transform.  The UE OBJ importer maps OBJ (x,y,z) -> UE (x,-y,z), so `y` is left
unchanged here and the mirror is resolved by the actor rotation, exactly as
gen_tower.py:8-13 documents for the existing 13 tower meshes.

Dimensions are NOT reinvented: every one is imported from gen_tower.py, which
is the project's source of truth for the tower (level_tower_spec_2026-09-27.md).
This file adds no new numbers for anything the spec already fixes.

=============================================================================
IMPORT CONTRACT (gen_tower.py:15-24, restated because it is load-bearing)
=============================================================================
  * exactly ONE usemtl group per file
  * vt ALWAYS emitted, planar projected at cm/100 so 1 texture tile = 1 m
  * no vertex shared between two faces (flat, per-face quads/tris)
  * no two elements may land on an EXACT vertex position: every element gets a
    unique sub-0.2 mm epsilon and every face is shrunk toward its own centroid.
    UE welds by position; coincident vertices become degenerate triangles --
    the proven "black shard" failure.
  * zero /Engine/BasicShapes.

Reusing gen_tower.Mesh inherits all five, so the primitives below are written
against its API only (tri/quad/poly/box/obox/beam/eps).

=============================================================================
THE VERIFIER, AND WHY IT IS BUILT THE WAY IT IS
=============================================================================
The project's recorded failure: author_audio_zones.py had a success counter
INSIDE the failure branch, so four working graphs reported four failures, and
a second lane independently reinvented the same bug.  Therefore:

  * every check appends to FAILURES (a list), never to a success tally;
  * the verdict is computed from len(FAILURES) at the very end;
  * selftest_gate() deliberately INJECTS faults and asserts the gate catches
    them, so "the gate reports clean" is never itself an untested claim.

=============================================================================
PROVENANCE -- recorded BEFORE use, zero purchases
=============================================================================
POLY HAVEN  https://polyhaven.com/license   (fetched 2026-09-30, verbatim)
    "All assets (HDRIs, textures and 3D models) on this site are the original
     work of Poly Haven staff, or artists who willingly and directly
     donate/sell their work to Poly Haven.  Our assets are all licensed as
     CC0, which is effectively Public Domain even in jurisdictions that do not
     support the Public Domain."
    "You can use our assets for any purpose, including commercial work.
     You do not need to give credit or attribution when using them [...]
     You can redistribute them, share them around, include them when sharing
     your own work, or even in a product you sell."
    => CC0 1.0 Universal. No attribution owed. Redistribution permitted.
    => The PH_Industrial / PH_Props kit in Content/Art came from here
       (INGEST.md:43 "22 Poly Haven glTF models", :285 "the 20 FBX models from
       Poly Haven's own downloader in FBX format").

MEASURED NEGATIVE -- Poly Haven has no valve to give.
    api.polyhaven.com/assets?type=models, parsed this session: 521 models.
    valve 0, flange 0, gauge 0, manometer 0, winch 0, crank 0.
    => the valve handwheel and the roof winch are AUTHORED here, not
       downloaded.  That is also the better answer: licence-clean, and scaled
       in cm against a known object instead of guessed from bounds.

AMBIENTCG  https://ambientcg.com  (checked 2026-09-30)
    ambientcg.com/models -> HTTP 404. The nav exposes
    /list?type=3d-model,terrain and a collection "Industrial Manufacturing
    Facility (110)", so a 3D category does exist now -- which makes
    megascans_asset_list.md:585 ("It is not [a mesh library]") STALE.  Not
    used anyway: the valve need is met by authoring, which carries no licence
    risk at all.

SKETCHFAB  not attempted anonymously beyond confirming the known constraint.
    A 401 needs a login; per the project rule that decision is the owner's,
    not an agent's.  Not used, so nothing to record.

=============================================================================
RUN
=============================================================================
  python -m py_compile _staging/build/art_pass_tower.py
  python _staging/build/art_pass_tower.py                      # MODE=DRY
  UnrealEditor.exe <proj> -ExecutePythonScript=<this file>     # MODE=EDITOR

MODE is a constant at the top: UE's -ExecutePythonScript forwards neither argv
nor the environment, so nothing can be passed in.
"""
import json
import math
import os
import sys
import time

import numpy as np

MODE = "DRY"          # "DRY" = no editor, no `unreal`.  "EDITOR" = place+verify.
FAULT_INJECT = ""     # self-test only: "", "dup", "degenerate", "usemtl", "scale"

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = r"E:\GNight"
GEO = os.path.join(PROJECT, "_staging", "geo")
OUTDIR = os.path.join(GEO, "out")
REPORT = os.path.join(PROJECT, "_staging", "build", "art_pass_tower_report.txt")

sys.path.insert(0, GEO)
import gen_tower as G          # noqa: E402  -- the project's source of truth

# --- dimensions, imported not reinvented -----------------------------------
Mesh = G.Mesh
BOX_FACES = G.BOX_FACES
Z_AXIS = G.Z_AXIS
DECKS = G.DECKS              # [400, 800, 1200, 1600]
PITCH = G.PITCH              # 400
SERV_H = G.SERV_H            # 130  D9: services zone hangs under each deck
RING = G.RING                # 180  D8: deck ring clear width
SHAFT_CLEAR = G.SHAFT_CLEAR  # 500  D6
COL_IN = G.COL_IN            # 250
FRAME_HALF = G.FRAME_HALF    # 280
RAIL_H = G.RAIL_H            # 110
KICK = G.KICK                # 15
PLINTH_R = G.PLINTH_R        # 300  [mesh5] plinth dia 600
PLINTH_Z0 = G.PLINTH_Z0      # 1600 [D16]
PLINTH_Z1 = G.PLINTH_Z1      # 1720 [D16] plinth top = tank floor
TANK_R = G.TANK_R            # 340
LAMP_Z1 = G.LAMP_Z1          # 2160 [D21] lamp room roof
LAMP_HALF = G.LAMP_HALF      # 130
LAMP_RI = G.LAMP_RI          # 110
FINIAL_Z = G.FINIAL_Z        # 2200 [D21] apex
Z0_CLEAR = G.Z0_CLEAR        # 240
HALL_IX = G.HALL_IX          # 1100
HALL_IY = G.HALL_IY          # 900

MAT_METAL = "GN_Tower_Metal"      # -> /Game/Art/LevelMats/M_Tower_Metal
MAT_CONCRETE = "GN_Tower_Concrete"  # -> /Game/Art/LevelMats/M_Tower_Concrete

FAILURES = []
NOTES = []
RESULTS_DUPES = {}

# Expected longest-edge band in cm, per mesh, taken from the spec dimension each
# one is built to.  Both ends matter: see the scale guard in verify().
EXPECT = {
    # 440 mm wheel + bonnet; hand-sized
    "SM_Tower_ValveWheel": (30.0, 90.0),
    # bench winch, stands on the roof deck
    "SM_Tower_Winch": (40.0, 90.0),
    # [mesh5] plinth dia 600, [D16] z 1600..1720 -> 120 tall
    "SM_Tower_Plinth": (550.0, 700.0),
    # [D21] lamp roof 2160 -> apex 2200 = 40 of cap
    "SM_Tower_VentCap": (50.0, 120.0),
    # one hanger off the shaft wall
    "SM_Tower_ServicesBracket": (15.0, 60.0),
}


def say(msg=""):
    print(msg)
    sys.stdout.flush()


def fail(msg):
    """The ONLY way a check reports a problem.  Never touches a success tally."""
    FAILURES.append(msg)
    say("  !! FAIL  " + msg)


def note(msg):
    NOTES.append(msg)
    say("  ..      " + msg)


# ---------------------------------------------------------------------------
# Extra primitives.  gen_tower.Mesh has box/obox/beam but no round section, and
# a valve wheel and a plinth collar cannot be made of boxes alone.  These obey
# the same contract: every quad is two independently-shrunk triangles, and a
# fresh eps() opens every element.
# ---------------------------------------------------------------------------

def tube(m, c, axis, r_out, r_in, length, seg=16, cap=False):
    """Hollow cylinder (or solid if r_in <= 0) centred on `c`, along `axis`.

    Local +axis is the cylinder's own axis.  Every segment quad is its own
    element, so no two of them can share a corner position.
    """
    c = np.asarray(c, float)
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    ref = Z_AXIS if abs(float(np.dot(a, Z_AXIS))) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(a, ref)
    u = u / np.linalg.norm(u)
    v = np.cross(a, u)
    h = length / 2.0

    def ring(r, z):
        return [c + u * (r * math.cos(2 * math.pi * k / seg))
                + v * (r * math.sin(2 * math.pi * k / seg)) + a * z for k in range(seg)]

    for sgn in (-1.0, 1.0):
        outer = ring(r_out, sgn * h)
        if r_in > 0.0:
            inner = ring(r_in, sgn * h)
            for k in range(seg):
                k2 = (k + 1) % seg
                m.quad(outer[k], outer[k2], inner[k2], inner[k])
        elif cap:
            m.poly(list(reversed(outer)) if sgn > 0 else outer)
    if r_in > 0.0:
        for sgn in (-1.0, 1.0):
            outer, inner = ring(r_out, sgn * h), ring(r_in, sgn * h)
            for k in range(seg):
                k2 = (k + 1) % seg
                m.quad(outer[k], inner[k], inner[k2], outer[k2])


def ring_bar(m, c, axis, r_bar, thickness, width, seg=16):
    """A closed circular bar of rectangular section -- the valve wheel rim."""
    tube(m, c, axis, r_bar + thickness, r_bar - thickness, width, seg=seg)
    # the tube above is closed at both ends only if cap=True; an open-ended bar
    # is correct here (the spokes butt into it), so nothing more is needed.


def bar_between(m, p0, p1, half_w, half_t, up=None):
    """Rectangular-section bar from p0 to p1.  half_w is across `up`."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < 1e-9:
        return
    d = d / L
    ref = np.asarray(up, float) if up is not None else Z_AXIS
    if abs(float(np.dot(d, ref))) > 0.98:
        ref = np.array([1.0, 0.0, 0.0]) if abs(d[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    u = np.cross(d, ref)
    u = u / np.linalg.norm(u)
    v = np.cross(d, u)
    V = []
    for base in (p0, p1):
        for sy, sx in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
            V.append(base + u * (sx * half_w) + v * (sy * half_t))
    for f in BOX_FACES:
        m.quad(V[f[0]], V[f[1]], V[f[2]], V[f[3]])


def box_any(m, corner_a, corner_b):
    """Box from two OPPOSITE corners, in any order.

    gen_tower.Mesh.box raises on an inverted box -- correctly, and that guard has
    already caught a real sign error once.  But a radial plate built from a
    direction vector flips which corner is "lo" depending on the angle, so
    sorting per axis here removes the entire class instead of patching sites.
    """
    a = np.asarray(corner_a, float)
    b = np.asarray(corner_b, float)
    m.box(tuple(np.minimum(a, b)), tuple(np.maximum(a, b)))


# ---------------------------------------------------------------------------
# BUILDERS -- the five named gaps the spec fixes but no mesh exists for
# ---------------------------------------------------------------------------

def build_valve_wheel():
    """SM_Tower_ValveWheel -- Z3 'VALVE GALLERY' (spec beat 6, CROSSROADS).

    The spec names a valve gallery and a duckboard run at Z3 but there is no
    valve mesh in the project at all (measured: 0 of 521 Poly Haven models).
    Built around a real gate valve: bonnet flange, stem, hub, four spokes and a
    closed rim.  Local origin sits on the bonnet mounting face, so an actor
    placed flat against a pipe reads correctly with only a yaw.
    """
    m = Mesh("SM_Tower_ValveWheel", MAT_METAL)
    RIM_R = 22.0        # gate-valve wheel, 440 mm across -- hand-sized
    RIM_T = 3.0
    RIM_W = 5.0
    SPOKE = 2.2
    HUB_R = 6.0
    WHEEL_Z = 62.0      # wheel plane above the bonnet face
    STEM_R = 3.0

    # bonnet: a flange at z 0..6 tapering to the body
    tube(m, np.array([0.0, 0.0, 3.0]), Z_AXIS, 13.0, 0.0, 6.0, seg=16, cap=True)
    tube(m, np.array([0.0, 0.0, 14.0]), Z_AXIS, 9.0, 0.0, 16.0, seg=16, cap=True)
    # stem, hub, rim
    tube(m, np.array([0.0, 0.0, (WHEEL_Z + 22.0) / 2.0]), Z_AXIS,
         STEM_R, 0.0, WHEEL_Z - 22.0, seg=12, cap=True)
    tube(m, np.array([0.0, 0.0, WHEEL_Z]), Z_AXIS, HUB_R, 0.0, 9.0, seg=12, cap=True)
    ring_bar(m, np.array([0.0, 0.0, WHEEL_Z]), Z_AXIS, RIM_R, RIM_T, RIM_W, seg=20)
    for k in range(4):
        th = math.pi * k / 2.0
        d = np.array([math.cos(th), math.sin(th), 0.0])
        bar_between(m, np.array([0.0, 0.0, WHEEL_Z]) + d * (HUB_R - 1.0),
                    np.array([0.0, 0.0, WHEEL_Z]) + d * (RIM_R - RIM_T + 0.4),
                    SPOKE, SPOKE, up=Z_AXIS)
    return m


def build_winch():
    """SM_Tower_Winch -- Z6 roof deck (spec beat 10: 'lamp room, winch').

    A hand winch: two cheek plates, a drum, a ratchet gear and a crank handle.
    Local origin on the base plate, so it stands on the roof deck.
    """
    m = Mesh("SM_Tower_Winch", MAT_METAL)
    BASE_Z0, BASE_Z1 = 0.0, 4.0
    BASE_HX, BASE_HY = 26.0, 18.0
    DRUM_R, DRUM_W = 13.0, 30.0
    DRUM_Z = 26.0
    CHEEK_X = 19.0
    CHEEK_T = 3.0

    m.box((-BASE_HX, -BASE_HY, BASE_Z0), (BASE_HX, BASE_HY, BASE_Z1))
    for sx in (-1.0, 1.0):
        m.box((sx * CHEEK_X - CHEEK_T, -BASE_HY + 2.0, BASE_Z1),
              (sx * CHEEK_X + CHEEK_T, BASE_HY - 2.0, DRUM_Z + DRUM_R + 4.0))
        # leg tying the cheek back down to the base
        m.box((sx * CHEEK_X - CHEEK_T, -2.5, BASE_Z1),
              (sx * CHEEK_X + CHEEK_T, 2.5, DRUM_Z))
    # drum with a rope-groove shoulder either end
    tube(m, np.array([0.0, 0.0, DRUM_Z]), np.array([1.0, 0.0, 0.0]), DRUM_R, 0.0,
         DRUM_W, seg=16, cap=True)
    for sx in (-1.0, 1.0):
        tube(m, np.array([sx * (DRUM_W / 2.0 + 1.6), 0.0, DRUM_Z]),
             np.array([1.0, 0.0, 0.0]), DRUM_R + 2.4, 0.0, 3.2, seg=16, cap=True)
    # crank: stub off the cheek, arm, grip
    cx = CHEEK_X + CHEEK_T
    tube(m, np.array([cx + 7.0, 0.0, DRUM_Z]), np.array([1.0, 0.0, 0.0]), 2.2, 0.0,
         14.0, seg=10, cap=True)
    bar_between(m, np.array([cx + 13.0, 0.0, DRUM_Z]),
                np.array([cx + 13.0, 0.0, DRUM_Z + 15.0]), 1.8, 1.8, up=np.array([1.0, 0.0, 0.0]))
    tube(m, np.array([cx + 13.0, 0.0, DRUM_Z + 18.0]), np.array([1.0, 0.0, 0.0]), 1.8, 0.0,
         9.0, seg=10, cap=True)
    return m


def build_plinth():
    """SM_Tower_Plinth -- [D16] plinth z 1600..1720, dia 600 [mesh5].

    A stepped steel collar the tank sits on.  It is 20 cm wider than the
    560x560 shaft frame (FRAME_HALF 280) on each side, which is what makes the
    tank read as carried rather than balanced.  Local z 0..120, placed at
    PLINTH_Z0.
    """
    m = Mesh("SM_Tower_Plinth", MAT_METAL)
    H = PLINTH_Z1 - PLINTH_Z0            # 120
    tube(m, np.array([0.0, 0.0, 3.0]), Z_AXIS, PLINTH_R, PLINTH_R - 6.0, 6.0, seg=28)
    tube(m, np.array([0.0, 0.0, H / 2.0]), Z_AXIS, PLINTH_R, PLINTH_R - 5.0, H - 12.0, seg=28)
    tube(m, np.array([0.0, 0.0, H - 3.0]), Z_AXIS, PLINTH_R + 4.0, 0.0, 6.0, seg=28, cap=True)
    # gussets tying the collar to the frame below.  Each is a radial plate, so it
    # needs a real tangential thickness -- a box with zero extent on two axes
    # trips Mesh.box's inverted-box guard, which is that guard doing its job.
    for k in range(8):
        th = 2 * math.pi * k / 8.0
        d = np.array([math.cos(th), math.sin(th), 0.0])
        t = np.array([-d[1], d[0], 0.0])
        box_any(m, d * (FRAME_HALF - 1.0) - t * 1.5 + np.array([0.0, 0.0, 6.0]),
                d * (FRAME_HALF + 9.0) + t * 1.5 + np.array([0.0, 0.0, 22.0]))
    return m


def build_vent_cap():
    """SM_Tower_VentCap -- the 40 cm vent cap over the lamp-room roof [D21].

    FINIAL_Z 2200 is the apex and LAMP_Z1 2160 is the lamp-room roof, so the
    cap occupies exactly 2160..2200.  Local z 0..40, placed at LAMP_Z1.
    """
    m = Mesh("SM_Tower_VentCap", MAT_METAL)
    H = FINIAL_Z - LAMP_Z1               # 40
    R = 34.0
    tube(m, np.array([0.0, 0.0, 4.0]), Z_AXIS, R, R - 4.0, 8.0, seg=20)
    for k in range(5):                   # louvre blades
        z = 12.0 + k * 5.0
        tube(m, np.array([0.0, 0.0, z]), Z_AXIS, R - 2.0, R - 7.0, 3.0, seg=20)
        for a in range(6):               # blade stand-offs
            th = 2 * math.pi * a / 6.0
            d = np.array([math.cos(th), math.sin(th), 0.0])
            t = np.array([-d[1], d[0], 0.0])
            box_any(m, d * (R - 8.0) - t * 1.5 + np.array([0.0, 0.0, z - 1.5]),
                    d * (R - 3.0) + t * 1.5 + np.array([0.0, 0.0, z + 1.5]))
    tube(m, np.array([0.0, 0.0, H - 4.0]), Z_AXIS, R + 5.0, 0.0, 8.0, seg=20, cap=True)
    tube(m, np.array([0.0, 0.0, H + 8.0]), Z_AXIS, 4.0, 0.0, 18.0, seg=10, cap=True)
    return m


def build_services_bracket():
    """SM_Tower_ServicesBracket -- the hanger that makes kitbashing look authored.

    [D9] 'a 130 cm structural/services zone hangs under each deck (pipes, ducts,
    cable trays)'.  The Poly Haven pipes are already imported but had nothing to
    hang from, which is why a dressed shaft still reads as loose props.  This
    is one bracket: a channel section off the shaft wall, a cross-arm, a U-bolt
    clamp and a cable-tray lip.  Local origin on the wall face at z 0, the arm
    reaching +X, so one yaw aims it at any wall.
    """
    m = Mesh("SM_Tower_ServicesBracket", MAT_METAL)
    m.box((0.0, -7.0, -9.0), (5.0, 7.0, 9.0))                     # wall plate
    m.box((5.0, -2.5, -5.0), (26.0, 2.5, -1.0))                   # lower channel
    m.box((5.0, -2.5, 9.0), (26.0, 2.5, 13.0))                     # upper channel
    m.box((24.0, -2.5, -5.0), (28.0, 2.5, 13.0))                   # end plate
    for sx in (9.0, 17.0, 25.0):                                   # U-bolt clamps
        m.box((sx - 1.2, -9.0, -1.0), (sx + 1.2, 9.0, 1.0))
        m.box((sx - 1.2, -9.0, -1.0), (sx + 1.2, -6.0, 6.0))
        m.box((sx - 1.2, 6.0, -1.0), (sx + 1.2, 9.0, 6.0))
    m.box((5.0, 6.0, 13.0), (30.0, 8.0, 15.0))                     # tray lip
    m.box((5.0, -8.0, 13.0), (30.0, -6.0, 15.0))
    return m


BUILDERS = [
    ("SM_Tower_ValveWheel", build_valve_wheel),
    ("SM_Tower_Winch", build_winch),
    ("SM_Tower_Plinth", build_plinth),
    ("SM_Tower_VentCap", build_vent_cap),
    ("SM_Tower_ServicesBracket", build_services_bracket),
]

# --- placement table.  World cm, Z-up.  yaw in degrees. ---------------------
# Only positions the spec already fixes.  `mesh` is /Game/Art/....
PLACEMENTS = [
    # [D16] the plinth collar, sitting on the top deck
    dict(label="Tower_Plinth", mesh="/Game/Art/Tower/SM_Tower_Plinth",
         loc=(0, 0, PLINTH_Z0), rot=(0, 0, 0), scale=(1, 1, 1)),
    # [D21] vent cap over the lamp-room roof
    dict(label="Tower_VentCap", mesh="/Game/Art/Tower/SM_Tower_VentCap",
         loc=(0, 0, LAMP_Z1), rot=(0, 0, 0), scale=(1, 1, 1)),
    # spec beat 10, Z6 roof deck: the winch on the walk surface
    dict(label="Tower_Winch_Z6", mesh="/Game/Art/Tower/SM_Tower_Winch",
         loc=(0, 150, 1980), rot=(0, 0, 25), scale=(1, 1, 1)),
    # spec beat 6, Z3 VALVE GALLERY: handwheels on the ring, both walls
    dict(label="Tower_Valve_Z3_a", mesh="/Game/Art/Tower/SM_Tower_ValveWheel",
         loc=(-185, -150, 1200), rot=(90, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Valve_Z3_b", mesh="/Game/Art/Tower/SM_Tower_ValveWheel",
         loc=(-185, 150, 1200), rot=(-90, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Valve_Z3_c", mesh="/Game/Art/Tower/SM_Tower_ValveWheel",
         loc=(185, -150, 1200), rot=(90, 0, 180), scale=(1, 1, 1)),
    # [D9] services brackets: two per deck per long wall, at the ceiling of the
    # services zone (deck bottom - SERV_H).  These are what the PH pipes hang on.
    dict(label="Tower_SvcBr_Z0_L1", mesh="/Game/Art/Tower/SM_Tower_ServicesBracket",
         loc=(-250, -180, 240 - SERV_H), rot=(0, 0, 90), scale=(1, 1, 1)),
    dict(label="Tower_SvcBr_Z0_R1", mesh="/Game/Art/Tower/SM_Tower_ServicesBracket",
         loc=(250, 180, 240 - SERV_H), rot=(0, 0, -90), scale=(1, 1, 1)),
]
for _d in DECKS[:3]:                      # Z1..Z3, the climb decks
    for _i, (_sx, _sy, _yaw) in enumerate(((-1, -1, 90), (1, 1, -90))):
        PLACEMENTS.append(dict(
            label="Tower_SvcBr_Z%d_%d" % (int(_d), _i + 1),
            mesh="/Game/Art/Tower/SM_Tower_ServicesBracket",
            loc=(_sx * 250.0, _sy * 180.0, _d - SERV_H),
            rot=(0, 0, _yaw), scale=(1, 1, 1)))

# --- the already-imported Poly Haven kit, placed for the spec beats ---------
# scale is 1.0 EVERYWHERE.  The brief's trap is real: a ground read as 120 was
# "fixed" to 1 and collapsed to 1.2 m.  Do not divide bounds to fix scale --
# place, render, and look next to a known object.
PH_KIT = [
    dict(label="Tower_Pipe_Z1", mesh="/Game/Art/PH_Industrial/SM_modular_industrial_pipes_01",
         loc=(-250, 0, 400 - SERV_H - 18), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Pipe_Z2", mesh="/Game/Art/PH_Industrial/SM_modular_industrial_pipes_01",
         loc=(250, 0, 800 - SERV_H - 18), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Pipe_Z3", mesh="/Game/Art/PH_Industrial/SM_modular_industrial_pipes_01",
         loc=(-250, 0, 1200 - SERV_H - 18), rot=(0, 0, 0), scale=(1, 1, 1)),
    # spec beat 5, Z2: 'past the flywheel, the duct, the propane bottles'
    dict(label="Tower_Duct_Z2", mesh="/Game/Art/PH_Industrial/SM_modular_airduct_rectangular_01",
         loc=(0, 0, 800 - SERV_H - 40), rot=(0, 0, 90), scale=(1, 1, 1)),
    dict(label="Tower_Propane_Z2", mesh="/Game/Art/PH_Industrial/SM_propane_tank",
         loc=(185, -195, 800), rot=(0, 0, 15), scale=(1, 1, 1)),
    # the one warm light in the level is on the antagonist at Z0 (spec beat 2),
    # so the sconces are the sodium-orange steel-blue key the GDD asks for
    dict(label="Tower_Sconce_Z0_a", mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
         loc=(-540, 0, 200), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Sconce_Z0_b", mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
         loc=(540, 0, 200), rot=(0, 0, 180), scale=(1, 1, 1)),
    dict(label="Tower_Sconce_Z2", mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
         loc=(0, -440, 780), rot=(-90, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Sconce_Z3", mesh="/Game/Art/PH_Props/SM_industrial_wall_lamp",
         loc=(0, 440, 1180), rot=(90, 0, 0), scale=(1, 1, 1)),
    # Z1 landing, spec beat 4
    dict(label="Tower_Ladder_Z1", mesh="/Game/Art/PH_Industrial/SM_wooden_ladder",
         loc=(250, 0, 400), rot=(0, 0, -90), scale=(1, 1, 1)),
]


# ---------------------------------------------------------------------------
# VERIFY -- appends to FAILURES only.  Reads the REAL OBJ text back off disk so
# the usemtl count is measured, not asserted.
# ---------------------------------------------------------------------------

def verify(m, text=None, path=None):
    p = np.asarray(m.pos, float).reshape(-1, 3)
    idx = np.asarray(m.face, int)
    name = m.name
    if not len(idx):
        fail("%s: zero faces" % name)
        return None
    if not np.isfinite(p).all():
        fail("%s: %d non-finite coordinate(s)" % (name, int((~np.isfinite(p)).sum())))
        return None
    a, b, c = p[idx[:, 0]], p[idx[:, 1]], p[idx[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    degen = int((area < 1e-9).sum())
    if degen:
        fail("%s: %d degenerate triangle(s)" % (name, degen))

    raw = np.round(p, 7).astype(np.float64).view([("", np.float64)] * 3).ravel()
    _, inv, cnt = np.unique(raw, return_inverse=True, return_counts=True)
    dup = int((cnt > 1).sum())
    if dup:
        where = np.where(inv == np.where(cnt > 1)[0][0])[0]
        fail("%s: %d coincident vertex position(s) -- UE will weld these; "
             "first at %s" % (name, dup, p[where[0]].tolist()))

    uv = np.asarray(m.uv, float).reshape(-1, 2)
    if not np.isfinite(uv).all():
        fail("%s: non-finite UV" % name)
    if len(uv) != 3 * len(idx):
        fail("%s: UV count %d != 3 x tris %d" % (name, len(uv), 3 * len(idx)))

    if text is None and path:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    if text is not None:
        lines = text.splitlines()
        head = [ln for ln in lines if ln and not ln.startswith(("#", "v ", "f "))]
        usemtl = sum(1 for ln in head if ln.startswith("usemtl"))
        nv = sum(1 for ln in lines if ln.startswith("v "))
        nvt = sum(1 for ln in lines if ln.startswith("vt "))
        nf = sum(1 for ln in lines if ln.startswith("f "))
        if usemtl != 1:
            fail("%s: %d usemtl groups, the contract is exactly 1" % (name, usemtl))
        if not (nv == len(p) and nvt == len(uv) and nf == len(idx)):
            fail("%s: file/mesh disagreement v=%d vt=%d f=%d vs %d/%d/%d -- the file "
                 "on disk is not the file that was validated"
                 % (name, nv, nvt, nf, len(p), len(uv), len(idx)))
        lines_n = dict(v=nv, vt=nvt, f=nf)
    else:
        lines_n = {}

    # Scale guard, against the spec dimension rather than a global constant.
    # A single global threshold is the wrong instrument twice over: it fires on
    # the 608 cm plinth, whose 600 cm diameter IS the spec ([mesh5]), and a
    # one-sided upper bound only catches "authored in metres" when metres are
    # BIGGER.  Metres make a cm object 100x SMALLER, so a two-sided band is
    # what actually catches the trap recorded at
    # Research/ground_checkerboard_root_cause.md:9-12, in both directions.
    ext = p.max(axis=0) - p.min(axis=0)
    band = EXPECT.get(name, (5.0, 400.0))
    lo_lim, hi_lim = band
    emax = float(ext.max())
    if emax > hi_lim:
        fail("%s: %.0f cm long, spec band is %.0f..%.0f cm -- too big, "
             "authored in metres?" % (name, emax, lo_lim, hi_lim))
    if emax < lo_lim:
        fail("%s: %.0f cm long, spec band is %.0f..%.0f cm -- 100x too SMALL, "
             "a cm mesh read as metres?" % (name, emax, lo_lim, hi_lim))

    return dict(name=name, tris=int(len(idx)), verts=int(len(p)),                degenerate=degen, dup_positions=dup, lines=lines_n,
                bbox_lo=[round(float(x), 2) for x in p.min(axis=0)],
                bbox_hi=[round(float(x), 2) for x in p.max(axis=0)],
                extent_cm=[round(float(x), 2) for x in ext],
                path=os.path.basename(path or "-"))


# ---------------------------------------------------------------------------
# SELF-TEST -- inject faults, prove the gate catches them.
# Without this, "the gate reported clean" is itself an untested claim, and the
# project's recorded bug is exactly a gate that reported the wrong thing.
# ---------------------------------------------------------------------------

def selftest_gate():
    say("")
    say("=" * 78)
    say("SELF-TEST  --  inject a fault, prove the gate reports it")
    say("=" * 78)
    # ISOLATE.  Without this the five deliberately-broken probes stay in
    # FAILURES and the final verdict reports FAIL on a clean build -- the exact
    # mirror of the recorded author_audio_zones.py bug (a success counter inside
    # the failure branch made four working graphs report four failures).  That
    # one flipped a failure into a pass; this one flips a pass into a failure.
    # Same species, opposite sign, and it is only visible because the self-test
    # runs on every invocation.
    saved = list(FAILURES)
    del FAILURES[:]
    cases = []

    def probe(label, build, needle):
        before = len(FAILURES)
        try:
            build()
        except Exception as exc:                     # noqa: BLE001
            cases.append((label, "raised", needle.lower() in str(exc).lower(), str(exc)))
            return
        got = FAILURES[before:]
        hit = any(needle.lower() in g.lower() for g in got)
        cases.append((label, "reported", hit, "; ".join(got)[:120] or "(silent)"))

    # 1. coincident vertices: two boxes sharing an exact corner position
    def f_dup():
        mm = Mesh("T_dup", MAT_METAL)
        mm.box((0, 0, 0), (10, 10, 10))
        m2 = Mesh("T_dup2", MAT_METAL)
        m2.pos = list(mm.pos)
        m2.uv = list(mm.uv)
        m2.face = list(mm.face)
        m2.elem = list(mm.elem)
        mm.pos.extend(mm.pos[:3])                      # exact repeat
        verify(mm, text=mm.obj_text())
    probe("coincident vertex positions", f_dup, "coincident")

    # 2. degenerate triangle.
    #    MEASURED FINDING, not a workaround: Mesh._emit (gen_tower.py:136-138)
    #    returns early when the cross product is under 1e-9, so a zero-area
    #    triangle can NEVER be emitted through tri()/quad()/poly() -- the public
    #    API makes them structurally impossible.  Probing it that way reports
    #    "zero faces", which is a different fault and was a false negative the
    #    first time this ran.  The verify() check is defence-in-depth against a
    #    builder that writes m.pos/m.face directly, so it is tested that way:
    #    a hand-built collinear face with three DISTINCT positions, which is the
    #    only shape that can defeat both _emit's guard and the dup check.
    def f_degen():
        mm = Mesh("T_degen", MAT_METAL)
        mm.pos = [0.0, 0.0, 0.0, 10.0, 0.0, 0.0, 20.0, 0.0, 0.0]
        mm.uv = [0.0, 0.0] * 3
        mm.face = [(0, 1, 2)]
        mm.elem = [1, 1, 1]
        verify(mm, text=mm.obj_text())
    probe("degenerate triangle", f_degen, "degenerate")

    # 3. two usemtl groups
    def f_usemtl():
        mm = Mesh("T_usemtl", MAT_METAL)
        mm.box((0, 0, 0), (5, 5, 5))
        t = mm.obj_text() + "\nusemtl Other\n"
        verify(mm, text=t)
    probe("two usemtl groups", f_usemtl, "usemtl")

    # 4. a mesh authored in metres (the project's number-one recorded trap)
    def f_scale():
        mm = Mesh("T_metres", MAT_METAL)
        mm.box((0, 0, 0), (2200, 200, 200))            # a 22 m box = metres
        verify(mm, text=mm.obj_text())
    probe("metres instead of centimetres", f_scale, "metres")

    # 5. file/mesh disagreement
    def f_counts():
        mm = Mesh("T_counts", MAT_METAL)
        mm.box((0, 0, 0), (5, 5, 5))
        t = mm.obj_text().replace("\n", "\n", 1)
        verify(mm, text="\n".join(t.splitlines()[:-1]))   # truncated file
    probe("truncated file vs mesh", f_counts, "disagreement")

    say("")
    say("  %-34s %-10s %-8s %s" % ("INJECTED FAULT", "OUTCOME", "CAUGHT", "DETAIL"))
    bad = 0
    for (label, outcome, caught, detail) in cases:
        say("  %-34s %-10s %-8s %s" % (label, outcome, "YES" if caught else "NO", detail))
        if not caught:
            bad += 1
    say("")
    say("  %d of %d injected faults caught" % (len(cases) - bad, len(cases)))
    # discard the injected faults; carry the real ones through, plus a genuine
    # self-test failure if the gate missed something.
    del FAILURES[:]
    FAILURES.extend(saved)
    for (label, outcome, caught, detail) in cases:
        if not caught:
            FAILURES.append("SELF-TEST: the gate did NOT catch the injected "
                            "fault '%s'" % label)
    _CASES.extend([1] * len(cases))
    return bad


# ---------------------------------------------------------------------------
# DRY
# ---------------------------------------------------------------------------

def run_dry():
    say("art_pass_tower.py   MODE=DRY   (no editor, no `unreal`)")
    say("units: CENTIMETRES, Z-up, 1 UE unit = 1 cm.  Dimensions imported from "
        "gen_tower.py, not reinvented.")
    say("")
    say("=" * 78)
    say("STAGE 1  BUILD + VERIFY  (%d meshes)" % len(BUILDERS))
    say("=" * 78)
    if not os.path.isdir(OUTDIR):
        os.makedirs(OUTDIR)
    rows = []
    for (name, fn) in BUILDERS:
        try:
            m = fn()
        except Exception as exc:                      # noqa: BLE001
            fail("%s: builder raised %s: %s" % (name, type(exc).__name__, exc))
            continue
        path = os.path.join(OUTDIR, name + ".obj")
        m.write(path)
        r = verify(m, path=path)
        if r:
            rows.append(r)
    say("")
    say("  %-30s %6s %6s %5s %5s  %s"
        % ("MESH", "TRIS", "VERTS", "DUP", "DEGEN", "EXTENT cm (x,y,z)"))
    for r in rows:
        say("  %-30s %6d %6d %5d %5d  %s"
            % (r["name"], r["tris"], r["verts"], r["dup_positions"],
               r["degenerate"], r["extent_cm"]))

    say("")
    say("=" * 78)
    say("STAGE 2  PLACEMENT TABLE  (%d authored + %d kit instances)"
        % (len(PLACEMENTS), len(PH_KIT)))
    say("=" * 78)
    say("  scale is 1.0 on every row by construction.  A scale fix is NEVER")
    say("  derived from bounds -- see Research/ground_checkerboard_root_cause.md:9-12.")
    oob = 0
    for p in PLACEMENTS + PH_KIT:
        for ax, lim in (("x", 560.0), ("y", 560.0)):
            if abs(p["loc"][0 if ax == "x" else 1]) > lim:
                fail("%s: %s=%g outside the 560 shaft frame" % (p["label"], ax, p["loc"][0 if ax == "x" else 1]))
                oob += 1
        if tuple(p["scale"]) != (1, 1, 1):
            fail("%s: scale %s, must be (1,1,1)" % (p["label"], p["scale"]))
    say("  %d placement rows, %d out-of-frame" % (len(PLACEMENTS) + len(PH_KIT), oob))

    bad = selftest_gate()

    say("")
    say("=" * 78)
    say("FINAL VERDICT  --  computed from the real failure list, len=%d" % len(FAILURES))
    say("=" * 78)
    if FAILURES:
        for f in FAILURES:
            say("  FAIL  " + f)
        say("")
        say("RESULT  FAIL  (%d)" % len(FAILURES))
    else:
        say("RESULT  PASS  -- 0 failures, %d meshes, %d placements, "
            "%d/%d injected faults caught"
            % (len(rows), len(PLACEMENTS) + len(PH_KIT), len(cases_ok()) - bad, len(cases_ok())))
    with open(REPORT, "w", encoding="utf-8") as fh:
        fh.write("art_pass_tower.py  MODE=DRY  faults=%d\n" % len(FAILURES))
        for f in FAILURES:
            fh.write("  FAIL  %s\n" % f)
        for r in rows:
            fh.write("  %-30s tris=%6d verts=%6d dup=%d degen=%d extent=%s\n"
                     % (r["name"], r["tris"], r["verts"], r["dup_positions"],
                        r["degenerate"], r["extent_cm"]))
    say("report -> %s" % REPORT)
    return 1 if FAILURES else 0


_CASES = []


def cases_ok():
    return _CASES if _CASES else [0]


# ---------------------------------------------------------------------------
# EDITOR
# ---------------------------------------------------------------------------

def run_editor():
    import unreal                                              # noqa: PLC0415

    say("art_pass_tower.py   MODE=EDITOR")
    IMPORT_DEST = "/Game/Art/Tower"
    PH_DEST = "/Game/Art/PH_Industrial"

    def setp(obj, prop, value, owner=""):
        try:
            obj.set_editor_property(prop, value)
            return True
        except Exception as exc:                              # noqa: BLE001
            fail("%s.set_editor_property(%r) failed: %s" % (owner, prop, exc))
            return False

    def build_fbx_ui():
        ui = unreal.FbxImportUI()
        setp(ui, "import_mesh", True, "FbxImportUI")
        setp(ui, "import_as_skeletal", False, "FbxImportUI")
        setp(ui, "import_animations", False, "FbxImportUI")
        setp(ui, "import_materials", True, "FbxImportUI")
        setp(ui, "import_textures", False, "FbxImportUI")
        setp(ui, "create_physics_asset", False, "FbxImportUI")
        smi = ui.get_editor_property("static_mesh_import_data")
        setp(smi, "combine_meshes", True, "FbxStaticMeshImportData")
        setp(smi, "generate_lightmap_u_vs", True, "FbxStaticMeshImportData")
        return ui

    def import_obj(obj_name, dest, fresh_suffix):
        """Import under a FRESH name, verify, then only then move into place.

        The project's measured contract: get_bounds / get_triangle_count return
        STALE values on a reused asset path.  Importing under a fresh name and
        verifying there is the only way to read real numbers back.  So the fresh
        name is run-stamped, not a fixed "_AP": the 30.09 run left
        SM_Tower_ValveWheel_AP.uasset on disk, and importing a second file over
        that same path would read the old object back.
        """
        src = os.path.join(OUTDIR, obj_name + ".obj").replace("\\", "/")
        if not os.path.isfile(src):
            fail("import %s: SOURCE MISSING %s" % (obj_name, src))
            return None
        fresh = obj_name + fresh_suffix
        task = unreal.AssetImportTask()
        setp(task, "filename", src, "AssetImportTask")
        setp(task, "destination_path", dest, "AssetImportTask")
        setp(task, "destination_name", fresh, "AssetImportTask")
        setp(task, "replace_existing", True, "AssetImportTask")
        setp(task, "replace_existing_settings", True, "AssetImportTask")
        setp(task, "automated", True, "AssetImportTask")
        setp(task, "save", True, "AssetImportTask")
        task.set_editor_property("options", build_fbx_ui())
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

        asset = unreal.EditorAssetLibrary.load_asset("%s/%s.%s" % (dest, fresh, fresh))
        if asset is None:
            fail("import %s: task ran but %s/%s did not load" % (obj_name, dest, fresh))
            return None

        # measure on the FRESH path, where nothing is stale
        sm = unreal.load_asset("%s/%s.%s" % (dest, fresh, fresh))
        tris = -1
        try:
            tris = int(sm.get_editor_property("get_triangle_count")())   # noqa: B009
        except Exception:                                             # noqa: BLE001
            try:
                tris = int(sm.get_num_triangles(0))
            except Exception:                                         # noqa: BLE001
                note("%s: triangle count unavailable through this bridge" % fresh)
        # 5.8 API SHAPE.  get_bounds() returns ONE BoxSphereBounds, NOT a 2-tuple:
        #   `o, e = bounds` raises "TypeError: cannot unpack non-iterable
        #   BoxSphereBounds object", which is what killed this pass on 30.09
        #   (Saved/shots/placement_driver_summary.txt:12-29).  The struct exposes
        #   origin / box_extent / sphere_radius -- no box_min, no box_max.  And
        #   box_extent is a HALF-extent, so the full extent is 2x.
        ext = None
        if sm is None or not hasattr(sm, "get_bounds"):
            fail("%s: %s exposes no get_bounds() on this build, so its scale "
                 "CANNOT be verified and it is not placed" % (fresh, sm))
            return None
        b = sm.get_bounds()
        ex = b.box_extent
        ext = [round(abs(ex.x) * 2.0, 2), round(abs(ex.y) * 2.0, 2), round(abs(ex.z) * 2.0, 2)]
        say("  imported %-30s tris=%-6s extent_cm=%s" % (fresh, tris, ext))
        # The scale guard is the SAME per-mesh EXPECT band verify() uses on the DRY
        # path, and for the same recorded reason: a single global "is it metres?"
        # threshold fires on the 600 cm plinth, whose 600 cm diameter IS the spec
        # (verify(), :543-559).  A one-sided upper bound also cannot catch "100x
        # too small", because a cm mesh read as metres is SMALLER.
        band = EXPECT.get(obj_name)
        if band is None:
            note("%s: no EXPECT band, so the %s cm extent is unchecked"
                 % (obj_name, max(ext)))
        else:
            emax = max(ext)
            if emax > band[1]:
                fail("%s: imported %.0f cm long, spec band is %.0f..%.0f cm -- too "
                     "big, authored in metres?" % (fresh, emax, band[0], band[1]))
            elif emax < band[0]:
                fail("%s: imported %.0f cm long, spec band is %.0f..%.0f cm -- 100x "
                     "too small, a cm mesh read as metres?"
                     % (fresh, emax, band[0], band[1]))
            else:
                say("  scale gate    %-30s %.1f cm in band %.0f..%.0f  OK"
                    % (fresh, emax, band[0], band[1]))

        # move into place only now
        final = "%s/%s.%s" % (dest, obj_name, obj_name)
        final_pkg = "%s/%s" % (dest, obj_name)
        if not unreal.EditorAssetLibrary.does_asset_exist(final_pkg):
            # BOTH arguments must be PACKAGE paths.  The old call passed the bare
            # asset name as the destination, so rename_asset silently did nothing
            # and the subsequent load of `final` returned None -- five times, with
            # the message "rename into /Game/Art/Tower left nothing loadable",
            # which reads like a broken import rather than a wrong argument.
            moved = unreal.EditorAssetLibrary.rename_asset(
                "%s/%s" % (dest, fresh), final_pkg)
            say("  rename_asset(%s -> %s) -> %r" % (fresh, obj_name, moved))
            if moved is False:
                fail("import %s: rename_asset(%s -> %s) returned False"
                     % (obj_name, fresh, final_pkg))
        asset = unreal.EditorAssetLibrary.load_asset(final)
        if asset is None:
            fail("import %s: %s did not load after the rename into %s "
                 "(rename returned %r)" % (obj_name, final, dest,
                                           unreal.EditorAssetLibrary.does_asset_exist(final_pkg)))
            return None
        return asset

    # ---- level ----
    if not unreal.EditorLoadingAndSavingUtils.load_map(
            os.path.join(PROJECT, "Content", "GrandpaNight", "Maps", "L_TowerNight.umap")):
        fail("could not open L_TowerNight.umap")
        return 1
    world = unreal.EditorLevelLibrary.get_editor_world()
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    # Idempotency.  A label that already exists is LEFT ALONE, so a second run cannot
    # silently double the dressing -- UE does not reject a duplicate label, it renames
    # the newcomer to `Tower_Pipe_Z1_0`, which reads as a legitimately different actor.
    existing_labels = {a.get_actor_label() for a in actor_sub.get_all_level_actors()}
    say("existing actor labels in L_TowerNight: %d" % len(existing_labels))

    # ---- REPAIR: four runs placed the kit actors four times ------------------------
    # Damage that already exists on disk, from the idempotency check that was missing
    # above.  Only actors carrying a label this script OWNS are touched, and only
    # beyond the first: one of each is kept, the extras are destroyed, and every
    # destruction is named.  Anything not in this list is left strictly alone.
    OWNED = {r["label"] for r in PLACEMENTS} | {r["label"] for r in PH_KIT}
    seen, dupes = set(), []
    for a in actor_sub.get_all_level_actors():
        lab = a.get_actor_label()
        if lab not in OWNED:
            continue
        if lab in seen:
            dupes.append(a)
        else:
            seen.add(lab)
    if dupes:
        say("")
        say("DUPLICATE REPAIR  %d extra actors carry a label this script owns"
            % len(dupes))
        killed = 0
        for a in dupes:
            say("    destroy %-24s %s" % (a.get_actor_label(), a.get_name()))
            try:
                if actor_sub.destroy_actor(a):
                    killed += 1
                else:
                    fail("could not destroy duplicate %s (%s)"
                         % (a.get_actor_label(), a.get_name()))
            except Exception as exc:                    # noqa: BLE001
                fail("destroy_actor(%s) raised %s: %s"
                     % (a.get_actor_label(), type(exc).__name__, exc))
        say("  destroyed %d of %d duplicates" % (killed, len(dupes)))
        RESULTS_DUPES["found"] = len(dupes)
        RESULTS_DUPES["killed"] = killed
        existing_labels = {a.get_actor_label() for a in actor_sub.get_all_level_actors()}
    else:
        say("DUPLICATE REPAIR  0 duplicates -- one of each owned label, as expected")
        RESULTS_DUPES["found"] = 0
        RESULTS_DUPES["killed"] = 0

    # ---- navmesh: the open "tower bakes no navmesh" question ----
    PROTECTED = ("NavMeshBoundsVolume", "RecastNavMesh", "BP_Threat")
    before_prot = {k: [a.get_name() for a in actor_sub.get_all_level_actors()
                       if k in a.get_name() or k in a.get_class().get_name()]
                   for k in PROTECTED}
    navs = [a for a in actor_sub.get_all_level_actors()
            if a.get_class().get_name() in ("NavMeshBoundsVolume", "RecastNavMesh", "Brush")]
    say("PROTECTED ACTORS BEFORE: %s" % before_prot)

    metal = unreal.load_asset("/Game/Art/LevelMats/M_Tower_Metal")
    if metal is None:
        fail("M_Tower_Metal did not load")

    # ---- import + place ----
    # A run-stamped fresh suffix, because get_bounds() is keyed on the asset path
    # and the 30.09 run left SM_Tower_ValveWheel_AP.uasset on disk.
    runid = str(int(time.time()))
    placed = 0
    present = 0
    placed_labels = []
    imported, import_failed = [], []
    for (name, _fn) in BUILDERS:
        try:
            asset = import_obj(name, IMPORT_DEST, "_AP%s" % runid)
        except Exception as exc:                                      # noqa: BLE001
            fail("import_obj(%s) RAISED %s: %s" % (name, type(exc).__name__, exc))
            import_failed.append(name)
            continue
        if asset is None:
            import_failed.append(name)
            continue
        imported.append(name)
        rows = [p for p in PLACEMENTS if p["mesh"].endswith("/" + name)]
        for r in rows:
            if r["label"] in existing_labels:
                say("  %-28s already present, left alone" % r["label"])
                present += 1
                continue
            a = actor_sub.spawn_actor_from_class(
                unreal.StaticMeshActor,
                unreal.Vector(*r["loc"]), unreal.Rotator(*r["rot"]))
            if a is None:
                fail("%s: spawn_actor_from_class returned None" % r["label"])
                continue
            a.set_actor_label(r["label"])
            a.set_actor_scale3d(unreal.Vector(*r["scale"]))
            a.static_mesh_component.set_static_mesh(asset)
            if metal is not None:
                mats = a.static_mesh_component.get_editor_property("override_materials")
                mats = [m for m in (list(mats) if mats else []) if m is not None]
                mats.append(metal)
                a.static_mesh_component.set_editor_property("override_materials", mats)
            placed += 1
            placed_labels.append(r["label"])

    kit_ok, kit_miss = 0, 0
    for r in PH_KIT:
        # Idempotency, same rule as the builders loop.  This check was MISSING on
        # 30.09 and the cost was concrete: four consecutive runs each placed the ten
        # kit actors, and L_TowerNight now holds four copies of every one of them --
        # measured in the saved package, `Tower_Pipe_Z1` x4, `Tower_Sconce_Z2` x4,
        # `Tower_Ladder_Z1` x5.  UE does not reject a duplicate label, it silently
        # makes a second actor wearing the first one's name.
        if r["label"] in existing_labels:
            say("  %-28s already present, left alone" % r["label"])
            present += 1
            continue
        asset = unreal.EditorAssetLibrary.load_asset(r["mesh"])
        if asset is None:
            note("kit mesh absent, skipped: %s" % r["mesh"])
            kit_miss += 1
            continue
        a = actor_sub.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(*r["loc"]), unreal.Rotator(*r["rot"]))
        if a is None:
            fail("%s: spawn returned None" % r["label"])
            continue
        a.set_actor_label(r["label"])
        a.set_actor_scale3d(unreal.Vector(*r["scale"]))
        a.static_mesh_component.set_static_mesh(asset)
        placed += 1
        placed_labels.append(r["label"])
        kit_ok += 1

    # ---- THE LOUD GATE -----------------------------------------------------
    say("")
    say("=" * 78)
    say("ASSERTIONS  --  a partial pass is a FAIL, not a report line")
    say("=" * 78)
    say("  builders imported   : %d of %d  %s"
        % (len(imported), len(BUILDERS), imported))
    if import_failed:
        say("  builders FAILED     : %s" % import_failed)
    say("  PH kit placed       : %d of %d  (already present: %d)" % (kit_ok, len(PH_KIT), present))
    say("  actors placed       : %d new, %d already present" % (placed, present))
    if len(imported) != len(BUILDERS):
        fail("ASSERTION: only %d of %d tower meshes imported and verified"
             % (len(imported), len(BUILDERS)))
    # "0 placed" is only a failure when the level is also missing them.  On a re-run
    # every owned label is already standing, 0 new is the correct outcome, and an
    # assertion that says otherwise is the inverted-verifier shape: it reports a fault
    # where there is none.  The real question is COUNT, so that is what is asserted.
    if placed == 0 and present == 0:
        fail("ASSERTION: 0 actors placed AND 0 already present -- L_TowerNight did "
             "not change and this run must not be reported as a pass")
    now = {}
    for a in actor_sub.get_all_level_actors():
        lab = a.get_actor_label()
        if lab in OWNED:
            now[lab] = now.get(lab, 0) + 1
    missing = sorted(l for l in OWNED if now.get(l, 0) == 0)
    twice = sorted(l for l, n in now.items() if n > 1)
    say("  owned labels present : %d of %d" % (len(now), len(OWNED)))
    if missing:
        fail("ASSERTION: %d owned labels are absent from the level: %s"
             % (len(missing), missing))
    if twice:
        fail("ASSERTION: %d owned labels are present more than once: %s"
             % (len(twice), twice))
    if kit_miss:
        fail("ASSERTION: %d of %d Poly Haven kit meshes are absent, so the "
             "tower's services zone is incomplete" % (kit_miss, len(PH_KIT)))

    unreal.EditorLevelLibrary.save_current_level()
    say("placed %d actors; level saved" % placed)
    say("  labels: %s" % ", ".join(placed_labels))

    after_prot = {k: [a.get_name() for a in actor_sub.get_all_level_actors()
                      if k in a.get_name() or k in a.get_class().get_name()]
                  for k in PROTECTED}
    say("PROTECTED ACTORS AFTER : %s" % after_prot)
    for k in PROTECTED:
        if len(after_prot[k]) < len(before_prot[k]):
            fail("ASSERTION: %s went from %d to %d actors across this save"
                 % (k, len(before_prot[k]), len(after_prot[k])))

    say("")
    say("=" * 78)
    say("FINAL VERDICT (EDITOR)  --  from the real failure list, len=%d" % len(FAILURES))
    say("=" * 78)
    for f in FAILURES:
        say("  FAIL  " + f)
    say("RESULT  %s" % ("FAIL (%d)" % len(FAILURES) if FAILURES else "PASS"))
    return 1 if FAILURES else 0


def main():
    if MODE == "EDITOR":
        return run_editor()
    return run_dry()


if __name__ == "__main__":
    sys.exit(main())
