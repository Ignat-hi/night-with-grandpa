# MetaSound orphans, re-decided — 2026-10-06

**Lane W13-8 · READ-ONLY.** No asset, level, config or source file was modified. Nothing was
deleted. No build, no editor. This document is the deliverable; the only file this lane wrote
is itself.

> ## VERDICT: **SUPERSEDED — but DELETE is the wrong instrument. QUARANTINE, do not destroy.**
>
> The prior lane (`Research/metasound_orphans_decision_2026-10-05.md`, committed) recommended
> **DELETE**. That verdict was reached on a premise this session measured to be **false**, and
> the false premise was load-bearing for two of its three reasons.
>
> **The orphan claim re-measures as TRUE, with a controlled instrument: 0 C++ references,
> 0 level references, 0 asset-to-asset references, 0 config references, 0 runtime
> appearances. The four assets are still orphans.**
>
> **But "orphan" was never the question. The question is whether they are orphan-*wrong*, and
> the answer is NO — they are the only surviving physical embodiment of a plan that is
> `4 / 4 healthy`, and deleting them deletes the specification.**
>
> Three prior-lane premises are refuted below with `file:line`: the "never in the plan" claim
> (it is `"metasounds": 4, "healthy": true`), the "footsteps never play" claim (they do, since
> 2026-10-06), and the "`GNAudioDirector.h:29` says 'the MetaSound families'" claim (it does
> not; that phrase is 0 live occurrences and `:29` is unrelated text). **Action: keep the four
> files, stop calling them a playback family, and close the ledger field that makes them look
> un-run.**

---

## 0. POSITIVE CONTROLS — read before believing any "absent" in this document

Every instrument was fired on a string **known to be present in the same corpus, in the same
run**, before its absence was read. This is the project's own standing rule
(`AGENTS.md` §2.4) and it is not decorative: the prior lane in this same audit chain reported
a zero for evidence that existed.

### 0.1 The two text-measurement traps — both re-tested, one of them **did not reproduce**

| Trap | Test | Result this session |
|---|---|---|
| `Measure-Object -Line` skips blank lines | `Config\DefaultEngine.ini`, count two ways | `ReadAllLines` = **919**, `Measure-Object -Line` = **887**, gap = **32** — **reproduced exactly**, and it matches the gap the brief states. `ReadAllLines` is used throughout this document |
| `Select-String -AllMatches` returns empty `.Matches` on present text | `Select-String -LiteralPath DefaultEngine.ini -Pattern EditorStartupMap -AllMatches`, then the `-Path "*.ini"` wildcard form, then the `-InputObject` single-string form | ⛔ **DID NOT REPRODUCE.** All three forms returned `Matches.Count = 1` on a genuinely present line. **I am not repeating this trap as a fact.** It may have been a PowerShell-version artefact, or specific to a form not tested here. It is retained below only as "this document does not rely on it" |
| `rg` not installed | — | not retested; `rg` unused here regardless |

### 0.2 Byte-scan controls on the 651-package `Content/` corpus

A byte scan is an **UPPER BOUND** and the limit must be stated: a UE package's NAME TABLE
retains every name ever referenced, so **a name hit is not a reference.** That is how
`MovieSceneCameraCutTrack` reads as present inside an asset with no camera cut track
(`AGENTS.md` §4). The instrument is therefore sound for **absence** (which is the only
direction this document uses it in) and **unsound for liveness.**

Same scanner, same corpus (647 `.uasset` + 4 `.umap`), same run:

| Needle | Packages hit | Verdict on the instrument |
|---|---|---|
| `MetaSoundSource` | **4** (exactly the four `MS_GN_*`) | ✅ fires |
| `Wave Player` | **4** (same four) | ✅ fires |
| `On Play` | **4** (same four) | ✅ fires |
| `StaticMeshActor` | **4** (the four maps) | ✅ fires |
| `PlayerStart` | **4** (the four maps) | ✅ fires |
| `Reverb` | **13** | ✅ fires |
| `SoundWave` | **126** | ✅ fires |
| `BP_Threat` | **5** (`BP_Threat.uasset` + all 4 maps) | ✅ fires |

### 0.3 Referencer-scan control — word-boundary, self-reference subtracted

Full-path compare to drop self-references, then a **word boundary**
(`(?<![A-Za-z0-9_])name(?![A-Za-z0-9_])`) — because `Distant_Thunder` is a proper prefix of
`Distant_Thunder_Close` and a loose `IndexOf` manufactures a consumer that does not exist.

| Target | External referencers | Proves |
|---|---|---|
| `BP_Threat` | **4** — all four `.umap` | the scanner finds real referencers |
| `CS_INTRO_Arrival` | **2** — itself + `CS_01_Gate.uasset` | word-boundary scan works |
| `RE_GN_Park_Outdoor` | **1** — `L_ParkNight.umap` | word-boundary scan works |
| **`MS_GN_Ambience`** | **0** | — |
| **`MS_GN_Footstep`** | **0** | — |
| **`MS_GN_Stinger`** | **0** | — |
| **`MS_GN_Whisper`** | **0** | — |

### 0.4 Log-corpus control

38 logs in `Saved\Logs`, 1 152 `.log`/`.txt` under `_staging`. Line-hit counts via
`ReadAllLines`:

| Needle | `Saved\Logs` (38) | `_staging` (1 152 files) |
|---|---|---|
| `footstep` | **194** | — |
| `Footstep_WetConcrete` | **28** | — |
| `director up` | **122** | — |
| `MIXER state=` | **35** | — |
| `registry=` | **73** | — |
| **`player_steps`** | **0** | **118** ← the live emitter's own counter |

⛔ **The `Saved\Logs` zero is a stale-corpus artefact, not evidence of anything.** The
`player_steps` field was added to the `MIXER` line by the 2026-10-06 footstep rebuild
(`GNAudioDirector.cpp:2810` writes it), and every log in `Saved\Logs` predates it. The 118
`_staging` hits are the real corpus. **Reporting `Saved\Logs` = 0 as a finding would have been
exactly the inherited-zero failure this document exists to prevent.**

---

## 1. RE-MEASUREMENT — the orphan claim survives intact

| Corpus | `MS_GN_*` refs | Instrument + control |
|---|---|---|
| `Source/**` (84 `.cpp`/`.h`/`.inl`/`.cs`) | **1** line hit — `GNAudioDirector.h:37`, and it is **inside a comment** | line-hit scan, exhaustive |
| `Config\*.ini` | **0** | `MetaSound` appears once, at a comment `DefaultEngine.ini:614` |
| 4 `.umap` files | **0** each | §0.2 controls fired on the same 4 files |
| 651 `Content/` packages | **0 external each** | §0.3 controls fired |
| 38 `Saved\Logs` + 1 152 `_staging` logs | **0** | §0.4 |
| `GrandpaNight.Build.cs` | **0** `MetaSound` tokens | the module does not even link the plugin's types |
| `NightWithGrandpa.uproject` | **not listed** in `Plugins` | full file read |
| 22 test files | **0** load a MetaSound | the only `/Game/Audio/*` `StaticLoadObject` calls target `Reverb/` and `Attenuation/` (`GameplayFactoryTests.cpp:369`, `:372`, `:439`) |

**Corroboration from source:** `GrandpaNight.Build.cs` names `AudioMixer`, `AudioExtensions`,
`SoundGroupsTarget`? no — **`SoundGroupsTarget` = 0 hits**, `Quartz` = **0 hits**, and
`AudioMixerBlueprint` appears only as the *name of this project's own* `GNSpatialDownmix.cpp`.
A C++ caller **could not name a `UMetaSoundSource` today** without first adding a module
dependency. The orphan-ness is structural, not an oversight.

### 1.1 What each asset actually contains — measured, per package

| Asset | Size | Graph nodes in name table | `/Game/…` paths carried | Contract inputs bound |
|---|---|---|---|---|
| `MS_GN_Footstep.uasset` | 54 096 B | `On Play` ×1, `Wave Player` ×1 | `/Game/Audio/SFX/Footstep_WetConcrete_01` | **0 of 3** |
| `MS_GN_Whisper.uasset` | 54 075 B | `On Play` ×1, `Wave Player` ×1 | `/Game/Audio/SFX/Stinger_Whisper` | **0 of 2** |
| `MS_GN_Stinger.uasset` | 54 079 B | `On Play` ×1, `Wave Player` ×1 | `/Game/Audio/SFX/Stinger_Jumpscare` | **0 of 1** |
| `MS_GN_Ambience.uasset` | 48 363 B | `On Play` ×1, `Wave Player` ×1 | `/Game/Audio/SFX/Rain_Bed_Heavy` | **0 of 2** |

Absent from all four, by name-table scan: `Random Get`, `Array Random`, `Modulator`, `Delay`,
`Crossfade`, `Mixer`, `Smooth`, `Envelope Follower`, `Attenuation`, `Occlusion`, `ObjectRef`,
`Trigger Repeat`. **Each is a one-input passthrough: `On Play → Wave Player(one wave)`.**

All seven contract parameter names (`InSurface`, `InThreatState`, `InIntensity`,
`InAggression`, `InVariant`, `InStormIntensity`, `InThreatTension`) score **0 of 651 packages**,
with the §0.2 controls firing in the same run.

**`1 of 6` footstep waves confirmed.** `Content\Audio\SFX\` holds
`Footstep_WetConcrete_01..06`; only `_01` is referenced. The contract's *"Random Get with
no-repeat window ≥3"* (plan `:65`) is **not merely unfinished — it is arithmetically
impossible in a graph holding one wave.** That was the prior lane's best argument and it is
correct.

### 1.2 The "11 contract parameters" number — inherited, wrong, and now traceable

The contract is `Research\audio_execution_plan.md` §2.2, table at **lines 63-68**, read line by
line in this session:

| Row | Parameters | Slot count |
|---|---|---|
| `:65` `MS_Footstep` | `InSurface` Int 0-4 · `InThreatState` Int 0-4 · `InIntensity` Float 0-1 | **3** |
| `:66` `MS_Whisper` | `InThreatState` Int · `InAggression` Float | **2** |
| `:67` `MS_Stinger` | `InVariant` Int (optional override) | **1** |
| `:68` `MS_Ambience` | `InStormIntensity` Float 0-1 · `InThreatTension` Float 0-1 | **2** |

**8 slots, 7 distinct names** (`InThreatState` appears on two rows). The "11" figure matches
nothing in the plan it cites, and it is written into source at **`GNAudioDirector.h:38`**. The
direction of the claim survives; the number does not. (The prior lane reached the same 8/7
figure independently — recorded here as corroboration, not as new work.)

---

## 2. What the footstep emitter plays TODAY — with `file:line`

⛔ **The brief's premise #1 is confirmed, and it retires a prior-lane finding.** The prior
report's §8 "bonus defect" — *"Player footsteps never play… the only caller is the console
command `gn.audio.step`"* — **is now false.** Rebuilt 2026-10-06 (lane W8-1, named in the
source itself at `GNAudioDirector.cpp:1161`).

### 2.1 The live call chain

| Step | `file:line` | What it does |
|---|---|---|
| 1 | `GNAudioDirector.cpp:544` — `EmitPlayerFootsteps();` | called from `Tick`, **last**, after the bed starvation work so the two never contend for the frame |
| 2 | `GNAudioDirector.cpp:1193` — `void UGNAudioDirector::EmitPlayerFootsteps()` | the shipping caller |
| 3 | `GNAudioDirector.cpp:1278` — `Context.Surface = ResolveFootstepSurface(FootLocation);` | the engine's own resolver |
| 4 | `GNAudioDirector.cpp:1364` — `UPhysicalMaterial::DetermineSurfaceType(Hit.PhysMaterial.Get())` | then `SurfaceTypeToFootstepSurface` at `:1383-1389` |
| 5 | `GNAudioDirector.cpp:1291` — `if (!PlaySurfaceStep(Context))` | |
| 6 | `GNAudioDirector.cpp:983` — `bool UGNAudioDirector::PlaySurfaceStep(FGNStepContext&)` | crouch `:1013`, sprint `:1020`, puddle `:1045`, then the variant draw |
| 7 | `GNAudioDirector.cpp:1074` — `Pool[RandStream.RandRange(0, Pool.Num() - 1)]` | **6 variants per surface, drawn from `FootstepVariants`** |
| 8 | `GNAudioDirector.cpp:1105` — `StartClipOnVoice(*Voice, ClipId, …)` | |
| 9 | `GNAudioDirector.cpp:2287` — `FPaths::ConvertRelativePathToFull(FPaths::ProjectDir())`, then `:2291` `case EGNClipLane::Generated: Folder = TEXT("Audio/Generated")` | resolves to a **loose file on disk** |
| 10 | `GNAudioDirector.cpp:2362` — `FFileHelper::LoadFileToArray(Bytes, *WavPath)` → `:2369` `ParsePcmWav(...)` | |
| 11 | `GNAudioDirector.cpp:1821-1822` — `NewObject<UGNFloatProceduralWave>` / `NewObject<USoundWaveProcedural>`; `:1871`/`:1877` `QueueAudio(...)`; `:1896` `Component.SetSound(Voice.Wave)` | **a `USoundWaveProcedural` fed from a loose WAV** |

### 2.2 Runtime proof

`_staging\pie_w9reverb_045626.log:3318` → `:3770`, four `MIXER` lines carrying
`player_steps=0` → **6** → **12** → **23**, with `listener=GNCharacter_0` and
`step_gate=0.20s`:

```
… beds=[rain:Rain_Bed_Heavy@-3.0dB][wind:Wind_Bed_Gusty@-5.0dB][room:Factory_RoomTone@-14.0dB]
   pool=12/12 cached=14/16.28MB spatial=1 ear=0 listener=GNCharacter_0 step_gate=0.20s
   player_steps=23 last_step_surface=EGNSurface::WetConcrete
```

The counter is written by the emitter itself: `GNAudioDirector.cpp:1297` `++PlayerFootstepCount;`
and `:2810` formats `player_steps=%d`.

### 2.3 On disk

`Audio\Generated\` holds **49** loose `.wav`; `Audio\Music\` holds **12**. The footstep set is
**all 18 files** — `Footstep_WetConcrete_01..06`, `Footstep_Gravel_01..06`,
`Footstep_MetalGrate_01..06` — enumerated this session.

### 2.4 ⛔ THE DECISIVE FACT

**`MS_GN_Footstep` is on no live path.** The emitter's variant pool is built at
`GNAudioDirector.cpp:860-883` (`BuildFootstepTable`) as bare `FName` strings —
`"%s_%02d"` at `:880` — resolved by `ClipFilePath` at `:2287-2292` to
`Audio/Generated/<name>.wav`. **No `UObject`, no `UMetaSoundSource`, no `/Game/` path appears
anywhere in that chain.** The engine module does not even link MetaSound (§1).

**All 18 variants are bound and playing. The MetaSound binds 1 and plays nothing.**

**Four load-bearing tests** landed with the rebuild —
`Tests\GNAudioFootstepTests.cpp:341` `FGNFootstepFiresOnPlayerMovementTest`, `:524`
`FGNFootstepRefusesUnknownPawnTest`, `:624` `FGNFootstepRePrimesOnPawnSwapTest`, `:753`
`FGNFootstepSurfaceMappingTest`.

---

## 3. ⛔ THE QUESTION NOBODY ASKED: is the contract still the right contract?

The prior lane priced three options — WIRE / LEAVE / DELETE — and never asked whether the
contract at `audio_execution_plan.md` §2.2 still describes work worth doing. Two independent
lines of evidence say **it does**, and that the four assets are its only surviving physical
form.

### 3.1 ⛔ REFUTATION: "They were never in the plan" is FALSE, and it was cited from the wrong field

Prior lane §5 reason 3:

> *"They were never in the plan. The zone ledger's own field is empty —
> `_staging\build\author_audio_zones_ledger.json` carries `"metasounds": []` on the zone
> table, alongside 9 `"reverbs"` and 4 `"attenuations"`."*

**That field exists — but it is not the plan field, and it is not the only one.** The ledger
has **three** `metasounds` keys, re-read this session:

| Ledger line | Value | What it actually is |
|---|---|---|
| **`:212`** | **`"metasounds": 4,`** immediately followed by **`:213` `"healthy": true,`** | **the plan count — 4 families planned, all 4 healthy** |
| `:232` | `"metasounds": []` — nested inside a `"census": {` block opened at `:214`, alongside `"reverbs": [9 items]` and `"attenuations": [4 items]` | a **pre-stage-3 disk census** — what existed *before* the run built anything. Naturally empty for a first run |
| `:458` | `"metasounds": [` → the full per-family record, `:460` `"name": "MS_GN_Footstep"` … `:490` `"nodes_confirmed": true,` `:491` `"reused": false` | the **build receipt** |

**So the plan says four, the build says four built and four healthy, and the prior lane read
the one field that was empty *because it was a census taken before the work started*.** This
is `AGENTS.md` §2.4's failure mode at full strength: a number that reads as evidence because
it has a filename and a field name attached, with no check of which field it was.

The `:458` receipt also independently confirms what §1.1 measured from bytes — and says so in
the author's own words:

- `:464` `"graph": "built-and-saved:/Game/Audio/MetaSound/MS_GN_Footstep"`
- `:470-471` `"waves_bound": 1, "waves_available": 6`
- `:490` `"nodes_confirmed": true`

### 3.2 The four assets are the ONLY copy of a deferred specification — and it is still live

`_staging\build\author_audio_zones.py` `METASOUNDS` (`:1580-1650`) carries a **`deferred=[…]`
list per family**, authored with `file:line` engine citations. These are not aspirations in a
research note; they are the *next tasks* of the authoring script that produced the four assets.
Measured in full:

| Family | Deferred items recorded in the authoring script (`:1598-1608`, `:1614-1618`, `:1627-1636`, `:1645-1648`) |
|---|---|
| `MS_GN_Footstep` | Gravel + MetalGrate as two more assets — *"This needs NO new node work — it is three copies of the graph this stage now builds"* (`:1599-1602`). And per-variant pitch/level variation (`:1604-1607`) |
| `MS_GN_Whisper` | route the 4 voice lines through the graph so a whisper inherits its attenuation + reverb send (`:1615-1616`); random pitch per repeat (`:1617-1618`) |
| `MS_GN_Stinger` | **one graph per stinger** — *"four more `BuildToAsset` calls of the shape this stage already makes. **Cheapest real audio improvement available in this project**"* (`:1628-1633`); a gain Ramp to duck the music bed (`:1634-1635`) |
| `MS_GN_Ambience` | blend the 4 beds on an `Exteriority` parameter so one ambience asset serves all four levels (`:1646-1647`); LFO on wind gain for gusting (`:1648`) |

⛔ **Two of these are now demonstrably NOT superseded, and one of them is a live defect the
project has already recorded elsewhere:**

1. **`MS_GN_Stinger` deferred item (`:1628-1633`) is unmet and unmeetable by the director.**
   The director's `BuildStateMix` (`:584-645`) fires **one** `StingerId` per threat state —
   `Stinger_Approach` at `:606`, `Stinger_Whisper` at `:617`, `Stinger_Jumpscare` at `:630`,
   and `NAME_None` for `Retreat` at `:563`. A per-stinger attenuation and reverb send does
   **not exist** anywhere in that path. The four `Stinger_*` waves are on disk (all four named
   at `:288-291` of the registry) and **the graph that would give each its own send was built
   once, for `Stinger_Jumpscare`, and abandoned.**
2. **`MS_GN_Ambience` deferred item (`:1646-1647`) is unmet, and the director's substitute is a
   hardcoded switch.** The plan asks for a blended bed on an `Exteriority` parameter across all
   four levels. The director instead has a `switch` over threat state with fixed gains per
   state — `:590-641`, and **no level-awareness at all.** `Wander` and `Retreat` both play
   `Park_Ambience`, so the factory and the house get the same rain.
3. **Occlusion is `bEnableOcclusion = false` in the director** — `:2139` (2D path) and `:2149`
   (spatial path), with the reason written at `:1437-1444`: *"there is no occlusion path in
   this project's code to call … So this is DISTANCE-aware … but not occlusion-aware."* The
   plan `:66` wanted the whisper *"spatialized point source in-engine (attenuation + occlusion
   applies)."*

⛔ **Note carefully what (3) is NOT evidence of.** The brief offered "occlusion explicitly
disabled" as part of the orphan indictment. It is the opposite: it is evidence that the
*substitute* is also incomplete. Disabling occlusion does not retire the requirement; it
records that neither the MetaSound nor the director currently satisfies it.

### 3.3 ⛔ REFUTATION of the WIRE price: the pipeline objection is no longer a pipeline

The prior lane priced WIRE at *"weeks of work, and it touches the one audio subsystem that is
currently green and proven playing,"* on the grounds that
`ClipFilePath` (`:2041-2046` in that report) resolves every id to a loose file and *"a
`/Game/` path would resolve to nothing at runtime."*

**That is a solved problem, and its own source says so.** The current source carries the fix
at `GNAudioDirector.cpp:2262`:

> `// there is no pak and no /Game/ mount for Audio/Generated, so a /Game/ path`

— and the project shipped cooked audio anyway. `Content\Audio\SFX\` **49** +
`Music\` **12** `.uasset` **are** imported, playable, and the prior lane itself measured them
at `SoundWave` = **126 packages** in §0.2. So a `USoundBase`-accepting path is a matter of
branching in `StartClipOnVoice`, **not** of building a cook policy from nothing. The WIRE price
quoted on 10-05 was **overstated**, and quoting it is what made DELETE look cheap.

### 3.4 The decision

**SUPERSEDED as *implementations*. DEFERRED as a *specification*. Both, and the split is clean:**

| | Verdict | Evidence |
|---|---|---|
| The four **graphs as authored** (1-input passthrough, 0 of 8 slots, 1 of 6 waves) | **SUPERSEDED** — dead weight, and actively misleading, because `MS_GN_Ambience` reads as "plays `Rain_Bed_Heavy`" and so looks like ambience while the director's real crossfade is 300 lines of `switch` at `:584-645` | §1.1, §3.3 |
| The **plan** they embody (per-stinger sends, level-aware ambience blending, voice-through-graph, wet-layer footsteps) | **DEFERRED — still unmet, still worth doing, and authored with engine citations** | §3.2, items 1-3 |

⛔ **Therefore: `DELETE` is the wrong instrument, and so is `LEAVE`.**

- **`DELETE` destroys a specification** whose only physical carrier is four files whose
  deferred-task lists carry `file:line` engine citations (`author_audio_zones.py:1598-1648`).
  The prior lane's "It does not create the condition" argument (§4) is sound about *blast
  radius* and irrelevant to *provenance*.
- **`LEAVE` preserves the lie** the prior lane identified: four `MetaSoundSource` packages in
  a folder, bind no contract parameter, and the next reader re-runs this entire audit.

**The third option, which neither lane priced: keep the four files, and fix the three things
that make them look un-run.** That is §4 and §5.

---

## 4. The doc fix — exact wording, produced here, NOT applied

⛔ **`GNAudioDirector.h` is owned by another lane. Nothing was edited. This section is the
wording for them to apply.**

### 4.1 ⛔ The brief's premise about `:29` is stale — and the phrase does not exist

Prior lane already recorded this and it re-confirms this session: a line-hit scan of all 84
`Source/**` files finds

- `MetaSound` → **2 hits**: `GNAudioDirector.h:35` and `:37`
- `MS_GN_` → **1 hit**: `GNAudioDirector.h:37`
- **both inside the retraction comment block**, `git blame` → `79800e6` (2026-10-04)

`GNAudioDirector.h:29` reads `// attenuation curves), while THIS subsystem decodes loose PCM
at runtime and never` — it does **not** contain the phrase. **"The MetaSound families" occurs
0 times as a live claim anywhere in `Source`.** The misleading comment was already cut on
10-04. A wrong `file:line` reading as evidence is `AGENTS.md` §2.4's signature failure.

### 4.2 What is still wrong at `:35-41`, and the replacement block

Two defects remain in that block, and only one is the number:

**Defect A — "11" should be 8 slots.** §1.2. **`GNAudioDirector.h:38`**

**Defect B — ⛔ NEW, and it is the one that matters.** The retraction is *now half-true*, and
its half-truth is the dangerous part. It says the four assets *"are ORPHANS"* and stops. It
does not say **why they exist** — that they are the plan's only carrier, that the authoring
script recorded concrete deferred tasks against them with engine citations, and that two of
those tasks are still unmet. A reader who takes `:35-41` at face value concludes "these were
mistakes, delete them," which is the exact wrong conclusion, and it is reached from an
*accurate* comment. **This is what deletes a specification.**

**REPLACE `GNAudioDirector.h:35-41` in full with:**

```cpp
// ? "the MetaSound families" WAS ITSELF THE FICTION, and it was cut rather than
// corrected on 2026-10-04 because it invented a consumer that does not exist.
//
// These four are ORPHANS in the strict sense and that part is measured, not
// argued - re-measured 2026-10-06 with every instrument proven on a positive
// control in the same run (see Research/metasound_orphan_redecision_2026-10-06.md):
//   * 0 C++ refs - and this module does not link MetaSound at all, so a caller
//     could not name a UMetaSoundSource without adding the dependency.
//   * 0 refs from the 4 .umap files and 0 from the other 647 packages, on a
//     word-boundary referencer scan whose control (BP_Threat -> 4 maps) fires.
//   * 0 refs in Config/*.ini, 0 in the 38-editor logs, 0 of the 22 test files.
//
// BUT "orphan" is not "wrong", and reading this block as a delete instruction
// would destroy a specification. They are the only physical carrier of a plan
// that recorded them 4/4 healthy (author_audio_zones_ledger.json:212-213), and
// the authoring script carries a per-family `deferred=[...]` list against each
// one with file:line engine citations - author_audio_zones.py:1598-1648.
//
// Two of those deferred items are STILL UNMET and are not superseded by this
// director:
//   * MS_GN_Stinger - one graph per stinger, so each carries its own attenuation
//     and reverb send. The four Stinger_* waves are all on disk (registry
//     :288-291) but BuildStateMix (:584-645) fires exactly ONE StingerId per
//     threat state, so a per-stinger send does not exist. (script :1628-1633)
//   * MS_GN_Ambience - blend the beds on a level/exteriority parameter. The
//     substitute is a switch over THREAT state with fixed gains and no level
//     awareness at all: Wander and Retreat both play Park_Ambience (:590, :638),
//     so the factory and the house get the park's rain. (script :1646-1647)
// Occlusion is unmet on BOTH paths, not just the MetaSound one: bEnableOcclusion
// is false at :2139 and :2149, and :1437-1444 says why.
//
// The graphs AS AUTHORED are superseded - each is a one-input passthrough
// (On Play -> Wave Player, 1 wave), binding 0 of the 8 contract parameter slots
// in audio_execution_plan.md:63-68 and 1 of the 6 WetConcrete footstep waves.
// "11 contract parameters" was the figure here until 2026-10-06 and it matched
// nothing in the plan it cited; 8 slots / 7 distinct names is the re-derived
// figure. The plan's "Random Get with no-repeat window >=3" (:65) is not
// unfinished in MS_GN_Footstep, it is arithmetically impossible in a graph that
// holds one wave.
//
// The footstep bus itself is live and needs none of this: Tick:544 ->
// EmitPlayerFootsteps:1193 -> PlaySurfaceStep:983 -> StartClipOnVoice:1105 ->
// a loose Audio/Generated/*.wav -> USoundWaveProcedural, drawing all 6 variants
// per surface from FootstepVariants (:880, :1074). Runtime receipt:
// _staging/pie_w9reverb_045626.log:3318-3770, player_steps 0 -> 6 -> 12 -> 23.
//
// VERDICT 2026-10-06: KEEP all four, do not wire them yet, do not delete them.
// Re-open when the per-stinger sends or the level-aware ambience blend is
// actually scheduled - at which point MS_GN_Stinger is the cheapest real audio
// improvement in the project, per the authoring script's own words (:1632-1633).
```

### 4.3 `GNAudioDirector.h:22` — the "74 vs 78" discrepancy, and why it must NOT be "fixed"

`:22` reads `holds 74 .uasset: 49 in SFX/ and 12 in Music/ … plus 9 UReverbEffect in Reverb/
and 4 USoundAttenuation in Attenuation/` — and `49 + 12 + 9 + 4 = 74`, against a measured
`Content/Audio` total of **78**. **The four missing are precisely the MetaSounds.**

⛔ **The prior lane recommended leaving `:22` alone so that DELETE would make it true. Under
this lane's verdict — keep the four — `:22` stays false, and it must be corrected instead.**

**`GNAudioDirector.h:22` replacement:**

```cpp
//     holds 78 .uasset: 49 in SFX/ and 12 in Music/ - those 61 are the imported
```

…and the sentence's own arithmetic becomes 78, with `MetaSound/` named as the fourth folder.
**Pick one sequence and do not run both:** correcting `:22` to 78 and *then* deleting the four
would leave the header wrong in the other direction.

---

## 5. If a future lane still wants them gone — the exact list, and who owns it

⛔ **Deletion is a `.uasset` write.** `Content/**` is outside a documentation lane's ownership,
and per `AGENTS.md` §2.1 the editor lane owns `Content/` in any given wave. This lane deletes
nothing and recommends against deleting these four.

```
E:\GNight\Content\Audio\MetaSound\MS_GN_Ambience.uasset    48 363 B
E:\GNight\Content\Audio\MetaSound\MS_GN_Footstep.uasset    54 096 B
E:\GNight\Content\Audio\MetaSound\MS_GN_Stinger.uasset     54 079 B
E:\GNight\Content\Audio\MetaSound\MS_GN_Whisper.uasset     54 075 B
```

All four are **tracked in git** (`git ls-files -- Content/Audio/MetaSound/` returns all four),
committed in `4d5cb5e` *"Wave 19: audio authoring runs CLEAN, 0 failures"* (2026-09-29), **not
gitignored** (`git check-ignore -v` exits 1), and the working tree is **clean** for that path
(`git status --porcelain -- Content/Audio/MetaSound/` prints nothing). So deletion is fully
reversible: `git checkout 4d5cb5e -- Content/Audio/MetaSound/`.

**If deletion is ever taken, it must be taken in the Content Browser, not by file deletion** —
`_staging/build/author_audio_zones.py:357-359` records that `delete_asset` leaves the object
resident, and §3.2's four deferred lists would go with it. **A `git rm` deletes the plan's only
carrier and is the one variant of this that is not obviously reversible to the next reader,
because the ledger would still read `"healthy": true`.**

---

## 6. Corrections owed to the committed prior lane

`Research/metasound_orphans_decision_2026-10-05.md` is **already committed** and this lane does
not own it. Its reusable findings and its three refuted claims, so no one inherits the wrong ones:

| Prior lane claim | Status after this session |
|---|---|
| 4 MetaSounds are orphans (0 C++ / config / level / asset / runtime) | ✅ **CONFIRMED**, re-measured with new controls |
| Each is a one-input passthrough, 0 of 8 slots, 1 of 6 waves | ✅ **CONFIRMED** independently |
| "11 contract parameters" is wrong; it is 8 slots / 7 names | ✅ **CONFIRMED** independently |
| `GNAudioDirector.h:29` / "the MetaSound families" already fixed, `:29` stale | ✅ **CONFIRMED** — 0 live occurrences, both hits inside the retraction |
| **"They were never in the plan" — from `"metasounds": []`** | ⛔ **REFUTED.** That field is `:232`, a **pre-stage-3 census**. The plan field is `:212` `"metasounds": 4` with `:213` `"healthy": true` |
| **"Player footsteps never play; only the console command calls it"** | ⛔ **SUPERSEDED.** Live since 2026-10-06: `Tick:544` → `EmitPlayerFootsteps:1193`, `player_steps 0→6→12→23` at `_staging/pie_w9reverb_045626.log:3318-3770` |
| **WIRE costs "weeks" and needs a project-scale cook/pak decision** | ⛔ **OVERSTATED.** 61 audio `.uasset` are imported and live; the source's own `:2262` note shows the loose-WAV constraint was solved |
| ⛔ **`Select-String -AllMatches` returns empty `.Matches` on present text** | ⛔ **DID NOT REPRODUCE** in 3 forms. The `Measure-Object -Line` gap of 32 **did** reproduce exactly. Recommend the `AGENTS.md` §2.4 entry be narrowed to the one that still holds |
| DELETE recommended | ⛔ **REVERSED by this lane** → KEEP. The orphan finding stands; the action does not follow from it |

---

## 7. What the next lane should not re-derive

1. **A `.uasset` names itself.** Any "is this referenced?" query must subtract self-references
   by **full path**, not base name — `Content\Audio_Lossy\SFX\` holds a second package per name.
   Getting that wrong reported all 61 audio assets as self-referenced once already.
2. **Substring names manufacture references.** `Distant_Thunder` is a proper prefix of
   `Distant_Thunder_Close`. Word-boundary regex is mandatory.
3. **A byte scan is an UPPER BOUND.** Name tables keep every name ever referenced
   (`MovieSceneCameraCutTrack`). Sound for **absence**, unsound for **liveness**.
4. **`ReadAllLines`, never `Measure-Object -Line`** — 919 vs 887 on `DefaultEngine.ini`, gap 32,
   reproduced this session.
5. **A zero without a positive control in the same run is not a result.** `player_steps` = 0
   across all 38 `Saved\Logs` and **118** across `_staging`. Same string, same day. The `Saved`
   corpus simply predates the field. Reporting the `Saved` zero would have manufactured a
   finding out of a stale directory.
6. **A ledger has more than one field of the same name.** `author_audio_zones_ledger.json`
   carries `metasounds` three times: plan count `:212`, pre-build census `:232`, build receipt
   `:458`. **The one that was empty was empty because it was measured before the work ran.**
7. **A deferred task list inside the authoring script outranks a research note's summary of
   it.** `author_audio_zones.py:1598-1648` carries the real plan, with engine `file:line`
   citations, and it is not summarised anywhere else.

---

## 8. Verdict

| Question | Answer | Confidence |
|---|---|---|
| Are the four MetaSounds still orphans? | **Yes** — 0 C++, 0 config, 0 level, 0 asset-to-asset, 0 runtime. Module does not even link MetaSound | **HIGH**, 5 instruments, all controlled in-run |
| What does the footstep emitter play today? | **A loose `Audio/Generated/*.wav` → `USoundWaveProcedural`/`UGNFloatProceduralWave` → `UAudioComponent`.** `Tick:544` → `EmitPlayerFootsteps:1193` → `PlaySurfaceStep:983` → `StartClipOnVoice:1105`. **No `UObject` on the path** | **HIGH** — source chain + `player_steps 0→6→12→23` at `_staging\pie_w9reverb_045626.log:3318-3770` |
| Is `MS_GN_Footstep` on any live path? | **No.** All 18 loose variants are bound and playing; the MetaSound binds 1 and plays nothing | **HIGH**, both directions measured |
| ⛔ **Is the violated contract still the right contract?** | **YES — it is deferred work, not superseded work.** The plan records them **4/4 healthy** (`author_audio_zones_ledger.json:212-213`), the authoring script holds per-family `deferred=[…]` lists with engine `file:line` citations (`author_audio_zones.py:1598-1648`), and **two of those items are still unmet** — per-stinger sends (`:1628-1633`) and level-aware ambience blending (`:1646-1647`) | **HIGH** — the refutation is of the prior lane's cited premise, and it is a citation-level fact in a committed ledger |
| **VERDICT** | **KEEP all four.** The *graphs as authored* are superseded and should stop being described as a playback family; the *plan* is deferred and these files are its only carrier. **Do not delete.** | **HIGH** |
| Is `GNAudioDirector.h:29` misleading? | **No — the phrase does not exist there or anywhere as a live claim.** `:29` is unrelated text; both `MetaSound` hits are inside the 10-04 retraction | **HIGH**, line-hit scan + `git blame` |
| Is anything still wrong in that header? | **Yes, two things:** `:38`'s "11" should read 8 slots; and the retraction is **half-true without saying why the assets exist** — §4.2 gives the full replacement block. **Not applied** — `Source/**` is not this lane's | **HIGH** |
| Doc-count consequence of KEEP | `Content/Audio` stays **78**, `Content/` stays **647** `.uasset`. **`GNAudioDirector.h:22` stays false and must be corrected 74 → 78** — the prior lane deferred this on the assumption of deletion | **HIGH**, re-measured this session |

---

*Lane W13-8, 2026-10-06. READ-ONLY. No asset, level, config or source file was modified;
nothing was deleted; no build and no editor run. The only file written is this one. Every
`file:line` above was produced by a command run in this session, and every absence was
preceded by a positive control on the same corpus in the same run.*