"""Level-generation contract for L_TowerNight and L_HomeDawn.

One source of truth for the numbers that gen_tower.py, gen_home.py and
run_tower_home.ps1 must all agree on, so no second convention can be invented
underneath them.  Every constant here carries the engine citation that fixes
it.  If a number disagrees with the engine source, the engine wins and this
file is wrong.

WHY THIS FILE EXISTS
  The nav-agent values were written into three places that never agreed:
    Config/DefaultEngine.ini          44 / 192      (the only one that binds)
    level_tower_spec_2026-09-27.md    35 / 190      (its own "corrected" table)
    build_tower_umap.py / _home_umap.py 35 / 190   (written onto the actor)
  All three prose sources were wrong for the same reason: nobody had read
  RecastNavMesh.cpp.  This module reads the ini live instead of hardcoding it,
  so the ini changing is a contract change, not a silent divergence.

THE THREE FACTS THAT SETTLE THE NAV ARGUMENT
  1. RECAST_MIN_TILE_SIZE is 300.f  -- RecastNavMesh.h:18.
  2. ARecastNavMesh::TileSizeUU carries meta=(ClampMin = "300.0")
     -- RecastNavMesh.h:690.  That is editor metadata, not the enforcement.
  3. The real enforcement is GetClampedTileSizeUU() -- RecastNavMesh.cpp:75-81,
     called from PostEditChangeProperty at :4251 and from the CellSize change
     handler at :4177, followed by a whole-cell snap at :4180-4181:
         MinTileSize = max(300, CellSize*16, AgentRadius*4)
         MaxTileSize = max(300, CellSize*1024)
         snapped    = TruncToFloat(clamped / CellSize) * CellSize
     There is no branch that rejects.  A 48 cm tile is silently rewritten to
     304 cm and the level builds anyway, which is exactly the kind of failure
     that reads as "it worked" and is not what the author asked for.

AND THE FACT THAT MAKES THE AGENT WRITES DEAD
  ARecastNavMesh::SetConfig() assigns AgentHeight and AgentRadius directly
  from the FNavDataConfig the navigation system hands it -- RecastNavMesh.cpp:
  1420-1421.  The engine says so in prose at :4246: "Changing AgentRadius
  directly on RecastNavMesh instance is unsupported ... such a navmesh will
  get discarded during navmesh registration with the navigation system."
  So every set_editor_property("agent_radius", ...) in the two level builders
  is overwritten at registration.  They are not wrong-looking settings; they
  are no-ops that survive into the saved .umap and read back as author intent.
"""

import math
import os
import re

# --------------------------------------------------------------------------
# Project paths
# --------------------------------------------------------------------------
PROJECT_ROOT = r"E:\GNight"
ENGINE_ROOT = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine"
NAV_SYSTEM_H = os.path.join(
    ENGINE_ROOT, "Source", "Runtime", "NavigationSystem", "Public", "NavMesh")
RECast_NAV_MESH_H = os.path.join(NAV_SYSTEM_H, "RecastNavMesh.h")
RECast_NAV_MESH_CPP = os.path.join(
    ENGINE_ROOT, "Source", "Runtime", "NavigationSystem", "Private", "NavMesh",
    "RecastNavMesh.cpp")
DEFAULT_ENGINE_INI = os.path.join(PROJECT_ROOT, "Config", "DefaultEngine.ini")

# --------------------------------------------------------------------------
# Engine-fixed navmesh arithmetic.  Citations are load-bearing: see module docstring.
# --------------------------------------------------------------------------
RECAST_MIN_TILE_SIZE = 300.0            # RecastNavMesh.h:18  #define RECAST_MIN_TILE_SIZE 300.f
MIN_TILE_SIZE_VOXELS = 16               # RecastNavMesh.cpp:70 ArbitraryMinTileSizeVoxels
MAX_TILE_SIZE_VOXELS = 1024             # RecastNavMesh.cpp:68 ArbitraryMaxTileSizeVoxels
MIN_TILE_SIZE_AGENT_RADII = 4           # RecastNavMesh.cpp:72 ArbitraryMinTileSizeAgentRadius
TILE_SIZE_UU_CLAMPMIN_META = 300.0      # RecastNavMesh.h:690 meta=(ClampMin = "300.0")

ENGINE_DEFAULT_CELL_SIZE = 25.0         # FNavMeshResolutionParam::CellSize, RecastNavMesh.h:559
ENGINE_DEFAULT_CELL_HEIGHT = 10.0       # RecastNavMesh.h:563
ENGINE_DEFAULT_STEP_HEIGHT = 35.0       # RecastNavMesh.h:567
ENGINE_FALLBACK_AGENT_RADIUS = 35.0     # NavigationTypes.cpp:26-27, what USED to bind
ENGINE_FALLBACK_AGENT_HEIGHT = 144.0    # NavigationTypes.cpp:26-27


def clamped_tile_size(tile_size_uu, cell_size, agent_radius):
    """Reproduce GetClampedTileSizeUU + the whole-cell snap, exactly.

    Returns (clamped, snapped, min_tile, max_tile).  `snapped` is the value
    ARecastNavMesh actually ends up with after RecastNavMesh.cpp:4180-4181.
    """
    min_tile = max(RECAST_MIN_TILE_SIZE,
                   cell_size * MIN_TILE_SIZE_VOXELS,
                   agent_radius * MIN_TILE_SIZE_AGENT_RADII)
    max_tile = max(RECAST_MIN_TILE_SIZE, cell_size * MAX_TILE_SIZE_VOXELS)
    clamped = min(max(float(tile_size_uu), min_tile), max_tile)
    snapped = math.trunc(clamped / cell_size) * cell_size
    return snapped, clamped, min_tile, max_tile


# --------------------------------------------------------------------------
# Unit / scale convention.  Stated, not implied.
# --------------------------------------------------------------------------
# FOUR meshes in this project are authored in METRES and placed at actor scale
# 100: SM_Ground_Park_Geo, SM_ParkWall, SM_Gazebo, SM_Carousel (AGENTS.md 2.2).
# EVERYTHING ELSE, including all 13 tower and all 18 home meshes, is authored
# in CENTIMETRES at actor scale 1.
METER_SCALE_100_MESHES = ("SM_Ground_Park_Geo", "SM_ParkWall", "SM_Gazebo", "SM_Carousel")
TOWER_MESHES_UNIT = "centimetres, actor scale 1.0"
HOME_MESHES_UNIT = "centimetres, actor scale 1.0"


# --------------------------------------------------------------------------
# The OBJ import orientation trap, as a rule with a test attached.
# --------------------------------------------------------------------------
# The UE OBJ importer maps OBJ (x,y,z) -> UE (x,-y,z).  Consequences, in order
# of how much damage they have done in this project:
#
#   1. A Blender ground plane authored in XY imports as a VERTICAL plane,
#      because the mirror does not move the plane's Z extent out of the ground.
#      Fixing it needs an actor-level rotation, not a re-export.
#   2. UE pitch rotates about Y, and roll rotates about X.  A mesh that is thin
#      in local Y is therefore NOT corrected by pitch -- it needs ROLL.  This
#      exact confusion produced a broken factory floor and a broken park ground
#      earlier in the same session.
#   3. The mirror is a reflection M: y -> -y.  A reflection conjugates a
#      rotation: Rz(t) -> Rz(-t), while pitch (about Y) and roll (about X) are
#      unchanged.  Only YAW negates.  Both level builders encode this as
#      R(roll, pitch, yaw) = unreal.Rotator(roll, pitch, -yaw).
#
# CONSEQUENCE FOR THESE TWO LEVELS: none.  Every horizontal surface in both
# levels -- tower decks, plinth, home floor, courtyard, ceiling soffits, roof
# slab -- is emitted by the generators as world-space geometry at its real
# coordinates, and is spawned at identity rotation and scale 1.  The
# orientation is carried in the face winding (gen_home.py:581 expect(2,+1) for
# floors, :707 expect(2,-1) for ceilings, both enforced by Mesh.check()), not
# by an actor rotation.  So there is nothing for pitch to get wrong, and the
# trap does not apply to these levels.  gen_tower.py:1293 GLOBAL Z is the cheap
# regression guard; the dry-run re-checks it.
OBJ_TO_UE_MIRROR = (1.0, -1.0, 1.0)
MIRROR_NEGATES_YAW_ONLY = True


# --------------------------------------------------------------------------
# The gap locks.  This is the level's central mechanic, so it is data, not prose.
# --------------------------------------------------------------------------
class GapLock:
    """One authored opening, and whether Recast will path the agent through it.

    Two independent tests, both run against the project agent read from the
    ini, so lowering AgentHeight anywhere breaks this module's own gate.

    WIDTH -- the erosion test.  Recast shrinks the walkable surface by the
    agent radius on every side, measured IN VOXELS, so what matters is not
    `2*radius > clear_w` but whether any whole voxel survives:
        net_w = clear_w - 2*radius
        walkable  <=>  net_w >= cell_size
    At the project's CellSize of 19 cm the surviving 2 cm of the service slot
    is a tenth of one voxel: the voxelizer cannot represent it, so it cannot
    become a polygon however thin it is on paper.

    HEIGHT -- the clearance test.  An agent taller than the opening gets no
    polygon over the surface beneath it:
        net_h = clear_h - agent_height
        walkable  <=>  net_h >= 0
    `headroom=None` means the opening is open sky, with nothing above it to
    test against -- which is the Z7 bridge, an outdoor catwalk, and the reason
    its 180 cm window height does NOT apply to it.

    `want` is "block" for a passage the level's design must deny the AI, and
    "route" for one it must keep.  Getting this wrong in either direction is a
    real defect, so both are asserted.
    """

    __slots__ = ("level", "name", "where", "clear_w", "clear_h", "want", "src")

    def __init__(self, level, name, where, clear_w, clear_h, want, src):
        self.level, self.name, self.where = level, name, where
        self.clear_w, self.clear_h = float(clear_w), (None if clear_h is None
                                                      else float(clear_h))
        self.want = want
        self.src = src

    def as_row(self, agent):
        net_w = self.clear_w - 2.0 * agent.radius
        walk_w = net_w >= agent.cell_size
        if self.clear_h is None:
            walk_h, net_h = True, None
        else:
            net_h = self.clear_h - agent.height
            walk_h = net_h >= 0.0
        walkable = walk_w and walk_h
        return dict(
            level=self.level, name=self.name, where=self.where, want=self.want,
            clear_w=self.clear_w, clear_h=self.clear_h,
            net_w=net_w, net_h=net_h, cell=agent.cell_size,
            walk_w=walk_w, walk_h=walk_h, walkable=walkable,
            ok=(not walkable) if self.want == "block" else walkable,
            src=self.src)

    def failures(self, agent):
        r = self.as_row(agent)
        if r["ok"]:
            return []
        if r["walkable"]:
            return ["%s (%s) is declared 'block' but the agent still paths through it: "
                    "net width %.1f cm vs cell %.1f cm, net height %s"
                    % (self.name, self.where, r["net_w"], agent.cell_size,
                       ("%.1f cm" % r["net_h"]) if r["net_h"] is not None else "open sky")]
        return ["%s (%s) is declared 'route' but the agent CANNOT path it: "
                "net width %.1f cm vs cell %.1f cm, net height %s"
                % (self.name, self.where, r["net_w"], agent.cell_size,
                   ("%.1f cm" % r["net_h"]) if r["net_h"] is not None else "open sky")]


# gen_tower.py SLOT_HALF=45 / SLOT_H=178 (D26/D27), depth SLOT_D=105 (D28).
# The mesh's own bbox measures 102 x 105 x 178: the 6 cm side walls sit OUTSIDE
# the 90 cm clear width, which is why clear_w is 90 and not 102.
TOWER_GAP_LOCKS = (
    GapLock("L_TowerNight", "SM_TowerServiceSlot", "Z1/Z2/Z3 service slot",
            90.0, 178.0, "block", "gen_tower.py:67-69 [D27]/[D26]/[D28]"),
    GapLock("L_TowerNight", "SM_TowerWindow", "Z7 objective window",
            130.0, 180.0, "block", "gen_tower.py:79-81 [D24] WIN_HALF/WIN_H"),
    GapLock("L_TowerNight", "LadderHatch", "Z5->Z6 ladder hatch",
            100.0, None, "block", "gen_tower.py:82 HATCH_HALF, a floor opening"),
    # The bridge is an OPEN-AIR catwalk from BR_X0=440 outward to BR_X1=2640
    # (gen_tower.py:76-77).  Its rails top out at 1980+RAIL_H=2090 and nothing
    # spans it, so headroom=None.  This is the level's one mandatory AI route
    # and the width test is the only thing that can close it: 160-88 = 72 cm of
    # net against a 19 cm cell.  Raise AgentRadius past 70.5 and it dies.
    GapLock("L_TowerNight", "Z7Bridge", "Z7 bridge to the shop window",
            160.0, None, "route", "gen_tower.py:75 BR_HALF, open air"),
)


# --------------------------------------------------------------------------
# The project nav agent, read live out of the ini.
# --------------------------------------------------------------------------
class Agent:
    __slots__ = ("radius", "height", "slope", "step", "source", "cdo_radius",
                 "cdo_height", "cdo_slope", "cdo_step", "cell_size",
                 "cell_height", "fallback", "cell_size_source",
                 "cell_size_engine_default", "cell_height_engine_default")

    def __iter__(self):
        return (self.radius, self.height)

    def __repr__(self):
        return ("Agent(radius=%.1f height=%.1f slope=%.1f step=%.1f from %s)"
                % (self.radius, self.height, self.slope, self.step, self.source))


_F_NUM = r"(-?[0-9]+(?:\.[0-9]+)?)"


def _kv(blob, key):
    m = re.search(r"\b%s=%s" % (re.escape(key), _F_NUM), blob)
    return float(m.group(1)) if m else None


def read_project_agent(ini_path=DEFAULT_ENGINE_INI):
    """Parse the effective nav agent out of Config/DefaultEngine.ini.

    Reads the NavigationSystemV1 SupportedAgents entry, because that is the
    only place the value actually binds (RecastNavMesh.cpp:1420-1421 + the
    engine's own warning at :4246).  The [/Script/NavigationSystem.RecastNavMesh]
    CDO block is also read and reported separately, so the two can be compared
    instead of one silently overriding the other.
    """
    with open(ini_path, encoding="utf-8-sig", errors="replace") as fh:
        text = fh.read()

    a = Agent()
    a.source = os.path.basename(ini_path)
    a.fallback = (ENGINE_FALLBACK_AGENT_RADIUS, ENGINE_FALLBACK_AGENT_HEIGHT)

    # -- effective: [+SupportedAgents=(...)] under NavigationSystemV1
    sa = None
    for m in re.finditer(r"\+SupportedAgents=\(([^\n]*)\)", text):
        sa = m.group(1)
    if sa is None:
        raise SystemExit(
            "contract: no +SupportedAgents=(...) in %s. The project nav agent is "
            "defined there and nowhere else -- see DefaultEngine.ini:753-761. "
            "Refusing to guess a fallback." % ini_path)

    a.radius = _kv(sa, "AgentRadius")
    a.height = _kv(sa, "AgentHeight")
    a.step = _kv(sa, "AgentStepHeight")
    for name in ("radius", "height", "step"):
        if getattr(a, name) is None:
            raise SystemExit("contract: +SupportedAgents has no Agent%s" % name)

    # -- CDO block, read next because FNavDataConfig has no AgentMaxSlope member
    #    and the ini's SupportedAgents entry carries no slope at all
    #    (DefaultEngine.ini:761).  The slope therefore comes from the CDO.
    m = re.search(r"\[/Script/NavigationSystem\.RecastNavMesh\]([^\[]*)", text)
    cdo = m.group(1) if m else ""
    a.cdo_radius = _kv(cdo, "AgentRadius")
    a.cdo_height = _kv(cdo, "AgentHeight")
    a.cdo_slope = _kv(cdo, "AgentMaxSlope")
    a.cdo_step = _kv(cdo, "AgentStepHeight")
    a.slope = _kv(sa, "AgentMaxSlope")
    if a.slope is None:
        a.slope = a.cdo_slope
    if a.slope is None:
        raise SystemExit("contract: no AgentMaxSlope in either SupportedAgents "
                         "or the RecastNavMesh CDO block of %s" % ini_path)

    # CellSize/CellHeight are NOT ini values -- FNavMeshResolutionParam is a
    # per-instance array (RecastNavMesh.h:726) that the level builders set
    # through Python.  19 cm is what both of them write; 25 cm is the struct
    # default (:559).  Both are reported so a drift in either is visible.
    a.cell_size = 19.0
    a.cell_height = 4.0
    a.cell_size_source = "build_*_umap.py NavMeshResolutionParams[0] cell_size"
    a.cell_size_engine_default = ENGINE_DEFAULT_CELL_SIZE
    a.cell_height_engine_default = ENGINE_DEFAULT_CELL_HEIGHT
    return a


# --------------------------------------------------------------------------
# What the two level builders currently hardcode.  Read, never written.
# --------------------------------------------------------------------------
BUILD_SCRIPTS = (os.path.join(PROJECT_ROOT, "_staging", "build", "build_tower_umap.py"),
                 os.path.join(PROJECT_ROOT, "_staging", "build", "build_home_umap.py"))


def scan_build_scripts(paths=BUILD_SCRIPTS):
    """Report every agent_radius / agent_height / tile_size_uu literal the
    level builders set, with a line number.  These are the numbers that
    RecastNavMesh.cpp:1420-1421 will overwrite at registration, so a mismatch
    against the project agent is a dead write, not a tuning difference.
    """
    out = []
    for path in paths:
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            for n, line in enumerate(fh, 1):
                for key in ("agent_radius", "agent_height", "tile_size_uu",
                            "agent_max_slope", "cell_size"):
                    m = re.search(r'"%s",\s*%s' % (key, _F_NUM), line)
                    if m:
                        out.append(dict(file=os.path.basename(path), line=n,
                                        prop=key, value=float(m.group(1))))
    return out


def tile_size_verdict(requested, cell_size, agent_radius):
    """Is `requested` a tile size the engine will actually honour?"""
    snapped, clamped, lo, hi = clamped_tile_size(requested, cell_size, agent_radius)
    ok = abs(snapped - float(requested)) < 1e-6
    return dict(requested=float(requested), clamped=clamped, effective=snapped,
                min_tile=lo, max_tile=hi, honoured=ok,
                ratio=(snapped / float(requested)) if requested else float("inf"))


# --------------------------------------------------------------------------
# Engine-source self-check.  Proves the citations above still say what this
# module claims, so a silent engine-side change cannot leave the contract stale.
# --------------------------------------------------------------------------
ENGINE_CITATIONS = (
    (RECast_NAV_MESH_H, r"#define\s+RECAST_MIN_TILE_SIZE\s+([0-9.]+)f", 300.0,
     "RECAST_MIN_TILE_SIZE"),
    (RECast_NAV_MESH_H, r'meta\s*=\s*\(\s*ClampMin\s*=\s*"([0-9.]+)"\s*\)\s*\)\s*float TileSizeUU',
     300.0, "TileSizeUU ClampMin metadata"),
    (RECast_NAV_MESH_CPP, r"ArbitraryMinTileSizeVoxels\s*=\s*(\d+)", 16,
     "ArbitraryMinTileSizeVoxels"),
    (RECast_NAV_MESH_CPP, r"ArbitraryMaxTileSizeVoxels\s*=\s*(\d+)", 1024,
     "ArbitraryMaxTileSizeVoxels"),
    (RECast_NAV_MESH_CPP, r"ArbitraryMinTileSizeAgentRadius\s*=\s*(\d+)", 4,
     "ArbitraryMinTileSizeAgentRadius"),
    (RECast_NAV_MESH_CPP, r"GetClampedTileSizeUU\(const float InTileSizeUU",
     None, "GetClampedTileSizeUU definition"),
    (RECast_NAV_MESH_CPP, r"AgentHeight\s*=\s*NavDataConfig\.AgentHeight", None,
     "SetConfig overwrites AgentHeight on the instance"),
    (RECast_NAV_MESH_CPP, r"AgentRadius\s*=\s*NavDataConfig\.AgentRadius", None,
     "SetConfig overwrites AgentRadius on the instance"),
)


def verify_engine_citations():
    rows = []
    for (path, pattern, expect, label) in ENGINE_CITATIONS:
        ok, got = False, None
        if os.path.isfile(path):
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            m = re.search(pattern, text)
            if m:
                ok = True
                if expect is not None and m.groups():
                    got = float(m.group(1))
                    ok = abs(got - expect) < 1e-9
        rows.append(dict(label=label, file=os.path.basename(path),
                         expected=expect, found=got, ok=ok))
    return rows
