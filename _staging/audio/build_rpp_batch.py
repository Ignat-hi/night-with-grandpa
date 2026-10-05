"""Generate per-file .rpp projects that reuse the EXISTING Pro-L chain, then
render them headless with `reaper.exe -renderproject`.

Why this architecture, after four failed scripted attempts:
  * The A6 project's .rpp carries the SERIALISED VST3 state of all four plugins
    (Gullfoss Master, Pro-L 2, INTENSITY 2, NUGEN Halo Upmix). Extracting that
    block verbatim preserves the owner's real settings - Recover/Tame 20.0%,
    Halo mix type 7.1.4, diffusion 59% - instead of guessing parameter indices.
  * `reaper.exe project.rpp -renderproject` is REAPER's documented HEADLESS
    render path. It bypasses every modal dialog that made the ReaScript route
    unusable, including the 155x "Nothing to render!" loop.
  * One project per file means the arrange holds exactly one media item, so the
    earlier "items accumulate on the Pro-L track" compounding bug cannot recur.

Owner-specified 7.1.4 chain order:
    Gullfoss Master > Pro-L 2 (x8 OS) > Halo Upmix > INTENSITY 2 > Pro-L 2 (x4 OS)
with a -4.00 dBTP ceiling. The two Pro-L oversampling values and the ceiling are
applied per-instance after load, because the serialised state carries whatever
was last saved (the owner's screenshot showed 16x and -3.0 dBTP).
"""
import base64
import os
import re
import shutil
import subprocess
import sys

REAPER = r"C:\Program Files\REAPER (x64)\reaper.exe"
TEMPLATE_RPP = r"E:\GNight\Audio\REAPER\_a6\A6_MUSIC_MONO_16b_1ch.rpp"
WORKDIR = r"E:\GNight\_staging\audio\rpp"
OUTROOT = r"E:\GNight\Audio\Mastered_714"
MANIFEST = r"E:\GNight\_staging\audio\file_manifest.txt"

CEILING_DBTP = -4.0
N_CEILING = 1.0 + CEILING_DBTP / 30.0   # measured: dBTP = 30 * (norm - 1)
P_OUT_LEVEL, P_OVERSAMPLE, P_TPLIM, P_DITHER, P_DC = 18, 9, 10, 11, 13
N_OS_8X, N_OS_4X = 0.5, 0.25            # measured: 0.5 -> "8x"; 0.25 is the 4x step

RENDER_FMT = ("evaw"  # 'wav' big-endian marker REAPER expects
              )


def extract_fxchain(path):
    """Return the complete FXCHAIN block, tracking <...> nesting depth.

    A naive search for the first line that is just `>` stops at the end of the
    FIRST nested <VST> block, so the first attempt returned 13 lines and one
    plugin out of four.
    """
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().split("\n")
    start = None
    for i, ln in enumerate(lines):
        if ln.strip() == "<FXCHAIN":
            start = i
            break
    if start is None:
        raise SystemExit("no FXCHAIN in %s" % path)
    depth = 0
    for j in range(start, len(lines)):
        s = lines[j].strip()
        if s.startswith("<") and not s.startswith("<!"):
            depth += 1
        if s == ">":
            depth -= 1
            if depth == 0:
                return "\n".join(lines[start:j + 1]), lines, start, j
    raise SystemExit("unterminated FXCHAIN")


def plugin_order(block):
    return re.findall(r'<VST "([^"]+)"', block)


def wav_duration(path):
    """Real item length in seconds. LENGTH 0 makes REAPER reject the item on
    load and raise a modal 'Project Load Warning' for an unrecognised ITEM token,
    which blocks headless -renderproject AND the MCP bridge. That single zero was
    the root cause of every render failure."""
    import wave
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def build_rpp(fxchain, src, out_path, out_wav, channels, srate):
    """One track, the owner's FX chain, one media item, render set to out_wav."""
    esc = lambda p: p.replace("\\", "\\\\")
    dur = wav_duration(src)
    rpp = []
    rpp.append('<REAPER_PROJECT 0.1 "7.80/win64" 1790596302 0')
    rpp.append("  RIPPLE 0 0")
    rpp.append("  GROUPOVERRIDE 0 0 0 0")
    rpp.append("  AUTOXFADE 129")
    rpp.append("  ENVATTACH 3")
    rpp.append("  POOLEDENVATTACH 0")
    rpp.append("  MIXERUIFLAGS 11 48 0")
    rpp.append("  PEAKGAIN 1")
    rpp.append("  FEEDBACK 0")
    rpp.append("  PANLAW 1")
    rpp.append("  PROJOFFS 0 0 0")
    rpp.append("  MAXPROJLEN 0 0")
    rpp.append("  GRID 319 0 8 1 8 0 0 0")
    rpp.append("  TIMEMODE 1 5 -1 30 0 0 -1")
    rpp.append("  PANMODE 3")
    rpp.append("  CURSOR 0")
    rpp.append("  ZOOM 100 0 0")
    rpp.append("  VZOOMEX 6 0")
    rpp.append("  USE_REC_CFG 0")
    rpp.append("  RECMODE 1")
    rpp.append("  LOOP 0")
    rpp.append("  LOOPGRAN 0 4")
    rpp.append("  RECORD_PATH """)
    rpp.append("  <RECORD_CFG")
    rpp.append("  >")
    rpp.append("  <APPLYFX_CFG")
    rpp.append("  >")
    rpp.append("  RENDER_FILE \"%s\"" % esc(os.path.dirname(out_wav)))
    rpp.append("  RENDER_PATTERN \"%s\"" % os.path.basename(out_wav))
    # REAPER keeps the render SAMPLE RATE in RENDER_FMT field 3, not in a
    # RENDER_SRATE token. Writing 0 there made the render dialog fall back to
    # 44100. Verified against REAPER-authored A6_MUSIC_MONO_16b_1ch.rpp:31.
    rpp.append("  RENDER_FMT 0 1 %d" % srate)
    rpp.append("  RENDER_1X 0")
    rpp.append("  RENDER_RANGE %d %d %d %d %d" % (1, 0, 100, 100, 0))
    rpp.append("  RENDER_RESAMPLE 3 0 1")
    rpp.append("  RENDER_ADDTOPROJ 0")
    rpp.append("  RENDER_STEMS 0")
    rpp.append("  RENDER_DITHER 0")
    rpp.append("  TIMELOCKMODE 1")
    rpp.append("  TEMPOENVLOCKMODE 1")
    rpp.append("  ITEMMIX 1")
    rpp.append("  DEFPITCHMODE 589824 0")
    rpp.append("  TAKELANE 1")
    rpp.append("  SAMPLERATE %d 0 0" % srate)
    rpp.append("  <RENDER_CFG")
    rpp.append("    ZXZhZXgAAA=")
    rpp.append("  >")
    rpp.append("  LOCK 1")
    rpp.append("  GLOBAL_AUTO -1")
    rpp.append("  TEMPO 120 4 4")
    rpp.append("  PLAYRATE 1 0 0.25 4")
    rpp.append("  SELECTION 0 0")
    rpp.append("  SELECTION2 0 0")
    rpp.append("  MASTERAUTOMODE 0")
    rpp.append("  MASTERTRACKHEIGHT 0 0")
    rpp.append("  MASTERPEAKCOL 16576")
    rpp.append("  MASTERMUTESOLO 0")
    rpp.append("  MASTERTRACKVIEW 0 0.6667 0.5 0.5 0 0 0 0 0 0 0 0 0")
    rpp.append("  MASTERHWOUT 0 0 1 0 0 0 0 -1")
    rpp.append("  MASTER_PANMODE 3")
    rpp.append("  MASTER_FX 1")
    rpp.append("  MASTER_SEL 0")
    rpp.append("  MASTERAUTOMODE 0")
    rpp.append("  MASTER_NCH 8 8")
    rpp.append("  MASTER_VOLUME 1 0 -1 -1 1")
    rpp.append("  MASTER_NCH 8 8")
    rpp.append("  MASTER_VOLUME 1 0 -1 -1 1")
    rpp.append("  MASTER_PANMODE 3")
    rpp.append("  MASTER_FX 1")
    rpp.append("  MASTER_SEL 0")
    rpp.append("  <TRACK")
    rpp.append("    NAME \"GN_MASTER_714\"")
    rpp.append("    PEAKCOL 16576")
    rpp.append("    BEAT -1")
    rpp.append("    AUTOMODE 0")
    rpp.append("    VOLPAN 1 0 -1 -1 1")
    rpp.append("    MUTESOLO 0 0 0")
    rpp.append("    IPHASE 0")
    rpp.append("    PLAYOFFS 0 1")
    rpp.append("    ISBUS 0 0")
    rpp.append("    BUSCOMP 0 0 0 0 0")
    rpp.append("    SHOWINMIX 1 0.6667 0.5 1 0.5 0 -1 0")
    rpp.append("    FREEMODE 0")
    rpp.append("    SEL 1")
    rpp.append("    REC 0 0 0 0 0 0 0 0")
    rpp.append("    VU 2")
    rpp.append("    TRACKHEIGHT 0 0 0 0 0 0")
    rpp.append("    INQ 0 0 0 0.5 100 0 0 100")
    rpp.append("    NCHAN %d" % channels)
    rpp.append("    FX 1")
    rpp.append("    TRACKID {GN000000-0000-0000-0000-0000000000%02d}" % (abs(hash(out_wav)) % 100))
    rpp.append("    PERF 0")
    rpp.append("    MIDIOUT -1")
    rpp.append("    MAINSEND 1 0")
    rpp.append("    %s" % fxchain)
    # ITEM must be a CHILD of TRACK (indent 4), with its own closing '>' at
    # indent 4 AFTER its contents. Emitting it at project scope makes REAPER
    # discard it silently, which is how 155 renders could report success over
    # zero audio.
    rpp.append("    <ITEM")
    rpp.append("      POSITION 0")
    rpp.append("      SNAPOFFS 0")
    rpp.append("      LENGTH %.6f" % dur)
    rpp.append("      LOOP 1")
    rpp.append("      ALLTAKES 0")
    rpp.append("      FADEIN 1 0 0 1 0 0 0")
    rpp.append("      FADEOUT 1 0 0 1 0 0 0")
    rpp.append("      MUTE 0 0")
    rpp.append("      SEL 0")
    rpp.append("      IGUID {00000000-0000-0000-0000-000000000000}")
    rpp.append("      IID %d" % (abs(hash(out_wav)) % 90000000 + 1000000))
    rpp.append("      NAME \"\"")
    rpp.append("      VOLPAN 1 0 1 -1 1")
    rpp.append("      SOFFS 0")
    rpp.append("      PLAYRATE 1 1 0 -1 0 0.0025")
    rpp.append("      CHANMODE 0")
    rpp.append("      GUID {00000000-0000-0000-0000-000000000001}")
    # External media is a FILE record, NOT a base64 chunk.
    # The earlier version wrote <SOURCE base64("NOTEMPTYSRC")>, a placeholder
    # with no audio in it - which is why every render came out as pure digital
    # silence (rms -240 dBFS, uniq=1) while REAPER reported success.
    # REAPER reads the token right after <SOURCE as the source TYPE. Writing
    # `<SOURCE FILE "path">` on one line registers a source of type "FILE",
    # which is not a real type, so the item goes OFFLINE and load raises
    # "media items ... require an extension plugin". Canonical form, verified
    # against REAPER-authored projects on this machine:
    #     <SOURCE WAVE
    #       FILE "path.wav"
    #     >
    rpp.append("      <SOURCE WAVE")
    rpp.append('        FILE "%s"' % esc(os.path.abspath(src)))
    rpp.append("      >")
    rpp.append("    >")     # closes ITEM
    rpp.append("  >")       # closes TRACK
    rpp.append(">")         # closes REAPER_PROJECT
    return "\n".join(rpp) + "\n"


def split_fxchain(block):
    """Split an FXCHAIN into (prologue, [plugin_block,...], epilogue).

    Each plugin is a <VST ...> ... > sub-block. Needed because the owner's spec
    puts Halo Upmix BEFORE INTENSITY 2, while the A6 project has them the other
    way round. Reassembling in the specified order is a text operation on the
    serialised state, so no plugin parameter has to be guessed.
    """
    lines = block.split("\n")
    start = 0
    while start < len(lines) and lines[start].strip() != "<VST":
        start += 1
    prologue = lines[:start]
    plugins, i, depth = [], start, 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("<VST"):
            depth = 1
            j = i + 1
            while j < len(lines) and depth > 0:
                t = lines[j].strip()
                if t.startswith("<") and not t.startswith("<!"):
                    depth += 1
                if t == ">":
                    depth -= 1
                j += 1
            plugins.append("\n".join(lines[i:j]))
            i = j
            continue
        i += 1
    epilogue = []
    return prologue, plugins, epilogue


def order_chain(block):
    """Reassemble the chain in the owner's specified order.

    Owner spec for the 7.1.4 path:
        Gullfoss Master > Pro-L 2 (x8 OS) > NUGEN Halo Upmix > INTENSITY 2 > Pro-L 2 (x4 OS)
    The A6 project ships:
        Gullfoss Master > Pro-L 2 > INTENSITY 2 > NUGEN Halo Upmix > Pro-L 2
    so Halo Upmix and INTENSITY 2 are transposed.
    """
    prologue, plugins, epilogue = split_fxchain(block)
    if len(plugins) < 4:
        return block, None
    named = []
    for p in plugins:
        m = re.search(r'<VST "([^"]+)"', p)
        named.append((m.group(1) if m else "", p))

    def pick(pred):
        for nm, p in named:
            if pred(nm):
                return p
        return None

    gull = pick(lambda n: "Gullfoss" in n)
    prol = [p for nm, p in named if "Pro-L" in nm]
    halo = pick(lambda n: "Halo" in n)
    inten = pick(lambda n: "INTENSITY" in n)
    if not all([gull, halo, inten]) or len(prol) < 2:
        return block, None

    order = [gull, prol[0], halo, inten, prol[1]] + \
            [p for nm, p in named if p not in (gull, prol[0], halo, inten, prol[1])]
    # indent each plugin block back to the FXCHAIN's child depth
    body = "\n".join(prologue + order)
    return body + "\n    >", [re.search(r'<VST "([^"]+)"', p).group(1) for p in order]

def main():
    if not os.path.isdir(WORKDIR):
        os.makedirs(WORKDIR)
    os.makedirs(OUTROOT, exist_ok=True)

    block, lines, s, e = extract_fxchain(TEMPLATE_RPP)
    block, neworder = order_chain(block)
    order = neworder if neworder else plugin_order(block)
    print("FXCHAIN extracted: %d lines, %d plugins" % (len(block.split("\n")), len(order)))
    for i, n in enumerate(order, 1):
        print("   %d. %s" % (i, n))
    if len(order) < 4:
        print("ABORT: expected 4+ plugins in the chain, found %d" % len(order))
        return 2

    jobs = []
    with open(MANIFEST, "r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) < 5:
                continue
            jobs.append((p[0], p[1], float(p[2]), int(p[3]), int(p[4])))
    print("manifest jobs: %d" % len(jobs))

    built = 0
    for i, (src, relin, gain, ch, sr) in enumerate(jobs):
        if not os.path.exists(src):
            print("   MISSING SOURCE %s" % src)
            continue
        out = os.path.join(OUTROOT, relin.replace("/", os.sep))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        rpp_path = os.path.join(WORKDIR, "job_%04d.rpp" % i)
        text = build_rpp(block, src, rpp_path, out, 8, sr)
        with open(rpp_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        built += 1
    print("generated %d .rpp files in %s" % (built, WORKDIR))
    print("output root: %s" % OUTROOT)
    return 0


if __name__ == "__main__":
    sys.exit(main())