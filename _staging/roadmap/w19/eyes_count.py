# -*- coding: utf-8 -*-
"""
w19_eyes_count.py -- the CS_03 eyes count, offline, over the captured frames.

WHAT THIS IS
------------
The CS_03_Dawn verdict rests on a BY-EYE count over every unique frame of the
cut, against a bar declared before the run.  The authority is
_staging/roadmap/design_cs03.md section 2 (the instrument) and section 5 (the
acceptance), which transcribes the taxonomy from
Research/cs03_render_verification_spec_2026-10-06.md:320-332 and W8_RECEIPT.md
:81-85.  The count itself is a human judgement recorded by script: "The counts
are MINE, from opening every PNG with `read` ... not to compute the label"
(_staging/w22_count.py:10-13, quoted in design_cs03.md section 2.3 item 4).
This script therefore does NOT classify frames.  It:

  1. enumerates the captured PNGs, de-duplicates byte-identical frames
     (design section 2.4 trap 2; w22_analyze.py:97-106 is the precedent), and
     fixes N = the number of UNIQUE frames -- never the number of samples;
  2. reads the hand-authored labels (--labels) and prints one table row per
     unique frame with the label, the author's one-line reason, and the
     recorded evidence a reader can check it against;
  3. computes the bar arithmetic and prints the verdict.

THE METRIC, VERBATIM FROM THE DOCS
----------------------------------
  label     meaning                                                  counted in
  clearly   the hooded figure is unambiguously readable AS A FIGURE  eyes_clearly
  clipped   present but cut by frame edge / beam                     eyes_incl_clipped
  sliver    an antenna or a limb only -- NOT readable as a figure   eyes_incl_slivers
  empty     no part of him                                          counted nowhere

  eyes_clearly      = count(clearly)
  eyes_incl_slivers = count(clearly) + count(clipped) + count(sliver)
  PASS              iff eyes_clearly >= 17 AND eyes_incl_slivers >= 20
                      AND N_unique >= 20

  (design_cs03.md section 2.1 table and section 2.2 bar; the addition
  `clearly + clipped + sliver` is _staging/w22_count.py:76-78, which the design
  cites as the encoding.)

AMBIGUITY, NAMED AND MARKED UNVERIFIED
--------------------------------------
The section 2.1 table puts `clipped` in its own intermediate bucket
`eyes_incl_clipped`, while the bar only names `eyes_incl_slivers`; the encoding
the design cites (w22_count.py:76-78) adds clipped INTO the sliver total.  This
script implements the most literal reading of the cited encoding -- clipped
counts toward eyes_incl_slivers, never toward eyes_clearly -- and prints this
paragraph in its own output.  Whether the author of the 2026-10-06 spec meant
`eyes_incl_clipped` to be a third, unused column or an intermediate sum is
UNVERIFIED; it changes no verdict under either reading, because the bar only
reads the two sums above.

RUN-VALIDITY GATES (design section 5.2) -- a count may not be reported when:
  * the sidecar says the map assertion failed;
  * the cut was not reached or cine_span_s < 10.5;
  * fewer than 20 PNGs were written (the bar is arithmetically unreachable);
  * any cine sample was on the wrong lens (focal 37.225 / fov 35.4, tol 0.05);
  * containment was not proven (threat_loc moved more than 1 cm);
  * the staged hold was not true on every cine sample;
  * fewer than 20 UNIQUE frames exist.
When a gate fails the output says NOT DECIDED and no count is asserted; the raw
totals are still printed for the record.  A missing sidecar is reported as
`validity=UNVERIFIED (no sidecar)`, not as a pass.

CROSS-CHECKS.  Per frame the table carries the threat's expected screen angles
from the capture sidecar (design section 2.4 guard 2 requires a projection
statement for every `empty` label) and, when Pillow is present on the host
interpreter, the frame's mean luma so a blown/black frame is visible without
opening it (section 2.5: name exposure artifacts, never silently drop them).
The full silhouette/luma table is _staging/w22_analyze.py's instrument and the
eye-pair check is _staging/w23_eyes.py's; both are reported BESIDE the count,
never used to compute it (design section 2.3 items 2-3).

USAGE (host Python; this file never imports `unreal`):
  "C:\\Program Files\\Python313\\python.exe" w19_eyes_count.py ^
      --frames E:\\GNight\\_staging\\roadmap\\w19\\shots\\cs03 ^
      --result E:\\GNight\\_staging\\roadmap\\w19\\cs03_reshoot_result.json ^
      --labels E:\\GNight\\_staging\\roadmap\\w19\\cs03_labels.json

LABELS FILE.  Any of these shapes:
  {"RS1_cs03_g000.png": "clearly",
   "RS1_cs03_g001.png": {"label": "sliver", "reason": "antenna only, right edge"}}
  [{"file": "RS1_cs03_g000.png", "label": "clearly", "reason": "..."}]
"""

import argparse
import hashlib
import json
import os
import sys

OUT_DIR_DEFAULT = r"E:\GNight\_staging\roadmap\w19\shots\cs03"
RESULT_DEFAULT = r"E:\GNight\_staging\roadmap\w19\cs03_reshoot_result.json"
LABELS_DEFAULT = r"E:\GNight\_staging\roadmap\w19\cs03_labels.json"
GLOB_PREFIX = "RS1_cs03_"

BAR_CLEARLY = 17
BAR_INCL = 20
MIN_UNIQUE = 20

LABELS = ("clearly", "clipped", "sliver", "empty")

METRIC_DEF = (
    "eyes_clearly = count(clearly); "
    "eyes_incl_slivers = count(clearly) + count(clipped) + count(sliver); "
    "empty counts nowhere; "
    "eyes_incl_clipped = count(clearly) + count(clipped) is reported as an "
    "intermediate only and is NOT read by the bar (design_cs03.md s2.1/s2.2, "
    "w22_count.py:76-78)"
)


def human_label(v):
    if isinstance(v, str):
        return {"label": v.strip().lower(), "reason": ""}
    if isinstance(v, dict):
        return {"label": str(v.get("label", "")).strip().lower(),
                "reason": str(v.get("reason", "") or "")}
    raise ValueError("unsupported label entry: %r" % (v,))


def load_labels(path):
    """-> {filename: {label, reason}}; raises with a usable message."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    out = {}
    if isinstance(raw, list):
        for row in raw:
            if not isinstance(row, dict) or "file" not in row:
                raise ValueError("list label row without 'file': %r" % (row,))
            out[str(row["file"])] = human_label(row)
    elif isinstance(raw, dict):
        for k, v in raw.items():
            out[str(k)] = human_label(v)
    else:
        raise ValueError("labels file is neither a dict nor a list")
    bad = sorted(set(r["label"] for r in out.values()) - set(LABELS))
    if bad:
        raise ValueError("unknown label(s) %s; allowed: %s"
                         % (bad, list(LABELS)))
    return out


def load_result(path):
    if not path or not os.path.exists(path):
        return None, "no sidecar at %s" % path
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh), None
    except Exception as exc:                                    # noqa: BLE001
        return None, "sidecar unreadable: %s: %s" % (type(exc).__name__, exc)


def luma_mean(path):
    """Mean luma via Pillow if the host interpreter has it; else None."""
    try:
        from PIL import Image, ImageStat        # noqa: F401
    except Exception:                                           # noqa: BLE001
        return None
    try:
        with Image.open(path) as im:
            g = im.convert("L")
            return round(float(ImageStat.Stat(g).mean[0]), 1)
    except Exception:                                           # noqa: BLE001
        return None


def dedup(files):
    """Group byte-identical PNGs; keep the FIRST name as the unique frame.

    Returns (unique, duplicates) where unique is a list of
    {file, names, bytes, sha8} and duplicates is {name: kept_name}.
    """
    unique = []
    by_hash = {}
    duplicates = {}
    for f in files:
        with open(f, "rb") as fh:
            raw = fh.read()
        h = hashlib.sha256(raw).hexdigest()
        if h in by_hash:
            kept = by_hash[h]
            kept["names"].append(os.path.basename(f))
            duplicates[os.path.basename(f)] = os.path.basename(kept["file"])
        else:
            rec = {"file": f, "names": [os.path.basename(f)],
                   "bytes": len(raw), "sha8": h[:8]}
            by_hash[h] = rec
            unique.append(rec)
    return unique, duplicates


def sidecar_index(result):
    """basename -> sample record, from the capture sidecar."""
    idx = {}
    for s in (result or {}).get("samples", []):
        shot = s.get("shot")
        if shot:
            idx[os.path.basename(shot)] = s
    return idx


def validity_of(result, err, n_unique):
    """-> (state, reasons, line) where state in {'OK','FAIL','UNVERIFIED'}."""
    if result is None:
        return "UNVERIFIED", ["%s" % err], "no sidecar: %s" % err
    v = result.get("validity") or {}
    if not v:
        return ("UNVERIFIED", ["sidecar has no validity block"],
                "sidecar has no validity block: run validity is unknown")
    reasons = []
    if not v.get("map_ok"):
        reasons.append("map")
    if not v.get("cut_reached"):
        reasons.append("cut-not-reached")
    if (v.get("cine_span_s") or 0.0) < 10.5:
        reasons.append("span=%.2f<10.5" % (v.get("cine_span_s") or 0.0))
    if (v.get("frames_written") or 0) < MIN_UNIQUE:
        reasons.append("frames_written=%s<%d"
                       % (v.get("frames_written"), MIN_UNIQUE))
    if not v.get("lens_all_ok"):
        reasons.append("lens")
    if not v.get("containment_ok"):
        reasons.append("containment=%scm" % v.get("containment_max_dev_cm"))
    if not v.get("staged_all"):
        reasons.append("staged-hold")
    if v.get("cue_refused_line"):
        reasons.append("cue-refused")
    if n_unique < MIN_UNIQUE:
        reasons.append("unique=%d<%d" % (n_unique, MIN_UNIQUE))
    if reasons:
        return "FAIL", reasons, "sidecar validity gates failed: " + ", ".join(reasons)
    return "OK", [], "sidecar validity gates met"


def fmt_screen(s):
    sc = (s or {}).get("threat_screen")
    if not sc:
        return "-", "-"
    return ("%+.1f/%+.1f" % (sc.get("az_deg", 0.0), sc.get("el_deg", 0.0)),
            "yes" if sc.get("on_screen_est") else "no")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="CS_03 eyes count over captured frames (offline; no unreal)")
    ap.add_argument("--frames", default=OUT_DIR_DEFAULT)
    ap.add_argument("--result", default=RESULT_DEFAULT)
    ap.add_argument("--labels", default=LABELS_DEFAULT,
                    help="hand-authored labels JSON; without it the verdict "
                         "is NOT DECIDED (the count is by eye)")
    ap.add_argument("--json-out", default="",
                    help="optional path to write the computed table as JSON")
    args = ap.parse_args(argv)

    print("EYES_COUNT METRIC: %s" % METRIC_DEF)
    print("EYES_COUNT AMBIGUITY: clipped is counted in eyes_incl_slivers per "
          "w22_count.py:76-78; the design's intermediate eyes_incl_clipped "
          "column is NOT read by the bar. This reading is UNVERIFIED against "
          "the spec author's intent and is stated, not hidden.")

    if not os.path.isdir(args.frames):
        print("EYES_COUNT VERDICT: NOT DECIDED reason=no-frames-dir path=%s"
              % args.frames)
        return 2
    files = sorted(os.path.join(args.frames, f) for f in os.listdir(args.frames)
                   if f.startswith(GLOB_PREFIX) and f.lower().endswith(".png"))
    if not files:
        print("EYES_COUNT VERDICT: NOT DECIDED reason=no-frames path=%s"
              % args.frames)
        return 2

    unique, duplicates = dedup(files)
    result, rerr = load_result(args.result)
    idx = sidecar_index(result)
    vstate, vreasons, vline = validity_of(result, rerr, len(unique))
    print("EYES_COUNT VALIDITY: %s (%s)" % (vstate, vline))
    print("EYES_COUNT FRAMES: found=%d unique=%d duplicates=%d"
          % (len(files), len(unique), len(duplicates)))
    for dup, kept in sorted(duplicates.items()):
        print("EYES_COUNT DUPLICATE: %s == %s (byte-identical; counted once)"
              % (dup, kept))

    labels = {}
    if args.labels and os.path.exists(args.labels):
        try:
            labels = load_labels(args.labels)
        except Exception as exc:                                # noqa: BLE001
            print("EYES_COUNT VERDICT: NOT DECIDED reason=labels-unreadable "
                  "err=%s: %s" % (type(exc).__name__, exc))
            return 2
    label_note = ("labels from %s" % args.labels if labels
                  else "no labels file -- the count is by eye and cannot be "
                       "computed by this script (design_cs03.md s2.3)")

    print("")
    print("| # | unique frame | label | reason (author) | t_s | "
          "threat az/el deg | on_screen_est | luma_mean |")
    print("|---|---|---|---|---|---|---|---|")
    rows = []
    missing = []
    for i, rec in enumerate(unique):
        name = rec["names"][0]
        lab = labels.get(name)
        if lab is None:
            # A label written against a duplicate name still applies to the
            # unique frame it collapsed into.
            for alt in rec["names"][1:]:
                if alt in labels:
                    lab = labels[alt]
                    break
        s = idx.get(name) or {}
        azel, onscr = fmt_screen(s)
        lum = luma_mean(rec["file"])
        row = {"n": i, "file": name, "names": rec["names"],
               "sha8": rec["sha8"], "bytes": rec["bytes"],
               "label": (lab or {}).get("label") or "",
               "reason": (lab or {}).get("reason") or "",
               "t": s.get("t"), "threat_screen": s.get("threat_screen"),
               "luma_mean": lum,
               "luma_flag": ("black?" if (lum is not None and lum < 8.0)
                             else ("blown?" if (lum is not None and lum > 240.0)
                                   else ""))}
        rows.append(row)
        if not row["label"]:
            missing.append(name)
        print("| %d | %s | %s | %s | %s | %s | %s | %s%s |"
              % (i, name, row["label"] or "_unlabelled_",
                 (row["reason"] or "-").replace("|", "/"),
                 "-" if row["t"] is None else row["t"], azel, onscr,
                 "-" if lum is None else lum,
                 (" " + row["luma_flag"]) if row["luma_flag"] else ""))

    counts = {k: sum(1 for r in rows if r["label"] == k) for k in LABELS}
    clearly = counts["clearly"]
    incl = counts["clearly"] + counts["clipped"] + counts["sliver"]
    n = len(rows)
    extra = sorted(set(labels) - set(x for r in rows for x in r["names"]))
    if extra:
        print("EYES_COUNT WARNING: labels for files not in the frame set: %s"
              % extra)

    print("")
    print("EYES_COUNT TOTALS: clearly=%d clipped=%d sliver=%d empty=%d "
          "eyes_clearly=%d eyes_incl_clipped=%d eyes_incl_slivers=%d "
          "N_unique=%d"
          % (counts["clearly"], counts["clipped"], counts["sliver"],
             counts["empty"], clearly, clearly + counts["clipped"], incl, n))
    print("EYES_COUNT FRACTIONS: eyes_clearly=%d/%d (%.0f%%) "
          "eyes_incl_slivers=%d/%d (%.0f%%)"
          % (clearly, n, 100.0 * clearly / n if n else 0.0,
             incl, n, 100.0 * incl / n if n else 0.0))

    # ---- verdict ----------------------------------------------------------
    if vstate != "OK":
        # The bar is only decidable on a VALID run (design_cs03.md s5.2): a
        # count without the map/lens/containment/span evidence is not a verdict.
        verdict = "NOT DECIDED"
        why = "run validity %s: %s" % (vstate, ", ".join(vreasons))
    elif not labels:
        verdict = "NOT DECIDED"
        why = "no hand labels (%s); the script does not classify" % label_note
    elif missing:
        verdict = "NOT DECIDED"
        why = ("%d unique frame(s) unlabelled: %s"
               % (len(missing), ", ".join(missing[:8])))
    elif n < MIN_UNIQUE:
        verdict = "NOT DECIDED"
        why = "N_unique=%d < %d: the bar is arithmetically unreachable" % (n, MIN_UNIQUE)
    elif clearly >= BAR_CLEARLY and incl >= BAR_INCL:
        verdict = "PASS"
        why = "eyes_clearly %d >= %d and eyes_incl_slivers %d >= %d" % (
            clearly, BAR_CLEARLY, incl, BAR_INCL)
    else:
        verdict = "FAIL"
        why = "eyes_clearly %d vs %d and eyes_incl_slivers %d vs %d" % (
            clearly, BAR_CLEARLY, incl, BAR_INCL)

    shadow = [r["file"] for r in rows
              if r["label"] == "empty" and (r.get("threat_screen") or {}).get(
                  "on_screen_est")]
    if shadow:
        print("EYES_COUNT PROJECTION-SHADOW: %d frame(s) labelled empty whose "
              "recorded threat_loc projects ON SCREEN -- each needs an "
              "occlusion reason in the receipt (design_cs03.md s2.4 guard 2): %s"
              % (len(shadow), ", ".join(shadow)))

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump({"metric": METRIC_DEF, "bar": [BAR_CLEARLY, BAR_INCL],
                       "validity": vstate, "validity_reasons": vreasons,
                       "counts": counts, "eyes_clearly": clearly,
                       "eyes_incl_clipped": clearly + counts["clipped"],
                       "eyes_incl_slivers": incl, "N_unique": n,
                       "rows": rows, "verdict": verdict, "why": why},
                      fh, indent=1, default=str)
        print("EYES_COUNT JSON: %s" % args.json_out)

    print("EYES_COUNT VERDICT: %s eyes_clearly=%d eyes_incl_slivers=%d "
          "N_unique=%d bar=%d/%d validity=%s reason=%s"
          % (verdict, clearly, incl, n, BAR_CLEARLY, BAR_INCL, vstate, why))
    return 0 if verdict in ("PASS", "FAIL") else 2


if __name__ == "__main__":
    sys.exit(main())
