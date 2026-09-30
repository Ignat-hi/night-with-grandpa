"""Poll the detached render until it finishes. Does not block the tool timeout."""
import json, os, time, sys

A8 = r"E:\GNight\Audio\REAPER\_a8"
LOG = os.path.join(A8, "_a8_render_log.txt")
deadline = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 3000)

while time.time() < deadline:
    txt = open(LOG, encoding="utf-8").read() if os.path.exists(LOG) else ""
    if "=== run end:" in txt:
        print(txt[txt.rindex("=== run end:"):])
        sys.exit(0)
    import subprocess
    n = len(subprocess.run(["tasklist", "/FI", "IMAGENAME eq reaper.exe"],
                           capture_output=True, text=True).stdout.splitlines()) - 3
    done = len([l for l in txt.splitlines() if l.startswith("DONE")])
    print("%s done=%d reaper_procs=%d" % (time.strftime("%H:%M:%S"), done, max(n, 0)), flush=True)
    time.sleep(60)
print("TIMEOUT waiting for render")
