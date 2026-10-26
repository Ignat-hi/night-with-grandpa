"""Tighten §3.1 with the fully measured numbers (all 44 files, not just English)."""
import io

BS = chr(92)
PATH = "Research/beta1_receipt_2026-10-26.md"

with io.open(PATH, encoding="utf-8") as fh:
    text = fh.read()

old_a = ("The recorded 44 files sat at exactly **0.500 ms**, the signature of rounding. Measured against the\n"
         "blobs in git, the renders had moved **21 of 22** English files by **\u221238\u2026+43 samples**:")
new_a = ("The recorded 44 files sat at exactly **0.500 ms**, the signature of rounding. Measured against the\n"
         "blobs in git, the renders moved **37 of 44** files by **\u221239\u2026+43 samples** \u2014 and **10 of them\n"
         "landed exactly on \u00b11.000 ms**, because the render\u2019s own drift (up to \u00b10.9 ms) adds to the\n"
         "manifest\u2019s own rounding (up to \u00b10.5 ms). The arithmetic is exact, not approximate:\n"
         "\n"
         "```\n"
         "grandma_01_en.wav   HEAD \u22120.500 ms  +  render \u22120.500 ms  =  \u22121.000 ms\n"
         "ignat_02_ru.wav     HEAD \u22120.188 ms  +  render \u22120.812 ms  =  \u22121.000 ms\n"
         "grandpa_08_en.wav   HEAD +0.104 ms  +  render +0.896 ms  =  +1.000 ms\n"
         "```\n"
         "\n"
         "Full tables: `_staging%Aw49_render_delta_stdout.txt` (what the render did, all 44) and\n"
         "`_staging%Aw49_duration_audit_stdout.txt` (what the conform restored):")

assert text.count(old_a) == 1, "anchor A not found"
text = text.replace(old_a, new_a)

old_b = "| after the gate's render | **1.000 ms** \u2014 the bound, and a hair over it in floating point |"
new_b = "| after the gate's render | **1.000 ms on 10 files** \u2014 the bound, and a hair over it in floating point |"
assert text.count(old_b) == 1, "anchor B not found"
text = text.replace(old_b, new_b)

text = text.replace("%A%", BS)
with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(text)
print("patched " + PATH)
