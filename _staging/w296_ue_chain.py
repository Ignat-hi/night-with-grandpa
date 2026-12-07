"""w296_ue_chain.py -- run the three Unreal steps of the v4 import in one editor launch.

WHY ONE LAUNCH. Each editor boot is minutes, and w209/w185/w232 are sequential by necessity:
the cloth asset must be re-authored from the new sheet BEFORE the mesh that will wear it is
reimported, and the render mapping must be rebound AFTER the section's vertex count changes.
Three boots would be three chances to leave the project half-migrated with no record of which step
landed; one process means either the whole chain ran or it did not.

runpy, not exec: each script keeps its own module namespace, so their globals cannot collide.

The suite is the authority on whether this made the cloth worse -- this only lands the assets, and
each step's own gates are read back into the report rather than trusted.

Writes _staging/w296_ue_chain.json with phase / step / per-step verdict.
"""

import json
import runpy
import traceback

import unreal

OUT = r"E:\GNight\_staging\w296_ue_chain.json"

STEPS = [
    ("author_cloth", r"E:/GNight/_staging/w209_author.py",
     r"E:\GNight\_staging\w209_author.json"),
    ("reimport_mesh", r"E:/GNight/_staging/w185_reimport.py",
     r"E:\GNight\_staging\w185_reimport.json"),
    ("rebind", r"E:/GNight/_staging/w232_rebind.py",
     r"E:\GNight\_staging\w232_rebind.json"),
]

R = {"phase": "running", "step": None, "steps": {}, "errors": []}


def L(m):
    unreal.log("[w296] " + str(m))


def save():
    with open(OUT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


save()
L("chain start")

for name, script, report in STEPS:
    R["step"] = name
    L("=== %s : %s ===" % (name, script))
    rec = {"script": script, "report": report}
    try:
        runpy.run_path(script, run_name="__main__")
        rec["ran"] = True
    except SystemExit as e:
        rec["ran"] = True
        rec["system_exit"] = str(e)
    except Exception:
        rec["ran"] = False
        rec["exception"] = traceback.format_exc()[-1500:]
        R["errors"].append(name + ": " + rec["exception"][-300:])
        L("RAISED " + rec["exception"][-500:])
    # read the step's own report back, so the chain records what the step CLAIMED
    try:
        with open(report) as fh:
            sub = json.load(fh)
        rec["report_phase"] = sub.get("phase")
        rec["report_errors"] = sub.get("errors")
        rec["report_verdict"] = sub.get("verdict")
        rec["report_blocking"] = sub.get("blocking")
        if name == "rebind":
            rec["stages"] = {
                str(k): (v.get("passed") if isinstance(v, dict) else v)
                for k, v in (sub or {}).items() if isinstance(v, dict) and "passed" in v
            }
            # the surfaces stage is the mirror/identity instrument from w167 -- surface it here so
            # it is impossible to read this report and miss it
            for k, v in (sub or {}).items():
                if isinstance(v, dict) and "stages" in v:
                    rec["surfaces_stages"] = [
                        {"stage": s.get("stage"), "passed": s.get("b_passed"),
                         "notes": (s.get("notes") or "")[:300], "numbers": s.get("numbers")}
                        for s in (v.get("stages") or [])
                    ]
    except Exception as e:
        rec["report_unreadable"] = str(e)[:300]
        L("report unreadable: " + rec["report_unreadable"])
    R["steps"][name] = rec
    save()
    L("%s done ran=%s phase=%s errors=%s" % (name, rec.get("ran"), rec.get("report_phase"),
                                             str(rec.get("report_errors"))[:200]))

R["phase"] = "done" if not R["errors"] else "failed"
save()
L("chain %s errors=%d" % (R["phase"], len(R["errors"])))
