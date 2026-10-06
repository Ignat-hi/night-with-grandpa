r"""w4_emissive_baseline.py -- W4's own first-hand baseline for the emissive crest.

WHY A WRAPPER AND NOT THE GATE'S OWN FLAGS
===========================================
emissive_headroom_gate_v43.py supports `--out` and `--samples` (parse_argv, :841-873), but
-ExecutePythonScript forwards NEITHER argv NOR the environment into the script -- recorded at
_staging/launch_eyes_flicker_e4.ps1:12. So a flag on the -ExecutePythonScript string may
never reach sys.argv, and a flag that silently does nothing is the same species as the
truncated -ExecCmds in AGENTS.md 3 trap 5b: a run that looks configured and is not.

So this wrapper sets the gate's module-level ARGS DIRECTLY, in Python, and raises the sample
count to satisfy the brief's "N>=30 frames". No argv, no flag, nothing to be swallowed.

WHAT THIS RUN IS, AND WHAT IT DELIBERATELY IS NOT
=================================================
It is a BASELINE at the SHIPPED value. It does NOT pass --apply, so:
  * NO .uasset is written. GN_Face.uasset must come out of this byte-identical, and that is
    itself part of the receipt.
  * the crest is measured where the material actually ships.

THE CAMERA IS FIXED AND STATED, which the brief requires
========================================================
Gate :1862 sets  location = threat_live_location + (190.0, 0.0, 24.0) cm  -- 190 cm out on
+X, 24 cm up, from the antagonist's LIVE position -- and re-issues it through `before_sample`
every sample (gate :1628-1646, "Re-aiming per sample keeps the face centred"). So the rig is
ONE camera definition, re-aimed at a moving actor, which is what makes the measurement valid
when he walks. Stated here so the number cannot be compared against a differently-framed one:
the brief warns that a prior lane read 72.6 where another read 251 purely from framing.

Also recorded, because it is the reconciling fact for that discrepancy: the gate samples the
on-eye core (an 8x6 px rect centred on the located eye) but also reports `frame` statistics
for the surrounding region. Those two numbers differ by ~170 levels, and conflating them is
what produced "coreMax 251, clipped_px=1".
"""

import json
import os
import sys

GATE = r"E:/GNight/_staging/build/emissive_headroom_gate_v43.py"
RECEIPT = r"E:/GNight/_staging/build/w4_emissive_baseline.json"
SAMPLES = 34          # brief requires N >= 30; the gate's own default is 26

# ---- load the gate as a MODULE, not as __main__, so it does not auto-run -----------------
src = open(GATE, "r", encoding="utf-8").read()
G = {"__name__": "w4_gate_not_main", "__file__": GATE}
exec(compile(src, GATE, "exec"), G)          # noqa: S102 - deliberate: this IS the loader

unreal = G["unreal"]
H = G["H"]

# ---- set ARGS in Python. No argv involved, so nothing can be silently dropped. -----------
G["ARGS"]["out"] = RECEIPT
G["ARGS"]["samples"] = SAMPLES
G["ARGS"]["sweep"] = False        # measure the transfer at the shipped value only
G["ARGS"]["apply"] = None         # in-memory material override: explicitly OFF
G["ARGS"]["selftest"] = False

H.say("w4 baseline: out=%s samples=%d apply=%r sweep=%r"
      % (RECEIPT, SAMPLES, G["ARGS"]["apply"], G["ARGS"]["sweep"]))
H.say("w4 baseline: camera is FIXED at threat_live + (190, 0, 24) cm and re-aimed per sample "
      "(gate :1862, :1628-1646). Region = on-eye core 8x6 px rect, located per sample.")


def run():
    yield from G["main"]()


try:
    H.drive(run(), tag="w4_emissive_baseline")
except Exception as exc:                        # noqa: BLE001 - reported, never swallowed
    H.say("FATAL: %s: %s" % (type(exc).__name__, exc))
    raise

if not os.path.exists(RECEIPT):
    H.say("FATAL: no receipt at %s -- the run proved nothing." % RECEIPT)
    sys.exit(2)

with open(RECEIPT, "r", encoding="utf-8") as fh:
    r = json.load(fh)

H.say("w4 baseline DONE: %s" % RECEIPT)
for k in ("shipped_E", "crest_coreMax", "crest_bright_mean", "clipped_px_total",
          "crest_below_ceiling", "frame_max", "criterion_1_verdict"):
    if k in r:
        H.say("  %-24s = %s" % (k, r[k]))