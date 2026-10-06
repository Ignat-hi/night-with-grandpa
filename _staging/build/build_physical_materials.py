r"""build_physical_materials.py -- author the UPhysicalMaterial assets the footstep bus needs.

THE GAP THIS CLOSES, MEASURED 2026-10-06
    UGNAudioDirector::ResolveFootstepSurface traces down with
    bReturnPhysicalMaterial=true (GNAudioDirector.cpp:1330) and calls
    UPhysicalMaterial::DetermineSurfaceType (GNAudioDirector.cpp:1363-1364), which maps
    through SurfaceTypeToFootstepSurface (GNAudioDirector.cpp:1383-1389). The bus is real:
        SurfaceType1 -> EGNSurface::WetConcrete
        SurfaceType2 -> EGNSurface::Gravel
        SurfaceType3 -> EGNSurface::MetalGrate
        default      -> EGNSurface::WetConcrete
    There are ZERO PhysicalMaterial packages under Content/ and DefaultEngine.ini's
    [/Script/Engine.PhysicsSettings] (DefaultEngine.ini:750) sets no
    DefaultPhysicalMaterial, so GetSimplePhysicalMaterial's last link
    (BodyInstance.cpp:3244 `GEngine->DefaultPhysMaterial`) is the engine's own transient
    NewObject (UnrealEngine.cpp:3681) whose SurfaceType is the zero-initialised
    SurfaceType_Default. Every step on every level therefore lands on `default:` and plays
    WetConcrete. Three surfaces of audio, one surface in practice.

WHY THE ENGINE SOURCE IS PARSED AT RUNTIME AND NOT HARDCODED
    The brief asks for "the SurfaceType name strings the engine matches against". Measured
    answer: THERE ARE NO NAME STRINGS. EPhysicalSurface is a closed integer enum
    (ChaosEngineInterface.h:20-86) - SurfaceType_Default plus SurfaceType1..SurfaceType62 plus
    SurfaceType_Max, all UMETA(Hidden) except Default's DisplayName="Default". UPhysicalMaterial
    holds ONE property, `TEnumAsByte<EPhysicalSurface> SurfaceType`
    (PhysicalMaterials/PhysicalMaterial.h:180-181), and DetermineSurfaceType returns it verbatim
    with no lookup at all (PhysicalMaterial.cpp:186-193):
        if (PhysicalMaterial == NULL) { PhysicalMaterial = GEngineDefaultPhysMaterial; }
        return PhysicalMaterial->SurfaceType;
    So a material that "does not name a recognised surface type" is not a thing that can be
    authored: the value IS an ordinal, and the only recognition that exists anywhere is the
    three-case switch in the project's own C++. Slots 4..62 are valid engine values that the
    project does not handle, and they collapse to `default:` - which is why
    PM_GN_NegCtrl_UnmappedSlot below is a deliberate negative control and not a fourth surface.

    That also means the ordinals must be DERIVED from the engine enum, not written down. A
    hardcoded SurfaceType2 that the engine ever renumbered would silently become a different
    surface - the exact failure this file exists to prevent. If the engine header cannot be
    read, or any name the plan needs is absent from the parsed enum, this script prints
    UNVERIFIED and exits non-zero rather than emitting a material it cannot vouch for.

A NOTE ON THE HEADER COMMENT IN GNAudioDirector.h
    :644 says "the instant a designer assigns a PhysicalMaterial to a mesh, SurfaceType1/2/3
    below take effect". SurfaceType1/2/3 are the EPhysicalSurface ENUMERATORS, not three
    UPhysicalMaterial properties - there is exactly one `SurfaceType` property
    (PhysicalMaterial.h:181). The sentence reads as though the material carries three slots.
    It does not, and it is load-bearing prose: an author who believed it would look for
    SurfaceType1/2/3 fields on the asset and find one field. Not corrected here (this lane does
    not own Source); reported.

ANOTHER, AND IT CONFLICTS WITH AUDIO/Generated/MANIFEST.md
    MANIFEST.md:200 says "`MetalGrate` stands in for `SurfaceType4 MetalCatwalk`, `Gravel` is
    `SurfaceType3`". The committed table does the opposite: SurfaceType2 is Gravel and
    SurfaceType3 is MetalGrate, and there is no SurfaceType4 case (GNAudioDirector.cpp:1385-1387).
    The table is what executes, so the table is what this script targets and what it verifies by
    parsing GNAudioDirector.cpp rather than by reading MANIFEST.md. MANIFEST.md's numbering is
    stale; flagged, not edited.

MODE IS LOAD-BEARING
    -ExecutePythonScript= forwards no argv, so MODE is a constant, exactly as in
    author_cloak_cloth.py:28 and :38. Default is DRY: print the plan, write nothing.
    LIVE is the only mode that touches the project.

RUNS WITHOUT THE EDITOR FOR THE PLAN
    author_cloak_cloth.py imports unreal at module scope, so it cannot be dry-run outside the
    editor. That is deliberate THERE (the whole script is an editor call) and wrong HERE: the
    plan, the engine-source parse and the C++-table cross-check are all pure, and the engine
    lane needs to read the plan without holding the editor open. So `unreal` is imported
    lazily and only in LIVE. This is the one deliberate deviation from the sibling scripts'
    pattern, and it is documented rather than silently different.

STRICT OWNERSHIP
    This file writes exactly one kind of thing: /Game/GrandpaNight/PhysicalMaterials/*.uasset,
    and only in LIVE. It never edits Config/*.ini, never edits a .umap, never edits Source.
    The DefaultPhysicalMaterial ini line is PRINTED as part of the plan for the engine lane to
    apply, because Config/ is not this lane's to touch.
"""

import json
import os
import re
import sys

MODE = "LIVE"   # "DRY" (writes nothing) | "LIVE"
# W10, 2026-10-06: flipped DRY -> LIVE after the DRY plan verified clean WITH its positive
# control (SM_Ground_Park_Geo + SM_FactoryFloor both found, 64 EPhysicalSurface enumerators parsed
# from the installed engine header, 3 cases + default cross-checked against the committed C++
# table, all 6 planned materials resolving to a real enumerator). The negative controls are part
# of the LIVE output on purpose: a bus with one live surface is indistinguishable from a bus that
# ignores its material, and these two are what make the other four mean anything.

ROOT = r"E:/GNight"
CONTENT = os.path.join(ROOT, "Content")
PKG_PATH = "/Game/GrandpaNight/PhysicalMaterials"

CPP_TABLE_SRC = os.path.join(ROOT, "Source/GrandpaNight/GNAudioDirector.cpp")
INI_PATH = os.path.join(ROOT, "Config/DefaultEngine.ini")

# The brief named .../PhysicsCore/Public/ChaosEngineInterface.h. Measured on this machine the
# file is one directory deeper, under Public/Chaos/. Both are probed; the first that parses as
# EPhysicalSurface wins, and neither is trusted blindly.
ENGINE_ENUM_CANDIDATES = [
    r"C:/Users/Ignat/UE5.8/UE_5.8/Engine/Source/Runtime/PhysicsCore/Public/Chaos/ChaosEngineInterface.h",
    r"C:/Users/Ignat/UE5.8/UE_5.8/Engine/Source/Runtime/PhysicsCore/Public/ChaosEngineInterface.h",
]


# ----------------------------------------------------------------------------
# 0. The plan. One entry per asset to author.
#
# `surface_type` is the EPhysicalSurface ENUMERATOR NAME - the only thing the engine actually
# recognises, and only because the project's own switch has a case for it. `expect` is what
# SurfaceTypeToFootstepSurface must return for it, and is asserted against the PARSED C++ table
# in section 3 rather than against this comment, so the two cannot drift apart silently.
# ----------------------------------------------------------------------------
PLAN = [
    {
        "asset": "PM_GN_WetConcrete",
        "surface_type": "SurfaceType1",
        "expect": "WetConcrete",
        "role": "PRODUCING",
        "clips": "Footstep_WetConcrete_01..06",
        "why": "The project's dominant surface (GNAudioDirector.h:211-212) and the value the "
               "`default:` arm already returns, so this asset must agree with the fallback or "
               "the fix would be invisible on the most common geometry in the game.",
        "carriers": [
            ("L_ParkNight", "SM_Ground_Park_Geo", "mesh"),
            ("L_FactoryNight", "SM_FactoryFloor", "mesh"),
            ("L_TowerNight", "SM_Tower_Ground", "mesh"),
            ("L_HomeDawn", "SM_Home_Ground", "mesh"),
        ],
    },
    {
        "asset": "PM_GN_Gravel",
        "surface_type": "SurfaceType2",
        "expect": "Gravel",
        "role": "PRODUCING",
        "clips": "Footstep_Gravel_01..06",
        "why": "6 files exist and the bus slot exists; the only gravel carrier measured in the "
               "project is the render material M_Home_Courtyard_Gravel (Home courtyard). There "
               "is NO gravel static mesh under Content/ - the bus is reachable today only "
               "through Material.h:462 PhysMaterial, not through a mesh override.",
        "carriers": [
            ("L_HomeDawn", "M_Home_Courtyard_Gravel", "material"),
        ],
    },
    {
        "asset": "PM_GN_MetalGrate",
        "surface_type": "SurfaceType3",
        "expect": "MetalGrate",
        "role": "PRODUCING",
        "clips": "Footstep_MetalGrate_01..06",
        "why": "Stands in for catwalk grating (GNAudioDirector.h:215-216). NO measured carrier: "
               "SM_IndCatwalk is generated as an .obj by gen_factory_props.py:996 but is ABSENT "
               "from Content/, so there is nothing to assign this to. Authoring the material is "
               "necessary and NOT sufficient; the geometry is missing.",
        "carriers": [],
    },
    {
        "asset": "PM_GN_NegCtrl_NoSurface",
        "surface_type": "SurfaceType_Default",
        "expect": "WetConcrete",
        "role": "NEGATIVE CONTROL",
        "clips": "(must sound identical to no material at all)",
        "why": "A material that EXISTS but names no surface. It must be indistinguishable from "
               "having no material, because DetermineSurfaceType returns the property verbatim "
               "(PhysicalMaterial.cpp:192). If the engine lane can hear any difference between "
               "this and no material, the trace is answering something other than the surface "
               "type and the positive controls are untrustworthy.",
        "carriers": [],
    },
    {
        "asset": "PM_GN_NegCtrl_UnmappedSlot",
        "surface_type": "SurfaceType4",
        "expect": "WetConcrete",
        "role": "NEGATIVE CONTROL",
        "clips": "(must sound identical to no material at all)",
        "why": "SurfaceType4 is a VALID engine enumerator (ChaosEngineInterface.h:27) that the "
               "project's switch does not handle, so it falls to `default:` (GNAudioDirector.cpp:1388). "
               "It is the honest form of 'an unrecognised surface type' in an enum with no "
               "unrecognised values. It proves slots 4..62 are dead: authoring a fourth material "
               "buys nothing without a C++ case, which is the trap this whole lane is inside.",
        "carriers": [],
    },
    {
        "asset": "PM_GN_Default",
        "surface_type": "SurfaceType_Default",
        "expect": "WetConcrete",
        "role": "DEFAULT",
        "clips": "Footstep_WetConcrete_01..06",
        "why": "The asset to point DefaultPhysicalMaterial at, so a surface with no material "
               "resolves to a deliberate in-project answer instead of the engine's transient "
               "NewObject (UnrealEngine.cpp:3681). Deliberate is the whole point: the fallback "
               "happens to be right today, but nothing declares it, so retuning the fallback "
               "silently changes every footstep in the game.",
        "carriers": [],
    },
]


def log(msg):
    print(msg)
    sys.stdout.flush()


def read_lines(path):
    """Read a file into a list of lines.

    Project rule (AGENTS.md 2.4): count LINES, never .Matches.Count, and never
    Measure-Object -Line, which skips blank lines. Every line-hit count in this file comes from
    this function so a zero can be trusted.
    """
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read().splitlines()


# ----------------------------------------------------------------------------
# 1. Parse EPhysicalSurface out of the installed engine source.
# ----------------------------------------------------------------------------
def parse_engine_surface_enum():
    """Return (ordered_names, source_path) or (None, tried_paths).

    Sequential ordinals are assigned from declaration order, because EPhysicalSurface declares
    no explicit values (ChaosEngineInterface.h:22-85) and C++ therefore numbers it 0,1,2,...
    Deriving the ordinal this way is the point: a hardcoded 2 is a claim about an engine file
    that can change, and this is a file that has moved directory once already in this session.
    """
    tried = []
    for path in ENGINE_ENUM_CANDIDATES:
        tried.append(path)
        if not os.path.exists(path):
            continue
        lines = read_lines(path)
        try:
            start = next(i for i, l in enumerate(lines)
                         if re.match(r"\s*enum\s+EPhysicalSurface\b", l))
        except StopIteration:
            log("  probe: %s exists but has no 'enum EPhysicalSurface'" % path)
            continue

        # Take the FIRST identifier off each line, and stop at the closing brace. Anchoring on
        # "first token" is what makes the UMETA() trailing argument harmless: every enumerator
        # here is written `SurfaceTypeN UMETA(Hidden),` or
        # `SurfaceType_Default UMETA(DisplayName="Default"),` (ChaosEngineInterface.h:22-85), so
        # a regex that insists the comma follows the name matches NOTHING. The first version of
        # this function did exactly that and reported a false zero on a header it had already
        # opened successfully - the project's own rule is that a zero needs a positive control,
        # and here the control that would have caught it is the one below.
        names = []
        for line in lines[start + 1:]:
            if re.match(r"\s*\}", line):
                break
            m = re.match(r"\s*(SurfaceType_?\w+)\b", line)
            if m:
                names.append(m.group(1))

        if names:
            # POSITIVE CONTROL on the parse. Naming the header is not evidence that it was read;
            # these four invariants are. The third one is the one that matters - it proves the
            # ordinal this script writes is the ordinal the engine uses, rather than an
            # assumption that C++ numbers unvalued enumerators sequentially. If an engine ever
            # gave EPhysicalSurface explicit values, this fires instead of silently shifting
            # every material to a neighbouring surface.
            problems = []
            if names[0] != "SurfaceType_Default":
                problems.append("first enumerator is %s, expected SurfaceType_Default (it must "
                                "be ordinal 0)" % names[0])
            if names[-1] != "SurfaceType_Max":
                problems.append("last enumerator is %s, expected SurfaceType_Max" % names[-1])
            bad = [n for n in names
                   if re.fullmatch(r"SurfaceType(\d+)", n)
                   and int(re.fullmatch(r"SurfaceType(\d+)", n).group(1)) != names.index(n)]
            if bad:
                problems.append("sequential-ordinal assumption VIOLATED by %s - ordinals are not "
                                "declaration order, so the derived values would be wrong"
                                % ", ".join(bad[:6]))
            if len(names) < 4:
                problems.append("only %d enumerators parsed; the enum has 64" % len(names))
            if problems:
                for p in problems:
                    log("  probe: %s -- %s" % (path, p))
                continue
            return names, path
        log("  probe: %s matched the enum header but yielded no enumerators" % path)
    return None, tried


# ----------------------------------------------------------------------------
# 2. Parse the project's own mapping table out of the committed C++.
# ----------------------------------------------------------------------------
def parse_cpp_table():
    """Return {enumerator_name: EGNSurface} as the COMMITTED TABLE EXECUTES IT.

    Parsed from GNAudioDirector.cpp rather than transcribed, for two reasons. It proves the
    ordinals and the enumerator names still line up with the branch that will actually run at
    runtime, and it means a future edit to the switch shows up here as a mismatch instead of
    quietly producing materials that map somewhere nobody intended.
    """
    if not os.path.exists(CPP_TABLE_SRC):
        return None
    lines = read_lines(CPP_TABLE_SRC)
    try:
        start = next(i for i, l in enumerate(lines)
                     if "EGNSurface UGNAudioDirector::SurfaceTypeToFootstepSurface" in l)
    except StopIteration:
        return None
    table = {}
    default_to = None
    for line in lines[start:]:
        if "case SurfaceType" in line:
            m = re.search(r"case\s+(SurfaceType\w+)\s*:\s*return\s+EGNSurface::(\w+)", line)
            if m:
                table[m.group(1)] = m.group(2)
        elif "default:" in line:
            m = re.search(r"default:\s*return\s+EGNSurface::(\w+)", line)
            if m:
                default_to = m.group(1)
        elif re.match(r"\s*\}\s*$", line) and table:
            break
    if not table or default_to is None:
        return None
    table["__default__"] = default_to
    return table


# ----------------------------------------------------------------------------
# 3. Cross-check every planned material against engine + C++ before anything is planned as OK.
# ----------------------------------------------------------------------------
def verify_plan(engine_names, cpp_table):
    """Return (ok, rows, problems). Nothing is claimed working unless this passes."""
    rows = []
    problems = []
    ordinals = {n: i for i, n in enumerate(engine_names)}

    for entry in PLAN:
        st = entry["surface_type"]
        asset = entry["asset"]

        if st not in ordinals:
            problems.append("%s: %s is NOT an EPhysicalSurface enumerator in the installed "
                            "engine source" % (asset, st))
            continue

        mapped = cpp_table.get(st, cpp_table["__default__"])
        if mapped != entry["expect"]:
            problems.append("%s: plan claims %s -> %s but the committed C++ table gives %s "
                            "(GNAudioDirector.cpp SurfaceTypeToFootstepSurface)"
                            % (asset, st, entry["expect"], mapped))
            continue

        rows.append({
            "asset": asset,
            "role": entry["role"],
            "surface_type": st,
            "ordinal": ordinals[st],
            "egnsurface": mapped,
            "clips": entry["clips"],
            "why": entry["why"],
            "carriers": entry["carriers"],
        })
    return (not problems), rows, problems


# ----------------------------------------------------------------------------
# 4. Footprint check - measured against disk, never asserted.
# ----------------------------------------------------------------------------
def check_carriers(rows):
    uassets = {}
    for dirpath, _dirs, files in os.walk(CONTENT):
        for fn in files:
            if fn.endswith(".uasset"):
                uassets[fn[:-len(".uasset")]] = os.path.join(dirpath, fn)

    # Positive control. A footprint report whose lookup returns nothing for a mesh the project
    # demonstrably has is an instrument failure, not an absence, and this file has already
    # inherited one inherited "there is none" claim too many.
    control = [n for n in ("SM_Ground_Park_Geo", "SM_FactoryFloor") if n in uassets]
    log("")
    log("  carrier lookup: %d .uasset basenames indexed under Content/" % len(uassets))
    log("  POSITIVE CONTROL: %s -> %s"
        % ("+".join(control) or "NONE FOUND",
           "found (instrument works)" if len(control) == 2 else "INSTRUMENT BROKEN"))

    for row in rows:
        log("")
        log("    %s  [%s]" % (row["asset"], row["role"]))
        log("      surface_type=%s (ordinal %d) -> EGNSurface::%s"
            % (row["surface_type"], row["ordinal"], row["egnsurface"]))
        log("      clips: %s" % row["clips"])
        if not row["carriers"]:
            log("      carriers: NONE MEASURED - %s" % row["why"].split(". ")[0])
            continue
        for level, name, kind in row["carriers"]:
            if kind == "mesh":
                present = name in uassets
                log("      %-16s %-26s (%s) %s"
                    % (level, name, kind, "PRESENT" if present else "MISSING from Content/"))
            else:
                present = name in uassets
                log("      %-16s %-26s (%s) %s"
                    % (level, name, kind,
                       "PRESENT" if present else "MISSING from Content/"))


# ----------------------------------------------------------------------------
# 5. The plan printout. Never writes.
# ----------------------------------------------------------------------------
def print_plan(rows, engine_path, cpp_table, ok):
    log("")
    log("=" * 78)
    log("PLAN - UPhysicalMaterial assets for the footstep surface bus")
    log("=" * 78)
    log("")
    log("engine EPhysicalSurface parsed from : %s" % engine_path)
    log("committed mapping table parsed from: %s" % CPP_TABLE_SRC)
    log("  case SurfaceType1 -> EGNSurface::%s" % cpp_table.get("SurfaceType1", "?"))
    log("  case SurfaceType2 -> EGNSurface::%s" % cpp_table.get("SurfaceType2", "?"))
    log("  case SurfaceType3 -> EGNSurface::%s" % cpp_table.get("SurfaceType3", "?"))
    log("  default            -> EGNSurface::%s" % cpp_table["__default__"])
    log("  (cases for SurfaceType4..SurfaceType62: %s)"
        % ("none" if not [k for k in cpp_table if k not in
                          ("SurfaceType1", "SurfaceType2", "SurfaceType3", "__default__")]
           else "PRESENT"))
    log("")

    log("-" * 78)
    log("ASSETS")
    log("-" * 78)
    for row in rows:
        log("")
        log("  %-28s %-24s ordinal=%-3d -> %s"
            % (row["asset"], row["surface_type"], row["ordinal"], row["egnsurface"]))
        log("      role : %s" % row["role"])
        log("      clips: %s" % row["clips"])
        log("      why  : %s" % row["why"])

    log("")
    log("-" * 78)
    log("SURFACES THE PROJECT NEEDS THAT THIS PLAN CANNOT EXPRESS")
    log("-" * 78)
    log("""
  StandingWater  BLOCKED, not authored.
    6 files exist: Audio/Generated/SFX_Batch2/Footstep_StandingWater_01..06.wav (imported to
    Content/Audio/SFX as of the 10-05 re-import). There is NO EGNSurface::StandingWater
    enumerator (GNAudioDirector.h:209-217 has exactly three) and no case for it, so ANY
    physical material a designer authors for a puddle collapses to `default:` -> WetConcrete.
    Closing it needs a C++ enumerator + a table case + the level geometry; a material alone
    would be an asset that provably cannot change what the player hears.

  WoodPlank     BLOCKED, not authored.
    SM_Home_Floor / SM_Home_FloorWet are the Home floor and its render materials M_Home_Floor /
    M_Home_Floor_Wet exist, but there are no wood-plank footstep files at all
    (Audio/Generated/MANIFEST.md:211 lists WoodPlank as missing). Nothing to map to.

  MetalGrate    MATERIAL AUTHORED, BUT NO CARRIER EXISTS.
    SM_IndCatwalk is generated as an .obj by gen_factory_props.py:996 and is ABSENT from
    Content/. PM_GN_MetalGrate is authored and correct, and there is currently nothing to put
    it on. Marking it done would be a claim about an asset, not about the game.
""")

    log("-" * 78)
    log("ASSIGNMENT PATHS - for the engine lane to apply. Priority is the engine's, not ours.")
    log("-" * 78)
    log("""
  FBodyInstance::GetSimplePhysicalMaterial (BodyInstance.cpp:3198) names the order in its own
  comment - "(LOW priority) Engine Mat, Material PhysMat, BodySetup Mat,
  Component/BodyInstanceOwner Override, Body Override (HIGH priority)" - and the code matches,
  highest first:

    1  component SetPhysMaterialOverride        PrimitiveComponent.h:3007 / BodyInstance.cpp:3203
    2  component-owner GetPhysicsMaterialOverride                          BodyInstance.cpp:3213
    3  mesh BodySetup.PhysMaterial              BodySetup.h:251            BodyInstance.cpp:3222
    4  render material PhysMaterial             Material.h:462              BodyInstance.cpp:3231
    5  GEngine->DefaultPhysMaterial             Engine.h:1401              BodyInstance.cpp:3244

  Cheapest for this project is (4) on the floor materials: one assignment covers every mesh
  that uses it, and there is no per-actor work in any level. (1) is the surgical option when a
  mesh must differ from its material. (3) bakes the surface into the mesh asset and is what
  makes a mesh right in every level at once.
""")

    log("-" * 78)
    log("DefaultPhysicalMaterial - FOR THE ENGINE LANE TO APPLY (Config/ is not this lane's)")
    log("-" * 78)
    ini = ""
    if os.path.exists(INI_PATH):
        for n, line in enumerate(read_lines(INI_PATH), 1):
            if line.strip() == "[/Script/Engine.PhysicsSettings]":
                ini = str(n)
                break
    log("")
    log("  header already present at DefaultEngine.ini:%s (this file does not edit it)" % ini)
    log("  key is Engine.h:1403-1405 UPROPERTY(globalconfig) FSoftObjectPath DefaultPhysMaterialName,")
    log("  loaded at UnrealEngine.cpp:3677 and installed at UnrealEngine.cpp:3685.")
    log("")
    log("  ; add under the existing header:")
    log("  DefaultPhysicalMaterial=%s/PM_GN_Default.PM_GN_Default" % PKG_PATH)
    log("")

    log("-" * 78)
    log("VERIFICATION RECIPE FOR THE ENGINE LANE - the plan is worthless unrun")
    log("-" * 78)
    log("""
  POSITIVE: place PM_GN_WetConcrete / PM_GN_Gravel / PM_GN_MetalGrate on three meshes with
  known ground and walk one step on each. Expect three DIFFERENT EGNSurface values. If all
  three read WetConcrete the materials are not being read and nothing below matters.

  NEGATIVE: PM_GN_NegCtrl_NoSurface and PM_GN_NegCtrl_UnmappedSlot must each be
  INDISTINGUISHABLE from assigning no material at all (both -> WetConcrete via default:).
  They are the falsification test for the positive result: a "discriminating" trace that also
  discriminates on a material naming no surface is reading something other than the surface.
""")

    log("=" * 78)
    log("MODE=%s  verified=%s  assets=%d"
        % (MODE, "YES" if ok else "NO", len(rows)))
    log("=" * 78)


# ----------------------------------------------------------------------------
# 6. LIVE - create the assets. Nothing above this line writes.
# ----------------------------------------------------------------------------
def author_assets_live(rows, engine_path):
    import unreal  # noqa: F401  (deliberately lazy; see the header)

    # Probe the API instead of assuming it. Nothing in this lane has ever run inside the
    # editor, and an AttributeError at this point would be reported as "the plan failed" rather
    # than "the binding is named something else" - the same disguise the project's own
    # tooling-contracts page keeps finding.
    log("")
    log("PROBING the editor API before touching anything")
    api = {
        "unreal.PhysicalMaterial": hasattr(unreal, "PhysicalMaterial"),
        "unreal.PhysicalMaterialFactoryNew": hasattr(unreal, "PhysicalMaterialFactoryNew"),
        "unreal.AssetToolsHelpers": hasattr(unreal, "AssetToolsHelpers"),
    }
    for name, present in api.items():
        log("  %-42s %s" % (name, "present" if present else "ABSENT"))
    if not all(api.values()):
        log("")
        log("UNVERIFIED - the Python bindings for UPhysicalMaterial are not all present.")
        log("Wrote nothing. The DRY plan above stands; report this against the live build")
        log("before assuming any of it runs.")
        return 1

    factory = unreal.PhysicalMaterialFactoryNew()
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    written, failed = [], []

    for row in rows:
        name = row["asset"]
        path = "%s/%s" % (PKG_PATH, name)
        log("")
        log("  %s  ordinal=%d (%s)" % (name, row["ordinal"], row["surface_type"]))
        try:
            existing = unreal.EditorAssetLibrary.does_asset_exist(path)
            if existing:
                asset = unreal.EditorAssetLibrary.load_asset(path)
                log("      exists, updating in place")
            else:
                asset = tools.create_asset(name, PKG_PATH, unreal.PhysicalMaterial, factory)
            if asset is None:
                raise RuntimeError("create_asset returned None")

            asset.set_editor_property("surface_type", row["ordinal"])

            # Read the value back. A property that silently did not take is the exact failure
            # this lane exists to prevent, and it looks identical to success from the outside.
            back = asset.get_editor_property("surface_type")
            back_i = int(back) if not isinstance(back, int) else back
            if back_i != row["ordinal"]:
                raise RuntimeError("readback %r != intended %d - the property did not take"
                                   % (back, row["ordinal"]))
            log("      surface_type set and read back = %d  OK" % back_i)

            unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
            written.append(path)
            log("      saved %s" % path)
        except Exception as exc:  # noqa: BLE001 - reported, never swallowed
            failed.append((name, repr(exc)))
            log("      FAILED: %r" % (exc,))

    log("")
    log("LIVE RESULT: %d written, %d failed" % (len(written), len(failed)))
    for name, why in failed:
        log("  FAILED %s -> %s" % (name, why))
    log("")
    log("STILL NOT DONE, and not this script's to do:")
    log("  - nothing is ASSIGNED to a mesh or a render material; section 'ASSIGNMENT PATHS'")
    log("    is a plan. Assigning is the engine lane's, on meshes it can save.")
    log("  - DefaultPhysicalMaterial is NOT set; Config/ is not this lane's. The exact ini")
    log("    line is printed above.")
    log("  - the negative controls are authored but not yet PROVEN to be indistinguishable")
    log("    from no material. Until someone traces them, they are assets, not evidence.")
    return 1 if failed else 0


def main():
    log("build_physical_materials.py  MODE=%s" % MODE)
    log("")
    log("1. PARSING EPhysicalSurface from the installed engine source")
    engine_names, engine_path = parse_engine_surface_enum()
    if engine_names is None:
        log("")
        log("UNVERIFIED - could not read EPhysicalSurface from any candidate header:")
        for p in engine_path:
            log("    %s" % p)
        log("")
        log("The engine matches NO surface-type strings at all: EPhysicalSurface is a closed")
        log("integer enum and UPhysicalMaterial.SurfaceType is TEnumAsByte<EPhysicalSurface>")
        log("(PhysicalMaterials/PhysicalMaterial.h:180-181), returned verbatim by")
        log("DetermineSurfaceType (PhysicalMaterial.cpp:186-193). Without the enum this script")
        log("cannot state which ordinal is a recognised surface, so it refuses to claim the")
        log("surfaces work. Wrote nothing.")
        return 2
    log("  parsed %d enumerators from %s" % (len(engine_names), engine_path))
    log("  first: %s" % ", ".join(engine_names[:5]))
    log("  last : %s" % ", ".join(engine_names[-3:]))

    log("")
    log("2. PARSING the project's mapping table out of the committed C++")
    cpp_table = parse_cpp_table()
    if cpp_table is None:
        log("")
        log("UNVERIFIED - could not parse SurfaceTypeToFootstepSurface from %s" % CPP_TABLE_SRC)
        log("The materials would be authored against a guessed mapping, and a guessed mapping")
        log("is the defect this lane exists to fix. Wrote nothing.")
        return 2
    log("  %d cases + default" % (len(cpp_table) - 1))

    log("")
    log("3. CROSS-CHECKING the plan against both")
    ok, rows, problems = verify_plan(engine_names, cpp_table)
    if not ok:
        for p in problems:
            log("  PROBLEM: %s" % p)
        log("")
        log("UNVERIFIED - the plan and the engine/C++ do not agree. Wrote nothing.")
        return 2
    log("  all %d planned materials name a real enumerator and the committed table maps it "
        "as claimed" % len(rows))

    log("")
    log("4. FOOTPRINTS")
    check_carriers(rows)

    print_plan(rows, engine_path, cpp_table, ok)

    if MODE == "DRY":
        log("")
        log("DRY - wrote nothing. Set MODE = \"LIVE\" to author the assets.")
        return 0
    return author_assets_live(rows, engine_path)


if __name__ == "__main__":
    sys.exit(main())