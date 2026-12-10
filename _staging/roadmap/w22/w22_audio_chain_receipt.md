# w22 — audio chain D2–D7: verification, and D2 kernel-level coverage

**Date:** 2026-12-10. **Lane:** `w22 audio-chain` (source/verification lane).
**Edit-only lane:** no editor, no UBT / Live Coding, no build, no cook, no suite run, no MCP,
no commit and no push. Every claim below is either (a) read/grepped from the current bytes this
session, (b) a line from a suite log already on disk, or (c) explicitly marked `UNVERIFIED`.

**Owned paths touched:**

| Path | Change |
|---|---|
| `Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp` | +2 automation tests, header paragraph updated — **+142 / −4** |
| `_staging/roadmap/w22/w22_audio_chain_receipt.md` | this receipt |
| `_staging/roadmap/w22/clangd_GNSpatialDownmixTests.log` | clangd `--check` log, kept as evidence |

**No product file was edited this lane.** `git status --short` over all ten owned paths prints
only `M Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp`.

Owned but not needed and therefore untouched: `GNAudioDirector.h/.cpp`,
`GNSpatialDownmix.h/.cpp`, `GNAudio24.h/.cpp`, `GNAudioDirectorTests.cpp`,
`GNAudioVolumeTests.cpp`, `GNAudioFootstepTests.cpp`. (`GNAudio24.cpp:201-316` has its own
stricter RIFF walker — chunk bounds `:233-238`, odd-chunk pad `:276-277`, BlockAlign equality
`:296-301` — so D6's guard class has no second gap there.)

---

## 0. Premise correction — D2, D3, D5, D6, D7 were already implemented before this lane

The brief describes D2–D7 as open defects from `_staging/roadmap/audio_chain_audit.md`
(2026-12-07). They were closed on **2026-12-09 by the w19 `audio-spatial` and `audio-director`
lanes** and committed in **`7203739`** ("w19 gate + editor pack + w20 LevelMats fix"). Measured
this session:

```
git show --stat --oneline 7203739 | grep -E "GNSpatial|GNAudioDirector"
 Source/GrandpaNight/GNAudioDirector.cpp            |  720 +-
 Source/GrandpaNight/GNAudioDirector.h              |  246 +-
 Source/GrandpaNight/GNSpatialDownmix.cpp           |  282 +-
 Source/GrandpaNight/GNSpatialDownmix.h             |  188 +-
 Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp |  848 +-
 Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp |  633 ++
```

Receipts of record for that work: `_staging/roadmap/w19_audio_spatial_receipt.md` (D2/D3),
`_staging/roadmap/w19_audio_director_receipt.md` §JOB 2 (D5/D6/D7). This lane therefore did not
re-implement them; it **re-verified each one against the current bytes (the audit's line numbers
are stale)** and confirmed the tests are green in the newest suite of record:

- `_staging/testrun_w21fix2_nullrhi.log.copy` — `Found 396 automation tests` at `:2830`; the only
  red in the population is the by-design chase-geometry test at `:6197`
  (`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`).
- `_staging/testrun_w21fix2_rhi.log.copy` — `Found 403 automation tests` at `:3590`; the same
  single by-design red at `:6975`.

**D4 is not in this brief's enumerated defect list and not in this lane's owned files; untouched.**
**D1's fix (w15) and both of its tests are preserved and green** (see §6).

---

## 1. Per-defect verdict

| Defect | Verdict | Fix location (re-measured this session) | Test(s) |
|---|---|---|---|
| **D2** — downmix never executes a DSP sample | **CLOSED** — honest contract branch: the stage is documented, diagnosed and tested as dormant under the engine's width contract; Resonance Audio is named as the real binaural owner. No DSP is falsely claimed. | `GNSpatialDownmix.h:3-28`; `GNSpatialDownmix.cpp:197-235` | 11 existing + **2 new kernel-level tests** (§3) |
| **D3** — attach logged even when not attached | **CLOSED** — the attach now gates on the same mixer-device lookup the engine's `Add*` calls use, records a refusal cause, and the caller logs `attached`/`FAILED` from that measured verdict. | `GNSpatialDownmix.cpp:892-993`, `:1031-1052`, `:1100-1180`; caller `GNAudioDirector.cpp:649-660` | `AttachVerdictRefusesAMissingMixerDevice`, `ChainStateIsPresentPendingOrAbsent`, `EveryStateHasAGreppableName`, `StateStringNamesTheDormancyAndTheOwner` |
| **D5** — one-shots not re-levelled | **CLOSED** — both live re-level paths walk the 12-slot one-shot ring (music trim: Music role only; ear mode: filter on every slot, gain by role). | `GNAudioDirector.cpp:2854-2876` (trim), `:3012-3023` (ear) | `MusicOneShotFollowsTheTrim`, `EarModeReaimsTheOneShotRing` |
| **D6** — WAV parser missing guards | **CLOSED** — odd-chunk pad byte, `fmt` chunk-size `< 16` refusal, and `BlockAlign` validation all present. | `GNAudioDirector.cpp:207-210`, `:218-221`, `:251-254` (parser `:144-315`) | `PcmParser.MalformedChunkTables` |
| **D7** — two entry points skip `SyncMixWorld` | **CLOSED** — `PlayEndoOneShot` and `PlayMusicOneShot` both open with `if (!SyncMixWorld()) return false;`. | `GNAudioDirector.cpp:2436-2446`, `:2698-2705` | `OneShotEntryPointsSyncTheMixWorld` |

---

## 2. Evidence per defect (current bytes, this session)

### D2 — the stage is honestly dormant

- `GNSpatialDownmix.h:3-28` states, in the file, that the stage never processes a sample on this
  host: the engine slaves every submix width to the endpoint's
  (`AudioMixerSubmix.cpp:473/:487/:1347-1350`, block fill `:1589-1590`, output `:1938`), names
  `stage=inert(engine-width)` as the diagnostic, and names **Resonance Audio** as the project's
  real binaural layer (`Config/DefaultEngine.ini:29`, plugin HRTF default).
- `FGNDownmixMatrix::GetStageStatus` (`GNSpatialDownmix.cpp:197-228`) is the single reason-bearing
  predicate; `IsBypass` (`:230-235`) delegates to it, so the kernel's branch and the diagnostic
  cannot drift ("one rule, two spellings").
- The kernel branch is at `GNSpatialDownmix.cpp:615-619`: at `DeviceChannels >= SubmixChannels`
  it calls `PassThrough` (`:537-545`) and returns before `EnsureConfiguration`; the DSP state is
  never advanced.
- The caller comment that used to imply this module delivers binaural was corrected:
  `GNAudioDirector.cpp:627-641`.

**Why the "real width path" branch of the brief was not taken.** The audit names exactly one
engine-sanctioned width lever, `FSoundEffectSubmix::GetDesiredInputChannelCountOverride`
(`Sound/SoundEffectSubmix.h:114-117`, consumed at `AudioMixerSubmix.cpp:1952-1960`). The w19
analysis (`w19_audio_spatial_receipt.md` §2) shows neither direction reaches the fold: a narrower
override makes the engine pre-downmix, so the kernel then sees `DeviceChannels > SubmixChannels`
and still bypasses; a wider override would need a kernel indexing rewrite and would write past
`OutData`'s width. Implementing it is a **product decision** (the two options are written at
`GNSpatialDownmix.cpp:210-214`), not a plumbing fix, and the brief explicitly permits the
honest-contract branch instead. Left unchanged.

### D3 — the log is a measured claim

- `AttachToMasterSubmix` (`GNSpatialDownmix.cpp:892-993`) resolves a world, then performs the
  **same** `FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext` lookup the engine's
  `AddMasterSubmixEffect` / `AddSubmixEffect` use as their only gate (`:913-920`). No mixer
  device → `RefusedNoMixerDevice` is recorded and a refusal line is logged; it returns false.
- The verdict rule is a pure function, `ResolveAttachOutcome` (`:1031-1052`), driven over its
  whole truth table by `AttachVerdictRefusesAMissingMixerDevice`.
- `IsGNSpatialStageAttached` (`:1100-1135`) asks the engine for the live chain
  (`FMixerSubmix::GetCurrentEffectChainPresets`) rather than trusting bookkeeping;
  `ResolveChainState` (`:1068-1082`) reports `pending` for a queued master add instead of a false
  negative. `DescribeGNSpatialOutputState` (`:1137-1180`) prints
  `attach=… chain=… stage=… hrtf=ResonanceAudio(config)`.
- The caller (`GNAudioDirector.cpp:649-660`) now prints `output stage attached|FAILED` from the
  returned bool and the full state string on the same line.

### D5 — the one-shot ring is walked by both live re-level paths

- `RefreshPlayerMusicTrim` (`GNAudioDirector.cpp:2803-2886`): the bed/music crossfade loop
  (`:2829-2852`, D1-gated by `ShouldRelevelLiveVoice`, `:2793-2801`) is followed by the ring walk
  (`:2854-2876`) — `EGNVoiceRole::Music` only, because `PlayerRoleTrimDb` is music-only by design
  (`:2784-2791`).
- `ReapplyEarModeToLiveVoices` (`:2948-3030`): `Reaim` (`:2968-3010`) filters every live voice and
  gates only the gain write on the retiring predicate; the ring walk (`:3012-3023`) re-aims every
  live ring slot (the role decides the delta, 0.0 for footsteps).
- The D1 compatibility note in the w19 receipt holds: the ring was empty in the D1 test, so
  `MusicTrimSkipsTheRetiringBed`'s `releveled == 1` is unchanged.

### D6 — the three guards, in the parser

`GNDirectorPrivate::ParsePcmWav` (`GNAudioDirector.cpp:144-315`):

1. **Odd-sized chunk pad byte** (`:207-210`): `if ((ChunkSize & 1u) != 0u && P < End) ++P;`.
2. **`fmt` shorter than 16 bytes** (`:218-221`): refuse instead of reading past the declaration.
3. **`BlockAlign` must equal `Channels * BitsPerSample/8`** (`:251-254`): refuse a lying stride.

The test's positive control proves the crafted builder produces a file that parses, so the three
refusals are not passing on garbage.

### D7 — both named entry points sync the mix world

- `PlayEndoOneShot` (`GNAudioDirector.cpp:2436-2446`): `if (!SyncMixWorld()) return false;`
  before the ring is touched.
- `PlayMusicOneShot` (`:2698-2705`): same, before validation and slot acquisition.
- The tester observes the real signal: a fresh director's first play through a synchronising
  entry point logs the level-travel line (`OneShotEntryPointsSyncTheMixWorld`).

---

## 3. Tests added by this lane (D2 kernel coverage — the only code change)

The existing D2 coverage asserts the **predicate** (which is what the kernel branches on). This
lane adds the missing block-level half: it instantiates `FGNSpatialDownmixKernel` and drives
`OnProcessAudio` — the exact virtual the mixer calls per block
(`Sound/SoundEffectSubmix.h:120`) — on real audio buffers. The kernel is a plain C++ struct, so
this needs no audio device and no UObject.

| # | Test (`GrandpaNight.SpatialDownmix.*`) | Line | What it executes / asserts |
|---|---|---|---|
| 1 | `KernelCopiesBitExactAtEngineWidth` | `GNSpatialDownmixTests.cpp:413` | For a 2- and an 8-channel block with `NumChannels == NumDeviceChannels` (the engine's only shape), the output is a **bit-exact copy** of the input (`FMemory::Memcmp == 0`) and the 123.0f prefill is gone — the DSP branch never runs. |
| 2 | `KernelFoldsWhenTheDeviceIsNarrower` | `GNSpatialDownmixTests.cpp:477` | 4→2 block (the width pair whose matrix takes the documented identity fallback, so the arithmetic is deterministic): `L=1, R=2, C=0.5, LFE=0` ⇒ `Out[0]=1.5`, `Out[1]=2.5`, and the two retired channels are silenced (not left holding the prefill). Proves the dormant fold is real code, not dead arithmetic. |

Header paragraph updated at `GNSpatialDownmixTests.cpp:26-35` to say the kernel itself is now
executed.

---

## 4. Existing coverage confirmed green (not added by this lane)

From `_staging/testrun_w21fix2_nullrhi.log.copy` (Found 396 at `:2830`; RHI equivalent Found 403
at `_staging/testrun_w21fix2_rhi.log.copy:3590`; **0 Fail** on all of these paths in both
populations):

| Test | nullrhi log line |
|---|---|
| `GrandpaNight.Audio.PcmParser.MalformedChunkTables` | `:3301` |
| `GrandpaNight.Audio.EarModeReaimsTheOneShotRing` | `:3491` |
| `GrandpaNight.Audio.MusicOneShotFollowsTheTrim` | `:3581` |
| `GrandpaNight.Audio.MusicTrimSkipsTheRetiringBed` | `:3612` |
| `GrandpaNight.Audio.OneShotEntryPointsSyncTheMixWorld` | `:3640` |
| `GrandpaNight.Audio.RelevelSkipsRetiringVoice` | `:3664` |
| `GrandpaNight.SpatialDownmix.AttachVerdictRefusesAMissingMixerDevice` | `:5334` |
| `…ChainStateIsPresentPendingOrAbsent` | `:5340` |
| `…EngineWidthContractLeavesTheStageDormant` | `:5346` |
| `…EveryStateHasAGreppableName` | `:5352` |
| `…FoldAppliesItsTwoDocumentedCorrections` | `:5358` |
| `…FoldEngagesOnlyWhenTheDeviceIsNarrower` | `:5364` |
| `…ForcedBypassIsHonestAtEveryWidth` | `:5370` |
| `…ModeWidthsAndAutoResolution` | `:5376` |
| `…StateStringNamesTheDormancyAndTheOwner` | `:5382` |
| `…StatusAndBypassAgreeOnEveryWidth` | `:5388` |
| `…WideDeviceGetsABitExactCopy` | `:5394` |

The two tests added by this lane are **not** in those logs — they have never executed.

---

## 5. Sabotage recipes (recorded here, NOT executed — no build in this lane)

| # | Exact revert | Expected red |
|---|---|---|
| N1 | `GNSpatialDownmix.cpp:223-226` — replace the `DeviceChannels == SubmixChannels` arm with `return EGNStageStatus::Active;` | `KernelCopiesBitExactAtEngineWidth`: the kernel takes the DSP branch, the centre/LFE terms change the samples, `Memcmp != 0`. |
| N2 | `GNSpatialDownmix.cpp:537-545` — delete the `FMemory::Memcpy` in `PassThrough` | same test: the output keeps the 123.0f prefill, `Out[0] ≈ 123`. |
| N3 | `GNSpatialDownmix.cpp:230-235` — make `IsBypass` return `true` unconditionally | `KernelFoldsWhenTheDeviceIsNarrower`: the output is the input copy, `Out[0]=1`, `Out[1]=2`. |
| N4 | `GNSpatialDownmix.cpp:379-383` — delete the centre correction (`OutGains[*][ChC] = 1.0f`) | same test: `Out[0]=1`, `Out[1]=2`. |
| N5 | `GNSpatialDownmix.cpp:683-686` — stop zeroing the full buffer width before the frame fold | same test: `Out[2]`/`Out[3]` keep the prefill. |
| E1 | `GNSpatialDownmix.cpp:1041-1045` — drop the `!bMixerDevicePresent` arm from `ResolveAttachOutcome` | `AttachVerdictRefusesAMissingMixerDevice`: the illegal-attached count becomes non-zero. |
| E2 | `GNAudioDirector.cpp:2865-2876` — delete the one-shot ring loop from `RefreshPlayerMusicTrim` | `MusicOneShotFollowsTheTrim`: `releveled=0`, not 1. |
| E3 | `GNAudioDirector.cpp:3020-3023` — delete the ring loop from `ReapplyEarModeToLiveVoices` | `EarModeReaimsTheOneShotRing`: the flip re-aims one voice fewer than `BaselineVoices + 1`. |
| E4 | `GNAudioDirector.cpp:207-210` — delete the odd-chunk pad skip | `PcmParser.MalformedChunkTables`: the odd-JUNK positive case can no longer find `data`. |
| E5 | `GNAudioDirector.cpp:218-221` — delete the `ChunkSize < 16` guard | same test: the 12-byte `fmt` file parses instead of being refused. |
| E6 | `GNAudioDirector.cpp:251-254` — delete the `BlockAlign` check | same test: the lying-BlockAlign file parses. |
| E7 | `GNAudioDirector.cpp:2443` or `:2702` — revert `SyncMixWorld()` to `ResolveWorld()` | `OneShotEntryPointsSyncTheMixWorld`: the fresh-world first play emits no `mix world changed (level travel)` line. |

---

## 6. D1 preservation (w15)

The D1 seam and both of its tests are untouched by this lane and green in the same suite log:

- `UGNAudioDirector::ShouldRelevelLiveVoice` — `GNAudioDirector.cpp:2793-2801`.
- Bed/music trim loop gated through it — `:2829-2852`; ear-mode `Reaim` gates only the gain write
  — `:2968-3010`.
- `GrandpaNight.Audio.RelevelSkipsRetiringVoice` — `:3664`; `GrandpaNight.Audio.MusicTrimSkipsTheRetiringBed`
  — `:3612`, both `Result={Success}`.

---

## 7. Diff stat and files changed

Scoped to this lane's owned paths:

```
git diff --stat -- Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp
 .../GrandpaNight/Tests/GNSpatialDownmixTests.cpp | 146 ++++++++++++++++++++-
 1 file changed, 142 insertions(+), 4 deletions(-)
```

The unscoped `git diff --stat` in this shared working tree also lists two files another lane owns
and this lane did not touch: `Audio/Voice/TTS_REPORT.md` and
`Audio/Voice_Upgrade/_ab_data/measure.py`.

`git status --short` over all ten owned paths:

```
 M Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp
```

Untracked (this lane): `_staging/roadmap/w22/` (this receipt + the clangd log).

---

## 8. What was run this session

- Reads and `grep -n` over the current bytes of every file above; all line numbers re-derived
  from the files, none inherited from the audit or from a receipt.
- `git show --stat --oneline 7203739` (the commit that carries the D2/D3/D5/D6/D7 fixes).
- Suite-log greps over `_staging/testrun_w21fix2_nullrhi.log.copy` and
  `_staging/testrun_w21fix2_rhi.log.copy` (population line, per-test results, fail identity).
- `clangd --check=Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp --compile-commands-dir=_staging/lint`
  → `Building AST...` then `All checks completed, 1 errors`. The single error is the
  clangd-internal builtin note `definition of builtin function '_m_prefetch'`
  (`_staging/roadmap/w22/clangd_GNSpatialDownmixTests.log:19`), not a source diagnostic:
  **zero diagnostics in the edited file**. This is an AST/syntax check, **not a compile.**

---

## 9. UNVERIFIED

- **No build and no suite run in this lane.** The two new tests have never executed. Expected
  population arithmetic is **396 → 398** (`-nullrhi`) and **403 → 405** (RHI) — arithmetic, not a
  receipt; the merged build+suite lane measures.
- D3's engine path in a **packaged** process (audit V4: whether the master attach had a mixer
  device there) — not measured; the PIE evidence remains `device=2 (fallback)` history.
- D2's **audible** result: nil by construction while the stage is dormant; Resonance Audio's
  effective quality mode is still unprinted (audit V2).
- D5's fader movement itself is audio-thread-only and has no getter; the game-thread
  `releveled`/`voices` log counters are the observable, and the tests assert those.
- D6's guards are **latent** on shipped content: no shipped WAV exercises them (w19 measured 146
  WAVs, 0 refused). The test's crafted files are the only inputs that do.
- D7 has no runtime reproduction in any log; the defect and the fix are code-path-level, and the
  test asserts the sync line rather than a dead-world failure.
- `GetDesiredInputChannelCountOverride` is not implemented; making the fold genuinely audible is a
  product decision (see §2, D2).
