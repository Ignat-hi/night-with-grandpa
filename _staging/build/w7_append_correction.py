import json, time

P = r"_staging/W7_RECEIPT.md"
d = json.load(open(P, encoding="utf-8"))

d["correction_2026-10-06"] = {
    "appended_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "why_this_block_exists": (
        "The job1_cs03_dawn block above reports 'worst 29.50 deg, 32/32 in frustum' for CS_03_Dawn. "
        "That was judged against SHOT_HALF_FOV_H = 37.5, and 37.5 is WRONG. It was inherited from "
        "the prior receipts' cine_fov field without being measured, which is the exact failure this "
        "project documents: an inherited number nobody measured is worse than no number, because it "
        "reads as a measurement. Commit 2323b5c (wave 10) measured the real frame at 17.7 deg "
        "horizontal half-angle and corrected the constant. This block records what survives that "
        "correction and what does not."),
    "what_survives": {
        "the_frozen_yaw_fix": (
            "YES, and this is the substance of the job. Camera yaw spanned 134.30..144.10 (9.80 deg) "
            "across the 32 sampled frames, against a yaw frozen at exactly 90.00 on every frame "
            "before. Measured in PIE and reproducible from "
            "_staging/w7_pie_BEFORE_w10/result_L_HomeDawn.json."),
        "the_certified_authored_path": (
            "YES. The authored path certifies at 4965/4965 in-frame with worst off-axis 9.95 deg, "
            "and 9.95 < 17.7, so the certified claim still holds under the corrected FOV."),
    },
    "what_does_not_survive": {
        "the_realised_in_frame_claim": (
            "NO. The realised worst cone of 29.50 deg is 11.80 deg OUTSIDE a 17.7 deg half-FOV. The "
            "subject therefore left the frame for the back third of that night, and '32/32 in "
            "frustum' was true only against the wrong constant. The frames that show this were "
            "opened and looked at: cut_017 has him as a sliver against the left border and cut_031 "
            "is empty, showing an exterior roof deck with a roof-monitor railing between the lens "
            "and him."),
        "the_verdict_word": (
            "'DONE' was too strong. The remedy was applied correctly and the frozen yaw is genuinely "
            "fixed, but the shot does not hold the subject for a whole cut on a night whose route "
            "differs from the authored one."),
    },
    "the_deeper_defect_w10_named": (
        "Commit 2323b5c: 'the dawn shot panned toward a path no measurement supports'. The "
        "authored subject_path interpolates the walk, and its frames after 220 were SPREAD uniformly "
        "across 220..329 because the receipt's own time column is not monotone and cannot place a "
        "key. That spreading is stated as an assumption in the script and was correct to state, but "
        "the aim DERIVED from it is only as good as the assumption, and the assumption has no "
        "measurement behind it. The certified 9.95 deg is therefore a statement about a path, not "
        "about the antagonist."),
    "evidence_integrity_note": (
        "The file this receipt cites, _staging/w7_pie/result_L_HomeDawn.json, NO LONGER holds this "
        "run's data. It now reads worst 15.66 deg with a yaw span of exactly 0.00 -- a frozen yaw, "
        "the defect signature -- because a later wave overwrote it. The numbers above are "
        "reproducible from _staging/w7_pie_BEFORE_w10/result_L_HomeDawn.json, which holds "
        "worst 29.50 deg at n=31 and yaw span 9.80. Anyone re-deriving this receipt from the "
        "current file will get different numbers and should be told why."),
    "what_would_actually_fix_it": (
        "Not more standoff and not a wider cone. The antagonist's route is not reproducible across "
        "nights, so a fixed aim fitted to one night's path cannot hold a different one. What the "
        "geometry allows is stated in the script's own envelope figures: the observed routes span "
        "x 42..1283 of a 14 x 11 m court, and no vantage inside that court contains all of them "
        "while keeping him legible. Closing this needs either a real per-frame look-at at runtime "
        "(the brief forbade view-target code) or a level whose geometry admits a vantage that "
        "contains the observed envelope."),
}

json.dump(d, open(P, "w", encoding="utf-8"), indent=1)
print("appended correction_2026-10-06 to", P)
print("  survives   : frozen-yaw fix (yaw span 9.80 vs 90.00 frozen), certified 9.95 < 17.7")
print("  does NOT   : realised 29.50 is 11.80 deg OUTSIDE the corrected 17.7 deg half-FOV")
