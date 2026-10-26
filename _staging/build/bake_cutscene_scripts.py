# bake_cutscene_scripts.py -- put the cutscene SCRIPT into a form a cook cannot eat.
#
# THE DEFECT THIS EXISTS FOR, MEASURED 2026-10-26
# ------------------------------------------------
# The three sequences carry their script in the Event track's per-key payload:
# FMovieSceneEvent::PayloadVariables, which lives inside `#if WITH_EDITORONLY_DATA`
# (MovieSceneTracks/Public/Channels/MovieSceneEvent.h:80-84, read from
# C:\Users\Ignat\UE5.8 this session). A cook strips that block. So a PACKAGED build
# keeps every event time and loses every string, and the endpoint says so:
#
#   _staging/w45_devpost.log:1868
#   [GNLog] cutscene endpoint REFUSED reason=payloads-editor-only-data cutscene='CS_01_Gate' event_keys=7 engine_bound=0
#
# The player-visible consequence: the packaged beta played NO intro voice line and drew
# NO subtitle, while the editor mirrored six events per cutscene.
#
# WHAT THIS SCRIPT DOES, AND WHAT IT DOES NOT
# -------------------------------------------
# It does NOT re-author the sequences. They are the source of truth and they are not
# touched: this reads them back through the editor's own Sequencer API and writes one
# JSON table per cutscene to <ProjectDir>/CutsceneScripts/, which Config/DefaultGame.ini
# stages as UFS so it travels INSIDE the pak. AGNCutsceneEndpoint::LoadScriptTable reads
# it only when the sequence has no engine-bound events, so the editor route is unchanged
# and the two can never both dispatch the same key.
#
# Every key is READ BACK out of the written file and compared against what came out of
# the sequence, so "the file was written" is a comparison, not a hope.

import json
import os
import sys
import traceback

import unreal

OUT_DIR_NAME = "CutsceneScripts"
CUTSCENES = ("CS_01_Gate", "CS_02_Factory", "CS_03_Dawn")
ASSET_DIR = "/Game/GrandpaNight/Cutscenes"
PAYLOAD_KEYS = ("Action", "LineId", "CueId", "Flag", "Value", "IntArg")

_lines = []


def say(msg):
    _lines.append(str(msg))
    unreal.log("[bake] " + str(msg))


def warn(msg):
    _lines.append("WARN " + str(msg))
    unreal.log_warning("[bake] " + str(msg))


def fail(msg):
    _lines.append("FAIL " + str(msg))
    unreal.log_error("[bake] " + str(msg))


def rate_of(frame_rate):
    """(numerator, denominator) of an unreal.FrameRate, read two ways."""
    try:
        return int(frame_rate.numerator), int(frame_rate.denominator)
    except Exception:
        pass
    n = frame_rate.get_editor_property("numerator")
    d = frame_rate.get_editor_property("denominator")
    return int(n), int(d)


def key_frame(key, unit, tag):
    """The key's frame number in `unit`, read back through whichever shape this build returns.

    GetTime() returns FFrameTime (MovieSceneScriptingEvent.h:27) whose default TimeUnit is
    DISPLAY_RATE - so asking for a frame without naming the unit silently answers in a
    different unit than the C++ mirror uses. The unit is therefore always passed, and which
    route worked is printed rather than assumed.
    """
    try:
        t = key.get_time(unit)
        route = tag + ":get_time(unit)"
    except Exception:
        t = key.get_time(time_unit=unit)
        route = tag + ":get_time(time_unit=)"
    try:
        return int(t.frame_number.value), route
    except Exception:
        pass
    try:
        return int(t.frame_number), route
    except Exception:
        pass
    return int(t), route + ":int(t)"


def event_channel_of(sequence):
    """The single event channel, found through the engine's own lists (never a name guess)."""
    tracks = sequence.get_tracks()
    event_track_cls = getattr(unreal, "MovieSceneEventTrack", None)
    trigger_cls = getattr(unreal, "MovieSceneEventTriggerSection", None)
    channel_cls = getattr(unreal, "MovieSceneScriptingEventChannel", None)
    if channel_cls is None:
        raise RuntimeError("unreal.MovieSceneScriptingEventChannel is missing on this build")

    found = []
    for track in tracks:
        if event_track_cls is not None and not isinstance(track, event_track_cls):
            continue
        for section in track.get_sections():
            if trigger_cls is not None and not isinstance(section, trigger_cls):
                # A non-trigger section on an event track never dispatches, and the C++
                # GatherTriggerSections skips it too, so skipping it here keeps the index
                # space identical to the runtime's.
                say("    skipping a non-trigger event section of %s"
                    % type(section).__name__)
                continue
            channels = section.get_channels_by_type(channel_cls)
            for channel in channels:
                found.append(channel)

    return found, (trigger_cls is not None)


def read_sequence(name):
    path = "%s/%s" % (ASSET_DIR, name)
    sequence = unreal.load_asset(path)
    if sequence is None:
        raise RuntimeError("could not load %s" % path)

    tick_n, tick_d = rate_of(sequence.get_tick_resolution())
    disp_n, disp_d = rate_of(sequence.get_display_rate())
    tick_fps = float(tick_n) / float(tick_d)
    disp_fps = float(disp_n) / float(disp_d)
    say("  %s: tick %d/%d (%.3f fps), display %d/%d (%.3f fps)"
        % (name, tick_n, tick_d, tick_fps, disp_n, disp_d, disp_fps))

    unit_tick = getattr(unreal.MovieSceneTimeUnit, "TICK_RESOLUTION", None)
    unit_disp = getattr(unreal.MovieSceneTimeUnit, "DISPLAY_RATE", None)
    if unit_tick is None:
        raise RuntimeError("unreal.MovieSceneTimeUnit.TICK_RESOLUTION is missing on this build")

    channels, filtered = event_channel_of(sequence)
    if not channels:
        raise RuntimeError("no event channel found on %s" % path)
    if len(channels) > 1:
        # More than one channel means the flattened index space the C++ builds (section
        # order, then key order) is still well defined, but the ordering has to be the
        # same. Say it out loud instead of quietly producing a table that disagrees.
        warn("%s has %d event channels; indices follow (track, section, channel) order"
             % (name, len(channels)))
    say("    trigger sections filtered: %s" % filtered)

    events = []
    index = 0
    for channel in channels:
        keys = channel.get_keys() or []
        for key in keys:
            frame_tick, route = key_frame(key, unit_tick, "tick")
            frame_disp, _route2 = key_frame(key, unit_disp, "display")
            seconds_tick = float(frame_tick) / tick_fps
            seconds_disp = float(frame_disp) / disp_fps
            if abs(seconds_tick - seconds_disp) > 1.0e-4:
                raise RuntimeError(
                    "%s key %d: tick route says %.6fs but display route says %.6fs "
                    "(frames %d/%d, rates %d/%d and %d/%d) -- one of the two conversions "
                    "is wrong and the runtime mirror compares seconds"
                    % (name, index, seconds_tick, seconds_disp, frame_tick, frame_disp,
                       tick_n, tick_d, disp_n, disp_d))

            value = key.get_value()
            payload_vars = value.get_editor_property("payload_variables") or {}
            row = {"index": index, "frame": int(frame_tick),
                   "time_seconds": round(seconds_tick, 6)}
            for pk in PAYLOAD_KEYS:
                row[pk] = ""
            for k, v in payload_vars.items():
                key_name = str(k)
                try:
                    text = str(v.get_editor_property("value"))
                except Exception:
                    text = str(v)
                if key_name in row:
                    row[key_name] = text
                else:
                    warn("%s key %d carries an unknown payload key '%s' -- ignored by the "
                         "runtime, which reads the six known names only"
                         % (name, index, key_name))
            events.append(row)
            say("    f%-5d t=%7.3fs %s route=%s  %s"
                % (row["frame"], row["time_seconds"],
                   "".join([""]), route,
                   {k: row[k] for k in PAYLOAD_KEYS if row[k]}))
            index += 1

    return {
        "cutscene": name,
        "source_asset": path,
        "generated_by": "_staging/build/bake_cutscene_scripts.py",
        "tick_resolution": {"numerator": tick_n, "denominator": tick_d},
        "display_rate": {"numerator": disp_n, "denominator": disp_d},
        "event_keys": len(events),
        "events": events,
    }


def main():
    out_dir = os.path.join(unreal.Paths.project_dir(), OUT_DIR_NAME)
    say("output directory: %s" % out_dir)
    try:
        os.makedirs(out_dir)
    except OSError:
        pass

    failures = 0
    for name in CUTSCENES:
        say("")
        say("== %s ==" % name)
        try:
            table = read_sequence(name)
        except Exception as exc:
            fail("%s: %s: %s" % (name, type(exc).__name__, exc))
            unreal.log_error(traceback.format_exc())
            failures += 1
            continue

        if table["event_keys"] == 0:
            fail("%s produced an EMPTY table -- a cutscene with no keys cannot speak, and a "
                 "written-but-empty file would hide that" % name)
            failures += 1
            continue

        target = os.path.join(out_dir, name + ".json")
        with open(target, "w") as handle:
            json.dump(table, handle, indent=2, sort_keys=True)
            handle.write("\n")

        # READ BACK. "It was written" is the weakest possible claim, and the runtime parse
        # is the part that cannot be exercised by reading the C++.
        with open(target, "r") as handle:
            back = json.load(handle)
        if back.get("events") != table["events"]:
            fail("%s: the file on disk does not read back as the events that were read out "
                 "of the sequence" % name)
            failures += 1
            continue

        actions = [e["Action"] for e in back["events"]]
        voice = [e["LineId"] for e in back["events"] if e["LineId"]]
        say("  WROTE %s (%d bytes) events=%d actions=%s voice_lines=%d"
            % (target, os.path.getsize(target), back["event_keys"], actions, len(voice)))
        if not voice:
            warn("%s has no LineId on any key -- it will play but say nothing" % name)

    say("")
    if failures:
        say("RESULT: FAIL %d cutscene(s)" % failures)
        return 1
    say("RESULT: PASS %d cutscene(s)" % len(CUTSCENES))
    return 0


try:
    _rc = main()
except Exception as exc:
    fail("unhandled: %s: %s" % (type(exc).__name__, exc))
    unreal.log_error(traceback.format_exc())
    _rc = 2

# -ExecutePythonScript does not surface a python exit code to the process, so the log
# carries the verdict. _staging/w45_bake_scripts.ps1 greps for exactly this line.
say("BAKE_EXIT=%d" % _rc)
