"""Restore the executable path that the size correction accidentally consumed.

The replacement anchor included the path and the stale size together, so the new
sentence reads "the Shipping link produced **180 829 184 B** (...)" and no longer
names the file. Put the path back and keep the measured facts.
"""
import io

BS = chr(92)
PATH = "AGENTS.md"

with io.open(PATH, encoding="utf-8") as fh:
    lines = fh.read().split("\n")

anchor = "**180 829 184 B** (rebuilt 2026-10-26"
hits = [i for i, line in enumerate(lines) if anchor in line]
assert len(hits) == 1, "expected exactly one hit, got %d" % len(hits)

i = hits[0]
old = lines[i]
new = ("`Binaries%A%sWin64%A%sGrandpaNight-Win64-Shipping.exe`, **180 829 184 B** (rebuilt "
       "2026-10-26, sha256 `3A22E9CD1636…C1AF`, byte-identical to Beta 0's binary) ·").replace("%A%", BS)
lines[i] = new
print("was: " + old)
print("now: " + new)

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))
