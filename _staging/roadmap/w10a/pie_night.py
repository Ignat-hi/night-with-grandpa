# -*- coding: utf-8 -*-
"""pie_night.py -- W10a checks C and D: one full 360 s PIE night on L_ParkNight
with a real pawn, and the audio/voice lines the night emits.

THE ACCEPTANCE BAR, as the brief states it, and how each half is measured here:
  * `player=` at the authored start, not (0,0,0)
        -> the pawn is READ from GameplayStatics.GetPlayerPawn (UFUNCTION,
           GameplayStatics.h:200-201) and its XY is compared with PlayerStart_0
           (2100,-2100,200).  The engine lands the pawn on the floor, so XY is the
           tight check and dz is reported, not asserted -- the w21 receipt records
           the pawn at (2100,-2100,101.3).
        -> every `player=(...)` in the chase lines is parsed as corroboration.
  * `night survived ... event=OnNightSurvived` at elapsed_s ~ 360
        -> polled out of the LIVE -abslog with a deadline; the exact line is kept.
  * both chase beats resolve with contact
        -> `chase start` / `chase end` lines counted and kept.
  * `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events>0`
        -> kept verbatim and mirrored_events parsed.
  * no `FindPlayerStart: PATHS NOT DEFINED`, no `Couldn't spawn Pawn`
        -> counted; the count is the check.
  * every `threat state ->` transition, so Stalk can be proven on real input
        -> every line kept (cap 400) and the distinct states summarised.
  * audio/voice: `music bed clip=... started=1`, >= 1 `voice play id=...`
        -> counted and kept.  `played=1` is a LOG FIELD; a human listen is still
           owed and this file says so in its output.

WHY A WATCHER AND NOT A grep AT THE END
  A PIE session writes tens of MB.  The watcher reads only the bytes appended since
  its last poll and advances its mark by the offset actually read, so no line is
  lost to a size race and no 60 MB regex scan runs on the game thread.

EVASION (added 2026-12-08, lead directive; policy REWRITTEN the same day after
night2 run 1 measured move_ticks=0 of 34724 -- the old "idle unless a chase is on or
he is within 3500 cm" arm never fired against a threat pinned at 3600 cm, so the
night measured a statue)
  The night loop DRIVES the real pawn with the same two public calls the C++ verb
  driver uses -- `APawn::AddMovementInput` (Pawn.h:498-499) and
  `AGNCharacter::SetSprintHeld` (GNCharacter.h:827-828), both BlueprintCallable
  UFUNCTIONs -- and it moves him EVERY frame: away+sprinting when a chase is live
  (watcher counts OR the live threat state) or the threat is within 4000 cm, and on
  a re-drawn wandering heading otherwise, leashed around the authored start.  See
  the Evasion class for the policy and its bounds.  A loss under evasion is a
  FINDING, not a pack failure: post-w93 a silent, stationary player is hunted by the
  chase lure by design.  The JSON records move/sprint/walk tick counts, so "the
  driver never moved" and "the product lost anyway" are different readings.
"""

import math
import os
import re
import sys
import time
import traceback

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# See level_probe.py: capture the entry flag, THEN import siblings as libraries.
_ENTRY = not C.NO_AUTORUN
C.NO_AUTORUN = True

import level_probe as LP                                        # noqa: E402
import render_capture as RC                                     # noqa: E402

REPORT = os.path.join(C.HERE, "pie_night.json")
NIGHT_LIMIT_S = 480.0
HUD_AT = [("night_hud_t90", 90.0), ("night_hud_t300", 300.0)]

# ---------------------------------------------------------------- evasion inputs
# Lead directive 2026-12-08: drive the player; do not let him stand still.  The
# chase beats emit a lure at the player's own position (GrandpaNightGameMode.h:268
# `bChaseEmitsLure`, :296 `ChaseLureReachCm = 8000`), so a silent, stationary pawn
# is hunted by design and an un-driven night measures the lure, not the game.
EVADE_DEFAULT = True
# CONTINUOUS MOVEMENT (lead directive after night2 run 1).  The pawn walks EVERY
# frame: away from the threat (sprint asked for) whenever he is within
# EVADE_NEAR_CM **or a chase is live**, and on a re-drawn wandering heading
# otherwise.  "The point is a KEEP-MOVING player, not a clever bot."
# `AGNCharacter::SetSprintHeld` (GNCharacter.cpp:1949-1955) stores the flag
# unconditionally -- the chase gate is enforced in UpdateSprint where the speed is
# applied -- so asking for sprint at 4000 cm is exactly what a player holding
# Shift does, and a refusal is the product's business, not an error.
EVADE_NEAR_CM = 4000.0
# Beyond this from the authored start, the OUTWARD component of the walk is
# removed (the remaining tangential component keeps him circling the leash), so he
# cannot run off the measured floor.  Stage A A2: 441/441 on-mesh on the
# 21x21@600 baseline grid, +-6000 cm around the origin, so 4500 keeps ~1.5 km of
# margin.
EVADE_LEASH_CM = 4500.0
# The wandering leg: a fixed heading runs into a wall and stalls, so the heading is
# re-drawn every EVADE_TURN_S seconds by EVADE_TURN_DEG degrees.  Deterministic, so
# a receipt can reproduce the path; +65 deg per 6 s sweeps every direction twice
# over a 360 s night.
EVADE_TURN_S = 6.0
EVADE_TURN_DEG = 65.0

PATTERNS = {
    "outcome": re.compile(r"night (survived|failed|ended) state="),
    "chase_start": re.compile(r"chase start"),
    "chase_end": re.compile(r"chase end"),
    "threat_state": re.compile(r"threat state ->"),
    "threat_move": re.compile(r"threat move request"),
    "cutscene": re.compile(r"cutscene endpoint"),
    "music_bed": re.compile(r"music bed"),
    "music_oneshot": re.compile(r"music one-shot"),
    "voice_play": re.compile(r"voice play"),
    "voice_manifest": re.compile(r"voice manifest"),
    "subtitle": re.compile(r"subtitle"),
    "playerstart": re.compile(r"playerstart|FindPlayerStart|pawn_fits|spawn Pawn"),
    "autoplay": re.compile(r"autoplay"),
    "map_load": re.compile(r"UEDPIE_\d+_L_"),
    "loggn": re.compile(r"LogGNLog"),
}

PLAYER_RE = re.compile(r"player=\(([-0-9.]+),\s*([-0-9.]+),\s*([-0-9.]+)\)")
THREAT_RE = re.compile(r"threat=\(([-0-9.]+),\s*([-0-9.]+),\s*([-0-9.]+)\)")
ELAPSED_RE = re.compile(r"elapsed_s=([0-9.]+)")
MIRROR_RE = re.compile(r"mirrored_events=([0-9]+)")
STATE_RE = re.compile(r"threat state -> ([A-Za-z]+)")


class Watcher(object):
    def __init__(self, patterns, mark):
        self.patterns = patterns
        self.mark = mark
        self.lines = dict((k, []) for k in patterns)
        self.counts = dict((k, 0) for k in patterns)
        self.skipped = 0
        self.polls = 0

    def poll(self):
        txt, end, skipped = C.LOG.read_from(self.mark)
        self.mark = end
        self.skipped += skipped
        self.polls += 1
        for line in txt.splitlines():
            for name, pat in self.patterns.items():
                if pat.search(line):
                    self.counts[name] += 1
                    if len(self.lines[name]) < 400:
                        self.lines[name].append(line.rstrip())
        return self.counts

    def first(self, name):
        return self.lines[name][0] if self.lines[name] else None

    def last(self, name):
        return self.lines[name][-1] if self.lines[name] else None


def out(msg):
    C.log("PIE " + str(msg))


def pawn_state():
    w = C.gw()
    if w is None:
        return {"exists": False, "why": "no game world"}
    p = C.attempt("pie.pawn", lambda: unreal.GameplayStatics.get_player_pawn(w, 0))
    if p is None:
        return {"exists": False, "why": "GetPlayerPawn returned None"}
    loc = C.attempt("pie.pawn.loc", lambda: p.get_actor_location())
    lx = float(getattr(loc, "x", 0.0)); ly = float(getattr(loc, "y", 0.0))
    lz = float(getattr(loc, "z", 0.0))
    dx = lx - C.PLAYER_START_0[0]
    dy = ly - C.PLAYER_START_0[1]
    return {"exists": True,
            "name": str(C.attempt("pie.pawn.name", lambda: p.get_name())),
            "class": str(C.attempt("pie.pawn.class",
                                   lambda: p.get_class().get_name())),
            "loc": [round(lx, 1), round(ly, 1), round(lz, 1)],
            "dist_xy_from_playerstart": round((dx * dx + dy * dy) ** 0.5, 1),
            "dz_from_playerstart": round(lz - C.PLAYER_START_0[2], 1),
            "at_origin": bool(abs(lx) < 1.0 and abs(ly) < 1.0 and abs(lz) < 1.0)}


def arm_autoplay():
    """Issue gn.night.autoplay from the PIE world, then retry once from the editor
    world.  The command is an FAutoConsoleCommand (GNMenuSystem.cpp:3256-3263) and
    is one-shot per launch; both attempts and their engine return values are kept.
    """
    R = {"attempts": []}
    world = C.gw()
    target = "PIE game world" if world is not None else "editor world"
    world = world if world is not None else C.ew()
    rv = C.attempt("autoplay.exec",
                   lambda: unreal.SystemLibrary.execute_console_command(
                       world, "gn.night.autoplay"))
    R["attempts"].append({"world": target, "return": str(rv)[:200]})
    out("autoplay issued on the %s (return=%s)" % (target, str(rv)[:80]))
    return R


_MISS = object()


class Evasion(object):
    """Drives the real pawn, and never leaves him standing still.

    The two calls below are the same two the project's C++ verb driver makes
    (GNVerbDriver.cpp:1256 `Pawn->AddMovementInput(Pawn->GetActorForwardVector(),
    1.0f)`, :1268 `Pawn->SetSprintHeld(true)`), through their BlueprintCallable
    UFUNCTIONs -- `APawn::AddMovementInput` (Pawn.h:498-499) and
    `AGNCharacter::SetSprintHeld` (GNCharacter.h:827-828, implementation
    GNCharacter.cpp:1949-1955).  The pawn therefore moves through its own
    CharacterMovementComponent at its own WalkSpeed / SprintSpeed and emits its OWN
    footsteps (GNCharacter.cpp:2276); nothing in this file reports a noise event --
    the same rule GNVerbDriver.h states for its own file.

    POLICY (rewritten 2026-12-08 after night2 run 1 measured move_ticks=0 of 34724:
    the old "idle outside a chase and outside 3500 cm" arm never fired against a
    threat pinned off-mesh at 3600 cm, so the night measured a statue):
      * EVERY frame, in this order:
        - `chased` = watcher chase_start > chase_end, OR the LIVE threat state
          (`AGNThreat::GetThreatState`, GNThreat.h:174-175) is Stalk/Charge/Attack.
          The watcher can be a poll behind and the state cannot; either one arms it.
        - chased, or threat within EVADE_NEAR_CM
              -> heading = AWAY from the threat's current position, sprint asked;
        - otherwise
              -> heading = the wandering heading, re-drawn every EVADE_TURN_S,
                 sprint released;
        - beyond EVADE_LEASH_CM from the authored start
              -> the outward component of the heading is removed, so he circles
                 rather than runs off the measured floor;
        - `AddMovementInput(heading, 1.0)` and `SetSprintHeld(sprint)` are
          re-asserted EVERY frame: pending input is consumed each frame, exactly as
          the C++ verb driver re-applies it.

    Every call is real; every failure is counted (`errors`) and logged once per
    label.  `move_ticks == 0` is a visible driver failure in the JSON, not silence.
    """

    def __init__(self, watcher, start_xy=None):
        self.watcher = watcher
        self.start_xy = start_xy or (C.PLAYER_START_0[0], C.PLAYER_START_0[1])
        self.t0 = time.time()
        self.ticks = 0
        self.move_ticks = 0
        self.sprint_ticks = 0
        self.walk_ticks = 0
        self.idle_ticks = 0          # frames with NO movement input issued (plumbing, not policy)
        self.threat_ticks = 0
        self.errors = 0
        self.first_dist = None
        self.min_dist = None
        self.last_dist = None
        self.strafe_sign = None
        self.chase_edges = []
        self.state_reads = 0
        self.states_seen = set()
        self._pawn = None
        self._threat_actor = None
        self._state_fn = None        # None = unprobed, _MISS = this build has none
        self._sprint_held = False
        self._last_chase = False
        self._wander_deg = 0.0
        self._last_turn_t = time.time()
        self._reported = set()

    # -- plumbing ---------------------------------------------------------
    def _call(self, label, fn):
        try:
            return fn()
        except Exception as exc:                          # noqa: BLE001
            self.errors += 1
            if label not in self._reported:
                self._reported.add(label)
                out("evasion EXC %s: %s: %s"
                    % (label, type(exc).__name__, str(exc)[:300]))
            return _MISS

    def _resolve_pawn(self, world):
        if self._pawn is not None:
            return self._pawn
        p = self._call("pawn",
                       lambda: unreal.GameplayStatics.get_player_pawn(world, 0))
        if p is not None and p is not _MISS:
            self._pawn = p
        return self._pawn

    def _resolve_threat(self, world):
        if self._threat_actor is not None:
            return self._threat_actor
        cls = getattr(unreal, "GNThreat", None)
        if cls is None:
            return None
        arr = self._call("threats",
                         lambda: unreal.GameplayStatics.get_all_actors_of_class(
                             world, cls))
        if arr and arr is not _MISS:
            self._threat_actor = arr[0]
        return self._threat_actor

    def _release_sprint(self):
        if self._sprint_held and self._pawn is not None:
            self._call("unsprint", lambda: self._pawn.set_sprint_held(False))
            self._sprint_held = False

    def _threat_state(self, threat):
        """The LIVE state, lowercased ('wander'/'stalk'/'charge'/'attack'/...).

        `AGNThreat::GetThreatState` is `UFUNCTION(BlueprintPure, Category =
        "Grandpa|State")` (GNThreat.h:174-175), so it is callable from Python on
        this build.  If a future build drops it the fact is logged ONCE and chase
        liveness falls back to the watcher counts -- never to a silent zero.
        """
        if threat is None or self._state_fn is _MISS:
            return None
        if self._state_fn is None:
            fn = getattr(threat, "get_threat_state", None)
            if fn is None:
                self._state_fn = _MISS
                out("evasion: threat has no get_threat_state() -- chase liveness "
                    "comes from the watcher counts only")
                return None
            self._state_fn = fn
        v = self._call("state", self._state_fn)
        if v is _MISS:
            return None
        name = str(getattr(v, "name", None) or v).split(".")[-1].lower()
        self.state_reads += 1
        self.states_seen.add(name)
        return name

    # -- per frame --------------------------------------------------------
    def step(self):
        self.ticks += 1
        world = C.gw()
        if world is None:
            self.idle_ticks += 1
            return
        pawn = self._resolve_pawn(world)
        if pawn is None:
            self.idle_ticks += 1
            return
        loc = self._call("pawn.loc", lambda: pawn.get_actor_location())
        if loc is _MISS:
            self._pawn = None
            self.idle_ticks += 1
            return
        px, py = float(loc.x), float(loc.y)

        # The threat is read fresh each frame: `_resolve_threat` caches the ACTOR,
        # `get_actor_location` is what moves.  A missing threat does NOT idle the
        # driver any more -- the wandering leg runs regardless.
        threat = self._resolve_threat(world)
        tloc = None
        dist = None
        if threat is not None:
            got = self._call("threat.loc", lambda: threat.get_actor_location())
            if got is _MISS:
                self._threat_actor = None
            else:
                tloc = got
        if tloc is not None:
            tx, ty = float(tloc.x), float(tloc.y)
            dx, dy = px - tx, py - ty
            dist = (dx * dx + dy * dy) ** 0.5
            self.threat_ticks += 1
            if self.first_dist is None:
                self.first_dist = dist
            self.last_dist = dist
            self.min_dist = (dist if self.min_dist is None
                             else min(self.min_dist, dist))

        state = self._threat_state(threat)
        watched_chase = (self.watcher.counts["chase_start"]
                         > self.watcher.counts["chase_end"])
        state_chase = state in ("stalk", "charge", "attack")
        chased = watched_chase or state_chase
        if chased != self._last_chase:
            self._last_chase = chased
            if watched_chase:
                source = "watcher"
            elif state_chase:
                source = "state:%s" % state
            else:
                source = "none"
            self.chase_edges.append({
                "at_s": round(time.time() - self.t0, 2),
                "live": chased,
                "source": source,
                "dist_cm": (None if dist is None else round(dist, 1)),
                "threat_xy": (None if tloc is None
                              else [round(float(tloc.x), 1),
                                    round(float(tloc.y), 1)]),
                "player_xy": [round(px, 1), round(py, 1)]})
            out("evasion chase %s at %.1f s (%s), dist=%s"
                % ("ON" if chased else "OFF", time.time() - self.t0, source,
                   "?" if dist is None else "%.1f cm" % dist))

        if chased or (dist is not None and dist <= EVADE_NEAR_CM):
            if dist is None or dist < 1.0:
                ax, ay = 1.0, 0.0
            else:
                ax, ay = (px - float(tloc.x)) / dist, (py - float(tloc.y)) / dist
            sprint = True
        else:
            now = time.time()
            if now - self._last_turn_t >= EVADE_TURN_S:
                turns = int((now - self._last_turn_t) / EVADE_TURN_S)
                self._wander_deg = ((self._wander_deg + EVADE_TURN_DEG * turns)
                                    % 360.0)
                self._last_turn_t += turns * EVADE_TURN_S
            a = math.radians(self._wander_deg)
            ax, ay = math.cos(a), math.sin(a)
            sprint = False

        rx, ry = px - self.start_xy[0], py - self.start_xy[1]
        leash_d = (rx * rx + ry * ry) ** 0.5
        if leash_d > EVADE_LEASH_CM:
            ux, uy = rx / leash_d, ry / leash_d
            dot = ax * ux + ay * uy
            if dot > 0.0:
                ax, ay = ax - dot * ux, ay - dot * uy
                n = (ax * ax + ay * ay) ** 0.5
                if n < 1e-3:
                    if self.strafe_sign is None:
                        self.strafe_sign = (1.0 if (rx * ay - ry * ax) >= 0.0
                                            else -1.0)
                        out("evasion leash reached at %.1f cm from the start -- "
                            "strafing, sign=%+.0f" % (leash_d, self.strafe_sign))
                    ax, ay = -uy * self.strafe_sign, ux * self.strafe_sign
                else:
                    ax, ay = ax / n, ay / n

        rv = self._call("move", lambda: pawn.add_movement_input(
            unreal.Vector(ax, ay, 0.0), 1.0))
        if rv is _MISS:
            self.idle_ticks += 1
            return
        self.move_ticks += 1
        if sprint:
            self.sprint_ticks += 1
        else:
            self.walk_ticks += 1
        # Re-assert BOTH directions every frame: the product stores the flag
        # unconditionally (GNCharacter.cpp:1949-1955) and enforces the chase gate
        # where the speed is applied, so a stale `true` must be released the frame
        # he is safe -- and a stale `false` must not survive a chase opening.
        if self._call("sprint",
                      lambda: pawn.set_sprint_held(bool(sprint))) is not _MISS:
            self._sprint_held = bool(sprint)

    def release(self):
        self._release_sprint()

    def summary(self):
        def r1(v):
            return None if v is None else round(v, 1)
        return {"enabled": True,
                "policy": "continuous: chase-or-near => away+sprint; else wander",
                "ticks": self.ticks,
                "move_ticks": self.move_ticks,
                "sprint_ticks": self.sprint_ticks,
                "walk_ticks": self.walk_ticks,
                "idle_ticks": self.idle_ticks,
                "threat_ticks": self.threat_ticks,
                "errors": self.errors,
                "first_dist_cm": r1(self.first_dist),
                "min_dist_cm": r1(self.min_dist),
                "last_dist_cm": r1(self.last_dist),
                "chase_edges": self.chase_edges,
                "strafe_sign": self.strafe_sign,
                "near_cm": EVADE_NEAR_CM,
                "leash_cm": EVADE_LEASH_CM,
                "turn_s": EVADE_TURN_S,
                "turn_deg": EVADE_TURN_DEG,
                "state_reads": self.state_reads,
                "states_seen": sorted(self.states_seen),
                "sprint_note": ("SetSprintHeld stores the flag (GNCharacter.cpp:1949-"
                                "1955); UpdateSprint enforces the chase gate, so "
                                "sprint_ticks counts REQUESTS, not granted speed"),
                "calls": ("APawn.AddMovementInput + AGNCharacter.SetSprintHeld "
                          "(BlueprintCallable UFUNCTIONs)")}


def play_night(watcher, identity=None, evade=EVADE_DEFAULT):
    """Generator.  Assumes PIE is already running.  Arms autoplay, drives the pawn
    (see Evasion), waits for the outcome, and takes the HUD frames.  Does NOT start
    or stop PIE."""
    R = {"started": C.iso(), "hud": [], "identity": identity}
    # wait_for returns the PREDICATE's value (True), not the pawn state, so the
    # state is read again after the wait -- reading it once and keeping it would
    # store a bool where the receipt needs a location.
    yield from C.wait_for(lambda: pawn_state().get("exists"),
                          120.0, "a player pawn in the PIE world")
    st = pawn_state()
    R["pawn"] = st
    out("pawn %s at %s (dist_xy=%.1f cm from PlayerStart_0, dz=%.1f)"
        % (st.get("name"), st.get("loc"), st.get("dist_xy_from_playerstart", -1),
           st.get("dz_from_playerstart", 0)))

    R["autoplay"] = arm_autoplay()
    yield from C.wait(2.0)
    watcher.poll()

    # The autoplay line is the proof the command ran, not the command's return.
    def autoplay_seen():
        watcher.poll()
        return watcher.counts["autoplay"] > 0

    try:
        yield from C.wait_for(autoplay_seen, 60.0, "autoplay log line")
        R["autoplay_line"] = watcher.first("autoplay")
        out("autoplay line: %s" % R["autoplay_line"])
    except TimeoutError:
        R["autoplay_line"] = None
        out("NO autoplay log line within 60 s -- retrying on the editor world")
        world = C.ew()
        rv = C.attempt("autoplay.exec2",
                       lambda: unreal.SystemLibrary.execute_console_command(
                           world, "gn.night.autoplay"))
        R["autoplay"]["attempts"].append({"world": "editor world",
                                          "return": str(rv)[:200]})
        yield from C.wait(5.0)
        watcher.poll()

    ev = Evasion(watcher) if evade else None
    R["evasion_enabled"] = bool(evade)
    if ev is not None:
        out("evasion ARMED: CONTINUOUS -- away+sprint when chased or within "
            "%.0f cm, wander (turn %.0f deg / %.0f s) otherwise, leashed at %.0f cm"
            % (EVADE_NEAR_CM, EVADE_TURN_DEG, EVADE_TURN_S, EVADE_LEASH_CM))

    t0 = time.time()
    taken = set()
    outcome = None
    next_poll = 0.0
    try:
        while time.time() - t0 < NIGHT_LIMIT_S:
            now = time.time() - t0
            if now >= next_poll:
                watcher.poll()
                next_poll = now + 1.0
            if watcher.counts["outcome"]:
                outcome = watcher.last("outcome")
                break
            if ev is not None:
                ev.step()
            for tag, at in HUD_AT:
                if tag not in taken and now >= at:
                    taken.add(tag)
                    try:
                        fr = yield from RC.capture_hud(tag)
                        R["hud"].append({"tag": tag, "at_s": round(now, 1),
                                         "path": (fr.get("shot") or {}).get("path"),
                                         "hires": (fr.get("hires") or {}).get("path")})
                    except Exception as exc:                  # noqa: BLE001
                        R["hud"].append({"tag": tag, "at_s": round(now, 1),
                                         "error": "%s: %s" % (type(exc).__name__,
                                                              str(exc)[:400])})
            yield
    finally:
        if ev is not None:
            ev.release()
    watcher.poll()
    R["outcome_line"] = outcome
    R["evasion"] = ev.summary() if ev is not None else {"enabled": False}
    R["night_seconds"] = round(time.time() - t0, 1)
    R["timed_out"] = outcome is None
    if outcome:
        m = ELAPSED_RE.search(outcome)
        R["night_elapsed_s"] = float(m.group(1)) if m else None
        out("OUTCOME after %.1f s wall: %s" % (R["night_seconds"], outcome))
    else:
        out("NO OUTCOME within %.0f s wall -- recorded as a timeout, not a verdict"
            % NIGHT_LIMIT_S)
    R["finished"] = C.iso()
    return R


def summarise(R, watcher):
    """Turn raw lines into the checks the receipt quotes.  No line is discarded."""
    L = watcher.lines
    C_ = watcher.counts

    players = []
    for ln in L["chase_start"] + L["chase_end"]:
        for m in PLAYER_RE.finditer(ln):
            players.append([float(m.group(1)), float(m.group(2)), float(m.group(3))])
    # The threat's own position, and whether it CHANGED inside one beat.  A beat
    # that starts and ends with the same threat=(...) is an inert antagonist, no
    # matter what the outcome word says -- that is exactly how night2 run 1 read
    # 3600cm twice in both beats while surviving 360 s.  Index pairing start[i] to
    # end[i] is valid because a beat always logs its start before its end; an
    # unmatched start (a night cut mid-beat) is dropped by zip and never guessed.
    threats = []
    for ln in L["chase_start"] + L["chase_end"]:
        for m in THREAT_RE.finditer(ln):
            threats.append([float(m.group(1)), float(m.group(2)),
                            float(m.group(3))])
    chase_pairs = []
    starts = [THREAT_RE.search(ln) for ln in L["chase_start"]]
    ends = [THREAT_RE.search(ln) for ln in L["chase_end"]]
    for ms, me in zip(starts, ends):
        if ms is None or me is None:
            continue
        s = [float(ms.group(k)) for k in (1, 2, 3)]
        e = [float(me.group(k)) for k in (1, 2, 3)]
        moved = (((e[0] - s[0]) ** 2 + (e[1] - s[1]) ** 2
                   + (e[2] - s[2]) ** 2) ** 0.5)
        chase_pairs.append({"beat_start_threat": [round(v, 1) for v in s],
                            "beat_end_threat": [round(v, 1) for v in e],
                            "threat_moved_cm": round(moved, 1)})
    states = []
    for ln in L["threat_state"]:
        m = STATE_RE.search(ln)
        if m:
            states.append(m.group(1))
    cut = L["cutscene"]
    cut_mirrored = None
    for ln in cut:
        m = MIRROR_RE.search(ln)
        if m:
            cut_mirrored = int(m.group(1))
            break

    warn = [ln for ln in L["playerstart"]
            if ("Couldn't spawn Pawn" in ln or "PATHS NOT DEFINED" in ln)]
    pawn = R.get("pawn") or {}
    outcome = R.get("outcome_line") or ""
    checks = {
        "pawn_exists": bool(pawn.get("exists")),
        "pawn_not_at_origin": bool(pawn.get("exists") and not pawn.get("at_origin")),
        "pawn_at_playerstart_xy": bool(pawn.get("dist_xy_from_playerstart", 1e9) <= 200.0),
        "night_survived": ("night survived" in outcome and "OnNightSurvived" in outcome),
        "night_elapsed_s": R.get("night_elapsed_s"),
        "chase_starts": C_["chase_start"],
        "chase_ends": C_["chase_end"],
        "both_chases_resolved": C_["chase_end"] >= 2,
        "cutscene_lines": C_["cutscene"],
        "cutscene_mirrored_events": cut_mirrored,
        "cutscene_mirrored_gt0": bool(cut_mirrored and cut_mirrored > 0),
        "playerstart_warnings": len(warn),
        "playerstart_warnings_zero": len(warn) == 0,
        "threat_state_transitions": len(states),
        "threat_states_seen": sorted(set(states)),
        "evasion": (R.get("evasion") or {}),
        "stalk_seen": ("Stalk" in states),
        "charge_seen": ("Charge" in states),
        "chase_players_seen": players,
        "chase_threats_seen": threats,
        "chase_threat_pairs": chase_pairs,
        "threat_moved_in_a_chase": any(p["threat_moved_cm"] > 100.0
                                       for p in chase_pairs),
        "music_bed_lines": C_["music_bed"],
        "voice_play_lines": C_["voice_play"],
        "voice_manifest_lines": C_["voice_manifest"],
        "subtitle_lines": C_["subtitle"],
        "audio_verdict": ("log fields only -- a HUMAN LISTEN is still owed (W12)"),
    }
    if not players:
        checks["chase_players_note"] = ("no player=(...) in a chase line; the pawn check "
                                        "above is then the only spatial evidence")
    return checks


def run_night():
    """Generator.  Standalone full cycle: park identity -> PIE -> captures -> night."""
    C.ensure_dirs()
    R = {"started": C.iso()}
    ident = yield from LP.check_identity("L_ParkNight", do_load=True)
    R["identity"] = ident
    if not ident.get("pass"):
        R["error"] = "park identity did not pass; refusing to run a night on it"
        return R
    mark = C.LOG.mark()
    R["pie_route"] = yield from C.start_pie()
    yield from C.wait_game_world(300.0)
    watcher = Watcher(PATTERNS, mark)
    yield from C.wait(3.0)
    watcher.poll()
    R["map_load_lines"] = watcher.lines["map_load"][:4]
    try:
        R["frames"] = {}
        for name, fn in (("menu_main", RC.capture_menu),
                         ("menu_settings", RC.capture_settings),
                         ("loading_screen", RC.capture_loading)):
            try:
                one = yield from fn()
            except Exception as exc:                      # noqa: BLE001
                one = {"error": "%s: %s" % (type(exc).__name__, str(exc)[:400]),
                       "traceback": traceback.format_exc()}
            R["frames"][name] = one
            watcher.poll()
        R["night"] = yield from play_night(watcher)
    finally:
        try:
            R["pie_stop"] = yield from C.stop_pie()
            yield from C.wait_no_game_world(180.0)
        except Exception as exc:                          # noqa: BLE001
            R["pie_stop_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
    R["checks"] = summarise(R.get("night") or {}, watcher)
    R["lines"] = watcher.lines
    R["counts"] = watcher.counts
    R["watcher"] = {"polls": watcher.polls, "skipped_bytes": watcher.skipped}
    R["finished"] = C.iso()
    C.write_json(REPORT, R)
    return R


def run():
    R = yield from run_night()
    ch = R.get("checks") or {}
    C.log("PIE_NIGHT DONE survived=%s pawn=%s chases=%d/%d stalk=%s json=%s"
          % (ch.get("night_survived"), ch.get("pawn_not_at_origin"),
             ch.get("chase_starts"), ch.get("chase_ends"),
             ch.get("stalk_seen"), REPORT))
    return R


if _ENTRY:
    C.setup_stdout()
    C.ensure_dirs()
    C.log("pie_night: start pid=%s" % os.getpid())
    C.Pump(run(), "pie_night").start()
