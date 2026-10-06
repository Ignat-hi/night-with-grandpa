import io
src = io.open(r"E:\GNight\_staging\build\capture_eyes_gate.py", encoding="utf-8").read()
a = 'RUN_LEVELS = ("L_TowerNight", "L_HomeDawn", "L_ParkNight", "L_FactoryNight")'
b = 'RUN_LEVELS = ("L_HomeDawn", "L_TowerNight", "L_FactoryNight")'
assert a in src, "RUN_LEVELS line not found"
src = src.replace(a, b, 1)
c = 'SHOTS_DIR = os.path.join(PROJECT, "Saved", "shots")'
d = ('SHOTS_DIR = os.path.join(PROJECT, "Saved", "shots")\n'
     '# Prefix so the REMATERIALISED run cannot overwrite the baseline renders that\n'
     '# are already committed as evidence. Same lesson as the log that got deleted.\n'
     'SLUG_PREFIX = "remat_"')
assert c in src
src = src.replace(c, d, 1)
src = src.replace('png_path = os.path.join(SHOTS_DIR, name + ".png")',
                  'png_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + name + ".png")', 1)
import re
m = re.search(r'txt_path = os\.path\.join\(SHOTS_DIR, ([^)]*)\)', src)
if m:
    src = src.replace(m.group(0), 'txt_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + %s)' % m.group(1), 1)
src = src.replace('LEDGER_JSON = os.path.join(PROJECT, "_staging", "build", "capture_eyes_gate_ledger.json")',
                  'LEDGER_JSON = os.path.join(PROJECT, "_staging", "build", "capture_remat_ledger.json")', 1)
io.open(r"E:\GNight\_staging\build\capture_remat.py", "w", encoding="utf-8", newline="").write(src)
print("wrote capture_remat.py")