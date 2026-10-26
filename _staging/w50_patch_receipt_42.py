"""Insert receipt section 4.2: the re-proof after the music trim fix.

Anchored on the `## 5. Render gate` heading, which is ASCII and unique.
"""
import io

PATH = "Research/beta1_receipt_2026-10-26.md"

SECTION = """### 4.2 Re-proof after the music fix — the trim is inside the packaged binary

Same Development archive, rebuilt with §2.1's code change (`RunUAT BuildCookRun`,
`EXITCODE=0`), driven by `_staging~BS~w45_beta_driver.ps1` at `-NightSeconds 120` — short is enough
because the opening cue fires at frame 48. Log: `_staging~BS~w50_musicfix_dev_drive1.log`
(1 982 lines).

```
:1887 [GNLog] loaded E:/GNight/_ship/Beta1Dev/Windows/NightWithGrandpa/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit
:1888 [GNLog] music one-shot clip='CS_INTRO_Arrival' gain_db=-3.00 pitch=1.00 played=1
:1965 [GNLog] music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 ear=0 started=1
```

Three things this pins down:

* **The trim now reaches the cutscene path.** `gain_db=-3.00` here against `gain_db=0.00` for the
  *same* cue in the pre-fix run (`_staging~BS~w49_beta1dev_drive1.log:1888`). That is the code
  change, observed in a packaged process rather than inferred from the source.
* **The regraded file is the file that loads.** The path is the top-level 24-bit master —
  `Audio/Music/CS_INTRO_Arrival.wav`, `source 24-bit -> 16-bit` — not `PCM16~BS~`, which is what
  makes the −4.84 dB file trim audible at all. The archive copies hash-match the source tree
  **56 of 56** in both archives (§0).
* **Nothing in the voice lane moved.** `voice manifest ok pairs=22 files=44 rejected=0`, **5**
  `voice play`, **0** `voice refuse`, and `drift_ms=+0.00` on every one of the five — §3.1's
  frame-exact conform survives the rebuild.

The night itself ran: `result: alive=True elapsed_s=120`, **696 763 px** of scene motion between the
first and last timed shot, both chase beds starting on schedule.

Honest limits. A 120 s night cannot fire `STG_Win_Dawn` (dawn, 360 s) — its path is unchanged and
was already proven at `gain_db=-3.00` in the full-length pre-fix run. And **a log line is not an
ear**: what this section proves is that the code and the files now carry the intended gains, not
that the mix is finally right. What changed audibly is 3 dB of routing plus 4.84 dB of file gain on
the opening cue; §2.1 keeps the per-cue numbers so the next adjustment is arithmetic.

"""

with io.open(PATH, encoding="utf-8") as fh:
    lines = fh.read().split("\n")

block = SECTION.replace("~BS~", chr(92)).rstrip("\n").split("\n")

idx = next(i for i, l in enumerate(lines) if l.startswith("## 5. Render gate"))
assert "### 4.2 Re-proof after the music fix" not in "\n".join(lines), "4.2 already present"

lines[idx:idx] = block + [""]

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))

print("inserted 4.2 before line %d" % (idx + 1))
for n, l in enumerate(lines, 1):
    if l.startswith("## ") or l.startswith("### 4."):
        print("  :%d: %s" % (n, l.encode("ascii", "replace").decode()))
