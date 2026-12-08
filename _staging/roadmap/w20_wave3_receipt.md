# w20 wave 3 — carousel cue delivery + D2 world-cleanup fix

Receipt of record for the wave that applied the two apply-ready patch sets, verified them
with the project's sabotage discipline, repaired the D2 test fixture, and re-measured both
suite populations. Every number below comes from a command run in this session or a log
line quoted with its copy filename; nothing is inherited.

Status: sections 7–8 are filled after the final canonical build and the two population
runs complete. Everything above them is final.

## 1. What this wave carried

1. **w20 carousel** (lane w-carousel-audio, probes 01:00–02:13; orchestrator completion of
   the mechanical tail): 4 apply-ready patches — 3 registry rows, `PlayCarouselCue` on a
   dedicated positional voice, play-map rows on three named beats, 52-mirror test changes,
   and a new 4-test file.
2. **w20 D2 world-cleanup** (lane w-ensure): 2 patches — `FWorldDelegates::OnWorldCleanup`
   subscription in `UGNAudioDirector::Initialize`, handler destroying every pooled voice in
   the cleaned world, `Deinitialize` removes the handle; plus the test file.
3. **D2 fixture repair** (w-ensure's final deliverable): `_staging/roadmap/w20_d2fix/
   01_tests_fixture.patch` — the split-predicate test, superseding the orchestrator's
   temporary `NonNullRHI` flag edit (kept on disk as
   `_staging/w20_wave3_GNAudioWorldCleanupTests.cpp.nonnullrhi.bak`).

## 2. Patches applied (sha256 measured this session)

| Patch | sha256 |
|---|---|
| `_staging/roadmap/w20_carousel/01_audio_director.patch` | `d6b5299974116ddaa3798ac3d812ae04665b1e23e76950f5323b6bf2a0c72a90` |
| `_staging/roadmap/w20_carousel/02_play_map.patch` | `15607052973a8de770c37e98a1dea2c62fd3a2c4c5965a5ced7f51838e3c33b7` |
| `_staging/roadmap/w20_carousel/03_tests.patch` | `fd20945caa3c769e6f8e9cf56ae5d5178162fd50f3e849deaca457e518d4d69f` |
| `_staging/roadmap/w20_carousel/04_tests_add.patch` | `c6664f56f6c782b17deda711aa9d248be384df0f052648f93241aafee30b6592` |
| `_staging/roadmap/w20_d2/01_worldcleanup.patch` | `a1d5904645da3a6666e2302b631e34d8993fa2482131bf0c91cfbafa63046bbb` |
| `_staging/roadmap/w20_d2/02_tests.patch` | `9fb4fc742c4148bb8f10e8a1738c447dc9689ba0b9c7b38dcf0d715cfb36b9ec` |
| `_staging/roadmap/w20_d2fix/01_tests_fixture.patch` | `b39c8775ae12f5594158bd75d7ef38c102bf563b7d86463ab3f2a652b4fbb34e` |

Apply order executed exactly as `w20_carousel/README_ORCHESTRATOR.md` §3 prescribes:
carousel 01→02→03→04, then `w20_d2/01` (its `git apply --check` printed nothing after 01,
so the shared-file hunks still applied) → `w20_d2/02`. The fixture patch was applied later:
its pre-image hash `7eb6a16475967281a6c11f210add74d1784f5796` matched the live file and
`git apply --check` passed; the post-image hash measured
`9e39a4dbb7e293a5d55f7c91945e620bf217c36f` — byte-identical to the patch's own post-image.

## 3. Wave-3 baseline population (pre fixture repair)

`_staging/testrun_w20w3_nullrhi_nullrhi.log.copy` (own `Test Completed` lines):
banner `:2840` `Found 356 automation tests based on 'GrandpaNight+NightWithGrandpa'`,
**354 Success / 2 Fail**, MISSING 0. The two reds:

- `:3534` `Result={Fail} Name={PoolDoesNotSurviveWorldCleanup}` — the PREMISE failed:
  `:3536` `Expected 'premise: every pooled component starts registered with render state
  created — the exact predicate ValidateComponentsRegistration checks (World.cpp:6256)'
  to be true`. Root cause measured the same day: `IsRenderStateCreated()` is RHI-gated —
  `ExecuteRegisterEvents` creates render state only `if(FApp::CanEverRender() && ...)`
  (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\Components\ActorComponent.cpp`,
  read this session), and `FApp::CanEverRender()` is false under `-nullrhi`.
- `:5790` the by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`.

The D2 product fix itself was proven green under RHI the same day:
`_staging/testrun_w20w3_d2base_rhi.log.copy` `:3702` `Found 1` → `:3723`
`Result={Success} Name={PoolDoesNotSurviveWorldCleanup}`.

Carousel tests, same run, all Success: `:3218` OneShotLookupAcceptsThem, `:3232`
PlayMapResolvesTheThreeBeats, `:3247` PositionalCuePlacesTheSource, `:3261`
RosterRegistersTheThreeCues. Registry line `:3208` `[GNLog] director up: registry=64 clips
(generated=52 music=12), ... one-shot pool=12, beds=3, spatial=1`.

## 4. Carousel sabotage (combined edits, one lint-free rebuild)

Edits, by w-build17 before it parked, restored and re-verified by the orchestrator:
`GClipTable`'s `Carousel_SpinUp` row deleted at `GNAudioDirector.cpp:352`; the
`CarouselTurnsByItself` row's SfxClip blanked to `NAME_None` at `GNAudioPlayMap.cpp:112`.
Sabotage build `_staging/w20_sab_car_build.log`; filtered red run over
`GrandpaNight.Audio.Carousel+GrandpaNight.Audio.ClipInventory`.

`_staging/testrun_w20sab_car_nullrhi.log.copy`: `:2863` `Found 5 automation tests based on
'GrandpaNight.Audio.Carousel+GrandpaNight.Audio.ClipInventory'`, **0 Success / 5 Fail**:

| Test | Verdict line | Its own named assertion |
|---|---|---|
| RosterRegistersTheThreeCues | `:2937` | `:2939` `the registry knows 'Carousel_SpinUp' — GClipTable carries it, so the importer's read_clip_table()` (GNAudioCarouselTests.cpp(195)) |
| OneShotLookupAcceptsThem | `:2890` | `:2893` `PlayOneShot accepts 'Carousel_SpinUp' — a Generated-lane row reaches the dry bus` (258) |
| PlayMapResolvesTheThreeBeats | `:2906` | `:2908` `beat CarouselTurnsByItself resolves SfxClip to 'Carousel_Running' (got 'None')`, plus `:2909`/`:2910` the registered-id lines |
| PositionalCuePlacesTheSource | `:2923` | `:2926` `PlayCarouselCue starts Carousel_SpinUp` (420) |
| ClipInventory (collateral) | `:3064` | the on-disk/registry mirror reports the deleted id as an orphan |

All four carousel tests falsified with distinct messages under a stealthy two-edit
sabotage; the play-map message `(got 'None')` can only come from the row edit, the other
three from the roster deletion. Restore: both files made byte-identical to
`_staging/w20_wave3_GNAudioDirector.cpp.bak` and `_staging/w20_wave3_GNAudioPlayMap.cpp.bak`
(`diff -q` clean, re-verified twice — after the carousel restore AND after the D2 sabotage).

## 5. D2 fixture repair — why `NonNullRHI` was not shipped

The orchestrator's first repair added `EAutomationTestFlags::NonNullRHI` (03:59 edit), on
the measured facts that the test passes 1/1 under RHI and that its two-part premise cannot
hold under `-nullrhi`. That flag also REMOVES the test from the `-nullrhi` population —
which is the suite of record — so the defect would have zero coverage in the main suite.

w-ensure's `01_tests_fixture.patch` instead SPLITS the predicate:

- premise and decisive count assert **registration**, observable in both populations;
- the render-state half is asserted only when `FApp::CanEverRender()` is true.

Both load-bearing engine claims were verified against the 5.9 source **this session**:
`ExecuteRegisterEvents` creates render state only `if(FApp::CanEverRender() && !bRenderStateCreated
&& WorldPrivate->Scene && ShouldCreateRenderState())`, and `ExecuteUnregisterEvents` destroys
render state BEFORE clearing `bRegistered` — so "not registered" implies "no render state
created" wherever render state can exist. The patch applied cleanly (section 2).

## 6. Shipped D2 test, sabotage-proven under `-nullrhi`

Sabotage: `if (false && !WorldCleanupHandle.IsValid())` at `GNAudioDirector.cpp` — a
single-line mutation, so it cannot straddle lines the way a comment-out can (the first
comment-out attempt at :491–492 was mis-anchored by the restore's +1 line shift and failed
the build at exit 6; restored and redone). Sabotage build `_staging/w20_sab_d2b_build.log`
exit 0.

`_staging/testrun_w20sab_d2b_nullrhi.log.copy`: `:2856` `Found 1 automation tests based on
'GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup'` — **the test is listed in the
`-nullrhi` roster again**, which is the coverage half of the fix — `0 Success / 1 Fail`,
MISSING 0. Named assertions:

- `:2880` `Expected 'decisive: after the OnWorldCleanup broadcast, 3 pooled UAudioComponent(s)
  outered to the cleaned world are still REGISTERED — HandleWorldCleanup must destroy every
  voice in the cleaned world before ValidateComponentsRegistration runs later in the same
  cleanup (World.cpp:6496)' to be 0, but it was 3.` (GNAudioWorldCleanupTests.cpp(342))
- `:2879` the canvas line proving the split's rationale on the same tick:
  `canvas: FApp::CanEverRender()=0, 0 of 3 pooled component(s) have render state — it is
  created only when CanEverRender() is true (ActorComponent.cpp:2522)`.

The same subscription, against the pre-repair test, was also falsified under RHI
(`_staging/testrun_w20sab_d2_rhi.log.copy` `:3661`, `found 1 / verdict 1 / MISSING 0`).
Both populations therefore carry a measured red-under-sabotage for the D2 fix.
Restore verified: director byte-identical to its `.bak`, `SAB-D2` markers 0.

## 7. Builds

- `_staging/w20_final_build.log` (carousel + D2 product tree, NonNullRHI test):
  `:9` `LINT: PASS - 0 findings across 73 translation units.`, `:184` `Result: Succeeded`,
  `:186` `BUILD_EXIT=0`.
- `_staging/w20_final2_build.log` (final tree: carousel + D2 product + split-predicate
  test): `:9` `LINT: PASS - 0 findings across 73 translation units.`, `:184`
  `Result: Succeeded`, `:186` `BUILD_EXIT=0`.

## 8. Final populations

Counted only from each copy's own `Test Completed` lines, never paired:

- **`-nullrhi`: 356 found / 355 Success / 1 Fail / MISSING 0.**
  `_staging/testrun_w20final_nullrhi_nullrhi.log.copy`, banner `:2875` `Found 356
  automation tests based on 'GrandpaNight+NightWithGrandpa'`; the D2 test is **listed
  and green** — `:3569` `Result={Success} Name={PoolDoesNotSurviveWorldCleanup}`; the only
  red `:5825` is the by-design
  `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`.
  `+1` found and `+2` Success over the wave-3 baseline, exactly the fixture repair (the
  test re-enters the roster and its premise no longer fails under `-nullrhi`).
- **RHI: 363 found / 362 Success / 1 Fail / MISSING 0.**
  `_staging/testrun_w20final_rhi_rhi.log.copy`, banner `:3636` `Found 363 automation
  tests based on 'GrandpaNight+NightWithGrandpa'`; D2 **listed and green under the full
  predicate** — `:4337` `Result={Success} Name={PoolDoesNotSurviveWorldCleanup}`; the only
  red `:6626` is the same by-design chase test. `363 = 358` (pre-wave RHI baseline) `+ 4`
  carousel `+ 1` D2 — arithmetic cross-checked against the roster, not assumed.

## 9. Tree state

`git status --short -- Source/` before the final build: `M` GNAudioDirector.cpp,
GNAudioDirector.h, GNAudioPlayMap.cpp, GNAudioPlayMap.h, GNAudioDirectorTests.cpp;
`??` GNAudioCarouselTests.cpp, GNAudioWorldCleanupTests.cpp. Untracked `Audio/Generated/
Carousel_{SpinUp,Running,Stop}.wav` staged for the editor lane's E8 canonical ingest.

## 10. Lane record

- **w-build17** applied the patches and ran the wave-3 baseline + carousel sabotage before
  parking; its measured artifacts are cited above.
- **w-ensure** produced `w20_d2fix/01_tests_fixture.patch` (its fixture verdict) and was
  stopped by the orchestrator at ~04:15 after its deliverable landed, to freeze the tree
  for the build/run sequence. The patch was reviewed, engine-citation-verified, and adopted.
- **Orchestrator deltas, recorded so the record matches what happened:** applied the
  fixture patch; ran the D2 sabotage cycle twice (old test under RHI, shipped test under
  `-nullrhi`); restored all sabotaged files byte-identically; launched the final builds and
  populations.
