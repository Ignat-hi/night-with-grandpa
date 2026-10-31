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
  (`GNMenuWidget.cpp:596`) returns the *other* language's title on purpose, and its comment says so.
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
| English authored per member, `EGNMenuAction` / `EGNSettingKind` / `EGNScalarKind` / `EGNSettingBlocker` | `GNMenuWidget.cpp:694` (banner), `:733` (Action), `:753` (SettingKind), `:782` (ScalarKind), `:796` (Blocker) |
| The 7 option enums, 37 values | `GNMenuOptionEnglishLabel`, `GNMenuWidget.cpp:1034` |
| `EnumText` derives from the enum's **authored** name in both populations (no `#if`) | `GNMenuWidget.cpp:216` |
| Russian arm for `NotInThisBuild` | `GNMenuWidget.cpp:970` |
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
`IsBooleanRow` (`GNMenuWidget.cpp:118`) did not list it, and `OptionEnumFor(Nanite)` is `nullptr`,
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

`GNMenuWidget.cpp:1258` renders `FText::AsNumber(Value * 0.01)` while its own comment says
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

### 9.5 Re-verification after the comment corrections (`w71`)

The citation fixes in §10 are comment-only, but they still change the source files, and this toolchain is
not byte-reproducible - so a build invalidates every archive until it is re-cooked. This is the cycle that
proves the shipped artifacts carry the current tree.

Build (`_staging\w63_build_all.ps1`, kill then build in order):

```
BUILD target=GrandpaNightEditor config=Development  EXITCODE=0 Result: Succeeded   (start 03:32:23)
BUILD target=GrandpaNight       config=Development  EXITCODE=0 Result: Succeeded   (start 03:32:52)
BUILD target=GrandpaNight       config=Shipping     EXITCODE=0 Result: Succeeded   (start 03:33:37)
```

Suite, both populations, counted from each run's own `Test Completed` lines by `_staging\run_suite.ps1`:

| Population | Found | Test Completed | Success | Fail | no verdict |
|---|---|---|---|---|---|
| `-nullrhi` (`_staging\testrun_w71_nullrhi_nullrhi.log`) | 244 | 244 | 243 | 1 | 0 |
| RHI up (`_staging\testrun_w71_rhi_rhi.log`) | 251 | 251 | 250 | 1 | 0 |

**`Found == Test Completed` in both**, so neither run was abandoned part-way. The single red is
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, the intentional one. These
are the recorded baseline counts, unchanged - which is what a comment-only edit should produce.

Cook (`_staging\w63_cook.ps1`): `DEV_EXIT=0`, `SHIP_EXIT=0`, `ALL COOKS OK`.

Archive currency, by SHA256 (the only valid proof, per §9.3):

| Artifact | Size | SHA256 | Verdict |
|---|---|---|---|
| Dev exe (project and `_ship\Beta1Dev`) | 360 286 720 | `EA14F0F9FE1BC5530B3B0A64BF6A23D340AC62109CE42D38E612805D9CCD986A` | **identical to each other** |
| Ship exe (project and `_ship\Beta1`) | 180 843 520 | `25D1063B2F33EA6194650CCC47C4678AD46D00A4EBE7335707E6FB68FF797E7C` | **identical to each other**, and unchanged from §9.3 |
| Dev pak (`_ship\Beta1Dev`) | 12 574 786 | `1E75016AD6B85CBFBC0E1792B8615AEA58E6441453C6D6C7557F278AFF3DBFC7` | matches §9.3 exactly |
| Ship pak (`_ship\Beta1`) | 12 565 945 | `42A23CDA72F0456236B760D4575DE1FD00FC6247F592106717D42830728C7057` | matches §9.3 exactly, and equals `Saved\StagedBuilds` |

**The Shipping executable did not move at all** - same size, same hash as the build that preceded this pass.
That is the strongest available statement that the comment edits changed no machine code, and it is
measured rather than assumed. The only artifact whose hash moved is the Development exe, at an unchanged
`360 286 720` B; the plausible cause is a per-link PDB signature, which is **not measured here** and is
offered as the likely reason, not as a finding.

Probe (`_staging\w67_lang_probe.ps1 -Exe <Beta1Dev game exe> -Tag w71`), a **fresh packaged process**:

```
lang=0  menu page=EGNMenuPage::MainMenu  title='Night with Grandpa'  rows=3
        menu page=EGNMenuPage::Settings  title='Settings'            rows=24
lang=1  menu page=EGNMenuPage::MainMenu  title=<Cyrillic>            rows=3
        menu page=EGNMenuPage::Settings  title=<Cyrillic>            rows=24
PROBE_EXIT=0
```

Frames, **committed** to `Research\evidence\` rather than left in scratch (`Saved/` and `_staging` are not
the place a render survives): `w71_menu_en.png`, `w71_settings_en.png`, `w71_menu_ru.png`,
`w71_settings_ru.png`. All four were opened with the `read` tool this session, and the front end is the
part that was never re-checked after the retype:

- `w71_menu_en.png` - title `Night with Grandpa`, rows `Play` / **`Open Settings`** / `Quit`. The two-word
  member is the discriminator: it renders `Open Settings`, not `OpenSettings`, so the fix survives a cook.
- `w71_menu_ru.png` - title `Ночь с Дедом`, rows `Играть` / `Настройки` / `Выход`, the Settings row
  carrying the hover accent because the probe had just clicked it. Bilingual, translated, legible.
- `w71_settings_en.png` - the value column reads `Lumen (Hardware RT)`, `Ray Traced (HW)`,
  `Virtual Shadow Maps`, `Reference (Ampere 8 GB)`, `TSR`. **No raw entry name anywhere.**
- `w71_settings_ru.png` - translated labels, with the five product-name values still Latin, which is the
  documented KNOWN GAP and not a regression.

The title block renders both names in both languages (English menu carries the Russian name as its
subtitle and vice versa). That is the shipped design, recorded here so it is not later mistaken for the
English-only defect this receipt is about.

**A measurement this pass added, and the caveat it retires.** `AGENTS.md` records the settings scrollbar as
*"still visually unverified - `FWidgetRenderer` returns a byte-identical capture either way"*. Both packaged
frames refute that, and measurably rather than by impression: at x=1233 there is a column of **440 of 440
pixels** above L>55 in y=120..560, thumb `R120 G120 B124` against track `R62 G64 B70` (about 4.9:1).
440 px of a ~600 px track is the proportion a 24-row list with ~18 visible rows should have - a correctly
sized thumb, not a stray bright line.

**What is still not proven: that a click at the bottom of the scrolled list actually leaves the page.** The
affordance is now visible and correctly proportioned in a packaged window; the click-through is not tested
here, and the soft-lock this project shipped once was exactly a case where every assertion passed and only
the input path was missing.

## 10. The citation drift this fix caused, and the sweep that found it

The retype of §7 replaced five `EnumText` fall-throughs with an authored English table. It therefore moved
**every line after it** in both files - and every `file:line` citation in the comments of those files had
been written against the old numbering. The fix that made the menu honest made its own documentation
wrong, which is the same class of defect as §8: a claim that reads as verified and is never re-opened.

This section is the sweep. It is also a retraction: three comments in these files asserted a *mechanism*
that the retype deleted, and they were being read as guarantees.

### 10.1 Three mechanism claims retracted, not re-pointed

| Where | Claim | Why it is false now |
|---|---|---|
| `GNMenuWidget.cpp:1137-1151` | "English is the SAME call the old fall-through made and the English rendering cannot have changed" | **True in the editor, false in the package.** `EnumText` calls `GetDisplayNameTextByValue`, which reads `UMETA(DisplayName)` only `#if WITH_EDITOR` (`Enum.cpp:880-900`) and returns the **raw entry name** otherwise (`:907`). The editor printed `Dynamic (scales to refresh rate)`; the cook printed `Dynamic`. |
| `GNMenuWidget.cpp:1303-1315` | "The five that remain ... reach the identical `EnumText` through that function's `return English`, so their rendering is unchanged" | Same split. The cook printed `LumenHW`, `VSM`, `Reference` - the prefix frames - where the editor printed their UMETA text. |
| `GNMenuWidgetTests.cpp:3208-3217` | "ENGLISH MUST BE UNCHANGED BY ALL OF THAT" | Written and green in the editor only, and contradicted by the assertion directly beneath it: that assertion pins `Dynamic (scales to refresh rate)`, a string the **cook** could not produce. The comment was already false about the build a player runs. |

The invariant that actually survives is narrower and is the one worth keeping: **any enum
`GNMenuOptionEnglishLabel` does not name falls to `EnumText(OptionEnumFor(Kind), Value)` in its default
arm, and that IS the old fall-through.** It is now stated as the narrow claim it is.

**And the table invents no copy.** This is the part I got wrong first and had to be corrected on:
I initially wrote that the authored English was *"deliberately RICHER than the enum's own name"*, using
`Dynamic (scales to refresh rate)` as the example. The green assertion at
`GNMenuWidgetTests.cpp:3490-3491` - which compares the product's English against
`Row.OptionEnum->GetDisplayNameTextByValue(...)` and passes - says otherwise, and the header agrees:
`GNGameUserSettings.h:48` `LumenHW UMETA(DisplayName = "Lumen (Hardware RT)")`, `:62` `RayTraced
UMETA(DisplayName = "Ray Traced (HW)")`, `:152` `VSM UMETA(DisplayName = "Virtual Shadow Maps")`,
`:196` `Reference UMETA(DisplayName = "Reference (Ampere 8 GB)")`, `:245` `Dynamic UMETA(DisplayName =
"Dynamic (scales to refresh rate)")`. **Every string in the table is the enum's own metadata**, which is
the point: a cook cannot read `UMETA` text, so the table restores the editor's labels to the package
rather than replacing them. A test that passes is evidence, and this one refuted my own prose.

The same check cleared a suspicion rather than confirming one: `GNMenuWidgetTests.cpp:3218`'s test name
reads *"and the English column is still the enum's own DisplayName"*, which looks like the same stale
claim - and it is **true**, because the authored string IS the `DisplayName`. Renaming it would have
been a real regression in the one place the metadata is asserted.


### 10.2 Fifteen re-points, each measured in this session

No number below was inherited. Each was produced by searching the **final** file for the construct the
claim describes, then reading the target line back to confirm the content matches.

| File | Claim | Cited | Measured |
|---|---|---|---|
| `GNMenuWidget.cpp` | the Russian HardwareRayTracing string | `:653` | **`:875`** |
| `GNMenuWidget.cpp` | the Russian AntiAliasing string | `:657` | **`:879`** |
| `GNMenuWidget.cpp` | `GNMenuWidgetPrivate` opens | `:33` | **`:34`** |
| `GNMenuWidget.cpp` | `GNMenuLocPrivate` (owns `Translate`) opens | `:450` | **`:529`** |
| `GNMenuWidget.cpp` | `GNMenuTextForSetting` | `:613` | **`:854`** |
| `GNMenuWidget.cpp` | the "NVIDIA product names stay Latin" rule | `:641-650` | **`:522-523`** |
| `GNMenuWidget.cpp` | the Russian row-label table | `:627-652` | **`:869-924`** |
| `GNMenuWidget.cpp` | `NewValue->SetAutoWrapText(false)` | `:1078` | **`:1781`** |
| `GNMenuWidget.cpp` | `MoveSelection`'s from-nothing branch | `:2168` | **`:3105`** |
| `GNMenuWidget.cpp` | `EnumText` | `:170` | **`:208`** |
| `GNMenuWidgetTests.cpp` | "Reading a name CAN tell" | `:228` | **`:243`** |
| `GNMenuWidgetTests.cpp` | "a screen full of empty rows is invisible" | `:1334` | **`:1354`** |
| `GNMenuWidgetTests.cpp` | the `144 FPS` FrameRateLimit row argument | `:2452-2457` | **`:2970-2982`** |
| `GNMenuWidgetTests.cpp` | `GNMenuOptionEnumText` | `:747` | **`:1128`** |
| `GNMenuWidgetTests.cpp` | the `bIsProductName` "keeps Latin" rule | `:2396-2405` | **`:2904-2931`** |

One citation was not re-pointed but **deleted**, because its subject no longer exists: a note claimed
`WindowModeText` had already rejected a longer name *"at :123-126"*. That reasoning is not in
`WindowModeText` any more (nor was it at `:123-126`), so the sentence now states the reason without
pretending to cite it. **A pointer to something that has been rewritten away is worse than no pointer** -
it invites a reader to check, find nothing, and distrust the surrounding paragraph.

### 10.3 The instrument, and why the first version of it was wrong

The sweep was a detector: for every comment line, extract `:NNN`, then flag the target if it is **blank,
a lone brace, an `#include`, a `return`, or a `default:`** - i.e. a line no prose claim could be about.

That instrument found the mechanically broken pointers but is blind in two directions, and both bit:

- **It cannot see a target that exists and is unrelated.** `:2452-2457` is a real block about an entrance
  animation, so the detector passed it; the claim was about `FrameRateLimit`. The honest tally: the
  filter flagged **three** lines in the whole sweep, **two of them real** (`:170` landing on a brace,
  `:2396-2405` on a brace). **The other thirteen of the fifteen were found by reading the target line**,
  not by matching. A filter can find a citation that points at nothing; it cannot find one that points
  at the wrong thing.
- **It produces false positives on cross-file citations.** `GNMenuWidget.cpp:128` cites
  `GNMenuSystem.cpp:2173, :2214-2215` on one line; the detector strips the filename and judges `:2214`
  **against the wrong file**. It is left alone - and the way it left the report is the sharper lesson:
  the final sweep reports **0 suspects in 3 333 lines and 0 in 4 180**, and that zero does **not** mean
  this citation was verified. The comment insertions above it moved `GNMenuWidget.cpp:2214` onto a real
  code line, so the detector stopped seeing a blank target. **The instrument's silence changed while the
  citation did not.** A zero from a detector is worth only what the last time it was seen to fire is
  worth.

**A detector that reports zero has proved nothing until it has been shown to fire.** This one fired on
sixteen real defects before it was believed, and its last remaining hit is the false positive that shows
it is still looking.

### 10.4 What the sweep does not cover

Semantic drift inside a paragraph that cites no line at all. §10.1's three claims were found that way -
by reading, not by matching - and no filter would have flagged them, because their defect was that they
were *confidently true yesterday*. The general rule from this pass: **when a change rewrites a mechanism,
grep for the mechanism's description, not only for its line number.**

### 10.5 Pointers this change displaced in OTHER documents

The retype added ~285 lines to `GNMenuWidget.cpp`, so **every pointer into that file, in every document,
moved** - including documents this pass does not own. Measured, not estimated:

| Document | Claim | Cited | Measured |
|---|---|---|---|
| `AGENTS.md:861-865` | `AddRow(EGNMenuAction::NitsCalibration, …)` | `GNMenuWidget.cpp:2258`, `Back` at `:2260` | **`:2639`**, `Back` at **`:2641`** |
| `BUILD_REPORT.md:448`, `:2627` | the same row | `GNMenuWidget.cpp:2258` | **`:2639`** |
| `_staging\w67_lang_probe.ps1` header | "every action label ... takes its English half from exactly that call" | `:643-644`, `:690-693` | the claim itself is **retired**: action labels come from `GNMenuEnglishLabel(EGNMenuAction)` at `:733`, called at `:812` |

Handling, and why it differs by document:

- **`AGENTS.md` is corrected in place.** It is the entry point every session reads, so a wrong pointer
  there is paid for on every future pass.
- **`BUILD_REPORT.md` is left as written, and corrected only here.** Its rows are a *session record* of
  what was true when that session ran; silently rewriting the number would make the record claim a
  verification that did not happen then. This is the same reasoning `docs/topic/known-false-claims.md`
  applies to retractions - preserve, do not quietly repair - and it is why the correction lives in a
  table with both values visible rather than as an edit.
- **The probe script's header is corrected in place**, because it is the justification for an
  *instrument* rather than a record: the instrument still works, only the pointer and the tense moved.

One more, which is not a pointer but a stale *name*: the receipt's own §7 table cited
`GNMenuWidget.cpp:713`, `:733`, `:762`, `:776`, `:1014`, `:188`, `:950` and `:111` - all written before
the retractions above and all displaced by them. Re-measured for this section: banner `:694`, `Action`
`:733`, `SettingKind` `:753`, `ScalarKind` `:782`, `Blocker` `:796`, `GNMenuOptionEnglishLabel` `:1034`,
`GetAuthoredNameStringByValue` `:216`, the `NotInThisBuild` Russian arm `:970`, `IsBooleanRow` `:118`,
the `Resolution Scale` render `:1258`, `GNMenuTextForGameTitleSubtitle` `:596`. **A document about
citation drift that contains citation drift is the exact failure this section is describing**, so the
check was run against this file too, not only against the source.



