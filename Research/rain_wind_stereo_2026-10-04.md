# Rain, wind, and the mono question — three gaps measured

**Lane:** read-only analysis, 2026-10-04. No build, no editor, no test run, no existing file modified.
**Scope:** the three gaps a previous lane flagged in `Research/reverb_rain_wind_gap_2026-10-04.md` —
(1) every bed is mono, (2) there is no per-level rain, (3) `Rain_Heavy_Loop.wav` is an orphan — plus
the design for the cheapest decisive audibility measurement.

**Read but not written:** `AUDIO_SOURCES.md`, `.tools/audio/build_audio_sources.py` (owned by another lane).

---

## 0. THE ANSWER FIRST — the beds need re-**mixing**, not re-**rendering**, and no code

**A stereo bed requires neither a generator re-run nor a code change.** The runtime pipeline is already
stereo end to end, the project already owns an 8→2 binaural fold and already attaches it to the master
submix, and the endpoint is 2 channels. The only artefact that does not exist yet is a **decorrelated
L/R pair per bed**, and that is a REAPER render, not a synthesis.

Four independent measurements carry that:

| # | Measurement | Consequence |
|---|---|---|
| 1 | `ParsePcmWav` accepts **1–8 channels** — `GNAudioDirector.cpp:96` *"Parses a PCM WAV, accepting 16- or 24-bit, 1-8 channels."*, `:165` `OutChannels = static_cast<int32>(ReadU16Le(Q));`, and `:1606` `Voice.Wave->NumChannels = Clip->Channels;` | A 2-channel WAV dropped into `Audio/Generated/` and given a `GClipTable` row plays stereo **today**. Nothing reads a hard-coded 1. |
| 2 | The 12 music cues are **already 2-channel** and already play — `GNAudioDirector.cpp:320-321` registers `MUS_Ambient_Park` / `MUS_Ambient_Factory`, and `Audio\Music\PCM16\CS_INTRO_Arrival.wav` parses as `ch=2 Hz=48000 Bits=16 Dur_s=60` (this session). | "The engine cannot take stereo" is false here, in this subsystem, on this build. |
| 3 | The project **already owns the 8→2 fold**: `GNAudioDirector.cpp:394` `const bool bOutputStageAttached = UGNSpatialDownmixLibrary::AttachToMasterSubmix(nullptr);` inside `Initialize`, and `GNSpatialDownmix.cpp:66-68` is the matrix — `{ChL,ChR,1.0f}, {ChLs,ChRs,0.70710678f}, {ChLb,ChRb,0.5f}` plus LFE handling. `:494` `CachedOutChannels = FMath::Clamp(FMath::Min(ModeWidth, DeviceChannels), 1, FGNDownmixMatrix::MaxChannels);` | A 2-channel source passes through the fold untouched. The machinery that *would* handle 8 already exists and is live. |
| 4 | The beds are **non-spatial by construction** — `:733-734` passes `/*bDry2D*/ true`, which drives `:1646` `Component.bAllowSpatialization = !bDry2D;` (→ false) and `:1722` `ApplySpatialAttenuation(Component, bDry2D ? 0.0f : FalloffCm);` (→ 0.0f) which hits `:1822` `Settings.bSpatialize = false;`. | Stereo passes **bit-for-bit** to the 2-channel endpoint. There is no HRTF panning to fight. |

### ⛔ The mono was a decision against the wrong ceiling — and it is documented as one

`Audio/Generated/MANIFEST.md:10`, the format contract the generator was built against:

> | `SPEAKER_Count = 8`, no height speakers | `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` | 7.1.4 / 12-channel is not representable. **Nothing here exceeds mono.** |

That reasoning is **true and irrelevant**. The constraint it names is a ceiling of **8**. The machine has
**2**. Choosing `1` is a safe answer to "may not exceed 8", but "may not exceed 8" was never the question —
and a bed that is *under*-shaped for the endpoint is the opposite failure from a 7.1.4 master that is
*over*-shaped for it.

### ⛔ CORRECTION to the inherited brief: the "44 twelve-channel voice WAVs" is a CONFLATION OF TWO 44s

Measured over all **473** WAVs under `Audio\` with a bounds-checked chunk walker (**473 parsed, 0 errors**):

```
ch=1  n=336      ch=2  n=53      ch=6  n=19      ch=8  n=21      ch=12  n=44
```

There are exactly **44** twelve-channel WAVs. **None of them is a voice line.** They are REAPER route
probes and three 7.1.4 **bus masters**, each duplicated across six render folders:

```
Audio\Rendered\GN_MUSIC_MASTER_ARCHIVE_12CH_48k_16b.wav
Audio\Rendered\GN_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav
Audio\Rendered\GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_16b.wav
Audio\REAPER\_probes\gn_bed_7_1_4_0-40s.wav          (and 4 more probes)
Audio\REAPER\_renders\*, Audio\REAPER\_verify_tp\*, Audio\Rendered\A6_*, A8_*, A8fix_*
```

The actual voice files are **mono**: `Audio\Voice\grandma_01_en.wav` → `ch=1 Hz=48000 Bits=16 Dur_s=3.118`.
Corroborated independently by `Config/DefaultEngine.ini:614-615`:

> `; and MaxChannels.` / `; --- MetaSound's documented output formats top out at 7.1. 12-channel 7.1.4 lives` / `; as the REAPER archive master in Audio/Rendered/; the engine consumes 8.`

**So the beds and the archive masters are opposite failures, and that is why they are a different case:**

| | Shape | Endpoint is 2 ch | Verdict |
|---|---|---|---|
| 44 × `*_MASTER_ARCHIVE_12CH_*` | 12 ch | can **never** carry it | **Right shape for a 7.1.4 delivery, wrong shape for this machine.** Archive-only is correct. |
| 6 ambience beds | 1 ch | carries it natively, half-unused | **Right shape, wrong width.** Needs 2, gets 1. |

**And HRTF is not a channel count.** `GDD.md:155`, in full:

> **Спатиализация (текущая конфигурация — бинаальная, не 7.1.4):** `SpatializationPlugin=Resonance Audio` + `bSpatializeAllSources=True` + `ReverbPlugin=Resonance Audio`. Это **наушничный HRTF**, который даунмиксит в 7.1.4. Объёмный дождь как 8-канальный ambiences bed с HRTF — **проектная цель** (`Research/audio_execution_plan.md`), в контенте не подтверждён. **7.1.4 и HRTF взаимоисключающие** — старый текст утверждал и то, и другое в соседних строках.

Two things follow. The GDD **already corrected its own target to binaural** in the same sentence that asks
for 8 channels, and states plainly *"в контенте не подтверждён"* (unconfirmed in content). And the
project's answer to binaural is `GNSpatialDownmix`, not a per-source HRTF panner — `:380-385` says why:

> `// GNSpatialDownmix is a submix effect: a binaural fold for headphones, an` / `// LFE-managed matrix fold for speakers, and a bypass when the device is` / `// already surround. … a per-voice panner cannot, because the fold has to` / `// happen after the mixer has summed the bus.`

### ⛔ Do NOT "fix" this by turning spatialisation on for the beds

`bAllowSpatialization=true` + `Settings.bSpatialize=true` would make a rain bed a **point source with an
HRTF panner attached** — a raindrop you can localise. That is the opposite of a diffuse blanket. The beds
being `bDry2D` is **correct as it stands**; only the file width is wrong.

ⓘ `bIsUISound` is also set on them (`:1710` `Component.bIsUISound = bDry2D;`) and it is **not** a
reverb or spatialisation flag. `GNAudioDirector.cpp:1671-1687` retracts that claim with the engine header
quoted at `AudioComponent.h:222-224` (*"Whether or not this sound plays when the game is paused in the UI"*)
and seven consumer sites, none of them reverb. What it actually buys the beds is at `:1706-1709`:

> `// WHAT bIsUISound = true ACTUALLY DOES to these beds, which is worth knowing` / `// and is plausibly wanted: they keep playing and keep updating while the game` / `// is paused, they survive a UI-sound teardown, and they ignore global pitch` / `// scale - so a pause-menu pitch change will not detune the rain.`

Keep it. It is load-bearing for the pause menu and it costs nothing here.

### ⛔ Do NOT cite `DefaultEngine.ini:471` as the spatialisation setting

`GDAudioDirector.cpp:1652-1669` retracts that claim and **the retraction is correct** — verified against
the config this session (898 lines):

- `:471` is `; exactly this reason, choosing by provenance at GameUserSettings.cpp:1174:` — a comment about
  HDR/DLSS cvar write precedence.
- `bSpatializeAllSources` occurs **once** in the whole file, at `:603`, and that occurrence is inside
  `:600-605`, a comment listing properties that are **not** properties of `UAudioSettings`.

The live settings are `:28 SpatializationPlugin=Resonance Audio` and `:30 ReverbPlugin=Resonance Audio`
(plus `:23 AudioSampleRate=48000`, `:26 AudioMaxChannels=32`, `:40 bResampleForDevice=False`,
`:654 +QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)`).

⛔ **`bResampleForDevice=False` at `:40`** (not `:504` — `MANIFEST.md:14` cites `:23,35,36,504`, and `:504`
is `; --- DLSS Frame Generation ---`). That flag is load-bearing for §3: **a 96 kHz source cannot be fed to
this mixer and resampled.**

---

## 1. The state mix, verified and quoted in full

### 1.1 The six beds are registered looped — `GNAudioDirector.cpp:252-260`

```cpp
	const FGNClipEntry GClipTable[] =
	{
		// --- 6 looping ambience beds (MANIFEST.md §1, all PASS) ---
		{ TEXT("Park_Ambience"),       true, EGNClipLane::Generated },
		{ TEXT("Rain_Bed_Medium"),     true, EGNClipLane::Generated },
		{ TEXT("Rain_Bed_Heavy"),      true, EGNClipLane::Generated },
		{ TEXT("Wind_Bed_Low"),        true, EGNClipLane::Generated },
		{ TEXT("Wind_Bed_Gusty"),      true, EGNClipLane::Generated },
		{ TEXT("Factory_RoomTone"),    true, EGNClipLane::Generated },
```

The `true` is **not** a loop flag on the sound — it is `FGNClipEntry::bLooped`, and `:241-243` says what
it means:

> `// bLooped marks the six circular beds from MANIFEST.md §1. They are built` / `// on a circular timeline and every one of them passes the seam test, which` / `// is what makes a sample-exact re-queue loop inaudible.`

### 1.2 The full mix table — `GNAudioDirector.cpp:565-626`, quoted

```cpp
	switch (State)
	{
	case EGNThreatAudioState::Wander:
		// Quiet park night. Park_Ambience already carries rain (MANIFEST.md §2:
		// "rain + city blanket + 2 synthesised crow calls"), so the Rain channel
		// holds it instead of layering a second rain bed under it.
		OutMix.Channel[0] = { ParkAmbience, -6.0f };
		OutMix.Channel[1] = { WindLow,      -9.0f };
		OutMix.Channel[2] = { NAME_None,     0.0f };
		break;

	case EGNThreatAudioState::Stalk:
		…
		OutMix.Channel[0] = { RainMedium,   -5.0f };
		OutMix.Channel[1] = { WindLow,      -6.0f };
		OutMix.Channel[2] = { RoomTone,    -12.0f };
		…
		OutMix.StingerId = FName(TEXT("Stinger_Approach"));
		OutMix.StingerGainDb = -4.0f;
		break;

	case EGNThreatAudioState::Charge:
		OutMix.Channel[0] = { RainHeavy,   -3.0f };
		OutMix.Channel[1] = { WindGusty,   -5.0f };
		OutMix.Channel[2] = { RoomTone,   -14.0f };
		…
		OutMix.StingerId = FName(TEXT("Stinger_Whisper"));
		OutMix.StingerGainDb = -8.0f;
		break;

	case EGNThreatAudioState::Attack:
		OutMix.Channel[0] = { RainHeavy,    0.0f };
		OutMix.Channel[1] = { WindGusty,   -2.0f };
		OutMix.Channel[2] = { RoomTone,   -12.0f };
		…
		OutMix.StingerId = FName(TEXT("Stinger_Jumpscare"));
		OutMix.StingerGainDb = 0.0f;
		break;

	case EGNThreatAudioState::Retreat:
		…
		OutMix.Channel[0] = { ParkAmbience,  -8.0f };
		OutMix.Channel[1] = { WindLow,      -12.0f };
		OutMix.Channel[2] = { RoomTone,      -8.0f };
		break;

	default:
		break;
	}
```

| State | rain (ch 0) | wind (ch 1) | room (ch 2) | stinger on entry | summed RMS |
|---|---|---|---|---|---|
| **Wander** | `Park_Ambience` −6.0 | `Wind_Bed_Low` −9.0 | — | — | **−37.3 dBFS** |
| **Stalk** | `Rain_Bed_Medium` −5.0 | `Wind_Bed_Low` −6.0 | `Factory_RoomTone` −12.0 | `Stinger_Approach` −4.0 | **−35.9 dBFS** |
| **Charge** | `Rain_Bed_Heavy` −3.0 | `Wind_Bed_Gusty` −5.0 | `Factory_RoomTone` −14.0 | `Stinger_Whisper` −8.0 | **−30.6 dBFS** |
| **Attack** | `Rain_Bed_Heavy` **0.0** | `Wind_Bed_Gusty` −2.0 | `Factory_RoomTone` −12.0 | `Stinger_Jumpscare` 0.0 | **−27.6 dBFS** |
| **Retreat** | `Park_Ambience` −8.0 | `Wind_Bed_Low` −12.0 | `Factory_RoomTone` −8.0 | — | **−37.7 dBFS** |

The five RMS figures are `:552-559`, verbatim, and `:562-564` is explicit that they are **RMS-derived, not
LUFS**:

> `// A ~10 dB arc from patrol to lunge, and the two "he has gone" states sit` / `// back at the bottom. These are RMS-derived, not LUFS: MANIFEST.md §7 is` / `// explicit that BS.1770-4 was never measured for this batch, so the plan's` / `// LUFS targets stay UNVERIFIED and must not be quoted as met.`

**The three summed figures are reproducible from the WAVs and I reproduced all six inputs** (§2 table):
Park −33.64, RainMed −36.00, RainHvy −29.98, WindLow −32.19, WindGusty −29.60, Room −33.99, exactly the
numbers `:552-559` and `Tests/GNAudioDirectorTests.cpp:632-637` assert.

### 1.3 Transition behaviour

- **Crossfade length: 2.5 s**, `GNAudioDirector.h:794 float CrossfadeSeconds = 2.5f;` (music: `:839 MusicCrossfadeSeconds = 4.0f;`).
- **Clip unchanged → only the fader moves.** `SetChannelClip` (`:722-723`) does
  `Channel.Incoming.Component->AdjustVolume(CrossfadeSeconds, GNDirectorPrivate::DbToLinear(GainDb), EAudioFaderCurve::SCurve);`
  on an `S` curve. This is the `Charge → Attack` case: same three clips, levels only.
- **Clip changed → `RetireChannel` then a fresh start.** `:731` `RetireChannel(Channel);` →
  `:760` `Channel.Incoming.Component->FadeOut(CrossfadeSeconds, 0.0f, EAudioFaderCurve::SCurve);` →
  `:733-734` `StartClipOnVoice(Channel.Incoming, ClipId, GainDb, 1.0f, /*bLooped*/ true, /*bDry2D*/ true, CrossfadeSeconds, …)`.
- **The loop is a re-queue, not a loop flag.** `PumpVoiceLoop` (`:800-835`): `:801` returns unless
  `Voice.bLooped`; `:823-824` refills only when
  `Voice.Wave->GetAvailableAudioByteCount() < BytesPerSecond(Clip.SampleRate, Clip.Channels)`; `:834`
  `Voice.Wave->QueueAudio(Clip.Pcm.GetData(), Clip.Pcm.Num());`. `:829-833` says why the engine's own
  underflow delegate is rejected:

  > `// WHY NOT USoundWaveProcedural::OnSoundWaveProceduralUnderflow` / `// The engine ships exactly this delegate for the job` / `// (SoundWaveProcedural.h:92-93) and then warns against using it: at` / `// SoundWaveProcedural.cpp:96-97, "this delegate may or may not fire inline` / `// here. If you need to gaurantee that the audio will be filled, don't use this` / `// delegate function" [sic].`

- **⛔ There was a real level bug here, and it is fixed.** `:700-714` documents that the trim used to be
  written through `SetVolumeMultiplier`, which *multiplies* the fader (`ActiveSound.cpp:1788-1790`), so a
  retained bed landed at `(old + new) dB`. Measured consequence: *"the loudest state of the arc played at
  −31.4 dBFS instead of the documented −27.6 — the jumpscare mix, 3.8 dB under."* `:721` now pins
  `SetVolumeMultiplier(1.0f)`. **Anyone re-deriving the expected −27.6 must use the current code, not this
  paragraph's history.**

### 1.4 What the three channels are for — and a wrong inherited line number

⛔ **The previous lane's `:2267` for the three channels is WRONG.** `GNAudioDirector.cpp:2267` is a comment
inside `UpdateListener`:

```
2267: 	//   ViewLocation = AudioListenerComponent->GetComponentLocation()
```

The three channel names are at **`:2325`**, and the enum they index is in the header:

```cpp
GNAudioDirector.cpp:2325
	const TCHAR* ChannelNames[] = { TEXT("rain"), TEXT("wind"), TEXT("room") };
```

```cpp
GNAudioDirector.h:210
/** The three concurrent ambience channels. Indexes into BedChannels. */
GNAudioDirector.h:211
enum class EGNAmbienceChannel : uint8
GNAudioDirector.h:213
	/** Rain / outdoor blanket. */
GNAudioDirector.h:214
	Rain,
GNAudioDirector.h:215
	/** Wind. */
GNAudioDirector.h:216
	Wind,
GNAudioDirector.h:217
	/** Room tone / interior hum. */
GNAudioDirector.h:218
	Room,
GNAudioDirector.h:219
	Count
```

| Index | Enum | Role, per the header | The single space-specific clip in the set |
|---|---|---|---|
| 0 | `Rain` | "Rain / outdoor blanket" | none — holds `Park_Ambience` at Wander/Retreat, `Rain_Bed_*` at Stalk/Charge/Attack |
| 1 | `Wind` | "Wind" | none |
| 2 | `Room` | "Room tone / interior hum" | **`Factory_RoomTone`** — the only bed that belongs to one space |

The backing array is `GNAudioDirector.h:1049`
`FGNChannelTarget Channel[static_cast<uint8>(EGNAmbienceChannel::Count)];`, sized at `:373`
`BedChannels.SetNum(static_cast<uint8>(EGNAmbienceChannel::Count));`.

---

## 2. The mono problem, quantified

### 2.1 Measured headers — every figure from parsed bytes, not from a doc

Parser: bounds-checked RIFF chunk walker over `[System.IO.File]::ReadAllBytes`; peak and RMS computed on
the int16 PCM actually on disk. Positive controls in §2.3.

| Bed | Bytes | Ch | Hz | Bits | Duration | Frames | Peak dBFS | RMS dBFS | `smpl` chunk | Loops? |
|---|---|---|---|---|---|---|---|---|---|---|
| `Park_Ambience.wav` | 1 152 044 | **1** | 48 000 | 16 | **12.000 s** | 576 000 | −13.00 | **−33.64** | **absent** | re-queue |
| `Rain_Bed_Medium.wav` | 960 044 | **1** | 48 000 | 16 | **10.000 s** | 480 000 | −14.00 | **−36.00** | **absent** | re-queue |
| `Rain_Bed_Heavy.wav` | 1 056 044 | **1** | 48 000 | 16 | **11.000 s** | 528 000 | −11.00 | **−29.98** | **absent** | re-queue |
| `Wind_Bed_Low.wav` | 1 152 044 | **1** | 48 000 | 16 | **12.000 s** | 576 000 | −19.00 | **−32.19** | **absent** | re-queue |
| `Wind_Bed_Gusty.wav` | 960 044 | **1** | 48 000 | 16 | **10.000 s** | 480 000 | −16.00 | **−29.60** | **absent** | re-queue |
| `Factory_RoomTone.wav` | 864 044 | **1** | 48 000 | 16 | **9.000 s** | 432 000 | −26.00 | **−33.99** | **absent** | re-queue |

Every one is `Chunks = fmt ,data` — **no `smpl`, no `cue`, nothing after `data`.**

**All six RMS figures match `Audio/Generated/MANIFEST.md:60-65` to two decimal places**, and all six peaks
match exactly. The generator that produced them is `Audio/Generated/MANIFEST.md:3`
`E:\GNight\_staging\audio\gen_audio.py`, re-run for the spatial pass at
`_staging\audio\spatial\gen_spatial.py:1308-1336` (`"rain_heavy", "diffuse", loop="Rain_Bed_Heavy.wav"` etc.).

### 2.2 What changes if each becomes stereo — the three routes, adjudicated

| Route | Needed? | Cost | Verdict |
|---|---|---|---|
| **Re-render from the generator** (`.tools/audio/build_audio_sources.py` / `gen_audio.py` / `gen_spatial.py`) | **NO** | days, and it owns the source-of-truth files another lane holds | The generator is not what limits width. `MANIFEST.md:10` limited it to mono **by choice**. Widening it to 2 is a one-constant change *if* you want synthesised stereo — but synthesised stereo means writing a decorrelator, which is the same DSP as route 2. |
| **REAPER re-render** | **YES — this is the route** | ~30 min for 6 files | A mono noise bed → decorrelated L/R is: take the mono, apply a **short delay + gain trim** to one channel (12–25 ms, the standard decorrelation distance), optionally a high-pass on one side. This is what `.rpp` already contains the beds for — `Audio\REAPER\_a8\A8_SFX_B2_STEREO_16b_2ch.rpp:1613` already names `Rain_Heavy_Loop.wav` on a **stereo** SFX-B2 project. **The stereo projects exist; the beds were never rendered into them.** |
| **Let UE spatialize the mono** | **NO** | 1 flag | `bAllowSpatialization=true` would make a rain bed a point source with an HRTF panner — wrong for a diffuse blanket, and it is deliberately off (`:1646`, `:1822`). Also, the project's own binaural answer is a **post-mix submix fold** (`:380-385`), which a mono source cannot benefit from — there are no separate L/R feeds to fold. |

**The cheapest honest option, ranked:**

1. **L=R upmix (free, and worth saying plainly: it buys nothing audible).** Duplicating the mono channel
   produces a file that is stereo in format and a phantom centre in fact — identical to what the endpoint
   does with mono today, *plus* 3 dB of extra power in the incoherent sum, which must be trimmed or the
   `:552-559` figures all move. **Do not do this and call it a fix.** It converts a measurement into a
   different measurement.
2. **Decorrelated stereo via REAPER (the real fix).** ~30 min. Yields genuine L/R width, needs a −3 dB
   trim per channel to preserve the `:552-559` RMS arc, and **changes nothing in C++**.
3. **Synthesised stereo in the generator.** Same DSP, worse iteration loop, and it churns files another
   lane owns.

**And the honest caveat that no route removes:** a stereo bed on a 2-channel endpoint is a wider image,
**not** a spatialised one. The GDD's HRTF ask (`GDD.md:155`) is served by `GNSpatialDownmix`, which is
already attached — for *point* sources. A rain blanket has no position to spatialise. **Decorrelation is
the correct target for a bed, and the 8-channel bed was never the right instrument for it.**

### 2.3 Positive controls — a zero is worthless without them

Every instrument used in this note was proven on a known-positive control **first**, in this order:

| # | Claim | Control | Result |
|---|---|---|---|
| 1 | The 6 beds' peak/RMS | `MANIFEST.md:60-65` holds six published figures | **6/6 exact to 2 dp.** Peak and RMS both. |
| 2 | The 6 beds' durations and bytes | `MANIFEST.md:39-44` seam table (`10.00 / 11.00 / 12.00 / 10.00 / 9.00 / 12.00` s) | **6/6 exact**, and byte counts match. |
| 3 | **`smpl` detection works** | Crafted a RIFF/WAVE carrying a 36-byte `smpl` chunk, ran the **same walker** | `smpl_detected=True`; a control without it → `False`. **So the 0/473 zero is real.** |
| 4 | **Channel-count detection works** | `Audio\Music\PCM16\CS_INTRO_Arrival.wav` (known stereo) and a crafted 2-ch file | `ch=2` on both. **So "all 6 beds are mono" is a real reading, not a parser stuck at 1.** |
| 5 | The `Rain_Heavy_Loop` figures | `Research/sfx_batch2_2026-09-28.md:298` (`−9.50` peak, `−24.19` RMS, `15.000` s) | **exact match** on all three. |
| 6 | The FLAC headers (§3.3) | `GDD.md:161-163` publishes all three | `RainStorm_Night_Poland` 44 100/2/16/280.08 ✓ · `RainOnBlinds_16min` 96 000/2/24/983.11 ✓ · `PuddleSplash_60s` 48 000/2/24/60.00 ✓ |
| 7 | **"No weather system"** | The same scan returns **7** hits for `weather|downpour|precipitation|rainfall|storm` | **The instrument fires.** All 7 are comments/strings, no system. |

⛔ **A bug I found in my own instrument, recorded because it nearly produced a false zero.** The first
version of the chunk walker had no overrun guard. It produced `MethodException … cannot convert … "2"` on
the *second* pass and a clean-looking `CH12_COUNT=0` on the third — a fabricated zero produced by a
crash, i.e. exactly the failure mode `AGENTS.md` §2.5 warns about. The hardened walker (`$sz -lt 0` and
`$pos+8+$sz -le $b.Length` checked **before** any dereference, plus a 64-chunk guard and a per-file
try/catch) reports **473 scanned / 473 parsed OK / 0 errors** and is the version every number above comes
from. **Also note: PowerShell parses `$b[$si+12]` as `$b[$si] + 12`, not `$b[($si+12)]`** — that one
produced a 68 Hz sample rate and a divide-by-zero before the parentheses went in.

---

## 3. Per-level rain — the seam, and what each level should sound like

### 3.1 The seam: the director is handed nothing about the level, and it is asking to be

Measured, not inherited:

- **`GNAudioDirector.cpp` and `GNAudioDirector.h`: 0 hits** for `GetMapName|MapName|LevelName|L_ParkNight|L_FactoryNight|L_TowerNight|L_HomeDawn|GetCurrentLevelName|CurrentLevel`.
  The single hit is a comment, `GNAudioDirector.h:57`:
  `// transition: L_ParkNight -> L_FactoryNight is a phase change mid-night, and a`
- **`GrandpaNightGameMode.cpp` resolves the level name in exactly two places, neither of them audio:**
  - `:333 const FString ThisLevel = UGameplayStatics::GetCurrentLevelName(this, true);` — inside `PresentMainMenu()`, feeding `ShouldPresentMainMenu` (`:283-322`) to decide whether the front end comes up.
  - `:1911` — a log line about threat spawn.
- **`Initialize` runs once.** `:394` is inside `Initialize` (one-time pool sizing at `:373-376`, `RandStream.Initialize` at `:418`). **There is no per-level hook at all.**

⛔ **And the seam is already the right shape, for a documented reason.** `GNAudioDirector.h:55-61`:

> `// WHY A GameInstanceSubsystem AND NOT A WorldSubsystem` / `// The director is the ambience bed, and the bed must survive a level` / `// transition: L_ParkNight -> L_FactoryNight is a phase change mid-night, and a` / `// world subsystem would drop every bed and re-load 6 MB of PCM on the seam.`

So the director **deliberately** outlives the level change. It just never learns the new one. The seam is a
single call, not a refactor.

### 3.2 ⛔ The discriminator already exists, and it is NOT the level

The project already ships **two** per-space ambience cues — `MUS_Ambient_Park` (`GNAudioPlayMap.cpp:89`)
and `MUS_Ambient_Factory` (`GNAudioPlayMap.cpp:193`), both registered at `GNAudioDirector.cpp:320-321`. So
per-space ambience is a solved problem here.

⛔ **But they are selected by narrative beat, not by map name.** They are two rows in the same
`EGNBeatCue` table; nothing reads the level to choose between them. Meanwhile the **six beds do not
participate in that table at all** — they are driven exclusively by `EGNThreatAudioState` via
`BuildStateMix`.

**So the honest seam is: `EGNBeatCue` is the existing per-context discriminator, and the beds are outside
it.** Two ways in, and the second is better:

| Option | Shape | Cost |
|---|---|---|
| A. `SetLevelAmbience(FName)` from the GameMode's `BeginPlay`, feeding a second `BuildStateMix`-shaped table keyed on the level name the GameMode **already computes** at `:333` | one new table + one call | small, but invents a **second** owner of "which space am I in" — the exact mistake `GrandpaNightGameMode.cpp:298-304` refuses: *"The list is passed in rather than read here ON PURPOSE. Deciding what a night level is belongs to `UGNMenuSystem` … A second list written in this file would be a second owner of the same fact, which is the mistake this project has shipped four times with cvars."* |
| **B. Put the beds in `GNAudioPlayMap` as beat rows**, beside `MUS_Ambient_Park`/`MUS_Ambient_Factory` | no new owner; reuses the table that already carries the per-space music | the beds would then need to move out of `BuildStateMix`'s exclusive control, which is a **real** change to the threat-state arc — the beds' levels are the arc. **Recommend against as a first move**, but it is where the design wants to end up. |

### 3.3 ⛔ New source audio is needed — and the obvious source is a LICENCE TRAP

**There are already three stereo rain/water recordings on disk.** Measured from their FLAC STREAMINFO:

| File | Rate | Ch | Bit | Duration |
|---|---|---|---|---|
| `Audio\Raw\RainStorm_Night_Poland.flac` | 44 100 Hz | **2** | 16 | 280.08 s |
| `Audio\Raw\RainOnBlinds_16min.flac` | 96 000 Hz | **2** | 24 | 983.11 s |
| `Audio\Raw\PuddleSplash_60s.flac` | 48 000 Hz | **2** | 24 | 60.00 s |

⛔ **All three are `REPLACE` — provenance UNKNOWN, and therefore unusable.** `AUDIO_SOURCES.md:207`:

> `| RainStorm_Night_Poland.flac | … | UNKNOWN. Encoder vendor string only, no user comments, no licence. Contradicts GDD.md:83 ('all source tracks FLAC 48/24') on both rate and depth. | **REPLACE** | Re-acquire as freesound CC0, or self-record. 44.1k/16 is the weakest asset of the three ambience beds (16-bit + 44.1 kHz + no provenance). |`

`Research/ASSET_LICENSING_DECISION.md:323` gives the SHA256 and the verdict, and `:329` is the honest
failure: *"The filenames are English descriptive labels, not source handles … that is a filename, not
provenance, and I will not launder it into a citation."* Per `AGENTS.md` §2.6, the licence is read
**before** the asset is inserted.

⛔ **A second, independent blocker:** `RainOnBlinds_16min.flac` is 96 kHz and
`Config/DefaultEngine.ini:40 bResampleForDevice=False`. It cannot be fed to this mixer.

⛘ **And the beds' own generator is the compliant route.** `Audio/Generated/MANIFEST.md:4`:
`Zero purchases, zero downloads, zero samples - every sample below is generated by arithmetic.`
Synthesising the missing spaces **from arithmetic** keeps the licence position clean and needs no new
provenance at all. `MANIFEST.md:20-26` already documents the recipe the beds were built with (circular
timeline, exact-length circular FFT convolution, wrapped one-shots, integer-cycle LFOs) — **that recipe is
reusable verbatim for a new space.** It is also regression-tested: `MANIFEST.md:46`, *"inject… two holes …
into every bed. All 6 as-built files are accepted and all 12 injected holes are rejected, every run."*

### 3.4 What each level should sound like — the fiction first

`GDD.md:77-79`, quoted:

> **77:** `- **Фаза 1 — «Чёрный пруд» (парк, ночь, дождь).** Игнат должен пересечь ночной парк от остановки до дома бабушки. Дед уже вышел на свой обход. Укрытия: кусты, беседка, туалет, карусель. Свет фонарика на дальней дистанции пугает Деда (отступает), в упор — бесит (мгновенный рывок = смерть). Дожить до «дошёл до подъезда».`
>
> **78:** `- **Фаза 2 — «Кожзавод №4» (заброшенный завод).` Игнат бежит внутрь, потому что дверь подъезда не открывается, **а дождь стал ливнем**. Завод — где дед работал полвека сапожником. Внутри: станки, кожа, сушка, бочки, цеха. Дед меняет тактику: меньше ходит, больше **слушает стоя** — и рывками. Укрытия: под столами, в шкафах, за стеллажами. Фонарик тут почти бесполезен (всё отражается в лужах и маскирует) — приходится идти на слух. Дожить до рассвета 6:00 на втором этаже сушильного цеха.`
>
> **79:** `- **Фаза 3 — «Утро» (финал).` Рассвет сквозь окна цеха. Дед останавливается на пороге, снимает кепку, и на секунду это снова просто старик, который шёл проверять карусели. Он уходит в дождь. Игнат остаётся. Титры.`

⛔ **And the GDD already names the per-space rain design, in §5 — `GDD.md:156`:**

> `- **RT Audio DSP:** непрерывная передача дождя через Convolution Reverb (импульсы «**парк под ливнем**», «**железный цех**») … **сами импульсы и цепочка — не подтверждены**.`

Two named impulse spaces: **park under downpour** and **iron shop**. Neither impulse exists. The project
has 9 `RE_GN_*` reverb assets (`RE_GN_Park_Outdoor`, `RE_GN_Factory_Hall`, …) but no rain impulse — and
`GNAudioDirector.h:43-49` records why routing one is **not** a source-side flag at all:

> `// ⛔ CONSEQUENCE FOR THE MIX, and it is the same defect class as the retracted` / `// bIsUISound note … Reverb reaches a mix through the` / `// LISTENER's interior settings, resolved by position in` / `// FAudioDevice::UpdateAudioVolumeEffects (AudioDevice.cpp:4923-4939), not through` / `// anything a source sets for itself.`

Per level:

| Level | GDD says | What ships today | What it should be | New source audio? |
|---|---|---|---|---|
| **`L_ParkNight`** | `:77` park, night, rain; `:72` *"Каждую дождливую ночь"* | `Park_Ambience` −6 (carries rain + city blanket + 2 crows, `MANIFEST.md:65`) + `Wind_Bed_Low` −9. **Correct.** | Keep. This is the reference space. | **No** |
| **`L_FactoryNight`** | `:78` *"дождь стал ливнем"*; inside a leather factory with drying rooms (`:78` сушка) | ⛔ **the park's rain.** `Factory_RoomTone` appears at Stalk/Charge/Attack/Retreat — but as a *room tone* under *outdoor rain*, which is the contradiction. A leather factory with drying rooms should not sound like a park. | Rain **on sheet metal and skylights**, heard from inside: the downpour becomes a *roof* sound (the GDD's own «дождь барабанит по крыше»), plus the drying-room machinery hum as the dominant bed. The existing `Rain_Bed_Heavy` is the right *intensity*, wrong *material*. | **Yes** — one factory rain-on-roof bed. `Factory_RoomTone` already exists and can stay as the room layer. |
| **`L_TowerNight`** | `:204` (mirrors `GDD.md:159`) — *"дождь барабанит по крыше — вся башня гудит"* | ⛔ **nothing level-specific.** And `GNAudioPlayMap.cpp:211-214` is blunt about it: *"NO TOWER INTERIOR BED EXISTS. «дождь барабанит по крыше — вся башня гудит» is the phase's defining acoustic and there is no file for it. Row 17 of the matrix, **HIGH**. Reusing the park bed here would lie about the level, so the row is honest and silent."* | Rain on a **steel water-tower roof**, resonating in the shaft — the one place where a *resonant* rain is right, and the only bed that should sound metallic. Closest existing relative: `Factory_RoomTone` (50 Hz hum + harmonics, `MANIFEST.md:64`) is the wrong pitch but the right idea. | **Yes** — one tower bed. **This is the third gap flagged in passing, and the source file already holds the place open.** |
| **`L_HomeDawn`** | `:79` dawn through the factory windows; `:208` *"дом защищает Игната знакомыми звуками"* | ⛔ **nothing.** `GNAudioPlayMap.cpp:224-227`: *"NO DOMESTIC AMBIENCE OF ANY KIND EXISTS. «дом защищает Игната знакомыми звуками» — an entire phase with no sonic identity. Row 20, **HIGH**."* | **Rain must be dying, not playing.** `:227` of `GDD.md` asks the finale to *"дождь стихает"* — the rain recedes and the credits take over. A dawn bed is quiet rain on glass, no wind, and the first birds. **The arc inverts.** | **Yes** — one dawn/glass bed. ⛔ Note `L_HomeDawn` is not a phase the brief assigns rain to; confirm with the owner before building it. |

**Does the existing 6 re-mix per level? No, and it should not.** Two of the four (tower, home) have **no
bed at all**, and `GNAudioPlayMap.cpp:213` states the project's own position on faking it: *"Reusing the
park bed here would lie about the level."* A **level gain offset on the existing 6** is a legitimate cheap
first move (see §6 step 3) but it cannot invent a tower.

---

## 4. `Rain_Heavy_Loop.wav` — a file named `_Loop` that cannot loop

### 4.1 Both halves confirmed

**Absent from `GClipTable`.** The rain rows are `GNAudioDirector.cpp:256-257`
(`Rain_Bed_Medium`, `Rain_Bed_Heavy`). A repo-wide search for `Rain_Heavy_Loop` returns **0 hits in
`Source\`, `Config\` and `.tools\`** — no C++, no ini, no python. The string's only C++-adjacent home is
`GNCutsceneReceiver.cpp:597`, an error message listing the routable ids, which does not contain it.

**No `smpl` chunk.** Measured: `Chunks = fmt ,data`, 1 440 044 B, `ch=1 Hz=48000 Bits=16`,
**15.000 s**, **720 000 frames**, peak **−9.50 dBFS**, RMS **−24.19 dBFS** — the last three matching
`Research/sfx_batch2_2026-09-28.md:298` exactly. The `smpl` detector is proven on a crafted positive
control (§2.3 control 3), so this zero is real. Its `_master24\Rain_Heavy_Loop.wav` sibling is 2 160 044 B.

**It is not a UE asset either.** `Content\Audio\SFX\` holds `Rain_Bed_Heavy.uasset` and no
`Rain_Heavy_Loop.uasset`. The name survives only in REAPER projects (`Audio\REAPER\*.rpp`, ~30 of them)
and in `Audio\Generated\SFX_Batch2\_kinds.json:20` — `"Rain_Heavy_Loop.wav": "loop"`.

⚠️ **It is 15 s, not 9–12 s** — outside the range of the six beds, which is independent evidence it is a
different artefact rather than a seventh bed. And `Research\sfx_batch2_2026-09-28.md:407` already flagged
the repetition problem: *"`Rain_Heavy_Loop` is 15 s, so it still repeats"* — **over a minute of the same
15 s** in a night where the beds re-queue at 9–12 s.

### 4.2 The three options, adjudicated

| Option | Cost | What it proves | Verdict |
|---|---|---|---|
| **Add it to `GClipTable` with a re-queue loop like the others** | ~5 lines + a `MANIFEST.md` seam row | nothing new — it is a 15 s cut of the same material as `Rain_Bed_Heavy` (11 s). Adds a second heavy-rain bed at a *worse* loop period, and needs the seam test `MANIFEST.md:37-44` run on it or the project ships an audible hole. | **NO.** Duplicates an existing bed and makes the loop worse. |
| **Rename to drop `_Loop`** | 1 rename + 30 REAPER project references | nothing — the name is not the defect | **NO.** Cosmetic. It would be renaming a file that still cannot loop. |
| **Delete it** | 1 file, and the `.reapeaks` sibling | removes the lie from the asset list | **YES.** |

**Recommendation: delete `Rain_Heavy_Loop.wav`, its `_master24\` sibling, and its `.reapeaks`.**

The reasoning is `AGENTS.md` §2.6: *"No greyboxes, no TODO stubs, no dead code in shipped content."* A file
named `_Loop` that cannot loop is a **false claim in the asset list** — the same defect class as the
`_Loop` suffix on a clip with no `smpl` chunk. And `AGENTS.md`'s own citation discipline applies: a
document that says "6 looping beds" while a seventh file advertises itself as a loop is a document the next
reader will get wrong.

⚠️ **One caveat, and it is a real design loss, not a nit.** `Research\sfx_batch2_2026-09-28.md:298` rates
it **`Rain_Heavy_Loop | 15.000 | LOOP | −9.50 | −24.19 | … 330 droplets/s, 4 whole-field gusts at 3.75 s,
34 fat drops, low sheet-gust layer, 3-cycle drift, 2 rumbles`** — it is the **densest** rain in the batch,
and it has **2 rumbles**, i.e. the only file with any thunder content. Deleting it discards the one rain
asset that could seed the unreachable-thunder problem (§6 step 5).

**So: delete it from the shipping tree, and archive it under `Audio\QUARANTINE_NONSHIPPABLE\`** (that
folder already exists) rather than destroying it. That removes the lie from the asset list **without**
throwing away the densest rain in the project. **That is the recommendation.**

---

## 5. The audibility test — cheapest decisive measurement, positive control first

### 5.1 What has to be true, and what cannot be checked from a log

`AGENTS.md` §4 is blunt: *"⚠ `played=1` is the log's own claim — **a human has still not listened**; do not
call audio 'verified' on a log field alone."* Correct, and the log cannot be improved: `:2031` sets
`Voice.ClipId` only after the wave starts, and `:1935-1936` notes `StartClipOnVoice` is the only caller of
`QueueAudio`. `started=1` proves the FIFO was filled. It does not prove a sample reached a speaker.

**What a WASAPI loopback tap proves, precisely:** that samples written to the **render endpoint** left the
process. It taps after `bIsUISound`, after the master submix, and after the project's own 8→2 fold
(`GNSpatialDownmix`). **It therefore proves endpoint delivery and NOT reverb** — the 13 placed
`AudioVolume`s are resolved per **listener** (`AudioDevice.cpp:4923-4939`, quoted at
`GNAudioDirector.h:44-46`), and whether the player listener ever enters one is `UNVERIFIED` (`:1702-1704`).
Loopback says nothing about it. Say so in the writeup or the receipt will be over-read.

### 5.2 The tool

**Primary: NAudio's `WasapiLoopbackCapture`, driven from PowerShell 7.** It is the only option that needs
no new runtime, writes a **WAV directly** (so the exact parser in §2.1 re-analyses it with no new code), and
is the class built for this.

```powershell
# _staging/loopback_probe.ps1   (PROPOSED — not written; this lane is read-only)
Install-Package NAudio -ErrorAction Stop | Out-Null      # or: #r "nuget: NAudio, 2.2.1"
$out = 'E:\GNight\_staging\audio_audible\loopback_<tag>.wav'
$cap = New-Object NAudio.Wave.WasapiLoopbackCapture
$cap.WaveFormat = [NAudio.Wave.WaveFormat]::new(48000, 16, 2)
$cap.StartRecording(); Start-Sleep -Seconds 12; $cap.StopRecording()
$cap.SaveToWaveFile($out)
```

**Fallback: `pip install soundcard`** → `sc.get_microphone(speaker=sc.default_speaker(), include_loopback=True).recorder(samplerate=48000, channels=2)`.
Returns a NumPy float array; `numpy 2.5.3` is already in `.tools\mp-venv`.

⛔ **Do not use `sounddevice` — it is installed (`sounddevice-0.5.6.dist-info`) and it will not work.**
It wraps PortAudio, whose public API exposes no WASAPI loopback flag; it captures the microphone or fails.
*(Reasoning from the API shape; not executed here, so mark it **UNVERIFIED until tried** — but do not
spend the run on it.)*

⛔ **Do not use a REAPER master render.** `reaper_render_project` renders *REAPER's* mix. UE is not routed
into REAPER, so the rain is not in it. REAPER 7 **is** installed (`C:\Program Files\REAPER (x64)`), which
makes this a tempting and total dead end.

### 5.3 The three-stage protocol — and the positive control goes FIRST

**Stage 0 — POSITIVE CONTROL, before the editor is ever opened.** Start the loopback, then play
`Audio\Generated\Stinger_Jumpscare.wav` through the OS (PowerShell `System.Media.SoundPlayer`):

```powershell
(New-Object System.Media.SoundPlayer 'E:\GNight\Audio\Generated\Stinger_Jumpscare.wav').PlaySync()
```

Measured this session, and matching `GNAudioDirector.cpp:607-609` exactly:

> `// normalised on measured true peak rather than sample peak: -6.49 dBFS` / `// sample but -1.50 dBTP (MANIFEST.md §4), i.e. it is already mix-safe` / `// with 0.50 dB of margin under the -1 dBTP budget.`

| | value | source |
|---|---|---|
| duration | **0.780 s** | measured |
| channels | **1** | measured |
| **sample peak** | **−6.49 dBFS** | measured — matches `:607` |
| RMS | −12.86 dBFS | measured |

**Accept: peak within ±0.5 dB of −6.49.** If Stage 0 is silent or reads noise floor, **the instrument is
broken and every later number is unreadable — stop there.** This is the whole reason the control is first,
and it costs 12 seconds.

⛔ **`−1.50 dBTP` will NOT appear in the capture, and its absence is not a failure.** True peak is a
**16×-oversampled ideal-sinc** measurement (`MANIFEST.md:52`) and **cannot be derived from a WAV header**.
The loopback reads **sample** peak ≈ −6.5 dBFS. If a −1.50 figure is required, oversample the capture the
way `MANIFEST.md` §3 describes; do not expect it by default.

**Stage 1 — SENSITIVITY PROBE (free, and it is the one most people skip).** Capture 12 s of UE in PIE at
**Wander**, before any threat. `:552` predicts **−37.3 dBFS**. This measures the **room's own noise floor**
and it decides whether Stage 2 is even readable. **If Wander reads ≈ −37.3, the floor is below −40 dBFS
and the instrument resolves the 9.7 dB Wander↔Attack spread. If Wander reads at the floor, only Attack is
measurable** — say so rather than reporting a null.

**Stage 2 — THE TEST.** Capture 12 s at **Attack**. `:558` predicts **−27.6 dBFS** summed RMS, with a
−6.5 dBFS sample-peak frame during the 0.78 s `Stinger_Jumpscare` and **peak ≤ −11 dBFS** in bed-only
frames (`Rain_Bed_Heavy` is the loudest bed at −11.00 dBFS, `:61`).

⚠️ **The robust claim is the RATIO, not the absolute.** The endpoint's own volume, any Windows
communications ducking, and the master submix all sit between the voice and the tap. A systematic offset is
expected and harmless. **−27.6 minus −37.3 = 9.7 dB** survives all of them; either absolute number alone does
not.

⚠️ **Use the current code.** `:708-714` records that the pre-fix build played Attack at **−31.4 dBFS**
because the trim double-counted. **−31.4 is the bug's fingerprint. If the capture reads ≈ −31.4, the
regression is back** — that is a bonus test for free.

### 5.4 Output files

| Path | Contents |
|---|---|
| `_staging\audio_audible\loopback_<tag>.wav` | the raw 48 kHz/16-bit/2-ch capture |
| `_staging\audio_audible\loopback_<tag>.json` | peak / RMS / per-channel RMS / **L-R correlation** / noise-floor estimate / measured window |

**`<tag>`:** `ctl_stinger`, `wander`, `attack`. Written to `_staging\` (gitignored — **`AGENTS.md` §4.1:
"a render nobody committed is a render that did not happen."** If the receipt is to survive, commit the
three JSONs to `Research\evidence\`.)

---

## 6. Ranked plan — cheapest first

| # | Action | Cost | Proves |
|---|---|---|---|
| **1** | **Stage-0 loopback control** (§5.3): play `Stinger_Jumpscare.wav`, loopback-capture, check −6.49 dBFS. **No editor, no build, no game.** | **~15 min** (one `Install-Package` + one script) | **Whether the instrument works at all.** Until this passes, every other audio claim on this page is unfalsifiable. Do it before anything else. |
| **2** | **Fix the `Rain_Heavy_Loop` lie** (§4.2): move it, its `_master24\` sibling and its `.reapeaks` to `Audio\QUARANTINE_NONSHIPPABLE\`. | **~5 min**, 1 lane | That the asset list stops advertising a loop that cannot loop. **Do not delete** — it holds the only 2-rumble rain in the project (§4.2). |
| **3** | **Level gain offsets, not new beds.** Add a per-level dB trim to the existing 6, driven from the level name the GameMode **already computes** at `:333`. | ~30 min, ~15 lines | **Whether the Factory sounding like the park is a *mixing* problem or a *material* problem.** If a −6 dB rain trim in the Factory makes it stop feeling like a park, §3.4's new beds are less urgent than it looks. **Measure before building** — this is the cheapest thing that could shrink step 5. |
| **4** | **Decorrelate the 6 beds to stereo in REAPER** (§2.2). The stereo SFX-B2 projects already exist (`Audio\REAPER\_a8\A8_SFX_B2_STEREO_16b_2ch.rpp`); the beds were simply never rendered into them. −3 dB per channel to preserve the `:552-559` arc. | **~30 min**, 6 files, **zero C++** (§0 measurements 1–4) | That **mono was the only thing between the beds and a wide image** — the sharpest open question on this page, and it is answered without touching `GNAudioDirector`. Re-run the `MANIFEST.md:37-44` seam table on each new file and keep `:46`'s regression test green. |
| **5** | **Level-1 + Level-2 captures** (§5.3 Stages 1–2) in PIE on `L_ParkNight`. | ~30 min, needs the editor | That the `:558` **−27.6 dBFS** arc is real, that Wander↔Attack is a resolvable **9.7 dB**, and for free whether the `:708-714` −31.4 dBFS regression is back. **Must come after step 1.** |
| **6** | **`Factory_RoomTone` gets a factory rain.** One new bed from `gen_spatial.py` by arithmetic (licence-clean per `MANIFEST.md:4`), reusing the circular-timeline recipe at `MANIFEST.md:20-26`. | ~2 h incl. the seam test | That a leather factory with drying rooms can sound like one. Closes the `GDD.md:78` «дождь стал ливнем» half. |
| **7** | **`L_TowerNight` bed.** `GNAudioPlayMap.cpp:211-216` holds the row open and honest: *"NO TOWER INTERIOR BED EXISTS … Row 17 of the matrix, HIGH."* | ~2 h | `GDD.md:204`'s *"дождь барабанит по крыше — вся башня гудит"* — the phase's defining acoustic, per the source file itself. |
| **8** | **Reverb-impulse route** — the GDD names two (`GDD.md:156` «парк под ливнем», «железный цех») and neither exists. Blocked on `GNAudioDirector.h:43-49`: reverb resolves **per listener**, so this needs `AudioVolume` interior wiring, **not** a source flag. | **unknown — do not schedule** | Nothing yet. Record as blocked on a per-listener path. |
| **9** | **Rain intensity decoupled from threat state.** `:293` *"a thunder roll wants weather state the project does not have."* A real weather/intensity state would let thunder and the finale's *«дождь стихает»* (`GDD.md:227`) exist. | project-scale | That rain can be weather instead of a danger proxy. **Owner decision** — the current coupling is defensible (it makes the mix a second information channel). Do not start without LO. |

### Not on this list, deliberately

- **Turning `bAllowSpatialization` on for the beds** — wrong (§0). Makes a rain bed a point source.
- **Quoting `DefaultEngine.ini:471`** as a spatialisation setting — it is an HDR/DLSS comment (§0).
- **Sourcing per-level rain from `Audio\Raw\*.flac`** — `REPLACE`, provenance UNKNOWN (§3.3), and one is
  96 kHz against `bResampleForDevice=False`.
- **Renaming `Rain_Heavy_Loop`** — cosmetic; it would rename a file that still cannot loop (§4.2).

---

## 7. UNVERIFIED register for this note

| Claim | Status |
|---|---|
| `sounddevice` cannot do WASAPI loopback | **UNVERIFIED** — reasoned from PortAudio's API shape, not executed. Do not spend a run on it. |
| The endpoint is 2 channels on this machine | Inherited from `AGENTS.md` §4; **not re-measured this session** — no audio device was opened (read-only lane). Stage 0 measures it anyway. |
| Whether the player listener enters any of the 13 `AudioVolume`s | **UNVERIFIED**, and `GNAudioDirector.h:1702-1704` says so in the source. Loopback cannot answer it. |
| Whether the beds are audible *to a human* | Still unmeasured. Stage 0–2 answer "reaches the endpoint", not "is good". |
| `EGNBeatCue`-based per-space beds (option B, §3.2) | Design sketch. The beds' levels **are** the threat arc (`:547-564`); moving them into the beat table would touch it. Needs its own lane. |
| `L_HomeDawn`'s dawn bed | `GDD.md:79` is the **factory** dawn at the end of phase 2/3, not a residential phase. **Confirm with the owner before building.** |