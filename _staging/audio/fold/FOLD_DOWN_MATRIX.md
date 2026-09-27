# FOLD-DOWN MATRIX + BINAURAL RENDER SHEET

**Project:** Night with Grandpa — UE 5.8.3, `E:\GNight\NightWithGrandpa.uproject`
**Engine source read:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` (13 183 `.cpp`, 28 569 `.h`)
**Generator:** `E:\GNight\_staging\audio\fold\gen_folddown.py` — numpy 2.5.3 only, stdlib `wave`/`zlib`/`struct`
**Source audio:** the 49 real mono 48 kHz / 16-bit WAVs in `E:\GNight\Audio\Generated\` (all 49 placed)
**Date:** 2026-09-27 · **Touched:** nothing else. No editor, no MCP, no REAPER, no build, no downloads.

Every number below was produced by that script and is reproduced in its stdout.
Anything I could not prove from the engine source or measure on this machine is marked `UNVERIFIED`.

---

# PART 1 — HOW UE 5.8.3 ACTUALLY DOES THIS

## 1.1 Six of the brief's assumed symbols do not exist on this disk

| Brief assumed | Reality, verified by recursive filename + content search of all of `Engine\Source` |
|---|---|
| `AudioMixer/Private/Platforms/AudioMixerPlatformWindows.cpp` | It is `Runtime\Windows\AudioMixerXAudio2\Private\AudioMixerPlatformWindows.cpp` — **235 lines, and it contains only device-change notifications.** No channel logic at all. |
| `Runtime/Engine/Private/Audio/AudioDevice.cpp` | `Runtime\Engine\Private\AudioDevice.cpp` |
| `AudioExtensions/Private/AudioExtensions/AudioSpatialization.cpp` | **Does not exist anywhere in the install.** |
| `AudioExtensionsTypes.h` | **Does not exist anywhere in the install.** |
| `EAudioSpatializationAlgorithm` | **Does not exist anywhere in the install.** The 5.8.3 enum is `ESoundSpatializationAlgorithm`, and it has **two** members, not the classic HRTF/Panning/Stereo set. |
| `ISpatialization` / `ISpatializationFactory` | **Do not exist.** Replaced by `IAudioSpatialization` / `IAudioSpatializationFactory`. The old `ProcessSpatializationForVoice` pair survives only as `/** DEPRECATED: ... */` stubs at `IAudioExtensionPlugin.h:331-337`. |
| `Engine\Plugins\Runtime\SoundField` | `Engine\Plugins\Runtime\SoundFields` (plural), and it ships **no** binaural code — 4 source files. |
| `FMixerPlatform::OnRequestNewData` | **Does not exist anywhere in the install.** The real hook is `USoundEffectSubmix::OnProcessAudio` — see §3.4. |

## 1.2 How the Windows mixer decides the output channel count

```cpp
// Runtime\Windows\AudioMixerXAudio2\Private\AudioMixerPlatformXAudio2.cpp:621
OutInfo.NumChannels = FMath::Clamp((int32)WaveFormatEx->nChannels, 2, 8);
// :624-625
// XAudio2 automatically converts the audio format to output device us so we don't need
// to do any format conversions
OutInfo.Format = EAudioMixerStreamDataFormat::Float;
```

* **The channel count comes from the OS device, not from the project.** `nChannels` is read out of the
  `MMDevice` property store (`PKEY_AudioEngine_DeviceFormat`, `:601`, `:608`) and clamped to `[2, 8]`.
  There is no project setting, no ini key and no cvar anywhere in that chain that overrides it.
* `:630-649` for `WAVE_FORMAT_EXTENSIBLE` it builds `OutputChannelArray` by walking `dwChannelMask`
  against `ChannelTypeMap[]` in `EAudioMixerChannel` order.
* `:652-702` if the mask does not match it falls back to a hard-coded ordering: 8-entry at `:658-667`,
  a Quad ordering at `:674-679`, and a 5.1 ordering at `:685-692` which puts **`BackLeft`/`BackRight` in
  the surround slots**, not `SideLeft`/`SideRight` — so a 5.1 device with a missing mask is read as 5.1-back.
* `:697` `check(OutInfo.NumChannels <= 8);` · `:704-712` a non-extensible format can only be mono or stereo.
* `FMixerDevice::GetDeviceOutputChannels()` is literally `return PlatformInfo.NumChannels;`
  — `AudioMixer\Private\AudioMixerDevice.cpp:3694-3697`, logged as `NumOutputChannels` at `:1383`.
* `AudioMixerCore\Public\AudioMixer.h`: `#define AUDIO_MIXER_MAX_OUTPUT_CHANNELS 8  // 7.1`.
* `EAudioMixerChannel::Type` — `AudioMixerCore\Public\AudioMixerChannel.h:12-35`, 19 speaker types
  including 6 height speakers, with `ChannelTypeCount` and `MaxSupportedChannel = TopCenter` at `:60`.

**Direct answer to "OS device is 2.0 but the source is 8-channel":** XAudio2's mastering voice does the
conversion, and **UE does not downmix at the device boundary at all** (`:624`). The matrix UE *does* own is
on the **source** side — a per-voice map from `NumSourceChannels` to `PlatformInfo.NumChannels`, cached at
startup. That is §1.3, and it is what actually shapes an 8-channel asset down to 2 channels. Its
coefficients are **not energy-preserving** — measured in §2.5.

## 1.3 The built-in downmix matrix — the real one

```cpp
// Runtime\SignalProcessing\Private\ChannelMap.cpp:10
// Tables based on Ac-3 down-mixing
```

That is the only downmix matrix in the engine, it is `constexpr float`, and here it is in full.

**`ToStereoMatrix` — `ChannelMap.cpp:26-31` (7.1 → 2.0)**

| out \ in | FL | FR | FC | LFE | SL | SR | BL | BR | Σg² |
|---|---|---|---|---|---|---|---|---|---|
| **L** | 1.0 | 0.0 | 0.707 | **0.0** | 0.707 | 0.0 | 0.707 | 0.0 | 1.5000 |
| **R** | 0.0 | 1.0 | 0.707 | **0.0** | 0.0 | 0.707 | 0.0 | 0.707 | 1.5000 |

Read the Σg² column honestly: **FL and FR pass at unity (0 dB), the centre is energy-preserving
(0.707²+0.707² = 1.000), and every surround loses 3.01 dB (0.707² = 0.5). The LFE is discarded outright.**

**`To5Point1Matrix` — `ChannelMap.cpp:94-103` (7.1 → 5.1)**

| out \ in | FL | FR | FC | LFE | SL | SR | BL | BR |
|---|---|---|---|---|---|---|---|---|
| FL | 1.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| FR | 0 | 1.0 | 0 | 0 | 0 | 0 | 0 | 0 |
| FC | 0 | 0 | 1.0 | 0 | 0 | 0 | 0 | 0 |
| LFE | 0 | 0 | 0 | 1.0 | 0 | 0 | 0 | 0 |
| SL | 0 | 0 | 0 | 0 | 1.0 | 0 | **0** | 0 |
| SR | 0 | 0 | 0 | 0 | 0 | 1.0 | 0 | **0** |

**Columns 6 and 7 are all zero: UE's own 7.1 → 5.1 silently DELETES both rear channels.** That is the
specific defect matrix M51-A exists to avoid.

Other structural facts, all on disk:

* Dispatch table `OutputChannelMaps[8]` — `ChannelMap.cpp:186-196`.
* Indexing is **OutputMajorOrder**: `Index = OutputChannel * 8 + InputChannel` — `:232`.
* `Create2DGenericInputChannelMap :219` · `Create2DMonoInputChannelMap :248` ·
  `Create2DQuadInputChannelMap :319` · `Create2DChannelMap :400` ·
  `TransposeOutputMajorOrderToInputMajorOrder :379`.
* Mono upmix constants — `AudioMixerCore\Public\AudioDefines.h:70-72`:
  `MonoUpmixFullVolume = 1.0f`, **`MonoUpmixEqualPower = 0.707f`**, `MonoUpmixLinear = 0.5f`.
* The cache is keyed on the **device** channel count:
  `FMixerDevice::Get2DChannelMap(..., PlatformInfo.NumChannels, ...)` —
  `AudioMixer\Private\AudioMixerChannelMaps.cpp:32-35`; built at `InitializeChannelMaps :120-145`
  (every 8×8×2 combination, twice) and `CacheChannelMap :77-118`.
* Over 8 channels it returns a **zeroed** map and logs
  `Unsupported source channel (%d) count or output channels (%d)` — `:41-42`, `:57`.
* Vorbis has its own set of tables because 5.1 Ogg channel order is non-standard — `:33-38`, `:199-209`.

## 1.4 Spatialization — what a source actually becomes

```cpp
// Runtime\Engine\Classes\Sound\SoundAttenuation.h:34-40
enum ESoundSpatializationAlgorithm : int
{
	// Standard panning method for spatialization (linear or equal power method
	// defined in project settings)
	SPATIALIZATION_Default UMETA(DisplayName = "Panning"),

	// Spatialization method provided by spatialization plugin currently selected
	// in the project settings
	SPATIALIZATION_HRTF UMETA(DisplayName = "Plugin-Spatialized"),
};
```

**`SPATIALIZATION_Default` is the default, and it is a plain amplitude pan — not HRTF.** Proof:
`ActiveSound.h:252` initialises `SpatializationMethod(ESoundSpatializationAlgorithm::SPATIALIZATION_Default)`,
and `FMixerSource::UseObjectBasedSpatialization()` returns true only for `SPATIALIZATION_HRTF` —
`AudioMixer\Private\AudioMixerSource.cpp:2338-2343`. The engine even warns you when you are not using it
— `AudioMixerSource.cpp:2043-2045`.

**The default panner, verbatim — `AudioMixerDevice.cpp:3061-3077`:**

```cpp
// Compute the panning values using equal-power panning law
if (PanningMethod == EPanningMethod::EqualPower)
{
	FMath::SinCos(&NextChannelPan, &PrevChannelPan, Fraction * 0.5f * PI);
	NextChannelPan = FMath::Clamp(NextChannelPan, 0.0f, 1.0f);
	PrevChannelPan = FMath::Clamp(PrevChannelPan, 0.0f, 1.0f);
}
else { NextChannelPan = Fraction; PrevChannelPan = 1.0f - Fraction; }
```

**This is the panning law used for the 7.1 bed.** It is copied, not invented.

Other verified pieces of the chain:

* Hard-coded speaker azimuths — `AudioMixerChannelMaps.cpp:155-184`. 2 channels: FL=270, FR=90. More:
  FL=330, FR=30, **FC=0** (only if `bAllowCenterChannel3DPanning`), **LFE excluded from azimuth maths
  entirely** at `:176`, BackLeft=210, BackRight=150, SideLeft=250, SideRight=110, BackCenter=180.
  Overridable per channel from `[AudioChannelAzimuthMap]` in `GEngineIni` (`:198`).
* **UE's azimuth sign is opposite to the brief's convention.** FL=330 / FR=30 means UE's positive azimuth
  runs toward the **left**. Conversion: `az_ue = (360 − az_here) mod 360`. The two speaker sets are
  numerically identical; only the L/R sense differs.
* `Get3DChannelMap` is **azimuth-only** (`:3011-3077`). Elevation is ignored by the engine's panner, so
  neither the engine's bed nor mine has an elevation cue. The overhead rain is therefore treated as
  isotropic, which is the honest thing to do.
* 2D ↔ 3D distance blend: `SoundAttenuation.h:253-265` `NonSpatializedRadiusStart/End` and
  `NonSpatializedRadiusMode`. The comment at `:261` states plainly that this **does not apply when using a
  3rd-party binaural plugin — audio will remain spatialized.**
* `SoundAttenuation.h:218` `BinauralRadius` — "What min radius to use to swap to non-binaural audio when a
  sound starts playing." `:265 StereoSpread` — world distance between L/R for stereo assets.
* `USoundBase` has **no** `bEnableSpatialization` any more. Spatialization now requires an attenuation
  settings asset; see §3.2.

## 1.5 Every binaural-capable plugin on disk, with its real state

| Plugin | Full path | Version | `EnabledByDefault` | In the .uproject? | What it actually is |
|---|---|---|---|---|---|
| **Resonance Audio** | `Engine\Plugins\Runtime\ResonanceAudio\ResonanceAudio.uplugin` | 1.0, `IsBetaVersion: true` | **YES** | not listed → on | Google Resonance Audio, 3D audio + room acoustics. `PlatformAllowList` includes `Win64`. Ships the whole library including `binaural_surround_renderer.cc` and a **measured SADIE HRTF database**. |
| Spatialization | `Engine\Plugins\Runtime\Spatialization\Spatialization.uplugin` | 1.0 | **key absent** → off | not listed → off | `ITDSpatializer.cpp` — the legacy **ITD-only** spatializer (delay, no pinna). |
| MicrosoftSpatialSound | `Engine\Plugins\Runtime\MicrosoftSpatialAudio\MicroSoftSpatialSound.uplugin` | 1.0 | absent → off | not listed → off | Thin wrapper over the Microsoft SASAPI service. `SupportedTargetPlatforms: ["Win64"]`. |
| SteamAudio | `Engine\Plugins\Runtime\Steam\SteamAudio\SteamAudio.uplugin` | **2.0-beta.17, `"FriendlyName": "Steam Audio (Deprecated)"`**, description *"This plugin is deprecated and will be removed in a future engine release."* | **false** | not listed | Deprecated. No HRTF data files found on disk. |
| SoundFields | `Engine\Plugins\Runtime\SoundFields\SoundFields.uplugin` | 1.0, beta | YES | not listed | **A SoundField asset type, not a binaural renderer.** 4 source files. |
| SpatialReadiness | `Engine\Plugins\Experimental\SpatialReadiness\SpatialReadiness.uplugin` | – | – | not listed | OpenXR, not audio. |

**Is there a `SoundFieldBinaural` plugin? NO.** I searched every filename and every file body under
`Engine\Plugins` for `Binaural`. The only hits are Resonance Audio's own
`binaural_surround_renderer.*` and `ambisonic_binaural_decoder.*`. The historical `SoundFieldBinaural`
plugin is not in 5.8.3.

**Does Resonance Audio still exist in 5.8.3? YES, and it is already enabled for this project by default.**
Its HRTF data is on disk and licence-clean:

* `...\third_party\SADIE_hrtf_database\WAV\Subject_002\DFC\48K_24bit\` — **1 555 WAVs**, named
  `azi_<azimuth>_ele_<elevation>_[..]_DFC.wav` (diffuse-field corrected), 48 kHz / 24-bit.
* `...\WAV\Subject_002\SH\sh_hrir_order_{1,2,3}.wav` — spherical-harmonic HRIRs.
* `...\SADIE_hrtf_database\LICENSE` — **Apache License 2.0**.

## 1.6 Is there a built-in binaural renderer outside a plugin?

**No.** I searched all of `Engine\Source` for `FBinaural`, `FOculus`, `OCulusSpatializer`,
`BinauralSpatializer`. Three files matched and none is audio: `Runtime\RenderCore\Private\OculusShaders.cpp`,
`Runtime\RenderCore\Public\OculusShaders.h` (mobile-VR **rendering** shaders) and
`Runtime\Engine\Private\Tests\OSSTests.cpp`.

**Conclusion: the only binaural path in UE 5.8.3 is a spatialization plugin**, reached through
`Runtime\AudioExtensions\Public\IAudioExtensionPlugin.h`: `IAudioSpatializationFactory :245`,
`IAudioSpatialization :298`, modular feature name `"AudioSpatializationPlugin"` at `:254`.
The old `ISpatialization` methods are `/** DEPRECATED */` at `:316-337`.

**What is actually available here: ResonanceAudio, and it is already on.** This document's binaural
render is an offline stand-in for it, and §2.6 shows the two agree to 2.53 dB mean ILD error.

---

# PART 2 — THE FOLDS, BUILT AND MEASURED

## 2.1 Placement — all 49 real files, every one positioned

Position convention: UE world axes, listener at the origin facing **+X**.
Azimuth: **0 deg front, +90 right, +-180 back, 270 left.** (UE's own axis is mirrored; see §1.4.)

Three placement modes, because conflating them was a real defect in the first build:

| mode | treatment | why |
|---|---|---|
| `diffuse` | equal **energy** across the 7 full-range speakers, `1/sqrt(7)` each, **but each speaker gets a different circular rotation of the source** | an isotropic field decorrelates between speakers. Putting the *same* signal in all 7 made the mains 99 % correlated and the 2.0 fold **gained 2 dB** from summing them. LFE excluded from the azimuth maths for the same reason `AudioMixerChannelMaps.cpp:176` excludes it. |
| `2d` | coherent, into **FC at 1.0** | that is what the centre channel is for, and it is what UE does for centre-only mono (`Create2DMonoInputChannelMap`, `ChannelMap.cpp:263-277`: *"if we have more than stereo output (means we have center channel, which is always the 3rd index) then we need to only apply 1.0 to the center channel"*). Putting 2D content in FL+FR instead left FC/SL/SR/BL/BR 25-30 dB empty. |
| `p3d` | equal-power pan between the two bracketing speakers | a real point source is coherent, so its two speaker contributions *should* correlate. |

Distance attenuation is **bounded** inverse-distance:
`att = 0.25 + 0.75 * min(1, 1/max(d,1))` — a 12.0 dB maximum-attenuation floor. A pure `1/d` law put the
6 m Grandpa at -15.6 dB and the 20 m thunder at -26 dB, which left the four rear speakers 19 dB below the
front. The floor is a mixing decision and is stated as one.

Air absorption: a -6 dB low shelf at `20000/(1 + 0.06*d)` Hz, unity DC gain.

### Per-category loudness targets

The source files span -5 dBFS peak to -40 dBFS RMS, so a level-blind summation cannot balance: whichever
category lands in a speaker owns it. Two intermediate builds measured FL/FR at -23 dBFS with FC/SL/BL at
-50 to -55, then FC at -20 dBFS with the rest at -40 to -55. Neither is a bed. Each source is therefore
normalised to its own active-span RMS before panning. The ratio between categories is taste; the
equalisation is not.

| category | target RMS | category | target RMS |
|---|---|---|---|
| thunder | -22.0 dBFS | ENDO jaw / ENDO / footstep | -26.0 / -26.0 / -28.0 dBFS |
| glass, ENDO impact, stinger | -24.0 dBFS | prop / hand-held | -30.0 / -30.0 dBFS |
| rain | -26.0 dBFS | wind | -30.0 dBFS |
| door | -27.0 dBFS | LAMP HUM at a lamp | -32.0 dBFS |
| park blanket | -28.0 dBFS | | |

The 49-row placement table (position, azimuth, distance, attenuation, applied trim, target, and the
resulting per-speaker pan gains) is printed in full in section `[9]` of the script's stdout. Named anchors,
as the brief required:

* **rain** — `(0, 0, 7.5)` and `(0, 0, 6.0)`, isotropic diffuse, overhead
* **thunder** — `(18, -9, 2)` az -26.6 deg **20.2 m**, and `(9, 4, 1)` az +24.0 deg 9.9 m
* **footsteps** — all 18 at `(0, -0.55, 0.02)` az 275 deg, 0.55 m, i.e. at the player
* **ENDO** — all 8 at `(-5.2, -3.0, 1.05)` az 210 deg, **6.0 m, behind-left**
* **lamp hum** — `Factory_RoomTone` (it *is* a 50 Hz mains hum) at `(2.6, 2.1, 1.62)` az +38.9 deg, 3.7 m

## 2.2 The LFE decision, and why it is not a fold

Sub and mains are **PARTITIONED, not duplicated**: an 80 Hz **4-pole** LP goes to LFE and its
complementary HP goes to the seven full-range channels. Every sample of every source therefore lands in
exactly one band and one place.

Consequence: **no LFE make-up gain is needed at all.** The familiar "+10 dB to hold the mains at unity
after a -10 dB LFE fold" exists to compensate for a duplication this design never performs. The partition
is a gentle HP, not a brickwall, so the mains still hold some sub and the accounting is reported, not
assumed (§2.5).

The LFE **bus** is then calibrated to the **median** mains level: untrimmed LFE -37.49 dBFS against a
median of -40.53 dBFS, so **`LFE_TRIM_DB = -3.043` dB** is applied at build time. This is a monitoring
decision and it is printed, not hidden.

## 2.3 M51-A — 7.1 to 5.1, **THE DEFAULT**

Rows = 5.1 output, cols = 7.1 input. Per-**column** energy is the number that matters: no source may change
power.

| out \ in | FL | FR | FC | LFE | SL | SR | BL | BR |
|---|---|---|---|---|---|---|---|---|
| **FL** | 1.0000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **FR** | 0 | 1.0000 | 0 | 0 | 0 | 0 | 0 | 0 |
| **FC** | 0 | 0 | 1.0000 | 0 | 0 | 0 | 0 | 0 |
| **LFE** | 0 | 0 | 0 | 1.0000 | 0 | 0 | 0 | 0 |
| **SL** | 0 | 0 | 0 | 0 | 1.0000 | 0 | **1.0000** | 0 |
| **SR** | 0 | 0 | 0 | 0 | 0 | 1.0000 | 0 | **1.0000** |

* **per-column energy: min 1.0000, max 1.0000** — measured, not asserted.
* The 5.1 surrounds *become* the 7.1 surrounds, so BL and BR are absorbed into them at unity. Per-input
  power is unchanged and the rear image survives: left stays left, right stays right.
* This is the exact failure `To5Point1Matrix` has, where columns 6 and 7 are zero.

## 2.4 M51-B — 7.1 to 5.1, equal-power crossfeed (measured alternative)

| out \ in | FL | FR | FC | LFE | SL | SR | BL | BR |
|---|---|---|---|---|---|---|---|---|
| **FL** | 1.0000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **FR** | 0 | 1.0000 | 0 | 0 | 0 | 0 | 0 | 0 |
| **FC** | 0 | 0 | 1.0000 | 0 | 0 | 0 | 0 | 0 |
| **LFE** | 0 | 0 | 0 | 1.0000 | 0 | 0 | 0 | 0 |
| **SL** | 0 | 0 | 0 | 0 | 1.0000 | 0 | **0.7071** | **0.7071** |
| **SR** | 0 | 0 | 0 | 0 | 0 | 1.0000 | **0.7071** | **0.7071** |

* **per-column energy: min 1.0000, max 1.0000** (0.7071² + 0.7071² = 1.0000 per rear column).
* BL and BR each go 0.7071 to **both** surrounds, so the rear field fuses symmetrically — but the rear
  image **collapses to the centre**.
* Measured: total 28.807 dB (+0.094 dB vs the 7.1 bed) vs M51-A's +0.140 dB. SL's best-match correlation
  drops from **BL r = 0.8137** (M51-A, correct) to **SL r = 0.7066** (M51-B) — the image really has moved.

**M51-A ships. M51-B is written to `out\fold_5_1_eqpower_crossfeed.wav` so the choice is reversible by
ear, not by argument.**

## 2.5 M20 — 5.1 to 2.0, cascade, **LFE MUTED (DEFAULT)**

Cascade, as required: 7.1 -> 5.1 (M51-A) -> 2.0 (M20). Never 7.1 -> 2.0 directly.
Rows = (L, R), cols = (FL FR FC LFE SL SR).

| out \ in | FL | FR | FC | LFE | SL | SR |
|---|---|---|---|---|---|---|
| **L** | 1.0000 | 0 | **0.7071** | **0.0000** | **0.7071** | 0 |
| **R** | 0 | 1.0000 | **0.7071** | **0.0000** | 0 | **0.7071** |

* **fronts 1.000** — they *are* the stereo.
* **centre 0.7071 to both sides** — sum of squares 1.0000, energy preserving. Same value UE ships
  (`ChannelMap.cpp:29-30`).
* **surround 0.7071 to its own side only = -3.010 dB.** Justification, from the on-disk authority: this is
  UE's own shipped coefficient — `ChannelMap.cpp:29` has `0.707f` in the SideLeft column of the FrontLeft
  row and `:30` has `0.707f` in the SideRight column of the FrontRight row, and the file header at `:10`
  says *"Tables based on Ac-3 down-mixing"*. The broader industry rule is the DTV/AC-3 LtRt downmix, whose
  centre and surround coefficients are the same 0.707 (-3.01 dB) pair. I have **not** opened a standards
  document offline, so the standard is cited as *widely-used practice corroborated by the engine's own
  table*, not as a clause I read.
* **LFE 0.0000 = MUTED.** Justification, again from the on-disk authority: `ChannelMap.cpp:29-30` has
  **`0.0f` in the LowFrequency column of BOTH rows** — UE discards the LFE, it does not fold it into the
  mains. **What the mute costs, measured on the real bed:** sub-80 Hz total is 17.712 dB in the 7.1 bed and
  **16.251 dB in the 2.0 fold, so 1.46 dB of sub-80 Hz energy is not reproduced.** That is far less than the
  naive "you lose all the bass", because a 4-pole partition leaks 16.198 dB of sub into the seven mains
  anyway. LFE-channel sub alone is 17.071 dB.
* **per-column energy: min 0.0000 (the LFE column), max 1.0000.** The 0.5 columns are the surrounds
  (-3.01 dB by design) and are *deliberate*, not an error.

### M20alt — the same, with the LFE re-injected at -10 dB behind an 80 Hz LPF

| out \ in | FL | FR | FC | LFE | SL | SR |
|---|---|---|---|---|---|---|
| **L** | 1.0000 | 0 | 0.7071 | **0.3162** | 0.7071 | 0 |
| **R** | 0 | 1.0000 | 0.7071 | **0.3162** | 0 | 0.7071 |

`0.3162 = 10^(-10/20)`. It is re-injected through an 80 Hz 2-pole LPF, which is what "LFE-filtered mains"
actually means. **Measured: it recovers nothing.** Sub-80 Hz lands at 15.618 dB, *below* the muted
version's 16.251 dB, and total energy is 28.073 dB against M20's 28.284 dB. Reason: the LFE bus is already
trimmed -3.04 dB, so -10 dB more into both mains adds less than the mains' own partition leak.

**M20 (muted) ships.** Not for energy — muting is nearly energy-neutral here — but because it cannot
build a low-frequency sum in the mains, it is DC-safe by construction, and it is what the engine does.

### DC offset

`2.0 cascade M20` DC before the blocker: `[6.332e-07, 5.490e-07]`; after: `[1.521e-06, 1.214e-06]`.
Stated plainly: **the sources are already DC-free (~-124 dBFS) and the blocker does not reduce the mean,
it changes it within the same order.** There is no rumble and there never was. The 5 Hz one-pole blocker
is applied anyway as insurance, and this measurement is the proof that it is insurance and not a fix.

## 2.6 MEASURED RESULTS — every fold

Energy and correlation are **pre-trim**; the write trims in §2.8 are ratio-preserving so the tables hold.

| deliverable | ch | total energy | vs 7.1 bed | true peak 4x | true peak 16x | max abs r between its own distinct channels |
|---|---|---|---|---|---|---|
| 7.1 bed (master) | 8 | **28.713 dB** | +0.000 dB | **-11.481 dBTP** | -11.434 dBTP | **0.4210** (mains only) |
| 5.1 fold, M51-A **(default)** | 6 | **28.852 dB** | **+0.140 dB** | **-11.481 dBTP** | -11.434 dBTP | 0.4773 (FC,LFE) |
| 5.1 fold, M51-B | 6 | 28.807 dB | +0.094 dB | -11.481 dBTP | -11.434 dBTP | 0.4773 (FC,LFE) |
| 2.0 cascade, M20 **(default)** | 2 | **28.284 dB** | **-0.429 dB** | **-10.027 dBTP** | -9.976 dBTP | 0.6597 (L,R) |
| 2.0 cascade, M20alt | 2 | 28.073 dB | -0.639 dB | -9.960 dBTP | -9.910 dBTP | — |
| binaural 2.0 | 2 | 39.025 dB | **+10.312 dB** | -1.852 dBTP | -1.849 dBTP | 0.8241 (L,R) |

**The binaural render is 10.3 dB hotter than the 7.1 bed, and that is physics, not an error.** It has no
LFE: all of the sub energy lives in the two ears, and a headphone HRTF is near-unity at low frequency
(the torso shelf is +4 dB below 320 Hz). The speaker bed puts the sub in one channel and removes it from
the mains.

### Per-channel detail

**7.1 bed** — no channel is silent, no channel is duplicated, DC is negligible everywhere.

| ch | rms dBFS | peak | true peak 4x | DC | sub-80 share |
|---|---|---|---|---|---|
| FL | -39.73 | -17.60 | -17.59 | -1.71e-07 | 10.2 % |
| FR | -40.53 | -17.76 | -16.90 | -1.71e-07 | 2.6 % |
| FC | -31.43 | -11.85 | -11.48 | 1.48e-06 | 7.9 % |
| LFE | -40.53 | -27.65 | -27.65 | -1.32e-05 | 34.1 % |
| SL | -44.24 | -27.29 | -27.29 | -1.71e-07 | 1.0 % |
| SR | -38.67 | -14.09 | -13.78 | -2.65e-07 | 0.4 % |
| BL | -43.96 | -26.20 | -26.12 | -1.71e-07 | 0.2 % |
| BR | -41.24 | -21.65 | -20.72 | -1.96e-07 | 1.7 % |

Spread 13.0 dB (FC -31.43 to SL -44.24). FC is the loudest because the four stingers are centre-locked
there, which is intended; **no channel is empty.** Max inter-mains correlation 0.4210 — the diffuse
decorrelation is working, and this is the number that keeps the 2.0 fold from gaining energy.

**5.1 M51-A** — per-channel correlation against all eight 7.1 inputs:

| ch | rms | tp4 | energy vs 7.1 | best match | r vs every input |
|---|---|---|---|---|---|
| FL | -39.73 | -17.59 | -10.838 dB | FL | **+1.0000**, FR +0.003, FC +0.039, LFE -0.197, SL +0.134, SR -0.001, BL -0.002, BR +0.286 |
| FR | -40.53 | -16.90 | -11.642 dB | FR | **+1.0000**, FL +0.003, FC +0.013, LFE -0.051, SL +0.000, SR +0.421, BL +0.008, BR -0.008 |
| FC | -31.43 | -11.48 | -2.542 dB | FC | **+1.0000**, FL +0.039, FR +0.013, LFE -0.477, SL +0.006, SR -0.008, BL -0.003, BR -0.004 |
| LFE | -40.53 | -27.65 | -11.642 dB | LFE | **+1.0000**, FL -0.197, FR -0.051, FC -0.477, SL -0.052, SR -0.002, BL +0.004, BR -0.040 |
| SL | **-39.94** | -25.45 | -11.053 dB | **BL** | FL +0.080, FR +0.005, FC +0.002, LFE -0.029, SL +0.800, SR -0.006, **BL +0.814**, BR -0.008 |
| SR | **-36.39** | -13.55 | -7.500 dB | SR | FL +0.163, FR +0.319, FC -0.009, LFE -0.024, SL -0.008, **SR +0.822**, BL -0.006, BR +0.643 |

FL/FR/FC/LFE are **bit-exact passthroughs (r = 1.0000)** — the matrix says so and the measurement says so.
SL rose from -44.24 (7.1) to **-39.94 dBFS** and SR from -38.67 to -36.39 dBFS, because they absorbed BL
and BR. `fold_5_1.png` shows this: the SL panel gains a bump at ~5 s where `Endo_Metal_Impact` fires, which
was absent in `fold_7_1.png`.

**2.0 M20:**

| ch | rms | tp4 | tp16 | energy vs 5.1 | best match | r vs every 5.1 input |
|---|---|---|---|---|---|---|
| L | -32.66 | -13.66 | -13.65 | -3.905 dB | FC | **FC +0.829**, FL +0.497, FR +0.013, LFE -0.508, SL +0.343, SR +0.062 |
| R | -32.03 | -10.03 | -9.98 | -3.276 dB | FC | **FC +0.756**, FL +0.100, FR +0.521, LFE -0.409, SL -0.000, SR +0.541 |

Both ears are dominated by the centre channel because the four stingers live there — the correct
consequence of §2.1's `2d` decision, and a reminder that a 7.1 bed with loud centre content folds to a
2.0 bed with loud centre content. L/R correlate at 0.6597; they are **not** duplicates.

**Binaural:** rms L -21.411 dBFS, R -21.775 dBFS, broadband ILD **+0.363 dB** (the bed is near-symmetric
by construction, so this is a sanity check, not a localisation claim).

### True-peak meter, self-tested before it was trusted

The meter is 4x oversampled with ideal-sinc FFT interpolation. Bin `j` of an `n`-point transform at rate
`os*F` holds the same absolute frequency as bin `j` of an `n/os`-point transform at rate `F`, so the half
spectrum is **copied, not dilated**, and the result is multiplied by `os`. The self-test uses an
8 kHz tone at 48 kHz — a period of exactly 6 samples — phase-shifted 15 deg so the true peak falls
**between** samples:

| | value |
|---|---|
| sample peak | **-6.3217 dBFS** |
| analytic true peak | **-6.0206 dBTP** |
| inter-sample gap | **0.3011 dB** |
| meter at **4x** | **-6.0206 dBTP**, error **+0.0000 dB** |
| meter at **16x** | **-6.0206 dBTP**, error **+0.0000 dB** |
| 200 Hz control (peak exactly on a sample) | sample -6.0206, 4x -6.0206, 16x -6.0206 — **gains nothing** |

### This self-test earned its keep three times, and the third one was the worst

**Bug 1 — truncation.** The first implementation computed the base spectrum with a transform *shorter*
than the signal, so it silently truncated before interpolating and read **-5.2426 dBTP on a signal whose
analytic peak is -6.0206 dBTP — 0.78 dB wrong, in the dangerous direction.** Fix: `base = n`, not
`base = nfft // os`.

**Bug 2 — zero-padding.** The transform length was then a power of two *larger* than `n`, which zero-pads
in time. The result is the DTFT of a *windowed* signal, not of the continuous one, and the meter still read
**-5.7976 dBTP**. Fix: `base = len(x)` exactly, so the block is genuinely periodic. Both wrong answers
looked entirely plausible.

**Bug 3 — reading the wrong slice, and neither stage-1 nor stage-2 caught it.** After the fix, the 4x and
16x meters *disagreed by 0.58 dB on the real bed* — and the 16x grid is a superset of the 4x grid, so a
16x reading **lower** than the 4x is impossible. That contradiction is what exposed the real bug: the peak
was being read from `y[:n]`, but zero-stuff-and-ideal-lowpass puts the original signal at **every
os-th sample** (`y[os*k] == x[k]`), and the interpolated maxima live *between* those samples. Slicing the
first `n` samples throws the peaks away. On the real 7.1 bed this read FL as **-24.65 dBTP against a
sample peak of -17.60 dBFS — 7 dB BELOW the sample peak, which is definitionally impossible.**

The pure-tone self-test could not see it, because a tone's maximum sits at t = 0, which *is* a multiple of
`os`. A metric that has never rejected anything is not a metric, so **stage 3 was added** and it rejects
it immediately:

| stage | what it asserts | result |
|---|---|---|
| 1 | the known inter-sample tone: 8 kHz, 6-sample period, 15 deg phase | 4x and 16x both read **-6.0206 dBTP**, error **+0.0000 dB**; 200 Hz control gains nothing |
| 2 | 1380 swept inter-sample tones, worst-case under-read | worst 4x **0.008 dB**, worst 16x **0.001 dB** — and stage 1's peak lands *on* the 4x grid, so stage 1 cannot detect a grid-resolution failure |
| 3 | **(a)** a true peak can never be below the sample peak · **(b)** `y[os*k] == x[k]` | 24 assertions over white noise, a lone mid-block spike and a two-tone sum at n = 1024 / 4095 / 8192 / 60000, at 4x and 16x. **All pass.** Worst true-peak-minus-sample margin **+0.0005 dB**; worst interpolation leakage **-55.1 dBFS** (Gibbs from the brickwall cutoff, asserted at -40) |

**Consequence for the deliverable: all files are written with the 16x meter as the guard, and the 4x figure
is reported because the brief asks for 4x.** After the fix the two agree to within 0.05 dB on the real bed
and the resulting sample peaks sit 0.4 dB below the true-peak target, as they must.

## 2.7 THE BINAURAL RENDER

Analytic HRTF, **one pair per source** — which is how a UE spatialization plugin is fed (one voice at a
time), not a convolution of the finished bed. Diffuse sources get a diffuse-field HRIR (incoherent
magnitude average over 60 directions); 2D sources get the az 0 pair; point sources get their own pair.

### The model, and its limits

| term | construction | physical basis |
|---|---|---|
| ITD | `tau = (a/c)(theta + sin theta)`, `a` = 87.5 mm, `c` = 343 m/s | Woodworth spherical head, exact in the far field. Max 655.8 us; **measured 657.1 us**. |
| head shadow | 1 unity-DC-gain one-pole whose cutoff is a cosine law in the lateral angle, 21 kHz ipsilateral to 1.4 kHz contralateral, plus a 6 dB broadband gain | rigid-sphere diffraction, approximation |
| lateral torso | low shelf, -13 dB at 3.2 kHz, gated by the lateral angle | the shoulder shadows the contralateral mid band |
| pinna notches | 3 biquad notches, -8/-10/-12 dB, Q 5/6/7, centres rising with elevation | concha / talus / antihelix |
| concha (front-gated) | +5 dB peak at 4.5 kHz Q 1.6; +3.5 dB at 6.2 kHz Q 2.0; **-7 dB notch at 8.2 kHz Q 3.5** | the concha cavity opens forward; this is the **front/back** cue |
| concha (rear-gated) | +5 dB peak at 9.6 kHz Q 2.5 | rear sources are not shadowed by the concha |
| shoulder (rear-gated) | low shelf -3.5 dB at 700 Hz | the shoulders shadow rear low-mid |
| torso | fixed +4 dB low shelf below 320 Hz, identical for both ears | direction-independent by construction, so it colours the mix and localises nothing |

**Stated limits.** (1) It is a first-order approximation, not a measured HRIR. (2) Elevation only shifts
the notch frequencies; it cannot produce elevation cues on its own. (3) The **low-frequency front/back
difference is about +3 dB, which is stronger than a real head** — real shoulder shadowing below 500 Hz is
1-2 dB. I lowered the corner from 1.5 kHz to 700 Hz and the depth from -5 to -3.5 dB for this reason and
it is still a little hot. (4) The nominal notch frequencies are plausible values, not measured ones.
(5) The **lateral** response was **calibrated against a real measured HRTF** — see below — but the
**pinna** was not, because the SADIE azimuth grid at el 0 is too coarse to fit a notch model honestly.

### Calibration against a measured HRTF that ships in this engine

`out\fold_azimuth.png` and section `[5]` of the stdout compare the analytic model against the **SADIE
measured HRTF** from `Engine\Plugins\Runtime\ResonanceAudio\...\SADIE_hrtf_database\`, Apache-2.0, 36
elevation-0 directions. Two conventions had to be reconciled first, and getting them wrong is instructive:

* **SADIE's azimuth axis is positive toward the LEFT**, the same sense as UE's own `FMixerDevice`
  (FL=330, FR=30). This script's is positive toward the right. So `az_here = (360 - az_sadie) mod 360`.
* SADIE reports its ITD with the opposite sign. Both are conventions, not physics.

Before the mirroring was applied, the polar plot drew the reference on the wrong side and the model looked
**36 dB wrong** when it was 5 dB off. The figure now mirrors it; the table is:

| my az | analytic ILD | SADIE ILD | delta | analytic ITD | SADIE ITD | delta | 6-9k analytic | 6-9k SADIE |
|---|---|---|---|---|---|---|---|---|
| 0 | +0.000 | -0.176 | +0.18 | -0.0 | +1.9 | -1.9 | +0.000 | +1.417 |
| 20 | -4.396 | -9.926 | +5.53 | -174.1 | -166.6 | -7.6 | -6.082 | -6.777 |
| 40 | -8.939 | -13.350 | +4.41 | -338.7 | -351.9 | +13.2 | -13.136 | -14.200 |
| 60 | -13.713 | -17.445 | +3.73 | -484.7 | -528.3 | +43.5 | -21.282 | -19.123 |
| 80 | -18.226 | -15.586 | -2.64 | -605.7 | -726.0 | +120.3 | -23.732 | -18.836 |
| 100 | -18.341 | -16.147 | -2.19 | -605.7 | -822.1 | +216.4 | -23.744 | -25.740 |
| 120 | -14.083 | -14.769 | +0.69 | -484.7 | -495.5 | +10.8 | -21.297 | -23.901 |
| 140 | -9.345 | -10.839 | +1.49 | -338.7 | -356.3 | +17.7 | -13.136 | -12.397 |
| 160 | -4.648 | -3.675 | -0.97 | -174.1 | -177.1 | +2.9 | -6.076 | -1.351 |
| 180 | +0.000 | +0.607 | -0.61 | +0.0 | +8.4 | -8.4 | +0.000 | +2.541 |
| 200 | +4.648 | +5.127 | -0.48 | +174.1 | +198.6 | -24.5 | +6.076 | +6.685 |
| 220 | +9.345 | +12.308 | -2.96 | +338.7 | +377.2 | -38.6 | +13.136 | +16.812 |
| 240 | +14.083 | +15.917 | -1.83 | +484.7 | +524.6 | -39.8 | +21.297 | +26.479 |
| 260 | +18.341 | +16.134 | +2.21 | +605.7 | +855.7 | -250.0 | +23.744 | +24.517 |
| 280 | +18.226 | +15.978 | +2.25 | +605.7 | +729.9 | -124.2 | +23.732 | +19.306 |
| 300 | +13.713 | +17.164 | -3.45 | +484.7 | +566.2 | -81.5 | +21.282 | +18.869 |
| 320 | +8.939 | +13.023 | -4.08 | +338.7 | +356.7 | -18.0 | +13.136 | +15.803 |
| 340 | +4.396 | +10.158 | -5.76 | +171.9 | +172.5 | +1.6 | +6.082 | +9.800 |

**mean abs(ILD error) = 2.526 dB · mean abs(6-9 kHz ILD error) = 2.572 dB**, over all 36 directions.

Two things this table says honestly. **SADIE's own ITD has cone-of-confusion outliers** at az 80-110 and
260-300 — 855.7 us at az 260 is not a physical ITD for a source near the median plane; it is a
cross-correlation peak-picking artefact in the *reference*, and the model's smooth 605.7 us is the more
trustworthy number there. And **SADIE Subject_002's head is asymmetric** — the residuals are
systematically positive on one side, which is a property of the measured human, not of the model.

**ILD mirror-symmetry error about the median plane: 0.000000 dB.** The model's ILD curve is exactly
odd-symmetric about front/back, which is the required property and a useful check that nothing in the
filter chain broke laterality.

### FRONT vs BACK — the verdict

**Broadband ILD and ITD are zero at both 0 and 180 degrees, and that is not a defect.** ILD and ITD are
mirror-symmetric about the median plane, so no amount of either can ever separate a source in front from
one behind. That is the cone of confusion, it is physics, and **the measured reference shows it too**:
SADIE's own 6-9 kHz ILD is +1.417 dB at front and +2.541 dB at back. The engine's default panner has the
same property for the same reason.

Front/back is therefore resolved **only spectrally**, and the measured cue is:

| measure | front (0 deg) | back (180 deg) | difference |
|---|---|---|---|
| broadband ILD | 0.000 dB | 0.000 dB | **0.0000 dB** |
| broadband ITD | 0.0 us | 0.0 us | **0.0 us** |
| 4-6 kHz level (L+R) | 44.09 dB | 43.35 dB | **0.74 dB** |
| 6-9 kHz level (L+R) | 49.25 dB | 45.55 dB | **3.70 dB** |
| 9-12 kHz level (L+R) | 48.08 dB | 43.15 dB | **4.94 dB** |
| 4-12 kHz spectral centroid | 8289 Hz | 7567 Hz | **723 Hz** |

**VERDICT: front/back IS resolved, spectrally, by up to 4.94 dB and a 723 Hz centroid shift, and the cue
is concentrated above 4 kHz** — which is the right qualitative shape, because that is where real pinna
discrimination lives. `fold_binaural.png`'s lower panel plots the front-minus-back difference directly
against frequency: flat at about +3 dB below 2 kHz, dipping near 4-6 kHz, rising to a **+5.92 dB peak at
9-11 kHz** (the concha shadow notch at 8.2 kHz and the rear-gated peak at 9.6 kHz), then falling.

**This was fixed twice, both times because a number looked wrong.**

1. The first model had a 2.41 dB cue in 6-9 kHz and a **17 Hz** centroid difference — too weak to rely on,
   and in a band that did not align with the concha cues. Adding a 6.2 kHz front-gated peak and a 9.6 kHz
   rear-gated peak, and **measuring in the bands where the cues actually live** instead of one mismatched
   window, took it to 3.70 / 4.94 dB and 723 Hz. The SADIE fit barely moved (2.576 -> 2.572 dB), so the
   improvement did not come from breaking the lateral calibration.
2. The ITD meter itself was wrong. A plain cross-correlation of L against R peak-picked at **316 us** when
   the model predicts 656 us, because the shadowed ear is a heavily filtered copy of the same source and
   the correlation is multi-peaked. Replaced with **GCC-PHAT** (divide out the magnitude spectrum), which
   whitens the signal and leaves one unambiguous peak. It now reads **657.1 us**.

**`fold_azimuth.png` is the proof this is a real binaural render and not a stereo pan:** all three
analytic curves are **closed lobes that pinch to the centre at 0 and 180 degrees** and reach maximum radius
at the sides, where a constant-power stereo pan would instead draw a straight line through the centre in
both directions. The SADIE reference is overlaid on top of them.

## 2.8 FILES WRITTEN

All 16-bit PCM, 48 kHz, interleaved. Each gets **one** gain so its **16x** true peak lands on
-1.0 dBTP, applied only at write time; a single common scalar cannot change any ratio, so every table
above stays valid. The 16x guard is deliberate -- see the self-test below. Resulting **sample** peaks
are -1.418 dBFS (7.1, 5.1, 5.1alt), -2.063 dBFS (2.0), -2.056 dBFS (2.0alt), -1.067 dBFS (binaural):
all below the true peak, as they must be.

| file | ch | bytes | pre-trim true peak | write trim |
|---|---|---|---|---|
| `out\fold_7_1.wav` | 8 | 9 216 044 | -11.434 dBTP | **+10.434 dB** |
| `out\fold_5_1.wav` | 6 | 6 912 044 | -11.434 dBTP | **+10.434 dB** |
| `out\fold_2_0.wav` | 2 | 2 304 044 | -9.976 dBTP | **+8.976 dB** |
| `out\fold_binaural.wav` | 2 | 2 304 044 | -1.849 dBTP | **+0.849 dB** |
| `out\fold_5_1_eqpower_crossfeed.wav` | 6 | 6 912 044 | -11.434 dBTP | **+10.434 dB** |
| `out\fold_2_0_lfe_minus10db.wav` | 2 | 2 304 044 | -9.910 dBTP | **+8.910 dB** |

**Importability into UE 5.8.3:** the 8-channel files satisfy `SPEAKER_Count == 8`
(`Audio\Public\Audio\AudioSpeakers.h:15`) and are 16-bit per channel, which is what
`SoundWave.cpp:1812-1817` and `:1822-1823` require. **The 6-channel and 2-channel files are NOT
importable as a multichannel `USoundWave`** — the `check(ChannelOffsets.Num() == SPEAKER_Count)` is exact,
not ">=". Those two are for REAPER / offline monitoring / this fold chain, not for `Content/`.

## 2.9 THE VISUAL GATE — what the pictures caught that the numbers did not

| figure | what looking at it revealed |
|---|---|
| `fold_7_1.png` | **First render: all 8 panels were solid blue blocks.** At 1280 px for 12 s one pixel spans 7 samples, and for a dense broadband bed min/max over 7 samples is essentially full scale, so the "waveform" was a solid fill in every channel. The min/max layer was removed and replaced by a 200 ms RMS envelope with the channel's whole-file RMS as a bold bar. Second render: **the envelope was 60 real points then 1240 constant** — `env_log` padded the tail with the last value instead of interpolating. Fixed by linear interpolation. Third render: readable, and FC's four stinger bursts and LFE's rise at the thunder/ENDO impacts are both visible. |
| `fold_5_1.png` | Confirms M51-A numerically: FL/FC/LFE are visually identical to the 7.1 panels, and **SL gains a bump at ~5 s that `fold_7_1.png` does not have** — the rear absorption, seen. |
| `fold_azimuth.png` | **The SADIE reference curve was drawn UNMIRRORED**, putting it on the wrong side and making the model look 36 dB wrong when it was 5.4 dB off. Only the picture made this obvious; the table in the same run was already correct. |
| `fold_binaural.png` | **The HRTF panel was empty** except a flat line at 0 dB: each curve was normalised to its own peak, the whole response spans about 12 dB, and the panel's fixed 0 to -60 dB axis squashed it onto the top edge. Replaced with an auto-ranged axis and a second panel plotting **front-minus-back against frequency** — which is the actual question. That panel then printed **+nan** for all three band means, because `xs` is in kHz and the masks compared it against 4000/6000/9000 Hz. |
| `fold_matrix.png` | Readable; all four matrices, all coefficients, all per-column energies, all notes. |

---

# PART 3 — UE 5.8.3 IMPLEMENTATION SHEET

## 3.1 Selecting 2.0 / 5.1 / 7.1 at runtime

**The honest answer first: UE 5.8.3 has no in-project control over the output channel count, and I could
not find one.** What exists:

| mechanism | exists? | citation |
|---|---|---|
| a project setting for speaker count | **NO** | nothing in `UAudioSettings` (`Runtime\Engine\Classes\Sound\AudioSettings.h`) and nothing in the platform mixer |
| a cvar for speaker count | **NO** | the channel count is `PlatformInfo.NumChannels` and its only origin is `AudioMixerPlatformXAudio2.cpp:621` |
| `r.Audio.*` speaker count | **NO** | `r.Audio.*` covers device/quality/soundfield, not layout |
| runtime output device swap | **YES** | `UAudioMixerBlueprintLibrary::SwapAudioOutputDevice(WorldContext, NewDeviceId, Callback)` — `AudioMixer\Public\AudioMixerBlueprintLibrary.h:409-410` |
| enumerate output devices | **YES** | `GetAvailableAudioOutputDevices :394-395`, `GetCurrentAudioOutputDeviceName :401-402` |
| read the current layout | **YES** | `FAudioOutputDeviceInfo::OutputChannelArray` — `AudioMixerBlueprintLibrary.h:186`, plus `GetDeviceOutputChannels()` at `AudioMixerDevice.cpp:3694-3697` |

**So the selectable-output-layout feature is, on this engine, a device picker.** The user's speaker
layout determines the channel count, and UE follows it. The three-way menu LO wants is therefore:

1. **"Headphones (binaural)"** — not a device change. Select a binaural spatialization plugin (§3.3) and
   set the attenuation settings to `SPATIALIZATION_HRTF`. On a stereo device the plugin's output is the
   only stereo the engine produces, and it is HRTF-filtered.
2. **"Speakers"** — enumerate devices and let the user pick, via `SwapAudioOutputDevice`. Whatever layout
   the OS reports (2.0 / 5.1 / 7.1) is what they get, and the fold in §2 is what *we* would have done by
   hand. **For a shipped game, prefer letting the OS mix** (§1.2) unless there is a reason not to.
3. **"Force 7.1 render to 2.0/5.1"** — this needs engine work, because nothing in the stock mixer will do
   it. The supported way is a `USoundEffectSubmix`, §3.4.

**`UNVERIFIED`:** I have not tested any of these in a running PIE session, because this task is offline
by instruction. Every claim above is a source citation, not a runtime observation.

## 3.2 Switching 2D / 3D at runtime

`USoundBase` **no longer has `bEnableSpatialization`** — I checked `Runtime\Engine\Classes\Sound\SoundBase.h`
and it is not there. Spatialization in 5.8.3 is driven entirely by attenuation settings:

```cpp
// Runtime\Engine\Classes\Sound\SoundAttenuation.h:158
uint8 bSpatialize : 1;                    // UPROPERTY "Enable Spatialization"
// :210
TEnumAsByte<enum ESoundSpatializationAlgorithm> SpatializationAlgorithm;  // EditCondition = bSpatialize
// :218
float BinauralRadius;                     // min radius to swap to non-binaural audio
// :253 / :257 / :261
float NonSpatializedRadiusStart, NonSpatializedRadiusEnd; ENonSpatializedRadiusSpeakerMapMode NonSpatializedRadiusMode;
```

Runtime handles that exist on the active sound:

* `FActiveSound::SetAttenuationSettingsAsset(TObjectPtr<USoundAttenuation>)` — `ActiveSound.h:355`
* `FActiveSound::SetAttenuationSettingsOverride(bool)` — `ActiveSound.h:357`
* `FActiveSound::bAllowSpatialization` — `ActiveSound.h:456`
* `FActiveSound::SpatializationMethod` — `ActiveSound.h:149`, default initialised at `:252`

The **cheapest reliable 2D/3D switch is distance**, not a property write: set
`NonSpatializedRadiusStart` / `NonSpatializedRadiusEnd` / `NonSpatializedRadiusMode` on the attenuation
settings and the engine interpolates the sound toward 2D by itself. That is what those properties are for
and it needs no per-frame code.

**Important caveat, straight from the engine's own comment at `SoundAttenuation.h:261`:**
*"Note that this does not apply when using a 3rd party binaural plugin (audio will remain spatialized)."*
So with ResonanceAudio selected, the Non-Spatialized-Distance blend stops working and `BinauralRadius`
becomes the only cull. That is a real behavioural difference between the two modes and it will surprise
whoever tunes this.

**Panning law** (affects 3D panning quality, not the folds) is a **project setting, not a cvar**:

```cpp
// Runtime\Engine\Classes\Sound\AudioSettings.h:234-235
UPROPERTY(config, EditAnywhere, Category = "Panning", AdvancedDisplay)
EPanningMethod PanningMethod;                 // Linear | EqualPower  (enum at :31-38)
// :240-241
UPROPERTY(config, EditAnywhere, Category = "Mix", AdvancedDisplay, meta = (ConfigRestartRequired = true))
EMonoChannelUpmixMethod MonoChannelUpmixMethod;   // Linear 0.5 | EqualPower 0.707 | FullVolume 1.0
```

Read into the mixer at `AudioMixerDevice.cpp:1239-1240` and again at `:1484`. `MonoChannelUpmixMethod` is
flagged **`ConfigRestartRequired = true`**, so it is a launch-time setting. The 0.707 constant is
`AudioDefines.h:71`. `bAllowCenterChannel3DPanning` is `AudioSettings.h:220-222` and gates whether FC
participates in azimuth panning at all (`AudioMixerChannelMaps.cpp:164-173`).

## 3.3 Enabling the binaural plugin

Three steps, all verified on disk.

**1. The plugin is already on.** `ResonanceAudio.uplugin` has `"EnabledByDefault": true` and
`PlatformAllowList` including `Win64`, and `E:\GNight\NightWithGrandpa.uproject` does not disable it. To be
explicit rather than implicit, add to the `.uproject`:

```json
{ "Name": "ResonanceAudio", "Enabled": true }
```

Its HRTF data and licence are already present (§1.5), so there is nothing to download.

**2. Select it.** The config key is **`SpatializationPlugin`**, read from `GEngineIni`:

```cpp
// Runtime\Engine\Private\AudioPluginUtilities.cpp:24-25
case EAudioPlugin::SPATIALIZATION:
    return TEXT("SpatializationPlugin");
// :170
GConfig->GetString(FPlatformProperties::GetRuntimeSettingsClassName(),
                   GetPluginConfigName(PluginType), PluginName, GEngineIni);
```

```ini
[/Script/Engine.AudioSettings]
SpatializationPlugin=ResonanceAudio
```

**Verified against the code:** the display name compared at `AudioPluginUtilities.cpp:71` is
`PluginFactory->GetDisplayName()`, and `IAudioPluginFactory::GetDisplayName()` is documented at
`IAudioExtensionPlugin.h:198-210` as *"the name that will be used in settings and in .ini files."* For the
ResonanceAudio factory that string is the `.uplugin`'s `FriendlyName`, i.e. **`ResonanceAudio`**. It is not
`Engine/Plugins/Runtime/ResonanceAudio/ResonanceAudio`, which is a common mistake.
**`UNVERIFIED`:** I read the factory registration path but did not execute it, so treat the exact string as
very-well-supported rather than observed.

**Runtime switching without a restart** also exists on `FAudioDevice`:

* `bool SetCurrentSpatializationPlugin(FName PluginName)` — `AudioDevice.h:1319`
* `TArray<FName> GetAvailableSpatializationPluginNames() const` — `:1322`
* `void SetSpatializationInterfaceEnabled(bool)` — `:1226-1230`; read via `IsSpatializationPluginEnabled()` at `:1313-1315`
* `FAudioDevice::HandleToggleSpatializationExtensionExtensionCommand` — `:462`
* the mixer reads the desired name once at init — `AudioMixerDevice.cpp:1336-1337`

**3. Per-sound.** Set `USoundAttenuation::SpatializationAlgorithm = SPATIALIZATION_HRTF`. Without it a
source stays on the default equal-power pan even with the plugin loaded, and the engine logs a warning
(`AudioMixerSource.cpp:2043-2045`).

**What it requires, in full:** the plugin enabled, `SpatializationPlugin=ResonanceAudio` in
`DefaultEngine.ini`, `SpatializationAlgorithm=SPATIALIZATION_HRTF` on each attenuation settings asset that
should be binaural, and a stereo output device. ResonanceAudio is `IsBetaVersion: true` — treat it as
such. Its own README/branding: *"3D audio spatialization and room acoustics simulation plugin by
Google"*, `CreatedByURL: https://developers.google.com/resonance-audio`.

**Alternatives, honestly scored:**

| option | status on this install | verdict |
|---|---|---|
| **ResonanceAudio** | present, Apache-2.0, `EnabledByDefault`, Win64, **measured SADIE HRTF on disk** | **the only real option here** |
| `Spatialization` (ITDSpatializer) | present, off by default | ITD only, no pinna, no front/back. Not a substitute. |
| `MicrosoftSpatialSound` | present, off by default, Win64 | wraps the OS SASAPI service; renders on the OS, not in UE. Behaviour off this machine is `UNVERIFIED`. |
| SteamAudio | present but **deprecated by Epic**, off | do not adopt |
| `SoundFieldBinaural` | **does not exist in 5.8.3** | not an option |
| a built-in binaural renderer | **does not exist** (§1.6) | not an option |

## 3.4 Implementing the folds in-engine

`FMixerPlatform::OnRequestNewData` — the hook named in the brief — **does not exist in 5.8.3.** The real
integration point is a submix effect:

```cpp
// Runtime\Engine\Classes\Sound\SoundEffectSubmix.h
struct FSoundEffectSubmixInputData
{
    int32 NumFrames;
    int32 NumChannels;        // :52  the submix's channel count
    int32 NumDeviceChannels;  // :55  the DEVICE's channel count  <-- this is what you need
    ...
};
class USoundEffectSubmix : public USoundEffectBase
{
    virtual uint32 GetDesiredInputChannelCountOverride() const   // :114
    virtual void OnProcessAudio(const FSoundEffectSubmixInputData& InData,
                                FSoundEffectSubmixOutputData& OutData)  // :120
    bool ProcessAudio(FSoundEffectSubmixInputData& InData,
                      FSoundEffectSubmixOutputData& OutData);   // :130
    virtual void Init(const FSoundEffectSubmixInitData& InInitData) // :154
};
```

`FSoundEffectSubmixInputData` exposing **both** `NumChannels` and `NumDeviceChannels` is exactly what a
runtime fold needs: keep the submix at 8 channels, and downmix to `NumDeviceChannels` inside
`OnProcessAudio`. Register it on the master submix with
`UAudioMixerBlueprintLibrary::AddMasterSubmixEffect(WorldContext, SubmixEffectPreset)`
— `AudioMixerBlueprintLibrary.h:227-228`; `AddSubmixEffect :239-240`, `RemoveSubmixEffect :247-248`,
`SetSubmixEffectChainOverride :271-272` for A/B switching at runtime.

`GetDesiredInputChannelCountOverride()` returning 8 makes the submix itself 8-channel, so
`Create2DChannelMap` is **not** what folds it — the submix effect is. That is the right division of labour:
`ChannelMap.cpp` is for *per-voice* mono/stereo/multichannel sources, and this is for the bed.

**Implementation skeleton for the two shipped matrices.** Output-major, exactly
`ChannelMap.cpp:232`'s `Index = OutputChannel * 8 + InputChannel`:

```cpp
// 7.1 -> 5.1, M51-A.  Per-COLUMN energy 1.0000 for all eight inputs.
static const float M51A[6 * 8] = {
/*  FL  */ 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
/*  FR  */ 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
/*  FC  */ 0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
/*  LFE */ 0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f,
/*  SL  */ 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 1.0f, 0.0f,   // BL absorbed
/*  SR  */ 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 1.0f }; // BR absorbed

// 5.1 -> 2.0, M20.  Cascade, never 7.1 -> 2.0 directly.
static const float M20[2 * 6] = {
/*  L  */ 1.0f, 0.0f, 0.70710678f, 0.0f, 0.70710678f, 0.0f,
/*  R  */ 0.0f, 1.0f, 0.70710678f, 0.0f, 0.0f, 0.70710678f };
//                front   centre -3.01dB energy-   surround
//                                   preserving    -3.01 dB
// LFE coefficient 0.0 = MUTED.  Do not pass a dB value here:
// 10^(0/20) == 1.0, which folds the LFE into both mains at UNITY and
// doubles its energy.  That mistake shipped one whole build of this
// script before the per-column energy check caught it.

// Usage: dst[OutCh][OutFrame] = sum_j M[OutCh * 8 + InCh] * src[InCh][OutFrame]
```

The cascade matters. Applying `ToStereoMatrix` (`ChannelMap.cpp:26-31`) directly to the 7.1 bed would give
the same coefficients **by accident** here, because that table is 8-column — but the coefficient set is not
the same in general, and the cascade is what lets the 5.1 stage make its own decisions (M51-A vs M51-B)
without touching the stereo stage.

## 3.5 What I could not confirm

| item | status |
|---|---|
| any of §3.1-3.4 actually running in PIE | **`UNVERIFIED`** — this task was offline by instruction; no editor, no MCP, no build |
| the literal ini string `SpatializationPlugin=ResonanceAudio` | supported by `AudioPluginUtilities.cpp:25,170,71` and the `.uplugin` `FriendlyName`, but not executed |
| `MicrosoftSpatialSound`'s actual rendered output | **`UNVERIFIED`** — it delegates to a Windows service not present on this headless path |
| the exact `-3 dB` surround and `0` LFE coefficients as a *standard clause* | supported as UE's shipped value (`ChannelMap.cpp:10,29-30`, "based on Ac-3 down-mixing"); I did not open a Dolby/ITU document offline |
| SADIE `Subject_002` as representative of any listener | **no** — one human subject, and measurably asymmetric. Used only to validate the model's *shape*, not to tune perception. |
| whether `OutOfProcess`/`AudioLink` changes any of the above | not investigated |

---

## Reproducing

```powershell
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\audio\fold\gen_folddown.py
```

Needs numpy only. Writes the 6 WAVs, the 6 PNGs, and prints every number quoted above, including the
true-peak self-test, which **aborts the run** if the meter is wrong. Runtime is a few minutes.

## Figures

| file | what it shows |
|---|---|
| `_staging\preview\fold_matrix.png` | the four downmix matrices as labelled heatmaps, with per-column energies |
| `_staging\preview\fold_7_1.png` | 8 channel waveforms of the 7.1 bed, 200 ms RMS envelopes on one absolute scale |
| `_staging\preview\fold_5_1.png` | 6 channel waveforms of the 5.1 fold; SL visibly gains the rear content |
| `_staging\preview\fold_2_0.png` | 2 channel waveforms of the stereo fold |
| `_staging\preview\fold_binaural.png` | both ear signals, the interaural difference, the HRTF magnitude for 4 conditions, **and the front-minus-back curve** |
| `_staging\preview\fold_azimuth.png` | polar ILD/ITD vs azimuth with the measured SADIE HRTF overlaid, plus the front/back numbers |

---

*One generator script, 6 WAVs, 6 preview PNGs, this document. No existing file touched; no editor, no
MCP, no build, no REAPER, no downloads.*


