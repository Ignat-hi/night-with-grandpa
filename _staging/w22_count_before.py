"""W22 -- BEFORE2 count, by eye, from the ONE contact sheet (not from 33 separate reads).

WHY A SHEET. Reading 8 PNGs in one turn returns them interleaved out of order, and I
twice read an AFTER frame while believing it was a BEFORE frame -- which would have
manufactured a "the rim light did nothing" verdict. One file, one read, no ordering to
get wrong. The per-tile filename is burned into the sheet so every label still ties to
a single frame. This is the same reason cs03_render_verification_spec 4.7 insists on
opening individual frames: the instrument must not be able to lie about which frame it
looked at.

The taxonomy is the PRE-DECLARED one, unchanged:
    clearly  the hooded figure is unambiguously readable as a figure -> eyes_clearly
    clipped  present but cut by frame edge / beam                   -> eyes_incl_clipped
    sliver   an antenna or a limb only, NOT readable as a figure   -> eyes_incl_slivers
    empty    no part of him                                        -> (counted nowhere)

Below is what I SAID on seeing each tile, with the luma evidence beside it so a reader
can check the label rather than trust it.
"""
import sys, json, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

LABELS = {
    "g000": ("clearly", "large hooded figure, ribcage and two raised arm-blocks readable against the sky"),
    "g014": ("clearly", "figure readable, hood and raised arms, lit on the near side"),
    "g015": ("clearly", "figure large and readable, hood and body lit"),
    "g016": ("clearly", "figure readable, hood and body lit against the sky"),
    "g017": ("clearly", "figure readable, hood and body lit"),
    "g018": ("clearly", "figure readable; the lit form is large in frame"),
    "g019": ("clearly", "figure readable, hood and body lit"),
    "g020": ("clearly", "figure readable, hood and arms up"),
    "g021": ("sliver",   "only the raised arm-blocks and a rim-lit edge; the body is out of frame"),
    "g022": ("sliver",   "a rim-lit sliver of the hood at the frame edge only"),
    "g023": ("sliver",   "arm-blocks and a hood sliver only"),
    "g024": ("clearly", "hood, ribcage and raised arms all readable against the sky"),
    "g025": ("clearly", "figure readable, hood and arms up"),
    "g026": ("clearly", "figure readable"),
    "g027": ("clearly", "figure readable, hood and arms up"),
    "g028": ("clearly", "figure readable, hood and arms up"),
    "g029": ("clearly", "figure readable, hood and arms up"),
    "g030": ("sliver",   "the figure is a distant sliver with the arm-blocks up; body not resolved"),
    "g031": ("sliver",   "distant sliver, arm-blocks up"),
    "g032": ("sliver",   "distant sliver with a bright rim"),
    "g033": ("sliver",   "distant sliver"),
    "g034": ("sliver",   "distant sliver, bright rim"),
    "g035": ("sliver",   "distant sliver"),
    "g036": ("sliver",   "distant sliver, bright rim"),
    "g037": ("sliver",   "distant sliver"),
    "g038": ("sliver",   "distant sliver, bright rim"),
    "g039": ("sliver",   "distant sliver, bright rim"),
    "g040": ("sliver",   "distant sliver"),
    "g041": ("sliver",   "distant sliver, bright rim"),
    "g042": ("sliver",   "very distant; only the tall arm-blocks are up"),
    "g043": ("sliver",   "very distant; arm-blocks up only"),
    "g044": ("sliver",   "very distant; arm-blocks up only"),
    "g045": ("empty",    "no part of him: clean roof deck, the stair cage, one lit window"),
}
luma = {r["file"].replace("BEFORE2_W22_", "").replace(".png", ""): r for r in json.load(
    io.open(r"E:\GNight\_staging\w22_luma_BEFORE2.json", encoding="utf-8"))}

print("=" * 126)
print("%-8s %-9s %6s %6s %7s %6s %6s   %s" %
      ("frame", "LABEL", "skyMx", "subjMx", "margin", ">=160", "boxH", "why"))
print("-" * 126)
n = {"clearly": 0, "clipped": 0, "sliver": 0, "empty": 0}
for f in sorted(LABELS):
    lab, why = LABELS[f]
    n[lab] += 1
    r = luma.get(f, {})
    print("%-8s %-9s %6s %6s %7s %6s %6s   %s" % (
        f, lab,
        ("%.0f" % r["sky_max"]) if r.get("sky_max") else "-",
        ("%.0f" % r["subj_max"]) if r.get("subj_max") else "-",
        ("%+.0f" % r["margin"]) if r.get("margin") is not None else "-",
        r.get("subj_ge160") or 0, r.get("subj_h") or 0, why))
print("-" * 126)
tot = n["clearly"] + n["clipped"] + n["sliver"]
print("N                       = %d" % sum(n.values()))
print("eyes_clearly            = %d" % n["clearly"])
print("eyes_incl_slivers       = %d   (%d clearly + %d clipped + %d sliver)"
      % (tot, n["clearly"], n["clipped"], n["sliver"]))
print("empty                   = %d" % n["empty"])
print()
print("PRE-DECLARED BAR: eyes_clearly >= 17 AND eyes_incl_slivers >= 20")
print("  BEFORE2 eyes_clearly = %d -> %s" % (n["clearly"], "PASS" if n["clearly"] >= 17 else "FAIL"))
print("  BEFORE2 incl slivers = %d -> %s" % (tot, "PASS" if tot >= 20 else "FAIL"))
json.dump({"labels": LABELS, "counts": n, "N": sum(n.values())},
          open(r"E:\GNight\_staging\w22_eyecounts_before.json", "w", encoding="utf-8"),
          indent=1)
