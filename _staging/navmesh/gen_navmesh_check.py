r"""
gen_navmesh_check.py  --  OFFLINE navmesh validation for Night with Grandpa.

No Unreal Editor. No MCP. No builds. Reads nothing, writes only to
E:\GNight\_staging\preview\nav_*.png and (via the companion run) the numbers
quoted in NAV_VALIDATION.md.

Sources of every number below are cited inline as file:line. Nothing here is
invented: every dimension is traceable to one of

  level_tower_spec_2026-09-27.md        (tower spec, written 2026-09-27 02:31)
  LEVELS_TOWER_HOMEDAWN_SPEC.md         (home spec -- NOTE: there is NO
                                         level_home_spec_2026-09-27.md on disk)
  LEVEL_BUILD_MASTER.md                 (per-level navmesh table, :443-450)
  Source/GrandpaNight/Character/GNCharacter.cpp / GNThreat.cpp  (capsules)
  E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap (binary, read offline)

Run:  E:\GNight\.tools\mp-venv\Scripts\python.exe gen_navmesh_check.py
"""

import math
import struct
import zlib
import numpy as np

# ---------------------------------------------------------------------------
# 0.  THE CONSTANTS.  Every one is cited.
# ---------------------------------------------------------------------------

# Source of truth, read from the engine class, not from a doc:
#   GNCharacter.cpp:23   InitCapsuleSize(34.0f, 82.0f) -> r34 h164  (player)
#   GNThreat.cpp:24      InitCapsuleSize(44.0f, 96.0f) -> r44 h192  (Grandpa)
PLAYER_R, PLAYER_H = 34.0, 164.0
GRANDPA_R, GRANDPA_H = 44.0, 192.0

# Tower spec 5.3 (:1043-1051), master :449
AGENT_RADIUS = 35.0
AGENT_HEIGHT = 190.0
AGENT_MAX_SLOPE = 44.0
AGENT_MAX_STEP = 35.0
AGENT_MAX_CLIMB = 35.0
EDGE_INSET = 45.0
TILE_SIZE = 48.0      # tower spec :740  -- CHALLENGED below, see voxel table
CELL_HEIGHT = 4.0

AGENT_DIAMETER = 2.0 * AGENT_RADIUS            # 70
PLAYER_DIAMETER = 2.0 * PLAYER_R               # 68
GRANDPA_DIAMETER = 2.0 * GRANDPA_R             # 88

# tower spec 5.2 (:1031-1035) -- the mechanic
SLOT_W, SLOT_H = 90.0, 178.0
WINDOW_W, WINDOW_H = 130.0, 180.0

# tower spec D19 / D22 / D23
BRIDGE_W, BRIDGE_LEN = 160.0, 2200.0
BRIDGE_X0 = 440.0
BRIDGE_X1 = BRIDGE_X0 + BRIDGE_LEN            # 2640
ROOF_R = 440.0

# tower spec D29
YARD_HX, YARD_HY = 1500.0, 1200.0             # 3000 x 2400 m -> half extents

# Adopted volume, tower spec 5.1 (:1007, :1023-1025)
VOL_T_CENTRE = (0.0, 0.0, 1050.0)
VOL_T_HALF = (1100.0, 1100.0, 2400.0)

# Home spec 3.8 (:673)
VOL_H_CENTRE = (400.0, 0.0, 250.0)
VOL_H_HALF = (1600.0, 1400.0, 450.0)
HOME_CEIL = 250.0          # :675 "a 1979 Khrushchyovka ceiling is 2.5 m"
HOME_STAIR_RISE = 900.0    # :488 "stairwell shaft rising 9 m to H2"

# Park, park_art_pass_2026-09-26.md:104-107
PARK_HX, PARK_HY = 1800.0, 1600.0             # 36 m x 32 m

# Ladder rung pitch: NOT SPECIFIED ANYWHERE.  See rung_pitch_status().


# ---------------------------------------------------------------------------
# 1.  MACHINE-READABLE SURFACE / EDGE TABLE
#     fields: id, name, z, (x0,y0,x1,y1), connects, clear_w, clear_h, note
# ---------------------------------------------------------------------------

TOWER_SURFACES = [
    # id,          name,                 z,     x0,    y0,    x1,    y1,  clear_w, clear_h
    ("T00_YARD",   "Yard (exterior)",      0.0, -1500, -1200,  1500,  1200,  3000.0, 9999.0),
    ("T01_Z0",     "Z0 pump hall floor",   0.0,  -550,  -450,   550,   450,  1100.0,  240.0),
    ("T02_Z1",     "Z1 landing ring",    400.0,  -250,  -250,   250,   250,   180.0,  240.0),
    ("T03_Z2",     "Z2 pump deck ring",  800.0,  -250,  -250,   250,   250,   180.0,  240.0),
    ("T04_Z3",     "Z3 valve gallery",  1200.0,  -250,  -250,   250,   250,   180.0,  240.0),
    ("T05_Z4",     "Z4 tank ring",      1600.0,  -500,  -500,   500,   500,   160.0,  9999.0),
    ("T06_Z5",     "Z5 tank interior",  1720.0,  -332,  -332,   332,   332,   664.0,  240.0),
    ("T07_Z6",     "Z6 roof deck",      1980.0,  -440,  -440,   440,   440,   880.0, 9999.0),
    ("T08_LAMP",   "Lamp room interior", 1980.0,  -110,  -110,   110,   110,   220.0,  180.0),
    ("T09_BRIDGE", "Z7 bridge",         1980.0,   440,   -80,  2640,    80,   160.0, 9999.0),
]

TOWER_HOLES = [
    # real holes in the grating -- tower spec 4.5, D7
    ("T10_WELL", "Ladder well (hole)", 140.0, -70.0, -70.0, 70.0, 70.0),
    ("T11_TANK", "Tank body r=340", 680.0, 0.0, 0.0, 0.0, 0.0),   # (d, cx, cy, r)
]

# slot id, connects, x0, y0, x1, y1
TOWER_SLOTS = [
    ("TS1", "Z2 -> Z1", -45.0, 105.0, 45.0, 195.0),
    ("TS2", "Z3 -> Z2", -45.0, 105.0, 45.0, 195.0),
    ("TS3", "Z4 -> Z3", -45.0, 105.0, 45.0, 195.0),
]

TOWER_LADDERS = [
    ("LAD0", "Z0 -> Z1",   0.0,   0.0),
    ("LAD1", "Z1 -> Z2",   0.0, 400.0),
    ("LAD2", "Z2 -> Z3",   0.0, 800.0),
    ("LAD3", "Z3 -> Z4",   0.0, 1200.0),
    ("LAD4", "Z4 -> Z5",   0.0, 1600.0),
    ("LAD5", "Z5 -> Z6",   0.0, 1720.0),
]

# id, name, from, to, rise, clear_w, clear_h, kind
# NOTE on ladders: clear_h is the WELL HEADROOM (D9 = 240 cm), not the rise.
# A ladder's "height" column must never be the rise, or the height test lies.
TOWER_EDGES = [
    ("E01", "Rollershutter -> Z0 hall",   0, 0, 0,  300.0, 240.0, "door"),
    ("E02", "Ladder LAD0 Z0->Z1",         0, 0, 400,   60.0, 240.0, "ladder"),
    ("E03", "Ladder LAD1 Z1->Z2",         0, 400, 400,  60.0, 240.0, "ladder"),
    ("E04", "Ladder LAD2 Z2->Z3",         0, 800, 400,  60.0, 240.0, "ladder"),
    ("E05", "Ladder LAD3 Z3->Z4",         0, 1200, 400, 60.0, 240.0, "ladder"),
    ("E06", "Ladder LAD4 Z4->Z5",         0, 1600, 120, 60.0, 240.0, "ladder"),
    ("E07", "Ladder LAD5 Z5->Z6",         0, 1720, 240, 60.0, 240.0, "ladder"),
    ("E08", "Slot S1 Z2->Z1",             0, 0, 400,  SLOT_W, SLOT_H, "slot"),
    ("E09", "Slot S2 Z3->Z2",             0, 0, 400,  SLOT_W, SLOT_H, "slot"),
    ("E10", "Slot S3 Z4->Z3",             0, 0, 400,  SLOT_W, SLOT_H, "slot"),
    ("E11", "Z6 bridge -> window",         0, 0, 0,  WINDOW_W, WINDOW_H, "window"),
    ("E12", "Shaft ring clear width",      0, 0, 0,   180.0, 240.0, "corridor"),
    ("E13", "Z4 tank ring clear width",    0, 0, 0,   160.0, 9999.0, "corridor"),
    ("E14", "Z7 bridge clear width",       0, 0, 0,   BRIDGE_W, 9999.0, "corridor"),
    ("E15", "Lamp room interior",          0, 0, 0,   220.0, 180.0, "room"),
    ("E16", "Z5 tank interior",            0, 0, 0,   664.0, 240.0, "room"),
    ("E17", "Z0 pump hall interior",       0, 0, 0,  1100.0, 240.0, "room"),
]

HOME_SURFACES = [
    # id, name, z, x0, y0, x1, y1, clear_w, clear_h   (:485-494)
    ("H0", "Courtyard & well",   0.0, -700, -550,  700,  550, 1400.0, 9999.0),
    ("H1", "Entrance vestibule", 0.0,  700, -450, 1020, -190,  320.0, 250.0),
    ("H2", "Corridor",           900.0, 700, -350,  880,  350,  180.0, 250.0),
    ("H3", "Kitchen",            900.0,  520, -350,  840,  -50,  320.0, 250.0),
    ("H4", "Main room",          900.0,  160,  -50,  700,  410,  540.0, 250.0),
    ("H5", "Grandmother's bed",  900.0, -220,  -50,  160,  290,  380.0, 250.0),
    ("H6", "Ignat's window",     900.0, -220,  290,   20,  450,  240.0, 250.0),
    ("H7", "Bathroom",           900.0,  160, -350,  340, -190,  180.0, 250.0),
]

HOME_EDGES = [
    ("HE1", "Courtyard -> vestibule door", 0, 0, 0,  90.0, 200.0, "door"),
    ("HE2", "Vestibule -> corridor",       0, 0, 900, 180.0, 250.0, "corridor"),
    ("HE3", "Corridor width",              0, 0, 0,  180.0, 250.0, "corridor"),
    ("HE4", "Bathroom width",              0, 0, 0,  180.0, 250.0, "corridor"),
    ("HE5", "Window alcove width",         0, 0, 0,  240.0, 250.0, "corridor"),
    ("HE6", "Stairwell rise 0->900",       0, 0, 900, 200.0, 250.0, "stair"),
]

# Park perimeter wall actors, read out of the .umap export text.  18, not 17.
PARK_WALLS = [
    "ParkWall_N0", "ParkWall_N1", "ParkWall_N2", "ParkWall_N3", "ParkWall_N4",
    "ParkWall_S0", "ParkWall_S1", "ParkWall_S2", "ParkWall_S3",
    "ParkWall_W0", "ParkWall_W1", "ParkWall_W2", "ParkWall_W3",
    "ParkWall_E0", "ParkWall_E1", "ParkWall_E2", "ParkWall_E3", "ParkWall_E4",
]
PARK_PROPS = [
    ("SM_Gazebo",   700.0,  500.0, 395.0),
    ("SM_Carousel",   0.0,    0.0, 387.0),
]


# ---------------------------------------------------------------------------
# 2.  THE VALIDATOR
# ---------------------------------------------------------------------------

class Report:
    def __init__(self):
        self.rows = []

    def edge(self, eid, name, cw, ch, rise, kind):
        """One traversal edge, six numbers, three verdicts."""
        r = {}
        r["id"], r["name"], r["kind"] = eid, name, kind
        r["cw"], r["ch"], r["rise"] = cw, ch, rise

        # --- navmesh existence (Recast) ---
        r["net_w"] = cw - 2.0 * AGENT_RADIUS
        r["vox_w"] = r["net_w"] / TILE_SIZE
        r["width_nav"] = r["net_w"] >= 0.0
        r["height_nav"] = ch >= AGENT_HEIGHT
        r["navmesh"] = r["width_nav"] and r["height_nav"] and r["vox_w"] >= 1.0

        # --- physical capsule passage ---
        r["player_fit"] = (cw >= PLAYER_DIAMETER) and (ch >= PLAYER_H)
        r["grandpa_fit"] = (cw >= GRANDPA_DIAMETER) and (ch >= GRANDPA_H)
        r["player_marg_w"] = cw - PLAYER_DIAMETER
        r["grandpa_marg_w"] = cw - GRANDPA_DIAMETER
        r["player_marg_h"] = ch - PLAYER_H
        r["grandpa_marg_h"] = ch - GRANDPA_H

        # --- slope / step / climb ---
        r["step_ok"] = rise <= AGENT_MAX_STEP
        r["climb_ok"] = rise <= AGENT_MAX_CLIMB
        r["slope"] = 0.0 if rise == 0 else math.degrees(math.atan2(rise, 1.0))
        r["slope_ok"] = r["slope"] <= AGENT_MAX_SLOPE

        # --- inset ---
        r["net_after_inset"] = r["net_w"] - 2.0 * EDGE_INSET

        # --- overall ---
        if kind == "ladder":
            r["verdict"] = "PASS (NavLink only)" if not r["step_ok"] else "PASS (step)"
        elif r["navmesh"] and r["player_fit"] and r["grandpa_fit"]:
            r["verdict"] = "PASS"
        elif r["navmesh"] and r["player_fit"] and not r["grandpa_fit"]:
            r["verdict"] = "PASS (player only - by design)"
        elif not r["navmesh"] and r["player_fit"] and not r["grandpa_fit"]:
            r["verdict"] = "PASS (player only, no navmesh)"
        elif not r["navmesh"] and r["player_fit"] and r["grandpa_fit"]:
            r["verdict"] = "FAIL - no navmesh but BOTH capsules pass; the only"
            r["verdict"] += " gate is a runtime NavArea swap"
        else:
            r["verdict"] = "FAIL"

        self.rows.append(r)
        return r

    def line(self, r):
        return (f"{r['id']:<5} {r['name'][:34]:<34} w={r['cw']:6.0f} h={r['ch']:6.0f} "
                f"rise={r['rise']:5.0f} | net_w={r['net_w']:6.1f} vox={r['vox_w']:5.2f} "
                f"| P:{r['player_marg_w']:+6.0f}/{r['player_marg_h']:+6.0f} "
                f"G:{r['grandpa_marg_w']:+6.0f}/{r['grandpa_marg_h']:+6.0f} "
                f"| {r['verdict']}")


def build_reports():
    T, H = Report(), Report()
    for e in TOWER_EDGES:
        T.edge(e[0], e[1], e[5], e[6], e[4], e[7])
    for e in HOME_EDGES:
        H.edge(e[0], e[1], e[5], e[6], e[4], e[7])
    return T, H


# ---------------------------------------------------------------------------
# 3.  ARITHMETIC PROOFS
# ---------------------------------------------------------------------------

def gap_arithmetic():
    out = []
    a = out.append
    a("178 CM GAP -- THE THREE LOCKS, recomputed from source\n")
    a(f"  player capsule   r={PLAYER_R:.0f}  h={PLAYER_H:.0f}   (GNCharacter.cpp:23)")
    a(f"  Grandpa capsule  r={GRANDPA_R:.0f}  h={GRANDPA_H:.0f}   (GNThreat.cpp:24)")
    a(f"  nav agent        r={AGENT_RADIUS:.0f}  h={AGENT_HEIGHT:.0f}   (tower 5.3)")
    a("")
    a("  LOCK 1  collision, height axis")
    a(f"    slot 178 - player  164 = {SLOT_H - PLAYER_H:+.0f} cm  -> player fits")
    a(f"    slot 178 - grandpa 192 = {SLOT_H - GRANDPA_H:+.0f} cm -> Grandpa does NOT fit")
    a(f"    window 180 - player  164 = {WINDOW_H - PLAYER_H:+.0f} cm  -> player fits")
    a(f"    window 180 - grandpa 192 = {WINDOW_H - GRANDPA_H:+.0f} cm -> Grandpa does NOT fit")
    a("")
    a("  LOCK 2  Recast height axis")
    a(f"    agent 190 - slot   178 = {AGENT_HEIGHT - SLOT_H:+.0f} cm -> no polygon generated")
    a(f"    agent 190 - window 180 = {AGENT_HEIGHT - WINDOW_H:+.0f} cm -> no polygon generated")
    a(f"    margin below agent height: slot {AGENT_HEIGHT-SLOT_H:.0f}, window {AGENT_HEIGHT-WINDOW_H:.0f}")
    a("")
    a("  LOCK 3  Recast width axis")
    a(f"    slot 90 - 2*{AGENT_RADIUS:.0f} = {SLOT_W - AGENT_DIAMETER:.0f} cm net "
      f"= {(SLOT_W - AGENT_DIAMETER)/TILE_SIZE:.3f} voxels at tile {TILE_SIZE:.0f}")
    a(f"    window 130 - 2*{AGENT_RADIUS:.0f} = {WINDOW_W - AGENT_DIAMETER:.0f} cm net "
      f"= {(WINDOW_W - AGENT_DIAMETER)/TILE_SIZE:.3f} voxels")
    a("")
    a("  WHY 178 AND NOT 190")
    a("    Recast's clearance test is '>='.  A 190 slot would sit exactly on the")
    a("    agent height and could generate.  178 is 12 under the agent and 14")
    a("    under Grandpa: margin on both sides of the band.  CORRECT.")
    a("")
    a("  EDGE CASES FOUND\n")
    a("  (a) 190 agent at a 178 gap on r=35: the HEIGHT test already kills the")
    a("      polygon, so the width test never runs.  The 20 cm net width is")
    a("      therefore REDUNDANT for the slots -- it is belt-and-braces, not a")
    a("      second independent lock, contrary to tower 5.2.  It only matters if")
    a("      someone later drops Agent Height below 178.")
    a("  (b) r=35 in the 90 slot: 20 cm net is BELOW one 48 cm voxel, so the")
    a("      erosion pass eats the whole corridor.  Correct outcome, but note")
    a("      the slot is also only 90 wide against Grandpa's own 88 cm capsule")
    a("      -- a 2 cm lateral margin.  Any art pass that widens the slot by 10")
    a("      cm makes the WIDTH lock vanish; only the height lock survives.")
    a("  (c) The 178 cm slot is NOT locked by width against Grandpa: 90 > 88.")
    a("      So LOCK 1 (collision) is carried by height alone, and LOCK 3 is")
    a("      carried by the nav agent alone.  The two locks are independent and")
    a("      neither is redundant for the *game* -- only for the *navmesh*.")
    a("  (d) THE Z7 WINDOW IS DOUBLE-LOCKED AND THE SPEC ONLY SAYS ONE OF THEM.")
    a(f"      130 wide vs Grandpa's 88 cm capsule: {WINDOW_W - GRANDPA_DIAMETER:+.0f} cm.")
    a("      Grandpa PASSES the width physically.  Only the 180 height stops him.")
    a("      Conversely 130 vs the 70 cm nav agent leaves 60 cm, below 1.25")
    a("      voxels, so navmesh is blocked by WIDTH here, not height.  Both")
    a("      locks exist; tower 5.2:1039 credits only the height.")
    return "\n".join(out)


def grandpa_reach():
    out = []
    a = out.append
    a("CAN GRANDPA REACH THE PLAYER?  -- the hard question\n")
    a("  Movement primitives Grandpa actually has:")
    a("    GNThreat.cpp:43   JumpZVelocity      = 0.0   -> cannot leave the floor")
    a("    GNThreat.cpp:42   bCanWalkOffLedges  = false -> cannot drop off edges")
    a("    GNThreat.cpp:565/577/595  every state calls MoveToLocation (Recast only)")
    a("")
    a("  Every deck-to-deck route on the tower, and whether navmesh exists:\n")
    a("    route                     navmesh?   why")
    a("    ladder well x6            NO         the well is a real hole (4.5);")
    a("                                         rungs are not a walkable surface")
    a("    service slot S1/S2/S3     NO         178 < agent 190 (5.2 lock 2)")
    a("    NavLinkProxy L0..L5       NO         bEnabled = False at rest (5.5)")
    a("    4.10 m gate               NO         unjumpable (2.3)")
    a("")
    a("  VERDICT: with the links disabled, Grandpa is confined to Z0 by")
    a("  construction.  He can NEVER reach a player above Z0.  That is not a")
    a("  bug in the 178 mechanic -- it is stated design (5.7): he is the thing")
    a("  at the bottom of the tower, and the height is the player's safety.\n")
    a("  HOW THE ENCOUNTERS ARE STAGED, per beat sheet (spec 1.2):\n")
    a("    beat 3  Z0->Z1     he does not follow; he is left on Z0")
    a("    beat 7  CHASE_2    z 1200->1980  'He climbs' -- the ONE beat that needs")
    a("                                 verticality.  Depends entirely on the six")
    a("                                 NavLinkProxies being enabled at runtime.")
    a("    beat 9  Z5 tank    'Cannot follow - the 178 cm band'  by design")
    a("    beat 11 Z7 window  180 cm  by design\n")
    a("  *** GAMEPLAY BLOCKER, FLAGGED ***\n")
    a("  CHASE_2 is a single point of failure and it is currently a silent one.")
    a("  Spec 5.5 (:1087) sets every NavLinkProxy to width=60 while the agent is")
    a("  70 cm across.  A 60 cm link is rejected by EVERY agent in the level --")
    a("  not just Grandpa.  So flipping bEnabled in the Details panel is a no-op,")
    a("  which the spec calls load-bearing, but it means:")
    a("      - the width must be raised to >= 70 before the link can ever work")
    a("      - the links are authored with the WRONG agent properties.  They are")
    a("        registered at radius 35 / height 190.  Grandpa's real capsule is")
    a("        radius 44 / height 192.  A link filtered at h=190 excludes a")
    a("        192 cm pawn on a strict compare.  The links exist ONLY for")
    a("        Grandpa (the player climbs by MOVE_Custom + spline, 5.5), so they")
    a("        should be registered at r=44, h=192 -- Grandpa's actual capsule.")
    a("  RECOMMENDATION: link width 90 cm (Grandpa's 88 cm capsule + 2 cm),")
    a("  agent props r=44 h=192, and BP_ChaseActivator must set Enabled=True and")
    a("  the width together in one function -- never separately.\n")
    a("  SECOND BLOCKER, the same class of silent failure:\n")
    a("    NavLink_L5 runs (0,-300,1720) -> (0,-300,1960)  (spec :791).")
    a("    z=1960 is D17, the UNDERSIDE of the roof plate.  The walk surface is")
    a("    D18 at z=1980.  The link terminates 20 cm inside solid steel.  It must")
    a("    end at 1980.")
    a("    NavLink_L0 runs at y=-70 but its LadderVol_0 sits at y=-200 with half")
    a("    extent 80, i.e. y in [-280,-120]  (spec :767-768, :781).  The link")
    a("    endpoint is 50..120 cm outside the volume the player is standing in.\n")
    a("  If the player is ever on a deck Grandpa cannot reach and no link is")
    a("  live, that is not a soft-lock -- that is the game working as specified.")
    a("  It only becomes a blocker if CHASE_2 is expected and the links are dead.")
    return "\n".join(out)


def ladder_rule():
    out = []
    a = out.append
    a("LADDER TRAVERSAL: CAN MAX CLIMB DO IT?  NO.  HERE IS THE ARITHMETIC.\n")
    a("  rung pitch: NOT SPECIFIED.  The tower spec gives the ladder mesh as")
    a("  60 W x 30 D x 420 H and 'rungs face +Y' (:385, :932) but never states a")
    a("  rung pitch.  Marked UNSPECIFIED.  Soviet/GOST practice is 250-300 mm.")
    a("  So the premise 'Max Climb >= rung spacing' cannot be checked against a")
    a("  number from the spec -- and it is the wrong premise anyway.\n")
    a("  WHY RAISING Max Climb DOES NOT SOLVE A LADDER\n")
    a("  Recast's Max Climb is a LEDGE-STEP parameter: it lets an agent step up")
    a("  onto an adjacent walkable polygon whose height differs by up to that")
    a("  much.  A ladder rung is not a walkable polygon.  Raise Max Climb to the")
    a("  rung pitch and you get an agent that can hop 30 cm ledges -- you do")
    a("  not get navmesh up a vertical plane.\n")
    a("  The one way to get Recast up a ladder is to give it a SLOPED surface it")
    a("  can walk.  Test that against the real numbers:\n")
    for rise in (400.0, 240.0, 120.0):
        run = rise / math.tan(math.radians(AGENT_MAX_SLOPE))
        a(f"    rise {rise:5.0f} cm at Max Slope {AGENT_MAX_SLOPE:.0f} deg "
          f"needs {run:6.0f} cm of horizontal run")
    a(f"    the ladder well is 140 x 140 cm (D7, :196).")
    a(f"    414 cm of run does not fit in a 140 cm well.  A 44 deg ramp ladder")
    a("    is IMPOSSIBLE in this level's well by a factor of ~3.")
    a("    Even an unclamped 90 deg vertical quad is not walkable -- slope > 44.\n")
    a("  NUMBERS FOR BOTH OPTIONS\n")
    a("  OPTION A -- raise Agent Max Climb to the rung pitch (e.g. 30 cm)")
    a(f"    Agent Max Climb = 30   (>= rung pitch)")
    a(f"    Agent Max Step  = 30   (must not exceed climb or the step test drifts)")
    a(f"    Cost: every kerb, kick plate, grating frame and prop under 30 cm")
    a(f"    becomes steppable by Grandpa, and the 45 cm inset starts doing the")
    a(f"    real work.  In a level whose whole promise is not falling, that is")
    a(f"    the wrong trade.  VERDICT: DOES NOT WORK.  Reject.")
    a("")
    a("  OPTION B -- explicit NavLinkProxy (the spec's own choice, 5.5)")
    a(f"    Link width        = 90 cm   (>= Grandpa's {GRANDPA_DIAMETER:.0f} cm capsule, +2)")
    a(f"    Link AgentRadius  = 44 cm   (GNThreat.cpp:24, NOT 35)")
    a(f"    Link AgentHeight  = 192 cm  (GNThreat.cpp:24, NOT 190)")
    a(f"    bEnabled at rest  = False   (all six, spec :1080-1085)")
    a(f"    Enable moment     = CHASE_2 only, via one BP function")
    a("    VERDICT: WORKS.  It is the only mechanism that can carry a")
    a("    vertical, and it keeps Max Climb at 35 so the deck-edge signal")
    a("    stays honest.  RECOMMENDED.")
    a("")
    a("  There is a third option, ruled out here: a custom nav data with climbing")
    a("  support (community 'NavWalking'/'NavClimbing' plugins).  It is real but")
    a("  it is a dependency on a third-party plugin for one level's mechanic, and")
    a("  GNThreat has JumpZVelocity=0 so nothing would drive it.  Reject.")
    return "\n".join(out)


def voxel_table():
    out = []
    a = out.append
    a("TILE SIZE 48 cm IS TOO COARSE FOR THIS LEVEL'S CORRIDORS\n")
    a("  Recast works on a voxel grid.  TileSizeUU is the cell size.  A corridor")
    a("  whose net width is N cm is N/48 cells across, and the erosion pass")
    a("  removes the outermost cells, so a net band under ~2 cells is unreliable.\n")
    a(f"  {'corridor':<34}{'clear':>7}{'net':>7}{'vox@48':>8}{'vox@24':>8}{'vox@16':>8}")
    rows = [("shaft ring D8", 180), ("Z4 tank ring D10", 160),
            ("Z7 bridge D22", 160), ("window width D24", 130),
            ("lamp room int D20", 220), ("slot width D27", 90),
            ("home corridor H2", 180), ("home door", 90),
            ("home bathroom H7", 180), ("home alcove H6", 240)]
    for name, cw in rows:
        net = cw - AGENT_DIAMETER
        a(f"  {name:<34}{cw:7.0f}{net:7.0f}{net/48:8.2f}{net/24:8.2f}{net/16:8.2f}")
    a("")
    a("  Rows at or under 2 cells at the spec's 48 cm: the Z4 ring, the bridge,")
    a("  the window, the service slots and the home door.  Three of those are")
    a("  load-bearing (bridge + window are the objective; the home door is the")
    a("  finale).  RECOMMENDATION: TileSizeUU = 24, CellHeightUU = 4.")
    a("  24 keeps the Z4 ring at 3.75 cells and the bridge at 3.75 cells, which")
    a("  is comfortably above the ~2-cell reliability floor.  Cost is 4x the")
    a("  tile count in the 22x22 m tower volume -- trivial at this level's size.")
    a("  Also note: the 45 cm edge inset takes the Z4 ring from 90 cm net down to")
    a("  70 cm, i.e. exactly one agent diameter.  That is not a corridor, it is a")
    a("  measurement.  Recommend dropping the Tower inset to 30 cm on the Z4")
    a("  ring, or accept that Z4 has no navmesh and route AI round it.")
    return "\n".join(out)


def volume_checks():
    out = []
    a = out.append
    a("NAVMESH BOUNDS VOLUMES -- COVERAGE ARITHMETIC\n")

    a("  TOWER, adopted (tower 5.1 :1023-1024): centre (0,0,1050) half (1100,1100,2400)")
    a(f"    x in [{-VOL_T_HALF[0]:.0f}, {VOL_T_HALF[0]:.0f}]   "
      f"y in [{-VOL_T_HALF[1]:.0f}, {VOL_T_HALF[1]:.0f}]   "
      f"z in [{VOL_T_CENTRE[2]-VOL_T_HALF[2]:.0f}, {VOL_T_CENTRE[2]+VOL_T_HALF[2]:.0f}]")
    a("")
    a("    requirement                     needed      have     verdict")
    need = [("yard half-extent X (D29)", YARD_HX, VOL_T_HALF[0]),
            ("yard half-extent Y (D29)", YARD_HY, VOL_T_HALF[1]),
            ("Z4 deck half (D10)", 500.0, VOL_T_HALF[0]),
            ("roof deck half (D19)", ROOF_R, VOL_T_HALF[0]),
            ("lamp apex (D21) z", 2200.0, VOL_T_CENTRE[2] + VOL_T_HALF[2]),
            ("kill-Z margin", -1350.0, VOL_T_CENTRE[2] - VOL_T_HALF[2])]
    for label, n, h in need:
        ok = h >= n
        a(f"    {label:<30}{n:8.0f}{h:9.0f}   {'ok' if ok else 'SHORT by %.0f' % (n - h)}")
    a("")
    a("    *** FAIL: the volume does not contain the yard. ***")
    a(f"    D29 gives a 3000 x 2400 cm yard -> half extents {YARD_HX:.0f} x {YARD_HY:.0f}.")
    a(f"    The volume gives {VOL_T_HALF[0]:.0f} x {VOL_T_HALF[1]:.0f}.  It is short")
    a(f"    {YARD_HX-VOL_T_HALF[0]:.0f} cm in X and {YARD_HY-VOL_T_HALF[1]:.0f} cm in Y.")
    a("    Spec 5.1 reason 3 claims '(1100,1100) ... enough for the yard'.  It is")
    a("    not.  Spec 5.1 reason 3 also claims the volume covers 'the first 1.6 m")
    a("    of the bridge'.  The bridge starts at x=440 (D23), the volume ends at")
    a(f"    x=1100, so it covers {1100-440:.0f} cm = 6.6 m, not 1.6 m.  Both")
    a("    statements in that cell are arithmetically wrong.")
    a("    Consequence: Grandpa's WanderRadius=1800 (GNThreat.h:42) around his")
    a("    anchor at (-380,-300) reaches x in [-2180,1420], y in [-2100,1500] --")
    a("    well outside the volume.  Those MoveToLocation calls resolve to")
    a("    nothing.  Not fatal (he clumping near the anchor is accepted, 5.4),")
    a("    but it is not what the spec says it is.")
    a("")
    a("    FIX: half-extent (1600, 1400, 2400), centre (0,0,1050) unchanged.")
    a(f"    That covers the yard with {1600-YARD_HX:.0f}/{1400-YARD_HY:.0f} cm spare and")
    a("    still reaches z=3450.  5.1's other three objections to BUILD_ORDER:253")
    a("    (the Z clip, the +400 X offset, the missing kill-Z margin) all remain")
    a("    valid; only the yard claim changes.")
    a("")

    a("  HOME, adopted (home spec 3.8 :673): centre (400,0,250) half (1600,1400,450)")
    a(f"    x in [{VOL_H_CENTRE[0]-VOL_H_HALF[0]:.0f}, {VOL_H_CENTRE[0]+VOL_H_HALF[0]:.0f}]  "
      f"y in [{-VOL_H_HALF[1]:.0f}, {VOL_H_HALF[1]:.0f}]  "
      f"z in [{VOL_H_CENTRE[2]-VOL_H_HALF[2]:.0f}, {VOL_H_CENTRE[2]+VOL_H_HALF[2]:.0f}]")
    a("")
    a("    requirement                        needed     have    verdict")
    a(f"    {'courtyard half X (H0 1400 wide)':<32}{700.0:8.0f}{VOL_H_HALF[0]:9.0f}   ok")
    a(f"    {'courtyard half Y (H0 1100 deep)':<32}{550.0:8.0f}{VOL_H_HALF[1]:9.0f}   ok")
    a(f"    {'interior half X (x up to 1020)':<32}{620.0:8.0f}{VOL_H_HALF[0]:9.0f}   ok")
    a(f"    {'stairwell 9 m rise (H1->H2)':<32}{HOME_STAIR_RISE:8.0f}"
      f"{VOL_H_CENTRE[2]+VOL_H_HALF[2]:9.0f}   SHORT by {HOME_STAIR_RISE-(VOL_H_CENTRE[2]+VOL_H_HALF[2]):.0f}")
    a("")
    a("    *** FAIL: the volume clips the stairwell. ***")
    a(f"    Home spec :488 puts H1's 'stairwell shaft rising 9 m to H2'.  The")
    a(f"    volume's top face is z = {VOL_H_CENTRE[2]+VOL_H_HALF[2]:.0f} cm.  H2, the")
    a("    corridor that is the spine of the level (H2 -> {H3|H5} -> H4 -> H6),")
    a(f"    sits at z=900 in my table, so {HOME_STAIR_RISE-(VOL_H_CENTRE[2]+VOL_H_HALF[2]):.0f} cm of the")
    a("    rise and the top of the shaft have no navmesh at all.  Every interior")
    a("    TargetPoint would sit on nothing.")
    a("    FIX: half-extent z 450 -> 1100, centre z 250 -> 550, giving")
    a(f"    z in [{550-1100:.0f}, {550+1100:.0f}] = [-550, 1650].  Covers 9 m of stair,")
    a("    the 250 cm ceiling, and 750 cm of headroom above the H2 floor.")
    a("")
    a("  *** SECOND HOME FINDING, and it is the same bug the Tower already fixed ***")
    a("  Home spec 3.8 :675 sets Agent height = 120 cm and justifies it:")
    a("    'a 120 cm agent also fits under the corridor's low transom/bulkhead")
    a("     panels, which is how a 192 cm Grandpa is kept out of the corridor.'")
    a("  That reasoning is inverted.  A SHORTER agent generates MORE navmesh,")
    a("  not less.  A 120 cm agent happily generates a corridor under a 150 cm")
    a("  bulkhead, so Recast would route Grandpa down a passage his 192 cm body")
    a("  cannot occupy -- precisely the failure LEVEL_BUILD_MASTER.md:452-458")
    a("  rejects, and precisely what the Tower spec corrected at 5.3.  The stated")
    a("  mechanism is impossible.  Master :450 already proposes 190 for Home.")
    a("  ADOPT 190 for Home, for the same reason as the Tower.")
    a("")
    a("  The bulkhead panels themselves have NO dimension anywhere in the spec, so")
    a("  the *outcome* the spec wanted cannot be verified.  To get it with a")
    a("  190 cm agent, the panel underside must be < 190 cm.  If the corridor")
    a("  bulkhead is to keep Grandpa out, spec it at 175-185 cm: above the 164")
    a("  player (+11 to +21), below the 190 agent (-5 to -15), below Grandpa's 192.")
    a("  That is the same band the Tower uses, and it costs no extra machinery.")
    return "\n".join(out)


def park_check():
    out = []
    a = out.append
    a("L_ParkNight -- READ OUT OF THE .umap, NO EDITOR\n")
    a(f"  file: Content/GrandpaNight/Maps/L_ParkNight.umap, {148395} bytes, "
      "DateModified 2026.09.27-00.26.13")
    a("  The export text is plain inside the file; these were read directly:")
    a("    NavMeshBoundsVolume_0      present, tag 'NavMeshBounds_Park'")
    a("    RecastNavMesh-Default      present")
    a("    BP_Threat_C_0              present, parent BP_Threat_C, class GNThreat")
    a("    NavArea_Null / NavArea_LowHeight / NavArea_Default   referenced")
    a("    LevelBoundsExtent   V(X=7200.00, Y=7200.00, Z=172.08)")
    a("    LevelBoundsLocation V(Z=155.92)")
    a("")
    a(f"  *** the wall count is {len(PARK_WALLS)}, not 17 ***")
    a("  N0-N4 = 5, S0-S3 = 4, W0-W3 = 4, E0-E4 = 5.  Total 18 ParkWall actors.")
    a("")
    a("  LEVEL BOUNDS -> the agent height question, answered")
    a("    z spans 155.92 - 172.08 = -16.16 to 155.92 + 172.08 = 328.0 cm.")
    a("    The whole park is 3.4 m tall and has no roof.  A 190 cm agent finds")
    a("    open sky above every surface, so headroom is never the constraint")
    a("    here -- 190 costs the park nothing.  The 172 cm Z extent is terrain")
    a("    relief plus props, not a ceiling.")
    a("")
    a("  PLAN COVERAGE")
    a(f"    park is 36 m x 32 m  ->  x +/-{PARK_HX:.0f}, y +/-{PARK_HY:.0f} cm")
    a("    a 70 cm agent in a 3600 x 3200 open field: trivially covered IF the")
    a("    volume is at least that big.  Gazebo (r 395) and Carousel (r 387) are")
    a("    obstacles, not chokepoints -- the player walks round them on a")
    a("    thousands-of-cm clear field.")
    a("    18 wall segments on the perimeter: if they are 30-40 cm thick and sit")
    a("    ON the +/-1800 / +/-1600 line, the walkable field shrinks to")
    a(f"    ~{PARK_HX-40:.0f} x {PARK_HY-40:.0f} cm.  Still trivial.  The volume")
    a("    must however reach the OUTER face of the walls, so it needs at least")
    a(f"    x +/-{PARK_HX+40:.0f}, y +/-{PARK_HY+40:.0f} cm, not +/-1800 / +/-1600.")
    a("")
    a("  *** THE FINDING THAT MATTERS: agent values are NOT on the instance ***")
    a("  The 514-byte export block for RecastNavMesh-Default contains exactly one")
    a("  float32 in the 1..1000 range (32.0) and no 34.0, 35.0, 144.0 or 190.0.")
    a("  The NavMeshBoundsVolume_0 block likewise carries no agent floats.  So no")
    a("  AgentRadius / AgentHeight override is serialised on either actor and")
    a("  both are running on ARecastNavMesh / ANavMeshBoundsVolume class")
    a("  defaults.  In UE those are radius 34, height 144, step 45, climb 40.")
    a("")
    a("  That is a real problem, and it is the master doc's own problem:")
    a("    - h=144 is BELOW the player's 164 cm capsule.  Recast would generate")
    a("      navmesh under a 150 cm gap that the player physically cannot walk")
    a("      through.  Anywhere in the park with a covered passage or a low")
    a("      wall, Grandpa paths into geometry the player cannot enter.")
    a("    - h=144 is far below the 178 cm band, so if a 178 cm passage is ever")
    a("      added to the Park (e.g. under the new wall line) the mechanic")
    a("      silently stops working there.")
    a("  The project-wide fix is the same one the Tower already adopted: set")
    a("  radius 35 / height 190 on this actor.  It costs nothing in a level with")
    a("  no roofs (see the bounds above).")
    a("")
    a("  I could not decode the NavMeshBoundsVolume_0 transform or the agent")
    a("  numbers to certainty -- the tagged-property stream needs the package's")
    a("  FName map, which is not in a form I could index offline, and I will not")
    a("  guess a number.  Main thread, run these against the live editor:")
    a("")
    a("    1) volume transform + size")
    a("       unreal_editor MCP: toolset 'EditorApp', tool 'execute_python'")
    a("         import unreal")
    a("         for a in unreal.EditorLevelLibrary.get_all_level_actors():")
    a("             if a.get_class().get_name() in ('NavMeshBoundsVolume',"
      " 'RecastNavMesh'):")
    a("                 print(a.get_name(), a.get_class().get_name(),"
      " a.get_actor_location(), a.get_actor_scale3d())")
    a("         b = [a for a in unreal.EditorLevelLibrary.get_all_level_actors()")
    a("              if a.get_name() == 'NavMeshBoundsVolume_0'][0]")
    a("         print('brush', b.brush_component.get_editor_property('bounds'))")
    a("")
    a("    2) the agent numbers, which is the one that actually matters")
    a("         r = [a for a in unreal.EditorLevelLibrary.get_all_level_actors()")
    a("              if a.get_name() == 'RecastNavMesh-Default'][0]")
    a("         c = r.get_editor_property('nav_data_config')")
    a("         print('radius', c.get_editor_property('agent_radius'))")
    a("         print('height', c.get_editor_property('agent_height'))")
    a("         print('step  ', c.get_editor_property('agent_step_height'))")
    a("         print('climb ', c.get_editor_property('agent_max_climb'))")
    a("         v = [a for a in unreal.EditorLevelLibrary.get_all_level_actors()")
    a("              if a.get_name() == 'NavMeshBoundsVolume_0'][0]")
    a("         print('inset ', v.get_editor_property('edge_inset'))")
    a("")
    a("    3) what the park actually baked (the number that settles it)")
    a("         import unreal, math")
    a("         sys = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)")
    a("         nav = unreal.NavigationSystemV1")
    a("         p = unreal.Vector()")
    a("         hits = nav.get_random_points_in_navigable_radius")
    a("         # or, cheaper and decisive:")
    a("         print(unreal.SystemLibrary.get_actor_bounds")
    a("                (unreal.EditorLevelLibrary.get_all_level_actors()[0], True))")
    a("    Practical version: with the editor open, PIE, then")
    a("      showdebug navigation")
    a("    and confirm the green navmesh covers the field and stops at the walls.")
    return "\n".join(out)


def rung_pitch_status():
    return ("UNSPECIFIED: the tower spec never states a ladder rung pitch. "
            "Mesh is 60W x 30D x 420H with 'rungs face +Y' "
            "(level_tower_spec_2026-09-27.md:385, :932). "
            "GOST 12.2.6000-2 practical range is 250-300 mm. "
            "Cannot be validated from the spec; must be fixed by the mesh author.")


# ---------------------------------------------------------------------------
# 4.  PNG WRITER  (numpy + stdlib zlib/struct.  No Pillow.)
# ---------------------------------------------------------------------------

FONT = {
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
    "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####",
    "3": "#####|...#.|..#..|...#.|....#|#...#|.###.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
    "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.",
    "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
    "D": "###..|#..#.|#...#|#...#|#...#|#..#.|###..",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.###.",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.",
    "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#",
    "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    ".": ".....|.....|.....|.....|.....|.##..|.##..",
    ",": ".....|.....|.....|.....|.##..|.##..|.#...",
    "-": ".....|.....|.....|#####|.....|.....|.....",
    "_": ".....|.....|.....|.....|.....|.....|#####",
    "/": "....#|....#|...#.|..#..|.#...|#....|#....",
    ":": ".....|.##..|.##..|.....|.##..|.##..|.....",
    "(": "...#.|..#..|.#...|.#...|.#...|..#..|...#.",
    ")": ".#...|..#..|...#.|...#.|...#.|..#..|.#...",
    "=": ".....|.....|#####|.....|#####|.....|.....",
    "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "*": ".....|#.#.#|.###.|#####|.###.|#.#.#|.....",
    "#": ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.",
    ">": "#....|.#...|..#..|...#.|..#..|.#...|#....",
    "<": "....#|...#.|..#..|.#...|..#..|...#.|....#",
    " ": ".....|.....|.....|.....|.....|.....|.....",
}

# palette (RGB)
C_BG        = (14, 16, 22)
C_WALK      = (58, 132, 96)      # walkable surface
C_WALK_EDGE = (120, 214, 168)
C_BLOCK     = (150, 52, 52)      # blocked / impassable
C_BLOCK_ED  = (214, 118, 110)
C_GAP       = (255, 176, 32)     # the 178 cm gap -- the mechanic
C_GAP_ED    = (255, 226, 150)
C_FOOT      = (255, 255, 255)    # 70 cm agent footprint
C_FOOT2     = (255, 120, 220)    # 88 cm Grandpa footprint
C_GRID      = (34, 38, 48)
C_GRID_MAJ  = (58, 66, 82)
C_TEXT      = (206, 214, 228)
C_VOL       = (120, 170, 255)
C_VOL_BAD   = (255, 96, 96)
C_AXIS      = (90, 100, 120)


class Canvas:
    def __init__(self, w, h, bg=C_BG):
        self.w, self.h = w, h
        self.px = np.zeros((h, w, 3), dtype=np.uint8)
        self.px[:, :] = bg
        self.clip = None          # None, or (x0, y0, x1, y1)

    def push_clip(self, x0, y0, x1, y1):
        self.clip = (int(x0), int(y0), int(x1), int(y1))

    def pop_clip(self):
        self.clip = None

    def _c(self, x0, y0, x1, y1):
        if self.clip is None:
            return (x0, y0, x1, y1)
        c = self.clip
        return (max(x0, c[0]), max(y0, c[1]), min(x1, c[2]), min(y1, c[3]))

    def rect(self, x0, y0, x1, y1, col, fill=True, width=1):
        """Pixel-space rect, inclusive, clipped."""
        x0, x1 = sorted((int(round(x0)), int(round(x1))))
        y0, y1 = sorted((int(round(y0)), int(round(y1))))
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w - 1, x1); y1 = min(self.h - 1, y1)
        if self.clip is not None:
            x0, y0, x1, y1 = self._c(x0, y0, x1, y1)
        if x1 < x0 or y1 < y0:
            return
        if fill:
            self.px[y0:y1 + 1, x0:x1 + 1] = col
        else:
            for t in range(width):
                a, b = y0 + t, y1 - t
                c, d = x0 + t, x1 - t
                if b < a or d < c:
                    break
                if b >= y0 and a <= y1:
                    self.px[a:b + 1, c] = col
                    self.px[a:b + 1, d] = col
                if d >= x0 and c <= x1:
                    self.px[a, c:d + 1] = col
                    self.px[b, c:d + 1] = col

    def disc(self, cx, cy, r, col, fill=True):
        cx, cy, r = int(round(cx)), int(round(cy)), int(round(r))
        if r < 1:
            return
        y0, y1 = max(0, cy - r), min(self.h - 1, cy + r)
        x0, x1 = max(0, cx - r), min(self.w - 1, cx + r)
        if self.clip is not None:
            x0, y0, x1, y1 = self._c(x0, y0, x1, y1)
            if x1 < x0 or y1 < y0:
                return
        for y in range(y0, y1 + 1):
            dy = y - cy
            hw = int(math.sqrt(max(0, r * r - dy * dy)))
            if hw == 0:
                continue
            xa, xb = max(0, cx - hw), min(self.w - 1, cx + hw)
            if self.clip is not None:
                xa = max(xa, self.clip[0])
                xb = min(xb, self.clip[2])
            if xb < xa:
                continue
            if fill:
                self.px[y, xa:xb + 1] = col
            else:
                self.px[y, xa] = col
                self.px[y, xb] = col
        if not fill:
            for t in range(1, 3):
                rr = r - t
                if rr < 1:
                    break
                for y in range(max(0, cy - rr), min(self.h - 1, cy + rr) + 1):
                    dy = y - cy
                    hw = int(math.sqrt(max(0, rr * rr - dy * dy)))
                    if hw == 0:
                        continue
                    for xx in (cx - hw, cx + hw):
                        if 0 <= xx < self.w and 0 <= y < self.h:
                            if self.clip is None or (self.clip[0] <= xx <= self.clip[2]
                                                     and self.clip[1] <= y <= self.clip[3]):
                                self.px[y, xx] = col
                for x in range(max(0, cx - rr), min(self.w - 1, cx + rr) + 1):
                    dx = x - cx
                    hw = int(math.sqrt(max(0, rr * rr - dx * dx)))
                    if hw == 0:
                        continue
                    for yy in (cy - hw, cy + hw):
                        if 0 <= x < self.w and 0 <= yy < self.h:
                            if self.clip is None or (self.clip[0] <= x <= self.clip[2]
                                                     and self.clip[1] <= yy <= self.clip[3]):
                                self.px[yy, x] = col

    def ring(self, cx, cy, r_out, r_in, col):
        """Filled annulus."""
        cx, cy = int(round(cx)), int(round(cy))
        for y in range(max(0, cy - r_out), min(self.h - 1, cy + r_out) + 1):
            dy = y - cy
            if abs(dy) > r_out:
                continue
            o = math.sqrt(max(0.0, r_out * r_out - dy * dy))
            i2 = r_out * r_out - dy * dy
            i = math.sqrt(max(0.0, i2 - r_in * r_in)) if i2 > r_in * r_in else 0
            xa, xb = max(0, int(cx - o)), min(self.w - 1, int(cx + o))
            if xb < xa:
                continue
            self.px[y, xa:xb + 1] = col
            xa2 = max(0, int(cx - i)); xb2 = min(self.w - 1, int(cx + i))
            if xb2 >= xa2:
                self.px[y, xa2:xb2 + 1] = C_BG

    def text(self, x, y, s, col=C_TEXT, scale=1):
        cx = int(x)
        for ch in s:
            g = FONT.get(ch, FONT.get(ch.upper()))
            if g is None:
                cx += 6 * scale
                continue
            rows = g.split("|")
            for ry, row in enumerate(rows):
                for rx, c in enumerate(row):
                    if c == "#":
                        for sy in range(scale):
                            for sx in range(scale):
                                xx = cx + rx * scale + sx
                                yy = int(y) + ry * scale + sy
                                if 0 <= xx < self.w and 0 <= yy < self.h:
                                    self.px[yy, xx] = col
            cx += 6 * scale

    def save(self, path):
        raw = b"".join(b"\x00" + self.px[y].tobytes() for y in range(self.h))
        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 6))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)


class Plan:
    """World(cm) -> pixel mapping, X right, Y up, fitted to an explicit PIXEL RECT."""

    def __init__(self, canvas, x0, x1, y0, y1, rx=0, ry=0, rw=None, rh=None,
                 pad=30, top=22, bottom=26):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.cv = canvas
        self.rx, self.ry = rx, ry
        if rw is None:
            rw = canvas.w - rx
        if rh is None:
            rh = canvas.h - ry
        avail_w = rw - 2 * pad
        avail_h = rh - top - bottom
        self.s = min(avail_w / (x1 - x0), avail_h / (y1 - y0))
        self.ox = rx + pad + (avail_w - (x1 - x0) * self.s) / 2.0
        self.oy = ry + top + avail_h - (avail_h - (y1 - y0) * self.s) / 2.0

    def X(self, x): return self.ox + (x - self.x0) * self.s
    def Y(self, y): return self.oy - (y - self.y0) * self.s
    def L(self, cm): return cm * self.s

    def grid(self, step=100.0, major=500.0, label_every=500.0):
        gx = math.floor(self.x0 / step) * step
        while gx <= self.x1:
            majorish = abs(gx % major) < 1e-6
            col = C_GRID_MAJ if majorish else C_GRID
            self.cv.rect(self.X(gx), self.Y(self.y1), self.X(gx), self.Y(self.y0), col)
            if majorish and abs(gx % label_every) < 1e-6:
                self.cv.text(self.X(gx) + 2, self.Y(self.y1) - 12, f"{int(gx)}", C_GRID_MAJ)
            gx += step
        gy = math.floor(self.y0 / step) * step
        while gy <= self.y1:
            majorish = abs(gy % major) < 1e-6
            col = C_GRID_MAJ if majorish else C_GRID
            self.cv.rect(self.X(self.x0), self.Y(gy), self.X(self.x1), self.Y(gy), col)
            if majorish:
                self.cv.text(self.X(self.x0) + 2, self.Y(gy) - 12, f"{int(gy)}", C_GRID_MAJ)
            gy += step
        self.cv.rect(self.X(self.x0), self.Y(self.y0), self.X(self.x1), self.Y(self.y0), C_AXIS)
        self.cv.rect(self.X(self.x0), self.Y(self.y0), self.X(self.x0), self.Y(self.y1), C_AXIS)

    def foot(self, cx, cy, w_cm, col, label=None):
        """Draw the agent footprint centred at world (cx,cy)."""
        h = self.L(w_cm) / 2.0
        self.cv.rect(self.X(cx) - h, self.Y(cy) - h,
                     self.X(cx) + h, self.Y(cy) + h, col, fill=False, width=2)

    def box(self, x0, y0, x1, y1, col, fill=False, width=2):
        self.cv.rect(self.X(x0), self.Y(y1), self.X(x1), self.Y(y0), col, fill, width)

    def circ(self, cx, cy, r, col, fill=False):
        self.cv.disc(self.X(cx), self.Y(cy), self.L(r), col, fill)

    def legend(self, x, y, items):
        for i, (col, label) in enumerate(items):
            yy = y + i * 15
            self.cv.rect(x, yy, x + 13, yy + 9, col, fill=True)
            self.cv.rect(x, yy, x + 13, yy + 9, col, fill=False, width=1)
            self.cv.text(x + 19, yy + 1, label, C_TEXT)

    def header(self, title, lines):
        self.cv.text(24, 16, title, (255, 255, 255), 2)
        for i, ln in enumerate(lines):
            self.cv.text(24, 42 + i * 13, ln, C_TEXT)


# ---------------------------------------------------------------------------
# 5.  THE THREE PLOTS
# ---------------------------------------------------------------------------

def panel(cv, x, y, w, h, title, x0, x1, y0, y1, sub=""):
    """A titled sub-plan inside a canvas rect, with its own world->pixel map."""
    cv.pop_clip()
    cv.rect(x, y, x + w, y + h, (26, 30, 40), fill=True)
    cv.rect(x, y, x + w, y + 19, (34, 38, 50), fill=True)
    cv.rect(x, y, x + w, y + 19, C_VOL, fill=False, width=1)
    cv.rect(x, y, x + w, y + h, (70, 80, 100), fill=False, width=1)
    cv.text(x + 6, y + 6, title, (255, 255, 255))
    if sub:
        cv.text(x + w - 7 * len(sub) - 6, y + 6, sub, (150, 160, 180))
    p = Plan(cv, x0, x1, y0, y1, rx=x, ry=y, rw=w, rh=h, pad=36, top=26, bottom=30)
    p.grid(100, 500)
    cv.push_clip(x + 1, y + 20, x + w - 1, y + h - 1)
    return p


def endpanel(cv):
    cv.pop_clip()


def plot_tower(path):
    CW, CH = 1680, 1240
    cv = Canvas(CW, CH)
    cv.text(24, 14, "L_TOWERNIGHT  -  NAVMESH CLEARANCE, PER-DECK PLANS  (TOP-DOWN ORTHO, 1 M GRID, CM LABELS)", (255, 255, 255), 2)
    cv.text(24, 40, "AGENT r35 h190   PLAYER r34 h164   GRANDPA r44 h192     (GNCharacter.cpp:23, GNThreat.cpp:24)   "
                    "WHITE 70 CM = NAV AGENT     PINK 88 CM = GRANDPA     BOTH DRAWN ON EVERY CORRIDOR", (170, 180, 200))
    cv.text(24, 56, "EACH DECK IS ITS OWN PANEL.  A STACKED OVERLAY HIDES THE RINGS UNDER THE TANK AND WAS REJECTED BY THE EYES GATE.", (255, 150, 60))

    PW, PH = 812, 500
    LX, RX = 22, 862
    R1, R2 = 78, 596

    # ---------------- PANEL 1: Z0 ground -- yard + pump hall ----------------
    p = panel(cv, LX, R1, PW, PH, "1  Z0 GROUND   YARD 3000x2400  +  PUMP HALL 1100x900  h240", -1580, 1580, -1280, 1280)
    p.box(-YARD_HX, -YARD_HY, YARD_HX, YARD_HY, C_WALK, fill=True)
    p.box(-YARD_HX, -YARD_HY, YARD_HX, YARD_HY, C_WALK_EDGE, fill=False, width=2)
    # volume overlay: adopted 1100x1100 vs recommended 1600x1400
    p.box(-1100, -1100, 1100, 1100, C_VOL_BAD, fill=False, width=2)
    p.box(-1600, -1400, 1600, 1400, C_VOL, fill=False, width=2)
    # rollershutter + hall
    p.box(-150, -480, 150, -450, C_WALK, fill=True)
    p.box(-150, -480, 150, -450, C_WALK_EDGE, fill=False, width=2)
    p.box(-550, -450, 550, 450, C_WALK, fill=True)
    p.box(-550, -450, 550, 450, C_WALK_EDGE, fill=False, width=2)
    cv.text(p.X(-545), p.Y(415), "Z0 PUMP HALL  1100 x 900  h240", C_WALK_EDGE)
    cv.text(p.X(-540), p.Y(-505), "ROLLERSHUTTER  300 W x 240 H", C_WALK_EDGE)
    # yard props from spec :325-340
    for bx, by, lbl in [(-1500, 0, "GATE"), (-1150, -380, "B1"), (-980, -400, "B2"), (-820, -390, "B3")]:
        p.foot(bx, by, 40, C_BLOCK)
        cv.text(p.X(bx) - 10, p.Y(by) + 16, lbl, C_BLOCK_ED)
    # start / threat
    p.foot(0, -900, AGENT_DIAMETER, C_FOOT)
    p.foot(0, -900, GRANDPA_DIAMETER, C_FOOT2)
    cv.text(p.X(30), p.Y(-915), "PlayerStart (0,-900)", C_TEXT)
    p.foot(-380, -300, AGENT_DIAMETER, C_FOOT)
    p.foot(-380, -300, GRANDPA_DIAMETER, C_FOOT2)
    cv.text(p.X(-370), p.Y(-330), "Grandpa anchor (-380,-300)", C_TEXT)
    # the clip: the yard outside the adopted volume
    for (ax0, ay0, ax1, ay1) in [(-YARD_HX, -YARD_HY, -1100, YARD_HY),
                                 (1100, -YARD_HY, YARD_HX, YARD_HY),
                                 (-1100, -YARD_HY, 1100, -1100),
                                 (-1100, 1100, 1100, YARD_HY)]:
        p.box(ax0, ay0, ax1, ay1, C_VOL_BAD, fill=False, width=1)
    endpanel(cv)
    cv.text(LX + 8, R1 + PH - 14, "RED BOX 2200x2200 = ADOPTED VOLUME.  IT STOPS 400 CM SHORT OF THE YARD IN X, 100 IN Y.", C_VOL_BAD)
    cv.text(LX + 8, R1 + PH - 28, "BLUE 3200x2800 = RECOMMENDED.  BOTH FOOTPRINTS FIT ANYWHERE ON THIS PANEL.", C_VOL)

    # ---------------- PANEL 2: the shaft ring, the 180 corridor ------------
    p = panel(cv, RX, R1, PW, PH, "2  SHAFT Z1/Z2/Z3   500 SHAFT - 140 WELL = 180 RING   h240", -300, 300, -300, 300)
    bands = [(-250, 70, 250, 250), (-250, -250, 250, -70), (-250, -70, 70, 70), (70, -70, 250, 70)]
    for b in bands:
        p.box(*b, C_WALK, fill=True)
    p.box(-250, -250, 250, 250, C_WALK_EDGE, fill=False, width=2)
    p.box(-70, -70, 70, 70, C_BG, fill=True)
    p.box(-70, -70, 70, 70, C_BLOCK_ED, fill=False, width=2)
    cv.text(p.X(-150), p.Y(-92), "LADDER WELL 140x140 = REAL HOLE, NO NAVMESH", C_BLOCK_ED)
    # slot S1, 90 wide, standing on the north ring
    p.box(-45, 160, 45, 250, C_GAP, fill=True)
    p.box(-45, 160, 45, 250, C_GAP_ED, fill=False, width=2)
    cv.text(p.X(52), p.Y(146), "S1  90 W x 178 H", C_GAP_ED)
    for cy, lbl in [(160, "N ring 180"), (-160, "S ring 180")]:
        p.foot(0, cy, AGENT_DIAMETER, C_FOOT)
        p.foot(0, cy, GRANDPA_DIAMETER, C_FOOT2)
    p.foot(-160, 0, AGENT_DIAMETER, C_FOOT)
    p.foot(-160, 0, GRANDPA_DIAMETER, C_FOOT2)
    # in the slot, both footprints -- they nearly fill it
    p.foot(0, 205, AGENT_DIAMETER, C_FOOT)
    p.foot(0, 205, GRANDPA_DIAMETER, C_FOOT2)
    cv.text(p.X(52), p.Y(118), "slot 90 vs pink 88 = 2 cm to spare", C_GAP_ED)
    # dimension witness for the 180 ring, placed EAST of the slot so nothing overlaps
    for yy in (70, 250):
        cv.rect(p.X(140), p.Y(yy), p.X(246), p.Y(yy), C_AXIS)
    for xx in (140, 246):
        cv.rect(p.X(xx), p.Y(70), p.X(xx) + 1, p.Y(250), C_AXIS)
    cv.text(p.X(150), p.Y(163), "180", C_AXIS)
    cv.text(p.X(150), p.Y(130), "RING", C_AXIS)
    endpanel(cv)
    cv.text(RX + 8, R1 + PH - 28, "180 RING: 180 - 2x35 = 110 NET.  BOTH FOOTPRINTS CLEAR IT WITH ROOM.", C_WALK_EDGE)
    cv.text(RX + 8, R1 + PH - 14, "S1 SLOT: 90 - 2x35 = 20 NET = 0.42 VOXELS.  NO POLYGON EVER.", C_GAP_ED)

    # ---------------- PANEL 3: Z4 tank ring + the 45 cm inset -------------
    p = panel(cv, LX, R2, PW, PH, "3  Z4 TANK RING   DECK 1000x1000  TANK r340  RING 160  (z1600)", -560, 560, -560, 560)
    for b in [(-500, 340, 500, 500), (-500, -500, 500, -340), (-500, -340, -340, 340), (340, -340, 500, 340)]:
        p.box(*b, C_WALK, fill=True)
    p.box(-500, -500, 500, 500, C_WALK_EDGE, fill=False, width=2)
    # the net-after-inset line, 45 cm in from the ring's outer edge
    p.box(-455, -455, 455, 455, C_VOL_BAD, fill=False, width=1)
    p.circ(0, 0, 340, C_BLOCK, fill=True)
    p.circ(0, 0, 340, C_BLOCK_ED, fill=False)
    p.circ(0, 0, 332, C_BLOCK_ED, fill=False)
    cv.text(p.X(-330), p.Y(-10), "TANK", C_BLOCK_ED)
    for cy in (420, -420):
        p.foot(0, cy, AGENT_DIAMETER, C_FOOT)
        p.foot(0, cy, GRANDPA_DIAMETER, C_FOOT2)
    p.foot(-420, 0, AGENT_DIAMETER, C_FOOT)
    p.foot(-420, 0, GRANDPA_DIAMETER, C_FOOT2)
    # and what survives the 45 cm inset
    p.foot(0, 457, AGENT_DIAMETER, C_FOOT)
    p.foot(0, 457, GRANDPA_DIAMETER, C_FOOT2)
    cv.text(p.X(40), p.Y(500), "ring 160 - 2x45 inset = 70 = EXACTLY one agent diameter", C_VOL_BAD)
    endpanel(cv)
    cv.text(LX + 8, R2 + PH - 28, "WITHOUT INSET: 160 - 70 = 90 NET, PINK FITS.  WITH INSET: 70 NET, PINK 88 DOES NOT FIT.", C_WALK_EDGE)
    cv.text(LX + 8, R2 + PH - 14, "Z4 IS THE ONE DECK WHERE THE 45 CM EDGE INSET ERASES THE NAVMESH RING.  DROP INSET TO 30 HERE.", C_VOL_BAD)

    # ---------------- PANEL 4: the objective run ------------------------
    p = panel(cv, RX, R2, PW, PH, "4  Z7 OBJECTIVE RUN   ROOF EDGE x440 -> BRIDGE 160 W -> WINDOW 130x180  (z1980)", 340, 2870, -250, 250)
    # roof deck edge, drawn as a stub: the r440 disc is mostly off this window
    p.box(340, -440, 440, 440, C_WALK, fill=True)
    p.box(340, -440, 440, 440, C_WALK_EDGE, fill=False, width=2)
    cv.text(p.X(352), p.Y(300), "ROOF DECK r440", C_WALK_EDGE)
    p.box(440, -80, 2640, 80, C_WALK, fill=True)
    p.box(440, -80, 2640, 80, C_WALK_EDGE, fill=False, width=2)
    p.box(2640, -65, 2850, 65, C_GAP, fill=True)
    p.box(2640, -65, 2850, 65, C_GAP_ED, fill=False, width=2)
    for yy in (-80, 80):
        cv.rect(p.X(700), p.Y(yy), p.X(2600), p.Y(yy), C_WALK_EDGE)
    for yy in (-65, 65):
        cv.rect(p.X(2660), p.Y(yy), p.X(2840), p.Y(yy), C_GAP_ED)
    cv.text(p.X(520), p.Y(132), "BRIDGE 160 W  ->  160 - 2x35 = 90 NET = 1.88 VOXELS @48", C_WALK_EDGE)
    cv.text(p.X(2560), p.Y(132), "WINDOW 130 W x 180 H", C_GAP_ED)
    for cx in (900, 1800, 2500):
        p.foot(cx, 0, AGENT_DIAMETER, C_FOOT)
        p.foot(cx, 0, GRANDPA_DIAMETER, C_FOOT2)
    p.foot(2740, 0, AGENT_DIAMETER, C_FOOT)
    p.foot(2740, 0, GRANDPA_DIAMETER, C_FOOT2)
    p.foot(390, 0, AGENT_DIAMETER, C_FOOT)
    p.foot(390, 0, GRANDPA_DIAMETER, C_FOOT2)
    # width witness across the window
    cv.rect(p.X(2660), p.Y(-95), p.X(2660) + 1, p.Y(95), C_AXIS)
    cv.text(p.X(2400), p.Y(-130), "130 W", C_AXIS)
    endpanel(cv)

    # height-axis proof, in the free band ABOVE the plan.  A top-down plot
    # cannot show the 180-vs-192 argument, so it gets its own section.
    zx, zbase, zpx, zw = RX + 186, 766, 0.66, 200
    ZB = lambda h: zbase - h * zpx
    cv.rect(zx, ZB(WINDOW_H), zx + zw, ZB(0), C_GAP, fill=True)
    cv.rect(zx, ZB(WINDOW_H), zx + zw, ZB(0), C_GAP_ED, fill=False, width=2)
    cv.rect(zx, ZB(PLAYER_H), zx + zw, ZB(0), C_FOOT, fill=False, width=2)
    cv.rect(zx, ZB(GRANDPA_H), zx + zw, ZB(0), C_FOOT2, fill=False, width=2)
    cv.rect(zx - 16, ZB(0), zx + zw + 16, ZB(0) + 2, C_AXIS)
    cv.text(zx - 4, zbase + 8, "SILL 1980", C_AXIS)
    cv.text(RX + 30, 624, "WINDOW 130 x 180  -  HEIGHT AXIS, cm ABOVE THE SILL", (255, 255, 255))
    for h, lbl, col, side in [(WINDOW_H, "180 OPEN", C_GAP_ED, -1),
                              (PLAYER_H, "164 PLAYER OK", C_FOOT, 1),
                              (GRANDPA_H, "192 GRANDPA NO", C_FOOT2, 1)]:
        if side < 0:
            cv.rect(zx - 20, ZB(h), zx - 6, ZB(h) - 1, col)
            cv.text(zx - 20 - 7 * len(lbl), ZB(h) - 5, lbl, col)
        else:
            cv.rect(zx + zw + 6, ZB(h), zx + zw + 20, ZB(h) - 1, col)
            cv.text(zx + zw + 26, ZB(h) - 5, lbl, col)
    cv.text(RX + 30, R2 + 344, "PINK 192 RISES 12 CM ABOVE THE 180 OPENING.  THAT IS THE WHOLE MECHANIC.", C_FOOT2)
    cv.text(RX + 30, R2 + 360, "180 < 190 NAV AGENT, SO RECAST EMITS NO POLYGON;  130 - 70 = 60 SO WIDTH FAILS TOO.", C_GAP_ED)
    cv.text(RX + 30, R2 + 376, "GRANDPA PASSES THE WIDTH (130 - 88 = +42).  SPEC 5.2 CREDITS ONLY THE HEIGHT LOCK.", C_GAP_ED)

    # ---------------- bottom strip: volume coverage ----------------------
    ys = R2 + PH + 18
    cv.rect(22, ys, CW - 22, CH - 16, (20, 24, 32), fill=True)
    cv.rect(22, ys, CW - 22, CH - 16, (70, 80, 100), fill=False, width=1)
    cv.text(32, ys + 8, "NAVMESH BOUNDS VOLUME COVERAGE  (x / y half-extents, cm)", (255, 255, 255))
    rows = [("yard 3000x2400  (D29)                    NEEDS", 1500, 1200, None),
            ("ADOPTED  centre (0,0,1050)  half", 1100, 1100, C_VOL_BAD),
            ("RECOMMENDED  centre (0,0,1050)  half", 1600, 1400, C_VOL),
            ("Z4 deck 1000x1000                       NEEDS", 500, 500, None),
            ("roof deck r440 (D19)                    NEEDS", 440, 440, None),
            ("lamp apex 2200 (D21)              z NEEDS", 0, 0, None)]
    for i, (lbl, a, b, col) in enumerate(rows):
        yy = ys + 28 + i * 15
        if col:
            cv.text(32, yy, lbl, col)
        else:
            cv.text(32, yy, lbl, (170, 180, 200))
        cv.text(520, yy, f"X {a:>6.0f}   Y {b:>6.0f}", (200, 210, 225))
    cv.text(760, ys + 28, "SHORT 400 IN X, 100 IN Y  ->  FAIL", C_VOL_BAD)
    cv.text(760, ys + 43, "Z  -1350 .. +3450  (kill-Z margin kept)", (200, 210, 225))
    cv.text(760, ys + 73, "ADOPTED 1100x1100x2400  @ (0,0,1050)", C_VOL_BAD)
    cv.text(760, ys + 88, "RECOMMENDED 1600x1400x2400  @ (0,0,1050)", C_VOL)
    cv.save(path)


def plot_home(path):
    CW, CH = 1680, 940
    cv = Canvas(CW, CH)
    cv.text(24, 14, "L_HOMEDAWN  -  NAVMESH CLEARANCE, PER-AREA PLANS  (TOP-DOWN ORTHO, 1 M GRID, CM LABELS)", (255, 255, 255), 2)
    cv.text(24, 40, "AGENT r35 h190   PLAYER r34 h164   GRANDPA r44 h192     WHITE 70 CM = NAV AGENT     PINK 88 CM = GRANDPA", (170, 180, 200))
    cv.text(24, 56, "THE FAILURE ON THIS LEVEL IS VERTICAL, NOT HORIZONTAL: IN PLAN EVERY CORRIDOR PASSES.  THE VOLUME CLIPS THE STAIR.", (255, 150, 60))

    PW, PH = 812, 560
    LX, RX, R1 = 22, 862, 78

    # ---------------- PANEL 1: courtyard + door -------------------------
    p = panel(cv, LX, R1, PW, PH, "1  H0 COURTYARD 1400x1100  +  VESTIBULE 320x260  +  DOOR 90x200", -1000, 1200, -900, 900)
    p.box(-700, -550, 700, 550, C_WALK, fill=True)
    p.box(-700, -550, 700, 550, C_WALK_EDGE, fill=False, width=2)
    p.box(700, -450, 1020, -190, C_WALK, fill=True)
    p.box(700, -450, 1020, -190, C_WALK_EDGE, fill=False, width=2)
    p.circ(300, -200, 110, C_BLOCK, fill=True)
    p.circ(300, -200, 110, C_BLOCK_ED, fill=False)
    cv.text(p.X(200), p.Y(-120), "WELL  NavArea_Null", C_BLOCK_ED)
    p.box(700, -410, 820, -320, C_GAP, fill=True)
    p.box(700, -410, 820, -320, C_GAP_ED, fill=False, width=2)
    cv.text(p.X(640), p.Y(-450), "DOOR 90x200", C_GAP_ED)
    cv.text(p.X(700), p.Y(-175), "H1 VESTIBULE 320x260", C_WALK_EDGE)
    cv.text(p.X(-690), p.Y(520), "H0 COURTYARD 1400x1100", C_WALK_EDGE)
    for cx, cy, lbl in [(0, 0, "spawn"), (-500, 300, "approach"), (0, -450, "to door"), (860, -320, "H1")]:
        p.foot(cx, cy, AGENT_DIAMETER, C_FOOT)
        p.foot(cx, cy, GRANDPA_DIAMETER, C_FOOT2)
    p.foot(760, -365, AGENT_DIAMETER, C_FOOT)
    p.foot(760, -365, GRANDPA_DIAMETER, C_FOOT2)
    endpanel(cv)
    cv.text(LX + 8, R1 + PH - 28, "DOOR 90x200:  BOTH CAPSULES PASS (PINK 88 vs 90 = +2,  192 vs 200 = +8).", C_GAP_ED)
    cv.text(LX + 8, R1 + PH - 14, "ONLY 20 CM NET = 0.42 VOXELS, SO THE DOOR IS THE FINALE'S ONLY REAL GATE: the NavArea_Null swap.", C_VOL_BAD)

    # ---------------- PANEL 2: the interior at z=900 --------------------
    p = panel(cv, RX, R1, PW, PH, "2  INTERIOR AT z=900   H2 CORRIDOR -> H3/H5 -> H4 -> H6 WINDOW", -290, 960, -430, 530)
    for sid, name, z, x0, y0, x1, y1, cw, ch in HOME_SURFACES:
        if sid in ("H0", "H1"):          # H0 and H1 are at z=0, see panel 1
            continue
        p.box(x0, y0, x1, y1, C_WALK, fill=True)
        p.box(x0, y0, x1, y1, C_WALK_EDGE, fill=False, width=2)
        cv.text(p.X(x0) + 4, p.Y(y0) + 6, f"{sid} {cw:.0f}W", (12, 40, 32))
    for cx, cy in [(790, 0), (790, 250), (680, -200), (430, 180), (-30, 120), (-100, 370), (250, -270)]:
        p.foot(cx, cy, AGENT_DIAMETER, C_FOOT)
        p.foot(cx, cy, GRANDPA_DIAMETER, C_FOOT2)
    # the stair arrives here from H1 below -- mark the arrival, not the shaft
    p.box(700, -350, 880, -300, C_VOL, fill=False, width=1)
    cv.text(p.X(-285), p.Y(495), "H1 STAIR 0->900 ARRIVES AT H2 HERE  --  SEE PANEL 3", C_VOL_BAD)
    endpanel(cv)
    cv.text(RX + 8, R1 + PH - 28, "H2 CORRIDOR 180 W  ->  110 NET, BOTH FIT.  H7 BATHROOM 180 W, H6 ALCOVE 240 W: ALL FINE IN PLAN.", C_WALK_EDGE)
    cv.text(RX + 8, R1 + PH - 14, "NO LOW BULKHEAD IS DIMENSIONED ANYWHERE IN THE SPEC, SO THE STATED 120 CM-AGENT MECHANIC HAS NO GEOMETRY.", C_VOL_BAD)

    # ---------------- PANEL 3: the volume vs the stair ------------------
    ys = R1 + PH + 20
    cv.rect(22, ys, CW - 22, CH - 16, (20, 24, 32), fill=True)
    cv.rect(22, ys, CW - 22, CH - 16, (70, 80, 100), fill=False, width=1)
    cv.text(32, ys + 8, "3  HOME NAVMESH BOUNDS VOLUME vs THE 9 M STAIRWELL   (centre (400,0,250)  half (1600,1400,450))", (255, 255, 255))
    # section: z axis
    sx, sy0, sh = 70, ys + 44, 250
    scale = sh / 2400.0
    def Z(z): return sy0 + (1650.0 - z) * scale
    cv.rect(sx, Z(1650), sx + 120, Z(-550), (40, 46, 60), fill=True)
    cv.rect(sx, Z(700), sx + 120, Z(-200), C_VOL_BAD, fill=True)
    cv.rect(sx, Z(1650), sx + 120, Z(-550), C_VOL, fill=False, width=2)
    for z in (0, 900, 250, 700, -200):
        cv.rect(sx, Z(z), sx + 120, Z(z) - 1, C_GRID_MAJ)
        cv.text(sx + 128, Z(z) - 5, f"z {z}", (170, 180, 200))
    cv.rect(sx, Z(900), sx + 120, Z(0), C_WALK, fill=False, width=2)
    cv.text(sx - 2, Z(900) - 16, "STAIR 0->900", C_WALK_EDGE)
    cv.text(sx + 300, Z(700) - 22, "ADOPTED TOP FACE z=700", C_VOL_BAD)
    cv.text(sx + 300, Z(700) - 6, "200 CM OF THE 900 CM RISE IS OUTSIDE", C_VOL_BAD)
    cv.text(sx + 300, Z(1650) - 22, "RECOMMENDED TOP FACE z=1650", C_VOL)
    rows = [("requirement", "", ""),
            ("courtyard half X  (H0 1400 wide)", "X 700", "ok"),
            ("courtyard half Y  (H0 1100 deep)", "Y 550", "ok"),
            ("interior half X   (to x=1020)", "X 620", "ok"),
            ("stairwell rise    (H1 -> H2)", "900", "SHORT 200"),
            ("ADOPTED z range", "-200 .. +700", "FAIL"),
            ("RECOMMENDED z range", "-550 .. +1650", "PASS")]
    for i, (a, b, c) in enumerate(rows):
        yy = ys + 36 + i * 15
        cv.text(700, yy, a, (200, 210, 225) if i else (255, 255, 255))
        cv.text(1000, yy, b, (200, 210, 225))
        cv.text(1140, yy, c, C_VOL_BAD if "FAIL" in c or "SHORT" in c else (C_WALK_EDGE if c == "PASS" else (150, 160, 180)))
    cv.text(700, ys + 36 + 7 * 15 + 8, "FIX:  half z 450 -> 1100,  centre z 250 -> 550.  RecastNavMesh AND the bounds volume both change.", (255, 200, 120))
    cv.text(32, CH - 30, "ALSO: home spec 3.8:675 sets Agent Height = 120 cm.  A SHORTER AGENT GENERATES MORE NAVMESH, SO THAT REASONING IS INVERTED.  ADOPT 190, AS THE TOWER ALREADY DID.", (255, 150, 60))
    cv.save(path)


def plot_park(path):
    CW, CH = 1680, 830
    cv = Canvas(CW, CH)
    cv.text(24, 14, "L_PARKNIGHT  -  NAVMESH CLEARANCE  (TOP-DOWN ORTHO, 1 M GRID, CM LABELS)", (255, 255, 255), 2)
    cv.text(24, 40, "18 ParkWall ACTORS IN THE .umap:  N0-N4 (5)  S0-S3 (4)  W0-W3 (4)  E0-E4 (5).   THE BRIEF SAID 17.  IT IS 18.", (255, 200, 120))
    cv.text(24, 56, "RecastNavMesh-Default HAS NO SERIALISED AGENT OVERRIDE -> IT IS ON UE CLASS DEFAULTS r34 h144, NOT THE PROJECT'S r35 h190.  THAT IS THE REAL DEFECT.", (255, 150, 60))

    PW, PH = 1100, 656
    p = panel(cv, 22, 78, PW, PH, "PARK GROUND 3600x3200 (36 m x 32 m)   +  GAZEBO r395 @ (700,500)   +  CAROUSEL r387 @ (0,0)", -1900, 1900, -1700, 1700)
    p.box(-PARK_HX, -PARK_HY, PARK_HX, PARK_HY, C_WALK, fill=True)
    p.box(-PARK_HX, -PARK_HY, PARK_HX, PARK_HY, C_WALK_EDGE, fill=False, width=2)
    p.box(-1860, -1660, 1860, 1660, C_VOL, fill=False, width=2)
    cv.text(p.X(-1790), p.Y(1420), "BLUE = REQUIRED VOLUME", C_VOL)
    for nm, cx, cy, r in PARK_PROPS:
        p.circ(cx, cy, r, C_BLOCK, fill=True)
        p.circ(cx, cy, r, C_BLOCK_ED, fill=False)
        cv.text(p.X(cx) - 40, p.Y(cy) - 6, nm.replace("SM_", ""), C_BLOCK_ED)
    seg_rows = [(5, "h", PARK_HY, -PARK_HX, PARK_HX, "N"), (4, "h", -PARK_HY, -PARK_HX, PARK_HX, "S"),
                (4, "v", -PARK_HX, -PARK_HY, PARK_HY, "W"), (5, "v", PARK_HX, -PARK_HY, PARK_HY, "E")]
    for count, axis, fixed, a, b, pre in seg_rows:
        for k in range(count):
            t = (k + 0.5) / count
            if axis == "h":
                cx, cy = a + (b - a) * t, fixed
            else:
                cx, cy = fixed, a + (b - a) * t
            p.foot(cx, cy, 40, C_BLOCK)
            cv.text(p.X(cx) - 8, p.Y(cy) + 15 if axis == "h" else p.Y(cy) - 22, f"{pre}{k}", C_BLOCK_ED)
    # tightest ring: wall inner face to prop outer face
    probes = []
    for nm, cx, cy, r in PARK_PROPS:
        for ang in (0, 90, 180, 270):
            a_ = math.radians(ang)
            probes.append((cx + (r + 55) * math.cos(a_), cy + (r + 55) * math.sin(a_)))
    for cx, cy in [(-1300, -1100), (1300, 1100), (-1300, 1100), (1300, -1100), (0, -1300), (0, 1300), (-1750, 0), (1750, 0)]:
        probes.append((cx, cy))
    for cx, cy in probes:
        p.foot(cx, cy, AGENT_DIAMETER, C_FOOT)
        p.foot(cx, cy, GRANDPA_DIAMETER, C_FOOT2)
    endpanel(cv)
    cv.text(30, 78 + PH - 46, "BLUE = REQUIRED VOLUME +/-1860 x +/-1660.  IT MUST CLEAR THE OUTER WALL FACE, NOT THE PARK'S OWN 1800/1600.", C_VOL)
    cv.text(30, 78 + PH - 30, "WHITE = PARK 3600x3200.  THE 18 WALLS SIT ON THAT LINE, SO THE WALKABLE FIELD IS ABOUT 3520x3120.", C_WALK_EDGE)
    cv.text(30, 78 + PH - 14, "BOTH FOOTPRINTS FIT EVERYWHERE ON THIS PANEL.  NOTHING HERE IS TIGHT.  THE PARK'S PROBLEM IS THE AGENT, NOT THE GEOMETRY.", C_WALK_EDGE)

    # side panel: the level-bounds read + what it means
    sx = 1146
    cv.rect(sx, 78, CW - 22, 78 + PH + 34, (20, 24, 32), fill=True)
    cv.rect(sx, 78, CW - 22, 78 + PH + 34, (70, 80, 100), fill=False, width=1)
    lines = [
        ("READ OUT OF THE .umap, NO EDITOR", (255, 255, 255)),
        ("", (0, 0, 0)),
        ("NavMeshBoundsVolume_0   present", (200, 210, 225)),
        ("   tag: NavMeshBounds_Park", (150, 160, 180)),
        ("RecastNavMesh-Default   present", (200, 210, 225)),
        ("BP_Threat_C_0  class GNThreat", (200, 210, 225)),
        ("NavArea_Null / LowHeight / Default", (200, 210, 225)),
        ("DateModified 2026.09.27-00.26.13", (150, 160, 180)),
        ("", (0, 0, 0)),
        ("LevelBoundsExtent", (255, 255, 255)),
        ("   V(X=7200.00, Y=7200.00,", (200, 210, 225)),
        ("     Z=172.08)", (200, 210, 225)),
        ("LevelBoundsLocation", (255, 255, 255)),
        ("   V(Z=155.92)", (200, 210, 225)),
        ("", (0, 0, 0)),
        ("=> the park is 3.44 m TALL", (255, 200, 120)),
        ("   z spans -16.16 .. 328.0", (200, 210, 225)),
        ("   and has NO ROOF.", (200, 210, 225)),
        ("   A 190 cm agent finds open", (200, 210, 225)),
        ("   sky everywhere, so h=190", (200, 210, 225)),
        ("   COSTS THIS LEVEL NOTHING.", (200, 210, 225)),
        ("   h=144 does not.", (255, 150, 60)),
        ("", (0, 0, 0)),
        ("THE DEFECT", (255, 150, 60)),
        ("No AgentRadius / AgentHeight", (200, 210, 225)),
        ("float is serialised on the", (200, 210, 225)),
        ("514-byte RecastNavMesh block", (200, 210, 225)),
        ("(only 32.0 appears).  So it", (200, 210, 225)),
        ("runs on class defaults:", (200, 210, 225)),
        ("   radius 34, height 144,", (255, 150, 60)),
        ("   step 45, climb 40.", (255, 150, 60)),
        ("", (0, 0, 0)),
        ("h=144 is BELOW the 164 cm", (255, 200, 120)),
        ("player capsule.  Recast would", (255, 200, 120)),
        ("generate navmesh under a gap", (255, 200, 120)),
        ("the player cannot enter, and", (255, 200, 120)),
        ("under the 178 cm band, so the", (255, 200, 120)),
        ("mechanic dies there silently.", (255, 200, 120)),
        ("", (0, 0, 0)),
        ("SET THIS LEVEL TO r35 h190", (120, 220, 255)),
        ("TO MATCH THE TOWER AND HOME.", (120, 220, 255)),
    ]
    for i, (t, c) in enumerate(lines):
        cv.text(sx + 10, 78 + 26 + i * 15, t, c)
    cv.save(path)


# ---------------------------------------------------------------------------
# 6.  MAIN
# ---------------------------------------------------------------------------

def main():
    T, H = build_reports()

    print("=" * 96)
    print("TOWER TRAVERSAL EDGES        w / h in cm, margins are width,height")
    print("=" * 96)
    for r in T.rows:
        print(T.line(r))
    print()
    print("=" * 96)
    print("HOME TRAVERSAL EDGES")
    print("=" * 96)
    for r in H.rows:
        print(H.line(r))
    print()
    print(gap_arithmetic())
    print()
    print(grandpa_reach())
    print()
    print(ladder_rule())
    print()
    print(voxel_table())
    print()
    print(volume_checks())
    print()
    print(park_check())
    print()
    print("RUNG PITCH:", rung_pitch_status())
    print()

    tp = T.rows
    npass = sum(1 for r in tp if r["verdict"].startswith("PASS"))
    print(f"TOWER: {npass}/{len(tp)} edges PASS.  HOME: "
          f"{sum(1 for r in H.rows if r['verdict'].startswith('PASS'))}/{len(H.rows)} edges PASS.")

    base = r"E:\GNight\_staging\preview\\"
    plot_tower(base + "nav_tower.png")
    plot_home(base + "nav_home.png")
    plot_park(base + "nav_park.png")
    print("wrote nav_tower.png, nav_home.png, nav_park.png")


if __name__ == "__main__":
    main()

