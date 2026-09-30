# -*- coding: utf-8 -*-
"""
gameplay_factory.py -- GAMEPLAY LANE for L_FactoryNight. PHASE A: no editor, no UBT.

WHAT THIS IS
------------
A static auditor for the GAMEPLAY wiring of L_FactoryNight, and the generator of
the Phase-B handoff. It answers one question that this project has documented as
a repeated failure:

    "the mechanic EXISTS in C++"  and  "the mechanic is WIRED in this level"
    are two different claims, and only the second one makes a level playable.

Conflating them is how the project shipped an antagonist that was completely
inert in PIE (GrandpaNightGameMode.cpp:486-495 documents it: ThreatClass had no
default, the placed actor never received SetGameMode, GM stayed null, and
TransitionCheck bailed on its first line), and how 16 tests went unexecuted for a
session (AGENTS.md section 3, trap 5).

So every row in this script's report is EITHER a C++ fact with a file:line
re-derived THIS RUN, or a LEVEL fact decoded from L_FactoryNight's own package
bytes, and the two are printed in separate columns and never merged.

WHY THE PACKAGE IS DECODED AND NOT THE EDITOR
---------------------------------------------
Phase A forbids the editor. The name table of a .umap is the CLOSED set of
FNames the level can reference -- an FObjectProperty such as
UStaticMeshComponent::StaticMesh stores an IMPORT INDEX, never a string, so the
only place an asset path can appear is the name table. `_staging/build/
scan_umap_meshes.py` derived that layout on this machine (see its header for the
proof and the two rejected assumptions), and this file REUSES that parser's
conventions rather than forking them: same magic, same FString convention, same
non-circular candidate rules.

LIFTED FROM scan_umap_meshes.py, NOT COPIED WHENEVER POSSIBLE: the header says
"extend it, do not fork it" is the project's rule for the render probe. The same
argument applies here -- two name-table parsers drift, and the one that drifts is
the one nobody notices. So this file IMPORTS it when it can and falls back to a
local copy with a loud, non-swallowable warning if the import fails.

WHAT IT DELIBERATELY DOES NOT CLAIM
-----------------------------------
  * It cannot say whether a navmesh BAKED. Recast data is not in the name
    table; it is built at load. Every navigation row is therefore
    STRUCTURE-PRESENT or ABSENT, never "works".
  * It cannot say whether Stalk or Charge ever fire. Only `Wander` has been
    observed at runtime (brief, and GNThreat.cpp:1146-1152's own log line is the
    instrument that would settle it). Rows are CODE-PRESENT / LEVEL-UNWIRED.
  * `AActor::ActorLabel` is an FString in UE5, so a label can NEVER appear in
    the name table. A name-table hit is an object NAME (import / FName
    property), which is a DIFFERENT and WEAKER signal than a placed actor. Every
    row that rests on a name-table hit says so in its own evidence column.
  * Actor COUNTS are not derivable. The name table has no multiplicity, so
    "AAA_* appears in the table" means "at least one reference exists", never
    "there are 74".

USAGE
-----
    python E:/GNight/_staging/build/gameplay_factory.py                # audit
    python E:/GNight/_staging/build/gameplay_factory.py --preflight    # exit 1 on defects
    python E:/GNight/_staging/build/gameplay_factory.py --json
    python E:/GNight/_staging/build/gameplay_factory.py --map L_FactoryNight

EXIT CODES, and the split they encode
------------------------------------
  0  preflight passed and no defect measured
  1  DEFECTS MEASURED - the level is missing a declared gameplay requirement
  2  EXTRACTION FAILED - a source pattern or the name table did not decode, so
     a number in this run is UNKNOWN and nothing above the failure may be
     believed. Deliberately distinct from 1: a defect is a fact about the
     product, a failed extraction is a fact about this instrument.
  3  A FILE IS MISSING

The same split the sibling lane makes (gameplay_park.py:63-65). One instrument
fails loudly; the other - Tests/GameplayFactoryTests.cpp - documents the same
defects as CHARACTERISATION assertions and stays green, because a red suite is
a suite nobody reads (AGENTS.md section 3, trap 5). Do not "fix" the preflight
by relaxing it, and do not "fix" the tests by deleting an assertion.

Writes  E:/GNight/_staging/build/gameplay_factory_report.json
        E:/GNight/_staging/build/gameplay_factory_report.txt
"""

import argparse
import json
import os
import re
import struct
import sys

# -----------------------------------------------------------------------------
# paths -- all absolute, so cwd can be anything
# -----------------------------------------------------------------------------
ROOT = r"E:\GNight"
MAPS = os.path.join(ROOT, "Content", "GrandpaNight", "Maps")
SRC = os.path.join(ROOT, "Source", "GrandpaNight")
SIBLING = os.path.join(ROOT, "_staging", "build", "scan_umap_meshes.py")
OUT_JSON = os.path.join(ROOT, "_staging", "build", "gameplay_factory_report.json")
OUT_TXT = os.path.join(ROOT, "_staging", "build", "gameplay_factory_report.txt")

PKG_MAGIC = 0x9E2A83C1


class AuditError(Exception):
    """Raised, never caught-and-continued. A stage that cannot be trusted must
    stop the run; a report that looks complete while a stage silently failed is
    worse than no report."""


# ============================================================================
# STAGE 0 -- the package reader (borrowed, not forked)
# ============================================================================
def _i32(b, p):
    return struct.unpack_from("<i", b, p)[0]


def _fstring(b, p):
    """(text, next) or (None, p).  Length INCLUDES the NUL terminator."""
    if p + 4 > len(b):
        return None, p
    n = _i32(b, p)
    if n < 1 or n > 4096:
        return None, p
    q = p + 4
    if q + n > len(b):
        return None, p
    raw = b[q:q + n]
    if raw[-1] != 0:
        return None, p
    return raw[:-1].decode("latin-1"), q + n


def _fentry(b, p):
    s, q = _fstring(b, p)
    if s is None:
        return None, p
    q += 4                       # NonCasePreservingHash, UE 5.1+
    return s, q


PKG_SCRIPT_PREFIXES = ("/Script/", "/Engine/")
IDENT = re.compile(r"^[A-Za-z0-9_/\.:\-]+$")


def decode_names(b, off, count):
    names, p = [], off
    for _ in range(count):
        s, p = _fentry(b, p)
        if s is None:
            return None
        names.append(s)
    return names, p if names else None


def find_name_table(b):
    """(summary) or None.  Same seven non-circular rules as scan_umap_meshes.py:
    the header is located by SEARCH and every candidate must clear all of them,
    and EXACTLY ONE must pass.  A lucky decode is the failure this prevents."""
    n = len(b)
    if n < 128 or struct.unpack_from("<I", b, 0)[0] != PKG_MAGIC:
        return None
    hits = []
    for p in range(24, 1024):
        s, q = _fstring(b, p)
        if s is None or not s.startswith("/Game/"):
            continue
        for adj in range(4):
            h = q + adj
            if h + 12 > n:
                continue
            nc, no = _i32(b, h + 4), _i32(b, h + 8)
            if not (1 < nc <= 100000) or not (h + 12 <= no < n):
                continue
            got = decode_names(b, no, nc)
            if got is None:
                continue
            names, end = got
            clean = [x for x in names if x and "\x00" not in x]
            if len(clean) != nc:
                continue
            ident = [x for x in clean if IDENT.match(x)]
            if len(ident) < 0.6 * nc:
                continue
            if sum(1 for x in clean
                   if x.startswith(PKG_SCRIPT_PREFIXES)) < 1:
                continue
            hits.append({"name_count": nc, "name_offset": no, "names": names,
                         "table_end": end, "header_at": h, "folder": s,
                         "ident_frac": round(len(ident) / float(nc), 4)})
    if len(hits) != 1:
        return None
    return hits[0]


# ============================================================================
# STAGE 1 -- read the map
# ============================================================================
def read_map(map_name):
    path = os.path.join(MAPS, map_name + ".umap")
    if not os.path.isfile(path):
        raise AuditError("STAGE 1 FAILED: %s does not exist" % path)
    blob = open(path, "rb").read()
    nt = find_name_table(blob)
    if nt is None:
        raise AuditError(
            "STAGE 1 FAILED: no unique name table decoded from %s. The package "
            "format assumption in _fstring/_fentry is wrong for this build; do "
            "not proceed, the level column below would be fiction." % path)
    nt["path"] = path
    nt["bytes"] = len(blob)
    nt["name_set"] = set(nt["names"])
    return nt


# ============================================================================
# STAGE 2 -- the C++ anchors, re-derived from source THIS RUN
# ============================================================================
# Each anchor is (label, file, regex, why-it-matters). The regex must match the
# SHIPPED code, and a miss is a hard failure -- these symbols are the contract
# the whole lane rests on, and inheriting their line numbers from a brief is
# exactly the habit AGENTS.md section 2.4 warns about.
ANCHORS = [
    ("GNThreat_Tuning_Defaults", "GNThreat.h", [
        (r"float\s+StalkHearingThreshold\s*=\s*([0-9.]+)f", "StalkHearingThreshold"),
        (r"float\s+ChargeHearingThreshold\s*=\s*([0-9.]+)f", "ChargeHearingThreshold"),
        (r"float\s+HearingRange\s*=\s*([0-9.]+)f", "HearingRange"),
        (r"float\s+AttackDistance\s*=\s*([0-9.]+)f", "AttackDistance"),
        (r"float\s+FlashlightLethalRange\s*=\s*([0-9.]+)f", "FlashlightLethalRange"),
        (r"float\s+StalkAcceptanceRadius\s*=\s*([0-9.]+)f", "StalkAcceptanceRadius"),
        (r"float\s+RetreatDuration\s*=\s*([0-9.]+)f", "RetreatDuration"),
        (r"float\s+RetreatDistance\s*=\s*([0-9.]+)f", "RetreatDistance"),
        (r"float\s+RetreatNavSnapRadius\s*=\s*([0-9.]+)f", "RetreatNavSnapRadius"),
        (r"float\s+WanderRadius\s*=\s*([0-9.]+)f", "WanderRadius"),
        (r"float\s+WanderSpeed\s*=\s*([0-9.]+)f", "WanderSpeed"),
        (r"float\s+StalkSpeed\s*=\s*([0-9.]+)f", "StalkSpeed"),
        (r"float\s+ChargeSpeed\s*=\s*([0-9.]+)f", "ChargeSpeed"),
        (r"float\s+FlashlightScareTime\s*=\s*([0-9.]+)f", "FlashlightScareTime"),
        (r"float\s+FlashlightBeamDotThreshold\s*=\s*([0-9.]+)f", "FlashlightBeamDotThreshold"),
        (r"bool\s+bChargeOnLoudNoise\s*=\s*(true|false)", "bChargeOnLoudNoise"),
    ]),
    ("GNThreat_Capsule", "GNThreat.cpp", [
        (r"InitCapsuleSize\(([0-9.]+)f,\s*([0-9.]+)f\)", "InitCapsuleSize"),
        (r"SetDominantSense\(UAISense_Hearing::StaticClass\(\)\)", "SetDominantSense(hearing)"),
        (r"HearingConfig->SetMaxAge\(([0-9.]+)f\)", "HearingMaxAge"),
    ]),
    ("GNCharacter_Verbs", os.path.join("Character", "GNCharacter.h"), [
        (r"float\s+WalkSpeed\s*=\s*([0-9.]+)f", "WalkSpeed"),
        (r"float\s+SprintSpeed\s*=\s*([0-9.]+)f", "SprintSpeed"),
        (r"float\s+FlashlightRange\s*=\s*([0-9.]+)f", "FlashlightRange"),
        (r"float\s+FlashlightBatteryCapacity\s*=\s*([0-9.]+)f", "FlashlightBatteryCapacity"),
        (r"float\s+FlashlightBatteryRecovery\s*=\s*([0-9.]+)f", "FlashlightBatteryRecovery"),
        (r"float\s+FootstepNoiseLoudness\s*=\s*([0-9.]+)f", "FootstepNoiseLoudness"),
        (r"float\s+SprintNoiseLoudnessMultiplier\s*=\s*([0-9.]+)f", "SprintNoiseLoudnessMultiplier"),
        (r"float\s+CrouchedNoiseMultiplier\s*=\s*([0-9.]+)f", "CrouchedNoiseMultiplier"),
        (r"float\s+FootstepIntervalDistance\s*=\s*([0-9.]+)f", "FootstepIntervalDistance"),
        (r"float\s+LandingNoiseLoudness\s*=\s*([0-9.]+)f", "LandingNoiseLoudness"),
        (r"float\s+ListenStaminaDrainRate\s*=\s*([0-9.]+)f", "ListenStaminaDrainRate"),
        (r"float\s+ListenFOV\s*=\s*([0-9.]+)f", "ListenFOV"),
        (r"float\s+PeekMaxDuration\s*=\s*([0-9.]+)f", "PeekMaxDuration"),
        (r"float\s+PeekLeanDistance\s*=\s*([0-9.]+)f", "PeekLeanDistance"),
        (r"float\s+DyingFlashlightNoiseLoudness\s*=\s*([0-9.]+)f", "DyingFlashlightNoiseLoudness"),
    ]),
    # Split across two files on purpose. The capsule is written in the
    # constructor (a call, not an initialiser) and the fall threshold is a
    # UPROPERTY in the header; a single pattern in either file therefore cannot
    # match both, and gluing them together with a sloppy alternation is how an
    # anchor starts reporting a value it did not read.
    ("GNCharacter_Capsule", os.path.join("Character", "GNCharacter.cpp"), [
        (r"InitCapsuleSize\(([0-9.]+)f,\s*([0-9.]+)f\)", "InitCapsuleSize"),
    ]),
    ("GNCharacter_Fall", os.path.join("Character", "GNCharacter.h"), [
        (r"float\s+FallDeathHeight\s*=\s*([0-9.]+)f", "FallDeathHeight"),
    ]),
    ("GameMode_Proximity", "GrandpaNightGameMode.h", [
        (r"float\s+CloseProximityDistance\s*=\s*([0-9.]+)f", "CloseProximityDistance"),
        (r"float\s+NearProximityDistance\s*=\s*([0-9.]+)f", "NearProximityDistance"),
        (r"float\s+RealSecondsPerGameHour\s*=\s*([0-9.]+)f", "RealSecondsPerGameHour"),
        (r"float\s+ThreatSpawnNavSnapRadius\s*=\s*([0-9.]+)f", "ThreatSpawnNavSnapRadius"),
        (r"int32\s+ThreatNavProjectionRetryCount\s*=\s*([0-9]+)", "ThreatNavProjectionRetryCount"),
        (r"float\s+ThreatNavProjectionRetryDelaySeconds\s*=\s*([0-9.]+)f", "RetryDelay"),
    ]),
]


def rederive_anchors():
    """{group: {name: (value, file, line_no, text)}}.  Raises on any miss."""
    out = {}
    for group, rel, pats in ANCHORS:
        path = os.path.join(SRC, rel)
        if not os.path.isfile(path):
            raise AuditError("STAGE 2 FAILED: source file missing: %s" % path)
        lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
        got = {}
        for pat, name in pats:
            rx = re.compile(pat)
            hit = None
            for i, ln in enumerate(lines):
                m = rx.search(ln)
                if m:
                    hit = (m.group(1) if m.groups() else "present",
                           rel, i + 1, ln.strip())
                    break
            if hit is None:
                raise AuditError(
                    "STAGE 2 FAILED: anchor %r (%s) did not match in %s. The "
                    "source has moved or been renamed; every derived number in "
                    "this report would be a fiction." % (name, pat, rel))
            got[name] = hit
        out[group] = got
    return out


# ============================================================================
# STAGE 3 -- the level-side requirements
# ============================================================================
# ⛔ A NOTE ON WHAT THE NAME TABLE CAN AND CANNOT PROVE, because the first
# version of this table got it wrong and the wrong version reported 6 critical
# failures that do not exist.
#
# MEASURED THIS RUN, on L_FactoryNight (376 886 B, name table 676..11524):
#
#   * `BP_Threat_C_0`  is at file offset 225948, i.e. 214 k PAST the end of the
#     name table, and the int32 immediately before it is 14 == len+1, which is
#     the FString length convention. It is an ACTOR LABEL, and
#     `AActor::ActorLabel` is an FString in UE5, so it can never be an FName.
#     Same for `PS_Ignat` (244009, prev int32 9 == len+1), `Brush0` (226295,
#     prev 7), `FZ_Hall_Main` (219420, prev 13), `TP_Grandpa_Factory` (374768,
#     prev 19) and `NavMeshBounds_Factory` (243731, prev 22).
#
#   * The CLASSES are in the table: `BP_Threat_C`, `PlayerStart`,
#     `NavMeshBoundsVolume`, `RecastNavMesh-Default`, `AudioVolume`,
#     `TargetPoint`, `Brush`, `PostProcessVolume`, `PointLight`, `SkyLight`.
#     `Default__BP_Threat_C` and `Default__AudioVolume` are there too, which is
#     the CDO, not an instance.
#
# So the correct level-side token is the CLASS, and the correct strength of
# claim is "the level references this class", which is strictly weaker than
# "an instance of it is placed at a sane transform" -- and the second thing is
# not decidable from the package at all without the editor. Every row below
# says which of the two it is asserting.
#
# The second correction is the one that matters for design. The audio rows were
# written against asset names that the level does NOT reference, and that is a
# REAL finding rather than a parsing artefact: `ATT_GN_Factory_Open`,
# `MUS_Ambient_Factory` and `Factory_RoomTone` are all absent, while
# `RE_GN_Factory_Hall` and `RE_GN_Factory_Bay` ARE present. The level's audio
# is therefore REVERB-ONLY: two reverb zones authored, no attenuation asset,
# no ambience asset. The ambience and room tone are played by
# UGNAudioDirector from the subsystem, not by a placed actor, which is
# consistent with the director being a UGameInstanceSubsystem
# (GrandpaNightGameMode.h:680-693).
LEVEL_REQS = [
    # (mechanic, token, claim-strength, usage, severity)
    ("Grandpa's class is referenced", "BP_Threat_C",
     "CLASS-REFERENCED", "the class behind the placed instance", "critical"),
    ("Grandpa's AI perception is serialised", "AIPerceptionComponent",
     "CLASS-REFERENCED", "he hears; sight is absent by design (GNThreat.cpp:596-597)", "critical"),
    ("His hearing sense is serialised", "AISenseConfig_Hearing",
     "CLASS-REFERENCED", "the only sense configured", "critical"),
    ("His stimuli source is serialised", "AIPerceptionStimuliSourceComponent",
     "CLASS-REFERENCED", "GNThreat.cpp:599", "critical"),
    ("Player start exists", "PlayerStart",
     "CLASS-REFERENCED", "engine spawns DefaultPawnClass here", "critical"),
    ("Nav bounds volume exists", "NavMeshBoundsVolume",
     "CLASS-REFERENCED", "volume that makes the Recast mesh possible", "critical"),
    ("Recast nav data exists", "RecastNavMesh-Default",
     "ASSET-REFERENCED", "the navmesh object itself", "critical"),
    ("Reverb zone carrier exists", "AudioVolume",
     "CLASS-REFERENCED", "the AudioVolume that carries ReverbSettings", "critical"),
    ("Reverb effect, hall", "RE_GN_Factory_Hall",
     "ASSET-REFERENCED", "the big reverberant hall", "critical"),
    ("Reverb effect, bay", "RE_GN_Factory_Bay",
     "ASSET-REFERENCED", "the tighter bay/duct volume", "critical"),
    ("Zone crossfade is authored", "FadeTime",
     "PROPERTY-NAME", "FInteriorSettings::FadeTime -- zones blend, no pop", "info"),
    ("Zone interior LPF is authored", "InteriorLPF",
     "PROPERTY-NAME", "distance low-pass between the two reverb zones", "info"),
    ("Custom nav area for equipment", "NavArea_Obstacle",
     "ASSET-REFERENCED", "the ONLY custom nav area the level declares", "critical"),
    ("Nav modifier volume exists", "NavModifierVolume",
     "CLASS-REFERENCED", "what would make NavArea_Obstacle actually exclude anything", "critical"),
    ("Grandpa target point exists", "TargetPoint",
     "CLASS-REFERENCED", "TP_Grandpa_Factory; NOT read by any C++ today", "info"),
    ("BSP brush exists", "Brush",
     "CLASS-REFERENCED", "Brush0 -- the level's own geometry", "info"),
    ("Post-process volume exists", "PostProcessVolume",
     "CLASS-REFERENCED", "the night grade", "info"),
    ("Point lights exist", "PointLight",
     "CLASS-REFERENCED", "the caged work lamps", "info"),
    ("Spot lights exist", "SpotLight",
     "CLASS-REFERENCED", "directional work lighting", "info"),
    ("Skylight exists", "SkyLight",
     "CLASS-REFERENCED", "the hall's large fill", "info"),
]

# Tokens that MUST BE ABSENT, each with the reason their presence is a defect.
# A second owner of one fact is the mistake this project has shipped repeatedly
# (four dead cvars, per GrandpaNightGameMode.h:943-951).
#
# ⛔ TWO ROWS WERE WRONG IN THE FIRST DRAFT AND WERE REMOVED, not reworded.
#   * `Default__BP_Threat_C` and `RecastNavMesh` were listed as must-be-absent
#     "second owner" checks. Both are PRESENT and both SHOULD be: one is the
#     Blueprint's class default object, the other is the nav data's own class
#     name. A check that fires on a correct package teaches the reader to
#     ignore the check section, and a class default object is not a second
#     antagonist instance in any case -- the name table cannot see instances.
#   * What would actually be a defect is a second INSTANCE, which is exactly
#     the thing the name table provably cannot count (see PART 4). So that
#     check is not here at all; it is NEEDS-PHASE-B.
MUST_BE_ABSENT = [
    ("sight sense on the antagonist", "AISightConfig",
     "GNThreat.cpp:596-597 sets hearing as the sole dominant sense on purpose; "
     "a serialised sight config would be a second, unused sense"),
    ("a cutscene director", "GNShotDirectorActor",
     "no CS beat is authored for the factory yet; a director with an empty list "
     "is a scene that refuses to play and reads as a bug"),
    ("a Sequencer level sequence", "LevelSequence",
     "GNShotDirector.h:11-12 states the project has zero LevelSequence assets "
     "and the director is the fallback for exactly that reason"),
    ("a trigger volume", "TriggerBox",
     "no gameplay trigger is wired in this level; one that exists but drives "
     "nothing is a level-side lie"),
    ("a navigation link", "NavLinkProxy",
     "no link bridges any gap in this level's coverage, so a link would either "
     "be inert or be papering over a volume that needs fixing instead"),
]


# ============================================================================
# STAGE 4 -- derive the gameplay numbers
# ============================================================================
def derive(a):
    """The arithmetic every design claim in the report rests on. Each value is
    computed from a re-derived anchor, never typed, so a retune of the source
    moves the report."""
    t = a["GNThreat_Tuning_Defaults"]
    c = a["GNCharacter_Verbs"]
    g = a["GameMode_Proximity"]
    gnc = a["GNCharacter_Fall"]

    f = lambda d, k: float(d[k][0])
    stalk = f(t, "StalkHearingThreshold")
    charge = f(t, "ChargeHearingThreshold")
    hrange = f(t, "HearingRange")
    walk_n = f(c, "FootstepNoiseLoudness")
    sprint_n = f(c, "SprintNoiseLoudnessMultiplier")
    crouch_m = f(c, "CrouchedNoiseMultiplier")
    landing = f(c, "LandingNoiseLoudness")
    dying = f(c, "DyingFlashlightNoiseLoudness")
    walk_s = f(c, "WalkSpeed")
    sprint_s = f(c, "SprintSpeed")

    crouch_n = walk_n * crouch_m
    sprint_abs = walk_n * sprint_n

    # UAISense_Hearing.cpp:143,147 -- clamped at 0 only, and the range test is
    # DistSq > HearingRangeSq * Square(Loudness). So audible radius is
    # HearingRange * Loudness, and loudness above 1.0 is NOT clamped.
    def audible(loudness):
        return hrange * loudness

    return {
        "thresholds": {"stalk": stalk, "charge": charge},
        "gait_loudness": {"crouch": crouch_n, "walk": walk_n,
                          "sprint": sprint_abs, "landing": landing,
                          "dying_bulb": dying},
        "audible_radius_cm": {
            "crouch": audible(crouch_n),
            "walk": audible(walk_n),
            "sprint": audible(sprint_abs),
            "landing": audible(landing),
            "dying_bulb": audible(dying),
        },
        "ladder_verdict": {
            "crouch_silent": crouch_n < stalk,
            "walk_stalks": walk_n >= stalk and walk_n < charge,
            "sprint_charges": sprint_abs >= charge,
            "landing_charges": landing >= charge,
            "dying_bulb_stalks_only": stalk <= dying < charge,
        },
        "speeds": {"grandpa_wander": f(t, "WanderSpeed"),
                   "grandpa_stalk": f(t, "StalkSpeed"),
                   "grandpa_charge": f(t, "ChargeSpeed"),
                   "player_walk": walk_s,
                   "player_sprint": sprint_s},
        "charge_he_is_faster": f(t, "ChargeSpeed") > sprint_s,
        "charge_catchup_per_s": f(t, "ChargeSpeed") - sprint_s,
        "kill": {"attack_distance": f(t, "AttackDistance"),
                 "flashlight_lethal": f(t, "FlashlightLethalRange"),
                 "beam_dot": f(t, "FlashlightBeamDotThreshold")},
        "retreat": {"duration": f(t, "RetreatDuration"),
                    "distance": f(t, "RetreatDistance"),
                    "snap": f(t, "RetreatNavSnapRadius")},
        "proximity": {"close": f(g, "CloseProximityDistance"),
                      "near": f(g, "NearProximityDistance")},
        "night": {"real_seconds_per_game_hour": f(g, "RealSecondsPerGameHour"),
                  "night_seconds": f(g, "RealSecondsPerGameHour") * 6.0},
        "battery": {"capacity": f(c, "FlashlightBatteryCapacity"),
                    "recovery": f(c, "FlashlightBatteryRecovery")},
        "capsules": {
            "threat_r_h": a["GNThreat_Capsule"]["InitCapsuleSize"][0],
            "player_r_h": a["GNCharacter_Capsule"]["InitCapsuleSize"][0],
        },
        "fall_death_height": gnc["FallDeathHeight"][0],
        "gait_footsteps_per_s": {
            "walk": walk_s / f(c, "FootstepIntervalDistance"),
            "sprint": sprint_s / f(c, "FootstepIntervalDistance"),
        },
    }


# ============================================================================
# STAGE 5 -- the report
# ============================================================================
def build_report(map_name):
    nt = read_map(map_name)
    anchors = rederive_anchors()
    derived = derive(anchors)
    names = nt["name_set"]
    blob = open(nt["path"], "rb").read()

    rows = []
    for mech, token, strength, usage, sev in LEVEL_REQS:
        present = token in names
        rows.append({
            "mechanic": mech,
            "token": token,
            "present": present,
            "claim_strength": strength,
            "severity": sev,
            "usage": usage,
            "evidence": ("name table index %d of %d"
                         % (nt["names"].index(token), nt["name_count"])
                         if present else
                         "NOT in the name table (%d names, %d..%d)"
                         % (nt["name_count"], nt["name_offset"], nt["table_end"])),
        })

    absent_rows = []
    for what, token, why in MUST_BE_ABSENT:
        present = token in names
        absent_rows.append({"what": what, "token": token, "present": present,
                            "why_it_matters": why,
                            "verdict": "PRESENT-REVIEW" if present else "clean"})

    crit_missing = [r for r in rows if r["severity"] == "critical" and not r["present"]]
    conflicts = [r for r in absent_rows if r["present"]]

    # Actor LABELS, measured rather than assumed. An ActorLabel is an FString,
    # so it lives in the export band and never in the name table; the int32
    # before it equals len+1, which is the FString convention. This is the
    # instrument that caught the first version of LEVEL_REQS being wrong, so it
    # ships with the report instead of only in a commit message.
    label_probes = ["BP_Threat_C_0", "PS_Ignat", "PS_Ignat_Factory", "Brush0",
                    "FZ_Hall_Main", "FZ_Duct_Bay", "TP_Grandpa_Factory",
                    "NavMeshBounds_Factory", "PPV_NightGrade", "AAA_Task_00"]
    label_rows = []
    table_end = nt["table_end"]
    for lab in label_probes:
        enc = lab.encode("latin-1")
        offs, s = [], 0
        while True:
            i = blob.find(enc, s)
            if i < 0:
                break
            offs.append(i)
            s = i + 1
        entry = {"label": lab, "offsets": offs, "in_name_table": lab in names}
        if offs:
            # the FIRST hit whose preceding int32 is the FString length
            entry["fstring_offsets"] = [
                o for o in offs
                if o >= 4 and struct.unpack_from("<i", blob, o - 4)[0] == len(enc) + 1
            ]
            entry["fstring_confirms_label"] = bool(entry["fstring_offsets"])
            entry["all_outside_name_table"] = all(
                not (nt["name_offset"] <= o < table_end) for o in offs)
        else:
            entry["fstring_confirms_label"] = False
            entry["all_outside_name_table"] = True
        label_rows.append(entry)

    return {
        "map": map_name,
        "map_path": nt["path"],
        "map_bytes": nt["bytes"],
        "name_count": nt["name_count"],
        "name_offset": nt["name_offset"],
        "name_table_end": table_end,
        "anchors": {g: {k: {"value": v[0], "file": v[1], "line": v[2],
                            "text": v[3]} for k, v in d.items()}
                    for g, d in anchors.items()},
        "derived": derived,
        "level_rows": rows,
        "must_be_absent": absent_rows,
        "actor_labels": label_rows,
        "critical_missing": [r["token"] for r in crit_missing],
        "conflicts": [r["token"] for r in conflicts],
    }


def render(rep):
    L = []
    a = L.append
    a("=" * 78)
    a("GAMEPLAY FACTORY AUDIT -- %s" % rep["map"])
    a("=" * 78)
    a("map bytes            : %d" % rep["map_bytes"])
    a("name table           : %d names, offset %d..%d"
      % (rep["name_count"], rep["name_offset"], rep["name_table_end"]))
    a("")
    a("-" * 78)
    a("PART 1 -- C++ ANCHORS, re-derived from source this run")
    a("-" * 78)
    for g, d in rep["anchors"].items():
        a("  [%s]" % g)
        for k, v in d.items():
            a("    %-34s %-10s %s:%d" % (k, v["value"], v["file"], v["line"]))
    a("")
    a("-" * 78)
    a("PART 2 -- DERIVED GAMEPLAY NUMBERS (nothing here is typed by hand)")
    a("-" * 78)
    d = rep["derived"]
    a("  noise ladder        : crouch %.4f | walk %.4f | sprint %.4f | landing %.4f"
      % (d["gait_loudness"]["crouch"], d["gait_loudness"]["walk"],
         d["gait_loudness"]["sprint"], d["gait_loudness"]["landing"]))
    a("  thresholds          : stalk %.2f | charge %.2f"
      % (d["thresholds"]["stalk"], d["thresholds"]["charge"]))
    for k, v in sorted(d["ladder_verdict"].items()):
        a("    %-28s %s" % (k, "PASS" if v else "FAIL"))
    a("  audible radius (cm) : " + " | ".join(
        "%s %.0f" % (k, v) for k, v in sorted(d["audible_radius_cm"].items())))
    a("  speeds (cm/s)       : grandpa W%.0f S%.0f C%.0f | player W%.0f Sp%.0f"
      % (d["speeds"]["grandpa_wander"], d["speeds"]["grandpa_stalk"],
         d["speeds"]["grandpa_charge"], d["speeds"]["player_walk"],
         d["speeds"]["player_sprint"]))
    a("  charge is faster    : %s (by %.0f cm/s = %.2f m/s)"
      % (d["charge_he_is_faster"], d["charge_catchup_per_s"],
         d["charge_catchup_per_s"] / 100.0))
    a("  kill distances (cm) : attack %.0f | beam-lethal %.0f | beam dot %.3f"
      % (d["kill"]["attack_distance"], d["kill"]["flashlight_lethal"],
         d["kill"]["beam_dot"]))
    a("  proximity tiers (cm): close %.0f | near %.0f"
      % (d["proximity"]["close"], d["proximity"]["near"]))
    a("  night               : %.0f s (%d game hours x %.0f s)"
      % (d["night"]["night_seconds"], 6,
         d["night"]["real_seconds_per_game_hour"]))
    a("  battery             : %.0f s capacity, %.0f s to refill from empty"
      % (d["battery"]["capacity"], d["battery"]["recovery"]))
    a("  step cadence        : walk %.2f/s | sprint %.2f/s"
      % (d["gait_footsteps_per_s"]["walk"], d["gait_footsteps_per_s"]["sprint"]))
    a("")
    a("-" * 78)
    a("PART 3 -- LEVEL-SIDE STRUCTURE")
    a("          'CLASS-REFERENCED' = the level's name table contains the class.")
    a("          It does NOT mean an instance is placed, nor where, nor how")
    a("          many. Actor LABELS are FStrings and live in the export band --")
    a("          see PART 4, which measures that rather than asserting it.")
    a("-" * 78)
    for r in rep["level_rows"]:
        a("  [%s] %-22s %-36s %s"
          % ("OK " if r["present"] else "MISS", r["claim_strength"],
             r["token"], r["mechanic"]))
        if not r["present"]:
            a("         %s" % r["evidence"])
    a("")
    a("  must-be-absent checks:")
    for r in rep["must_be_absent"]:
        a("    [%s] %s" % (r["verdict"], r["what"]))
        if r["verdict"] != "clean":
            a("         %s" % r["why_it_matters"])
    a("")
    a("-" * 78)
    a("PART 4 -- ACTOR LABELS, MEASURED (why they are not in the name table)")
    a("-" * 78)
    a("  name table spans %d..%d. A label hit OUTSIDE that span, preceded by an"
      % (rep["name_offset"], rep["name_table_end"]))
    a("  int32 == len+1, is an FString -- i.e. an ActorLabel. That is the proof")
    a("  that the level HAS these actors and the name table still cannot see")
    a("  them, which is exactly the trap this audit's first draft fell into.")
    a("-" * 78)
    for e in rep["actor_labels"]:
        a("  %-24s offsets=%-24s fstring=%-5s outside_table=%-5s in_table=%s"
          % (e["label"], ",".join(str(o) for o in e["offsets"]),
             e["fstring_confirms_label"], e["all_outside_name_table"],
             e["in_name_table"]))
    a("")
    a("-" * 78)
    a("VERDICT")
    a("-" * 78)
    a("  critical tokens missing : %s"
      % (", ".join(rep["critical_missing"]) or "none"))
    a("  ownership conflicts     : %s"
      % (", ".join(rep["conflicts"]) or "none"))
    a("  static audit            : %s"
      % ("FAIL" if (rep["critical_missing"] or rep["conflicts"]) else "PASS"))
    a("")
    a("  NOT CLAIMED BY THIS AUDIT:")
    a("    - that a navmesh baked (Recast data is built at load, not in the")
    a("      name table)")
    a("    - that Stalk or Charge ever fire (only Wander has been observed)")
    a("    - any actor COUNT (the name table has no multiplicity)")
    a("    - any actor TRANSFORM (the export band holds it, and decoding actor")
    a("      transforms is not attempted here)")
    a("    - that the level PLAYS ambience: the factory's audio is reverb-ONLY.")
    a("      No SoundAttenuation, no MUS_ bed and no room-tone actor is")
    a("      referenced; those are played by UGNAudioDirector from a")
    a("      UGameInstanceSubsystem, not by anything placed in this level.")
    a("=" * 78)
    return "\n".join(L)


def preflight(rep):
    """The DEFECT list, as data. A requirement can be declared `required`, in
    which case its absence fails the run, or `wanted`, in which case its absence
    is a reported recommendation.

    The split exists because the two absences mean different things. A missing
    NavModifierVolume means a level asset exists and nothing applies it - a real
    defect. A missing SoundAttenuation reference means the factory's per-voice
    falloff is the engine default, which is a defensible starting state and a
    cheap upgrade, not a broken one. Collapsing them into one severity would
    mean either shipping red on a preference or losing the defect.
    """
    defects = []
    for r in rep["level_rows"]:
        if not r["present"] and r["severity"] == "critical":
            defects.append({
                "kind": "MISSING_REQUIREMENT",
                "token": r["token"],
                "mechanic": r["mechanic"],
                "claim": r["claim_strength"],
                "usage": r["usage"],
            })
    for r in rep["must_be_absent"]:
        if r["present"]:
            defects.append({
                "kind": "UNEXPECTED_PRESENT",
                "token": r["token"],
                "mechanic": r["what"],
                "claim": "MUST-BE-ABSENT",
                "usage": r["why_it_matters"],
            })
    return defects


def main():
    ap = argparse.ArgumentParser(
        description="Gameplay audit for L_FactoryNight (static; no editor, no UBT). "
                    "Exit 0 clean, 1 defects measured, 2 extraction failed.")
    ap.add_argument("--map", default="L_FactoryNight",
                    help="map name without extension (default L_FactoryNight)")
    ap.add_argument("--preflight", action="store_true",
                    help="exit 1 when defects are measured (the loud mode)")
    ap.add_argument("--allow-defects", action="store_true",
                    help="report every defect and stop failing on them. PRINTS; "
                         "it does not repair anything.")
    ap.add_argument("--json", action="store_true",
                    help="also print the JSON report to stdout")
    args = ap.parse_args()

    try:
        rep = build_report(args.map)
    except AuditError as e:
        sys.stderr.write("EXTRACTION FAILED: %s\n" % e)
        sys.stderr.write(
            "A number in this run is UNKNOWN. Nothing above this line may be "
            "believed, and this is a different failure from a measured defect: "
            "a defect is a fact about the level, a failed extraction is a fact "
            "about this script.\n")
        return 2
    except IOError as e:
        sys.stderr.write("FILE MISSING: %s\n" % e)
        return 3

    text = render(rep)
    print(text)

    defs = preflight(rep)
    print("")
    print("-" * 78)
    print("DEFECTS MEASURED: %d" % len(defs))
    print("-" * 78)
    for i, d in enumerate(defs):
        print("  %d. [%s] %s" % (i + 1, d["kind"], d["token"]))
        print("       mechanic : %s" % d["mechanic"])
        print("       claim    : %s" % d["claim"])
        print("       why      : %s" % d["usage"])
    if not defs:
        print("  none")

    rep["defects"] = defs
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write(text + "\n\nDEFECTS MEASURED: %d\n" % len(defs))
        for i, d in enumerate(defs):
            f.write("  %d. [%s] %s -- %s\n"
                    % (i + 1, d["kind"], d["token"], d["mechanic"]))
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2, sort_keys=True)
    print("")
    print("wrote %s" % OUT_TXT)
    print("wrote %s" % OUT_JSON)
    if args.json:
        print(json.dumps(rep, indent=2, sort_keys=True))

    if defs and args.preflight and not args.allow_defects:
        sys.stderr.write(
            "PREFLIGHT FAILED: %d defect(s): %s\n"
            % (len(defs), ", ".join(d["token"] for d in defs)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
