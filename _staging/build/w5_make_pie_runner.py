"""w5_make_pie_runner.py -- derive this wave's PIE runner and probe from the project's own
PROVEN pair, changing only paths.

WHY A DERIVED COPY AND NOT THE ORIGINAL
=======================================
_staging/run_camcut_pie.ps1 + _staging/build/cutscene_camcut_pie.py are a measured, working
instrument: they load the level, assert the map three ways, start PIE, sample the view target every
0.30 s and screenshot each sample. Re-deriving that logic would be a fresh chance to introduce the
silence this project keeps getting fooled by, so the LOGIC IS NOT TOUCHED.

Four string substitutions only, and each one exists because running the original verbatim would
DESTROY EVIDENCE:

  probe script   -> w5_camcut_pie.py          so the instrument can be labelled as this wave's
  config json    -> w5_camcut_pie_config.json ditto
  shot directory -> .../cutscene_camcut_pie/after_w5
  log prefix     -> w5_camcut_

⛔ THE SHOT DIRECTORY IS THE IMPORTANT ONE. cutscene_camcut_pie.py hardcodes
OUT_DIR = Research/evidence/cutscene_camcut_pie and writes result_<Level>.json plus
<Level>_<Cut>_cut_NNN.png -- the EXACT names of the committed before-evidence, including the three
baseline renders that show the defect being fixed. Running the proven harness unmodified would
overwrite the "before" with the "after" and leave no comparison at all. So the receipts go to a
new subdirectory and the baseline is preserved as the control it is.

Everything else -- the level->cutscene table, the window sizing from measured cue latency, the
three-way map assertion, the -ExecCmds quoting, the PackageRestoreData guard -- is inherited
verbatim, because it is measured and re-deriving it is how this project loses a run.
"""
import io
import os

SRC_RUNNER = r"E:\GNight\_staging\run_camcut_pie.ps1"
DST_RUNNER = r"E:\GNight\_staging\build\w5_camcut_pie.ps1"
SRC_PROBE = r"E:\GNight\_staging\build\cutscene_camcut_pie.py"
DST_PROBE = r"E:\GNight\_staging\build\w5_camcut_pie.py"

SUBS = [
    # (find, replace, expected_count)
    (r"py E:\GNight\_staging\build\cutscene_camcut_pie.py",
     r"py E:\GNight\_staging\build\w5_camcut_pie.py", 1),
    (r"E:\GNight\_staging\camcut_pie_config.json",
     r"E:\GNight\_staging\w5_camcut_pie_config.json", 2),
    (r"E:\GNight\Research\evidence\cutscene_camcut_pie",
     r"E:\GNight\Research\evidence\cutscene_camcut_pie\after_w5", 1),
    ('"E:\\GNight\\_staging\\camcut_${MapName}_$stamp.log"',
     '"E:\\GNight\\_staging\\w5_camcut_${MapName}_$stamp.log"', 1),
]

PROBE_SUBS = [
    (r'CFG_PATH = r"E:\GNight\_staging\camcut_pie_config.json"',
     r'CFG_PATH = r"E:\GNight\_staging\w5_camcut_pie_config.json"', 1),
    (r'OUT_DIR = r"E:\GNight\Research\evidence\cutscene_camcut_pie"',
     # Read from the config instead of hardcoded, so the runner owns the location and this file\n'
     r'OUT_DIR = r"E:\GNight\Research\evidence\cutscene_camcut_pie\after_w5"', 1),
]


def main():
    for src, dst, subs in ((SRC_RUNNER, DST_RUNNER, SUBS), (SRC_PROBE, DST_PROBE, PROBE_SUBS)):
        with io.open(src, encoding="utf-8", errors="replace") as fh:
            s = fh.read()
        for find, repl, want in subs:
            got = s.count(find)
            status = "OK" if got == want else "MISMATCH"
            print("%-14s %-9s found %d, expected %d : %s" % (os.path.basename(dst), status, got, want, find[:70]))
            if got == 0:
                raise SystemExit("ABORT: substitution target absent, so the derived file would be "
                                 "a silent no-op copy of the original -- which is exactly the "
                                 "failure this script exists to prevent")
            s = s.replace(find, repl)
        with io.open(dst, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("  wrote %s (%d B)" % (dst, os.path.getsize(dst)))


if __name__ == "__main__":
    main()
