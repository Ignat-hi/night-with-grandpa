# Audio & voice audit — 2026-10-01

**Scope:** objectives #12 and #6 — MetaSounds, the 7.1.4 mix, reverb zones, rain/wind loops,
and the voice pack. **READ-ONLY audit.** REAPER was not launched, the editor was not launched,
nothing was built, and no existing file was modified. Only this report was written.

**Every line reference below was produced by a command run on 2026-10-01 in this session**, and
each negative claim carries a positive control. Where a fact could not be established without
launching the editor or REAPER it is marked `UNVERIFIED` rather than asserted.

---

## 0. The four answers, up front

| Question | Answer |
|---|---|
| **Is the Halo Upmix instance present or lost?** | **PRESENT.** 30/30 in `_a6`, 30/30 in `_a8`, 20/20 SFX projects in each, real serialised state, `BYPASS 0`. The published "lost" diagnosis is **refuted**. |
| **Real cause of the 12-channel collapse?** | **Determined.** Not project state — the pre-fix and post-fix `.rpp` are byte-identical except the output path. It is a **render-time** failure: the render passed a stereo pass-through and REAPER zero-padded channels 3–12. Validation was **byte-size only**, so 10 silent channels passed silently. |
| **Is 7.1.4 achievable?** | **No, not on this machine.** The engine can represent 12 channels; the **Windows render endpoint is 2 channels** (measured live). The honest deliverable is a binaural/HRTF mix, which is what already ships. |
| **True voice counts** | **22 playable lines, 44 WAV files (22 × RU/EN), 43 VoxCPM2 + 1 procedural, 16-bit mono 48 kHz, Apache-2.0.** The objective's "44 XTTS-v2 lines" is wrong on the count *and* the engine. |

---

## 1. The Halo instance: present, not lost

### 1.1 The claim being refuted

`Research\sfx_714_channels_2026-09-30.md:15-16` states:

> all 20 SFX - carry a **NUGEN Halo Upmix** instance; in `Audio\REAPER\_a8` **all 20 SFX projects
> lost that instance entirely**

and `:154` tabulates `Audio\REAPER\_a8\A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp` as
**absent**, and `:369` names the root cause as *"the A8 pass dropped the NUGEN Halo Upmix instance
from all 20 SFX projects."*

### 1.2 Direct evidence — the instance, with its state block

`Audio\REAPER\_a8\A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp` (2306 lines) carries a five-plugin
master chain. The Halo instance is at **line 188**, with the bypass line immediately above at
**line 187**:

```
187:  BYPASS 0 0 0
188:  <VST "VST3: NUGEN Halo Upmix (NUGEN Audio)" "NUGEN Halo Upmix 64bit.vst3" 0 "" 1422640546{0CDBB66985D548A94E47415555505830} ""
```

Per the brief's own trap — *a plugin name is a string, not proof it loaded* — the state block was
decoded rather than the name read. The block runs **1017 base64 chunks** to line 1205, decodes to a
JUCE `MYPLUGINSETTINGS` document, and contains a fully-populated, non-default configuration:

- `PRESETNAME="CURRENT PRESET"`, `<PRESET ROUTING="0" …>`, and ~46 serialised `PRESET` slots
  (`W3`, `W7` and `PRESET0`…`PRESET45`).
- `Bypass="0"` inside the active preset — bypassed **off** twice over: once in the host chain
  (`BYPASS 0 0 0`) and once in the plugin's own state.
- Non-default DSP values, so this is a configured instance and not a fresh-insert default:
  `Lfe="1"`, `LfeSplit="0.75"`, `Diffusion="0.619999976346969604"`,
  `DownmixC="0.3280000905990600586"`, `BackBoost="0.26170659065246582031"`,
  `FadeSB="0.85365855693817138672"`, `CollD="0.3280000905990600586"`, `MixType="0"`.
- A full per-channel control set for a 12-output bus: `Mute0`…`Mute11`, `Solo0`…`Solo11`,
  `Trim0`…`Trim11`, plus `MonitorLsRs`, `MonitorLtsRts`, `MonitorCLF`.

The other three plugins in the chain (`Gullfoss Master` serial `1213712131`, `Pro-L 2` serial
`1938458649` ×2, `INTENSITY 2` serial `862038868`) also carry state blocks, and `Pro-L 2` carries
the literal string `Default Settings` in its own preset.

### 1.3 Full sweep, with positive controls

An anchored regex `^\s*<VST\s+"VST3: NUGEN Halo Upmix` was run over all three project sets, and
each hit was required to have **both** a `BYPASS` line and a non-trivial state block:

| Set | Projects | Halo present | Halo with state block | Halo **bypassed** | SFX projects | SFX with Halo |
|---|---|---|---|---|---|---|
| `_a6` | 30 | **30** | 30 | **0** | 20 | **20** |
| `_a8` | 30 | **30** | 30 | **0** | 20 | **20** |
| `_a8fix_2026-09-30` | 20 | 20 | 20 | 0 | 20 | 20 |

**Positive controls, because a zero proves nothing on its own:**

- *Fake-plugin control.* The sentinel `NO_SUCH_PLUGIN_QQQ` was searched for in every file: **0
  hits** in all three sets. The instrument can report a genuine zero.
- *Known-present control.* `Gullfoss Master` → **30/30** in `_a8`; `Pro-L 2` → **30/30** projects,
  60 `<VST>` headers (two instances each). The instrument finds what is there.
- *Per-plugin census of `_a8`:* Pro-L 2 → 60, **Halo Upmix → 30**, INTENSITY 2 → 30,
  Gullfoss Master → 30. Halo is in **every** project, not 20 of 30.

**Verdict: the "lost instance" diagnosis is false.** The file the document lists as `absent`
exists and is 173 531 bytes.

### 1.4 The 141 628-byte claim is also false

`:334` asserts the `.rpp` files *"lost 141,628 bytes."* Measured `_a8` minus `_a6` across all 30
matched projects:

- SFX_B1 projects: **−2 226 to −2 242 bytes** each (e.g. `A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp`
  175 757 → 173 531).
- SFX_B2 projects: **+62 to +78 bytes** — they *grew*.
- MUSIC projects: −1 412 to −1 428 bytes.
- **Total across all 30: −35 960 bytes**, not −141 628.

A dropped Halo instance would have removed its ~100 KB state block. The files lost ~2 KB. The
arithmetic is incompatible with the claim.

---

## 2. The 12-channel collapse: cause determined

### 2.1 The measurement, reproduced with an independent instrument

A from-scratch RIFF walker (PowerShell; validated first against a known-stereo file, which it
correctly reported as `NON-ZERO CHANNELS: 2 / 2`) measured absolute per-channel peaks:

| File | Channels | Per-channel peak | Live channels |
|---|---|---|---|
| `Rendered\A8_resplit\A8_16bit\A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` (pre-fix, 29.09) | 12 | `13600, 13600, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0` | **2 / 12** |
| `Rendered\A8fix_2026-09-30\16bit\A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` (post-fix, 30.09) | 12 | `11608, 11608, 2474, 2724, 1682, 1682, 608, 608, 241, 241, 17, 17` | **12 / 12** |
| `Rendered\A8_resplit\A8_16bit\A8_MUSIC_MASTER_ARCHIVE_12CH_48k_16b.wav` (control) | 12 | `13000, 13240, 2256, 2403, 5768, 5563, 1847, 1867, 4155, 4170, 455, 447` | **12 / 12** |

The refutation's `[13600, 13600, 0×10]` is **confirmed exactly**.

### 2.2 The "fix" contains no fix

`Compare-Object` between the pre-fix and post-fix project, line by line, over all 2 306 lines,
returns **exactly two differing records**, and both are the same field:

```
=>   RENDER_FILE "E:\GNight\Audio\Rendered\A8fix_2026-09-30\16bit"
<=   RENDER_FILE "E:\GNight\Audio\Rendered\A8_resplit\A8_16bit"
```

**No plugin was added, removed, reordered, re-bypassed or re-parameterised. No routing changed. No
mixer setting changed.** The two projects are the same mix, pointed at a different folder.

Yet the rendered audio is different — SHA256 `38CAD4F0…` (pre) vs `51CC49DF…` (post); likewise
SFX_B2 and SFX_B1 8CH. **Same project, two renders one day apart, different channel content.**

### 2.3 Therefore the cause is render-time, and the signature names it

Two facts constrain the explanation hard:

1. **Project state cannot be the cause**, because the project is byte-identical.
2. **The pre-fix pattern is a 2-channel pass-through padded to 12, not a broken upmix.** Channels 1
   and 2 are *bit-identical* at `13600` and channels 3–12 are *exactly* zero. A Halo instance that
   was running with a broken matrix or bad parameters would produce **non-zero but wrong** numbers
   on 3–12. Exact zeros plus an identical stereo pair is what a track receives when the plugin
   contributes two channels and the host zero-pads the rest.

The post-fix peaks are the positive control for that reading: `11608, 11608` then symmetric
attenuating pairs `2474/2724`, `1682/1682`, `608/608`, `241/241`, `17/17`. That is a correlated
stereo signal being up-mixed with per-pair roll-off — genuine Halo work across a 12-out bus.

**Cause:** at the time of the 29.09 render the Halo VST3 did not present a 12-channel output bus
to the host, so REAPER rendered a 2-channel stream and zero-padded the remaining ten. The VST3
**state was in the project the whole time** — the failure was in instantiation/negotiation at
render time, not in the saved file.

`Audio\REAPER\_renders\_a6_prompt_watch.log` is direct evidence that a modal dialog was
auto-answering **"No"** during the sibling render batch:

```
17:07:43 dismissed REAPER Query (No) #1
…
19:05:48 watcher exiting, total dismissed = 19
```

**19** modal REAPER prompts were dismissed with **No** on 28.09. A VST3 that declines to load, or a
licence/registration prompt answered in the negative, is precisely a mechanism by which an instance
contributes nothing at render time while remaining fully present in the project. This log is on
disk and is the closest thing to a direct record of the failure mode. `UNVERIFIED`: this watcher
is from the `_a6` batch, not the `_a8` one — no `_a8` prompt watcher exists on disk
(`_a8_reaper_err.txt` and `_a8_reaper_out.txt` are both 0 bytes). The A8 render had the same
shape of unattended batch execution, so the mechanism carries over, but the A8 prompt record
itself is missing.

### 2.4 Why nobody caught it: the gate measured the wrong thing

`Audio\REAPER\_a8\_a8_render_log.txt` shows the batch validated renders by **byte size against a
prediction**, and the prediction was itself computed from the collapsed output:

```
02:16:35  START SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch (pred 148205538 bytes)
02:23:04  DONE  SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch  OK  size=148205538  pred=148205538  389.7s
```

`size == pred` → `OK`. **Ten channels of digital silence passed a green gate**, because ten
silent 16-bit channels occupy exactly as many bytes as ten loud ones. A size check can never
detect this class of failure. The same log also records a 2 h 13 m outlier
(`SFX_B1_5_1_24b_6ch … 7970.8s` against 169.2 s for its 16-bit twin) and one hard failure
(`SFX_B1_8CH_16b_8ch NO_FILE(rc=4294967295)`), i.e. 9/10 good.

### 2.5 What the published document should say

Its **symptom** is right and reproducible: the 29.09 SFX 12-channel renders are `[13600, 13600,
0×10]`. Its **mechanism** is wrong at every joint. Action step 2 (`:278`, *"20 files will be edited
to insert the Halo instance"*) is **already satisfied** — inserting a second Halo into 20 projects
would have produced a double upmix, not a fix.

---

## 3. The 7.1.4 hardware ceiling — stated plainly

### 3.1 The engine is not the blocker

`SPEAKER_Count = 8` is **confirmed** — but it is the *legacy* enum, and it is not the mixer:

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h:5-16`

```cpp
enum EAudioSpeakers : int
{						//	4.0	5.1	6.1	7.1
	SPEAKER_FrontLeft, … SPEAKER_LeftBack, … SPEAKER_RightBack,
	SPEAKER_Count
};
```

Eight enumerators before `SPEAKER_Count` ⇒ `SPEAKER_Count = 8`. It tops out at 7.1 and has no
height channels. It is **not** what the 5.8 mixer uses.

The mixer's own ceiling is higher. `Engine\Source\Runtime\AudioMixerCore\Public\AudioMixerChannel.h:60`:

```cpp
inline constexpr int32 MaxSupportedChannel = TopCenter;
```

`TopCenter` is enumerator index **11** (`FrontLeft`=0 … `SideRight`=10, `TopCenter`=11) — a
**12-slot** channel model, with `TopFront*`/`TopBack*` defined above it. So **the engine can carry
12 channels.** One caveat stated honestly: UE's 12-slot order is *not* the Dolby Atmos 7.1.4 order,
so even at 12 channels this would be a UE-shaped surround bus, not a true Atmos bed.

### 3.2 The Windows endpoint is 2 channels — measured live

Queried this session through `IMMDeviceEnumerator::GetDefaultAudioEndpoint` →
`IAudioClient::GetMixFormat`, on the live OS, for every endpoint role:

```
RENDER  eConsole        : wFormatTag=0xFFFE (extensible) nChannels=2 rate=48000 bits=32 layout=STEREO
RENDER  eMultimedia     : wFormatTag=0xFFFE (extensible) nChannels=2 rate=48000 bits=32 layout=STEREO
RENDER  eCommunications : wFormatTag=0xFFFE (extensible) nChannels=2 rate=48000 bits=32 layout=STEREO
CAPTURE eConsole        : wFormatTag=0xFFFE (extensible) nChannels=2 rate=48000 bits=32 layout=STEREO
```

**The default render endpoint is 2 channels.** The claim is **true and now measured directly**, not
inherited. `waveOutGetNumDevs() = 9` devices exist, but the active one is stereo. The 7.1.4 claim
in hardware terms is a virtual/dummy endpoint (e.g. `VB-Audio Cable` is installed per
`Win32_SoundDevice`), which is not a delivery target for a game.

### 3.3 What the project actually configures, and the trap in it

`Config\DefaultEngine.ini` (864 lines):

| Line | Value | What it is |
|---|---|---|
| `:26` | `AudioMaxChannels=32` | **concurrent voice** limit |
| `:28` | `SpatializationPlugin=Resonance Audio` | binaural object-based spatializer |
| `:30` | `ReverbPlugin=Resonance Audio` | convolver |
| `:620` | `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=8)` | **per-quality-level voice** limit |
| `:667` | `DefaultAudioCompressionType=PCM` | lossless — see note below |

⛔ **The two `MaxChannels` values are voice limits, not speaker counts.** `Research\AudioMaxChannels_SETTLED.md`
settled this from source: both doc comments read *"channels (voices)"* /
*"simultaneous voices"*, and the platform value is a `min()` against the global setting. **8 voices
is not 8 speakers.** The quality level is even *named* `"GN 48kHz 7.1"` while carrying
`MaxChannels=8`, which is precisely the coincidence that misleads — a label is not a layout.
Changing either to chase 7.1.4 tunes the wrong knob and would audibly drop the mix.

⛔ **Doc drift found:** `GDD.md:8` states the configuration uses
`DefaultAudioCompressionType=RADAudio` (**lossy**). `DefaultEngine.ini:667` says **`PCM`**. The GDD
is stale on this point. Flagged, not fixed (read-only audit).

⛔ **`bSpatializeAllSources=True` is the structural blocker.** It is what the GDD itself identifies
at `:155`: *"наушничный HRTF, который даунмиксит в 7.1.4 … 7.1.4 и HRTF взаимоисключающие"* — an
HRTF spatializer that **downmixes**, and 7.1.4 and HRTF are mutually exclusive.

### 3.4 Verdict

> **A true 7.1.4 mix is not achievable on this machine, and is not achievable in the shipped
> configuration at all.** The engine permits 12 channels; the OS endpoint delivers 2; and the
> project runs a binaural HRTF spatializer that downmixes by construction. This is *impossible*,
> not *unconfigured*.

**The honest deliverable, which already ships:** a **binaural / HRTF** mix — which is what the
12-channel REAPER masters exist to *feed*, via a downmix, not to be played. Concretely:

- The 12-channel archives are a **production intermediate**, not a runtime format. Keep them; they
  are correct (12/12 live post-fix) and they are the right source for the downmix.
- The runtime target is **stereo binaural**, produced from those masters.
- `GDD.md` should be amended to state 7.1.4 as a **target withdrawn on hardware grounds**, with
  this measurement as the reason. It already half-admits this at `:41`.
- Do **not** change `AudioMaxChannels` or the `MaxChannels=8` voice limit. Both are correct as
  voice caps and both are unrelated to layout.

---

## 4. Voice provenance — the real numbers

### 4.1 The objective's "44 XTTS-v2 lines" is wrong on both axes

Counted directly on disk:

```
WAV count in Audio\Voice: 44
  grandma: 8    grandpa: 16   ignat: 20
  ru=22   en=22
POSITIVE CONTROL: files matching *_zz.wav = 0
```

And the playable set, from source — `Source\GrandpaNight\GNVoiceSubsystem.h:57-63`:

```cpp
enum class EGNVoiceLineId : uint8
{
	None = 0,
	Ignat01, … Ignat10,
	Grandpa01, … Grandpa08,
	Grandma01, … Grandma04,
};
```

23 enumerators, of which `None = 0` is a sentinel ⇒ **22 playable lines** (10 Ignat + 8 Grandpa +
4 Grandma), × RU/EN ⇒ **44 files**. Format verified by RIFF parse on sampled files —
`grandpa_01_ru`, `grandpa_01_en`, `ignat_01_ru`, `grandma_04_en` all report
`af=1 ch=1 sr=48000 bits=16` ⇒ **16-bit mono 48 kHz PCM**.

| Fact | Value | Source |
|---|---|---|
| Playable lines | **22** | `GNVoiceSubsystem.h:57-63`, derived |
| WAV files | **44** (22 RU + 22 EN) | counted on disk, positive control 0 |
| Engine | **VoxCPM2 (OpenBMB), Apache-2.0** | 43 files |
| Exception | `grandpa_01_ru.wav` — **procedural**, no TTS | `PACK_PROVENANCE.md`; `AUDIO_SOURCES.md:221` |
| Format | 48 kHz · mono · PCM_16 | RIFF parse, this session |
| Superseded | XTTS-v2 / CPML pack, archived **outside** `Audio\Voice\` on 2026-09-28 | `AUDIO_SOURCES.md:17-24` |

### 4.2 The project's own registry already carries the correction

`AUDIO_SOURCES.md:17` is headed *"CORRECTION 2026-09-30 - the 44 voice lines are VoxCPM2, not
XTTS-v2"*, and `:156` records why the engine name matters: *"The model is VoxCPM2, not XTTS-v2 …
Not a version typo — a different model on a different architecture."* `:35` records the method:
SHA256 of every file matched against 7 candidate packs → **43 VoxCPM2 + 1 procedural**;
`:38` → **0 / 44** match the archived XTTS baseline, so the swap is real, not a rename. `:45` adds
that 48 kHz is **native** to VoxCPM2, not an upsample.

So the objective is stale against the repository, not merely imprecise. `PACK_PROVENANCE.md`
independently documents the same 44/22/43+1 figures and the reason `grandpa_01_ru` is procedural
(Grandpa's cue is a hush, `"тс-с-с"`; every TTS pronounces it as a word — VoxCPM2's fricative ratio
measures **0.042**, the lowest of the three packs).

**A 44-file pack is not "44 lines."** The 44 is the RU×EN expansion of 22. Both numbers are
correct and mean different things; the objective collapsed them.

### 4.3 One open residual, unchanged

`AUDIO_SOURCES.md:159` and `:451-453`: Apache-2.0 covers the VoxCPM2 **model and outputs**, but
the pack's voice identity was cloned from CC BY-NC-SA 4.0 reference audio in
`Audio\Voice\silero_backup\` (that folder **does** exist on disk — verified). The model licence does
not obviously relicense a cloned voice identity. The 44 lines are therefore marked `YES*` —
permissive on the model, with the identity residual open. This is a real, unresolved item and is
**not** cleared by this audit.

### 4.4 Subtitles

`Audio\Voice\subtitles.json` holds **22 entries** with separate `dur_ru` / `dur_en` measured PCM
lengths; `subtitles.srt` / `subtitles_en.srt` are per-language. The contract is that RU and EN must
never share a timeline. The 360 s PIE run shows voice lines firing and resolving —
`_staging\H_runH_allgn.log:7186` `voice=EGNVoiceLineId::Grandpa01 played=1` and `:15668` the same.

---

## 5. Reverb zones and ambience loops

### 5.1 Reverb zones — 3 AudioVolumes in the park, no GDD zone-id scheme exists

`_staging\park_census.json`, `by_class` for `L_ParkNight` (314 actors total):

```json
"AudioVolume": 3,
"PlayerStart": 2, "StaticMeshActor": 289, "PointLight": 11, …
```

Three `AudioVolume` actors are confirmed. **But the GDD defines no zone ids at all.** A regex for
`RE_GN_\w+` over `GDD.md` returns **NONE** — the `RE_GN_Factory_Hall` / `RE_GN_Factory_Bay` naming
that `Source\GrandpaNight\Tests\GameplayFactoryTests.cpp:340-397` asserts is a **test-authored**
convention, not a GDD spec. So "reverb zones authored per the GDD's zone ids" is not a claim that
can be true: **the GDD has no zone ids.**

What *is* established: the factory is asserted to carry two `AudioVolume` zones with distinct
reverb assets, authored deliberately ("one volume with two names is a corridor" —
`GameplayFactoryTests.cpp:375-376`). `UNVERIFIED` for this session: the **names** and reverb-asset
bindings of the **park's** 3 `AudioVolume` actors. Naming them requires the editor (read-only
constraint), and `park_census.json` records class counts only, not per-actor labels for them.

Per `GDD.md:156`, the convolver reverb chain for rain (`AudioMixerRealtime` + `FAudioEffects`) is
*"не подтверждены"* — the impulses and the chain are **not confirmed**. `ReverbPlugin=Resonance
Audio` is set in config, so a reverb plugin path exists; the per-zone impulse assets are a separate,
unproven question.

### 5.2 Rain and wind loops — they exist, load, and play

Proven in the full 360 s PIE run `_staging\H_runH_allgn.log` (28 278 lines), exact lines:

```
3303: loaded E:/GNight/Audio/Generated/Park_Ambience.wav: 1 ch, 48000 Hz, 12.00 s, 1125 KB, source 16-bit -> 16-bit (looped)
3304: loaded E:/GNight/Audio/Generated/Wind_Bed_Low.wav: 1 ch, 48000 Hz, 12.00 s, 1125 KB, source 16-bit -> 16-bit (looped)
3306: MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB][room:silent] … pool=0/12 cached=2/2.20MB spatial=1 ear=0 …
```

**Both ambience beds load and are active**, looped, **mono 12.00 s**, resolved from the loose
`Audio\Generated\*.wav` path — *not* from the imported `.uasset` copies. `pool=0/12` confirms 12
mixer voices available and 0 in use. `spatial=1` confirms spatialization is on.

**Positive control for the zero:** the live `Saved\Logs\NightWithGrandpa.log` returns **0** hits for
`Rain_Bed`, `Wind_Bed`, `Park_Ambience` and `LogGNLog` — and that zero is **correct**, because that
log is an editor-only session (it opens `Log file open, 10/01/26 12:56:02`, 3 355 lines, and its
category histogram is `LogModuleManager` 906 / `LogConfig` 518 / `LogPluginManager` 315 / … with no
gameplay logging at all). The instrument was validated on the same command against a log that does
carry the lines.

### 5.3 Three precise defects this exposes

1. ⛔ **The rain slot is fed by `Park_Ambience`, not by any rain asset.** `Rain_Bed` appears
   **0 times** in the 28 278-line run, while `Rain_Bed_Heavy`, `Rain_Bed_Medium` and
   `Wind_Bed_Gusty` all exist on disk *and* as imported `.uasset`s — and are never played. The
   director's own comment explains the choice: `GNAudioDirector.cpp:568` *"Quiet park night.
   Park_Ambience already carries rain (MANIFEST.md §2…)"*. So "3 of the 4 rain/wind beds are dead
   weight" is the accurate statement; the "rain loop" the objective asks about is real but is
   `Park_Ambience` doing double duty.
2. ⛔ **The SFX layer is silent in this run.** Every `BEAT` line carries `sfx=none`
   (`H_runH_allgn.log:7177, 11291, 15661, …`), and `:7177` says so explicitly:
   `sfx=none-no-clock-tick-asset`. The only one-shots that fired are music beds (`:7181`
   `MUS_Chase_1 … started=1`, `:15665` `MUS_Chase_2 … started=1`) and one stinger (`:28269`
   `STG_Win_Dawn … played=1`). The 61 registered clips exist; the beat system requests almost none,
   and the one asset it does want is missing.
3. ⚠ **`ear=0`** on `:7181` and in the MIXER line — the binaural ear path is **off** in this
   configuration. Combined with §3.3 this means the runtime is running plain stereo spatialization,
   not the HRTF the GDD describes. Worth reconciling.

⛔ **Whispers / ambience layer: ABSENT** — `AUDIO_SOURCES.md:295` records it as a tracked gap,
distinct from the 44 spoken lines.

---

## 6. Corrections this audit puts on the record

| # | Claim | Source | Verdict |
|---|---|---|---|
| 1 | "All 20 A8 SFX projects lost the Halo Upmix instance" | `sfx_714_channels_2026-09-30.md:15-16, 369` | ❌ **FALSE.** 20/20 present, state block intact, `BYPASS 0` |
| 2 | `_a8\A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp` is `absent` | `:154` | ❌ **FALSE.** Exists, 173 531 B |
| 3 | "the `.rpp` files lost 141,628 bytes" | `:334` | ❌ **FALSE.** −35 960 B total; SFX_B2 *grew* |
| 4 | "A8 dropped the instance"; SFX upmix "worked in A6, absent in A8" | `:91, 143` | ❌ **FALSE as to mechanism.** The A6-vs-A8 difference is render-time, not file state |
| 5 | SFX 12-ch peaks `[13600, 13600, 0×10]` | refutation brief | ✅ **CONFIRMED** exactly, independently |
| 6 | `SPEAKER_Count = 8` | objective | ✅ **TRUE** (`AudioSpeakers.h:15`) — but legacy enum, not the mixer |
| 7 | Engine cannot do 12 channels | implied | ❌ **FALSE.** `MaxSupportedChannel = TopCenter` = index 11 ⇒ 12 slots (`AudioMixerChannel.h:60`) |
| 8 | WASAPI endpoint is 2 channels | brief | ✅ **TRUE, measured live**, all three roles |
| 9 | "44 XTTS-v2 lines" | objective | ❌ **WRONG twice.** 22 lines, VoxCPM2/Apache-2.0 (+1 procedural) |
| 10 | GDD defines reverb zone ids | brief | ❌ **FALSE.** Zero `RE_GN_*` in `GDD.md`; the scheme is test-authored |
| 11 | Rain/wind loops exist and play | brief | ✅ **TRUE**, with the defect in §5.3.1 |
| 12 | `DefaultAudioCompressionType=RADAudio` (lossy) | `GDD.md:8` | ❌ **STALE.** `DefaultEngine.ini:667` = `PCM` |
| 13 | The A8fix project contains a mix fix | brief | ❌ **FALSE.** Byte-identical to `_a8` but `RENDER_FILE`; it is a **re-render** |

---

## 7. Recommended next steps (not performed — read-only)

1. **Correct `Research\sfx_714_channels_2026-09-30.md`.** Preserve §2 (the measured
   `[13600, 13600, 0×10]` symptom) and retract §3.3 and the root-cause line, per the project's
   established practice of keeping retractions as retractions.
2. **Change the render gate from byte-size to per-channel peak.** The current gate
   (`_a8_render_log.txt`, `size == pred`) provably cannot detect digital silence on any channel.
   A 12-channel render should assert `non-zero channels == declared channel count`. This one
   change would have caught the original defect on 29.09.
3. **Keep a prompt watcher for unattended render batches** and archive it per set, not just for
   `_a6`. The 19 `"No"` dismissals are the only direct trace of the failure mode and the `_a8`
   equivalent is missing.
4. **Resolve the `ear=0` vs HRTF contradiction** (§5.3.3) and wire the three unused rain/wind beds
   or remove them from the registry, so the asset count stops overstating what ships.
5. **Reconcile the 61-clip SFX registry against a run where `sfx=none` on every beat**, and author
   or drop the missing clock-tick asset.
6. **Amend `GDD.md`** to record 7.1.4 as withdrawn on hardware grounds, with §3 as the measurement,
   and to fix the `RADAudio` → `PCM` drift at `:8`.

---

## 8. Evidence index

**REAPER projects** — `Audio\REAPER\_a6\*.rpp` (30), `_a8\*.rpp` (30), `_a8fix_2026-09-30\*.rpp` (20);
`A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp:187-188` (BYPASS + `<VST>`), `:188-1205` (state block,
1017 chunks).

**Renders** — `Audio\Rendered\A8_resplit\A8_16bit\A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav`
(2/12 live), `…A8fix_2026-09-30\16bit\…` (12/12 live), `…A8_resplit\A8_16bit\A8_MUSIC_MASTER_ARCHIVE_12CH_48k_16b.wav`
(12/12, control). SHA256 pairs: `38CAD4F0…`/`51CC49DF…`, `D9B631B8…`/`FB7BD333…`,
`4A9FB818…`/`0D622430…`.

**Render logs** — `Audio\REAPER\_a8\_a8_render_log.txt` (byte-size gate, the 7 970.8 s outlier,
the `NO_FILE`), `Audio\REAPER\_renders\_a6_prompt_watch.log` (19 × `dismissed REAPER Query (No)`).

**Engine** — `AudioSpeakers.h:5-16` (`SPEAKER_Count = 8`); `AudioMixerChannel.h:60`
(`MaxSupportedChannel = TopCenter`); `Engine/Build/Build.version` (5.8.3, CL 58210709, branch
`++UE5+Release-5.8`); `Research\AudioMaxChannels_SETTLED.md` (voice-vs-layout semantics).

**Endpoint** — live `IMMDeviceEnumerator`/`IAudioClient::GetMixFormat`: 2 ch / 48 kHz / 32-bit /
`0xFFFE`, all three render roles.

**Voice** — `GNVoiceSubsystem.h:57-63`; 44 WAVs on disk (22 RU + 22 EN, fake-suffix control 0);
`Audio\Voice\PACK_PROVENANCE.md`; `AUDIO_SOURCES.md:17, 35, 38, 45, 156, 221, 295`;
`Audio\Voice_Upgrade\voxcpm2\`, `procedural\`, `_archive_xttsv2_cpml_20260928\`, `chatterbox\`.

**Levels / ambience** — `_staging\park_census.json` (`AudioVolume: 3`); `GDD.md:8, 41, 155, 156`;
`GameplayFactoryTests.cpp:340-401`; `GNAudioDirector.cpp:255-258, 536-539, 568`;
`_staging\H_runH_allgn.log:3303, 3304, 3306, 7177, 7181, 7186, 15665, 15668, 28269, 28270`.

**Config** — `DefaultEngine.ini:26, 28, 30, 620, 667`.

**Instruments written for this audit** (temp dir, outside the repo): `halo_probe2.ps1` (FX-chain
enumerator with state decode), `sweep.ps1` (30/30 sweep with fake-plugin and known-present
controls), `wavpeak2.ps1` / `wavpeak3.ps1` (RIFF walker + per-channel peaks, validated on a
known-stereo file), `endpoint2.ps1` (Core Audio `GetMixFormat`).

**`UNVERIFIED` register:** names/reverb bindings of the park's 3 `AudioVolume` actors (needs the
editor); presence of an A8-era prompt watcher (the file does not exist — the A8 record is absent,
not negative); whether a human has listened to any of the 44 voice lines (`AUDIO_SOURCES.md:278`
records 1 of 44 ever observed `audible=1`, and this audit does not improve on that); the
voice-identity licence residual (§4.3).
