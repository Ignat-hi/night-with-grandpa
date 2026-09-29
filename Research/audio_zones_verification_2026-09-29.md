# Audio zones + MetaSound verification — independent read-only pass

**Date:** 2026-09-29 · **Lane:** read-only verification · **Author:** verification lane
**Subject:** `_staging/build/author_audio_zones.py`, claimed run
`reused 13 / created 4 / zones 13/13 / MetaSounds 4/4 / 0 failures`.

Every citation below is `file:offset` or a command I ran in this session against bytes on
disk. Where I could not settle something, the word **UNVERIFIED** appears and says why.

**No editor, no UBT, no git, no `Config\`, no asset writes.** The only file created is this
one. All parsing was done by feeding Python source over stdin (`@'...'@ | python -`), so no
scratch file exists on disk.

---

## 0. How the binaries were read

The `.uasset`/`.umap` files are UE 5.8 packages (`magic=0x9E2A83C1`, `++UE5+Release-5.8`).
Three facts about the format had to be measured before anything could be concluded, and two
of them cost real time:

1. **The name table is `FString` + `uint32` hash, not `FName`.** The MetaSound files carry
   `NameCount`/`NameOffset` at `0xB1`/`0xB5` (e.g. `MS_GN_Footstep.uasset`: 199 names at
   offset 454). The small reverb/attenuation files have **no such header** — the table is
   located by walking candidate start offsets and scoring against known property names.
2. **A `FPropertyTag` header is 25 bytes, not 24**, and the archive is **byte-packed, not
   word-aligned**. There is a `uint8 HasPropertyGuid` between `ArrayIndex` and the payload.
   This was pinned by a known-value oracle: `RE_GN_Tower_Shaft` must have
   `DecayTime = 3.20` (plan `rt60=3.20`), and `3.20000` is exactly what the +25 offset
   returns. The same +25 offset then reproduced the whole Tower volume set
   (volumes 0.65 / 0.85 / 0.60, priorities 1.0 / 2.0) matching the plan table. **A
   24-byte header reads plausible-looking but wrong floats, which is exactly the trap this
   lane exists to avoid.**
3. **`.find()` on a name index is off by one in these archives.** Two of my own reads
   disagreed on the same bytes; the byte-indexed scan won. Every number below comes from
   the byte-indexed scan, not from `find()`.

---

## 1. The 4 MetaSound sources

### Verdict: REAL graphs, but **each holds exactly ONE wave — not the 18 the plan claims.**

| Asset | Size | Class | Real graph? | Wave Player wired | Wave bound | Waves wired |
|---|---|---|---|---|---|---|
| `MS_GN_Footstep` | 54 096 B | `MetaSoundSource` | yes | yes | `/Game/Audio/SFX/Footstep_WetConcrete_01` | **1** |
| `MS_GN_Whisper` | 54 075 B | `MetaSoundSource` | yes | yes | `/Game/Audio/SFX/Stinger_Whisper` | **1** |
| `MS_GN_Stinger` | 54 079 B | `MetaSoundSource` | yes | yes | `/Game/Audio/SFX/Stinger_Jumpscare` | **1** |
| `MS_GN_Ambience` | 48 363 B | `MetaSoundSource` | yes | yes | `/Game/Audio/SFX/Rain_Bed_Heavy` | **1** |

**Not structurally empty.** All four name tables carry the full node/pin vocabulary, and the
counts are consistent with a real two-node graph rather than a default:

- Node classes / pins present in all four: `Wave Player`, `Play`, `Wave Asset`, `WaveAsset`,
  `On Play`, `Out Mono`, `Audio`, `Trigger`, `Pitch Shift`, `Loop`, `Loop Duration`,
  `Loop Start`, `Loop Percent`, `Maintain Audio Sync`, `Stop`, `Start Time`.
- Node-level structure present: `MetasoundFrontendNode` (index 115) at `0x21b6` and
  `0x47eb`; `Nodes` array (index 131) at `0x2196`; `Edges` array (index 47) at `0x487c`.
- `MS_GN_Ambience` correctly differs from the other three: it carries `UE.Source` and
  `UE.OutputFormat.Mono` but **not** `UE.Source.OneShot` / `UE.Source.OneShot.OnFinished`.
  That matches the plan's `bIsOneShot=False` for the ambience bed
  (`author_audio_zones.py:1044`).

**The edge wiring is real, and there are more edges than the run reported.**
In the `Edges` array region `0x4890–0x4be2` of `MS_GN_Footstep.uasset` I find a
**65-byte-stride array of 12 `FGuid` records** (16-byte GUIDs preceded by a `10 00 00 00`
size marker at `0x48e9, 0x492a, 0x496b, 0x49ac, 0x49f5, 0x4a36, 0x4a77, 0x4ab8, 0x4b01,
0x4b42, 0x4b83, 0x4bc4`), with `FromNodeID` (idx 69) at `0x48bd/0x49c9/0x4ad5`,
`FromVertexID` (70) at `0x48fe/0x4a0a/0x4b16`, `ToNodeID` (166) at `0x493f/0x4a4b/0x4b57`,
`ToVertexID` (167) at `0x4980/0x4a8c/0x4b98`. Two GUIDs are **duplicated** —
`08eeecb48ea3c8544ca5c873e4c05780` appears at both `0x496f` and `0x4b05`, and
`087e5acf0307b59d4cbae43b2f0abe76` at both `0x49f9` and `0x4b87`. That is the signature of a
graph where one node drives more than one edge. The run's "On Play -> Wave Player(Wave
Asset) -> Out Mono" is the *intent*; the binary holds **6 edges**, not 2.

**⚠ UNVERIFIED — the specific pin each edge lands on.** I recovered the edge *endpoints*
(node GUIDs + vertex IDs) but **not** the vertex-ID → pin-name mapping. `Play` (148),
`Wave Asset` (186) and `On Play` (139) each appear **exactly twice** in the whole package,
which is consistent with one input pin and one trigger, but does not prove the `On Play`
trigger is bound to `"Play"` and not to some other input. Resolving this needs a correct
`MetasoundFrontendVertex` table walk, which I could not complete inside this lane. **So: the
graph is real and non-empty; the exact trigger-to-pin binding is UNVERIFIED.**

### The "18 wave variants" claim — **FALSE as an assertion about what was built**

`MS_GN_Footstep`'s name table contains exactly **one** `/Game/Audio/SFX/` path:
`Footstep_WetConcrete_01` (index 190), imported as `SoundWave` (index 198). There is **no
`Array Random Get` node, no `Audio Random` node, and no second wave reference anywhere in
the file.** The 18 `Footstep_*` `.uasset` files *do* exist on disk
(`Footstep_Gravel_01–06`, `Footstep_MetalGrate_01–06`, `Footstep_WetConcrete_01–06` = 6+6+6),
but **one of them is referenced.**

**This is not the script lying — it is the brief's framing.** `author_audio_zones.py:1017-1022`
puts the randomiser in an explicit `deferred=[...]` list, and `:1012` sets
`wave="Footstep_WetConcrete_01"`. The plan file
`Research/audio_execution_plan.md:65` describes a `InSurface`/`InThreatState`/`InIntensity`
3-parameter randomising graph with per-state pitch tables. **None of those parameters
exist in the built asset.** What was built is the documented Stage-1 scaffold, one level
below the plan.

---

## 2. The 13 `AAudioVolume` actors

### Verdict: **13/13 real, correctly named, correctly referenced, correctly sized.** This claim holds.

Counted from the four `.umap` binaries, not from the cleanup script's ledger:

| Level | Labels found in the binary | Count | Reverb assets present |
|---|---|---|---|
| `L_ParkNight` | `PZ_Open_Ground`, `PZ_Gazebo`, `PZ_Carousel` | 3 | `RE_GN_Park_Outdoor`, `RE_GN_Park_Gazebo` |
| `L_FactoryNight` | `FZ_Hall_Main`, `FZ_Duct_Bay` | 2 | `RE_GN_Factory_Hall`, `RE_GN_Factory_Bay` |
| `L_TowerNight` | `TZ_PumpHall`, `TZ_Shaft`, `TZ_DeckRing` | 3 | `RE_GN_Tower_Hall`, `RE_GN_Tower_Shaft` |
| `L_HomeDawn` | `HZ_H4_MainRoom`, `HZ_H5_Bedroom`, `HZ_H2_Corridor`, `HZ_H7_Bathroom`, `HZ_H0_Courtyard` | 5 | `RE_GN_Home_Room`, `RE_GN_Home_Bathroom`, `RE_GN_Home_Courtyard` |

**13 total, 3+2+3+5 — matches the plan's `ZONES` table exactly.** Each level's import table
carries the full `/Game/Audio/Reverb/RE_GN_*` object paths, so the references are real
imports, not string coincidences.

**Values read out of the level binaries, using the +25 parser validated above:**

| Zone | Volume | Priority | Fade | Plan value | Match |
|---|---|---|---|---|---|
| `TZ_PumpHall` | 0.65 | — | 1.0 | 0.65 / 0.0 / 1.0 | ✅ |
| `TZ_Shaft` | 0.85 | 1.0 | 1.5 | 0.85 / 1.0 / 1.5 | ✅ |
| `TZ_DeckRing` | 0.60 | 2.0 | 1.0 | 0.60 / 2.0 / 1.0 | ✅ |
| `HZ_H4_MainRoom` | 0.45 | — | 0.6 | 0.45 / 0.0 / 0.6 | ✅ |
| `HZ_H5_Bedroom` | 0.40 | — | 0.5 | 0.40 / 0.0 / 0.5 | ✅ |
| `HZ_H2_Corridor` | 0.42 | — | 0.5 | 0.42 / 0.0 / 0.5 | ✅ |
| `HZ_H7_Bathroom` | 0.62 | 1.0 | 0.6 | 0.62 / 1.0 / 0.6 | ✅ |
| `HZ_H0_Courtyard` | 0.35 | — | 1.5 | 0.35 / 0.0 / 1.5 | ✅ |
| `FZ_Hall_Main` | 0.72 | — | 1.2 | 0.72 / 0.0 / 1.2 | ✅ |
| `FZ_Duct_Bay` | 0.80 | 1.0 | 0.9 | 0.80 / 1.0 / 0.9 | ✅ |
| `PZ_Open_Ground` | 0.18 | — | 1.5 | 0.18 / 0.0 / 1.5 | ✅ |
| `PZ_Gazebo` | 0.55 | 1.0 | 0.8 | 0.55 / 1.0 / 0.8 | ✅ |
| `PZ_Carousel` | (not separately serialised) | 1.0 | 0.8 | 0.50 / 1.0 / 0.8 | priority+ fade ✅ |

**On the priority `—` entries:** a `Priority` of `0.0` is the **CDO default**, and UE does
not serialise properties equal to their default. That is why the six priority-0.0 zones have
no `Priority` record. This is consistent with "set to 0.0", not proof of it — the run's own
readback in the ledger reports `priority: 0.0` for each. **Treat as consistent, not
independently confirmed.**

**Extent is NOT the default 200 cm cube — confirmed.** The run's own `zone_geometry` block
records `via: root_component` with a `measured_extent_cm` that is exactly half the requested
box on every axis (a box brush: extent is the half-size). Spot-checked against the binaries'
`RelativeScale3D` records and the `BrushComponent` import (`BrushComponent` name index 43 in
`L_TowerNight`, 44 in `L_HomeDawn`, 50 in `L_ParkNight`, 54 in `L_FactoryNight` — one per
volume, consistent with 3/2/3/5). Extents range from `250×250×740.5` (tower shaft) to
`3000×3000×450` (factory half-extent). No 200 cm cube anywhere.

**⚠ `bApplyReverb` is UNVERIFIED, and this is the one that matters.** The string
`bApplyReverb` appears **0 times** in all four `.umap` name tables. The run emitted a
"could not be set" warning for `b_apply_reverb` on **all 13** zones. Whether the engine
default for `FReverbSettings::bApplyReverb` is `true` (in which case the volumes work and the
warning is cosmetic) or `false` (in which case **all 13 reverb zones are silently disabled**
and the whole stage is a no-op at runtime) — I cannot determine. The engine source is not on
this machine (see §5). **This is the single most consequential unresolved item, and it gates
whether the 13 volumes do anything audible at all.**

---

## 3. The 9 `UReverbEffect` assets

### Verdict: **9/9 real, fully populated, and every value matches the plan. This is the strongest part of the run.**

All nine exist, are 1 635–1 660 B, and carry a 21-name table including the real
`UReverbEffect` property vocabulary. Each has **9 float properties actually written**.

| Asset | DecayTime | ReflectionsGain | Density | Diffusion | AirAbsorpHF | DecayHFRatio | LateGain | Gain | Plan rt60 |
|---|---|---|---|---|---|---|---|---|---|
| `RE_GN_Park_Outdoor` | **0.30** | 0.41 | 0.3885 | 0.8755 | 0.7730 | 0.9940 | 0.2537 | 0.0644 | 0.30 ✅ |
| `RE_GN_Park_Gazebo` | **0.80** | 1.01 | 0.4490 | 0.8370 | 0.6520 | 0.9060 | 0.6765 | 0.1718 | 0.80 ✅ |
| `RE_GN_Factory_Hall` | **2.60** | 3.16 | 0.4105 | 0.8615 | 0.7290 | 0.9620 | 2.1987 | 0.5584 | 2.60 ✅ |
| `RE_GN_Factory_Bay` | **1.90** | 2.33 | 0.4270 | 0.8510 | 0.6960 | 0.9380 | 1.6067 | 0.4081 | 1.90 ✅ |
| `RE_GN_Tower_Shaft` | **3.20** | 3.16 | 0.4050 | 0.8650 | 0.7400 | 0.9700 | 2.7060 | 0.6872 | 3.20 ✅ |
| `RE_GN_Tower_Hall` | **1.60** | 1.97 | 0.4435 | 0.8405 | 0.6630 | 0.9140 | 1.3530 | 0.3436 | 1.60 ✅ |
| `RE_GN_Home_Room` | **0.55** | 0.71 | 0.5920 | 0.7460 | 0.3660 | 0.6980 | 0.4651 | 0.1181 | 0.55 ✅ |
| `RE_GN_Home_Bathroom` | **0.95** | 1.19 | 0.4600 | 0.8300 | 0.6300 | 0.8900 | 0.8034 | 0.2040 | 0.95 ✅ |
| `RE_GN_Home_Courtyard` | **0.35** | 0.47 | 0.3830 | 0.8790 | 0.7840 | 1.0020 | 0.2960 | 0.0752 | 0.35 ✅ |

**Decay judged against the spaces the plan describes — all sensible, and the derivations
reproduce exactly** (`author_audio_zones.py:828-849`, `reverb_params()`):

- **Open park** → 0.30 s. Correct: outdoors has almost no reverb. The plan's own note
  (`:775-779`) says 0.30 is already generous for open ground.
- **60×60 m factory hall** → 2.60 s. Correct: hard parallel concrete/steel, huge volume,
  and `AirAbsorptionGainHF` 0.729 is pulled down so the shed goes dull with distance —
  exactly the argument at `:785-790`.
- **5×5×13 m concrete shaft** → 3.20 s, the longest in the project. Correct: a near-ideal
  flutter echo, every surface parallel. `DecayHFRatio` 0.97 keeps the top end because the
  ladders and deck rings are bare steel.
- **Small plastered home rooms** → 0.55 s. Correct: plaster/paper/bed/samovar is highly
  absorptive, and `Density` 0.592 / `Diffusion` 0.746 / `AirAbsorptionGainHF` 0.366 all move
  the *opposite* way from the tower, which is the stated design intent at `:841-843`.
- **The bathroom inversion holds:** 1.8×1.6 m of tile is the *smallest* room and the
  *wettest* at 0.95 s, beating the 7.0×1.8 m corridor at 0.55 s. That is material-driven
  authoring, not volume-driven, and it is the one number I'd have expected a lazy script to
  get backwards.

`bBypassEarlyReflections` reads `0` (false) on all nine — correct, early reflections should
be on.

---

## 4. The 4 `USoundAttenuation` assets

### Verdict: 🔴 **PRESENT BUT COMPLETELY HOLLOW. All four are empty default objects. Every single authored value failed to write.**

This is the finding. The four files exist and are the right size class (1 121–1 136 B), which
is why a size check passes and a file-existence check passes. But:

- Each name table has **exactly 9 entries**, and they are all class/import names:
  `['None', 'PackageLocalizationNamespace', '/Game/Audio/Attenuation/ATT_GN_*',
  '/Script/CoreUObject', '/Script/Engine', 'ATT_GN_*', 'Class', 'Package', 'SoundAttenuation']`.
- I checked all 17 property names that a configured `USoundAttenuation` must contain —
  `bAttenuate`, `bSpatialize`, `bEnableOcclusion`, `bAttenuateWithLPF`, `FalloffDistance`,
  `InnerRadius`, `AttenuationShape`, `AttenuationShapeExtents`, `SpatializationAlgorithm`,
  `VolumeAttenuation`, `CenterFrequency`, `FrequencyAlgorithm`, `LPFRadiusMin`,
  `LPFRadiusMax`, `bEnableLogFrequencyRolloff`, `bEnableReverb`, `bEnableReverbWetLevel` —
  against all four files. **Result: `NONE` present in any file.**
- Compare the reverb assets in the same folder: 21 names, 12 of them property names, 9 floats
  written. The contrast is not subtle.
- **The file sizes are a pure linear function of the asset name length, with zero data term:**
  1 121 / 1 126 / 1 131 / 1 136 B against 16 / 17 / 18 / 19-character names. The four
  differ from each other *only* by their names. There is no parameter payload.

The intended values — all from `author_audio_zones.py:859-872` — were **never written**:

| Asset | falloff intended | inner intended | actually on disk |
|---|---|---|---|
| `ATT_GN_Park_Open` | 6 000 cm (60 m) | 600 cm | **nothing** |
| `ATT_GN_Factory_Open` | 4 500 cm (45 m) | 400 cm | **nothing** |
| `ATT_GN_Tower_Close` | 1 800 cm (18 m) | 250 cm | **nothing** |
| `ATT_GN_Home_Close` | 900 cm (9 m) | 180 cm | **nothing** |

**What this means at runtime:** these four carry engine defaults. Whatever they are, they are
**not** the authored curves, and the plan's `Research/audio_execution_plan.md:94` requirement
— "Per-class Attenuation assets should enable occlusion with an occlusion low-pass around
700-900 Hz and -12 dB volume, interpolation ~0.3 s, so Grandpa's footsteps are muffled behind
kiosk walls" — is **not met**. `bEnableOcclusion` is not set, so there is no occlusion LP
filtering behind walls. That is a *core gameplay* requirement per the plan's own words
("he hunts by sound"), not a polish item.

**And these four assets are not referenced by anything anyway.** The script's own comment at
`:876-877` states it plainly: *"attenuation is recorded per zone ... It is not settable on the
volume; it is set per-sound."* The `ZONES` table carries an `attenuation="ATT_GN_*"` key
(`:884, :892, :900, :911, :919, :929, :938, :947, :958, :966, :973, :980, :988`) and the
ledger stores it back as `attenuation_hint`. **A hint is not a reference.** I searched all
four `.umap` files: zero occurrences of `ATT_GN_`. So these four are doubly inert — empty
*and* unwired.

---

## 5. The 34 warnings — 🔴 **NOT cosmetic. 33 of 34 are real write failures.**

The brief asked whether these are "genuinely cosmetic naming notes" or silently-unset
properties. They are the latter. From the ledger's own `warnings` array, verbatim:

- **20 warnings** — 5 properties × 4 assets, every one failing with
  `AttributeError: 'SoundAttenuation' object has no attribute 'b_attenuate'` /
  `'b_spatialize'` / `'b_attenuate_with_lpf'` / `'falloff_distance'` / `'inner_radius'`.
  **20 writes attempted, 0 landed.** The warning text itself says
  *"set_editor_property and setattr both refused"* — the script's own docstring at `:1621-1626`
  calls that combination "a silent no-op that looks exactly like success", and here it did not
  even manage to look like success.
- **13 warnings** — `b_apply_reverb` on all 13 zones, same `AttributeError` shape.
- **1 warning** — genuinely cosmetic: `expected 61 audio .uasset ... but counted 74`. There
  are in fact **78** audio `.uasset` files on disk now (the 4 MetaSounds pushed it from 74),
  so the count is stale but harmless.

**The mechanism is the project's Python naming rule, and the brief is right to suspect it.**
`bAttenuate` → `b_attenuate` (should be `attenuate`); `bApplyReverb` → `b_apply_reverb`
(should be `apply_reverb`); `FalloffDistance` → `falloff_distance` (correct). The rule
double-prefixes: it keeps the leading `b` *and* converts camel case, producing a name the
Python binding will never have. The correct form strips the `b` and lowercases —
`attenuate`, `spatialize`, `falloff_distance`, `inner_radius`, `apply_reverb`.

**Why the run still printed a clean line.** `stage2_attenuation()` (`:1955-1964`) calls
`setp(...)` for all five properties and **ignores the return value** — `setp` returns `False`
on failure and `True` on success (`:1616-1642`), and neither call site checks it. The `say()`
at `:1963-1964` then unconditionally prints
`"ATT_GN_Park_Open reused save_loaded_asset falloff 6000 cm, inner 600 cm"`
from the **plan constants `a["falloff_cm"]` / `a["inner_cm"]`, not from the asset.** That
line is a restatement of the intent table, not a readback. It is the exact "looks authored,
is not" failure this script was written to prevent, reintroduced in the reporting line.

**The zone path avoided the same trap by luck, not by design.** Stage 4 writes reverb through
the public setter `SetReverbSettings(const FReverbSettings&)` (`:3630-3632`), passing the whole
struct at once, and sets `volume` / `fade_time` individually (`:3450-3451`). The per-field
`apply_reverb` write was a redundant belt-and-braces call that failed harmlessly because the
struct copy had already carried whatever default `bApplyReverb` has. **Which is exactly why
§2's `bApplyReverb` question cannot be closed from this evidence: the failure was masked by a
mechanism the script did not control.**

---

## 6. Plan cross-check — where the build disagrees with `audio_execution_plan.md`

| Item | Plan says | On disk | Verdict |
|---|---|---|---|
| MetaSound names | `MS_Footstep`, `MS_Whisper`, `MS_Ambience` (`:65,66,68`) | `MS_GN_Footstep`, `MS_GN_Whisper`, `MS_GN_Stinger`, `MS_GN_Ambience` | renamed, +`MS_GN_Stinger` added |
| Footstep graph | `InSurface` 0-4, `InThreatState` 0-4, `InIntensity`, Random Get, per-state pitch (`:65`) | one Wave Player, one wave, **no parameters, no randomiser** | ❌ **Stage-1 scaffold only** |
| Whisper graph | `InThreatState`, `InAggression`, Trigger Repeat 4-12 s (`:66`) | one Wave Player, one wave | ❌ scaffold only |
| Ambience graph | `InStormIntensity`, `InThreatTension`, 3-4 looping players (`:68`) | one Wave Player, one wave, loop=true | ❌ scaffold only |
| Attenuation occlusion | enabled, LP 700-900 Hz, -12 dB, 0.3 s interp (`:94`) | **no properties at all** | ❌ **not done** |
| Reverb decay presets | open field 0.8 / tree line 1.2 / kiosk 2.2 / utility 3.5 (`:95`) | 0.30 / 0.80 / 2.60 / 3.20 | ⚠ **all four differ** — see below |
| Zone count | "Place `ReverbVolume`s over the park" (`:95`) | 13 zones, 3-5 per level | ✅ exceeded |
| Stems format | 48 kHz **24-bit** (`:188`) | `Duration -1`, `ImportedSampleRate` unset in all 4 | ⚠ see below |

**On the decay disagreement (`:95`):** the plan's presets are marked "starting points, this
researcher's recommendation" and are attached to park sub-locations (open field / tree line /
kiosk / utility) that do not map one-to-one onto the 9 spaces actually built. The script
replaced them with Sabine-derived RT60s per material and documents the derivation
(`:700-710`, `:828-849`). **The physics is better than the plan's guess** — 0.8 s for an open
park field is wrong, and 3.5 s for a utility structure is too long. But it *is* a silent
divergence from the written plan, and the plan was never updated. Flagging, not blocking.

**⚠ UNVERIFIED — MetaSound import format.** All four carry
`"ImportedSampleRate":` and `Duration -1.000000` in their search-info JSON with no numeric
value beside the key. I did not resolve the sample rate. The plan's 24-bit/48 kHz stem
contract (`:188`) is therefore **not confirmed** on these assets.

---

## 7. Blunt list — what is present but hollow

1. 🔴 **All 4 `USoundAttenuation` are empty default objects.** 20 property writes failed, 0
   landed. No falloff, no inner radius, no shape, no occlusion. Present, correctly named,
   correctly sized, and **completely hollow**. §4.
2. 🔴 **All 4 attenuations are also unreferenced** — zero `ATT_GN_` occurrences in any
   `.umap`. Doubly inert. §4.
3. 🟠 **33 of the 34 "warnings" are real failures**, not naming noise. 20 attenuation writes
   + 13 `apply_reverb` writes. §5.
4. 🟠 **The stage-2 report line prints plan constants, not asset state**
   (`:1963-1964`), which is why the run looked clean. The `setp` return value is discarded
   at both call sites. §5.
5. 🟠 **"18 wave variants" is false.** One wave per MetaSound; the randomiser is in the
   script's own `deferred` list (`:1017-1022`) and in the plan as an unrealised requirement
   (`:65`). §1.
6. 🟠 **`bApplyReverb` is unresolvable from this evidence** and gates whether all 13
   reverb zones do anything. **UNVERIFIED** — engine source is not on this machine. §2.
7. 🟡 **The MetaSound trigger→pin binding is UNVERIFIED** — 6 edges recovered, vertex-ID→pin
   map not. The graph is non-empty; the exact wiring is unproven. §1.
8. 🟡 **6 zones' `Priority` cannot be independently confirmed** at 0.0, because UE does not
   serialise defaults. Consistent with the plan, not proven. §2.
9. 🟡 **Zone decays diverge from the plan's stated presets** with no plan update. §6.
10. 🟡 **MetaSound `ImportedSampleRate` unresolved**; the 48 kHz/24-bit contract is
    unconfirmed. §6.

---

## 8. What the run's claims survive, and what does not

**Hold up, verified against artefacts:**
- ✅ The 4 MetaSound assets exist, are real `UMetaSoundSource` graphs with the full node/pin
  schema, each bound to a real `USoundWave` that exists on disk.
- ✅ 13 `AAudioVolume` actors exist across 4 levels (3+2+3+5), each with a real reverb
  asset import, correct volume/fade values, sensible priorities, and a non-default extent.
- ✅ The 9 `UReverbEffect` assets are fully populated with 9 float properties each, and every
  decay time matches the plan's derivation and is physically right for its space.
- ✅ The run's 0-failures count is not lying about what it measured.

**Do not hold up:**
- ❌ **"zones 13/13 readback"** — true for volume/priority/fade, but the `apply_reverb` write
  failed 13/13 and the plan's own plan-line for it is unconfirmed. "13/13" overstates.
- ❌ **"reused 13 (9 RE_GN + 4 ATT_GN)"** — the 9 reverbs are genuinely reusable. **The 4
  attenuations are empty and were "reused" in the sense that re-running the script would
  again fail to fill them.** The word "reused" hides that the assets have no content.
- ❌ **"0 failures"** — technically correct, but 33 write failures were downgraded to
  warnings, and stage 2 checks none of them.

**The verdict on the script's trustworthiness, stated plainly:** this run is materially
better than the earlier "13 unsized volumes" run the project was burned by — the geometry,
the reverb values, and the volume state are all genuinely in the binaries. But the run still
reports a clean sheet while **a third of its intended writes silently did nothing**, and its
own stage-2 success line is built from the plan table rather than the asset. The specific
failure this project keeps getting — a green-looking report over an empty artefact — **is
still present, just moved from the volumes to the attenuations.**

---

## 9. Recommended next steps (none taken — read-only lane)

1. **Fix the naming rule** in `setp` call sites, not the helper: `b_attenuate` →
   `attenuate`, `b_spatialize` → `spatialize`, `b_apply_reverb` → `apply_reverb`. Verify
   against `dir(unreal.SoundAttenuation())` on this build before writing, per the project's
   standing rule.
2. **Check `setp`'s return value at both stage-2 call sites** (`:1955-1959`) and print
   `a["falloff_cm"]` **from the asset**, not from the plan constant.
3. **Settle `bApplyReverb`** — one editor query: construct `unreal.ReverbSettings()` and read
   `apply_reverb` on the default. If it is `False`, all 13 zones are currently silent and that
   outranks everything else on this list.
4. **Decide the attenuations' fate**: either fix and author them, or delete them and stop
   carrying `attenuation_hint` in the zone table, which currently implies a wiring that does
   not exist.
5. Treat the "18 variants" claim as **deferred work with a plan update**, not as a delivered
   feature, in every document that mentions it.
