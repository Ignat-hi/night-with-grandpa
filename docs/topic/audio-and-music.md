# Audio and music

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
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
could emit was the voice pack, via `UGNVoiceSubsystem::PlayVoiceLine` (`GNVoiceSubsystem.cpp:541` in
the worktree; `:537` at HEAD `b0cb55e`), which builds a `USoundWaveProcedural` itself
(`NewObject<USoundWaveProcedural>` at `:615`). Of the 22 voice lines, exactly **4** had a
hard-coded trigger (`GNThreat.cpp:1562,1567,1573,1578`, dispatched through
`Voice->PlayVoiceLine(Line)` at `:1590`; the old `:371,376,382,387` are folded-log lines now).

**Therefore the 61 non-voice files (49 SFX + 12 music) were unreachable from the engine, and 18
of the 22 voice lines were unreachable too.** A coverage matrix that scores "is a file present?"
measures the wrong thing. `Research/audio_coverage_gap_2026-09-28.md` scores both: *is the file
present* **and** *can the game reach it*.

### 0.1 ✅ The per-beat gap is CLOSED — the per-beat wiring now exists

**61 clips are imported and playing** (`Content\Audio\SFX\` 49 + `Content\Audio\Music\` 12,
matching `registry=61 clips`). At runtime the log shows beds starting
(`music bed clip='MUS_Chase_1' … started=1`), stingers firing, and voice lines playing
(`voice=EGNVoiceLineId::Grandpa01 played=1`). `no-UGNAudioDirector` is **0** in the live log.

> ⚠ **`played=1` is a return code, not audibility.** Exactly **one** line has been proven
> playable; a log even carries **`audible=0` alongside `played=1`**. Do not promote `played=1`
> to "audible" — a human has still not listened. The wiring is closed; the listening is not.

**Why the 28.09 grep was a *sampling* error, not a wrong answer:** it swept
`Source\GrandpaNight\*.cpp` and `…\Character\*.cpp` only. The director that does the playing
lives elsewhere. **A grep that does not cover the code that grew the feature will report zero
forever, and a zero here looks exactly like a hard architectural fact.**

## 1. What UE 5.8.3 can and cannot do — three closed answers

> These are **closed, not TODO.** Reopening them wastes a pass.
> `Research/audio_integration_gap_2026-09-27.md`, `Research/rt_audio_3d_ue58_2026-09-27.md`.

| Impossible | Evidence | What it means for us |
|---|---|---|
| **7.1.4 (12 channels)** | `EAudioSpeakers` has **8** members and **no height speaker at all** — which is exactly 7.1, i.e. **UE 5.8 supports 7.1 *output*.** The cap is a statement about what the enum can *address*, not a refusal. ⛔ **CORRECTED 2026-10-05: "the engine refuses it / the enum caps `SPEAKER_Count`" was the WRONG CAUSE.** | The 7.1.4 goal is unreachable **on this machine**, because the output path is 2 channels and the platform mixer downmixes (§1.0) — **not in principle, and not for want of a plugin.** **RETRACTED as a goal.** |
| **24-bit multichannel** | `SoundWave.cpp:1812-1817` — `if (Bits != 16) return false;` | 24 bits are rejected. Mix in 24, **export in 16**. |
| **Choosing a 2.0 / 5.1 / 7.1 output layout** | `Runtime/Windows/AudioMixerXAudio2/Private/AudioMixerPlatformXAudio2.cpp:621` — `OutInfo.NumChannels = FMath::Clamp((int32)WaveFormatEx->nChannels, 2, 8)`, the channel count is read **from the OS device**; the comment at `:624-625` says XAudio2 does the conversion | **No cvar, no ini key, no property exists on this path.** A menu row reading "output layout: 2.0 / 5.1 / 7.1" would be a lie in a project that already shipped four dead cvars. The honest row is **"Open Windows sound settings."** |

**The only formats the engine accepts:** mono, stereo, or **8-channel 7.1** at 48 kHz / 16-bit.
The multichannel test is an exact equality
(`check(ChannelOffsets.Num() == SPEAKER_Count)`, `SoundWave.cpp:1822-1823`), so 6-channel and
2-channel files do not import as multichannel `USoundWave` **at all**.

### 1.0 ⛔ 7.1.4 is not "unconfigured" — it is IMPOSSIBLE, and the endpoint is the reason

⛔ **The reason was wrong until 2026-10-05, and the fix matters because a wrong reason invites a
wrong fix.** It is **not** that the engine refuses 7.1: **`EAudioSpeakers` has 8 members with no
height speaker, which is exactly 7.1, so UE 5.8 supports 7.1 *output*.** 7.1.4 is 12 channels,
and 12 channels are unreachable **because the platform mixer downmixes to an endpoint that only
carries 2** — a property of this machine's audio device, not of the engine.

**The reason is measured, and it is on this machine:** the Windows render endpoint is
**2 channels**.
`_staging\build\art_pass_park_capture.log:2446` —
`FAudioMixerWasapiRenderStream::InitializeHardware audio mixer requested num channels: 2, Wasapi
render stream hardware supports num channels: 2`, and `:2448` `FAudioMixerWasapi initialized:
SampleRate=48000 NumChannels=2 NumDirectOutChannels=0 bIsAggregateDevice=0`.

**Therefore the honest deliverable is binaural / HRTF STEREO** — and §1.3 gives a **stronger**
reason for that than "7.1.4 is impossible": **Steam Audio's binaural path REQUIRES a 2-channel
output, and multichannel sources in UE are 2D-only.** HRTF stereo is therefore the only mode in
which a sound is **both placed in space and spatialized**; a 7.1 source would be placed but not
spatialized. Not "7.1.4 later" — the output path this machine has cannot carry 12 channels.

⛔ **The 44 real 12-channel WAVs are therefore ARCHIVE-ONLY.** They are the source masters and
they must be kept, but they cannot reach this machine's output and must never be described as a
7.1.4 deliverable. Shipping them as the mix is a false claim in the audio, not a config gap.

### 1.0b Which mastered tree ships, and why `Mastered_714` must not be used

**`Audio\Mastered_dcfix` is the shipped tree. `Audio\Mastered_714` is rejected** — measured, not
preferred:

1. **Stereo, and this is the decisive one.** `Mastered_714` is **155/155 files MONO**. The music
   sources are natively stereo, so 714 **mono-folds all 12 music cues** — an irreversible
   regression of 596 s of source music. `Mastered_dcfix` keeps all 12 stereo.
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
— a different asset class (`Audio\Mastered_714\Voice\`, archive-only 12-channel masters, not in
`Content\Audio\`) — and there was **no clipping anywhere**. Note the internal incoherence of the
old claim: −4 dBTP true peak is *under* the ceiling, so "breach −4 dBTP" could not describe a file
that is also described as clipping. Receipt for the retraction is the same `W6_RECEIPT.md:78-80`.

### 1.1 `AudioMaxChannels=32` — one half of a **minimum**, and the other half was 8

`DefaultEngine.ini:22` `AudioMaxChannels=32` (worktree; the old `:26` is `ReverbPlugin=Resonance Audio`), and **32 is correct and stays**. It is a limit on simultaneous
**voices**, not a channel layout: `WindowsTargetSettings.h:96-99` — *"The max number of channels
(**voices**) to limit for this platform"*; `AudioMixerTypes.h:73` — *"(simultaneous voices)"*.

⛔ **BUT IT IS NOT, BY ITSELF, THE CAP YOU GET. That line is one half of a minimum.**
`WindowsTargetSettings.h:97`: *"The max channels used will be the minimum of this value and the
global audio quality settings"* — and the global quality setting is
`[/script/Engine.AudioSettings] +QualityLevels … MaxChannels` at **`DefaultEngine.ini:649`**
(`+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)` in the worktree; `:620` is now a
comment). **The value at `:649` decides the effective cap.**

> ⛔ **RETRACTED 2026-10-03 — "Conclusion: 32 stays. No action." was WRONG, and the earlier
> framing "re-raised to 32 on 25.09, settled" was wrong for the same reason.** `MaxChannels=8`
> **was still in the file** at `:620`, and it overrode the platform 32: `GameUserSettings.cpp:552-553`
> applies the quality level's `MaxChannels` as the live cap, so **effective = min(32, 8) = 8**.
> `GNAudioDirector` plans **20 voices** against that effective 8, and `AudioDevice.cpp:4286-4287`
> culls the oldest voice **with no log line at all** — so footsteps dropped silently.
>
> ✅ **FIXED in `2249ad2`:** `DefaultEngine.ini:649` reads
> `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)` (worktree; the `:654` this note
> used to cite is a comment line, and the file was 21 lines shorter pre-`fb47eef`). `:22
> AudioMaxChannels=32` was
> **deliberately left untouched** — it is the *minimum* of the two, so lowering it would only lower
> the ceiling. The corrected statement now lives in `GNAudioDirector.h:84-93`, which no longer
> claims the cap "can never be the thing that silently eats a footstep" on the strength of the 32
> alone. **Lesson: `32` and `8` agreeing numerically is not the same as them meaning the same
> thing, and reading one of them is not reading the system.**

> ⛔ **The instruction "raise `AudioMaxChannels` 8 → 96" in `Research/audio_execution_plan.md` is
> still WRONG and must not be executed.** 96 next to `MaxChannels=96` is a category error: mixing
> a voice cap with a device channel count. The fix belonged at `:620`, not `:26`, and it is now
> `32`.

### 1.2 3D audio is already on, and the toggle is one cvar

On disk: `DefaultEngine.ini:24` `SpatializationPlugin=Resonance Audio`, `:26`
`ReverbPlugin=Resonance Audio` (worktree). ⛔ **`bSpatializeAllSources=True` is NOT a setting in
this file** — the string occurs exactly once, inside a comment at `:598` that lists non-properties;
the `:471` this section used to cite is an unrelated comment ("debug override a menu could outrank
would be useless"). The old `:28`/`:30` pointers were `OcclusionPlugin` comments.

**The "3D audio" toggle is the single cvar `au.AllowAudioSpatialization`**
(`Engine/Source/Runtime/Engine/Private/Audio.cpp:76`), and it is **re-read on the audio thread
every buffer** (`AudioMixerSource.cpp:2161`, `:2311`) — so a menu can toggle it live, with no
restart and no device re-initialisation.

⚠ **Grey the row out if `FAudioDevice::IsSpatializationPluginEnabled()` returned false** — or you
get a dead switch, exactly like the four this project already has.

⛔ **Occlusion is EXPLICITLY OFF, by code, on both play paths** — this is a decision recorded in
the source, not a plugin that failed to load: `GNAudioDirector.cpp:2424`
`Settings.bEnableOcclusion = false;` and `:2434` the same, with the in-file comment at `:2433`
*"No occlusion path exists to enable."* `:2423` sets `bSpatialize = false` on the non-spatial
path and `:2432` `true` on the spatial one, so spatialisation is per-source while **occlusion is
uniformly absent**. (Worktree pointers; the old `:1765`/`:1775`/`:1774`/`:1764`/`:1773` were
pre-5.9 and the `:1765` line is now unrelated `music one-shot REFUSED` text.) Do not attribute silence-through-walls to Resonance Audio misconfiguration.

> ⚠ **Correction to a recurring misreading of `au.itd.SetHeadWidth`.** The claim "it is consumed
> as a *radius*" is **wrong**: the cvar's own doc string says *"head width from ear to ear, in
> centimeters"*, and the code divides it by two **correctly** —
> `HeadRadius = (HeadWidthCVar / 100.0f) * 0.5f`. The real problem is the **value**: the default
> `34.0f` gives a 17 cm radius against a psychoacoustic ~8.75 cm.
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
`developer.nvidia.com/rtx-kit`, lists **14** RTX technologies and **no audio one**; the UE 5.8
release notes have **0** matches for `RTX Audio`, `spatializ`, `binaural`,
`HRTF`. The only NVIDIA audio SDK is Maxine AFX, and it is declared *"for **broadcast** use
cases"* with explicit "use outside these scenarios is officially unsupported."

**The nearest real thing is Steam Audio**, and its core is already on this machine:
`Engine\Source\ThirdParty\libPhonon\` (Steam Audio **2.0.17**; `phonon.dll` /
`RadeonRays.dll` / `GPUUtilities.dll` / `tanrt64.dll` in
`Engine\Binaries\ThirdParty\Phonon\Win64\`). Current Valve build: **Apache 2.0, no account**.
⚠ **Epic's bundled copy must not be shipped** — it labels itself *"Steam Audio (Deprecated)"*
and `LibPhonon.tps` says *"Custom agreement between Valve/Epic"*. If taken, use the zip from
Valve.

✅ **And this is not merely "the nearest available thing" — it is a hard technical requirement,
and it is the STRONGER argument for stereo in §1.0:** **Steam Audio's binaural output REQUIRES a
2-channel output device**, and **multichannel sources in UE are 2D-only** (they are never passed
through a spatialiser). So HRTF stereo is the **only** mode in which a sound is simultaneously
**placed** in the world and **spatialized**. Prefer it to a 7.1 layout not because 7.1.4 is
impossible, but because 7.1 would place the sound and drop the spatialisation.

## 2. What is on disk

| Lane | Path | Count | Format | Written |
|---|---|---:|---|---|
| **SFX / ambience** | `Audio\Generated\` | **49 `.wav`** | 48 kHz / 16-bit / mono PCM | 27.09 03:23 |
| **Music + stingers** | `Audio\Music\` | **12 `.wav`** | 48 kHz / **24-bit** / stereo PCM | 28.09 07:36 |
| **Voice** | `Audio\Voice\` | **44 `.wav`** | PCM fmt=1, 48 kHz, 16-bit, 1 ch | 13.09 |
| Voice backup | `Audio\Voice\silero_backup\` | 44 `.wav` | — | 13.09 |
| **REAPER masters** | `Audio\Rendered\` | 4 folds: 7.1 / 5.1 / 2.0 / binaural | 48 kHz / 16-bit, all **−4.00 dBTP** | — |
| **In `Content/`** | `Content\Audio\` | **61** | 49 SFX + 12 music | 29.09 |

> ✅ **30 of 30 REAPER projects are rendered, not 23 of 30.** The "23/30" figure was a day stale
> and is retired. **But the achievement is smaller than the count suggests:** **both SFX
> 12-channel masters have 10 of 12 channels digitally empty** — i.e. the 7.1 deliverable is
> effectively a narrower mix wearing a 12-channel file. "30/30 rendered" answers *did the
> renders run*; it does not answer *is the multichannel content there*. Both questions, both
> answers, kept.

**The 44 voice WAVs are verified by RIFF decode: 16-bit / mono / 48 kHz**, 22 ids × RU/EN, all
reachable via `PlayVoiceLine`. ⛔ **The model label is wrong — see §6.**

⛔ **`E:\GNight\Audio\Voice_Upgrade\` does not exist.** Not empty, not partial — the directory is
not on disk. No `.tools` script references it. **Status: absent, not mid-flight.** Every
evaluation of that lane has to be re-run from zero.

**49 synthesised SFX** = 6 loopers, 2 thunder, 18 footsteps (3 surfaces × 6), 11 props,
4 stingers, 8 Grandpa layers. Synthesis is **pure arithmetic**: no sample, no download, no
purchase (`Audio/Generated/MANIFEST.md`, generator `_staging/audio/gen_audio.py`).

### 2.1 Loop construction, and what "loop point" means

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

`Research/music_generation_2026-09-28.md` is the full report. One model, one pin:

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

**All 12 files are 48 kHz / 24-bit / stereo lossless WAV**, 171 683 088 B total, `is_silent =
False` for every one. Every cue used a **fixed seed** (`1979010N`); four cues were generated
twice and landed on byte-identical filenames, so reproduction is tested rather than assumed.

⚠ **The three `CS_*` cutscene bed filenames are invented** — plausible names derived from
`GDD.md` §11's one-line descriptions, not transcriptions of authored cue names. Rename freely
when the cutscenes get authored.

> 🚨 **NAME COLLISION, resolved 2026-09-30 — read this before touching either.** `GDD.md` §11
> names three cutscenes `CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE`. Three assets matching those
> names exist — but at **4.0–8.2 MB** and living in **`Content\Audio\Music\`** (mirrored in
> `Audio_Lossy\Music\`): `CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`, `CS_FINALE_Escape_Dawn`.
> **Those are these music beds, not sequences.** The actual cutscene sequences are three
> different, much smaller assets in `Content\GrandpaNight\Cutscenes\` — `CS_01_Gate` (17 699 B),
> `CS_02_Factory` (17 842 B), `CS_03_Dawn` (17 815 B) — named after the three *phases*, not
> GDD's beat names. **Nine `CS_*` files exist across three groups. A glob on `CS_*` returns the
> beds, the sequences and the lossy copies together and tells you nothing about which is which.**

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
  there is no clipping anywhere.** Receipt `_staging\W6_RECEIPT.md:74-80`; see §1.0c.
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
names beginning `EVIDENCE_…` **so they can be seen rather than hunted for**.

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
- ⛔ **The −4 dBFS ceiling is testable and holds.** `"unverifiable"` in `AUDIO_MASTERING.md:236`
  is no longer true.

## 5. Format reality of the raw FLACs

STREAMINFO headers in `Audio/Raw/` were read directly:

| File | Actual format | Duration |
|---|---|---|
| `RainStorm_Night_Poland.flac` | **44 100 Hz / 2 ch / 16 bit** | 280.08 s |
| `RainOnBlinds_16min.flac` | **96 000 Hz** / 2 ch / 24 bit | 983.11 s |
| `PuddleSplash_60s.flac` | 48 000 Hz / 2 ch / 24 bit | 60.00 s |
| `Sangam … 01 Inclement (Intro).flac` | **44 100 Hz / 2 ch / 16 bit** | 108.17 s |
| `Sangam … 02 Broken Town.flac` | **44 100 Hz / 2 ch / 16 bit** | 293.20 s |
| `Sangam … 05 Motorway Mist.flac` | **44 100 Hz / 2 ch / 16 bit** | 231.94 s |
| `Sangam … 06 Signals Over Town.flac` | **44 100 Hz / 2 ch / 16 bit** | 154.64 s |

**"All FLAC lossless 48 kHz / 24 bit" is wrong on 5 files of 7**, with one unexpectedly at
96 kHz. "Lossless" is true **only** for the 44 voice lines, which stream from disk as PCM
and are never imported into UE (file header `GNVoiceSubsystem.cpp:2` — *"Streams WAVs from disk via
USoundWaveProcedural, drives subtitles"*; `LoadPcmFromDisk` at `:494`; the old `:25` is `// Helpers`)
— ⛔ and they are **VoxCPM2, not
XTTS**, so the "XTTS voice lines" phrasing throughout the project is retracted (§6).

`DefaultEngine.ini:707` is now `DefaultAudioCompressionType=PCM` (lossless), switched from
`RADAudio` (lossy) on 26.09 (worktree; `:500` is a DLSS "FG PRESET B" comment). `:36`
`bResampleForDevice=False` — **the engine will not
resample for you.**

⛔ **RETRACTED 2026-12-07: there is no `AudioMixerMaxChannels` in `DefaultEngine.ini` at all —
0 hits in the whole file.** The entire `[/script/AudioMixer.AudioMixerSettings]` section was
removed, and the removal note sits at `:710-716`: `UAudioMixerSettings` has 0 hits across the
engine tree, so all four keys were discarded; the sample rate, buffer frame size and channel count
are set for real in `[/Script/WindowsTargetPlatform.WindowsTargetSettings]` (`AudioSampleRate`,
`AudioCallbackBufferFrameSize`, `AudioMaxChannels=32` at `:22`) and in the `QualityLevels` entry
at `:649`. The old `:506` reading and the "do not fix it to 12" advice were about a line that no
longer exists.

## 6. Voice

44 lines, 22 lines × RU/EN, 48 kHz PCM_16 mono, 138.4 s total. Full pipeline:
`Audio/Voice/TTS_REPORT.md`.

> ⛔ **RETRACTED 2026-09-30 — the model is VoxCPM2, not XTTS-v2.** Established by **SHA256** on
> the delivered files, not inferred. Every "XTTS-v2" in the project is now suspect, and the
> sharpest consequence is not technical: **the licence verdict in §6 and in
> `licensing-and-provenance.md` was derived from the `coqui/XTTS-v2` model card. If the model
> was never XTTS, that licence analysis is derived from a card for software that did not
> produce these files, and must be redone against the actual model's licence.** That
> re-verification is an open licence item, not a settled non-commercial fact. Do not write
> "CPML" next to these 44 files again until someone has read the real model card.

Two layers as originally built: **Silero** as the base timbres and guaranteed fallback (all 44
preserved in `silero_backup\`), then voice cloning of each character/language voice from a fixed
Silero reference clip for consistent identity. Speeds: Grandpa 0.85, Ignat 1.0, Grandma 1.0.

**QA was real, not asserted:** every file checked for duration vs syllable count, RMS, and
clipping; then an **ASR audit** (whisper-small on CUDA) transcribed all 44 — text similarity
≥ 0.85 for 41/42 checkable files. The two interjection lines ("Tsss…" / "Shhh…") cannot be
ASR-scored; the RU hush was verified as a single sustained fricative by envelope shape instead.
3 initially bad files (hallucinated repeats, wrong words) were regenerated via
temperature/speed/reference sweeps until they passed. **Result: 44/44 final files shipped, and
0 needed the Silero fallback** — the "XTTS-v2" label attached to that result is retracted above.

> `v4_en` **no longer exists** in the official Silero `models.yml` — the EN set is
> `v3_en` (119 speakers `en_0..en_117`).
> Also: the old repo `snakers4/silero-tts` is gone/private; the entrypoint lives in
> `snakers4/silero-models`, on branch `master` **not** `main`.

## 7. Open items

1. ✅ ~~**Import audio into `Content/`**~~ **DONE 29.09.** 61 clips imported and playing
   (49 SFX + 12 music). The original list — 4 MetaSound · ~84 SoundWave · 4 ReverbEffect ·
   4-8 AudioVolume · 6 SoundClass · 5 Submix · 1 SoundMix · 3 Attenuation — is largely the
   61 that shipped; the sub-mix and AudioVolume scaffolding is the part not visibly confirmed.

   > ⛔ **The "4 MetaSound" in that count are ORPHANS. "Not written yet" is the wrong reading —
   > they exist and nothing plays them.** MEASURED against the four files
   > (`Content\Audio\MetaSound\MS_GN_{Footstep,Whisper,Stinger,Ambience}.uasset`, all 29.09 20:31):
   > **ZERO of the plan's 8 parameter slots bound** (7 distinct names; `Research/audio_execution_plan.md:63-68` — the "11" this line carried was never in the plan), **1 of 6 footstep waves bound**, **ZERO C++
   > references**, **ZERO level references**.
   >
   > ⚠ **The header's "MetaSound families" sentence was CUT (`GNAudioDirector.h:35-41`)** — it invented a consumer that does not exist. What remains true: the four assets are orphans and nothing plays them, which is why this reads as shipped.
2. ✅ ~~**Wire playback.**~~ **DONE — see §0.1.** The wiring exists and the engine emits beds,
   stingers and voice lines. **Nobody has listened**, so musical quality remains §3.2's open
   question and not a wiring one.
3. ⛔ **Re-verify the voice licence against the real model (VoxCPM2), not `coqui/XTTS-v2`.**
   This is now the top open item in this file, and it is a release blocker, not a sound issue.
4. **Re-verify the voice suite — it has never run.** 16 of the 85 declared automation tests are
   rooted `GrandpaNight.*` and silently skipped; **8 of them are the voice tests**
   (`GNSubtitleTests.cpp`) and 8 are the audio-director tests. The 44 files were verified by
   **RIFF decode and a human read of the source**, which is not the same as the suite passing.
   `build-and-toolchain.md` §1.2.
5. **The step matrix is incomplete.** The plan asks 5 surfaces × 5 states × ≥3 variants = 75+;
   there are **3 surfaces × 6 variants, with no state axis** (`GNCharacter` has only walking,
   no `EPhysicalSurface`). Three surfaces are absent entirely: WetAsphalt, WoodPlank,
   StandingWater. **Honestly: 18 of 75, forty percent.**
6. **Both SFX 12-channel masters are 10/12 digitally empty.** 30/30 projects rendered, and the
   7.1 deliverable is a narrower mix in a 12-channel wrapper. Re-fold or stop shipping 7.1.
   ⛔ **And "stop shipping 7.1" is no longer a preference — §1.0 makes it arithmetic.** The render
   endpoint is 2 channels and the platform mixer downmixes, so **the
   12-channel WAVs are ARCHIVE-ONLY masters and binaural/HRTF stereo is the deliverable** — and §1.3
   makes stereo the *only* mode that places **and** spatializes a sound. Do not
   re-open this as a mix question. ⛔ And do not re-open it as a "the engine forbids 7.1" question
   either: UE 5.8 supports 7.1 output; it is the 2-channel endpoint that decides this.
7. **The rain beds are a stopgap, not a master.** 10–12 s beds repeat **30–50× per 6-minute
   night** (`MANIFEST.md:207`, the SFX lane's own words). Synthesis removes the licence blocker,
   not the sound-design task. LUFS is unmeasured.
8. **A real contradiction, unresolved:** the GDD says the night is 8 real minutes to 06:00
   (`GDD.md:49`), but `RealSecondsPerGameHour = 60.0f` (`GrandpaNightGameMode.h:446` in the worktree; `:416` at HEAD; the old `:320` is a park-y-span comment) ⇒
   **6 real minutes**. Any bed or music length budgeted to 8 minutes is 25% long. **Reported,
   not guessed** — this needs an LO ruling.
   ⛔ The citation was `GDD.md:44`, which is a heading, not the sentence. Re-derived 30.09.
9. **Cross-fade decision at the level boundary.** Park and factory beds are both 86 s and
   same-key-family, so a hard cut is likely to be audible
   (`Research/music_generation_2026-09-28.md:334-336`).
10. **Add 12 rows to `AUDIO_SOURCES.md`**, one per music file, per `SFX_SOURCING_PLAN.md` §6.
    The licence basis is the MIT ledger in `music_generation_2026-09-28.md` §5.
