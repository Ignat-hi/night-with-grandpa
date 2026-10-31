# w68 — the English menu copy in a cooked build: confirmed, fixed, and the tautology it uncovered

**Date:** 2026-11-01
**Question:** the gap audit (`Research/beta1_gap_audit_2026-10-26.md` §4 item 9) carried this as
"mechanism PROVEN, measurement ABSENT". Is the English menu copy degraded in a **cooked** build, and
by how much?

**Answer:** yes, and much more widely than the prediction. Every multi-word setting name, every
disable reason and the whole option column rendered as raw enum entry names for an English player —
`OpenSettings`, `HardwareRayTracing`, `LumenHW`, `(NotInThisBuild)`. The fix is in the working tree;
§9 records the verification.

---

## 1. Why no test could answer this, and why every green run was compatible with a broken screen

`GNMenuWidgetPrivate::EnumText` fed every English label in the file:

```
EN label = UEnum::GetDisplayNameTextByValue(...)
```

and that function reads `UMETA(DisplayName)` **only under `#if WITH_EDITOR`**:
`Engine\Source\Runtime\CoreUObject\Private\UObject\Enum.cpp:880-900`, falling through to
`return FText::FromString(MoveTemp(RawName))` at `:907`. A cooked client has `WITH_EDITOR == 0`.

Every test in `Source/GrandpaNight/Tests/` runs **inside the editor**, where the metadata exists. So
the suite could be — and was — green while the shipped string was different from the tested one. This
is the same structural blind spot that hid the DLSS preset write and the mono-only voice path, and it
is the fourth time this project has paid for it.

## 2. The instrument, and why it is not the console command the audit proposed

The audit's entry proposed flipping the language from inside the packaged build with
`gn.voice.lang ru|en`. The cleaner route is the **file** that same subsystem reads and writes:

* `UGNVoiceSubsystem::Initialize` reads `Saved\GNVoice.ini` `[Audio] Language` (`GNVoiceSubsystem.cpp:249-254`);
* `SetLanguage` writes the same file (`:284-286`).

Pre-writing the ini selects the language at launch. Fewer moving parts than synthesized keystrokes,
no console, and it is the same code path a player's saved preference takes. Probe:
`_staging\w67_lang_probe.ps1` → `_staging\w67_lang_probe_out.txt`, exit 0.

**Design: two runs, one archive.** English, then Russian, against the same cooked
`_ship\Beta1Dev` payload. Same bytes, one variable.

## 3. The measurement

The product's own record of the language selection, from the probe log
(`_staging\w67_lang_probe_out.txt:8`, `:30`, `:37`, `:59`):

```
menu page=EGNMenuPage::MainMenu lang=0 title='Night with Grandpa' rows=3
menu page=EGNMenuPage::Settings  lang=0 title='Settings' rows=24
menu page=EGNMenuPage::MainMenu  lang=1 title='<Russian>' rows=3
menu page=EGNMenuPage::Settings   lang=1 title='<Russian>' rows=24
```

So `lang` flipped, the page was reached, and 24 rows were built. The question was answerable.

The pixels, which are the only evidence about text that nothing logs:

| Frame | What an English player actually read |
|---|---|
| `_staging\w67_lang_menu_en.png` | `Play` / **`OpenSettings`** / `Quit` |
| `_staging\w67_lang_settings_en.png` | `DisplayMode`, `ResolutionScale`, `FrameRateLimit`, `QualityTier`, `HardwareRayTracing`, `GlobalIllumination`, `AntiAliasing`, `RayReconstruction`, `FrameGeneration`, `HDROutput`, `PathTracing`, `HDRPaperWhiteNits`; reasons `(NotOnThisHardware)`, `(NotActiveOnThisDisplay)`, `(NotInThisBuild)`; values `LumenHW`, `RayTraced` |
| `_staging\w67_lang_settings_ru.png` | the control: correct Russian, except the two delegated NVIDIA rows (`RayReconstruction`, `FrameGeneration` — deliberate, see §5) and `«Трассировка путей (NotInThisBuild)»` |

The single-word members (`Resolution`, `VSync`, `Reflections`, `Shadows`, `Reflex`, `Nanite`) look
correct and prove nothing — they are the control that shows the failure needs a word boundary to be
visible. **Only multi-word members are evidence.**

## 4. Root cause, confirmed exactly as predicted

```
GetDisplayNameTextByIndex (Enum.cpp:871)
  #if WITH_EDITOR
     HasMetaData(DisplayName) ? metadata : NameToDisplayString(GetAuthoredNameStringByIndex(...))   :892-893
  #endif
  EnumDisplayNameFn ? ...
  return FText::FromString(RawName)                                                                  :907
```

Two consequences, both measured on screen:

1. **The editor and the cook disagree whenever the DisplayName differs from the entry name.** A cook
   shows the raw name. `HardwareRayTracing` is what shipped.
2. **A delegated label inherits the same defect.** `RayReconstruction` and `FrameGeneration` are
   deliberately never translated ("NVIDIA's own names"), and a delegated row returned the *English*
   value — which was itself the raw entry name. So the Russian frame carried English enum names for
   the same root cause, not because a translation was missing.

## 5. Three readings of the frames that were wrong, and are recorded as wrong

* **English title over a Russian subtitle is the design.** `GNMenuTextForGameTitleSubtitle`
  (`GNMenuWidget.cpp:576`) returns the *other* language's title on purpose, and its comment says so.
* **`RayReconstruction` / `FrameGeneration` in Russian are deliberate delegation**, not a missing
  table entry. The defect is what the delegated text contained, not that it was English.
* **The Settings page title survived as `Settings`** because that enum entry's name and its
  DisplayName are the same single word. A coincidence, and the reason §3's table only cites
  multi-word members.

## 6. A second, genuine gap the pixel read found: the fifth blocker

`EGNSettingBlocker::NotInThisBuild` had **no Russian arm** — it fell to `default: return English`, so
a Russian player read «Трассировка путей (NotInThisBuild)». The blocker census in
`FGNMenuEveryStringHasARussianTranslation` walked **four** of the five members, so no test asked.
A census that skips the gap certifies the gap; the loop now walks five.

## 7. The fix

| What | Where |
|---|---|
| English authored per member, `EGNMenuAction` / `EGNSettingKind` / `EGNScalarKind` / `EGNSettingBlocker` | `GNMenuWidget.cpp:713`, `:733`, `:762`, `:776` |
| The 7 option enums, 37 values | `GNMenuOptionEnglishLabel`, `GNMenuWidget.cpp:1014` |
| `EnumText` derives from the enum's **authored** name in both populations (no `#if`) | `GNMenuWidget.cpp:188` |
| Russian arm for `NotInThisBuild` | `GNMenuWidget.cpp:950` |
| Blocker census 4 → 5 | `GNMenuWidgetTests.cpp` |
| Drift test: every shipped English literal vs the headers' `UMETA` text | `NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata` |

**Why authored, not derived.** Deriving via `FName::NameToDisplayString` was tried and rejected: it
loses `"(composite)"` from `HardwareRayTracing`, drops `"DLSS"` from the anti-aliasing modes, and
turns `NotOnThisHardware` into `"Not On This Hardware"` — a third string that neither author wrote.
The header's `UMETA` text is the authored truth, so the shipping string is now a copy of it rather
than a transformation of it.

**Why the drift test is the price.** Retyping 60+ strings creates a second source. The test walks all
eleven enums and fails if a literal and its header part company, with a `>= 73` floor so that a
dropped family cannot pass as zero mismatches.

**Its blind spot, named rather than hidden:** it runs in an editor context, where the metadata exists,
so it cannot fail for a cook-specific reason. What makes the cook correct is that the text functions
no longer consult metadata *at all* — the property is structural, not tested.

**Nothing in the Russian tables was retyped.** The English lives in `static` helpers so the Cyrillic
copy was never rewritten; the Russian behaviour is unchanged except for the added blocker arm.

## 8. The second red, and the tautology that had been hiding it

The first build after the change produced a **second** red beside the known-intentional one:
`NightWithGrandpa.Menu.Widget.OptionColumnNamesEveryEnumRow`, in both populations, with five failures
all of the same shape (`_staging\testrun_w68_nullrhi_nullrhi.log.copy:6264`, `:6270`, `:6272`,
`:6274`, `:6275`):

```
Expected 'EGN_GIMode option 3' to be "EGN MAX", but it was "EGN GIMode:: EGN MAX".
```

Two defects, neither of them the label fix:

1. **The census walked the `_MAX` sentinel as if it were an option.**
   Its filter compared `GetNameByIndex` against the bare names `"_MAX"`, `"MAX"`, `"MAXHidden"`, and
   the reflected sentinel is `"<EnumName>_MAX"` — `"EGN_AAMode_MAX"` — which none of them match.
   The correct suffix rule was already in this file **four times**, with the measurement written down
   (`GNMenuWidgetTests.cpp:2807-2813`, `:3665-3673`, `:3791-3797`). This census was the one survivor.
2. **The fallback was rendering the fully qualified entry name.** `GetNameByValue` returns
   `Names[].Key` (`Enum.cpp:356-367`), i.e. `EGN_GIMode::EGN_MAX`, and
   `NameToDisplayString` turns that into `EGN GIMode:: EGN MAX`. The engine's own fallback does not do
   this: `GetNameStringByIndex` strips the scope (`Enum.cpp:769-786`) and that is what
   `Enum.cpp:892-893` feeds to `NameToDisplayString`. `GetAuthoredNameStringByValue` is public and its
   contract is the one this function promises — *"consistent in cooked and editor builds"*
   (`Class.h:3029-3041`). `EnumText` now uses it.

**Why the census bug survived until now, which is the part worth keeping.** The old assertion
compared the product's English to `GetDisplayNameTextByValue` — *the same call the product made*. It
was a **tautology**: no input could fail it, including a sentinel it should never have walked. The
moment the English became authored, the same line became a real comparison of authored text against
metadata, and it failed twice in one afternoon: on the qualified-name fallback, and on the sentinel.

Three consequences recorded in the file:

* the sentinel filter now uses the suffix rule its four siblings already used;
* the comment that claimed the labels were "read through reflection rather than retyped … for the
  same reason every other label in this file is" is **retracted in place** — the labels are authored
  now, deliberately;
* two other justifications that named the same retired mechanism (`GNMenuWidgetTests.cpp:751` area
  and the page-title assertion) are retracted in place too.

This is the general lesson: **a test that compares the product to the same function the product calls
is not a test.** It reads like coverage and it cannot fail. The retype did not merely fix copy — it
removed a blindfold.

---

## 8.5 The pixel no assertion could catch: `Nanite … 1`

Both frames show the label `Nanite` beside the value **`1`** — the pre-fix crop
(`_staging\w68_prefix_nanite_row.png`, taken from `w68_prefix_settings_en.png`) and the post-fix
`_staging\w67_after_settings_en.png`, and the Russian frame the same. **Pre-existing**, proven by
that crop: I first read the pair as "pre-fix `On` → post-fix `1`" and called it a regression of my
own change; the crop says the pre-fix frame read `1` too, and the misread is recorded here because
that is exactly the kind of claim that would otherwise be written into a receipt as fact.

**Cause.** Nanite is a two-state row: `OptionValues {0,1}` and
`SelectedIndex = Settings->IsNaniteEnabled() ? 1 : 0` (`GNMenuSystem.cpp:2214-2216`), applied as
`Value != 0` (`:2450`), and the file calls it *"A GENUINE TWO-STATE ROW"* (`:2173`). But
`IsBooleanRow` (`GNMenuWidget.cpp:111`) did not list it, and `OptionEnumFor(Nanite)` is `nullptr`,
so `GNMenuTextForOption` fell through to `EnumText(nullptr, 1)` and printed the ordinal.

**Why nothing saw it.** `"1"` is not empty. The suite even documents this exact class of defect at
`GNMenuWidgetTests.cpp:3015-3018` — *"a row that is neither in the first switch nor boolean reaches
`EnumText(nullptr, …)`, which returns the BARE NUMBER … a real defect that every existing assertion
passes"* — but nothing ever passed `Nanite` to `GNMenuTextForOption`.

**Fix.** `case EGNSettingKind::Nanite:` added to `IsBooleanRow`, with the reasoning in place so the
next reader does not delete it as a boolean collapse (the thing that would be wrong for Reflex,
which has three options). Regression assertion added: Nanite's two states must read exactly like
VSync's two states **in both languages**, must not be bare numbers, and must read differently from
each other. It fails on the pre-fix code by construction.

**Why VSync is the reference rather than a literal.** Both rows are two-state, so a wording change
must move both or neither, and the assertion keeps holding under either decision without retyping
English or Cyrillic copy in a test — the drift test owns that job.

## 8.6 Recorded, not changed: `Resolution Scale … 0`

Same frame, same gate, and **not** touched.

`GNMenuWidget.cpp:1239-1242` renders `FText::AsNumber(Value * 0.01)` while its own comment says
*"multiplying by 100 is arithmetic, not interpretation"* — the prose and the arithmetic disagree, and
the column is a FRACTION (100 % would read `1`), not a percentage.

The `0` is not a formatting artefact of a 100 % setting, which is why a `%` sign would be the wrong
repair: `SelectedIndex` is `FindNearestIndex(OptionValues, RoundToInt(CurrentValue))`
(`GNMenuSystem.cpp:1891-1892`), `CurrentValue` is what `GetResolutionScaleInformationEx` reports
(`:1864`), and `OptionValues` is `{RoundToInt(MinValue)} ∪ {70,80,90,100} ∪ {RoundToInt(MaxValue)}`
(`:1869-1877`). To print `0`, the nearest option to the engine-reported scale must BE `0`.

So this is either an engine-reported 0 or a stored 0 — a measurement question, not a copy question.
The next step is a log of `CurrentNormalized / CurrentValue / MinValue / MaxValue`, which is a
different instrument from this thread's, and adding a `%` here would only make the same number look
deliberate.

---

## 9. Verification

Filled in as the runs land. Every line below is a command run in this session.

### 9.1 Build

`_staging\w63_build_all.ps1`, kill → build in order, exit 0. **Twice**: once for the label fix, and
again after the `EnumText` and census corrections that §8 describes.

First pass (`start=2026-11-01T01:10:50`, `01:11:22`, `01:12:11`):

```
BUILD target=GrandpaNightEditor config=Development  EXITCODE=0 Result: Succeeded
BUILD target=GrandpaNight       config=Development  EXITCODE=0 Result: Succeeded
BUILD target=GrandpaNight       config=Shipping     EXITCODE=0 Result: Succeeded
ALL BUILDS OK
```

Second pass (`start=2026-11-01T01:18:08`, `01:18:38`, `01:19:28`):

```
BUILD target=GrandpaNightEditor config=Development  EXITCODE=0 Result: Succeeded
BUILD target=GrandpaNight       config=Development  EXITCODE=0 Result: Succeeded
BUILD target=GrandpaNight       config=Shipping     EXITCODE=0 Result: Succeeded
ALL BUILDS OK
```

The second pass is also the proof that the new drift test and the corrected census compile — they live
in the game module, which all three targets build.

Third pass, after the `Nanite` fix of 8.5 (`start=2026-11-01T02:26:14`, `02:26:46`, `02:27:38`):

```
BUILD target=GrandpaNightEditor config=Development  EXITCODE=0 Result: Succeeded
BUILD target=GrandpaNight       config=Development  EXITCODE=0 Result: Succeeded
BUILD target=GrandpaNight       config=Shipping     EXITCODE=0 Result: Succeeded
ALL BUILDS OK
```

### 9.2 Suite

`_staging\run_suite.ps1`, both populations, same build, counted from each run's own `Test Completed`
lines. `MISSING 0` in both means the run was not abandoned part-way.

| Population | File | Found | Success | Fail | Intentional red | `OptionColumnNamesEveryEnumRow` |
|---|---|---|---|---|---|---|
| `-nullrhi` | `_staging\testrun_w70_nullrhi_nullrhi.log` | **244** | **243** | **1** | `EscapeAndLoseGatesResolveAgainstRealLevels` | **PASS** |
| RHI | `_staging\testrun_w70_rhi_rhi.log` | **251** | **250** | **1** | `EscapeAndLoseGatesResolveAgainstRealLevels` | **PASS** |

Both rows were re-run **after** the `Nanite` edit and the counts did not move - deliberately, and it is
worth stating why rather than leaving it to look like a stale table: the `Nanite` work added assertions
INSIDE the existing option-column test, so a green suite here is the same roster of test *paths* with
more assertions behind one of them. A count is a statement about how many tests were found, never
about how much they check.

Against the recorded baseline (243/242/1 and 250/249/1 at `9f09fcf`), both populations are **+1 found,
+1 success, and the same single intentional red** — the +1 is the new drift test.

The intermediate run is kept as evidence of the diagnosis, not discarded
(`_staging\testrun_w68_nullrhi_nullrhi.log.copy:6264`):

```
found 244  verdict 244 (Success 242 + Fail 2)
  OptionColumnNamesEveryEnumRow   <-- the new red
  EscapeAndLoseGatesResolveAgainstRealLevels
```

### 9.3 Cook, and the archive carrying this build

`_staging\w63_cook.ps1`, absolute `-Archive`, `-stage` and `-archive` in one BuildCookRun per config,
Development then Shipping:

```
COOK config=Development archive=E:\GNight\_ship\Beta1Dev   EXITCODE=0  DEV_EXIT=0
COOK config=Shipping    archive=E:\GNight\_ship\Beta1      EXITCODE=0  SHIP_EXIT=0
ALL COOKS OK
```

**The first attempt failed, and the failure is kept here because it is a trap and not an accident.**
It returned in 1.4 s with:

```
A conflicting instance of Global\UnrealBuildTool_Mutex_720c526885cda0d66634ded09725728e3aeb8069 is already running.
Result: Failed (ConflictingInstance)
AutomationTool exiting with ExitCode=10 (Error_SDKNotFound)
```

An **SDK-shaped exit code for a mutex collision**, with no compile error anywhere in the log. The cause
was mine: a duplicate build+suite invocation was still running its RHI pass, so the `-build` step inside
the cook could not start. No archive was touched and nothing was rebuilt; the cook was re-run once the
engine lane drained. The rule this adds to 2.3 is one level up from the one already written down:
**the UBT mutex is held by any UBT, not only by a live editor, so "no editor running" is not the same as
"the build lane is free."**

Archive equals `Binaries`, proven by SHA256 on the executable - the only proof that an archive carries
the current build, because this toolchain is not byte-reproducible and a rebuild keeps the size while
changing the bytes:

| Config | File | Bytes | SHA256 | Equal |
|---|---|---|---|---|
| Development | `Binaries\Win64\GrandpaNight.exe` | 360 286 720 | `CCB4EF92547D6E4B298AACA51098741631871C2A32E148A83D87D08D964C6960` | ✅ |
| Development | `_ship\Beta1Dev\...\Binaries\Win64\GrandpaNight.exe` | 360 286 720 | `CCB4EF92547D6E4B298AACA51098741631871C2A32E148A83D87D08D964C6960` | ✅ |
| Shipping | `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` | 180 843 520 | `25D1063B2F33EA6194650CCC47C4678AD46D00A4EBE7335707E6FB68FF797E7C` | ✅ |
| Shipping | `_ship\Beta1\...\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` | 180 843 520 | `25D1063B2F33EA6194650CCC47C4678AD46D00A4EBE7335707E6FB68FF797E7C` | ✅ |

Cooked content is unchanged, which is what a C++-only edit must produce:

| Pak | Bytes | SHA256 |
|---|---|---|
| `_ship\Beta1Dev\...\Content\Paks\pakchunk0-Windows.pak` | 12 574 786 | `1E75016AD6B85CBFBC0E1792B8615AEA58E6441453C6D6C7557F278AFF3DBFC7` |
| `_ship\Beta1\...\Content\Paks\pakchunk0-Windows.pak` | 12 565 945 | `42A23CDA72F0456236B760D4575DE1FD00FC6247F592106717D42830728C7057` |

### 9.4 Post-fix probe, and the pixels

`_staging\w67_lang_probe.ps1 -Exe <Beta1Dev game exe> -Tag nanite`, exit 0. A **fresh packaged
process**, language settled through `Saved\GNVoice.ini` - the same path a player's saved preference
takes - with no synthesized keystrokes.

The product's own claim, from the packaged log:

```
menu page=EGNMenuPage::MainMenu lang=0 title='Night with Grandpa' rows=3
menu page=EGNMenuPage::Settings  lang=0 title='Settings'          rows=24
menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом'    rows=3
menu page=EGNMenuPage::Settings  lang=1 title='Настройки'      rows=24
```

Read from the pixels with the `read` tool this session:

| What | Before the fix | After the fix |
|---|---|---|
| Main menu row 2 | `OpenSettings` | **`Open Settings`** |
| `HardwareRayTracing` label | `HardwareRayTracing` | **`Hardware Ray Tracing (composite)`** |
| `GlobalIllumination` value | `LumenHW` | **`Lumen (Hardware RT)`** |
| `Reflections` value | `RayTraced` | **`Ray Traced (HW)`** |
| `Shadows` value | `VSM` | **`Virtual Shadow Maps`** |
| `QualityTier` value | `Reference` | **`Reference (Ampere 8 GB)`** |
| `FrameGeneration` | no reason given | **`(Not available on this hardware)`** |
| `PathTracing` in Russian | untranslated | **`Трассировка путей («Недоступно в этой сборке»)`** |
| `Nanite` | **`1`** in both languages | **`On`** / **`Вкл.`** |
| `Resolution Scale` | `0` | `0` - **unchanged on purpose, 8.6** |

Frames, **committed** under `Research\evidence\` (a render nobody committed is a render that did not
happen):

| Frame | What it shows |
|---|---|
| `w68_prefix_settings_en.png` | the shipped page **before** the retype: `OpenSettings`, `LumenHW`, `RayTraced`, `VSM`, `Reference` |
| `w68_prefix_settings_ru.png` | same page, Russian - the control |
| `w68_prefix_nanite_row.png` | the `Nanite` row crop: label `Nanite`, value `1` |
| `w68_after_settings_en.png` | **after** the retype: `Open Settings`, `Lumen (Hardware RT)`, `Ray Traced (HW)`, `Virtual Shadow Maps`, `Reference (Ampere 8 GB)` |
| `w68_after_settings_ru.png` | the Russian page with the fifth blocker arm |
| `w68_after_menu_en.png` | main menu after: `Play` / `Open Settings` / `Quit` |
| `w68_nanite_settings_en.png` | **current build**: `Nanite ... On`, `NVIDIA Reflex ... On` |
| `w68_nanite_settings_ru.png` | **current build**: `Nanite (виртуализация геометрии) ... Вкл.` |
| `w68_nanite_menu_en.png`, `w68_nanite_menu_ru.png` | the two main-menu frames from the same probe |

Working copies of the same frames remain in `_staging\` under their probe tags.

**What this does not prove.** The five option-column rows still render English values inside the Russian
menu - a documented KNOWN GAP, asserted by count in the census, not a claim of translation. And no human
has sat in front of the page: this is a pixel claim about one frame per language, not a claim that the
menu reads well, and it says nothing about the rows below the fold on a 1280x720 client.

