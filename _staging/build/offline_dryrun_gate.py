# -*- coding: utf-8 -*-
r"""offline_dryrun_gate.py -- exercise eyes_flicker_gate_e4_pie.py's PURE helpers outside the editor.

WHY THIS FILE EXISTS
    The first PIE run of the gate crashed at a format string, and the second crashed 25 minutes
    into an O(n^2) crop, and both were found only by spending an editor cycle.  Phases A-F
    (map assert, KeepPythonScriptAlive, MCP, PIE start, threat find, face-azimuth derivation,
    camera read-back, light) are proven by NightWithGrandpa.log and involve MCP and PIE, which
    cannot be faked.  Everything AFTER the reference capture is pure Python on a PNG blob, and all
    of it can be run here against the frame the real run already captured.

    It stubs the two modules the gate imports at module scope and then executes the gate's source
    with __name__ set to something other than __main__, so the H.drive(run()) call at the bottom
    never fires and only the helper functions come into existence.

    A crash here costs 3 seconds instead of 4 minutes.
"""
import os
import sys
import time
import types

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import capture_eyes_gate_towerhome as H  # noqa: E402

u = types.ModuleType("unreal")
u.log = lambda m: None
sys.modules["unreal"] = u
H.U = types.SimpleNamespace(log=lambda m: None)

GATE = r"E:\GNight\_staging\build\eyes_flicker_gate_e4_pie.py"
PNG = r"E:\GNight\Research\evidence\eyes_flicker_e4_pie\pie_az000_face.png"
TMP = r"C:\Users\Ignat\AppData\Local\Temp\opencode\croptest"
os.makedirs(TMP, exist_ok=True)

src = open(GATE, encoding="utf-8").read()
# Strip the trailing H.drive(run()) bootstrap: this harness only wants the helper functions, and
# drive() registers a slate callback and fails noisily against the stubbed unreal.
marker = "\ntry:\n    # H.drive is NON-BLOCKING"
if marker in src:
    src = src[:src.index(marker)] + "\n"
else:
    src = src.replace("\ntry:\n    H.drive(run()", "\nif False:\n    H.drive(run()")
mod = types.ModuleType("gate")
mod.__name__ = "gate_under_test"
exec(compile(src, GATE, "exec"), mod.__dict__)
print("gate source executed; helpers:", sorted(
    n for n in ("detect_eye_pair", "measure", "c1_verdict", "c4_verdict", "stats_of",
                "run_series", "xf_at") if hasattr(mod, n)))

import png_fastpath as F  # noqa: E402

blob = open(PNG, "rb").read()
print("frame: %dx%d, %d bytes" % (F.parse(blob)[0], F.parse(blob)[1], len(blob)))

# --- the geometry block, verbatim from run() ------------------------------------------------------
pair = mod.detect_eye_pair(blob)
print("\ndetect_eye_pair OK: box %s  p50=%.3f p99=%.2f max=%.2f"
      % (pair["box"], pair["box_p50_255"], pair["box_p99_255"], pair["box_max_255"]))
bx0, by0 = pair["box"][0], pair["box"][1]
right_eye = None
for lvl in ("0.75", "0.60"):
    cl = F.cluster_blobs(pair["levels"][lvl]["blobs"])
    if cl:
        right_eye = [round(cl[0]["cx"] + bx0, 1), round(cl[0]["cy"] + by0, 1)]
        print("    right eye (lobes clustered) from the %s level: (%.1f, %.1f)  px=%d"
              % (lvl, right_eye[0], right_eye[1], cl[0]["px"]))
        break
left_eye = None
for lvl in ("0.60", "0.75"):
    cl = F.cluster_blobs(pair["levels"][lvl]["blobs"])
    for c in cl[1:]:
        d = ((c["cx"] + bx0) - right_eye[0]) ** 2 + ((c["cy"] + by0) - right_eye[1]) ** 2
        if 10.0 < d ** 0.5 < 90.0 and abs(c["cy"] + by0 - right_eye[1]) <= 8.0:
            left_eye = [round(c["cx"] + bx0, 1), round(c["cy"] + by0, 1)]
            print("    left eye (lobes clustered) from the %s level: (%.1f, %.1f)  px=%d"
                  % (lvl, left_eye[0], left_eye[1], c["px"]))
            break
    if left_eye is not None:
        break
print("  cluster count at 0.60: %d" % len(F.cluster_blobs(pair["levels"]["0.60"]["blobs"])))
mid = ((right_eye[0] + left_eye[0]) / 2.0, (right_eye[1] + left_eye[1]) / 2.0)
sep = ((right_eye[0] - left_eye[0]) ** 2 + (right_eye[1] - left_eye[1]) ** 2) ** 0.5
print("    midpoint (%.1f, %.1f)   separation %.2f px = %.2f cm at 0.1135 cm/px"
      % (mid[0], mid[1], sep, sep * 0.1135))
print("    (the verdict doc measured ~37 px / 4.2 cm; a blob-wise locator gave 28.4 px / 3.2 cm)")

PR = 30
pair_rect = (int(round(mid[0] - PR)), int(round(mid[1] - PR)), 60, 60)
on_rect = (int(round(right_eye[0] - 5)), int(round(right_eye[1] - 3)), 10, 6)
print("\n  pair_rect  %s" % (pair_rect,))
print("  on_eye_rect %s" % (on_rect,))
pm = mod.measure(blob, pair_rect)
om = mod.measure(blob, on_rect)
print("  pair   c1=%.4f c4=%s  min/max=%.4f  clip=%d  mean=%.4f"
      % (pm["c1"], pm["c4"], pm["min_over_max"], pm["clipped_px"], pm["lum_mean_255"]))
print("  on_eye c1=%.4f c4=%s  min/max=%.4f  clip=%d  mean=%.4f"
      % (om["c1"], om["c4"], om["min_over_max"], om["clipped_px"], om["lum_mean_255"]))
print("  c1_verdict(pair)  %s" % (mod.c1_verdict(pm["c1"]),))
print("  c4_verdict(pair)  %s" % (mod.c4_verdict(pm["c4"]),))

# --- the crops, at exactly the sizes the gate uses -------------------------------------------------
print("\n  crops:")
for name, r, sc, g in (("head_x6", (663, 331, 200), 6, 1.0),
                       ("head_x6_gain3", (663, 331, 200), 6, 3.0),
                       ("eyerow_x10", (int(right_eye[0]) - 45, int(right_eye[1]) - 12, (90, 24)),
                        10, 1.0),
                       ("patch_x8", (pair_rect[0], pair_rect[1], (60, 60)), 8, 1.0)):
    t = time.time()
    p = F.write_magnified(blob, r[0], r[1], r[2], sc, os.path.join(TMP, "gate_" + name + ".png"), g)
    w, h = F.parse(open(p, "rb").read())[:2]
    print("    %-16s out %4dx%-4d  %.3f s  %d B" % (name, w, h, time.time() - t,
                                                   os.path.getsize(p)))

# --- run_series + stats_of, on a SYNTHETIC 16-sample series --------------------------------------
# The blobs are the SAME frame repeated, so a flat series is the honest expectation here; what this
# proves is that the two functions run, that the arithmetic does not raise, and what a flat series
# reports.  It is NOT evidence about the material.
rows = []
t0 = time.time()
for i in range(16):
    rows.append((blob, t0 + i * 1.15, 0.64))
r = mod.run_series(rows, on_rect, "A_on_eye", 0.5)
st = mod.stats_of(r)
print("\n  stats_of on a FLAT 16-sample series (expected: c1 ~0, 'dead LED' FAIL):")
print("    n=%d  c1=%s  verdict=%s  turning_points=%d"
      % (st["n"], st["c1_breathing"], st["c1_verdict"], st["turning_points"]))
print("    c4 from frames = %s  verdict %s" % (st["c4_from_frames_max_over_min"],
                                               st["c4_verdict"]))
print("    clipped px moved=%s (%d..%d)   eye peak moved=%.4f   patch mean spread=%.4f"
      % (st["clipped_px_moved"], st["clipped_px_min"], st["clipped_px_max"],
         st["eye_peak_moved"], st["patch_mean_spread_255"]))

# and a SYNTHETIC luminance ramp, pushed straight through the same arithmetic stats_of uses, to
# prove the MOVING branch reports differently from the flat branch above.
base = mod.measure(blob, on_rect)["lum60_norm"]
vals = [base * (1.0 + 0.30 * ((-1) ** i)) for i in range(16)]
mn, mx = min(vals), max(vals)
mean = sum(vals) / len(vals)
deltas = [vals[i + 1] - vals[i] for i in range(15)]
turns, prev = 0, 0
for d in deltas:
    s = (d > 0) - (d < 0)
    if s != 0 and prev != 0 and s != prev:
        turns += 1
    if s != 0:
        prev = s
c1 = (mx - mn) / mean
print("\n  synthetic +-30%% ramp through the SAME arithmetic:")
print("    c1=%.5f -> %s   turning_points=%d -> %s"
      % (c1, mod.c1_verdict(c1)[0], turns, "PASS" if turns >= 2 else "FAIL"))
print("    c4 max/min = %.5f -> %s" % (mx / mn, mod.c4_verdict(mx / mn)[0]))

print("\nOFFLINE DRY RUN OF PHASES G-END: NO EXCEPTIONS")
