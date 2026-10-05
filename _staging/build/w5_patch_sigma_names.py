"""w5_patch_sigma_names.py -- fix the receipt-block key mismatch that cost the 2026-10-05 gate run
its entire output.

THE DEFECT, MEASURED
====================
emissive_headroom_gate_v43.py:1581-1582 builds the modulation dict with

    "sigma_floor_linear": sig_floor_L,
    "sigma_used_linear":  sig_used_L,

and the values are LINEAR-domain (the _L suffixes). The receipt block then read them as luma:

    :2963   "sigma_floor_luma": mod["sigma_floor_luma"],     <-- KeyError
    :2964   "sigma_used_luma":  mod["sigma_used_luma"],
    :3113   result["breath_modulation"]["sigma_floor_luma"]

The 2026-10-05 07:40 run reached criterion 5, printed its verdict, and then died on :2963 with
`KeyError: 'sigma_floor_luma'` -- so the run's ANSWER existed and only its transcription into JSON
failed, which is why there was no receipt at all. The neighbouring keys (`breath_amp_luma`,
`breath_amp_frac`, `t_breath`, `residual_rms_luma`, :2959-2962) all resolved, which is how the two
missing ones were isolated to exactly two names rather than a whole missing branch.

WHY THE FIX IS A RENAME AND NOT AN ALIAS
========================================
An earlier instinct was to keep the receipt field named `sigma_floor_luma` and fill it from the
linear value. That would have silenced the crash and left a receipt claiming a LUMA sigma for a
LINEAR quantity -- the same class of error as the "1794% of frame height" and "200.0 vs a span in
metres" unit bugs found earlier in this wave, and the reason this file renames instead. A receipt
whose field names lie about units is worse than no receipt.

An earlier receipt, _staging/build/emissive_headroom_v43_result.json:94-95, already records
`sigma_floor_linear` / `sigma_used_linear`, which is the independent confirmation that the LINEAR
names are the intended ones and that this block is a regression rather than a rename in progress.

⛔ MOD_MIN_SAMPLES_PER_CYCLE IS NOT TOUCHED. The 07:40 run honestly reported 2.40 samples/cycle and
UNVERIFIED; lowering the bar to make that a PASS is exactly the substitution the brief forbids.
"""
import io

P = r"E:\GNight\_staging\build\emissive_headroom_gate_v43.py"

PAIRS = [
    ('                "sigma_floor_luma": mod["sigma_floor_luma"],\n'
     '                "sigma_used_luma": mod["sigma_used_luma"],',
     '                # \u26d4 NAMED FOR THE QUANTITY, NOT TO MATCH THE OLD FIELD. The modulation dict\n'
     '                # builds these at :1581-1582 as sigma_floor_linear / sigma_used_linear and the\n'
     '                # values are LINEAR-domain (sig_floor_L, sig_used_L). Reading them as "..._luma"\n'
     '                # raised KeyError: \'sigma_floor_luma\' at :2963 on 2026-10-05 07:40, AFTER criterion 5\n'
     '                # had already printed its verdict -- so the run answered the question and then died\n'
     '                # transcribing the answer, and wrote no receipt at all. Renamed rather than aliased:\n'
     '                # filling a field called _luma from a linear value would make the receipt lie about\n'
     '                # its own units. Corroborated independently by\n'
     '                # _staging/build/emissive_headroom_v43_result.json:94-95, which already records\n'
     '                # sigma_floor_linear / sigma_used_linear.\n'
     '                "sigma_floor_linear": mod["sigma_floor_linear"],\n'
     '                "sigma_used_linear": mod["sigma_used_linear"],'),
    ('                 result["breath_modulation"]["sigma_floor_luma"],',
     '                 result["breath_modulation"]["sigma_floor_linear"],'),
]


def main():
    with io.open(P, encoding="utf-8", errors="replace") as fh:
        s = fh.read()
    for old, new in PAIRS:
        if old not in s:
            raise SystemExit("ABORT: target absent -- source drifted, refusing a partial patch:\n%r"
                             % old[:120])
        s = s.replace(old, new)
        print("  patched: %s" % old.strip().splitlines()[0][:70])
    # Nothing may still ask for the luma names off the modulation dict.
    left = [ln for ln in s.splitlines() if 'mod["sigma_floor_luma"]' in ln
            or 'mod["sigma_used_luma"]' in ln
            or 'breath_modulation"]["sigma_floor_luma"]' in ln
            or 'breath_modulation"]["sigma_used_luma"]' in ln]
    if left:
        raise SystemExit("ABORT: %d luma-named reads survive:\n%s" % (len(left), "\n".join(left)))
    print("  verified: zero luma-named reads of the modulation dict remain")
    with io.open(P, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)
    print("wrote %s" % P)


if __name__ == "__main__":
    main()
