# Reverb zones, rain/wind loops — the outcome #12 gap list

**Date:** 2026-10-04 · **Lane:** read-only analysis · **Author:** audio/reverb analysis lane

Every citation below was produced by a command run in this session. Instruments are named and,
where a zero is reported, a positive control is reported **first** in the same block.
Anything I could not check from disk is marked `UNVERIFIED` rather than guessed.

---

## 0. Instrument note (read this before trusting any zero here)

Three instruments, and one trap that invalidates the obvious one.

**The obvious instrument is wrong.** Searching a `.umap` for the string `ReverbVolume` returns
**0 hits in all four levels** — and that zero is meaningless. The UE 5.8 class that carries
reverb-zone settings is **`AudioVolume`**. `AReverbVolume` is not the class name on this build.
The same scan finds `AudioVolume` and `Default__AudioVolume` in all four files. A lane that
grepped for `ReverbVolume`, got a clean zero, and reported "no reverb zones exist" would have been
**exactly right about the string and completely wrong about the world**.

**Instruments used, with controls:**

| # | Instrument | Control that proves it |
|---|---|---|
| I1 | ASCII run scan over `.uasset`/`.umap` bytes | finds `L_HomeDawn` **70+** times in `L_HomeDawn.umap` |
| I2 | Export-blob census: regex `None;<objpath>,<classpath>,<b64>`; actor names are base64 in the blob | decodes `PlayerStart_0` in all 4 maps, `Home_Room` in Home, `SM_Gazebo` in Park, `Tower_Deck`/`Tower_Tank` in Tower |
| I3 | Positional pairing in `_staging/build/author_audio_zones_ledger.json` | 13 zone names and 13 `apply_reverb` blobs — counts match exactly, grouped by level in both lists |

**`rg` is not installed** (`Get-Command rg` → null, confirmed this session). Line counts use
`[System.IO.File]::ReadAllLines(...)`. `Measure-Object -Line` was not used anywhere.

---

## 1. Reverb zones — what exists

### 1.1 The assets: 9 `UReverbEffect`, all built-in algorithmic reverb

`Content\Audio\Reverb\` holds exactly **9** files (directory listing, this session):

```
RE_GN_Factory_Bay  RE_GN_Factory_Hall  RE_GN_Home_Bathroom  RE_GN_Home_Courtyard
RE_GN_Home_Room    RE_GN_Park_Gazebo   RE_GN_Park_Outdoor   RE_GN_Tower_Hall  RE_GN_Tower_Shaft
```

Each carries the **built-in** `UReverbEffect` property set (I1, name-table dump): `DecayTime`,
`DecayHFRatio`, `Diffusion`, `Density`, `Gain`, `LateGain`, `ReflectionsDelay`, `ReflectionsGain`,
`AirAbsorptionGainHF`, `bBypassEarlyReflections`. Authored RT60 values, from
`_staging/build/author_audio_zones_ledger.json`:

| Effect | RT60 | Effect | RT60 |
|---|---|---|---|
| `RE_GN_Tower_Shaft` | **3.20 s** | `RE_GN_Home_Bathroom` | 0.95 s |
| `RE_GN_Factory_Hall` | **2.60 s** | `RE_GN_Park_Gazebo` | 0.80 s |
| `RE_GN_Factory_Bay` | 1.90 s | `RE_GN_Home_Room` | 0.55 s |
| `RE_GN_Tower_Hall` | 1.60 s | `RE_GN_Home_Courtyard` | 0.35 s |
| | | `RE_GN_Park_Outdoor` | 0.30 s |

`GNAudioDirector.h:25` claims "9 `UReverbEffect` in `Reverb/` and 4 `USoundAttenuation` in
`Attenuation/`" — **independently confirmed** by my own directory census (9 and 4).

### 1.2 The zones: 13 `AudioVolume` actors ARE placed

This is the finding that overturns the prior note. **Placement is real.**

| Level | `AudioVolume` actors placed | Distinct `RE_GN_*` imported | Zone labels found (name table) |
|---|---|---|---|
| `L_FactoryNight` (445 803 B) | **2** | 2 — Factory_Bay, Factory_Hall | `FZ_Hall_Main`, `FZ_Duct_Bay` |
| `L_HomeDawn` (147 520 B) | **5** | 3 — Home_Bathroom, Home_Courtyard, Home_Room | `HZ_H0_Courtyard`, `HZ_H2_Corridor`, `HZ_H4_MainRoom`, `HZ_H5_Bedroom`, `HZ_H7_Bathroom` |
| `L_ParkNight` (666 675 B) | **3** | 2 — Park_Gazebo, Park_Outdoor | `PZ_Carousel`, `PZ_Gazebo`, `PZ_Open_Ground` |
| `L_TowerNight` (219 867 B) | **3** | 2 — Tower_Hall, Tower_Shaft | `TZ_DeckRing`, `TZ_PumpHall`, `TZ_Shaft` |
| **total** | **13** | 9 | 13 |

Proven by **three independent instruments**:

- **I2 (mine, this session)** — class histogram per level from the export blob:
  `L_FactoryNight` 226 records incl. `2 /Script/Engine.AudioVolume`; `L_HomeDawn` 49 records incl.
  `5`; `L_ParkNight` 313 incl. `3`; `L_TowerNight` 107 incl. `3`. The placed object names are
  `AudioVolume_0 … AudioVolume_4` (default UE naming). **I2's total record count for
  `L_HomeDawn` is 49, and the independent loaded census `_staging/home_actors.json:27` reports
  `"before_count": 49`.** Two unrelated methods — a byte-level blob parse and a loaded
  `EditorActorSubsystem` walk — return the same actor total on the same level, which is what makes
  the `AudioVolume` class histogram trustworthy rather than a regex artefact.
- **`_staging/home_actors.json:72-76` and `:175-179`** (loaded editor census, 01.10 14:34, read
  this session) — `before_count: 49`, `after_count: 50`, `AudioVolume_0..4` present in both, with
  `added_object_names: ["TargetPoint_7"]`.
- **`_staging/park_census.json`** — `"AudioVolume": 3`.

⛔ **Correction to `AGENTS.md` §4 / `L_HomeDawn spine` row.** That row says the corridor reverb
zone "was never missing — it is `HZ_H2_Corridor`". That conclusion is **correct**, but the
reasoning that produced it was a name-table scan. I proved placement three ways, so the claim
survives; the method in the note did not.

### 1.3 The full zone → effect binding (13 zones, 9 effects)

From `author_audio_zones_ledger.json` (I3):

| Zone | Reverb effect | `apply_reverb` | `volume` | `fade_time` |
|---|---|---|---|---|
| `PZ_Open_Ground` | `RE_GN_Park_Outdoor` | True | 0.18 | 1.5 |
| `PZ_Gazebo` | `RE_GN_Park_Gazebo` | True | 0.55 | 0.8 |
| `PZ_Carousel` | `RE_GN_Park_Gazebo` *(shares)* | True | 0.50 | 0.8 |
| `FZ_Hall_Main` | `RE_GN_Factory_Hall` | True | 0.72 | 1.2 |
| `FZ_Duct_Bay` | `RE_GN_Factory_Bay` | True | 0.80 | 0.9 |
| `TZ_PumpHall` | `RE_GN_Tower_Hall` | True | 0.65 | 1.0 |
| `TZ_Shaft` | `RE_GN_Tower_Shaft` | True | 0.85 | 1.5 |
| `TZ_DeckRing` | `RE_GN_Tower_Shaft` *(shares)* | True | 0.60 | 1.0 |
| `HZ_H4_MainRoom` | `RE_GN_Home_Room` | True | 0.45 | 0.6 |
| `HZ_H5_Bedroom` | `RE_GN_Home_Room` *(shares)* | True | 0.40 | 0.5 |
| `HZ_H2_Corridor` | `RE_GN_Home_Room` *(shares)* | True | 0.42 | 0.5 |
| `HZ_H7_Bathroom` | `RE_GN_Home_Bathroom` | True | 0.62 | 0.6 |
| `HZ_H0_Courtyard` | `RE_GN_Home_Courtyard` | True | 0.35 | 1.5 |

**Home's label mapping is loaded-data-proven**, not name-table-inferred —
`_staging/home_actors.json:123-127`: `AudioVolume_0 → HZ_H4_MainRoom`, `_1 → HZ_H5_Bedroom`,
`_2 → HZ_H2_Corridor`, `_3 → HZ_H7_Bathroom`, `_4 → HZ_H0_Courtyard`.

### 1.4 What is `UNVERIFIED`

- **Bounds.** I never read a brush extent. `volume`/`fade_time` in the ledger are the
  `FInteriorSettings` scalars, **not** spatial extents. Whether the 13 volumes actually enclose
  the spaces they are named for is `UNVERIFIED`. `GameplayFactoryTests.cpp:683` notes the
  constraint that makes this easy to get wrong: *"`AAudioVolume` has no `Attenuation` property in
  5.8"* — and bounds are a brush, so they are set by the builder, not by a typed property.
- **Factory/Park/Tower label→actor mapping** (which `AudioVolume_N` carries which label). Name
  table + ledger counts agree 13/13; the per-actor pairing for those three levels is name-table
  only. Home is the only level with a loaded census.

### 1.5 What does NOT exist

| Searched | Result | Control |
|---|---|---|
| `SoundConcurrency` | **0** in all 4 maps | `AudioVolume` found in all 4 |
| `SoundAttenuation` / `ATT_GN` | **0** in all 4 maps | ditto |
| `Resonance` / `Auralization` / `Ambisonics` | **0** in all 4 maps | ditto |
| `ReverbVolume`, `AcousticZone` | **0** — expected; wrong class names on 5.8 | ditto |
| Resonance Audio plugin | **not installed.** `Plugins\` = DLSS, DLSSMoviePipelineSupport, NIS, Streamline, StreamlineCore, StreamlineDeepDVC, StreamlineDLSSG, StreamlineNGXCommon, StreamlineReflex. `.uproject` plugin list has **no** Resonance entry. | — |

⛔ **So `DefaultEngine.ini:28` `SpatializationPlugin=Resonance Audio` and `:30`
`ReverbPlugin=Resonance Audio` both name a plugin that is not on this machine.** UE resolves
these by name and falls back silently when the class is absent. That the reverb you hear from
these zones is the **built-in** algorithmic reverb is independently confirmed by the asset
property set (§1.1) and by the ledger's `reverb_plugin_effect: None` on all 13 zones.

---

## 2. Reverb zones — the gap

### 2.1 What the GDD specifies

`GDD.md:155` (translated): *"Spatialization (current configuration — binaural, not 7.1.4):
`SpatializationPlugin=Resonance Audio` + `bSpatializeAllSources=True` + `ReverbPlugin=Resonance
Audio` … Volumetric rain as an 8-channel ambience bed with HRTF is a **project goal**
(`Research/audio_execution_plan.md`), not confirmed in content."*

`GDD.md:156`: *"**RT Audio DSP:** continuous rain through Convolution Reverb (impulses
"park under the downpour", "iron workshop") — `AudioMixerRealtime`+`FAudioEffects` chain.
`bEnableSubmixEffects=True` **in config ✅**; **the impulses and the chain themselves — not
confirmed**."*

### 2.2 Measured against that spec

| GDD requirement | Status | Evidence |
|---|---|---|
| `SpatializationPlugin=Resonance Audio` | set, **plugin absent** | `DefaultEngine.ini:28`; `Plugins\`, `.uproject` |
| `ReverbPlugin=Resonance Audio` | set, **plugin absent** | `DefaultEngine.ini:30`; same |
| `bSpatializeAllSources=True` | ⛔ **NOT IN THE FILE AT ALL** | only occurrence in the 898-line ini is inside a comment, `:603` |
| `bEnableSubmixEffects=True` ✅ | ⛔ **NOT IN THE FILE.** The GDD's "✅" is wrong. | only occurrence is a comment, `:602` |
| Convolution reverb + IRs ("park under the downpour", "iron workshop") | ⛔ **NOT DELIVERED** | `reverb_plugin_effect: None` ×13 in the ledger; assets are built-in `UReverbEffect` |
| 8-channel HRTF rain bed | ⛔ **NOT DELIVERED** — every bed is **mono** | §3.2 |
| Reverb zones placed | ✅ **13/13 placed and bound** | §1.2, §1.3 |

Two of the GDD's own "✅" marks are now false against the ini. That is a docs defect, not a
product defect, and it is the kind that survives because nobody re-reads the ini.

### 2.3 `L_FactoryNight` — the most reverberant space in the game

**It has zones, and they are the best-authored in the project.**

- **2 `AudioVolume` actors**, both `apply_reverb: True` — `FZ_Hall_Main` → `RE_GN_Factory_Hall`
  (RT60 **2.60 s**, volume 0.72) and `FZ_Duct_Bay` → `RE_GN_Factory_Bay` (RT60 **1.90 s**,
  volume 0.80).
- It is the **only level with a clean 1:1 zone-to-effect ratio** (2/2). Park, Tower and Home all
  have more zones than effects.
- `GameplayFactoryTests.cpp:413` independently records the same: *"There are two AudioVolume
  instances in the export band."*

**What the factory does not have**, stated plainly because the brief asked:

- ⛔ **No drying-room zone.** No zone label and no effect references drying racks, vats or a drum.
- ⛔ **No loft zone.** `FZ_Hall_Main` + `FZ_Duct_Bay` are the whole authored acoustic budget. The
  loft is where the geometry is thinnest, so this is the level's real audio gap.
- ⛔ **No convolution IR**, which is the specific thing `GDD.md:156` asked for under the name
  "железный цех" (iron workshop). The factory has algorithmic reverb with a 2.6 s tail instead —
  audibly different from a real hall, and not what was specced.
- The factory's own comment at `GameplayFactoryTests.cpp:416` concedes the consequence: *"the
  level's entire authored audio budget is two reverb…"*

### 2.4 The structural gap — why 13 authored zones buy almost nothing

This is the part that matters, and it is **not** visible from the asset list.

`GNAudioDirector.cpp:1647-1652`:

```cpp
// bIsUISound is the engine's own "no spatialisation, no world reverb, no
// occlusion" flag — the same two flags UGNVoiceSubsystem.cpp:327-328 sets
// for the 2D voice line. Needed explicitly because
// DefaultEngine.ini:471 bSpatializeAllSources=True would otherwise
// spatialize the beds and props like everything else.
Component.bIsUISound = bDry2D;
```

Every voice's reverb eligibility, from the `bDry2D` argument at each call site:

| Line | Voice | `bDry2D` | Reverb-eligible? |
|---|---|---|---|
| `:733` | **ambience beds — rain, wind, room tone, park ambience** | **true** | ⛔ no |
| `:1277` | music bed | **true** | ⛔ no |
| `:1349` | music one-shot (cutscene cues) | **true** | ⛔ no |
| `:1158` | stingers | **true** | ⛔ no |
| `:955` | props (`Metal_Creak`, `Door_Swing`, `Chain_Rattle`…) | false | ✅ yes |
| `:1086` | player's footsteps | false | ✅ yes |
| `:1136` | puddle splash | false | ✅ yes |
| `:1205` | Endo (Grandpa's metal steps) | false | ✅ yes |

⛔⛔ **Every sound the 13 reverb zones were designed to shape is flagged "no world reverb."** The
zones can only ever colour props, the player's own footsteps, puddle splashes and Grandpa's
footsteps. Rain in a reverberant hall, thunder rolling across a factory floor, the room tone in a
leather-drying room — none of it can be affected by a reverb zone, because it is `bIsUISound`.

⛔ **And the four voices that *are* eligible never load a `Content\` asset.** `ClipFilePath`
(`GNAudioDirector.cpp:1797-1840`) builds an absolute path under `Audio/Generated` or
`Audio/Music`, and the code says why at `:1803-1805`:

> *"The project ships audio as LOOSE files and cooks none of it — there is no pak and no `/Game/`
> mount for `Audio/Generated`, so a `/Game/` path would resolve to nothing at runtime."*

So `Content\Audio\SFX\*.uasset` is never the wave that plays. The 61 imported clips and the
loose PCM are two parallel trees, and only the loose one is on the playback path.

⛔ **A phantom citation is load-bearing for that flag.** The justification at `:1650` reads
*"because `DefaultEngine.ini:471 bSpatializeAllSources=True` would otherwise spatialize the
beds"*. I read all 898 lines: **line 471 is an HDR comment** (`; exactly this reason, choosing by
provenance at GameUserSettings.cpp:1174:`) **and `bSpatializeAllSources` appears nowhere as a
setting.** The code is right to set `bIsUISound` — the engine default is already `false` — but the
reason recorded for it cites a config line that does not exist. The next reader inherits the
fiction.

### 2.5 Test-integrity findings (read these before quoting any reverb claim as "tested")

1. ⛔ **`GameplayTowerTests.cpp:645-708` asserts nothing.** The body is
   `SkipWithReason(*this, TEXT("ATT_GN_Tower_Close … has NO CONSUMER …")); return true;`. Its
   claim at `:699-700` — *"The REVERB half is NOT orphaned — `RE_GN_Tower_Shaft` and
   `RE_GN_Tower_Hall` are placed on `AudioVolume_0/1/2`"* — is a **comment**, and `:701` admits the
   method: *"which this test verified from the `L_TowerNight.umap` **name table**."* A name-table
   scan cannot distinguish a placed actor from a name that was once referenced — the same trap that
   produced the `MovieSceneCameraCutTrack` false positive documented in `AGENTS.md` §4. The claim is
   true (I proved it with I2). The test never checks it.

2. ⛔ **`GameplayHomeTests.cpp:1404-1406`** asserts
   `BufferContainsAscii(MapBytes, "HZ_H2_Corridor")` and describes it as *"the level has an
   AudioVolume for the corridor"*. That is a name-table scan sold as a placement assertion. The
   assertion would stay green if the corridor volume were deleted and only the name lingered.

3. ⛔ **Stale sizes and labels inside the tests.**
   - `GameplayTowerTests.cpp:668` — *"L_TowerNight.umap, 168 023 B"*. Actual: **219 867 B**.
   - `GameplayTowerTests.cpp:672` — *"actor labels: InteriorVolume, ExteriorVolume, Fog_Roof,
     Fog_Shaft"*. `InteriorVolume`/`ExteriorVolume` are `FInteriorSettings` **field names** (also
     listed as such at `GameplayFactoryTests.cpp:411`), not audio-zone labels. The zone labels are
     `TZ_DeckRing`/`TZ_PumpHall`/`TZ_Shaft`.
   - `GameplayHomeTests.cpp:69-70` — *"5 AudioVolume (Zone_MainRoom, Zone_Bedroom, Zone_Corridor,
     Zone_Bathroom, Zone_Courtyard)"*. The real labels are `HZ_H4_MainRoom`, `HZ_H5_Bedroom`,
     `HZ_H2_Corridor`, `HZ_H7_Bathroom`, `HZ_H0_Courtyard`. **The `Zone_*` names have never
     existed.**

4. ⛔ **That stale comment caused a downstream decision.** `_staging/home_actors.json:13-16`:
   > `"action": "Zone_Corridor"` / `"detail": "NOT spawned - the corridor zone exists as
   > HZ_H2_Corridor … Adding Zone_Corridor would duplicate an overlapping reverb zone. The test
   > expectation is corrected instead."`

   The conclusion is right. The justification is that a `Zone_Corridor` would have *duplicated* a
   zone — i.e. it treats the absence of a name as a reason not to add a needed destination. That is
   `AGENTS.md` §3 trap 8: the world was read as the specification.

5. ⚠ **`GameplayHomeTests.cpp:1254-1261` tracks a deficit that the ledger has already closed.**
   It asserts `RE_GN_Home_Corridor` and `RE_GN_Home_Stairwell` do **not** exist, *"Flip this
   assertion when the …"*. But `author_audio_zones_ledger.json` binds
   `HZ_H2_Corridor → RE_GN_Home_Room`. The corridor got a reverb; the *dedicated* asset did not.
   Whether that test should flip is a decision, not a fact — but it currently describes a gap that
   is half-closed and nobody has revisited it.

---

## 3. Rain and wind loops

### 3.1 The assets — all mono, and none of them loop in the file

RIFF/WAVE header parse of the source files (`Audio\Generated\`), this session:

| Clip | Channels | Sample rate | Bit depth | Data bytes | Duration | `smpl` chunk |
|---|---|---|---|---|---|---|
| `Rain_Bed_Heavy` | **1 (mono)** | 48 000 | 16 | 1 056 000 | **11.000 s** | absent |
| `Rain_Bed_Medium` | **1** | 48 000 | 16 | 960 000 | **10.000 s** | absent |
| `Wind_Bed_Gusty` | **1** | 48 000 | 16 | 960 000 | **10.000 s** | absent |
| `Wind_Bed_Low` | **1** | 48 000 | 16 | 1 152 000 | **12.000 s** | absent |
| `Park_Ambience` | **1** | 48 000 | 16 | 1 152 000 | **12.000 s** | absent |
| `Factory_RoomTone` | **1** | 48 000 | 16 | 864 000 | **9.000 s** | absent |
| `Distant_Thunder` | **1** | 48 000 | 16 | 499 200 | **5.200 s** | absent |
| `Distant_Thunder_Close` | **1** | 48 000 | 16 | 384 000 | **4.000 s** | absent |

⛔ **No `smpl` chunk anywhere** — there are no in-file loop points. That is *by design*, not an
omission: the director loops by **re-queue**, not by a loop flag. `GNAudioDirector.cpp:831`:
*"circular by construction, so this re-queue IS the loop — the seam is … (MANIFEST.md §1), and all
six beds pass the seam test."*

⛔ **Orphan found:** `Audio\Generated\SFX_Batch2\Rain_Heavy_Loop.wav` — 1 440 000 data bytes,
mono/48 k/16, **15.000 s** (plus a `_master24\Rain_Heavy_Loop.wav` at 2 160 044 B). It is not in
`GClipTable`, so nothing can play it. A file literally named `..._Loop` that cannot loop.

### 3.2 Is there an actual rain loop during a night? — **Yes. Fully implemented.**

Six beds are marked looped, `GNAudioDirector.cpp:252-260`:

```cpp
// --- 6 looping ambience beds (MANIFEST.md §1, all PASS) ---
{ TEXT("Park_Ambience"),       true, EGNClipLane::Generated },
{ TEXT("Rain_Bed_Medium"),     true, EGNClipLane::Generated },
{ TEXT("Rain_Bed_Heavy"),      true, EGNClipLane::Generated },
{ TEXT("Wind_Bed_Low"),        true, EGNClipLane::Generated },
{ TEXT("Wind_Bed_Gusty"),      true, EGNClipLane::Generated },
{ TEXT("Factory_RoomTone"),    true, EGNClipLane::Generated },
```

Three bed channels — `:2267`: `const TCHAR* ChannelNames[] = { TEXT("rain"), TEXT("wind"),
TEXT("room") };` — driven by `PumpBedLoops()` (`:517`, defined `:790`) and `PumpVoiceLoop()`
(`:799`).

**The full mixer, `BuildStateMix` (`:565-626`) — this is the rain/wind design, in source:**

| State | rain channel | wind channel | room channel | stinger |
|---|---|---|---|---|
| **Wander** | `Park_Ambience` −6.0 | `Wind_Bed_Low` −9.0 | — | — |
| **Stalk** | `Rain_Bed_Medium` −5.0 | `Wind_Bed_Low` −6.0 | `Factory_RoomTone` −12.0 | `Stinger_Approach` −4.0 |
| **Charge** | `Rain_Bed_Heavy` −3.0 | `Wind_Bed_Gusty` −5.0 | `Factory_RoomTone` −14.0 | `Stinger_Whisper` −8.0 |
| **Attack** | `Rain_Bed_Heavy` **0.0** | `Wind_Bed_Gusty` −2.0 | `Factory_RoomTone` −12.0 | `Stinger_Jumpscare` 0.0 |
| **Retreat** | `Park_Ambience` −8.0 | `Wind_Bed_Low` −12.0 | `Factory_RoomTone` −8.0 | — |

The beds start unprompted (`:507-514`): *"The beds start on their own rather than waiting for a
threat report … 'no threat yet' is still a state that has to sound like something. Wander is that
state."* A ~10 dB arc from patrol to lunge, derived from measured RMS rather than by ear (`:547-564`).

### 3.3 Is rain wired to the weather system? — **There is no weather system.**

- **Zero** hits for any weather symbol across all 73 `.h`/`.cpp`/`.inl` files: `GNWeather`,
  `WeatherSystem`, `RainIntensity`, `SetRain`, `UGNWeather`, wind-intensity — nothing.
- The code says so outright, `GNAudioDirector.cpp:292-294`:
  > *"Wired as reachable one-shots, deliberately NOT scheduled: a thunder roll wants **weather
  > state the project does not have**, and a timer here would be a guess."*

⛔ **Rain's actual driver is Grandpa's threat state, not weather.** That is a defensible design —
it is arguably better, because it makes the mix a second information channel — but it is not what
outcome #12's "rain loops" implies, and nothing in the project presents it as weather-reactive.
`Park_Ambience` carries the rain at Wander by design (`:568-570`: *"Park_Ambience already carries
rain … so the Rain channel holds it instead of layering a second rain bed under it"*).

⛔ **Thunder is authored and unreachable-by-design.** Both clips exist and are registered, but
nothing schedules them; only `PlayOneShot("Distant_Thunder_Close")` would fire one, and no caller
does.

### 3.4 Is wind a static bed? — **No.**

Wind swaps **clip** and **gain** with threat state: `Wind_Bed_Low` at −9 / −6 / −12 dB and
`Wind_Bed_Gusty` at −5 / −2 dB. It is one of the two things that tells the player Grandpa changed
state with his eyes closed. `Retreat` pulls it to −12 dB, the quietest it ever goes (`:619-620`).

### 3.5 The gaps that are actually left in rain/wind

1. ⛔ **Every bed is mono.** GDD:155 asked for *"объёмный дождь как 8-канальный ambiences bed с
   HRTF"* — a volumetric 8-channel rain bed. What ships is a mono file played `bIsUISound`
   (§2.4). The GDD is honest about this (*"проектная цель … в контенте не подтверждён"*), and the
   measurement confirms it. **This is the gap, and it is the one `AUDIO_SOURCES.md` and outcome #12
   are really about.**
2. ⛔ **No per-level rain.** Five generic clips, zero factory/tower/home variants. The Factory
   night plays the same rain bed as the park, under the same threat-state arc. `Factory_RoomTone`
   is the only space-specific bed in the whole set.
3. ⛔ **No thunder in the mix**, for want of weather state (§3.3).
4. ⛔ **`Rain_Heavy_Loop.wav` orphan** (§3.1).
5. ⚠ **Rain is inaudible under a reverb zone** (§2.4) — in a 2.6 s leather hall, rain cannot ring.

---

## 4. The MetaSound orphans

### 4.1 What each one actually is

All four are `MetaSoundSource` graphs with **identical, minimal topology**: one `Wave Player` node,
triggered by `UE.Source.OnPlay`, output `UE.OutputFormat.Mono`.

| Asset | Bytes | The single wave bound |
|---|---|---|
| `MS_GN_Ambience.uasset` | 48 363 | `/Game/Audio/SFX/Rain_Bed_Heavy` |
| `MS_GN_Footstep.uasset` | 54 096 | `/Game/Audio/SFX/Footstep_WetConcrete_01` |
| `MS_GN_Stinger.uasset` | 54 079 | `/Game/Audio/SFX/Stinger_Jumpscare` |
| `MS_GN_Whisper.uasset` | 54 075 | `/Game/Audio/SFX/Stinger_Whisper` |

### 4.2 Measured against the 11-parameter contract

| Contract item | Measured | Evidence |
|---|---|---|
| Runtime graph inputs | **0 of 11** | name-table dump: the only `Input*` names are `Inputs`, `InputLiterals`, `InputStyle` — `UMetaSoundSource` *styling* UPROPERTYs, not bound inputs. The only trigger is `UE.Source.OnPlay`. |
| Footstep waves bound | **1 of 6** (`Footstep_WetConcrete_01`) | `Content/Audio/SFX/` holds `Footstep_WetConcrete_01..06` |
| C++ references | **0** | only hit across 73 source files is the comment at `GNAudioDirector.h:29` |
| Level references | **0** | `MS_GN=no` in all four `.umap` |
| Occlusion | disabled / absent | no occlusion node, no `UGNVoiceSubsystem` path |

ⓘ **They were never in the plan.** `author_audio_zones_ledger.json` records the zone table's own
field as `"metasounds": []` — empty, alongside 9 `"reverbs"` and 4 `"attenuations"`.

⛔ **The 4 attenuation assets are orphans too — the same disease.** `ATT_GN_{Park_Open,
Factory_Open, Tower_Close, Home_Close}` have **0** level references (all four maps: `ATT_GN=no`)
and **0** runtime consumers. This is self-documented at `GameplayTowerTests.cpp:694` and again at
`:679-683` (quoting `GNAudioDirector.cpp:1747-1755`: *"the honest statement is that no consumer
exists for them yet"*, because `AAudioVolume` has no `Attenuation` property in 5.8). So the orphan
count is **8 assets, not 4** — 4 MetaSounds + 4 attenuation curves.

### 4.3 Ranked plan

**1. Fix `GNAudioDirector.h:27-29` first, regardless of what you decide about the assets.**
That comment is the load-bearing error:

> *"the imported assets are there for the EDITOR to reference (reverb zones, the attenuation
> curves, **the MetaSound families**), while THIS subsystem decodes loose PCM at runtime and never
> touches a UAsset."*

Half of it is now **true and important** — the reverb zones genuinely are placed and bound (§1.2).
The other half invents a consumer that does not exist. It is the reason the next reader will
either wire four one-wave passthroughs onto a path that cannot reach them, or delete the wrong
folder. Rewrite it to: *"9 reverb effects and 4 attenuation curves are referenced by the EDITOR's
13 placed AudioVolumes. The 4 MetaSounds and the 4 attenuation curves have no consumer at runtime;
see Research/reverb_rain_wind_gap_2026-10-04.md."*

**2. DELETE all four MetaSounds. Do not wire them.**

- **Against wiring, decisively:** the director *cannot* play a MetaSound without a rewrite.
  `ClipFilePath` (`:1797-1840`) resolves to loose PCM under `Audio/Generated`, and `:1803-1805`
  gives the reason that is load-bearing on this machine — no pak, no `/Game/` mount, so a
  `/Game/`-resident source resolves to nothing at runtime. Routing MetaSounds would mean moving
  the whole audio pipeline onto cooked `Content/` assets, which is a project-scale decision, not
  an audio-lane fix.
- **Against wiring, on the merits:** each graph is a one-input passthrough. `MS_GN_Ambience` is
  "play `Rain_Bed_Heavy`". That is strictly worse than the direct wave — it adds a node, a graph
  instance and a failure mode, and buys no variation, no randomisation, no parameterisation.
- **For deletion:** the project's standing rule is *"No greyboxes, no TODO stubs, no **dead code**
  in shipped content"* (`AGENTS.md` §2.6). Four untestable, unreachable assets are dead code.
  The ledger says they were never planned. Deleting them is a legitimate outcome; leaving them is
  not — as you said, and the evidence agrees.
- **Delete the 4 `ATT_GN_*` too?** ⛔ **Not in this lane's gift, and it is a real design loss.** The
  tower test (`:685-690`) argues the tower's whole mechanic depends on attenuation: *"Reverb
  without attenuation gives the tower ambience and costs it the mechanic."* These are authored to
  a spec and wired to nothing *because the engine has no place to wire them to* — that is a
  missing feature, not dead code. Keep them; record them as blocked on an `AudioVolume`-attenuation
  path.

**3. After deletion, the 61-clip count in `AGENTS.md` §4 and `GNAudioDirector.h:24` needs no
change** — the director's own registry (`GClipTable`, 61 entries) is the runtime set and never
included the MetaSounds. But `AGENTS.md`'s "61 imported and PLAYING" should say plainly that the
61 **loose PCM** files are what play, and the 61 **uassets** are editor-side.

---

## 5. The audibility question — the cheapest decisive test

You are right that `played=1` is the function's return value. `GNAudioDirector.cpp:1353-1354`
logs `played=%d` from `bPlayed ? 1 : 0`, i.e. "the component started". Nothing between that and
the speaker is measured, and `audible=0` appears beside `played=1` in the logs. So the open
question is not *does the engine start the sound* — it is *does non-silent PCM reach the
2-channel WASAPI endpoint*.

**Recommended: one loopback capture, measured against a positive control.**

- **Instrument:** **Audacity** (free) → *Audio Setup → Recording Device* = your playback device,
  which on this machine exposes **WASAPI loopback** (that's how you capture a render endpoint
  without installing a virtual driver). No new driver, no VB-CABLE, no `ffmpeg -f dshow`.
- **Procedure:**
  1. Start recording.
  2. Launch PIE on `L_ParkNight` and force the `Attack` state (or just let a night run ~2 min —
     `Charge`→`Attack` arrives inside it). In `Attack` the mix table (`:602-605`) puts
     `Rain_Bed_Heavy` at **0.0 dB** and `Wind_Bed_Gusty` at **−2.0 dB**.
  3. Record 15 s, stop, **Save as** `_staging/rain_wind_endpoint_capture.wav`.
  4. Audacity *Analyze → Plot Spectrum*, or compute peak + RMS.
- **Positive control — do this FIRST, or a zero means nothing:** record 10 s while
  `Stinger_Jumpscare` plays. `:606-610` records it as *"the loudest file in the batch … −6.49 dBFS
  sample but **−1.50 dBTP**"*. **If that capture is not clearly non-silent, the instrument is
  broken and the rain result is uninterpretable.** This is `AGENTS.md`'s zero rule applied to audio.
- **Expected result if audio really reaches the speakers:** capture RMS over the Attack window near
  the **−27.6 dBFS** the table predicts for that state (`:558`), and clearly above the noise
  floor. A flat-line capture with a working control is the real finding.
- **What it proves and what it does not:** it proves **endpoint delivery**. It does **not** prove
  reverb, because the loopback taps the endpoint *after* `bIsUISound` and after any reverb mix —
  and per §2.4 the beds have none.
- **Why not a UE-internal number:** there is no Python-exposed output meter on `FAudioDevice` in
  this environment, and `stat soundwaves` reports source state, not endpoint energy. A measurement
  taken outside the process is the only one that cannot be wrong for the reason this whole project
  keeps getting burned by.
- **Constraint reminder:** the endpoint is **2 channels**. Capture **stereo** and assert nothing
  about 5.1/7.1.4 — that is impossible on this machine regardless of what any log says.

**Cheaper fallback if Audacity is unavailable:** Windows *Sound Recorder* → *Microphone* → your
playback device (loopback is exposed there on Win11) → save to
`_staging/rain_wind_endpoint_capture.wav`. Same measurement, fewer controls.

---

## 6. Ranked plan

| # | Action | Effort | Why it is ranked here |
|---|---|---|---|
| **1** | **Decide the reverb architecture, because everything else depends on it.** Either (a) accept that reverb zones colour only props/footsteps/Endo, and say so in the docs; or (b) give the beds a reverb send. | decision, then code | The 13 zones are built, placed and bound. They are inaudible on 4 of the 8 voice classes. **Nothing else in this list matters until this is settled.** |
| **2** | **Correct the 5 false/stale citations found here** — `DefaultEngine.ini:620`→`:654`; the phantom `bSpatializeAllSources` at `GNAudioDirector.cpp:1650`; `GDD.md:156`'s two false "✅"; `GameplayTowerTests.cpp:668` size and `:672` labels; `GameplayHomeTests.cpp:69-70` `Zone_*` labels. | ~1 h, no build | Each is a pointer that a future lane will trust. `AGENTS.md`'s own rule: *a citation inherited from a brief is a claim with a file attached.* |
| **3** | **Delete the 4 MetaSounds; rewrite `GNAudioDirector.h:27-29` first.** | ~30 min | Item 3 is the comment; item 1 is the consequence. Deleting is correct (§4.3). |
| **4** | **Make one reverb claim actually load-bearing.** Replace the `SkipWithReason` at `GameplayTowerTests.cpp:693` and the name-table assert at `GameplayHomeTests.cpp:1406` with a real export-band census — the I2 method in this report works headlessly, needs no editor, and returns 13/13. | ~2 h | A green test that cannot fail is worse than no test, and these two currently read as coverage. |
| **5** | **Author the Factory's missing spaces**: a drying-room zone and a loft zone (3 new `RE_GN_Factory_*`, 2 new volumes). | ~2 h + editor | The factory is the game's most reverberant space and has 2 zones for the whole level (§2.3). |
| **6** | **Stereo-ise the rain/wind beds.** 5 mono files → stereo, or a true 2-channel field recording. | asset work | The one thing `outcome #12` actually names that does not exist (§3.5.1). Bigger than it looks: the beds are 2D-dry, so stereo needs `bDry2D` reconsidered. |
| **7** | **Run the loopback audibility capture** (§5). | ~20 min | Cheap, and it closes the `played=1` ≠ audible gap that every audio claim in `AGENTS.md` currently rests on. Do it early — it is cheap and it may change priorities 1 and 6. |
| **8** | **Decide thunder.** Either build a weather system, or accept no thunder and delete `Distant_Thunder*` + the `GClipTable` entries. | decision | Currently authored, registered, and unreachable-by-design (`:292-294`). Leaving it is the "dead code" the rule forbids. |
| **9** | **Close or document the 4 `ATT_GN_*` orphans** (§4.2). | decision | Blocked on an engine capability (`AAudioVolume` has no `Attenuation` in 5.8). Keep, but record as blocked, not as done. |

### Single highest-impact audio gap

**The 13 reverb zones are authored, placed and bound — and structurally cannot be heard on the
sounds they were designed for.** Rain, wind, room tone, park ambience, all music and all stingers
play with `bIsUISound = true` (`GNAudioDirector.cpp:1652`), which the project's own comment defines
as *"no spatialisation, no world reverb, no occlusion"*. And the four voice classes that *are*
reverb-eligible never load a `Content\` asset — `ClipFilePath` resolves to loose PCM under
`Audio/Generated` (`:1797-1840`), so `Rain_Bed_Heavy.uasset` is never the wave that plays.

Outcome #12's "reverb zones" line is therefore roughly **90 % authored and ~0 % audible**. That is
worse than the honest "not built", because the asset list, the ledger, the zone census and a green
test all read as done.

**And the fix is not a one-token patch, which is why it is ranked as a decision rather than a
task.** Flipping the beds to `bDry2D=false` at `:733` would make the zones govern the mix
immediately — but it would also make rain *positional*, which is wrong for a rain bed. The honest
options are (a) keep the beds 2D and accept that reverb zones only colour props, footsteps,
splashes and Grandpa, or (b) give the beds a dedicated reverb send so rain can ring in a 2.6 s
leather hall without becoming a point source. That is LO's call, and it is the call that decides
whether items 1, 5 and 6 are worth doing.

*(`played=1` is still the only evidence anyone has that any of this is audible. Item 7 costs
20 minutes and is worth running before the decision.)*