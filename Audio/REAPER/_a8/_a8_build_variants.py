"""Derive A8 render-variant projects from the proven A6 base.

Halo is REMOVED from the VST chain for groups decided non-surround.
Bit depth is controlled ONLY by the RENDER_CFG blob (the CLI path honours
the project's own config; the MCP bridge's .wav override is not in play).
"""
import json, os, re, shutil, sys

A6 = r"E:\GNight\Audio\REAPER\_a6"
A8 = r"E:\GNight\Audio\REAPER\_a8"
OUT24 = r"E:\GNight\Audio\Rendered\A8_resplit\A8_24bit"
OUT16 = r"E:\GNight\Audio\Rendered\A8_resplit\A8_16bit"

CFG24 = "ZXZhdxgAAQ=="   # measured 24-bit blob from A6
CFG16 = "ZXZhdxAAAQ=="   # measured 16-bit blob from A6

os.makedirs(A8, exist_ok=True)
os.makedirs(OUT24, exist_ok=True)
os.makedirs(OUT16, exist_ok=True)

MATRIX = json.load(open(os.path.join(A6, "_a6_render_matrix.json")))

# ---- THE DECISION --------------------------------------------------------
# Derived from _a8_measure_sources.py (real header + correlation read of all
# 80 source assets), NOT inherited from the A6 narrative:
#
#   MUSIC  : 12/12 sources are 2-channel STEREO, all spatially distinct
#            (pair corr 0.0143 .. 0.9293, zero byte-identical pairs).
#            A stereo image IS the thing Halo upmixes -> Halo does its job.
#   SFX_B1 : 49/49 sources are MONO (1ch). Nothing to upmix. The 12ch bus
#            spread came from REAPER duplicating a mono core upstream.
#   SFX_B2 : 19/19 sources are MONO (1ch). Same conclusion.
#
# Owner rule: "the non surround music\sfx\etc should go thru everything
# but halo (if its not upmixed by design)".
KEEP_HALO = {
    "MUSIC":  True,   # upmixed BY DESIGN
    "SFX_B1": False,  # mono core, not upmixed by design
    "SFX_B2": False,  # mono core, not upmixed by design
}

# ---- Halo removal -------------------------------------------------------
# In each A6 project the FX chain is 5 VST blocks. The Halo block is the
# one whose <VST ...> header names NUGEN Halo Upmix. It runs from its
# header line to the matching ">" close, plus the MULTIFXLINK/FLOATPOS/
# FXID/WAK/BYPASS trailer that belongs to that same FX entry.
VST_RE = re.compile(r'^\s*<VST "VST3: NUGEN Halo Upmix[^"]*"')


def find_vst_span(lines, name_match):
    """Return (start, end_inclusive) covering the whole FX entry for the VST
    whose header matches name_match: header .. '>' .. trailing tag lines up to
    the next FX entry or </FXCHAIN>."""
    start = None
    for i, ln in enumerate(lines):
        if name_match.search(ln):
            start = i
            break
    if start is None:
        return None
    # back up over the trailer tags that precede the header
    s = start
    while s - 1 >= 0 and re.match(r'^\s*(MULTIFXLINK|FLOATPOS|FXID|WAK|BYPASS|VST \d+)',
                                 lines[s - 1]):
        s -= 1
    # find the '>' that closes this VST
    depth = 0
    close = None
    for j in range(start, len(lines)):
        if lines[j].strip().endswith("<VST") or "<VST " in lines[j]:
            depth += 1
        if lines[j].strip() == ">":
            depth -= 1
            if depth == 0:
                close = j
                break
    if close is None:
        raise RuntimeError("no closing > for VST at line %d" % start)
    # extend forward over this entry's trailer
    e = close
    while e + 1 < len(lines) and re.match(
            r'^\s*(MULTIFXLINK|FLOATPOS|FXID|WAK|BYPASS|VST \d+)', lines[e + 1]):
        e += 1
    return s, e


def strip_halo(txt):
    lines = txt.split("\n")
    span = find_vst_span(lines, VST_RE)
    if not span:
        return txt, None
    s, e = span
    removed = lines[s:e + 1]
    kept = lines[:s] + lines[e + 1:]
    return "\n".join(kept), removed


def count_vst(txt, needle=None):
    if needle:
        return len(re.findall(r'<VST "[^"]*%s[^"]*"' % re.escape(needle), txt))
    return len(re.findall(r'<VST "', txt))


def proj_len(txt):
    """Longest item end on the timeline, in seconds. The A6 matrix carried
    ProjLen=0, so the length is derived from the items themselves."""
    best = 0.0
    cur = None
    for m in re.finditer(r'(?m)^\s*(POSITION|LENGTH) ([0-9.]+)', txt):
        k, v = m.group(1), float(m.group(2))
        if k == "POSITION":
            cur = v
        elif cur is not None:
            best = max(best, cur + v)
            cur = None
    return best


# ---- build --------------------------------------------------------------
BITS_CFG = {24: CFG24, 16: CFG16}

plan = []
for row in MATRIX:
    grp = row["Group"]
    var = row["Variant"]
    bits = row["Bits"]
    ch = row["Ch"]
    tail = row["Tail"]
    src_rpp = row["Rpp"]
    assert os.path.exists(src_rpp), src_rpp

    stem = row["Stem"].replace("GN_", "A8_", 1) if False else "A8_" + row["Stem"][3:]
    outdir = OUT24 if bits == 24 else OUT16

    # decide Halo from the A6 project name prefix (A6_<GROUP>_...)
    base = os.path.basename(src_rpp)
    # group key must capture MUSIC / SFX_B1 / SFX_B2 exactly. "SFX" alone is
    # ambiguous between the two SFX groups, so match the full leading token.
    m = re.match(r'A6_((?:MUSIC)|(?:SFX_B[12]))_', base)
    assert m, "unrecognised group token in %r" % base
    gkey = m.group(1)
    assert gkey in KEEP_HALO, "no Halo decision authored for group %r" % gkey

    txt = open(src_rpp, encoding="utf-8", errors="surrogateescape").read()
    crlf = "\r\n" in txt
    norm = txt.replace("\r\n", "\n")

    # --- Halo removal decision is applied by the orchestrator via KEEP_HALO
    keep = KEEP_HALO.get(gkey, False)
    removed_lines = None
    if not keep:
        norm, removed_lines = strip_halo(norm)

    # --- rewrite render settings
    out = norm
    out = re.sub(r'(?m)^(\s*)RENDER_FILE .*$', lambda m: '%sRENDER_FILE "%s"' % (m.group(1), outdir), out, count=1)
    out = re.sub(r'(?m)^(\s*)RENDER_FMT \d+ \d+ \d+\s*$', lambda m: '%sRENDER_FMT 0 %d 48000' % (m.group(1), ch), out, count=1)
    out = re.sub(r'(?m)^(\s*)RENDER_PATTERN .*$', '', out)
    # ---- tail: MEASURED, not assumed (see _a8_tailprobe.py) --------------
    # RENDER_RANGE <bounds> <start> <end> <tailflag> <tailms>
    #   tailflag 0 = no tail, 1 = append tailms, 2 = bogus (measured 29825 s)
    #   bounds   0 = custom time range, 1 = entire project
    # Measured on SFX_B2 (proj 84.4875 s) with a 0..2 s custom range, tm=500:
    #   b0 tf0 -> 2.0000   b0 tf1 -> 2.5000   (tail DOES apply to a custom range)
    #   b1 tf0 -> 84.4875  b1 tf1 -> 84.4875  (bounds=1 IGNORES the tail flag)
    # So "entire project" cannot carry a tail: the end time must be stated
    # explicitly, which is exactly what the MCP start/end args did for A6.
    # A6 output was 84.987 s = 84.4875 proj + 0.5 tail, and that is reproduced.
    end_sec = round(proj_len(norm) + 1e-9, 6)
    out = re.sub(r'(?m)^(\s*)RENDER_RANGE .*$',
                 lambda m: '%sRENDER_RANGE 0 0 %.6f 1 %d'
                           % (m.group(1), end_sec, int(round(tail * 1000))),
                 out, count=1)
    # RENDER_CFG blob
    out = re.sub(r'(?ms)^(\s*)<RENDER_CFG\s*\n.*?^\s*>',
                 lambda m: '%s<RENDER_CFG\n    %s\n  >' % (m.group(1), BITS_CFG[bits]), out, count=1)
    # add RENDER_PATTERN right after RENDER_FMT
    out = re.sub(r'(?m)^(\s*)RENDER_FMT 0 %d 48000\s*$' % ch,
                 lambda m: '%sRENDER_FMT 0 %d 48000\n%sRENDER_PATTERN "%s"' % (m.group(1), ch, m.group(1), stem),
                 out, count=1)

    if crlf:
        out = out.replace("\n", "\r\n")

    newname = base.replace("A6_", "A8_", 1)
    newpath = os.path.join(A8, newname)
    open(newpath, "w", encoding="utf-8", errors="surrogateescape", newline="").write(out)

    frames = int(round((end_sec + tail) * 48000))
    plan.append(dict(
        Group=gkey, Variant=var, Ch=ch, Bits=bits, Halo=bool(keep),
        Rpp=newpath, Stem=stem, Out=outdir, Tail=tail,
        ProjLen=end_sec, PredFrames=frames,
        PredBytes=frames * ch * bits // 8 + 690,   # header overhead measured at 690 B
        VST_after=count_vst(out), Halo_present=count_vst(out, "NUGEN Halo Upmix"),
        Intensity=count_vst(out, "INTENSITY 2"),
        ProL=count_vst(out, "Pro-L 2"), Gullfoss=count_vst(out, "Gullfoss"),
        RemovedLines=(len(removed_lines) if removed_lines else 0),
    ))

json.dump(plan, open(os.path.join(A8, "_a8_render_matrix.json"), "w"), indent=1)

print("%-9s %-20s %2s %2s %-5s %-5s %-4s %-4s %-4s %-4s %s" % (
    "GROUP", "VARIANT", "CH", "B", "HALO", "VST", "GULL", "PROL", "INT2", "REMOVED", "RPP"))
for p in plan:
    print("%-9s %-20s %2d %2d %-5s %-4d %-4d %-4d %-4d %-4d %s" % (
        p["Group"], p["Variant"], p["Ch"], p["Bits"], p["Halo"], p["VST_after"],
        p["Gullfoss"], p["ProL"], p["Intensity"], p["RemovedLines"],
        os.path.basename(p["Rpp"])))
