# W99 review — RV19 (audio test lanes)

Date: 2026-12-06
Lane: RV19, read-only review
HEAD: `fabf85f` (working tree not modified by this lane)
Engine in use: UE 5.9 Preview 2 — `NightWithGrandpa.uproject` has `"EngineAssociation": "5.9"`, engine source at `E:\fortnite\UE_5.9\Engine\Source`.

Scope (all read completely, in this session):

- `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp` (3365 lines)
- `Source/GrandpaNight/Tests/GNAudioFootstepTests.cpp` (821 lines)
- `Source/GrandpaNight/Tests/GNAudioVolumeTests.cpp` (245 lines)

Product/supporting files read for behavioural verification:

- `Source/GrandpaNight/GNAudioDirector.h`, `GNAudioDirector.cpp`
- `Source/GrandpaNight/GNMenuSystem.h`, `GNMenuSystem.cpp` (settings resolver, scalar rows)
- `Source/GrandpaNight/GNGameUserSettings.h`, `GNGameUserSettings.cpp`
- `Source/GrandpaNight/GNUIStatics.cpp`
- `Source/GrandpaNight/Character/GNCharacter.h`, `GNCharacter.cpp`
- Engine: `Misc/AutomationTest.h`, `UObject/Class.h`, `UObject/Enum.cpp`, `Sound/AudioSettings.h`, `Private/AudioSettings.cpp`, `Private/AudioDevice.cpp`, `Private/AudioDeviceManager.cpp`, `Private/GameUserSettings.cpp`
- Disk: `Audio/Generated/MANIFEST.md` rows 60–65 and 78–95, and the footstep WAV files themselves.

No build, editor launch, or test run was performed (lane contract), so test-count claims from project docs are not re-verified here.

---

## F1 — HIGH — The "DEFECT 1" report is stale: the product fixed it, the test still reports it live, and the promised regression assertion was never added

Location (re-read this session):

- `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp:71-73` — file header still says
  "ONE GENUINE DEFECT IS DOCUMENTED IN THIS FILE AND REPORTED, NOT PATCHED".
- `GNAudioDirectorTests.cpp:2091-2129` — the DEFECT 1 block: "The per-bed dB in that line is
  ALWAYS 0.0, for every state, forever", with `GNAudioDirector.cpp:1282` cited as the deriver.
- `GNAudioDirectorTests.cpp:2289-2306` — the `AddInfo` "DEFECT 1 evidence" block, which parses
  the dumped rain dB and prints: "the MIXER line reports %d dB. DumpMixerState derives dB from
  VolumeMultiplier, which the FadeIn bed path pins to 1.0 (GNAudioDirector.cpp:981-982 and :1282)".
- `GNAudioDirectorTests.cpp:2125-2128` — the block's own promise: "One line of regression
  coverage: assert the dumped per-bed dB equals the state's documented trim. That is what this
  test becomes once the fix lands."

Product, current (re-read this session):

- `GNAudioDirector.h:436` — `float TargetGainDb = 0.0f;` on `FGNDirectorVoice`.
- `GNAudioDirector.cpp:750` — `Channel.Incoming.TargetGainDb = GainDb;` (same-clip re-assert).
- `GNAudioDirector.cpp:2144` — `Voice.TargetGainDb = VolumeDb;` ("The one place a voice's level
  is recorded").
- `GNAudioDirector.cpp:2802-2812` — `DumpMixerState` prints `Channel.Incoming.TargetGainDb`, and
  its own comment states the old `20*log10(VolumeMultiplier)` was the defect: "it was
  20*log10(1.0), i.e. 0.0 dB for every bed in every state, and the documented arc could not be
  observed in the log at all."
- `GNAudioDirector.cpp:2830-2832` and `:2860-2863` — outgoing beds and the music channel print
  `TargetGainDb` too.

Mechanism: the fix the test's DEFECT block asked for was implemented (a recorded target gain,
printed instead of the multiplier). The test was not updated with the regression assertion the
block itself promised. Worse, the `AddInfo` now prints a false explanation on every run: at the
shipped values it will read e.g. "requested -6.0 dB ... reports -6 dB. DumpMixerState derives dB
from VolumeMultiplier, which the FadeIn bed path pins to 1.0" — the number and the sentence
contradict each other, and the sentence describes code that no longer exists.

Failure scenario: revert the fix (delete `Voice.TargetGainDb = VolumeDb` at `:2144` or restore
the `20*log10(VolumeMultiplier)` print) and every test in the file stays green. The MIXER line
goes back to reporting 0.0 dB for a -6 dB bed, and the only trace is an `AddInfo` that already
claims that is the expected state. The project's audio acceptance pass reads the MIXER line as
evidence (`GNAudioDirector.h:347-353`); this test currently poisons that evidence instead of
guarding it.

Why it matters here specifically: this is the same class of defect the file's own history
records (a test that cannot fail on the code it describes), and the fix is cheap because the
quantity is now observable — the very line the test already captures carries it.

Suggested fix for the implementer wave: delete the DEFECT narrative and the "KNOWN DEFECT 1"
`AddInfo`; assert the parsed rain/wind/room dB against `GExpectedMix` per state (and the music
channel where applicable). This also closes F5 below.

Evidence standard: product lines above re-read this session; the test's parsed value is printed
today, not asserted, at `:2296-2304`.

Confidence: high.

---

## F2 — HIGH — The idempotence assertion races the asynchronous log sink, so a non-idempotent `SetThreatState` passes

Location (re-read this session):

- `GNAudioDirectorTests.cpp:2284-2287`:
  ```cpp
  const int32 LinesBefore = ScopedCapture.Capture.Num();
  Director->SetThreatState(Mix.State);
  TestEqual(..., ScopedCapture.Capture.Num(), LinesBefore);
  ```
- `GNAudioDirectorTests.cpp:967-998` — the same file documents the sink as asynchronous:
  "a line that SetThreatState emitted synchronously is not yet in Lines when the call returns",
  which is why `WaitForLineContaining` exists. The test uses that wait for the positive case at
  `:2214` ("Wait, do not read once"), then reads `Num()` once for the negative case.

Product, current: `GNAudioDirector.cpp:653-684` — `SetThreatState`'s guard is
`if (bMixStarted && ThreatState == NewState) return;` at `:658`; on the non-idempotent path it
re-runs `SetChannelClip` per bed, re-fires the stinger through `PlayOneShot`, then logs
`state -> %s` and calls `DumpMixerState()` at `:682-683`.

Mechanism: `FOutputDeviceRedirector` delivers on its own thread. `SetThreatState` returning does
not mean the lines it emitted have reached `Lines`. The assertion reads `Num()` microseconds
after the call and typically sees no new lines; the lines then arrive, and the next loop
iteration calls `ScopedCapture.Capture.Reset()` at `:2211`, discarding them. The check is a
one-shot negative read of an asynchronous queue, so it can only catch a regression by luck.

Failure scenario: delete the `bMixStarted && ThreatState == NewState` guard (or invert it). In
game, the documented caller reports the threat state every frame, so every frame would re-assert
the bed fades and re-fire the state's stinger (`Stinger_Approach` / `Stinger_Whisper` /
`Stinger_Jumpscare`) into the 12-slot one-shot ring — the machine-gun/clicking failure the guard
exists to prevent. This test would still pass on the overwhelming majority of runs, because the
emitted `state ->`/`MIXER` lines are read before delivery.

Remedy shape: after the second call, wait a bounded interval (e.g. 150–250 ms, or poll for a
short settle window) and then assert the count did not move, so the negative claim is made about
a drained queue rather than an in-flight one.

Confidence: high on the mechanism (the async sink is documented in the same file); the false
pass is probabilistic but heavily favoured by the immediate read.

---

## F3 — MEDIUM — The source-budget assertion omits the music bus: it asserts 18 where the product's own header says 20

Location (re-read this session):

- `GNAudioDirectorTests.cpp:2336-2338`:
  `kVoicesPerBedChannel = 2`; `BedVoices = LiveBedChannels * kVoicesPerBedChannel`;
  `PlannedSources = BedVoices + LiveOneShotPool` (3*2 + 12 = 18).
- `GNAudioDirectorTests.cpp:2373-2375`:
  `TestEqual("the concurrent source count the director actually allocated is 18 …", PlannedSources, 18);`
- `GNAudioDirectorTests.cpp:139-141` also still says "the header budgets 3 beds x 2 voices +
  12 one-shots = 18 of AudioMaxChannels' 32 (GNAudioDirector.h:30-34)".

Product, current:

- `GNAudioDirector.h:96-100`: "3 beds x 2 voices (a crossfade needs the outgoing bed alive) +
  1 music bus x 2 + 12 one-shots = 20 concurrent sources. … (The 18-source figure in the tests
  predates the music bus; 20 is the current number.)"
- `GNAudioDirector.h:1000`, `:1132`, `:1249` describe the music bus as an Incoming/Outgoing pair
  sibling to `BedChannels`.
- `GNAudioDirector.cpp:1530-1537` — `SetMusicBed` calls `RetireChannel(MusicChannel)` and starts
  a new `MusicChannel.Incoming`, so two music components can be alive across a crossfade.

Failure scenario, and it is the exact case the assertion exists for: set a quality level's
`MaxChannels` to 18 (the engine's effective cap path is `FAudioDevice::GetMaxChannels()`,
`AudioDevice.cpp:917-933`, clamped to `MaxSources`; the silent cull is
`AudioDevice.cpp:4321-4323`, `FirstActiveIndex = max(WaveInstances.Num() - CurrentMaxChannels, 0)`,
no log line). The test computes `PlannedSources = 18`, asserts `18 == 18`, then asserts
`18 <= EffectiveCap` — both pass. The real plan is 20, so two voices are silently culled,
possibly the music bus or a footstep. The test reports headroom that does not exist.

Note the irony recorded in the same file: `:2400-2416` criticises the old literal `32` because
"18 <= 8 is false — it would have failed the moment it had been written against live state."
The plan side was only half fixed: it went live on the count of beds and the pool, but it still
omits one of the concurrency pairs the product budgets for.

Confidence: high (direct contradiction between test and product header).

---

## F4 — MEDIUM — `ConfiguredCap <= InitCeiling` is tautological and cannot fail

Location (re-read this session):

- `GNAudioDirectorTests.cpp:2450-2452`:
  ```cpp
  const UAudioSettings* const AudioSettings = GetDefault<UAudioSettings>();
  const int32 ConfiguredCap = FAudioDevice::GetQualityLevelSettings().MaxChannels;
  const int32 InitCeiling = AudioSettings->GetHighestMaxChannels();
  ```
- `GNAudioDirectorTests.cpp:2481-2486` — the assertion that the configured quality level's
  `MaxChannels` "does not exceed the init ceiling, or SetMaxChannels silently refuses it".

Engine, current:

- `AudioSettings.h:337-338`: `GetHighestMaxChannels()` — "Returns the highest value for
  MaxChannels among all quality levels".
- `AudioSettings.cpp:317-323` — implementation takes the max over `QualityLevels`.
- `AudioSettings.cpp:185-188` — `GetQualityLevelSettings(int32)` clamps the requested index and
  returns `QualityLevels[Clamped]`, i.e. an element of the same array.
- `AudioDevice.cpp:434-439` — `FAudioDevice::GetQualityLevelSettings()` returns that element.
- `AudioDeviceManager.cpp:1694-1698` — `Device->Init(..., HighestMaxChannels, ...)` then
  `SetMaxChannels(QualitySettings.MaxChannels)`.
- `AudioDevice.cpp:852-864` — `SetMaxChannels` refuses only when `InMaxChannels > MaxSources`, and
  `MaxSources` is the value passed to `Init` (the same highest max).

Mechanism: `ConfiguredCap` is one element of `QualityLevels`; `InitCeiling` is by definition the
maximum of that same array. "Element <= maximum of the set" is algebraically true for every
possible config. The comparison can only be false if `GetQualityLevelSettings` returned
something outside the array, which its clamp prevents.

Failure scenario: author a dead/absurd quality level, e.g. `MaxChannels=999`, in
`Config/DefaultEngine.ini`. `GetHighestMaxChannels()` becomes 999, `ConfiguredCap` is 999, and
the assertion passes; the device is initialised with 999 sources and never refuses the level.
The assertion that claims to catch "a quality level ABOVE the init ceiling is dead config" has
no input that makes it fail, so it provides no coverage of that property. The meaningful headroom
check is the preceding `PlannedSources <= EffectiveCap` (though see F3 for its understated
plan).

Confidence: high.

---

## F5 — MEDIUM — `MixerArc` is a mirror-vs-mirror arithmetic test; the product's actual trims are never read, and the test stays green if they move

Location (re-read this session):

- `GNAudioDirectorTests.cpp:620-657` — `GBedRms` is a hardcoded copy of MANIFEST §2 values.
- `GNAudioDirectorTests.cpp:680-694` — `GExpectedMix` is a hardcoded copy of the product's
  `BuildStateMix` trims.
- `GNAudioDirectorTests.cpp:704-718` — `ComputeStateTotalDb` sums from those two test-owned
  tables.
- `GNAudioDirectorTests.cpp:1976-1993` — the "documented totals reproduce from the manifest"
  assertion compares that computed value with `DocumentedTotalDb`, another test-owned constant.
- The comment at `:615-618` says "The clip ids are additionally checked against what the
  director REALLY selects, through the [GNLog] MIXER line". Only the clip ids are; the trims are
  not.

Product, current: `GNAudioDirector.cpp:556-650` (`BuildStateMix`) holds the real trims. Its
values currently match `GExpectedMix` exactly (verified trim-by-trim), and the MIXER line now
prints those trims as `TargetGainDb` (`GNAudioDirector.cpp:2810-2812`), so the product's trims
are observable from the test harness — and nothing asserts them.

Failure scenario: change `Attack`'s rain trim from `0.0f` to `-4.0f` in `BuildStateMix`. The
`MixerStateDump` test asserts only `[rain:Rain_Bed_Heavy@` (no number) and passes. `MixerArc`
computes its totals from `GExpectedMix`, still reports -27.6 dBFS, and passes. The shipped mix
is now ~1.5 dB quieter in Attack while two tests certify the old arc. The same applies to a
re-mastered bed WAV: `GBedRms` is a copy of the manifest, no test reads the file's actual RMS,
so a louder `Rain_Bed_Heavy` leaves every assertion green.

This is not a demand to duplicate the table; the fix is now cheap because the product publishes
the value: assert the per-channel `@%.1fdB` parsed from the MIXER line against `GExpectedMix`
(which subsumes F1's promised regression), and/or read the RMS from the WAV in the arc test.

Confidence: high.

---

## F6 — LOW — "No refused id consumed a voice slot" cannot observe a slot or a component that carries no sound

Location (re-read this session):

- `GNAudioDirectorTests.cpp:1657-1666` — after the refusals:
  ```cpp
  int32 PropObservations = 0;
  for (const int32 Bytes : CollectQueuedPcmByteCounts(TestWorld.World))
      PropObservations += (Bytes == GMetalCreak01PcmBytes) ? 1 : 0;
  TestEqual("only the accepted prop is queued; no refused id consumed a voice slot",
      PropObservations, 1);
  ```
- `GNAudioDirectorTests.cpp:856-878` — `CollectQueuedPcmByteCounts` skips any component whose
  `Sound` is null or whose `GetDuration() <= 0`; it counts sounding components only.

Product, current: `GNAudioDirector.cpp:1856-1860` resolves the clip and returns false **before**
the wave/component creation at `:1871-1879` and `:1937-1950`; `AcquireOneShotVoice`
(`:1778-1792`) hands out a free slot and `ReleaseVoice` does not create a component. So today a
refused id leaves nothing behind — but the test's probe cannot distinguish that from a component
that was created and never given a sound.

Failure scenario: a regression moves the `Voice.Component = NewObject<UAudioComponent>` block
above `ResolveClip` (or otherwise creates the component before resolving). Thirteen refused
calls then create up to thirteen registered components. None has a `Sound`, so
`CollectQueuedPcmByteCounts` skips all of them, `PropObservations` stays 1, and the assertion
with the message "no refused id consumed a voice slot" passes. The claim is true in the product,
but the test does not measure it. A direct probe would count all components in the world (the
file already has `CollectComponentsInWorld` in the reverb namespace) and assert the count equals
the accepted plays.

Confidence: high on the mechanism; low practical urgency (the current product ordering is
correct).

---

## F7 — LOW — Documentation and citation drift (four verified items)

These are not product-behaviour defects, but the project's own rule is that a wrong pointer is
worse than a wrong number because it reads as evidence. All listed values were re-read this
session.

1. `GNAudioFootstepTests.cpp:762-769` claims UE 5.8's `FAutomationTestBase` has **no** templated
   `TestEqual` and that uncast enum comparisons "would not compile". The engine actually in use
   (5.9) has `template<typename ValueType> bool TestEqual(const TCHAR*, const ValueType&, const
   ValueType&)` at `AutomationTest.h:2324-2333`. The casts in that file are harmless, but the
   stated reason is false and will mislead the next author (the volume test's uncast
   `TestEqual(..., Rows[0], EGNScalarKind::HDRPaperWhiteNits)` at `GNAudioVolumeTests.cpp:204-211`
   is legal precisely because of that template).

2. `GNAudioDirectorTests.cpp:531-544` says the sorted list below verifies the eighteen values
   asserted in `GExpectedFootsteps` and that it was "cross-checked against MANIFEST.md's Bytes
   column". The arrays at `:554-559` hold WAV **data-chunk** sizes (file size − 44):
   `Footstep_WetConcrete_01.wav` is 29 736 bytes on disk and its data chunk is 29 692, which is
   the array value. The sorted list in the comment (28 882 29 046 … 33 348) and MANIFEST's Bytes
   column (rows :78-95) are **file** sizes — every number is exactly 44 bytes above the array
   value. The arrays are correct (verified against disk and `ReadPcmByteCount` semantics); the
   comment's "verified by sorting the 18" is a sorted list of a different quantity. The
   distinctness claim itself holds for both sets, and the tightest pair (29 692 vs 29 740 = 48
   bytes) is the same pair.

3. Systemic 5.8-era product pointers, with examples re-read this session:
   - `GNAudioDirector.cpp:215` → actual `GOneShotPoolSize` at `:346`.
   - `GNAudioDirector.cpp:1282` (dump) → actual `DumpMixerState` at `:2784`; the db print at
     `:2810-2812`.
   - `GNAudioDirector.cpp:981-982` (bed FadeIn) → actual `:2128-2129`.
   - `GNAudioDirector.cpp:1780` (`Component.bReverb = !bDry2D`) → actual `:2083`.
   - `GNAudioDirector.cpp:1651` (`bAllowSpatialization`) → actual `:1954`.
   - `GNAudioDirector.cpp:1902-1904` (reverb-distance refresh) → actual `:2274-2276`.
   - `GNAudioDirector.cpp:1210-1212` (`PlayEndoOneShot`) → actual `:1419-1464`.
   - `GNAudioDirector.cpp:2708`/`:2696` (`ResolveLocalPlayerController`) → actual `:2757` (the
     call sites are elsewhere).
   - `GNCharacter.h:547` (`OnFootstepTaken`) → actual `:767`.
   - `GNCharacter.cpp:1693` (`ReportNoiseEvent`) → actual call sites `:2163` and `:2168`.
   - Engine: `AudioDevice.cpp:415-420` → actual `GetQualityLevelSettings` at `:434-439`;
     `:824-828` (`SetMaxChannels` refusal) → actual `:860-864`; `:4286-4287` (cull) → actual
     `:4321-4323`.
   The file header at `:23` still says "all read out of the 5.8 install"; the project is UE 5.9
   (`NightWithGrandpa.uproject`). Some 5.8 citations are still correct (e.g. `Class.h:3149` and
   `:3047` for `ContainsExistingMax` / `GetMaxEnumValue`), which is why the drift needs
   re-measuring rather than a blanket rewrite.

4. `GNAudioDirectorTests.cpp:2537-2554` (`FGNScopedCVarRestore`) restores the cvar **value** at
   `ECVF_SetByGameSetting`, and its comment says this means "the restore cannot itself be blocked
   by a higher-priority write". That is backwards in general: GameSetting is below Console,
   Code, Preview and the ini-sourced write priorities. In this test a higher-priority original
   would have made the flip's own write fail first (so the test fails before leaving the cvar
   dirty), which limits the practical risk, but the comment states the opposite of the priority
   order it relies on.

Confidence: high on every item above (line-by-line re-read; disk sizes measured).

---

## Verified clean (positive coverage, so the report is not only negative)

- **Pass/fail inversion sites are handled correctly.** `GNAudioDirectorTests.cpp:2167-2171`,
  `:2223-2226` and `:1849-1851` all take the failure branch with `!TestFalse(...)`, and the
  comments state the semantics correctly. `TestFalse`'s contract is "the assertion passes when
  the value is false" (`AutomationTest.h:2506`), so `bHaveStartupLine` at `:2167` really is true
  when the line was captured. The historical `MixerStateDump` inversion is not present.
- **Every read of `FGNLogCapture::Lines` is mutex-protected** — `Serialize`, `Num`, `LineAt`,
  `Reset`, `LastLineContaining` (`:907-935`, `:956-965`). `WaitForLineContaining` and the
  inventory's `FindLoadedLineFor` are bounded at 5 s and sleep-yield rather than spin.
- **The uncast `EGNScalarKind` comparisons in the volume test are legal** via the 5.9 template
  (`AutomationTest.h:2324-2333`); `EGNScalarKind` is an `enum class : uint8`
  (`GNMenuSystem.h:313`), so this depended on that engine overload — verified rather than assumed.
- **Footstep payload arrays are correct.** All eighteen data-chunk sizes match disk
  (`ReadPcmByteCount` = file size − 44), are mutually distinct, and the tightest pair is 48 bytes
  as claimed; only the comment's sorted list is the wrong quantity (F7.2).
- **`GBedRms` matches MANIFEST §2 exactly** (Park −33.64, Rain_Medium −36.00, Rain_Heavy −29.98,
  Wind_Low −32.19, Wind_Gusty −29.60, RoomTone −33.99; MANIFEST rows 60–65), and the product's
  `BuildStateMix` trims currently match `GExpectedMix` trim-for-trim. The totals and stinger
  relationships reproduce arithmetically within the stated 0.06 dB tolerance; the remaining issue
  is that none of it is read from the product (F5).
- **The music bus is genuinely a two-voice concurrency pair** (`RetireChannel` + new Incoming at
  `GNAudioDirector.cpp:1530-1537`), so the header's 20-source budget is the true worst case and
  the test's 18 is the understatement (F3).
- **`VisibleEnumCount`'s arithmetic is correct for UHT enums**: `ContainsExistingMax()` returns
  true for either `MAX` or `<Prefix>_MAX` (`Enum.cpp:1070-1084`), and `GetMaxEnumValue()` is the
  top value (`Class.h:3047`), so the synthetic-entry subtraction yields the five visible states.
- **The surface mapping test matches the product switch**: `SurfaceType1 → WetConcrete`,
  `2 → Gravel`, `3 → MetalGrate`, default → `WetConcrete` (`GNAudioDirector.cpp:1388-1394`);
  the 0..64 totality walk and the 9999 fallback assertion are meaningful because the product's
  switch has a default arm rather than an out-of-range index.
- **The volume math assertions match the product**: `GetMusicLoudnessGain` is
  `FMath::Pow(10.0f, MusicLoudnessDb / 20.0f)` (`GNGameUserSettings.cpp:3187-3188`) and
  `SetMusicLoudnessDb` clamps to `GetMin/MaxMusicLoudnessDb()` (`:3191-3196`), so the `/20`
  conversion, warm-boot 0 dB default, and clamp-to-−24/+6 cases are all real. A fresh
  `NewObject<UGNGameUserSettings>()` is not config-loaded (the class is not PerObjectConfig;
  `Obj.cpp:529-532` only loads config on PostLoad for those), so the "default is 0 dB" case is
  not machine-dependent.
- **The footstep fixture defects are genuinely fixed in the test**: `InitializeActorsForPlay` plus
  the `AreActorsInitialized` assertion, `SetAsLocalPlayerController`, and the explicit
  `= default`/teardown order are all present and correctly motivated (`GNAudioFootstepTests.cpp:114-223`,
  `:394-399`). The negative pawn test's vacuous-pass risk is guarded by the local-controller and
  possession assertions, and the positive test covers the emitter path.

## Not found (explicitly checked)

- No unused parameters or dead locals in the three lane files beyond the required
  `RunTest(const FString& Parameters)` signature.
- No other assertion that both sides are test-owned within the same expression, apart from the
  `MixerArc` tables (F5) and the now-fixed historical cases the files themselves document.
- No missing include/compile issue from the uncast enum comparisons (F7.1 explains why they are
  legal).
- No second write path for `au.AllowAudioSpatialization` that would invalidate the toggle test's
  "one writer" claim; `UGNUIStatics` and the director both route through the same cvar with
  `ECVF_SetByGameSetting`.

---

Found 7 issue(s).
