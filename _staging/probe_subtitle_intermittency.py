"""Diagnostic, not a capture: WHY is GetCurrentSubtitleText empty on 3 of 4 runs?

The successful run caught a non-empty subtitle at pump 77 - about 1.3 s after the PIE world
appeared. Later runs played the same 6 voice lines and read empty every poll. Rather than retry,
this logs the reads so the pattern is visible.

Two things are recorded every poll, because either could explain it:
  - the world identity the static is being handed (a wrong world returns empty silently)
  - the read itself, plus a count, so "always empty" and "flickering" are distinguishable
"""
import unreal
import time

TAG = "subtitle_probe"
_s = {"phase": "boot", "pumps": 0, "wait": 0, "reads": 0, "nonempty": 0, "first": None,
      "last_nonempty": None, "worlds": set(), "notes": []}


def out(m):
    unreal.log("[GNLog] %s" % m)


def pie_world():
    try:
        es = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        return es.get_game_world()
    except Exception as exc:
        _s["notes"].append("pie_world: %s" % exc)
        return None


def finish():
    out("==== %s ====" % TAG)
    out("  polls            %s" % _s["pumps"])
    out("  reads attempted  %s" % _s["reads"])
    out("  reads NON-EMPTY  %s" % _s["nonempty"])
    out("  first non-empty  %s" % _s["first"])
    out("  last non-empty   %s" % _s["last_nonempty"])
    out("  distinct worlds %s" % list(_s["worlds"]))
    for n in _s["notes"][:8]:
        out("  note             %s" % n)
    out("SUBTITLE PROBE DONE")
    _s["phase"] = "finished"


def step():
    if _s["phase"] == "boot":
        _s["phase"] = "wait"
        _s["t0"] = time.time()
        return
    if _s["phase"] == "wait":
        w = pie_world()
        if w is None:
            if _s["wait"] == 30:
                try:
                    unreal.get_editor_subsystem(
                        unreal.LevelEditorSubsystem).editor_play_simulate()
                    out("  editor_play_simulate() issued")
                except Exception as exc:
                    out("  editor_play_simulate failed: %s" % exc)
            _s["wait"] += 1
            if _s["wait"] > 900 or time.time() - _s["t0"] > 300:
                _s["notes"].append("no PIE world in 300 s")
                finish()
            return
        _s["phase"] = "poll"
        _s["t0"] = time.time()
        out("  PIE world present")
        return
    if _s["phase"] == "poll":
        w = pie_world()
        if w is None:
            _s["notes"].append("PIE world vanished at pump %s" % _s["pumps"])
            finish()
            return
        try:
            _s["worlds"].add(w.get_path_name())
        except Exception:
            _s["worlds"].add(str(w))
        _s["reads"] += 1
        try:
            t = unreal.GNUIStatics.get_current_subtitle_text(w).to_string()
        except Exception as exc:
            _s["notes"].append("get_current_subtitle_text raised: %s" % exc)
            if len(_s["notes"]) > 20:
                finish()
            return
        if t and t.strip():
            _s["nonempty"] += 1
            _s["last_nonempty"] = t
            if _s["first"] is None:
                _s["first"] = t
                out("  FIRST NON-EMPTY at pump %d (%.1fs in): %r"
                    % (_s["pumps"], time.time() - _s["t0"], t))
        # sample the emptiness rate so "always empty" vs "intermittent" is visible
        if _s["pumps"] % 300 == 0:
            out("  pump=%-6d reads=%-6d nonempty=%-4d" % (_s["pumps"], _s["reads"], _s["nonempty"]))
        if time.time() - _s["t0"] > 260.0:
            finish()


def _pump(_dt):
    _s["pumps"] += 1
    if _s["phase"] != "finished":
        step()


def boot():
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception:
        pass
    out("=== subtitle intermittency probe ===")
    _s["phase"] = "wait"
    try:
        unreal.register_slate_post_tick_callback(_pump)
        out("  pump registered")
    except Exception as exc:
        out("  REGISTRATION FAILED: %s" % exc)
        _s["phase"] = "finished"


boot()