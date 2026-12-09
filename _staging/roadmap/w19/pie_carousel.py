# -*- coding: utf-8 -*-
"""
w19_pie_carousel.py -- w19-pack-pie lane: the POSITIVE carousel-anchor proof.

WHY THIS EXISTS
---------------
The w20 carousel audio is POSITIONAL.  Its cue resolves a world anchor through
UGameplayStatics::GetAllActorsWithTag(World, "GNAudioCarousel", ...)
(Source/GrandpaNight/GNAudioPlayMap.cpp:504-528, ResolveCarouselAnchor); with no
tagged actor it REFUSES BY NAME instead of falling back to 2D
(GNAudioPlayMap.cpp:624-632).  The w18/E2 night measured the refusal live:

    [GNLog] Warning: [GNLog] BEAT CarouselTurnsByItself carousel cue
    'Carousel_Running' refused reason=no-anchor - no actor in
    'UEDPIE_0_L_ParkNight' carries the tag GNAudioCarousel

(w18_e2_frames_20261208-235159Z.log.copy:3867; the shipped string uses an
em-dash, the receipt's quote shows a hyphen.)

The w18/E9 lane then added the tag to StaticMeshActor_9 / SM_Carousel
(_staging/roadmap/w18/w18_e9_carousel_tag.json: carousel_count 1, tag present).
Its own receipt names the remaining gap verbatim: "Not yet re-observed: an
actual PIE night playing Carousel_Running with the anchor tag added"
(w18_wave_receipt.md).  docs/ROADMAP.md section 6.4 lists the same row.

THIS SCRIPT IS THAT RE-OBSERVATION.  It never edits the map and never invents a
mechanism: it boots the park, starts one real PIE night, dismisses the front end
with gn.night.autoplay (the same affordance w10a/w18 used), and waits for the
SHIPPING trigger -- the GameMode fires CarouselTurnsByItself once when the pawn
is within CloseProximityDistance (1200 cm) of the world origin
(GrandpaNightGameMode.cpp:3545-3561 ShouldFireCarouselCue, :3654-3663 the
latch).  The operative park start is (0,-1000,103.1) (w10a_common.py:113),
i.e. 1000 cm from the origin, so the trigger fires without any movement.

If the natural trigger emits no BEAT line within NATURAL_WAIT_S the script fires
the beat explicitly with `gn.beat CarouselTurnsByItself` (GNAudioPlayMap.cpp
:823-856, an FAutoConsoleCommand that calls FireBeat by name).  That fallback
exercises the same FireBeat + ResolveCarouselAnchor path; it only skips the
GameMode proximity latch, and the sidecar records which route produced the
evidence.

EXACT STRINGS THIS SCRIPT LOOKS FOR (each read from source this session; the
whole point of the lane is to quote, not invent):

  positive BEAT line  [GNLog] BEAT name=CarouselTurnsByItself gdd=... ... sfx=
                      Carousel_Running@<gain>dB@(<x>,<y>,<z>) ... played=1
                      (format string GNAudioPlayMap.cpp:689-692; the sfx token
                      is built at :617-620, `:FAIL` appended only when
                      PlayCarouselCue returned false)
  negative (no tag)   [GNLog] BEAT CarouselTurnsByItself carousel cue
                      'Carousel_Running' refused reason=no-anchor -- no actor in
                      '<map>' carries the tag GNAudioCarousel
                      (GNAudioPlayMap.cpp:629-631)
  negative (level)    [GNLog] carousel anchor is ambiguous: %d actors carry the
                      tag GNAudioCarousel; using '%s'
                      (GNAudioPlayMap.cpp:521-523)
  negative (assets)   [GNLog] carousel cue REFUSED clip='Carousel_Running'
                      reason=unknown-id ...   (:1726-1728)
                      [GNLog] carousel cue REFUSED clip='Carousel_Running'
                      reason=not-in-generated-lane ...   (:1733-1735)
                      (GNAudioDirector.cpp; those two make PlayCarouselCue
                      return false, which the BEAT line would show as `:FAIL`)

INDEPENDENT CENSUS.  Besides the log, the script counts the tag holders twice on
the Python side: once by scanning every actor with AActor::ActorHasTag (proven
Python call: w22_sweep_probe.py:533 `a.actor_has_tag(RIM_TAG)`), and once with
UGameplayStatics::get_all_actors_with_tag itself (same BlueprintCallable shape
as get_all_actors_of_class, which w18_e3_hood.py:487 calls with the world as the
first argument).  If those two disagree the script says so instead of picking
the convenient one.  The census runs in the EDITOR world before PIE and again in
the PIE world after the night starts (the C++ resolves in the PIE world).

VERDICT RULES (declared before the run, so the run cannot invent its own bar):
  PASS         identity passed, PIE census == 1 actor, at least one BEAT line
               whose sfx token begins `Carousel_Running@` and contains `@(`,
               that token does NOT end `:FAIL`, the line says played=1, and
               zero no-anchor / ambiguous / clip-refused lines were seen.
  FAIL         a no-anchor refusal, an ambiguous-anchor warning, or a
               clip-refused line was seen -- the shipping path refused the cue.
  UNVERIFIED   no BEAT line at all (the trigger was never observed), or the
               anchor resolved but the cue failed (`:FAIL` / played=0), or the
               map identity failed in a way that leaves the run untrustworthy.
A PASS is a claim about the LOG AND THE CENSUS, not a claim that audio was
heard -- no human listen is attached to this run.

OUTPUT.  Sidecar JSON pie_carousel_result.json beside this file; one
`PIE_CAROUSEL VERDICT:` line; `PIE_CAROUSEL EVIDENCE:` lines quoting every
observed line verbatim; `PIE_CAROUSEL DONE` last.

TWO MARKER CONTRACTS, ONE RUN.  This lane's brief names `PIE_CAROUSEL VERDICT:`
/ `PIE_CAROUSEL DONE`.  The w19 runner's stage table (w19_run.ps1:121-131,
owned by the parallel lane, read and NOT edited) polls `W19 PIE_CAROUSEL DONE`
and passes on `W19 PIE_CAROUSEL VERDICT:\\s*PASS`, and it refuses to launch if
that marker literal is absent from this file's source.  So every exit path
emits BOTH lines: the W19-prefixed one first (machine contract), then the
lane-brief one verbatim.

RUN SHAPE (the w19 runner lane owns the launcher; this file assumes its own
conventions from w18_run.ps1): the editor is started with -abslog and one of
W19_ABSLOG / W18_ABSLOG / W10A_ABSLOG exported, then `-ExecCmds="py <this
file>"`.  The pump keeps the editor alive; the launcher kills it after
PIE_CAROUSEL DONE.  No editor, no build and no UBT is started from here.
"""

import os
import re
import sys
import time

# The two library directories are derived from THIS file's own path, so the
# imports resolve wherever the file is launched from.  os.path.abspath(__file__)
# is the file's location, not the cwd: the editor's cwd is not guaranteed.
W19_DIR = os.path.dirname(os.path.abspath(__file__))
W10A_DIR = os.path.join(os.path.dirname(W19_DIR), "w10a")
for _p in (W19_DIR, W10A_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# level_probe.py captures `_ENTRY = not C.NO_AUTORUN` at import and starts its
# own pump when True (level_probe.py:46-47, :233-237).  Here it is a LIBRARY,
# so the flag must be set BEFORE the import or importing it would run the whole
# four-level probe and start a second pump.
C.NO_AUTORUN = True

import level_probe as LP                                        # noqa: E402

OUT_JSON = os.path.join(W19_DIR, "pie_carousel_result.json")
TAG = "GNAudioCarousel"
BEAT_NAME = "CarouselTurnsByItself"
CLIP = "Carousel_Running"

# The GameMode's latch fires this beat once per night; give the trigger a real
# window before the explicit fallback.  The pawn starts 1000 cm from the origin
# against a 1200 cm radius, so in a healthy night this is seconds, not tens of
# seconds -- the window is generous only so a slow PIE boot is not read as a
# refusal.
NATURAL_WAIT_S = 60.0
FALLBACK_WAIT_S = 25.0
PIE_CLEANUP_WAIT_S = 180.0

# ---- exact-line matchers (strings above; nothing here is a guess) -----------
RE_BEAT_FINAL = re.compile(
    r"\[GNLog\] BEAT name=" + re.escape(BEAT_NAME) + r"\b")
RE_REFUSAL = re.compile(
    r"carousel cue '" + re.escape(CLIP) + r"' refused reason=no-anchor")
RE_AMBIGUOUS = re.compile(r"carousel anchor is ambiguous")
RE_CLIP_REFUSED = re.compile(
    r"carousel cue REFUSED clip='" + re.escape(CLIP) + r"'")
RE_PLAYED = re.compile(r"\bplayed=(\d)\b")


def say(msg=""):
    C.log("W19 PIE-CAROUSEL | " + str(msg))


def prefer_env_log():
    """Follow the launcher's -abslog even if w10a_common resolved a default.

    w10a_common only knows W10A_ABSLOG (and the command line).  The w19 wrapper
    may export W19_ABSLOG or W18_ABSLOG, so re-point the LogTail at whichever
    env names a real file.  Nothing is re-pointed silently: the switch and the
    source are logged.
    """
    for name in ("W19_ABSLOG", "W18_ABSLOG", "W10A_ABSLOG"):
        v = os.environ.get(name)
        if v and os.path.exists(v) and os.path.abspath(v) != os.path.abspath(C.LOG.path):
            C.LOG = type(C.LOG)(v)
            say("live log from %s: %s (was %s)" % (name, v, C.LOG_SOURCE))
            return name
    say("live log source: %s (%s)" % (C.LOG.path, C.LOG_SOURCE))
    return None


def census(world, label):
    """Tag holders in `world`, by two independent Python routes."""
    out = {"label": label, "world": None, "actor_total": None,
           "manual_count": None, "manual_names": [], "get_all_count": None,
           "get_all_names": None, "agree": None}
    if world is None:
        out["error"] = "world is None"
        return out
    out["world"] = C.attempt("world_name", lambda: world.get_name())
    actors = C.attempt("all_actors",
                       lambda: unreal.GameplayStatics.get_all_actors_of_class(
                           world, unreal.Actor), [])
    actors = actors or []
    out["actor_total"] = len(actors)
    for a in actors:
        hit = C.attempt("actor_has_tag",
                        lambda a=a: bool(a.actor_has_tag(TAG)), False)
        if hit:
            out["manual_names"].append(
                C.attempt("tag_holder_name", lambda a=a: a.get_name()) or "?")
    out["manual_count"] = len(out["manual_names"])
    got = C.attempt(
        "get_all_actors_with_tag",
        lambda: unreal.GameplayStatics.get_all_actors_with_tag(
            world, unreal.Name(TAG)))
    if got is None:
        out["get_all_note"] = ("get_all_actors_with_tag raised or is absent "
                               "in this build; the manual scan is the census "
                               "(the exception is in the EXC line above)")
    else:
        out["get_all_count"] = len(got)
        out["get_all_names"] = [
            C.attempt("get_all_name", lambda a=a: a.get_name()) or "?"
            for a in got]
        out["agree"] = (out["get_all_count"] == out["manual_count"])
    say("census[%s] world=%s actors=%s manual=%s get_all=%s names=%s"
        % (label, out["world"], out["actor_total"], out["manual_count"],
           out["get_all_count"], out["manual_names"]))
    return out


def player_loc(world):
    """The PIE pawn's world location, or None -- a missing pawn is recorded."""
    p = C.attempt("player_pawn",
                  lambda: unreal.GameplayStatics.get_player_pawn(world, 0), None)
    if p is None:
        return None
    loc = C.attempt("player_loc", lambda: p.get_actor_location(), None)
    if loc is None:
        return None
    return [round(float(loc.x), 1), round(float(loc.y), 1), round(float(loc.z), 1)]


def sfx_token(line):
    """The `sfx=` field of a final BEAT line, or '' if the fields moved.

    The line format is fixed by GNAudioPlayMap.cpp:689-692:
        [GNLog] BEAT name=%s gdd=%s music=%s stinger=%s sfx=%s voice=%s played=%d
    so the token is everything between ' sfx=' and ' voice='.
    """
    i = line.find(" sfx=")
    j = line.find(" voice=", i + 1)
    if i < 0 or j < 0:
        return ""
    return line[i + 5:j]


def classify(lines):
    """Turn the observed lines into the evidence dict the verdict reads."""
    ev = {"beat_final": [], "beat_other": [], "refusals": [],
          "ambiguous": [], "clip_refused": [], "anchor_resolved": [],
          "cue_ok": []}
    for ln in lines:
        if RE_REFUSAL.search(ln):
            ev["refusals"].append(ln)
            continue
        if RE_AMBIGUOUS.search(ln):
            ev["ambiguous"].append(ln)
            continue
        if RE_CLIP_REFUSED.search(ln):
            ev["clip_refused"].append(ln)
            continue
        if RE_BEAT_FINAL.search(ln):
            ev["beat_final"].append(ln)
            tok = sfx_token(ln)
            if tok.startswith(CLIP + "@") and "@(" in tok:
                ev["anchor_resolved"].append(ln)
                if not tok.endswith(":FAIL"):
                    ev["cue_ok"].append(ln)
        elif ("BEAT " + BEAT_NAME) in ln:
            # e.g. the no-anchor warning's prefix, kept separately so a reader
            # sees it even if the refusal regex missed a punctuation change.
            ev["beat_other"].append(ln)
    return ev


def run():
    C.setup_stdout()
    C.ensure_dirs()
    prefer_env_log()
    R = {"started": C.iso(), "tag": TAG, "beat": BEAT_NAME, "clip": CLIP,
         "natural_wait_s": NATURAL_WAIT_S, "fallback_wait_s": FALLBACK_WAIT_S,
         "evidence": None, "verdict": None}
    say("=== park night, positive carousel anchor ===")

    ident = yield from LP.check_identity("L_ParkNight", do_load=True)
    R["identity"] = ident
    R["editor_census"] = census(C.ew(), "editor")
    if not ident.get("pass"):
        R["error"] = "park identity failed; the run says nothing about the park"
        R["verdict"] = "UNVERIFIED"
        C.write_json(OUT_JSON, R)
        say(R["error"])
        C.log("W19 PIE_CAROUSEL VERDICT: UNVERIFIED reason=map-identity")
        C.log("PIE_CAROUSEL VERDICT: UNVERIFIED reason=map-identity")
        C.log("W19 PIE_CAROUSEL DONE")
        C.log("PIE_CAROUSEL DONE")
        return R

    R["pie_route"] = yield from C.start_pie()
    yield from C.wait_game_world(300.0)
    yield from C.wait(3.0)
    world = C.gw()
    if world is None:
        R["error"] = "no PIE game world after start"
        R["verdict"] = "UNVERIFIED"
        C.write_json(OUT_JSON, R)
        C.log("W19 PIE_CAROUSEL VERDICT: UNVERIFIED reason=no-game-world")
        C.log("PIE_CAROUSEL VERDICT: UNVERIFIED reason=no-game-world")
        C.log("W19 PIE_CAROUSEL DONE")
        C.log("PIE_CAROUSEL DONE")
        return R
    R["pie_world"] = C.attempt("pie_world_name", lambda: world.get_name())
    say("PIE world=%s" % R["pie_world"])

    # The mark must sit BEFORE the front end closes, so a line from an earlier
    # run in the same log can never be read as this run's evidence.
    mark = C.LOG.mark()
    R["log_mark"] = mark
    cmd = C.attempt("autoplay",
                    lambda: unreal.SystemLibrary.execute_console_command(
                        world, "gn.night.autoplay"))
    R["autoplay_cmd"] = str(cmd)[:120]
    say("issued gn.night.autoplay -> %r" % (cmd,))

    # ---- poll for the shipping trigger -------------------------------------
    patterns = {"beat": RE_BEAT_FINAL, "refusal": RE_REFUSAL,
                "ambiguous": RE_AMBIGUOUS, "clip_refused": RE_CLIP_REFUSED}
    t0 = time.time()
    got = {"lines": {k: [] for k in patterns},
           "counts": {k: 0 for k in patterns}}
    route = "natural"
    while time.time() - t0 < NATURAL_WAIT_S:
        got = C.LOG.grep(mark, patterns)
        if got["counts"]["beat"] or got["counts"]["refusal"]:
            break
        yield from C.wait(1.0)
    R["natural_wait_elapsed_s"] = round(time.time() - t0, 2)

    if not got["counts"]["beat"] and not got["counts"]["refusal"]:
        # The GameMode latch did not produce a line.  Fire the same FireBeat
        # path by name (GNAudioPlayMap.cpp:823-856) and keep watching; the
        # sidecar records that the proximity route was not what produced the
        # evidence.
        route = "explicit-gn.beat"
        mark2 = C.LOG.mark()
        cmd2 = C.attempt("gn_beat",
                         lambda: unreal.SystemLibrary.execute_console_command(
                             world, "gn.beat " + BEAT_NAME))
        R["gn_beat_cmd"] = str(cmd2)[:120]
        say("no BEAT line in %.0fs -- explicit `gn.beat %s` -> %r"
            % (NATURAL_WAIT_S, BEAT_NAME, cmd2))
        t1 = time.time()
        while time.time() - t1 < FALLBACK_WAIT_S:
            got2 = C.LOG.grep(mark2, patterns)
            for k in patterns:
                got["lines"][k] = got["lines"][k] + got2["lines"][k]
                got["counts"][k] = got["counts"][k] + got2["counts"][k]
            if got["counts"]["beat"] or got["counts"]["refusal"]:
                break
            yield from C.wait(1.0)
        R["fallback_wait_elapsed_s"] = round(time.time() - t1, 2)
    R["evidence_route"] = route

    # ---- PIE-world census, after the night is live -------------------------
    R["pie_census"] = census(world, "pie")

    all_lines = []
    for k in ("beat", "refusal", "ambiguous", "clip_refused"):
        all_lines.extend(got["lines"][k])
    # grep() only stores `cap` lines; if a count exceeded the stored list the
    # verdict below reads the counts too, so a capped list is never a total.
    ev = classify(all_lines)
    # Counts live in their OWN key: `ev` is a dict of line LISTS (classify()),
    # and jamming a dict into it is a type error a reader would trip over even
    # though Python accepts it at runtime (Pyright reportArgumentType).
    R["evidence"] = ev
    R["evidence_counts"] = {k: int(n) for k, n in got["counts"].items()}

    # ---- render provenance -----------------------------------------------
    # No frame is captured by this stage, but every judged capture in the pack
    # carries where it came from.  Record the same fields the capture stages do:
    # map, camera source (none here), player position, and the RHI arm read from
    # the editor's own command line (w19_run.ps1:327 adds -nullrhi only when the
    # stage does not ask for RHI).
    cmdline = C.attempt("cmdline",
                        lambda: str(unreal.SystemLibrary.get_command_line()), None)
    R["provenance"] = {
        "map": R.get("pie_world"),
        "map_short": C.short_map(R.get("pie_world")),
        "camera_source": "none -- this stage captures no frame",
        "player_loc": player_loc(world),
        "rhi": ("UNVERIFIED (command line unreadable)" if cmdline is None
                else ("nullrhi" if "-nullrhi" in cmdline.lower() else "rhi")),
        "recorded": C.iso(),
    }
    say("provenance map=%s rhi=%s" % (R["provenance"]["map_short"],
                                      R["provenance"]["rhi"]))

    # ---- verdict -----------------------------------------------------------
    census_one = (R["pie_census"].get("manual_count") == 1
                  and R["pie_census"].get("get_all_count") in (1, None))
    cue_ok = bool(ev["cue_ok"])
    played_ok = False
    if ev["cue_ok"]:
        m = RE_PLAYED.search(ev["cue_ok"][0])
        played_ok = bool(m and m.group(1) == "1")
    if ev["refusals"] or ev["ambiguous"] or ev["clip_refused"]:
        verdict = "FAIL"
        why = ("no-anchor refusal" if ev["refusals"] else
               ("ambiguous anchor" if ev["ambiguous"] else "clip refused"))
    elif not ev["beat_final"]:
        verdict = "UNVERIFIED"
        why = "no BEAT line observed (natural or explicit route)"
    elif cue_ok and played_ok and census_one:
        verdict = "PASS"
        why = "anchor resolved, cue played, exactly one tag holder"
    elif cue_ok and not played_ok:
        verdict = "UNVERIFIED"
        why = "anchor resolved but the cue failed or played=0 (see quoted line)"
    elif ev["anchor_resolved"]:
        verdict = "UNVERIFIED"
        why = "anchor-resolved line present but census/played gates failed"
    else:
        verdict = "UNVERIFIED"
        why = "BEAT line(s) present, none with a Carousel_Running@(...) sfx token"
    R["verdict"] = verdict
    R["verdict_reason"] = why
    R["finished"] = C.iso()

    # ---- cleanup -----------------------------------------------------------
    try:
        R["pie_stop"] = yield from C.stop_pie()
        yield from C.wait_no_game_world(PIE_CLEANUP_WAIT_S)
    except Exception as exc:                                    # noqa: BLE001
        R["pie_stop"] = {"error": "%s: %s" % (type(exc).__name__, exc)}

    C.write_json(OUT_JSON, R)

    # ---- the marker and the quoted evidence --------------------------------
    # Machine contract (w19_run.ps1:125) first; the lane-brief marker follows.
    C.log("W19 PIE_CAROUSEL VERDICT: %s route=%s pie_census=%s cue_ok=%s "
          "played=%s refusals=%d ambiguous=%d clip_refused=%d"
          % (verdict, route, R["pie_census"].get("manual_count"), cue_ok,
             played_ok, len(ev["refusals"]), len(ev["ambiguous"]),
             len(ev["clip_refused"])))
    C.log("PIE_CAROUSEL VERDICT: %s route=%s pie_census=%s cue_ok=%s "
          "played=%s refusals=%d ambiguous=%d clip_refused=%d"
          % (verdict, route, R["pie_census"].get("manual_count"), cue_ok,
             played_ok, len(ev["refusals"]), len(ev["ambiguous"]),
             len(ev["clip_refused"])))
    for tag, key in (("BEAT", "beat_final"), ("REFUSAL", "refusals"),
                     ("AMBIGUOUS", "ambiguous"),
                     ("CLIP-REFUSED", "clip_refused")):
        for ln in ev[key][:6]:
            C.log("PIE_CAROUSEL EVIDENCE %s: %s" % (tag, ln))
    if not any(ev[k] for k in ("beat_final", "refusals", "ambiguous",
                               "clip_refused")):
        C.log("PIE_CAROUSEL EVIDENCE NONE: no matching line in the live log "
              "window (mark=%s) -- that is the finding, not an empty quote"
              % R.get("log_mark"))
    C.log("W19 PIE_CAROUSEL DONE")
    C.log("PIE_CAROUSEL DONE")
    return R


if __name__ == "__main__" or os.environ.get("W19_PIE_CAROUSEL"):
    C.Pump(run(), "w19_pie_carousel").start()
