"""Detached render driver: runs the A8 matrix, logs progress, never blocks the caller.

Launched via Start-Process so a tool timeout cannot kill an in-flight render.
"""
import json, os, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

EXE = r"C:\Program Files\REAPER (x64)\reaper.exe"
A8 = r"E:\GNight\Audio\REAPER\_a8"
PLAN = json.load(open(os.path.join(A8, "_a8_render_matrix.json")))
GROUPS = sys.argv[1].split(",") if len(sys.argv) > 1 else None
JOBS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
LOG = os.path.join(A8, "_a8_render_log.txt")


def log(m):
    line = "%s  %s" % (time.strftime("%H:%M:%S"), m)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def header(p):
    d = open(p, "rb").read()
    if d[0:4] != b"RIFF" or d[8:12] != b"WAVE":
        raise ValueError("not RIFF/WAVE")
    riff_sz = struct.unpack("<I", d[4:8])[0]
    if riff_sz + 8 != len(d):
        raise ValueError("RIFF size mismatch")
    i, off, sz, ba, bits, ch, sr = 12, None, None, 1, 0, 0, 0
    while i < len(d) - 8:
        cid = d[i:i + 4]
        csz = struct.unpack("<I", d[i + 4:i + 8])[0]
        if cid == b"fmt ":
            tag, c, s, br, bla, bp = struct.unpack("<HHIIHH", d[i + 8:i + 24])
            ch, sr, ba, bits = c, s, bla, bp
            if bp == 0:
                bits = struct.unpack("<H", d[i + 8 + 26:i + 8 + 28])[0]
        if cid == b"data":
            off, sz = i + 8, csz
        i += 8 + csz + (csz & 1)
    if off is None:
        raise ValueError("no data chunk")
    return dict(bits=bits, ch=ch, sr=sr, frames=sz // ba, bytes=len(d), data_off=off)


def render(row):
    tag = "%s_%s_%db_%dch" % (row["Group"], row["Variant"], row["Bits"], row["Ch"])
    out = os.path.join(row["Out"], row["Stem"] + ".wav")
    pred = row["PredBytes"]
    if os.path.exists(out) and os.path.getsize(out) == pred:
        try:
            header(out)
            return tag, "CACHED", pred, pred, 0.0
        except Exception:
            os.remove(out)
    if os.path.exists(out):
        os.remove(out)
    t0 = time.time()
    log("START %s (pred %d bytes)" % (tag, pred))
    try:
        p = subprocess.run([EXE, "-nosplash", "-renderproject", row["Rpp"]],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=21600)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        rc = "TIMEOUT"
    dt = time.time() - t0
    if not os.path.exists(out):
        return tag, "NO_FILE(rc=%s)" % rc, 0, pred, dt
    size = os.path.getsize(out)
    try:
        h = header(out)
    except Exception as e:
        return tag, "BAD_HEADER:%s" % e, size, pred, dt
    ok = (size == pred and h["bits"] == row["Bits"] and h["ch"] == row["Ch"]
          and h["sr"] == 48000 and h["frames"] == row["PredFrames"]
          and h["bytes"] == h["frames"] * h["ch"] * h["bits"] // 8 + h["data_off"])
    return tag, ("OK" if ok else "MISMATCH"), size, pred, dt


if GROUPS:
    PLAN = [r for r in PLAN if r["Group"] in GROUPS]
PLAN.sort(key=lambda r: (r["Ch"], r["Group"], r["Bits"]), reverse=True)

log("=== run start: %d projects, %d concurrent ===" % (len(PLAN), JOBS))
res = []
with ThreadPoolExecutor(max_workers=JOBS) as ex:
    for tag, status, size, pred, dt in ex.map(render, PLAN):
        res.append(dict(tag=tag, status=status, size=size, pred=pred, secs=round(dt, 1)))
        log("DONE  %-40s %-14s size=%-12d pred=%-12d %7.1fs"
            % (tag, status, size, pred, dt))
bad = [r for r in res if r["status"] not in ("OK", "CACHED")]
log("=== run end: %d/%d good, %d bad ===" % (len(res) - len(bad), len(res), len(bad)))
json.dump(res, open(os.path.join(A8, "_a8_render_results.json"), "w"), indent=1)
