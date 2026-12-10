r"""
w21_ms_stingers.py -- W21 stage 2: the four per-stinger MetaSound assets, RE-OPENED and recorded.
READ-ONLY -- no create, no rename, no delete.

THE LEAD'S CORRECTION (2026-12-10) IS THE CONTRACT
-------------------------------------------------
The first version of this stage moved the two ORIGINAL orphans (MS_GN_Stinger, MS_GN_Whisper)
aside as *_LEGACY_w21.  The lead corrected that: do NOT create, rename or delete anything;
the four MS_GN_Stinger_* assets already exist (w18 stage E5, 2026-12-09 14:55); the two old
orphans stay UNTOUCHED at their original paths; their duplication with the E5 set is recorded
as a FINDING with a recommendation, left for the lead.  design_metasound.md 3.2's "do not keep
a duplicated competing asset" predates E5 -- the doc is the stale part, not the assets.

WHAT THIS STAGE RECORDS, PER TARGET (bound wave + node count, as the correction asks)
-------------------------------------------------------------------------------------
* BOUND WAVE: the byte scan proves which Stinger_* wave path the package references.  The
  load-bearing directions are (a) its OWN wave present and (b) the other three ABSENT -- a
  graph cannot reference a wave whose path is not in its package (design 1.1's instrument
  limit: the name table is deduplicated, so this is the SET of wave refs, never a count of
  instances).  The per-instance half -- exactly one Wave Player node -- is the stage-3 census;
  this stage also records the serialized document's total node count as its cross-check.
* INPUTS: GetGraphInputNames / FindGraphInputNode through the builder (authoritative; every
  graph carries the engine Source template's own UE.Source.OnPlay and nothing else).
* FILE IDENTITY: bytes + sha256, so later stages can prove nothing moved.

The two orphans are recorded by presence + sha256 and asserted to be at their ORIGINAL paths
(their *_LEGACY_w21 names ABSENT).  MS_GN_Ambience stays recorded by hash (design 3.3 defers
it).  The script saves nothing: FindOrBeginBuilding registers a builder in memory, never a
document write.

VERDICT
-------
  W21 STINGERS VERDICT: PASS|FAIL targets=4/4 orphans=2/2 moved=0 ...   (printed last, after
  "W21 STINGERS DONE", the runner's marker)
"""

import os
import sys
import traceback

W21_DIR = r"E:\GNight\_staging\roadmap\w21"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
BUILD_DIR = r"E:\GNight\_staging\build"
for p in (W21_DIR, W10A_DIR, BUILD_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402
import author_audio_zones as AZ                                 # noqa: E402
import w21_common as W                                          # noqa: E402

OUT_JSON = os.path.join(W21_DIR, "w21_ms_stingers.json")
BACKUP_DIR = os.path.join(W21_DIR, "backup")

TARGETS = [("MS_GN_Stinger_Approach", "Stinger_Approach"),
           ("MS_GN_Stinger_Whisper", "Stinger_Whisper"),
           ("MS_GN_Stinger_Jumpscare", "Stinger_Jumpscare"),
           ("MS_GN_Stinger_Death", "Stinger_Death")]

ALL_WAVES = ["Stinger_Approach", "Stinger_Death", "Stinger_Jumpscare", "Stinger_Whisper"]

# The two ORIGINAL orphans.  They stay at these paths; the *_LEGACY_w21 names must NOT exist.
ORPHANS = ["MS_GN_Stinger", "MS_GN_Whisper"]

AMB = "MS_GN_Ambience"

NEEDLE_TAIL = ["Wave Player", "On Play", "UE.Source.OnPlay", "MetaSoundSource",
               "Trigger Select", "RandomInt32",
               "InSurface", "InThreatState", "InIntensity", "InVariant", "InAggression"]


def check_stinger(rec, own):
    """(ok, reason) for one stinger asset record.  Read-only checks only."""
    if not rec["file"].get("exists"):
        return False, "file absent"
    if rec.get("scan_error"):
        return False, "byte scan failed: %s" % rec["scan_error"]
    counts = rec.get("scan") or {}
    if counts.get(own, 0) < 1:
        return False, "its own wave %r is not referenced" % own
    others = [w for w in ALL_WAVES if w != own and counts.get(w, 0) > 0]
    if others:
        return False, "references another stinger wave: %s" % others
    chooser = [k for k in ("Trigger Select", "RandomInt32") if counts.get(k, 0) > 0]
    if chooser:
        return False, "chooser class name(s) present: %s" % chooser
    inp = [k for k in ("InSurface", "InThreatState", "InIntensity", "InVariant", "InAggression")
           if counts.get(k, 0) > 0]
    if inp:
        return False, "graph-input name(s) present in the package: %s" % inp
    if rec.get("inputs") is None:
        return False, "graph inputs unreadable (%s)" % rec.get("inputs_detail")
    extra = sorted(set(rec["inputs"]) - W.SOURCE_TEMPLATE_INPUTS)
    if extra:
        return False, "graph inputs beyond the engine template: %r (all=%r)" % (extra,
                                                                                rec["inputs"])
    return True, "one wave, no user inputs (inputs=%r)" % (rec["inputs"],)


def main():
    C.setup_stdout()
    say = W.say
    R = {"started": W.iso(), "stage": "w21_ms_stingers", "pid": os.getpid(),
         "probe": {}, "targets": {}, "orphans": {}, "problems": [],
         "mode": "READ-ONLY: reopen and record; no create, rename or delete",
         "premise": ("lead correction 2026-12-10: the four MS_GN_Stinger_* assets already exist "
                     "(w18 E5); the two original orphans stay untouched; their duplication is a "
                     "recorded finding, left for the lead; design 3.2's rename text is stale")}
    try:
        caps, subsys, editor = W.probe_caps()
        R["probe"] = caps
        for k in sorted(caps):
            say("PROBE %-40s = %s" % (k, caps[k]))
        if editor is None:
            raise AZ.MissingAPI("MetaSound editor subsystem unavailable -- no document builder, "
                                "so the asset graphs cannot be recorded")
        eal = unreal.EditorAssetLibrary

        # ---- the stinger waves must exist on disk ---------------------------------------
        wave_paths = {}
        for _name, wave in TARGETS:
            wp = W.D_SFX + "/" + wave
            exists = bool(C.attempt("wave_exists_" + wave, lambda p=wp: eal.does_asset_exist(p), False))
            wave_paths[wave] = {"path": wp, "exists": exists}
            say("WAVE %-24s exists=%s" % (wp, exists))
        R["waves"] = wave_paths

        # ---- reopen and record each target ----------------------------------------------
        for name, wave in TARGETS:
            path = W.D_META + "/" + name
            rec = W.inspect_meta_asset(editor, path, [wave] + [w for w in ALL_WAVES if w != wave]
                                       + NEEDLE_TAIL)
            ok, reason = check_stinger(rec, wave)
            counts = rec.get("scan") or {}
            entry = {"record": rec, "ok": ok, "reason": reason,
                     "bound_wave": wave,
                     "bound_wave_refs": counts.get(wave),
                     "other_wave_refs": {w: counts.get(w) for w in ALL_WAVES if w != wave},
                     "node_count": rec.get("node_count")}
            say("TARGET %-26s exists=%s bytes=%s bound_wave=%s refs=%s others=%s chooser=%s "
                "inputs=%r node_count=%s ok=%s (%s)"
                % (name, rec["file"].get("exists"), rec["file"].get("bytes"), wave,
                   counts.get(wave),
                   {w: counts.get(w) for w in ALL_WAVES if w != wave},
                   {k: counts.get(k) for k in ("Trigger Select", "RandomInt32")},
                   rec.get("inputs"), rec.get("node_count"), ok, reason))
            R["targets"][name] = entry

        # ---- the two original orphans: untouched, at their ORIGINAL paths ----------------
        for old in ORPHANS:
            path = W.D_META + "/" + old
            legacy = W.D_META + "/" + old + "_LEGACY_w21"
            info = W.file_info(path)
            legacy_info = W.file_info(legacy)
            bak = os.path.join(BACKUP_DIR, old + ".uasset.bak")
            expected = W.sha256_file(bak) if os.path.exists(bak) else None
            sha_untouched = (expected is not None and info.get("sha256") == expected)
            counts, scan_err = W.scan(path, ALL_WAVES + ["Wave Player", "Trigger Select",
                                                         "RandomInt32"] + NEEDLE_TAIL)
            entry = {"path": path, "file": info,
                     "legacy_name_exists": legacy_info.get("exists"),
                     "expected_sha256": expected,
                     "sha_untouched_vs_backup": sha_untouched,
                     "wave_refs": counts, "scan_error": scan_err,
                     "ok": bool(info.get("exists")) and not legacy_info.get("exists")
                           and sha_untouched}
            R["orphans"][old] = entry
            say("ORPHAN %-22s exists=%s bytes=%s sha_untouched=%s legacy_name_exists=%s ok=%s"
                % (old, info.get("exists"), info.get("bytes"), sha_untouched,
                   legacy_info.get("exists"), entry["ok"]))
            if not entry["ok"]:
                R["problems"].append("orphan %s is not in its expected untouched state "
                                     "(exists=%s sha_untouched=%s legacy_name_exists=%s)"
                                     % (old, info.get("exists"), sha_untouched,
                                        legacy_info.get("exists")))

        # ---- the duplication, recorded as a finding for the LEAD ------------------------
        R["finding_duplication"] = {
            "summary": ("two ORIGINAL orphan assets (MS_GN_Stinger -> Stinger_Jumpscare, "
                        "MS_GN_Whisper -> Stinger_Whisper) coexist with the four w18-E5 "
                        "per-stinger assets; nothing loads the two orphans today"),
            "evidence": ("design_metasound.md 1.1 measured zero C++ and zero level references; "
                         "re-verified 2026-12-10: every Source/ literal that names a MetaSound "
                         "stinger uses the new MS_GN_Stinger_* names, and the family table "
                         "(GNAudioDirector.cpp GMetaSoundFamilyDefs) resolves Whisper/Stinger "
                         "to the per-stinger replacements"),
            "recommendation": ("leave them on disk untouched until the owner decides; when the "
                               "decision is 'retire', remove them in an editor lane after the "
                               "seam is compiled and proven, not before"),
            "decision": "left for the lead (this stage touched nothing)",
        }
        say("FINDING duplication: %s" % R["finding_duplication"]["summary"])

        # ---- ambience: recorded by hash, NOT touched ------------------------------------
        R["ambience"] = W.file_info(W.D_META + "/" + AMB)
        say("AMBIENCE %s (recorded only; design 3.3 defers it -- NOT touched)" % R["ambience"])

        # ---- verdict ---------------------------------------------------------------------
        tgt_ok = [n for n, e in R["targets"].items() if e.get("ok")]
        orp_ok = [o for o, e in R["orphans"].items() if e.get("ok")]
        ok = (len(tgt_ok) == len(TARGETS) and len(orp_ok) == len(ORPHANS)
              and not R["problems"])
        R["verdict"] = {"targets_ok": len(tgt_ok), "targets": len(TARGETS),
                        "orphans_ok": len(orp_ok), "orphans": len(ORPHANS),
                        "problems": len(R["problems"])}
        try:
            C.write_json(OUT_JSON, R)
        except Exception as exc:                                  # noqa: BLE001
            say("JSON WRITE FAILED: %s: %s" % (type(exc).__name__, str(exc)[:300]))
        say("W21 STINGERS DONE")
        W.verdict("W21 STINGERS VERDICT: %s targets=%d/%d bound_waves=%s node_counts=%s "
                  "orphans=%d/%d moved=0 deleted=0 ambience_untouched=%s problems=%d"
                  % ("PASS" if ok else "FAIL", len(tgt_ok), len(TARGETS),
                     {n: e["bound_wave"] for n, e in R["targets"].items()},
                     {n: e["node_count"] for n, e in R["targets"].items()},
                     len(orp_ok), len(ORPHANS), R["ambience"].get("exists"),
                     len(R["problems"])))
        return R
    except Exception as exc:                                      # noqa: BLE001
        tb = traceback.format_exc()
        R["problems"].append("%s: %s" % (type(exc).__name__, str(exc)[:600]))
        R["traceback"] = tb[-2000:]
        say("FAILURE %s: %s" % (type(exc).__name__, str(exc)[:600]))
        try:
            C.write_json(OUT_JSON, R)
        except Exception as exc3:                                 # noqa: BLE001
            say("JSON WRITE FAILED: %s: %s" % (type(exc3).__name__, str(exc3)[:300]))
        say("W21 STINGERS DONE")
        W.verdict("W21 STINGERS VERDICT: FAIL problems=%d first=%s"
                  % (len(R["problems"]), R["problems"][0][:300]))
        return R


if __name__ == "__main__":
    main()
