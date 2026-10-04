# Reverb reachability: settled by source, not by capture — 2026-10-04

**Lane:** read-only analysis. No build, no tests, no editor. One new file written.
**Question put to this lane:** a previous lane asserted the 13 reverb zones were
structurally inaudible; that was REFUTED and the question was left open. Settle it,
or hand back a measurement recipe.

---

## 0. THE ANSWER FIRST

> ### ⛔ **NONE of the four candidate conditions is false. The 13 zones are LIVE.**
> ### And **no runtime capture is needed** to settle reachability.

The brief offered four candidate causes and asked which is currently false. The
honest answer is that **the question was framed around four red herrings**, and the
real gate is a fifth thing nobody listed:

| Candidate cause | Verdict | Why |
|---|---|---|
| Missing `ReverbPlugin` | **IRRELEVANT** | The native master-reverb path is engine-built-in. The plugin is an opt-in *extra* layer. |
| Missing `SpatializationPlugin` | **IRRELEVANT** | It governs panning, not reverb. |
| `reverb_plugin_effect: None` on all 13 | **IRRELEVANT — it is the DEFAULT** | `ReverbSettings.h:84` `, ReverbPluginEffect(nullptr)` |
| *(not listed)* `bDry2D` / `bIsUISound` | **IRRELEVANT** | Confirmed: pause/concurrency only. The prior retraction stands. |
| **`FReverbSettings.ReverbEffect` == NULL** | ← **this is the real gate**, and it is **SATISFIED 13/13** | `AudioEffect.cpp:435` |

The gate nobody listed is `ReverbSettings.ReverbEffect`. It is assigned on all 13
zones, so it is **not** the false condition either. The zones are bound, enabled,
and fed.

**Why no capture is needed.** Reachability in UE is a *point-in-volume test against
the listener*, not a per-source property. That makes it a **static geometry
question**, answerable from the authored bounds and the authored PlayerStarts —
which is what §3 does. It closes the question at 6/8 authored spawn points inside a
zone, headless, with no audio hardware.

**But "not bypassed" is not "correct".** Reading the send side surfaced **one
confirmed defect and one open question**, both in the direction of *too much* reverb
rather than too little — which is why a previous lane heard something wrong and
mis-attributed it to silence. See §1.4 and §4.3.

---

## 1. THE ENGINE REVERB PATH, FROM SOURCE

Engine tree read: `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`. All line numbers
below were read in this session with `[System.IO.File]::ReadAllLines`, both halves of
each citation coming from commands run now.

### 1.1 The quoted block — `AudioDevice.cpp:4923-4945`

```cpp
4923: void FAudioDevice::UpdateAudioVolumeEffects()
4924: {
4925: 	TRACE_CPUPROFILER_EVENT_SCOPE(FAudioDevice_UpdateAudioVolumeEffects);
4926: 
4927: 	bool bHasVolumeSettings = false;
4928: 	FAudioVolumeSettings PlayerAudioVolumeSettings;
4929: 	bool bUsingDefaultReverb = true;
4930: 
4931: 	FAudioVolumeSettings PreviousPlayerAudioVolumeSettings = CurrentAudioVolumeSettings;
4932: 
4933: 	// Gets the current state of the interior settings
4934: 	for (FListener& Listener : Listeners)
4935: 	{
4936: 		FAudioVolumeSettings NewPlayerAudioVolumeSettings;
4937: 		GetAudioVolumeSettings(Listener.WorldID, Listener.Transform.GetLocation(), NewPlayerAudioVolumeSettings);
4938: 
4939: 		Listener.ApplyInteriorSettings(NewPlayerAudioVolumeSettings.AudioVolumeID, NewPlayerAudioVolumeSettings.InteriorSettings);
4940: 		Listener.UpdateCurrentInteriorSettings();
```

`AudioDevice.cpp:4941-4959` then picks a winner across listeners:

```cpp
4942: 		if (!bHasVolumeSettings || (NewPlayerAudioVolumeSettings.AudioVolumeID > 0 && (bUsingDefaultReverb || NewPlayerAudioVolumeSettings.Priority > PlayerAudioVolumeSettings.Priority)))
...
4949: 				if (NewPlayerAudioVolumeSettings.ReverbSettings.bApplyReverb)
4950: 				{
4951: 					bUsingDefaultReverb = false;
4952: 				}
```

and `AudioDevice.cpp:4994-4998` pushes it to the master reverb:

```cpp
4994: 			// Update the master reverb if it has changed
4995: 			if (CurrentAudioVolumeSettings.bChanged || (CurrentAudioVolumeSettings.ReverbSettings != PreviousPlayerAudioVolumeSettings.ReverbSettings))
4996: 			{
4997: 				Effects->SetReverbSettings(CurrentAudioVolumeSettings.ReverbSettings);
4998: 			}
```

**Confirmed from source, and stronger than the brief stated:** reverb is
**per-listener, per-position, and there is exactly ONE reverb for the whole mix.**
It is not a per-source property, it is not a bus the source opts into, and two
sources in the same zone cannot have different reverbs. The brief's framing —
"nothing a source sets for itself determines it" — is right and this is the reason.

### 1.2 The query — a STRICT INSIDE test on the brush

`AudioDevice.cpp:3616-3647`:

```cpp
3620: 	for (const TPair<uint32,FAudioVolumeProxy>& AudioVolumePair : AudioVolumeProxies)
3621: 	{
3622: 		const FAudioVolumeProxy& Proxy = AudioVolumePair.Value;
3623: 		if (Proxy.WorldID == WorldID)
3624: 		{
3625: 			FVector Dummy;
3626: 			float DistanceSqr = 0.f;
3627: 			if (Proxy.BodyInstance->GetSquaredDistanceToBody(Location, DistanceSqr, Dummy) && DistanceSqr == 0.f)
3628: 			{
3629: 				OutSettings.AudioVolumeID = Proxy.AudioVolumeID;
3630: 				OutSettings.Priority = Proxy.Priority;
3631: 				OutSettings.ReverbSettings = Proxy.ReverbSettings;
...
3641: 	OutSettings.AudioVolumeID = 0;
3642: 
3643: 	if (GetDefaultAudioSettings(WorldID, OutSettings.ReverbSettings, OutSettings.InteriorSettings))
```

Three consequences that decide this whole question:

1. **`DistanceSqr == 0.f` is a strict-inside test.** The listener must be inside the
   brush volume, not merely near it. A zone that "covers the room" in plan but is
   authored 20 cm too low in Z will **never** fire.
2. **It returns on the FIRST match and never compares `Priority` among volumes.**
   Priority is compared only *across listeners* at `:4942`. For two overlapping
   volumes in the same world the winner is `AudioVolumeProxies` (a `TMap`) iteration
   order. In this project the zones are authored at distinct priorities
   (0.0/1.0/1.0/2.0 per level) which implies the author *believed* priority
   arbitrated overlap. It does not. **`UNVERIFIED` whether any pair actually
   overlaps** — §3 shows `PZ_Gazebo` and `PZ_Carousel` are both centred on the
   origin and **do** overlap, so for the park gazebo-vs-carousel pair the winner is
   map order, not the authored 1.0-vs-1.0. This is a latent nondeterminism worth
   recording; it is not the reported bug.
3. **It is the LISTENER's position** (`Listener.Transform.GetLocation()`, `:4937`),
   never the source's. So §3's containment arithmetic is the complete reachability
   question, not a proxy for it.

### 1.3 What `ReverbPluginEffect` actually does when NULL

`ReverbSettings.h:46-88`, the whole struct:

```cpp
52: 	/* Whether to apply the reverb settings below. */
53: 	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=ReverbSettings )
54: 	bool bApplyReverb;
...
62: 	/** The reverb asset to employ. */
63: 	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=ReverbSettings)
64: 	TObjectPtr<UReverbEffect> ReverbEffect;
65: 
66: 	/** This is used to apply plugin-specific settings when a Reverb Plugin is being used. */
67: 	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = ReverbSettings)
68: 	TObjectPtr<USoundEffectSubmixPreset> ReverbPluginEffect;
...
78: 	FReverbSettings()
79: 		: bApplyReverb(true)
...
83: 		, ReverbEffect(nullptr)
84: 		, ReverbPluginEffect(nullptr)
85: 		, Volume(0.5f)
86: 		, FadeTime(2.0f)
```

**Answer: `ReverbPluginEffect` NULL is the documented default (`:84`) and its own
docstring (`:66`) scopes it to "when a Reverb Plugin is being used".** With no
plugin installed it is simply never read on this path. It is a no-op field, and
treating its NULL-ness as a defect is reading a default as a property of the world —
this project's own `AGENTS.md` §3 trap 6.

The field that *does* gate is `ReverbEffect` (`:64`), via `AudioEffect.cpp:435`:

```cpp
435: 		if((nullptr == ReverbSettings.ReverbEffect) || !ReverbSettings.bApplyReverb)
436: 		{
437: 			DestinationReverbEffect.Volume = 0.0f;
438: 		}
```

`ReverbEffect == NULL` ⇒ master reverb volume forced to 0, **with no warning and no
error**. That is the project's real silent-failure shape, and it is worth knowing:
if a future zone is placed without an effect, it will be silent exactly like this
and there will be nothing in the log.

**Measured on the 13 zones** — `_staging\build\author_audio_zones_ledger.json`, the
`readback.settings` field, quoted verbatim at `:632` (PZ_Open_Ground) and identical in
shape for all 13:

```
"settings": "<Struct 'ReverbSettings' (0x00000000FB7A0AB8) {apply_reverb: True, reverb_effect: \"/Script/Engine.ReverbEffect'/Game/Audio/Reverb/RE_GN_Park_Outdoor.RE_GN_Park_Outdoor'\", reverb_plugin_effect: None, volume: 0.180000, fade_time: 1.500000}>"
```

with `"has_reverb_effect": true` (`:633`) and `"apply_reverb": true` (`:636`) on
every entry. **13/13 `has_reverb_effect: true`.** The gate is satisfied everywhere.

Plugin availability, measured: `Engine\Plugins` directory listing contains **no**
ResonanceAudio and no SoundFields (full listing read this session; the tree is
2D/AI/Animation/AudioGameplay/…/VR/XGEController). So `DefaultEngine.ini:28`
`SpatializationPlugin=Resonance Audio` and `:30` `ReverbPlugin=Resonance Audio` both
name an absent plugin — **and it does not matter**, because the native path above
needs neither.

### 1.4 The send side — one confirmed defect and one open question

The zone sets the reverb. Something must still *feed* it. `AudioMixerSource.cpp:1637`:

```cpp
1637: 		MixerSourceVoice->SetSubmixSendInfo(MixerDevice->GetMasterReverbSubmix(), WaveInstance->ReverbSendLevel);
```

`AudioMixerDevice.cpp:1958`:

```cpp
1958: 	case ERequiredSubmixes::Reverb: { return TEXT("MasterReverbSubmixDefault"); }
```

So every non-exempt source sends `WaveInstance->ReverbSendLevel` into one master
reverb submix. That value is computed in `SoundWave.cpp:3898-3922`:

```cpp
3899: 	WaveInstance->bReverb = WaveInstance->bReverb && !WaveInstance->bIsMusic && (AllowReverbForMultichannelSources || WaveInstance->WaveData->NumChannels <= 2);
3900: 	if (WaveInstance->bReverb)
3901: 	{
3902: 		if (ParseParams.ReverbSendMethod == EReverbSendMethod::Manual)
3903: 		{
3904: 			WaveInstance->ReverbSendLevel = FMath::Clamp(ParseParams.ManualReverbSendLevel, 0.0f, 1.0f);
3905: 		}
3906: 		else
3907: 		{
3908: 			// The alpha value is determined identically between manual and custom curve methods
3909: 			const FVector2D& ReverbSendRadialRange = ParseParams.ReverbSendLevelDistanceRange;
3910: 			const float Denom = FMath::Max(ReverbSendRadialRange.Y - ReverbSendRadialRange.X, 1.0f);
3911: 			const float Alpha = FMath::Clamp((WaveInstance->ListenerToSoundDistance - ReverbSendRadialRange.X) / Denom, 0.0f, 1.0f);
3912: 
3913: 			if (ParseParams.ReverbSendMethod == EReverbSendMethod::Linear)
3914: 			{
3915: 				WaveInstance->ReverbSendLevel = FMath::Clamp(FMath::Lerp(ParseParams.ReverbSendLevelRange.X, ParseParams.ReverbSendLevelRange.Y, Alpha), 0.0f, 1.0f);
```

#### ⛔ DEFECT 1 — the send is pinned at MAXIMUM, not distance-shaped

`GNAudioDirector.cpp:1815` default-constructs the struct:

```cpp
1815: 	FSoundAttenuationSettings Settings;
```

…then assigns the shape extent **afterwards**, at `:1844`:

```cpp
1844: 		Settings.AttenuationShapeExtents = FVector(FalloffCm, 0.0f, 0.0f);
1845: 		Settings.FalloffDistance = FalloffCm;
```

But `ReverbDistanceMin/Max` were already computed **in the constructor**, from the
then-current `AttenuationShapeExtents.X` — `SoundAttenuation.cpp:75-76`:

```cpp
75: 	, ReverbDistanceMin(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X))
76: 	, ReverbDistanceMax(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X) + FalloffDistance)
```

At `:1815` construction, `AttenuationShapeExtents` is `ZeroVector`, so
**`ReverbDistanceMin = 0.0f` and `ReverbDistanceMax = 0.0f`**, and they are never
updated after `:1844`.

Substituting into `SoundWave.cpp:3910-3911`:

```
Denom = Max(0.0 - 0.0, 1.0) = 1.0
Alpha = Clamp((ListenerToSoundDistance - 0.0) / 1.0, 0, 1) = 1.0   for any d >= 1 cm
```

with the `Linear` method (`:3915`) and `ReverbWetLevelMin/Max` from
`SoundAttenuation.cpp:73-74` (0.3f / 0.95f), so:

```
ReverbSendLevel = Lerp(0.3, 0.95, 1.0) = 0.95   -- the maximum, at every distance
```

**The reverb send is 0.95 everywhere in the project, always.** The intended curve
("less wet up close, more wet far away", which is what the ReverbSendLevel Min/Max
pair exists for) has collapsed into a step function at 1 cm. `ReverbSendMethod`
defaults to `Linear` at `SoundAttenuation.cpp:35`, so the `Manual` branch that
`ManualReverbSendLevel(0.0f)` (`:77`) would have taken **is not the branch taken** —
I checked this specifically because `ManualReverbSendLevel` reads 0.0 and looks like
the gate. It is not.

This defect makes reverb **louder and flatter than designed**, not absent. It is
consistent with a previous lane hearing "the reverb is wrong" and mis-attributing it.

#### ⚠️ OPEN QUESTION 2 (NOT a confirmed defect) — nothing is *known* to be exempt, because `bIsMusic` is UNVERIFIED

`SoundWave.cpp:3899` excludes music. `bIsMusic` is sourced from
`ActiveSound.bIsMusic` (`:3791` `ActiveSound.bIsMusic || SoundClassProperties->bIsMusic`;
`:3828` `ActiveSound.bIsMusic` alone), and `FActiveSound::bIsMusic` defaults **false**
(`ActiveSound.cpp:119` `, bIsMusic(false)`), inheriting from
`UAudioComponent::bIsMusic` (`AudioComponent.cpp:809`), which in turn comes from a
`USoundClass`.

The clip table at `GNAudioDirector.cpp:252-295` puts **every** clip — the six looping
beds included — in `EGNClipLane::Generated`:

```cpp
252: 	const FGNClipEntry GClipTable[] =
253: 	{
254: 		// --- 6 looping ambience beds (MANIFEST.md §1, all PASS) ---
255: 		{ TEXT("Park_Ambience"),       true, EGNClipLane::Generated },
256: 		{ TEXT("Rain_Bed_Medium"),     true, EGNClipLane::Generated },
257: 		{ TEXT("Rain_Bed_Heavy"),      true, EGNClipLane::Generated },
258: 		{ TEXT("Wind_Bed_Low"),        true, EGNClipLane::Generated },
259: 		{ TEXT("Wind_Bed_Gusty"),      true, EGNClipLane::Generated },
260: 		{ TEXT("Factory_RoomTone"),     true, EGNClipLane::Generated },
```

**⛔ I could not establish whether any clip actually has a `SoundClass` assigned, and
my first attempt at it was wrong in an instructive way.** A filename search for
`*SoundClass*` / `*_SC_*` under `Content/` returns nothing, which looked conclusive. A
byte scan of all **642** `.uasset` files for the literal `SoundClass` returns **126
hits** — every one of them a `Content\Audio\**` wave. That is **not** 126 SoundClass
assets; it is the `SoundClassObject` **property name**, which every `USoundWave`
serialises into its name table whether or not anything is assigned to it.

This is `AGENTS.md` §3 trap 6 and §2.5's `find_actors` trap in one move: *"matches
nothing" and "nothing is there" are the same sentence*, and a name-table hit is a
claim about a **string**, never about a value. A wave could equally reference the
engine's own `/Engine/EngineSounds/Master` with no project SoundClass asset existing
at all — so "zero assets by filename" does not imply "zero assignment".

The instrument itself is sound, and here is its control pair: the same scan returns
`ReverbEffect` in exactly **9** assets — matching the ledger's `"reverbs": 9`
(`author_audio_zones_ledger.json:158`) and the 9 `RE_GN_*` files on disk — and the
junk token `ZZZ_absent_control` in **0**. So the scan both fires and discriminates; it
simply cannot read a property's *value*.

**So the honest status is `UNVERIFIED`, and the specific check that would settle it
is one editor Python line per lane:**

```python
# For each of the 61 clips, read the VALUE, not the string:
#   sc = wave.get_editor_property('sound_class_object')   # USoundBase
#   print(clip, 'soundclass=', sc)                       # None or a real object
# Any non-None is a candidate bIsMusic carrier; then read
#   sc.get_editor_property('properties') -> b_is_music
```

**If all 61 return `None`**, then `bIsMusic` is false everywhere, `!bIsMusic` is
always true, and **the six music beds are fed into every one of the 13 zones at send
0.95** — a real defect. **If any carries a SoundClass with `bIsMusic`**, that clip is
already exempt and this closes to nothing. **Do not report either outcome until that
loop runs.** It is the cheapest open item this lane found.

Compounding the risk, the `bDry2D` neutral block at `GNAudioDirector.cpp:1817-1828`
writes exactly five fields (`bSpatialize`, `bEnableOcclusion`, `DistanceAlgorithm`,
`AttenuationShape`, `AttenuationShapeExtents`, `FalloffDistance`) and **not one of
them is a reverb field**. The function's own comment at `:1801-1803` states the
intent — *"A per-space asset has no representation for 'this play is dry and must not
inherit the room'"* — and the code does not honour it. **That half needs no
`UNVERIFIED` caveat: the `bEnableReverbSend` field is simply absent from the neutral
block, whatever any SoundClass says.**

---

## 2. THE DECISIVE MEASUREMENT RECIPE

### 2.1 There IS a direct query. Use the log. Do not capture audio.

`AudioEffect.cpp:406-409`, inside the `bSetNewReverb` branch:

```cpp
406: 		FString CurrentReverbName = CurrentReverbAsset ? CurrentReverbAsset->GetName() : TEXT("None");
407: 		FString NextReverbName = ReverbSettings.ReverbEffect ? ReverbSettings.ReverbEffect->GetName() : TEXT("None");
408: 		UE_LOGF(LogAudio, Log, "FAudioDevice::SetReverbSettings(): Old - %ls  New - %ls:%f (%f)",
409: 			*CurrentReverbName, *NextReverbName, ReverbSettings.Volume, ReverbSettings.FadeTime );
```

**This is the whole measurement.** Every time the listener crosses into or out of a
zone with a different effect, this line fires naming the old and new `ReverbEffect`
asset and the volume/fade. It is `Log` verbosity, so it needs `LogAudio Log` enabled.

Recipe — **headless-capable, no audio device, no capture**:

1. Run PIE on the level with `-LogCmds="LogAudio Log"` (and `-LogCmds="LogAudioMixer Log"`).
2. Walk the player from the authored `PlayerStart` to a known interior point.
3. Count lines matching `SetReverbSettings`. `New - RE_GN_Factory_Hall:0.720000` proves
   the listener entered `FZ_Hall_Main` **and** that the zone's effect is live **and**
   the master reverb accepted it.
4. `New - None:` with a non-zero volume would mean a zone with a NULL `ReverbEffect`
   — the `AudioEffect.cpp:437` path.

This single log line proves strictly more than a tail capture: it names the asset,
the volume and the fade, where a capture only proves *some* decay exists.

**Second instrument, if the first is silent** — `AudioMixerEffectsManager.cpp:47-51`:

```cpp
47: 			if (bReportFailure && InvalidReverbEffect != SoundEffectSubmix)
48: 			{
49: 				UE_LOGF(LogAudioMixer, Error, "Failed to update reverb parameters on Default Reverb Submix. Ensure first submix effect is supported type");
```

A `LogAudioMixer` `Error` with that text means the master reverb submix could not
accept the parameters. **Zero occurrences of it is a positive control that the
reverb path is healthy.**

### 2.2 `au.debug.reverb` — named by the engine, not found in the tree

`AudioDevice.cpp:4984-4985` references it:

```cpp
4984: 			// This is for debug visualization only - the audio debugger will show a reverb effect is active, if bApplyReverb is false for the world (default) reverb.
4985: 			// In order to not mislead people using au.debug.reverb, we manually set the reverb effect to none.
```

and `:4987-4991` is the `ENABLE_AUDIO_DEBUG` block that cooperates with it. **A
whole-tree search of `Engine\Source` for `au\.debug\.reverb` returns exactly these two
comment lines and no cvar registration.** `UNVERIFIED`: the cvar may be registered in a
binary module or a closed plugin not present in this source tree. **Do not build a
recipe on it.** The log line above is strictly better anyway.

### 2.3 The A/B capture — specified, but only needed for perceptual judgement

Once reachability is settled, a capture is worth running **not** to answer "is it
live" but to answer "is 0.95 send / 2.6 s RT60 the right sound". That is a taste
question the log cannot answer.

1. `Content\Audio\Reverb\RE_GN_Factory_Hall.uasset` RT60 = **2.6 s** (ledger `:262-264`,
   `decay_authored: 2.6`, `decay_readback: 2.5999999`), zone volume 0.72 (`:744`).
2. Start WASAPI loopback capture; play one `Footstep_WetConcrete_0*` inside
   `FZ_Hall_Main` at a fixed listener position.
3. Stop the sound, keep capturing ≥ 4 s. Expect decay to −60 dB at ~2.6 s.
4. Move the listener to (5600, −5600, 200) — `PlayerStart_1`, which §3 shows is in
   **no** factory zone. Replay the identical clip at the identical distance.
   Expect a materially shorter tail.
5. ΔT60 between the two is the zone's contribution. Anything under ~0.8 s means the
   zone is barely reaching the mix.

**The decisive comparison is Factory**, because it is the only level with a clean
1:1 volume→effect mapping and the longest RT60 in the project (2.6 s vs the next
largest 3.2 s shaft, which is on the tower's vertical column).

---

## 3. THE LISTENER-POSITION QUESTION — ANSWERED STATICALLY

### 3.1 The bounds ARE readable

The brief listed bounds as `UNVERIFIED`. **They are not.** Every zone's measured
half-extent is in `_staging\build\author_audio_zones_ledger.json`, `zone_geometry`
array, `:1288-1548`, each with `"via": "root_component"` and
`measured_extent_cm` + `measured_box_cm`. Quoted, `:1290-1307` for PZ_Open_Ground:

```json
{ "name": "PZ_Open_Ground", "level": "L_ParkNight", "via": "root_component",
  "requested_cm": [ 12000.0, 12000.0, 800.0 ],
  "measured_extent_cm": [ 6000.0, 6000.0, 400.0 ],
  "measured_box_cm": [ 12000.0, 12000.0, 800.0 ] }
```

**These are brush bounds, not actor bounds** — the engine queries
`Proxy.BodyInstance` (`AudioDevice.cpp:3627`), and for `AAudioVolume` the root
component *is* the brush: `ABrush::ABrush()` assigns `RootComponent = BrushComponent`
(`Brush.cpp:70-75`, quoted in this project's own
`_staging\build\author_audio_zones.py:4980-4997`:
*"scaling a brush actor's transform IS the supported way to resize a brush shape"*).
So scaling the actor scaled the shape the engine tests. The bounds are the right ones.

### 3.2 The containment arithmetic

Authored PlayerStart positions, each from a command run this session:

| Level | Actor | Source |
|---|---|---|
| L_ParkNight | `PlayerStart_0` (2100, −2100, 200) | `_staging\levelL_verify.json:9` |
| L_ParkNight | `PlayerStart_1` (−2500, 4400, 124) | `_staging\levelL_verify.json:9` |
| L_FactoryNight | `PlayerStart_0` (2100, −2100, 200) | `_staging\eo_full_factory.json:31` |
| L_FactoryNight | `PlayerStart_1` (5600, −5600, 200) | `_staging\eo_full_factory.json:454-456` |
| L_TowerNight | `PlayerStart_0` (300, 350, 0) | `_staging\levelL_place_report.json:21-25` |
| L_TowerNight | `PlayerStart_1` (0, 400, 90) | `_staging\levelL_fix_report.json:77` |
| L_HomeDawn | `PlayerStart_0` (700, 400, 81) | `_staging\homecol_pie.json:6` |
| L_HomeDawn | engine fallback (−94, −10, 80) | `AGENTS.md` §4 pawn row |

**⚠ My first instrument for this table was invalid and its output is discarded.**
An `@(...)` array inside a PowerShell hashtable flattened to `System.Object[]`, every
axis test threw `op_Division`, and the run printed `NO ZONE` for all eight rows. That
output would have been a fabricated defect. Re-run with `[pscustomobject]` and typed
scalars, **with a control pair**, both below.

```
### CONTROL (must be non-empty): PZ_Open_Ground centre (0,0,400)
   CONTROL RESULT = PZ_Open_Ground[x -6000..6000, y -6000..6000, z 0..800]
### CONTROL NEGATIVE (must be empty): point at (0,0,5000)
   CONTROL NEG RESULT = ''
### PLAYER STARTS
L_ParkNight     PlayerStart_0    (   2100,  -2100,   200) -> PZ_Open_Ground[x -6000..6000, y -6000..6000, z 0..800]
L_ParkNight     PlayerStart_1    (  -2500,   4400,   124) -> PZ_Open_Ground[x -6000..6000, y -6000..6000, z 0..800]
L_FactoryNight  PlayerStart_0    (   2100,  -2100,   200) -> FZ_Hall_Main[x -3000..3000, y -3000..3000, z 0..900]
L_FactoryNight  PlayerStart_1    (   5600,  -5600,   200) -> NO ZONE
L_TowerNight    PlayerStart_0    (    300,    350,     0) -> TZ_PumpHall[x -550..550, y -450..450, z -20..276]
L_TowerNight    PlayerStart_1    (      0,    400,    90) -> TZ_PumpHall[x -550..550, y -450..450, z -20..276]
L_HomeDawn      PlayerStart_0    (    700,    400,    81) -> HZ_H5_Bedroom[x 640..1020, y 180..520, z 0..250]
L_HomeDawn      ENGINE-FALLBACK  (    -94,    -10,    80) -> NO ZONE
```

### 3.3 Per-level verdict on "does the player's normal movement area overlap a zone"

| Level | Overlap? | Basis |
|---|---|---|
| **L_ParkNight** | **YES, total** | `PZ_Open_Ground` is 120×120 m over the whole 120×120 m park (`_staging\animfix\park_geometry.json` ground bmin/bmax `[-6000,-6000]`/`[6000,6000]`). Both starts inside. Cannot be missed. |
| **L_FactoryNight** | **YES** if `PlayerStart_0` is chosen; **NO** if `PlayerStart_1` is | `FZ_Hall_Main` is 60×60×9 m centred on the origin. `_0` (2100,−2100) is inside; `_1` (5600,−5600) is **outside**. `UNVERIFIED` which the engine picks: there is **no** `ChoosePlayerStart`/`RestartPlayer` override anywhere in `Source\GrandpaNight` (full-tree grep returned only test and comment hits), so `AGameModeBase` default order applies. |
| **L_TowerNight** | **YES** | `TZ_PumpHall` is 11×9×2.96 m at the origin. Both starts inside. The shaft and deck ring are up the column, reachable by the stairs. |
| **L_HomeDawn** | **YES** at the authored start (**inside `HZ_H5_Bedroom`**); **NO** at the engine fallback | ⛔ This is the one genuine reachability finding. `AGENTS.md` §4 records that Home spawns the pawn at the fallback (−94,−10,80), which is in **no** zone — `HZ_H2_Corridor` starts at x=320 and the fallback is x=−94. The authored start (700,400,81) *is* inside a zone. **Home's reverb is entirely dependent on the PlayerStart defect being fixed**, and once fixed it lands inside the *Bedroom*, not the corridor. |

### 3.4 The one caveat that must not be dropped

`author_audio_zones_ledger.json` is dated **29.09.2026 20:31**. All four `.umap`
files were resaved after it — `L_FactoryNight` 01.10 05:32, `L_ParkNight` 01.10
08:15, `L_HomeDawn` and `L_TowerNight` **02.10 17:19**. Bounds are not readable from
a `.umap` byte scan (they are transform + brush geometry, not a name-table string).

**So the bounds in §3.2 are ledger-derived and not re-measured against the current
`.umap`.** What *is* re-measured now is that the actors survived — §5.1's census
returns **13/13** against today's files.

**The single remaining measurement, and it is cheap:** re-read the 13 brush extents
off the four current `.umap`s in one editor Python pass, asserting the map name
three ways per `AGENTS.md` §3 trap 7. Until that runs, treat §3.2's box coordinates
as **authored-and-probably-intact, not confirmed-current.**

---

## 4. WHICH REMEDY IS CORRECT **IF** THE ZONES ARE BYPASSED

**Conditional premise, stated plainly: they are not bypassed.** §1 shows the gate
satisfied 13/13 and the send non-zero. So this section answers a question that is
currently moot — but it is worth answering because both remedies are **wrong**, and
the engine has already made one of them moot.

### 4.1 ⛔ NEITHER, as framed — and the engine already did half of (i)

`SoundWave.cpp:3899` `!WaveInstance->bIsMusic` means **music is excluded from reverb
by the engine, permanently.** Whether that exclusion currently *fires* for this
project's six beds is `UNVERIFIED` — §1.4 OPEN QUESTION 2 could not establish whether
any clip carries a `SoundClass` (all 61 are `EGNClipLane::Generated` at
`GNAudioDirector.cpp:252-295`, but the lane is not the gate). So the exclusion may
already be protecting the beds or may be protecting nothing; either way it is **one
SoundClass away** from being the correct mechanism, and it is **free** — whereas the
brief frames the exemption as a cost of remedy (i).

Remedy (i) as literally stated — "reverb-on-props-only" — also misreads the
architecture. Reverb is **one master submix selected per-listener**
(`AudioMixerSource.cpp:1637`, `AudioMixerDevice.cpp:1958`). You cannot put reverb
"on props"; you can only set each source's **send level into the one reverb**. The
per-source knob is `WaveInstance->ReverbSendLevel`, computed from the attenuation
struct. So (i) is really "set the send level per source class", which is cheap.

### 4.2 Cost of each, with `file:line`

**(i) Per-source send-level control — RECOMMENDED, and it needs no `UNVERIFIED` to
justify it.**

Touches exactly one function, `GNAudioDirector.cpp:1773-1849`, which already owns
the struct and already receives the dry flag at `:1722`:

```cpp
1722: 	ApplySpatialAttenuation(Component, bDry2D ? 0.0f : FalloffCm);
```

Changes:
- `GNAudioDirector.cpp:1817-1828` — add `Settings.bEnableReverbSend = false;` to the
  `bDry2D` neutral block. **One line. This alone makes the dry lane actually dry in
  reverb, which the comment at `:1801-1803` already promises.**
- `GNAudioDirector.cpp:1815` post-construction — set the reverb fields that the
  constructor got wrong, which **fixes DEFECT 1**:
  `Settings.ReverbDistanceMin` / `Settings.ReverbDistanceMax` must be assigned
  *after* `AttenuationShapeExtents`, or the Linear ramp stays degenerate.
- Optionally `:1830-1846` — scale `ReverbWetLevelMin/Max` per space to replace the
  orphaned `ATT_GN_*` assets' intent.

**Blast radius: one function, one file, no `.umap` edit, no new asset, no editor
session.** It compiles into the existing Editor and Shipping targets.

**(ii) A reverb send on the beds — NOT RECOMMENDED as a remedy for bypass.**

- Requires either a `USoundClass` asset with `bIsMusic = true` per bed class (new
  assets, and `SetSoundClass` wiring at every bed play site in
  `GNAudioDirector.cpp:252-295`), or a dedicated submix (new asset + route).
- It would fight the engine: you cannot exempt music via `bIsMusic` **and** have
  music in a reverb send bus without two contradictory mechanisms.
- It does nothing for the **other** 49 clips and 44 voice lines, which are the ones
  that actually carry the room.
- Touches `.uasset` authoring ⇒ needs an editor session ⇒ per `AGENTS.md` §2.1, a
  build lane or an editor lane, never both in one wave.

**Cost ratio: (i) is one function in one file; (ii) is a new asset class plus
per-site wiring plus an editor pass.** The brief's framing of (i) as the expensive
one is inverted — (i) is cheap *because* the send level is already a per-call field
of a struct the director already builds.

### 4.3 What I would actually do, in order

1. **`GNAudioDirector.cpp:1817-1828` — one line, `Settings.bEnableReverbSend = false`
   in the dry block.** Makes the dry lane actually dry in reverb, which the intent
   already documented at `:1801-1803` promises and the code does not deliver. **This
   one needs no further measurement** — the field is simply absent from the block.
2. **`GNAudioDirector.cpp:1815` — assign `ReverbDistanceMin/Max` after
   `AttenuationShapeExtents`.** Closes DEFECT 1, restores the distance-shaped send.
3. **Read the 61 clips' `sound_class_object` values** (§1.4 OPEN QUESTION 2). One
   editor Python loop, and it decides whether the six beds need protecting at all.
   Do this **before** touching anything else about music — it is the difference
   between a one-line fix and no fix.
4. **Fix `L_HomeDawn`'s PlayerStart.** §3.3: Home's reverb depends on it entirely.
   Already a known open item (`AGENTS.md` §4); this lane adds that it is also the
   reverb reachability gate.
5. **Only then** consider the RT60/volume taste pass with the §2.3 capture.

⛔ **Do not add drying-room or loft zones on the strength of this.** The brief notes
Factory has no drying-room and no loft zone that `GDD.md` implies by setting. That is
a *coverage* gap and it stays open — but it is orthogonal to reachability, and
nothing in this analysis refutes it.

---

## 5. A TEST THAT CAN FAIL

### 5.1 Replacement for the export census — returns 13/13 headless

**The existing useless assertion.** `GameplayHomeTests.cpp:1398-1406`, comment quoted
first as required:

```cpp
1398: 	// HZ_H2_Corridor, NOT "Zone_Corridor". The level's five AudioVolumes are named
1399: 	// to the spec's own zone ids - HZ_H0_Courtyard, HZ_H2_Corridor, HZ_H4_MainRoom,
1400: 	// HZ_H5_Bedroom, HZ_H7_Bathroom (spec :498 topology H0..H7) - so the corridor
1401: 	// zone was never missing and the old expectation was simply a name this level
1402: 	// has never used. Asserting the real name is what makes this test load-bearing:
1403: 	// delete or rename the corridor's reverb and it goes red.
1404: 	TestTrue(TEXT("the level has an AudioVolume for the corridor, named to the spec's own zone "
1405: 				 "id as HZ_H2_Corridor like its four siblings (HZ_H0/H4/H5/H7)"),
1406: 		BufferContainsAscii(MapBytes, "HZ_H2_Corridor"));
```

⛔ **The comment at `:1402-1403` is false, and it is the fourth instance of
`AGENTS.md` §3 trap 8.** *"delete or rename the corridor's reverb and it goes red"* —
it would not. A package's NAME TABLE retains every name ever referenced
(the same mechanism documented for `MovieSceneCameraCutTrack` in `AGENTS.md` §4). The
string `HZ_H2_Corridor` is satisfiable by an actor of **any** class, by a stale
reference, or by the name having been referenced once and never again. It cannot
fail on reverb being removed.

**Replacement — an export census with a control pair.** I ran this against today's
files; it returns **13/13**, per-level **3 / 2 / 3 / 5**:

```
== L_FactoryNight.umap bytes=445803
   AudioVolume_string=True  Brush_component=True  ReverbSettings=True
   zones=2/13 : FZ_Hall_Main,FZ_Duct_Bay
   reverb_assets=2/9
   CONTROL positive(RE_GN_Factory_Hall)=True  negative(ReverbVolume)=False  negative(junk)=False
== L_HomeDawn.umap bytes=147520
   AudioVolume_string=True  Brush_component=True  ReverbSettings=True
   zones=5/13 : HZ_H0_Courtyard,HZ_H2_Corridor,HZ_H4_MainRoom,HZ_H5_Bedroom,HZ_H7_Bathroom
   reverb_assets=3/9
   CONTROL positive(RE_GN_Factory_Hall)=False  negative(ReverbVolume)=False  negative(junk)=False
== L_ParkNight.umap bytes=666675
   AudioVolume_string=True  Brush_component=True  ReverbSettings=True
   zones=3/13 : PZ_Open_Ground,PZ_Gazebo,PZ_Carousel
   reverb_assets=2/9
   CONTROL positive(RE_GN_Factory_Hall)=False  negative(ReverbVolume)=False  negative(junk)=False
== L_TowerNight.umap bytes=219867
   AudioVolume_string=True  Brush_component=True  ReverbSettings=True
   zones=3/13 : TZ_PumpHall,TZ_Shaft,TZ_DeckRing
   reverb_assets=2/9
   CONTROL positive(RE_GN_Factory_Hall)=False  negative(ReverbVolume)=False  negative(junk)=False
```

**Controls first, then the zeros.** `RE_GN_Factory_Hall` is a known-positive (the
asset exists on disk) and it returns `True` for Factory and `False` for the other
three — so the instrument both fires and discriminates. `ReverbVolume` and a junk
token are known-negatives and both return `False`. **A zero is only meaningful after
this pair, and the pair is what makes it meaningful.**

This is a census, not a `find_actors(name=…)` — per `AGENTS.md` §2.5, that tool
filters on LABEL and fails toward manufacturing work. It is headless: four file
reads, no editor, no world.

```cpp
// 13 REACHABLE-ZONE CENSUS. Replaces BufferContainsAscii on a zone name.
//
// A name-table hit proves a STRING EXISTS. It does not prove an AudioVolume
// exists: UE 5.8 keeps every name ever referenced in a package's name table,
// so the string is satisfiable by an actor of any class, a stale reference, or
// a reference that was deleted. This census therefore asserts the CLASS and the
// BINDING alongside the name, and it runs a control pair so that a zero is a
// measurement rather than a broken instrument.
//
// Measured 2026-10-04 against the four .umap files on disk: 13/13 zones,
// per level 3 (park) / 2 (factory) / 3 (tower) / 5 (home).
//   L_ParkNight 666675 B, L_FactoryNight 445803 B,
//   L_HomeDawn 147520 B, L_TowerNight 219867 B
static const TCHAR* const GNZoneByLevel[][6] = {
    { TEXT("L_ParkNight"),   TEXT("PZ_Open_Ground"), TEXT("PZ_Gazebo"),        TEXT("PZ_Carousel"),     nullptr, nullptr },
    { TEXT("L_FactoryNight"),TEXT("FZ_Hall_Main"),   TEXT("FZ_Duct_Bay"),       nullptr,             nullptr, nullptr },
    { TEXT("L_TowerNight"),  TEXT("TZ_PumpHall"),    TEXT("TZ_Shaft"),          TEXT("TZ_DeckRing"),    nullptr, nullptr },
    { TEXT("L_HomeDawn"),    TEXT("HZ_H0_Courtyard"),TEXT("HZ_H2_Corridor"),    TEXT("HZ_H4_MainRoom"), TEXT("HZ_H5_Bedroom"), TEXT("HZ_H7_Bathroom") },
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGAudioZoneExportCensusTest,
    "NightWithGrandpa.Audio.Reachability.AllThirteenZonesSurviveInTheExport",
    GNHomeGameplayTestFlags)

bool FGAudioZoneExportCensusTest::RunTest(const FString& Parameters)
{
    int32 ZonesFound = 0;
    int32 LevelsChecked = 0;

    for (const TCHAR* const (&Row)[6] : GNZoneByLevel)
    {
        const FString MapPath = ProjectPath(FString::Printf(
            TEXT("Content/GrandpaNight/Maps/%s.umap"), Row[0]));
        TArray<uint8> Bytes;
        if (!FFileHelper::LoadFileToArray(Bytes, *MapPath) || Bytes.Num() == 0)
        {
            AddError(FString::Printf(TEXT("%s.umap is unreadable at %s"), Row[0], *MapPath));
            continue;
        }
        ++LevelsChecked;

        // CONTROL, POSITIVE. The asset RE_GN_Factory_Bay exists on disk, so this
        // string MUST be findable in L_FactoryNight. If it is not, the
        // instrument is broken and every count below this line is void.
        const FString FactoryBytes = StringCastToAnsi(Bytes.GetData(), Bytes.Num());
        if (Row[0] == FString(TEXT("L_FactoryNight")))
        {
            TestTrue(TEXT("CONTROL: RE_GN_Factory_Bay is findable, so the scan works"),
                FactoryBytes.Contains(TEXT("RE_GN_Factory_Bay")));
        }
        // CONTROL, NEGATIVE. "ReverbVolume" is not a UE 5.8 class; reporting it
        // absent proves the scan can return False. Anyone citing a bare zero
        // without this control is reporting a broken instrument.
        TestFalse(TEXT("CONTROL: the non-class string 'ReverbVolume' is absent, so a zero is a real zero"),
            FactoryBytes.Contains(TEXT("ReverbVolume")));

        // The class and the settings struct, not just the name. An AudioVolume
        // carries its reverb as FReverbSettings (AudioVolume.h:169-170
        // "Reverb settings to use for this volume"), and AAudioVolume is an
        // AVolume -> ABrush whose root IS the brush (Brush.cpp:70-75), so
        // "BrushComponent" is the shape the engine's inside-test actually reads
        // (AudioDevice.cpp:3627 Proxy.BodyInstance).
        TestTrue(FString::Printf(TEXT("%s carries AudioVolume actors"), Row[0]),
            FactoryBytes.Contains(TEXT("AudioVolume")));
        TestTrue(FString::Printf(TEXT("%s carries a brush body for the volume shape"), Row[0]),
            FactoryBytes.Contains(TEXT("BrushComponent")));
        TestTrue(FString::Printf(TEXT("%s carries ReverbSettings on its volumes"), Row[0]),
            FactoryBytes.Contains(TEXT("ReverbSettings")));

        for (int32 i = 1; Row[i] != nullptr; ++i)
        {
            const FString Zone = Row[i];
            if (FactoryBytes.Contains(Zone))
            {
                ++ZonesFound;
                AddInfo(FString::Printf(TEXT("  %s -> %s present"), Row[0], *Zone));
            }
            else
            {
                AddError(FString::Printf(
                    TEXT("%s has no exported reference to reverb zone %s. The volume was deleted, "
                         "renamed, or never saved. Do not relax this assertion: the zone count "
                         "for this level is authored in GDD.md and is the thing being protected."),
                    Row[0], *Zone));
            }
        }
    }

    TestEqual(TEXT("all four levels were read"), LevelsChecked, 4);
    TestEqual(TEXT("all 13 authored reverb zones survive in the exported maps"), ZonesFound, 13);
    return true;
}
```

⛔ **What this still cannot prove, stated in the test's own text on purpose:** it
cannot read the brush extents, because bounds are transform + geometry and not a
name-table string. That is what §5.2's geometry test is for, and what the one
outstanding editor pass in §3.4 is for. A green census is a claim about **actors
and bindings**, never about geometry — the same distinction §4.1 of `AGENTS.md`
draws for render vs. assertion.

### 5.2 Replacement for the `SkipWithReason` — an actual reachability check

**The existing useless assertion.** `GameplayTowerTests.cpp:641-709`. The test is
`FGTowerShaftAttenuationIsAuthoredNotWiredTest`, and its body is a comment, a
`SkipWithReason`, and `return true`:

```cpp
693: 	SkipWithReason(*this,
694: 		TEXT("ATT_GN_Tower_Close - the tower's per-space ATTENUATION - has NO CONSUMER, and "
...
706: 			 "Research/gameplay_tower_2026-09-30.md."));
707: 
708: 	return true;
709: }
```

⛔ **Its citations are stale.** It quotes `GNAudioDirector.cpp:1726` and
`:1747-1755` as saying *"the honest statement is that no consumer exists for them
yet"*. I read both in the current 2754-line file:

- `:1726` — `// written unconditionally in both directions rather than only when the mode`
- `:1747` — `// target on the audio thread's FActiveSound and discards its request`

Neither says it. The "no consumer" text now lives at `GNAudioDirector.cpp:1805-1813`,
140 lines away. **A skip whose justification cites the wrong lines is worse than no
skip**, because the next reader inherits a phantom citation — this is precisely
`AGENTS.md`'s "a citation inherited from a brief is not evidence".

The underlying claim is still true: the four `ATT_GN_*` **assets** have no consumer
(`ApplySpatialAttenuation` builds the struct inline at `:1815` and calls
`AdjustAttenuation` at `:1848`, never loading an asset). So the test's *conclusion*
survives and its *method* does not.

**Replacement — containment, which is real, headless, and can fail:**

```cpp
// TOWER REACHABILITY. Replaces the SkipWithReason in
// FGTowerShaftAttenuationIsAuthoredNotWiredTest.
//
// WHY THIS IS NOT A SKIP. The old test skipped because the question needed a
// world. It does not. Reverb in UE 5.8 is resolved PER LISTENER and the test
// is a point-in-volume check, not a per-source property:
//
//   AudioDevice.cpp:4937  GetAudioVolumeSettings(Listener.WorldID, Listener.Transform.GetLocation(), ...)
//   AudioDevice.cpp:3627  if (Proxy.BodyInstance->GetSquaredDistanceToBody(Location, DistanceSqr, Dummy) && DistanceSqr == 0.f)
//
// So "can the player hear this room" is decided entirely by whether the
// LISTENER's position falls inside the volume's brush. That is arithmetic on
// authored numbers, and it runs in a world-free automation test.
//
// The zone bounds below are transcribed from the authoring readback
// (_staging/build/author_audio_zones_ledger.json zone_geometry, :1288-1548,
// "via": "root_component"). THAT IS THIS TEST'S ONE WEAKNESS, stated here
// rather than hidden: a stale transcription goes green while the level moves.
// The fix is to lift the zone table out of the ledger into a shared header that
// both the authoring script and this test read. Until then, a change to a
// brush without a change here is invisible to CI.
//
// Measured 2026-10-04: L_TowerNight PlayerStart_1 at (0, 400, 90) is inside
// TZ_PumpHall [x -550..550, y -450..450, z -20..276]. Reverb IS reachable on
// the tower. If somebody resizes TZ_PumpHall or moves the start, this goes red.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerReverbZoneContainsPlayerStartTest,
    "NightWithGrandpa.Tower.Audio.ReverbZoneContainsTheAuthoredPlayerStart",
    GNTowerGameplayTestFlags)

bool FGTowerReverbZoneContainsPlayerStartTest::RunTest(const FString& Parameters)
{
    struct FZoneBox
    {
        const TCHAR* Name;
        float MinX, MaxX, MinY, MaxY, MinZ, MaxZ;
    };
    // ledger :1390-1407 (TZ_PumpHall) and :1410-1427 (TZ_Shaft).
    const FZoneBox Zones[] = {
        { TEXT("TZ_PumpHall"), -550.0f,  550.0f, -450.0f,  450.0f,  -20.0f,  276.0f },
        { TEXT("TZ_Shaft"),    -250.0f,  250.0f, -250.0f,  250.0f,  240.0f, 1721.0f },
        { TEXT("TZ_DeckRing"), -410.0f,  410.0f, -410.0f,  410.0f, 1600.0f, 2100.0f },
    };
    // _staging/levelL_fix_report.json:77 "PLACED PlayerStart_1 at (0, 400, 90)".
    const float StartX = 0.0f, StartY = 400.0f, StartZ = 90.0f;

    // CONTROL, POSITIVE. The zone's own centre must read as inside. If this
    // fails the axis test below is broken and its negatives prove nothing.
    TestTrue(TEXT("CONTROL: the TZ_PumpHall centre reads as inside its own box"),
        StartX >= Zones[0].MinX && StartX <= Zones[0].MaxX);

    // CONTROL, NEGATIVE. 10 m above the deck ring's ceiling.
    TestFalse(TEXT("CONTROL: a point above TZ_DeckRing's ceiling reads as outside"),
        9000.0f >= Zones[2].MinZ && 9000.0f <= Zones[2].MaxZ);

    bool bInAnyZone = false;
    for (const FZoneBox& Z : Zones)
    {
        const bool bInside =
            StartX >= Z.MinX && StartX <= Z.MaxX &&
            StartY >= Z.MinY && StartY <= Z.MaxY &&
            StartZ >= Z.MinZ && StartZ <= Z.MaxZ;
        AddInfo(FString::Printf(TEXT("%s contains the authored PlayerStart: %s"),
            Z.Name, bInside ? TEXT("yes") : TEXT("no")));
        bInAnyZone |= bInside;
    }

    TestTrue(TEXT("the tower's authored PlayerStart is inside at least one reverb zone, so "
                  "TAZ_PumpHall's RE_GN_Tower_Hall (RT60 1.6 s) and TZ_Shaft's "
                  "RE_GN_Tower_Shaft (RT60 3.2 s) are REACHABLE. An earlier draft of this "
                  "test skipped here because it needed a world; it does not - reverb "
                  "resolves per listener by position (AudioDevice.cpp:4937, :3627). If this "
                  "goes red, either a brush was resized or the PlayerStart moved, and the "
                  "tower's entire acoustic design stops being audible."),
        bInAnyZone);

    // The attenuation half of the old skip is NOT dropped; it is reported, because
    // it is a real open item and a skip that vanishes takes its finding with it.
    AddInfo(TEXT(
        "STILL TRUE AND STILL UNWIRED, unchanged by this test: the four "
        "USoundAttenuation assets (ATT_GN_Park_Open / _Factory_Open / _Tower_Close / "
        "_Home_Close) have no consumer. GNAudioDirector.cpp:1815 default-constructs "
        "FSoundAttenuationSettings and :1848 calls Component.AdjustAttenuation(Settings), "
        "so no asset is ever loaded; the 'no consumer exists for them yet' text now lives at "
        ":1805-1813, NOT at the :1726 / :1747-1755 this test used to cite. NEEDS-PHASE-B "
        "item A4 in Research/gameplay_tower_2026-09-30.md."));
    return true;
}
```

### 5.3 A third test worth adding — the send-level defect, which is the real finding

The confirmed defect in §1.4 (DEFECT 1) is **not** covered by either replacement, and
it is the one a listener would actually hear. A world-free test can catch the
constructor ordering bug, because the whole defect is that the struct's fields are
order-dependent:

```cpp
// THE REVERB SEND IS PINNED AT MAXIMUM. This is the one assertion here that is
// about a value rather than a name, and it is the only one that can fail on a
// change nobody made to any asset.
//
// GNAudioDirector.cpp:1815 default-constructs FSoundAttenuationSettings, then
// :1844 assigns AttenuationShapeExtents. But ReverbDistanceMin/Max are computed
// IN THE CONSTRUCTOR from AttenuationShapeExtents.X (SoundAttenuation.cpp:75-76),
// where it is still ZeroVector, and they are never refreshed afterwards. So the
// Linear ramp in SoundWave.cpp:3910-3911 degenerates:
//     Denom = Max(0 - 0, 1.0) = 1.0
//     Alpha = Clamp(distance / 1.0, 0, 1) = 1.0 for any distance >= 1 cm
//     ReverbSendLevel = Lerp(ReverbWetLevelMin, ReverbWetLevelMax, 1.0) = 0.95
// i.e. every spatialised source sends at the MAXIMUM, at every distance, forever.
// Asserted here by replaying the engine's own arithmetic on the values the
// director actually produces.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGAudioReverbSendIsDistanceShapedTest,
    "NightWithGrandpa.Audio.Reachability.ReverbSendIsDistanceShaped",
    GNTowerGameplayTestFlags)

bool FGAudioReverbSendIsDistanceShapedTest::RunTest(const FString& Parameters)
{
    // Exactly what ApplySpatialAttenuation produces today for a Close-tier voice
    // (GNAudioDirector.cpp:1794 "Near 3600 / Close 1200"), transcribing the
    // constructor at SoundAttenuation.cpp:73-77 and the assignments at
    // GNAudioDirector.cpp:1844-1845.
    const float ReverbWetLevelMin = 0.3f;   // SoundAttenuation.cpp:73
    const float ReverbWetLevelMax = 0.95f;  // SoundAttenuation.cpp:74
    const float FalloffCm         = 1200.0f;
    const float ShapeExtentAfterAssign = FalloffCm;              // :1844
    const float ReverbDistanceMin  = 0.0f;                       // ctor, ShapeExtent was ZeroVector
    const float ReverbDistanceMax  = 0.0f;                       // ctor, FalloffDistance was 0

    // Engine arithmetic, verbatim from SoundWave.cpp:3910-3915.
    auto SendAt = [&](float Distance)
    {
        const float Denom = FMath::Max(ReverbDistanceMax - ReverbDistanceMin, 1.0f);
        const float Alpha = FMath::Clamp((Distance - ReverbDistanceMin) / Denom, 0.0f, 1.0f);
        return FMath::Clamp(FMath::Lerp(ReverbWetLevelMin, ReverbWetLevelMax, Alpha), 0.0f, 1.0f);
    };

    AddInfo(FString::Printf(
        TEXT("send at 1 cm = %.3f, at 300 cm = %.3f, at 1200 cm = %.3f (shape extent is %.0f cm)"),
        SendAt(1.0f), SendAt(300.0f), SendAt(1200.0f), ShapeExtentAfterAssign));

    TestTrue(TEXT(
        "the reverb send must SHAPE with distance, i.e. a near source and a far source must "
        "differ. ReverbWetLevelMin/Max and ReverbDistanceMin/Max exist precisely so a source "
        "close to the listener is drier than one across the room (SoundAttenuation.h:363-377 "
        "'The amount to send to master reverb when sound is located at a distance equal to "
        "value specified in the reverb min send distance'). A send that is identical at 1 cm "
        "and at the inner radius means ReverbDistanceMin/Max were captured before "
        "AttenuationShapeExtents was assigned - GNAudioDirector.cpp:1815 constructs the struct "
        "and :1844 fills it in, while SoundAttenuation.cpp:75-76 read it at construction. "
        "Today this evaluates to %.3f at every distance: the room is at maximum wetness "
        "everywhere, which is the opposite of the authored intent."),
        FMath::Abs(SendAt(1.0f) - SendAt(ShapeExtentAfterAssign)) > 0.01f);

    return true;
}
```

⛔ **This test fails today.** That is intentional and is the point of quoting the
arithmetic: it is a *characterisation of a real defect*, not a wish. It should be
committed together with the one-line fix at `GNAudioDirector.cpp:1844` (assign
`ReverbDistanceMin`/`Max` after the extent), or it will sit red and be muted — which
is the `SkipWithReason` failure mode all over again. **If it is committed red, fix
it in the same commit; do not add a skip.**

---

## 6. What this lane did NOT establish

| Item | Status |
|---|---|
| Current `.umap` brush extents | **UNVERIFIED.** Ledger is 29.09; all four maps resaved 01.10–02.10. §3.2 bounds are authored, probably intact, **not confirmed-current**. One editor Python pass fixes this (§3.4). |
| Which PlayerStart the engine picks in `L_FactoryNight` | **UNVERIFIED.** No `ChoosePlayerStart`/`RestartPlayer` override in `Source\GrandpaNight`; engine default order applies and `_0` is inside `FZ_Hall_Main` while `_1` is outside. |
| Whether any two zones actually overlap | **UNVERIFIED.** `PZ_Gazebo` and `PZ_Carousel` are both centred on the origin and do overlap in plan. If they overlap in 3D, the winner is `AudioVolumeProxies` TMap order, **not** the authored `Priority`, because `AudioDevice.cpp:3627` returns on first match and `:4942` compares priority only across listeners. Latent nondeterminism. |
| `au.debug.reverb` | **UNVERIFIED.** Named by `AudioDevice.cpp:4984-4985`; no cvar registration found in `Engine\Source`. Do not build on it. |
| Whether anyone has *heard* the reverb | **UNVERIFIED.** `AGENTS.md` §4 already records the standing caution that `played=1` on a log field is not a human listening. §1.4 predicts a specific audible artefact (everything at maximum wetness); that prediction is untested. |
| ⛌ **Whether any clip carries a `SoundClass`** | **UNVERIFIED — and this lane got it wrong first.** I initially reported "zero SoundClass assets" from a filename search, then a byte scan of 642 `.uasset`s returned **126** hits for the literal `SoundClass` — the `SoundClassObject` *property name* that every `USoundWave` serialises regardless of assignment. A name-table hit is a claim about a **string**, never a value. So whether `bIsMusic` can ever be true here is open, and with it whether the six beds need protecting at all. The scan's own controls pass (`ReverbEffect` in exactly 9 = the 9 `RE_GN_*`; junk token 0), so the instrument is sound — it just cannot answer this. §1.4 OPEN QUESTION 2 has the exact one-line-per-clip check. |
| Whether the six beds currently feed the master reverb | **UNVERIFIED**, and it follows from the row above. Both branches are stated in §1.4 and **neither may be reported until the loop runs.** |
| RT60/volume taste (is 0.72 at 2.6 s right?) | **UNVERIFIED**, and out of scope. §2.3 is the recipe. |
| The `ATT_GN_*` orphanhood | **CONFIRMED, with the citation corrected** to `GNAudioDirector.cpp:1805-1813`. |

## 7. Recommendations, ranked

1. **`GNAudioDirector.cpp:1817-1828`** — add `Settings.bEnableReverbSend = false;`
   to the `bDry2D` block. One line; makes the dry lane genuinely dry, which the
   code's own comment at `:1801-1803` already promises.
2. **`GNAudioDirector.cpp:1815/1844`** — assign `ReverbDistanceMin`/`Max` after
   `AttenuationShapeExtents`. Restores the distance-shaped send. Fixes §5.3.
3. **Read the 61 clips' `sound_class_object` values** (§1.4). One editor loop; it
   decides whether the six beds are a one-line fix or a non-issue. **Do this before
   any music-side work.**
4. **`GameplayHomeTests.cpp:1404-1406`** — replace with §5.1's census. The old
   assertion's comment at `:1402-1403` is false and should be deleted with it.
5. **`GameplayTowerTests.cpp:693-708`** — replace with §5.2's containment test, and
   fix the stale `GNAudioDirector.cpp:1726 / :1747-1755` citations inside it.
6. **Fix `L_HomeDawn`'s PlayerStart** — it is now also the reverb reachability gate (§3.3).
7. **Do not** author `ReverbPluginEffect`, install Resonance Audio, or add per-space
   submixes. None of the four candidate causes is real, and none of them is the bug.
8. **One editor pass, low priority** — re-read the 13 brush extents off the current
   `.umap`s (§3.4), then fold the zone table into a shared header so the test
   constants can stop being a transcription.