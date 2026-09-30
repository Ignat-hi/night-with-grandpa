"""Render the A8 matrix headlessly via REAPER's CLI.

Each render is a separate `reaper.exe -renderproject` process. Completion is
verified against the PREDICTED exact byte count, not against the process exit
code or the file merely existing.
"""
import json, os, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

EXE = r"C:\Program Files\REAPER (x64)\reaper.exe"
A8 = r"E:\GNight\Audio\REAPER\_a8"
PLAN = json.load(open(os.path.join(A8, "_a8_render_matrix.json")))
ONLY = sys.argv[1] if len(sys.argv) > 1 else None
JOBS = int(sys.argv[2]) if len(sys.argv) > 2 else 3


def header(p):
    d = open(p, "rb").read()
    if d[0:4] != b"RIFF" or d[8:12] != b"WAVE":
        raise ValueError("not a RIFF/WAVE: %s" % p)
    riff_sz = struct.unpack("<I", d[4:8])[0]
    if riff_sz + 8 != len(d):
        raise ValueError("RIFF size %d != file %d" % (riff_sz + 8, len(d)))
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
    return dict(bits=bits, ch=ch, sr=sr, frames=sz // ba,
                bytes=len(d), data_off=off, blockalign=ba,
                byteRate_expect=sr * ba)


def render(row):
    tag = "%s_%s_%db_%dch" % (row["Group"], row["Variant"], row["Bits"], row["Ch"])
    out = os.path.join(row["Out"], row["Stem"] + ".wav")
    pred = row["PredBytes"]
    if os.path.exists(out) and os.path.getsize(out) == pred:
        return tag, "CACHED", pred, pred, 0.0
    if os.path.exists(out):
        os.remove(out)
    t0 = time.time()
    p = subprocess.run([EXE, "-nosplash", "-renderproject", row["Rpp"]],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=3600)
    dt = time.time() - t0
    if not os.path.exists(out):
        return tag, "NO_FILE(exit=%s)" % p.returncode, 0, pred, dt
    size = os.path.getsize(out)
    try:
        h = header(out)
    except Exception as e:
        return tag, "BAD_HEADER:%s" % e, size, pred, dt
    ok = (size == pred and h["bits"] == row["Bits"] and h["ch"] == row["Ch"]
          and h["sr"] == 48000 and h["frames"] == row["PredFrames"]
          and h["bytes"] == h["frames"] * h["ch"] * h["bits"] // 8 + h["data_off"])
    return tag, ("OK" if ok else "MISMATCH"), size, pred, dt


if ONLY:
    PLAN = [r for r in PLAN if ONLY in r["Group"] or ONLY in r["Rpp"]]

print("rendering %d projects, %d concurrent" % (len(PLAN), JOBS), flush=True)
res = []
with ThreadPoolExecutor(max_workers=JOBS) as ex:
    for tag, status, size, pred, dt in ex.map(render, PLAN):
        res.append((tag, status, size, pred, dt))
        print("%-40s %-14s size=%-12d pred=%-12d %6.1fs" % (tag, status, size, pred, dt), flush=True)

bad = [r for r in res if r[1] not in ("OK", "CACHED")]
print("\n%d/%d good, %d bad" % (len(res) - len(bad), len(res), len(bad)))
json.dump([dict(tag=t, status=s, size=sz, pred=p, secs=round(d, 1))
           for t, s, sz, p, d in res],
          open(os.path.join(A8, "_a8_render_results.json"), "w"), indent=1)
