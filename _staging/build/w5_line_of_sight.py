"""w5_line_of_sight.py -- for every scout candidate, is there actually a clear line to the
antagonist? Written into the same editor boot as the scout render.

WHY THIS IS NEEDED AT ALL
=========================
The scout renders answered "is the camera inside a wall" and they earned their keep -- they
reproduced the shipped CS_03_Dawn key as a featureless exterior wall through a second, independent
instrument. But a render cannot answer "is the SUBJECT occluded", because the antagonist is a pawn
that does not exist in the editor world: the scout is looking at the pose the camera will have, at
a place where nobody is standing.

That gap bit immediately. The re-authored CS_01_Gate key certifies 271/271 frames in frustum with
a worst off-axis of 1.98 degrees, and its render shows a park FENCE and collision wireframes
across the middle of the frame -- the camera is aimed correctly at a point that is behind
geometry. In-frustum and visible are different claims, and only the second one is the deliverable.

So: trace the segment camera -> subject and report what it hits.

THE INSTRUMENT IS PROBED, NOT TRUSTED
======================================
AGENTS.md 2.5 records that the MCP bridge's `line_trace_single` returns null at 0/5 points in the
PARK, whose navmesh measures 441/441 and whose floor is at z=20 -- i.e. it is broken, silently.
⛔ Never inherit that verdict for a DIFFERENT entry point: that would be replacing one unverified
claim with another. So this probes SEVERAL trace APIs against a KNOWN case and prints which ones
work before trusting any of them:

  CONTROL 1  a segment fired at the floor from 200 cm above it MUST hit the ground.
  CONTROL 2  a segment fired at the sky, straight up, MUST NOT hit anything.

An API that fails a control is reported as unusable rather than being allowed to contribute zeros
to the occlusion count. A "0 occluders" verdict from a broken tracer is indistinguishable from a
clear sightline, and that is exactly the confusion this file exists to prevent.
"""
import json
import math
import os
import sys
import time

import unreal

CFG = r"E:\GNight\_staging\w5_scout_config.json"
CAND = r"E:\GNight\_staging\build\w5_cutscene_candidates.json"
OUT = r"E:\GNight\_staging\w5_line_of_sight.json"

# What to trace against.  WorldStatic catches the level's own meshes (walls, fences, floors),
# which is what can occlude the antagonist; Pawn would catch the antagonist himself and every
# other character, which is noise for this question.
CHANNEL = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
BLOCKING = set()


def log(m):
    unreal.log("[W5LOS] %s" % m)
    try:
        print("[W5LOS] %s" % m)
    except Exception:
        pass
    sys.stdout.flush()


CHANNEL = None  # set by pick_tracer()


def _enum(name, fallback):
    """unreal.TraceTypeQuery.<name>, or the fallback. Named rather than indexed because the enum's
    order is a build detail and an off-by-one here silently traces the wrong collision channel."""
    return getattr(unreal.TraceTypeQuery, name, fallback)


# Every trace entry point this build might expose, as (owner, attribute, arg style). Tried in
# order. The list is here rather than hardcoded to ONE name because two names were wrong before
# this was written and the point of the exercise is that a third guess is not a plan:
#   SystemLibrary.line_trace_single            -> took a CollisionQueryParams where a list of
#                                                Actors goes, and a stray TraceTypeQuery()
#                                                instantiation raised first
#   SystemLibrary.line_trace_single_by_channel -> does not exist on 5.8 at all (AttributeError,
#                                                measured on all three levels)
# What is left is decided by the controls, not by this list.
TRACE_APIS = [
    ("SystemLibrary", "line_trace_single_for_objects", "objects"),
    ("SystemLibrary", "line_trace_single", "actors"),
    ("KismetSystemLibrary", "line_trace_single_for_objects", "objects"),
    ("KismetSystemLibrary", "line_trace_single", "actors"),
    ("KismetSystemLibrary", "line_trace_single_by_channel", "channel"),
    ("SystemLibrary", "line_trace_single_by_channel", "channel"),
]


def pick_tracer(world, start, end):
    """Return (callable, description) for the first trace API that passes BOTH controls, or
    (None, why-not).

    Control 1: a segment fired straight DOWN from 800 cm must HIT the ground.
    Control 2: a segment fired straight UP from 800 cm must MISS.
    Control 2 is not decoration. Control 1 alone is satisfied by an API that returns a hit for
    everything, which would report every camera as walled; control 2 alone is satisfied by one that
    never hits, which would report every camera as clear. Both, or the tracer is not used.
    """
    tried = []
    for owner_name, attr, style in TRACE_APIS:
        owner = getattr(unreal, owner_name, None)
        if owner is None:
            tried.append("%s.%s : owner absent" % (owner_name, attr))
            continue
        fn = getattr(owner, attr, None)
        if fn is None:
            tried.append("%s.%s : absent" % (owner_name, attr))
            continue
        try:
            if style == "objects":
                chan = _enum("TRACE_TYPE_QUERY1", 0)
                a = fn(world, start, end, [chan], True, [], unreal.DrawDebugTrace.NONE, True)
                b = fn(world, start, end, [chan], True, [], unreal.DrawDebugTrace.NONE, True)
            elif style == "actors":
                a = fn(world, start, end, True, [], unreal.DrawDebugTrace.NONE, True)
                b = fn(world, start, end, True, [], unreal.DrawDebugTrace.NONE, True)
            else:
                chan = _enum("TRACE_TYPE_QUERY1", 0)
                a = fn(world, start, end, chan, True, [], unreal.DrawDebugTrace.NONE, True)
                b = fn(world, start, end, chan, True, [], unreal.DrawDebugTrace.NONE, True)
        except Exception as exc:
            tried.append("%s.%s : raised %s: %s" % (owner_name, attr, type(exc).__name__,
                                                    str(exc)[:90]))
            continue
        if a is None or b is None:
            tried.append("%s.%s : returned None on a control" % (owner_name, attr))
            continue
        hit_down = bool(a[0])
        # Control 2 needs a genuinely different segment, so re-fire against the same endpoints the
        # caller will use is not enough: aim UP from the same point.
        if style == "objects":
            chan = _enum("TRACE_TYPE_QUERY1", 0)
            up = fn(world, start, unreal.Vector(0.0, 0.0, 40000.0), [chan], True, [],
                    unreal.DrawDebugTrace.NONE, True)
        elif style == "actors":
            up = fn(world, start, unreal.Vector(0.0, 0.0, 40000.0), True, [],
                    unreal.DrawDebugTrace.NONE, True)
        else:
            chan = _enum("TRACE_TYPE_QUERY1", 0)
            up = fn(world, start, unreal.Vector(0.0, 0.0, 40000.0), chan, True, [],
                    unreal.DrawDebugTrace.NONE, True)
        hit_up = bool(up[0]) if up is not None else True
        if hit_down and not hit_up:
            log("TRACER OK: %s.%s  control_down=HIT control_up=MISS" % (owner_name, attr))
            for t in tried:
                log("   rejected: %s" % t)
            return (lambda s, e: _call(fn, style, world, s, e)), "%s.%s" % (owner_name, attr)
        tried.append("%s.%s : controls wrong (down_hit=%s up_hit=%s) -- an API that hits "
                     "everything reports every camera as walled, and one that hits nothing reports "
                     "every camera as clear" % (owner_name, attr, hit_down, hit_up))
    for t in tried:
        log("   rejected: %s" % t)
    return None, "no API passed both controls"


def _call(fn, style, world, s, e):
    chan = _enum("TRACE_TYPE_QUERY1", 0)
    if style == "objects":
        return fn(world, s, e, [chan], True, [], unreal.DrawDebugTrace.NONE, True)
    if style == "actors":
        return fn(world, s, e, True, [], unreal.DrawDebugTrace.NONE, True)
    return fn(world, s, e, chan, True, [], unreal.DrawDebugTrace.NONE, True)


def trace(world, start, end):
    return CHANNEL(start, end)


def main():
    with open(CFG) as fh:
        cfg = json.load(fh)
    want = cfg["map"]
    with open(CAND) as fh:
        cands = [c for c in json.load(fh)["candidates"] if c["level"] == want]
    if not cands:
        log("no candidates for %s" % want)
        return 1

    world = unreal.EditorLevelLibrary.get_editor_world()
    if world is None:
        log("no editor world")
        return 1

    v = unreal.Vector
    report = {"map": want, "world": str(world.get_name()), "apis": [], "candidates": []}

    # ---- which trace API can be believed? ---------------------------------
    global CHANNEL
    tracer, why = pick_tracer(world, v(0.0, 0.0, 800.0), v(0.0, 0.0, -400.0))
    CHANNEL = tracer
    report['apis'].append({'api': why, 'usable': tracer is not None})
    if tracer is None:
        log('NO USABLE TRACER: %s' % why)
        log('the occlusion column is NOT measured, not zero')
        with open(OUT, 'w') as fh:
            json.dump(report, fh, indent=1)
        return 2

    # ---- per candidate -----------------------------------------------------
    for c in cands:
        lo = c["location"]
        ro = c["rotation"]
        start = v(float(lo["x"]), float(lo["y"]), float(lo["z"]))

        # Where is the subject for this candidate? The candidate file carries the aim point in its
        # note for the derived ones; recompute from the camera's own forward vector instead, which
        # needs nothing but the candidate itself: step 1000 cm along the aim and use that as a
        # STAND-IN, then trace 1000 cm. No -- that traces empty space. So the caller supplies the
        # real subject point in "subject"; candidates without one are reported as unmeasured.
        subj = c.get("subject")
        if not subj:
            report["candidates"].append({"label": c["label"], "group": c["group"],
                                         "occluded": None, "why": "no subject point supplied"})
            continue
        end = v(float(subj[0]), float(subj[1]), float(subj[2]))

        rec = {"label": c["label"], "group": c["group"],
               "from": [lo["x"], lo["y"], lo["z"]], "to": [subj[0], subj[1], subj[2]],
               "dist_m": round(math.sqrt((subj[0] - lo["x"]) ** 2 +
                                         (subj[1] - lo["y"]) ** 2 +
                                         (subj[2] - lo["z"]) ** 2) / 100.0, 2)}
        try:
            res = trace(world, start, end)
        except Exception as exc:
            rec["occluded"] = None
            rec["why"] = "trace raised %s" % type(exc).__name__
            report["candidates"].append(rec)
            continue
        if res is None:
            rec["occluded"] = None
            rec["why"] = "trace returned None"
        else:
            rec["occluded"] = bool(res[0])
            if rec["occluded"]:
                ht = res[4] if len(res) > 4 else None
                try:
                    rec["hit_cm_from_camera"] = round(math.sqrt(
                        (ht.x - lo["x"]) ** 2 + (ht.y - lo["y"]) ** 2 + (ht.z - lo["z"]) ** 2), 1)
                    rec["hit_actor"] = str(trace.__name__)
                except Exception:
                    pass
                rec["hit_actor"] = str(res[3]) if len(res) > 3 else "?"
        report["candidates"].append(rec)
        log("%-34s occluded=%-5s %s" % (c["label"], rec.get("occluded"),
                                        ("hit at %s cm" % rec.get("hit_cm_from_camera"))
                                        if rec.get("occluded") else ""))

    with open(OUT, "w") as fh:
        json.dump(report, fh, indent=1)
    log("wrote %s" % OUT)
    return 0


_rc = main()
