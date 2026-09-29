"""Generate per-group REAPER session files from the prepared chain session.

WHY THREE PASSES AND NOT ONE 80-FILE MIX
----------------------------------------
The brief forbids stacking the whole library into one limiter input: the music
already sits at -4.50 dBTP, so a single summed bus would ask one -4 dBTP ceiling
to absorb 80 simultaneous sources and would clamp continuously. Each group is
therefore rendered through the SAME serial chain in its own pass, and each pass
is measured independently.

The FXCHAIN block is copied verbatim from gn_mix_final_2026-09-28.rpp, so every
plugin instance keeps the exact parameter state that session was verified with
(Gullfoss Recover/Tame 0.20, Pro-L 2 ceiling 0.933333 with x16 then x4).

Sources are laid end-to-end with a fixed gap and never overlap, so each cue is
limited in isolation rather than summed with its neighbours.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

BASE = r"E:\GNight\Audio\REAPER\gn_mix_final_2026-09-28.rpp"
OUTDIR = r"E:\GNight\Audio\REAPER"

GROUPS = [
    ("MUSIC", [r"E:\GNight\Audio\Music\PCM16"]),
    ("SFX_B1", [r"E:\GNight\Audio\Generated"]),
    ("SFX_B2", [r"E:\GNight\Audio\Generated\SFX_Batch2"]),
]

GAP_S = 0.5          # silence between cues so nothing sums
FADE_IN_S = 0.002    # de-click on file boundaries


def load_base():
    txt = open(BASE, encoding="utf-8", errors="replace").read()
    lines = txt.split("\n")
    si = next(i for i, l in enumerate(lines) if l.strip().startswith("<TRACK "))
    # the single existing ITEM lives after </FXCHAIN>; find it
    ii = next(i for i, l in enumerate(lines) if l.strip() == "<ITEM")
    # matching close
    depth = 0
    for j in range(ii, len(lines)):
        s = lines[j].strip()
        if s == "<ITEM":
            depth += 1
        elif s == ">":
            depth -= 1
            if depth == 0:
                break
    return lines, ii, j, si


ITEM_TMPL = """    <ITEM
      POSITION {pos:.6f}
      SNAPOFFS 0
      LENGTH {ln:.6f}
      LOOP 0
      ALLTAKES 0
      FADEIN 1 {fi:.6f} 0.5 1 0 0 0
      FADEOUT 1 0 0 1 0 0 0
      MUTE 0 0
      SEL 0
      IGUID {{F2F35330-AC22-4251-B7BC-45652131B6B5}}
      IID {iid}
      NAME {name}
      VOLPAN 1 0 1 -1
      SOFFS 0
      PLAYRATE 1 1 0 -1 0 0.0025
      CHANMODE 0
      GUID {{{guid}}}
      <SOURCE WAVE
        FILE "{path}"
      >
    >"""


def main():
    lines, item_start, item_end, track_start = load_base()
    head = lines[:item_start]
    tail = lines[item_end + 1:]

    manifest = []
    for gname, roots in GROUPS:
        files = []
        for root in roots:
            for n in sorted(os.listdir(root)):
                if n.lower().endswith(".wav"):
                    files.append(os.path.join(root, n))
        items = []
        t = 0.0
        iid = 1000
        for p in files:
            dur = M.measure(p)["duration_s"]
            ln = max(dur, 0.05)
            items.append(ITEM_TMPL.format(
                pos=t, ln=ln, fi=min(FADE_IN_S, ln / 2.0), iid=iid,
                name=os.path.basename(p), path=p.replace("\\", "\\\\"),
                guid="%08X-0000-4000-8000-%012X" % (iid, iid)))
            t += ln + GAP_S
            iid += 1

        body = head + items + tail
        out = os.path.join(OUTDIR, "gn_mix_%s_2026-09-28.rpp" % gname.lower())
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(body))
        total = t - GAP_S
        manifest.append((gname, len(files), total, out))
        print("%-7s %3d files  %8.2f s  -> %s" % (gname, len(files), total, out))

    with open(os.path.join(OUTDIR, "gn_mix_manifest_2026-09-28.txt"), "w",
              encoding="utf-8") as f:
        for gname, n, total, out in manifest:
            f.write("%s\t%d\t%.3f\t%s\n" % (gname, n, total, out))
    print("\nGAP_S=%.2f  FADE_IN_S=%.3f  (items never overlap)" % (GAP_S, FADE_IN_S))


if __name__ == "__main__":
    main()
