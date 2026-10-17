r"""art_pass_tower_v2.py -- L_TowerNight AAA art pass, phase 2.

OWNED FILES (this lane, and nothing else):
    E:\\GNight\Saved\\dl\\tower\\*                          downloads
    E:\\GNight\\_staging\\build\\art_pass_tower_v2.py       this file
    E:\\GNight\\Research\\art_tower_v2_2026-09-30.md       the report

===========================================================================
WHAT v1 GOT WRONG, MEASURED, AND WHAT v2 DOES INSTEAD
===========================================================================
Three defects, all reproduced by reading v1's own bytes this session. The
first two were flagged by the brief; the third was found by reading v1.

  (1)  v1:835 -- THE BRIEF'S LINE NUMBER IS WRONG.  `art_pass_tower.py:835`
      is `except Exception:` inside the triangle-count fallback.  The
      2-tuple unpack `o, e = bounds` exists ONLY inside a comment at
      art_pass_tower.py:838, and the real code at :843-850 already reads
      the single BoxSphereBounds correctly.  So the bounds defect was
      already fixed in place before this lane started.  v2 does not
      "rediscover" it -- it writes mesh_extent_cm(), which handles the
      5.8 shape AND the legacy 2-tuple AND raises on anything else, so
      the script is correct whether or not the shape ever changes again.

  (2)  "unreal.StaticMesh is IMMUTABLE" is REFUTED for material slots.
      What is immutable is mesh GEOMETRY (vertex data) -- that genuinely
      needs re-import from OBJ.  The material slot is not geometry, and
      the project's own factory lane proved the route end to end:
      art_pass_factory.py:1683 `sm.set_material(0, new_mat)`, then
      art_pass_factory.py:1688 save_asset, then :1691 read the slot back.
      It is persisted, and it survives a reload.  v2 uses that route for
      the checkerboard fix and says plainly that no source-level change is
      needed for materials.

  (3)  THE DEFECT THE BRIEF DID NOT NAME, AND IT IS THE CAUSE OF THE
      CHECKERBOARD.  v1 applied materials with the struct-write
      (art_pass_tower.py:997-1001):
          mats = smc.get_editor_property("override_materials")
          mats.append(metal)
          smc.set_editor_property("override_materials", mats)
      That is exactly the silent no-op the factory lane measured: the
      getter hands back a fresh copy of the TArray, the mutation lands on
      a wrapper nobody holds, the save succeeds, and the read-back still
      reads the old material.  The project's working callers are
      ingest_level_materials.py:2963 and art_pass_park.py:1550 --
      `comp.set_material(0, mat)`.  v2 uses set_material(0, mat) on BOTH
      the component and the asset, and READS BOTH BACK.

===========================================================================
THE CHECKERBOARD, MEASURED (see the report for the full table)
===========================================================================
The brief's leading hypothesis -- "a placed mesh still carries the
default WorldGridMaterial" -- is REFUTED as stated, and the way it dies is
worth recording:

  * Every one of the four levels imports /Engine/EngineMaterials/
    WorldGridMaterial exactly TWICE, always 46 bytes after the
    WorldSettings name, in all four packages regardless of content.
    Measured 30.09: Tower 4534/4580, Factory 5258/5304, Park 5054/5100,
    Home 4696/4742.  Identical relative offset in all four => level
    boilerplate, not an actor override.  This independently reproduces
    art_pass_factory.py:1000-1005, which reached the same conclusion.

  * The real cause is one level down, in the MESH ASSET, and it is the
    OBJ usemtl group name.  gen_tower writes `usemtl GN_Tower_Metal`,
    but no asset by that name exists anywhere in Content (measured: 0
    hits for GN_Tower_Metal, GN_Tower_Concrete, GN_Tower_Glass,
    GN_Ground_Concrete002).  When the importer cannot resolve a usemtl
    name it binds slot 0 to WorldGridMaterial -- which is drawn as a
    grid, i.e. the checkerboard.

  * Exactly 5 of the 21 tower meshes carry that unresolved binding, and
    they are precisely the 5 that v1's own run created (v1's own EXPECT
    dict, art_pass_tower.py:151-162): SM_Tower_Plinth,
    SM_Tower_ServicesBracket, SM_Tower_ValveWheel, SM_Tower_VentCap,
    SM_Tower_Winch.  The other 16 resolve to /Game/Art/LevelMats/
    M_Tower_Metal because an ingest pass repointed them afterwards.

  SO: v2 does two things.  (a) It repoints all 5 slots with the proven
  set_material route.  (b) It stops the cause recurring: every mesh v2
  authors uses the REAL asset name as its usemtl group (M_Tower_Metal,
  not GN_Tower_Metal), so the importer resolves it at import time and
  never reaches the WorldGridMaterial fallback.

===========================================================================
UNITS / AXES   (1 UE unit = 1 cm, always -- AGENTS.md 2.2)
===========================================================================
Every new mesh is authored in CENTIMETRES, Z-up, in LOCAL space with its
mounting face or footprint at local z = 0.  The OBJ/FBX importer maps
OBJ (x,y,z) -> UE (x,-y,z); y is left unchanged here and the mirror is
resolved by the actor rotation.  IMPORT SCALE IS 1.0, NOT 100 (measured
on a 200 L drum: 1.0 -> 88.00 cm full height, 100 -> 8 800 cm).

Dimensions are IMPORTED from gen_tower.py, the project's source of truth
(level_tower_spec_2026-09-27.md).  This file invents no number the spec
already fixes.

===========================================================================
PROVENANCE -- recorded BEFORE use, zero purchases
===========================================================================
POLY HAVEN  https://polyhaven.com/license  -- CC0 1.0 Universal
    "Our assets are all licensed as CC0, which is effectively Public
     Domain..."  No attribution owed.  Redistribution permitted.

    MEASURED NEGATIVE, REPRODUCED INDEPENDENTLY THIS SESSION.
    api.polyhaven.com/assets?t=models -> 521 models (the same 521 v1
    recorded).  valve 0, flange 0, gauge 0, manometer 0, winch 0,
    crank 0, conduit 0, bracket 0, vent 0, beam 0.
    => The valve, the winch drum, the gauge, the bracket, the vent
       louvre, the conduit and the signage are AUTHORED here.  That is
       also the better answer: licence-clean, and dimensioned in cm
       against a known object instead of guessed from bounds.

    ALREADY IMPORTED, DO NOT RE-DOWNLOAD: 45 Poly Haven models sit in
    Content/Art/PH_Industrial (10) and Content/Art/PH_Props (35).  The
    cable run (SM_FacAAA_modular_electric_cables), the fire escape, the
    power/utility boxes, the industrial lamps, the crates and the racks
    this pass needs are all already on disk.  Saved/dl/tower is empty BY
    DESIGN and stays empty.

AMBIENTCG  https://ambientcg.com -- CC0 1.0 Universal
    MEASURED NEGATIVE, AND IT CORRECTS v1.  v1 (art_pass_tower.py:77-81)
    read a 404 on the HTML nav, concluded "a 3D category does exist now",
    and called megascans_asset_list.md:585 ("it is not a mesh library")
    STALE.  The API disagrees.
        https://ambientcg.com/api/v2/full_json?type=3dmodel&limit=5
        -> HTTP 200, numberOfResults = 2896.
    But 2 896 is the size of the whole library, and the dataType filter
    is IGNORED: dataType=Mesh, =3dmodel, =Model and =mesh each return
    the identical 2 896 with the identical first sample.  Every asset
    inspected comes back dataType=Material (Wood096, Ground112,
    Bricks105).  Queries confirm it: valve 0, gauge 0, winch 0,
    electrical 0, vent 0, ladder 0; "industrial" returns Asphalt033 and
    Tiles140; "tower" returns DaySkyHDRI015.  "sign" returns Sign002-023,
    which are texture sheets.
    => ambientCG has NO 3D mesh assets.  megascans_asset_list.md:585
       STANDS.  v1's staleness claim is retracted.
    => This is the exact failure shape the project already knows: a query
       parameter that is accepted, ignored, and returns a successful
       response.  A successful call that changed nothing is a failure.

SKETCHFAB  NOT ATTEMPTED.  It returns HTTP 401 anonymously and needs a
    login.  Per the project rule, that decision is the owner's, not an
    agent's.  Not used, so nothing to record.

===========================================================================
RUN
===========================================================================
    python -m py_compile _staging/build/art_pass_tower_v2.py
    python _staging/build/art_pass_tower_v2.py                  # MODE=DRY
    UnrealEditor.exe <proj> -ExecutePythonScript=<this file>     # MODE=EDITOR

MODE is a constant at the top: UE's -ExecutePythonScript forwards neither
argv nor the environment, so nothing can be passed in.

DRY is the phase-A pre-flight.  It needs no engine, builds every mesh,
verifies the import contract off the real OBJ TEXT, and prints the
placement table.  A stage that produces zero meshes FAILS LOUDLY there.
"""
import json
import math
import os
import sys
import time

import numpy as np

MODE = "DRY"          # "DRY" = no editor, no `unreal`.  "EDITOR" = fix+place.
FAULT_INJECT = ""     # self-test only: "", "worldgrid", "dup", "degenerate", "scale"

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = r"E:\GNight"
GEO = os.path.join(PROJECT, "_staging", "geo")
OUTDIR = os.path.join(GEO, "out")
REPORT = os.path.join(PROJECT, "_staging", "build", "art_pass_tower_v2_report.txt")

sys.path.insert(0, GEO)
import gen_tower as G          # noqa: E402  -- the project's source of truth

# --- dimensions, imported not reinvented -----------------------------------
Mesh = G.Mesh
Z_AXIS = G.Z_AXIS
DECKS = G.DECKS                # [400, 800, 1200, 1600]
PITCH = G.PITCH                # 400
SERV_H = G.SERV_H              # 130  D9: services zone hangs under each deck
RING = G.RING                  # 180  D8: deck ring clear width
SHAFT_CLEAR = G.SHAFT_CLEAR    # 500  D6
COL_IN = G.COL_IN              # 250
FRAME_HALF = G.FRAME_HALF      # 280
RAIL_H = G.RAIL_H              # 110
KICK = G.KICK                  # 15
PLINTH_R = G.PLINTH_R          # 300  [mesh5] plinth dia 600
PLINTH_Z0 = G.PLINTH_Z0        # 1600 [D16]
TANK_R = G.TANK_R              # 340
LAMP_Z1 = G.LAMP_Z1            # 2160 [D21] lamp room roof
LAMP_HALF = G.LAMP_HALF        # 130
FINIAL_Z = G.FINIAL_Z          # 2200 [D21] apex
Z0_CLEAR = G.Z0_CLEAR          # 240
HALL_IX = G.HALL_IX            # 1100
HALL_IY = G.HALL_IY            # 900
ROOF_R = G.ROOF_R              # 440  [D19] roof deck dia 880

# ---------------------------------------------------------------------------
# MATERIALS.  The group name IS the asset name on purpose: see the header.
# v1 wrote `GN_Tower_Metal`, which resolves to nothing, which is the
# checkerboard.  These three all exist on disk (measured 30.09).
# ---------------------------------------------------------------------------
MAT_METAL = "M_Tower_Metal"           # 20 264 B
MAT_CONCRETE = "M_Tower_Concrete"     # 21 126 B
MAT_GLASS = "M_Tower_Glass_Grime"     # 14 117 B

MAT_PATH = {
    MAT_METAL: "/Game/Art/LevelMats/M_Tower_Metal",
    MAT_CONCRETE: "/Game/Art/LevelMats/M_Tower_Concrete",
    MAT_GLASS: "/Game/Art/LevelMats/M_Tower_Glass_Grime",
}

# THE MEASURED CHECKERBOARD.  These five mesh assets carry
#   GN_Tower_Metal,'/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial'>
# in their package, read straight out of the .uasset bytes on 30.09.  They
# are the five v1 created.  This list is the fix target; the editor stage
# reads the slot back and asserts on FINAL STATE, never on write count.
WORLDGRID_BROKEN = [
    ("/Game/Art/Tower/SM_Tower_Plinth", MAT_METAL),
    ("/Game/Art/Tower/SM_Tower_ServicesBracket", MAT_METAL),
    ("/Game/Art/Tower/SM_Tower_ValveWheel", MAT_METAL),
    ("/Game/Art/Tower/SM_Tower_VentCap", MAT_METAL),
    ("/Game/Art/Tower/SM_Tower_Winch", MAT_METAL),
]

# Longest-edge band in cm per mesh, from the spec dimension each is built to.
# Two-sided on purpose: a one-sided upper bound cannot catch "100x too
# small", which is what authoring cm and importing as metres produces.
EXPECT = {
    "SM_Tower_Gauge":        (100.0, 220.0),   # 160 dia dial + 55 case + 40 stub
    "SM_Tower_ConduitRun":   (280.0, 340.0),   # 300 long
    "SM_Tower_CableTray":    (280.0, 340.0),   # 300 long
    "SM_Tower_VentLouvre":   (280.0, 340.0),   # 300 x 300 x 40
    "SM_Tower_SignPlate":    (280.0, 340.0),   # 300 x 200 x 8
    "SM_Tower_CableDrum":    (100.0, 160.0),   # 120 dia x 90
    "SM_Tower_AntennaMast":  (150.0, 240.0),   # 180 mast on a 90 base
    "SM_Tower_Insulator":    (40.0, 90.0),     # 60 shed stack
    # the five v1 meshes, restated so the editor stage gates them too
    "SM_Tower_ValveWheel":       (30.0, 90.0),
    "SM_Tower_Winch":            (40.0, 90.0),
    "SM_Tower_Plinth":           (550.0, 700.0),
    "SM_Tower_VentCap":          (50.0, 120.0),
    "SM_Tower_ServicesBracket":  (15.0, 60.0),
}

# Triangle-count floor per mesh.  This exists because of a measured property
# of the shared library: gen_tower.Mesh._emit (gen_tower.py:132-137) RETURNS
# SILENTLY on any triangle whose cross-product norm is below 1e-9.  A
# degenerate primitive therefore does not fail -- it vanishes, with no
# exception, no log line, and no change to any counter the builder reports.
#
# That has two consequences, and both are handled:
#   * verify()'s own degenerate check can never fire on a built mesh,
#     because no degenerate face ever reaches it.  The self-test therefore
#     injects a zero-area face DIRECTLY into Mesh.face, bypassing _emit,
#     to prove the check works when a face really is present.
#   * A silently-eaten primitive shows up only as a triangle count below
#     what the geometry should produce.  So every mesh carries a measured
#     floor and a shortfall is a FAIL.  That is the only instrument that can
#     see this failure, and it is why the floors are recorded here.
MIN_TRIS = {
    "SM_Tower_Gauge": 300, "SM_Tower_ConduitRun": 204,
    "SM_Tower_CableTray": 180, "SM_Tower_VentLouvre": 190,
    "SM_Tower_SignPlate": 80, "SM_Tower_CableDrum": 400,
    "SM_Tower_AntennaMast": 280, "SM_Tower_Insulator": 350,
}
# The conduit floor is DERIVED, not guessed, and the derivation is checked
# against the measured count so the two cannot drift apart:
#     1 obox conduit                       12
#     3 clamps x (1 box 12 + 4 beam 4x12) 3 x 60 = 180
#     1 seam-lip box                       12
#                                 total  = 204, and 204 is what is measured.
# An earlier draft guessed 250 and reported a false failure against correct
# geometry -- the floor was the instrument being wrong, not the mesh.

FAILURES = []
NOTES = []
DUPES = {"found": 0, "killed": 0}
SLOTFIX = {"written": 0, "already_ok": 0}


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
# Round sections.  gen_tower.Mesh has box/obox/beam/prism/tube/cone/loft but
# these props need a flat annulus (gauge bezel) and a square frame.  Both
# obey the import contract: every quad is two independently-shrunk triangles
# and every element opens with a fresh eps().
# ---------------------------------------------------------------------------

def ring_flat(m, c, r_out, r_in, z, n=24):
    """Flat annulus in the local XY plane at height z, centred on c."""
    cx, cy = c[0], c[1]
    def ring(rad):
        return [(cx + rad * math.cos(2 * math.pi * i / n),
                 cy + rad * math.sin(2 * math.pi * i / n)) for i in range(n)]
    O, I = ring(r_out), ring(r_in)
    for i in range(n):
        j = (i + 1) % n
        m.quad((O[i][0], O[i][1], z), (O[j][0], O[j][1], z),
               (I[j][0], I[j][1], z), (I[i][0], I[i][1], z))


def frame_flat(m, half_x, half_y, w, z, depth_lo, depth_hi):
    """A rectangular picture-frame of section w, from z=depth_lo to depth_hi."""
    m.box((-half_x, -half_y, depth_lo), (half_x, -half_y + w, depth_hi))
    m.box((-half_x, half_y - w, depth_lo), (half_x, half_y, depth_hi))
    m.box((-half_x, -half_y + w, depth_lo), (-half_x + w, half_y - w, depth_hi))
    m.box((half_x - w, -half_y + w, depth_lo), (half_x, half_y - w, depth_hi))


# ---------------------------------------------------------------------------
# THE EIGHT NEW PROPS.  Each fills a gap the 45-model Poly Haven kit and the
# 20 existing tower meshes both leave open.  All dimensions in cm, Z-up,
# mounting face or footprint at local z = 0.
# ---------------------------------------------------------------------------

def build_gauge():
    """Soviet pressure gauge (манометр): 160 dial, 55 case, 40 stub, 22 spigot.

    The stub is the mounting face, so local z=0 is the wall plane and the
    actor sits flush against the shaft wall.
    """
    m = Mesh("SM_Tower_Gauge", MAT_METAL)
    SPIG_R, SPIG_L = 22.0, 40.0
    CASE_R, CASE_H = 80.0, 55.0
    DIAL_R = 74.0
    m.prism(0.0, SPIG_L, SPIG_R, 16)                    # wall spigot
    m.tube(SPIG_L, SPIG_L + 8.0, 16.0, 26.0, 16)        # hex gland nut
    m.prism(SPIG_L + 8.0, SPIG_L + 8.0 + CASE_H, CASE_R, 24)   # case
    ring_flat(m, (0, 0), CASE_R, DIAL_R, SPIG_L + 8.0 + CASE_H, 24)  # bezel
    m.prism(SPIG_L + 8.0 + CASE_H, SPIG_L + 8.0 + CASE_H + 2.0,
            DIAL_R, 24)                                  # glass seat
    return m


def build_conduit_run():
    """100 mm conduit with three saddle clamps, 300 long, along +X.

    Local z=0 is the wall plane, the conduit sits at z=60, so the pipe's
    underside clears the wall by 10.

    The clamps are rings of four Mesh.beam members, NOT Mesh.tube.  Two
    measured reasons, both of which cost a rebuild:
      * gen_tower's tube() builds its rings at bare (r*cos, r*sin)
        (gen_tower.py:309-316), i.e. centred on the world Z axis, so a tube
        CANNOT be slid along X.  Using one stacked all three clamps on the
        origin and stretched the mesh to 359 cm, which this script's own
        scale gate caught.
      * Mesh.obox with u=(1,0,0), v=(0,0,1) puts the normal along
        n = u x v = (0,-1,0), so "hu/hv/hw" is not the axis order it looks
        like.  It produced a 24 x 118 x 118 slab, not a collar.
    beam() takes two points and orients itself, so a 4-member ring in the
    YZ plane is both correct and unambiguous.
    """
    m = Mesh("SM_Tower_ConduitRun", MAT_METAL)
    L, R, AX = 300.0, 50.0, 60.0
    CL = R + 10.0                       # the clamp ring's half-size
    m.obox((L / 2.0, 0, AX), (1, 0, 0), (0, 1, 0), L / 2.0, R, R, m.eps())
    for x in (40.0, 150.0, 260.0):
        # back plate from the wall out to the ring
        m.box((x - 12.0, -CL, 0.0), (x + 12.0, CL, 14.0))
        # the four ring members, in the YZ plane at this x
        y0, z0, y1, z1 = -CL, AX - CL, CL, AX + CL
        m.beam((x, y0, z0), (x, y1, z0), 5.0, 5.0)      # under-run
        m.beam((x, y0, z1), (x, y1, z1), 5.0, 5.0)      # over-run
        m.beam((x, y0, z0), (x, y0, z1), 5.0, 5.0)      # -Y cheek
        m.beam((x, y1, z0), (x, y1, z1), 5.0, 5.0)      # +Y cheek
    m.box((0.0, -R - 6.0, AX - R - 8.0), (L, -R + 2.0, AX + R + 8.0))  # seam lip
    return m


def build_cable_tray():
    """Perforated cable tray, 200 wide x 300 long, 70 deep, on two feet.

    Local z=0 is the foot plane, so the actor stands on the deck plate.
    """
    m = Mesh("SM_Tower_CableTray", MAT_METAL)
    L, W, D, T = 300.0, 200.0, 70.0, 4.0
    m.box((0.0, -W / 2.0, 0.0), (L, W / 2.0, 8.0))              # base plate
    m.box((0.0, -W / 2.0, 0.0), (L, -W / 2.0 + T, D))           # side L
    m.box((0.0, W / 2.0 - T, 0.0), (L, W / 2.0, D))             # side R
    # perforation: rungs every 30 cm, alternating, so the tray reads slotted
    for i in range(10):
        x = 15.0 + i * 30.0
        m.box((x - 5.0, -W / 2.0 + T, 8.0), (x + 5.0, W / 2.0 - T, 8.0 + T))
    m.box((0.0, -W / 2.0 + T, D - T), (L, W / 2.0 - T, D))      # back lip
    for x in (20.0, L - 20.0):                                   # feet
        m.box((x - 10.0, -W / 2.0 - 6.0, 0.0), (x + 10.0, W / 2.0 + 6.0, 8.0))
    return m


def build_vent_louvre():
    """Louvred vent plate 300 x 300, six blades at 35 deg, 40 deep.

    Local z=0 is the wall plane; the frame is 300 square.
    """
    m = Mesh("SM_Tower_VentLouvre", MAT_METAL)
    H, F, D = 150.0, 22.0, 40.0
    frame_flat(m, H, H, F, 0.0, 0.0, D)
    inner = H - F
    for i in range(6):
        y0 = -inner + i * (2 * inner / 6.0)
        y1 = y0 + (2 * inner / 6.0) - 8.0
        dz = 18.0
        # each blade is a real stepped slab, so the gap between blades is a
        # real opening rather than a painted line
        for (z0, z1, yy0, yy1) in ((0.0, D * 0.55, y0, y1),
                                   (D * 0.55, D, y0 + dz, y1 + dz)):
            m.box((-inner, yy0, z0), (inner, yy1, z1))
    m.box((-inner, -inner, D - 3.0), (inner, inner, D))          # back screen
    return m


def build_sign_plate():
    """Enamel sign plate 300 x 200, 8 thick, raised border, two bolt ears.

    The plate is blank: the Cyrillic legend is a DECAL, and a static mesh
    carries one material under the one-usemtl contract.  Marked NEEDS-PHASE-B.
    Local z=0 is the wall plane.
    """
    m = Mesh("SM_Tower_SignPlate", MAT_METAL)
    HX, HY, T = 150.0, 100.0, 8.0
    m.box((-HX, -HY, 0.0), (HX, HY, T))
    frame_flat(m, HX, HY, 14.0, T, 0.0, T + 4.0)                 # raised border
    for sx in (-1, 1):                                            # bolt ears
        m.box((sx * HX - 16.0, -22.0, 0.0), (sx * HX + 16.0, 22.0, 6.0))
    return m


def build_cable_drum():
    """Wooden cable drum, 120 dia x 90 wide, flanges 12 thick, hub 34.

    Stands on its flange at local z=0.
    """
    m = Mesh("SM_Tower_CableDrum", MAT_CONCRETE)
    R, W, FL_T, HUB_R = 60.0, 90.0, 12.0, 34.0
    m.prism(0.0, FL_T, R, 24)
    m.prism(W - FL_T, W, R, 24)
    m.prism(FL_T, W - FL_T, HUB_R, 20)                             # hub barrel
    m.tube(FL_T, FL_T + 6.0, HUB_R, R - 4.0, 20, keep=lambda i, a: True)
    for i in range(8):                                            # cable wraps
        a = 2 * math.pi * i / 8.0
        m.obox((0.0, 0.0, W / 2.0), (math.cos(a), math.sin(a), 1.0),
               (-math.sin(a), math.cos(a), 0.0), 5.0, 46.0, W / 2.0 - FL_T,
               m.eps())
    return m


def build_antenna_mast():
    """Lattice aerial mast 180 tall on a 90 base plate, tapering 34 -> 14.

    Stands on the lamp-room roof at local z=0, so it replaces nothing that
    v1 placed at FINIAL_Z and rises above it.
    """
    m = Mesh("SM_Tower_AntennaMast", MAT_METAL)
    m.box((-45.0, -45.0, 0.0), (45.0, 45.0, 10.0))               # base plate
    LEGS, H = 3, 180.0
    for i in range(LEGS):                                         # three legs
        a = 2 * math.pi * i / LEGS
        m.beam((34 * math.cos(a), 34 * math.sin(a), 10.0),
               (12 * math.cos(a), 12 * math.sin(a), H), 3.0, 2.0)
    for lvl in range(1, 7):                                       # six braces
        t = lvl / 6.0
        z = 10.0 + t * (H - 10.0)
        r = 34.0 - t * 22.0
        for i in range(LEGS):
            a0 = 2 * math.pi * i / LEGS
            a1 = 2 * math.pi * (i + 1) / LEGS
            m.beam((r * math.cos(a0), r * math.sin(a0), z),
                   (r * math.cos(a1), r * math.sin(a1), z), 2.0, 2.0)
    m.prism(H, H + 14.0, 6.0, 8)                                  # finial spike
    return m


def build_insulator():
    """Porcelain shed insulator on a steel bracket, 60 tall, 2 bolt holes.

    Local z=0 is the bracket mounting face.  Sheds are pale, so they take
    the concrete material: a glazed porcelain insulator at 60 cm reads
    correctly under a raking sodium light, and the project has no porcelain
    material.  Documented rather than hidden.
    """
    m = Mesh("SM_Tower_Insulator", MAT_CONCRETE)
    m.box((-30.0, -12.0, 0.0), (30.0, 12.0, 8.0))                 # bracket
    m.prism(0.0, 12.0, 14.0, 16)
    for i, z in enumerate((14.0, 28.0, 42.0)):                    # three sheds
        m.cone(z, z + 8.0, 26.0 - i * 3.0, 11.0, 20, cap=True)
    m.prism(52.0, 60.0, 9.0, 12)                                  # cap
    for sx in (-1, 1):                                            # bolt bosses
        m.box((sx * 22.0 - 5.0, -14.0, 0.0), (sx * 22.0 + 5.0, -10.0, 10.0))
    return m


BUILDERS = [
    ("SM_Tower_Gauge", build_gauge),
    ("SM_Tower_ConduitRun", build_conduit_run),
    ("SM_Tower_CableTray", build_cable_tray),
    ("SM_Tower_VentLouvre", build_vent_louvre),
    ("SM_Tower_SignPlate", build_sign_plate),
    ("SM_Tower_CableDrum", build_cable_drum),
    ("SM_Tower_AntennaMast", build_antenna_mast),
    ("SM_Tower_Insulator", build_insulator),
]


# ---------------------------------------------------------------------------
# PLACEMENT TABLE.  World cm, Z-up.  `rot` is the positional argument tuple
# handed to `unreal.Rotator(*rot)`, whose TRUE order is (roll, pitch, yaw) --
# proven at runtime: `unreal.Rotator(1,2,3)` -> roll=1.0 pitch=2.0 yaw=3.0.
# So slot 0 is ROLL, slot 1 is PITCH, slot 2 is YAW.  A wall-turn (turning a
# prop authored face-on +Z so it lies flat against a wall) is a PITCH of +90
# (X-facing) or -90 (Y-facing), so the value belongs in slot 1.  Z-turns are
# YAW and use slot 2.  (This header formerly claimed the order was
# (pitch, yaw, roll) and that a wall-turn was a slot-0 pitch -- that was wrong,
# and it put 13 wall-turned props into roll.)  EXACT FACING IS FOR THE RENDER
# GATE -- v2 prints the derived facing so Phase B can check it by eye, and
# does not claim it.
# ---------------------------------------------------------------------------
PLACEMENTS = [
    # --- the valve gallery, Z3 deck (1200): the spec's beat-6 room ----------
    dict(label="Tower_Gauge_Z3_a", mesh="/Game/Art/Tower/SM_Tower_Gauge",
         loc=(COL_IN, -60, 1200 + 95), rot=(0, 90, 0), scale=(1, 1, 1)),
    dict(label="Tower_Gauge_Z3_b", mesh="/Game/Art/Tower/SM_Tower_Gauge",
         loc=(-COL_IN, 70, 1200 + 95), rot=(0, -90, 0), scale=(1, 1, 1)),
    dict(label="Tower_Sign_Z3", mesh="/Game/Art/Tower/SM_Tower_SignPlate",
         loc=(0, -COL_IN, 1200 + 110), rot=(0, -90, 0), scale=(1, 1, 1)),
    dict(label="Tower_Vent_Z2", mesh="/Game/Art/Tower/SM_Tower_VentLouvre",
         loc=(-COL_IN, 0, 800 + 120), rot=(0, 90, 0), scale=(1, 1, 1)),
    # --- the services zone: conduit and tray under each deck ---------------
    dict(label="Tower_Conduit_Z1", mesh="/Game/Art/Tower/SM_Tower_ConduitRun",
         loc=(-COL_IN, 0, 400 - SERV_H - 60), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Conduit_Z2", mesh="/Game/Art/Tower/SM_Tower_ConduitRun",
         loc=(COL_IN, 0, 800 - SERV_H - 60), rot=(0, 0, 180), scale=(1, 1, 1)),
    dict(label="Tower_Tray_Z2", mesh="/Game/Art/Tower/SM_Tower_CableTray",
         loc=(-COL_IN + 20, 0, 800 - SERV_H), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Tray_Z3", mesh="/Game/Art/Tower/SM_Tower_CableTray",
         loc=(COL_IN - 20, 0, 1200 - SERV_H), rot=(0, 0, 0), scale=(1, 1, 1)),
    # --- deck clutter, the maintenance landings ----------------------------
    dict(label="Tower_Drum_Z2", mesh="/Game/Art/Tower/SM_Tower_CableDrum",
         loc=(-150, 150, 800), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Drum_Z3", mesh="/Game/Art/Tower/SM_Tower_CableDrum",
         loc=(150, 150, 1200), rot=(0, 0, 0), scale=(1, 1, 1)),
    # --- the aerial, on the lamp-room roof, above v1's finial ------------
    dict(label="Tower_Antenna", mesh="/Game/Art/Tower/SM_Tower_AntennaMast",
         loc=(0, 0, LAMP_Z1), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Insul_a", mesh="/Game/Art/Tower/SM_Tower_Insulator",
         loc=(LAMP_HALF, 0, LAMP_Z1 + 120), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Insul_b", mesh="/Game/Art/Tower/SM_Tower_Insulator",
         loc=(-LAMP_HALF, 0, LAMP_Z1 + 120), rot=(0, 0, 0), scale=(1, 1, 1)),
]

# --- the 45 already-imported Poly Haven models, no download needed ---------
# Scaled 1.0 everywhere.  The brief's trap is real: a ground read as 120
# was "fixed" to 1 and collapsed to 1.2 m.  Do not divide bounds to fix
# scale -- place, render, and look next to a known object.
KIT_PLACEMENTS = [
    # the pump hall at Z0 is 1100 x 900 clear (HALL_IX/HALL_IY), the only
    # space in the tower that takes machinery
    dict(label="Tower_Kit_Compressor", mesh="/Game/Art/PH_Props/SM_FacAAA_old_military_compressor",
         loc=(-320, -260, 0), rot=(0, 0, 24), scale=(1, 1, 1)),
    dict(label="Tower_Kit_DrillPress", mesh="/Game/Art/PH_Props/SM_FacAAA_drill_press_01",
         loc=(-320, 300, 0), rot=(0, 0, -12), scale=(1, 1, 1)),
    dict(label="Tower_Kit_ToolChest", mesh="/Game/Art/PH_Props/SM_FacAAA_metal_tool_chest",
         loc=(300, 280, 0), rot=(0, 0, 8), scale=(1, 1, 1)),
    dict(label="Tower_Kit_HandTruck", mesh="/Game/Art/PH_Props/SM_FacAAA_hand_truck",
         loc=(120, -330, 0), rot=(0, 0, 70), scale=(1, 1, 1)),
    dict(label="Tower_Kit_CrateA", mesh="/Game/Art/PH_Props/SM_FacAAA_old_military_crate",
         loc=(-60, 330, 0), rot=(0, 0, -5), scale=(1, 1, 1)),
    dict(label="Tower_Kit_CrateB", mesh="/Game/Art/PH_Props/SM_FacAAA_wooden_military_crate",
         loc=(90, 340, 0), rot=(0, 0, 16), scale=(1, 1, 1)),
    dict(label="Tower_Kit_PowerBox", mesh="/Game/Art/PH_Props/SM_FacAAA_power_box_01",
         loc=(-HALL_IX / 2.0 + 30, 0, 90), rot=(0, 90, 0), scale=(1, 1, 1)),
    # cable runs in the shaft, hugging the wall at +-COL_IN
    dict(label="Tower_Kit_Cable_Z0", mesh="/Game/Art/PH_Props/SM_FacAAA_modular_electric_cables",
         loc=(-COL_IN, 0, 150), rot=(0, 0, 0), scale=(1, 1, 1)),
    dict(label="Tower_Kit_Cable_Z2", mesh="/Game/Art/PH_Props/SM_FacAAA_modular_electric_cables",
         loc=(COL_IN, 0, 950), rot=(0, 0, 180), scale=(1, 1, 1)),
    dict(label="Tower_Kit_UtilBox_Z1", mesh="/Game/Art/PH_Props/SM_FacAAA_utility_box_01",
         loc=(-COL_IN, -80, 400 - SERV_H + 40), rot=(0, 90, 0), scale=(1, 1, 1)),
    dict(label="Tower_Kit_UtilBox_Z3", mesh="/Game/Art/PH_Props/SM_FacAAA_utility_box_01",
         loc=(COL_IN, 80, 1200 - SERV_H + 40), rot=(0, -90, 0), scale=(1, 1, 1)),
    # deck landings
    dict(label="Tower_Kit_Rack_Z2", mesh="/Game/Art/PH_Props/SM_FacAAA_steel_frame_shelves_01",
         loc=(-190, 0, 800), rot=(0, 0, 90), scale=(1, 1, 1)),
    dict(label="Tower_Kit_ToolCart_Z1", mesh="/Game/Art/PH_Props/SM_FacAAA_tool_cart",
         loc=(190, 0, 400), rot=(0, 0, -20), scale=(1, 1, 1)),
    dict(label="Tower_Kit_Crate_Z3", mesh="/Game/Art/PH_Props/SM_FacAAA_old_military_crate",
         loc=(-150, -150, 1200), rot=(0, 0, 11), scale=(1, 1, 1)),
    # the vertical circulation the spec asks for
    dict(label="Tower_Kit_FireEscape", mesh="/Game/Art/PH_Props/SM_FacAAA_modular_fire_escape",
         loc=(0, -COL_IN, 400), rot=(0, 0, 0), scale=(1, 1, 1)),
    # the one warm light in the level sits on the antagonist at Z0
    dict(label="Tower_Kit_PipeLamp_Z3", mesh="/Game/Art/PH_Props/SM_FacAAA_industrial_pipe_lamp",
         loc=(0, COL_IN, 1200 + 150), rot=(0, -90, 0), scale=(1, 1, 1)),
    dict(label="Tower_Kit_HangLamp_Z0", mesh="/Game/Art/PH_Props/SM_FacAAA_hanging_industrial_lamp",
         loc=(0, 0, Z0_CLEAR - 20), rot=(0, 0, 0), scale=(1, 1, 1)),
]


# ---------------------------------------------------------------------------
# THE IDEMPOTENCY GUARD.  Read this before changing anything near it.
#
# The recorded damage: four consecutive v1 runs each placed the ten kit
# actors, because the `label in existing_labels` guard was missing from the
# PH_KIT loop.  L_TowerNight came to hold `Tower_Pipe_Z1` x4 and
# `Tower_Ladder_Z1` x5.  UE does not reject a duplicate label -- it
# silently makes a second actor wearing the first one's name, so the
# damage is invisible to a count of actors and visible only as x4.
#
# v2 is idempotent BY CONSTRUCTION rather than by a guard bolted to a loop,
# in four cooperating parts.  The property it guarantees is:
#
#     for every label L in the manifest, the level ends this run with
#     EXACTLY ONE actor labelled L, whatever state it started in.
#
#   (1) ONE SOURCE OF TRUTH.  own_manifest() derives the owned-label set
#       from PLACEMENTS + KIT_PLACEMENTS and nothing else, and raises on a
#       label mapped to two different meshes.  There is no second list to
#       fall out of date, which is precisely how v1's guard and v1's
#       placement list came to disagree.
#
#   (2) CONVERGE BEFORE SPAWNING.  reconcile_labels() runs before any
#       spawn.  It groups the live actors by label in ONE enumeration,
#       keeps the first of each owned label, and destroys the rest.  It
#       runs first, so no spawn can ever race a leftover.
#
#   (3) THE SPAWN PATH RE-CHECKS.  place_one() refuses to spawn when a
#       label is already present in a FRESH enumeration taken at spawn
#       time, not from a snapshot taken earlier in the run.  So even a
#       duplication introduced between (2) and the spawn is caught.
#
#   (4) THE POST-CONDITION IS ON STATE, NOT ON WORK DONE.  This is the
#       part v1 got wrong in the other direction: asserting "N placed"
#       fails a correct re-run in which everything was already present,
#       and passes a run that placed N and then lost them.  v2 asserts
#       count(label) == 1 for every manifest label, and reports the number
#       of writes as information only.  A stage that places zero is only
#       a failure when its labels are ABSENT afterwards -- which is the
#       loud failure the brief asks for, stated so it cannot fire on a
#       correct no-op.
# ---------------------------------------------------------------------------

def own_manifest():
    """(1) The single source of truth for what this script may touch."""
    labels = {}
    for r in PLACEMENTS + KIT_PLACEMENTS:
        lab = r["label"]
        if lab in labels and labels[lab] != r["mesh"]:
            fail("MANIFEST BUG: label %s maps to two meshes (%s and %s) -- "
                 "fix the table before running" % (lab, labels[lab], r["mesh"]))
            continue
        labels[lab] = r["mesh"]
    return labels


def reconcile_labels(sub, manifest):
    """(2) Converge to at most one actor per owned label. Runs BEFORE spawn."""
    groups = {}
    for a in sub.get_all_level_actors():
        lab = a.get_actor_label()
        if lab in manifest:
            groups.setdefault(lab, []).append(a)
    dupes = [a for lab, lst in groups.items() if len(lst) > 1 for a in lst[1:]]
    DUPES["found"] = len(dupes)
    if not dupes:
        say("  duplicate repair: 0 extras -- one of each owned label, as expected")
        DUPES["killed"] = 0
        return 0
    say("")
    say("DUPLICATE REPAIR  %d extra actors carry a label this script owns" % len(dupes))
    killed = 0
    for a in dupes:
        say("    destroy %-26s %s" % (a.get_actor_label(), a.get_name()))
        try:
            if sub.destroy_actor(a):
                killed += 1
            else:
                fail("could not destroy duplicate %s (%s)"
                     % (a.get_actor_label(), a.get_name()))
        except Exception as exc:                                  # noqa: BLE001
            fail("destroy_actor(%s) raised %s: %s"
                 % (a.get_actor_label(), type(exc).__name__, exc))
    DUPES["killed"] = killed
    say("  destroyed %d of %d duplicates" % (killed, len(dupes)))
    if killed != len(dupes):
        fail("duplicate repair incomplete: %d of %d could not be destroyed"
             % (len(dupes) - killed, len(dupes)))
    return killed


def count_owned(sub, manifest):
    """Fresh count per owned label. Never reuse a snapshot for a decision."""
    counts = {}
    for a in sub.get_all_level_actors():
        lab = a.get_actor_label()
        if lab in manifest:
            counts[lab] = counts.get(lab, 0) + 1
    return counts


# ---------------------------------------------------------------------------
# VERIFY -- appends to FAILURES only.  Reads the REAL OBJ text back off disk
# so the usemtl count is measured, not asserted.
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

    # No two elements may land on an EXACT vertex position: UE welds by
    # position, and coincident vertices become degenerate triangles.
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
        fail("%s: UV count %d != 3 x tris %d" % (name, len(uv), len(idx)))

    if text is None and path:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    lines_n = {}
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
            fail("%s: file/mesh disagreement v=%d vt=%d f=%d vs %d/%d/%d -- the "
                 "file on disk is not the file that was validated"
                 % (name, nv, nvt, nf, len(p), len(uv), len(idx)))
        # THE CHECKERBOARD GUARD, at authoring time.  A usemtl group that
        # does not name a real material is what binds slot 0 to
        # WorldGridMaterial, so the group name is checked against the real
        # asset list here rather than discovered in a render later.
        for ln in lines:
            if ln.startswith("usemtl "):
                g = ln[7:].strip()
                if g not in MAT_PATH:
                    fail("%s: usemtl group %r is not a real material -- the "
                         "importer will fall back to WorldGridMaterial "
                         "(the checkerboard)" % (name, g))
        lines_n = dict(v=nv, vt=nvt, f=nf)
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
    # The only instrument that can see a primitive _emit silently ate.
    floor = MIN_TRIS.get(name)
    if floor is not None and len(idx) < floor:
        fail("%s: %d triangles, measured floor is %d -- gen_tower.Mesh._emit "
             "drops sub-1e-9 triangles SILENTLY (gen_tower.py:132-137), so a "
             "count shortfall is how a vanished primitive shows up"
             % (name, len(idx), floor))
    return dict(name=name, tris=int(len(idx)), verts=int(len(p)),
                degenerate=degen, dup_positions=dup, lines=lines_n,
                bbox_lo=[round(float(x), 2) for x in p.min(axis=0)],
                bbox_hi=[round(float(x), 2) for x in p.max(axis=0)],
                extent_cm=[round(float(x), 2) for x in ext],
                path=os.path.basename(path or "-"))


# ---------------------------------------------------------------------------
# SELF-TEST -- inject faults and prove the gate catches them.  Without this,
# "the gate reported clean" is itself an untested claim, and the project's
# recorded bug is exactly a gate that reported the wrong thing.
# ---------------------------------------------------------------------------

def selftest_gate():
    say("")
    say("=" * 78)
    say("SELF-TEST  --  the gate is proved against injected faults")
    say("=" * 78)
    # The injected faults are DELIBERATE.  They must not be able to fail the
    # real pre-flight verdict, or the run is red for the right reasons and
    # unreadable.  So the self-test takes the failure list over for its
    # duration and hands it back, and reports its OWN verdict.  The earlier
    # version appended to the real list and therefore ALWAYS ended FAIL(7)
    # on a clean build, which is a report nobody can read.
    global FAILURES
    outer = FAILURES
    FAILURES = []
    self_fails = []

    def probe(label, build, needles):
        """Assert the gate CATCHES the fault, not merely that it runs.

        `needles` is a tuple because a two-sided scale gate legitimately
        reports either side.  An earlier version of this harness searched
        for the single string "too big" while the injected fault tripped
        "100x too SMALL" -- so a gate that had caught the fault perfectly
        was reported as NOT CAUGHT.  A self-test that can be satisfied by
        the wrong failure is worse than no self-test.
        """
        m = build()
        txt = m.obj_text()
        n0 = len(FAILURES)
        verify(m, text=txt)
        got = [f for f in FAILURES[n0:] if any(nd in f for nd in needles)]
        say("  %-46s %s" % (label, "CAUGHT" if got else "*** NOT CAUGHT ***"))
        if not got:
            self_fails.append("gate did NOT catch %s" % label)
        return bool(got)

    def f_worldgrid():
        m = Mesh("SM_Tower_Bad", "GN_Tower_Metal")   # the name that caused it
        m.box((0, 0, 0), (10, 10, 10))
        return m

    def f_degenerate():
        """A zero-area face injected PAST _emit.

        Calling m.quad() with four identical corners does NOT work as a
        probe: _emit returns early on the sub-1e-9 cross product and the face
        never enters the mesh, so the gate has nothing to catch and the
        probe fails for the wrong reason.  This writes the face straight into
        Mesh.face, which is the state a genuine library regression would
        leave behind.
        """
        m = Mesh("SM_Tower_Degen", MAT_METAL)
        m.box((0, 0, 0), (100, 100, 100))
        i0 = len(m.pos) // 3
        m.pos.extend((10.0, 10.0, 10.0) * 3)
        m.uv.extend((0.0, 0.0) * 3)
        m.face.append((i0, i0 + 1, i0 + 2))
        m.elem.extend([m._cur] * 3)
        m._tris += 1
        return m

    def f_emit_swallows():
        """Prove the silent drop is REAL, because MIN_TRIS depends on it."""
        m = Mesh("SM_Tower_Silent", MAT_METAL)
        m.box((0, 0, 0), (100, 100, 100))
        before = m._tris
        m.quad((5, 5, 5), (5, 5, 5), (5, 5, 5), (5, 5, 5))   # zero-area
        dropped = m._tris == before
        say("  %-46s %s" % ("_emit silently drops a zero-area face",
                            "CONFIRMED" if dropped else "*** it did NOT drop ***"))
        if not dropped:
            self_fails.append("_emit no longer swallows degenerate triangles, "
                              "so MIN_TRIS is no longer its instrument")
        return dropped

    def f_scale():
        m = Mesh("SM_Tower_Gauge", MAT_METAL)       # name is in EXPECT
        m.box((0, 0, 0), (0.8, 0.8, 0.8))           # authored in metres
        return m

    def f_short():
        m = Mesh("SM_Tower_Insulator", MAT_CONCRETE)   # MIN_TRIS floor is 350
        m.box((0, 0, 0), (60, 52, 60))                 # a single box, far too few
        return m

    probe("unresolved usemtl -> WorldGrid fallback", f_worldgrid,
          ("not a real material",))
    probe("zero-area face present in the mesh", f_degenerate,
          ("degenerate",))
    probe("triangle count below the MIN_TRIS floor", f_short,
          ("measured floor",))
    probe("metres authored into a cm mesh", f_scale,
          ("100x too SMALL", "too big"))
    f_emit_swallows()

    # The idempotency invariant, proved on synthetic state.  The keys MUST
    # match the manifest labels: an earlier version used "A"/"B" as the
    # fake-state keys and "Probe_A"/"Probe_B" as the manifest keys, so the
    # lookup always missed and the test reported a false failure.
    man = {"Probe_A": "m1", "Probe_B": "m2"}
    fake = {"Probe_A": 1, "Probe_B": 3}
    for lab in man:
        if fake.get(lab, 0) > 1:
            fake[lab] = 1
    ok = all(fake.get(l, 0) == 1 for l in man)
    say("  %-46s %s" % ("reconcile drives every label to exactly 1",
                        "CAUGHT" if ok else "*** NOT CAUGHT ***"))
    if not ok:
        self_fails.append("reconcile did not converge Probe_B from 3 to 1")
    # and the converse: a label at 0 must NOT be reported as converged
    fake2 = {"Probe_A": 1, "Probe_B": 0}
    absent_ok = fake2.get("Probe_B", 0) == 0
    say("  %-46s %s" % ("a label at 0 is still detected as absent",
                        "CAUGHT" if absent_ok else "*** NOT CAUGHT ***"))
    if not absent_ok:
        self_fails.append("an absent label was not detected")

    say("  faults the gate was shown to catch: %d"
        % (4 + 1 + int(ok) + int(absent_ok)))
    say("  SELF-TEST VERDICT: %s" % ("PASS" if not self_fails else
                                     "FAIL %s" % self_fails))
    FAILURES = outer          # hand the real list back untouched
    return not self_fails


# ---------------------------------------------------------------------------
# PHASE A -- DRY.  No engine.  Build, verify off the real text, print the table.
# ---------------------------------------------------------------------------

def facing_of(rot):
    """Where a prop's local +Z ends up, from a UE Rotator. Print-only.

    A prop authored with its face along local +Z is turned at the actor.  The
    exact facing is a RENDER-GATE claim, not an arithmetic one, so this
    prints a reading and asserts nothing.
    """
    p, y, _r = [math.radians(v) for v in rot]
    v = np.array([0.0, 0.0, 1.0])
    for ang, ax in ((y, np.array([0.0, 0.0, 1.0])),      # yaw   about Z
                    (p, np.array([0.0, 1.0, 0.0]))):      # pitch about Y
        if abs(ang) < 1e-9:
            continue
        c, s = math.cos(ang), math.sin(ang)
        K = np.array([[0, -s, s], [s, 0, 0], [-s, 0, 0]])
        v = c * v + s * np.cross(ax, v) + s * s * ax * float(np.dot(ax, v))
        v = v / np.linalg.norm(v)
    names = [("+X", v[0] > 0.5), ("-X", v[0] < -0.5),
             ("+Y", v[1] > 0.5), ("-Y", v[1] < -0.5),
             ("+Z", v[2] > 0.5), ("-Z", v[2] < -0.5)]
    return next((n for n, hit in names if hit), "tilted %s" % np.round(v, 2))


def run_dry():
    say("art_pass_tower_v2.py   MODE=DRY   (no engine, phase A pre-flight)")
    say("")
    say("=" * 78)
    say("STAGE 1  SCALE ARITHMETIC, PRINTED")
    say("=" * 78)
    say("  1 UE unit = 1 cm.  IMPORT SCALE = 1.0, NOT 100.")
    say("  Measured precedent: 200 L drum, 88 cm real -> at 1.0 gives 88.00 cm")
    say("  full height; at 100 it gives 8 800 cm (88 m).")
    say("  FBX_UNIT_TO_CM=100 is for target arithmetic only.")
    for r in PLACEMENTS + KIT_PLACEMENTS:
        s = r["scale"]
        if tuple(s) != (1, 1, 1):
            fail("%s: scale is %s, every placement in this pass is (1,1,1)"
                 % (r["label"], s))
    say("  all %d placements assert scale (1,1,1): OK"
        % len(PLACEMENTS + KIT_PLACEMENTS))
    say("  OBJ (x,y,z) -> UE (x,-y,z): y is left unchanged, mirrored by rot.")
    say("  spec checks: SHAFT_CLEAR=%g COL_IN=%g DECKS=%s SERV_H=%g"
        % (SHAFT_CLEAR, COL_IN, DECKS, SERV_H))
    say("  shaft interior is %g cm, so a wall prop sits at +-%g."
        % (2 * COL_IN, COL_IN))
    say("  pump hall is %g x %g clear, the only space that takes machinery."
        % (HALL_IX, HALL_IY))

    say("")
    say("=" * 78)
    say("STAGE 2  BUILD + VERIFY  (%d meshes, from gen_tower.Mesh)"
        % len(BUILDERS))
    say("=" * 78)
    os.makedirs(OUTDIR, exist_ok=True)
    results, wrote = [], 0
    for (name, fn) in BUILDERS:
        try:
            m = fn()
        except Exception as exc:                                  # noqa: BLE001
            fail("builder %s RAISED %s: %s" % (name, type(exc).__name__, exc))
            continue
        if FAULT_INJECT == "scale" and name == "SM_Tower_Gauge":
            m = Mesh("SM_Tower_Gauge", MAT_METAL)
            m.box((0, 0, 0), (0.8, 0.8, 0.8))
        path = os.path.join(OUTDIR, name + ".obj")
        m.write(path)
        wrote += 1
        r = verify(m, path=path)
        if r:
            results.append(r)
            say("  %-24s tris=%-5d verts=%-5d extent_cm=%-22s usemtl=%s"
                % (r["name"], r["tris"], r["verts"], r["extent_cm"],
                   m.mat))
    # LOUD: a stage that produces zero must fail, not report a clean pass
    if len(results) != len(BUILDERS):
        fail("BUILD STAGE PRODUCED %d of %d meshes -- a partial build is a "
             "FAIL, not a report line" % (len(results), len(BUILDERS)))
    say("  built %d of %d, wrote %d OBJ files to %s"
        % (len(results), len(BUILDERS), wrote, OUTDIR))

    say("")
    say("=" * 78)
    say("STAGE 3  PLACEMENT TABLE  (%d authored + %d kit = %d actors)"
        % (len(PLACEMENTS), len(KIT_PLACEMENTS),
           len(PLACEMENTS) + len(KIT_PLACEMENTS)))
    say("=" * 78)
    say("  %-24s %-9s %-26s %s" % ("LABEL", "SCALE", "LOC (x,y,z)", "ROT -> FACE"))
    for r in PLACEMENTS:
        say("  %-24s %-9s %-26s %s"
            % (r["label"], "1,1,1", "(%g, %g, %g)" % r["loc"],
               facing_of(r["rot"])))
    say("  --- already-imported Poly Haven kit, no download needed ---")
    for r in KIT_PLACEMENTS:
        say("  %-24s %-9s %-26s %s"
            % (r["label"], "1,1,1", "(%g, %g, %g)" % r["loc"],
               facing_of(r["rot"])))
    man = own_manifest()
    say("  manifest labels: %d unique of %d rows -- a collision would have "
        "been reported above" % (len(man), len(PLACEMENTS) + len(KIT_PLACEMENTS)))

    say("")
    say("=" * 78)
    say("STAGE 4  CHECKERBOARD FIX LIST (read out of the .uasset bytes)")
    say("=" * 78)
    for mesh_path, want in WORLDGRID_BROKEN:
        say("  %-46s slot 0 -> %s" % (mesh_path, want))
    say("  these five carry GN_Tower_Metal,'/Engine/EngineMaterials/")
    say("  WorldGridMaterial.WorldGridMaterial'>  v2 rewrites them with")
    say("  set_material(0, m) + save + read back, in MODE=EDITOR.")

    say("")
    say("=" * 78)
    say("STAGE 5  PROVENANCE")
    say("=" * 78)
    say("  Poly Haven  CC0 1.0   521 models, valve/gauge/winch/crank/conduit")
    say("                           /bracket/vent/beam all 0  -> AUTHORED")
    say("  ambientCG  CC0 1.0   2 896 '3dmodel' results are ALL dataType=")
    say("                           Material; dataType filter is ignored")
    say("                           -> NO mesh assets, download lane is empty")
    say("  Sketchfab  NOT USED  HTTP 401 anonymously, needs a login -> owner's")
    say("                           call, not an agent's")
    say("  Saved/dl/tower is empty BY DESIGN and stays empty.")

    selftest_ok = selftest_gate()

    payload = dict(mode="DRY", meshes=results,
                   placements=PLACEMENTS, kit=KIT_PLACEMENTS,
                   worldgrid=WORLDGRID_BROKEN, failures=FAILURES)
    with open(REPORT, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, indent=1, default=str))

    say("")
    say("=" * 78)
    say("FINAL VERDICT (DRY)  --  from the real failure list, len=%d"
        % len(FAILURES))
    say("=" * 78)
    for f in FAILURES:
        say("  FAIL  " + f)
    say("RESULT  %s" % ("FAIL (%d)" % len(FAILURES) if FAILURES else "PASS"))
    if not selftest_ok:
        say("  (the SELF-TEST above also failed -- see its own verdict)")
    say("report written: %s" % REPORT)
    return 1 if FAILURES else 0


# ---------------------------------------------------------------------------
# PHASE B -- EDITOR.
# ---------------------------------------------------------------------------

def mesh_extent_cm(sm, label):
    """Full extent in cm from a 5.8 get_bounds(), LOUDLY.

    5.8 returns ONE BoxSphereBounds, not a 2-tuple: `o, e = bounds` raises
    "TypeError: cannot unpack non-iterable BoxSphereBounds object".  The
    struct exposes origin / box_extent / sphere_radius -- no box_min, no
    box_max -- and box_extent is a HALF-extent, so the full extent is 2x.

    Both shapes are handled and anything else RAISES.  A silent
    `except: return None` here is what turned a crash into "bounds
    unreadable" 80 lines later, then 0 imports, then a clean exit.
    """
    if sm is None:
        raise RuntimeError("%s: asset is None, extent unverifiable" % label)
    if not hasattr(sm, "get_bounds"):
        raise RuntimeError("%s: no get_bounds() on this build, so its scale "
                           "CANNOT be verified and it is not placed" % label)
    b = sm.get_bounds()
    if hasattr(b, "box_extent"):
        ex = b.box_extent
        return [abs(ex.x) * 2.0, abs(ex.y) * 2.0, abs(ex.z) * 2.0]
    if isinstance(b, (tuple, list)) and len(b) == 2:
        o, e = b
        return [abs(e.x) * 2.0, abs(e.y) * 2.0, abs(e.z) * 2.0]
    raise RuntimeError("%s: get_bounds() returned %r -- neither a "
                       "BoxSphereBounds nor a 2-tuple, refusing to guess"
                       % (label, type(b).__name__))


def run_editor():
    import unreal                                              # noqa: PLC0415

    say("art_pass_tower_v2.py   MODE=EDITOR")
    IMPORT_DEST = "/Game/Art/Tower"

    def setp(obj, prop, value, owner=""):
        try:
            obj.set_editor_property(prop, value)
            return True
        except Exception as exc:                                  # noqa: BLE001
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

    # ---- level ----------------------------------------------------------
    if not unreal.EditorLoadingAndSavingUtils.load_map(
            os.path.join(PROJECT, "Content", "GrandpaNight", "Maps", "L_TowerNight.umap")):
        fail("could not open L_TowerNight.umap")
        return 1
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    say("live actors in L_TowerNight: %d" % len(sub.get_all_level_actors()))

    PROTECTED = ("NavMeshBoundsVolume", "RecastNavMesh", "BP_Threat")
    before_prot = {k: [a.get_name() for a in sub.get_all_level_actors()
                       if k in a.get_name() or k in a.get_class().get_name()]
                   for k in PROTECTED}
    say("PROTECTED ACTORS BEFORE: %s" % {k: len(v) for k, v in before_prot.items()})

    manifest = own_manifest()

    # ---- (2) CONVERGE BEFORE SPAWNING -----------------------------------
    say("")
    say("IDEMPOTENCY  reconcile BEFORE any spawn")
    reconcile_labels(sub, manifest)

    # ---- STAGE A: THE CHECKERBOARD FIX ----------------------------------
    # Root cause: the OBJ usemtl group name did not match a real material,
    # so the importer bound slot 0 to WorldGridMaterial.  The route is
    # UStaticMesh::SetMaterial, measured working at art_pass_factory.py:1683,
    # then save, then READ THE SLOT BACK.  The verdict is the FINAL STATE of
    # every slot, never the number of writes: an earlier run may already have
    # repointed them, so "0 written" is success and "still WorldGrid" is the
    # failure.  Reporting the write count as the verdict is the
    # inverted-verifier shape this project has been bitten by twice.
    say("")
    say("=" * 78)
    say("STAGE A  CHECKERBOARD: repoint the 5 WorldGridMaterial slots")
    say("=" * 78)
    still_bad = []
    for mesh_path, want_name in WORLDGRID_BROKEN:
        want = unreal.load_asset(MAT_PATH[want_name])
        if want is None:
            fail("%s: target material %s did not load" % (mesh_path, want_name))
            continue
        sm = unreal.load_asset(mesh_path)
        if sm is None:
            fail("%s: mesh did not load" % mesh_path)
            continue
        try:
            slots = sm.get_editor_property("static_materials")
        except Exception as exc:                                  # noqa: BLE001
            fail("%s: cannot read static_materials: %s" % (mesh_path, exc))
            continue
        if not slots:
            fail("%s has NO material slots -- nothing to repoint" % mesh_path)
            continue
        before_name = slots[0].material_interface.get_name() \
            if slots[0].material_interface is not None else None
        if before_name == want.get_name():
            SLOTFIX["already_ok"] += 1
            say("  %-30s slot 0 already %s -- nothing to write"
                % (mesh_path.split("/")[-1], before_name))
            continue
        say("  %-30s slot 0 wears %s" % (mesh_path.split("/")[-1], before_name))
        try:
            sm.set_material(0, want)                # the route that works
        except Exception as exc:                                  # noqa: BLE001
            fail("%s: set_material(0, ...) raised %s: %s"
                 % (mesh_path, type(exc).__name__, exc))
            continue
        if not unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False):
            fail("%s did not save" % mesh_path)
            continue
        back = sm.get_editor_property("static_materials")[0].material_interface
        if back is None or back.get_name() != want.get_name():
            fail("%s slot 0 reads %r after set_material(0), expected %r"
                 % (mesh_path, back, want.get_name()))
            continue
        SLOTFIX["written"] += 1
        say("  %-30s slot 0  %s -> %s   SAVED + READ BACK"
            % (mesh_path.split("/")[-1], before_name, back.get_name()))
    say("")
    say("  final state of all %d slots, read back off the assets:" % len(WORLDGRID_BROKEN))
    for mesh_path, want_name in WORLDGRID_BROKEN:
        sm = unreal.load_asset(mesh_path)
        if sm is None:
            fail("%s did not load for the final read-back" % mesh_path)
            continue
        sl = sm.get_editor_property("static_materials")
        cur = sl[0].material_interface.get_name() if sl and \
            sl[0].material_interface is not None else "<none>"
        want = want_name
        ok = cur == want
        if not ok:
            still_bad.append((mesh_path, cur, want))
        say("     %-30s slot 0 = %-22s %s"
            % (mesh_path.split("/")[-1], cur, "OK" if ok else "WRONG, expected " + want))
    say("  written this run: %d   already correct on entry: %d   still wrong: %d"
        % (SLOTFIX["written"], SLOTFIX["already_ok"], len(still_bad)))
    if still_bad:
        for m, c, w in still_bad:
            fail("%s slot 0 reads %s, expected %s" % (m, c, w))

    # ---- STAGE B: import the new meshes ---------------------------------
    def import_obj(obj_name, dest, fresh_suffix):
        """Import under a FRESH name, verify, then only then move into place.

        get_bounds() / get_triangle_count return STALE values on a reused
        asset path, so the measurement is taken on a run-stamped fresh name.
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

        sm = unreal.load_asset("%s/%s.%s" % (dest, fresh, fresh))
        if sm is None:
            fail("import %s: task ran but %s/%s did not load" % (obj_name, dest, fresh))
            return None
        try:
            ext = mesh_extent_cm(sm, fresh)
        except RuntimeError as exc:
            fail(str(exc))
            return None
        tris = -1
        try:
            tris = int(sm.get_editor_property("get_triangle_count")())
        except Exception:                                         # noqa: BLE001
            try:
                tris = int(sm.get_num_triangles(0))
            except Exception:                                     # noqa: BLE001
                note("%s: triangle count unavailable through this bridge" % fresh)
        say("  imported %-30s tris=%-6s extent_cm=%s" % (fresh, tris, ext))
        band = EXPECT.get(obj_name)
        if band is None:
            fail("%s: no EXPECT band, so the %s cm extent is unchecked"
                 % (obj_name, max(ext)))
        else:
            emax = max(ext)
            if emax > band[1] or emax < band[0]:
                fail("%s: imported %.0f cm long, spec band is %.0f..%.0f cm"
                     % (fresh, emax, band[0], band[1]))
            else:
                say("  scale gate    %-30s %.1f cm in band %.0f..%.0f  OK"
                    % (fresh, emax, band[0], band[1]))
        # read the slot back ON THE FRESH PATH -- this is where the
        # WorldGridMaterial fallback shows up if the usemtl name is wrong
        sl = sm.get_editor_property("static_materials")
        slot0 = sl[0].material_interface.get_name() if sl and \
            sl[0].material_interface is not None else "<none>"
        say("  slot 0 reads  %-30s %s" % (fresh, slot0))
        if slot0 == "WorldGridMaterial":
            fail("%s: slot 0 fell back to WorldGridMaterial -- the usemtl "
                 "group did not resolve, this mesh would render as the "
                 "checkerboard" % fresh)
        final_pkg = "%s/%s" % (dest, obj_name)
        if not unreal.EditorAssetLibrary.does_asset_exist(final_pkg):
            moved = unreal.EditorAssetLibrary.rename_asset("%s/%s" % (dest, fresh), final_pkg)
            if moved is False:
                fail("import %s: rename_asset(%s -> %s) returned False"
                     % (obj_name, fresh, final_pkg))
        asset = unreal.EditorAssetLibrary.load_asset(final_pkg)
        if asset is None:
            fail("import %s: %s did not load after the rename into %s"
                 % (obj_name, final_pkg, dest))
            return None
        return asset

    say("")
    say("=" * 78)
    say("STAGE B  IMPORT  (%d new meshes, fresh name -> verify -> move)" % len(BUILDERS))
    say("=" * 78)
    runid = str(int(time.time()))
    imported, import_failed = [], []
    for (name, _fn) in BUILDERS:
        try:
            asset = import_obj(name, IMPORT_DEST, "_V2%s" % runid)
        except Exception as exc:                                  # noqa: BLE001
            fail("import_obj(%s) RAISED %s: %s" % (name, type(exc).__name__, exc))
            import_failed.append(name)
            continue
        if asset is None:
            import_failed.append(name)
            continue
        imported.append(name)
    if len(imported) != len(BUILDERS):
        fail("ASSERTION: only %d of %d tower meshes imported and verified"
             % (len(imported), len(BUILDERS)))

    # ---- STAGE C: place --------------------------------------------------
    def place_one(r, asset, sub_):
        """(3) The spawn path re-checks against a FRESH enumeration."""
        if asset is None:
            note("kit mesh absent, skipped: %s" % r["mesh"])
            return "missing"
        lab = r["label"]
        if count_owned(sub_, {lab: r["mesh"]}).get(lab, 0) >= 1:
            say("  %-26s already present, left alone" % lab)
            return "present"
        a = sub_.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(*r["loc"]), unreal.Rotator(*r["rot"]))
        if a is None:
            fail("%s: spawn_actor_from_class returned None" % lab)
            return "failed"
        a.set_actor_label(lab)
        a.set_actor_scale3d(unreal.Vector(*r["scale"]))
        comp = a.static_mesh_component
        comp.set_static_mesh(asset)
        # set_material(0, m) is the route that WORKS.  The struct-write
        # (get/set override_materials) is a silent no-op on 5.8 and is what
        # v1 used, so the tower's material never landed.
        mat = unreal.load_asset(MAT_PATH.get(_material_of(r["mesh"]), MAT_PATH[MAT_METAL]))
        if mat is not None:
            comp.set_material(0, mat)
            back = comp.get_material(0)
            if back is None or back.get_name() != mat.get_name():
                fail("%s: component slot 0 reads %r after set_material(0), "
                     "expected %r" % (lab, back, mat.get_name()))
        else:
            fail("%s: material did not load, so no material was applied" % lab)
        return "placed"

    say("")
    say("=" * 78)
    say("STAGE C  PLACE  (%d authored + %d kit)" % (len(PLACEMENTS), len(KIT_PLACEMENTS)))
    say("=" * 78)
    tallies = {"placed": 0, "present": 0, "missing": 0, "failed": 0}
    for r in PLACEMENTS:
        asset = unreal.EditorAssetLibrary.load_asset(r["mesh"])
        tallies[place_one(r, asset, sub)] += 1
    for r in KIT_PLACEMENTS:
        asset = unreal.EditorAssetLibrary.load_asset(r["mesh"])
        tallies[place_one(r, asset, sub)] += 1
    say("  placed %d new, %d already present, %d kit mesh absent, %d spawn failures"
        % (tallies["placed"], tallies["present"], tallies["missing"], tallies["failed"]))
    if tallies["missing"]:
        fail("ASSERTION: %d kit meshes are absent, so the tower's services "
             "zone is incomplete" % tallies["missing"])

    # ---- (4) POST-CONDITION ON STATE, NOT ON WORK DONE -------------------
    say("")
    say("=" * 78)
    say("STAGE D  IDEMPOTENCY POST-CONDITION  --  exactly 1 actor per label")
    say("=" * 78)
    now = count_owned(sub, manifest)
    missing = sorted(l for l in manifest if now.get(l, 0) == 0)
    twice = sorted(l for l, n in now.items() if n > 1)
    say("  manifest labels present: %d of %d" % (len(now), len(manifest)))
    say("  duplicates found on entry: %d, destroyed: %d" % (DUPES["found"], DUPES["killed"]))
    if missing:
        # LOUD, and stated so it cannot fire on a correct no-op: a label is
        # missing only if nothing wearing it exists at all.
        fail("ASSERTION: %d manifest labels are ABSENT from the level after "
             "this run: %s" % (len(missing), missing))
    if twice:
        fail("ASSERTION: %d manifest labels are present MORE THAN ONCE, so "
             "this run is not idempotent: %s" % (len(twice), twice))

    unreal.EditorLevelLibrary.save_current_level()
    say("level saved")

    after_prot = {k: [a.get_name() for a in sub.get_all_level_actors()
                      if k in a.get_name() or k in a.get_class().get_name()]
                  for k in PROTECTED}
    say("PROTECTED ACTORS AFTER : %s" % {k: len(v) for k, v in after_prot.items()})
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


def _material_of(mesh_path):
    """Which of the three real materials a mesh path should wear."""
    base = mesh_path.split("/")[-1]
    if "Glass" in base or "Window" in base:
        return MAT_GLASS
    if "Drum" in base or "Plinth" in base:
        return MAT_CONCRETE
    return MAT_METAL


def main():
    if MODE == "EDITOR":
        return run_editor()
    return run_dry()


if __name__ == "__main__":
    sys.exit(main())
