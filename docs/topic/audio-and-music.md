# Audio and music

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> **Truth pass 2026-12-09** (lane docs-topic-audio, HEAD `820b5bf`): the engine is **UE 5.9**
> (`NightWithGrandpa.uproject:3`, migrated in `ce1fa9e`, CL 60738873), **not 5.8.3**. Every claim
> re-read in this pass is marked **✅ 2026-12-09** with the pointer that was re-read. Sections that
> are the 2026-09/10 generation record keep their own receipts and are **not re-measured by this
> pass** — they are marked as such. Old 5.8 pointers survive only where they are labelled history.
> ⚠ **The audio sources were being edited by other lanes while this pass read them** (mtimes
> 2026-12-09 23:13–23:28 local; `git diff --numstat` at 18:38:47Z). Anything about the runtime
> chain below therefore separates **HEAD** from **working tree, uncommitted**.
> Related: [`licensing-and-provenance.md`](licensing-and-provenance.md) · [`known-false-claims.md`](known-false-claims.md)

## 0. The reframe: "is the file present?" is the wrong question

> ⛔ **RETRACTED 2026-09-30. The finding below was real, and it is now closed.**
> The reframe stands — *is the file present* is not the question, *can the game reach it* is.
> But the answer to the second question changed.

**What this section said on 28.09, kept because the method is the lesson:**

```
Select-String 'PlaySoundAtLocation|PlaySound2D|USoundBase' over
  Source\GrandpaNight\*.cpp  +  Source\GrandpaNight\Character\*.cpp
  → 0 matches
```

**The C++ source contained zero calls to any sound-playback API.** The only audio the engine
could emit was the voice pack, via `UGNVoiceSubsystem::PlayVoiceLine`. Of the 22 voice lines,
exactly **4** had a hard-coded trigger. The line pointers that paragraph carried in 2026-10-01 are
**not re-read this pass — UNVERIFIED**; what is re-verified is the architecture: voice is streamed
from disk by the voice subsystem (`Audio/Voice/PACK_PROVENANCE.md`; §6), and every other sound is
played by `UGNAudioDirector`, not by an engine `PlaySound*` call.

**Therefore the 61 non-voice files (49 SFX + 12 music) were unreachable from the engine, and 18
of the 22 voice lines were unreachable too.** A coverage matrix that scores "is a file present?"
measures the wrong thing. `Research/audio_coverage_gap_2026-09-28.md` scores both: *is the file
present* **and** *can the game reach it*.

### 0.1 ✅ The per-beat gap is CLOSED — the per-beat wiring now exists

**The runtime registry reports 64 clips — `generated=52 music=12`** — and the director is the
thing that plays them:

```
_staging/testrun_w18merged_nullrhi.log.copy:3210
[GNLog] director up: registry=64 clips (generated=52 music=12), footstep variants=18
        over 3 surfaces, one-shot pool=12, beds=3, spatial=1
```

✅ **2026-12-09.** The 52 generated clips are the original 49 SFX plus the **3 carousel cues**
(`Carousel_SpinUp`/`Running`/`Stop`, added w20; `:3213` shows `Carousel_SpinUp.wav` loaded,
`1 ch, 48000 Hz, 3.00 s`). The **44 voice lines are not in this registry** — they are streamed
separately by the voice subsystem (§6).

At runtime the log shows beds starting, stingers firing, and voice lines playing. `no-UGNAudioDirector`
is **0** in the live log (2026-10-01 reading; not re-counted this pass).

> ⚠ **`played=1` is a return code, not audibility.** Exactly **one** line has been proven
> playable; a log even carries **`audible=0` alongside `played=1`**. Do not promote `played=1`
> to "audible" — a human has still not listened. The wiring is closed; the listening is not.

**Why the 28.09 grep was a *sampling* error, not a wrong answer:** it swept
`Source\GrandpaNight\*.cpp` and `…\Character\*.cpp` only. The director that does the playing
lives elsewhere. **A grep that does not cover the code that grew the feature will report zero
forever, and a zero here looks exactly like a hard architectural fact.**

## 1. What UE 5.9 can and cannot do — three closed answers

> These are **closed, not TODO.** Reopening them wastes a pass.
> ✅ **All three re-derived against UE 5.9 source on 2026-12-09.** The 2026-09-27 receipts
> (`Research/audio_integration_gap_2026-09-27.md`, `Research/rt_audio_3d_ue58_2026-09-27.md`)
> remain the historical derivations; their 5.8 line pointers moved.

| Impossible | Evidence (UE 5.9) | What it means for us |
|---|---|---|
| **7.1.4 (12 channels)** | `EAudioSpeakers` has **8** members and **no height speaker at all** (`Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16`), and `Runtime/SignalProcessing/Private/WavFormatUtils.cpp:519` is `static_assert (SPEAKER_Count == 8)` — which is exactly 7.1, i.e. **UE 5.9 supports 7.1 *output*.** The cap is a statement about what the enum can *address*, not a refusal. ⛔ **CORRECTED 2026-10-05: "the engine refuses it / the enum caps `SPEAKER_Count`" was the WRONG CAUSE.** | The 7.1.4 goal is unreachable **on this machine**, because the output path is 2 channels and the platform mixer downmixes (§1.0) — **not in principle, and not for want of a plugin.** **RETRACTED as a goal.** |
| **24-bit multichannel** | The `NumChannels > 2` storage path validates each per-speaker payload as **mono 16-bit** (`Runtime/Engine/Private/SoundWave.cpp:2044-2063`, warnings at `:2049`/`:2057`) and then asserts `ChannelOffsets.Num() == SPEAKER_Count` (`:2065-2066`). The old pointer `:1812-1817` was 5.8. | A 12-channel 24-bit master is **not an importable `USoundWave`**. 24-bit *stereo* is fine: `Audio/Music/` is 24-bit and is played loose, narrowed at load (`source 24-bit -> 16-bit`, `_staging/roadmap/audio_seams_receipt.md`). Mix in 24, **import/export in 16**. |
| **Choosing a 2.0 / 5.1 / 7.1 output layout** | `Runtime/Windows/AudioMixerXAudio2/Private/AudioMixerPlatformXAudio2.cpp:617` — `OutInfo.NumChannels = FMath::Clamp((int32)WaveFormatEx->nChannels, 2, 8)`, the channel count is read **from the OS device**; the same clamp is in `WindowsMMDeviceInfoCache.cpp:317` and `WindowsMMNotificationClient.cpp:224`. The chosen quality level's `MaxChannels` is applied at `Runtime/Engine/Private/GameUserSettings.cpp:559` (`AudioDevice->SetMaxChannels(AudioSettings.MaxChannels)`). | **No cvar, no ini key, no property exists on this path.** A menu row reading "output layout: 2.0 / 5.1 / 7.1" would be a lie in a project that already shipped four dead cvars. The honest row is **"Open Windows sound settings."** |

**The only formats the engine accepts:** mono, stereo, or **8-channel 7.1** at 48 kHz / 16-bit.
The multichannel test is an exact equality
(`check(ChannelOffsets.Num() == SPEAKER_Count)`, `SoundWave.cpp:2065-2066`), so the **12-channel**
masters cannot import as multichannel `USoundWave` at all. The project's own loose-WAV parser
enforces the same ceiling (`OutChannels < 1 || OutChannels > 8` refuses), with the engine rule
quoted in its comment (`Source/GrandpaNight/GNAudioDirector.cpp`, working tree 2026-12-09).

### 1.0 ⛔ 7.1.4 is not "unconfigured" — it is IMPOSSIBLE, and the endpoint is the reason

⛔ **The reason was wrong until 2026-10-05, and the fix matters because a wrong reason invites a
wrong fix.** It is **not** that the engine refuses 7.1: **`EAudioSpeakers` has 8 members with no
height speaker, which is exactly 7.1, so UE 5.9 supports 7.1 *output*.** 7.1.4 is 12 channels,
and 12 channels are unreachable **because the platform mixer downmixes to an endpoint that only
carries 2** — a property of this machine's audio device, not of the engine.

**The reason is measured, and it is on this machine — re-read 2026-12-09:**

```
_staging/w93_lure_run1.log:1578
FAudioMixerWasapiRenderStream::InitializeHardware audio mixer requested num channels: 2,
Wasapi render stream hardware supports num channels: 2
_staging/w93_lure_run1.log:1580
FAudioMixerWasapi initialized: SampleRate=48000 NumChannels=2 NumDirectOutChannels=0
```

**Therefore the honest deliverable is binaural / HRTF STEREO** — and §1.3 gives a **stronger**
reason for that than "7.1.4 is impossible": **Steam Audio's binaural path REQUIRES a 2-channel
output, and multichannel sources in UE are 2D-only.** HRTF stereo is therefore the only mode in
which a sound is **both placed in space and spatialized**; a 7.1 source would be placed but not
spatialized. Not "7.1.4 later" — the output path this machine has cannot carry 12 channels.

⛔ **The 12-channel WAVs are therefore ARCHIVE-ONLY.** ✅ **Measured 2026-12-09:** exactly **44**
twelve-channel WAVs exist under `Audio/` — 7 in `Audio/REAPER/_probes`, 12 in `_renders`, 6 in
`_verify_tp`, and 19 across `Audio/Rendered` and its A6/A8fix/A8_resplit subtrees. **None are in
`Content/`**, and **none are the voice lines**: the 44 voice files are mono 16-bit (§2). The
"44 real 12-channel WAVs" claim was right about the count and wrong about the asset class. They
are source masters and probe renders; they cannot reach this machine's output and must never be
described as a 7.1.4 deliverable. Shipping them as the mix is a false claim in the audio, not a
config gap.

### 1.0b Which mastered tree ships, and why `Mastered_714` must not be used

**`Audio\Mastered_dcfix` is the shipped tree. `Audio\Mastered_714` is rejected** — measured, not
preferred:

1. **Stereo, and this is the decisive one.** `Mastered_714` is **155/155 files MONO** (measured
   2026-12-09: 155 WAVs, all mono 24-bit, under `Generated/`, `Music/`, `Voice/`). The music
   sources are natively stereo, so 714 **mono-folds all 12 music cues** — an irreversible
   regression of 596 s of source music. `Mastered_dcfix` keeps all 12 stereo (measured: 124 WAVs —
   112 mono 16-bit, 8 stereo 24-bit, 4 stereo 16-bit).
2. **Level.** Mean true peak **−11.12 dBTP (dcfix) vs −19.38 (714)**; dcfix max is **−4.04 dBTP**,
   sitting *on* the −4 ceiling exactly as a master should. UE applies no per-asset normalisation,
   so 714 would ship a uniformly quiet game.
3. dcfix is globally clean (**124/124**); 714 has 2 DC failures outside the 61.

Receipt: `_staging\W6_RECEIPT.md:17-35` (tree choice) and `:74-80` (loudness).

### 1.0c Loudness of the shipped tree — and where "44 over ceiling" came from

The 61 game assets were re-imported from `Mastered_dcfix` on 10-05. Before the re-import the
sources measured **53/61 PASS, 7 OVER_CEILING and 0 clipped** (worst `MUS_Ambient_Factory` at
**−0.08 dBTP**), plus 1 `NO_DC` (`STG_Death`). After: **61/61 PASS**, worst true peak
**−4.04 dBTP**. Receipt `_staging\W6_RECEIPT.md:74-80`.

⛔ **"44 of 61 breach −4 dBTP and 5 clip" is RETRACTED.** The **44 is the voice-line file count**
— 44 *mono* voice WAVs, a different asset class — and there was **no clipping anywhere**. Note the
internal incoherence of the old claim: −4 dBTP true peak is *under* the ceiling, so "breach −4
dBTP" could not describe a file that is also described as clipping. ⚠ The 2026-10-01 text said
the 44 were "archive-only 12-channel masters" — **that identification was wrong** (§1.0); the
voice files are mono, and the 12-channel set is a separate group of 44 files. Receipt for the
retraction is the same `W6_RECEIPT.md:78-80`.

**✅ And −4 dBTP is a CEILING, not a normalise-to target.** The project's own contract says
`ceiling_dbtp: -4.0` (`Audio\Music\_build\_delivery.json`). The beta-1 pass found **9 of 12 music
cues and 44 of 44 voice lines over it**; offenders were attenuated to it, quieter cues left alone.
Now **12/12 music** and **44/44 voice** pass, worst **−4.000 / −4.002 dBTP**, zero clipped samples.
And because a true-peak ceiling bounds the tallest sample and says nothing about loudness, the
acceptance test is now **effective loudness** — file LUFS plus the gain of the path that started
the clip (bed −8, music one-shot/cutscene −3, jumpscare 0). The 12 cues pass **12/12**
(`_staging\w50_music_loudness_after.json`: dialogue median **−20.425 LUFS**, targets
−26/−26/−22/−22 dB). Record: `AGENTS.md` §6 items 2, 9.

### 1.1 `AudioMaxChannels=32` — one half of a **minimum**, and the other half was 8

✅ **2026-12-09 pointers.** `DefaultEngine.ini:27` `AudioMaxChannels=32` (the old `:22`/`:26`
readings are history), and **32 is correct and stays**. It is a limit on simultaneous **voices**,
not a channel layout — the config's own comment block `:624-680` says so, and the platform header
agrees: `WindowsTargetSettings.h:96-99` — *"The max number of channels (**voices**) to limit for
this platform. The max channels used will be the minimum of this value and the global audio
quality settings"* (`E:\fortnite\UE_5.9\Engine\Source\Developer\Windows\WindowsTargetPlatformSettings\Classes\WindowsTargetSettings.h`).

⛔ **BUT IT IS NOT, BY ITSELF, THE CAP YOU GET. That line is one half of a minimum.**
The global quality setting is `[/script/Engine.AudioSettings] +QualityLevels … MaxChannels` at
**`DefaultEngine.ini:680`** (`+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)`,
✅ re-read). **The value at `:680` decides the effective cap**, and the engine applies it at
`GameUserSettings.cpp:559` (`AudioDevice->SetMaxChannels(AudioSettings.MaxChannels)`).

> ⛔ **RETRACTED 2026-10-03 — "Conclusion: 32 stays. No action." was WRONG, and the earlier
> framing "re-raised to 32 on 25.09, settled" was wrong for the same reason.** `MaxChannels=8`
> **was still in the file** (then at `:620`), and it overrode the platform 32:
> `GameUserSettings.cpp` applied the quality level's `MaxChannels` as the live cap, so
> **effective = min(32, 8) = 8**. `GNAudioDirector` plans **20 voices** against that effective 8,
> and `AudioDevice.cpp:4322-4323` culls the oldest voice **with no log line at all** — so
> footsteps dropped silently. (✅ 5.9 pointer: `CurrentMaxChannels = GetMaxChannels();
> FirstActiveIndex = FMath::Max(WaveInstances.Num() - CurrentMaxChannels, 0);` — the 5.8 pointer
> was `:4286-4287`.)
>
> ✅ **FIXED in `2249ad2`:** the quality level reads `MaxChannels=32`, now at `:680`. `:27
> AudioMaxChannels=32` was **deliberately left untouched** — it is the *minimum* of the two, so
> lowering it would only lower the ceiling. **Lesson: `32` and `8` agreeing numerically is not
> the same as them meaning the same thing, and reading one of them is not reading the system.**

> ⛔ **The instruction "raise `AudioMaxChannels` 8 → 96" in `Research/audio_execution_plan.md` is
> still WRONG and must not be executed.** 96 next to `MaxChannels=96` is a category error: mixing
> a voice cap with a device channel count. The fix belonged in the quality-level entry, not the
> platform line, and it is now `32` in both.

### 1.2 3D audio is already on, and the toggle is one cvar

✅ **2026-12-09:** `DefaultEngine.ini:29` `SpatializationPlugin=Resonance Audio`, `:31`
`ReverbPlugin=Resonance Audio`. ⛔ **`bSpatializeAllSources=True` is NOT a setting in this file** —
the string occurs exactly once, inside a comment at `:629` that lists non-properties. The old
`:598` and the `:471` this section once cited are history.

**The "3D audio" toggle is the single cvar `au.AllowAudioSpatialization`**
(`Runtime/Engine/Private/Audio.cpp:74-80`), and it is **re-read on the audio thread every buffer**
(`AudioMixerSource.cpp:250`, `:1553`, `:2058`, `:2179`; `FWaveInstance::GetUseSpatialization()`
at `Audio.cpp:1379-1382`) — so a menu can toggle it live, with no restart and no device
re-initialisation.

⚠ **Grey the row out if `FAudioDevice::IsSpatializationPluginEnabled()` returned false** — or you
get a dead switch, exactly like the four this project already has.

⛔ **Occlusion is EXPLICITLY OFF, by code, on both play paths** — this is a decision recorded in
the source, not a plugin that failed to load: `GNAudioDirector.cpp` sets
`Settings.bEnableOcclusion = false` on both the attenuation-neutral and the spatial branch, with
the in-file comment *"No occlusion path exists to enable."* (working tree 2026-12-09; the audit
record is `_staging/roadmap/audio_chain_audit.md` §4.2). `bSpatialize` is `false` on the
non-spatial path and `true` on the spatial one, so spatialisation is per-source while **occlusion
is uniformly absent**. Do not attribute silence-through-walls to Resonance Audio misconfiguration.

> ⚠ **Correction to a recurring misreading of `au.itd.SetHeadWidth`.** The claim "it is consumed
> as a *radius*" is **wrong**: the cvar's own doc string says *"head width from ear to ear, in
> centimeters"*, and the code divides it by two **correctly** —
> `HeadRadius = (HeadWidthCVar / 100.0f) * 0.5f` (`Runtime/Engine/Plugins/Runtime/Spatialization/…`
> → `ITDSpatializer.cpp:20` `HeadWidthCVar = 34.0f`, `:154`/`:182`; ✅ re-read 2026-12-09). The
> real problem is the **value**: the default `34.0f` gives a 17 cm radius against a
> psychoacoustic ~8.75 cm.
>
> | Model | Max ITD at the default 34 cm | At `au.itd.SetHeadWidth 17.5` |
> |---|---|---|
> | Woodworth far field `(a/c)(1+π/2)`, a = 17 cm | 1274 µs | 656 µs |
> | What the code actually computes — `2·HeadRadius/c = 0.34/343` | 991 µs | 510 µs |
> | Measured human maximum | 600–700 µs | — |
>
> **And chiefly: this cvar currently does nothing at all**, because `au.itd.*` belongs to the
> `Spatialization` ("Simple ITD") plugin, which is not enabled and not selected — this project
> uses **Resonance Audio**. Recorded so nobody "fixes" it a third time.

### 1.3 "Ray-traced audio" does not exist

⛔ **CORRECTED 2026-10-05: "NVIDIA RTX Audio" is not an unverified candidate — the product does
not exist.** `developer.nvidia.com/rtx-audio` returns **404**. The page that does exist,
`developer.nvidia.com/rtx-kit`, lists **14** RTX technologies and **no audio one**. The only
NVIDIA audio SDK is Maxine AFX, and it is declared *"for **broadcast** use cases"* with explicit
"use outside these scenarios is officially unsupported."

**The nearest real thing is Steam Audio**, and its core is already on this machine:
`Engine\Source\ThirdParty\libPhonon\` (Steam Audio **2.0.17**; `phonon_version.h:9-11`;
`phonon.dll` / `RadeonRays.dll` / `GPUUtilities.dll` / `tanrt64.dll` in
`Engine\Binaries\ThirdParty\Phonon\Win64\`). Current Valve build: **Apache 2.0, no account**.
⚠ **Epic's bundled copy must not be shipped** — it labels itself *"Steam Audio (Deprecated)"*
and `LibPhonon.tps` says *"Custom agreement between Valve/Epic"*. If taken, use the zip from
Valve. ⛔ **And Steam Audio is not wired into this project at all**: `grep -rn "SteamAudio|Steam
Audio" Source Config *.uproject` returns **0 hits** (audit §3.3).

✅ **The technical requirement is now locally proven, not inferred:** Steam Audio's object-based
binaural effect documents that its **output format must be stereo (2 channels)**
(`Engine\Source\ThirdParty\libPhonon\phonon_api\include\phonon.h:1250-1261`), and UE will not
spatialize a source with more than 2 channels — *"Spatialization on sounds with channels greater
than 2 is not supported"* (`SoundWave.cpp:4335-4340`). So HRTF stereo is the **only** mode in
which a sound is simultaneously **placed** in the world and **spatialized**. Prefer it to a 7.1
layout not because 7.1.4 is impossible, but because 7.1 would place the sound and drop the
spatialisation.

**And the live spatializer on this project is Resonance Audio**, not the custom stage:
`_staging/w93_lure_run1.log:1564` `Audio Spatialization Plugin: Resonance Audio is external
send: 1`; config `DefaultEngine.ini:29/:31`; the plugin's own defaults are HRTF
(`ResonanceAudioSpatializationSourceSettings.cpp:22`) and `BINAURAL_HIGH`
(`ResonanceAudioSettings.cpp:10`). Its **effective** quality mode is `UNVERIFIED` — no log line
prints it (audit V2).

## 2. What is on disk

✅ **All counts in this table were re-measured on 2026-12-09** (full-file RIFF/format scan), not
inherited.

| Lane | Path | Count | Format | Note |
|---|---|---:|---|---|
| **SFX / ambience** | `Audio\Generated\` | **52 `.wav`** | 48 kHz / 16-bit / mono PCM | the original 49 + 3 carousel cues (w20) |
| **Music + stingers** | `Audio\Music\` | **12 `.wav`** | 48 kHz / **24-bit** / stereo PCM | **171,690,840 B** total |
| **Voice** | `Audio\Voice\` | **44 `.wav`** | PCM fmt=1, 48 kHz, 16-bit, 1 ch | **9,960,976 B**; **103.74 s** |
| Voice backup | `Audio\Archive\silero_backup\` | **44 `.wav`** | — | moved out of `Audio\Voice\` |
| **REAPER masters** | `Audio\Rendered\` | 4 folds: 7.1 / 5.1 / 2.0 / binaural; plus A6/A8 trees | 48 kHz / 16-bit, all **−4.00 dBTP** | `Audio\REAPER\_a8`: **30 `.rpp`**, 15×16-bit + 15×24-bit renders |
| **In `Content/`** | `Content\Audio\` | **85 `.uasset`** | 52 SFX + 12 Music + 8 MetaSound + 9 Reverb + 4 Attenuation | `Content\Audio_Lossy\` = **64** (52 + 12) |

**Runtime:** the director registers **64 clips** (`generated=52 music=12`) — the log line is
quoted in §0.1 — and the 44 voice lines are streamed from disk, not registered.

> ✅ **30 of 30 REAPER projects are rendered, not 23 of 30.** The "23/30" figure was a day stale
> and is retired. **And the old second half of this note — "both SFX 12-channel masters have 10 of
> 12 channels digitally empty" — is now FIXED, and the history is worth keeping because the
> measurement caught it.**
>
> - **Measured 2026-09-30, pre-fix:** `A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b.wav` and its B2
>   sibling carried signal only in ch1/ch2 — **10 of 12 channels digitally empty**
>   (`Research/reaper_render_status_2026-09-30.md:233-279`). No Halo Upmix was in the SFX
>   projects, so the 7.1 deliverable was a stereo pair in a 12-channel wrapper.
> - **Re-measured 2026-12-09, current tree:** the pre-fix `A8_resplit\A8_24bit` B1 still shows
>   exactly channels 3–12 empty (the instrument is proven), while **`A8fix_2026-09-30\24bit` and
>   `\16bit` show 0 of 12 empty**, and **no channel is bit-identical to ch1** — the re-render put
>   real content in every channel. The top-level `Audio\Rendered\GN_SFX_B1/B2_MASTER_ARCHIVE_12CH_48k_16b.wav`
>   likewise measure 0 of 12 empty. **The defect is fixed.** Both answers stay: "30/30 rendered"
>   says *did the renders run*; "is the multichannel content there" needed its own measurement,
>   and now has one.

**The 44 voice WAVs are verified by RIFF decode: 16-bit / mono / 48 kHz**, 22 ids × RU/EN,
9,960,976 B, 103.74 s total, all reachable through the voice subsystem (§6). ⛔ **The model label
is wrong — see §6.**

⛔ **RETRACTED 2026-12-09: `E:\GNight\Audio\Voice_Upgrade\` DOES exist.** The 2026-10-01 text
said it was "not on disk, not empty, not partial". Measured this pass: **8 entries** —
`voxcpm2/` (the render master, named by `PACK_PROVENANCE.md`), `voxcpm2_pilot/`,
`_archive_xttsv2_cpml_20260928/`, `chatterbox/`, `chatterbox_pilot/`, `procedural/`, `_ab_data/`,
`_comparison.json`. **The old "absent" reading was a directory claim made without an `ls`** —
the same defect class this file warns about in §0.

**49 synthesised SFX** = 6 loopers, 2 thunder, 18 footsteps (3 surfaces × 6), 11 props,
4 stingers, 8 Grandpa layers. Synthesis is **pure arithmetic**: no sample, no download, no
purchase (`Audio/Generated/MANIFEST.md`, generator `_staging/audio/gen_audio.py`; generation-time
record, not re-read this pass). The three carousel cues are the later additions.

### 2.1 Loop construction, and what "loop point" means

> ⚠ **2026-09/10 generation record; not re-measured by this pass.** The claims below are quoted
> from `Audio/Generated/MANIFEST.md` and the music-generation report as written then.

The 6 looping beds are **not** crossfaded. They are built on a **circular timeline**, so each
is mathematically periodic with period N: every noise field is a circular buffer; every filter is
an **exact-length circular FFT convolution**; one-shot events wrap their tails back to index 0;
slow LFOs use an integer cycle count or band-limited `smooth_noise()`.

`MANIFEST.md` reports four measures per bed — seam step vs the file's own interior p99.9 step
percentile, edge-window dip, endpoint vs the file's own 1st-percentile floor, and r64/r256
sample motion. **Two of those columns exist because the first build of the batch failed them**:
`fade_edges()` was applied to the beds, fading both ends to digital zero, so the seam step
measured exactly 0 dB and a step-only test passed **while every loop had an audible hole**. The
end-dip and end-vs-floor columns were added to catch exactly that class of failure.

The 12 music cues use a different, explicit method: a **4.0 s equal-power `sqrt()` crossfade
wrap**, so a cue requested at 80 s ships as 76.0 s. Measured first-vs-last frame difference is
**bit-for-bit 0.0** for all four loopable cues, confirmed by two independent code paths.

## 3. Music — ACE-Step 1.5, 12 of 12

> ⚠ **2026-09-28 generation record.** The model/licence facts below were established by
> `Research/music_generation_2026-09-28.md` and are **not re-derived by this pass**; the on-disk
> totals and formats **were** re-measured 2026-12-09.

One model, one pin:

| Component | Identity | Licence |
|---|---|---|
| ACE-Step 1.5 code | `github.com/ace-step/ACE-Step-1.5`, commit `ca1e85fe9430179831e6bc6be790c332190a3866` (2026-08-29) | **MIT** |
| Weights (DiT + VAE + text encoder) | `huggingface.co/ACE-Step/Ace-Step1.5`, `gated = False` | **MIT** |
| DiT `acestep-v15-turbo` | 2 B bf16, 4 787 825 604 B | MIT |
| VAE | 337 MB | MIT |
| Text encoder `Qwen3-Embedding-0.6B` | 1.19 GB | MIT **as redistributed inside the MIT repo** |

**Quantisation: none, anywhere.** `initialize_service(quantization=None)` is the library default
and was left at it — satisfying the hard rule *"never quantize a vocoder, audio tokenizer or
diffusion decoder"* literally rather than by argument. Weights ran bf16 with
`offload_dit_to_cpu=True`; observed `offload_time_cost ≈ 16.2 s` per cue against
`total_time_cost ≈ 3.7 s` of real compute, **GPU peak 4.62 GB** — it fits in 8 GB with room over.

Three alternatives were deliberately **not** used, each for a stated reason: HeartMuLa oss-3B
(~16 GB, worse trade under UE5 residency), DiffRhythm 2 (the backup — never needed, ACE-Step
did not fail), Stable Audio Open (capped at ≤47 s, and 8 of 12 cues exceed 47 s).

**All 12 files are 48 kHz / 24-bit / stereo lossless WAV.** ✅ **Re-measured 2026-12-09: 12 files,
171,690,840 B** — the generation-time total was 171,683,088 B; the current figure includes the
2026-12-08 **seam repair**, which snapped six masters to seam sample 0 and left the loudness gates
12/12 unchanged (`_staging/roadmap/audio_seams_receipt.md`). `is_silent = False` for every one
(generation-time). Every cue used a **fixed seed** (`1979010N`); four cues were generated twice
and landed on byte-identical filenames, so reproduction is tested rather than assumed.

⚠ **The three `CS_*` cutscene bed filenames are invented** — plausible names derived from
`GDD.md` §11's one-line descriptions, not transcriptions of authored cue names. Rename freely
when the cutscenes get authored.

> 🚨 **NAME COLLISION, resolved 2026-09-30 — read this before touching either.** `GDD.md` §11
> names three cutscenes `CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE`. Three assets matching those
> names exist — but at **4.0–8.2 MB** and living in **`Content\Audio\Music\`** (mirrored in
> `Audio_Lossy\Music\`): `CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`, `CS_FINALE_Escape_Dawn`.
> **Those are these music beds, not sequences.** The actual cutscene sequences are three
> different, much smaller assets in `Content\GrandpaNight\Cutscenes\` — `CS_01_Gate`,
> `CS_02_Factory`, `CS_03_Dawn` — named after the three *phases*, not GDD's beat names.
> **Nine `CS_*` files exist across three groups. A glob on `CS_*` returns the beds, the sequences
> and the lossy copies together and tells you nothing about which is which.**

### 3.1 Two caveats that are deviations from the brief

- **`STG_Jumpscare` is 5.120 s, not the 4 s requested.** Every other duration came back exact to
  the sample. The likely cause is the DiT quantising duration onto its 5 Hz latent grid — but
  that is **inference, not verified**. For a jumpscare this is arguably better (impact plus
  tail); trim it if not.
- **Batch generation crashes upstream, and the workaround is in the build.** All 12 cues in one
  interpreter hard-crashed with `GEN_EXIT = -1073741819` = `0xC0000005` on the 5th generation,
  inside the CUDA load/offload cycle. It is not a Python exception and not a cue problem: the
  cue that crashed rendered fine alone, and the offload helper reports `RSS: 0 MB` for **every**
  load and offload, so its bookkeeping is broken and repeated cycles accumulate until native
  code dereferences something freed. **The fix is one cue per process** (`run_batch.ps1`), which
  removes the faulty path from the batch rather than retrying around it. All 12 shipped files
  came from single-cue runs with `exit=0`. **Anyone regenerating the score must keep that
  isolation; dropping it will crash.** This is an upstream bug in ACE-Step 1.5's offload path,
  not introduced here, and **not filed upstream by that pass.**

Also: the 1.7 B `acestep-5Hz-lm-1.7B` was **never downloaded** — `thinking=False` with
`llm_handler=None` is the documented "No LM — you do the planning" path. The trade is real and
stated: prompts are obeyed literally instead of being rewritten by a planner, and the repo's own
docs warn this model "loses prompt adherence". That is why prompt wording matters more than
usual for these cues.

### 3.2 ⛔ Musical quality is UNVERIFIED — nobody has listened

Everything above proves the files **exist, are the right format, the right length, contain
signal, and loop cleanly.** It proves **nothing** about whether they sound like a Soviet-era
1979 horror score. Unproven specifically: whether the brief was obeyed (detuned analogue, tape
warble, low strings, industrial percussion, sparse, no heroic brass, no pop structure, no
drops); whether the names match what a listener would call "Menu" or "Chase 1"; whether the
chases actually escalate; whether the looped beds are boring **in the right way** over ten
minutes of play, which is the only test that matters for an ambient bed; and whether the
timbres sit with the 49 procedural SFX and the 44 voice lines.

**Approval pending a human listen.** First targets: `MUS_Menu_Title` (it carries the whole tone)
and the `MUS_Chase_1` → `MUS_Chase_2` pair.

### 3.3 Two things flagged for the mix pass

- **Five files sit at exactly 0.00 dBFS peak.** Checked and **not** clipping: pre-write
  inspection of every staged source found **0 samples above 1.0 out of 65.1 M** — ACE-Step
  normalises its own output to full scale. The level is the model's, not a truncation
  introduced here. **But it means zero headroom**, so any gain ride on these will clip; they
  want a limiter or a trim.
  ✅ **Re-verified 2026-10-05 against the project's own `verify_content.py`, and this is where
  the "5 clip" figure came from and where it is wrong:** the sources measure **7 OVER_CEILING and
  0 clipped**, worst `MUS_Ambient_Factory` at **−0.08 dBTP** — i.e. at full scale, consistent with
  "five at 0.00 dBFS" plus two more above the ceiling. ⛔ **0 clipped is the load-bearing half:
  there is no clipping anywhere.** Receipt `_staging\W6_RECEIPT.md:74-80`; see §1.0c. The shipped
  tree is now **12/12 within −4 dBTP** after the ceiling pass.
  🚨 **And the project's "do not compress" constraint was satisfied for free:** the FabFilter
  Pro-L 2 preset *"Gentle and Musical"* in `Audio/REAPER/*.rpp` **contains no compressor** — it is
  a limiter preset. ⛔ FabFilter permits 16x/32x oversampling **for offline rendering only**, which
  is exactly what this pipeline is.
- **RMS spread is 11 dB** (−16.36 to −28.17). Deliberate gain staging, left alone deliberately —
  that is an audio-pass decision, not a generation one.

### 3.4 A measurement tool that had a real bug, worth recording

The first verification pass reported **every file peaking at exactly +6.02 dBFS** with positive
RMS — physically impossible, and a reliable sign the tool was wrong. It was: the 24-bit decoder
**zero-extended bit 23 instead of sign-extending it**, so every negative sample read as a large
positive one. Caught by round-tripping a probe of `0.0 / ±0.5 / ±1.0 / 0.25`, which must read
0.00 dBFS peak. Two further bugs in the loop-seam metric were found the same way: one compared
the right channel of the last frame against the left channel of the first, and one took a
`max()` over the whole file, reporting the loudest transient as the "seam".

The verifier is now checked three ways and the fix is not taken on trust: the known-value probe
reads 0.00 dBFS peak and −2.50 dBFS seam; two pre-existing project files produce
**byte-identical** readings to before the fix; and first-vs-last frame difference is
independently confirmed as `0.0` via `soundfile` for all four loopable cues.

## 4. The four fold masters — honestly not what they look like

Convolution matrices are **declared as numbers in the `.rpp`**, but **in-REAPER fold buses do not
render their own matrices** — the output coefficients do not match the declared ones, and the
byte output is identical under three different slider encodings. So the delivered files are the
**declared matrices applied to the bytes of the measured 7.1 master**, verified at
**0.000e+00 maximum absolute error**. The defective in-REAPER renders are kept alongside under
names beginning `EVIDENCE_…` **so they can be seen rather than hunted for**
(`Audio/Rendered/FOLD_DOWN_MIX_REPORT.md`).

**The deliverables are 48 kHz / 16-bit:** 7.1 (8 ch), 5.1 (6 ch), 2.0 (2 ch), binaural (2 ch);
the raw `gn_fold_7_1_MASTER_render.wav` is 8-channel / 24-bit, REAPER-native. The A8 re-split adds
`A8_16bit` and `A8_24bit` trees, 15 renders each (channels {1,2,6,8,12} across the three durations
84.9875 / 128.65 / 602.62 s), plus the `A8fix_2026-09-30` re-render whose SFX 12-channel masters
are the fix described in §2.

**Two defects are not fixed:** (1) fold buses do not apply matrices; (2) a true 5.1 fold is
**inexpressible in REAPER** with stock devices — there is no 8→6 matrix, and `set_host_numchan`
has neither an `.rpp` field nor an MCP parameter. Full detail:
`Audio/Rendered/FOLD_DOWN_MIX_REPORT.md` §7.3, §7.4.

**Two corrections to existing documents, not mere additions:**
- `Research/AUDIO_MASTERING.md` claims the MCP render does not execute VST. **Refuted by
  measurement:** `JS: Volume Adjustment` at −60 dB moved the render by **−60.21 dB** across five
  consecutive windows.
- A *different* error of the same bridge is alive: **the render ignores bit depth.** The
  project asks for 16-bit, REAPER reads and overwrites that value, and the bridge still emits
  24-bit — so every delivered file had to be requantised offline.
- ⛔ **The −4 dBFS ceiling is testable and holds.** `"unverifiable"` in
  `AUDIO_MASTERING.md:236` is no longer true.

## 5. Format reality of the raw sources

STREAMINFO headers were read directly in the 2026-10-01 pass. **The locations changed in
2026-12-09 and are re-measured here:** `Audio/Raw/` now holds **3** FLACs (plus a `peaks/`
directory), and the four Sangam tracks live in `Audio/QUARANTINE_NONSHIPPABLE/` — they are
**NO, must not ship**, not "REPLACE".

| File | Actual format | Duration |
|---|---|---|
| `Audio/Raw/RainStorm_Night_Poland.flac` | **44 100 Hz / 2 ch / 16 bit** | 280.08 s |
| `Audio/Raw/RainOnBlinds_16min.flac` | **96 000 Hz** / 2 ch / 24 bit | 983.11 s |
| `Audio/Raw/PuddleSplash_60s.flac` | 48 000 Hz / 2 ch / 24 bit | 60.00 s |
| `Audio/QUARANTINE_NONSHIPPABLE/Sangam … 01 Inclement (Intro).flac` | **44 100 Hz / 2 ch / 16 bit** | 108.17 s |
| `… 02 Broken Town.flac` | **44 100 Hz / 2 ch / 16 bit** | 293.20 s |
| `… 05 Motorway Mist.flac` | **44 100 Hz / 2 ch / 16 bit** | 231.94 s |
| `… 06 Signals Over Town.flac` | **44 100 Hz / 2 ch / 16 bit** | 154.64 s |

**"All FLAC lossless 48 kHz / 24 bit" is wrong on 5 files of 7**, with one unexpectedly at
96 kHz — and the status is worse than a format error: the four Sangam tracks are **licence-NO**
and quarantined, and the three rain beds are **licence-NO stopgaps** whose replacements are
selected but wait for owner approval (ROADMAP `:653`; owner ruling parked P2-11). The game does
not play FLAC at all — the director parses PCM WAV only — so these are REAPER sources, not
shipped audio.

"Lossless" is true for the shipped content: the voice lines stream from disk as 16-bit PCM, and
the music is read from the 24-bit masters and narrowed to 16 at load
(`_staging/roadmap/audio_seams_receipt.md`). ⛔ And the voice lines are **VoxCPM2, not XTTS**, so
the "XTTS voice lines" phrasing throughout the project is retracted (§6).

✅ **2026-12-09 config pointers:** `DefaultEngine.ini:738` `DefaultAudioCompressionType=PCM`
(lossless), switched from `RADAudio` (lossy) on 26.09; `:41` `bResampleForDevice=False` — **the
engine will not resample for you.** The old `:707`/`:36` were the 5.8-era pointers.

⛔ **RETRACTED 2026-12-07 and re-verified 2026-12-09: there is no `AudioMixerMaxChannels` in
`DefaultEngine.ini` at all — 0 hits in the whole file.** The entire
`[/script/AudioMixer.AudioMixerSettings]` section was removed, and the removal note sits at
`:741-747`: `UAudioMixerSettings` has 0 hits across the engine tree, so all four keys were
discarded; the sample rate, buffer frame size and channel count are set for real in
`[/Script/WindowsTargetPlatform.WindowsTargetSettings]` (`AudioSampleRate` `:24`,
`AudioCallbackBufferFrameSize` `:25`, `AudioMaxChannels=32` `:27`) and in the `QualityLevels`
entry at `:680`. The old `:506`/`:710-716` readings were about a line that no longer exists.

## 6. Voice

44 lines, 22 lines × RU/EN, 48 kHz PCM_16 mono. ✅ **Re-measured 2026-12-09: 44 files,
9,960,976 B, 103.74 s total** (RIFF decode). The full generation record is
`Audio/Voice/TTS_REPORT.md`; its own totals are **RU 49.193 s + EN 54.547 s = 103.740 s**
(`:149`).

> ⛔ **RETRACTED: "138.4 s total" was the XTTS-v2 figure.** `TTS_REPORT.md:17-18` says so
> itself; the VoxCPM2 pack is shorter. The 138.4 figure survived in four documents as if it
> described the shipped files. It does not.

> ⛔ **RETRACTED 2026-09-30 — the model is VoxCPM2, not XTTS-v2.** Established by **SHA256** on
> the delivered files, not inferred. ⛔ **And the licence consequence that used to be an open
> release blocker is now CLOSED, 2026-12-09:** VoxCPM2 is **Apache-2.0, model and outputs,
> commercial use permitted**, sourced from the `huggingface.co/openbmb/VoxCPM2` model card
> (front matter `license: apache-2.0`) with the weights' revision
> `32279effe8c19989596f05d353d1447f51d9e915` recorded by the generator
> (`.tools\audio\build_audio_sources.py:158-168`). 43 of the 44 lines are VoxCPM2; one
> (`grandpa_01_ru.wav`) is procedural, project-authored, 0.870 s, with no model licence attached
> (`:185-195`). The XTTS-v2 pack is physically replaced and now sits in
> `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\`; **no Coqui model and no CPML is on the
> playback path**.

⚠ **One residual owner decision remains, and it is not a model-licence question**:
`grandpa_01_ru` was voice-cloned from a reference clip generated by `snakers4/silero-models`,
whose licence is **CC BY-NC-SA 4.0**. Apache-2.0 covers the model and its outputs; it does not
obviously relicense a cloned voice identity, so the generator records this row as
**YES-QUALIFIED, not cleared** (`.tools\audio\build_audio_sources.py:176-184`). The reference
voices are Silero *synthetic* speakers, so **no real person is cloned** — the owner decision is
about the NC term, not about consent.

**Where the files came from, re-verified 2026-12-09:** the Silero backup is now
`Audio\Archive\silero_backup\` (**44 files**); `Audio\Voice\silero_backup` is **gone** (measured),
and `DefaultGame.ini:95-100` records the move. The backup is a fallback that was never used —
**0 of 44 needed it** (generation record).

Two layers as originally built: **Silero** as the base timbres and guaranteed fallback, then
voice cloning of each character/language voice from a fixed Silero reference clip for consistent
identity. Speeds: Grandpa 0.85, Ignat 1.0, Grandma 1.0.

**QA was real, not asserted:** every file checked for duration vs syllable count, RMS, and
clipping; then an **ASR audit** (whisper-small on CUDA) transcribed all 44 — text similarity
≥ 0.85 for 41/42 checkable files. The two interjection lines ("Tsss…" / "Shhh…") cannot be
ASR-scored; the RU hush was verified as a single sustained fricative by envelope shape instead.
3 initially bad files (hallucinated repeats, wrong words) were regenerated via
temperature/speed/reference sweeps until they passed. **Result: 44/44 final files shipped, and
0 needed the Silero fallback.** *(2026-10/11 generation record; the ASR audit was not re-run by
this pass.)*

> `v4_en` **no longer exists** in the official Silero `models.yml` — the EN set is
> `v3_en` (119 speakers `en_0..en_117`).
> Also: the old repo `snakers4/silero-tts` is gone/private; the entrypoint lives in
> `snakers4/silero-models`, on branch `master` **not** `main`.

### 6.1 The sample-conform rule — an offline render does not preserve sample counts

⛔ **Measured in the beta-1 pass, and it is a standing rule:** the REAPER gate's renders moved
**21 of 22** voice files by **−38…+43 samples** against their sources, landing each exactly
±48 samples (**±1 ms**) off the duration `Audio\Voice\subtitles.json` declares. The suite test
`GrandpaNight.Voice.SubtitleWindowWithinAudio` compares that three-decimal declared duration
against the real sample count within **1 ms**, so the delta hit the bound and failed — while the
*originals* sat at exactly 0.500 ms, which is the manifest's own rounding. Fix: conform every
delivered file to `round(dur × 48000)` frames — ≤48 samples, loudest discarded sample
**−73.4 dBFS**, **0** measured true peaks changed, `|file − manifest|` 1.000 ms → **0.000 ms**.
Receipts: `_staging\w49_voice_conform.py`, `_staging\w49_voice_duration_audit.py`. **Never
assume a render round-trips a length; measure it.** ✅ The test runs in the merged suite
(`_staging/testrun_w18merged_nullrhi.log.copy:2968` roster, `:5102` start; the run's only red is
`:5792`, so it passed).

### 6.5 The audio chain — audit D1–D7 (2026-12-07), with 2026-12-09 status

Source: `_staging/roadmap/audio_chain_audit.md` (read-only audit; D1–D7 at `:356-446`, V1–V6 at
`:450-459`, evidence index `:463-485`). **D1 is fixed and committed. D2 is documented-and-tested
rather than fixed. D3, D5, D6, D7 have repairs in the working tree, uncommitted and unbuilt at
2026-12-09T18:38Z. D4 is open.** Do not read "in flight" as "fixed": the last suite of record
(`356/355/1`) predates these edits.

| # | Severity as stated | Mechanism | Status 2026-12-09 |
|---|---|---|---|
| **D1** | LOW-MEDIUM (narrow trigger) | Live music-trim / ear-mode re-level called `AdjustVolume` on an `Outgoing` voice mid-fade; `UAudioComponent::AdjustVolume` clears `bIsFadingOut`, so the retired bed never reached zero and two beds played together | ✅ **FIXED, committed** (`w15`): `ShouldRelevelLiveVoice` skips the retiring slot; tests `GrandpaNight.Audio.RelevelSkipsRetiringVoice` and `…MusicTrimSkipsTheRetiringBed` are **Success** in the merged w18 run (`_staging/testrun_w18merged_nullrhi.log.copy:3543`, `:3517`); receipt `_staging/roadmap/w15_audio_chain_d1_receipt.md` |
| **D2** | HIGH for the feature, **zero audible impact today** | The custom DSP stage never processes a sample: the engine slaves every submix's width to the endpoint (`AudioMixerSubmix.cpp:473`, `:487`, `:1347-1350`, blocks at `:1589-1590`/`:1938` — ✅ re-read in UE 5.9), so `SubmixChannels == DeviceChannels` and the kernel always takes the bypass copy. The project's binaural layer is **Resonance Audio** | 🚧 **Documented + tested, not "fixed"**: working tree adds `GetStageStatus` naming `inert(engine-width)` and a new `Tests/GNSpatialDownmixTests.cpp`; the DSP remains dormant. The two ways out (always process, or force an 8-channel submix) are product decisions and neither is taken |
| **D3** | LOW | `AttachToMasterSubmix` returned `true` whenever a world existed, while the engine's `Add*SubmixEffect` silently no-ops without a mixer device; every PIE log shows `device=2 (fallback)` beside "attached" | 🚧 **Repair in flight** (uncommitted): the working tree gates on a real `FMixerDevice` and records `RefusedNoWorld`/`RefusedNoMixerDevice` instead of claiming success |
| **D4** | HIGH for the design | The Endo (antagonist) bus has **zero shipping callers**: `PlayEndoOneShot` is reached only by its console command and tests; `GNThreat.cpp` has no audio call, and the play map has no Endo row. The only spatialized shipping source is the player's own footsteps | ⛔ **OPEN.** The 2026-12-09 working-tree diff adds no Endo caller |
| **D5** | LOW | A music one-shot already playing (`CS_FINALE_Escape_Dawn`, 86 s) kept its start gain when the Music slider moved; `RefreshPlayerMusicTrim` walked the two bed slots only | 🚧 **Repair in flight** (uncommitted): the worktree walks the one-shot ring, **Music role only**, through the same `ShouldRelevelLiveVoice` seam. HEAD still walks only `{Incoming, Outgoing}` |
| **D6** | LOW (latent) | The director's loose-WAV parser lacked the voice parser's three guards: odd-chunk RIFF pad, `ChunkSize >= 16`, `BlockAlign` | 🚧 **Repair in flight** (uncommitted): all three guards are in the worktree parser, exposed through a test seam. No shipped file hits the bug — it is a latent-file class |
| **D7** | LOW (latent) | `PlayMusicOneShot` and `PlayEndoOneShot` used `ResolveWorld()` instead of `SyncMixWorld()`, so either could be the first call in a fresh world and reuse a ring component outered to the dead one | 🚧 **Repair in flight** (uncommitted): both now call `SyncMixWorld()`. At HEAD both still call `ResolveWorld()` |

**Why D2 is not a bug to "just fix":** the audit's own conclusion is that the 2-channel HRTF
contract is delivered by the **endpoint + Resonance Audio**, not by `GNSpatialDownmix`; the custom
stage neither enforces nor violates it because it is bypassed. Deleting a working seam to make a
report quieter is not a fix, and forcing an 8-channel submix is a product decision.

**V1–V6 remain UNVERIFIED**, each with a named check (audit §6): subtitle/audio offset
imperceptible (V1); Resonance Audio's effective quality mode (V2); D1's audible result (V3);
D3 in a packaged process (V4); any Blueprint caller of `SetListenMode`/`PlayEndoOneShot` (V5);
long-music-one-shot ring stealing (V6). No new evidence for any of them was produced this pass.

## 7. Open items

1. ✅ ~~**Import audio into `Content/`**~~ **DONE 29.09**, and the count has moved: the runtime
   now registers **64 clips** (52 generated + 12 music), and `Content/Audio` holds **85**
   `.uasset` (52 SFX + 12 Music + 8 MetaSound + 9 Reverb + 4 Attenuation), measured 2026-12-09.
   The **MetaSound** four are no longer slated for deletion: **owner ruling #8 (2026-12-08) is
   WIRE them per `_staging/roadmap/design_metasound.md`, not delete.** ✅ **DELIVERED
   2026-12-10 (w21 + W12):** `MS_GN_Footstep` is a real graph (`UE.Source.OnPlay` + 3 user
   inputs + 18 waves / 52 nodes, fresh-process verified); the C++ seam + 5
   `GrandpaNight.MetaSound.*` tests are in and green (396/395/1 and 403/402/1); the cook
   inclusion is `Config/DefaultGame.ini:209`; and both seam branches are proven in packaged
   Development builds — A `usable=1` + 4 `metasound play`; B one-shot `missing … falling back`
   + WAV `surface step` (`_staging/roadmap/w12/w12_release_receipt.md`). ⛔ Still owed: a human
   listen. **Pre-delivery state, kept as history:** 8 assets — the four originals
   `MS_GN_{Footstep,Whisper,Stinger,Ambience}` were **one-wave passthroughs with 0 graph
   inputs**, plus the four per-stinger graphs authored 2026-12-09
   (`MS_GN_Stinger_{Approach,Whisper,Jumpscare,Death}`, E5 receipt:
   `_staging/roadmap/w18/w18_wave_receipt.md:508-550`). The C++ seam was in flight and
   uncompiled at that reading, and the `DefaultGame.ini:173-178` cook exclusion stood until
   W12. ⛔ And the "11 contract parameters" this file used to quote was never in the plan: the
   plan defines **8 slots / 7 distinct names** (`Research/audio_execution_plan.md:63-68`;
   `InThreatState` appears on two rows).
2. ✅ ~~**Wire playback.**~~ **DONE — see §0.1.** The wiring exists and the engine emits beds,
   stingers and voice lines. **Nobody has listened**, so musical quality remains §3.2's open
   question and not a wiring one.
3. ✅ ~~**Re-verify the voice licence against the real model (VoxCPM2).**~~ **CLOSED 2026-12-09:
   Apache-2.0, model and outputs** (§6), 43 VoxCPM2 + 1 procedural. Two residuals, neither a
   release blocker of the old kind: the **Silero CC BY-NC-SA reference** on `grandpa_01_ru` is an
   **owner decision** recorded as YES-QUALIFIED (`build_audio_sources.py:176-184`), and the
   **`antag.png`** face is a *different* asset with its own ruling (#4, AI-generated).
4. ✅ ~~**The voice suite has never run.**~~ **The root-filter defect is fixed (2026-09-30)** — the
   run command is `Automation RunTests GrandpaNight+NightWithGrandpa` through
   `_staging\run_suite.ps1`, and both roots execute. The current counts of record are
   **356 found / 355 Success / 1 Fail** (`-nullrhi`) and **363 / 362 / 1** (RHI), both
   **MISSING 0**, with the one red the by-design chase-geometry test
   (`docs/ROADMAP.md:165`, `:167`; merged log `_staging/testrun_w18merged_nullrhi.log.copy:2842`,
   red `:5792`). `GrandpaNight.Voice.SubtitleWindowWithinAudio` runs in that population
   (`:2968`). ⚠ **None of those counts includes the uncommitted w19 audio edits** (§6.5).
5. **The step matrix is incomplete.** The plan asks 5 surfaces × 5 states × ≥3 variants = 75+;
   the 2026-10-01 audit found **3 surfaces × 6 variants, with no state axis** (`GNCharacter` has
   only walking, no `EPhysicalSurface`), and three surfaces absent: WetAsphalt, WoodPlank,
   StandingWater. **Honestly: 18 of 75 = 24 %.** ⛔ The old text said "forty percent" — that was
   an arithmetic error, not a changed measurement. *Not re-derived this pass.*
6. ✅ ~~**Both SFX 12-channel masters are 10/12 digitally empty.**~~ **FIXED, and measured both
   before and after.** The pre-fix `A8_resplit\A8_24bit` masters do have exactly channels 3–12
   empty; the `A8fix_2026-09-30` 16-bit and 24-bit re-renders have **0 of 12 empty** and no
   channel bit-identical to ch1 (full-file scan, 2026-12-09), and so do the top-level 16-bit
   archive masters. **"Stop shipping 7.1" is still right, for the endpoint reason, not this
   one:** §1.0 makes the 12-channel files archive-only, and §1.3 makes binaural/HRTF stereo the
   only mode that places **and** spatializes a sound. ⛔ Do not re-open it as "the engine forbids
   7.1": UE 5.9 supports 7.1 output; the 2-channel endpoint decides this.
7. **The rain beds are a stopgap, not a master.** 10–12 s beds repeat **30–50× per 6-minute
   night** (`MANIFEST.md:207`, the SFX lane's own words). Synthesis removed the licence blocker;
   it did not do the sound-design task. ✅ **Loudness is no longer the open half for music** —
   the 12 cues pass effective-loudness 12/12 (§1.0c) — but the **rain beds' own integrated
   loudness has not been measured**, and the three replacement candidates are **selected,
   awaiting owner approval** (ROADMAP `:653`; the P2-11 decision is parked). The four Sangam
   tracks are **NO and quarantined**, not replacement candidates.
8. ✅ ~~**A real contradiction: the GDD says 8 real minutes to 06:00 but `RealSecondsPerGameHour
   = 60.0f` ⇒ 6 minutes.**~~ **RESOLVED 2026-12-08 by owner ruling #3: the night is EIGHT — 80 s
   per game hour, 480 s total** — and the code matches: `RealSecondsPerGameHour = 80.0f`
   (`GrandpaNightGameMode.h:517`, working tree 2026-12-09). Any bed or cue length budgeted to
   6 minutes is 25 % short, not 25 % long. The old citation `GDD.md:44` was a heading, not the
   sentence; the contradiction was real and is now closed by the owner, not by re-reading.
9. **Cross-fade decision at the level boundary.** Park and factory beds are both 86 s and
   same-key-family, so a hard cut is likely to be audible
   (`Research/music_generation_2026-09-28.md:334-336`). **No receipt this pass — still open.**
10. **Music licence rows in `AUDIO_SOURCES.md`.** The SFX/ambience registry now reads **44 YES /
    7 NO / 0 open REPLACE / 3 replacement-selected-pending-swap** (`AUDIO_SOURCES.md:117-125`,
    re-read 2026-12-09). The 12 music cues' licence basis is the MIT ledger in
    `Research/music_generation_2026-09-28.md` §5; whether the 12 per-file rows have been added
    to `AUDIO_SOURCES.md` is **UNVERIFIED this pass** — the registry sections re-read are
    SFX/ambience only.
