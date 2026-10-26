"""Add the loudness defect to the Beta 1 gap audit and mark the PCM16 lane stale.

Two edits, both addressed by content because the anchors are ASCII and unique:
  * a new P0-3 row, inserted after the P0-2 row;
  * the P2-7 row gains the fact that the alternate lanes now hold PRE-fix levels.
"""
import io

PATH = "Research/beta1_gap_audit_2026-10-26.md"

P03 = (
    "| P0-3 | **The −4 dBTP gate measured PEAK, not loudness — and the owner heard it.** A true-peak "
    "ceiling bounds the tallest single sample; it cannot express \"the music is too loud under the "
    "dialogue\". Measured integrated loudness across the 12 cues spans **8.2 LU** (−26.2…−18.0), and "
    "the cue that opens the game (`CS_INTRO_Arrival`, **−18.2 LUFS**, LRA 22.4 LU) played **louder "
    "than the median dialogue line** (**−20.4 LUFS** over all 44 delivered voice files). It also "
    "played **3 dB hotter than its own play-map row specifies**, because the cutscene path called "
    "`PlayMusicOneShot` with its `0.0f` default while the play map passes "
    "`GMusicStingerTrimDb = −3.0f` | **FIXED (code + files).** (a) One source of truth: "
    "`UGNAudioDirector::MusicStingerTrimDb = −3.0f`, used by both `GNAudioPlayMap.cpp` and "
    "`GNCutsceneReceiver.cpp`. (b) The three cutscene cues regraded to **−23.0 LUFS file / −26.0 "
    "effective**, i.e. 5.6 dB under the dialogue median; beds and stingers already inside their "
    "targets were left **exactly** as they were. Re-measured from disk: **12 of 12 PASS on effective "
    "loudness**, true peaks still ≤ **−4.000 dBTP**, 0 clipped samples, and the frame count of all "
    "three regraded files is byte-identical to `HEAD` | `_staging%Aw50_music_loudness_after.json`, "
    "`_staging%Aw50_voice_lufs.json`; both halves of the routing defect in one pre-fix log: "
    "`_staging%Aw49_beta1dev_drive1.log:1888` `music one-shot clip='CS_INTRO_Arrival' gain_db=0.00` "
    "versus `:2036` `music one-shot clip='STG_Win_Dawn' gain_db=-3.00` |"
)

P27_TAIL = (
    " ⛔ **And they are now STALE, measured 2026-10-26:** `PCM16/` still holds the pre-loudness "
    "levels, because the regrade touched only the top-level 24-bit masters — which is what the "
    "runtime opens (`_staging%Aw49_beta1dev_drive1.log:1887` `loaded …/Audio/Music/CS_INTRO_Arrival.wav: "
    "2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit`; **zero** log references to `PCM16` "
    "or `LOSSY_TIER_OGG` across the whole packaged run). Regrading them needs a 16-bit path the "
    "current gate script does not have."
)

BS = chr(92)

with io.open(PATH, encoding="utf-8") as fh:
    text = fh.read()

p03 = P03.replace("%A%", BS)
p27 = P27_TAIL.replace("%A%", BS)

lines = text.split("\n")

p02 = next(i for i, l in enumerate(lines) if l.startswith("| P0-2 |"))
assert not lines[p02 + 1].startswith("| P0-3 |"), "P0-3 already present"
lines.insert(p02 + 1, p03)

p27_idx = next(i for i, l in enumerate(lines) if l.startswith("| P2-7 |"))
assert "STALE" not in lines[p27_idx]
lines[p27_idx] = lines[p27_idx].rstrip() + p27

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))

print("inserted P0-3 at line %d" % (p02 + 2))
print("extended P2-7 at line %d" % (p27_idx + 1))
print("placeholder residue: %d" % "\n".join(lines).count("%A"))
