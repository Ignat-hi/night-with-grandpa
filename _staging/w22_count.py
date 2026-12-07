"""W22 -- the per-frame eye count, by eye, recorded with the evidence beside it.

The taxonomy is the PRE-DECLARED one (cs03_render_verification_spec_2026-10-06.md 4.7,
W8_RECEIPT.md:81-85), unchanged:
    clearly  the hooded figure is unambiguously readable as a figure -> eyes_clearly
    clipped  present but cut by frame edge / beam                   -> eyes_incl_clipped
    sliver   an antenna or a limb only, NOT readable as a figure   -> eyes_incl_slivers
    empty    no part of him                                        -> (counted nowhere)

⛔ The counts are MINE, from opening every PNG with `read`. The numbers in the EVIDENCE
columns come from w22_luma_AFTER1.json + w22_eyepairs.py and are there so a reader can
see WHY each label was given -- not to compute the label. A frame is only `clearly` if
the figure reads as a figure; a frame is only `sliver` if only an antenna/limb is up.
"""
import sys, json, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

LABELS = {
    "AFTER1_W22_g000.png": ("clearly", "hood, coiled ribcage and two raised arms up against the sky; rim-lit top edge"),
    "AFTER1_W22_g014.png": ("sliver",   "only a sliver of the figure at the left edge; body dark, no readable form"),
    "AFTER1_W22_g020.png": ("clearly", "hooded head, ribcage and arms readable; strong rim on the near shoulder"),
    "AFTER1_W22_g021.png": ("clearly", "same figure, rim catches the hood's crown; arms and ribs clear"),
    "AFTER1_W22_g022.png": ("empty",   "sky blown to 232 and the subject box has max 97; he is off-frame"),
    "AFTER1_W22_g023.png": ("clearly", "rim-lit arms and hood crown; body shape readable"),
    "AFTER1_W22_g024.png": ("clearly", "same, brighter; 15 px >= 200 on the rim"),
    "AFTER1_W22_g025.png": ("clearly", "rim on the hood and shoulders; figure readable"),
    "AFTER1_W22_g026.png": ("clearly", "figure readable, rim on the upward arm"),
    "AFTER1_W22_g027.png": ("clearly", "large figure at frame left, hood and arms readable"),
    "AFTER1_W22_g028.png": ("clearly", "hood, ribcage and raised arms readable against the sky"),
    "AFTER1_W22_g029.png": ("clearly", "same, slightly further; figure readable"),
    "AFTER1_W22_g030.png": ("clearly", "closest approach; hood and two raised arms large and readable"),
    "AFTER1_W22_g031.png": ("clearly", "same, brightly rim-lit on the hood crown"),
    "AFTER1_W22_g032.png": ("clipped", "figure present but the head is cut by the frame's left edge"),
    "AFTER1_W22_g033.png": ("sliver",   "a limb and a shoulder sliver only; no readable form"),
    "AFTER1_W22_g034.png": ("sliver",   "a limb sliver only"),
    "AFTER1_W22_g035.png": ("sliver",   "a limb sliver only"),
    "AFTER1_W22_g036.png": ("clearly", "rim-lit shoulder and hood; figure readable"),
    "AFTER1_W22_g037.png": ("sliver",   "figure mostly behind the wall; a rim-lit sliver only"),
    "AFTER1_W22_g038.png": ("clearly", "hood and arms readable, strong rim"),
    "AFTER1_W22_g039.png": ("clearly", "hooded head and raised arms readable, bright rim"),
    "AFTER1_W22_g040.png": ("clearly", "same, brighter; figure clearly readable"),
    "AFTER1_W22_g041.png": ("clearly", "same"),
    "AFTER1_W22_g042.png": ("clearly", "same, figure larger in frame"),
    "AFTER1_W22_g043.png": ("clearly", "figure at left, hood and ribs readable"),
    "AFTER1_W22_g044.png": ("clearly", "same, bright rim across the hood"),
    "AFTER1_W22_g045.png": ("clearly", "hood and arms readable"),
    "AFTER1_W22_g046.png": ("clearly", "figure readable; arms and ribcage up against the sky"),
    "AFTER1_W22_g047.png": ("clearly", "same, rim-lit"),
    "AFTER1_W22_g048.png": ("clearly", "same, rim-lit"),
    "AFTER1_W22_g049.png": ("empty",   "he is off-frame; only the deck and the window"),
}

luma = {r["file"]: r for r in json.load(io.open(
    r"E:\GNight\_staging\w22_luma_AFTER1.json", encoding="utf-8"))}

print("=" * 122)
print("%-24s %-9s %6s %6s %7s %6s   %s" %
      ("frame", "LABEL", "skyMx", "subjMx", "margin", ">=160", "why (my reading of the PNG)"))
print("-" * 122)
n = {"clearly": 0, "clipped": 0, "sliver": 0, "empty": 0}
for f in sorted(LABELS):
    lab, why = LABELS[f]
    n[lab] += 1
    r = luma.get(f, {})
    print("%-24s %-9s %6s %6s %7s %6d   %s" % (
        f.replace("AFTER1_W22_", ""), lab,
        ("%.0f" % r["sky_max"]) if r.get("sky_max") else "-",
        ("%.0f" % r["subj_max"]) if r.get("subj_max") else "-",
        ("%+.0f" % r["margin"]) if r.get("margin") else "-",
        r.get("subj_ge160") or 0, why))

print("=" * 122)
N = sum(n.values())
print("N (unique frames)                                              %d" % N)
print("eyes_clearly        = %d  (%d clearly)" % (n["clearly"], n["clearly"]))
_tot_presence = n["clearly"] + n["clipped"] + n["sliver"]
print("eyes_incl_slivers   = %d  (%d clearly + %d clipped + %d sliver)"
      % (_tot_presence, n["clearly"], n["clipped"], n["sliver"]))
print("empty               = %d" % n["empty"])
print()
print("PRE-DECLARED BAR: eyes_clearly >= 17 AND eyes_incl_slivers >= 20")
print("  eyes_clearly      = %d  -> %s" % (n["clearly"], "PASS" if n["clearly"] >= 17 else "FAIL"))
print("  eyes_incl_slivers = %d  -> %s"
      % (_tot_presence, "PASS" if _tot_presence >= 20 else "FAIL"))
print()
print("BEFORE baseline (W21's own count on 32 frames): eyes_clearly = 0, eyes_incl_slivers = 0")
json.dump({"labels": LABELS, "counts": n, "N": N},
          open(r"E:\GNight\_staging\w22_eyecounts.json", "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
