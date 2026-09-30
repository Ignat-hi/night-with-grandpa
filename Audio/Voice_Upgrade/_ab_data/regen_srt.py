# -*- coding: utf-8 -*-
"""Regenerate subtitles.srt / subtitles_en.srt TIMESTAMPS from subtitles.json.

The SRTs are not read by GNVoiceSubsystem (only subtitles.json is), but they
were a cumulative timeline built from the XTTS durations, so after the swap
every cue time was wrong. Text is copied verbatim out of the manifest; only the
timestamps move. No text is authored, edited, or normalised here.

Cumulative rule replicated from the pre-swap files: end_ms += round(dur*1000)
on the already-rounded running total, so the timeline is reproducible
bit-for-bit against the old files given the old durations.
"""
import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")

VOICE = r"E:\GNight\Audio\Voice"
MANIFEST = os.path.join(VOICE, "subtitles.json")


def tc(ms):
    h, rem = divmod(int(ms), 3600000)
    m, rem = divmod(rem, 60000)
    s, msec = divmod(rem, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, msec)


def build(rows, dur_key, text_key):
    out, end = [], 0
    for i, r in enumerate(rows, 1):
        start = end
        end += round(r[dur_key] * 1000)
        out.append("%d\n%s --> %s\n%s\n" % (i, tc(start), tc(end), r[text_key]))
    return "\n".join(out)


with open(MANIFEST, encoding="utf-8") as f:
    rows = json.load(f)
print(f"manifest rows: {len(rows)}")

for name, dk, tk in (("subtitles.srt", "dur_ru", "text_ru"),
                     ("subtitles_en.srt", "dur_en", "text_en")):
    path = os.path.join(VOICE, name)
    before = open(path, encoding="utf-8").read()
    after = build(rows, dk, tk)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(after)
    # text must be untouched: compare the text lines only
    def texts(s):
        return [ln for ln in s.splitlines() if ln and not ln.isdigit() and "-->" not in ln]
    same = texts(before) == texts(after)
    print(f"  {name:18s} text preserved: {same}   bytes {len(before.encode())} -> {len(after.encode())}")
    if not same:
        sys.exit(f"ABORT: {name} text changed — refusing to have written it")
