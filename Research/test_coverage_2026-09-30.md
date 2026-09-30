# Test coverage — the "16 never run" claim is WRONG. 4 audio tests FAILED and were never re-run.

**Lane:** test-coverage · **Date:** 2026-09-30 · **Mode:** read-and-analyse (no engine, no build, no editor)

---

## 🛑 HEADLINE: the brief's premise is refuted by a log already on disk

The brief was:

> "A separate set of tests is declared with paths rooted at `GrandpaNight.` — and those are
> SILENTLY SKIPPED... The estimate is that **16-17 of ~85 declared tests have never run**."

**The 16 exist, and they ran. Once, on 29.09 at 17:19, and 4 of them failed.**

| Claim | Verdict |
|---|---|
| 16 tests are rooted `GrandpaNight.` and `RunTests NightWithGrandpa` cannot select them | ✅ **TRUE** |
| Those 16 have **never run** | ❌ **FALSE** — see `testrun_after_guard.log` |
| 16-17 of 85 never executed | ❌ **FALSE** — the true figure is **4** |

**The evidence that refutes it**, counted with `[System.IO.File]::ReadAllLines`:

```
_staging\testrun_after_guard.log : 3261 lines
:2623  LogAutomationCommandLine: Display: Found 16 automation tests based on 'GrandpaNight'
:2624  … GrandpaNight.Audio.ClipInventory
       … through …
:2639  … GrandpaNight.Voice.SubtitleWindowWithinAudio
:33    -ExecCmds="Automation RunTests GrandpaNight;Quit" -unattended -nopause -nosplash
       -nullrhi -nosound -log -abslog=… -testexit="Automation Test Queue Empty"
```

Of those 16: **8 passed, 4 failed, 4 never produced a verdict** (the process crashed).
`BUILD_REPORT.md:299` and `Research/build_report_rewrite_2026-09-30.md` both record this
command; `AGENTS.md` §3 trap 5 does not mention it. The claim is also echoed at
`Research/build_report_rewrite_2026-09-30.md:230` and `BUILD_REPORT.md:446`.

> **This is the same failure class the project keeps hitting, in its own documentation.** A log on
> disk says "Found 16"; the docs say "never run". One of the two is wrong, and the docs are.

### Why the claim looked true anyway

The 17 test logs in `_staging` that use the project filter all print
`Found N automation tests based on 'NightWithGrandpa'`. `testrun_after_guard.log` is the **only**
one that uses the module filter, and it is easy to miss because the word `GrandpaNight` is a
substring of `NightWithGrandpa` in a dozen file names. I only found it by sweeping
**every** `Found %d automation test` line in **981 → 1127** log/txt/md files under
`_staging`, `Saved`, `Research` and `docs` — not by reading the 17 `testrun_*.log` by name.

---

## 1. Declared tests, enumerated from source (ground truth)

Extracted with `[System.IO.File]::ReadAllLines` over `Source/GrandpaNight/Tests/*.cpp`,
matching `^\s*IMPLEMENT_(SIMPLE|COMPLEX)_AUTOMATION_TEST\s*\(\s*F\w+` (anchored, so
**comment lines are excluded** — the files document the macro in their own headers, and a
naive unanchored count returns **100**, not 85).

**85 declarations across 11 `.cpp` files.**

| Root | Count | Files |
|---|---|---|
| `NightWithGrandpa.` | **69** | GNChase 10, GNFarTools 11, GNMainMenuGate 3, GNMenuWidgetRender 3, GNMenuWidget 5, GNNitCalibrationWidget 6, GNNitMath 20, GNNThreatCollision 4, GNTerminalState 5 |
| `GrandpaNight.` | **16** | GNAudioDirector 8, GNSubtitle 8 |

---

## 2. The skip mechanism — verified in engine source, not assumed

**The engine source IS on this machine** (contradicting `AGENTS.md` §2.4's "engine source tree
is not on this machine"). `C:\Users\Ignat\UE5.8\UE_5.8` is a full source install.

`Engine/Source/Developer/AutomationController/Private/AutomationCommandline.cpp:135`
splits the argument on `+`, so multiple roots can be OR'd:

```cpp
StringCommand.ParseIntoArray(ArgumentNames, TEXT("+"), true);   // :135
```

`…/Public/AutomationControllerSettings.h:52-74` — the default match:

```cpp
else { bMeetsMatch = InReport->GetFullTestPath().Contains(Contains); }   // :70
```

**So it is a plain SUBSTRING match on the full test path, not a prefix match.** Three prefixes
are available (same file, `GenerateTestNamesFromCommandLine`, `:154`/`:216`/`:221`):

| Syntax | Behaviour | Line |
|---|---|---|
| `Foo` | substring, anywhere | `:227` → `Contains` at `Settings.h:70` |
| `^Foo` | `MatchFromStart` → `StartsWith` | `:216-220` → `Settings.h:60` |
| `Foo$` | `MatchFromEnd` → `EndsWith` | `:221-225` → `Settings.h:65` |
| `StartsWith:Foo` | `StartsWith` + a `.` is appended if absent | `:154-170` |
| `Group:X` | expands a group from ini | `:172-210` |

Multiple filters are **OR**, not AND — `AutomationGroupFilter.h:67-74` breaks on the first
passing filter. `Automation RunTests` also supports `RunTest`, `RunFilter` and `RunAll`
(`:610`, `:786`).

**Which tests the current command cannot select:** all 16 rooted `GrandpaNight.`, because the
literal `NightWithGrandpa` is not a substring of `GrandpaNight.Audio.*` or `GrandpaNight.Voice.*`.
Note the asymmetry: the module name is *not* a substring of the project name, so
`RunTests GrandpaNight` is safe, but the reverse is not — `RunTests NightWithGrandpa` will
never pick up a `GrandpaNight.` test.

### The command that runs everything

```powershell
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" `
  "E:\GNight\NightWithGrandpa.uproject" `
  -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" `
  -unattended -nopause -nosplash -nullrhi -nosound `
  -testexit="Automation Test Queue Empty" -log
```

Expected `Found 85 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
`+` is verified as the separator at `AutomationCommandline.cpp:135`; the OR is verified at
`AutomationGroupFilter.h:67-74`. ⛔ **UNVERIFIED: the count 85 — I did not run it (read-only
lane).** It is the arithmetic of 16 + 69, both measured above.

**The engine's own log line is the receipt.** `AutomationCommandline.cpp:359` prints
`Found %d automation tests based on '%ls'`, and `:362-365` prints the full list. Compare
against the declared table in §1; if the two disagree, the build is stale.

---

## 3. Cross-check against the run logs

### 3a. `_staging\testrun_pc.log` — 524 808 B, 3772 lines, opens `Log file open, 09/30/26 02:04:36`

| Measure | Value | Line |
|---|---|---|
| `Result={Success}` | **68** | — |
| `Result={Fail` | **0** | — |
| Engine's own count | **`Found 68 automation tests based on 'NightWithGrandpa'`** | `:2680` |
| Exit | `**** TEST COMPLETE. EXIT CODE: 0 ****` | `:3770` |

68 executed, all distinct, all `NightWithGrandpa.`. Declared-but-absent from this log: **17**
(16 `GrandpaNight.` + 1 `NightWithGrandpa.`). Set difference computed in both directions —
**zero executed-but-undeclared**, so the binary matches the source; no stale build.

### 3b. `NightWithGrandpa.Menu.Widget.SettingsRenders` — the 17th — DID run

`BUILD_REPORT.md:301-304` calls it "never run at all". **It ran, and passed:**

```
_staging\testrun_settings_render.log : 3096 lines
:3074  Found 1 automation tests based on 'NightWithGrandpa.Menu.Widget.SettingsRenders'
:3086  Test Completed. Result={Success} Name={SettingsRenders} Path={…Menu.Widget.SettingsRenders}
:3094  **** TEST COMPLETE. EXIT CODE: 0 ****
```

So **all 69 `NightWithGrandpa.` tests have now executed at least once.** `BUILD_REPORT.md:304`'s
"a re-run should report 69" is right as a prediction and is confirmed by `:3074`.

### 3c. `_staging\testrun_after_guard.log` — the run the docs forgot

| Measure | Value |
|---|---|
| Selected | **16** (`:2623`) |
| `Result={Success}` | **8** |
| `Result={Fail` | **4** |
| **No verdict at all** | **4** |
| Exit code | **none — the process crashed** |

**The 8 that passed:** `Audio.{EnumMirror, FootstepRateLimit, MixerArc, VoiceIsolation}`,
`Voice.{AllFilesArePcm16Mono48k, AllFortyFourIdsResolve, BadIdAndMissingFileAreRefused, ManifestIsWellFormed}`

**The 4 that FAILED and were never re-run:**

| Test | Assertion that failed | Source |
|---|---|---|
| `GrandpaNight.Audio.ClipInventory` | "all 49 files are 1-8 channel 16-bit PCM and parse" → expected 0, was **49** | `:1430` |
| `GrandpaNight.Audio.SurfaceVariants` | all 18 `"%s exists in Audio/Generated and is 16-bit PCM"` | `:1118` |
| `GrandpaNight.Audio.MixerStateDump` | **57** assertions — no `[GNLog] MIXER` line emitted for any of the 5 states | `:1733-1775` |
| `GrandpaNight.Audio.SpatialToggle` | "the director adopts the externally set value instead of overwriting it" → expected 0, was **1** | `:1934` |

**The 4 that never produced a verdict** — the run died before reaching them:

```
:3228  LogWindows: Error: appError called: Fatal error:
       [File:…Runtime/Engine/Private/LevelActor.cpp] [Line: 586]
:3237  Cannot generate unique name for 'WorldSettings' in level
       'Level /Temp/Untitled_9.GNVoiceTestWorld:PersistentLevel'.
:3243  [Callstack] …FGNVoiceMidPlaybackLanguageSwitchKeepsLineIdTest::RunTest()
       [E:\GNight\Source\GrandpaNight\Tests\GNSubtitleTests.cpp:881]
```

`GrandpaNight.Voice.{MidPlaybackLanguageSwitchKeepsLineId, RuEnMappingIsBijectiveAndTotal,
SetLanguageFlipsResolutionAndIsIdempotent, SubtitleWindowWithinAudio}`.

> ⛔ **The `BUILD_REPORT.md:301` claim that the 17th is "benign" and only the 16 matter inverts
> the truth.** The 17th is the one that ran and passed. The 4 that never produced a verdict are
> *not* mentioned anywhere in the project docs.

---

## 4. What each never-verdicted test covers, and the risk

The 4 with no verdict (`GrandpaNight.Voice.*`):

| Test | Covers | Risk left open |
|---|---|---|
| `SubtitleWindowWithinAudio` | the subtitle window sits inside the line's audio duration | **a subtitle can appear before the voice or hang after it.** A horror game whose timing is the whole point. |
| `RuEnMappingIsBijectiveAndTotal` | RU↔EN is a bijection and total over all 44 lines | **a line can play in the wrong language**, or one language silently drops lines. The player is Russian-speaking; the project is RU/EN bilingual. |
| `SetLanguageFlipsResolutionAndIsIdempotent` | flipping language twice returns to the original | an idempotency break means a settings toggle corrupts state |
| `MidPlaybackLanguageSwitchKeepsLineId` | switching language mid-line keeps the same line id | a line can desync — subtitle says one thing, audio says another |

**All 4 sit in the same file and the crash is in the same file.** They are one defect deep,
not four independent gaps. See §6.

**Which of these would have caught a real historical bug?**

- `SubtitleWindowWithinAudio` — this is the one the project most needs. The night's horror
  mechanic is a sound cue followed ~1 s later by a visual. If the subtitle window and the
  audio drift apart, the player learns to distrust the cue, and the game stops working.
- `AllFilesArePcm16Mono48k` and `AllFortyFourIdsResolve` **passed**, so the strongest historical
  risk — a missing or malformed voice file at 17:51 with a 6-hour night to play — is covered.
  That part of the claim in the brief is genuinely good news, and it is *not* in any project doc.
- `MixerStateDump` (failed, 57 assertions) asserts that each of the 5 threat states emits a
  `[GNLog] MIXER` line naming the three bed clips it really selected. **This is the test that
  would catch the audio director silently mixing the wrong beds for a state** — e.g. Wander
  playing `Factory_RoomTone` in the park. It failed, so the mix is currently unverified.

---

## 5. The two failures are a TEST bug, not a content bug — and the docs got this wrong too

Both `ClipInventory` and `SurfaceVariants` report that **every single file** is unreadable.
The files are fine. I verified the headers by hand and by re-implementing the parser.

`Footstep_WetConcrete_01.wav` — 29 736 B, a textbook 16-bit mono 48 kHz PCM RIFF/WAVE.

**`GNAudioDirectorTests.cpp:257-259` reads the `fmt ` chunk with the wrong offsets:**

```cpp
Channels       = ReadU16(Cursor);        // ← this is wFormatTag
SampleRate     = ReadU32(Cursor + 2);    // ← splices nChannels + nSamplesPerSec
BitsPerSample  = ReadU16(Cursor + 14);   // ← accidentally right
```

**`GNAudioDirector.cpp:164-169`, the shipping parser, does it correctly:**

```cpp
ReadU16Le(Q);                                    // wFormatTag — skipped
OutChannels    = static_cast<int32>(ReadU16Le(Q));
OutSampleRate  = static_cast<int32>(ReadU32Le(Q));
```

Measured on the real file:

| Field | Correct value | What the test computes |
|---|---|---|
| `wFormatTag` | 1 | — |
| `nChannels` | 1 | `Channels = 1` (reads the tag — passes only by luck) |
| `nSamplesPerSec` | 48000 | `SampleRate = 0xBB800001` = **−1149239295** |
| `wBitsPerSample` | 16 | `16` ✓ |

The gate at `:267` is `… || SampleRate <= 0` → **true for every file** → `bOutOk` stays false →
"49 unreadable", "0.00 MB of PCM", and 18 phantom footstep failures. Re-running my own port of
the parser over all 49 files: **49/49 fail the same way.** The content is not broken; the
**test's WAV reader is off by two bytes**, and the director it is supposed to mirror is correct.

`_staging\commit_msg_wave26.txt:44-49` reached the same red lines and attributed them to
"an unknown clip `ignat_01` that is not in Audio/Generated". I checked: `ignat_01.wav` is
indeed absent from `Audio/Generated` (it lives in `Audio/Voice\` — 11 copies, correct). But
that is `VoiceIsolation`'s subject, and **`VoiceIsolation` PASSED** (`:3164`). The stated cause
does not explain the failure.

> ⛔ `AUDIO_TEST_PLAN.md:5-6` describes the audio suite as authoritative. Its verification
> depends on this parser, so its "existence, size, format" claims are currently unfounded.

`MixerStateDump` and `SpatialToggle` are **not** explained by the parser bug and remain open
real defects. `MixerStateDump` has a `DEFECT` block in `GNAudioDirectorTests.cpp` that the
header says is "documented and reported, not patched" (`:71-73`).

---

## 6. The crash is a one-line divergence from every sibling file

`GNSubtitleTests.cpp:302`:

```cpp
World = UWorld::CreateWorld(EWorldType::Game, false, Name);                      // ← no outer
```

Every other test file passes a package as the 4th argument:

| File:line | Call |
|---|---|
| `GNNThreatCollisionTests.cpp:246` | `UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage())` |
| `GNFearToolsTests.cpp:229` | `UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage())` |
| `GNChaseTests.cpp:510` | `UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage())` |
| `GNTerminalStateTests.cpp:693` | `UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage())` |
| **`GNSubtitleTests.cpp:302`** | **`UWorld::CreateWorld(EWorldType::Game, false, Name)`** — no `GetTransientPackage()` |

With no explicit outer the world is created in the transient package, the level is named
`/Temp/Untitled_9`, and `LevelActor.cpp:586` fatal-asserts *"Cannot generate unique name for
'WorldSettings'"* because a prior run already left one. **This is why 4 tests have no verdict:
the process died, and the run aborted.** Those 4 are collateral of one bug, not four gaps.

⛔ **UNVERIFIED:** that adding `GetTransientPackage()` fixes it. The call signature and the
identical calls in four siblings are verified from source; the fix is not, because this lane
does not build.

---

## 7. Remediation

**No runner script needs changing.** I searched all **284** non-vendor `.ps1/.py/.bat/.cmd`
files under `E:\GNight` (excluding `.git`, `Intermediate`, `.venv`, `.tools`, `.tts`,
`uvcache`, `site-packages`) for `RunTests` / `Automation RunAll` / `UnrealEditor.*-ExecCmds`:
**zero hits.** There is no committed test runner at all — every run was typed by hand into a
shell. The filter only lives in prose:

| File:line | Content | Change |
|---|---|---|
| `BUILD_REPORT.md:255` | `-ExecCmds="Automation RunTests NightWithGrandpa; Quit"` | → `RunTests GrandpaNight+NightWithGrandpa; Quit` |
| `BUILD_REPORT.md:288-299` | "those 16 are silently skipped and have **never run**" | ⛔ **retract** — `testrun_after_guard.log:2623` |
| `BUILD_REPORT.md:301-304` | "17th… has never been run at all" | ⛔ **retract** — `testrun_settings_render.log:3086` |
| `BUILD_REPORT.md:446` | "16 `GrandpaNight.*` tests never executed" | ⛔ **retract**; replace with "4 failed, 4 crashed" |
| `Research/build_report_rewrite_2026-09-30.md:230` | same 16-never-run table | ⛔ **retract** |
| `AGENTS.md` §3 trap 5 | "16 of the 85 declared tests are named `GrandpaNight.*`, so `Automation RunTests NightWithGrandpa` never selects them" | the **mechanism** is right; add that they ran once at `testrun_after_guard.log` and 4 are red |
| `_staging/build/AUDIO_TEST_PLAN.md:191,200,216,217,394` | `RunTests GrandpaNight.Audio` / `GrandpaNight` | correct already; `:217` ("All product tests in the project") is **wrong** — it selects 16, not 85 |

**Source fixes (specify, do not apply — read-only lane):**

1. `GNAudioDirectorTests.cpp:257-259` — change to
   `Channels = ReadU16(Cursor + 2); SampleRate = ReadU32(Cursor + 4);`
   (or mirror the director exactly by skipping `wFormatTag` first). **This should turn
   `ClipInventory` and `SurfaceVariants` green and is a test-only change.**
2. `GNSubtitleTests.cpp:302` — add `GetTransientPackage()` as the 4th argument, matching the
   four sibling files. **Unblocks the 4 voice tests that have no verdict.**
3. `MixerStateDump` and `SpatialToggle` — **real product defects in `GNAudioDirector`.** Not a
   test fix. They stay red until the director is changed.

**Then run the both-roots command in §2 and expect 85.**

---

## 8. Selectability, environment dependence, and what enabling them costs

**Can they be selected individually?** Yes. The path is matched by substring
(`Settings.h:70`), so any full path selects exactly one test, and the project's own logs prove
it: `testrun_settings_render.log:3074` selected one test, and `testrun_render.log:3189`
selected two via `A+B`. Individual selection is the cheapest way to iterate on the 4 failures.

**Are they environment-dependent?** Measured, per file:

| File | Flags (source line) | World? | RHI? | Risk if enabled |
|---|---|---|---|---|
| GNAudioDirector | `EditorContext｜ClientContext｜ProductFilter` (`:109`) | builds its own (`UGameInstance::InitializeStandalone`) | **no** — no `NonNullRHI` | **none**; already ran headless |
| GNSubtitle | `EditorContext｜ProductFilter` (`:337`) | ⚠ **yes** — and this is what crashed | no | **the crash at `:302`**, not RHI |
| GNMenuWidgetRender | `EditorContext｜ProductFilter` (`:150`,`:203`,`:266`) | no | ⚠ **yes** | the 2 pixel tests are meaningless under `-nullrhi` |
| GNNitMath | `EditorContext｜**EngineFilter**` (`:90`) | no | no | **needs a filter change** to appear in a product run |
| others | `EditorContext｜CommandletContext｜ProductFilter` | mixed | no | low |

**No test carries `NonNullRHI` or `RequiresUser`** — verified across all 85. So nothing is
excluded from an unattended sweep, and `-nullrhi` does not gate any of them.

**Two honest caveats:**

- **A both-roots run is not expected to be green.** 4 audio tests are red and the run crashes at
  `GNSubtitleTests.cpp:302`. Expect **~77 green, 4 red, 4 no-verdict** until items 1 and 2 in §7
  land. ⛔ UNVERIFIED — projected, not measured.
- **GNNitMath's 20 tests are `EngineFilter`**, so a `RunTests <path>` sweep still selects them
  (path matching ignores the filter flag), but a `SmokeFilter` or product-tier CI run would not.
  This is a latent second split of the same species as the root-name split.

---

## 9. Method and instrument notes

- **Declaration count:** `ReadAllLines` + anchored regex over `Tests/*.cpp`. A naive unanchored
  count returns **100** — 15 of those are comment lines where the files document the macro.
  I made that mistake's correction explicit because `BUILD_REPORT.md:316-319` records the same
  trap and the wrong number (100) is the one a reader reproduces first.
- **No `-Include` without `-Recurse`.** `Get-ChildItem -Path X -File -Include *.log` returns
  **0 files** on this box. I hit it, got a false "NOWHERE" for 16 tests that are visibly in
  `testrun_after_guard.log:2624`, and only caught it because I cross-checked a known-present
  string. **Reporting a zero requires proving the instrument.**
- **The engine source is present** at `C:\Users\Ignat\UE5.8\UE_5.8` — §2 cites it directly.
  `AGENTS.md` §2.4's "engine source tree is not on this machine" is **wrong** and should be
  corrected; it is why a previous lane marked the filter semantics `UNVERIFIED`.
- **Log rotation:** `NightWithGrandpa.log` is truncated per launch, but the 26 `testrun_*.log`
  files in `_staging` are stable. Every citation above is `file:line` measured this session.
- **Git:** the two dead-test files were last touched in `f00faba` (Wave 26) — the same commit
  that ran the `GrandpaNight` filter. No audio-source commit exists after that run, so the 4
  failures have never been revisited.
