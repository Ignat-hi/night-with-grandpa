"""Two surgical edits to the Beta 1 receipt, addressed by line index.

Line-index patching rather than string matching, because every string that
matters here contains a Windows path and a backslash inside a JSON/JSON-in-shell
string is a control character waiting to happen. This project has already lost
edits that way twice.

1. Drop the duplicated `### 4.1 After the voice fix` heading (two identical
   headings, with a blank line between them, so an adjacency check missed it).
2. Point section 2 at section 2.1: a peak table cannot see loudness.
"""
import io

PATH = "Research/beta1_receipt_2026-10-26.md"

with io.open(PATH, encoding="utf-8") as fh:
    lines = fh.read().split("\n")

# --- 1. duplicate heading ------------------------------------------------------
dups = [i for i, l in enumerate(lines) if l.strip() == "### 4.1 After the voice fix"]
assert len(dups) == 2, "expected 2 identical 4.1 headings, found %d" % len(dups)

del lines[dups[1]]
# Removing it leaves the blank line that followed it directly under the blank
# that preceded it; collapse one pair so the heading keeps a single spacer.
if lines[dups[1]].strip() == "" and lines[dups[1] - 1].strip() == "":
    del lines[dups[1]]

# --- 2. pointer from section 2 to 2.1 -----------------------------------------
start = next(i for i, l in enumerate(lines) if l.startswith("## 2. Music"))
end = start + 1
while end < len(lines) and lines[end].strip() != "":
    end += 1

note = ("A true-peak ceiling says nothing about how loud a cue *sounds* - §2.1 is the axis this "
        "table cannot see, and it is where the owner's listening report (\"some music is still "
        "very loud\") became a measured fix.")
lines.insert(end, "")
lines.insert(end + 1, note)

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))

print("duplicate 4.1 removed; pointer inserted at line %d" % (end + 2))
for n, l in enumerate(lines, 1):
    if l.startswith("### 4.1") or l.startswith("### 2.1") or l.startswith("## 2."):
        print("  :%d: %s" % (n, l.encode("ascii", "replace").decode()))
