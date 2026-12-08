# W17 — G-2 spec-gap HUD widgets (battery · listen vignette · crouch · stamina scale)

**Lane:** w17 HUD-source. **Date:** 2026-12-08. **HEAD:** `58cd0f6`.
**Constraints honoured:** NO BUILD, NO UBT, NO EDITOR, no git writes. Only these three files were
touched: `Source/GrandpaNight/GNHudWidget.h`, `Source/GrandpaNight/GNHudWidget.cpp`,
`Source/GrandpaNight/Tests/GNHudWidgetTests.cpp`. `GNCharacter` was read only.
**Why:** owner ruling #7 — the G-2 spec gaps are to be BUILT
(`_staging/roadmap/owner_rulings_2026-12-08.md:15`). `_staging/roadmap/docs_4_spec.md:52`
recorded the HUD gap as "NOT DRAWN — only clock + objective built".

> Every pointer below was re-measured with a command **in this session**; inherited line numbers
> that no longer matched were corrected in the files as well as here (six stale sabotage pointers
> in the test file and four stale character-field pointers in the header were found this way).

---

## 0. Final diffstat (quoted)

```
696  2   Source/GrandpaNight/GNHudWidget.cpp
281  13  Source/GrandpaNight/GNHudWidget.h
713  12  Source/GrandpaNight/Tests/GNHudWidgetTests.cpp
 3 files changed, 1690 insertions(+), 27 deletions(-)
```
(`git diff --numstat` / `--shortstat`, this session.)

The 27 deletions are **not** removed behaviour:
- `.cpp` 2: `StaminaBar->SetRenderOpacity(StaminaBarOpacity(Normalized, Character != nullptr &&
  Character->IsHoldingBreath(), Seconds));` split into a named `bHoldingBreath` local so the
  opacity and the new scale share ONE gate value.
- `.h` 13: the class doc reflowed, and three superseded claims replaced — "both widgets" →
  "every widget", "Three pure helpers" → "Four", and the old sentence **"The spec's 1.06 scale is
  not implemented"**, which this lane makes false.
- tests 12: stale `file:line` sabotage pointers replaced with the re-measured ones (see §5).

---

## 1. What already existed (not duplicated, not renamed)

`GNHudWidget` already built the clock (UI_SPEC §3.2), the one-shot objective line (§5.2) and the
one shared stamina/breath bar (§3.3), with 10 tests in `GNHudWidgetTests.cpp`
(`GrandpaNight.Hud.NightClock.*` ×2, `Objective.*` ×3, `StaminaBar.*` ×4, `Widget.*` ×1). All 10
are untouched; the 4 stamina ones keep their names (`VisibleOnlyDuringAChaseOrAHide`,
`ColourBandsFlipExactlyAtTheirEdges`, `PulsesAtTwoHertzOnlyWhenLowAndHeld`,
`PaletteIsTheClockPairPlusOneDirtyRed`). `GrandpaNight.Defend.Hud.OneBarTwoSkins`
(`Tests/GNDefendTests.cpp:1126`) already covers the bar's existence rule and is not duplicated.

---

## 2. Design contract — what was built, from which number

### 2.1 `WBP_FlashlightBattery` (UI_SPEC §3.4:153-168)

| Piece | Value | Source |
|---|---|---|
| Data | `AGNCharacter::GetFlashlightBatteryNormalized()` 0..1, zero-safe | `GNCharacter.h:353-354` |
| Beam state | `IsFlashlightOn()` | `GNCharacter.h:243-244` |
| Band | `GetBatteryBand()` → `EGNBatteryBand` Full/Low/Critical/Empty | `GNCharacter.h:361-364`, enum `:63-76` |
| Band thresholds | 0.20 / 0.05 — the CHARACTER's, not a HUD copy | `GNCharacter.h:1092`, `:1097` |
| Read path | `UGNUIStatics::GetBatteryNormalized(this)` | `GNUIStatics.h:77-78`; forwards to the pawn at `GNUIStatics.cpp:126-141` |
| Visibility | hidden only at "100 % and light off"; every other pair shows | §3.4:162; `ShouldShowBatteryGauge` `.h:249`, `.cpp:905-914` |
| Cells | 5 × `Border`, 24×14, 4 px gaps; panel 140×20; offsets 48/48 | §3.4:159; build `.cpp:404-474` |
| Fill rule | `Ceil(Normalized × 5)`, clamped 0..5 | `BatteryCellCount` `.h:256`, `.cpp:916-924` — "any fraction of a cell lights it" |
| Colours | charged `#C89A3C`, spent `#2A2620`, critical `#A32B1E` | §3.4:159/:165; `.cpp:70-77`; `BatteryCellColour` `.cpp:926-945` |
| Strobe | square wave, Low at the supplied ~7 Hz, Critical ~12 Hz, off in Full/Empty | §3.4:163-165; `.cpp:947-971`; rates `BatteryLowFlickerHz=7` / `BatteryCriticalFlickerHz=12` `.h:501/:504` |

**The spec's "⛔ BLOCKED — no data source exists" is STALE** (`UI_SPEC.md:156`, and §8 S5 at
`:524` repeats it). The getter exists now (`GNCharacter.h:353-354`), the façade forwards to it
(`GNUIStatics.cpp:140`), and the band enum's own header says the gauge is a consumer
(`GNCharacter.h:361-363`). The gauge therefore shows real charge; no fake value was invented.

**Critical = the last cell is red, and that is not a special case:** at `< 5 %` of five cells
`Ceil` lights exactly ONE cell, so "every lit cell is critical red" and "the last cell goes red"
(`GNCharacter.h:71`) are the same picture at the shipped thresholds.

⚠ **Residual, stated rather than hidden:** the flicker RATES live on the character as protected
fields with no getter (`BatteryFlickerHz` `GNCharacter.h:1109`, `BatteryFlickerHzCritical`
`:1113`), so the widget carries UPROPERTY copies matching them. UI_SPEC §3.4:166 requires the UI
strobe and the beam to share one rate; closing that needs a `GetBatteryFlickerHz()` on
`AGNCharacter` (another lane's file). The helper takes the rates as parameters precisely so that
getter can feed it without touching this widget.

### 2.2 `WBP_ListenVignette` (UI_SPEC §4:172-232)

| Piece | Value | Source |
|---|---|---|
| Trigger | `AGNCharacter::IsListening()` | `GNCharacter.h:246-247` |
| Envelope max | 0.82 | §4:188/:226 |
| Engage / release | 0.18 s / 0.30 s (release slower on purpose) | §4:226-230; `ListenVignetteStep` `.cpp:1065-1087` |
| Edge darkening | 256×256 radial-gradient texture, tint `#000000`, envelope → opacity | §4:188; texture generated `.cpp:113-190`; image build `.cpp:322-348` |
| Letterbox | two Bars, 12 % of height at full, `#000000` at 0.55, sliding in | §4:189; `.cpp:350-374`; fraction `.cpp:1089-1093`; anchor growth `.cpp:1042-1063` |
| Pulse ring | ONE centred ring, 0.55 Hz, scale 0.86→1.0, opacity 0.10→0.0 | §4:190; `.cpp:1095-1112`; ring build `.cpp:376-402` |
| No direction | helpers take only time/opacity; no position, side or threat input anywhere | §4:219; comment `.cpp:1024-1027` |

The two textures are generated at build time through `UTexture2D::CreateTransient`
(`Texture2D.h:342`, allocation) and the mip's `BulkData` (`TextureResource.h:45/:50`), because
`Content/` has no vignette texture and authoring a UMG material is editor work. They are held as
UPROPERTYs so a brush cannot outlive its texture. `SRGB=false` + `TA_Clamp` are set on the mask
(`TextureDefines.h:496/:499`), so the alpha is not colour-decoded and a stretched brush cannot
wrap its rim into the centre.

⛔ **Not this widget's, and nobody should read §4 as fully delivered:** the FOV 90→74, the
desaturation/contrast pass and the −9 dB duck + heartbeat MetaSound are §4.1's table
(`UI_SPEC.md:198-201`); the FOV is the character's camera and the last two are the audio lane's.

### 2.3 `WBP_CrouchIndicator` (UI_SPEC §5.1:236-241)

| Piece | Value | Source |
|---|---|---|
| Trigger | `ACharacter::IsCrouched()` — engine state, no project variable | §5.1:238; `Character.h:855`; `UpdateCrouchIndicator` `.cpp:1118-1155` |
| Visibility | visible while crouched, Collapsed otherwise | §5.1:241; `ShouldShowCrouchIndicator` `.cpp:1157-1163` |
| Copy | **[DRAFT]** RU «ПРИСЕЛ» / EN `CROUCH`, uppercase | no approved string exists in GDD/UI_SPEC; `.cpp:1165-1175` |
| Style | 18 pt, letter-spacing +6, `#8A8578` at 70 % | §5.1:239; build `.cpp:476-500`, colour `.cpp:105-109` |

**Deviation, deliberate:** the spec's fixed `bottom offset 152 px` assumes its own fixed
`120 px` bar. This project's bar is fraction-anchored (6 px above the subtitle band at 0.86 H,
`GNSubtitleWidget.h:146`), so the crouch line stacks on the bar's actual top edge
(`-(Gap 6 + BarHeight 8 + CrouchGap 4)`) and the two cannot overlap at any resolution. The spec's
`40×20 SizeBox` cannot hold the word at 18 pt with +6 spacing either, so the slot is AutoSize;
both deviations are stated in `.cpp:476-480` and `.cpp:492-495`.

### 2.4 The stamina bar's missing half (UI_SPEC §3.3:145)

`StaminaBarScale` (`.h:239`, `.cpp:815-828`) implements the spec's **scale 1.0→1.06** on the
same 2 Hz waveform and the same gate (`bHoldingBreath && Normalized < 0.2`) as the existing
`StaminaBarOpacity`, and `UpdateStaminaBar` pushes it with a centre pivot (`.cpp:305-308`,
`.cpp:776`). The opacity trough stays the shipped **0.45**, not the spec's 0.75: that value is
an authored decision documented in the class, and changing it is a taste call outside this
brief. What this lane adds is the missing half and the proof that the halves share one phase.

---

## 3. Tests added — 8, all headless, all pure-helper

| # | Test ID | Pins |
|---|---|---|
| 1 | `GrandpaNight.Hud.Battery.GaugeHidesOnlyAtFullWithTheLightOff` | the full 5-pair visibility truth table (§3.4:162) |
| 2 | `GrandpaNight.Hud.Battery.FiveCellsFillByCeilingAndShareTheSpecPalette` | ceil fill + clamps + all three spec hexes + critical≠amber |
| 3 | `GrandpaNight.Hud.Battery.FlickerStripStrobesOnlyLowAndCriticalAtTheGivenRates` | 7 vs 12 Hz square wave; Full/Empty silent; rates are parameters |
| 4 | `GrandpaNight.Hud.Listen.EnvelopeEngagesIn018AndReleasesIn030` | exact 0.18/0.30 crossings, mid-flight reversal, dt≤0 no-op |
| 5 | `GrandpaNight.Hud.Listen.EnvelopeStaysClampedAndMonotoneAcrossAFullCycle` | 120 frames up/down: monotone, never >0.82, never <0 |
| 6 | `GrandpaNight.Hud.Listen.LetterboxAndRingFollowTheSpecNumbers` | 12 % letterbox; 0.55 Hz phase; 0.86→1.0 scale; 0.10→0 opacity; monotone |
| 7 | `GrandpaNight.Hud.Crouch.VisibleExactlyWhileCrouchedInBothLanguages` | visibility predicate + RU/EN copy, uppercase, distinct, non-empty |
| 8 | `GrandpaNight.Hud.StaminaBar.ScalePulsesInPhaseWithTheOpacity` | same gate; phase recovered from opacity == phase from scale at 17 samples |

Test file line anchors: `:760`, `:802`, `:907`, `:1007`, `:1069`, `:1152`, `:1290`, `:1353`.
**Expected suite arithmetic: +8 tests** — `-nullrhi` 302→310, RHI 309→317. That is arithmetic
from the baseline banners, **not a receipt**; the merged build lane must re-count from its own
log's `Test Completed` lines and never pair the two populations.

**Runtime evidence lines** the packaged lane can grep (one log line per state CHANGE, not per
frame): `[GNHud] battery band=%d lit=%d normalized=%.3f`, `[GNHud] listen vignette visible=%d
listening=%d`, `[GNHud] crouch visible=%d` (`.cpp:883`, `:1000`, `:1136`).

---

## 4. Sabotage recipes — for the merged build lane

One-line edit each; revert after. Run the named test. Every recipe below was chosen because the
named assertion is the FIRST one that fails, not merely one that fails.

| # | File:line (measured) | Change | Expected red test | Expected message |
|---|---|---|---|---|
| R1 | `GNHudWidget.cpp:913` | `return Normalized < 1.0f;` → `return false;` | `…Battery.GaugeHidesOnlyAtFullWithTheLightOff` | "one fraction below full shows it even with the light off" |
| R2 | `GNHudWidget.cpp:922` | `FMath::CeilToInt(` → `FMath::FloorToInt(` | `…Battery.FiveCellsFillByCeilingAndShareTheSpecPalette` | "any fraction of a cell lights it - ceil, not round" |
| R3 | `GNHudWidget.cpp:936` | `if (Band == EGNBatteryBand::Critical)` → `if (false)` | `…FiveCellsFillByCeilingAndShareTheSpecPalette` | "the critical band's lit cell is #A32B1E" |
| R4 | `GNHudWidget.cpp:970` | `(Phase < 0.5f)` → `(Phase < 0.0f)` | `…Battery.FlickerStripStrobesOnlyLowAndCriticalAtTheGivenRates` | "the low band starts ON" |
| R5 | `GNHudWidget.cpp:1080` | `ListenEngageSeconds` → `ListenReleaseSeconds` | `…Listen.EnvelopeEngagesIn018AndReleasesIn030` | "a full engage takes 0.18 s" |
| R6 | `GNHudWidget.cpp:1081` | `GNHudPrivate::ListenMaxOpacity);` → `999.0f);` | `…Listen.EnvelopeStaysClampedAndMonotoneAcrossAFullCycle` | "the envelope never exceeds the spec's 0.82" |
| R7 | `GNHudWidget.cpp:91` | `ListenLetterboxMaxFraction = 0.12f` → `0.10f` | `…Listen.LetterboxAndRingFollowTheSpecNumbers` | "12 % of height at full envelope" |
| R8 | `GNHudWidget.cpp:1162` | `return bCrouched;` → `return false;` | `…Crouch.VisibleExactlyWhileCrouchedInBothLanguages` | "crouching shows the crouch line" |
| R9 | `GNHudWidget.cpp:826` | `0.5f + 0.5f * FMath::Sin(` → `0.5f - 0.5f * FMath::Sin(` | `…StaminaBar.ScalePulsesInPhaseWithTheOpacity` | "at the opacity peak the scale is 1.06" |

R9 is the in-phase proof's sabotage: the inverted waveform still passes the gate and the trough,
and dies exactly where the two halves must agree. A recipe that cannot fail is a finding, and
these were designed against assertions that already exist in §3.

Also re-measured and corrected in the test file this session (they had shifted under this lane's
own insertions): `GNHudWidget.cpp:784` (bar OR), `:789`/`:793` (band edges), `:806` (pulse
gate), `:811-812` (waveform), `:55-64` (stamina palette), `:28-33` (sRGB comment).

---

## 5. UNVERIFIED — what this lane cannot claim

1. **Nothing was compiled.** NO BUILD was the brief. The C++ has not been through UBT or clangd.
   The **lint gate has now run** against this file in merged build attempt 2 and reported exactly
   one finding in it, the `SetBrushSize` deprecation, fixed in §6 (a re-lint is still owed);
   every engine API used was checked against `E:\fortnite\UE_5.9` source in this
   session (`Texture2D.h:342/:85`, `TextureResource.h:45/:50`, `Image.h:68/:78/:108`,
   `Border.h:136`, `Widget.h:508/:531`, `TextBlock.h:148/:156`, `SlateFontInfo.h:179`,
   `Character.h:855`, `GenericPlatformMath.h:311/:376/:450/:517`, `Color.h:515`,
   `TextureDefines.h:496/:499`, plus `/utf-8` in `GrandpaNight.Shared.rsp`), but API presence is
   not compilation.
2. **No test was executed.** The 8 expected reds in §4 are predictions; the build lane executes
   them. Suite counts in §3 are arithmetic, not measured.
3. **No render.** The vignette gradient, letterbox, ring size (a 620 px square at 1080p), the
   battery cell strip and the crouch line have never been seen on screen. The project's own rule
   applies: a field assertion is not a claim about the screen (§4.1). This is the render gate's
   job and the reason none of the geometry is called "final" here.
4. **Transient-texture creation has never run.** `CreateTransient` + `BulkData` fill + 
   `UpdateResource` is code-path-verified against the engine source, not executed. A null texture
   is handled (the image is made fully transparent rather than the white no-resource brush), and
   the failure path logs nothing — if the overlay is invisible in PIE, that guard is the first
   place to look.
5. **Crouch copy is [DRAFT].** No GDD- or LO-approved string exists; the test pins the draft so a
   change must be deliberate. The spec's "Roboto Condensed Bold" is not available as an engine
   font here — the line renders in the default Roboto at 18 pt, and that is a visible difference
   the render gate should judge.
6. **The flicker-rate single source is open** (§2.1 residual): widget copies vs protected
   character fields. The rates are parameters so the fix is additive on the character.
7. **`UI_SPEC.md` §8's S5 row still says the battery widget is blocked** (`:524`) and §3.4:156
   still says no data source exists. Both are stale; only the owning docs lane can correct the
   spec, and this lane did not edit `Research/`.

**What remains of the brief:** nothing was left unwritten when the provider died — the header was
the first write and the implementation, tests and this receipt are complete. What remains is
outside this lane: the merged build + suite lane compiles, runs the 8 named tests and executes
§4's recipes; an editor/PIE lane takes the render gate for §5.3-5.4.

---

## 6. Lint-gate follow-up — merged build attempt 2

The merged build's lint gate flagged **exactly one** finding in this lane's files:

> `Source/GrandpaNight/GNHudWidget.cpp:332:24: error [clang-diagnostic-deprecated-declarations]`
> `'SetBrushSize' is deprecated: Deprecated. Use SetDesiredSizeOverride instead.`
> (`_staging/lint/lint_report.txt:36`; the other three findings at `:33-35` are
> `Tests/GNNarrativeTests.cpp` — another lane's file, not touched.)

**Fixed at `GNHudWidget.cpp:332`** — one line out, one line in, **same line number, same argument,
byte-for-byte the same geometry** (so the §4 recipe anchors R1-R9 were re-verified after the edit
and all nine still land on their quoted lines; the `.cpp` numstat is still `696/2`):

> `ListenVignetteImage->SetDesiredSizeOverride(FVector2D(1920.0f, 1080.0f)); // §4:188; the old SetBrushSize body was exactly this call (Image.cpp:117-120)`

**The replacement is exactly equivalent for `UImage` — engine evidence, not inference:**

- `UMG/Public/Components/Image.h:77-78` — `UE_DEPRECATED(5.0, "Deprecated. Use
  SetDesiredSizeOverride instead.") UMG_API void SetBrushSize(FVector2D DesiredSize);`
- `Image.h:80-81` — `UMG_API void SetDesiredSizeOverride(FVector2D DesiredSize);`, **not
  deprecated**. It lives on **`UImage` itself**; `Widget.h` has no `SetDesiredSizeOverride` at all
  (0 grep hits), so there is no base-class shadowing to worry about.
- `UMG/Private/Components/Image.cpp:117-120` — the deprecated function's **entire body** is
  `SetDesiredSizeOverride(DesiredSize);`. It was already a pure forwarder: same parameter type,
  same units (slate px), same effect **by construction**, not by resemblance.
- `Image.cpp:122-128` forwards to `SImage::SetDesiredSizeOverride`
  (`SlateCore/Private/Widgets/Images/SImage.cpp:115-118`), which assigns the attribute documented
  at `SImage.h:45-46`: *"When specified, ignore the brushes size and report the
  DesiredSizeOverride as the desired image size."*

**Geometry preserved:** the vignette image's slot is anchor-stretched to the viewport
(`GNHudWidget.cpp:344-346`), so the 1920×1080 desired size only matters outside a stretched slot;
it is the same value, set through the same attribute the old call reached.

**No test pins this size:** grep for `SetBrushSize|1920|DesiredSizeOverride` across `GNHudWidget*`
returns only this one line, and no assertion in `GNHudWidgetTests.cpp` references the vignette's
brush or size. Behaviour is identical by the engine's own delegation, so no suite count can move.

**Still owed by the merged lane:** re-run the lint gate — this lane cannot build or lint. The
`GNNarrativeTests.cpp` findings are not this lane's and were left alone.

### Attempt 3 — the lint gate passed, then one compile error (C4458), fixed

Merged build attempt 3 passed the lint gate (0 findings / 71 TUs, all four earlier fixes held) and
then stopped on **exactly one** compile error, in this lane's file:

> `E:\GNight\Source\GrandpaNight\GNHudWidget.cpp(991,26): error C4458: declaration of 'Visibility' hides class member`
> (`_staging/w17_build.log:117`, the only error line in the log; the compiler's own note at `:120-121` names the hidden
> member: `Widget.h(440,19): note: see declaration of 'UWidget::Visibility'` → `ESlateVisibility Visibility;`)

`UpdateListenVignette` declared a local `const ESlateVisibility Visibility`, which hides
`UWidget::Visibility` (`UMG/Public/Components/Widget.h:440`). The **local** was renamed to
**`GroupVisibility`** — declaration at `GNHudWidget.cpp:991`, all four uses at `:995-998`. Rename
only: no line added or removed, so the `.cpp` numstat is still **`696/2`**, the file totals are
still 1690+/27−, and the §4 recipe anchors R1-R9 were re-grepped after the edit and all nine still
land on their quoted lines (:913, :922, :936, :970, :1080, :1081, :91, :1162, :826).

**Sibling sweep for the same class of defect:** all three owned files were searched for local
declarations or parameters named after a `UWidget`/`UUserWidget` member — `Visibility`,
`RenderOpacity`, `ToolTipText`, `Cursor`, `Clipping`, `RenderTransform`, `Navigation`, `Slot`,
`bIsEnabled`, plus `ToolTipWidget`, `WidgetTree`, `RenderTransformPivot`, `bIsVolatile`,
`bStopAction`, `Priority`, `InputComponent`. The only hit was this one; every other occurrence is
a member access (`WidgetTree->…`) or a property read (`LetterboxTop->Slot` at `:1051`/`:1058`), not
a declaration. No sibling remains in these files as far as grep can see; the compiler is the final
authority and reported only this one across the 128 actions of attempt 3.

### Attempt 4 suite — one red, and it was the PRODUCT (trap 8 applied)

The nullrhi suite ran **351 found / 340 Success / 11 Fail**; exactly one red was this lane's:

> `_staging/testrun_w17_nullrhi.log.copy:4485` `Test Completed. Result={Fail}
> Name={GaugeHidesOnlyAtFullWithTheLightOff}`; `:4487` `Error: Expected 'one fraction below full
> shows it even with the light off' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNHudWidgetTests.cpp(771)]`
> (both lines re-read this session)

**The test was right and the product was wrong.** The test's header states the spec's only hidden
state — "100 % and light off" (`UI_SPEC.md:162`) — and the failing pair is
`ShouldShowBatteryGauge(false, 0.999f)`. The product returned `Normalized < 0.999f`, so it hid the
whole band **[0.999, 1.0)** under a switched-off beam, contradicting **its own comment two lines
above**: "anything short of full shows the gauge" (`GNHudWidget.cpp:906-908`). A battery at
99.9 % is not "100 %", and `GetFlashlightBatteryNormalized()` is exactly 1.0f at full (equal
numerator and denominator in float division), so no epsilon is needed or wanted.

**Fix — product side**, `GNHudWidget.cpp:913`, one line out / one line in:

> `return Normalized < 0.999f;` → **`return Normalized < 1.0f;`**

Line number and numstat unchanged (`696/2`; totals still 1690+/27−), so all §4 recipe anchors
stand. Recipe **R1 now quotes the post-fix line** (`return Normalized < 1.0f;` → `return false;`)
and still turns exactly this test red with the same message. The other two battery tests were
already green in the same run (`FiveCellsFillByCeilingAndShareTheSpecPalette`,
`FlickerStripStrobesOnlyLowAndCriticalAtTheGivenRates`, `:4479` Success).

**Float-jitter question, checked at the source (the boundary must be unambiguous):** the comment
above `:913` (`GNHudWidget.cpp:906-908`) contains **no jitter rationale** — it says "anything
short of full shows the gauge". The data path makes "full" exact, not jittery:
`GetFlashlightBatteryNormalized()` is `FMath::Clamp(FlashlightBatterySeconds /
FlashlightBatteryCapacity, 0.0f, 1.0f)` (`GNCharacter.cpp:2625`; zero capacity returns the
literal `1.0f` at `:2620-2623`), and **every writer clamps at capacity** — BeginPlay init
`:507`, `IntegrateBatteryCharge`'s input and output clamps `:2489`/`:2525`, pickup clamp `:2651`.
IEEE-754 division of two equal finite non-zero floats is **exactly 1.0f**, so "full" cannot arrive
as 0.9999999; it is 1.0 by construction. `< 1.0f` therefore hides exactly at full, 0.999f is
unambiguously one fraction below full, and the boundary pair is contiguous: `1.0f` hides,
`0.999f` shows. The old 0.999 epsilon had no float duty — it silently redefined "full" as
"≥ 99.9 %", which is the spec deviation the suite caught.

**Why the test was not touched:** trap 8 — read the comment above the assertion before changing
the code to satisfy it. Here the assertion matches the spec and the product's own comment, and the
code contradicted both; rewriting the test to accept the 0.999 hide would have written the
deviation into the contract.
