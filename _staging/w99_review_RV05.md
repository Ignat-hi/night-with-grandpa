# W99 / RV05 — fresh-eyes review: `GNAudioDirector`

**Scope:** `Source/GrandpaNight/GNAudioDirector.cpp` (3217 lines) and `Source/GrandpaNight/GNAudioDirector.h` (1377 lines), read in full this session.
**Engine authority:** `E:\fortnite\UE_5.9` (project `NightWithGrandpa.uproject:3` = `"EngineAssociation": "5.9"`). All engine citations below were re-read from that tree, not from 5.8 memory.
**Lane contract:** READ-ONLY. No source file was edited, no build was run, no editor was launched, nothing was committed.
**Method:** full read of both files; every engine claim checked against the 5.9 source; runtime claims checked against the packaged logs and `docs/topic/audio-and-music.md`; measurements of the shipped WAVs re-used where already recorded.

Verdict: **15 findings.** Three are HIGH and all three are the same theme — the 24-bit path is correct only on its first play, and the 16-bit path that is supposed to back it up and loop it is wrong.

---

## HIGH

### F1 — `ParsePcmWav` narrows 24-bit by FRAME instead of by SAMPLE; every multichannel 24-bit `Pcm` is half-length and channel-decimated

**Where:** `GNAudioDirector.cpp:218-236` (allocation `:228`, loop `:232-236`).

```cpp
const int32 BytesPerSample = 3;
const int32 FrameBytes = BytesPerSample * RawChannels;
const int32 SampleCount = RawData.Num() / FrameBytes;   // FRAMES, not samples
OutPcm.SetNumUninitialized(SampleCount * 2);            // one int16 per FRAME
for (int32 Index = 0; Index < SampleCount; ++Index)
{
    const int16 Narrowed = Narrow24To16(Src + static_cast<int64>(Index) * 3);
    FMemory::Memcpy(Dst + static_cast<int64>(Index) * 2, &Narrowed, sizeof(int16));
}
```

The loop advances the source pointer by 3 bytes per **frame**, so for a stereo file it reads only channel 0 of frame N, then the *second* channel of frame N-… i.e. it treats the interleaved stream as if it were mono. The destination is sized for one sample per frame; the correct destination is `SampleCount * RawChannels * 2` bytes, with each channel read at `Src + (Index * RawChannels + ch) * 3`.

**Measured effect:** a 60 s / 48 kHz / 2 ch / 24-bit cue holds 17,280,000 raw bytes; `FrameBytes = 6`, `SampleCount = 2,880,000`, `OutPcm = 5,760,000 B`. The correct interleaved 16-bit payload is 11,520,000 B. The packaged log confirms the produced size exactly: `_staging\w49_beta1dev_drive1.log:1887` — `loaded .../Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit`. 5,625 KB = 5,760,000 B = 17,280,000 / 6 × 2. The `60.00 s` in that same line is *not* evidence the buffer is right: it is overwritten from `FloatPcm` at `:2466-2469`, which masks the shortened `Pcm` for the first play.

**Failure scenario:** the float read is the only correct copy. If `FGNWaveReader` refuses or fails on a 24-bit file, the fallback path at `:2471-2476` announces “playing it narrowed to 16-bit” and plays a half-length, channel-decimated stream: at `NumChannels = 2` the engine consumes 2 samples per frame from a buffer holding 1, so the clip plays at half speed / wrong pitch and loses a channel. Even when the float read succeeds, this `Pcm` is exactly what `PumpVoiceLoop` re-queues (F2), so the defect is not confined to the fallback.

**Spec evidence:** `docs/topic/audio-and-music.md:211-212` (49 SFX = 16-bit mono; 12 music = 24-bit stereo) and `:276` (all 12 are 24-bit stereo); header `GNAudioDirector.h:302-306` states `Duration = Pcm.Num() / (SampleRate * Channels * 2)`, the formula this buffer violates.
**Confidence:** HIGH (arithmetic + log size receipt).

---

### F2 — `PumpVoiceLoop` re-queues the 16-bit `Pcm` into a FLOAT wave; every 24-bit music bed turns into noise after its first pass

**Where:** `GNAudioDirector.cpp:823-859`; refill threshold `:847`, queue `:858`; caller `Tick` `:536-537`. `BytesPerSecond` (`:44-46`) is `SampleRate * Channels * 2` — 16-bit by construction.

```cpp
const int32 RefillBelowBytes = GNDirectorPrivate::BytesPerSecond(Clip.SampleRate, Clip.Channels);
if (Voice.Wave->GetAvailableAudioByteCount() >= RefillBelowBytes) return;
Voice.Wave->QueueAudio(Clip.Pcm.GetData(), Clip.Pcm.Num());
```

For a clip whose source was deeper than 16 bits, `StartClipOnVoice` creates a `UGNFloatProceduralWave` (`:1877-1879`, `:1893-1896`), whose `GetGeneratedPCMDataFormat()` returns `Float` (`GNAudio24.cpp:441-447`). `USoundWaveProcedural::QueueAudio` sizes the payload from that format — `SampleByteSize = (Format == Float) ? 4 : 2` (`SoundWaveProcedural.cpp:30-35`) — so the pump writes int16 bytes that the mixer reads as float32. The threshold is also wrong by 2× in seconds: the float FIFO drains at 4 B/sample/channel, so `RefillBelowBytes` (2 B) is only 0.5 s of real audio, not 1 s.

**Failure scenario:** all 12 music cues are 24-bit stereo (`docs/topic/audio-and-music.md:212`) and all are started as looped beds — `GNAudioPlayMap.cpp:453` calls `SetMusicBed`, which passes `/*bLooped*/ true` (`GNAudioDirector.cpp:1534-1537`). One 60 s stereo cue is handed 23,040,000 B of float at start; at ≈59.5 s the pump sees <192,000 B remaining and queues 5,760,000 B (F1’s size; 11,520,000 B once F1 is fixed) — interpreted as 1,440,000 float samples, i.e. 15 s of stereo arbitrary bit patterns, repeated on every later refill. Concrete reachable cases: `MUS_Menu_Title` is **76.0 s** (measured this session via RIFF) and plays as a bed while the player sits in the menu; `MUS_Ambient_Park` is **86.0 s**; and `_staging\w93_lure_run.log:2083` / `:2115` show `MUS_Chase_1` still on the music bus after the state returned to `Wander`, so a 60 s chase cue can run past its first pass as well. The result is loud digital noise, not a loop.

The file’s own comment at `:854-857` says “this re-queue IS the loop”, which is what makes the format error fatal rather than cosmetic.
**Spec evidence:** `SoundWaveProcedural.cpp:30-35`; `GNAudio24.cpp:441-447`; `docs/topic/audio-and-music.md:212`.
**Confidence:** HIGH on the mechanism and the payload arithmetic; the audible onset requires the procedural source to stay active, which is the design’s own premise.

---

### F3 — The pooled wave is upgraded to Float but never downgraded, so a music stinger corrupts the next footstep on the same ring slot

**Where:** `GNAudioDirector.cpp:1869` (`bClipHasFloat`), `:1885-1896` (upgrade-only), `:1926-1935` (queue branch by clip, not by wave class); shared ring `AcquireOneShotVoice` `:1778-1806`, used by footsteps `:1099`, puddle `:1150`, Endo `:1436`, props `:1408`, and music one-shots `:1601`.

The code detects the hazard in its own comment (`:1862-1868`): “a music channel that played a 16-bit bed and then a 24-bit cue would otherwise queue float bytes over a wave that still claims Int16 — noise, not a subtle error.” It closes only the Int16→Float direction. The reverse is open: a slot that has played a 24-bit music cue keeps its `UGNFloatProceduralWave`; a later 16-bit generated clip on that slot enters the `else` at `:1934` and calls `QueueAudio(Clip.Pcm...)` on a wave that now declares Float.

**Failure scenario:** a chase stinger (`PlayMusicOneShot`, 24-bit) plays on ring slot N and upgrades it; the next footstep/prop that reuses slot N is handed 2-byte samples that are read as 4-byte floats. If `Pcm.Num() % 4 != 0` the `ensure((BufferSize % SampleByteSize) == 0)` at `SoundWaveProcedural.cpp:35` returns without queueing — silence (plus an ensure in Development); if it is a multiple of 4 (any even sample count), it queues and is distorted. The one-shot ring is deliberately shared between the two lanes (`:1597-1601`), so this is normal play, not a misuse.

**Spec evidence:** `SoundWaveProcedural.cpp:30-35`; `docs/topic/audio-and-music.md:211-212` (the two lanes are 16-bit mono vs 24-bit stereo).
**Confidence:** HIGH.

---

## MEDIUM

### F4 — Ear-mode low-pass is a no-op on new plays: `ApplyEarModeTo` runs before `Play`, and the setters only command ACTIVE sounds

**Where:** `GNAudioDirector.cpp:1700-1730`; called at `:2101`; the sound starts at `:2129` (`FadeIn`) / `:2137` (`Play`). Header claim: `GNAudioDirector.h:1095-1100` (“Every path that can be affected … new plays (StartClipOnVoice) and already-playing long voices … so a toggle can never leave a bed filtered and the next one not”).

Engine, measured in `E:\fortnite\UE_5.9`:
- `UAudioComponent::SetLowPassFilterEnabled` (`AudioComponent.cpp:1695-1709`) and `SetLowPassFilterFrequency` (`:1719-1733`) do nothing but `SendCommandToActiveSounds(...)`. They never write the component’s `bEnableLowPassFilter` / `LowPassFilterFrequency` properties.
- `PlayInternal` copies those component properties into the new `FActiveSound` (`AudioComponent.cpp:807-810`).
- `AdjustAttenuation` is the contrast (`:1578-1590`): it writes `bOverrideAttenuation` / `AttenuationOverrides` and then pushes to active sounds, which is why the spatial path works across plays.

So on a component that is not yet playing, both filter calls find no active sound and are dropped; the subsequent `Play` starts the sound from the unmodified properties (`false` / `0`). `ReapplyEarModeToLiveVoices` (`:1751-1772`) cannot cover the gap because the sound did not exist when `SetEarMode` ran.

**Failure scenario:** hold Ctrl (ear mode on), then take a step or trigger any prop: the source is not low-passed. Only beds/music that were already playing when the mode toggled are filtered. The world duck still applies (it is baked into the start gain at `:2109`), so the mode sounds quieter but not muffled — the GDD’s “мир сужается” filter is absent on the majority of sources.
**Spec evidence:** engine lines above; `GDD.md:89` (ear mode: “мир «сужается» … шаги Деда становятся громче”); header `:1095-1100`.
**Confidence:** HIGH (engine source).

---

### F5 — Ear-mode GAIN is applied only at start; toggling the mode re-filters live voices but never re-levels them

**Where:** `GNAudioDirector.cpp:2109` (gain added to the start gain), `SetEarMode` `:1732-1749`, `ReapplyEarModeToLiveVoices` `:1751-1772` (calls only `ApplyEarModeTo`, i.e. only the filter).

**Failure scenario:** toggle listen mode while a music bed or a long prop is playing. The bed is filtered (that path works for live voices) but its level does not move: the world stays at full loudness while muffled, and the Endo boost does not reach a currently playing Endo layer until its next step. Release the mode and the same voices stay ducked/boosted until they restart. The comment at `:1742-1744` says the long voices “need re-aiming”, but only the filter is re-aimed.
**Spec evidence:** `GDD.md:89`; `EarModeGainAdjustmentDb` `:1621-1649` (the duck/boost is a role gain, not a filter).
**Confidence:** HIGH.

---

### F6 — `SetChannelClip`’s same-id re-assert drops the ear-mode duck

**Where:** `GNAudioDirector.cpp:745-750`, against `:2109` and against the music equivalent at `:1518-1519`.

```cpp
Channel.Incoming.Component->SetVolumeMultiplier(1.0f);
Channel.Incoming.Component->AdjustVolume(CrossfadeSeconds,
    GNDirectorPrivate::DbToLinear(GainDb), EAudioFaderCurve::SCurve);
Channel.Incoming.TargetGainDb = GainDb;
```

`StartClipOnVoice` stored `GainDb + EarModeGainAdjustmentDb(Bed)` in the fader (and in `TargetGainDb`, `:2109` / `:2144`). The re-assert recomputes only the table’s `GainDb`, so the −4 dB `EarModeWorldDuckDb` (`GNAudioDirector.h:803-804`) is removed. `SetMusicBed` gets this right at `:1518-1519`, which is the evidence that the ambience path is the omission rather than a design.

**Failure scenario:** ear mode on; a state change keeps the same bed clip (the comment at `:732-736` names Charge→Attack as exactly that case). The bed jumps +4 dB during the loudest state, i.e. the listen mechanic makes the world louder at the worst moment, and the dump reports the un-ducked level because `TargetGainDb` was overwritten.
**Spec evidence:** `GNAudioDirector.h:798-804`; `GDD.md:89`.
**Confidence:** HIGH.

---

### F7 — `SetListenerToActor` ignores the actor: the listener is always the player’s view point

**Where:** `GNAudioDirector.cpp:2685-2739`. `Target` is resolved at `:2705-2710`, validated at `:2712`, stored at `:2738` — and then never read for a transform. `:2735` always calls `PC->GetPlayerViewPoint(...)` and `:2736` always calls `SetAudioListenerOverride(nullptr, ViewLocation, ViewRotation)`.

**Failure scenario:** `SetListenerToActor(CutsceneCamera)` changes nothing positionally; audio stays at the player camera. The API’s own doc (`GNAudioDirector.h:839-845`, “Pins the audio listener to an actor”) is false, and the `listener=` field in `DumpMixerState` (`:2884`) prints `ListenerTarget`, so the log claims a listener that is not being used. Any future cutscene/death-cam listener swap silently does nothing.
**Spec evidence:** `PlayerController.cpp` (`GetAudioListenerPosition` / `SetAudioListenerOverride`) semantics: with a null component the override values are absolute, which is why the player view point is what ends up in use.
**Confidence:** HIGH.

---

### F8 — Music-cache accounting counts only `Pcm`; the 48 MB cap holds ~2-3× that in real memory

**Where:** `GNAudioDirector.cpp:2537-2549` (`TotalMusicBytes` adds `Pair.Value->Pcm.Num()`), `:2584-2601` (evictable list and sort by `Pcm.Num()`), `:2619` (subtract `Pcm.Num()`); the `cached=` dump field does the same at `:2846-2850`. Header claim at `GNAudioDirector.h:987-1005`, and `:321-324` documents `FloatPcm` as an additional 4-bytes-per-sample payload.

**Arithmetic:** a 60 s / 48 kHz / stereo cue is 23,040,000 B as float plus 11,520,000 B as the (correct) 16-bit copy; under F1 the 16-bit copy is 5,760,000 B but the float copy is unchanged. The cap counts only the smaller half, so `MaxMusicCacheMb = 48` enforces ~100-140 MB of real PCM. The header’s “48 MB holds three concurrent music clips” is false on the float path: one cue costs ~34.5 MB, three ~103 MB.

**Failure scenario:** a session that touches the park, factory, both chases and the menu cues keeps well over the documented ceiling resident, and the trim can stop evicting (it believes it is under the cap) while real usage is still above it. `before/after` in the trim log are also understated.
**Spec evidence:** header `:987-1005`, `:321-324`; `GNAudio24.cpp` float payload.
**Confidence:** HIGH for code and arithmetic; process memory was not measured this session.

---

### F9 — Level travel: the GameInstance subsystem survives, but its components are outered to the dead world and the beds are never restarted

**Where:** `GNAudioDirector.cpp:1939` (`NewObject<UAudioComponent>(World)`); `bMixStarted` set at `:662`, reset only in `Deinitialize` `:477`; `SetThreatState` early-returns on the same state at `:658`; no world-change detection anywhere (`ResolveWorld` simply returns `GameInstance->GetWorld()`, `:503-509`). The travel is real: `GNMenuSystem.cpp:1226` (Return to Menu / Abandon) and `:1155` (Play when a destination exists) call `UGameplayStatics::OpenLevel`.

**Failure scenario:** finish a night and click Return to Menu (observed in a packaged run as `menu leave action=ReturnToMenu`, w92). `OpenLevel` replaces the UWorld, but the game-instance subsystem persists. Its bed/music voices still hold `ClipId`s from the old world while their `UAudioComponent`s belonged to the destroyed world. In the fresh world the new GameMode calls `ResolveAudioDirector` (`GrandpaNightGameMode.cpp:678`) but the new threat’s `Wander` state equals the retained `ThreatState`, so `SetThreatState` returns at `:658` and the beds never start. If a different state does arrive, the same-id branch at `:717-752` still does nothing because `Channel.Incoming.Component` is null, and `SetMusicBed`’s same-id branch at `:1511-1528` returns `true` without a component. Result: the second and later nights can run with no rain/wind/music; the tell is `[rain:<clip>@?]` in `DumpMixerState` (`:2819`). The first night is unaffected because the menu is layered over it (`ConfirmPlay` refuses to travel, `GNMenuSystem.cpp:1124-1134`).
**Spec evidence:** `GNMenuSystem.cpp:1111-1156`, `:1175-1227`; packed receipt of the return path in `_staging\w92_runB.log:2306` / `:2394`.
**Confidence:** MEDIUM-HIGH — the mechanism and the travel path are verified; the exact second-night audio state was not measured this session.

---

## LOW

### F10 — `SetMusicBed` retires the current bed before it knows the new one can load

**Where:** `GNAudioDirector.cpp:1493-1509` (validation only when the id exists in `KnownClips`), `:1532` (`RetireChannel`) before `:1534` (`StartClipOnVoice`).

**Failure scenario:** a music id that is not in the registry (a typo, or a row added to the play map before the registry) retires the playing cue first; `ResolveClip` then fails, the channel is empty, and the previous music is already fading. The bed path documents this exact shape as deliberate (`:762-766`), but music has a validation block immediately above it, so the failure should be refused before touching the current voice. **Confidence:** MEDIUM (behaviour certain; intent arguable).

### F11 — `PlayOneShot` has no music-lane refusal, unlike `PlayMusicOneShot`

**Where:** `GNAudioDirector.cpp:1401-1417` vs `:1586-1595`. A music-lane id passed to `PlayOneShot` plays as `EGNVoiceRole::Prop` through the one-shot ring, bypassing the music crossfade pair, the trim and the cache policy; if the bed is also up, the same cue plays twice. The refusal exists in the other direction, so the asymmetry is the defect. **Confidence:** HIGH on the asymmetry, MEDIUM on reachability (in-repo callers use hardcoded correct ids).

### F12 — The music channel’s outgoing voice is never retired and never reported

**Where:** `RetireFinishedBedFades` `:801-812` iterates `BedChannels` only; the music outgoing is released only when the next `RetireChannel` / `StopMusicBed` runs (`:1558-1562`, `:787-798`); `DumpMixerState` prints only `MusicChannel.Incoming` (`:2860-2863`). After the last music bed stops, the faded-out component stays registered for the life of the world (bounded: one voice), and a crossfade is invisible in `retiring=` even though the dump exists to report both sides of a fade. **Confidence:** HIGH.

### F13 — Header documentation carries four stale/false claims

- `GNAudioDirector.h:106-112` still asserts `Config/DefaultEngine.ini:471 bSpatializeAllSources=True`, while the `.cpp` retracts that exact pointer with measurements at `:1960-1977` (`:471` is a comment; the only occurrence is itself a comment at `:603`; the file has since grown to 919 lines). The header introduces itself as “all verified, none assumed” (`:63`), which is what makes this a hazard rather than a typo.
- `:64` says “UE 5.8.3” and cites 5.8 line numbers, while `NightWithGrandpa.uproject:3` is `5.9` and the engine on this machine is 5.9 Preview 2.
- `:115`, `:236`, `:1013` call the 44 voice lines “XTTS”; `AGENTS.md` §1 and `GDD.md:47` establish 43 VoxCPM2 + 1 procedural.
- `:200` is tautological: `static_cast<uint8>(EGNThreatAudioState::Retreat) + 1u == static_cast<uint8>(EGNThreatState::Retreat) + 1u` compares the same expression with itself and can never fail; it does not test “no members past Retreat”.

**Confidence:** HIGH (each line re-read this session).

### F14 — `ClipFilePath`’s Music block is dead code and its PCM16 fallback does not exist

**Where:** `GNAudioDirector.cpp:2367-2386`. The `if (Lane == EGNClipLane::Music)` block contains only comments and falls through to the single return at `:2386`. The text promises “PCM16/ is the fallback for a tree where the 24-bit original is missing”, but no code ever probes `PCM16/`; the function returns the 24-bit path unconditionally. Either the comment or the fallback is missing. **Confidence:** HIGH.

### F15 — `PlayPuddleSplash` reuses the WetConcrete footstep clips without their surface equalisation

**Where:** `GNAudioDirector.cpp:1126-1136` (pool and gain) vs `PlayFootstep` `:1015` / `:949-950`. The same clips are mixed at `VolumeDb + PuddleGainDb*Strength + jitter`, omitting `FootstepGainDb` and `SurfaceGainOffsetDb(WetConcrete)` = +2.0 dB (`:907`). `FootstepGainDb` is currently 0 (`GNAudioDirector.h:657`), so the audible delta is the +2 dB surface term; the splash sits 2 dB below the footsteps it is supposed to blend with. May be deliberate (the caller supplies `VolumeDb`), hence LOW. **Confidence:** MEDIUM.

---

## Checked and found correct (so the next reviewer does not redo it)

- `bIsUISound = bDry2D` (`:2018`) matches the header and the engine’s paused-tick semantics.
- `ApplySpatialAttenuation` uses `AdjustAttenuation`, which does persist (`AudioComponent.cpp:1578-1590`) and is re-applied on every play; the neutral dry block is correct.
- Fader math is coherent: `SetVolumeMultiplier(1.0)` + `FadeIn`/`AdjustVolume` on the fader is the correct single carrier; `FActiveSound::GetVolume` multiplies fader × multiplier.
- `RefreshPlayerMusicTrim` (`:1660-1698`) applies a delta to `TargetGainDb`, which already includes the ear-mode and player trims — no squaring.
- `MusicStingerTrimDb` is shared, not duplicated: `GNAudioPlayMap.cpp:86` references the director constant; the two call sites in the beat path agree.
- Voice cap budget: 3 beds × 2 + music × 2 + 12 one-shots = 20 against `AudioMaxChannels = 32`; the header’s own `:96-100` correctly supersedes the older 18 figure in cpp comments.
- `ReleaseVoice`/`RetireChannel`/`DestroyVoice` null checks are sound; `DestroyVoice` is reached only from `Deinitialize`, and the pooled components are deliberately not self-destroying.
- `PumpVoiceLoop` is correctly a no-op for non-looped voices (`:825`), so the format bug is confined to looped 24-bit clips rather than all one-shots.
- `QueueAudio`’s `ensure` on a non-multiple payload is the engine’s, not the project’s; it is cited only to explain F3’s silent-drop mode.
- Subtitles/voice dispatch are **not** in this subsystem: the 44 voice lines are owned by `UGNVoiceSubsystem`, and `GNAudioDirector` deliberately has no `Audio/Voice` lane. No subtitle-timing finding exists in these two files; that path is out of scope for this lane.
- Async sinks/ordering: nothing in these files is asynchronous except the engine’s own audio thread; the ordering hazards recorded in `AGENTS.md` §3 belong to the audio tests, not the director.
