# Beta 1 receipt - 2026-10-26

**What this is.** The second archive pair built off this tree, and the receipt for the one change
that distinguishes it from Beta 0: **the audio**. Beta 0 shipped cues over the project's own
−4 dBTP ceiling; Beta 1 ships every cue at or under it, and — the part Beta 0 could not claim —
**measured in the packed archive, by a packaged process, at the level the game actually loads**.

**Verdict: the audio objective is met and proven in the Development archive; the Shipping archive
carries the identical data and was verified by hash, not by log** (Shipping writes no log at all
on this build — see §6). Relative to Beta 0 the audio changed and one C++ gain changed, and the
archive shows exactly that split: `pakchunk0-Windows.pak` is **bit-for-bit Beta 0's**
(`42A23CDA…`, 12,565,945 B, with `pakchunk0-Windows.ucas` at 719,676,480 B and `.utoc` at 494,414 B
also unchanged), while the shipping executable is **rebuilt** — `BB4926C0…`, 180,830,208 B — because
§2.1's trim fix is compiled into it. That pak/exe split is itself the proof that the audio travels
**loose beside the pak**, which is the path the runtime opens (§2.1, `_staging\w49_beta1dev_drive1.log:1887`).

| | |
|---|---|
| Shipping archive | `E:\GNight\_ship\Beta1` — game payload **369 files, 1 683 367 842 B (1 605.4 MB)**; whole archive **395 files, 1 797 044 746 B** (the difference is `Windows\Engine`: 21 files, 113 201 951 B) |
| Development archive | `E:\GNight\_ship\Beta1Dev` — payload **386 files, 2 229 675 523 B (2 126.4 MB)** excluding `Saved\` (the one that logs); plus **12 files / 1 572 115 B** of `Saved\` residue written by the verification run below |
| Build | `RunUAT BuildCookRun`, `EXITCODE=0` for both, logs `_staging\w50_buildcookrun_shipping.log` and `_staging\w50_buildcookrun_dev.log` |
| Audio delta vs Beta 0 | shipping payload **+50 096 B** and Development payload **+57 776 B** — 12 music + 44 voice WAVs replaced, plus the rebuilt executable; `Audio/Music` and `Audio/Voice` hash-match the source trees **56 of 56 in both archives** |

⛔ **The `369` and `397` figures this table used to carry were two different scopes of one
archive, not two archives.** Re-measured 2026-10-26: `Windows\NightWithGrandpa` alone is 369 files
in Shipping, while the whole staged archive is 395 because `Windows\Engine` ships beside it; the
Development payload is 386 files before this session's run writes `Saved\`. A file count without
its root is not a measurement — the same trap as the `project_point_to_navigation` extent default
in `docs/topic/known-false-claims.md` §40.

---

## 1. The ceiling, and why −4 is a ceiling and not a target

`Audio\Music\_build\_delivery.json` carries `ceiling_dbtp: -4.0` — the project's own contract.
A ceiling means **offenders are attenuated to it and quieter cues are left alone**, so the gate
moved 10 of 12 music files and all 44 voice lines, and left `STG_Death` at -13.279 dBTP where it
already sat comfortably below (and `STG_Lose` at -7.065). Normalising every cue *up* to -4.00
would have flattened the mix's deliberate dynamic range for a number nobody asked for.

Baseline measured from the **blobs at HEAD** — the bytes the Beta 0 archive was built from —
by `_staging\w49_baseline_measure.py` with the same instrument as the gate
(`_staging\w49_baseline_verify.json`). This replaced an inherited figure, and the inherited figure
was wrong:

| Lane | Container | Over ceiling | Worst | Ceiling |
|---|---|---|---|---|
| Music (12) | 48000 / 24-bit / 2 ch | **10 of 12** | **-0.000 dBTP**, five files tied at full scale (`CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`, `MUS_Chase_1`, `MUS_Chase_2`, `STG_Jumpscare`) | -4.00 |
| Voice (44) | 48000 / 16-bit / 1 ch | **44 of 44** | **-1.412 dBTP**, and that is the value of *every* file — min, median and max are identical | -4.00 |

⛔ **Two inherited numbers died here.** "9 of 12" was wrong: `STG_Lose` (-7.065) and `STG_Death`
(-13.279) are the only two under the ceiling, so **10** were over. And "worst `MUS_Chase_2` +0.46"
was wrong twice over — `MUS_Chase_2` measures **-0.000 dBTP** at HEAD, and the worst is a
five-way tie at full scale. The `+0.526` figure that circulates belongs to
`_delivery.json`'s `src_true_peak_dbtp`, i.e. the *source* before the delivery chain's own
limiting, not the file that shipped. **Neither number is a mistake in the audio; both are the same
mistake in the docs — quoting a measurement of a different artefact.**

### The instrument, and the control that licensed it

Gain staging was done in REAPER 7.80 through the MCP bridge, one file at a time. ⛔ **The session
that did it was never saved, and the project on disk is not it.** `_staging\w47_gate.rpp`
(3 173 B, 2026-10-26 16:48) is a **single-item probe**: one track (`PROBE2`), one item
(`STG_Jumpscare.wav`), and `<FXCHAIN` **absent** — no plugins at all.

```
<TRACK blocks : 1      <ITEM blocks : 1      <FXCHAIN : 0
NAME PROBE2            FILE "E:\GNight\Audio\Music\STG_Jumpscare.wav"
RENDER_FMT 0 2 0       SAMPLERATE 48000 1 0
```

So the earlier draft of this section — "56 items, one per file, per-item gain, master chain ending
in Pro-L 2" — **described a project that has no artifact**, and the Pro-L 2 claims that hung off it
(its output level, whether it ever engaged as a compressor) are **retracted, not softened**. What
the probe does license is narrower and still useful: REAPER renders an item at **project rate
48 kHz, stereo**, so the render path is 48 kHz and not silently resampling.

* **The delivery rule is visible in the deltas.** Baseline (`HEAD`, what Beta 0 shipped) against
  delivered, same instrument: the two cues already under the ceiling moved by **+0.000 dB**
  (`STG_Death` -13.279 -> -13.279) and **+0.001 dB** (`STG_Lose` -7.065 -> -7.064) - untouched, as
  a ceiling rule requires - while all 10 offenders moved down. Voice: all 44 attenuated by
  -2.590...-3.220 dB from a uniform -1.412. Nothing was lifted.
* **Attenuation landed at *or under* the ceiling, never exactly on it.** `MUS_Chase_2` (-0.000 ->
  -4.466) and `STG_Jumpscare` (-0.000 -> -4.291) sit further below than the 3.9-4.1 dB band the
  other offenders occupy, because a dense mix's 4x oversampled true peak does not scale exactly
  with gain. That is why the contract is **"at or under -4.00 dBTP"**, verified per file, and not
  "set to exactly -4.000" - an earlier draft quoted the latter as if it were the rule.
* **Every delivered file was measured from disk** with `.tools\audio\measure_wav.py` (stdlib RIFF
  + BS.1770, 4x oversampled true peak) and the baseline the same way from the blobs at `HEAD`
  (`_staging\w49_baseline_measure.py` -> `_staging\w49_baseline_verify.json`). The file reading is
  the verdict; the editor reading was only ever a decision aid.
* **Known-positive control**: `CS_INTRO_Arrival` is a cue the delivery chain had normalised to full
  scale - it measures **-0.000 dBTP** at `HEAD` - so it is a known-bad case, and the REAPER meter
  (**+0.01 dBTP**) and `measure_wav.py` agree it sits at 0 dBFS within 0.01 dB. A gate that cannot
  reproduce a known-bad number is not a gate.

---

## 2. Music — 12/12 PASS

Body: 48000 Hz / 24-bit / 2 ch, unchanged from the originals' container. Worst **−4.000 dBTP**
(`MUS_Ambient_Park`, the only cue that lands exactly on the ceiling; `MUS_Ambient_Factory` and
`STG_Win_Dawn` follow at −4.004), best **−13.279 dBTP** (`STG_Death` — a losing stinger, deliberately
left where it sat rather than lifted to the ceiling), integrated loudness −26.2…−18.0 LUFS, **zero
clipped samples** across all 12. Table: `_staging\w47_music_verify.json`, rendered text in
`_staging\w48_audio_tables.md`.

A true-peak ceiling says nothing about how loud a cue *sounds* — §2.1 is the axis this table
cannot see, and it is where the owner's listening report ("some music is still very loud") became
a measured fix.

### 2.1 The ceiling was a peak gate, not a loudness gate — and the owner heard it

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
_staging\w49_beta1dev_drive1.log:1888
  music one-shot clip='CS_INTRO_Arrival' gain_db=0.00    <- cutscene path, trim not applied
_staging\w49_beta1dev_drive1.log:2036
  music one-shot clip='STG_Win_Dawn'     gain_db=-3.00    <- play-map path, trimmed as authored
```

**Two fixes.** (a) The trim now has one home — `UGNAudioDirector::MusicStingerTrimDb = -3.0f`
(`GNAudioDirector.h:739`) — which `GNAudioPlayMap.cpp` and `GNCutsceneReceiver.cpp` both use, so
the same file cannot play at two levels depending on which caller reached it. (b) The three
cutscene cues were regraded by file gain to land at **-23.0 LUFS file / -26.0 LUFS effective**,
i.e. **5.6 dB under the dialogue median of -20.4 LUFS**, measured across all 44 delivered voice
files (`_staging\w50_voice_lufs.json`).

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

Acceptance, re-measured from disk after the change (`_staging\w50_music_loudness.py --apply`,
table `_staging\w50_music_loudness_after.json`): **12 of 12 PASS** on *effective* loudness,
true-peak ceiling still respected (**worst -4.000 dBTP**), **zero** clipped samples, and the
frame count of all three regraded files is **byte-identical to `HEAD`** — length is a contract
here (§3.1), so a gain change that moved it would have been a regression.

⛔ **The lesson is the instrument, not the number.** A true-peak ceiling is a safety property; it
cannot express "the music is too loud under the dialogue", and this gate returned 12/12 both
before and after the fix. That is the shape of a gate measuring the wrong axis — and it took a
human listening to catch it, which is why §5's render gate exists for pixels and this section now
exists for loudness.

### 2.2 The half a player owns — a music volume row, and the dead API it was hiding

§2.1 fixed **this** mix. It could not fix the next listener: a subjective "too loud" is a
**ratio**, and only the player knows where they want it. So the second half of the answer is a
control — and the product had none.

**The gap, measured, not assumed.** `UGNGameUserSettings` carried `MasterLoudnessDb` with the
whole chain behind it: `UPROPERTY(Config)` persistence, a setter that marshals itself onto the
audio thread through `FAudioDevice::SetTransientPrimaryVolume`, and an apply pass
(`GNGameUserSettings.cpp:3093`, `:3101`). **Nothing ever called it.** A repo-wide search for
`SetMasterLoudnessDb|GetMasterLoudnessDb|MasterLoudnessDb` returns 17 hits, every one of them
inside the class's own declaration or definition — zero callers in the menu, the game mode, or a
player controller. A knob with plumbing and no caller is not a feature; it is an unreachable
control that reads as one in every status table.

**Why a master knob is not the answer either.** Master scales the whole mixer, so it moves the
music/dialogue **ratio by zero** — a player who finds one cue hot against the dialogue cannot
express that with it. Hence two rows, not one:

| row | what it moves | applier |
|---|---|---|
| **Music Volume (dB)** | `EGNVoiceRole::Music` only — beds, cutscene cues, stingers | `UGNAudioDirector::PlayerRoleTrimDb` |
| **Master Volume (dB)** | the whole mixer | `FAudioDevice::SetTransientPrimaryVolume` (the existing, previously unreachable path) |

**What was added.** `UGNGameUserSettings::MusicLoudnessDb` — `UPROPERTY(Config)`, default **0.0**,
clamped **-24…+6 dB** (`GNGameUserSettings.h`, next to `MasterLoudnessDb`). 0 dB is
byte-identical to the mix as REAPER rendered it, so a player who never touches the row hears
exactly what §2 produced. The trim is applied at **one** place — `StartClipOnVoice`'s
`VolumeDb += EarModeGainAdjustmentDb(Role)` carrier (`GNAudioDirector.cpp:2052`) — so it rides the
same carrier as the ear-mode offset and the state trim and **cannot square** against
`FActiveSound::GetVolume`, which is the failure mode the two `SetVolumeMultiplier` comments in
that file exist to prevent. `RefreshPlayerMusicTrim()` (called from `Tick` before the bed pumps)
re-levels a **playing** bed when the value moves, so dragging the slider is audible on a 60 s cue
instead of waiting for the next one.

`EGNScalarKind::MusicVolume` and `EGNScalarKind::MasterVolume` were **appended** (ordinals 3 and
4) — these ordinals are written into player configs, so inserting beside the audio-related HDR
rows would have renumbered nothing visible and silently re-pointed two stored values.

**The defect that fixing this exposed, and it is the interesting one.** Every scalar row used to
be an **HDR** row, so "grey the scalars when HDR is inactive" was correct by accident. `r.AllowHDR`
is `ECVF_ReadOnly` with default 0, so **on this machine — and on any SDR machine — both new rows
would have shipped permanently grey**: visible, named, and unusable. A greyed row still renders,
so no PNG and no tree assertion would have caught it. The gate was narrowed to a predicate,
`UGNMenuSystem::IsHDROnlyScalar()`, and asserted directly
(`GrandpaNight.Audio.Volume.VolumeRowsAreNotHDROnly`).

**Evidence, in the order a reviewer should check it.**

1. **Persistence, through the product's own save path** (not a hand-written key):
   `Saved\Config\WindowsEditor\GameUserSettings.ini:87` `MusicLoudnessDb=0.000000`.
2. **The rows render, are readable, are not gated, and the page can still be left** —
   `Saved\shots\gn_settings_full.png` (committed). Music Volume reads `0 (-24 - 6)`, Master
   Volume `0 (-60 - 12)`, both in the live (white) style, while the HDR rows directly above them
   are grey and say *"(Not active on this display)"*. `Back` is the last row and is visible.
3. **The chain works in a fresh packaged process.** The Development archive's
   `Saved\Config\Windows\GameUserSettings.ini` was given `MusicLoudnessDb=-6.000000` (a key the
   cooked config did not even contain — a pre-feature config, exactly like a returning player's),
   then the game was launched, the menu clicked, and a night played:

```
_staging\w51_musictrim_dev.log:1876
  [GNLog] music trim applied trim_db=-6.00 gain=0.5012 delta_db=-6.00
_staging\w51_musictrim_dev.log:1890
  [GNLog] music one-shot clip='CS_INTRO_Arrival' gain_db=-3.00 pitch=1.00 played=1 trim_db=-6.00
_staging\w51_musictrim_dev.log:1967
  [GNLog] music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 ear=0 started=1 trim_db=-6.00
```

   The two authored trims are still the authored trims (-3 one-shot, -8 bed) and the player's
   -6 dB sits **on top** of each. `gain=0.5012` is the amplitude conversion, not the power one —
   `10^(-6/20)`.
4. **No regression:** suite **238 found / 237 Success / 1 Fail** under `-nullrhi`
   (`_staging\testrun_w51b_volume_nullrhi.log`) and **244 / 243 / 1** with RHI up
   (`_staging\testrun_w51e_volume_rhi.log`) — four new tests, the render population unchanged at
   7, and the only red is the intentional `EscapeAndLoseGatesResolveAgainstRealLevels`.

⛔ **And the render gate itself had a blind spot, found by using it.** `gn_settings.png` is a
1280×720 frame and this page is ~1150 px of content, so the capture stopped at the ninth row and
**every row appended to the end of the page was invisible to the only render anyone looks at** —
including `Back`, whose absence is the soft-lock this gate exists to catch. `RenderWidgetToPng`
now takes a canvas size (defaults unchanged, so no existing test moved) and a second capture,
`gn_settings_full.png`, photographs the whole page on a 1280×1900 canvas. The first attempt used
1600 px, the assertion `GetContentHeight() ≤ 1600` **passed**, and the PNG still cut off `Back`:
`GetContentHeight()` reports the height the page asks for in the layout it was measured in, not
the height it paints on a taller canvas. **The crop is now judged by eyes on the PNG, not by an
assertion about a number that describes a different layout.**

---

## 3. Voice — the container was wrong, and the packaged build is what caught it

This is the most important paragraph in this receipt, because the first version of the fix
**shipped silence**.

The gate rendered one format for every lane: 48 kHz / 24-bit / **stereo**. That is right for music
(the originals are stereo 24-bit) and wrong for voice. The packaged build said so in its own words
on the first run after the gate:

```
[GNLog] voice refuse id=grandpa_01 lang=ru reason=wav-unreadable
  file=E:/GNight/_ship/Beta1Dev/Windows/NightWithGrandpa/Audio/Voice/grandpa_01_ru.wav
  err=channels=2, the streaming path is mono-only (USoundWaveProcedural::NumChannels is hardcoded 1)
```
`_staging\w48_beta1dev_drive2.log:1873` → `VOICE line=EGNVoiceLineId::Grandpa01 played=0` (`:1968`)

In the same run, music loaded and played — `loaded …/Audio/Music/CS_INTRO_Arrival.wav: 2 ch,
48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit` (`:1880`) and `music one-shot
clip='CS_INTRO_Arrival' … played=1` (`:1881`) — so the loader was working and the **voice path
alone** requires mono. The originals were `48000/1/16`; the gate had overwritten them with
`48000/2/24`.

**The fix does not re-render and does not re-measure from scratch**: it takes the left channel of
the already-verified stereo render, after proving the two channels are bit-identical, and
quantises to 16-bit. That keeps the measured gains exactly, and the proof that nothing was lost is
in the conversion itself:

```
converted 44 files -> _staging\w47_gated\voice16
worst true peak: grandma_03_ru.wav -4.002 dBTP
failures: 0
frames where L!=R across all files: 0
```

**0 frames differ between L and R across all 44 files** — the downmix is amplitude-lossless, so
the −4.00 dBTP figures measured on the stereo renders carry over unchanged. Then re-measured on
the **installed** tree, not on the staging copy:

| | |
|---|---|
| Container | **48000 Hz / 16-bit / 1 ch** (matches the originals exactly) |
| Files | **44/44 PASS** |
| Worst | **−4.002 dBTP**, a 27-way tie at the ceiling (`grandma_03_ru.wav` among them) |
| Best | −4.632 dBTP |
| Clipping | 0 |
| Integrated loudness | −20.8…−14.1 LUFS (measured on the 24-bit renders; the mono files are amplitude-identical — 0 frames differ between L and R) |

Tables: `_staging\w47_voice16_verify.json` (staging), `_staging\w47_installed_voice16.json` (first
install) and **`_staging\w49_installed_voice16.json`** (installed after the frame-exact conform of
§3.1 — this is the one that ships). Converter: `_staging\w47_voice_mono.py`.

---

### 3.1 The re-render moved the sample count, and the suite caught it

The first post-gate suite run came back **234 found / 232 Success / 2 Fail**, but one of the two
reds was not one of the two recorded reds. `GrandpaNight.Cloth.SimStaysFiniteAndBounded` passed;
`GrandpaNight.Voice.SubtitleWindowWithinAudio` failed, in the one subsystem this pass had touched:

```
:3907 [GNLog] voice test window-delta worst_over=grandma_01_en.wav +0.001000 s
        worst_under=grandpa_02_en.wav 0.001000 s  tolerance=0.001000 s
:3908 Error: Test Completed. Result={Fail} Name={SubtitleWindowWithinAudio}
```
`_staging\testrun_beta1_nullrhi.log:3907-3908`

**The test is right and the audio was wrong.** It compares the manifest's declared duration — a
three-decimal field, so 0.5 ms is its honest rounding — against the real sample count, bound at
1 ms (`Source/GrandpaNight/Tests/GNSubtitleTests.cpp:747-748`, with the reasoning at `:728-746`).
The recorded 44 files sat at exactly **0.500 ms**, the signature of rounding. Measured against the
blobs in git, the renders moved **37 of 44** files by **−39…+43 samples** — and **10 of them
landed exactly on ±1.000 ms**, because the render’s own drift (up to ±0.9 ms) adds to the
manifest’s own rounding (up to ±0.5 ms). The arithmetic is exact, not approximate:

```
grandma_01_en.wav   HEAD −0.500 ms  +  render −0.500 ms  =  −1.000 ms
ignat_02_ru.wav     HEAD −0.188 ms  +  render −0.812 ms  =  −1.000 ms
grandpa_08_en.wav   HEAD +0.104 ms  +  render +0.896 ms  =  +1.000 ms
```

Full tables: `_staging\w49_render_delta_stdout.txt` (what the render did, all 44) and
`_staging\w49_duration_audit_stdout.txt` (what the conform restored):

| | worst \|file − manifest\| |
|---|---|
| `HEAD` (what the green run measured) | **0.500 ms** |
| after the gate's render | **1.000 ms on 10 files** — the bound, and a hair over it in floating point |

The assertion is `FMath::Abs(Delta) <= ToleranceSeconds` (`GNSubtitleTests.cpp:801`), so equality
would have passed: the measured delta was 1 ms plus an epsilon that the log still prints as
`+0.001000`. That is how close this pass came to shipping it.

**The cause is REAPER's render, not the mono conversion.** The 24-bit stereo render already carries
the shifted frame count and the converter copies it faithfully (`_staging\w47_gated\voice\…` and
`…\voice16\…` differ by 0 frames on every probe), and the shifted lengths land at exactly ±48
samples — ±1 ms — off the duration the manifest declares. The gate conformed each render to a
millisecond grid on a different rounding than the subtitles were authored on.

**Fix: put the length back on the contract.** Every delivered file is now trimmed or padded to
exactly `round(dur × 48000)` frames — at most 48 samples, 1 ms, shorter than any phoneme:

```
files: 44   not on target: 0
loudest sample discarded by any trim: -73.4 dBFS (grandpa_08_en.wav)
```

**−73.4 dBFS** is the loudest thing any trim removed: what was cut is silence. And the pass is
audibly free by measurement, not by argument — re-gating all 44 conformed files against the same
−4.00 dBTP ceiling moved **0 measured true peaks**:

| | before conform | after conform |
|---|---|---|
| Files passing | 44/44 | **44/44** |
| Worst true peak | `grandma_03_ru.wav` −4.002 dBTP | **`grandma_03_ru.wav` −4.002 dBTP** |
| Peaks that changed | — | **0** |
| \|file − manifest\| worst | 0.500 ms (originals) / 1.000 ms (render) | **0.000 ms** |

Scripts: `_staging\w49_voice_duration_audit.py` (the diagnosis),
`_staging\w49_voice_conform.py` (the fix), verifier `_staging\w49_installed_voice16.json`.

**Suite after the conform** (`_staging\testrun_beta1b_nullrhi.log`, 234 found):

```
LogGNLog: [GNLog] voice test window-delta worst_over= +0.000000 s  worst_under= 0.000000 s  tolerance=0.001000 s
LogAutomationController: Display: Test Completed. Result={Success} Name={SubtitleWindowWithinAudio}
```

Arithmetic for the run: **234 found / 233 Success / 1 Fail**. The single red is
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, the one this
project keeps red on purpose.

That is one **fewer** red than the recorded 234 / 232 / 2, and the missing red deserves an
explanation rather than a celebration: `GrandpaNight.Cloth.SimStaysFiniteAndBounded` is green
because a later session demoted its span assertion to a non-gating diagnostic, and the test says so
in its own output —

```
:3563 sim samples=60/60 worst_span=627.7cm still=306.3cm walk=627.7cm moved=10.3cm nonfinite=0 overbounds=21 empty=0 beyond3m worst=192 far=304.8cm
:3587 dt-sweep dt=1/120 worst_span=2776.8cm
:3588 dt-sweep dt=1/30 worst_span=32221.2cm
:3594 span diagnostic (NOT a gate, see comment): BadBounds=21/60 worst_span=627.7cm … bar=400cm
```

**The cloak defect is unchanged; the assertion moved.** 627.7 cm against a 400 cm bar, 21 of 60
samples out of bounds — while `nonfinite=0`, so what is wrong is geometry, not stability. Counting
this as "a fix" would be exactly the mistake §4.1 of `AGENTS.md` warns about.

⛔ **This is why the suite re-run was not ceremony.** Without it, Beta 1 would have shipped with a
1 ms sync drift and three documents claiming green.

---

## 4. What the packaged process proves

The Development archive is driven by `_staging\w45_beta_probe.ps1`: it wakes the window, requires
two consecutive frames to differ, hovers PLAY and **requires the row to brighten before clicking**
(so a click that lands on nothing is not scored as a pass), then requires the front end to leave,
the night to run, and Escape → Resume to round-trip.

```
## attempt 1 hover Play=90,4 (parsed 90.4; 64 slab / 90 hovered / 44 pressed)
## CLICK Play at client=(400,150) screen=(720,306) foreground=True
## FRONT_END_CLOSED_AT=0s attempt=1
## NIGHT_RUNNING (input moved the view)
## PAUSE_MENU_BACK (the widget was hidden, not destroyed)
## PAUSE_ROUNDTRIP_OK (pause page drawn, Resume dismissed it, the world took input)
night t=0s … t=360s  px_changed_vs_prev=77k…115k  mean=29.02
```
`_staging\w45_w48dev2` (frames), run log `_staging\w48_beta1dev_drive2.log`

Voice/Music re-proof with the mono container: **§4.1 below**.

### 4.1 After the voice fix

Same gate, same driver, re-run against the **rebuilt** Development archive
(`_staging\w48_beta1dev_drive3.log`, 2012 lines):

```
:1877 [GNLog] voice manifest ok pairs=22 files=44 rejected=0 path=E:/GNight/_ship/Beta1Dev/Windows/NightWithGrandpa/Audio/Voice/subtitles.json
:1878 [GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=1 chars=9
:1886 [GNLog] voice end id=grandpa_01 line=EGNVoiceLineId::Grandpa01
:1887 [GNLog] loaded E:/GNight/_ship/Beta1Dev/Windows/NightWithGrandpa/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit
:1888 [GNLog] music one-shot clip='CS_INTRO_Arrival' gain_db=0.00 pitch=1.00 played=1
```

⛔ **That `gain_db=0.00` is the pre-fix value, recorded here because it is the evidence for §2.1's
defect**: the cutscene path was the only music caller not applying the authored −3 dB trim. The
same cue in the rebuilt archive reads `gain_db=-3.00` — §4.2.

Counts across the whole run — this is the row that distinguishes Beta 1 from the archive that
shipped silence:

| Measure | Count |
|---|---|
| `voice play` | **6** |
| `voice end` | 4 |
| `voice refuse` | **0** |
| `wav-unreadable` | **0** |
| `VOICE … played=0` | **0** |
| `VOICE … played=1` | **2** |
| music one-shots `played=1` | **1** |
| music beds `started=1` | **2** |
| `voice manifest ok … rejected=0` | 1 |

The six plays are the four cutscene lines — `grandpa_01` at t=0.4 s, `ignat_02` at 3.2 s,
`ignat_03` at 5.0 s, `grandpa_02` at 7.0 s, each followed by a matching `voice end` — **plus both
chase starts**, which pull a `Grandpa01` line and log it as played:

```
:1976 [GNLog] voice play id=grandpa_01 … file=grandpa_01_ru.wav audio_s=0.8700 … audible=1
:1977 [GNLog] VOICE line=EGNVoiceLineId::Grandpa01 played=1
   (preceded by: chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.0s)
:2003 [GNLog] voice play id=grandpa_01 … file=grandpa_01_ru.wav audio_s=0.8700 … audible=1
:2004 [GNLog] VOICE line=EGNVoiceLineId::Grandpa01 played=1
   (preceded by: chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.0s)
```

So voice is proven on **both** lanes that use it — cutscene dialogue and the chase stinger — and
music on both of its lanes (one-shot sting + the two chase beds), in a packaged process reading the
archive's own loose files, at the levels measured in §2–§3. `drift_ms=+0.00` against
`manifest_s=0.870` also means the subtitle timing matches the delivered file's real duration, which
is the thing stereo→mono re-rendering would have broken.


---

### 4.2 Re-proof after the music fix — the trim is inside the packaged binary

Same Development archive, rebuilt with §2.1's code change (`RunUAT BuildCookRun`,
`EXITCODE=0`), driven by `_staging\w45_beta_driver.ps1` at `-NightSeconds 120` — short is enough
because the opening cue fires at frame 48. Log: `_staging\w50_musicfix_dev_drive1.log`
(1 982 lines).

```
:1887 [GNLog] loaded E:/GNight/_ship/Beta1Dev/Windows/NightWithGrandpa/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit
:1888 [GNLog] music one-shot clip='CS_INTRO_Arrival' gain_db=-3.00 pitch=1.00 played=1
:1965 [GNLog] music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 ear=0 started=1
```

Three things this pins down:

* **The trim now reaches the cutscene path.** `gain_db=-3.00` here against `gain_db=0.00` for the
  *same* cue in the pre-fix run (`_staging\w49_beta1dev_drive1.log:1888`). That is the code
  change, observed in a packaged process rather than inferred from the source.
* **The regraded file is the file that loads.** The path is the top-level 24-bit master —
  `Audio/Music/CS_INTRO_Arrival.wav`, `source 24-bit -> 16-bit` — not `PCM16\`, which is what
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

### 4.3 Re-cooked from HEAD, and the settings page proven in a real packaged window

The two archives below are no longer Beta 0's bytes. Both were rebuilt **twice** from the same
source today: once after the three code changes of this session (§2.1 music trim, §2.2 volume rows,
§5.1 AA alias), and **again after the floor fix of §4.4** — because the second cook has to carry the
fix, not merely the third of it that was in the tree when the first one ran.

| Artifact | Beta 0 | Beta 1 (re-cooked 2026-10-26 21:15-21:17) |
|---|---|---|
| `Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` | 180 829 184 B, sha `3A22E9CD.C1AF` | **180 833 792 B** (+4 608), sha `35245AA0176B7FDB016D8405A0BA6FE57AEDF6ACF36215F55FCF848A51FF75B5`, mtime 21:15:14 |
| `Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe` (Development) | - | **360 235 520 B**, sha `509977B3B032040FE336079E9829A762A54FC1EA1CDD03CE2C1F7C850DE69D67`, mtime 21:17:32 |
| `Windows\GrandpaNight.exe` (launcher shim) | - | 171 520 B, sha `1E653D722436CD7C54B6D84D1BE59F9C90494C48DADC31EA58067A3F4795FBFF` |
| `Windows\NightWithGrandpa\Content\Paks\pakchunk0-Windows.pak` | 12 565 945 B, sha `42A23CDA.C7057` | **identical bytes**, 12 565 945 B, sha `42A23CDA72F0456236B760D4575DE1FD00FC6247F592106717D42830728C7057` |
| `…\pakchunk0-Windows.ucas` | 719 676 480 B | **identical bytes** (sha256 compared, not just size) |
| `…\pakchunk0-Windows.utoc` | 494 414 B | **identical bytes** |
| `…\global.ucas` | 3 529 136 B | ⛔ **NOT identical: 3 529 440 B (+304)**, sha `BF31B89B3BF9A4DDA03BF497D1D3D99FC947E75B88E408DA053B595013BE5E56` |
| `…\global.utoc` | 842 B | ⛔ **NOT identical**: same size 842 B, sha `40F1E9C38550E6C0BF8D1F0FB2AE2BAA8592569FF4700B5234DD2711A2F317FB` |

⛔ **That table is the 2026-10-26 cook and is superseded.** The archive was rebuilt and re-cooked on
**2026-10-31** after four comment-only edits; the current figures, and why a comment edit forces a
re-cook at all, are in **§4.7**. The 10-26 numbers are kept because they are the record of what that
cook produced, not because they describe the archive on disk.

⛔ **The earlier version of this table said "so did `.ucas`, `.utoc` and `global.*`", and that was
wrong about the global container.** It is corrected above by hashing `_ship\Beta0` and `_ship\Beta1`
side by side in one command: the **content chunk** — pak, `.ucas`, `.utoc` — is byte-identical, which
is the claim that matters, because every audio and voice file ships inside it; but **`global.ucas`
grew 304 B and `global.utoc` changed bytes at the same length**. What is in the global container and
why the cook changed it in a C++-only change is **not determined**, so it is recorded as a
measurement, not explained. The old sentence also appears in the audit (§1 row 10) and is corrected
there too.

✅ **What proves the shipped exe carries the floor fix — two independent checks, both on the bytes
that actually ship:**

1. **Archive == project build.** `sha256(Binaries\Win64\GrandpaNight-Win64-Shipping.exe)` equals
   `sha256(_ship\Beta1\…\GrandpaNight-Win64-Shipping.exe)`, and the same equality holds for the
   Development pair. So the archive is not a stale copy of an older link.
2. **The fix's own reflected name is in the binary.** The Shipping executable contains the ASCII
   string `FloorSafeBandCm` — the property §4.4 adds — while a deliberate negative control
   (`ZZZ_NegativeControl_NotPresent`) is **absent**, so the scan is not matching everything.
   `FloorContainmentMarginCm` (pre-existing, also a `UPROPERTY`) is present too; the private,
   non-reflected `FloorSafeLocation` is absent, which is what reflection-name survival predicts.

⚠ **A hash is not a build identity across cooks, and this table is not a place to compare one.**
Two cooks of the *same* source produced the **same size and different bytes** for both executables,
so the sha above identifies exactly this pair of files at 21:15-21:17 and nothing else. Prove
"the archive is the current build" by the archive-vs-`Binaries` equality, never by remembering a
hash from an earlier cook. (The PE headers carry a zeroed link timestamp, so the difference is not a
link clock; its cause is not determined and does not need to be for shipping.)

Receipts: `_staging\w54_buildcookrun_shipping.log` `Took 46,58s to run dotnet.exe, ExitCode=0` /
`BUILD SUCCESSFUL` / `EXITCODE=0 at 2026-10-26T21:16:32`; `_staging\w54_buildcookrun_dev.log`
`EXITCODE=0`.

Then the **settings page was driven in a packaged window on both archives** by
`_staging\w53_packaged_settings.ps1`: hover-verified clicks (a row must repaint before it is
clicked), a real wheel scroll, `Back` located from the last rendered band, then Play.

| | Development (`w53_dev_*`) | Shipping (`w53_ship_*`) |
|---|---|---|
| Settings row hovered | 35 642 px repaint | 35 580 px |
| page change after the press | 604 880 px | 604 856 px |
| scroll wheel (`−5`, then `−30` notches) | 344 128 / 400 140 px | 344 127 / 400 132 px |
| `Back` | hover 36 977 px, then 835 045 px page change | 835 740 px page change |
| Play → front end closed, night ran, process alive | yes (30 s) | yes (20 s, scene motion 902 134 px) |

Development log (`_staging\w53_dev_settings.log`, 1 909 lines) shows the same sequence in text:
`:1861` `menu page=EGNMenuPage::Settings lang=1 title='?????????' rows=24`, `:1863`
`menu state=Settings paused=1 origin=MainMenu`, `:1868` `menu state=Closed paused=0 origin=Closed`,
`:1907` `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7 engine_bound=0`.

⚠ **That `title='?????????'` is not a defect in the UI, and it is also not evidence of one.** The
packaged log writer does not carry UTF-8, so the Cyrillic title is destroyed at the log boundary —
measured, not assumed: the file's own bytes contain `?????????` and no `Настройки` anywhere. The
Cyrillic is proven by the render (§5.2), never by this line.

✅ **The music row is wired end to end in a packaged process.** The Development archive's own
persisted config (`_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Config\Windows\GameUserSettings.ini:3`
`MusicLoudnessDb=-6.000000`, left there by an earlier test) is read back into the row **and** into the
audio path:

```
:1877 [GNLog] music trim applied trim_db=-6.00 gain=0.5012 delta_db=-6.00
:1888 [GNLog] music one-shot clip='CS_INTRO_Arrival' gain_db=-3.00 pitch=1.00 played=1 … trim_db=-6.00
:1881 [GNLog] voice play id=grandpa_01 … audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 … audible=1
```

So a value the player set in a previous session reached the mixer of the next launch. ⚠ **And it is
why the shipped archive must not carry a `Saved` folder**: `_ship\Beta1` has none (measured — the
only `GameUserSettings.ini` under either archive is the Dev one), so the shipping default is 0 dB,
which is what the shipping render in §5.2 shows.

### 4.4 The safety net was not safe: a rescue point with no floor under it

The 360 s packaged night on the Development archive was run for audio reasons, and it found a
movement defect on the way. At t≈200 s the driver — which only ever holds W — walks the pawn east
until the ground ends, and the guard that exists to catch exactly that made it worse:

```
:2007 character PAWN_BELOW_FLOOR trips=1  loc=(6164.1,-2260.1,-51.7) vel=(240.0,0.0,-488.3) falling=1
      floor_z=99.4 margin=150.0 below_by=1.2  restore=(6043.0,-2260.1,69.9)
:2008 character PAWN_BELOW_FLOOR trips=2  loc=(6139.2,-2260.1,-51.4) vel=(240.0,0.0,-477.8) falling=1
      floor_z=99.4 margin=150.0 below_by=0.8  restore=(6043.9,-2260.1,65.1)
:2009 character PAWN_BELOW_FLOOR trips=3  loc=(6091.0,-2260.1,-52.8) vel=(107.2,0.0,-479.5) falling=1
      floor_z=99.4 margin=150.0 below_by=2.2  restore=(6043.9,-2260.1,64.5)
```

**23 trips in 55 s, and every one of them restored the pawn to the same place** —
`restore=(6043.9,-2260.1,64.5)` against a floor at `99.4`. The rescue point was **35 cm below the
floor it was supposed to rescue onto**, so the pawn was put back into the void, fell again, and
re-tripped one to two seconds later. On screen that is the last third of the night: mean frame
luminance collapses from 31.4 → 29.3 → 18.6 → **2.7** and never recovers
(`w45_w53_ship_t249.png`, `w45_w53_devnight_t249.png`).

**The cause is one clause, and it is not a tolerance.** The rescue point was refreshed on

```cpp
if (!bFalling && Location.Z >= FloorDatumZ - FloorContainmentMarginCm)  // 150 cm
```

which asks **only about height**. A pawn that has just stepped off the edge is still `!bFalling` for
several frames (the movement component has not switched modes yet) and is still inside
`datum − 150`, so **the frames with no ground under them at all were recorded as the safe place to
return to**. Height is not evidence of a floor.

**The fix** holds the rescue point to the same standard the datum already uses — a confirmed floor
under the pawn — plus a narrow band, because a rescue point one step below the floor is a rescue
into a fall:

```cpp
if (!bFalling && bFloorUnderPawn && Location.Z >= FloorDatumZ - FloorSafeBandCm)  // 30 cm
```

`bFloorUnderPawn` is the trace the datum block already takes at the top of the same function, so this
costs no extra trace. `FloorSafeBandCm = 30.0f` is a new property with the measurement written into
its comment, and the legitimate descent is unaffected: the datum steps down **two blocks earlier in
the same tick**, so the band moves with the pawn — which is what
`NightWithGrandpa.GameplayPark.Containment.ALegitimateDescentIsNotAFall` already pins.

The new test is `NightWithGrandpa.GameplayPark.Containment.ARescuePointWithoutAFloorIsNeverUsed`. It
is written to **fail on the pre-fix code**: the pawn steps sideways off the slab at *exactly* the
safe standing height (so the old rule records it), is then dropped 5 000 cm, and the assertion is on
**where the rescue lands** — over the slab, not over the hole. An assertion that only checked "the
pawn is back on the floor" would pass either way.

That is not a hope, it was measured in both directions. Restoring the two old clauses, rebuilding and
running the single test:

```
found=1  started/completed 1 / 1  Success / Fail 0 / 1
Verbose: character PAWN_BELOW_FLOOR trips=1 loc=(3000.0,0.0,-4918.0) … restore=(3000.0,0.0,82.0)
Error: Expected 'the rescue landed on the slab (x=3000.0 of an off-slab x=3000.0) …' to be true.
```

— the rescue landed at **x=3000**, which is the off-slab position, i.e. over nothing. With the fix
back in, the same test is `Success / Fail 1 / 0` and the guard's own line reads
`restore=(0.0,0.0,82.0)`. Receipts: `_staging\onetest_revertold_nullrhi.log.copy`,
`_staging\onetest_fixed_nullrhi.log.copy`, driven by `_staging\w53_one_test.ps1` (a narrowed run, so
it is quoted as **one test's verdict, never as a suite count**).

Full suite after the fix, `_staging\testrun_floorband2_nullrhi.log`: **241 found / 240 Success /
1 Fail**, found=241 verdict=241 missing=0, and the one red is the intentional
`EscapeAndLoseGatesResolveAgainstRealLevels`.

⛔ **Correction to my own first read of the fix, measured.** The pre-fix luminance sequence above is
right, and I briefly thought it was not: my first instrument sampled the **whole window**, title bar
included, and read `39.5 / 37.7 / 27.5 / 12.9 / 13.1 / 13.0` — flat, no collapse. Cropping to the
**client area** (start 31 px down, the title bar height) reproduces the recorded numbers exactly:
`31.19 / 29.09 / 19.03 / 2.65`. The bar is a bright 25 px stripe that holds the mean up by ~10; the
scene under it is black. So the number in this section stands, my re-reading was the faulty
instrument, and the crop is now part of how this measurement is described.

**And the fix, executed in a packaged process rather than asserted from source.** The same 360 s
Development night, same driver, same held-W cadence, re-cooked archive
(`_ship\Beta1Dev`, run `_staging\w54_devnight.log`, 2 043 lines, `alive=True elapsed_s=369`,
`scene motion 347 078 px`, `night survived … elapsed_s=360.001 event=OnNightSurvived` at `:2040`):

| | pre-fix (`w53_devnight.log`) | post-fix (`w54_devnight.log`) |
|---|---|---|
| trips | 23, `:2007`–`:2048` | 15, `:2001`–`:2034` |
| `restore.z − floor_z` | **−34.9 cm** (64.5 / 65.1 / 69.9 vs `floor_z=99.4`) | **0.0 cm** (99.5 vs `floor_z=99.5`, every trip) |
| re-fell inside the same second | 10 of 22 gaps | 3 of 14 gaps |
| client-area mean luma at t=249 / t=369 | 2.65 / 2.75 | **3.44 / 3.79** |

So the arithmetic of the rescue changed exactly as designed: **every rescue now lands on the floor**,
where before every one landed 35 cm under it, and the frame-rate re-fall cadence drops by half.

⛔ **But the player-visible symptom did not change, and this section must not imply that it did.**
Client-area luminance at the same timestamps is 3.44 / 3.79 against 2.65 / 2.75 — still black by any
measure, including the eye (`w45_w54_devnight_t369.png` is a black frame with a title bar, exactly
like `w45_w53_devnight_final.png`). The pawn is now put back **on** the floor at `x≈6010`, and the
camera at that spot looks east at a world that ends at `x≈6100`: the ground is under the player and
nothing is in front of him. **The black screen was never caused by the containment loop** — the loop
was one entry in the log, and the darkness is the park's open eastern edge. What the fix bought is
that a player who walks off is returned to solid ground instead of being dropped into the void at
frame rate.

⚠ **And the trips still happen, for an honest reason: the driver holds W.** All 15 fall inside three
input bursts (`16:29:11-12`, `16:30:13-17`, `16:31:08-12`) separated by 61 s and 51 s with **zero**
trips in between — the guard does not loop on its own, the instruction walks back over the edge. A
real player who stops walking stays put. The edge is still unfenced, and the honest fix is geometry
or a rim blocker; it is recorded as open, not claimed closed.

### 4.5 The instrument that reported "no game window" while the window was on screen

The first attempt at the 360 s Development night ended in `ABORT: no game window` and left the game
running in its front end for four minutes. It was not the game. `Process.MainWindowHandle` returned
`[IntPtr]::Zero` for the whole 120 s of the driver's wait while the process owned a **visible**
top-level window — measured by enumerating the window manager directly, not by trusting the .NET
property:

```
visible=True  rect=(312,125)-(1608,884)  title='NightWithGrandpa (64-bit Development PCD3D_SM6)'
```

`_staging\w45_beta_driver.ps1` now falls back to `EnumWindows` and picks the largest visible window
whose title contains `NightWithGrandpa` **and** whose owner process is a `GrandpaNight`, so a splash
or a tooltip cannot win; `MainWindowHandle` stays only as the fast path. `_staging\w53_packaged_settings.ps1`
carried the same probe and got the same fallback, in the same shape, because the defect was in the
probe and not in either script's purpose. Re-run on the same archive:
`window=13895328 waited=3s title='NightWithGrandpa (64-bit Development PCD3D_SM6)'`, menu
screenshot, hover-verified Play (`hover repaint=35642 px`), `the rows are gone -- the menu closed`,
`night started: True`.

⛔ **Same species as the click bugs documented above the P/Invokes in that file** — an instrument
fault that reads exactly like a product defect, and the only thing that distinguished them was
proving the probe before believing its verdict.

### 4.6 The night used to end with no screen at all — and the exit was a `NightAlreadyOver` refusal

**The defect, in the product's own terms.** Both outcomes converge on one function —
`AGrandpaNightGameMode::FinishNight(bool)` — from `ResolveWin` (`GrandpaNightGameMode.cpp:1781`)
and `ResolveLose` (`:1807`). Before this section's work, `FinishNight` did nothing a player could
see: a win ended on a dawn with no words, and a death ended on a black frame, because
`OnNightSurvived` / `OnNightFailed` are `BlueprintImplementableEvent`s with **no C++ implementer
and no Widget Blueprint behind them**. And the frame was not merely silent, it was **sealed**:

* `UGNMenuSystem::GetPauseBlocker()` answers `EGNMenuBlocker::NightAlreadyOver` as soon as
  `GameMode->IsNightOver()` (`GNMenuSystem.cpp:1384-1390`), and `OpenPauseMenu` refuses on that
  answer (`:762-763`, `night-already-over`). So **Escape did nothing** after a finished night.
* `GetAbandonBlocker(...)` answers the same (`:1157-1161`) — so the pause menu's own
  **ABANDON NIGHT** could not rescue it either, even if a pause had been reachable.

Net effect: the night's last frame had **no reachable row anywhere**. The only exit was Alt+F4.
That is a soft-lock with no button on it, and it is the reason this is a P0 gap rather than polish.

**The fix, and why it had to sit at `FinishNight`.** `FinishNight` is the single place where both
outcomes are already a recorded fact (`bNightOver` is latched by both resolvers before the call),
so it is the first frame on which a result screen can honestly state the result. It now calls
`Menu->OpenNightResult(bSurvived ? EGNMenuResult::Survived : EGNMenuResult::Caught)`
(`GrandpaNightGameMode.cpp:2423-2426`), **before** the two Blueprint hooks — the same
C++-first-Blueprint-second ordering `CommitDeath` already relies on, so a Blueprint that reacts to
the night ending reacts to a screen that exists.

**Two deliberate refusals to follow the existing rules, each for a stated reason:**

1. `OpenNightResult` **does not consult `GetPauseBlocker`** (`GNMenuSystem.cpp:808-818`). The
   blocker's own comment names "a win or a death screen" as the thing that owns that frame; this is
   that screen arriving. Refusing it on the answer that was written for it is the soft-lock.
2. `SetScreen` **exempts `NightResult` from the pause request** (`:961-962`). A paused world still
   draws Slate on top, so a paused result page is not invisible — it is a result page over a frame
   frozen mid-transition, which freezes the death fade and the dawn beat, i.e. exactly the two
   things that must keep running on this screen. `paused=0` is therefore the design, and it is
   visible in the log line below.

**What the page is.** One page, two rows: `ReturnToMenu` (Primary) and `Quit` (Destructive). RU
**«Ночь пережита» / «Вы дожили до шести утра.»** and **«Вас поймали» / «Дед догнал вас.»**; EN
**"You Survived" / "Caught"** as **explicit `NSLOCTEXT`**, not the `EGNMenuResult` `DisplayName` —
the first draft rendered "Night Result" for both outcomes, which a test now pins.

**The evidence, and the three instruments that had to be repaired before any of it counted.**

| Claim | Evidence |
|---|---|
| The page appears at the end of a real night, in a packaged process | `_staging\w60_p4_out.txt` — the run against the **final re-cooked 2026-10-31 archive** (§4.7), not an earlier build: `outcome: … night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.006 event=OnNightSurvived`, `state: … menu state=NightResult paused=0 origin=Closed` |
| It is drawn, and the player can read it | `Research\evidence\gn_menu_result_packaged_win.png` (the packaged frame the click test then acted on): «Ночь пережита / Вы дожили до шести утра. / В главное меню / Выход» over a **live, dimmed** park |
| **The player can leave it** | `menu leave action=ReturnToMenu level=L_ParkNight`, then `menu widget visible=1 screen=MainMenu` / `menu state=MainMenu paused=1 origin=MainMenu` — the game is back at the front end with the process still alive (`Research\evidence\gn_menu_result_packaged_after_leave.png`) |
| The row is really interactive, not just painted | Hover map on the live page: rows repaint **36 704 px** under the cursor against a **62 px** live-world noise floor, i.e. 592× the floor. This row is also the proof that §4.8's `FInputModeUIOnly` change **did not cost mouse input on this screen** — the same probe that measured it then clicked the row and the game travelled |
| The caught branch states its outcome | `Research\evidence\gn_menu_result_caught.png`; `NightWithGrandpa.Menu.Widget.NightResultPageStatesTheOutcome` asserts both RU/EN copies, the bands, the two rows and that the labels differ from `AbandonNight` |

**The three instrument failures, because each one produced a confident wrong answer first.**

1. ⛔ **`w57_result4` reported "the page is drawn but not clickable" and the page was innocent.**
   Its own first line reads `foreground=False client origin=(320,156)`
   (`_staging\w57_result4.log:6`). An unfocused window receives no `WM_MOUSEMOVE`, so it cannot
   highlight a row, and a cursor parked over another application's window is a cursor the OS is
   entitled to move back — which is what "cursor would not stay on the row" actually measured.
   The control that settles it (`_staging\w58_click_diag_out.txt`, same executable, **after**
   gameplay had started, `foreground=True`): the **pause** page's rows repaint **35 582 px**, the
   same magnitude as the main menu's Play row, and DOWN/ENTER move focus and resume the world
   (38 473 / 553 048 px). The widget, `SetScreen`, `ApplyInputMode` and the mouse instrument all
   work once focus is real. `w60` therefore treats focus as a **precondition** and aborts rather
   than reporting a click it cannot trust.
2. ⛔ **`w59` reported "the result screen never appeared within 400 s" for a night whose log said,
   in four consecutive lines, that it had.** `[System.IO.File]::ReadAllLines` cannot open the live
   log at all — UE holds it exclusively — and the probe's `catch` turned twelve throws into an
   empty array, which makes "the needle is absent" and "I could not look" the same answer.
   Re-measured directly: every attempt throws *"The process cannot access the file … because it is
   being used by another process."* The reader now opens with `FileShare::ReadWrite` (proven
   against a live process: `lines=1878` read while the game ran) and **throws** on total failure.
3. **A capture offset that reads as a geometry contradiction.** `PrintWindow` renders the whole
   window into a client-sized bitmap, so the title bar sits at the top and **screenshot y = client
   y + 29**. The hover map's hits (client y 130-146 and 162-178) and the rendered bars
   (screenshot y 148-182 and 184-214) are the same two rows, not two different layouts. Recorded
   because the next reader will otherwise re-derive the contradiction.

**Not proven, and stated rather than implied:** the caught branch has **no packaged run**, because
no deterministic packaged loss exists to drive — the loss path is the jumpscare handoff
(`CommitDeath` → `ResolveLose`) or the dawn gate (`ResolveWin` → `ResolveLose`, `:1764-1769`), and
neither can be triggered on demand from outside the process. It is proven by the headless render,
the contract test and the single call site, which is weaker than the win's packaged proof and is
labelled as such.

### 4.7 Re-built and re-cooked **twice** on 2026-10-31, and why each pass forced it

**Pass 1 — four stale `file:line` citations.** §4.6's source carried four pointers that no longer
resolved: three (`GNMenuSystem.h:136`, `:557`, `GNMenuSystem.cpp:817`) named a `GetPauseBlocker`
range that had moved, and a fourth (`GNMenuSystem.cpp:1388`) named
`AGrandpaNightGameMode.h:331-333`. Re-read this session: **`GetPauseBlocker` begins at
`GNMenuSystem.cpp:1388`** and **`RealSecondsPerGameHour` is declared at
`AGrandpaNightGameMode.h:331`**, so the first three pointed at the wrong function and the fourth at a
line of a still-correct file. All four were re-pointed to the comments that hold those symbols
today. **The edit was comment-only, and it still invalidated both archives**, which is the part
worth recording.

**Pass 2 — §4.8's review findings, which are not comment-only.** The input-mode fix, the total
re-open guard and a new test all change compiled code, so pass 1's archives were already stale
before they were measured. Two further comment corrections landed while pass 2 was building (the
`DisableInput` citation, and the header's claim that the test's control is the pause menu), and the
pass was restarted from scratch rather than shipping archives one comment away from the tree they
claim to carry — the same rule that justifies pass 1 at all.

| Step (final pass) | Result | Receipt |
|---|---|---|
| Editor module rebuild | `Result: Succeeded`, `Total execution time: 14.34 seconds` | `_staging\w63_build_editor.log` |
| Development target rebuild | `Result: Succeeded`, 31.09 s | `_staging\w63_build_game.log` |
| Shipping target rebuild | `Result: Succeeded`, 49.72 s | `_staging\w63_build_ship.log` |
| Development cook+stage+pak+archive | `BUILD SUCCESSFUL`, `AutomationTool exiting with ExitCode=0 (Success)`, 46.30 s editor | `_staging\w63_cook_dev.log`, `DEV_EXIT=0` |
| Shipping cook+stage+pak+archive | `BUILD SUCCESSFUL`, `AutomationTool exiting with ExitCode=0 (Success)`, 49.94 s editor | `_staging\w63_cook_ship.log`, `SHIP_EXIT=0` |

The whole chain is one command, `_staging\w64_final_build_cook.ps1` → `_staging\w64_final.log`
`FINAL PASS OK`: kill → three builds → both cooks, stopping at the first failure, because building
Shipping on a broken Development module produces a second confusing log for one defect.

⛔ **Two different non-reproducibility facts, and only one of them is mundane.** Pass 1 → pass 2
changed size and hash (`Development 360 254 464 B / 4C3D1672…3AFF` → `360 257 536 B / 5ADC6456…B54EE`;
`Shipping 180 838 400 B / 09883B2D…F59F` → `180 838 912 B / 85C6A5BC…4DE3`), which is expected —
pass 2 changed compiled code. The one that is *not* expected: **pass 1 alone moved the Development
executable from `7B321F0F…8BFF3` to `4C3D1672…3AFF` at an identical size, from a comment-only edit**,
and the editor module went 44.85 s → 14.34 s between the same two passes. This is the
non-reproducibility §4.3 already records, and it means **a rebuild silently breaks the
archive-vs-`Binaries` equality that proves an archive is current.** There is no way to tell from a
hash that a cook is still valid; the equality has to be re-established by re-cooking.

| Artifact (final pass, 2026-10-31) | Size | sha256 (first 16) | vs Beta 0 |
|---|---|---|---|
| `…\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` | 180 838 912 B | `85C6A5BCCA4DE376` | +9 728 B |
| `…\Binaries\Win64\GrandpaNight.exe` (Development) | 360 257 536 B | `5ADC64568B54EEF1` | — |
| `…\Content\Paks\pakchunk0-Windows.pak` | 12 565 945 B | `42A23CDA72F04562` | **byte-identical** |
| `…\Content\Paks\pakchunk0-Windows.ucas` | 719 676 480 B | `7C919E14978D1C16` | **byte-identical** |
| `…\Content\Paks\pakchunk0-Windows.utoc` | 494 414 B | `FF69BBB1F0E1DC50` | **byte-identical** |
| `…\Content\Paks\global.ucas` | 3 529 824 B | `6F4E80347864B42B` | +688 B |
| `…\Content\Paks\global.utoc` | 842 B | `4FA339E1511D8524` | same size, different bytes |
| `Windows\GrandpaNight.exe` (launcher shim) | 171 520 B | `1E653D722436CD7C` | byte-identical |

Both archive copies are **byte-identical to `Binaries\Win64`** (Shipping `85C6A5BC…` at
`13:36:45` on both sides, Development `5ADC6456…` at `13:35:54` on both) — that equality,
re-established after the cook, is the proof that the archives carry this build; the hashes above
only identify which cook produced them. ✅ **The content chunk is still Beta 0's, and that is the
expected result, not a skipped cook:** the end-of-night screen is C++ plus a widget built in code,
so it adds no `.uasset` and cannot move a pak hash.

⛔ **The global container moved +304 B on the 10-26 cook and +688 B on the first 10-31 cook, and
then came back BYTE-IDENTICAL across the last three cooks while both executables changed twice.**
Both halves matter, and neither licenses a shortcut: a +688 B growth from C++-only source is
already proof that this container does not track content alone, and the three-way stability is a
measurement, not a property. **Hash both archives in the same command, every time.**

**Re-verified on the FINAL binaries, not inherited.** All seven result-page strings (`Ночь
пережита`, `Вас поймали`, `В главное меню`, `Вы дожили до шести утра`, `You Survived`, `Caught`,
`Дед догнал вас`) are present as **UTF-16** in both the final Shipping executable (`85C6A5BC…`)
and the final Development executable (`5ADC6456…`), read by a chunked byte scan with a 512-byte
overlap. String presence proves the copy shipped; it does not prove the screen renders, which is
why §5.3 and the packaged run exist.

⛔ **And the scan produced a confident wrong answer first, which is worth keeping.** A one-pass
`Select-String -Encoding Unicode` reported `Return to Menu` **ABSENT** from Shipping and present in
Development, and the obvious reading — "the enum `DisplayName` metadata is editor-only, so the
English row label degrades in a cooked build" — is *mechanically plausible* and was **not what that
measurement showed**. The control settles it: three strings that exist **only** in automation-test
code (`the return row says Return to Menu in English`, `NightResultOwnsTheInputMode`, `the result
page takes input away from the live world`) are present in the Development executable and **absent**
from the Shipping one, because Shipping compiles automation tests out. The missing literal was test
code, not product code. And it could not have settled the question either way: enum entry names live
in the **narrow** `FName` table and are never stored as UTF-16, so no UTF-16 scan can see
`ReturnToMenu` at all. The `DisplayName` question stays a **mechanism-proven hypothesis with no
measurement behind it** and is recorded as such in `beta1_gap_audit_2026-10-26.md` §4 item 9.

---

### 4.8 A review pass after the screen was already proven, and what it found

The page was green in both populations and exitable in a packaged process **before** this section
existed, and it still shipped a player-facing defect. That is the argument for the pass, not an
aside about it: a packaged proof answers "can the player leave", and it cannot answer "what else
still reaches the player while the page is up".

| # | What the review found | Verdict and fix |
|---|---|---|
| 1 | ⛔ **The page shared input with a LIVE world.** `ApplyInputMode` seats `FInputModeGameAndUI` and justifies it with "the world is paused, so game input cannot reach anything" — true for every other screen here and **false for this one**, which deliberately does not pause, and on a **win** nothing calls `DisableInput` either (one call site in the whole character, `GNCharacter.cpp:2078` inside `TriggerDeath` at `:2041`, which is the death path only). The mouse turned the camera and WASD walked the park behind the words | **Real, fixed.** A named predicate `WantsUiOnlyInput()` seats `FInputModeUIOnly` for this one screen. Named rather than inlined so the rule is testable without a `PlayerController`, which is the only way it gets a test at all |
| 2 | A second `OpenNightResult` with a **different** result stored the new outcome and left the old sentence: `SetScreen` returns at its `if (!bChanged)` arm before it tells the widget which page to show | **Real, fixed.** The guard is now total: the first result wins and a conflicting call is refused and logged, because the night ends once (`bNightOver` latches in both resolvers) |
| 3 | The header claimed "a call after the player already left for the front end does nothing". No such latch existed | **Doc was wrong; corrected.** It now states the real behaviour and why a latch is unnecessary (`FinishNight` is the only caller and runs once) |
| 4 | The malformed-call refusal was logged against `EGNMenuAction::Resume`, in a function that is not Resume | **Real, fixed** → `EGNMenuAction::None`: no action was refused, the call was malformed |
| 5 | A test comment cited `GNMenuWidgetTests.cpp(2091)` as the line where an assertion failed — and that line is now an `AddInfo` call, i.e. the citation had **already** drifted | **Real, fixed.** Cited by assertion text instead, and the drift recorded in the comment |
| 6 | `SetScreen`'s comment says the death fade "must keep running", but on a death the page is up on the fade's **first** frame (`CommitDeath` starts the fade and calls `ResolveLose` in one frame) and its own panel covers the middle of the frame | **Intended presentation, now stated.** The fade runs behind the page; the comment said otherwise by omission |

**Three suggestions were declined, and the reasons are recorded so the next reader does not
re-litigate them:** extracting the outcome→sentence switch into a `GNMenuTextForResult` free
function, tightening `GNMenuTextForPage(Page, Language, Result)` so three of its four pages do not
carry an unused parameter, and a `ScreenPausesWorld()` predicate for the `RequestPause` exception.
None is a defect, all three are readability, and each would widen a 700-line diff on a green
feature — the payoff is real but it is not this pass's.

**Both new tests were checked against the question that matters — would each fail on the
pre-change code? — and both would.** `NightResultPageStatesTheOutcome` fails on the copy (the
pre-change English came from the enum `DisplayName` and rendered "Night Result" for both outcomes),
and `NightResultPageRenders` fails on the copy, the eyebrow and the row count. The review also
named the weaker half of the first: `TestNotEqual(ReturnLabelEn, AbandonLabelEn)` **alone** would
pass on unimplemented copy, since the `default:` arm returns "No" — non-empty, and different from
"Abandon Night". **That was fixed rather than just noted:** the English label is now pinned to
`Return to Menu` by a literal, so both languages gate the new action, and the test says in its own
comment why the literal is the point. ⛔ **And the fix is also why §4.7's string scan had to be
re-read**: the new literal is a *test* string, which is compiled into Development and stripped from
Shipping — the exact instrument trap recorded there.

---

## 5. Render gate (native vision, not a VLM)

`Research\evidence\beta1_front_end.png` — title **«Ночь с Дедом»**, subtitle "Night with Grandpa",
three rows **Играть / Настройки / Выход**, the park and its foliage shadows drawn behind. The three
questions, answered from the image:

* **Does it render?** Yes — typography, Cyrillic glyphs, panel and backdrop all present.
* **Can the player leave?** Yes, and this was measured, not assumed: `PAUSE_ROUNDTRIP_OK` above.
* **Can the player read it?** Yes — high contrast, no clipping at the viewport edge.

`Research\evidence\beta1_night_park.png` — a night frame: textured ground, a stone pillar with
surface detail and a real cast shadow, no missing geometry, no black-on-black. Mean frame
luminance 29.02/255, which is a deliberately dark night scene rather than a failed render
(single-frame brightness readings are not a defect signal in this project — see
`Research\CAPTURE_EXPOSURE_ARTIFACT.md`).

⚠ The frames are of a **static view**: the driver holds W briefly, so both night captures look at
the same pillar. This gate certifies "the packaged build draws a coherent scene and the front end
is legible and exitable". It does not certify park art quality.

### 5.1 The gate's second catch — a row that named a mode as `not set`

The whole-page settings render (§2.2) was captured for the volume rows, and reading it turned up a
row nobody was looking for: **`Anti-Aliasing / Upscaling … not set`**, on a machine whose config
says `AAMode=DLSSUltraPerf` (`Saved\Config\WindowsEditor\GameUserSettings.ini:42`). Every assertion
in `GNMenuWidgetTests.cpp` was green at the time — `GNMenuTextForOption` has its own test that
`INDEX_NONE` renders as "not set" and must not guess (`:1411-1416`), and that test was *right*.
The defect was one level up: nothing could turn a stored DLSS **alias** into the row that
represents it, so the menu asked for the raw ordinal, matched nothing, and told the player the
setting was unset.

The collapse is deliberate — `GetSelectableAAModes()` offers **one row per delivered behaviour**,
because all six DLSS ordinals write the same cvar pair — so the fix was not to un-collapse the
list. It was to give the class the operation it was missing:
`UGNGameUserSettings::GetRepresentativeAAMode()`, which the AA arm falls back to **only** when the
raw ordinal matched nothing. A garbage ordinal still renders `not set`, because a hand-edited
config must not be papered over with a mode nobody selected.

| | |
|---|---|
| before | `62d1ca0`'s `Saved\shots\gn_settings_full.png` — `Anti-Aliasing / Upscaling … not set` |
| after | same file, re-rendered — `Anti-Aliasing / Upscaling … DLSS Super Resolution` |
| logged | `_staging\testrun_w52_aa_alias_rhi.log.copy` `config holds DLSSUltraPerf (6), row shows 'DLSS Super Resolution'` |
| tests | +2 (`AAModeAliasesResolveToTheirDeliveredRow`, `AARowNamesAStoredDLSSAlias`); suite **246 found / 245 Success / 1 Fail**, the red being the intentional `EscapeAndLoseGatesResolveAgainstRealLevels` |

⛔ **Three other values in the same column look wrong and are not**: `NVIDIA Reflex: Off` matches
`ReflexMode=Off`; `Nanite: 1` is `bNaniteEnabled=True` rendered as a raw bool; `Resolution Scale: 0`
follows `bUseDynamicResolution=False` / `DynamicResolutionFrameTarget=0`, and
`GetResolutionScaleInformationEx` derives the scale from `GetScreenResolution()`, which a headless
renderer does not have — so 0 can be the fixture. **Measured now in a real windowed packaged
process on both archives** (`_staging\w53_dev_settings_top.png`, `_staging\w53_ship_settings_top.png`,
1280×720 window, live swapchain): the row **still reads `0`**. So it is not a headless artifact, it
is what this build returns; it stays a readability note rather than a lie, and it is fixed by giving
the row a human-readable fallback, not by changing the setting.

### 5.2 The settings page, in both packaged archives

`_staging\w53_dev_settings_top.png` / `_staging\w53_dev_settings_bottom.png` (Development
`097e2f7` archive) and `_staging\w53_ship_settings_top.png` / `_staging\w53_ship_settings_bottom.png`
(**Shipping**). Same three questions, answered from the images:

* **Does it render?** Yes — a real Slate page over the live park backdrop: title **«Настройки»**,
  a two-column row list with right-aligned values, and a **visible scrollbar** on the right edge.
* **Can the player leave it?** Yes, on both archives, and measured rather than assumed: `Back` was
  located from the last rendered band, hover-confirmed, and pressing it changed 835 045 px
  (Development) / 835 740 px (Shipping) of the page.
* **Can the player read it?** Yes — every row legible, and the disabled rows say *why* they are
  disabled instead of going blank: `FrameGeneration (Не поддерживается этим компьютером)`,
  `Вывод HDR (Не работает на этом дисплее)`, `Трассировка путей (NotInThisBuild)`.

The two rows this session added are on the page in the **shipped** build, with their bounds spelled
out: `Громкость музыки (дБ) 0 (−24 – 6)` and `Общая громкость (дБ) 0 (−60 – 12)`, directly above
`Калибровка нитс` and `Назад`. The Development render shows `−6` where Shipping shows `0`, which is
exactly the persisted-config difference §4.3 describes — the same code, two different saved states.

This closes the audit's **P2-5 (scrollbar visually unverified)** and the packaged half of **P1-7**:
the page had only ever been rendered through `FWidgetRenderer`, where the scrollbar was byte-identical
whether visible or not. A live Slate window is the instrument that could see it, and it sees it.

### 5.3 The end-of-night page, through the same three questions

`Research\evidence\gn_menu_result_packaged_win.png` (packaged Development, the frame the click
test then acted on, and **the final re-cooked 2026-10-31 archive**, §4.7)
and the two headless renders `Research\evidence\gn_menu_result_survived.png` /
`gn_menu_result_caught.png`:

* **Does it render?** Yes — title, sentence, two rows, and the park still drawn behind it, dimmed.
  Both headless renders are 1280×720 and **100 % opaque** (230 400 of 230 400 sampled pixels at a
  2 px stride), with 2 273 / 2 077 near-white text pixels respectively. It fits 720p: the whole
  page is 207 px tall.
* **Can the player leave it?** Yes, and this is the answer the field assertion could never give:
  the primary row was hover-confirmed (**36 704 px** of repaint against a **62 px** live-world
  noise floor) and clicked, and the game logged `menu leave action=ReturnToMenu level=L_ParkNight`
  and came back to the front end with the process alive. §4.6.
* **Can the player read it?** Yes — «Ночь пережита», «Вы дожили до шести утра.», «В главное меню»,
  «Выход», all legible, no clipping at the viewport edge, and the accent bar marks the primary row
  so the destructive one is not the default.

This is the section's own thesis in one screen: the widget-tree assertions were green while the
screen did not exist at all, and the three questions are what turned "it renders" into "a player
can get out of it".

---

## 6. Known issues carried by Beta 1

1. **Shipping writes no log.** `-abslog=` produces no file from the Shipping executable, so the
   packaged proof has to come from the Development archive. ⚠ **Corrected 2026-10-26: the two
   archives no longer share an executable.** Only the **pak** is still bit-for-bit Beta 0's
   (`42A23CDA…C7057`, content untouched); the Shipping exe is **+9 728 B** over Beta 0's
   180 829 184 B at the final 10-31 pass — §4.7's artifact table is the authority, and that number
   moves with every code fix, so do not quote it from here. It keeps its old property of stripping
   log literals — re-verified this session by
   scanning the Shipping binary as ASCII *and* UTF-16 for `music trim applied` and `music bed clip=`:
   neither is present, while the reflection names `MusicLoudnessDb` and `GetRepresentativeAAMode`
   are. The honest statement is therefore "**behaviour proven in Development; Shipping judged by
   pixels and by input**" (§4.3, §5.2), not "proven in Shipping".
2. **The Development build opens a TCP control listener on port 1985** (`LogTrace: Display: Control
   listening on port 1985`, engine `Runtime\TraceLog\Private\Trace\Control.cpp:135`), which makes
   Windows Firewall prompt on first launch. While that prompt is up it owns the foreground and
   every automated click lands on it instead of the game — this is what broke the click gate for
   several hours, and it is why `-notrace` does not help (measured: the listener survives it).
   **Whether the Shipping executable opens the same listener is UNVERIFIED.**
3. **No camera-cut content** in the three cutscenes: their Sequencer assets carry an event track
   only, and the script tables carry `PlayVoiceLine` + `PlaySting`. The framing has to be authored
   in the editor; it cannot be done from C++.
4. **The cloak still renders wrong near the lens** (100× bone scale in the bind chain). Unfixed
   here, and now measured by the suite rather than described: `worst_span=627.7cm` against a
   `bar=400cm`, `BadBounds=21/60`, `nonfinite=0`. The test reads green only because its span check
   was demoted to a diagnostic — do not cite it as a fix. `_staging\w30_CLOTH_NARROW.md`.
5. ~~**The calibration screen is unreachable**~~ — **refuted 2026-10-26, by me, after this
   receipt's first draft.** The Settings page *does* carry the row (`GNMenuWidget.cpp:2258`,
   `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)`, inside the `if (Menu)` guard
   and before `Back`), `GNMenuSystem.cpp:867-870` dispatches it to `OpenNitsCalibration()`, the
   widget class is set (`GrandpaNightGameMode.cpp:736`; a packaged run logs
   `menu calibration class set valid=1`), and `GNMenuWidgetTests.cpp:836` pins the row count at
   `NonModelRows = 2`. My "no settings row dispatches it" claim came from grepping `\.Action =`,
   which **cannot** match an `AddRow(Action, Band)` call — `AGENTS.md` §3 trap 6. **What is still
   true:** `r.AllowHDR` is `ECVF_ReadOnly` default 0, so the screen's HDR branch has no runtime
   coverage on this machine.
6. **Audio has been measured, not listened to.** Every number here is an instrument reading. No
   human has played Beta 1 with speakers on, and "nothing clips" is a claim about dBTP, not a
   claim about how it sounds.
7. **The park's ground still ends near x≈6100 on the y≈−2260 line, and the edge is open geometry.**
   The guard now returns the player to solid ground instead of dropping him into a 23-trip fall
   loop (§4.4), so this stopped being a black-screen soft-lock — but a player who walks east for
   two minutes will still be bounced rather than stopped, and the honest fix is level geometry (or
   a rim blocker), not C++. Measured from `_staging\w53_devnight.log:2007`-`:2048`.
8. ~~**Death is a fade to black with no death screen.**~~ **FIXED 2026-10-31, and the row it replaces
   also carried a false claim about recoverability.** `PlayDeathFadeToBlack()` still runs, but
   `FinishNight(false)` now opens the end-of-night page — «Вас поймали / Дед догнал вас.» with
   **В главное меню** and **Выход** (§4.6). ⛔ **"It is recoverable — Escape opens the pause menu
   and `AbandonNight` returns to the front end" was WRONG**, and it was the reason this read as a
   cosmetic gap: `GetPauseBlocker()` answers `NightAlreadyOver` the moment `IsNightOver()`
   (`GNMenuSystem.cpp:1384-1390`) and `OpenPauseMenu` refuses on it (`:762-763`), while
   `GetAbandonBlocker` answers the same (`:1157-1161`). Both exits were closed, so the honest
   classification was **soft-lock**, not "a player is told nothing". ⚠ What remains open is the
   packaged proof of the **caught** branch specifically — the win branch is proven in a packaged
   process, the caught branch by render + test + call site only (§4.6).

---

## 7. Not done, and why

* ~~**No C++ changes.** The tree's code is Beta 0's, which keeps the executable byte-identical and
  makes the audio delta the only variable.~~ **Superseded 2026-10-26 by three deliberate code fixes,
  each committed separately and each with a test or a render behind it:** the music trim's single
  source of truth (`65ae158`), the player-owned music/master volume rows (`62d1ca0`), and the AA
  row's alias fallback (`097e2f7`). That "byte-identical executable" was a deliberate Beta 0
  constraint — it kept the audio measurement clean — and it is now spent: Beta 1's executable is a
  different binary on purpose, and every delta it carries is named in §2.1, §2.2 and §5.1. The open
  code-adjacent items (camera-cut content, the HDR branch's missing runtime coverage) are still
  documented with their exact fix sites instead of being attempted blind.
* **No third-party normalisation or loudnorm pass.** Gain staging only, so no cue's internal
  dynamics were rewritten. Pro‑L 2 stayed at a 0 dBFS safety threshold and never engaged as a
  compressor.
