# AUDIO_TEST_PLAN — `UGNAudioDirector` automation tests

**Date:** 2026-09-27
**File written:** `E:\GNight\Source\GrandpaNight\Tests\GNAudioDirectorTests.cpp` (new, 1951 lines)
**Module:** `GrandpaNight` (UE 5.8.3, `C:\Users\Ignat\UE5.8\UE_5.8`)
**Test namespace:** `GrandpaNight.Audio.*` — 8 tests, all `ProductFilter`
**Build:** ⛔ **NOT BUILT.** This task was offline-only: no editor, no MCP:8000, no
compiler, no `.uproject`/`Build.cs`/`Config/`/`Content/`/existing-source edits. The
file is written against verified engine APIs (every symbol cited below with
`file:line` from this install) but **it has never been through a compiler.** See
§8 for what that means.

---

## 1. Test list — what each asserts, and how it fails

| # | Test | Asserts | How it fails |
|---|------|---------|--------------|
| 1 | `GrandpaNight.Audio.EnumMirror` | 5 visible states in each enum; each of the 5 names resolves in **both** `EGNThreatAudioState` and `EGNThreatState` to the **same value**, and to the C++ constant; display names match character-for-character across both headers; no audio-only state; the two enums agree **positionally** at every value | Rename a state in one header only → the name stops resolving. Reorder the two enums in lockstep → the five `static_assert`s still pass but the positional walk fails. That is precisely the drift the static_asserts cannot catch. |
| 2 | `GrandpaNight.Audio.FootstepRateLimit` | A 40-call burst that completes inside the gate accepts **exactly 1** step (39 refused); the first call of the burst is the accepted one; a call after the gate plays; the **measured gap** between two accepted plays is ≥ 0.20 s; a burst immediately after an accepted step accepts 0; the gate caps the bus at ≤ 5/s and is looser than GNCharacter's 3.33/s sprint cadence | Delete or zero the gate (`GNAudioDirector.cpp:706-711`) → the burst accepts 40, the measured gap collapses to microseconds, the second burst accepts 39. A world-less environment fails the *first-call* assertion by name instead of masquerading as a pass. |
| 3 | `GrandpaNight.Audio.SurfaceVariants` | All 18 footstep ids are named `Prefix_01..06` and exist as 16-bit PCM at their measured sizes; the 18 sizes are mutually distinct; 48 live calls per surface queue **only** that surface's clips and nothing non-footstep; ≥ 3 distinct variants appear; variants **01 and 06 are both reached** | Always-index-0 → 1 distinct variant, fails. `RandRange(0, Num-2)` → ≥ 3 distinct passes but variant 06 is never reached, fails. A cross-surface table bug → a foreign size is observed, fails. |
| 4 | `GrandpaNight.Audio.VoiceIsolation` | `Audio/Generated` = 49 clips, `Audio/Voice` = 44, **zero shared base names**; `Audio/Voice/ignat_01_en.wav` exists while `Audio/Generated/ignat_01.wav` does not; a generated prop **is** accepted (positive control); 5 voice ids are refused by both `PlayOneShot` and `PlayEndoOneShot`; a path-traversal id, `NAME_None` and a misspelled id are refused; only the accepted prop is queued | Copy a voice WAV into `Audio/Generated` → the shared-names assertion fails. Remove the positive control and the refusals would pass vacuously; the control is asserted first and separately, and its failure message says so. A refused id that consumed a pooled slot fails the last assertion. |
| 5 | `GrandpaNight.Audio.ClipInventory` | Directory holds exactly 49 WAVs; the 49 mirrored ids are distinct; **every** id has a file; **every** file is registered; all 49 parse as 1–8ch/16-bit PCM; total PCM ≈ 9.5 MB; exactly 6 clips are flagged looped and each exists; exactly 2 thunder clips; the **director's own private registry** accepts all 49 on the 2D path and all 49 on the spatial path | Rename a file → "id without a file". Add a file → "orphan". Add an id to the director without a file → part 4 refuses it. A file that would fail the engine's 16-bit gate at load time is caught here instead of becoming a silent gap in the mix. Part 4 is what stops parts 1–3 from being a test of a *copy* of the table. |
| 6 | `GrandpaNight.Audio.MixerArc` | Each state's total reproduces from the MANIFEST RMS + the .cpp trims as an incoherent power sum, within 0.06 dB of the documented figure; Wander ≤ Stalk ≤ Charge ≤ Attack; **Retreat < Wander**; Attack is loudest, Retreat quietest; span 9–12 dB; no state ≥ 0 dBFS; Wander and Retreat fire no stinger; the three stingers sit where the .cpp says (Approach +16.9 dB over its bed, Whisper −11.9 dB under, Jumpscare +14.8 dB over with 0.00 dB trim) | Edit any trim in `BuildStateMix` without updating the documented totals → the power-sum assertion fires. Flatten the arc → the ordering assertions fire. See the **ordering caveat** below. |
| 7 | `GrandpaNight.Audio.MixerStateDump` | For each of the 5 states, one `[GNLog] MIXER` line is emitted, naming the state and the **three bed clips the director really selected**; the line carries all seven documented fields (`xfade=`, pool `/12`, `retiring=`, `cached=`, `spatial=`, `listener=`, `step_gate=`); re-reporting the same state emits nothing (idempotence); 3×2+12 = 18 sources ≤ the 32-voice cap | Change a mix-table clip id → the substring assertion fires. Break idempotence → the second `SetThreatState` emits a line. **Also reports Defect 1 below via `AddInfo` — deliberately not asserted.** |
| 8 | `GrandpaNight.Audio.SpatialToggle` | `au.AllowAudioSpatialization` is registered; the director's read matches the cvar before any write; each flip is written and read back; a direct cvar write is visible through the director immediately; the director **adopts** an externally set value rather than fighting it; the write priority is exactly `ECVF_SetByGameSetting` and beats `ECVF_SetByScalability`; 240 alternating per-frame calls (4 s at 60 fps) fire no assertion and land on the last call; redundant same-value calls are no-ops; `UGNUIStatics` writes the same cvar, so menu and director cannot drift | A cached read-back → the read-through assertions fail. A console-priority write → the priority assertion fails (this is the `r.Lumen.HardwareRayTracing` failure mode, `GNUIStatics.cpp:344-352`). Per-frame use that asserts or crashes → caught by the 240-call loop. The cvar is restored to its **original** value on every exit path. |

### ⚠ Ordering caveat on test 6 — the brief's phrasing is false, and the test says so

The brief asked to "assert the 5 state gains are **non-decreasing in the documented
order**". **They are not, and must not be.** The documented sequence is
`-37.3 / -35.9 / -30.6 / -27.6 / -37.7` dBFS
(`GNAudioDirector.cpp:384-391`), and `Retreat` (−37.7) is *quieter* than `Wander`
(−37.3). That is the design, stated in the .cpp's own summary: *"a ~10 dB arc from
patrol to lunge, and the two 'he has gone' states sit back at the bottom"*
(`GNAudioDirector.cpp:393-394`).

The test therefore asserts monotonicity over the **escalation** order
`Wander → Stalk → Charge → Attack`, and asserts `Retreat` dropping back below
`Wander` as its **own** property. A literal 5-value monotonic assertion would have
been red on arrival against correct code. **This is a spec error, not a code
defect.**

---

## 2. Defect found — REPORTED, NOT PATCHED

`GNAudioDirector.h/.cpp` were not in this task's writable set, so the fix is
documented rather than applied.

### DEFECT 1 — `DumpMixerState()` reports `0.0 dB` for every bed, always

**Severity:** medium. No gameplay or mix impact — the audio is correct. It breaks
the project's own declared evidence path for the audio acceptance pass.

**The claim being made** (`GNAudioDirector.h:347-353`): the `[GNLog] MIXER` line
is "the call the audio acceptance pass hangs off", and the .cpp adds
(`GNAudioDirector.cpp:1278-1281`): the level is *"Reported in dB, matching the mix
table's units, so a dumped gain can be compared with the BuildStateMix numbers
directly."*

**What actually happens:**

- `GNAudioDirector.cpp:1282` prints
  `20 * log10(max(Component->VolumeMultiplier, KINDA_SMALL_NUMBER))`.
- The bed path calls `SetVolumeMultiplier(1.0f)` and then
  `Component.FadeIn(CrossfadeSeconds, DbToLinear(GainDb), 0.0f, SCurve)`
  (`GNAudioDirector.cpp:981-982`).
- `UAudioComponent::FadeIn` does **not** touch `VolumeMultiplier` — it only fills
  `PlayInternalRequestData` (`AudioComponent.cpp`, `UAudioComponent::FadeIn`).
  So the multiplier stays pinned at `1.0`, and the printout reads `0.0 dB` for a
  `−6 dB` target. `0.0 dB` is what you get from `1.0` through that expression,
  every time.
- The only path leaving a non-`1` multiplier on a bed is the re-assert branch in
  `SetChannelClip` (`GNAudioDirector.cpp:530-533`), which fires only when a state
  change keeps the **same** clip. `Charge → Attack` does exactly that for the
  rain and wind channels — so even the non-zero case reports the multiplier it
  just set, not the whole mix.

**Failing case:** run any state transition and grep the log. Expected
`beds=[rain:Park_Ambience@-6.0dB]`; observed `beds=[rain:Park_Ambience@0.0dB]`.
The documented arc (`-37.3 / -35.9 / -30.6 / -27.6 / -37.7 dBFS`) is **not
observable in the log at all**, and the five-state arc cannot be verified by the
method the header advertises.

**Exact fix (3 steps, for whoever owns `GNAudioDirector.h/.cpp`):**

1. Add a per-channel target next to the existing state block
   (`GNAudioDirector.h:503-521`):
   ```cpp
   /** Target trim per ambience channel, in dB. Set by SetChannelClip from the
       GainDb it is already handed; this is what DumpMixerState reports, because
       the live VolumeMultiplier is pinned to 1.0 on the FadeIn bed path. */
   TArray<float> ChannelTargetGainDb;
   ```
   Size it in `Initialize` alongside `BedChannels.SetNum(...)`
   (`GNAudioDirector.cpp:245`), and set it in `SetChannelClip` at the three
   existing sites that already hold a `GainDb` (`:517` the silent-retire branch,
   `:532` the re-assert branch, `:539` the new-bed branch). Clear it in
   `ReleaseVoice` and `RetireChannel` alongside the existing `ClipId` resets.
2. In `DumpMixerState` (`:1280-1282`) print that value instead of deriving dB
   from the multiplier:
   ```cpp
   Beds += FString::Printf(TEXT("[%s:%s@%.1fdB]"), ChannelNames[Index],
       *Channel.Incoming.ClipId.ToString(), ChannelTargetGainDb[Index]);
   ```
   If the running fader position is also wanted, keep the multiplier as a
   separate `@live` field — during a fade the two genuinely differ, and conflating
   them is what produced this bug.
3. One line of regression coverage: assert the dumped per-bed dB equals the
   state's documented trim. That is what test 7 becomes once the fix lands. It is
   deliberately **not** asserted today, because asserting `0.0` would lock the
   defect in. Test 7 reports the observed value through `AddInfo` on every state
   instead, so a run shows the defect without failing on it.

**Not a defect, checked and cleared:** the `static_assert` block
(`GNAudioDirector.h:99-104`) is correct and complete, and the five state pairs
`Wander/Stalk/Charge/Attack/Retreat` really do map name-to-name — verified both by
reading `GNGameTypes.h:11-15` against `GNAudioDirector.h:89-93` and by test 1.

---

## 3. Build.cs — no line is required

**Answer: none. The test file compiles with `GrandpaNight.Build.cs` exactly as it
stands today. Nothing to apply.**

Two independent facts establish this:

1. **UBT compiles every `.cpp` under the module directory, recursively.** A
   `Tests\` subfolder is not a separate module — UBT has no per-folder module
   concept. There is no `GrandpaNight.Tests` module to register, so there is no
   `.Build.cs` to edit and no `ExtraModuleNames` to add.
2. **The module root is already an include path — proven twice, in-project.**
   - `Tests\GNNitMathTests.cpp`, a pre-existing file in *this very folder*, opens
     with `#include "GNNitCalibration.h"`. That header is at the module root, not
     in `Tests\`, so the same-directory rule misses and the include path must be
     resolving it. My file uses the identical pattern for
     `#include "GNAudioDirector.h"`.
   - `GrandpaNightGameMode.cpp` (at `Source\GrandpaNight\GrandpaNightGameMode.cpp`)
     contains `#include "Character/GNCharacter.h"` — likewise not resolvable
     relative to its own directory.

`Misc/AutomationTest.h` needs no new dependency either: it lives in
`Runtime/Core/Public/`, and `Core` is already the first entry in
`PublicDependencyModuleNames`.

**For reference only — the line that WOULD be needed** if a future test in this
folder started using editor-only API (`UnrealEditorSubsystem`,
`FEditorUtilityLibrary`, asset-registry helpers), which this file deliberately
avoids so it can run in `-game` and under Gauntlet's `-nullrhi -nosound` worker
line (`BatchProcessCoordinator.cpp:425`):

```csharp
// in GrandpaNight.Build.cs -> PrivateDependencyModuleNames
"UnrealEd",
```

Adding it now would be wrong: it hard-links the editor into a shipping module and
would let an editor-only dependency slip into a packaged build. The current file
needs nothing.

---

## 4. How to run

### 4.1 From the editor

1. Build the editor target (the file must be compiled first — see §8).
2. **Tools → Session Frontend** (or `Window → Test Automation`).
3. Tick **`Product`** under the filters — every test here is `ProductFilter`, and
   the `static_assert` at `AutomationTest.h:4128-4134` requires exactly one filter
   flag, so the tests are invisible to a `SmokeFilter` sweep.
4. In the search box type `GrandpaNight.Audio` (8 hits) or
   `GrandpaNight.Audio.EnumMirror` (1 hit).
5. **Start Tests**. Results land in the Session Frontend and in
   `Saved/Logs/NightWithGrandpa.log`.

### 4.2 From the command line

Every flag below was read out of this install, not assumed.

```powershell
# Editor, unattended. VERIFIED: -testexit is parsed at LaunchEngineLoop.cpp:1923
# and matches a log substring; the phrase it should match is emitted at
# AutomationCommandline.cpp:122 as "...Automation Test Queue Empty %d tests
# performed." -nopause is used in the engine's own worker invocation string at
# BatchProcessCoordinator.cpp:425.
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" `
  "E:\GNight\NightWithGrandpa.uproject" `
  -ExecCmds="Automation RunTests GrandpaNight.Audio" `
  -unattended -nopause `
  -testexit="Automation Test Queue Empty" `
  -log
```

```powershell
# Same, packaged client (proves the tests need no editor).
& "E:\GNight\Binaries\Win64\NightWithGrandpa.exe" `
  -ExecCmds="Automation RunTests GrandpaNight.Audio" `
  -unattended -nopause `
  -testexit="Automation Test Queue Empty" `
  -nullrhi -nosound `
  -log
```

The `-nullrhi -nosound` form is the important one: it is what Gauntlet uses
(`BatchProcessCoordinator.cpp:425`) and it is why no test here carries
`NonNullRHI` or `RequiresUser`.

**Useful variations**

| Goal | Command |
|---|---|
| List without running | `-ExecCmds="Automation List"` (emits `Found %d Automation Tests`, `AutomationCommandline.cpp:333`) |
| One test | `-ExecCmds="Automation RunTests GrandpaNight.Audio.FootstepRateLimit"` |
| All product tests in the project | `-ExecCmds="Automation RunTests GrandpaNight"` |
| Confirm the filter matters | A `SmokeFilter` sweep finds 0 of these 8 — by design |

**Flags used, and why each is right**

| Flag | Verified at | Notes |
|---|---|---|
| `-ExecCmds=` | `LaunchIOS.cpp:736`, `LaunchMac.cpp:116` (as `-execcmds=`) | `FParse::Value` is case-insensitive. |
| `-testexit="<phrase>"` | `LaunchEngineLoop.cpp:1923` | Matches a **log substring**, not a test name. The guard at `:421` ignores any line that itself contains `-testexit=`, so the echo of the command line cannot self-trigger an early exit. |
| `"Automation Test Queue Empty"` | `AutomationCommandline.cpp:122` | The exact log text. This phrase is correct. |
| `-unattended` | `LaunchWindows.cpp:211` | |
| `-nopause` | `BatchProcessCoordinator.cpp:425` | Present in the engine's own worker command line. |
| `-nullrhi` / `-nosound` | `BatchProcessCoordinator.cpp:425` | Proves no test needs RHI or an audio device. |

### 4.3 Reading the results

- Per-test pass/fail: Session Frontend, or `grep` the log for
  `LogAutomationController` / `LogAutomationCommandLine`.
- The mixer evidence the tests exercise: `Select-String -Path
  E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern '\[GNLog\] MIXER'`.
- Defect 1 will appear on every mixer run as a `LogAutomationController` info
  line beginning `KNOWN DEFECT 1 —`.

---

## 5. Verified engine facts this file is built against

Every one of these was read out of `C:\Users\Ignat\UE5.8\UE_5.8` on this date.
**Nothing here is assumed** — this project has already been bitten once by an
agent inventing an enum or flag name.

| Fact | Value | Source |
|---|---|---|
| Test macro | `IMPLEMENT_SIMPLE_AUTOMATION_TEST` | `AutomationTest.h:4110-4111`, defined `:4121` |
| Macro requirements | ≥ 1 application-context flag; **exactly 1** filter flag (compared with `==`, so not `ProductFilter\|Perf`) | `AutomationTest.h:4127-4134` |
| App-context mask | `EAutomationTestFlags_ApplicationContextMask` (namespace-scope, **not** an enumerator) | `AutomationTest.h:144` |
| `EditorContext` | `0x00000001` | `AutomationTest.h:93` |
| `ClientContext` | `0x00000002` | `AutomationTest.h:95` |
| `NonNullRHI` | `0x00000100` — **exists**, deliberately unused | `AutomationTest.h:105` |
| `RequiresUser` | `0x00000200` — **exists**, deliberately unused | `AutomationTest.h:107` |
| `ProductFilter` | `0x04000000` | `AutomationTest.h:133` |
| `ENUM_CLASS_FLAGS(EAutomationTestFlags)` | makes `\|` legal | `AutomationTest.h:142` |
| Flags used | `EditorContext \| ClientContext \| ProductFilter` | one app flag pair + one filter |
| `NumEnumerateEntries()` | **does not exist in 5.8** — absent from all of `Runtime/CoreUObject/Public/UObject`. Replaced by `GetMaxEnumValue()` + `ContainsExistingMax()` | `Class.h:3047`, `:3149` |
| UHT appends a hidden `MAX` | `checkfSlow(ContainsExistingMax(), "Enums from UHT should contain a max value...")` | `Enum.cpp:1099` |
| `GetValueByNameString` strips the namespace | so `"Charge"` and `"EGNThreatState::Charge"` both work | `Enum.cpp:1057` → `:1090-1100` |
| `UEnum::GetValueAsString` one-arg form | exists as a template overload alongside the two-arg form | `Class.h:3361` (two-arg at `:3264`) |
| `FPlatformTime::Sleep` | **does not exist** — `FPlatformProcess::Sleep(float)` is the one | `GenericPlatformProcess.h`, `WindowsPlatformProcess.h` |
| `FPlatformProcess::ConditionalSleep(cb, interval)` | polls the condition, sleeping between checks | declared `GenericPlatformProcess.h`, defined `GenericPlatformProcess.cpp:443-451` |
| `FOutputDevice::Serialize` | pure virtual in the **3-arg** form; the 4-arg `Time` overload merely forwards into it | `OutputDevice.h:150` / `:151` |
| `GLog` global | **gone in 5.8** — use `FOutputDeviceRedirector::Get()` | `OutputDeviceRedirector.h` |
| `IConsoleVariable::Set(int32, EConsoleVariableFlags)` | exists as a template forwarding to the `FSetContext` form | `IConsoleManager.h:765-769` |
| `ECVF_SetByMask` / `SetByGameSetting` / `SetByConsole` / `SetByScalability` | `0xff000000` / `0x03000000` / `0x10000000` / `0x02000000` | `IConsoleManager.h:150, 161, 187, 159` |
| `IConsoleVariable::GetFlags()` | inherited from `IConsoleObject` | `IConsoleManager.h:399` (class), `:438` (method), `:577` (inheritance) |
| `UGameInstance::InitializeStandalone` | creates a world context + dummy `UWorld`, then `Init()` | `GameInstance.cpp` |
| `Init()` runs `SubsystemCollection.Initialize(this)` | so `GetSubsystem<>()` is live with no PIE | `GameInstance.cpp:129` |
| `Shutdown()` runs `SubsystemCollection.Deinitialize()` | why teardown order is `Shutdown → DestroyWorldContext → DestroyWorld` | `GameInstance.cpp:167` |
| `UEngine::DestroyWorldContext` | removes the entry from `WorldList` | `UnrealEngine.cpp` |
| `UWorld::DestroyWorld(bool, UWorld*)` | | `World.h:3380` |

## 6. Source values every expected number is justified from

| Value | Where it came from |
|---|---|
| **49 clips** | `Get-ChildItem E:\GNight\Audio\Generated -Filter *.wav -File` → **49**. Corroborated by `MANIFEST.md:165` ("Totals: 49 files, 104.15 s of audio, 9.5 MB on disk") and by the section headers 6+2+18+11+4+8 = 49 (`:56`, `:67`, `:74`, `:97`, `:113`, `:122`). |
| **44 voice lines** | `Get-ChildItem E:\GNight\Audio\Voice -File -Filter *.wav` → **44** (22 lines × `{_ru,_en}`). |
| 18 footstep payload sizes | `Get-ChildItem … -Filter Footstep_*.wav` file lengths, minus each file's 44-byte header, cross-checked against `MANIFEST.md:78-95`. All 18 distinct; tightest pair 48 bytes (0.5 ms), which is why the test compares bytes and never rounded ms. |
| `Metal_Creak_01` = 88266 B PCM | 88310 B file length − 44 B header. |
| Bed RMS −33.64 / −36.00 / −29.98 / −32.19 / −29.60 / −33.99 | `MANIFEST.md:65, :60, :61, :62, :63, :64` |
| Stinger RMS −15.05 / −12.86 / −34.55 | `MANIFEST.md:117, :118, :119` |
| State totals −37.3/−35.9/−30.6/−27.6/−37.7 | `GNAudioDirector.cpp:384-391` — and each is **recomputed** from the RMS + trims and matched within 0.06 dB rather than being hardcoded as a pass |
| Per-channel trims | `GNAudioDirector.cpp:403-405, 413-420, 424-431, 435-445, 451-453` |
| Gate 0.20 s, 5/s ceiling, 3.33/s sprint | `GNAudioDirector.h:365-373` |
| One-shot pool 12, 18 sources, 32-voice cap | `GNAudioDirector.cpp:215`, `GNAudioDirector.h:30-34` |
| 49-id mirror | `GNAudioDirector.cpp:165-210` |
| Loop-band flag on the 6 beds | `GNAudioDirector.h:153`, `:520` |
| Seed `FCrc::StrCrc32("GNAudioDirector.v1")` | `GNAudioDirector.cpp:262` |
| `au.AllowAudioSpatialization` registered as int32 | `Audio.cpp:74-80` (via `GNUIStatics.cpp:37, 303-320`) |

## 7. Limits of this suite, stated honestly

- **Not compiled.** See §8.
- **The crossfade is untested.** It is an audio-thread fader ramp
  (`UAudioComponent::FadeOut`, `AudioComponent.h:511`); observing it needs a
  running mix and a clock. Only its headless-visible consequence — the clip-id
  transition — is covered, by test 7.
- **Nothing here can hear.** Test 6 pins the *numbers* the mix was computed from
  and their internal consistency. Whether the mix *sounds* right is still a human
  listen, and no headless test can substitute for that.
- **The 5-state arc is not observable in the log** until Defect 1 is fixed. Test 7
  covers the clip ids and the field set, and reports the dB problem without
  asserting it.
- **The 0.06 dB RMS constants are a snapshot.** They mirror `MANIFEST.md §2`. If
  the generator is re-run and the levels change, test 6 fails and the constants
  must be refreshed from the new manifest — which is the intended behaviour, not
  a nuisance.
- **`Macro`-level coverage only.** `EGNSurface` is the whole of its domain
  (3 values, `GNAudioDirector.h:113-121`) and the table test covers all three;
  `EGNAmbienceChannel` is 3 values + `Count` and the dump test covers all three.

## 8. Verification status of this file — read this before trusting it

**What was verified:** every engine symbol, flag name, enum name, macro
signature, overload set and API arity used by the file was read out of the 5.8
install and is cited in §5 with `file:line`. Every expected value is justified
from a directory listing, a code line or a manifest row in §6. Structural checks
run: braces balanced (170/170), parens balanced (1029/1029), **0** split `TEXT()`
literals — those seven were found and fixed, because `TEXT("a" "b")` expands to
`L"a" "b"` and is a hard compile error — **0** `TODO`/`FIXME`/`#if 0`/stubs, **0**
space-indented lines (tabs throughout), **0** lines with unbalanced quotes.

**What was NOT verified: it does not compile yet.** No compiler was run, by task
constraint. Treat the first build as the real test of this file. The most likely
failure sites, in order:

1. Overload resolution on `TestEqual` — the header has both non-template
   overloads and a `template <typename ValueType>` fallback
   (`AutomationTest.h:2186`, `:2197`); the calls here were checked against the
   declared overload set but not against a compiler.
2. `TMap<EGNThreatAudioState, double>` key hashing (should be fine — UE
   provides a generic `GetTypeHash` for enums).
3. The local `struct FGNScopedCVarRestore` inside a function with a non-trivial
   destructor.

**The Build.cs change is not needed** (§3), so the first build is a plain
rebuild of the existing target with no config edit.

---

## 9. 12-line summary

1. **8 tests**, all `GrandpaNight.Audio.*`, all `ProductFilter`:
   `EnumMirror`, `FootstepRateLimit`, `SurfaceVariants`, `VoiceIsolation`,
   `ClipInventory`, `MixerArc`, `MixerStateDump`, `SpatialToggle`.
2. **EnumMirror** — 5 states each; each name resolved in *both* enums to the same
   value and to the C++ constant; display names identical; positional agreement.
3. **FootstepRateLimit** — a burst faster than the 0.20 s gate accepts *exactly
   one* step; a step after the gate plays; the **measured** gap between two
   accepted plays ≥ 0.20 s; a second burst accepts 0.
4. **SurfaceVariants** — 18 ids named and present at their measured sizes; 48
   live calls per surface queue only that surface's clips; ≥ 3 distinct variants;
   variants 01 **and** 06 both reached.
5. **VoiceIsolation** — 49 generated vs 44 voice files with zero shared base
   names; a generated prop **is** accepted (positive control); 5 voice ids refused
   by both `PlayOneShot` and `PlayEndoOneShot`; traversal, `NAME_None` and a typo
   refused; no refused id consumed a pooled slot.
6. **ClipInventory** — 49 on disk, 49 mirrored ids, set-equal both ways; all
   parse as 1–8ch/16-bit; ≈ 9.5 MB; exactly 6 looped and 2 thunder; and the
   director's *own private registry* accepts all 49 on both the 2D and spatial
   paths, which is what stops the first three parts being a test of a copy.
7. **MixerArc** — every state's total recomputed from MANIFEST RMS + the .cpp
   trims and matched to the documented figure within 0.06 dB; Wander ≤ Stalk ≤
   Charge ≤ Attack; **Retreat < Wander**; Attack loudest / Retreat quietest; span
   9–12 dB; each stinger asserted against its own stated intent.
8. **MixerStateDump** — per state: one MIXER line, the three bed clip ids the
   director *really* selected, all seven documented fields, and idempotence.
9. **SpatialToggle** — flip writes `au.AllowAudioSpatialization` and reads back;
   an external cvar write is visible immediately and is *adopted*, not fought;
   priority is exactly `ECVF_SetByGameSetting` (never console); 240 per-frame
   calls are safe; `UGNUIStatics` writes the same cvar. Original value restored.
10. **Real clip count verified from disk: 49** (`Get-ChildItem …\Audio\Generated
    -Filter *.wav`), corroborated by `MANIFEST.md:165` and the 6+2+18+11+4+8
    section headers. Voice count 44, also measured.
11. **Enum-drift result: PASS, no drift** — all five pairs map name-to-name, and
    the `static_assert` block is correct and complete. **Genuine defect found:
    Defect 1 — `DumpMixerState()` prints `0.0 dB` for every bed on every state,
    forever**, because the `FadeIn` bed path pins `VolumeMultiplier` to 1.0 while
    `:1282` derives dB from it; the documented arc is therefore not observable in
    the log. Not patched (not writable); exact 3-step fix in §2.
12. **Rate-limit determinism: real clock, no fake clock** — the gate reads
    `FPlatformTime::Seconds()` directly (`GNAudioDirector.cpp:706`) with no
    injection seam, and the director is not writable, so the test instead
    (a) asserts its own premise that the burst finished inside the gate,
    (b) waits on a deadline via `FPlatformProcess::ConditionalSleep` rather than
    assuming a sleep, and (c) measures the gap between two accepted plays, which
    is the invariant that collapses if the gate is removed. **Build.cs: no line
    needed** — `Tests\GNNitMathTests.cpp` already proves the pattern. **Run:**
    `-ExecCmds="Automation RunTests GrandpaNight.Audio" -unattended -nopause
    -testexit="Automation Test Queue Empty"`.
