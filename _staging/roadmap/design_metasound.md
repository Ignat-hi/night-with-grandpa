# MetaSound wiring — implementation design

**Lane:** design (read-only). **Date:** 2026-12-07. **HEAD:** `b0cb55e`, working tree as left by
the E1 cloth lane. **Wrote only this file.** No asset, source, config, level or commit touched.
No editor, no build, no test run.

> ## Verdict in one paragraph
>
> The four `MS_GN_*` assets cannot be *usefully* wired today, and the reason is not C++ — it is
> the graphs. Each asset on disk is a one-input passthrough: `On Play → Wave Player(one wave)`,
> **0 graph inputs**, **0 chooser nodes**. Wiring them as authored would add a MetaSound graph
> instantiation per footstep for **zero audible change**. The C++ seam is small (one helper, three
> call sites) and can be written and tested now; the graphs must be re-authored in an **editor**
> lane first. That authoring is **scriptable**, not hand work: the MetaSound builder exposes
> `AddGraphInputNode` / `ConnectGraphInputToNode` / `GetGraphInputNames` as `BlueprintCallable`
> (`Engine/Plugins/Runtime/Metasound/Source/MetasoundEngine/Public/MetasoundBuilderBase.h:137`,
> `:235`, `:337`), the same API `author_audio_zones.py` already drives through
> `UMetaSoundBuilderSubsystem` (`MetasoundBuilderSubsystem.h:167`, `:184-193`, both measured
> 2026-12-07 on UE 5.9 — the `:178-199` range quoted in older notes is 5.8-era). **W11** (the
> art/level wave before release, `docs/ROADMAP.md:274`) must author the graphs; **W12**
> (release, `:275`) must add the cook directory and gate the packaged build. Neither has happened, so **Beta 1 ships them orphaned** unless W11 takes this.

> ## Premise correction — "11 contract parameters" is wrong, and it is stale in four files
>
> The brief and four documents say **11 contract parameters**. The plan they cite,
> `Research/audio_execution_plan.md:63-68`, defines **8 slots / 7 distinct names**. Re-derived
> independently by the 2026-10-06 lane (`Research/metasound_orphan_redecision_2026-10-06.md`
> §1.2) and re-read this session from the plan itself. The direction of the claim ("zero bound")
> survives; the number does not. Stale sites: `Source/GrandpaNight/GNAudioDirector.h:38`,
> `AGENTS.md:716`, `README.md:1674` («ноль из 11»), `docs/topic/audio-and-music.md:457`.

---

## 1. What exists, measured

### 1.1 Per asset, at HEAD (measured this session)

| Asset | Size (2026-12-07) | mtime | Wave bound | Graph inputs present | Chooser/random nodes present |
|---|---:|---|---|---:|---:|
| `MS_GN_Footstep.uasset` | **54 085 B** | 2026-12-06 19:58:08 | `/Game/Audio/SFX/Footstep_WetConcrete_01` | **0** | **0** |
| `MS_GN_Whisper.uasset` | **54 065 B** | 2026-12-06 19:58:08 | `/Game/Audio/SFX/Stinger_Whisper` | **0** | **0** |
| `MS_GN_Stinger.uasset` | **54 069 B** | 2026-12-06 19:58:08 | `/Game/Audio/SFX/Stinger_Jumpscare` | **0** | **0** |
| `MS_GN_Ambience.uasset` | **48 394 B** | 2026-12-06 19:58:08 | `/Game/Audio/SFX/Rain_Bed_Heavy` | **0** | **0** |

Byte-scan, each asset, this session (`grep -a -o`, count per needle):
`Wave Player = 1`, `On Play = 1`, `MetaSoundSource = 2`; and **zero** for every one of
`Trigger Select`, `RandomInt32`, `Random Get`, `Array Random`, `Crossfade`, `InSurface`,
`InThreatState`, `InIntensity`, `InVariant`, `InStormIntensity`, `InThreatTension`,
`InAggression`.

> **Instrument limit, stated because the counts above are load-bearing.** A UE package's NAME
> TABLE is de-duplicated: `Wave Player = 1` means the class name exists once, **not** that one
> node instance exists. It cannot count instances. The load-bearing direction is **absence** —
> no chooser-node name and no parameter name is present at all, and a graph cannot hold a node or
> an input whose names are not in its package. The 2026-10-06 lane proved the scanner on a
> positive control in the same corpus (the same four files fired for `MetaSoundSource`,
> `Wave Player`, `On Play`; `StaticMeshActor` fired on exactly the four maps —
> `metasound_orphan_redecision_2026-10-06.md` §0.2), and the same instrument's negative control
> (`ZQXJNeverAStringInAnyAsset999` → 0) is recorded at `GNAudioFootstepTests.cpp:34`. This
> session re-ran the same needles and got the same presence/absence pattern.
>
> Per-instance counts need the editor: `UMetaSoundSource::GetDocumentConstAccessPtr()`
> (`MetasoundSource.h:363`) and the builder's `GetGraphInputNames` (`MetasoundBuilderBase.h:337`).
> **`UNVERIFIED` per-instance; absence is measured.**

Sizes moved since the 10-06 audit (54 096 / 54 075 / 54 079 / 48 363 → −11 / −10 / −10 / +31 B),
consistent with the UE 5.9 re-save in `ce1fa9e`; the graph-content needles are unchanged, so the
10-06 graph findings still hold at HEAD.

### 1.2 Exact source that created them

- **`_staging/build/author_audio_zones.py`** — stage 3, `METASOUNDS` list at **`:1580-1650`**,
  built through `BuildToAsset` (the script names the API at `:373-388`; stage list at `:15`).
- **Receipt:** `_staging/build/author_audio_zones_ledger.json` → `"metasounds"` array at `:458+`,
  one record per family, each with `"graph": "built-and-saved:/Game/Audio/MetaSound/<name>"`,
  `"waves_bound"`, `"nodes"`, `"nodes_confirmed": true`, `"reused": false`. Ledger record for
  `MS_GN_Footstep`: `waves_bound: 1`, `waves_available: 6`, nodes = `On Play`, `Wave Player`.
- **Commit:** `4d5cb5e` *"Wave 19: audio authoring runs CLEAN, 0 failures"* (2026-09-29);
  re-saved in `ce1fa9e` (5.9 migration).
- **Not** `_staging/build/setup_metasound.py` — its own header says
  `DOES NOT: create MetaSoundSource assets BY GRAPH` (`:15-20`), and it imported SoundWaves only.
- **Not** `_staging/build/METASOUND_BUILD.md` — a node-by-node recipe that was **never
  implemented**. Its §4.1 graph (`Crossfade`, `Trigger Route`, `Random Get`, `RandomFloat`,
  per-surface trims) has **0 name-table hits** in the shipped asset.

> ### ⛔ Discrepancy that must not be inherited: the script text is ahead of the asset
>
> `author_audio_zones.py:1591-1597` describes `MS_GN_Footstep` as *"Six Footstep_WetConcrete
> waves, one Wave Player each, a RandomInt32 picking an index 0..5 and a Trigger Select (6)
> routing that index…"*. **That graph is not on disk.** The asset's name table has 0
> `RandomInt32`, 0 `Trigger Select`, and the build receipt records `waves_bound: 1`. So the
> six-wave rewrite described in the script's `note=` was either never re-run or failed and left
> the old asset; **which one is `UNVERIFIED`**. The check that settles it: re-run the
> `METASOUNDS` stage and re-scan the bytes (or read the node count in-editor). Until then the
> **asset bytes decide the wiring plan**, not the script text — and they say one wave.

---

## 2. The contract parameters — 8 slots, 7 names

`Research/audio_execution_plan.md:63-68` (the table header is `:61`: *"The parameter contract is
fixed now…"*):

| # | Owner asset (plan name) | Parameter | Type | Range | Meaning in the plan | On disk today |
|---|---|---|---|---|---|---:|
| 1 | `MS_Footstep` | `InSurface` | Int32 | 0–4 (0=Gravel, 1=Puddle, 2=Grass, 3=Wood, 4=Metal) | surface select | **absent** |
| 2 | `MS_Footstep` | `InThreatState` | Int32 | 0–4 (mirrors `EGNThreatState`) | state-pitch/gain table | **absent** |
| 3 | `MS_Footstep` | `InIntensity` | Float | 0–1 | gait / effort | **absent** |
| 4 | `MS_Whisper` | `InThreatState` | Int32 | 0–4 | gate to Stalk | **absent** |
| 5 | `MS_Whisper` | `InAggression` | Float | — | pitch/density | **absent** |
| 6 | `MS_Stinger` | `InVariant` | Int32 | optional override | variant select | **absent** |
| 7 | `MS_Ambience` | `InStormIntensity` | Float | 0–1 | rain/wind gain | **absent** |
| 8 | `MS_Ambience` | `InThreatTension` | Float | 0–1 | drone gain | **absent** |

**8 slots, 7 distinct names** (`InThreatState` appears on two rows). Every slot is unbound.

### 2.1 The `InSurface` ordinal conflict — C++ wins

Three competing revisions exist:

| Source | `InSurface` range | Status |
|---|---|---|
| `audio_execution_plan.md:65` | 0–4, five surfaces | **stale** — three of its surfaces have no audio |
| `METASOUND_BUILD.md` §4.1 | 0–2, matches the shipped enum | correct, but never built |
| `GNAudioDirector.h:241-249` (`EGNSurface`) | `WetConcrete=0, Gravel=1, MetalGrate=2` | **the authority** |

`METASOUND_BUILD.md:304-311` already recorded this: *"The C++ is the authority… The plan's §2.2
row is stale and should be amended, not the enum."* The design follows the C++. **The graph must
still refuse ordinals 3–4 with a mandatory log line**, for the same reason
`PlaySurfaceStep`'s puddle block refuses to invent a `StandingWater` enumerator
(`GNAudioDirector.cpp:1134-1150`): a future enumerator with no waves behind it must be audible as
a defect, not silent.

---

## 3. The wiring plan

### 3.0 Shared C++ seam (no editor required; safe to build before the graphs exist, pointless to *ship* before them)

New private members on `UGNAudioDirector`:

```cpp
// LoadObject<USoundBase> on "/Game/Audio/MetaSound/<name>.<name>", cached; logs once on miss.
USoundBase* ResolveMetaSoundAsset(FName Family);

// Mirrors StartClipOnVoice's tail for a MetaSound source: no USoundWaveProcedural, no QueueAudio.
bool StartMetaSoundOnVoice(FGNDirectorVoice& Voice, USoundBase* Asset, float VolumeDb,
    bool bDry2D, const FVector& WorldLocation, float FalloffCm, EGNVoiceRole Role,
    TFunctionRef<void(UAudioComponent&)> SetParams);
```

**Why `USoundBase` and not `UMetaSoundSource`:** the director never needs to name the concrete
class. `LoadObject<USoundBase>`, `UAudioComponent::SetSound` (`AudioComponent.h:489`),
`SetIntParameter` / `SetFloatParameter` (`AudioComponent.h:541`, `:548`, both `BlueprintCallable`,
forwarding to `ISoundParameterControllerInterface` — `Engine/Public/Audio/SoundParameterControllerInterface.h:38-45`)
are all Engine/Core. **No `MetasoundEngine` link is required** — which matters because
`GrandpaNight.Build.cs` does not name the plugin today and `GNModuleBoundaryTests` bars
Editor/Developer modules only; `MetasoundEngine` is `"Type": "Runtime"`
(`Metasound.uplugin:40`) and Shipping-safe if ever needed.
The plugin itself is `"EnabledByDefault": true` (`Engine/Plugins/Runtime/Metasound/Metasound.uplugin:13`),
so the asset class resolves without a `.uproject` entry.

**Helper semantics, copied from `StartClipOnVoice`'s measured tail** (`GNAudioDirector.cpp:2307-2371`):
`SetSound(Asset)`; `bAllowSpatialization = !bDry2D` (`:2172`); `bReverb = !bDry2D` (`:2307`);
`ApplySpatialAttenuation(Component, bDry2D ? 0.0f : FalloffCm)` (`:2319`); `ApplyEarModeTo` (`:2325`);
`VolumeDb += EarModeGainAdjustmentDb(Role) + PlayerRoleTrimDb(Role)` (`:2333`, `:2337`);
`SetPitchMultiplier` (`:2339`); then **`SetParams(Component)` before `Play`**, then
`SetVolumeMultiplier(DbToLinear(VolumeDb)); Component.Play(0.0f);` (`:2360-2361`); then record
`Voice.ClipId / Role / TargetGainDb / bLooped=false / StartTimeSeconds`.

**Ordering matters:** parameters are set **before** `Play()`. `UAudioComponent` stores them as
instance parameters and `PlayInternal` applies them at play start — the same Blueprint flow. A
parameter set after `Play` also works through the transmitter, but the pre-Play form removes the
one-frame race.

**`Voice.Wave` stays null for a MetaSound voice.** This is safe by construction:
- `PumpVoiceLoop` returns on `!Voice.bLooped || Voice.ClipId.IsNone() || !Voice.Wave`
  (`GNAudioDirector.cpp:891`) — a null wave is never refilled.
- `ReleaseVoice` / `DestroyVoice` touch only `Voice.Component` (`:2013-2049`).
- `AcquireOneShotVoice` reuses a slot on `!Voice.Component->IsPlaying()` (`:1988`) — a MetaSound
  one-shot frees its own slot when the graph ends.
- The next loose-WAV play on the same slot re-creates `Voice.Wave` in `StartClipOnVoice`
  (`:2074-2127`) and re-points the component (`:2171`).

**Fallback, uniform for every family:** if `ResolveMetaSoundAsset` returns null, the caller takes
the existing loose-WAV branch unchanged and logs **one** line per family, e.g.
`[GNLog] metasound MISSING family=Footstep path=/Game/Audio/MetaSound/MS_GN_Footstep — falling back to Audio/Generated`. A missing asset must never silence a sound.

### 3.1 `MS_GN_Footstep` — wire after authoring; 3 inputs

**Trigger sites (exact, at HEAD):**

| # | Site | Line | Quoted text |
|---|---|---|---|
| 1 | `UGNAudioDirector::PlaySurfaceStep` — the shipping path | `GNAudioDirector.cpp:1089` | `bool UGNAudioDirector::PlaySurfaceStep(const FGNStepContext& Context)` |
| 2 | …its play tail | `:1211-1213` | `return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,` / `/*bLooped*/ false, /*bDry2D*/ false, /*FadeSeconds*/ 0.0f,` / `StepLocation, FootstepFalloffCm, EGNVoiceRole::Footstep);` |
| 3 | `UGNAudioDirector::PlayFootstep` (console/test path) | `:1015`, tail `:1080-1082` | same signature |
| 4 | the shipping caller of (1) | `EmitPlayerFootsteps` `:1310` → `:1409` | `if (!PlaySurfaceStep(Context))` |

**Branch point:** after the variant/rate gates, immediately before the existing `StartClipOnVoice`
call — in `PlaySurfaceStep` that is after the `AcquireOneShotVoice` guard closes (`:1200-1204`),
in `PlayFootstep` after `:1072-1076`. The surface used must be the **post-puddle** `Surface` (`:1115`, reassigned `:1153`), not
`Context.Surface`, or a puddle splash would draw from the wrong wave set.

**Parameter values:**

| Parameter | Value | Source |
|---|---|---|
| `InSurface` | `(int32)Surface` — 0..2 only | `EGNSurface`, `GNAudioDirector.h:241-249` |
| `InThreatState` | `(int32)ThreatState` | member; the mirror is compile-pinned to `EGNThreatState` by `static_assert`s at `GNAudioDirector.h:216-220` |
| `InIntensity` | crouch `0.0` · walk `0.5` · sprint `1.0` | the only gait axis the character exposes: `Context.bCrouched` / `Context.bSprinting` (`GNAudioDirector.cpp:1396-1397`) |

**Gain and pitch stay on the component** (`FootstepGainDb` + `SurfaceGainOffsetDb` + jitters,
`:1116-1117`, `:1182-1184`). The graph owns **wave selection only**. This keeps the measured
per-surface trim (`SurfaceGainOffsetDb`, `:991`) the single gain authority and keeps the existing
`FootstepPitchJitter` behaviour, already tested.

**Must be authored first (editor):** inputs `InSurface`/`InThreatState`/`InIntensity`; an
18-wave chooser (6 per surface); per-surface trim inside the graph is optional if gain stays on
the component. The plan's *"Random Get with no-repeat window ≥3"* (`audio_execution_plan.md:65`)
is **arithmetically impossible in the current graph** (one wave) and is also **not required**:
`METASOUND_BUILD.md:346-352` argues 6 variants + ±8 % pitch jitter already makes an immediate
repeat inaudible. Do not add a no-repeat window as an acceptance criterion.

### 3.2 `MS_GN_Stinger` — the cheapest real improvement; 0 inputs

**Trigger sites:**

| # | Site | Line | Quoted text |
|---|---|---|---|
| 1 | `UGNAudioDirector::SetThreatState` | `GNAudioDirector.cpp:689` | `void UGNAudioDirector::SetThreatState(EGNThreatAudioState NewState)` |
| 2 | stinger dispatch | `:719-722` | `if (!Mix.StingerId.IsNone())` / `{` / `PlayOneShot(Mix.StingerId, Mix.StingerGainDb, 1.0f);` / `}` |
| 3 | `UGNAudioDirector::PlayOneShot` | `:1524`, play tail `:1563-1565` | `return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,` / `/*bLooped*/ false, /*bDry2D*/ true, …` |
| 4 | ids assigned in `BuildStateMix` | `:647` `Stinger_Approach`, `:658` `Stinger_Whisper`, `:671` `Stinger_Jumpscare` | `OutMix.StingerId = FName(TEXT("Stinger_Approach"));` etc. |

`Stinger_Death` is registered (`:323`) and reachable from the GameMode death path
(`GrandpaNightGameMode.cpp:3480` mentions it), **not** from `BuildStateMix`.

**Design: one MetaSound per stinger**, exactly the authoring script's own deferred item
(`author_audio_zones.py:1628-1633`): *"four more BuildToAsset calls of the shape this stage
already makes. Cheapest real audio improvement available in this project."* Assets:
`MS_GN_Stinger_Approach`, `_Whisper`, `_Jumpscare`, `_Death`. The existing `MS_GN_Stinger`
**becomes `_Jumpscare`** (it already binds `Stinger_Jumpscare`); do not keep a duplicated
competing asset (the 10-01 chooser note already warned about that failure mode,
`metasound_chooser_2026-10-01.md:490`).

**Branch point:** inside `PlayOneShot` after the registry/lane refusals (`:1541-1555`), via a
static `ClipId → Family` table; a miss falls through to `:1563`. This is the single funnel for
every stinger and already owns the refusal logging.

**Parameter values:** none. `InVariant` is superseded by one-asset-per-stinger. Gain is
`Mix.StingerGainDb`, applied by the helper; `bDry2D = true` matches the contract's *"dry stereo;
played 2D at the player"* (`audio_execution_plan.md:67`).

> ⚠ **The "per-stinger reverb send" half of the deferred item cannot be delivered by the graph
> alone.** `Component.bReverb = !bDry2D` (`GNAudioDirector.cpp:2307`) means a dry stinger sends
> nothing to master reverb, and the file's own comment says giving it a send *"needs the 2D
> default raised in Config/** or a USoundClass assigned, and NEITHER IS THIS FILE'S TO CHANGE"*
> (`:2299-2302`). Scope the MetaSound lane to **level + per-asset identity**; the send is a
> separate Config/routing decision.

### 3.3 `MS_GN_Ambience` — defer; it is a replacement, not an addition

**Trigger sites:** `SetThreatState` `:710-714` → `SetChannelClip` (`:743`) → the bed start at
`:813-816`:

```cpp
if (!StartClipOnVoice(Channel.Incoming, ClipId, GainDb, 1.0f,
    /*bLooped*/ true, /*bDry2D*/ true, CrossfadeSeconds,
    /*WorldLocation*/ FVector::ZeroVector, /*FalloffCm*/ 0.0f,
    /*Role*/ EGNVoiceRole::Bed))
```

**Why defer:** `MS_GN_Ambience` is a **single-wave passthrough**. Wiring it replaces the working,
measured 3-channel crossfade (`BuildStateMix`, `:592-687`) with one looping wave. Its two
contract inputs (`InStormIntensity`, `InThreatTension`) have no consumer in the director — the
bed choice is a `switch` over **threat state**, not storm/level (`:625-686`), and `Wander` and
`Retreat` both play `Park_Ambience` (`:631`, `:679`), so the factory and the house already get
the park's rain (the 10-06 lane's unmet item §3.2.2). Fixing *that* is an ambience-logic change,
and it must not share a wave with anything else touching the bed path.

**If taken:** two parameters, values needing an owner ruling —
`InStormIntensity` per level (park high, factory low, tower medium, home low) and
`InThreatTension` following the measured state arc (Wander low → Attack 1.0 → Retreat low).
Fallback null-check identical to §3.0.
**Hazard:** a MetaSound bed must leave `Voice.Wave == nullptr` and `bLooped` irrelevant; the
`!Voice.Wave` guard at `:891` is the only thing between the pump and a null deref. Keep the guard.

### 3.4 `MS_GN_Whisper` — blocked for its stated purpose; repurpose it

The deferred item (`author_audio_zones.py:1615-1616`) is *"route the 4 voice lines through the
meta sound instead of a raw SoundWave, so a whisper inherits the meta sound's attenuation and
reverb send."* **Blocked by the voice architecture:**

- The 44 voice lines are loose PCM in `Audio/Voice`, played by
  `UGNVoiceSubsystem::PlayVoiceLine` (`GNVoiceSubsystem.cpp:541`); they are **not imported** —
  `Content/Audio` holds 61 assets (49 SFX + 12 music), zero voice.
- The voice carrier is `USoundWaveProcedural` and the path is **mono-only** (`AGENTS.md` §6.1:
  `voice refuse … channels=2, the streaming path is mono-only`).
- A MetaSound graph consumes `WaveAsset` inputs, not loose files. Routing voice through it means
  importing the 44 lines as `USoundWave` assets and re-plumbing the voice subsystem — a different
  lane with its own licence and format contracts (`docs/topic/audio-and-music.md` §6).

**Recommendation:** `MS_GN_Whisper` already binds `Stinger_Whisper`, which is the **Charge-state
stinger** (`BuildStateMix:658`). Fold it into §3.2 as `MS_GN_Stinger_Whisper` and keep the
voice-routing item deferred. Zero new authoring, and it becomes a real playback path.

### 3.5 Footstep surface × state coverage (§P2)

`docs/ROADMAP.md:253`: *"footstep matrix 18 of 75 (5 surfaces × 5 states)"*.

| Axis | Values | With audio | Without audio |
|---|---|---|---|
| Surface | WetConcrete, Gravel, MetalGrate | **3** (6 variants each = **18** files, measured by `ls Content/Audio/SFX/`) | WetAsphalt, WoodPlank, StandingWater (3 — `Audio/Generated/MANIFEST.md` §7) |
| State | Wander, Stalk, Charge, Attack, Retreat (`EGNThreatAudioState`, `GNAudioDirector.h:206-212`) | **5** (as a graph parameter) | 0 |
| **Cells** | 5 × 5 = **25** | **15** (3 surfaces × 5 states) have a wave set; **0** have state-dependent audio today | **10** (3 missing surfaces × 5 states) |
| **Variants** | 5 × 5 × 3 = **75** | **18** | **57** |

The graph must treat `InSurface` 3–4 as **refuse-and-log**, never as a fallback to WetConcrete
inside the graph: the C++ never sends those ordinals today (`EGNSurface` has 3), and a silent
substitution inside the graph would make a future surface's absence invisible.

---

## 4. Tests

All tests live under `Source/GrandpaNight/Tests/`. The fixture pattern is proven:
`GNAudioFootstepTests.cpp:349-456` builds a standalone world, gets the director from the game
instance, drives it, and asserts **pre-existing observables** (`CollectComponentsInWorld`, the
`player_steps` counter). `/Game/` assets load in the editor test process — the existing suite
already does exactly this in `GNClothAssetTests.cpp:815`
(`LoadObject<UChaosClothAsset>(nullptr, TEXT("/Game/GN_Character/CA_GN_Cloak"));`) and at
`:144`, so test 1 is the same class of fixture. ⛔ The `GameplayFactoryTests.cpp:369/:372/:439`
`StaticLoadObject` citation in `metasound_orphan_redecision_2026-10-06.md:115` **does not
reproduce at HEAD** — those lines are noise-loudness arithmetic; the load precedent is the cloth
test, re-read this session.

### 4.1 Headless-able (runs under `-nullrhi`)

| # | Test | Assertion | Sabotage that must turn it red |
|---|---|---|---|
| 1 | `GrandpaNight.MetaSound.AssetsResolve` | `LoadObject<USoundBase>` each of the 4 paths non-null; `GetClass()->GetName() == TEXT("MetaSoundSource")` | move/rename one `.uasset` (or change one path character) → that case fails |
| 2 | `GrandpaNight.MetaSound.FootstepParameterMapping` | pure `MakeFootstepMetaSoundParams(Context, Surface, ThreatState)` returns crouch `(S,T,0.0)`, walk `(S,T,0.5)`, sprint `(S,T,1.0)`; puddle → WetConcrete | swap crouch/sprint intensity, or use `Context.Surface` instead of the post-puddle `Surface` → red |
| 3 | `GrandpaNight.MetaSound.FootstepFallsBackWhenAssetMissing` | force the cached asset to null via a test seam; drive `PlaySurfaceStep`; a component still appears and `GetPlayerFootstepCount()` moves, with exactly one `metasound MISSING` log | delete the fallback branch → zero components / null deref → red |
| 4 | `GrandpaNight.MetaSound.OneShotPoolReuse` | two MetaSound one-shots reuse one slot: component count unchanged across plays (the property `GNAudioFootstepTests.cpp:444-503` already pins for WAV one-shots) | allocate a component per play → count rises → red |
| 5 | `GrandpaNight.MetaSound.BedPumpSkipsNullWave` (only if §3.3 is taken) | a voice with `Wave=null, bLooped=true` survives `PumpVoiceLoop` with 0 bytes queued | remove the `!Voice.Wave` guard at `:891` → crash/red |

### 4.2 Editor-only (need the MetaSound document; cannot run headless)

| # | Test/check | Assertion | Sabotage | Status today |
|---|---|---|---|---|
| 6 | `GrandpaNight.MetaSound.GraphContract.FootstepHasThreeInputs` | `GetGraphInputNames` == {`InSurface`,`InThreatState`,`InIntensity`} with declared types (`MetasoundBuilderBase.h:337`) | remove one input from the graph → red | **UNVERIFIED** — 0 inputs measured |
| 7 | `…FootstepChooserCovers18Waves` | 18 Wave Player nodes / 18 distinct wave refs (byte scan cannot count instances; the document can) | build 17 → red | **UNVERIFIED** — 1 wave bound |
| 8 | `…StingerFamilyIsFourAssets` | one asset per stinger, each with exactly 1 wave | omit `_Death` → red | **UNVERIFIED** |
| 9 | `…AmbienceBlendInputs` (only if §3.3 is taken) | 2 float inputs present | remove one → red | **UNVERIFIED** |

**Named check for every `UNVERIFIED` above:** run the W11 authoring script, then in the same
editor session print `GetGraphInputNames` (`MetasoundBuilderBase.h:337`) and the node count via
`GetDocumentConstAccessPtr()` (`MetasoundSource.h:363`), and save the output into the W11 receipt.
A byte scan is not sufficient for instance counts.

---

## 5. Risk, ordering, W11/W12

### 5.1 Can this ship without editor authoring?

**No.** Three separate reasons, each measured:

1. **The graphs cannot carry the contract.** 0 inputs, 0 chooser nodes on disk (§1.1). Adding
   graph inputs requires the MetaSound builder, which is an editor subsystem
   (`MetasoundBuilderSubsystem.h:167`, `CreateSourceBuilder` `:184-193`) — scriptable, but it
   must run inside an editor process.
2. **Packaged builds cannot even load them.** `Config/DefaultGame.ini:190` (was `:144-146` when this design was written) says
   *"/Game/Audio/MetaSound (four orphans with zero C++ references)"* is **NOT** in
   `DirectoriesToAlwaysCook`; the cook list (`:150-153`) has Music, Cutscenes, GN_Character,
   PhysicalMaterials only. A C++ string path is **not** a cook reference. W12 must add
   `+DirectoriesToAlwaysCook=(Path="/Game/Audio/MetaSound")` (a Config write; not this lane's).
✅ **DELIVERED 2026-12-10 (W12):** the line is `Config/DefaultGame.ini:209`, both seam branches
were proven in packaged Development archives, and `_ship\W21` carries the 8 graphs + 46
graph-bound SFX entries — `_staging/roadmap/w12/w12_release_receipt.md`.
3. **The module does not link MetaSound** (`GrandpaNight.Build.cs` — no `Metasound*` entry), so
   no C++ code can name `UMetaSoundSource` today. The design avoids needing it (§3.0), but that
   is a deliberate choice, not evidence the plugin is wired.

### 5.2 What W11 and W12 must do

| Wave | Action | Gate |
|---|---|---|
| **W11** (art/levels, `docs/ROADMAP.md:274`) | One **editor Python** lane extends `author_audio_zones.py`-style authoring: `AddGraphInputNode` + `ConnectGraphInputToNode`, one family at a time. Order: **stinger (4 assets) → footstep (18 waves + 3 inputs) → ambience (only if its logic is being replaced) → whisper folds into stinger.** | Re-open each asset and print `GetGraphInputNames` + node count; then a PIE night with the director wired, `player_steps` moving and one stinger per state observed in the log |
| **W12** (release, `docs/ROADMAP.md:275`) | Add the cook directory; cook; prove **both** branches in the packaged build: `metasound load ok family=…` lines, and the fallback still audible when one asset is hidden | packaged log + a frame from a packaged run; archive byte-compare as usual |

The **C++ seam and tests 2–4 can land before W11** — they do not depend on the graphs and cannot
regress the loose-WAV path (the asset-null branch is the default until an asset exists). **Do not
ship the wiring "on" against a one-wave graph**: it changes nothing audible and adds a graph
instantiation per footstep.

### 5.3 Risks

| Risk | Evidence | Mitigation |
|---|---|---|
| MetaSound first-play graph instantiation cost per footstep | `UNVERIFIED` on this project — no PIE measurement exists | One asset with 18 waves shares the operator cache across all footsteps; measure `player_steps` + frame time in the W11 PIE night before accepting |
| Cook pulls `/Game/Audio/SFX` into the pak for the first time | `DefaultGame.ini:146` says SFX is deliberately not cooked; a MetaSound hard-references its waves, so the cook will include them | Expected and bounded — measured sizes: `Footstep_WetConcrete_01` 10 303 B, `Stinger_Jumpscare` 53 808 B, `Rain_Bed_Heavy` 603 673 B; the six beds dominate. Confirm the pak delta in W12, do not treat it as a regression |
| Ambience rewrite destabilises a green subsystem | The bed path is 300 lines of crossfade + a tested `BuildStateMix` | Defer §3.3 to its own wave; never in the same wave as the stinger/footstep work |
| A MetaSound voice leaves `Voice.Wave` null | `PumpVoiceLoop` guards on `!Voice.Wave` (`:891`); `ReleaseVoice`/`DestroyVoice` never touch `Wave` except to null it | Keep the guard; test 5 pins it |
| Per-stinger reverb send is not a graph feature | `GNAudioDirector.cpp:2299-2302` — a send needs Config or a SoundClass | Scope the MetaSound lane to level/identity; treat the send as a separate Config decision |
| Voice-routing item cannot be met | Voice lines are loose, mono-only, never imported | Repurpose `MS_GN_Whisper` as the Charge stinger; keep the item deferred |

### 5.4 Explicit non-goals

- **Do not delete the four assets.** The 2026-10-06 redecision reversed DELETE → KEEP; they are
  the only physical carrier of the plan (`metasound_orphan_redecision_2026-10-06.md` §3.4, §8).
- **Do not wire the one-wave passthroughs** just to remove the word "orphan". A wiring that
  changes no sound is worse than an orphan: it makes the next audit measure the wrong thing.
- **Do not invent `InSurface` 3–4 content.** No waves exist.

---

## 6. Documentation corrections this design owes (not applied — not this lane's files)

| File:line | Now | Should read | Source |
|---|---|---|---|
| `Source/GrandpaNight/GNAudioDirector.h:38` | `// ZERO of the 11 contract parameters bound, 1 of 6 footstep waves bound, ZERO C++` | `8 slots / 7 distinct names` (the redecision's §4.2 replacement block already contains the full wording) | `metasound_orphan_redecision_2026-10-06.md` §1.2, §4.2 |
| `AGENTS.md:716` | «ZERO of the 11 contract parameters» | 8 slots / 7 names | same |
| `README.md:1674` | «ноль из 11 параметров контракта» | 8 слотов / 7 имён | same |
| `docs/topic/audio-and-music.md:457` | «ZERO of the 11 contract parameters bound» | 8 slots / 7 names | same |
| `Source/GrandpaNight/GNAudioDirector.h:22` | `holds 74 .uasset` | `holds 78 .uasset` (49 SFX + 12 Music + 9 Reverb + 4 Attenuation + 4 MetaSound) | `metasound_orphan_redecision_2026-10-06.md` §4.3 |

---

## 7. Wiring summary (one table)

| Asset | Wire? | Trigger (file:line, quoted) | Parameters sent | Authored first (editor) | Fallback |
|---|---|---|---|---|---|
| `MS_GN_Footstep` | **Yes — after authoring** | `GNAudioDirector.cpp:1211` `return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,` (and `:1080`) — driven from `EmitPlayerFootsteps:1409` `if (!PlaySurfaceStep(Context))` | `InSurface=(int32)Surface` (0–2), `InThreatState=(int32)ThreatState`, `InIntensity`=0.0/0.5/1.0 | 3 inputs + 18-wave chooser; builder API is BlueprintCallable (`MetasoundBuilderBase.h:137`, `:235`, `:337`) | loose `Audio/Generated/Footstep_*` via existing `StartClipOnVoice` |
| `MS_GN_Stinger` (+ `_Approach`, `_Whisper`, `_Death`) | **Yes — cheapest** | `GNAudioDirector.cpp:719-721` `if (!Mix.StingerId.IsNone()) { PlayOneShot(Mix.StingerId, Mix.StingerGainDb, 1.0f); }`; branch in `PlayOneShot:1524` | none (`InVariant` superseded) | 3 extra assets, same `On Play → Wave Player` shape as today | `PlayOneShot` loose path `:1563` |
| `MS_GN_Ambience` | **Defer** | `GNAudioDirector.cpp:813` `if (!StartClipOnVoice(Channel.Incoming, ClipId, GainDb, 1.0f,` via `SetChannelClip:743` ← `SetThreatState:710-714` | `InStormIntensity`, `InThreatTension` (values need an owner ruling) | 2 inputs + bed blend — a **replacement** of `BuildStateMix`'s switch, not an addition | current 3-channel crossfade |
| `MS_GN_Whisper` | **Repurpose → `MS_GN_Stinger_Whisper`** | same as stinger (`:658` `OutMix.StingerId = FName(TEXT("Stinger_Whisper"));`) | none | none — it already binds `Stinger_Whisper` | `PlayOneShot` loose path |
| | | Voice-line routing | **blocked**: loose mono-only PCM, never imported (`GNVoiceSubsystem.cpp:541`) | — | — |

**Receipt path (this document):** `E:\GNight\_staging\roadmap\design_metasound.md`
