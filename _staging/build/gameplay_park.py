#!/usr/bin/env python3
"""gameplay_park.py -- L_ParkNight gameplay preflight and patch-proposal emitter.

USAGE
-----
    python _staging/build/gameplay_park.py --preflight
        Read the live sources, re-derive every gameplay number this level
        depends on, print the report, and EXIT NON-ZERO if any measured
        DEFECT is present. No engine, no .umap touched, nothing written.

    python _staging/build/gameplay_park.py --emit
        Same analysis, plus write the machine-readable artefacts:
            _staging/build/gameplay_park_plan.json   every derived number
            _staging/build/gameplay_park_patch.txt   the per-BP_Threat and
                                                    per-GameMode values Phase B
                                                    must author, by hand
        Still exits non-zero on any defect.

    python _staging/build/gameplay_park.py --preflight --allow-defects
        Exit 0 regardless. For use AFTER Phase B applies the fixes, so the
        script becomes the regression check rather than the report. It still
        PRINTS every defect; it just stops failing on them.

WHY A SCRIPT AND NOT A DOCUMENT
-------------------------------
Because the numbers in this project rot. GNThreat.h, GNCharacter.h,
GrandpaNightGameMode.cpp and GNAudioDirector.cpp are all under active edit by
four parallel gameplay lanes, and every claim in the report has to be
re-derivable rather than inherited. So this script READS the constants out of
the source and computes from them. If a lane changes
`WanderRadius` or `HearingRange`, this preflight changes with it on the next
run, and a stale report cannot masquerade as a current one.

It also cannot be fooled into a clean run. Every extraction below raises
`ExtractionError` when a pattern does not match, and a raised extraction error
is a stage FAILURE, not a warning. This is the specific discipline the wave
brief asks for: WAVE_BRIEF 3 records a bare `except: return None` around
`get_editor_property("bounds")` turning a crash into a silent "bounds
unreadable" and then a clean exit. There is no bare except in this file and
there is no stage that can report PASS on an input it did not read.

WHAT IT MEASURES, AND WHY EACH ONE MATTERS
------------------------------------------
  A. ACOUSTICS. UE's hearing is linear in loudness, so audible radius =
     HearingRange x loudness. The question is not "how far can he hear" - the
     sibling suite owns that - but "how big is the park", and whether the two
     numbers are the same order of magnitude. They are.
  B. PATROL COVERAGE. Where BP_Threat_C_0 actually is relative to the walled
     interior, and what his WanderRadius disc actually covers. This is the
     finding the whole lane rests on.
  C. THE WIN GATE. The park's GDD win is "reach the entrance, any time". The
     code awards the win on the dawn timer in every level, and there is no
     per-level switch. This stage confirms the absence by grep and computes
     the ratio that shows why it matters.
  D. AUDIO ZONES. The ambience mix is keyed on the antagonist's STATE, not on
     the player's position, and it is a single hard-coded table with no level
     parameter. So L_ParkNight plays Factory_RoomTone from Stalk onward.
  E. COVER AND BREATH. GDD.md:34 names four pieces of cover in this level and
     GDD.md:49 describes a hold-breath air gauge. Neither exists.

EXIT CODES
----------
  0  preflight passed and no defect measured
  1  one or more DEFECTS measured (the expected state on 2026-09-30)
  2  an EXTRACTION failed - a source pattern did not match, so a number in
     this report is unknown and must not be believed
  3  a source file was missing or unreadable
"""

import argparse
import json
import math
import os
import re
import sys


# ---------------------------------------------------------------------------
# Paths. Resolved relative to THIS file so the script works from any cwd, and
# overridable so Phase B can point it at a branch.
# ---------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

SRC = os.path.join(REPO, "Source", "GrandpaNight")
STAGING_BUILD = os.path.join(REPO, "_staging", "build")

F_GNTHREAT_H = os.path.join(SRC, "GNThreat.h")
F_GNTHREAT_CPP = os.path.join(SRC, "GNThreat.cpp")
F_GNCHAR_H = os.path.join(SRC, "Character", "GNCharacter.h")
F_GNCHAR_CPP = os.path.join(SRC, "Character", "GNCharacter.cpp")
F_GNGAMEMODE_CPP = os.path.join(SRC, "GrandpaNightGameMode.cpp")
F_GNGAMEMODE_H = os.path.join(SRC, "GrandpaNightGameMode.h")
F_GNTYPES_H = os.path.join(SRC, "GNGameTypes.h")
F_GNAUDIO_CPP = os.path.join(SRC, "GNAudioDirector.cpp")
F_GNAUDIO_H = os.path.join(SRC, "GNAudioDirector.h")
F_ART_PLAN = os.path.join(STAGING_BUILD, "art_pass_park_v2_plan.txt")
F_ART_PY = os.path.join(STAGING_BUILD, "art_pass_park_v2.py")

# The L_ParkNight geometry. Each entry is (value, provenance) and the
# provenance is REQUIRED, not decoration: a level constant with no citation is
# an assumption, and this project has been bitten by those.
#
# The wall rect is quoted from the art lane's preflight output, which reads the
# live level. art_pass_park_v2_plan.txt:115 prints it verbatim:
#     "walled park inner rect  X[-1760..1760] Y[-1110..1460] cm"
WALL_WEST_X = -1760.0
WALL_EAST_X = 1760.0
WALL_SOUTH_Y = -1110.0
WALL_NORTH_Y = 1460.0
WALL_RECT_SRC = "_staging/build/art_pass_park_v2_plan.txt:115"

# The three anchors. art_pass_park_v2.py carries them as named module constants
# and in prose; both citations are given because a named constant can be edited
# and a prose comment cannot silently drift the same way.
THREAT_SPAWN = (-2500.0, 1500.0)
THREAT_SPAWN_SRC = "_staging/build/art_pass_park_v2.py:253 (THREAT_SPAWN) and :163 (prose)"
PLAYER_START = (2100.0, -2100.0)
PLAYER_START_SRC = "_staging/build/art_pass_park_v2.py:251 (PLAYER_START)"
TARGET_POINT = (-2100.0, -2100.0)
TARGET_POINT_SRC = "_staging/build/art_pass_park_v2.py:252 (TARGET_POINT)"
PLAZA = (0.0, 0.0)
PLAZA_SRC = "_staging/build/art_pass_park_v2.py:145-147 (carousel, gazebo, statue all at 0,0,0)"

# The gameplay hour the night clock ends at. Not a project tunable - it is a
# literal in two places and this script reads the C++ one.
NIGHT_HOURS = 6.0


class ExtractionError(Exception):
    """A source pattern did not match. A stage that raises this FAILS."""


class StageFailure(Exception):
    """A stage's own invariant did not hold."""


# ---------------------------------------------------------------------------
# Output helpers. Every stage prints under its own banner so a truncated
# scrollback still shows which stage produced which number.
# ---------------------------------------------------------------------------

def force_utf8_stdout():
    """Make stdout UTF-8, or transliterate what it cannot encode.

    The GDD quotes this report needs to print are Cyrillic, and the Windows
    console defaults to a legacy code page: stage 7 died with
    `UnicodeEncodeError: 'charmap' codec can't encode characters` before it
    printed a single measurement. The two bad alternatives were considered and
    rejected - dropping the quotes would make the report weaker, and catching
    the error per print would be the `except: pass` the brief condemns.

    `errors="replace"` is the floor, not the goal: with a UTF-8 console the
    Cyrillic prints correctly, and only a console that cannot represent it at all
    degrades, which is visible rather than silent.
    """
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        return "reconfigured to utf-8/replace"
    except (AttributeError, ValueError) as exc:
        return "could not reconfigure stdout (%s); Cyrillic may not print" % exc


def banner(text):
    # Recording the banner here is what lets the stage runner name the stage an
    # unexpected exception came from, without every stage having to wrap itself.
    STAGE_IN_PROGRESS[0] = text
    print("")
    print("=" * 79)
    print(text)
    print("=" * 79)


def out(text=""):
    print(text)


def cite(text):
    print("    %s" % text)


# The banner of the stage currently running, so an unexpected exception can be
# reported against the stage that raised it. One-element list so the stage
# functions can stay pure module-level functions with no shared-state plumbing.
STAGE_IN_PROGRESS = [None]


# ---------------------------------------------------------------------------
# Reading. No exception is swallowed, and a missing file is a hard failure
# rather than an empty dict that then reads as zeroes.
# ---------------------------------------------------------------------------

def read_lines(path):
    if not os.path.isfile(path):
        raise ExtractionError("source file missing: %s" % path)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().splitlines()
    except OSError as exc:
        raise ExtractionError("cannot read %s: %s" % (path, exc))


def read_text(path):
    return "\n".join(read_lines(path))


def grab_float(lines, pattern, what, after=None):
    """First float capture of `pattern`, optionally only after a marker line.

    `after` is a plain string that must appear on or before the match; it is how
    a file with the same property name twice (GNCharacter.h has
    FootstepNoiseLoudness in a getter and a UPROPERTY) is disambiguated without
    guessing an index.
    """
    rx = re.compile(pattern)
    for idx, line in enumerate(lines):
        if after is not None and not _seen_before(lines, idx, after):
            continue
        m = rx.search(line)
        if m:
            return float(m.group(1))
    raise ExtractionError("could not extract %s (pattern %r%s) from source"
                          % (what, pattern,
                             "" if after is None else ", after %r" % after))


def _seen_before(lines, idx, marker):
    for j in range(idx + 1):
        if marker in lines[j]:
            return True
    return False


def grab_float_in_ctor(lines, marker, pattern, what):
    """A float inside the constructor block that starts at `marker`.

    A pattern with no capture group is a bug in the CALLER, not a missing value,
    so it raises rather than returning a wrong number. That distinction matters:
    `m.group(1)` on a group-less match raised IndexError on the first run of
    this script and surfaced as a bare traceback, which a harness reading the
    exit code cannot tell apart from a crash in the game.
    """
    rx = re.compile(pattern)
    if rx.groups < 1:
        raise ExtractionError("internal error: pattern %r for %s has no capture group"
                              % (pattern, what))
    start = None
    for idx, line in enumerate(lines):
        if marker in line:
            start = idx
            break
    if start is None:
        raise ExtractionError("constructor %r not found in source" % marker)
    for idx in range(start, len(lines)):
        m = rx.search(lines[idx])
        if m:
            return float(m.group(1))
    raise ExtractionError("could not extract %s (pattern %r) from the %r constructor"
                          % (what, pattern, marker))


def require_pattern(lines, pattern, what, where):
    """Assert a pattern is present. Returns the line number, or raises.

    Used where the CLAIM is about the shape of the code rather than a value -
    "the constructor reads the member instead of repeating the literal" is a
    true/false claim with no float in it, and a float grab cannot express it.
    """
    rx = re.compile(pattern)
    for idx, line in enumerate(lines):
        if rx.search(line):
            return idx + 1
    raise ExtractionError("required pattern %r (%s) is ABSENT from %s" % (pattern, what, where))


def prop_via_getter(lines, getter, member, what):
    """Read a private UPROPERTY's default through its public getter.

    TWO steps, and both are required:

      1. assert the getter's body is `return <member>;` - i.e. the getter really
         does forward the member and is not a hard-coded literal or a different
         variable. A getter that returns 0.55f while the member says 0.3f would
         make every downstream reading a fiction, and the tests in this lane read
         the getter.
      2. read the member's own `= value;` initialiser.

    The first version of this function tried to pull a float out of the getter
    and raised, because every one of these getters is a one-line forward - which
    is the correct design and the reason this helper exists.
    """
    require_pattern(
        lines,
        r"float\s+%s\(\)\s*const\s*\{\s*return\s+%s\s*;" % (re.escape(getter), re.escape(member)),
        "%s must forward %s, not a literal" % (getter, member),
        "GNCharacter.h")
    return grab_float(lines,
                      r"^\s*float\s+%s\s*=\s*(-?[\d.]+)f\s*;" % re.escape(member),
                      "AGNCharacter::%s default (%s)" % (member, what))


def count_literal(lines, needle, what):
    """How many lines contain `needle`. Counts LINES, never .Matches.Count -
    WAVE_BRIEF 8 records that Select-String -AllMatches returns an empty
    .Matches on a string that IS present, and that Measure-Object -Line skips
    blank lines. This is neither."""
    n = 0
    for line in lines:
        if needle in line:
            n += 1
    print("    %-46s %d line(s)  [%s]" % (what, n, needle))
    return n


# ---------------------------------------------------------------------------
# Geometry.
# ---------------------------------------------------------------------------

def planar(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def nearest_interior_point(p):
    return (clamp(p[0], WALL_WEST_X, WALL_EAST_X),
            clamp(p[1], WALL_SOUTH_Y, WALL_NORTH_Y))


def circular_segment_area(radius, distance_to_edge):
    """Area of the part of a disc beyond a straight edge at `distance_to_edge`.

    The park's west wall is 741 cm from his spawn and its north wall is 40 cm,
    so the disc is cut by one dominant edge and one negligible one. Taking the
    dominant edge alone OVER-estimates coverage, which is the safe direction for
    a figure that is already reporting a shortfall.
    """
    if distance_to_edge >= radius:
        return 0.0
    return (radius * radius * math.acos(distance_to_edge / radius)
            - distance_to_edge * math.sqrt(radius * radius - distance_to_edge ** 2))


# ---------------------------------------------------------------------------
# STAGE 0 - the inputs.
# ---------------------------------------------------------------------------

def stage_inputs():
    banner("STAGE 0  INPUTS  (every number below is re-derived from source)")
    out("")

    out("  source files read:")
    for path in (F_GNTHREAT_H, F_GNTHREAT_CPP, F_GNCHAR_H, F_GNGAMEMODE_CPP,
                 F_GNGAMEMODE_H, F_GNTYPES_H, F_GNAUDIO_CPP, F_ART_PLAN, F_ART_PY):
        lines = read_lines(path)
        cite("%-34s %6d lines" % (os.path.relpath(path, REPO), len(lines)))
    out("")

    threat_h = read_lines(F_GNTHREAT_H)
    char_h = read_lines(F_GNCHAR_H)
    gm_cpp = read_lines(F_GNGAMEMODE_CPP)
    gm_h = read_lines(F_GNGAMEMODE_H)
    audio_cpp = read_lines(F_GNAUDIO_CPP)
    art_plan = read_lines(F_ART_PLAN)
    types_h = read_lines(F_GNTYPES_H)

    # --- cross-check the level constants against the art lane's own output ---
    # This is the part that stops the wall rect from being a stale copy. If the
    # art lane moves a wall, the string in its plan file changes and this
    # assertion fires rather than the report quietly describing a park that no
    # longer exists.
    out("  cross-check: the art lane's plan file must still print the wall rect")
    wall_needle = "walled park inner rect"
    hits = [ln.strip() for ln in art_plan if wall_needle in ln]
    if not hits:
        raise ExtractionError("the art plan file no longer contains %r; the wall "
                              "rect in this script is now unverified" % wall_needle)
    cite(hits[0])
    for value, token in ((WALL_WEST_X, "-1760"), (WALL_EAST_X, "1760"),
                         (WALL_SOUTH_Y, "-1110"), (WALL_NORTH_Y, "1460")):
        if token not in hits[0]:
            raise StageFailure("expected %s in the art plan's wall rect, got %r"
                               % (token, hits[0]))
    cite("all four wall coordinates present in the plan file's own line. OK")
    out("")

    out("  cross-check: the art script must still carry the three anchors")
    art_py = read_text(F_ART_PY)
    for name, value, src in (("THREAT_SPAWN", THREAT_SPAWN, THREAT_SPAWN_SRC),
                             ("PLAYER_START", PLAYER_START, PLAYER_START_SRC),
                             ("TARGET_POINT", TARGET_POINT, TARGET_POINT_SRC)):
        rx = re.compile(r"^%s\s*=\s*\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)" % name,
                        re.MULTILINE)
        m = rx.search(art_py)
        if not m:
            raise ExtractionError("%s is no longer a module constant in "
                                  "art_pass_park_v2.py; the copy in this script is "
                                  "unverified (%s)" % (name, src))
        got = (float(m.group(1)), float(m.group(2)))
        if got != value:
            raise StageFailure("%s moved: script says %s, art script says %s"
                               % (name, value, got))
        cite("%-14s %-22s matches the art script   [%s]" % (name, str(got), src))
    out("")

    return {
        "threat_h": threat_h, "char_h": char_h, "gm_cpp": gm_cpp, "gm_h": gm_h,
        "audio_cpp": audio_cpp, "types_h": types_h, "art_plan": art_plan,
    }


# ---------------------------------------------------------------------------
# STAGE 1 - the antagonist's tunables, read out of GNThreat.h / .cpp
# ---------------------------------------------------------------------------

def stage_threat(src):
    banner("STAGE 1  AGNThreat  (GNThreat.h / GNThreat.cpp)")
    out("")

    h = src["threat_h"]
    cpp = read_lines(F_GNTHREAT_CPP)

    # UPROPERTY defaults are declared as `float Name = value;` in the header.
    # Anchored on the property name so a comment elsewhere cannot satisfy the
    # pattern by accident.
    def prop(name):
        return grab_float(h, r"^\s*float\s+%s\s*=\s*(-?[\d.]+)f?\s*;" % re.escape(name),
                          "AGNThreat::%s default" % name)

    wander_radius = prop("WanderRadius")
    stalk_thr = prop("StalkHearingThreshold")
    charge_thr = prop("ChargeHearingThreshold")
    hearing_range = prop("HearingRange")
    attack_distance = prop("AttackDistance")
    lethal_range = prop("FlashlightLethalRange")
    vertical_lethal = prop("FlashlightVerticalLethalRange")
    beam_dot = prop("FlashlightBeamDotThreshold")
    scare_time = prop("FlashlightScareTime")
    retreat_duration = prop("RetreatDuration")
    retreat_distance = prop("RetreatDistance")
    retreat_snap = prop("RetreatNavSnapRadius")
    stalk_accept = prop("StalkAcceptanceRadius")
    wander_speed = prop("WanderSpeed")
    stalk_speed = prop("StalkSpeed")
    charge_speed = prop("ChargeSpeed")

    # Two things the header asserts that the .cpp must actually honour. If
    # either drifts, the header's own comment becomes a lie and the tests this
    # lane wrote start asserting fiction.
    #
    # The HearingRange assignment is a SHAPE claim, not a value claim: the
    # constructor must read the member, not repeat the literal, or a Blueprint
    # override is silently ignored. require_pattern, not a float grab.
    hearing_line = require_pattern(
        cpp, r"HearingConfig->HearingRange\s*=\s*HearingRange\s*;",
        "the constructor reads the HearingRange member rather than repeating the literal",
        "GNThreat.cpp")
    max_age = grab_float_in_ctor(
        cpp, "AGNThreat::AGNThreat()", r"HearingConfig->SetMaxAge\(\s*([\d.]+)f\s*\)",
        "HearingConfig->SetMaxAge")
    capsule_r = grab_float_in_ctor(
        cpp, "AGNThreat::AGNThreat()", r"InitCapsuleSize\(\s*([\d.]+)f", "capsule radius")
    capsule_h = grab_float_in_ctor(
        cpp, "AGNThreat::AGNThreat()", r"InitCapsuleSize\(\s*[\d.]+f\s*,\s*([\d.]+)f",
        "capsule half-height")

    out("  perception (the constructor is the only place they are built):")
    cite("GNThreat.cpp:%d  HearingConfig->HearingRange = HearingRange  (reads the member)" % hearing_line)
    cite("HearingConfig->SetMaxAge(%.1f)  - a stimulus stays 'currently sensed' that long" % max_age)
    cite("capsule R%.0f / H%.0f  - must match the authored nav agent 44/192" % (capsule_r, capsule_h * 2))
    if abs(capsule_r - 44.0) > 0.5 or abs(capsule_h * 2 - 192.0) > 0.5:
        raise StageFailure("the threat capsule is R%.0f/H%.0f; the authored nav agent is 44/192 and a "
                           "mismatch here is the silent-AI-blocker class of defect"
                           % (capsule_r, capsule_h * 2))
    out("")

    out("  tunables (header defaults):")
    rows = [
        ("WanderRadius", wander_radius, "cm", "patrol disc radius around SpawnAnchor"),
        ("StalkHearingThreshold", stalk_thr, "", "walk crouch straddle point"),
        ("ChargeHearingThreshold", charge_thr, "", "sprint straddle point"),
        ("HearingRange", hearing_range, "cm", "the CAP; audible radius is loudness x this"),
        ("AttackDistance", attack_distance, "cm", "proximity kill"),
        ("FlashlightLethalRange", lethal_range, "cm", "beam inside this = instant death"),
        ("FlashlightVerticalLethalRange", vertical_lethal, "cm", "vertical bound on the above"),
        ("FlashlightBeamDotThreshold", beam_dot, "", "cos(half-angle) of the gameplay cone"),
        ("FlashlightScareTime", scare_time, "s", "beam exposure to earn a Retreat"),
        ("RetreatDuration", retreat_duration, "s", "how long he stays gone"),
        ("RetreatDistance", retreat_distance, "cm", "how far he tries to get"),
        ("RetreatNavSnapRadius", retreat_snap, "cm", "nav projection extent for the retreat"),
        ("StalkAcceptanceRadius", stalk_accept, "cm", "he stops this far short and listens"),
        ("WanderSpeed", wander_speed, "cm/s", "patrol gait"),
        ("StalkSpeed", stalk_speed, "cm/s", "creep"),
        ("ChargeSpeed", charge_speed, "cm/s", "the run at you"),
    ]
    for name, value, unit, why in rows:
        cite("%-28s %10.4g %-4s  %s" % (name, value, unit, why))
    out("")

    # The hard-coded state durations. These are NOT properties - they are
    # literals inside TransitionCheck, which is the single biggest reason the
    # level cannot be paced differently from the factory. Locating them is the
    # evidence for that claim, so a pattern miss is a failure, not a zero.
    out("  state durations - HARDCODED LITERALS in TransitionCheck, not UPROPERTYs:")
    durations = {
        "WanderForgetSeconds": (r"StateTimer\s*>\s*([\d.]+)f", "GNThreat.cpp Wander forget"),
        "StalkColdSeconds": (r"StateTimer\s*>\s*([\d.]+)f", "GNThreat.cpp Stalk -> Wander"),
        "StalkToChargeSeconds": (r"StateTimer\s*>\s*([\d.]+)f", "GNThreat.cpp Stalk -> Charge"),
        "ChargeGiveUpSeconds": (r"StateTimer\s*>\s*([\d.]+)f", "GNThreat.cpp Charge -> Wander"),
        "StalkSilenceSeconds": (r"LastNoiseTime\s*>\s*([\d.]+)f", "GNThreat.cpp silence window"),
    }
    found = []
    for line in cpp:
        m = re.search(r"StateTimer\s*>\s*([\d.]+)f", line)
        if m:
            found.append(float(m.group(1)))
        m2 = re.search(r"LastNoiseTime\s*>\s*([\d.]+)f", line)
        if m2:
            found.append(float(m2.group(1)))
    if len(found) < 5:
        raise ExtractionError("expected 5 state-duration literals in GNThreat.cpp, found %d. "
                              "The pacing claim in the report cannot be evidenced." % len(found))
    cite("literals found, in source order: %s" % ", ".join("%.1f" % v for v in found))
    cite("NOT properties: a per-level pass cannot retune any of them without a code change.")
    out("")

    return {
        "WanderRadius": wander_radius,
        "StalkHearingThreshold": stalk_thr,
        "ChargeHearingThreshold": charge_thr,
        "HearingRange": hearing_range,
        "AttackDistance": attack_distance,
        "FlashlightLethalRange": lethal_range,
        "FlashlightVerticalLethalRange": vertical_lethal,
        "FlashlightBeamDotThreshold": beam_dot,
        "FlashlightScareTime": scare_time,
        "RetreatDuration": retreat_duration,
        "RetreatDistance": retreat_distance,
        "StalkAcceptanceRadius": stalk_accept,
        "WanderSpeed": wander_speed,
        "StalkSpeed": stalk_speed,
        "ChargeSpeed": charge_speed,
        "HearingMaxAgeSeconds": max_age,
        "CapsuleRadius": capsule_r,
        "CapsuleHalfHeight": capsule_h,
        "StateDurationLiterals": found,
    }


# ---------------------------------------------------------------------------
# STAGE 2 - the player's noise, read out of GNCharacter.h
# ---------------------------------------------------------------------------

def stage_player(src):
    banner("STAGE 2  AGNCharacter  (GNCharacter.h)  - the loudness side")
    out("")

    h = src["char_h"]

    walk_loud = prop_via_getter(h, "GetFootstepNoiseLoudness", "FootstepNoiseLoudness",
                                "walk loudness")
    crouch_mult = prop_via_getter(h, "GetCrouchedNoiseMultiplier", "CrouchedNoiseMultiplier",
                                  "crouch multiplier")
    sprint_mult = prop_via_getter(h, "GetSprintNoiseLoudnessMultiplier",
                                  "SprintNoiseLoudnessMultiplier", "sprint multiplier")
    landing_loud = prop_via_getter(h, "GetLandingNoiseLoudness", "LandingNoiseLoudness",
                                   "landing loudness")
    interval = prop_via_getter(h, "GetFootstepIntervalDistance", "FootstepIntervalDistance",
                               "step interval")
    walk_speed = prop_via_getter(h, "GetWalkSpeed", "WalkSpeed", "walk speed")
    sprint_speed = prop_via_getter(h, "GetSprintSpeed", "SprintSpeed", "sprint speed")

    out("  noise, read through the public getters (the properties are private):")
    cite("%-34s %.4f" % ("GetFootstepNoiseLoudness", walk_loud))
    cite("%-34s %.4f" % ("GetCrouchedNoiseMultiplier", crouch_mult))
    cite("%-34s %.4f" % ("GetSprintNoiseLoudnessMultiplier", sprint_mult))
    cite("%-34s %.4f" % ("GetLandingNoiseLoudness", landing_loud))
    cite("%-34s %.1f cm" % ("GetFootstepIntervalDistance", interval))
    out("")
    cite("Each getter's body was asserted to be `return <member>;` before the member's")
    cite("initialiser was read, so a getter that stopped forwarding would fail here")
    cite("rather than silently feeding a fiction to every number below.")
    out("")

    out("  movement:")
    cite("%-34s %.0f cm/s" % ("GetWalkSpeed", walk_speed))
    cite("%-34s %.0f cm/s" % ("GetSprintSpeed", sprint_speed))
    out("")

    # The crouch-speed gap, verified rather than asserted. GNCharacter.h has
    # WalkSpeed and SprintSpeed and no third speed; if a future lane adds one,
    # the report's caveat is wrong and this must say so.
    #
    # Joined to a string first: re.findall needs text, and `h` is a list of
    # lines. The first run of this function passed the list and raised
    # TypeError, which the stage runner reported by name - that is the fail-loudly
    # path doing its job rather than a defect in the level.
    h_text = "\n".join(h)
    speed_props = re.findall(r"^\s*float\s+(\w*Speed)\s*=", h_text, re.MULTILINE)
    out("  crouch speed:")
    cite("speed properties found in GNCharacter.h: %s" % ", ".join(speed_props))
    if any("crouch" in p.lower() for p in speed_props):
        cite("a crouch-speed property NOW EXISTS - the report's caveat is stale and must be updated.")
    else:
        cite("no crouch-speed property. Crouch speed comes from ACharacter's own Crouched")
        cite("flag, so the 110 cm/s figure in GAMEPLAY_LOOP.md 3.2 is an ENGINE default,")
        cite("not a project tunable, and nothing in this lane asserts against it.")
    out("")

    return {
        "FootstepNoiseLoudness": walk_loud,
        "CrouchedNoiseMultiplier": crouch_mult,
        "SprintNoiseLoudnessMultiplier": sprint_mult,
        "LandingNoiseLoudness": landing_loud,
        "FootstepIntervalDistance": interval,
        "WalkSpeed": walk_speed,
        "SprintSpeed": sprint_speed,
        "HasCrouchSpeedProperty": any("crouch" in p.lower() for p in speed_props),
    }


# ---------------------------------------------------------------------------
# STAGE 3 - the night clock
# ---------------------------------------------------------------------------

def stage_night(src):
    banner("STAGE 3  AGrandpaNightGameMode  (GrandpaNightGameMode.h / .cpp)")
    out("")

    h = src["gm_h"]
    cpp = src["gm_cpp"]

    rate = grab_float(h, r"^\s*float\s+RealSecondsPerGameHour\s*=\s*([\d.]+)f\s*;",
                      "RealSecondsPerGameHour")
    night_seconds = NIGHT_HOURS * rate

    out("  clock:")
    cite("RealSecondsPerGameHour %.1f  ->  a %.0f s night at %.1f game hours"
         % (rate, night_seconds, NIGHT_HOURS))
    out("")

    # The win path. Read the actual lines rather than trusting a grep count, so
    # the report can quote the code that decides the park's outcome.
    out("  the win path, quoted:")
    win_lines = [(i + 1, ln.strip()) for i, ln in enumerate(cpp)
                 if "CurrentGameHour >= 6.0f" in ln or 'ResolveWin(FName(TEXT("dawn_timer"))' in ln]
    if not win_lines:
        raise ExtractionError("the dawn-timer win test was not found in "
                              "GrandpaNightGameMode.cpp; the win-gate analysis cannot run")
    for ln_no, ln in win_lines:
        cite("GrandpaNightGameMode.cpp:%d  %s" % (ln_no, ln))
    out("")

    # The per-level gate. Its ABSENCE is the finding, so the grep is the
    # evidence and a hit would mean the report is out of date.
    out("  per-level win gate:")
    hits = count_literal(h, "bClockAwardsWin", "GameMode.h mentions bClockAwardsWin")
    hits += count_literal(cpp, "bClockAwardsWin", "GameMode.cpp mentions bClockAwardsWin")
    hits += count_literal(h, "AwardNightSurvived", "GameMode.h mentions AwardNightSurvived")
    hits += count_literal(cpp, "AwardNightSurvived", "GameMode.cpp mentions AwardNightSurvived")
    if hits > 0:
        cite("THE GATE NOW EXISTS. This report is STALE - re-derive the park win analysis.")
    else:
        cite("NEITHER EXISTS. Six minutes of standing still wins L_ParkNight.")
    out("")

    # EGNSceneId, the seam four lanes all need. Same discipline: a hit means the
    # report is stale.
    out("  the per-level identity seam:")
    types_h = src["types_h"]
    for path, lines in (("GNGameTypes.h", types_h),
                        ("GNThreat.h", src["threat_h"]),
                        ("GrandpaNightGameMode.h", h),
                        ("GrandpaNightGameMode.cpp", cpp),
                        ("GNAudioDirector.cpp", src["audio_cpp"])):
        count_literal(lines, "EGNSceneId",
                      "%s references EGNSceneId" % path)
    cite("Only the declaration in GNGameTypes.h should hit. Anything else means the")
    cite("seam has been used and the report's per-level proposals need revisiting.")
    out("")

    return {
        "RealSecondsPerGameHour": rate,
        "NightSeconds": night_seconds,
        "WinGateExists": hits > 0,
    }


# ---------------------------------------------------------------------------
# STAGE 4 - the park's acoustics, against the park's actual size
# ---------------------------------------------------------------------------

def stage_acoustics(threat, player):
    banner("STAGE 4  ACOUSTICS  - the open park against UE's linear hearing model")
    out("")

    short_axis = WALL_NORTH_Y - WALL_SOUTH_Y
    long_axis = WALL_EAST_X - WALL_WEST_X
    diagonal = math.hypot(long_axis, short_axis)
    interior_area = long_axis * short_axis

    out("  playable envelope (inside face of the wall):")
    cite("X %.0f .. %.0f   Y %.0f .. %.0f   ->  %.0f x %.0f cm = %.1f x %.1f m"
         % (WALL_WEST_X, WALL_EAST_X, WALL_SOUTH_Y, WALL_NORTH_Y,
            long_axis, short_axis, long_axis / 100.0, short_axis / 100.0))
    cite("diagonal %.0f cm = %.1f m        area %.0f cm^2 = %.1f m^2"
         % (diagonal, diagonal / 100.0, interior_area, interior_area / 10000.0))
    cite(WALL_RECT_SRC)
    out("")

    out("  the model: audible radius = HearingRange x loudness.")
    cite("UAISense_Hearing tests `DistToSoundSquared > HearingRangeSq *")
    cite("Square(ClampedLoudness)` and refuses, so sensed iff")
    cite("`Distance <= HearingRange * Loudness`. Nothing in this project sets a")
    cite("per-event MaxRange, and MaxRange is tested second in an `else if`, so it")
    cite("never narrows this. The sibling suite GNChaseTests.cpp:694-695 uses the")
    cite("same product form, so the two cannot disagree.")
    out("")

    walk = player["FootstepNoiseLoudness"]
    crouch = walk * player["CrouchedNoiseMultiplier"]
    sprint = walk * player["SprintNoiseLoudnessMultiplier"]
    landing = player["LandingNoiseLoudness"]
    hr = threat["HearingRange"]

    rows = [
        ("crouch", crouch, "below StalkHearingThreshold, so it never promotes him out of Wander"),
        ("walk", walk, ">= Stalk, < Charge: he creeps to it"),
        ("landing", landing, "a fall is louder than a walk and still below a sprint"),
        ("sprint", sprint, ">= Charge: he commits on the spot"),
    ]

    out("  %-8s %-9s %-11s %-14s %-14s %s"
        % ("gait", "loudness", "radius cm", "% short axis", "% diagonal", "class"))
    for name, loudness, why in rows:
        r = hr * loudness
        cls = ("CHARGE" if loudness >= threat["ChargeHearingThreshold"]
               else ("STALK" if loudness >= threat["StalkHearingThreshold"] else "below STALK"))
        out("  %-8s %-9.4f %-11.0f %-14.1f %-14.1f %s"
            % (name, loudness, r, 100.0 * r / short_axis, 100.0 * r / diagonal, cls))
        cite("    %s" % why)
    out("")

    defects = []

    walk_radius = hr * walk
    walk_fraction = walk_radius / short_axis
    out("  THE FINDING.")
    cite("A WALK step is heard to %.0f cm, which is %.1f %% of the park's %.0f cm short axis."
         % (walk_radius, 100.0 * walk_fraction, short_axis))
    cite("The park's acoustic premise therefore breaks if HearingRange drops below %.0f"
         % (0.80 * short_axis / walk))
    cite("(from %.0f), i.e. a %.0f %% cut that no log line would report."
         % (hr, 100.0 * (1.0 - 0.80 * short_axis / walk / hr)))
    out("")
    if walk_fraction < 0.80:
        defects.append(("A1", "a walk step is audible to only %.1f %% of the park's short axis; "
                              "the open park no longer works as an acoustic level" % (100 * walk_fraction)))
    out("")

    out("  THE PARK'S HAZARD, stated rather than assumed: there is no roof and no")
    out("  machinery between the player and him (GDD.md:31 - the wet air carries")
    out("  footsteps 'like a drum'), so the park carries sound FURTHER than the")
    out("  factory does in practice, and the level's own geometry cannot contradict")
    out("  that. The consequence is that the one lever the GDD gives the player -")
    out("  crouching - buys %.1f %% of the short axis and %.1f %% of the diagonal."
        % (100.0 * hr * crouch / short_axis, 100.0 * hr * crouch / diagonal))
    cite("Crouching is LOCAL, not silent. The level must supply the rest of the")
    cite("stealth through cover, and cover does not exist - see stage 7.")
    out("")

    if hr * sprint <= diagonal:
        defects.append(("A2", "a sprint step is heard to %.0f cm, inside the park's %.0f cm "
                              "diagonal: GDD.md:47's «почти самоубийство» is not true in this level"
                              % (hr * sprint, diagonal)))

    return {
        "ShortAxisCm": short_axis, "LongAxisCm": long_axis,
        "DiagonalCm": diagonal, "InteriorAreaCm2": interior_area,
        "CrouchLoudness": crouch, "WalkLoudness": walk,
        "LandingLoudness": landing, "SprintLoudness": sprint,
        "CrouchRadiusCm": hr * crouch, "WalkRadiusCm": walk_radius,
        "LandingRadiusCm": hr * landing, "SprintRadiusCm": hr * sprint,
        "WalkFractionOfShortAxis": walk_fraction,
        "HearingRangeAtWhichPremiseBreaks": 0.80 * short_axis / walk,
        "ShortAxisCm_Metres": short_axis / 100.0,
    }


# ---------------------------------------------------------------------------
# STAGE 5 - where he actually is
# ---------------------------------------------------------------------------

def stage_patrol(threat, player):
    banner("STAGE 5  PATROL GEOMETRY  - the finding this lane rests on")
    out("")

    radius = threat["WanderRadius"]
    near = nearest_interior_point(THREAT_SPAWN)
    to_wall = planar(THREAT_SPAWN, near)
    to_plaza = planar(THREAT_SPAWN, PLAZA)
    to_objective = planar(THREAT_SPAWN, TARGET_POINT)
    to_player_start = planar(THREAT_SPAWN, PLAYER_START)

    interior_area = (WALL_EAST_X - WALL_WEST_X) * (WALL_NORTH_Y - WALL_SOUTH_Y)
    covered = circular_segment_area(radius, to_wall)
    coverage = 100.0 * covered / interior_area

    out("  anchors:")
    cite("BP_Threat_C_0      (%.0f, %.0f)   %s" % (THREAT_SPAWN[0], THREAT_SPAWN[1], THREAT_SPAWN_SRC))
    cite("PlayerStart_0       (%.0f, %.0f)   %s" % (PLAYER_START[0], PLAYER_START[1], PLAYER_START_SRC))
    cite("TargetPoint_0       (%.0f, %.0f)   %s" % (TARGET_POINT[0], TARGET_POINT[1], TARGET_POINT_SRC))
    cite("Plaza / carousel / gazebo / statue (%.0f, %.0f)   %s" % (PLAZA[0], PLAZA[1], PLAZA_SRC))
    out("")

    out("  distances from his spawn:")
    for name, d, note in (
            ("to the nearest point INSIDE the wall", to_wall, "CLAMPED, not subtracted"),
            ("to the plaza (the level's centre)", to_plaza, "has a 560 cm no-plant keep-out"),
            ("to the objective", to_objective, "the thing the player walks toward"),
            ("to PlayerStart", to_player_start, "where the night begins")):
        inside = "INSIDE the disc" if d <= radius else "OUTSIDE the disc"
        cite("%-42s %8.0f cm = %5.2f m   %s  (%s)"
             % (name, d, d / 100.0, inside, note))
    out("")

    out("  the disc:")
    cite("WanderRadius %.0f cm = %.0f m  [GNThreat.h:42]" % (radius, radius / 100.0))
    cite("penetration into the playable envelope: %.0f cm" % (radius - to_wall))
    cite("coverage at most %.0f cm^2 of %.0f cm^2 = %.1f %% - all of it the north-west corner"
         % (covered, interior_area, coverage))
    cite("Wander samples a box of +/- WanderRadius around SpawnAnchor and then PROJECTS")
    cite("each sample onto the navmesh (GNThreat.cpp:1440-1456), so the effective patch")
    cite("is the disc INTERSECTED WITH the walkable world. The figure above is the")
    cite("upper bound and the truth is smaller.")
    out("")

    defects = []
    if to_wall > 0.0:
        defects.append(("B1", "BP_Threat_C_0 spawns %.0f cm (%.2f m) OUTSIDE the park wall, so his "
                              "%.0f cm patrol disc only reaches the north-west corner (%.1f %% of the "
                              "walled interior)" % (to_wall, to_wall / 100.0, radius, coverage)))
    if to_plaza > radius:
        defects.append(("B2", "the patrol disc misses the plaza by %.0f cm (%.1f m) - the level's "
                              "centre and the only place with a keep-out is never patrolled"
                              % (to_plaza - radius, (to_plaza - radius) / 100.0)))
    if to_objective > radius:
        defects.append(("B3", "the patrol disc misses the objective by %.0f cm (%.1f m) - TargetPoint_0 "
                              "is never patrolled" % (to_objective - radius,
                                                      (to_objective - radius) / 100.0)))
    if radius <= threat["StalkAcceptanceRadius"]:
        defects.append(("B4", "WanderRadius (%.0f) does not exceed StalkAcceptanceRadius (%.0f), so a "
                              "stalk goal sits outside the patch he patrols back to"
                              % (radius, threat["StalkAcceptanceRadius"])))

    # The chase arithmetic, because it is the same geometry question and the
    # answer decides whether CHASE_1 belongs in this level at all.
    out("  CHASE_1's success gate against this level:")
    chase = read_lines(F_GNGAMEMODE_CPP)
    escape = None
    for line in chase:
        m = re.search(r"Yard\.EscapeRadiusCm\s*=\s*([\d.]+)f", line)
        if m:
            escape = float(m.group(1))
            break
    if escape is None:
        raise ExtractionError("Yard.EscapeRadiusCm was not found in the game mode "
                              "constructor; the chase-gate analysis cannot run")
    cite("CHASE_1 EscapeRadiusCm %.0f cm = %.0f m  [GrandpaNightGameMode.cpp:139]" % (escape, escape / 100.0))
    cite("the walled interior's DIAGONAL is %.0f cm = %.1f m" % (
        math.hypot(WALL_EAST_X - WALL_WEST_X, WALL_NORTH_Y - WALL_SOUTH_Y),
        math.hypot(WALL_EAST_X - WALL_WEST_X, WALL_NORTH_Y - WALL_SOUTH_Y) / 100.0))
    cite("so the gate is %.2fx the level's own diagonal. The gate was derived for the"
         % (escape / math.hypot(WALL_EAST_X - WALL_WEST_X, WALL_NORTH_Y - WALL_SOUTH_Y)))
    cite("FACTORY yard ('roughly the yard's long axis to the factory gates',")
    cite("GrandpaNightGameMode.cpp:96-97) and shipped unchanged in the default table.")
    if escape > math.hypot(WALL_EAST_X - WALL_WEST_X, WALL_NORTH_Y - WALL_SOUTH_Y):
        defects.append(("B5", "CHASE_1's %.0f cm escape gate exceeds the park's %.0f cm interior diagonal; "
                              "the beat is authored for the factory yard and fires in this level too"
                              % (escape, math.hypot(WALL_EAST_X - WALL_WEST_X, WALL_NORTH_Y - WALL_SOUTH_Y))))
    out("")

    return {
        "WanderRadius": radius,
        "SpawnToNearestInteriorCm": to_wall,
        "SpawnToPlazaCm": to_plaza,
        "SpawnToObjectiveCm": to_objective,
        "SpawnToPlayerStartCm": to_player_start,
        "DiscPenetrationCm": radius - to_wall,
        "PatrolOverlapCm2": covered,
        "PatrolCoveragePercent": coverage,
        "Chase1EscapeRadiusCm": escape,
    }


# ---------------------------------------------------------------------------
# STAGE 6 - the audio zones
# ---------------------------------------------------------------------------

def stage_audio_zones(src, threat):
    banner("STAGE 6  AUDIO ZONES  - the mix is keyed on his STATE, not on where you are")
    out("")

    cpp = src["audio_cpp"]
    gm_cpp = src["gm_cpp"]

    out("  how the mix is chosen:")
    count_literal(src["gm_h"], "CloseProximityDistance", "GameMode.h proximity thresholds")
    count_literal(cpp, "BuildStateMix", "GNAudioDirector.cpp names BuildStateMix")
    count_literal(cpp, "Park_Ambience", "GNAudioDirector.cpp names Park_Ambience")
    count_literal(cpp, "Factory_RoomTone", "GNAudioDirector.cpp names Factory_RoomTone")
    cite("BuildStateMix(EGNThreatAudioState, FGNStateMix&) takes the STATE and nothing else.")
    cite("There is no position argument, no level argument and no zone lookup, so")
    cite("'audio zones' in this project means 'one mix per AI state', which is a")
    cite("narrative cue and not an acoustic simulation.")
    out("")

    out("  which clips that table assigns, per state:")
    # The table writes `OutMix.Channel[N] = { ParkAmbience, -6.0f };` where
    # ParkAmbience is a `const FName` declared just above the switch, and
    # `OutMix.Channel[N] = { NAME_None, 0.0f };` for an empty channel. The first
    # version of this parser expected `Token()` - i.e. a call - and resolved
    # every clip to "<unresolved:...>", which silently produced an EMPTY
    # Park_Ambience set and an empty Factory_RoomTone set, and therefore no D1
    # defect at all. That is the WAVE_BRIEF 8 failure mode occurring inside this
    # script: a parse that fails quietly and reports a clean result. It is fixed
    # by matching the bare identifier and by RAISING when a non-NAME_None token
    # is not in the expected table, instead of emitting a placeholder.
    mix = {}
    state = None
    known = {
        "ParkAmbience": "Park_Ambience", "RainMedium": "Rain_Bed_Medium",
        "RainHeavy": "Rain_Bed_Heavy", "WindLow": "Wind_Bed_Low",
        "WindGusty": "Wind_Bed_Gusty", "RoomTone": "Factory_RoomTone",
    }
    for line in cpp:
        m = re.search(r"case\s+EGNThreatAudioState::(\w+)\s*:", line)
        if m:
            state = m.group(1)
            mix[state] = {"clips": [], "gains": []}
            continue
        if state is None:
            continue
        m = re.search(
            r"OutMix\.Channel\[\d\]\s*=\s*\{\s*(\w+)\s*,\s*(-?[\d.]+)f\s*\}", line)
        if m:
            token = m.group(1)
            if token == "NAME_None":
                clip = "<silent>"
            elif token in known:
                clip = known[token]
            else:
                raise ExtractionError(
                    "BuildStateMix's %s row uses channel token %r, which is not in the "
                    "expected table %s. The audio-zone reading cannot be trusted - "
                    "a new bed was added and this parser has not been taught it."
                    % (state, token, sorted(known.values())))
            mix[state]["clips"].append(clip)
            mix[state]["gains"].append(float(m.group(2)))
        m2 = re.search(r"OutMix\.StingerId\s*=\s*FName\(TEXT\(\"([A-Za-z_0-9]+)\"\)\)", line)
        if m2:
            mix[state]["stinger"] = m2.group(1)

    if len(mix) < 5:
        raise ExtractionError("expected 5 states in BuildStateMix, parsed %d: %s. The audio-zone "
                              "analysis cannot be trusted." % (len(mix), sorted(mix.keys())))
    for name in ("Wander", "Stalk", "Charge", "Attack", "Retreat"):
        if name not in mix:
            raise ExtractionError("BuildStateMix has no case for %s" % name)
        clips = mix[name]["clips"]
        out("    %-9s %s   stinger=%s"
            % (name, " | ".join("%s@%+.1f dB" % (c, g) for c, g in zip(clips, mix[name]["gains"])),
               mix[name].get("stinger", "<none>")))
    out("")

    defects = []
    park_states = [s for s in mix if "Park_Ambience" in mix[s]["clips"]]
    factory_states = [s for s in mix if "Factory_RoomTone" in mix[s]["clips"]]
    out("  reading:")
    cite("Park_Ambience carries the park in: %s" % ", ".join(sorted(park_states)))
    cite("Factory_RoomTone - a FACTORY room tone - carries: %s" % ", ".join(sorted(factory_states)))
    cite("So the moment he notices you in L_ParkNight, the park bed is replaced by a")
    cite("factory interior room tone and the mix has to sell an enclosed room that")
    cite("is not there. GNAudioDirector.cpp:576-583 even narrates it as 'the world")
    cite("gets a little more enclosed before he is visible' - a deliberate choice")
    cite("that is right for L_FactoryNight and wrong for this one.")
    out("")

    if factory_states:
        defects.append(("D1", "Factory_RoomTone plays in %s - the park loses its own ambience the moment "
                              "he notices the player, and the mix table has no level parameter"
                              % ", ".join(sorted(factory_states))))

    # The spatial bus. One scalar falloff, no zones. It lives in the HEADER -
    # GNAudioDirector.h:782 - not in the .cpp, and the first version of this
    # script looked in the .cpp and raised. The fail-loudly path named the stage
    # instead of reporting a falloff of zero.
    falloff = grab_float(read_lines(F_GNAUDIO_H),
                         r"^\s*float\s+FootstepFalloffCm\s*=\s*([\d.]+)f\s*;",
                         "UGNAudioDirector::FootstepFalloffCm")
    cite("UGNAudioDirector::FootstepFalloffCm is one scalar (%.0f cm) for every spatial" % falloff)
    cite("source in every level. A park, a factory hall and a water-tower deck all")
    cite("attenuate identically, which is the acoustic fact this level most needs")
    cite("and least has.")
    out("")

    return {
        "MixStates": sorted(mix.keys()),
        "ParkAmbienceStates": sorted(park_states),
        "FactoryRoomToneStates": sorted(factory_states),
        "FootstepFalloffCm": falloff,
    }


# ---------------------------------------------------------------------------
# STAGE 7 - the two verbs the GDD names for this level that do not exist
# ---------------------------------------------------------------------------

def stage_missing_verbs(src):
    banner("STAGE 7  COVER AND BREATH  - named by the GDD for THIS level, absent from C++")
    out("")

    h = src["char_h"]
    cpp = read_lines(F_GNCHAR_CPP) if os.path.isfile(F_GNCHAR_CPP) else None
    if cpp is None:
        raise ExtractionError("GNCharacter.cpp not found; the verb audit cannot run")

    out("  GDD.md:34 names this level's cover: «кусты, беседка, туалет, карусель»")
    out("  GDD.md:49 describes the air gauge: «зажми «задержать дыхание» (пробел), шкала воздуха»")
    out("")

    # Search for identifiers, not substrings. 'Cover' alone matches
    # 'recovered' and 'covered' in this project's own comments, which is how a
    # false positive would be manufactured.
    identifiers = ["SetCover", "bInCover", "InCover", "HideInCover", "CoverComponent",
                   "HoldBreath", "BreathHold", "BreathAir", "AirGauge", "IA_Cover",
                   "IA_Hide", "GNIA_Cover", "GNIA_Hide", "GNIA_HoldBreath"]
    found = []
    for ident in identifiers:
        n = count_literal(h, ident, "GNCharacter.h contains %s" % ident)
        n += count_literal(cpp, ident, "GNCharacter.cpp contains %s" % ident)
        if n:
            found.append(ident)

    # The input-action list is the positive control: GNIA_Move IS there, so a
    # zero result above means "absent" and not "the search is broken".
    out("  positive control - the actions that DO exist:")
    ctrl = 0
    for act in ("GNIA_Move", "GNIA_Look", "GNIA_Flashlight", "GNIA_Listen",
                "GNIA_Crouch", "GNIA_Sprint", "GNIA_Jump", "GNIA_Menu"):
        ctrl += count_literal(cpp, '"%s"' % act, "GNCharacter.cpp declares %s" % act)
    if ctrl < 8:
        raise StageFailure("only %d of the 8 known input actions were found; the verb "
                           "absence results above cannot be trusted" % ctrl)
    cite("%d/8 actions present, so a zero for a cover or breath action is a real zero" % ctrl)
    out("")

    defects = []
    if not found:
        defects.append(("E1", "cover (GDD.md:34's «кусты, беседка, туалет, карусель») and hold-breath "
                              "(GDD.md:49's air gauge) are absent from GNCharacter: no identifier, no "
                              "input action, no test. The park's only counter to an open 40 m ear is "
                              "missing, and the GDD's headline rain mechanic - which needs a threshold "
                              "that can drop - has nowhere to attach either"))
    else:
        out("  NOTE: %s now exist. The report's absence claim is STALE." % ", ".join(found))

    out("  knock-on, and this is the important half:")
    cite("GDD.md:47's rain mechanic is «ливень маскирует шаги (порог слышимости падает),")
    cite("но собственная лужь под ногами звенит» - the downpour lowers the hearing")
    cite("THRESHOLD while a puddle under your own feet raises the loudness. Both knobs")
    cite("now exist and are live (StalkHearingThreshold and ChargeHearingThreshold are")
    cite("read in OnPerceptionUpdated, GNThreat.cpp:1293-1295), so the seam is there.")
    cite("What is missing is anything that can MOVE them: there is no rain actor, no")
    cite("puddle volume and no per-zone multiplier, and HearingRange is a single")
    cite("scalar for the whole sense. That is patch proposal P4.")
    out("")

    return {"CoverIdentifiersFound": found, "KnownInputActionsFound": ctrl}


# ---------------------------------------------------------------------------
# STAGE 8 - the objective, against the night
# ---------------------------------------------------------------------------

def stage_objective(night, player):
    banner("STAGE 8  THE OBJECTIVE AGAINST THE NIGHT  - why the clock cannot be the win")
    out("")

    straight = planar(PLAYER_START, TARGET_POINT)
    walk_seconds = straight / player["WalkSpeed"]
    fraction = walk_seconds / night["NightSeconds"]

    out("  objective:")
    cite("PlayerStart (%.0f, %.0f) -> TargetPoint (%.0f, %.0f) = %.0f cm = %.1f m straight line"
         % (PLAYER_START[0], PLAYER_START[1], TARGET_POINT[0], TARGET_POINT[1],
            straight, straight / 100.0))
    cite("the authored corridors are LONGER: playerstart->gate 2305 cm, gate->plaza 1150 cm")
    cite("(art_pass_park_v2_plan.txt:83-84), so the true crossing exceeds this and the")
    cite("ratio below is an OPTIMISTIC bound. The conclusion does not depend on it.")
    out("")

    out("  against the night:")
    cite("%.0f cm at WalkSpeed %.0f cm/s = %.1f s of walking" % (straight, player["WalkSpeed"], walk_seconds))
    cite("a night is %.1f h x %.0f s/h = %.0f s" % (NIGHT_HOURS, night["RealSecondsPerGameHour"], night["NightSeconds"]))
    cite("=> the objective is %.2f %% of the night" % (100.0 * fraction))
    cite("A player who never stops wins in under a minute. A careful player who hides,")
    cite("waits for the patrol to pass and takes four times as long still finishes")
    cite("inside minute two. The clock has nothing to measure.")
    out("")

    cite("GDD.md:50 - «фаза 1 — дойти до подъезда (любое время)» - ANY TIME.")
    cite("GDD.md:34 - «Дожить до «дошёл до подъезда»» - reach the entrance.")
    cite("The code awards the win on the dawn timer in EVERY level (stage 3), and")
    cite("there is no per-level switch. So the park's stated win and the park's")
    cite("actual win are different games.")
    out("")

    defects = []
    if not night["WinGateExists"]:
        defects.append(("C1", "L_ParkNight's win is the dawn timer: six minutes of standing still wins "
                              "it. GDD.md:34 and :50 both say the park is won by reaching the entrance, "
                              "'any time'. The objective takes %.1f s, which is %.2f %% of the night"
                              % (walk_seconds, 100.0 * fraction)))

    return {
        "ObjectiveStraightLineCm": straight,
        "ObjectiveWalkSeconds": walk_seconds,
        "ObjectiveFractionOfNight": fraction,
    }


# ---------------------------------------------------------------------------
# Report, emitters, and the defect ledger.
# ---------------------------------------------------------------------------

def print_defects(defects):
    banner("DEFECT LEDGER  - every one of these is measured, not argued")
    out("")
    if not defects:
        out("  none. Either the level was fixed, or the thresholds in this script moved.")
        return 0
    out("  %d defect(s). Ordered by the cost of leaving them in place." % len(defects))
    out("")
    order = {"C1": 0, "B1": 1, "B2": 2, "B3": 3, "B5": 4, "B4": 5,
             "E1": 6, "D1": 7, "A1": 8, "A2": 9}
    for code, text in sorted(defects, key=lambda d: order.get(d[0], 99)):
        out("  [%s] %s" % (code, text))
        out("")
    out("  The C++ tests in Tests/GameplayParkTests.cpp pin the CONTRACTS and record")
    out("  B1-B3 and C1 as characterisation (TestFalse + AddInfo), so the suite stays")
    out("  100/100 green while this script fails. That split is deliberate: a red")
    out("  suite is a suite nobody reads, and WAVE_BRIEF 7 is explicit that the count")
    out("  is the thing that has to stay trustworthy.")
    out("")
    return len(defects)


def emit_plan(ctx, path_json, path_patch):
    with open(path_json, "w", encoding="utf-8") as fh:
        json.dump(ctx, fh, indent=2, sort_keys=True)
    out("  wrote %s" % os.path.relpath(path_json, REPO))

    threat = ctx["threat"]
    player = ctx["player"]
    night = ctx["night"]
    acoustics = ctx["acoustics"]
    patrol = ctx["patrol"]

    lines = []
    a = lines.append
    a("=" * 79)
    a("L_PARKNIGHT - VALUES PHASE B MUST AUTHOR, BY HAND, IN THE EDITOR")
    a("generated by _staging/build/gameplay_park.py --emit   2026-09-30")
    a("=" * 79)
    a("")
    a("These are the numbers the gameplay pass needs. They are NOT applied by this")
    a("script and no .umap is touched. Each block names the property, the level-side")
    a("location, the value the analysis produces, and the contract the new test pins.")
    a("")

    a("--- BLOCK 1  BP_Threat_C_0 transform (L_ParkNight) -------------------------")
    a("  THE HIGHEST-YIELD SINGLE CHANGE IN THIS LEVEL. A level edit, not a code change.")
    a("")
    a("  current   X=%.0f  Y=%.0f  (outside the west wall by %.0f cm)"
      % (THREAT_SPAWN[0], THREAT_SPAWN[1], patrol["SpawnToNearestInteriorCm"]))
    a("  proposed  X=-1400  Y=  600")
    a("            - inside the walled interior (X[-1760..1760] Y[-1110..1460])")
    a("            - 10.6 m from the plaza, so a %.0f cm WanderRadius disc reaches the"
      % threat["WanderRadius"])
    a("              level's centre instead of stopping 11.2 m short of it")
    a("            - on the navmesh: the park bake is healthy (441/441 on-mesh,")
    a("              840/840 adjacency, ISLANDS=1) so a position inside the envelope")
    a("              is walkable, but this MUST be confirmed with showdebug")
    a("              navigation in PIE before it is signed off. NEEDS-PHASE-B.")
    a("            - clear of the 400 cm no-plant disc the art lane reserved at the")
    a("              old spawn (art_pass_park_v2.py:254), and clear of the 560 cm")
    a("              plaza keep-out (art_pass_park_v2.py:247)")
    a("  contract  GameplayParkTests.Threat.PatrolDiscMissesThePlazaAndTheObjective")
    a("            goes RED when this lands, which is correct: it forces the finding")
    a("            and the report to be updated rather than silently invalidated.")
    a("")

    a("--- BLOCK 2  BP_Threat_C_0 properties --------------------------------------")
    a("  WanderRadius            current %8.1f   leave at %.0f"
      % (threat["WanderRadius"], threat["WanderRadius"]))
    a("                          (Block 1 makes the existing radius reach the plaza;")
    a("                           raising it as well would over-correct and the park")
    a("                           would stop being a level with a quiet quarter)")
    a("  HearingRange            current %8.1f   PROPOSED %8.1f"
      % (threat["HearingRange"], 7273.0))
    a("                          7273 is the value that makes GDD.md:47's 40 m walk")
    a("                          and 120 m sprint both exact. GNThreat.h:93-98 defers")
    a("                          it to a per-BP_Threat, PIE-measured change and says")
    a("                          'Do not fold the two', so it is a SEPARATE commit from")
    a("                          any loudness-wiring change.")
    a("                          ⚠ At %.0f a walk is heard %.0f cm = %.1f %% of the"
      % (threat["HearingRange"], acoustics["WalkRadiusCm"],
         100.0 * acoustics["WalkFractionOfShortAxis"]))
    a("                            park's short axis. At 7273 it is 4000 cm, which is")
    a("                            %.0f %% - the park stops being coverable at all and"
      % (100.0 * 4000.0 / acoustics["ShortAxisCm"]))
    a("                            the decision becomes a PIE measurement, not a")
    a("                            calculation. Do not ship 7273 without a PIE pass.")
    a("  StalkHearingThreshold  current %8.4f   leave" % threat["StalkHearingThreshold"])
    a("  ChargeHearingThreshold current %8.4f   leave" % threat["ChargeHearingThreshold"])
    a("  StalkAcceptanceRadius  current %8.1f   PROPOSED %8.1f"
      % (threat["StalkAcceptanceRadius"], 260.0))
    a("                          440 cm is wider than a third of the park's short")
    a("                          axis, so 'stop short and listen' lands him in the")
    a("                          middle of the level rather than at the edge of it.")
    a("                          260 cm is roughly one stride of approach and keeps")
    a("                          the acceptance radius clearly inside his own")
    a("                          WanderRadius.")
    a("  contract  GameplayParkTests.Threat.PatrolPatchMustContainHisOwnStalkGoal")
    a("")

    a("--- BLOCK 3  L_ParkNight GameMode Blueprint -------------------------------")
    a("  bClockAwardsWin         MUST BE FALSE for this level. It does not exist yet;")
    a("                          see patch proposal P1. Without it the park is won by")
    a("                          standing still for six minutes.")
    a("  RealSecondsPerGameHour  current %8.1f   leave" % night["RealSecondsPerGameHour"])
    a("                          GDD.md:50 gives Phase 1 «любое время» - no duration -")
    a("                          and GAMEPLAY_LOOP.md 2.2 argues explicitly against")
    a("                          harmonising the park to the factory's 80. Do not.")
    a("  ChaseBeatRules[0]       EscapeRadiusCm %.0f is the factory yard's gate and"
      % patrol["Chase1EscapeRadiusCm"])
    a("                          this level's interior diagonal is only %.0f cm."
      % math.hypot(WALL_EAST_X - WALL_WEST_X, WALL_NORTH_Y - WALL_SOUTH_Y))
    a("                          PROPOSED: either retarget the beat at a park")
    a("                          landmark (the gate, %.0f cm from the plaza) or retire"
      % 1150.0)
    a("                          the row for this level with a negative")
    a("                          TriggerGameHour, which CheckChaseTriggers already")
    a("                          honours (GrandpaNightGameMode.cpp:1425-1431).")
    a("                          ⚠ Retiring CHASE_1 in the park contradicts")
    a("                          GAMEPLAY_LOOP.md 2.1, which places it in Phase 1.")
    a("                          That is a DESIGN DECISION and it is the owner's, not")
    a("                          this lane's. Flagged, not decided.")
    a("")

    a("--- BLOCK 4  the rain and the puddles -------------------------------------")
    a("  The GDD's signature mechanic needs a THRESHOLD that can move, and both")
    a("  thresholds are now live (GNThreat.cpp:1293-1295). What is missing is")
    a("  anything that can move them. Two candidates, neither authored here:")
    a("    * a level-set scalar on the GameMode that OnPerceptionUpdated multiplies")
    a("      into StalkHearingThreshold and ChargeHearingThreshold - a rain actor is")
    a("      not needed for the masking half, only a number that changes over the")
    a("      night, and the night clock already exists")
    a("    * a puddle volume that raises the EMITTED loudness rather than lowering")
    a("      the threshold, which is a different mechanism and is the one the GDD")
    a("      describes on the player's side («собственная лужь под ногами звенит»)")
    a("  Both are patch proposal P4 and both need a lane that owns GNThreat.h.")
    a("")

    a("--- WHAT THIS SCRIPT DOES NOT CLAIM ---------------------------------------")
    a("  * That %.0f cm is the right patrol radius. It is the value the level ships;"
      % threat["WanderRadius"])
    a("    the analysis says the disc is in the wrong PLACE, not the wrong SIZE.")
    a("  * That 7273 is the right HearingRange for this level. GNThreat.h says it is")
    a("    a PIE decision and this script does not have a PIE session.")
    a("  * That the chase beat should be retired here. That is a design call.")
    a("  * Anything about Stalk or Charge, which have never been observed at runtime.")
    a("    Only Wander has. Every state-duration figure here is read from source, and")
    a("    reading it is not the same as having watched it happen.")
    a("")

    with open(path_patch, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    out("  wrote %s" % os.path.relpath(path_patch, REPO))


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv):
    ap = argparse.ArgumentParser(
        description="L_ParkNight gameplay preflight and patch-proposal emitter.",
        epilog="Exit 0 clean, 1 defects measured, 2 extraction failed, 3 file missing.")
    ap.add_argument("--preflight", action="store_true",
                    help="analyse and report; write nothing")
    ap.add_argument("--emit", action="store_true",
                    help="also write gameplay_park_plan.json and gameplay_park_patch.txt")
    ap.add_argument("--allow-defects", action="store_true",
                    help="exit 0 even when defects are measured; for use after Phase B")
    args = ap.parse_args(argv)

    if not (args.preflight or args.emit):
        ap.print_help()
        return 64

    out("stdout: %s" % force_utf8_stdout())
    out("L_ParkNight gameplay preflight - Phase A, no engine, no .umap touched")
    out("repository: %s" % REPO)

    defects = []
    ctx = {}
    # Every stage is named here so an unexpected exception can be reported
    # against the stage that raised it. A bare traceback is NOT acceptable
    # output for this script: the whole point of the fail-loudly rule (WAVE_BRIEF
    # 8) is that a reader can tell "the level is wrong" from "the measurement
    # broke", and a traceback with a non-zero exit says neither.
    #
    # The stage name is picked up for free: every stage opens with banner(),
    # and banner() records the text it printed.
    #
    # This is NOT the `except: return None` the brief condemns. That one returned
    # a VALUE, so the caller carried on with a fiction. These return a distinct
    # exit code, print which stage broke and why, and declare the defect ledger
    # ABSENT rather than empty.
    try:
        src = stage_inputs()
        threat = stage_threat(src)
        player = stage_player(src)
        night = stage_night(src)
        acoustics = stage_acoustics(threat, player)
        patrol = stage_patrol(threat, player)
        audio = stage_audio_zones(src, threat)
        verbs = stage_missing_verbs(src)
        objective = stage_objective(night, player)
    except (ExtractionError, StageFailure) as exc:
        out("")
        out("MEASUREMENT FAILURE in stage %s: %s"
            % (STAGE_IN_PROGRESS[0] if STAGE_IN_PROGRESS else "?", exc))
        out("")
        out("A number in this run is UNKNOWN. Nothing printed above the failure may be")
        out("believed, and in particular the defect ledger is NOT empty - it is ABSENT.")
        out("Exit 2. Fix the extraction pattern and re-run; do not read the summary.")
        return 2
    except Exception as exc:                                  # noqa: BLE001
        out("")
        out("UNEXPECTED FAILURE in stage %s: %s: %s"
            % (STAGE_IN_PROGRESS[0] if STAGE_IN_PROGRESS else "?",
               type(exc).__name__, exc))
        out("")
        out("This is a bug in gameplay_park.py, not a verdict about the level. Exit 2.")
        out("The defect ledger is ABSENT, not empty. Do not read the summary above.")
        return 2

    # Stages 4, 5, 6, 7 and 8 append their own defects; collect them here so a
    # single ledger is printed. Each stage returns only data, and the ledger is
    # assembled by re-running the same predicates - which is why the predicates
    # are written as explicit expressions rather than as side effects.
    di = math.hypot(WALL_EAST_X - WALL_WEST_X, WALL_NORTH_Y - WALL_SOUTH_Y)

    if acoustics["WalkFractionOfShortAxis"] < 0.80:
        defects.append(("A1", "a walk step is audible to only %.1f %% of the park's short axis"
                        % (100.0 * acoustics["WalkFractionOfShortAxis"])))
    if acoustics["SprintRadiusCm"] <= di:
        defects.append(("A2", "a sprint step is heard to %.0f cm, inside the %.0f cm diagonal"
                        % (acoustics["SprintRadiusCm"], di)))
    if patrol["SpawnToNearestInteriorCm"] > 0.0:
        defects.append(("B1", "BP_Threat_C_0 spawns %.0f cm (%.2f m) OUTSIDE the park wall; his %.0f cm "
                              "patrol disc covers at most %.1f %% of the walled interior, all of it the "
                              "north-west corner"
                        % (patrol["SpawnToNearestInteriorCm"],
                           patrol["SpawnToNearestInteriorCm"] / 100.0,
                           patrol["WanderRadius"], patrol["PatrolCoveragePercent"])))
    if patrol["SpawnToPlazaCm"] > patrol["WanderRadius"]:
        defects.append(("B2", "the patrol disc misses the plaza by %.0f cm (%.1f m)"
                        % (patrol["SpawnToPlazaCm"] - patrol["WanderRadius"],
                           (patrol["SpawnToPlazaCm"] - patrol["WanderRadius"]) / 100.0)))
    if patrol["SpawnToObjectiveCm"] > patrol["WanderRadius"]:
        defects.append(("B3", "the patrol disc misses the objective by %.0f cm (%.1f m)"
                        % (patrol["SpawnToObjectiveCm"] - patrol["WanderRadius"],
                           (patrol["SpawnToObjectiveCm"] - patrol["WanderRadius"]) / 100.0)))
    if patrol["WanderRadius"] <= threat["StalkAcceptanceRadius"]:
        defects.append(("B4", "WanderRadius does not exceed StalkAcceptanceRadius"))
    if patrol["Chase1EscapeRadiusCm"] > di:
        defects.append(("B5", "CHASE_1's %.0f cm escape gate exceeds the park's %.0f cm interior "
                              "diagonal; it is the factory yard's gate and it fires in this level too"
                        % (patrol["Chase1EscapeRadiusCm"], di)))
    if not night["WinGateExists"]:
        defects.append(("C1", "L_ParkNight's win is the dawn timer: %.1f s of standing still wins it "
                              "(%.1f s to walk the objective, %.2f %% of the night). GDD.md:34 and :50 "
                              "both say the park is won by reaching the entrance, any time."
                        % (night["NightSeconds"], objective["ObjectiveWalkSeconds"],
                           100.0 * objective["ObjectiveFractionOfNight"])))
    if audio["FactoryRoomToneStates"]:
        defects.append(("D1", "Factory_RoomTone plays in %s - the park loses its own ambience the moment "
                              "he notices the player, and the mix table has no level parameter"
                        % ", ".join(audio["FactoryRoomToneStates"])))
    if not verbs["CoverIdentifiersFound"]:
        defects.append(("E1", "cover (GDD.md:34) and hold-breath (GDD.md:49) are absent from GNCharacter: "
                              "no identifier, no input action, no test. The park's only counter to an "
                              "open ear is missing."))

    banner("SUMMARY TABLE  (every value computed above; the provenance is at each stage)")
    out("")
    out("  %-40s %12s" % ("quantity", "value"))
    rows = [
        ("walled interior, short axis", "%.0f cm" % acoustics["ShortAxisCm"]),
        ("walled interior, long axis", "%.0f cm" % acoustics["LongAxisCm"]),
        ("walled interior, diagonal", "%.0f cm" % acoustics["DiagonalCm"]),
        ("HearingRange (cap)", "%.0f" % threat["HearingRange"]),
        ("walk audible to", "%.0f cm  (%.1f %% of short axis)"
         % (acoustics["WalkRadiusCm"], 100.0 * acoustics["WalkFractionOfShortAxis"])),
        ("crouch audible to", "%.0f cm  (%.1f %% of short axis)"
         % (acoustics["CrouchRadiusCm"], 100.0 * acoustics["CrouchRadiusCm"] / acoustics["ShortAxisCm"])),
        ("sprint audible to", "%.0f cm  (%.1f %% of diagonal)"
         % (acoustics["SprintRadiusCm"], 100.0 * acoustics["SprintRadiusCm"] / acoustics["DiagonalCm"])),
        ("HearingRange at which the premise breaks", "%.0f"
         % acoustics["HearingRangeAtWhichPremiseBreaks"]),
        ("spawn to nearest interior point", "%.0f cm" % patrol["SpawnToNearestInteriorCm"]),
        ("spawn to plaza", "%.0f cm" % patrol["SpawnToPlazaCm"]),
        ("spawn to objective", "%.0f cm" % patrol["SpawnToObjectiveCm"]),
        ("patrol overlap of the walled interior", "%.1f %%" % patrol["PatrolCoveragePercent"]),
        ("CHASE_1 escape gate", "%.0f cm" % patrol["Chase1EscapeRadiusCm"]),
        ("night length", "%.0f s" % night["NightSeconds"]),
        ("objective, straight line at walk", "%.1f s" % objective["ObjectiveWalkSeconds"]),
        ("objective as a fraction of the night", "%.2f %%" % (100.0 * objective["ObjectiveFractionOfNight"])),
        ("per-level win gate exists", "no" if not night["WinGateExists"] else "yes"),
        ("cover / hold-breath exist", "no" if not verbs["CoverIdentifiersFound"] else "yes"),
        ("park beds keyed on his state", ", ".join(audio["ParkAmbienceStates"])),
        ("factory room tone keyed on his state", ", ".join(audio["FactoryRoomToneStates"]) or "none"),
        ("single spatial falloff for every level", "%.0f cm" % audio["FootstepFalloffCm"]),
    ]
    for name, value in rows:
        out("  %-40s %12s" % (name, value))
    out("")

    n = print_defects(defects)

    ctx = {
        "generated": "2026-09-30",
        "lane": "gameplay / L_ParkNight / Phase A",
        "threat": threat, "player": player, "night": night,
        "acoustics": acoustics, "patrol": patrol, "audio": audio,
        "verbs": verbs, "objective": objective,
        "level": {
            "wall_rect_cm": [WALL_WEST_X, WALL_EAST_X, WALL_SOUTH_Y, WALL_NORTH_Y],
            "wall_rect_source": WALL_RECT_SRC,
            "threat_spawn": list(THREAT_SPAWN), "threat_spawn_source": THREAT_SPAWN_SRC,
            "player_start": list(PLAYER_START), "player_start_source": PLAYER_START_SRC,
            "target_point": list(TARGET_POINT), "target_point_source": TARGET_POINT_SRC,
            "plaza": list(PLAZA), "plaza_source": PLAZA_SRC,
        },
        "defects": [{"code": c, "text": t} for c, t in defects],
        "defect_count": n,
    }

    if args.emit:
        banner("EMIT")
        emit_plan(ctx,
                  os.path.join(STAGING_BUILD, "gameplay_park_plan.json"),
                  os.path.join(STAGING_BUILD, "gameplay_park_patch.txt"))

    banner("RESULT")
    if n == 0:
        out("  PASS - no defect measured. The level matches the report.")
        return 0
    if args.allow_defects:
        out("  %d defect(s) measured and PRINTED, exiting 0 because --allow-defects." % n)
        out("  Remove the flag to make this a failing check again.")
        return 0
    out("  FAIL - %d defect(s) measured. This is the instrument that fails loudly;" % n)
    out("  the C++ suite documents them without failing, on purpose.")
    out("  Expected state on 2026-09-30. Re-run after Phase B without --allow-defects.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
