import os, re, subprocess, struct, shutil, sys

EXE = r"C:\Program Files\REAPER (x64)\reaper.exe"
SRC = r"E:\GNight\Audio\REAPER\_a8\A8_SFX_B2_MONO_24b_1ch.rpp"
TDIR = r"E:\GNight\Audio\REAPER\_a8\_tailtest"
OUT = r"E:\GNight\Audio\Rendered\A8_resplit\_tailtest"
os.makedirs(TDIR, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

base = open(SRC, encoding="utf-8", errors="surrogateescape").read()
# 2-second custom range keeps each probe fast
base = base.replace('RENDER_FILE "%s"' % os.path.dirname(SRC), 'RENDER_FILE "%s"' % OUT)


def probe(bounds, tailflag, tailms, tag):
    txt = re.sub(r'(?m)^(\s*)RENDER_RANGE .*$',
                 lambda m: '%sRENDER_RANGE %d 0 2 %s %s' % (m.group(1), bounds, tailflag, tailms),
                 base, count=1)
    txt = re.sub(r'(?m)^(\s*)RENDER_PATTERN .*$',
                 lambda m: '%sRENDER_PATTERN "T_%s"' % (m.group(1), tag), txt, count=1)
    p = os.path.join(TDIR, "T_%s.rpp" % tag)
    open(p, "w", encoding="utf-8", errors="surrogateescape", newline="").write(txt)
    out = os.path.join(OUT, "T_%s.wav" % tag)
    if os.path.exists(out):
        os.remove(out)
    subprocess.run([EXE, "-nosplash", "-renderproject", p], timeout=300,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.path.exists(out):
        return tag, None, None
    d = open(out, "rb").read()
    i, data_off, data_sz, ba = 12, None, None, 1
    while i < len(d) - 8:
        cid = d[i:i+4]; csz = struct.unpack("<I", d[i+4:i+8])[0]
        if cid == b"fmt ":
            ba = struct.unpack("<H", d[i+8+12:i+8+14])[0]
        if cid == b"data":
            data_off, data_sz = i + 8, csz
        i += 8 + csz + (csz & 1)
    frames = data_sz // ba
    return tag, frames / 48000.0, len(d)


print("bounds tailflag tailms ->  seconds  (2.0 = no tail, 2.5 = +500ms tail)")
for bounds, tf, tm, tag in [
    (0, 0, 0,   "b0_tf0_tm0"),
    (0, 1, 500, "b0_tf1_tm500"),
    (0, 0, 500, "b0_tf0_tm500"),
    (1, 0, 0,   "b1_tf0_tm0"),
    (1, 1, 500, "b1_tf1_tm500"),
    (1, 0, 500, "b1_tf0_tm500"),
    (1, 2, 500, "b1_tf2_tm500"),
]:
    tag, secs, nb = probe(bounds, tf, tm, tag)
    print("%-6s %-7s %-6s -> %-8s %s" % (bounds, tf, tm,
          ("%.4f" % secs) if secs else "FAIL", nb))
