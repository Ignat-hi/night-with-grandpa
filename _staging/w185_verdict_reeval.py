"""w185_verdict_reeval.py -- re-evaluate the EXISTING w185 reimport run with the corrected gate.

WHY THIS EXISTS. `w185_reimport.json` reports `root_scale_is_one: False` and `all_ok: False`, and
that is wrong in a way worth naming precisely rather than overwriting:

  `ref_pose_scan()` reads `mesh.get_editor_property("skeleton")` -- the USkeleton ASSET -- and then
  `rs.get_editor_property("bone_tree")`. In 5.8 each element of that array is an `FBoneNode` whose
  members are name / parent_index / translation_retargeting_mode. There is no `transform` member, so
  both scans (before and after) returned
        "BoneNode: Failed to find property 'transform' for attribute 'transform' on 'BoneNode'"
  and `bones_scale_not_one` was simply ABSENT. The gate then evaluated `None == 0` as False.

This is the project's repeated failure mode: an instrument that could not read its input, read as a
property of the world. The measurement that DOES describe the mesh inline ref pose is the sync's own
stage output, which is computed in C++ off the asset the sync repaired -- and it is already in the
report as a string, because the struct was stringified unparsed:

    (Stage="before", ..., Numbers=(("bones_with_scale_not_one", 1.000000),
                                   ("root_scale_x", 100.000000), ...))
    (Stage="after",  ..., Numbers=(("bones_with_scale_not_one", 0.000000),
                                   ("root_scale_x", 1.000000), ...))

Same instrument, 100 -> 1.0. That is what makes the gate load-bearing rather than decorative: it is
the same code path that saw the damage before the sync and saw none after it.

This script does NOT touch the asset and does NOT re-run the import. It parses the run's own record
and writes `_staging/w185_verdict.json` with the corrected rule and its provenance.

Run: python _staging/w185_verdict_reeval.py
"""

import json
import re

SRC = r"E:/GNight/_staging/w185_reimport.json"
OUT = r"E:/GNight/_staging/w185_verdict.json"


def parse_stages(text):
    """Pull Stage/bPassed/Numbers out of the stringified GNClothAuthorResult."""
    stages = {}
    for chunk in text.split('(Stage="')[1:]:
        name = chunk.split('"', 1)[0]
        passed = None
        m = re.search(r"bPassed=(True|False)", chunk)
        if m:
            passed = (m.group(1) == "True")
        nums = {}
        block = re.search(r"Numbers=\((.*?)\),Notes=", chunk, re.S)
        if block:
            for k, v in re.findall(r'\("([A-Za-z0-9_]+)",\s*(-?[\d.]+)\)', block.group(1)):
                nums[k] = float(v)
        stages[name] = {"passed": passed, "numbers": nums}
    return stages


def main():
    with open(SRC, "r") as f:
        R = json.load(f)
    steps = R.get("steps") or {}
    text = steps.get("sync_return") or ""
    stages = parse_stages(text)
    after = stages.get("after") or {}
    before = stages.get("before") or {}
    an, bn = after.get("numbers") or {}, before.get("numbers") or {}

    old = R.get("verdict") or {}
    new = dict(old)
    root_ok = (an.get("bones_with_scale_not_one") == 0.0 and
               abs(float(an.get("root_scale_x", 0.0)) - 1.0) < 1e-4)
    new["root_scale_is_one"] = root_ok
    new["ref_pose_scan_usable"] = not bool((steps.get("ref_pose_after") or {}).get("error"))
    new["sync_stages_all_passed"] = all((s.get("passed") is True) for s in stages.values()) if stages else None
    gate_keys = [k for k, v in new.items()
                 if isinstance(v, bool) and k not in ("ref_pose_scan_usable", "all_ok")]
    # `ref_pose_scan_usable` is a statement about the INSTRUMENT, not about the asset: it is
    # False precisely because that scan cannot read its input in 5.8, which is why the gate now
    # reads the sync stages instead. Letting it vote would make the verdict depend on a probe
    # that is known-broken, which is the failure this file exists to correct.
    new["all_ok"] = all(new[k] is True for k in gate_keys)

    evidence = {
        "source_report": SRC,
        "sync_stages_parsed": stages,
        "before_stage": {"bones_with_scale_not_one": bn.get("bones_with_scale_not_one"),
                         "root_scale_x": bn.get("root_scale_x")},
        "after_stage": {"bones_with_scale_not_one": an.get("bones_with_scale_not_one"),
                        "root_scale_x": an.get("root_scale_x")},
        "ref_pose_scan_after_error": (steps.get("ref_pose_after") or {}).get("error"),
        "why_changed": ("root_scale_is_one now reads the sync's C++ 'after' stage, which measures the "
                        "MESH inline ref pose the sync repairs. The previous value came from "
                        "ref_pose_scan(), whose input (USkeleton.bone_tree) has no 'transform' member "
                        "in 5.8, so it returned an error and its key was absent; None == 0 -> False."),
    }

    print("[w185] stages parsed: %s" % ", ".join(sorted(stages.keys())))
    print("[w185] before: root_scale_x=%s bones_not_one=%s"
          % (bn.get("root_scale_x"), bn.get("bones_with_scale_not_one")))
    print("[w185] after : root_scale_x=%s bones_not_one=%s"
          % (an.get("root_scale_x"), an.get("bones_with_scale_not_one")))
    print("[w185] ref_pose_scan error: %s"
          % ((steps.get("ref_pose_after") or {}).get("error"),))
    print("[w185] gates: %s" % json.dumps({k: new[k] for k in gate_keys}, default=str))
    print("[w185] all_ok: %s -> %s" % (old.get("all_ok"), new["all_ok"]))

    with open(OUT, "w") as f:
        json.dump({"verdict_old": old, "verdict_new": new, "evidence": evidence,
                   "note": "Offline re-evaluation of an existing run. No asset was touched."},
                  f, indent=1, default=str)
    print("[w185] wrote " + OUT)


main()
