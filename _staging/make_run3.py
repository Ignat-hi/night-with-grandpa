import io
src = io.open(r"E:\GNight\_staging\build\capture_eyes_gate.py", encoding="utf-8").read()
a = 'RUN_LEVELS = ("L_TowerNight", "L_HomeDawn", "L_ParkNight", "L_FactoryNight")'
assert a in src
src = src.replace(a, 'RUN_LEVELS = ("L_HomeDawn",)', 1)
c = 'SHOTS_DIR = os.path.join(PROJECT, "Saved", "shots")'
src = src.replace(c, c + '\nSLUG_PREFIX = "run3_"', 1)
src = src.replace('png_path = os.path.join(SHOTS_DIR, name + ".png")',
                  'png_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + name + ".png")', 1)
import re
m = re.search(r'txt_path = os\.path\.join\(SHOTS_DIR, ([^)]*)\)', src)
if m:
    src = src.replace(m.group(0), 'txt_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + %s)' % m.group(1), 1)
src = src.replace('LEDGER_JSON = os.path.join(PROJECT, "_staging", "build", "capture_eyes_gate_ledger.json")',
                  'LEDGER_JSON = os.path.join(PROJECT, "_staging", "build", "capture_run3_ledger.json")', 1)
io.open(r"E:\GNight\_staging\build\capture_run3.py", "w", encoding="utf-8", newline="").write(src)
print("wrote capture_run3.py (Home only, run3_)")