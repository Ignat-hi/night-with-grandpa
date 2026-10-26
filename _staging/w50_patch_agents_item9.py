"""Append item 9 to AGENTS.md section 6 (the Beta 1 audio pass record).

Uses ~BS~ as the backslash marker instead of the %A% placeholder this project
has been using, because %A% has now leaked into prose three times (a lone %A is
indistinguishable from text until the replacement pass runs, and the replacement
pass only fires on a complete placeholder).
"""
import io

PATH = "AGENTS.md"

ITEM9 = """9. \u26d4 **The \u22124 dBTP gate measured the wrong axis, and a human listening was the only instrument
   that could see it.** The owner's report was one sentence \u2014 "some music is still very loud" \u2014 and
   it was right. A true-peak ceiling bounds the tallest sample and says nothing about loudness:
   measured integrated loudness across the 12 cues spans **8.2 LU** (\u221226.2\u2026\u221218.0), and the cue that
   opens the game (`CS_INTRO_Arrival`, **\u221218.2 LUFS**, LRA 22.4 LU) played **louder than the median
   dialogue line** (**\u221220.4 LUFS** across all 44 delivered voice files). It also played **3 dB hotter
   than its own play-map row specifies**: `PlayMusicOneShot` defaults to `0.0f` and the cutscene path
   used that default, while the play map passes `GMusicStingerTrimDb = \u22123.0f`. Both halves are in one
   pre-fix log \u2014 `_staging~BS~w49_beta1dev_drive1.log:1888` `music one-shot clip='CS_INTRO_Arrival'
   gain_db=0.00` against `:2036` `music one-shot clip='STG_Win_Dawn' gain_db=-3.00`.
   Fixed in code (`UGNAudioDirector::MusicStingerTrimDb` is now the one value both callers use) and in
   the files (three cutscene cues regraded to \u221223.0 LUFS file / \u221226.0 effective, i.e. 5.6 dB under
   dialogue). Everything already inside its target was left **exactly** as it was, so this stays a
   ceiling and not a normalise-to. **The acceptance test is now EFFECTIVE loudness** \u2014 file LUFS plus
   the gain of the path that started the clip (bed \u22128, music one-shot \u22123, jumpscare 0) \u2014 and it passes
   **12 of 12** with true peaks still \u2264 **\u22124.000 dBTP** and 0 clipped samples, frame counts byte-identical
   to `HEAD`: `_staging~BS~w50_music_loudness_after.json`, reference `_staging~BS~w50_voice_lufs.json`.
   \u26d4 **Two traps on the way, both instrument.** A gate that walks `Audio~BS~Music` recursively silently
   mixes the `PCM16~BS~` and `LOSSY_TIER_OGG~BS~` delivery lanes into the shipped 12 and reports "12 of 24
   FAIL" (`_staging~BS~w47_verify.py` now defaults to top level and prints which lane it skipped); and
   **the runtime opens the top-level 24-bit master, not those lanes**
   (`_staging~BS~w49_beta1dev_drive1.log:1887` `loaded \u2026/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz,
   60.00 s, 5625 KB, source 24-bit -> 16-bit`; **zero** log references to `PCM16` across the whole
   packaged run), so regrading only `PCM16~BS~` would have been a silent no-op that measured fine.
"""

with io.open(PATH, encoding="utf-8") as fh:
    text = fh.read()

item = ITEM9.replace("~BS~", chr(92))

assert "|file \u2212 manifest|" in text, "wrong file?"
assert "9. \u26d4 **The \u22124 dBTP gate measured" not in text, "item 9 already present"

text = text.rstrip("\n") + "\n" + item + "\n"

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(text)

print("appended item 9; file now %d lines" % len(text.split("\n")))
