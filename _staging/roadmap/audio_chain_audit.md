# Runtime audio chain — read-only audit

**Lane:** audio-chain audit (read-only). **Date:** 2026-12-07.
**Scope:** the four runtime paths named in the brief — bed music, voice, spatial/downmix,
SFX — traced in the *current working tree*, because other lanes were editing these files
while this audit ran. No project file was modified; this receipt is the only write.
No build, no editor, no commit.

**Pinned versions.** Every `file:line` below was read at these bytes. A later edit by
another lane invalidates the line numbers, not necessarily the finding.

| File | Bytes | mtime | sha256[0:16] | Lines |
|---|---:|---|---|---:|
| `Source/GrandpaNight/GNAudioDirector.cpp` | 152 843 | 2026-12-07 15:19:55 +0500 | `357c3dcaf2601e93` | 3 543 |
| `Source/GrandpaNight/GNAudioDirector.h` | 71 082 | 2026-12-07 06:24:16 +0500 | `b8d1fbef335ed691` | 1 467 |
| `Source/GrandpaNight/GNSpatialDownmix.cpp` | 36 943 | 2026-12-07 13:12:13 +0500 | `fbd06bc24776966b` | 953 |
| `Source/GrandpaNight/GNSpatialDownmix.h` | 26 251 | 2026-12-07 06:09:42 +0500 | `e5c484acec3a0add` | 558 |
| `Source/GrandpaNight/GNVoiceSubsystem.cpp` | 37 472 | 2026-12-07 13:12:09 +0500 | `131674127fdb5323` | 962 |
| `Source/GrandpaNight/GNVoiceSubsystem.h` | 11 719 | 2026-12-07 12:34:29 +0500 | `b324dd538fe52bf3` | 298 |

Engine references are UE 5.9 at `E:\fortnite\UE_5.9` (CL 60738873).

---

## 0. Executive summary

| Path | Verdict |
|---|---|
| 1. Bed music (`UGNAudioDirector`) | **OK on the start path** — every start and re-assert carries the player trim; **DEFECT D1** in the *live* re-level path (cancels an in-flight crossfade fade-out); **D5** one-shots are not re-levelled |
| 2. Voice (`UGNVoiceSubsystem`) | **OK.** Mono is enforced at the parser, the refusal is explicit, and the subtitle window is sample-derived |
| 3. Spatial / downmix (`GNSpatialDownmix`) | **DEFECT D2** — the custom DSP stage is unreachable on *every* device (engine slaves submix width to device width); **DEFECT D3** — "attached" is logged even when the effect was never added. The 2-channel HRTF contract is actually delivered by **Resonance Audio**, not by this stage |
| 4. SFX / attenuation | **DEFECT D4** — the Endo (antagonist) bus has **zero shipping callers**; the only spatialized shipping source is the player's own footsteps. Attenuation itself is code-built and consistent |

The single most important sentence: **the project's binaural layer is Resonance Audio
(configured, enabled, HRTF by default); `GNSpatialDownmix` is a second, custom binaural
implementation that provably never executes a single DSP sample.**

---

## 1. Bed music path — `UGNAudioDirector`

### 1.1 Where clips load

- Registry: `GClipTable` from `GNAudioDirector.cpp:292` (comment at `:273`) — 6 looped
  beds, 18 footsteps, 11 props, 4 stingers, 8 Endo layers, 2 thunder, and 12 music cues
  at `:360-371`. Music loop flags are explicit:

  ```
  GNAudioDirector.cpp:360  { TEXT("MUS_Ambient_Park"),            true,  EGNClipLane::Music },
  GNAudioDirector.cpp:364  { TEXT("MUS_Menu_Title"),              true,  EGNClipLane::Music },
  GNAudioDirector.cpp:365  { TEXT("CS_INTRO_Arrival"),            false, EGNClipLane::Music },
  ```

- Path building: `ClipFilePath` `:2540`; cache and load: `ResolveClip` `:2633`, wave
  parser `ParsePcmWav` `:133-269` (16-bit passes through, 24-bit accepted and narrowed,
  everything else refused at `:198-202`).
- Music cache cap: `MaxMusicCacheMb = 48.0f` (`GNAudioDirector.h:1061`), enforced by
  `TrimMusicCache` `:2749-2886` with live-set protection.

**Verdict: OK.** The 24-bit music lane has a deliberate float payload path
(`GNAudioDirector.cpp:2074`, `:2082-2088`, `:2144-2149`) and re-types a pooled wave when
the bit depth changes in either direction (`:2092-2114`) — the hazard that would otherwise
turn a 16-bit footstep queued over a 24-bit wave (or the reverse) into noise is closed.

### 1.2 Loop / crossfade table

- `SetMusicBed` `:1624-1708`: unknown id refused `:1653-1660`; generated-lane id refused
  `:1661-1667`; non-looped music refused `:1668-1674`; same-id re-assert `:1676-1693`;
  crossfade start `:1699-1702` (`bLooped=true`, `bDry2D=true`, `Role=Music`).
- Crossfade duration `MusicCrossfadeSeconds = 4.0f` (`GNAudioDirector.h:974`); bed
  crossfade `CrossfadeSeconds = 2.5f` (`:929`).
- Retirement: `RetireChannel` `:826-855` starts `FadeOut(CrossfadeSeconds, 0.0f, SCurve)`
  at `:840` and moves the voice to the `Outgoing` slot; `RetireFinishedBedFades`
  `:857-878` frees it when `!IsPlaying()` — `:863` for beds, `:874` for music.

### 1.3 Trim application — the start path does NOT bypass it

`RefreshPlayerMusicTrim` `:1833-1871` reads the setting and applies a delta:

```
GNAudioDirector.cpp:1841  const float Desired = Settings ? Settings->GetMusicLoudnessDb() : 0.0f;
GNAudioDirector.cpp:1857  for (FGNDirectorVoice* Voice : { &MusicChannel.Incoming, &MusicChannel.Outgoing })
GNAudioDirector.cpp:1864      Voice->Component->AdjustVolume(Step,
GNAudioDirector.cpp:1865          GNDirectorPrivate::DbToLinear(Voice->TargetGainDb + Delta), EAudioFaderCurve::SCurve);
```

New plays get the trim folded into the start gain, on the same carrier as the ear-mode
offset (`StartClipOnVoice`):

```
GNAudioDirector.cpp:2337  VolumeDb += PlayerRoleTrimDb(Role);
GNAudioDirector.cpp:2352  Component.SetVolumeMultiplier(1.0f);
GNAudioDirector.cpp:2353  Component.FadeIn(FadeSeconds, GNDirectorPrivate::DbToLinear(VolumeDb), 0.0f, EAudioFaderCurve::SCurve);
GNAudioDirector.cpp:2368  Voice.TargetGainDb = VolumeDb;
```

The same-id music re-assert also includes it:

```
GNAudioDirector.cpp:1683  const float Effective = GainDb + EarModeGainAdjustmentDb(EGNVoiceRole::Music)
GNAudioDirector.cpp:1684      + PlayerRoleTrimDb(EGNVoiceRole::Music);
```

**Verdict: OK — no shipping start path bypasses the trim.** Bed channels intentionally
receive `PlayerRoleTrimDb(Bed) = 0` (`:1830`), and the same-id bed re-assert includes both
offsets (`:799-800`). The defect is in the *live* re-level path, not the start path — see
**D1**.

### 1.4 Bed vs one-shot difference

- Bed: own crossfade pair (`MusicChannel.Incoming/Outgoing`), looped, re-queued by
  `PumpVoiceLoop` (`:880-887`, called from `Tick` `:566-567`), dry 2D (`:1700`).
- One-shot: shared 12-slot ring (`GOneShotPoolSize = 12` at `:377`), not looped, dry 2D,
  `Role=Music` (`PlayMusicOneShot` `:1740-1788`, `:1780-1782`). On a full ring the oldest
  playing voice is released (`AcquireOneShotVoice` `:1983-1991`).

**Verdict: OK by design, with one lingering risk.** A long music one-shot (e.g.
`STG_Win_Dawn`, 14 s; `CS_FINALE_Escape_Dawn`, 86 s) shares the ring with footsteps and
props and can in principle be stolen. With 12 slots and footsteps lasting <1 s this needs
several simultaneous sources to trigger; it is noted, not raised to a defect.

---

## 2. Voice path — `UGNVoiceSubsystem`

### 2.1 Mono enforcement and the refuse path

```
GNVoiceSubsystem.cpp:165  if (Channels != 1)
GNVoiceSubsystem.cpp:167      return Fail(FString::Printf(TEXT("channels=%d, the streaming path is mono-only (this subsystem sets USoundWaveProcedural::NumChannels = 1)"), Channels));
GNVoiceSubsystem.cpp:169  if (Bits != 16)
GNVoiceSubsystem.cpp:171      return Fail(FString::Printf(TEXT("bits=%u, only 16-bit PCM is supported"), Bits));
```

The parser also validates `BlockAlign == Channels * Bits/8` (`:182-188`, with the
"refuse rather than guess" comment) and pads odd-sized RIFF chunks (`:139-142`).

**Verdict: OK.** The refusal is specific, logged, and happens before any wave is created.

### 2.2 Streaming setup

```
GNVoiceSubsystem.cpp:615  ActiveWave = NewObject<USoundWaveProcedural>(GetTransientPackage());
GNVoiceSubsystem.cpp:617  ActiveWave->NumChannels = 1;
GNVoiceSubsystem.cpp:619  ActiveWave->Duration = static_cast<float>(Pcm.Num()) / (2.0f * SampleRate);
GNVoiceSubsystem.cpp:622  ActiveWave->QueueAudio(Pcm.GetData(), Pcm.Num());
GNVoiceSubsystem.cpp:629  Comp->bAllowSpatialization = false; // 2D — voice-over style
GNVoiceSubsystem.cpp:630  Comp->bIsUISound = true;
```

`bIsUISound = true` is what keeps voice audible through a paused world (engine:
`AudioComponent.h:222` "Whether or not this sound plays when the game is paused in the UI").
It does **not** bypass the master submix; it is a pause flag, not a routing flag.

### 2.3 Subtitle sync origin

```
GNVoiceSubsystem.cpp:650  ActiveDuration = ActiveWave->Duration;
GNVoiceSubsystem.cpp:651  LineTimer = ActiveDuration;
GNVoiceSubsystem.cpp:655  LastTickRealtimeSeconds = FPlatformTime::Seconds();
```

`TickVoice` decrements by wall clock, not frame delta (`:777-783`), which is correct for a
`bIsUISound` voice that keeps playing while the world subsystem is paused.

**Verdict: OK by construction.** The subtitle window equals the number of samples queued,
not the manifest. Audible offset is bounded by the mixer buffer (1024 frames = 21.3 ms at
48 kHz) plus enqueue; whether that offset is perceptible is **UNVERIFIED** (see §5, V1).

### 2.4 No-pawn path

```
GNVoiceSubsystem.cpp:579  // NO PAWN IS NOT A REFUSAL. ... during a cutscene the subtitle and its timing must keep running
GNVoiceSubsystem.cpp:586  APlayerController* PC = GetWorld()->GetFirstPlayerController();
```

**Verdict: OK** — deliberate, documented, and the correct behaviour for the cutscene path.

---

## 3. Spatial / downmix — `GNSpatialDownmix`

### 3.1 What it does per block

`FGNSpatialDownmixKernel::OnProcessAudio` `:539-711` reads the block widths and takes one
of two branches:

```
GNSpatialDownmix.cpp:547  const int32 NumChannels = FMath::Clamp(InData.NumChannels, 1, FGNDownmixMatrix::MaxChannels);
GNSpatialDownmix.cpp:548  const int32 DeviceChannels = FMath::Clamp(InData.NumDeviceChannels, 1, FGNDownmixMatrix::MaxChannels);
GNSpatialDownmix.cpp:573  if (FGNDownmixMatrix::IsBypass(Mode, NumChannels, DeviceChannels))
GNSpatialDownmix.cpp:575      PassThrough(In, Out, NumSamples);
GNSpatialDownmix.cpp:576      return;
```

`IsBypass` is:

```
GNSpatialDownmix.cpp:204  return DeviceChannels >= SubmixChannels;
```

### 3.2 D2 — the DSP is unreachable on every device

The engine guarantees `SubmixChannels == DeviceChannels`:

- `AudioMixerSubmix.cpp:473` and `:487`: `NumChannels = MixerDevice->GetNumDeviceChannels();`
  (USoundSubmix and UEndpointSubmix; the master submix uses the same path).
- `AudioMixerSubmix.cpp:1347-1350`: the same assignment on a hot swap.
- `AudioMixerSubmix.cpp:1589-1590`: `InputData.NumChannels = NumChannels;`
  `InputData.NumDeviceChannels = MixerDevice->GetNumDeviceChannels();`
- `AudioMixerSubmix.cpp:1938`: `OutputData.NumChannels = NumChannels;`
  and `:1929-1981`: the effect may not change the buffer length (assert + memcpy back).

The only engine-sanctioned way for an effect to see a narrower input is
`GetDesiredInputChannelCountOverride()` (`SoundEffectSubmix.h:114-117`), and the project's
kernel does not override it. Therefore `DeviceChannels >= SubmixChannels` is **always
true**, `PassThrough` always runs, and the ILD/ITD pair, LFE low-pass, centre correction
and `HeadphonesBinaural` matrix (`BuildMatrix` `:207-377`, DSP `:646-706`) never execute a
sample. The file records this itself:

```
GNSpatialDownmix.cpp:192  // ⚠ THIS IS THE RULE THAT MAKES THE WHOLE STAGE A NO-OP ON THIS PROJECT'S HARDWARE ...
GNSpatialDownmix.cpp:197  // always true. The kernel is therefore reached only through an explicit
GNSpatialDownmix.cpp:203  // taken here; the w99 RV13-1 decision is report-only.
```

Runtime receipts agree: the 5.9 automation log after the channel-count fix reads
`device=2 (reported) submix<=2 bypass=YES fold->2`
(`_staging/testrun_w99e1_nullrhi.log.copy:3158`).

**Verdict: DEFECT (feature inert / dead stage).** Audible impact **nil** while Resonance
Audio is doing the binauralisation; see §3.3. No automation test covers `GNSpatialDownmix`
(a grep of `Source/GrandpaNight/Tests` for `GNSpatialDownmix`/`IsBypass`/`Downmix` returns
no test file — only comments in other modules).

### 3.3 Is the 2-channel HRTF contract enforced — and by what?

- **Steam Audio: absent.** `grep -rn "SteamAudio\|Steam Audio" Source Config *.uproject`
  returns 0 hits. There is no Steam Audio plugin asset, config, module, or string.
- **Resonance Audio: configured and enabled.**

  ```
  Config/DefaultEngine.ini:24  SpatializationPlugin=Resonance Audio
  Config/DefaultEngine.ini:26  ReverbPlugin=Resonance Audio
  ```

  The plugin's own default is HRTF binaural:
  `ResonanceAudioSpatializationSourceSettings.cpp:22`
  `: SpatializationMethod(ERaSpatializationMethod::HRTF)`, and the global quality default
  is `ResonanceAudioSettings.cpp:10` `: QualityMode(ERaQualityMode::BINAURAL_HIGH)`.
  No project override of either was found. Packaged logs confirm the plugin is the live
  spatializer: `_staging/w93_lure_run1.log:1564`
  `Audio Spatialization Plugin: Resonance Audio is external send: 1`.
- **The endpoint is genuinely 2-channel:**
  `_staging/w93_lure_run1.log:1578`
  `audio mixer requested num channels: 2, Wasapi render stream hardware supports num
  channels: 2`; `:1580` `FAudioMixerWasapi initialized: SampleRate=48000 NumChannels=2
  NumDirectOutChannels=0`.

**Verdict: the 2-channel contract holds, but it is delivered by the endpoint +
Resonance Audio, not by `GNSpatialDownmix`.** The custom stage neither enforces nor
violates it; it is bypassed. The `2` printed in PIE logs is the fallback in
`GetGNActiveDeviceChannelCount` `:825-833`, not a measurement.

### 3.4 D3 — "output stage attached" is logged even when it was not attached

```
GNSpatialDownmix.cpp:883  UAudioMixerBlueprintLibrary::AddMasterSubmixEffect(World, Effect);
GNSpatialDownmix.cpp:886  return true;
```

`AddMasterSubmixEffect` is `void` and silently does nothing when no mixer device exists
(`AudioMixerBlueprintLibrary.cpp:125-147`: the body only acts inside
`if (Audio::FMixerDevice* MixerDevice = FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(WorldContextObject))`).
The only attach call site is `GNAudioDirector::Initialize`:

```
GNAudioDirector.cpp:434  const bool bOutputStageAttached = UGNSpatialDownmixLibrary::AttachToMasterSubmix(nullptr);
GNAudioDirector.cpp:440      TEXT("[GNLog] output stage %s device_channels=%d state=[%s]"),
```

There is no retry anywhere. In every PIE run on disk the same line reports a **fallback**
device count — proof that the mixer device did not exist at that instant, so
`AddMasterSubmixEffect` took the null branch and the effect was never added:

```
_staging/w99_paint.log:3273   output stage attached device_channels=2 ... device=2 (fallback)
_staging/w95_cloak_pie.log:3202 output stage attached device_channels=2 ... device=2 (fallback)
```

**Verdict: DEFECT.** The log line is false in PIE. Audible impact is nil only because the
stage is bypassed anyway (D2); it would matter the moment the fold is made reachable.

---

## 4. SFX path — who plays what, with what attenuation

### 4.1 No engine PlaySound calls exist

`grep` across `Source/` for `PlaySound2D`, `PlaySoundAtLocation`, `SpawnSound2D`,
`SpawnSoundAtLocation`, `CreateSound2D`, `UGameplayStatics::PlaySound*` returns **0 hits**.
Every sound is a `UAudioComponent` created in `StartClipOnVoice` (`GNAudioDirector.cpp:2155-2168`),
pooled, registered with the world, and re-attenuated on every play.

### 4.2 Which sources are spatialized

`StartClipOnVoice` decides:

```
GNAudioDirector.cpp:2172  Component.bAllowSpatialization = !bDry2D;
GNAudioDirector.cpp:2319  ApplySpatialAttenuation(Component, bDry2D ? 0.0f : FalloffCm);
```

Callers and their choices:

| Caller | `bDry2D` | Falloff | Role |
|---|---|---|---|
| `SetChannelClip` (ambience beds) | true | 0 | Bed |
| `SetMusicBed` `:1699-1702` | true | 0 | Music |
| `PlayMusicOneShot` `:1780-1782` | true | 0 | Music |
| `PlayOneShot` `:1563-1565` (props, stingers) | true | 0 | Prop |
| `PlaySurfaceStep` `:1272-1274` (player steps, puddle) | **false** | `FootstepFalloffCm` | Footstep |
| `PlayEndoOneShot` `:1610-1612` (antagonist) | **false** | `EndoFalloffCm × EarModeRangeScale` | Endo |

Falloff values: `FootstepFalloffCm = 800.0f` (`GNAudioDirector.h:953`),
`EndoFalloffCm = 6000.0f` (`:964`).

`ApplySpatialAttenuation` `:2374-2534` builds `FSoundAttenuationSettings` in code — a
sphere with `Logarithmic` falloff and a reverb ramp derived from the shape extents. The
four attenuation assets under `Content/Audio/Attenuation/` (`ATT_GN_{Park,Factory,Tower,
Home}_*`) have **no consumer**, which the code states at `:2405-2414`.

**Verdict: attenuation is coherent and code-built; the "dry 2D by design" decision is
consistent with the shipped soundscape.**

### 4.3 D4 — the Endo bus has no shipping caller

`grep -rn "PlayEndoOneShot" Source` yields only:

- the definition `GNAudioDirector.cpp:1568` and declaration `GNAudioDirector.h:729`;
- the console command `gn.audio.endo` at `GNAudioDirector.cpp:3359`;
- seven test references in `Tests/GNAudioDirectorTests.cpp`.

`GNThreat.cpp` contains no audio call of any kind. `GNAudioPlayMap.cpp` has **no Endo
row** (grep `Endo` in the play map: 0 hits), and the cutscene receiver routes only
`PlayMusicOneShot`/`PlayOneShot` (`GNCutsceneReceiver.cpp:582-583`).

**Verdict: DEFECT (design-critical).** In a shipped build the antagonist's steps, jaw,
servo and impacts are never played: the only spatialized shipping source is the player's
own footsteps. The 8 Endo clips are loadable and the bus is correct; nothing calls it.

---

## 5. Defects

### D1 — LOW-MEDIUM (definite code defect, narrow trigger) — the live music trim / ear-mode re-level cancels an in-flight bed fade-out

**Where.** `GNAudioDirector.cpp:1857-1866` (`RefreshPlayerMusicTrim`) and `:1970-1976`
(`ReapplyEarModeToLiveVoices`) re-level **both** the `Incoming` and `Outgoing` voice of the
music bus (and, in the ear-mode case, of all three ambience beds).

**Why it is wrong.** The `Outgoing` voice is a component that `RetireChannel` put on a
`FadeOut` to zero (`:840`). `UAudioComponent::AdjustVolume` is *not* fade-aware:

```
AudioComponent.cpp:998   void UAudioComponent::AdjustVolume(...)
AudioComponent.cpp:1000      const bool bIsFadeOut = false;
AudioComponent.cpp:1027      bIsFadingOut = bInIsFadeOut || FMath::IsNearlyZero(AdjustVolumeLevel);
AudioComponent.cpp:1076      Fader.StartFade(AdjustVolumeLevel, AdjustVolumeDuration, ...);
```

With a non-zero level the fade-out flag is cleared and the fader is retargeted. The
outgoing bed then plays forever instead of stopping.

**Concrete failure.** Start a music bed transition (a chase or ambience cue crossfading in
over `MusicCrossfadeSeconds = 4.0f`). While the old bed is still fading out, get a trim
delta applied. The first `Tick` that calls `RefreshPlayerMusicTrim` after the value moves
re-levels **both** music voices, including the mid-fade `Outgoing`, at a non-zero target.
The old bed never reaches zero; `RetireFinishedBedFades` (`:874`, condition `!IsPlaying()`)
never frees it, and two music beds play together until the next bed change
(`RetireChannel` `:850` releases the stuck one). The same mechanism applies to a
`StopMusicBed` fade (`:1721`).

**Reachability, stated precisely.** Dry 2D voices are `bIsUISound = bDry2D` (`:2242`), so
music **keeps playing and keeps fading while the pause menu is open** (the code says so at
`:2238-2241`); the director itself does not tick while paused
(`FTickableGameObject::IsTickableWhenPaused` is not overridden — 0 hits in either file).
So the shipping trigger is: change the Music slider in the pause menu
(`GNMenuSystem.cpp:3013` → `SetMusicLoudnessDb`) and resume **before the 4 s fade-out has
finished playing out in real time**. Hit, it is audible and persistent; missed, the
outgoing is already stopped and `AdjustVolume` returns early. The ear-mode trigger is the
same code and has no such timing constraint, but `SetEarMode` is reachable only from the
console command `gn.audio.ear` (`GNAudioDirector.cpp:3420`) and from
`UGNAudioPlayMap::SetListenMode`, which has **no C++ caller** (grep whole `Source/`: only
its own definition `GNAudioPlayMap.cpp:620`).

**Coverage.** No test exercises `RefreshPlayerMusicTrim` or
`ReapplyEarModeToLiveVoices` against an `Outgoing` voice.

### D2 — HIGH for the feature, zero audible impact today — the custom downmix never processes

See §3.2. The stage is bypassed on every device by the engine's own buffer contract.
The file calls this a report-only decision (w99 RV13-1); it is still a defect against the
brief's "what it does per frame": what it does per frame is `memcpy`.

### D3 — LOW — attach success is unconditional and unverified

See §3.4. `AttachToMasterSubmix` returns `true` even when `AddMasterSubmixEffect` found no
mixer device and did nothing; the caller never retries; PIE logs prove the false positive
(`device=2 (fallback)` on the same line as `attached`). Impact: evidence integrity now,
missing fold later if D2 is fixed.

### D4 — HIGH for the design — the Endo bus has no shipping caller

See §4.3.

### D5 — LOW — a music one-shot already playing is not re-levelled or re-filtered

`RefreshPlayerMusicTrim` iterates only `MusicChannel` (`:1857`), and
`ReapplyEarModeToLiveVoices` iterates beds + `MusicChannel` (`:1970-1976`); the 12-slot
one-shot ring is untouched. Concrete: start `CS_FINALE_Escape_Dawn` (86 s, one-shot,
`GNAudioDirector.cpp:367`) for the credits and move the Music slider — the cue keeps the
level it started with, while the beds (if any) move. Similarly an ear-mode flip does not
filter a playing stinger. The setting only lands on the next voice.

### D6 — LOW (latent) — the director's WAV parser lacks two guards the voice parser has

`ParsePcmWav` `:133-269` advances with `P += ChunkSize;` (`:183`) and never skips the RIFF
pad byte for an odd-sized chunk; it reads a 16-byte `fmt ` payload (`:185-193`) without
checking `ChunkSize >= 16`, and never validates `BlockAlign`. `GNVoiceSubsystem::ParseWav`
does all three (`:139-142`, `:182-188`). Every shipped WAV parses today; a future 24-bit
music file with an odd-sized metadata chunk would mis-walk the chunk list and be refused
as an unknown/unloadable clip rather than diagnosed.

### D7 — LOW (latent) — `PlayMusicOneShot` and `PlayEndoOneShot` skip `SyncMixWorld`

`PlayOneShot` calls `SyncMixWorld()` (`:1526`) and `SetMusicBed` documents exactly why
(`:1626-1628`: "a music bed can be the first voice asked for in a fresh world"). The two
other play entry points use `ResolveWorld()` instead (`:1570`, `:1742`). If either is the
first director call in a fresh world after level travel, the one-shot ring can still hold
components outered to the dead world; `AcquireOneShotVoice` would reuse one, and
`StartClipOnVoice` skips re-registration when the pointer is non-null (`:2155`), so the cue
plays into a dead world. Reachability is low: menu music goes through `SetMusicBed`
(`GNAudioPlayMap.cpp:316` row, applied at `:478`), which resets the ring, and the cutscene
stings fire during gameplay after many ticks. No runtime reproduction was found in the
logs; treated as latent.

---

## 6. UNVERIFIED

| # | Claim | Why it cannot be settled from source | Check that settles it |
|---|---|---|---|
| V1 | Subtitle/audio offset is imperceptible | The code guarantees the subtitle origin at the play call and a sample-exact window; the audible start is one mixer buffer later (21.3 ms at 48 kHz/1024) plus enqueue | Record a loopback of a line and compare the first non-zero sample with the subtitle on-screen time; or a human listen against the log's `voice play` timestamp |
| V2 | Resonance Audio HRTF is active at runtime on this endpoint | Config + plugin defaults say yes (`BINAURAL_HIGH`, `HRTF`), and the packaged log says the plugin is the spatializer, but no log line prints the effective quality mode | `au.` / AudioMixer debug dump in a packaged run, or the Resonance Audio settings page in Project Settings; confirm `QualityMode != StereoPanning` |
| V3 | D1's audible result (two beds) | Source + engine proof are complete; the mix result needs a running game | Pause during a music crossfade, move the slider, resume **before the 4 s fade completes**, then listen / dump `Incoming`+`Outgoing` and check the old bed is still `IsPlaying()` after the fade should have ended |
| V4 | D3 in a packaged process | PIE logs prove the false positive; the packaged run's attach may have had a device | Packaged log line `output stage ... device=N (reported)` (not `fallback`), plus an AudioMixer dump listing the master submix effect |
| V5 | Whether any Blueprint calls `UGNAudioPlayMap::SetListenMode` or `PlayEndoOneShot` | C++ callers are zero; Blueprint byte-scans are outside this lane | Load the BP assets in the editor and search for the function references; or run `gn.audio.endo` in PIE and listen |
| V6 | Ring stealing of a long music one-shot | Needs a busy scene with >12 simultaneous one-shots | Runtime counter of `AcquireOneShotVoice` releases while a win/credits cue plays |

---

## 7. Evidence index

**Project code (quoted above):** `GNAudioDirector.cpp:133-269, 273-364, 377, 420-443,
539-586, 740-887, 1015-1080, 1524-1613, 1624-1731, 1740-1788, 1833-1871, 1914-1977,
2064-2168, 2170-2368, 2374-2534, 2540, 2633-2747, 3016-3070, 3321, 3359, 3420`;
`GNAudioDirector.h:542-558, 718-729, 788, 929, 953, 964, 974, 1061, 1181-1205`;
`GNSpatialDownmix.cpp:181-205, 207-377, 530-577, 646-711, 755-833, 835-887, 900-953`;
`GNVoiceSubsystem.cpp:139-142, 158-188, 541-677, 762-804`.

**Engine (UE 5.9):** `AudioMixerSubmix.cpp:473, 487, 1347-1350, 1589-1590, 1929-1981`;
`AudioMixerBlueprintLibrary.cpp:125-147`; `AudioComponent.cpp:998-1076, 1275-1300`;
`AudioComponent.h:222-224`; `SoundEffectSubmix.h:114-117`;
`ResonanceAudioSpatializationSourceSettings.cpp:22`;
`ResonanceAudioSettings.cpp:10`.

**Logs:** `_staging/w93_lure_run1.log:1564-1580` (Resonance Audio + WASAPI 2ch),
`:1625` (pre-fix `device=32`, kept as the defect the channel-count fix addressed);
`_staging/testrun_w99e1_nullrhi.log.copy:3158` (post-fix `device=2 (reported) submix<=2
bypass=YES`); `_staging/w95_cloak_pie.log:3202`, `_staging/w99_paint.log:3273`
(`device=2 (fallback)` — attach no-op evidence).

**Config:** `Config/DefaultEngine.ini:24, :26` (Resonance Audio); no Steam Audio string
anywhere in `Source/`, `Config/` or the `.uproject`.
