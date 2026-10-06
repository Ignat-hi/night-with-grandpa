import io
p = r"E:\GNight\_staging\build\capture_ground_swap.py"
s = io.open(p, encoding="utf-8").read()
# the sidecar must be separated too, and the ledger so the baseline ledger survives
before = s
s = s.replace('LEDGER_JSON = os.path.join(PROJECT, "_staging", "build", "capture_eyes_gate_ledger.json")',
              'LEDGER_JSON = os.path.join(PROJECT, "_staging", "build", "capture_ground_swap_ledger.json")', 1)
assert s != before, "ledger path not patched"
before = s
s = s.replace('txt_path = os.path.join(SHOTS_DIR, name + ".txt")',
              'txt_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + name + ".txt")', 1)
if s == before:
    # find the real sidecar name if it differs
    import re
    m = re.search(r'txt_path = os\.path\.join\(SHOTS_DIR, ([^)]*)\)', s)
    print("sidecar line was:", m.group(0) if m else "NOT FOUND")
    if m:
        s = s.replace(m.group(0), 'txt_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + %s)' % m.group(1), 1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ledger separated")