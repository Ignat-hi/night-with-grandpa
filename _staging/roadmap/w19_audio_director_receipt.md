# w19 — audio-director lane receipt

**Lane:** `audio-director` (SOURCE lane — no editor, no UBT, no MCP, no commit/push).
**Date:** 2026-12-09/10. **Branch:** main, working tree.
⛔ **Nothing in this receipt has been compiled or run.** This lane wrote source and tests; the
gate lane's build is the first compiler to see it. Everything below is either (a) measured with a
command run in this session, or (b) explicitly marked `UNVERIFIED — gate build`.
All line numbers below are the **released snapshot** (2026-12-10, after the pre-release cleanup
described at the end); the files are declared final.

Owned paths written (the only files touched):

| File | What changed |
|---|---|
| `Source/GrandpaNight/GNAudioDirector.h` | MetaSound API + `EGNMetaSoundFamily` / `FGNMetaSoundParams`, private probe/start seams, D5 doc updates |
| `Source/GrandpaNight/GNAudioDirector.cpp` | MetaSound seam + 2 call sites; D5, D6, D7 fixes |
| `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp` | 8 new tests (`GrandpaNight.MetaSound.*`, `GrandpaNight.Audio.*`), existing tests untouched |
| `_staging/roadmap/w19_audio_director_receipt.md` | this file |

Not touched: `GNAudioPlayMap.*` (no call site was needed there), `GrandpaNightGameMode.*`,
`GNSpatialDownmix.*` (D2/D3 are a parallel lane's), `Config/`, `Intermediate/`, `Build.cs`.

---

## JOB 1 — the MetaSound seam (owner ruling #8: WIRE, per `design_metasound.md`)

### Contract

8 parameter SLOTS over 7 DISTINCT names, from `Research/audio_execution_plan.md:63-68`
(`InThreatState` appears on both the footstep and the whisper rows). Encoded as
compile-time tables at `GNAudioDirector.cpp:455` (`FGNMetaSoundContractSlot`,
`FGNMetaSoundFamilyDef`, `GMetaSoundFamilyDefs` at `:523-529`; the four contracts at
`:499-521`):

| Family | Asset | Contract slots |
|---|---|---|
| Footstep | `MS_GN_Footstep` | `InSurface` int, `InThreatState` int, `InIntensity` float |
| Whisper | `MS_GN_Whisper` | `InThreatState` int, `InAggression` float |
| Stinger | `MS_GN_Stinger` | `InVariant` int (optional) |
| Ambience | `MS_GN_Ambience` | `InStormIntensity` float, `InThreatTension` float |

Four `static_assert`s at `:565-568` pin the table to the enum ordinals, and
`GNDirectorPrivate::MetaSoundDef` (`:570-575`) clamps instead of `check()`-ing so a bad enum in
a Shipping build cannot index past the table.

### Mechanism (link-safe — no `MetasoundEngine` dependency)

This module cannot name `UMetaSoundSource`/`Metasound::Frontend` types without adding
`MetasoundEngine` to `Build.cs` (not this lane's file), so the seam uses only Engine-level API:

1. **Load:** `LoadObject<USoundBase>(nullptr, "/Game/Audio/MetaSound/<Name>.<Name>")`
   (`GNAudioDirector.cpp:2007`).
2. **Class gate:** `Asset->GetClass()->GetName() == TEXT("MetaSoundSource")` (`:2021-2027`) —
   anything else under that path (SoundWave, SoundCue, redirector) is refused with a Warning
   (`:2024`) rather than sent parameter writes it has no graph for.
3. **Probe:** one typed `FAudioParameter` per contract slot through
   `USoundBase::IsParameterValid` — the Engine-level virtual (`SoundBase.h:400`, verified this
   session), overridden by `UMetaSoundSource` (`MetasoundSource.cpp:1583`, type check at
   `:1601`) to read the loaded document's declared inputs and their data types. Works without
   an audio device; one probe per asset per epoch, cached including the negative answer
   (`:1991-1997`).
4. **Write before Play:** `ApplyMetaSoundParams` (`:2075-2124`) writes only the names the probe
   found present, before `Component.Play(0.0f)` (`:2178-2181`); the pre-Play write lands in
   `UAudioComponent::InstanceParameters` (`GetInstanceParameters`, `AudioComponent.h:893`),
   which `PlayInternal` copies into the start request (`AudioComponent.cpp:932`). Writes are
   keyed by ASSET NAME (not family), because the per-stinger assets and the family assets are
   probed separately and may declare different inputs.

### API (`GNAudioDirector.h:808-875`)

`PlayMetaSoundFamily(Family, Params, VolumeDb, Pitch, bDry2D, WorldLocation, FalloffCm, Role)`
plays one family through the shared one-shot ring, reusing the file's existing gain carriers
(ear-mode offset, music trim) and spatial attenuation. `MetaSoundAssetName` (`:829`),
`MetaSoundContractNames` (`:836`), `SplitMetaSoundContract` (`:843`),
`IsMetaSoundFamilyUsable` (`:852`), `FootstepMetaSoundIntensity` (`:855`),
`MetaSoundRouteForClip` (`:862`), `ParsePcmWavBytes` (`:874`) are static and testable
headlessly; `ForceMetaSoundMissingForTesting` (`:865`) is the seam's deterministic negative
control.

### Activation policy (safe degradation, by design)

- **Footstep and Ambience are CONTRACT-gated** (`GNAudioDirector.cpp:1912-1919`): zero declared
  contract names today means the loose-WAV path stays. Wiring the measured zero-input
  passthroughs into the per-step path would spin up a graph per step for zero audible change —
  `design_metasound.md` §5.4 names that as a non-goal.
- **Whisper and Stinger are ASSET-gated** (`:1906-1911`): one asset per stinger IS their design
  (§3.2); a zero-input graph that binds its wave is the designed shape and plays.

### Call sites (both inside owned files)

1. **Footstep** — `PlaySurfaceStep`, `GNAudioDirector.cpp:1472-1500` (branch at `:1487`),
   before `AcquireOneShotVoice`. Fills `InSurface` with the POST-PUDDLE surface ordinal,
   `InThreatState` with the director's pinned ordinal, `InIntensity` from
   `FootstepMetaSoundIntensity` (crouch 0.0 / walk 0.5 / sprint 1.0, sprint wins — `:1924-1935`).
   With today's graph this branch is not taken and the loose WAV plays exactly as shipped.
2. **Stinger/Whisper route** — `PlayOneShot`, `GNAudioDirector.cpp:2264-2302` (branch at
   `:2277`). The route table (`:553-559`) maps the four registered stinger clips
   (`Stinger_Approach|Death|Jumpscare|Whisper`, registered at `:368-371`) to the four
   per-stinger assets authored 2026-12-09
   (`Content/Audio/MetaSound/MS_GN_Stinger_*.uasset`, listed this session, 54 101–54 129 B
   each). A route that fails to resolve falls back to the family asset; a clip with no row
   skips the branch and keeps its shipped loose play.
   ⚠ Because this branch lives in `PlayOneShot`, **no `GrandpaNightGameMode.*` edit is owed**:
   the GameMode's jumpscare call `Audio->PlayOneShot(JumpscareStingerClip, JumpscareStingerGainDb)`
   (`GrandpaNightGameMode.cpp:3648`, clip id at `:94`) routes automatically. If a future site
   ever needs the family path directly, it is one call to `PlayMetaSoundFamily`.

### Ambience — deliberately not wired

`design_metasound.md:262-278` (§3.3) rules it a **replacement** of the 300-line crossfade bed
path, values need an owner decision, and it must not ride the same wave as the stinger work.
This lane keeps it contract-gated and adds no call site.

### Degradation contract

`false` from `PlayMetaSoundFamily` (and the call-site branches) means "keep your loose-WAV
branch" — a missing asset, a non-MetaSound class, an unauthored contract-gated graph, or a
forced-missing test flag all return false. Missing assets log ONE `Log` line per asset per
epoch (`:1979-1988`, `:2010-2014`) — no per-footstep spam. No cook/config change was made:
`Config/DefaultGame.ini:144-146` still excludes `/Game/Audio/MetaSound` from the cook, which
makes the missing path the NORMAL packaged answer until the graph lane revisits it (owner
ruling #8's stated follow-up).

### A defect this audit caught before the gate build

The five `family=` log fields originally printed `MetaSoundAssetName(Family)`, i.e.
`family=MS_GN_Footstep` while three tests assert `family=Footstep`. Fixed at all five sites
(`GNAudioDirector.cpp:1985`, `:2011`, `:2024`, `:2068`, `:2193`) to
`GNDirectorPrivate::MetaSoundDef(Family).FamilyName`. Without this the new tests would have
gone red on a log string, not on behaviour.

---

## JOB 2 — director-side audit defects (D5, D6, D7)

### D5 — a live music one-shot was not re-levelled when the trim moved

- `RefreshPlayerMusicTrim` (`GNAudioDirector.cpp:2735-2757`): after the bed crossfade walk, the
  one-shot ring is walked too, MUSIC role only (`PlayerRoleTrimDb` is music-only by design — a
  trim that moved footsteps would rescale the whole mix). No ring slot is a retiring one, so
  `ShouldRelevelLiveVoice(..., false)` is the right predicate.
- `ReapplyEarModeToLiveVoices` (`:2893-2904`): the same ring walk, re-aiming filter and gain on
  every live ring voice; the role decides the delta (0.0 for footsteps, so a footstep slot gets
  the filter write only).
- Compatibility with the existing D1 test (`Tests/GNAudioDirectorTests.cpp:3808`
  `MusicTrimSkipsTheRetiringBed`): that test asserts `releveled == 1` with the ring EMPTY and
  the music crossfade occupied, so the added loop contributes 0 there and the assertion holds
  unmodified.

### D6 — the director's WAV parser lacked three guards the voice parser has

`GNDirectorPrivate::ParsePcmWav` (`GNAudioDirector.cpp:144-…`; voice parser read this session
at `GNVoiceSubsystem.cpp:143-146` pad, `:153-156` short fmt, `:186-192` BlockAlign):

1. **Odd-chunk pad skip** (`GNAudioDirector.cpp:207-210`) — one pad byte after an odd-sized
   chunk, `P < End` bounded. Without it an odd `JUNK`/`LIST` before `data` desynchronised the
   walk and the file was refused as "unreadable".
2. **Short fmt refusal** (`:218-221`) — `ChunkSize < 16` refuses instead of reading 16 field
   bytes past the declaration.
3. **BlockAlign vs Channels × BytesPerSample** (`:251-254`) — a lying stride would play as noise
   at the wrong pitch through every downstream frame split.

Measured this session: all shipped content still parses — **146 WAVs accepted, 0 refused**
(`Audio/Generated` 90, top-level `Audio/Music` 12, `Audio/Voice` 44; python re-implementation of
the new guard logic). The old comment's inherited "all 61 have 36-byte fmt and even data sizes"
was wrong on both counts and is corrected in place: every one of the 102 clip-lane WAVs carries
a **16-byte fmt**; the only two odd-sized chunks (`Footstep_StandingWater_01/02` under
`SFX_Batch2/_master24`) are `data` chunks that END their file, so the pad skip is latent — not
load-bearing — on today's content.

### D7 — two entry points skipped `SyncMixWorld`

`PlayEndoOneShot` (`GNAudioDirector.cpp:2317-2328`) and `PlayMusicOneShot` (`:2579-2586`) now
open with `if (!SyncMixWorld()) { return false; }`, like every other play entry point. The first
play in a fresh world therefore logs the level-travel line and starts into the mix it belongs
to, instead of resolving the world without synchronising the mix.

---

## JOB 3 — tests (all in `Tests/GNAudioDirectorTests.cpp`, each with a SABOTAGE recipe)

| # | Test | Automation name at line | Sabotage (one line in the comment) |
|---|---|---|---|
| 1 | `GrandpaNight.MetaSound.ContractMapping` | 3959 | delete a contract row → slot count 7 / name count 6 → red |
| 2 | `GrandpaNight.MetaSound.StingerPlaysThroughTheSeam` | 4095 | make `PlayMetaSoundFamily` return false → red; also asserts the probe line `family=Stinger asset='MS_GN_Stinger' usable=1`, a world component holding the asset, and `GetInstanceParameters().Num()==0` (nothing written to a zero-input graph) |
| 3 | `GrandpaNight.MetaSound.MissingAssetFallsBackAndLogsOnce` | 4176 | drop the `!State.bResolved` guard → two plays log two lines → red |
| 4 | `GrandpaNight.MetaSound.FootstepKeepsTheLoosePath` | 4235 | make the footstep MetaSound branch `return false` instead of falling through → red; asserts one `SoundWaveProcedural` played and exactly one `family=Footstep` missing line |
| 5 | `GrandpaNight.Audio.PcmParser.MalformedChunkTables` | 4305 | one per guard, below |
| 6 | `GrandpaNight.Audio.MusicOneShotFollowsTheTrim` | 4483 | delete the ring loop from `RefreshPlayerMusicTrim` → `releveled=0` → red |
| 7 | `GrandpaNight.Audio.EarModeReaimsTheOneShotRing` | 4549 | delete the ring loop from `ReapplyEarModeToLiveVoices` → flip re-aims no ring voice → red |
| 8 | `GrandpaNight.Audio.OneShotEntryPointsSyncTheMixWorld` | 4615 | revert either entry point to `ResolveWorld()` → no travel line in a fresh world → red |

**Expected new-test count: +8** (four `GrandpaNight.MetaSound.*`, four `GrandpaNight.Audio.*`;
no existing test removed or renamed).

### Test 5 verified load-bearing by simulation, not assumed

A python re-implementation of the parser's walk (old vs new) was run on the crafted inputs:

| Crafted file | Old logic | New logic |
|---|---|---|
| positive control (stereo/48k/16, 32 data bytes) | parses | parses |
| BlockAlign lie (mono, BlockAlign=4) | parses | **refused** |
| short fmt 12-byte declaration | parses | **refused** |
| odd `JUNK` (size 3 + pad) before fmt | cannot find `data` → refused | parses |

⛔ The short-fmt crafted case was **rewritten during this audit**: at `FmtChunkSize=10` the
old walk desynchronises into a lying chunk size and refuses for the WRONG reason, so deleting
the guard would not have flipped the assertion. The builder now emits only the declared bytes
and re-emits the undelivered tail as a **zero-size unknown chunk**, so `FmtChunkSize=12` gives a
deterministic flip (measured above). The comments at `:4313-4318` and `:4450-4459` state this.

⛔ Also corrected in the same pass: the test-builder byte writes now use `static_cast<uint8>`
so a `/W4` narrowing warning cannot fire.

---

## Team-lead diagnostics pass (pre-release, 2026-12-10)

Three real items relayed by the team-lead from live clangd diagnostics, all fixed before release:

1. **`RawSampleRate` unused** (formerly `GNAudioDirector.cpp:179`) — the two-pass parser
   refactor left it declared and never read; removed. `RawChannels` is still read (24-bit frame
   split at `:294`/`:300`), so only the sample-rate variable went.
2. **Stale binaural claim** (`GNAudioDirector.cpp:605-620`) — the output-stage comment asserted
   this module was "the only place in the audio path that can deliver" binaural or the
   crossover. Replaced with the audio-spatial lane's measured truth: the stage never processes a
   sample on this host (the engine slaves every submix width to the endpoint's,
   `AudioMixerSubmix.cpp:473/:487/:1350`, block fill `:1589-1590/:1938` — pointers re-verified
   this session), the project's real binaural layer is Resonance Audio
   (`Config/DefaultEngine.ini:29`), and the stage stays attached as the diagnostic seam and the
   only code that would fold a genuinely wider submix. Status of record: `GNSpatialDownmix.h:3-26`.
3. **`bFoundMixerLine` unused** (`Tests/GNAudioDirectorTests.cpp`, pre-existing, formerly
   `:2535`) — declared and never read; removed, behaviour-neutral.

**Stale, not fixed (verified present, no action):** the report of unqualified
`FGNScopedLogCapture` / `FGNTestWorld` at tests ~4595-4616 was a stale snapshot — every one of
the eight w19 `RunTest` bodies carries `using namespace GNAudioTestPrivate;` (verified by grep
after the fixes), and the `Settings_SetEarModeCleanup` item had already vanished from the
snapshot the lead cited. Line 99/110 `missing_type_specifier` is the known stale-UHT cascade.

**Reported to the spatial lane, not edited here:** `GNSpatialDownmix.h:3-26` cites
`Config/DefaultEngine.ini:24` for `SpatializationPlugin=Resonance Audio`; the measured line is
`:29`.

---

## Proven vs UNVERIFIED

**Proven this session (commands run here):**
- Contract arithmetic 8 slots / 7 names matches the table the tests assert (read from source).
- Engine API line numbers re-verified in `E:\fortnite\UE_5.9`: `SoundBase.h:400`,
  `MetasoundSource.cpp:1583`/`:1601`, `AudioComponent.h:893`, `AudioComponent.cpp:932`/`:364`,
  `AudioMixerSubmix.cpp:473`/`:487`/`:1350`/`:1589-1590`/`:1938`.
- `Config/DefaultEngine.ini:29` `SpatializationPlugin=Resonance Audio`.
- Voice-parser guard citations `GNVoiceSubsystem.cpp:143-146`, `:153-156`, `:186-192`.
- Shipped-content acceptance: 146 WAVs, 0 refused by the new parser guards.
- Parser old-vs-new behaviour on all four crafted cases (table above).
- The MetaSound assets on disk: 8 `.uasset` including the four `MS_GN_Stinger_*` (2026-12-09).
- The GameMode jumpscare call site (`GrandpaNightGameMode.cpp:3648`, `:94`) that routes through
  `PlayOneShot` with no edit.
- No non-ASCII encoding risk introduced: HEAD versions of these files already carry 473/625
  non-ASCII bytes (UTF-8, no BOM) and compile.

**UNVERIFIED — gate build is the first compiler:**
- Compilation of every file here (no build was run, by rule). clangd diagnostics referencing
  `FID_*_PROLOG` / `UCFS_FChecker` are stale-UHT cascade from other lanes, not chased.
- That `LoadObject` of `/Game/Audio/MetaSound/MS_GN_*` succeeds inside the automation process.
  If the Metasound plugin/module is not loaded there, tests 2, 3 and the route are red — that is
  a real signal about the seam's runtime, not a test bug, and it must be read as such.
- That the per-stinger assets' class name is `MetaSoundSource` at runtime (they were authored
  by the w18 editor lane; only the file names were measured here).
- Audible effect. The arguments are set before Play and the probe is document-based, but whether
  a graph USES them needs W11 graph authoring and a PIE listen (`design_metasound.md` §5.2).
- Whether `GetInstanceParameters().Num()==0` holds exactly, i.e. that no other path writes
  instance parameters on a pooled component before the assertion reads it.

**Known residual risks for the gate lane:**
- `ApplyMetaSoundParams` is keyed by asset name; if a probe is skipped for an asset (e.g. the
  family fallback), the write list for that asset is the one from its own probe — by design.
- Test 7 plays `Distant_Thunder_Close` (Generated lane, registry `GNAudioDirector.cpp:384`);
  its duration is irrelevant because no tick occurs between play and flip.

## What this lane did NOT do

No build, no editor, no MCP, no `Config/`, no `GNAudioPlayMap.*` edit (not needed), no
`MetasoundEngine` in `Build.cs`, no `GrandpaNightGameMode.*` edit (not owed — see call site 2),
no commit, no push. The D2/D3 defects in `GNSpatialDownmix.*` were left to the parallel lane.
