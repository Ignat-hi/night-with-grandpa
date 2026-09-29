"""Build a ceiling-test session: one item, the over-unity hot source, same chain.

Written as a new session file rather than mutating the group sessions, so the
group files keep their verified state and the control render cannot disturb
them.
"""
import os
import re

SRC = r"E:\GNight\Audio\REAPER\gn_mix_final_2026-09-28.rpp"
DST = r"E:\GNight\Audio\REAPER\gn_mix_ceilingtest_2026-09-28.rpp"
HOT = r"E:\GNight\Audio\REAPER\test_source_hot.wav"

ITEM = """    <ITEM
      POSITION 0.000000
      SNAPOFFS 0
      LENGTH 4.000000
      LOOP 0
      ALLTAKES 0
      FADEIN 1 0.000000 0 1 0 0 0
      FADEOUT 1 0 0 1 0 0 0
      MUTE 0 0
      SEL 1
      IGUID {F2F35330-AC22-4251-B7BC-45652131B6B5}
      IID 900
      NAME test_source_hot.wav
      VOLPAN 1 0 1 -1
      SOFFS 0
      PLAYRATE 1 1 0 -1 0 0.0025
      CHANMODE 0
      GUID {00000900-0000-4000-8000-000000000900}
      <SOURCE WAVE
        FILE "%s"
      >
    >"""


def main():
    lines = open(SRC, encoding="utf-8", errors="replace").read().split("\n")
    ii = next(i for i, l in enumerate(lines) if l.strip() == "<ITEM")
    depth = 0
    for j in range(ii, len(lines)):
        s = lines[j].strip()
        if s == "<ITEM":
            depth += 1
        elif s == ">":
            depth -= 1
            if depth == 0:
                break
    out = lines[:ii] + [ITEM % HOT.replace("\\", "\\\\")] + lines[j + 1:]
    with open(DST, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    print("wrote", DST)


if __name__ == "__main__":
    main()
