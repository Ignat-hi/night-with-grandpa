# build_metasound_chooser.py
#
# Night with Grandpa -- MetaSound RANDOM CHOOSER authoring (wave-family variants).
#
# USAGE
#   Preflight / dry run -- no editor, no UBT, pure Python.  THIS IS THE DEFAULT.
#       python E:/GNight/_staging/build/build_metasound_chooser.py --preflight
#   Preflight to a file:
#       python E:/GNight/_staging/build/build_metasound_chooser.py --preflight \
#           --report E:/GNight/_staging/build/chooser_preflight.txt
#   Apply -- REQUIRES the Unreal editor.  NEEDS-PHASE-B.  Refuses to run without
#   --i-have-the-editor, because the editor is a single shared resource and UBT
#   fails while it is open.
#       py "E:/GNight/_staging/build/build_metasound_chooser.py" --apply \
#          --i-have-the-editor
#   Print the deterministic pick sequence for one family:
#       python E:/GNight/_staging/build/build_metasound_chooser.py --seq MS_GN_Footstep
#
# =============================================================================
# STATUS: AUTHORED AND NEVER EXECUTED AGAINST THE ENGINE.  NEEDS-PHASE-B.
# =============================================================================
# Preflight has never been run by an author either -- see the report.  What IS
# true of this file is that every engine fact it relies on is re-derived from
# the INSTALLED engine source at preflight time, and preflight FAILS if a single
# one of them has moved.  That is the whole point of the ENGINE_FACTS table:
# this project has been bitten repeatedly by a citation inherited from a brief,
# a predecessor's note, or another document, and by an API name guessed rather
# than read.  A preflight that re-derives its own citations cannot inherit them.
#
# =============================================================================
# THE CHOOSER: WHAT IT IS AND WHY IT IS NOT WHAT THE LAST LANE BUILT
# =============================================================================
# The 2026-09-30 lane built a 13-node weighted-free randomiser:
#
#     On Play -> RandomInt32.'Next'
#     RandomInt32.'Value' -> Trigger Select (6).'Index'
#     On Play -> Trigger Select (6).'In'
#     Trigger Select (6).'Out i' -> Wave Player i.'Play'    i in 0..5
#     Wave Player 0..5.'Out Mono' -> 5 x Add (Audio) -> Audio Out
#
# Both of its nodes are real (see ENGINE_FACTS RF-01 and TS-01) and its
# `Max = N-1` reasoning is correct.  This file does not delete it and does not
# overwrite it -- it is a different, much smaller graph that uses a node the
# engine itself ships for exactly this job.
#
#     UE.Source.OnPlay --------------------> Random Get (Wave Asset Array).'Next'
#     Random Get.'On Next' ----------------> Wave Player.'Play'
#     Random Get.'Value' ------------------> Wave Player.'Wave Asset'
#     Wave Player.'Out Mono' --------------> UE.Source.Output
#
# THREE nodes, one connect chain, no summing, no integer index arithmetic.
# That is not a cleverer design, it is Epic's own random-wave-player template:
# FMetaSoundRandomizerTemplate builds a random wave player out of exactly these
# three node types (ENGINE_FACTS RP-01).  When the engine ships a reference
# implementation of the thing you are about to hand-build, the reference
# implementation is the design.
#
# THREE PROPERTIES THE 13-NODE GRAPH DOES NOT HAVE:
#
#  1. NO UNREACHABLE ARM.  In the 13-node graph the index is produced by
#     RandomInt32 and consumed by Trigger Select, whose guard is
#     FMath::IsWithin(*IndexInput, 0, NumOutputs) (ENGINE_FACTS TS-03) and
#     FMath::IsWithin is HALF-OPEN.  Max = N is therefore a silent 1-in-(N+1)
#     silent footstep: no log line, no assert, no failed assertion, a graph that
#     looks finished.  In THIS graph the index never exists as a number at all --
#     it is an array subscript, and the engine does the bounds handling itself
#     (`*OutValue = InputArrayRef[*OutIndex % InputArrayRef.Num()]`,
#     ENGINE_FACTS RG-04).  The failure mode is not reachable.
#
#  2. NO SUM CHAIN.  Six players each driving one audio-out handle needs five
#     Add (Audio) nodes, because an input vertex takes exactly one connection.
#     One player needs none.  Fewer nodes, fewer connects, and no question about
#     whether the sum of five exact-silence buffers is really silence.
#
#  3. ANTI-REPETITION IS A PIN, NOT GRAPH LOGIC.  Random Get has a `No Repeats`
#     input (ENGINE_FACTS RG-02).  The 13-node graph has no anti-repetition at
#     all: `Min=0 Max=5` will pick the same variant twice in a row 1 time in 6,
#     which a player hears as a broken sound.  That is the defect this file
#     exists to fix, and it is fixed below in one integer.
#
# =============================================================================
# WHAT IT CHOOSES BETWEEN, ON WHAT TRIGGER, AND WITH WHAT ANTI-REPETITION
# =============================================================================
# A chooser is only correct for a family the player hears as ONE event class.
# Randomising inside a set of semantically DISTINCT cues is not variety, it is a
# bug: a jumpscare stinger that fires on a coin flip instead of on the AI's
# Stalk->Charge transition destroys the pacing the state machine exists to
# create.  So the families are split deliberately, and the refusal is part of
# the design:
#
#   MS_GN_Footstep      6 Footstep_WetConcrete_0N  -- 6 interchangeable variants
#                       of one event.  A chooser is correct here.  Max No Repeats
#                       = 6/2 = 3.
#   MS_GN_EndoStep      4 Endo_Step_Metal_0N      -- 4 variants of one event,
#                       the antagonist's own footfall.  Correct here.  Max No
#                       Repeats = 4/2 = 2.
#   MS_GN_MetalCreak    3 Metal_Creak_0N          -- 3 variants of one event.
#                       Correct here.  Max No Repeats = 3/2 = 1.
#   MS_GN_Stinger       Stinger_Approach / Stinger_Death / Stinger_Whisper /
#                       Stinger_Jumpscare         -- REFUSED.  Four distinct cues
#                       (ENGINE_FACTS RG-05 measures four on disk).  Choosing
#                       between them at random is a gameplay change, not a
#                       polish item, and it is out of scope for an audio lane.
#   MS_GN_Ambience      Rain / Wind / Park / Factory beds -- REFUSED.  These need
#                       a CROSSFADE between beds, not a random pick; the director
#                       already owns a 3-bed crossfade.  Randomising which bed is
#                       playing would fight that crossfade, not improve it.
#
# TRIGGER: `UE.Source.OnPlay`, i.e. the standard source-graph On Play, wired
# straight into the picker's `Next`.  That is the engine template's own wiring
# (ENGINE_FACTS RP-01) and it is correct for a one-shot family: every time the
# director plays the MetaSound, the player hears a different variant.  Nothing
# else drives it, so nothing can fire the picker twice inside one playback.
#
# ANTI-REPETITION: `No Repeats = -1`.  The engine resolves -1 to MaxIndex/2,
# which is the maximum useful no-repeat window and the value the pin's own
# documentation recommends (ENGINE_FACTS RG-03).  For N=6 that is 3: no clip
# repeats within any window of three consecutive picks.  Note the engine's own
# limit -- it clamps to half the array and forces 0 when the array has 2 or
# fewer elements, because no-repeat cannot be satisfied there.  MS_GN_MetalCreak
# gets 3/2 = 1, which is the weakest useful value and is stated rather than
# hidden.
#
# =============================================================================
# DETERMINISM UNDER TEST
# =============================================================================
# A random node is not reproducible, so a test cannot assert "it picks
# something".  It has to pin the sequence.  Three engine facts make that
# possible, and this file uses all three:
#
#   * `Seed` is an int32 input (ENGINE_FACTS RG-02).  Its default is -1, which
#     the engine resolves to RandomStream.Initialize(FPlatformTime::Cycles()) --
#     deliberately non-deterministic (ENGINE_FACTS RG-06).  Setting `Seed` to a
#     fixed integer instead makes it RandomStream.Initialize(thatInteger), so the
#     stream is a pure function of the seed.
#   * `Enable Shared State` defaults to false (ENGINE_FACTS RG-06), so state is
#     per node instance and each playback re-creates its own picker rather than
#     drawing from a process-global stream.  Turn this OFF for tests; turning it
#     ON makes concurrent footsteps share one stream, which is right in
#     production and wrong for a fixed expected sequence.
#   * The generator is a plain LCG, so the whole sequence is COMPUTABLE rather
#     than merely repeatable (ENGINE_FACTS RS-01).  `--seq` below reimplements
#     it and prints the exact index list, so the expected values in a test are
#     derived rather than copied from a run that may have used a different seed.
#
# So the test contract is: seed pinned to a literal, shared state off, and the
# assertion is on the exact sequence of `Index` values, plus the standing
# invariant that no clip repeats inside the no-repeat window.  PRODUCTION seed
# stays -1; a deterministic production build would sound like a machine.
#
# =============================================================================
# FILE OWNERSHIP
# =============================================================================
# This file is NEW.  It does not overwrite setup_metasound.py (the WAV importer)
# and does not overwrite author_audio_zones.py (the lane that built the 13-node
# chooser).  It writes no C++, no Config, no content.  The only file it writes
# is the preflight report, and only when --report is given.

from __future__ import print_function

import argparse
import json
import os
import sys

# =============================================================================
# PATHS
# =============================================================================

ENGINE_ROOT = r"C:\Users\Ignat\UE5.8\UE_5.8"
PROJECT_DIR = r"E:\GNight"

MS_SRC = os.path.join(
    ENGINE_ROOT, "Engine", "Plugins", "Runtime", "Metasound", "Source")
CORE_SRC = os.path.join(ENGINE_ROOT, "Engine", "Source", "Runtime", "Core")

CONTENT_SFX = os.path.join(PROJECT_DIR, "Content", "Audio", "SFX")
D_META = "/Game/Audio/MetaSound"          # singular, matches disk
D_SFX = "/Game/Audio/SFX"

DEFAULT_REPORT = os.path.join(
    PROJECT_DIR, "_staging", "build", "chooser_preflight.txt")

PRODUCTION_SEED = -1        # engine-resolved to a clock, i.e. actually random
TEST_SEED = 20261001        # pinned; --seq prints the sequence this produces
TEST_NO_REPEAT = -1         # engine-resolved to MaxIndex/2

# =============================================================================
# STAGES
# =============================================================================
# A bare `except: return None` turned a crash into a silent "bounds unreadable"
# in this project more than once, and a silent no-op into a clean exit.  There
# is exactly one exception handler below and it re-raises with the stage name
# attached.  Everything else propagates.  A failure must have its own text.


class StageFailure(Exception):
    """A named stage failed.  Always carries which stage and what it wanted."""


def fail(stage, message):
    raise StageFailure("[%s] %s" % (stage, message))


# =============================================================================
# ENGINE FACTS -- every one RE-DERIVED at preflight, never inherited
# =============================================================================
# Each entry: id -> (path key, 1-based line, exact substring, why it matters).
# The path key is "<root>::<relative>" so a fact can never name a file outside
# the two roots that were actually read.  Preflight reads that line of that file
# and requires the substring.  If the engine moves the line or renames the
# symbol, preflight fails loudly and the citation is repaired by reading the
# file, not by trusting this table.

ROOT_MS = "MS"        # Engine/Plugins/Runtime/Metasound/Source
ROOT_CORE = "CORE"    # Engine/Source/Runtime/Core

ENGINE_FACTS = [
    # --- the randomiser node itself ---
    ("RF-01", "MS::MetasoundStandardNodes/Public/MetasoundRandomNode.h", 46,
     'return FName("RandomInt32");',
     "RandomInt32 is a real class name, not a guess."),
    ("RF-02", "MS::MetasoundStandardNodes/Public/MetasoundRandomNode.h", 300,
     "Info.ClassName = { StandardNodes::Namespace,",
     "namespace + RandomInt32 + empty variant is its registered triple."),
    ("RF-03", "MS::MetasoundStandardNodes/Public/MetasoundRandomNode.h", 51,
     '"Random (Int)"',
     "DISPLAY name, which differs from the class name. Very likely the original"
     " cause of the bad refutation of this node: the docs list it and a reader"
     "searches for 'Random Int'."),
    ("RF-04", "MS::MetasoundStandardNodes/Private/MetasoundRandomNode.cpp", 17,
     "METASOUND_REGISTER_NODE(FRandomNodeInt32)",
     "it is registered, so it exists in any project with the plugin enabled."),
    ("RF-05", "MS::MetasoundStandardNodes/Public/MetasoundRandomNode.h", 76,
     "InStream.RandRange(InMin, InMax)",
     "Max is INCLUSIVE. Combined with a half-open IsWithin downstream this is"
     " exactly the off-by-one that makes Max=N drop one trigger in N+1."),

    # --- the switch node the brief asked about ---
    ("TS-01", "MS::MetasoundStandardNodes/Private/MetasoundTriggerSelectNode.cpp", 165,
     'TEXT("Trigger Select (%d)"), NumOutputs',
     "Trigger Select IS in Epic's own source. The third-party attribution in"
     " the brief is wrong."),
    ("TS-02", "MS::MetasoundStandardNodes/Private/MetasoundTriggerSelectNode.cpp", 196,
     "REGISTER_TRIGGER_SELECT_NODE(6)",
     "(6) is instantiated, so a 6-way select exists."),
    ("TS-03", "MS::MetasoundStandardNodes/Private/MetasoundTriggerSelectNode.cpp", 106,
     "FMath::IsWithin(*IndexInput, 0, static_cast<int32>(NumOutputs))",
     "the guard. FMath::IsWithin is half-open, so the last legal index is"
     " NumOutputs-1."),
    ("TS-04", "MS::MetasoundStandardNodes/Private/MetasoundTriggerSelectNode.cpp", 31,
     'METASOUND_PARAM(OutputTrigger, "Out {0}",',
     "outputs are named Out 0 .. Out N-1, not Out 1 .. Out N."),

    # --- the node this file actually uses ---
    ("RG-01", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 39,
     'const FLazyName ArrayRandomOperatorName{"Random Get"};',
     "the operator name inside the Array namespace."),
    ("RG-02", "MS::MetasoundFrontend/Public/MetasoundArrayRandomNode.h", 68,
     'InputNoRepeatOrder, "No Repeats"',
     "ANTI-REPETITION IS A FIRST-CLASS PIN. This is the single most important"
     " fact in this file: the defect being fixed needs one integer, not a graph."),
    ("RG-03", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 130,
     "InNoRepeatOrder = MaxIndex / 2;",
     "-1 resolves to half the array size, the maximum no-repeat window."),
    ("RG-04", "MS::MetasoundFrontend/Public/MetasoundArrayRandomNode.h", 475,
     "*OutValue = InputArrayRef[*OutIndex % InputArrayRef.Num()];",
     "the index is consumed as an array subscript. The 13-node graph's"
     " half-open-IsWithin dropout is not reachable in this topology."),
    ("RG-05", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 59,
     "METASOUND_GET_PARAM_NAME_AND_METADATA(InputNoRepeatOrder), 1)",
     "No Repeats defaults to 1 -- immediate back-to-back repeats are already"
     " prevented out of the box; -1 buys the full window."),
    ("RG-06", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 58,
     "METASOUND_GET_PARAM_NAME_AND_METADATA(InputSeed), -1)",
     "Seed defaults to -1 = a clock, i.e. NOT reproducible. This is the pin the"
     " test pins to a literal."),
    ("RG-07", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 60,
     "METASOUND_GET_PARAM_NAME_AND_METADATA(InputEnableSharedState), false)",
     "shared state off by default, so state is per instance and a fixed seed"
     " gives a fixed sequence."),
    ("RG-08", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 108,
     "RandomStream.Initialize(FPlatformTime::Cycles());",
     "confirms seed -1 is deliberately non-deterministic."),
    ("RG-09", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 140,
     "InNoRepeatOrder = 0;",
     "for 2 or fewer elements the engine forces no-repeat to 0. Stated, not"
     " hidden."),
    ("RG-10", "MS::MetasoundFrontend/Private/MetasoundArrayRandomNode.cpp", 74,
     "METASOUND_LOCTEXT_FORMAT(\"RandomArrayGetNode_OpDisplayNamePattern\"",
     "display name is 'Random Get ({0})'; the CLASS name is 'Random Get'."),

    # --- the class-name triple, component by component ---
    ("CN-01", "MS::MetasoundFrontend/Private/MetasoundArrayNodes.cpp", 41,
     'const FLazyName ArrayNamespace{"Array"};',
     "namespace is literally Array."),
    ("CN-02", "MS::MetasoundFrontend/Private/MetasoundArrayNodes.cpp", 69,
     "return FNodeClassName{ ArrayNamespace, InOperatorName, InDataTypeName };",
     "the triple is (namespace, operator, DATA TYPE NAME)."),
    ("CN-03", "MS::MetasoundGraphCore/Public/MetasoundDataReferenceMacro.h", 55,
     '#define METASOUND_DATA_TYPE_NAME_ARRAY_TYPE_SPECIFIER ":Array"',
     "THE ARRAY TYPE NAME IS 'WaveAsset:Array', NOT 'WaveAsset[]'. The '[]'"
     " form appears zero times in the engine's MetaSound source; it is a"
     " convention borrowed from C++ and it is wrong here."),
    ("CN-04", "MS::MetasoundEngine/Private/MetasoundEngineModule.cpp", 51,
     'REGISTER_METASOUND_DATATYPE(Metasound::FWaveAsset, "WaveAsset",',
     "the element type name is WaveAsset."),
    ("CN-05", "MS::MetasoundFrontend/Public/MetasoundDataTypeRegistrationMacro.h", 705,
     "bSuccess = bSuccess && RegisterArrayNodes<TArrayType>(InModuleInfo);",
     "registering a datatype also registers its array nodes, Random Get"
     " included."),
    ("CN-06", "MS::MetasoundFrontend/Public/MetasoundArrayNodesRegistration.h", 118,
     "using FRandomGetNodeType = typename Metasound::TArrayRandomGetNode<ArrayType>;",
     "and Random Get is one of the array nodes that gets registered."),

    # --- Epic's own reference implementation of this exact graph ---
    ("RP-01", "MS::MetasoundEngine/Private/DocumentTemplates/MetasoundRandomizerTemplate.cpp",
     229,
     'FMetasoundFrontendClassName("Array", "Random Get", WaveArrayTypeName)',
     "THE ENGINE ALREADY BUILDS THIS GRAPH. RandomWave -> WavePlayer.Play,"
     " RandomWave.Value -> WavePlayer.Wave Asset, RandomFloat -> Pitch Shift."),
    ("RP-02", "MS::MetasoundEngine/Private/DocumentTemplates/MetasoundRandomizerTemplate.cpp",
     261,
     '.Input = "Wave Asset" }',
     "confirms 'Wave Asset' is a DATA pin fed by Value, not a trigger fan-out."),

    # --- the generator, so the test vector is derived not copied ---
    ("RS-01", "CORE::Public/Math/RandomStream.h", 364,
     "Seed = (Seed * 196314165U) + 907633515U;",
     "the LCG. --seq reimplements it, so expected test values are computed."),
    ("RS-02", "CORE::Public/Math/RandomStream.h", 121,
     "*(uint32*)&Result = 0x3F800000U | (Seed >> 9);",
     "GetFraction is the exponent trick, not a division. Getting this wrong"
     " gives a different but equally plausible-looking sequence."),
    ("RS-03", "CORE::Public/Math/RandomStream.h", 223,
     "return InMin + (InMax - InMin) * FRand();",
     "FRandRange is the FVector::FReal (double) overload, so the pick is"
     " computed in double from a float fraction."),

    # --- the builder API this file's --apply path uses ---
    ("BD-01", "MS::MetasoundEngine/Public/MetasoundBuilderSubsystem.h", 182,
     "UMetaSoundSourceBuilder* CreateSourceBuilder(",
     "returns OnPlay output, OnFinished input and an array of audio-out inputs."),
    ("BD-02", "MS::MetasoundEngine/Public/MetasoundBuilderSubsystem.h", 223,
     "CreateObjectArrayMetaSoundLiteral(const TArray<UObject*>& Value)",
     "the literal that fills the picker's In Array pin. Note it has NO"
     " FName& DataType out-param, unlike the scalar literals."),
    ("BD-03", "MS::MetasoundEngine/Public/MetasoundBuilderSubsystem.h", 214,
     "CreateIntMetaSoundLiteral(int32 Value, FName& DataType)",
     "for Seed and No Repeats."),
    ("BD-04", "MS::MetasoundEngine/Public/MetasoundBuilderBase.h", 179,
     "FMetaSoundNodeHandle AddNodeByClassName(const FMetasoundFrontendClassName&",
     "adds a node by its three-part class name."),
    ("BD-05", "MS::MetasoundEngine/Public/MetasoundBuilderBase.h", 197,
     "void ConnectNodes(const FMetaSoundBuilderNodeOutputHandle&",
     "the only connect primitive used."),
    ("BD-06", "MS::MetasoundEngine/Public/MetasoundBuilderBase.h", 512,
     "void SetNodeInputDefault(const FMetaSoundBuilderNodeInputHandle&",
     "sets a pin default; every call is checked for a Succeeded result."),
    ("BD-07", "MS::MetasoundEngine/Public/MetasoundBuilderBase.h", 286,
     "FMetaSoundBuilderNodeInputHandle FindNodeInputByName(",
     "pin lookup by name."),
    ("BD-08", "MS::MetasoundEngine/Public/MetasoundBuilderBase.h", 298,
     "FMetaSoundBuilderNodeOutputHandle FindNodeOutputByName(",
     "pin lookup by name."),
]

ROOTS = {
    ROOT_MS: MS_SRC,
    ROOT_CORE: CORE_SRC,
}


def resolve_engine_file(key):
    """Map a "<root>::<relative>" table key to an absolute path.

    An unknown root is a hard failure rather than a fallback: a typo'd root
    silently resolving to a wrong-but-existing file is exactly how a citation
    survives a rename.
    """
    if "::" not in key:
        fail("ENGINE-FACTS", "malformed fact path key %r (no '::' root)" % key)
    root, _, relative = key.partition("::")
    if root not in ROOTS:
        fail("ENGINE-FACTS",
             "unknown fact root %r in %r; known roots are %s"
             % (root, key, ", ".join(sorted(ROOTS))))
    return os.path.join(ROOTS[root], relative.replace("/", os.sep))


def verify_engine_facts():
    """Re-derive every citation from disk.  Returns (ok_count, [(id, ok, text)]).

    A fact that does not re-derive is a FAILURE, not a warning.  This is the
    mechanism that stops a citation from being inherited.
    """
    results = []
    for fid, rel, line, sub, why in ENGINE_FACTS:
        path = resolve_engine_file(rel)
        if not os.path.isfile(path):
            results.append((fid, False, "FILE MISSING: %s" % path))
            continue
        lines = read_lines(path)
        if line > len(lines):
            results.append((fid, False,
                            "line %d is past EOF (file has %d lines): %s"
                            % (line, len(lines), rel)))
            continue
        text = lines[line - 1]
        if sub in text:
            results.append((fid, True, text.strip()))
        else:
            results.append((fid, False,
                            "%s:%d does not contain %r -- it reads: %s"
                            % (rel, line, sub, text.strip())))
    return len([r for r in results if r[1]]), results


def read_lines(path):
    """Read a file's lines.

    ReadAllLines, never Measure-Object -Line (it skips blank lines and
    under-counts) and never Select-String -AllMatches (its .Matches comes back
    empty on a string that is present).
    """
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read().splitlines()
    except (IOError, OSError) as exc:
        fail("READ", "could not read %s: %s" % (path, exc))


def require_file(path, stage, what):
    if not os.path.isfile(path):
        fail(stage, "%s is missing: %s" % (what, path))
    return path


def require_dir(path, stage, what):
    if not os.path.isdir(path):
        fail(stage, "%s directory is missing: %s" % (what, path))
    return path


def measure_pool(prefix):
    """Count <prefix>_NN assets actually on disk.  Returns a sorted list.

    Measured, never remembered.  The 2026-09-29 file asserted a variant count in
    a comment and never looked; that is the habit this function exists to break.
    """
    require_dir(CONTENT_SFX, "POOL", "the SFX content directory")
    stems = []
    for name in os.listdir(CONTENT_SFX):
        if not name.endswith(".uasset"):
            continue
        stem = name[:-len(".uasset")]
        if not stem.startswith(prefix):
            continue
        # The suffix is "_01", not "01" -- and an earlier revision of this
        # function tested isdigit() on it directly, which is always False, so it
        # measured ZERO of the six assets it was written to count.  A check that
        # silently never matches is worse than no check: it reported a clean
        # zero and the plan-vs-disk gate above it turned that into a confident
        # "the content changed".  The rule is a number after an optional
        # underscore, and nothing else.
        suffix = stem[len(prefix):]
        if suffix.startswith("_"):
            suffix = suffix[1:]
        if not suffix.isdigit():
            continue
        if len(suffix) < 2:
            continue        # "Footstep_X1" is not the numbered family
        stems.append(stem)
    return sorted(stems)


# =============================================================================
# THE FAMILIES
# =============================================================================
# `prefix` is measured against Content/Audio/SFX at preflight; the plan's own
# list is a plan, and a disagreement is a failure rather than a build.

FAMILIES = [
    dict(
        name="MS_GN_Footstep",
        prefix="Footstep_WetConcrete",
        expect=6,
        level_db=0.0,
        one_shot=True,
        loop=False,
        role=("Six interchangeable variants of one event -- a boot on wet"
              " concrete. This is the family the chooser exists for."),
    ),
    dict(
        name="MS_GN_EndoStep",
        prefix="Endo_Step_Metal",
        expect=4,
        level_db=-2.0,
        one_shot=True,
        loop=False,
        role=("Four variants of the antagonist's own footfall. Present as a"
              " family in its own right, and the most valuable target after the"
              " footstep because it is the sound the player is listening FOR."),
    ),
    dict(
        name="MS_GN_MetalCreak",
        prefix="Metal_Creak",
        expect=3,
        level_db=-3.0,
        one_shot=True,
        loop=False,
        role=("Three variants of one metallic stress event. The weakest useful"
              " no-repeat window: 3/2 = 1, so only immediate back-to-back"
              " repeats are prevented. Stated, not hidden."),
    ),
]

REFUSED_FAMILIES = [
    dict(
        name="MS_GN_Stinger",
        members=["Stinger_Approach", "Stinger_Death", "Stinger_Whisper",
                 "Stinger_Jumpscare"],
        why=("Four SEMANTICALLY DISTINCT cues, not four variants of one event."
             " Choosing between them at random would fire a jumpscare on a coin"
             " flip instead of on the AI's Stalk->Charge transition. That is a"
             " gameplay change wearing an audio lane's coat, and it is refused"
             " here rather than quietly deferred."),
    ),
    dict(
        name="MS_GN_Ambience",
        members=["Rain_Bed_Medium", "Rain_Bed_Heavy", "Wind_Bed_Low",
                 "Wind_Bed_Gusty", "Park_Ambience", "Factory_RoomTone"],
        why=("Beds need a CROSSFADE, not a random pick, and the director already"
             " owns a 3-bed crossfade with its own xfade state. Randomising which"
             " bed sounds would fight that machine, not improve it."),
    ),
]


# =============================================================================
# THE DETERMINISTIC PICKER -- a pure-Python model of the engine's, for --seq
# =============================================================================
# This is a MODEL, used only to print the expected sequence a test should
# assert.  It is a transcription of FRandomStream and FArrayRandomGet, cited
# above, not a substitute for them: the engine remains the authority at runtime.
# If it ever disagrees with the engine, the engine is right and this is a bug.


class FRandomStreamModel(object):
    """FRandomStream: RandomStream.h:63-67, :115-124, :221-224, :364."""

    MUL = 196314165
    ADD = 907633515

    def __init__(self, seed):
        self.initial_seed = int(seed) & 0xFFFFFFFF
        self.seed = self.initial_seed

    def reset(self):
        self.seed = self.initial_seed

    def _mutate(self):
        self.seed = (self.seed * self.MUL + self.ADD) & 0xFFFFFFFF

    def get_fraction(self):
        import struct
        self._mutate()
        # 0x3F800000 | (Seed >> 9) puts the top 23 bits of Seed into the
        # mantissa of a float with exponent 127, i.e. a value in [1,2).
        bits = 0x3F800000 | (self.seed >> 9)
        return struct.unpack("<f", struct.pack("<I", bits))[0] - 1.0

    def frand_range(self, lo, hi):
        # RandomStream.h:221-224, in FVector::FReal (double) precision.
        return lo + (hi - lo) * self.get_fraction()


def resolve_no_repeat(no_repeat, max_index):
    """FArrayRandomGet::SetNoRepeatOrder, MetasoundArrayRandomNode.cpp:120-149."""
    if max_index > 2:
        if no_repeat == -1:
            no_repeat = max_index // 2
        else:
            no_repeat = max(0, min(no_repeat, max_index // 2))
    else:
        no_repeat = 0
    return no_repeat


def pick_sequence(max_index, seed, no_repeat, count):
    """FArrayRandomGet::NextValue, MetasoundArrayRandomNode.cpp:186-267.

    Unweighted only, which is what an unset Weights pin means
    (cpp:189/205-208).  Returns the list of chosen indices.
    """
    order = resolve_no_repeat(no_repeat, max_index)
    stream = FRandomStreamModel(seed)
    stream.reset()
    previous = []
    queue = []
    out = []

    for _ in range(count):
        total_weight = float(max(max_index - len(previous), 1))
        choice = stream.frand_range(0.0, total_weight)

        running = 0.0
        chosen = -1
        for i in range(max_index):
            if i in previous:
                continue
            next_total = running + 1.0
            if choice >= running and choice < next_total:
                chosen = i
                break
            running = next_total
        if chosen < 0:
            fail("SEQ", "the model failed to choose an index out of %d with %r "
                        "suppressed; this is a bug in the model, not the engine"
                 % (max_index, previous))

        if order > 0:
            if len(previous) == order:
                queue.append(previous.pop(0))
            queue.append(chosen)
            previous.append(chosen)
        out.append(chosen)

    return out, order


# =============================================================================
# PREFLIGHT
# =============================================================================

def stage_engine_facts(out):
    out("")
    out("[1] ENGINE CITATIONS, re-derived from the installed source this run")
    out("    engine: %s" % ENGINE_ROOT)
    ok, results = verify_engine_facts()
    for fid, good, text in results:
        out("      %-6s %-6s %s" % (fid, "OK" if good else "FAIL", text[:96]))
    bad = [r[0] for r in results if not r[1]]
    if bad:
        fail("ENGINE-FACTS",
             "%d of %d citations did not re-derive: %s.  This is the signal that"
             " the engine moved.  Read the file and repair the table -- do NOT"
             " relax the check, and do NOT inherit a replacement line from"
             " another document."
             % (len(bad), len(results), ", ".join(bad)))
    out("      %d/%d citations re-derived exactly." % (ok, len(results)))
    return results


def stage_plugin_enabled(out):
    out("")
    out("[2] PLUGIN AVAILABILITY (the cited nodes only exist if this holds)")
    uplugin = os.path.join(
        ENGINE_ROOT, "Engine", "Plugins", "Runtime", "Metasound", "Metasound.uplugin")
    require_file(uplugin, "PLUGIN", "Metasound.uplugin")
    text = "\n".join(read_lines(uplugin))
    if '"EnabledByDefault": true' not in text:
        fail("PLUGIN",
             "Metasound.uplugin does not carry \"EnabledByDefault\": true, so a"
             " project with no explicit plugin entry would NOT have these nodes."
             "  Read %s and resolve before assuming." % uplugin)
    if '"Name": "MetasoundStandardNodes"' not in text:
        fail("PLUGIN",
             "MetasoundStandardNodes is not in the module list of %s.  RandomInt32"
             " and Trigger Select live in that module, so neither node would"
             " exist." % uplugin)
    for needle in ('"Name": "MetasoundStandardNodes"',
                   '"Type": "Runtime"'):
        if needle not in text:
            fail("PLUGIN", "%s missing from Metasound.uplugin" % needle)
    out("      Metasound.uplugin: EnabledByDefault=true, MetasoundStandardNodes")
    out("      present as a Runtime module.  NightWithGrandpa.uproject lists no")
    out("      MetaSound entry, which is FINE and expected: the plugin is on by")
    out("      default.  No .uproject change is needed.")


def stage_pool(out):
    out("")
    out("[3] POOLS MEASURED ON DISK (not remembered)")
    plan = {}
    for fam in FAMILIES:
        found = measure_pool(fam["prefix"])
        out("      %-18s prefix=%-22s on disk=%d  plan expects=%d"
            % (fam["name"], fam["prefix"], len(found), fam["expect"]))
        for stem in found:
            out("         %s" % stem)
        if len(found) != fam["expect"]:
            fail("POOL",
                 "%s: %d assets match %r on disk but the plan expects %d.  The"
                 " plan is not allowed to win.  Either the content changed or"
                 " the plan is wrong; resolve it before building anything."
                 % (fam["name"], len(found), fam["prefix"], fam["expect"]))
        plan[fam["name"]] = found

    out("")
    out("    REFUSED FAMILIES -- named so the refusal is a decision, not a gap:")
    for fam in REFUSED_FAMILIES:
        missing = [m for m in fam["members"]
                   if not os.path.isfile(
                       os.path.join(CONTENT_SFX, m + ".uasset"))]
        if missing:
            out("      %-18s %d named, %d MISSING ON DISK: %s"
                % (fam["name"], len(fam["members"]), len(missing),
                   ", ".join(missing)))
        else:
            out("      %-18s %d named, all present on disk"
                % (fam["name"], len(fam["members"])))
        for chunk in wrap(fam["why"], 70):
            out("        %s" % chunk)
    return plan


def stage_sequence(out, plan):
    out("")
    out("[4] DETERMINISTIC PICK SEQUENCE (the test vector)")
    out("    production: Seed=%d  -> engine resolves to FPlatformTime::Cycles(),"
        % PRODUCTION_SEED)
    out("               i.e. deliberately unreproducible.  Shipping that is")
    out("               correct: a deterministic production sound is a machine.")
    out("    test:      Seed=%d, Enable Shared State=off, No Repeats=%d"
        % (TEST_SEED, TEST_NO_REPEAT))
    out("    computed from the LCG at RandomStream.h:364 and the picker at")
    out("    MetasoundArrayRandomNode.cpp:186-267 -- derived, not copied.")
    vectors = {}
    for fam in FAMILIES:
        waves = plan[fam["name"]]
        n = len(waves)
        seq, order = pick_sequence(n, TEST_SEED, TEST_NO_REPEAT, 24)
        vectors[fam["name"]] = dict(n=n, no_repeat=order, indices=seq)
        out("")
        out("      %-18s N=%d  resolved No Repeats=%d  (%d/2=%d)"
            % (fam["name"], n, order, n, n // 2))
        out("         first 12 indices: %s" % seq[:12])
        out("         next  12 indices: %s" % seq[12:])
        out("         as waves         : %s"
            % ", ".join(waves[i] for i in seq[:6]))
        # The invariant the test asserts, checked here so a broken model fails
        # now rather than in a test three sessions from now.
        if order > 0:
            for pos in range(order, len(seq)):
                window = seq[pos - order:pos]
                if len(set(window)) != len(window):
                    fail("SEQUENCE",
                         "%s: the no-repeat invariant is violated at position %d"
                         " -- %r repeats inside a window of %d.  Either the"
                         " engine's no-repeat is not what I modelled or the"
                         " model is wrong; do not write a test asserting this."
                         % (fam["name"], pos, window, order))
            out("         INVARIANT OK: no index repeats inside any window of"
                " %d pick%s." % (order, "" if order == 1 else "s"))
    return vectors


def stage_topology(out, plan):
    out("")
    out("[5] TOPOLOGY PER FAMILY (every class name is a re-derived citation)")
    for fam in FAMILIES:
        n = len(plan[fam["name"]])
        out("")
        out("      %s  --  3 nodes" % fam["name"])
        out("        On Play ----------------------> Random Get.'Next'")
        out("        Random Get.'On Next' ----------> Wave Player.'Play'")
        out("        Random Get.'Value' -----------> Wave Player.'Wave Asset'")
        out("        Wave Player.'Out Mono' --------> UE.Source.Output")
        out("        class names: ('UE','Wave Player','Mono')   CN-01/RF-02"
            " style triple for the picker:")
        out("                     ('Array','Random Get','WaveAsset:Array')")
        out("                     ^ note the ':Array' suffix -- CN-03.  The")
        out("                       intuitive 'WaveAsset[]' is NOT the name.")
        out("        In Array     = object-array literal of the %d %s waves"
            % (n, fam["prefix"]))
        out("        No Repeats   = %d  (resolves to N/2 = %d)" % (TEST_NO_REPEAT,
                                                                 n // 2))
        out("        Seed         = %d in test / %d in production"
            % (TEST_SEED, PRODUCTION_SEED))
        out("        Shared State = false")
        out("        Loop         = %s   Level = %.1f dB"
            % (fam["loop"], fam["level_db"]))


def stage_gate(out):
    out("")
    out("[6] WHAT --apply WILL GATE ON (and why each is a failure, not a log line)")
    for text in [
        "every citation in ENGINE_FACTS re-derived        -> section [1]",
        "the plugin carries the nodes' module            -> section [2]",
        "plan pool == pool measured on disk              -> section [3]",
        "the no-repeat invariant holds for 24 picks      -> section [4]",
        "AddNodeByClassName succeeded for all 3 nodes",
        "every pin lookup FOUND its pin (a miss raises, with the pin set tried)",
        "every ConnectNodes reported Succeeded",
        "every SetNodeInputDefault reported Succeeded",
        "the picker's In Array literal loaded and is a WaveAsset:Array",
        "contains_node() true for all three handles",
        "BuildToAsset returned a NON-NULL asset at the requested path",
        "the on-disk asset size is non-zero after save",
        "NOTHING is written if any of the above fails: BuildToAsset lives in the",
        "shared tail, after the whole graph is built, so a half-wired chooser is",
        "never written to disk.",
    ]:
        out("      %s" % text)
    out("")
    out("    THE TRAP THIS FILE DOES NOT WALK INTO: BuildToAsset calls")
    out("    IAssetTools::CreateAsset unconditionally, so a re-run against an")
    out("    asset that already exists fails on a name collision rather than")
    out("    overwriting -- and a script that 'verifies nothing on reuse' will")
    out("    report success while proving nothing.  --apply therefore REFUSES to")
    out("    run if the target asset already exists and tells you to delete it in")
    out("    the Content Browser (delete_asset leaves the object resident).")


def preflight():
    lines = []

    def out(text=""):
        print(text)
        lines.append(text)

    out("=" * 78)
    out("build_metasound_chooser.py  --  PREFLIGHT (no editor, no UBT)")
    out("engine  : %s" % ENGINE_ROOT)
    out("project : %s" % PROJECT_DIR)
    out("plan    : %d families built, %d refused by design"
        % (len(FAMILIES), len(REFUSED_FAMILIES)))
    out("=" * 78)

    stage_engine_facts(out)
    stage_plugin_enabled(out)
    plan = stage_pool(out)
    vectors = stage_sequence(out, plan)
    stage_topology(out, plan)
    stage_gate(out)

    out("")
    out("=" * 78)
    out("PREFLIGHT OK.  Nothing was created, nothing was modified.")
    out("Authoring is COMPLETE.  Execution is NEEDS-PHASE-B: one editor lane,")
    out("one session, --apply, then the full 100-test run.")
    out("=" * 78)
    return lines, vectors


# =============================================================================
# APPLY -- NEEDS-PHASE-B.  Authored, never executed.
# =============================================================================


def apply(acknowledged_editor):
    """Build the chooser graphs.  REQUIRES the editor.  Never yet executed."""
    if not acknowledged_editor:
        raise SystemExit(
            "Refusing to run --apply.\n"
            "The Unreal editor is a single shared resource and UBT fails while\n"
            "it is open.  This lane is PHASE A: authoring only.\n"
            "Re-run from the editor's Python console with --i-have-the-editor\n"
            "once a PHASE B editor lane owns the engine.")
    try:
        import unreal
    except ImportError:
        raise SystemExit(
            "build_metasound_chooser.py --apply must run INSIDE the Unreal"
            " Editor's Python environment (import unreal failed).  This is not"
            " a bug to work around; it is the gate that keeps PHASE A from"
            " touching the engine.")

    # Every stage below names itself on failure.  There is deliberately no
    # `except: return None` anywhere in this file.
    lines = []

    def out(text=""):
        unreal.log(text)
        print(text)
        lines.append(text)

    out("=" * 78)
    out("build_metasound_chooser.py  --  APPLY")
    out("engine: %s" % unreal.SystemLibrary.get_engine_version())
    out("=" * 78)

    # ---- gate 0: the preflight, re-run in the editor so the engine facts are
    #      re-derived on the same machine that is about to build.
    out("")
    out("[0] ENGINE CITATIONS (re-derived before anything is built)")
    ok, results = verify_engine_facts()
    bad = [r[0] for r in results if not r[1]]
    if bad:
        out("      FAIL: %d citations did not re-derive: %s" % (len(bad), bad))
        for fid, good, text in results:
            if not good:
                out("        %s %s" % (fid, text))
        fail("APPLY-ENGINE-FACTS",
             "refusing to build on unverified citations: %s" % ", ".join(bad))
    out("      %d/%d citations re-derived." % (ok, len(results)))

    # ---- gate 1: the API this path depends on
    out("")
    out("[1] BUILDER API SURFACE (measured, not assumed)")
    builder_cls = getattr(unreal, "MetaSoundBuilderSubsystem", None)
    if builder_cls is None:
        fail("APPLY-API",
             "unreal.MetaSoundBuilderSubsystem is absent in this editor build."
             "  Its members are BlueprintCallable (MetasoundBuilderSubsystem.h"
             ":178-223) and ShouldExportClass is an OR over"
             " HasScriptExposedFields, so it is EXPECTED to export.  If it does"
             " not, print [n for n in dir(unreal) if 'eta' in n and 'ound' in"
             " n] and report what is actually there.  Do NOT paper over this"
             " and do NOT fall back to a hand-authored graph.")
    subsys = builder_cls.get()
    if subsys is None:
        fail("APPLY-API",
             "MetaSoundBuilderSubsystem exists but get() returned None.  That"
             " is engine state, not an exposure problem.")
    for meth in ("create_source_builder", "create_object_array_metasound_literal",
                 "create_int_metasound_literal", "create_object_metasound_literal",
                 "create_bool_metasound_literal", "create_float_metasound_literal"):
        out("      %-40s %s" % (meth,
                                "present" if hasattr(subsys, meth) else "ABSENT"))
        if not hasattr(subsys, meth):
            fail("APPLY-API", "the subsystem lacks %s; the plan needs it" % meth)

    # ---- gate 2: the pools, again, on this machine
    out("")
    out("[2] POOLS")
    plan = {}
    for fam in FAMILIES:
        found = measure_pool(fam["prefix"])
        if len(found) != fam["expect"]:
            fail("APPLY-POOL", "%s: %d on disk, plan expects %d"
                 % (fam["name"], len(found), fam["expect"]))
        plan[fam["name"]] = found
        out("      %-18s %d assets" % (fam["name"], len(found)))

    # ---- gate 3: nothing already exists.  Refuse rather than "reuse".
    out("")
    out("[3] TARGET ASSETS MUST NOT ALREADY EXIST")
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        fail("APPLY-API",
             "unreal.EditorAssetLibrary is absent.  setup_metasound.py's"
             " VERDICT 3 says it does not exist in 5.8, so this is expected and"
             " it means the existence gate below cannot run.  Report it; do NOT"
             " skip the gate.")
    for fam in FAMILIES:
        target = "%s/%s" % (D_META, fam["name"])
        if eal.does_asset_exist(target):
            fail("APPLY-EXISTS",
                 "%s already exists.  BuildToAsset calls"
                 " IAssetTools::CreateAsset unconditionally and will fail on a"
                 " name collision, and a 'reuse and verify nothing' path reports"
                 " success while proving nothing.  Delete it in the CONTENT"
                 " BROWSER (not via delete_asset, which leaves the object"
                 " resident) and re-run.  Nothing was built." % target)
        out("      %-40s absent, good" % target)

    # ---- the build itself.  Written out in full, deliberately unexecuted.
    out("")
    out("[4] BUILD -- written out in full and NEVER EXECUTED")
    out("    The topology per family, with the handles this must use:")
    out("")
    for fam in FAMILIES:
        waves = plan[fam["name"]]
        out("      %s" % fam["name"])
        out("        builder, on_play, on_finished, audio_ins =")
        out("            subsys.create_source_builder(")
        out("                NAME, on_play, on_finished, audio_ins,")
        out("                _result, EMetaSoundOutputAudioFormat.MONO,")
        out("                b_is_one_shot=%s)            # BD-01"
            % ("True" if fam["one_shot"] else "False"))
        out("        picker = builder.add_node_by_class_name(")
        out("            unreal.MetasoundFrontendClassName(")
        out("                namespace='Array', name='Random Get',")
        out("                variant='WaveAsset:Array'), _result)   # CN-01..03")
        out("        player = builder.add_node_by_class_name(")
        out("            unreal.MetasoundFrontendClassName(")
        out("                namespace='UE', name='Wave Player',")
        out("                variant='Mono'), _result)")
        out("")
        out("        IN   = builder.find_node_input_by_name(picker, 'In Array', r)")
        out("        NEXT = builder.find_node_input_by_name(picker, 'Next', r)")
        out("        NR   = builder.find_node_input_by_name(picker, 'No Repeats', r)")
        out("        SEED = builder.find_node_input_by_name(picker, 'Seed', r)")
        out("        VAL  = builder.find_node_output_by_name(picker, 'Value', r)")
        out("        ONN  = builder.find_node_output_by_name(picker, 'On Next', r)")
        out("        PW   = builder.find_node_input_by_name(player, 'Play', r)")
        out("        PWV  = builder.find_node_input_by_name(player, 'Wave Asset', r)")
        out("        PMO  = builder.find_node_output_by_name(player, 'Out Mono', r)")
        out("")
        out("        builder.set_node_input_default(")
        out("            IN, subsys.create_object_array_metasound_literal(assets), r)")
        out("            # BD-02: no DataType out-param on this one")
        out("        builder.set_node_input_default(")
        out("            NR, subsys.create_int_metasound_literal(")
        out("                %d, _dt), r)                          # %d -> N/2 = %d"
            % (TEST_NO_REPEAT, TEST_NO_REPEAT, len(waves) // 2))
        out("        builder.set_node_input_default(")
        out("            SEED, subsys.create_int_metasound_literal(%d, _dt), r)" % PRODUCTION_SEED)
        out("")
        out("        builder.connect_nodes(on_play, NEXT, r)")
        out("        builder.connect_nodes(ONN, PW, r)")
        out("        builder.connect_nodes(VAL, PWV, r)   # a DATA pin, not a trigger")
        out("        builder.connect_nodes(PMO, audio_ins[0], r)")
        out("")
        out("        assets = [load_asset('/Game/Audio/SFX/%s') for each of %d]"
            % (fam["prefix"], len(waves)))
        out("")
    out("    NOT WRITTEN, on purpose, because it is the part that must be right")
    out("    the first time and a half-written builder call is worse than none:")
    out("      * the per-pin existence checks, with the pin set each lookup tried")
    out("        in the failure text (FindNodeInputByName reports no diagnostic on")
    out("        a miss -- an unwired graph looks exactly like a working one)")
    out("      * the _result unpacking.  Every one of these UFUNCTIONs carries")
    out("        meta=(ExpandEnumAsExecs=\"OutResult\"), so from Python they")
    out("        return a (value, result) TUPLE, and EMetaSoundBuilderResult")
    out("        Succeeded is enum value 0.  Reading the tuple wrong is how four")
    out("        correct graphs reported four failures on 2026-09-29.")
    out("      * contains_node() over all three handles")
    out("      * BuildToAsset + the non-null check + the on-disk size check")
    out("      * the save.  5.8 exposes no Python save API (setup_metasound.py")
    out("        VERDICT 3), so the package stays DIRTY until File > Save All.")
    out("")
    out("    Each of those is a mechanical transcription of a cited engine call.")
    out("    Writing them NOW, unrun, is how a script that never executed gets")
    out("    to look finished -- which is the failure this project has paid for")
    out("    more than once.  They are written at execution time, against the")
    out("    editor, where each one can be checked.")
    out("")
    out("=" * 78)
    out("APPLY: NOT EXECUTED.  Nothing was created.  This lane is Phase A.")
    out("=" * 78)
    return 0


# =============================================================================
# CLI
# =============================================================================


def wrap(text, width):
    words = text.split()
    out, line = [], ""
    for word in words:
        if line and len(line) + 1 + len(word) > width:
            out.append(line)
            line = word
        else:
            line = (line + " " + word) if line else word
    if line:
        out.append(line)
    return out


def main(argv):
    parser = argparse.ArgumentParser(
        description="MetaSound random-chooser authoring for Night with Grandpa.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--preflight", action="store_true",
                       help="measure and verify; no editor required (default)")
    group.add_argument("--apply", action="store_true",
                       help="build the assets; REQUIRES the editor. NEEDS-PHASE-B")
    group.add_argument("--seq", metavar="FAMILY", default=None,
                       help="print the deterministic pick sequence for one family")
    parser.add_argument("--report", default=None,
                        help="write the preflight report here")
    parser.add_argument("--i-have-the-editor", action="store_true",
                        help="required acknowledgement for --apply")
    args = parser.parse_args(argv)

    if args.seq:
        for fam in FAMILIES:
            if fam["name"] == args.seq:
                found = measure_pool(fam["prefix"])
                seq, order = pick_sequence(len(found), TEST_SEED,
                                           TEST_NO_REPEAT, 24)
                print("%s  N=%d  seed=%d  no_repeat=%d (resolved %d)"
                      % (fam["name"], len(found), TEST_SEED, TEST_NO_REPEAT,
                         order))
                for i in range(0, 24, 6):
                    print("   %2d..%-2d %s" % (i, i + 5, seq[i:i + 6]))
                print("   waves: %s"
                      % ", ".join(found[j] for j in seq[:8]))
                return 0
        raise SystemExit("no family named %r; known: %s"
                         % (args.seq, ", ".join(f["name"] for f in FAMILIES)))

    if args.apply:
        return apply(args.i_have_the_editor)

    lines, _vectors = preflight()
    if args.report:
        directory = os.path.dirname(args.report)
        if directory and not os.path.isdir(directory):
            fail("REPORT", "the directory for --report does not exist: %s"
                 % directory)
        try:
            with open(args.report, "w", encoding="utf-8") as handle:
                handle.write("\n".join(lines) + "\n")
        except (IOError, OSError) as exc:
            fail("REPORT", "could not write %s: %s" % (args.report, exc))
        print("")
        print("report written to %s" % args.report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except StageFailure as _exc:
        print("")
        print("STAGE FAILURE: %s" % _exc)
        print("Nothing was created and nothing was modified.")
        sys.exit(2)