"""Replace the three gate bullets in the receipt by line index.

Why a script and not an edit: the text contains `.tools\\audio\\measure_wav.py`, and a
backslash-a sequence does not survive being passed through JSON - it arrives as a bell
character, so the match fails while looking identical in the terminal. Operating by line
number removes the matching problem entirely, and the assertions make a wrong file fail
loudly instead of silently corrupting something.
"""
import io

PATH = "Research/beta1_receipt_2026-10-26.md"
BS = chr(92)  # backslash, built rather than written so no escaping layer can eat it

NEW = """* **The delivery rule is visible in the deltas.** Baseline (`HEAD`, what Beta 0 shipped) against
  delivered, same instrument: the two cues already under the ceiling moved by **+0.000 dB**
  (`STG_Death` -13.279 -> -13.279) and **+0.001 dB** (`STG_Lose` -7.065 -> -7.064) - untouched, as
  a ceiling rule requires - while all 10 offenders moved down. Voice: all 44 attenuated by
  -2.590...-3.220 dB from a uniform -1.412. Nothing was lifted.
* **Attenuation landed at *or under* the ceiling, never exactly on it.** `MUS_Chase_2` (-0.000 ->
  -4.466) and `STG_Jumpscare` (-0.000 -> -4.291) sit further below than the 3.9-4.1 dB band the
  other offenders occupy, because a dense mix's 4x oversampled true peak does not scale exactly
  with gain. That is why the contract is **"at or under -4.00 dBTP"**, verified per file, and not
  "set to exactly -4.000" - an earlier draft quoted the latter as if it were the rule.
* **Every delivered file was measured from disk** with `.tools%A%audio%Ameasure_wav.py` (stdlib RIFF
  + BS.1770, 4x oversampled true peak) and the baseline the same way from the blobs at `HEAD`
  (`_staging%Aw49_baseline_measure.py` -> `_staging%Aw49_baseline_verify.json`). The file reading is
  the verdict; the editor reading was only ever a decision aid.
* **Known-positive control**: `CS_INTRO_Arrival` is a cue the delivery chain had normalised to full
  scale - it measures **-0.000 dBTP** at `HEAD` - so it is a known-bad case, and the REAPER meter
  (**+0.01 dBTP**) and `measure_wav.py` agree it sits at 0 dBFS within 0.01 dB. A gate that cannot
  reproduce a known-bad number is not a gate.
""".replace("%A%", BS)

with io.open(PATH, encoding="utf-8") as fh:
    lines = fh.read().split("\n")

start = None
for i, line in enumerate(lines):
    if line.startswith("* Render format pinned at **48 kHz**"):
        start = i
        break
assert start is not None, "anchor bullet not found - refusing to guess"

end = None
for j in range(start, min(start + 12, len(lines))):
    if lines[j].rstrip().endswith("*verdict*."):
        end = j
        break
assert end is not None, "closing bullet not found - refusing to guess"

print("replacing lines %d..%d" % (start + 1, end + 1))
for k in range(start, end + 1):
    print("  - [" + lines[k] + "]")

lines[start:end + 1] = NEW.rstrip("\n").split("\n")

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))
print("done: %d lines in, %d out" % (end - start + 1, len(NEW.rstrip("\n").split("\n"))))
