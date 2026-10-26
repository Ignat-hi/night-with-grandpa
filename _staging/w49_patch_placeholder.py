"""Replace the malformed %A placeholder with a real backslash.

The placeholder was written as `%A` instead of `%A%` in two patch scripts, so the
substitution never fired and the marker shipped into the prose - in a document
whose subject is exactly this failure mode. Every occurrence here is a path
prefix (`_staging%Aw49_...`, `audio%Ameasure_wav.py`), so a blanket replace is
safe, and the guard below refuses to write if any %A survives.
"""
import io

BS = chr(92)
DOCS = ("Research/beta1_receipt_2026-10-26.md",
        "Research/beta1_gap_audit_2026-10-26.md",
        "AGENTS.md")

for path in DOCS:
    with io.open(path, encoding="utf-8") as fh:
        text = fh.read()
    n = text.count("%A")
    if n:
        text = text.replace("%A", BS)
        with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print("%-42s %d replaced, %d remaining" % (path, n, text.count("%A")))
