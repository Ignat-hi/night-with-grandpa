# Test remediation — 2026-09-30

**Lane:** test-remediation. **Files owned and written:** `Source/GrandpaNight/Tests/GNSubtitleTests.cpp`,
`Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp`, this file. Nothing else was touched.

**Engine:** UE 5.8.3, MSVC 14.44.35207. Build green: `Result: Succeeded` on `GrandpaNightEditor Win64 Development`.
**Run:** `_staging\testrun_remediation2.log` (4421 lines), filter `GrandpaNight+NightWithGrandpa`, `-nullrhi -unattended`.

---

## 0. Headline numbers

| | count | source |
|---|---|---|
| **DECLARED** (framework-resolved) | **100** | `Found 100 automation tests based on 'GrandpaNight+NightWithGrandpa'` |
| — rooted `GrandpaNight.*` | 16 | parsed from the 100 names the framework printed |
| — rooted `NightWithGrandpa.*` | 84 | same |
| **EXECUTED** (verdicts reached) | **100** | 100 `Test Completed. Result={…}` lines |
| **PASSING** | **98** | `Result={Success}` |
| **FAILING** | **2** | `Result={Fail}` — `MixerStateDump`, `SpatialToggle` |
| **No verdict** | **0** | was 16 before this lane |
| Fatal errors / crashes | 0 | `Fatal error` → 0 lines, `Cannot generate unique name` → 0 lines |

`**** TEST COMPLETE. EXIT CODE: -1 ****` / process exit **255** is the *normal* "the suite had
failures" code, not a crash. The log says so explicitly:
`LogAutomationCommandLine: Display: Setting GIsCriticalError due to test failures (will cause non-zero exit code).`
Before the crash fix the same run exited **3** via `RequestExitWithStatus(1, 3, LaunchWindowsStartup.ExceptionHandler)`.

### The declared count is 100, not 85 — and that is not this lane's doing

The brief states 85 declared (69 + 16). The `16` is unchanged and entirely mine. The other
number moved **during this session**, because a concurrent lane added tests to files this lane
does not own:

- `_staging\testrun_remediation.log` (07:52 run) → `Found 85`
- `_staging\testrun_remediation2.log` (10:19 run) → `Found 100`

Cause, measured: `Source\GrandpaNight\Tests\GNLoadingScreenTests.cpp` is **new**, mtime
30.09 **10:00** — a file that did not exist when this lane started. Alongside it,
`GNMenuWidgetTests.cpp` (09:45) and `GNMenuWidgetRenderTests.cpp` (09:56) were rewritten. Their
`NightWithGrandpa.*` tests are the +15. **Do not treat 85 as the current denominator.**

### Baseline, for the delta

The pre-existing standard-command log `_staging\testrun_pc.log` reads
`Found 68 automation tests based on 'NightWithGrandpa'`, and **0 of the 16** `GrandpaNight.*`
names appear anywhere in it. Instrument proof that the zero is real and not a broken search:
in that same file `AutomationTest` matches **23** lines and `NightWithGrandpa` matches **353**.
Logged with `FileShare::ReadWrite`, counting *lines*, never `Select-String .Matches.Count`.

So: **0 of 16 had a verdict before; 16 of 16 have one now.**

---

## 1. FIX 1 — the WAV `fmt ` off-by-two (test-side bug, good audio reported broken)

`Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp:282-283`

```cpp
- Channels   = ReadU16(Cursor);
- SampleRate = static_cast<int32>(ReadU32(Cursor + 2));
+ Channels   = ReadU16(Cursor + 2);
+ SampleRate = static_cast<int32>(ReadU32(Cursor + 4));
  BitsPerSample = ReadU16(Cursor + 14);   // was already correct
```

`Cursor` already points past the 8-byte chunk header, so the canonical `fmt ` payload is
`+0 wFormatTag, +2 nChannels, +4 nSamplesPerSec, +8 nAvgBytesPerSec, +12 nBlockAlign,
+14 wBitsPerSample`. The old code read `wFormatTag` as the channel count and straddled
`nChannels`/`nSamplesPerSec` as one u32.

**Proved against the real bytes on disk**, not inferred. Header of `Audio\Generated\Bucket_Drop.wav`
(bytes 0..43): `52 49 46 46 A4 24 01 00 57 41 56 45 66 6D 74 20 10 00 00 00 01 00 01 00 80 BB 00 00 00 77 01 00 02 00 10 00 64 61 74 61 80 24 01 00`

- fmt payload at 20: `wFormatTag=1  nChannels=1  nSamplesPerSec=48000  wBitsPerSample=16`
- old reader → `SampleRate = 0xBB800001 = -1149239295` — **exactly** the figure in the brief
- new reader → `SampleRate = 48000`, `Channels = 1`, `Bits = 16`
- `fmt ` at 12, `data` at 36; every file in `Audio/Generated` is 1ch/48 kHz/16-bit

`ReadPcmByteCount`'s own gate (`:292`, `BitsPerSample != 16 || Channels < 1 || Channels > 8 || SampleRate <= 0`)
therefore rejected all 49 files.

**Result — the audio was always fine, as the brief said:**

```
Success GrandpaNight.Audio.ClipInventory
Success GrandpaNight.Audio.SurfaceVariants
```

**The shipping parser was not touched.** `GNAudioDirector.cpp:163-169` is correct and is not
mine to edit, so the test's offsets were corrected in place. The logic is deliberately **not**
shared: it would mean editing `GNAudioDirector.cpp`. The two are now pinned to each other by
comment (`GNAudioDirector.cpp:163-169` cited from the test) rather than by code.

### A divergence left in place, deliberately

The test's gate demands `BitsPerSample == 16`. The shipping parser accepts **16 or 24**
(`GNAudioDirector.cpp:174`) because `Audio/Music/` is 24-bit. The test only scans
`Audio/Generated`, which is entirely 16-bit, so it passes — but the test's stated gate is
*stricter* than the product's, and its comment cites "the engine gate". Not changed: loosening a
gate nobody asked about is exactly the kind of edit that hides a real regression later.

---

## 2. FIX 2 — the crash. ⛔ THE BRIEF'S ROOT CAUSE WAS WRONG

### 2.1 What the brief said, and what happened

The brief stated `GNSubtitleTests.cpp:302` omits `GetTransientPackage()` as the Outer argument,
and that this "trips a fatal assert in `LevelActor.cpp:586`".

That was applied. **The crash survived it unchanged**, with the same fatal text and the same
test on the stack. Three hypotheses were tried and **refuted by the log**, not assumed:

| # | Hypothesis | Verdict |
|---|---|---|
| 1 | Missing `GetTransientPackage()` outer | **REFUTED** — fatal identical. `UWorld::CreateWorld` uses `GetTransientPackage()` as the outer anyway when `InWorldPackage` is null, so passing it resolves to the same object. Kept only for consistency with the four sibling fixtures. |
| 2 | Non-unique world name → `MakeUniqueObjectName(..., GloballyUnique)` fixes it | **REFUTED** — the world became uniquely named (`World_0`, was `GNVoiceTestWorld`) and the fatal was byte-identical. |
| 3 | Missing `CreateNewWorldContext` before init | **REFUTED** — context registered, fatal identical. |

### 2.2 The actual root cause: the world was initialised TWICE

`AGENTS.md` states the engine source tree is not on this machine, so engine line numbers
"cannot be re-derived here". **That is incorrect for this machine.** The source is present:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Private\LevelActor.cpp   (67728 bytes, 1883 lines)
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Private\World.cpp        (11017 lines)
```

So the fatal was read, not guessed. `LevelActor.cpp:585-587`:

```cpp
case FActorSpawnParameters::ESpawnActorNameMode::Required_Fatal:
    UE_LOGF(LogSpawn, Fatal, "Cannot generate unique name for '%ls' in level '%ls'.", ...);
```

reached from the `else if` at `:576` — i.e. a spawn that **supplies an explicit name which is
already in use**, in `Required_Fatal` mode. And `World.cpp` shows who does that:

```cpp
World.cpp:2694  PersistentLevel = NewObject<ULevel>(this, TEXT("PersistentLevel"));
World.cpp:2723  // Set constant name for WorldSettings to make a network replication work
                 // between new worlds on host and client
World.cpp:2724  SpawnInfo.Name = GEngine->WorldSettingsClass->GetFName();
World.cpp:2725  AWorldSettings* WorldSettings = SpawnActor<AWorldSettings>(GEngine->WorldSettingsClass, SpawnInfo);
```

A **constant, explicitly requested** name. And `World.cpp:2817`/`:2850`:

```cpp
UWorld* UWorld::CreateWorld(..., const InitializationValues* InIVS, bool bInSkipInitWorld)
  ...
  NewWorld->InitializeNewWorld(InIVS ? *InIVS : <defaults>, bInSkipInitWorld);
```

**`CreateWorld` already initialises the world.** The fixture then called
`World->InitializeNewWorld(IVS)` as a *second, separate statement*. That rebuilt the
`PersistentLevel` and re-requested the same constant name `"WorldSettings"` for an actor the
first pass had already created — the exact `:576` condition, and `Required_Fatal` made it fatal.

### 2.3 The fix — initialise once

`Source/GrandpaNight/Tests/GNSubtitleTests.cpp:381-394`. The `InitializationValues` is handed
straight to `CreateWorld`, which is what its `InIVS` parameter exists for, and the separate
`InitializeNewWorld` call is deleted. Same services switched off; one `InitWorld` instead of two.

```cpp
const UWorld::InitializationValues InitializationValues = UWorld::InitializationValues()
    .AllowAudioPlayback(false).CreatePhysicsScene(false).RequiresHitProxies(false)
    .CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(false)
    .CreateFXSystem(false).SetTransactional(false);

World = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage(),
    /*bAddToRoot=*/true, ERHIFeatureLevel::Num, &InitializationValues,
    /*bInSkipInitWorld=*/false);
```

`InitializeNewWorld` could **not** simply be swapped for `InitializeActorsForPlay` the way the
other four fixtures do it: `UGNVoiceSubsystem` is a `UTickableWorldSubsystem`
(`GNVoiceSubsystem.h:85`) and `World->GetSubsystem<UGNVoiceSubsystem>()` only returns something
once `InitializeSubsystems` has run inside it. The other four fixtures only spawn actors.

### 2.4 Two consistency fixes kept alongside (not the crash fix)

`GNSubtitleTests.cpp:312` unique world name, `:408-410` `AddToRoot` +
`CreateNewWorldContext` + `SetCurrentWorld`, and symmetric teardown `:429-433`
(`DestroyWorldContext` + `RemoveFromRoot`). This file was the only one of five world fixtures
with no world context; all four others register one. Census measured across the 11 test files:

| file | `InitializeNewWorld` | `CreateNewWorldContext` |
|---|---|---|
| **GNSubtitleTests.cpp** | 3 | **0** → 2 after this fix |
| GNTerminalStateTests.cpp | 2 | 4 |
| GNChaseTests.cpp | 0 | 3 |
| GNNThreatCollisionTests.cpp | 0 | 3 |
| GNFearToolsTests.cpp | 0 | 2 |
| (6 others) | 0 | 0 — create no world |

### 2.5 Every other `NewObject` call checked, as instructed

`GNSubtitleTests.cpp` had exactly **one** omission. `:253`
`NewObject<UGNVoiceSubsystem>(GetTransientPackage())` was already correct.
`GNAudioDirectorTests.cpp:617` uses `NewObject<UGameInstance>(GEngine, …)` — an object outer,
matching `GNTerminalStateTests.cpp:770`, not an omission. Two includes added for
`MakeUniqueObjectName`/`EUniqueObjectNameOptions`/`GetTransientPackage`/`GEngine`:
`GNSubtitleTests.cpp:98` and `:109`.

### 2.6 Result

`MidPlaybackLanguageSwitchKeepsLineId` — the test that killed the process — now passes, and so
does every other Voice test. **All 8/8.**

---

## 3. The 16 `GrandpaNight.*` — final verdict for each

| verdict | test | file |
|---|---|---|
| Success | `Audio.ClipInventory` | GNAudioDirectorTests.cpp:1365 |
| Success | `Audio.EnumMirror` | GNAudioDirectorTests.cpp:776 |
| Success | `Audio.FootstepRateLimit` | GNAudioDirectorTests.cpp:948 |
| Success | `Audio.MixerArc` | GNAudioDirectorTests.cpp:1536 |
| **Fail** | **`Audio.MixerStateDump`** | GNAudioDirectorTests.cpp:1699 |
| **Fail** | **`Audio.SpatialToggle`** | GNAudioDirectorTests.cpp:1836 |
| Success | `Audio.SurfaceVariants` | GNAudioDirectorTests.cpp:1090 |
| Success | `Audio.VoiceIsolation` | GNAudioDirectorTests.cpp:1255 |
| Success | `Voice.AllFilesArePcm16Mono48k` | GNSubtitleTests.cpp:538 |
| Success | `Voice.AllFortyFourIdsResolve` | GNSubtitleTests.cpp:401 |
| Success | `Voice.BadIdAndMissingFileAreRefused` | GNSubtitleTests.cpp:792 |
| Success | `Voice.ManifestIsWellFormed` | GNSubtitleTests.cpp:349 |
| Success | `Voice.MidPlaybackLanguageSwitchKeepsLineId` | GNSubtitleTests.cpp:851 → world fixture at :938 |
| Success | `Voice.RuEnMappingIsBijectiveAndTotal` | GNSubtitleTests.cpp:453 |
| Success | `Voice.SetLanguageFlipsResolutionAndIsIdempotent` | GNSubtitleTests.cpp:713 |
| Success | `Voice.SubtitleWindowWithinAudio` | GNSubtitleTests.cpp:591 |

**14 pass, 2 fail, 0 without a verdict.** Neither failure was touched — no assertion weakened,
no gate relaxed.

---

## 4. The 2 remaining failures — diagnosed, left failing

### 4.1 `MixerStateDump` — 55 errors, and the brief's diagnosis is refuted

The brief says "the mix never emits a MIXER line per state". **It does.** All five lines exist
in this run, fully populated, and each one satisfies *every* assertion the test makes:

```
LogGNLog: [GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:Park_Ambience@-6.0dB]
  [wind:Wind_Bed_Low@-9.0dB][room:silent] retiring=0 retiring_beds= [music:silent]
  pool=0/12 cached=2/2.20MB spatial=1 ear=0 listener=None step_gate=0.00s
```

`state=` ✓ `xfade=` ✓ `retiring=` ✓ `cached=` ✓ `spatial=` ✓ `step_gate=` ✓ `/12` ✓
`[rain:…@` ✓ `[wind:…@` ✓ `[room:silent]` ✓ — the test's expectations are all met by this text.

**Where they are, is the finding.** Timeline by log line:

```
2757  >> BeginEvents: GrandpaNight.Audio.MixerArc
2769      MIXER state=…Wander        2774  …Stalk    2779  …Charge   2782  …Attack   2784  …Retreat
2788  >> BeginEvents: GrandpaNight.Audio.MixerStateDump
3099  >> BeginEvents: GrandpaNight.Audio.SpatialToggle
```

All 5 MIXER lines are inside **`MixerArc`'s** window. `MixerStateDump`'s window
(lines 2788–3098) contains **zero**. Yet `SetThreatState` is called from `MixerStateDump` and
nowhere else in the file (`:1755`, `:1801`) — `MixerArc` reaches it indirectly.

Per-state error pattern, 11 each × 5 states = 55:
`:1758` the line is empty, then the 10 field assertions at `:1772 :1774 :1776 :1786 :1790
:1791 :1792 :1793 :1800` all fail on the empty string. The idempotence assertion at the end of
each state **passes** (nothing extra is logged), which is consistent with "nothing was logged".

Facts established:
- `UGNAudioDirector.cpp:2265-2302` — `DumpMixerState` has **no early return**; it always logs.
- `UGNAudioDirector.cpp:658-659` — `SetThreatState` logs the state then dumps, with no return
  between `:639` and `:658`. The **only** way to skip both is the guard at `:634-637`:
  `if (bMixStarted && ThreatState == NewState) { return; }`
- `GNAudioDirector.h:1086,1088` — `bool bMixStarted = false;` and
  `EGNThreatAudioState ThreatState = EGNThreatAudioState::Wander;` (**defaults to Wander**).

**Not established, and stated as such:** whether the fault is the director instance being shared
between the two tests (`UGNAudioDirector` is a `UGameInstanceSubsystem`,
`GNAudioDirector.h:462`, and `FGNTestWorld` builds a fresh `UGameInstance` per test via
`InitializeStandalone`) or a genuine product state leak. The next measurement that settles it is
one `AddInfo` of `bMixStarted`/`ThreatState` either side of the `:1755` call. **This lane did not
add it** — diagnosing was the assignment, changing the assertion was not.

### 4.1b A separate defect in the test, reported not fixed

`GNAudioDirectorTests.cpp:1758`:

```cpp
if (TestFalse(FString::Printf(TEXT("%s emits one MIXER line"), *StateToken), Line.IsEmpty()))
{
    continue;      // <-- runs when the assertion PASSES
}
```

`TestFalse` returns true when the assertion *passes*, i.e. when the line **is** present. So the
`continue` skips the 10 detailed assertions exactly when there is a line to check, and falls
through to them when there is not. Inverted: the skip belongs on failure. It is currently masked
(11 errors/state is the *fall-through* pattern), but it would mask a real regression the moment
the capture starts working. Left as-is per the brief.

### 4.2 `SpatialToggle` — 3 errors, and these look like TEST bugs, not product defects

```
:1959  Expected 'the director adopts the externally set value instead of overwriting it' to be 0, but it was 1
:1976  Expected 'an even number of alternating per-frame calls leaves the toggle on' to be 1, but it was 0
:1981  Expected 'read-back agrees after 240 per-frame calls' to be 1, but it was 0
```

- **`:1959`** — the test writes `CVar->Set(0, …)` behind the director's back, then calls
  `SetSpatializationEnabled(bOriginalEnabled)` i.e. **`true`**, and expects the cvar to still
  read 0. `GNAudioDirector.cpp:2134-2137` compares against the **live** cvar and writes when the
  request differs — so writing 1 when the cvar is 0 is a genuine change, and the write is
  correct. Asking for the *same* value as the cvar is what early-returns, and that case is
  already covered (and passing) at `:1917-1918`. The expectation cannot hold under the
  documented, correct implementation.
- **`:1976` / `:1981`** — arithmetic. `:1944-1948` runs `PerFrameCalls = 240` with
  `SetSpatializationEnabled((Index % 2) == 0)` over `Index` 0…239. The last call is `Index = 239`,
  odd, so the toggle is left **off** and the cvar reads 0. The assertion expects 1. To leave it
  on, the count must be odd (241) or the predicate inverted.

**This contradicts the brief's framing** of `SpatialToggle` as a product defect. The product
behaves as its own header documents: read-through to the live cvar, single-writer delegation to
`UGNUIStatics`, no-op on a same-value call. Every other assertion in that test passes. Reported
as found; **not changed**, per the brief's instruction to leave these failing. Flagged for the
owning follow-up, because "fix it" here means *correcting an expectation*, not changing the
product — and that is a judgement call that should not be made silently inside a test-remediation
lane.

---

## 5. FALSE GREENS — for the lane that owns the menu widget tests

I do not own `GNMenuWidgetTests.cpp` or `GNMenuWidgetRenderTests.cpp` and did not edit them.

**The two instances named in the brief no longer exist.** That lane rewrote both files during
this session — `GNMenuWidgetTests.cpp` 288 → **1153** lines (mtime 30.09 09:45) and
`GNMenuWidgetRenderTests.cpp` 325 → **934** lines (mtime 30.09 09:56) — and converted the
`if`-wrapped assertions to the propagate-failure idiom. The old
`GNMenuWidgetTests.cpp:218` `if (Rows.Num() >= 1 && Rows[Rows.Num()-1] != nullptr)` is now
`GNMenuWidgetTests.cpp:842-846`, which is **correct**: `TestNotNull("the last row exists", Back)`
at `:842` runs unconditionally, and the `if` at `:843` only prevents a null deref afterwards.
Verified at the 09:45/09:56 revisions, which are the current ones.

**One tautology survives, and it is the worst species of the three** —
`Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp:1087`:

```cpp
TestTrue(TEXT("the idle shimmer stays inside 0..1 over two minutes"), true);
```

The asserted value is the **literal `true`**. It can never go red, by construction. The
behaviour *is* checked immediately above (`:1078-1086` loops and calls `AddError` + `return
false` on an out-of-range shimmer), so the test is honest in effect — but `:1087` is a green
line that can never turn red.

This is notably the exact species the owning lane says it removed. Its own comment,
`GNMenuWidgetRenderTests.cpp:561-564`: *"The flag is accumulated and asserted once, at the end —
a `TestFalse(..., false)` written inline would be a green line that can never go red, which is
the exact species this file was rewritten to remove."* The render file was fixed; this line in
the sibling file was not. **Suggested fix:** assert a real value, e.g. track an out-of-range
witness in the loop and `TestFalse` on it — the idiom already used at
`GNMenuWidgetRenderTests.php:565-579`.

**Guard census for that lane, at the current revisions** (backward `if`-scan, so treat as a
shortlist to confirm by reading, not as a verdict). Genuinely `if`-wrapped assertions whose
guard can be false while the test stays green:

- `GNMenuWidgetTests.cpp:845` — `if (Back != nullptr)`; benign, `:842` already asserted non-null
- `GNMenuWidgetTests.cpp:812-815`, `:829` — outside any `if`; **false positive** of the scan
- `GNMenuWidgetRenderTests.cpp:865` — `if (BackLabel != nullptr)`
- `GNMenuWidgetRenderTests.cpp:891-892` — `if (Cast<UTextBlock>(RowPtr->WidgetTree != nullptr …`
  (malformed-looking condition; worth a human read)
- `GNMenuWidgetRenderTests.cpp:468-470`, `:771`, `:778`, `:915` — guarded by `if (!bWrote)`,
  which does `AddError` + `return false` first, so **benign**
- `GNMenuWidgetRenderTests.cpp:558`, `:578`, `:588` — **unguarded**; `:565-579` is the correct
  accumulate-then-assert idiom. **False positives** of the scan

---

## 6. Corrections to the record

1. **⛔ The `ignat_01` commit-message explanation is wrong and is not repeated here.** The test
   that owns that claim, `GrandpaNight.Audio.VoiceIsolation`, **passes**
   (`Result={Success}`, this run). The audio failures were a test-side WAV off-by-two.
2. **⛔ `GetTransientPackage()` was not the crash's cause.** It is harmless and kept for
   consistency; three hypotheses were tried and refuted by the log before the real one
   (`World.cpp:2850` + `:2724`) was found by reading engine source.
3. **⛔ `MixerStateDump` is not "the mix never emits a MIXER line".** It emits all five, in this
   run, with every field the test demands — just not during that test's window (§4.1).
4. **⛔ `SpatialToggle` does not look like a product defect.** Two of its three failures are
   arithmetically impossible expectations and the third tests a documented no-op (§4.2).
5. **⛔ `AGENTS.md`'s claim that the engine source tree is absent from this machine is wrong.**
   `Engine\Source\Runtime\Engine\Private\LevelActor.cpp` and `World.cpp` are both present and
   readable. Several `UNVERIFIED` markers elsewhere in the docs are marked that way for want of
   a check nobody ran.
6. **⛔ The declared count is 100, not 85** — another lane added `GNLoadingScreenTests.cpp` at
   10:00 and rewrote two menu test files mid-session (§0).
7. **`MixerStateDump`'s error count is 55, not 57** (11 per state × 5).

---

## 7. Method notes — the traps this project has already been bitten by

- **Every zero was proved against the instrument.** Each search was run twice: once for the
  suspect string, once for a term known to be present in the same file. `Found 100`,
  `AutomationTest` → 23 lines, `NightWithGrandpa` → 353 lines, `GrandpaNight.` names → 0/16 in
  the baseline. No `Select-String -AllMatches .Matches.Count` anywhere; every count is a
  **line** count.
- **`rg` is not installed.** Everything is `[System.IO.File]::ReadAllLines` / `ReadAllText`.
- **Log files are read with `FileShare::ReadWrite`** (`[System.IO.File]::Open(..., Read,
  ReadWrite)`) because a running editor holds them.
- **Engine lock honoured.** Acquired via `New-Item -ItemType File _staging\editor.lock` in a
  20 s poll loop, always killing `UnrealEditor`/`UnrealEditor-Cmd` first, released in a `finally`.
  Waited out a concurrent lane for ~65 min across two attempts rather than taking its lock.
- **No assertion was weakened.** The two failing tests are byte-identical to how they were
  found. `git diff` on both owned files touches a WAV offset, a world-construction call, two
  includes, and comments.
- **The `-255` exit is not a crash.** `EXIT CODE: -1` with `GIsCriticalError=1` means "the suite
  ran and had failures". The crash signature was `exit 3` +
  `RequestExitWithStatus(1, 3, LaunchWindowsStartup.ExceptionHandler)`.

## 8. Open items this lane deliberately did not touch

| item | owner | why not mine |
|---|---|---|
| `MixerStateDump` — capture returns empty in its own window | audio | diagnosing was the assignment; fixing the assertion was not |
| `MixerStateDump:1758` — `continue` on assertion *pass* | audio | same |
| `SpatialToggle:1959/1976/1981` — impossible expectations | audio | needs a decision on what the contract *should* be |
| `GNMenuWidgetTests.cpp:1087` — `TestTrue(..., true)` | menu widget | not my file |
| `GNMenuWidgetRenderTests.cpp:891-892` — malformed guard | menu widget | not my file |
| `MixerStateDump` 55 → 57 discrepancy vs the audit | — | audit figure not reproducible; 55 measured twice |
