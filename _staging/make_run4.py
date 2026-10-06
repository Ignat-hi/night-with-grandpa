import io
s = io.open(r"E:\GNight\_staging\build\capture_run3.py", encoding="utf-8").read()
s = s.replace('SLUG_PREFIX = "run3_"', 'SLUG_PREFIX = "run4_"', 1)
s = s.replace('capture_run3_ledger.json', 'capture_run4_ledger.json')
io.open(r"E:\GNight\_staging\build\capture_run4.py", "w", encoding="utf-8", newline="").write(s)
print("wrote capture_run4.py (Home only, after the 32x32 texture fix)")