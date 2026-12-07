import struct, sys

def ok_chunk(ch):
    if any(c < 32 or c == 127 for c in ch): return False
    if any(c == 0 for c in ch): return False
    return True

def parse_names(b):
    """Name table = chain of [int32 len(incl NUL)][chars][NUL]."""
    n = len(b)
    best = 0; be = None
    starts = range(0, min(n, 70000))
    for s in starts:
        p = s; cnt = 0
        while p + 4 <= n:
            ln, = struct.unpack_from("<i", b, p)
            if ln < 1 or ln > 400 or p + 4 + ln > n: break
            ch = b[p + 4:p + 4 + ln - 1]
            if not ok_chunk(ch): break
            cnt += 1; p += 4 + ln
            if cnt > best: best = cnt; be = (s, p)
        if best > 8000: break
    if be is None: return None, None, []
    s, e = be
    out = []; p = s; i = 0
    while p + 4 <= e:
        ln, = struct.unpack_from("<i", b, p)
        if ln < 1 or p + 4 + ln > n: break
        ch = b[p + 4:p + 4 + ln - 1]
        if not ok_chunk(ch): break
        out.append((i, p, ch.decode("latin-1"))); i += 1; p += 4 + ln
    return s, e, out

def report(f):
    b = open(f, "rb").read()
    s, e, nt = parse_names(b)
    strings = {}
    for i, off, sv in nt: strings.setdefault(sv, []).append(i)
    print("### %-26s len=%-9d name-table [%d,%d) entries=%d first5=%s last3=%s" % (
        f.replace("\\", "/").split("/")[-1], len(b), s, e, len(nt),
        [x[2] for x in nt[:5]], [x[2] for x in nt[-3:]]))
    return b, s, e, nt, strings

def raw_count(b, needle):
    c = []; i = 0
    while True:
        i = b.find(needle, i)
        if i < 0: break
        c.append(i); i += 1
    return c
