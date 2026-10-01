import sys, datetime
p = r"E:\GNight\_staging\phaseB_2026-10-01\probe_min.txt"
with open(p, "a", encoding="utf-8") as f:
    f.write("RAN %s argv=%s cwd=%s\n" % (datetime.datetime.utcnow().isoformat(), sys.argv, __import__("os").getcwd()))
