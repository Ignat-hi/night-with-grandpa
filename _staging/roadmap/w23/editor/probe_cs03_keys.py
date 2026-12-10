# probe_cs03_keys.py -- the before/after event-key count for CS_03_Dawn, read-only.
#
# WHY THIS EXISTS
# ---------------
# The w23 head-turn bake adds ONE beat row to CS_03_Dawn and must prove the asset's
# event-key count moved 7 -> 8. The number has to come from the ASSET, not from the plan
# table in author_cutscenes.py and not from the committed CutsceneScripts JSON (which can
# be stale against the asset). The authoritative counter is the one the automation suite
# asserts against:
#
#   AGNCutsceneEndpoint::CountEventKeys  (GNCutsceneEndpoint.h:354-355, UFUNCTION BlueprintPure)
#   -> exposed to Python as unreal.GNCutsceneEndpoint.count_event_keys(asset)
#
# It flattens every UMovieSceneEventTriggerSection's EventChannel values
# (GNCutsceneEndpoint.cpp:113-131), so the mirror below -- the same channel enumeration
# bake_cutscene_scripts.py uses -- must agree with it, and BOTH numbers are printed. If the
# direct call is unavailable on this build the probe says so and the run is UNVERIFIED
# rather than silently substituting the mirror.
#
# READ-ONLY: loads the asset, reads it, writes one JSON under
# _staging/roadmap/w23/editor/. No save, no level load, no other asset touched.
#
# ENV
# ---
#   W23_PROBE_TAG   "before" (default) or "after" -- names the JSON and the verdict line.
#
# OUTPUT
# ------
#   probe_cs03_keys_<tag>.json
#   W23 CS03_KEYS tag=<tag> count_event_keys=<n> keys=<n> agree=<0|1> route=<route>
#   [w23] PROBE DONE

import json
import os
import sys
import traceback

import unreal

HERE = r"E:\GNight\_staging\roadmap\w23\editor"
ASSET_DIR = "/Game/GrandpaNight/Cutscenes"
NAME = "CS_03_Dawn"
PAYLOAD_KEYS = ("Action", "LineId", "CueId", "Flag", "Value", "IntArg")

TAG = os.environ.get("W23_PROBE_TAG") or "before"
R = {"stage": "probe_cs03_keys", "tag": TAG, "asset": "%s/%s" % (ASSET_DIR, NAME)}


def out(msg):
    unreal.log("[w23] " + str(msg))
    print("[w23] " + str(msg))


def done():
    # The runner's preflight requires the marker LITERAL to be in this file, so it is not
    # built from a prefix -- a marker assembled at runtime would be invisible to that check.
    unreal.log("[w23] PROBE END")
    print("[w23] PROBE END")


def rate_of(fr):
    try:
        return int(fr.numerator), int(fr.denominator)
    except Exception:
        return int(fr.get_editor_property("numerator")), int(fr.get_editor_property("denominator"))


def key_frame(key, unit):
    """Frame number in an explicit unit -- never the default, which is DISPLAY_RATE."""
    try:
        t = key.get_time(unit)
    except Exception:
        t = key.get_time(time_unit=unit)
    try:
        return int(t.frame_number.value)
    except Exception:
        pass
    try:
        return int(t.frame_number)
    except Exception:
        return int(t)


def event_channels(sequence):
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
                continue
            for channel in section.get_channels_by_type(channel_cls):
                found.append(channel)
    return found


def run():
    seq = unreal.load_asset(R["asset"])
    if seq is None:
        raise RuntimeError("could not load %s" % R["asset"])

    # -- the suite's instrument, called directly ------------------------------------------
    direct = None
    route = "unbound"
    cls = getattr(unreal, "GNCutsceneEndpoint", None)
    if cls is None:
        route = "class-missing"
    elif not hasattr(cls, "count_event_keys"):
        route = "function-missing"
    else:
        try:
            direct = int(cls.count_event_keys(seq))
            route = "unreal.GNCutsceneEndpoint.count_event_keys"
        except Exception as exc:
            route = "call-failed: %s" % exc
    R["count_event_keys_direct"] = direct
    R["count_route"] = route

    # -- the mirror, over the same flattened section/channel space ------------------------
    tick_n, tick_d = rate_of(seq.get_tick_resolution())
    disp_n, disp_d = rate_of(seq.get_display_rate())
    tick_fps = float(tick_n) / float(tick_d)
    disp_fps = float(disp_n) / float(disp_d)
    R["tick_resolution"] = [tick_n, tick_d]
    R["display_rate"] = [disp_n, disp_d]

    unit_tick = getattr(unreal.MovieSceneTimeUnit, "TICK_RESOLUTION", None)
    unit_disp = getattr(unreal.MovieSceneTimeUnit, "DISPLAY_RATE", None)
    if unit_tick is None or unit_disp is None:
        raise RuntimeError("MovieSceneTimeUnit is missing TICK_RESOLUTION or DISPLAY_RATE")
    channels = event_channels(seq)
    rows = []
    for channel in channels:
        for key in (channel.get_keys() or []):
            value = key.get_value()
            payload = value.get_editor_property("payload_variables") or {}
            row = {}
            for pk in PAYLOAD_KEYS:
                row[pk] = ""
            for k, v in payload.items():
                try:
                    text = str(v.get_editor_property("value"))
                except Exception:
                    text = str(v)
                if str(k) in row:
                    row[str(k)] = text
            frame_tick = key_frame(key, unit_tick)
            row["frame_tick"] = frame_tick
            row["frame_display"] = key_frame(key, unit_disp)
            row["seconds"] = round(float(frame_tick) / tick_fps, 6)
            rows.append(row)

    rows.sort(key=lambda r: r["frame_tick"])
    for i, row in enumerate(rows):
        row["index"] = i

    mirror = len(rows)
    R["count_mirror"] = mirror
    R["agree"] = (direct is not None and direct == mirror)
    R["events"] = rows
    R["channels"] = len(channels)

    # "W23 " (uppercase) on purpose: it is the runner's stage-verdict convention and the
    # exact text its pass pattern pins -- a lowercase tag here would print a correct number
    # the runner cannot see.
    out("W23 CS03_KEYS tag=%s count_event_keys=%s keys=%s agree=%d route=%s channels=%d"
        % (TAG, "None" if direct is None else direct, mirror, 1 if R["agree"] else 0,
           route, len(channels)))
    for row in rows:
        payload = {k: row[k] for k in PAYLOAD_KEYS if row[k]}
        out("CS03_KEY f%-4d t=%7.3fs %s"
            % (row["frame_display"], row["seconds"], json.dumps(payload, ensure_ascii=True)))

    path = os.path.join(HERE, "probe_cs03_keys_%s.json" % TAG)
    with open(path, "w") as fh:
        json.dump(R, fh, indent=2, sort_keys=True)
    out("wrote %s" % path)
    done()


try:
    run()
except Exception:
    unreal.log_error("[w23] PROBE FAILED\n" + traceback.format_exc())
    print("[w23] PROBE FAILED")
    try:
        with open(os.path.join(HERE, "probe_cs03_keys_%s.json" % TAG), "w") as fh:
            json.dump({"stage": "probe_cs03_keys", "tag": TAG, "failed": True}, fh, indent=2)
    except Exception:
        pass
    done()
