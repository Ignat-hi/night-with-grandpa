"""Run art_pass_home_v2.py in REAL (editor) mode.

art_pass_home_v2.py hardcodes MODE = "DRY" at module scope (line 90) and reads
it at :1187, so it cannot be flipped from the command line. A wrapper that
imports the module, rebinds the constant, and calls its entry point is the only
way to reach the editor pass without editing another lane's file.

The rebinding is why this exists rather than a one-liner: module-level globals
are read at call time, not at import time, so setting MODE after import and
before invoking main() is sufficient and does not touch the source.
"""
import importlib.util
import sys

PATH = r"E:/GNight/_staging/build/art_pass_home_v2.py"

spec = importlib.util.spec_from_file_location("art_pass_home_v2", PATH)
mod = importlib.util.module_from_spec(spec)
sys.modules["art_pass_home_v2"] = mod
spec.loader.exec_module(mod)

# L_HomeDawn is an asset pass: no actors, four materials, and the curtain
# placeholder is already resolved. A stage that changes nothing must FAIL
# LOUDLY rather than exit 0 having done nothing - that is the bare
# `except: return None` failure class this project keeps paying for.
mod.MODE = "REAL"

if hasattr(mod, "main"):
    mod.main()
else:
    raise SystemExit("art_pass_home_v2.py exposes no main(); refusing to run blind.")
