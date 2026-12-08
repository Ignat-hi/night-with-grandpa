# W17-UI2 — the controls rebind screen and the subtitle size setting

2026-12-08. Lane: **UI-settings-source**. Mandate: owner ruling #7 / G-3 — build the
controls rebind screen and a persisted subtitle-scale setting, source-only.
Deliverable paths: `Source/GrandpaNight/{GNMenuWidget,GNMenuSystem,GNMenuPlayerController,
GNSubtitleWidget,GNGameUserSettings}.{h,cpp}` and `Source/GrandpaNight/Tests/{GNMenuWidgetTests,
GNMenuWidgetRenderTests}.cpp`. This receipt.

## 0. State of the work (read this first)

| Gate | Result | Why |
|---|---|---|
| Editor / Shipping build | **NOT RUN** | The brief reserves the build slot for a later merged lane |
| Automation suite | **NOT RUN** | There is no build to run it against |
| Render gate (PNG) | **NOT RUN** | No editor, no PIE — the two screens are source-complete and **unrendered** |
| Compile check | **NONE** | No build. Every C++ claim below is a source reading, not a compiler verdict |
| Config written by tests | **NONE** | Every test path skips `SaveSettings()`; see §4.5 |

So: **the two features and four new tests exist in source and have never been compiled.**
Everything in §5 marked with a line number was re-read in this session; everything I could not
prove is collected in §6 as `UNVERIFIED` rather than smoothed over.

## 1. Deliverable 1 — the controls rebind screen

### 1.1 The screen and its only door

| Piece | Where |
|---|---|
| `EGNMenuPage::Controls` (ordinal 4) | `GNMenuWidget.h:112` |
| `EGNMenuScreen::Controls` (**ordinal 5** — `Closed` is 0) | `GNMenuSystem.h:176`, ordinal stated in the header's own comment at `:166` |
| screen → page mapping | `GNMenuSystem.cpp:277` (`PageForScreen`) |
| screen name for logs | `GNMenuSystem.cpp:528` |
| `OpenControls()` (state) | `GNMenuSystem.cpp:919-941`; declaration `GNMenuSystem.h:687` |
| `BackFromControls()` | `GNMenuSystem.cpp:1118-1130` |
| `EGNMenuAction::OpenControls` / `ResetRebinds` | `GNMenuSystem.h:227` / `:232` |
| dispatch arms | `GNMenuSystem.cpp:1246-1252`; Back-from-Controls arm `:1255-1258` |
| **entry row on the SETTINGS page** | `GNMenuWidget.cpp:3071` — `AddRow(EGNMenuAction::OpenControls, Secondary)`, inside the menu guard, ahead of Back |

The entry row is called out because this project has shipped "zero callers" twice (AGENTS.md §6
item 3, the calibration screen). A rebind page with no row that opens it is the same defect one
screen over, so the row exists and the settings-page row-count tests count it:

- `GNMenuWidget.cpp:3071` is the only product call that can put `EGNMenuScreen::Controls` on
  screen, and `OpenControls` refuses from anywhere but Settings (`GNMenuSystem.cpp:925-929`).
- `GNMenuWidgetTests.cpp:869` — `NonModelRows = 3` (`NitsCalibration, OpenControls, then Back`);
  `GNMenuWidgetRenderTests.cpp:1318-1319` — the same arithmetic, `3 + discrete + scalar`.

### 1.2 The page

Built by `RebuildRows`'s Controls arm, `GNMenuWidget.cpp:3076-3098`:

1. every verb in `UGNMenuSystem::GetVerbBindings()`, in legend reading order — including the
   four the player cannot change, because the page's job is also to TEACH them;
2. `ResetRebinds` (inside the menu guard — with no subsystem there is no verb table);
3. `Back`, **last**, as on every page.

A verb row is an `Action == None` row whose value column comes from the verb table:
`UGNMenuRowWidget::ConfigureRebindRow` (`GNMenuWidget.cpp:1587-1605`) routes through the one
`Configure` and calls `SetIsFocusable(true)`; `RowWantsValueColumn`
(`GNMenuWidget.cpp:1652-1683`) decides the key column from `bIsRebindRow`, which is what keeps
Reset/Back from rendering the DisplayMode value — the same defect the Settings page shipped.

The value column has three states (`GNMenuWidget.cpp:2293-2349`):
armed → `press a key...` / `нажмите клавишу...`; customised → the player's key by
`FKey::GetDisplayName()`; otherwise → the authored caps from the legend (`"F"`, `"Ctrl"`, …).
A fixed verb keeps its authored caps and is greyed (`bRowSelectable = Binding->bRebindable`,
`:2317`, read by `IsRowEnabled()` at `:2574-2577`).

### 1.3 The key path

`UGNMenuRowWidget::NativeOnKeyDown` (`GNMenuWidget.cpp:2167-2201`) while this row is armed on
this page:

- `Escape` → `CancelRebind()` + redraw + `Handled` — cancels HERE rather than letting the rule
  refuse it, because a refusal leaves the capture armed and the player pressing Escape in a loop;
- every other key → `CaptureRebindKey(key)` + redraw + `Handled`, **including keys the rule will
  refuse**. Returning Unhandled for one of those would let it reach the SButton, and SButton eats
  Space and Enter — Space is Jump's authored key, so the one key a capture most needs to bind is
  the one the button would swallow.

Focus is the other half: a click lands keyboard focus on the row's `SButton`, so
`HandleClicked`'s rebind branch (`GNMenuWidget.cpp:2452-2475`) calls `SetUserFocus(PC)` after a
successful `BeginRebind`, which moves focus to the `UUserWidget` whose `SObjectWidget` forwards
`OnKeyDown` to `NativeOnKeyDown`. `SetIsFocusable(true)` is set in `ConfigureRebindRow` so
`SObjectWidget::SupportsKeyboardFocus` reports true — it reads
`UUserWidget::NativeSupportsKeyboardFocus()`, i.e. `bIsFocusable`.

A fixed row refuses the click: `BeginRebind` returns false (`GNMenuSystem.cpp:3636-3640`), the
row plays the refusal animation and **does not arm** (`GNMenuWidget.cpp:2459-2467`).

### 1.4 The rules

`UGNMenuSystem::EvaluateRebind` (`GNMenuSystem.cpp:3664-3739`), in order:

| Case | Result |
|---|---|
| verb unknown, not rebindable, or not exactly one key | `RefusedNotRebindable` |
| key is not a keyboard key (mouse button, axis, invalid) | `RefusedNotAKey` |
| `Escape` | `RefusedReserved` — the way out of a paused world stays the way out |
| the key this verb already has | `RefusedSameKey` |
| the key of another REBINDABLE verb | `Swapped` — the two trade, no verb is left keyless |
| a key of a FIXED or multi-key verb (W, arrows, Mouse2D, R, Esc) | `RefusedInUse` |
| otherwise | `Applied` |

Keyboard-ness is measured, not guessed: `EKeys::GetKeyDetails(Key)` → `FKeyDetails::
GetMenuCategory() == EKeys::NAME_KeyboardCategory` (`GNMenuSystem.cpp:3564-…`,
`InputCoreTypes.h:773` for `GetKeyDetails`, `:92`/`:197` for `GetMenuCategory`,
`:762` for `NAME_KeyboardCategory`). There is no `FKey::IsKeyboardKey()` in 5.9.

The editable set is **7 of 11** (`IsVerbRebindable`, `GNMenuSystem.cpp:3526-3544`):
Flashlight F, Listen Ctrl, Crouch C, Sprint Shift, Peek Q, Hide E, Jump Space.
Excluded, each for a named reason:

- **Move** (8 keys) and **Look** (`Mouse2D`) — one captured key cannot express them (arity test);
- **Interact (R)** — `AGNCharacter::GetInteractKey()` is a static literal the note prompt also
  reads, so rebinding the action would make the prompt lie;
- **Menu (Esc)** — reserved.

Persistence is `UGNGameUserSettings::InputRebinds` (`TArray<FGNInputRebind>`, `Config`,
`GNGameUserSettings.h:517-531`). `CaptureRebindKeyInternal` (`GNMenuSystem.cpp:3842-3899`) writes
the **whole post-rule table** — every rebindable verb's key when customised, a removal when it is
the authored key (`SetInputRebind` with an invalid key removes; `GNGameUserSettings.cpp:3940-3968`)
— because a swap moves two verbs at once. `ResetRebindsInternal` (`:3906-3932`) clears the array,
saves, logs `entries_removed`, and re-applies.

## 2. The rebind mechanism, and the engine evidence for the choice

### 2.1 Why the engine's user-settings rebinding is NOT used

`UEnhancedInputUserSettings` can only manage **player-mappable** mappings, and a mapping is
player-mappable only when it carries a `UPlayerMappableKeySettings`. Measured in the installed
5.9 source this session:

- `FEnhancedActionKeyMapping::IsPlayerMappable()` is exactly
  `GetPlayerMappableKeySettings() != nullptr` (`EnhancedActionKeyMapping.cpp:80-83`);
- the field is **protected** on the mapping (`EnhancedActionKeyMapping.h:134` opens `protected:`;
  `:146` declares `PlayerMappableKeySettings`), so C++ code outside the InputCore/EnhancedInput
  hierarchy cannot set it;
- registration therefore **skips** every mapping the project builds:
  `RegisterKeyMappingsToProfile` loops the IMC's mappings and `continue`s on
  `!KeyMapping.IsPlayerMappable()` (`EnhancedInputUserSettings.cpp:1689-1695`; the internal
  registrar is `:1631-1674`).

This project creates its actions and mapping context in C++ (`GNCharacter.cpp:236-247` and `:343`
for the eleven `MakeAction` calls; the IMC is built beside them), so every mapping is born
non-mappable. The engine registry would see nothing to rebind.

### 2.2 The route used: mutate the mapping context in place, then rebuild

- `UInputMappingContext::GetMapping(int32)` returns a **mutable** `FEnhancedActionKeyMapping&`
  (`InputMappingContext.h:219-220`; `GetMappings()` at `:219` is the const view; `MapKey` at
  `:228`);
- `UGNMenuSystem::ApplyRebindsToMappingContext` (`GNMenuSystem.cpp:3741-3787`) walks the context
  and writes **`Mapping.Key` only** — Triggers and Modifiers are untouched, which is the reason
  the edit is in place rather than Unmap/Remap: Move's swizzle/negate modifiers must survive a
  rebind, and a rebuild-from-scratch would silently drop them;
- after a change: `UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext(Context,
  /*bForceImmediately=*/true)` (`EnhancedInputLibrary.h:37`, definition
  `EnhancedInputLibrary.cpp:55`) — it walks every registered subsystem that holds THIS context
  and requests a rebuild immediately, so the new key is live on the same frame.

### 2.3 ⛔ The engine's own comment names a function that does not exist

`InputMappingContext.h:217` says: *"Use UEnhancedInputLibrary::RequestRebuildControlMappingsForContext
to invoke changes made to an FEnhancedActionKeyMapping"*.

`RequestRebuildControlMappingsForContext` **does not exist anywhere in the 5.9 EnhancedInput
plugin source**. A grep over `Engine/Plugins/EnhancedInput/Source` for that identifier returns
**exactly one hit, the comment itself** (this session). The real sibling is
`RequestRebuildControlMappingsUsingContext`. Following the comment would not compile — the trap is
documented at the call site (`GNMenuSystem.cpp:3824-3831`).

### 2.4 Where the stored remaps are applied

`ApplyInputRebinds()` (`GNMenuSystem.cpp:3790-3835`) resolves the local PlayerController, casts
its **live pawn** to `AGNCharacter`, and edits that pawn's `DefaultMappingContext` — never the
CDO. The mapping context is built by the native constructor per instance, and engine subobject
instancing only rewrites subobjects for blueprint-generated classes
(`UObjectGlobals.cpp:4308-4316`, "Only blueprint generated CDOs can have their subobjects
instanced", call at `:4327-4330`), so the object that is actually registered with the input
subsystem is the live pawn's.

Call sites (all measured this session):

| When | Line |
|---|---|
| world initialisation lambda (`OnPostWorldInitialization`) | `GNMenuSystem.cpp:742-760`, apply at `:754` |
| `OpenMainMenu` — front end, before the first gameplay frame | `:847-857`, apply at `:856` |
| `OpenSettings` — closes the "pawn spawned after world init" gap | `:895-917`, apply at `:916` |
| `OpenControls` | `:919-941`, apply at `:938` |
| after an applied capture | `:3891` |
| after a reset | `:3930` |

A capture is armed on exactly one verb (`BeginRebind`, `:3620-3650`) and is disarmed by
`SetScreen` when the new screen is not Controls (`:1285-1289`) — the single writer of
`ActiveScreen` is the single place that can guarantee an armed capture never outlives its page.

## 3. Deliverable 2 — the subtitle size setting

- `EGN_SubtitleScale { Small 0.85, Normal 1.0, Large 1.2, ExtraLarge 1.45 }`
  (`GNGameUserSettings.h:483-495`); multipliers in `GNGameUserSettings.cpp:3899-3907`.
  **Normal is ordinal 1, not 0** — a config predating the key resolves to it because it is the
  property's default (`:3915-3927` clamps out-of-range ordinals back to Normal and logs).
- Persisted as `UPROPERTY(Config) EGN_SubtitleScale SubtitleScale` (`GNGameUserSettings.h:1684`
  region; accessors `:1880-1893`).
- **A DISCRETE row, ordinal 17**, not a scalar: `EGNSettingKind::SubtitleScale`
  (`GNMenuSystem.h:355-368`), because `GNAudioVolumeTests.cpp:200` pins
  `GetScalarSettingRows().Num()` at exactly 5 and that file belongs to another lane. It is
  listed at `GNMenuSystem.cpp:2152`, described at `:2711-2733` (four options, always selectable —
  it is the one row that cannot be greyed), and committed at `:2958-2984`.
- `CommitRow`'s arm returns **early** by design (`:2960-2983`): every other row writes a cvar and
  shares the `ApplyAndSaveSettings → DidLastApplyTakeEffect` tail; this row writes none, so a
  cvar tail would give it a false failure channel. `SetSubtitleScale` + `SaveSettings()` is the
  whole effect, and `UGNSubtitleWidget` polls the setting on its next tick.
- The draw: `UGNSubtitleWidget::ApplySubtitleScale` (`GNSubtitleWidget.cpp:106-141`) reads
  `GetSubtitleScaleMultiplier()`, early-outs when the multiplier is unchanged, then pushes
  `AppliedFontSize = SubtitleFontSize * Scale` (28 px at Normal) and
  `AppliedBandHeight = 90 px * Scale` to the TextBlock and its canvas slot. The band scales with
  the text on purpose: a 1.45x two-line line inside a fixed 90 px box would clip its second row.
  It runs at the end of `BuildWidgetTree` (`:103`, so the FIRST painted frame is already the
  chosen size) and at the top of `NativeTick` (`:162-169`), so a settings change lands on the
  next frame in a HUD the menu does not rebuild.
- Read-back for tests and Blueprint: `GetAppliedFontSize()` / `GetAppliedBandHeight()`
  (`GNSubtitleWidget.h:137-152`), public `ApplySubtitleScale()` (`:168-169`) — the only way to
  assert "the setting is DRAWN" without a renderer.

## 4. Tests

### 4.1 New tests (append-only, before the file's single `#endif`)

All four use the existing `FStandaloneMenuFixture` / `GNMenuWidgetTestsPrivate` helpers. All
snapshot the real settings object in memory and restore it; **none saves the ini**.

| Test | What it pins |
|---|---|
| `NightWithGrandpa.Menu.Widget.RebindRuleMatrix` | the real verb table (`GetVerbBindings`): 11 rows, exactly 7 editable and exactly one key each; one case per outcome — Applied, RefusedSameKey, RefusedNotAKey (MouseLeft), RefusedReserved (Esc), RefusedInUse (Peek→W, Move owns W), Swapped (Crouch→G trades with Flashlight), RefusedNotRebindable (Move, and an unknown verb) |
| `NightWithGrandpa.Menu.Widget.RebindAppliesInPlaceAndKeepsModifiers` | `ApplyRebindsToMappingContext` on a fresh context: F→G counts 1, the mapping's **Negate modifier survives and is the same object**, a second call changes nothing, a default-valued binding writes nothing |
| `NightWithGrandpa.Menu.Widget.SubtitleScalePersistsAndDraws` | the 4-step table is ascending with Normal == 1.0; setter stores and clamps; `DescribeSetting` offers 4 options with the stored step selected; every option names itself in EN and RU and is not its ordinal; the real `UGNSubtitleWidget`, initialised through `Initialize()`, draws 33.6/108 px at Large and 23.8 px at Small after a live `ApplySubtitleScale()` |
| `NightWithGrandpa.Menu.Widget.ControlsPageBuildsAndCaptures` | 13 rows (11 verbs + Reset + Back); each row's verb == the legend row at that index and every verb row has a key column; Reset second-to-last, Back last and valueless; Move greyed / Flashlight enabled showing "F"; click arms the capture on that verb and the value column says "press a key..."; capture G applies, persists in memory, redraws "G"; reset restores "F"; a fixed verb's click does not arm; Back disarms a live capture (asserted while the screen is still Controls, because `BeginRebind` also refuses off-screen) |

### 4.2 SABOTAGE RECIPES (one-line revert → expected red)

Not executed — no build this lane. Each line is the revert, then the assertion that must fail.

1. **RebindRuleMatrix**
   - `GNMenuSystem.cpp:3533-3536` (the `GNIA_Interact` early-return in `IsVerbRebindable`):
     delete it → `GNIA_Interact rebindability matches the design` red and
     `seven verbs are editable...` red (8).
   - `GNMenuSystem.cpp:3715` (`Other.Keys[0] = OldKey;` in the swap loop): delete →
     `and the other verb took its old key in exchange` red.
   - `GNMenuSystem.cpp` `IsKeyboardRebindKey` → `return Key.IsValid();` → `a mouse button is
     refused` red.
2. **RebindAppliesInPlaceAndKeepsModifiers**
   - `GNMenuSystem.cpp:3776` (`Mapping.Key = Wanted;`) → `Mapping.Modifiers.Reset();` →
     `the mapping kept its modifier` red.
3. **SubtitleScalePersistsAndDraws**
   - `GNSubtitleWidget.cpp:125` (`AppliedFontSize = static_cast<float>(SubtitleFontSize) * Scale;`)
     → `= static_cast<float>(SubtitleFontSize);` → `the 1.2x step scales the 28 px line to 33.6` red.
   - or `GNGameUserSettings.cpp:3905` (`Large → 1.2f`) → `1.0f` → `Large is larger than Normal
     and Extra Large larger still` red.
4. **ControlsPageBuildsAndCaptures**
   - `GNMenuWidget.cpp:3092` (the `AddRow(ResetRebinds)` in the Controls arm): delete →
     `one row per verb, then Reset and Back` red (12 vs 13) and `the second-to-last row is Reset`
     red.
   - `GNMenuSystem.cpp:1285-1289` (SetScreen's capture-cancel block): delete →
     `and the capture did not survive the page change` red.
   - `GNMenuWidget.cpp:2317` (`bRowSelectable = Binding->bRebindable;`) → `= true;` →
     `Move is displayed but not editable` red.

### 4.3 Existing tests updated (owned files only)

- `GNMenuWidgetTests.cpp`: `AllSettings[]` gained `SubtitleScale`; `NonModelRows` 2 → 3 (`:869`);
  `SettingsPageCarriesTheControlsLegend`'s `ExpectedRows = 3 + discrete + scalar` (`:870-872`,
  and the same arithmetic at `:5004-5006`); both `EnumRows[]` census tables gained the
  `EGN_SubtitleScale` row (`:3689-3690`, `:4044`); the expected number of translated options for
  the SubtitleScale row is 4 (`:3883-3886`).
- `GNMenuWidgetRenderTests.cpp`: the settings-page row arithmetic `2 + …` → `3 + …`
  (`:1318-1319`).

**Recipe for the entry row:** delete `GNMenuWidget.cpp:3071` → the settings-page census
(`SettingsPageCarriesTheControlsLegend`) reads one row short and goes red; that is the assertion
that makes "the rebind screen has no door" impossible to ship.

### 4.4 What the tests deliberately do NOT touch

`GNAudioVolumeTests.cpp` (another lane) and `GNReflexRowTests.cpp` were not edited; the latter's
"every enum member is listed exactly once" walk stays true because `SubtitleScale` was added to
both the enum and `GetDiscreteSettingRows` (`GNMenuSystem.cpp:2152`).

### 4.5 Why nothing writes the operator's ini

`CaptureRebindKeyInternal` / `ResetRebindsInternal` take `bPersist`; the public
`CaptureRebindKeyForAutomation` / `ResetRebindsForAutomation` seams are
`#if WITH_DEV_AUTOMATION_TESTS` and pass `false` (`GNMenuSystem.h:1099-1123`), so the single
`Settings->SaveSettings()` statement (`GNMenuSystem.cpp:3880-3883`, `:3917-3920`) is the only
line tests skip. The tests restore `InputRebinds` and `SubtitleScale` in memory on every exit
path. The **save leg itself is UNVERIFIED by this lane.**

## 5. Pointers re-measured this session

Engine (installed UE 5.9, `E:\fortnite\UE_5.9`):

| Claim | Where |
|---|---|
| mutable `GetMapping` / const `GetMappings` / `MapKey` | `InputMappingContext.h:219`, `:220`, `:228` |
| phantom `…ForContext` in the comment | `InputMappingContext.h:217` (sole hit plugin-wide) |
| real rebuild call | `EnhancedInputLibrary.h:37`, `.cpp:55` |
| `IsPlayerMappable` == settings != null | `EnhancedActionKeyMapping.cpp:80-83` |
| `PlayerMappableKeySettings` is protected | `EnhancedActionKeyMapping.h:134`, `:146` |
| registration skips non-mappable | `EnhancedInputUserSettings.cpp:1689-1695` |
| subobject instancing is blueprint-only | `UObjectGlobals.cpp:4308-4316`, call `:4327-4330` |
| `TestEqual` needs no `ToString` on a type (generic fallback) | `AutomationTest.h:2290-2333` |

Project:

| Claim | Where |
|---|---|
| legend, 11 verbs, reading order | `GNCharacter.cpp:357-432` |
| actions named `GNIA_*` | `GNCharacter.cpp:236-247`, `:343` |
| `EGN_SubtitleScale` / `FGNInputRebind` | `GNGameUserSettings.h:483-495`, `:517-531` |
| multiplier table / clamp / rebind array ops | `GNGameUserSettings.cpp:3899-3907`, `:3915-3927`, `:3940-3989` |
| Controls screen state machine + apply points | `GNMenuSystem.cpp:847-941`, `:1276-1300`, `:3790-3835` |
| capture/reset internals | `GNMenuSystem.cpp:3842-3932` |
| verb table / rule / apply | `GNMenuSystem.cpp:3526-3544`, `:3583-3618`, `:3664-3739`, `:3741-3787` |
| Controls page build | `GNMenuWidget.cpp:3076-3098` |
| row key states / focus / capture key path | `GNMenuWidget.cpp:2293-2349`, `:2452-2475`, `:2167-2201` |
| subtitle draw | `GNSubtitleWidget.cpp:31-41`, `:103`, `:106-141`, `:162-169` |

## 6. UNVERIFIED — what the next (build/editor) wave must establish

1. **It compiles.** No build was run. The four new tests, the two feature sets and the widget
   edits are all source-only.
2. **The suite stays green apart from the by-design chase red.** Counts are not quoted from
   memory; the lane that builds gets the number.
3. **The SaveSettings leg.** Tests never call it. A packaged run that rebinds a key, relaunches,
   and finds the key still bound is the first real proof of persistence.
4. **The real key path.** `NativeOnKeyDown` is never reached by these tests — they drive
   `CaptureRebindKeyForAutomation` instead. A PIE click → real key press → applied rebind is
   needed to prove the focus transfer and the SButton-Space case.
5. **The render gate.** Neither screen has been looked at. The page can pass every assertion
   above and still be unreadable; §4.1 of AGENTS.md is the procedure, and it is owed here.
6. **The legibility of a 1.45x subtitle.** The band scales and two lines fit arithmetically;
   whether the largest step is pleasant on a 720p frame is a judgement a PNG must make.
7. `s.AllowHDR`-style blocked rows are untouched — nothing here claims otherwise.

## 7. Files changed

| File | Change |
|---|---|
| `Source/GrandpaNight/GNGameUserSettings.h/.cpp` | `EGN_SubtitleScale`, `FGNInputRebind`, both properties, accessors, table, rebind array ops |
| `Source/GrandpaNight/GNMenuSystem.h/.cpp` | `Controls` screen/action/page, `EGN_RebindResult`, `FGNVerbBinding`, verb table, rule, in-place apply + rebuild, capture/reset, persist, entry row, `SubtitleScale` row (list/describe/commit) |
| `Source/GrandpaNight/GNMenuWidget.h/.cpp` | `Controls` page, rebind rows, value states, click/key capture, `NativeOnKeyDown`, Settings entry row, Controls copy (title/hint/bands), page-height eyebrow exclusion |
| `Source/GrandpaNight/GNSubtitleWidget.h/.cpp` | scale application (build + tick), applied-size accessors, public `ApplySubtitleScale()` |
| `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` | 4 new tests; census/row-count updates |
| `Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp` | settings row arithmetic 2 → 3 |
| `_staging/roadmap/w17_ui2_receipt.md` | this file |

## 8. Handoff absorbed 2026-12-08 — the Interact verb and the 480 s night

Cross-lane handoff from w-narr (G-5) and the orchestrator, re-measured on disk this round
(`GNCharacter.cpp:425` legend row, `:244` action, `:349` `GetInteractKey`; 11 `MakeAction`
calls plus `MenuAction` = 11 actions).

| Site | Was | Now | One-line note |
|---|---|---|---|
| `Tests/GNMenuWidgetTests.cpp:4735` | 10 actions in the hand-listed `Actions` array | `CDO->InteractAction` added between Hide and Jump (11) | The cardinality at `:4843` (`ControlLegend().Num() == Actions.Num()`) now sees the eleventh verb; the per-action loop covers R. |
| `Tests/GNMenuWidgetTests.cpp:5032-5033` | `312 px` / "eleven lines" | `336 px` / "twelve lines" | `TextSectionHeight(12)` = `LegendSectionGap 32` + `12 x LegendLineHeight 24` + `2 x LegendBlockPad 8` (`GNMenuWidget.cpp:456-473`; `LegendLineHeight` 24 at `:425-440`; GroupGap = 8 at `:3139`). Re-derived from the product function, not from the handoff message. |
| `Tests/GNMenuWidgetTests.cpp:4704-4712`, `:4991`, `:4996-5000` | "ten lines", "THESE TEN actions ... an ELEVENTH action", "no empty eleventh line", "Ten verbs since the DEFEND lane added Hide" | "eleven lines", "THESE ELEVEN ... a TWELFTH", "no empty twelfth line", "Eleven verbs: ... Hide ... and ... Interact" | Comment/message numerals only; every count in these tests is read from `ControlLegend()` at runtime and was already 11-safe. |
| `GNMenuSystem.h:69` | "a six-minute night" | "an eight-minute night (480 s: 6 game hours x RealSecondsPerGameHour 80 s, GrandpaNightGameMode.h:516)" | Re-derived: `RealSecondsPerGameHour = 80.0f` (`GrandpaNightGameMode.h:516`) x 6 game hours = 480 s; `GNVerbDriver.cpp:1693` prices its night as `6.0f * RealSecondsPerGameHour`. Grep for `six-minute|360|60 s` across `GNMenuSystem.{h,cpp}` leaves no other night-duration claim (`GNMenuSystem.cpp:3268-3269` cites the clock formula, not a duration). |

Also swept and deliberately left as history, because they record past measurements rather than
current-roster claims: `Tests/GNMenuWidgetTests.cpp:5023-5026` ("1436 px for 24 rows" was the
ten-line value, rows alone 1148), `Tests/GNMenuWidgetRenderTests.cpp:1400` ("~288 px" section at
that time) and `:1418` ("reported 1148 px"), and the render test's height assertions
(`<= 1900` canvas, `> 720` frame) which still hold for the larger block.

Untouched per the routing: `GNFearToolsTests.cpp` (w-narr), `GNCharacter.h` (w-narr),
`GameplayParkTests.cpp` / `GNDawnGateTests.cpp` (w-gameplay).

## 9. Build-blocker fix 2026-12-08 — duplicate UFUNCTION name (UHT)

The merged build stopped at compile-database generation with:

```
E:\GNight\Source\GrandpaNight\GNGameUserSettings.h(1892): Error: 'GetSubtitleScaleMultiplier' conflicts with 'Function /Script/GrandpaNight.GNGameUserSettings:GetSubtitleScaleMultiplier'
```

Cause: two reflected functions of the same name inside one UCLASS — the static
`GetSubtitleScaleMultiplier(EGN_SubtitleScale)` (UFUNCTION at `:1888`, declaration `:1889`) and the
parameterless convenience (UFUNCTION at `:1892`, declaration `:1893`). UHT registers reflected
functions by name and treats an overload-by-parameter-list as a conflict; the error names the
second declaration.

Change, minimal and semantics-preserving: removed the `UFUNCTION(BlueprintPure, Category =
"Interface")` line above the parameterless convenience. It is now a plain inline member
(declaration `:1896`), calling the still-reflected static overload. The comment above it
(`:1891-1895`) now states the UHT rule so the macro is not re-added. The static overload stays
reflected; every caller of the parameterless form is C++ (`GNSubtitleWidget.cpp:113`,
`GNGameUserSettings.cpp:3927`, and the tests), and no Blueprint asset in this project references
it.

Sweep for other same-name UFUNCTION pairs across the lane's headers (script: collect the function
name after every `UFUNCTION(` line, count duplicates): `GNGameUserSettings.h` 99 UFUNCTIONs —
none; `GNMenuSystem.h` 59 — none; `GNSubtitleWidget.h` 6 — none; `GNMenuPlayerController.h` 1 —
none; `GNMenuWidget.h` has `GetBuiltWidgetCount` and `EnsureTree` twice each, but in two different
UCLASSes (`UGNMenuRowWidget` `:439`/`:457`; `UGNMenuWidget` `:698`/`:703`), which UHT allows. No
same-line `UFUNCTION(...) declaration` form exists in any of the five headers.

UNVERIFIED: the fix is not compiled (no build in this lane, per brief). It rests on the UHT error
text and the name-uniqueness rule, not on a local build.

## 10. Second build-blocker 2026-12-08 — `EKeys::MouseLeft` does not exist

The pre-build sweep found one invalid key name in the lane. Engine check:
`InputCoreTypes.h:356` declares `static INPUTCORE_API const FKey LeftMouseButton;` and the header
has no `MouseLeft` declaration at all.

| Site | Was | Now |
|---|---|---|
| `Tests/GNMenuWidgetTests.cpp:5346` | `EKeys::MouseLeft` | `EKeys::LeftMouseButton` |
| `GNMenuSystem.h:1151-1153` (prose) | "would capture MouseLeft" | "would capture the left mouse button" |

Product code needed no change: `IsKeyboardRebindKey` classifies through
`EKeys::GetKeyDetails` + `EKeys::NAME_KeyboardCategory` (`InputCoreTypes.h:773`, `:762`), both
valid. The test still exercises the intended path — a real mouse button is refused as
`RefusedNotAKey`. Grep `MouseLeft` across `Source/` after the edit: 0 hits.

## 11. Suite-red fix 2026-12-08 — the "unmodified verb writes nothing" assertion

The merged `-nullrhi` suite (351 found / 340 Success / 11 Fail) had one red in this lane:

```
Error: Expected 'an unmodified verb writes nothing' to be 0, but it was 1.
[E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(5453)]
```

(`_staging/testrun_w17_nullrhi.log.copy:7760`; the block shows `F -> G` at `:7756` and `G -> F` at
`:7757`, i.e. the third application really wrote.)

Trace, product side first (trap 8): `ApplyRebindsToMappingContext` is contracted to "write every
rebindable verb's primary key into a mapping context. Returns the number of mappings whose key
changed" (`GNMenuSystem.h:1143-1149`), and it does exactly that — it skips only non-rebindable and
multi-key verbs, never one whose `Keys` equal `DefaultKeys`. That write is load-bearing:
`ResetRebindsInternal` deletes every stored override and re-applies the whole table so the LIVE
context returns to its authored keys (`GNMenuSystem.cpp:3915-3930`, comment `:3928-3929`), and
with empty overrides `GetVerbBindings` hands back `Keys = Row.MappedKeys` (`:3602`). A product-side
skip for default-valued bindings would leave the context on the player's old key while the menu
showed the authored one — a real regression, not a cleanup.

So the assertion was the wrong side: it fabricated a context drifted to G with an unmodified
binding (F) and demanded no write — which is exactly the reset path. Corrected at
`Tests/GNMenuWidgetTests.cpp:5448-5471`:
- `a reset writes the authored key back` — expects 1, then `GetMapping(0).Key == EKeys::F`;
- `the reset write kept the modifier object too` — the same `Negate` instance after that write;
- `an unmodified verb on a fresh context writes nothing` — the world-init no-op on a NEW context
  built from the authored key, expects 0, and the fresh key is asserted untouched after the call.
  This is equality, not a filter (`Mapping.Key != Wanted`, `GNMenuSystem.cpp:3770`), and it is
  what makes re-applying the whole table on every world init safe.

Addendum (build lane, same day): the red was test SEQUENCING — the same test had already pushed the
live context F->G in its own first leg, so "reset the binding to F" wrote into a context the test
itself had dirtied, and that write is correct product behaviour. The world-init no-op therefore
needs a fresh context, not a reset on a dirtied one. The fresh case was traced
(`Mapping.Key == Wanted` => no write) and the product is correct for a genuinely untouched verb, so
no product change was made.

UNVERIFIED: not re-run in this lane (no build). The merged attempt-5 rebuild must confirm the test
goes green.
