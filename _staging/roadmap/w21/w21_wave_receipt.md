# w21 wave receipt — MetaSound wiring (P2-10) — 2026-12-10

**Scope.** Owner ruling #8 (`_staging/roadmap/owner_rulings_2026-12-08.md`): MetaSounds are
**WIRE, not delete**. This wave delivered the wire: graph authoring for the footstep family, the
four per-stinger assets verified, the C++ seam that plays them with a documented fallback, four
new tests, and the merged build + lint + both suite populations.

**Status: DONE for the code and graph; the packaged-build proof and the cook-inclusion remain
W12** (design §5.2, deliberately a separate wave). A human listen has not happened — see §6.

---

## 1. Assets (measured, fresh-process where noted)

| Asset | Size | Identity | What it is |
|---|---|---|---|
| `MS_GN_Footstep` | **234 902 B** | sha256 `459851a7…24f2b9` | NEW graph: `UE.Source.OnPlay` Trigger + **3 user inputs** — `InSurface` (Int32), `InThreatState` (Int32), `InIntensity` (Float); **42 content / 52 total nodes**; Trigger Select (3) → 3 surface banks × {RandomInt32 → Trigger Select (6) → 6 Wave Players} → 17 Add → Mono output; **18 waves** (6 per surface). Authored 07:22–07:25, re-read in a fresh process 08:35–08:49 (`w21_ms_verify.json`, 5/5 CENSUS exact) |
| `MS_GN_Stinger_Approach` | 54 122 B | HEAD blob `4f027b69…` | per-stinger variant (w18 E5), **verified**: 5 nodes, own wave bound, zero user inputs |
| `MS_GN_Stinger_Death` | 54 101 B | HEAD blob `2aa904f2…` | same |
| `MS_GN_Stinger_Jumpscare` | 54 129 B | HEAD blob `e4edffe1…` | same |
| `MS_GN_Stinger_Whisper` | 54 115 B | HEAD blob `fce481bb…` | same |
| `MS_GN_Ambience` | 48 394 B | HEAD blob `bc40795c…` (untouched) | not in this wave's scope |
| `MS_GN_Stinger` (legacy orphan) | 54 069 B | disk == HEAD blob `2743916a…` | restored to original bytes after a lane move; **no code path loads it** |
| `MS_GN_Whisper` (legacy orphan) | 54 065 B | disk == HEAD blob `e03a4930…` | same |

All eight hashes re-measured this session via `git hash-object` / `sha256sum` against
`git rev-parse HEAD:…`.

**`MS_GN_Footstep_LEGACY_w21.uasset` was REMOVED by the orchestrator.** It was not the original:
the pre-wave original is the HEAD blob `b32782b2…` (54 085 B), preserved byte-identically in
git and in `_staging/roadmap/w21/backup/MS_GN_Footstep.uasset.prerun_original.bak`
(`git hash-object` on the backup == HEAD). The `_LEGACY_w21` file (54 199 B, blob `6141614…`)
was an in-editor rename artefact that can never load as `MS_GN_Footstep` and that nothing
referenced outside the lane's own scripts/logs. Removing it keeps `Content/` free of a decoy.

## 2. C++ seam (in the working tree; read and verified by the orchestrator, not edited)

`Source/GrandpaNight/GNAudioDirector.cpp`:
- family table `:523-529` — `Footstep → MS_GN_Footstep` (contract-gated), `Whisper →
  MS_GN_Stinger_Whisper` (asset-gated `false`), `Stinger → MS_GN_Stinger_Jumpscare` (asset-gated
  `false`), `Ambience → MS_GN_Ambience` (contract-gated); static_asserts pin the enum ordinals
- route table `:554-560` — `Stinger_{Approach,Death,Jumpscare,Whisper}` → the four assets; no
  family second-chance fallback
- `ResolveMetaSoundAsset` `:2048-2112` — per-asset cache, class gate
  (`GetClass()->GetName() == "MetaSoundSource"`), one lowercase-miss log per epoch
- `GetUsableMetaSound` `:2114-2176` — probes the contract via `IsParameterValid`, caches
  `PresentNames`/`MissingNames`, applies the per-family usability policy
- `StartMetaSoundOnVoice` `:2229-2305` — SetSound → `Voice.Wave=nullptr` → flags/attenuation
  → gain carrier (`EarModeGainAdjustmentDb + PlayerRoleTrimDb`) → pitch → SetParams **before**
  `Play(0.0f)` → voice record
- `MakeFootstepMetaSoundParams` (`GNAudioDirector.h:875-876`) — InSurface is `WetConcrete` when
  `bInPuddle && PuddleStrength > 0` (idempotent), InIntensity crouch 0.0 / walk 0.5 / sprint 1.0

`Source/GrandpaNight/GNAudioDirector.h`: `FGNMetaSoundParams` `:384-400`, seam declarations
`:1658-1679`, cache state `:1699-1715`.

## 3. Tests

- **NEW** `Source/GrandpaNight/Tests/GNAudioMetaSoundTests.cpp` (**946 lines**, five tests —
  the fifth added by the review pass, §8): `GrandpaNight.MetaSound.{AssetsResolve,
  FootstepParameterMapping, FootstepFallsBackWhenAssetMissing, OneShotPoolReuse,
  FootstepPlaysThroughTheSeam}`. Tests 1, 4 and 5 are `EditorContext|ProductFilter` (they
  need `/Game/` assets, which the cook excludes at `DefaultGame.ini:190`); tests 2–3 also run
  `ClientContext`. Tests 3 and 5 are mirror halves: the fallback under a forced refusal, and
  the live graph on the shipping path.
- **Edited** `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp` — two w19 tests pinned the
  pre-w21 family names (`MS_GN_Whisper`/`MS_GN_Stinger`) and now pin the delivered table
  (`MS_GN_Stinger_Whisper`/`MS_GN_Stinger_Jumpscare`); `SurfaceVariants` forces the footstep
  family MISSING for its measurement because its claim is about the documented **fallback**
  (the authored graph takes the shipping path and queues no PCM).
- Roster proof: final tree vs w19 = **+5 added / 0 removed**
  (`_staging/roadmap/w21fix_roster_nullrhi.txt` vs `w19_gate_roster_w19_nullrhi.txt`); the
  wave's pre-review roster was +4 (`_staging/roadmap/w21_gate_roster_nullrhi.txt`).

## 4. The gate (each number from its own log)

**Pre-review gate (4 tests) — kept as the wave's first green:**

| Stage | Result | Citation |
|---|---|---|
| Editor build | `Result: Succeeded` — build3 is the final gate build; **build1 compiled the three changed TUs individually** (`[1/18] GNAudioDirector.cpp`, `[2/18] GNAudioDirectorTests.cpp`, `[3/18] GNAudioMetaSoundTests.cpp`) and linked `UnrealEditor-GrandpaNight.dll` | `_staging/w21gate_build3.log:53`; `_staging/w21gate_build.log:24-26`, `:48` (UTF-16LE — read with `rg -a`) |
| Lint | **PASS — 0 findings, 77/77 TUs, exit 0**, `GeneratedUtc 2026-12-10T04:49:20Z` | `_staging/lint/w21gate3_lint.log`; `_staging/lint/lint_report.txt:3-4` (`Verdict: PASS`, `ExitCode: 0`, `Findings: 0`) |
| Suite `-nullrhi` | **395 found / 394 Success / 1 Fail, MISSING 0** | wrapper `_staging/w21gate2_suite_nullrhi.log:13-16` (`found 395 / verdict 395 (Success 394 + Fail 1) / MISSING 0`); copy `_staging/testrun_w21gate2_nullrhi.log.copy` banner `:2830`, only red `:6175` = the by-design chase-geometry test |
| Suite RHI | **402 found / 401 Success / 1 Fail, MISSING 0** | wrapper `_staging/w21gate2_suite_rhi.log:13-16`; copy `_staging/testrun_w21gate2_rhi.log.copy` banner `:3609`, only red `:6975` = the same test |

The two populations are never paired; the 7-test gap is the render roster.

**Post-review re-gate (5 tests) — CURRENT:** build `Result: Succeeded`
(`_staging/w21fix_final_build.log`); lint PASS 0/77 exit 0, `GeneratedUtc
2026-12-10T06:34:26Z` (`_staging/lint/w21fix_lint.log`); suite `-nullrhi` **396 found / 395
Success / 1 Fail, MISSING 0** (wrapper `_staging/w21fix2_suite_nullrhi.log:10-13`; copy
`_staging/testrun_w21fix2_nullrhi.log.copy` banner `:2830`, only red `:6197`); suite RHI
**403 / 402 / 1, MISSING 0** (wrapper `_staging/w21fix2_suite_rhi.log:10-13`; copy banner
`:3590`, only red `:6975`). Sabotage arm: disabling the `GetUsableMetaSound` branch in
`PlaySurfaceStep` gives **396 / 392 / 4** with `FootstepPlaysThroughTheSeam` among the reds
(`_staging/w21fix_sab_build.log`, `_staging/w21fix_sab_suite_nullrhi.log:10-13`).

**First run kept as history:** 395 / 392 / 3 (`_staging/w21gate_suite_nullrhi.log`; copy
`_staging/testrun_w21gate_nullrhi.log.copy`) — reds `SurfaceVariants` and `OneShotPoolReuse`
plus the by-design chase test. Both were test-side preconditions, fixed in the tests, not
product changes:
- `SurfaceVariants` measured the fallback pools while the authoured graph was live (it queued
  510 foreign clips and 0 variants); fixed with `ForceMetaSoundMissingForTesting(Footstep,
  true/false)` around the measurement, preserving the test's claim.
- `OneShotPoolReuse` timed out waiting for a MetaSound one-shot to finish: the suite's null
  audio device never advances a sound's clock. The ring frees a slot when its component STOPS,
  so the test now explicitly `Stop()`s the MetaSoundSource components before its bounded poll.

## 5. Instrument findings (recorded, not cheapened)

1. ⛔ **The lint gate's `-RefreshDb` path reads a null `.bat` exit code under Windows
   PowerShell 5.1 and FAILS CLOSED on a successful generation.** Reproduced with a 3-line
   `cmd /c exit`-style batch: `Start-Process -PassThru -RedirectStandardOutput/Error` on a
   `.bat` returns a Process whose `ExitCode` reads empty under `powershell` 5.1, while the
   same probe under **pwsh 7.6 returns the real code (7)**. `Invoke-DbGeneration` then prints
   `compile database generation failed (exit )` and blames the editor — the message
   `LINT GATE: the compile database is unavailable … If the Unreal editor is open, UBT cannot
   run` is true in general but was **not** the cause here. The earlier w21gate lint failure
   (`_staging/lint/w21gate_lint.log`, `FAIL CLOSED`) had the same cause; the "editor alive"
   diagnosis made when it happened is **RETRACTED**. The gate script itself is correct: run it
   with **pwsh**, as its callers do.
   The DB was in fact regenerated each time (`db_generate.log` mtime = run time, `Result:
   Succeeded`, `ClangDatabase written`).
2. **A harness exit code is not UBT's verdict**: build2 returned harness exit 0 with
   `Result: Failed (OtherCompilationError)` — `LNK1104` on `UnrealEditor-DLSS.dll` /
   `StreamlineCore` / `NIS`, held by the editor lane's re-runs. Fixed by serialising: editor
   work finished and the DLLs verified unlocked before build3. Always read `Result:`.
3. **The null audio device never advances a MetaSound clock** (§4, `OneShotPoolReuse`). Any
   future "finished" assertion on MetaSound content in the suite must create the finished state
   explicitly or measure slot reuse another way.

## 6. Not delivered / owed (explicit)

- ⛔ **No human has heard the graph.** The suite runs with a null device and the wave made no
  listening pass: audible verification of the footstep graph and the four stingers is
  **UNVERIFIED** beyond "a component is playing and its parameters were set".
- **Stinger/whisper parameter contracts are per-family minimal**: the four stinger assets carry
  a single wave and **zero user inputs**; the whisper `InAggression` input the design sketched
  is a no-op in the authored asset (recorded in `w21_metasound_receipt.md`, kept as a finding).
- **Cook inclusion stays owed to W12**: `Config/DefaultGame.ini:190` still excludes
  `/Game/Audio/MetaSound` from the cook, so a packaged build cannot load any of these assets
  yet. Design §5.2 (W12 = cook directory + packaged-build proof of both branches) unchanged.
  **The comment text at `:190` is now stale too** — it reads "four orphans with zero C++
  references", and the seam references Footstep and the four stingers. Config/ was
  deliberately untouched by this wave; the W12 cook edit must rewrite that comment in the
  same change (recorded so it is not lost).
- The `.buildfix/lint.ps1` 5.1-exit-code behaviour is **not fixed** — it is a host-shell
  contract (pwsh), now recorded here. Fixing the script was out of this wave's scope (frozen
  gate, sha pinned in ROADMAP §2).

## 7. Evidence index

- Lane receipts: `_staging/roadmap/w21/w21_metasound_receipt.md` (editor lane, 3 stages +
  deviations), `_staging/roadmap/w21/w21_metasound_seam_receipt.md` (C++ seam + §9
  orchestrator addendum).
- Machine records: `w21_ms_footstep.json`, `w21_ms_stingers.json`, `w21_ms_verify.json`;
  logs under `w21/logs/`.
- Backups: `w21/backup/{MS_GN_Footstep.uasset.bak, MS_GN_Footstep.uasset.prerun_original.bak,
  MS_GN_Stinger.uasset.bak, MS_GN_Whisper.uasset.bak}`.
- Roster: `_staging/roadmap/w21fix_roster_nullrhi.txt` (396 paths) vs the w19 base; the
  pre-review roster `_staging/roadmap/w21_gate_roster_nullrhi.txt` (395 paths) is kept.

## 8. Post-review pass (2026-12-10, same wave)

The read-only `w21-review` agent audited the wave and returned **7 findings (3 IMPORTANT /
4 NIT)**; all seven were confirmed against files/logs and fixed in this wave before the
checkpoint commit.

| # | Finding | Fix |
|---|---|---|
| 1 | `GNAudioDirector.cpp:1528-1533` claimed the footstep MetaSound branch is dead ("zero inputs … this branch is not taken") — false since the graph declares the contract (`usable=1`) | comment rewritten to the measured state: branch IS live; a graph losing a declared name falls through to the loose WAV |
| 2 | `Config/DefaultGame.ini:144-146/190` pointer wrong in six places (AGENTS, BUILD_REPORT, three w21 receipts, and source/tests) — `:144-146` are music-lane log quotes; the real block is `:188-193` (`:190` MetaSound, cook list `:194-197`); a prior docs pass had already corrected this pointer once (`docs_drift_receipt` C1/C4) | all live citations corrected to `:190`/`:188-197`; historical receipts left as written |
| 3 | No green assertion covered the positive footstep shipping path (tests 2–3 are mapping and forced-missing) | new test 5 `GrandpaNight.MetaSound.FootstepPlaysThroughTheSeam` — asserts exactly 1 NEW `MetaSoundSource` component, 0 NEW `SoundWaveProcedural`, counter +1, and the `metasound family=Footstep … usable=1` probe line; **sabotage-proven** (nulling the branch gives 396/392/4 with this test red) |
| 4 | `DefaultGame.ini:190`'s "four orphans with zero C++ references" comment is now false | recorded as W12's in the same cook edit (§6) — Config/ untouched here |
| 5 | Stale test comments: `GNAudioDirectorTests.cpp:4340-4343` ("zero-input passthrough … simulated") and `:2159-2161` (quotes a log tail no longer emitted) | both rewritten; the real resolve-miss tail is "— falling back to Audio/Generated" |
| 6 | Test 3's sabotage recipe claimed the log-once latch could be proven by its one-step window (it cannot — one resolve, one line) | recipe corrected: deleting the fall-through → no component/counter; skipping the miss log → 0 lines; the latch is pinned by the w19 test `GrandpaNight.MetaSound.MissingAssetFallsBackAndLogsOnce` (`GNAudioDirectorTests.cpp:4258`, two plays, one line) |
| 7 | Receipt said the test file is 771 lines | measured 786 at review time; now 946 with test 5 (§3) |

**Re-gate after the fixes** (each number from its own log): build `Result: Succeeded`
(`_staging/w21fix_final_build.log`; the first fix-build attempt failed on a bash backslash
mangling of `-Project=`, retried with forward slashes); `-nullrhi` **396/395/1** (wrapper
`_staging/w21fix2_suite_nullrhi.log:10-13`; copy banner `:2830`, red `:6197`); RHI
**403/402/1** (wrapper `_staging/w21fix2_suite_rhi.log:10-13`; copy banner `:3590`, red
`:6975`); lint **PASS 0/77** exit 0 (`_staging/lint/w21fix_lint.log`,
`GeneratedUtc 2026-12-10T06:34:26Z`, pwsh `-RefreshDb`); sabotage `396/392/4`
(`_staging/w21fix_sab_build.log`, `_staging/w21fix_sab_suite_nullrhi.log:10-13`). Roster vs
w19 is **+5/0** (`_staging/roadmap/w21fix_roster_nullrhi.txt`, 396 paths; added vs the
pre-review tree: exactly `GrandpaNight.MetaSound.FootstepPlaysThroughTheSeam`).
