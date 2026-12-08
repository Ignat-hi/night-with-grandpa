"""
w18_e8_ingest.py -- E8I: run the CANONICAL audio importer for the carousel ids.

WHY THIS FILE EXISTS, AND WHY IT CONTAINS NO IMPORT CODE
--------------------------------------------------------
The roster and the runtime registry are THE SAME C++ TABLE.  `GClipTable[]`
(Source/GrandpaNight/GNAudioDirector.cpp:292, count :374) is parsed by the
canonical importer (_staging/build/ingest_audio.py:540-573) and is also what
fills `KnownClips` (:400-407); `ResolveClip` refuses unknown ids (:2698-2705)
and `PlayOneShot` logs
  one-shot REFUSED clip='%s' reason=unknown-id        (:1545)
An asset imported outside that table would exist and be unplayable -- which is
exactly what the first, bespoke E8 script would have produced.  That script
(w18_e8_carousel.py) is kept as the E8V verifier only; its import leg was
removed, not disarmed.  E8 runs the canonical importer or it does not run.

WHY A DRIVER INSTEAD OF RUNNING THE CANONICAL FILE
--------------------------------------------------
Under -ExecutePythonScript= the script receives Unreal's own command line, so
the canonical script's `--execute` token can never arrive; and its `MODE`
constant is "DRY" (:265), so the CLI route is doubly closed under this runner.
The script's own documented in-editor entry is `main(mode="execute")`
(:1627-1629 and the RUN block :213-215), which the editor console reaches by
`exec()` then `main(mode="execute")`.  A driver module is the same route
without the console.  This file imports nothing itself and writes nothing to
Content itself: it calls the canonical `main()` after a fail-closed
precondition check, and records what that run did.

SCOPE -- ALL IDS, NOT THREE
---------------------------
There is no restrict-to-ids argument (the full argparse list is :1661-1682),
so the canonical run re-imports EVERY clip in the table into both roots.  At
the time of writing that is 61 shipped + 3 carousel = 64 ids x 2 roots = 128
assets; the count is parsed from the C++ table at run time and PRINTED, never
assumed.  The lead accepted the full re-import: it is the canonical idempotent
path with its own gates.

PRECONDITIONS (each printed; any false => FAIL, main() is never called)
-----------------------------------------------------------------------
  P1  the canonical module loads; its `MODE` constant is printed.
  P2  read_clip_table() contains the three ids with lane Generated and
      looped False / True / False.
  P3  pick_source(id, "Generated") returns a real file for each.  This is the
      wave-3 build's precondition -- because both pick_source
      (ingest_audio.py:580-601) and the runtime ClipFilePath
      (GNAudioDirector.cpp:2686) are flat-only today, the wave-3 Source patch
      must add the roster rows AND the resolution.  `NO CANDIDATE FILE` fails
      closed here, before anything is written.
  P4  W18_E8_TIERS=both (lead decision 2026-12-09).

POSTCHECK (same process, after main() returns)
----------------------------------------------
Three assets exist and load under /Game/Audio/SFX and /Game/Audio_Lossy/SFX,
with the loop flag only on Carousel_Running.  Quality/codec are printed for
the record; the reference comparison and the FRESH-PROCESS re-read are E8V
(w18_e8_carousel.py).  The runtime roster proof is NOT here either -- it is
the headless carousel tests in the wave-3 build, which are the authority.

VERDICT LINES (the runner's E8I contract)
-----------------------------------------
  W18 E8 IMPORT VERDICT: PASS|FAIL
  W18 E8 IMPORT DONE
"""

import importlib.util
import os
import sys
import time

W18_DIR = r"E:\GNight\_staging\roadmap\w18"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
CANONICAL = r"E:\GNight\_staging\build\ingest_audio.py"
OUT_JSON = os.path.join(W18_DIR, "w18_e8_ingest.json")

SFX_LOSSLESS = "/Game/Audio/SFX"
SFX_LOSSY = "/Game/Audio_Lossy/SFX"
CLIPS = (("Carousel_SpinUp", False),
         ("Carousel_Running", True),
         ("Carousel_Stop", False))
TIERS = (os.environ.get("W18_E8_TIERS") or "both").strip().lower()

if "--dry" in sys.argv:
    print("w18_e8_ingest.py --dry (plan only; no unreal import)")
    print("  runs    : the canonical importer %s via main(mode=\"execute\")" % CANONICAL)
    print("  scope   : every clip in GClipTable x 2 roots (no restrict-to-ids argument)")
    print("  pre     : roster rows + pick_source reachability for the 3 carousel ids")
    print("  post    : 3/3 exist+load at %s and %s, loop only on Running"
          % (SFX_LOSSLESS, SFX_LOSSY))
    print("  receipt : %s (fresh-process re-read is E8V)" % OUT_JSON)
    raise SystemExit(0)

for p in (W18_DIR, W10A_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)


def load_canonical():
    """Load ingest_audio.py as a module. Top level is constants + defs; the CLI
    block is `if __name__ == "__main__"`, so exec_module has no side effects."""
    spec = importlib.util.spec_from_file_location("w18_ingest_audio_canonical",
                                                  CANONICAL)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot build an import spec for %s" % CANONICAL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def preconditions(mod):
    """Every gate the wave-3 build promised. Each row is printed by run()."""
    P = []

    def add(label, ok, detail):
        P.append({"label": label, "ok": bool(ok), "detail": str(detail)})
        return bool(ok)

    add("tiers", TIERS == "both",
        "W18_E8_TIERS=%r (both required by lead decision)" % TIERS)

    table = mod.read_clip_table()
    by_id = dict((r["id"], r) for r in table)
    add("table_rows", len(table) > 0,
        "%d rows parsed from GClipTable" % len(table))

    for name, looped in CLIPS:
        row = by_id.get(name)
        add("row_" + name,
            row is not None and row.get("lane") == "Generated"
            and bool(row.get("looped")) == looped,
            "row=%r expected lane=Generated looped=%r" % (row, looped))

    for name, _looped in CLIPS:
        try:
            path, note = mod.pick_source(name, "Generated")
        except Exception as exc:                                # noqa: BLE001
            path, note = None, "%s: %s" % (type(exc).__name__, str(exc)[:160])
        add("source_" + name,
            path is not None and os.path.isfile(path),
            "path=%r note=%s" % (path, note))
    return P, len(table)


def read_prop(obj, name):
    try:
        return True, obj.get_editor_property(name)
    except Exception as exc:                                    # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, str(exc)[:80])


def postcheck(unreal, say):
    """Existence + load + loop flag, same process. Reference/quality gates are
    E8V's; this is the minimal 'what was written is addressable' check."""
    cls = getattr(unreal, "EditorAssetSubsystem", None)
    sub = (unreal.get_editor_subsystem(cls)
           if cls is not None and hasattr(unreal, "get_editor_subsystem") else None)
    if sub is None:
        say("W18 E8 ASSET SUBSYSTEM unavailable: get_editor_subsystem returned None")
        return {"error": "EditorAssetSubsystem unavailable"}, []
    rows = []
    for root in (SFX_LOSSLESS, SFX_LOSSY):
        for name, looped in CLIPS:
            path = "%s/%s.%s" % (root, name, name)
            exists = bool(sub.does_asset_exist(path))
            obj = sub.load_asset(path) if exists else None
            r = {"root": root, "name": name, "path": path, "exists": exists,
                 "loads": obj is not None, "expected_looping": looped}
            if obj is not None:
                for k in ("looping", "compression_quality",
                          "sound_asset_compression_type"):
                    ok, v = read_prop(obj, k)
                    r[k] = str(v)[:60] if ok else "UNREADABLE: %s" % v
            rows.append(r)
            say("W18 E8 ASSET root=%-22s name=%-18s exists=%s loads=%s "
                "looping=%s expected=%s quality=%s codec=%s"
                % (root, name, r["exists"], r["loads"], r.get("looping"),
                   looped, r.get("compression_quality"),
                   r.get("sound_asset_compression_type")))
    return {}, rows


def artifacts(mod, say, when):
    """The canonical run writes its own artefacts; record them before AND after
    so a stale file from an earlier run cannot be read as this run's output.
    NOTE: the execute-mode report keeps the name audio_ingest_dryrun.txt --
    historical, not a statement that nothing was imported (ingest_audio.py:303)."""
    out = []
    for path in (getattr(mod, "REPORT_TXT", "?"),
                 getattr(mod, "REPORT_JSON", "?"),
                 getattr(mod, "MANIFEST_JSON", "?"),
                 getattr(mod, "MANIFEST_CPP", "?")):
        row = {"path": path, "exists": os.path.isfile(path)}
        if row["exists"]:
            row["bytes"] = os.path.getsize(path)
            row["mtime"] = time.strftime("%Y-%m-%d %H:%M:%S",
                                         time.localtime(os.path.getmtime(path)))
        out.append(row)
        say("W18 E8 INGEST artifact when=%s path=%s exists=%s bytes=%s mtime=%s"
            % (when, path, row["exists"], row.get("bytes"), row.get("mtime")))
    return out


def run():
    import unreal
    import w10a_common as C

    C.setup_stdout()

    def say(msg=""):
        C.log("W18 E8I | %s" % msg)

    R = {"started": C.iso(), "canonical": CANONICAL, "tiers": TIERS}
    say("pid=%s engine=%s"
        % (os.getpid(),
           C.attempt("ver", lambda: unreal.SystemLibrary.get_engine_version(), "?")))

    verdict = "FAIL"
    try:
        mod = load_canonical()
    except Exception as exc:                                    # noqa: BLE001
        R["error"] = "canonical module failed to load: %s: %s" % (
            type(exc).__name__, str(exc)[:400])
        say(R["error"])
        C.write_json(OUT_JSON, R)
        C.log("W18 E8 IMPORT VERDICT: FAIL")
        C.log("W18 E8 IMPORT DONE")
        return R

    R["canonical_mode_file"] = str(getattr(mod, "MODE", "?"))
    say("W18 E8 CANONICAL MODE_file=%s entry=main(mode=\"execute\")"
        % R["canonical_mode_file"])
    # The file is NOT edited. main(mode="execute") does not read MODE -- the
    # MODE guard gates the CLI --execute flag only (:1696-1706) -- but setting
    # the module global records the run as a REAL one for anything that reads
    # the module state, and matches the header's "Set MODE = REAL" contract.
    if getattr(mod, "MODE", None) != "REAL":
        mod.MODE = "REAL"
        say("W18 E8 CANONICAL MODE_runtime=REAL (module global set in memory; "
            "the canonical file is untouched)")
    R["canonical_mode_runtime"] = str(getattr(mod, "MODE", "?"))
    R["artifacts_before"] = artifacts(mod, say, "before")

    try:
        P, roster_rows = preconditions(mod)
    except Exception as exc:                                    # noqa: BLE001
        P, roster_rows = [], 0
        R["error"] = "precondition check raised: %s: %s" % (
            type(exc).__name__, str(exc)[:400])
        say(R["error"])
    R["preconditions"] = P
    R["roster_rows"] = roster_rows
    for p in P:
        say("W18 E8 PRE %-24s ok=%-5s %s" % (p["label"], p["ok"], p["detail"]))
    pre_ok = bool(P) and all(p["ok"] for p in P)

    res = None
    if pre_ok:
        say("W18 E8 INGEST scope=all-ids-x2-roots roster_rows=%d "
            "lossy_codec=%s lossy_quality=%s"
            % (roster_rows, mod.LOSSY_DEFAULT_CODEC, mod.LOSSY_DEFAULT_QUALITY))
        t0 = time.time()
        try:
            res = mod.main(mode="execute",
                           lossy_codec=mod.LOSSY_DEFAULT_CODEC,
                           lossy_quality=mod.LOSSY_DEFAULT_QUALITY,
                           measure=True)
        except Exception as exc:                                # noqa: BLE001
            # The exact refusal, recorded verbatim: a partial run may have
            # written some assets before this raised (run_import stops at the
            # first failed asset, ingest_audio.py:1390-1400).
            R["refusal"] = "%s: %s" % (type(exc).__name__, str(exc)[:2000])
            say("W18 E8 INGEST REFUSED: %s" % R["refusal"])
        R["ingest_seconds"] = round(time.time() - t0, 3)
    else:
        say("W18 E8 INGEST not started: a precondition is false")

    R["canonical_result"] = res
    R["artifacts_after"] = artifacts(mod, say, "after")
    try:
        pc_err, rows = postcheck(unreal, say)
    except Exception as exc:                                    # noqa: BLE001
        pc_err, rows = {"error": "postcheck raised: %s: %s"
                                 % (type(exc).__name__, str(exc)[:300])}, []
        say(pc_err["error"])
    R["postcheck_error"] = pc_err.get("error")
    R["postcheck"] = rows

    run_ok = (res is not None and int(res.get("refused", -1)) == 0)
    pc_ok = bool(rows) and all(
        r["exists"] and r["loads"]
        and str(r.get("looping")) == str(r["expected_looping"]) for r in rows)
    if pre_ok and run_ok and pc_ok:
        verdict = "PASS"
    say("W18 E8 INGEST accepted=%s refused=%s postcheck=%d/%d"
        % ((res or {}).get("accepted"), (res or {}).get("refused"),
           sum(1 for r in rows if r["exists"] and r["loads"]), len(rows)))

    R["verdict"] = verdict
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)
    C.log("W18 E8 IMPORT VERDICT: %s" % verdict)
    C.log("W18 E8 IMPORT DONE")
    return R


if __name__ == "__main__":
    run()
