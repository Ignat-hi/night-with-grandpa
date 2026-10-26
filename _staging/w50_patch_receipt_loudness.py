"""Insert the music-loudness section into the Beta 1 receipt.

Anchored on a backslash-free line and written through a placeholder for every
backslash, because a `.tools\\audio` path inside an edit string arrives as a bell
character and the match then fails while looking identical on screen.
"""
import io

BS = chr(92)
PATH = "Research/beta1_receipt_2026-10-26.md"

SECTION = """### 2.1 The ceiling was a peak gate, not a loudness gate — and the owner heard it

`-4.00 dBTP` bounds the tallest sample. It says nothing about how loud a cue *sounds*. The
owner's report after listening was one sentence — **"some music is still very loud"** — and it was
right: measured integrated loudness across these same 12 files spans **8.2 LU** (-26.2 … -18.0),
and the cue that opens the game sits at the loud end.

What a player hears is **file loudness + the gain of the path that started the clip**, and this
project has three paths with three different gains:

| path | gain | where |
|---|---|---|
| bed (`MUS_*`) | **-8.0 dB** | `GNAudioPlayMap.cpp:82` `GMusicBedTrimDb` |
| music one-shot (`CS_*`, `STG_Win_Dawn`) | **-3.0 dB** | `GNAudioPlayMap.cpp:86` `GMusicStingerTrimDb` |
| jumpscare (`STG_Jumpscare`) | **0.0 dB** | `GrandpaNightGameMode.h:418` `JumpscareStingerGainDb` |

⛔ **The cutscene path did not apply its trim, and that was the defect.** `PlayMusicOneShot`
defaults to `0.0f` (`GNAudioDirector.h:751`) and `GNCutsceneReceiver.cpp:581` called it with no
gain, so `CS_INTRO_Arrival` — the loudest asset in the game at **-18.2 LUFS**, LRA 22.4 LU —
played **3 dB hotter over the intro dialogue** than its own play-map row specifies. One packaged
log contains both halves of the proof:

```
_staging%Aw49_beta1dev_drive1.log:1888
  music one-shot clip='CS_INTRO_Arrival' gain_db=0.00    <- cutscene path, trim not applied
_staging%Aw49_beta1dev_drive1.log:2036
  music one-shot clip='STG_Win_Dawn'     gain_db=-3.00    <- play-map path, trimmed as authored
```

**Two fixes.** (a) The trim now has one home — `UGNAudioDirector::MusicStingerTrimDb = -3.0f`
(`GNAudioDirector.h:739`) — which `GNAudioPlayMap.cpp` and `GNCutsceneReceiver.cpp` both use, so
the same file cannot play at two levels depending on which caller reached it. (b) The three
cutscene cues were regraded by file gain to land at **-23.0 LUFS file / -26.0 LUFS effective**,
i.e. **5.6 dB under the dialogue median of -20.4 LUFS**, measured across all 44 delivered voice
files (`_staging%Aw50_voice_lufs.json`).

| cue | before (file / effective) | after (file / effective) | trim |
|---|---|---|---|
| `CS_INTRO_Arrival` | -18.2 / **-18.2** | -23.0 / **-26.0** | -4.84 dB |
| `CS_FINALE_Escape_Dawn` | -19.5 / **-19.5** | -23.0 / **-26.0** | -3.49 dB |
| `CS_MIDPOINT_Discovery` | -21.0 / **-21.0** | -23.0 / **-26.0** | -2.01 dB |

Everything else was already inside its target and was **left exactly as it was**: beds sit at
-26.0…-33.0 effective, stingers at -23.4…-29.2, and the jumpscare stays the hottest music-lane
cue at -23.4 because that is what a jumpscare is for. Nothing was lifted, so the quiet cues and
the mix's deliberate dynamic range survive — the same "ceiling, not target" rule as §1, applied
to loudness instead of peak.

Acceptance, re-measured from disk after the change (`_staging%Aw50_music_loudness.py --apply`,
table `_staging%Aw50_music_loudness_after.json`): **12 of 12 PASS** on *effective* loudness,
true-peak ceiling still respected (**worst -4.000 dBTP**), **zero** clipped samples, and the
frame count of all three regraded files is **byte-identical to `HEAD`** — length is a contract
here (§3.1), so a gain change that moved it would have been a regression.

⛔ **The lesson is the instrument, not the number.** A true-peak ceiling is a safety property; it
cannot express "the music is too loud under the dialogue", and this gate returned 12/12 both
before and after the fix. That is the shape of a gate measuring the wrong axis — and it took a
human listening to catch it, which is why §5's render gate exists for pixels and this section now
exists for loudness.
"""

with io.open(PATH, encoding="utf-8") as fh:
    lines = fh.read().split("\n")

# Insert immediately after the closing sentence of section 2 (§2's paragraph ends with
# the table citation), i.e. before the '---' that follows it.
anchor = "`_staging\\w47_music_verify.json`, rendered text in"
hits = [i for i, line in enumerate(lines) if anchor in line]
assert len(hits) == 1, "anchor matched %d lines" % len(hits)

start = hits[0]
# The paragraph continues one more line, then a blank, then '---'.
insert_at = start + 1
while insert_at < len(lines) and lines[insert_at].strip() != "":
    insert_at += 1

block = SECTION.replace("%A%", BS).rstrip("\n").split("\n")
lines[insert_at:insert_at] = [""] + block

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))

print("inserted %d lines at line %d" % (len(block) + 1, insert_at + 1))
