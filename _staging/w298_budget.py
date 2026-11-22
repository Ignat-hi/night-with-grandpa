"""w298_budget.py -- retune the cloak's MaxDistance budget, then shoot the same six frames.

WHY, MEASURED IN THIS SESSION (2026-11-22).

The v4 garment was imported and its cloth re-authored by the w296 chain. That re-author ran
`ApplySimulationConstraints` with its C++ DEFAULTS -- `MaxDistanceHighCm = 100.0f`,
`HemMaxDistanceCm = 60.0f` -- and those are the values `ApplyClothMaxDistance`'s own contract
calls the defect: "a hem vertex could sit a metre from its animated position".

Three things agree, and they were produced independently:

  1. THE SUITE went red on `GrandpaNight.Cloth.SimConstraintsAreAuthored`:
       "lod 0: 'MaxDistance' high is 100.00 cm, outside (0, 20.00]"
       "lod 0: the MaxDistance weight map resolves to 60.0 cm at its maximum, outside (0, 12.0]"
     Baseline was 262 found / 261 Success / 1 Fail; this run is 262 / 258 / 4.

  2. THE FRAME. w297 shot blend 0 (skinned garment) and blend 1 (simulated) at three angles.
     a_front is a hooded cloak that covers the body and flares at the hem. b_front is a narrow
     vertical panel with the endoskeleton standing in front of it -- the sheet has left the body.
     blend read back 0.0 and 1.0, so the two frames differ for the intended reason.

  3. THE BUFFER. Authored sim span x/y/z = 108.51 / 63.74 / 131.27 cm. At runtime it measures
     78.15 / 153.07 / 86.43 cm: depth more than doubled, height lost a third, and buf_min z is
     -30.18 cm -- the sheet hangs 30 cm below the feet. That is slack being spent, and 100 cm is
     the slack it was given.

THE PREVIOUS SESSION ALREADY MEASURED THIS AND LEFT THE REPAIR UNWIRED. The test comment at
`Tests/GNClothAssetTests.cpp:3758-3769` (2026-11-16, w271/w272) records: at 0..100 the lower
garment tears into three ragged rows of comb teeth; at 0..12 those rows are gone. It then relaxed
the assertion to a BOUND rather than a literal, with the note "a literal here would have made the
suite DEMAND the tearing configuration". `_staging/w272_maxdistance.py` proves the fix at
LOW=0, HIGH=12. What was never done is changing the C++ default, so every re-author restores the
defect -- which is exactly what happened today.

WHAT THIS DOES. Applies `ApplyClothMaxDistance(asset, 0, 12)` -- the proven configuration -- saves,
then hands off to w298_cape.py, which is w297_cape.py with only its report and frame names
changed, so the before/after share one instrument and one camera.

Writes _staging/w298_budget.json, then _staging/w298_cape.json and Saved/shots/w298_*.png.
"""

import json
import runpy
import traceback

import unreal

REPORT = r"E:/GNight/_staging/w298_budget.json"
ASSET = "/Game/GN_Character/CA_GN_Cloak"
LOW_CM = 0.0
HIGH_CM = 12.0

R = {"phase": "start", "low_cm": LOW_CM, "high_cm": HIGH_CM, "errors": []}


def save():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
    except Exception:
        pass


def L(m):
    unreal.log("[w298] " + str(m))


def stage(name, fn):
    R["phase"] = name
    save()
    L("=== " + name)
    try:
        out = fn()
        R[name] = out
        L("=== %s ok" % name)
        return True
    except Exception:
        R["errors"].append("%s: %s" % (name, traceback.format_exc()[-1500:]))
        L("=== %s RAISED" % name)
        save()
        return False


def census(tag):
    def _run():
        text = str(unreal.GNClothAuthorLibrary.census_cloth_asset(ASSET))
        keep = [ln for ln in text.split("\n") if "maxdistance" in ln.lower() or "tethers" in ln.lower()]
        L("CENSUS %s :: %s" % (tag, " | ".join(keep)[:700]))
        return " | ".join(keep)[:1500]
    return _run


def apply_budget():
    # MEASURED 2026-11-22: the UFUNCTION declares four parameters
    # (`GNClothCollectionAuthor.h:398-402`) but the `FString& Failures` out-param is not
    # exposed to Python, so `apply_cloth_max_distance()` takes at most 3. Passing four
    # raises `TypeError: ... takes at most 3 arguments (4 given)` -- which is what this
    # script did on its first run, and `_staging/w272_maxdistance.py:225-228` carries the
    # same two-step. The struct return carries the verdict.
    try:
        res = unreal.GNClothAuthorLibrary.apply_cloth_max_distance(ASSET, LOW_CM, HIGH_CM, "")
    except TypeError:
        res = unreal.GNClothAuthorLibrary.apply_cloth_max_distance(ASSET, LOW_CM, HIGH_CM)
    R["apply"] = str(res)
    L("APPLY :: %s" % str(res)[:1200])
    if "passed: True" not in str(res):
        raise RuntimeError("ApplyClothMaxDistance did not pass: " + str(res)[:600])
    return True


save()
if not stage("census_before", census("before")):
    R["phase"] = "failed"
    save()
    raise SystemExit(1)

if not stage("apply", apply_budget):
    R["phase"] = "failed"
    save()
    raise SystemExit(1)

if not stage("census_after", census("after")):
    R["phase"] = "failed"
    save()
    raise SystemExit(1)

stage("save", lambda: str(unreal.EditorAssetLibrary.save_asset(ASSET, False)))

R["phase"] = "shoot"
save()
L("handing off to w298_cape.py")
runpy.run_path(r"E:/GNight/_staging/w298_cape.py", run_name="__main__")
R["phase"] = "done"
save()
L("DONE")
