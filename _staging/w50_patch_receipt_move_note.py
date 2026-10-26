"""Move the section-2 pointer below the paragraph it belongs to.

The previous pass inserted it at the first blank line after the `## 2.` heading,
which is directly under the heading, before "Body: ...". Read one way that is a
lead-in; read the way the rest of this receipt reads, every section opens with
its result and the cross-reference closes it. Fixing the position rather than
leaving a structurally odd paragraph.
"""
import io

PATH = "Research/beta1_receipt_2026-10-26.md"

with io.open(PATH, encoding="utf-8") as fh:
    lines = fh.read().split("\n")

note_idx = [i for i, l in enumerate(lines) if l.startswith("A true-peak ceiling")]
assert len(note_idx) == 1, note_idx
note = lines.pop(note_idx[0])
# drop the blank the note left behind (either side, whichever is doubled)
if note_idx[0] < len(lines) and lines[note_idx[0]].strip() == "":
    del lines[note_idx[0]]
elif note_idx[0] - 1 >= 0 and lines[note_idx[0] - 1].strip() == "":
    del lines[note_idx[0] - 1]

para_end = next(i for i, l in enumerate(lines) if l.startswith("`_staging") and "audio_tables" in l)
assert lines[para_end + 1].strip() == "", "expected a blank line after the paragraph"

lines.insert(para_end + 1, note)

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))

print("moved; section 2 now reads:")
for i in range(87, 98):
    print("  :%d: %s" % (i + 1, lines[i]))
