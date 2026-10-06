import io
s = io.open(r"E:\GNight\_staging\build\capture_run4.py", encoding="utf-8").read()
s = s.replace('SLUG_PREFIX = "run4_"', 'SLUG_PREFIX = "run5_"', 1)
s = s.replace('capture_run4_ledger.json', 'capture_run5_ledger.json')
io.open(r"E:\GNight\_staging\build\capture_run5.py", "w", encoding="utf-8", newline="").write(s)
print("wrote capture_run5.py")