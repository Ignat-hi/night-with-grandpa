# MENU CONTRACT SPEC — the settings page cannot be left, and cannot show a value

**Written:** 2026-09-30 · **Lane:** menu-contract tests (write-only on `_staging/` + `Research/`)
**Engine:** UE 5.8.3, CL 58210709, `++UE5+Release-5.8` — `C:\Users\Ignat\UE5.8\UE_5.8\Engine` (source tree
**is** present; every engine citation below was read this session, not inherited)
**Constraints honoured:** read-only w.r.t. `Source\`; no editor, no `UnrealEditor-Cmd`, no build, no C++
written by this lane.

> **This is a prescription. Nothing in it has been compiled or executed.** The measurements quoted are
> from a **read PNG** and from **logs on disk**, both cited by filename and line. The two code fixes and
> the tests all live under `Source\`, which another lane owns — see §6.0 for the scheduling consequence,
> which is the single most important operational item in this document.

---

## 0. Verified facts, re-derived this session

Every line below was read by a command run in this session. Nothing is inherited from a brief.

| # | Fact | Evidence |
|---|---|---|
| 1 | The Back action's player-facing label is `"Back"` | `Source\GrandpaNight\GNMenuSystem.h:144` `Back UMETA(DisplayName = "Back")` |
| 2 | `EGNMenuAction::None` is documented as the *unbound* sentinel | `GNMenuSystem.h:137-138` `/** Never dispatched; makes an unbound row a no-op instead of a wrong jump. */` |
| 3 | A row's label is chosen by **page**, and a Settings-page row prints its *kind*'s name | `GNMenuWidget.cpp:385-405`, Settings branch at `:389-399` → `GNMenuTextForSetting(SettingKind)` at `:391` |
| 4 | The value column is created only under a build-time page gate | `GNMenuWidget.cpp:339` `if (Page == EGNMenuPage::Settings)` → `ValueText` at `:341-345` |
| 5 | `Configure()` sets `bTreeBuilt = false` and nothing rebuilds | `GNMenuWidget.cpp:242-251`, `bTreeBuilt = false;` at `:249` |
| 6 | **`BuildTree()` cannot run a second time once a root exists** | `GNMenuWidget.cpp:290-293` `if (WidgetTree == nullptr \|\| WidgetTree->RootWidget != nullptr) { return; }` |
| 7 | `MakeRow()` builds the row's tree **before** anyone calls `Configure()` | `GNMenuWidget.cpp:758` `MakeRow()` → `:765` `Row->Configure(...)` |
| 8 | The comment claiming the opposite is the inverse of the code | `GNMenuWidget.cpp:763-764` `// Configure BEFORE it is added, so BuildTree creates the widgets this row's shape needs` |
| 9 | **In the game, the first `BuildTree()` happens inside `CreateWidget`, not at `:747`** | `Engine\...\UserWidget.cpp:2816` `NewWidget->Initialize();` inside `CreateInstanceInternal`; `UGNMenuRowWidget::Initialize()` calls `BuildTree()` at `GNMenuWidget.cpp:259` |
| 10 | The Back row is handed a **live, selectable** setting kind | `GNMenuWidget.cpp:765` passes `EGNSettingKind::DisplayMode`; `DisplayMode` is member 0 of the enum (`GNMenuSystem.h:197`) and is in the model's row list (`GNMenuSystem.cpp:1137`) |
| 11 | Click dispatch is decided by **page**, so a Settings-page row never reaches `TriggerAction` | `GNMenuWidget.cpp:482-489` `if (Page != EGNMenuPage::Settings) { Menu->TriggerAction(Action); return; }` |
| 12 | Both settings-row builders pass `EGNMenuAction::None` | `GNMenuWidget.cpp:792` (`AddDiscreteRow`), `:816` (`AddScalarRow`) |
| 13 | The correct escape path exists and is unreachable from a Settings row | `GNMenuSystem.cpp:528-537` (`case EGNMenuAction::Back:` → `BackFromSettings()` at `:531`); body at `GNMenuSystem.cpp:469-496` |
| 14 | With no model, the settings page is **exactly one row** | `GNMenuWidget.cpp:697` `if (Menu != nullptr)` skips enumeration; `:710` `AddRow(EGNMenuAction::Back);` runs unconditionally |
| 15 | The settings page's widget tally is title + page box + per-row | `GNMenuWidget.cpp:842-855` |
| 16 | The measured render is **1 row, 4 widgets** — arithmetically impossible with a value column | `_staging\testrun_settings_render.log:3088` `settings page: 1 rows, 4 widgets` |
| 17 | The render test that produced it reported **Success** | `testrun_settings_render.log:181` `Test Completed. Result={Success} Name={SettingsRenders}` |
| 18 | That log is a **single-test** run, not a suite | `testrun_settings_render.log` — exactly **1** `Test Completed` line in 3 096 lines |
| 19 | The PNG shows one row reading `Display Mode`, with an empty right half | `Saved\shots\gn_settings.png`, 1280×720, read this session; row fill sampled `#A1A1AB` at (400,136) and (1100,136) |
| 20 | Render tests **cannot** run headlessly | `_staging\testrun_nullrhi_final.log:2783` and `:3696` `SKIPPED: this process cannot render (FApp::CanEverRender() is false…)` |
| 21 | Non-render menu tests **do** run headlessly | `testrun_nullrhi_final.log:3699-3701` `RowCarriesItsOwnAction` → `Result={Success}` under `-nullrhi` |
| 22 | `UUserWidget::WidgetTree` is **public** | `UserWidget.h:1524`, governing `public:` at `UserWidget.h:1521` |
| 23 | `UWidgetTree` can find a named child and remove one | `WidgetTree.h:34` `FindWidget(const FName&)`, `:41-43` templated `FindWidget<WidgetT>`, `:47` `RemoveWidget(UWidget*)` |
| 24 | The row's label/value children have stable names | `GNMenuWidget.cpp:318-319` `GNMenuRowLabel`, `:341-342` `GNMenuRowValue` |

### 0.1 Three numbers in the brief that do not survive re-measurement

Stated plainly, because a spec that inherits a wrong number is how this project keeps getting hurt.

| Brief said | Measured | Note |
|---|---|---|
| "63-test suite" | **68** completed / 68 success / 0 fail | `_staging\testrun_pc.log` (3 772 lines, 68 `Test Completed`, 68 `Result={Success}`, 0 fail). A second run is 67 (`testrun_playloop.log`). The "63" traces to a **comment** at `GNMenuWidgetRenderTests.cpp:22` and `:64`, not to a measurement. |
| `BackFromSettings()` at `GNMenuSystem.cpp:528-537` | body at **`GNMenuSystem.cpp:469-496`** | `528-537` is the `case EGNMenuAction::Back:` block in `TriggerAction` that *calls* it (`:531`). Same behaviour, wrong pointer. |
| "all 18 settings rows" | **17 setting rows** + 1 Back = 18 rows total | 14 discrete (`GNMenuSystem.cpp:1131-1152`) + 3 scalar (`:1154-1162`). No enum member is a settings row's own count. |

---

## 1. FIX 1 — the ordering defect (Defect B): the value column is never built

### 1.1 The chain, end to end

```
MakeRow()                             GNMenuWidget.cpp:758
  └─ CreateWidget<UGNMenuRowWidget>(GetOwningPlayer())          :738
       └─ UUserWidget::CreateInstanceInternal()   UserWidget.cpp:2816  → NewWidget->Initialize()
            └─ UGNMenuRowWidget::Initialize()      GNMenuWidget.cpp:258-260
                 └─ BuildTree()                                     :259
                      └─ Page is still EGNMenuPage::MainMenu   (default, header :162)
                      └─ the gate at :339 is FALSE  → ValueText never constructed
                      └─ WidgetTree->RootWidget = RowButton           :361
  └─ Row->EnsureTree()              :747   → BuildTree() → bTreeBuilt == true → returns at :282
AddRow(EGNMenuAction::Back)
  └─ Row->Configure(Page=Settings, Action=Back, DisplayMode, …)    :765
       └─ bTreeBuilt = false                                          :249
       └─ ApplyState() → LabelTextForRow() → Page == Settings → GNMenuTextForSetting(DisplayMode)
                                                                 :249-250, :385-399
  └─ nothing rebuilds.  ValueText stays null.  The row reads "Display Mode".
```

### 1.2 ⛔ The two facts that make the obvious fix insufficient

**The brief's fix — "drop `EnsureTree` from `MakeRow`, call it after `Configure`" — is necessary and
NOT sufficient.** Two independent reasons, both verified above:

1. **In the game, `CreateWidget` already built the tree.** `UserWidget.cpp:2816` calls `Initialize()`,
   which calls `BuildTree()` (`GNMenuWidget.cpp:259`), *inside* the `CreateWidget` call at `:738` — i.e.
   before `Configure` at `:765`, no matter where `EnsureTree` at `:747` is moved. Removing that line
   changes the **test** path only, because in the test `CreateWidget` returns null (the widget is a bare
   `NewObject` with no `PlayerContext`, so `GetOwningPlayer()` is null — `UserWidget.cpp:1487-1490`) and
   `MakeRow` falls through to `NewObject` at `:741`, where `WidgetTree` is genuinely null and a later
   build does work.

2. **A second build cannot add a value to an existing tree.** `BuildTree` returns at
   `GNMenuWidget.cpp:290-293` whenever `WidgetTree->RootWidget != nullptr`. After the first build that is
   true, so calling `EnsureTree()` after `Configure` is a **no-op** — verified, not assumed. The
   existing `bTreeBuilt = false` at `:249` clears the *first* guard (`:282`) and then hits the *second*
   one (`:290`).

**Consequence to be explicit about:** a lane that applies only the ordering move will get a **green
contract test and a still-broken game** — because the contract test constructs rows through the
`NewObject` path and the game does not. That is the exact false-green species this project has been
burned by six times (see `GNMenuWidget.cpp:564-578`, its own list). It is why §3 T1 is written to fail on
the *game's* construction order, not merely on today's symptom.

### 1.3 REQUIRED FIX B1 — make the tree rebuildable, and build it after `Configure`

**Required invariant:** a row's shape must not depend on whether its page was known at the moment of its
*first* build. Enforce it in `Configure`, which is the only place that knows the page changed.

**Site 1 of 3 — `GNMenuWidget.cpp:242-251`. Replace the whole function.**

BEFORE:
```cpp
void UGNMenuRowWidget::Configure(EGNMenuPage InPage, EGNMenuAction InAction,
								 EGNSettingKind InSettingKind, EGNScalarKind InScalarKind)
{
	Page = InPage;
	Action = InAction;
	SettingKind = InSettingKind;
	ScalarKind = InScalarKind;
	bTreeBuilt = false;
	ApplyState();
}
```

AFTER:
```cpp
void UGNMenuRowWidget::Configure(EGNMenuPage InPage, EGNMenuAction InAction,
								 EGNSettingKind InSettingKind, EGNScalarKind InScalarKind)
{
	const bool bPageChanged = (Page != InPage);
	Page = InPage;
	Action = InAction;
	SettingKind = InSettingKind;
	ScalarKind = InScalarKind;

	// The value column exists only when the page is Settings (:339), and that gate
	// is read at BUILD time. A tree already built under a different page therefore
	// has to be TORN DOWN, not merely re-flagged: setting bTreeBuilt = false alone
	// lets BuildTree fall through to :290 and return, because RootWidget is still
	// set - so the row keeps the shape it was born with and the value column is
	// never added. This branch is the normal one in game, not a rare one, because
	// CreateWidget already called Initialize() (UserWidget.cpp:2816) and therefore
	// BuildTree() before this function was ever reached.
	if (bPageChanged && WidgetTree != nullptr && WidgetTree->RootWidget != nullptr)
	{
		WidgetTree->RemoveWidget(WidgetTree->RootWidget);
		WidgetTree->RootWidget = nullptr;
		Button = nullptr;
		LabelText = nullptr;
		ValueText = nullptr;
	}
	bTreeBuilt = false;

	ApplyState();
	if (bPageChanged)
	{
		// Build now that the page is known, then redraw: on a fresh tree BuildTree's
		// own ApplyState() (:364) runs before this Configure's label is meaningful.
		EnsureTree();
		ApplyState();
	}
}
```

**Site 2 of 3 — `GNMenuWidget.cpp:743-748`. Delete the early `EnsureTree` from `MakeRow`.**

BEFORE:
```cpp
	if (Row != nullptr)
	{
		// EnsureTree, not Initialize: Initialize is protected on UUserWidget,
		// and this is the same self-heal CreateWidget would have done anyway.
		Row->EnsureTree();
	}
	return Row;
```

AFTER:
```cpp
	// NO EnsureTree here, and the comment that used to sit above it was the exact
	// inverse of the code. Building in MakeRow is what froze every row into the
	// MainMenu shape: CreateWidget has ALREADY called Initialize() (UserWidget.cpp:2816),
	// which already called BuildTree() with the row's default Page, and the explicit
	// EnsureTree below was a second no-op. Configure() now owns the shape, because it
	// is the first place that knows the page.
	return Row;
```

**Site 3 of 3 — `GNMenuWidget.cpp:763-774`, `:789-800`, `:816-824`. Correct the inverted comment and
guarantee the build in all three builders.**

`AddRow` BEFORE (`:763-765`):
```cpp
	// Configure BEFORE it is added, so BuildTree creates the widgets this row's
	// shape needs rather than the default set.
	Row->Configure(Page, Action, EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
```
`AddRow` AFTER:
```cpp
	// Configure BEFORE the row is added, and Configure is also what (re)builds the
	// tree - see UGNMenuRowWidget::Configure. The old comment claimed this ordering
	// protected the shape; it did not, because the tree had already been built by
	// CreateWidget, one call earlier, with the default page.
	Row->Configure(Page, Action, EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
	if (Row->GetBuiltWidgetCount() == 0)
	{
		// Cheap belt on a silent no-op: a row that built nothing is an invisible
		// line. EnsureTree is idempotent, so this costs nothing when the tree is up.
		Row->EnsureTree();
	}
```
Apply the same `if (Row->GetBuiltWidgetCount() == 0) { Row->EnsureTree(); }` belt to
`AddDiscreteRow` (after its `Configure` at `:792`) and `AddScalarRow` (after its `Configure` at
`:816`). The belt is a safety net, **not** the fix — B1's teardown is the fix.

**ALTERNATIVE FIX B2 (larger; not required, listed so the lane can choose deliberately).**
Construct the value `UTextBlock` unconditionally in `BuildTree` and simply never set its text on
non-Settings pages. This removes the ordering dependency entirely, so the class stops caring *when* it
is built. Cost: a stray empty text block in every menu row, and the `Page == Settings` distinction
moves from construction to `RefreshFromMenu` (`:415-419`) where it arguably belongs. **B1 is preferred**
because it keeps the tree honest about its own shape and keeps `GetBuiltWidgetCount()` meaningful as a
tripwire.

### 1.4 Acceptance for Fix 1

- `testrun_nullrhi_final.log`-style headless run: the settings page's single row reports
  `3` built widgets (Button + Label + Value), and the page's `GetBuiltWidgetCount()` is **5**.
- A fresh PNG with RHI up shows a right-hand value string on the settings row.
- The main menu and pause menu are **unchanged**: their rows stay at 2 widgets each
  (`GNMenuWidgetTests.cpp:145-147` asserts `>= 2`, and the equal-to-3-rows assertions at `:126-137`
  must still pass). B1 must not give menu rows a value column.

---

## 2. FIX 2 — the action guard (Defect A): the only escape row is a settings row

### 2.1 The chain

```
RebuildRows(), Settings branch, no model
  └─ AddRow(EGNMenuAction::Back)                       GNMenuWidget.cpp:710
       └─ Configure(Settings, Back, DisplayMode, …)                     :765
            → label becomes "Display Mode"        (LabelTextForRow, :391)
            → Action IS Back, and is never read
click the row → HandleClicked()                                        :474
  └─ Menu != nullptr in game, bRowSelectable == true                   :477
  └─ Page == Settings  →  the TriggerAction branch is SKIPPED          :482
  └─ Kinds.Contains(DisplayMode) == TRUE      (GNMenuSystem.cpp:1137)  :494
  └─ Menu->SelectSetting(DisplayMode, Next)                             :500
  └─ return;  the player is still on the settings page, forever
```

The escape path exists the whole time at `GNMenuSystem.cpp:528-537` and is never reached. Today's click
is not a no-op — it is a **visible wrong action**: it silently changes the player's display mode while
appearing to be the only way out.

### 2.2 The guard — dispatch on the ACTION, fall through to settings only on `None`

**Site: `GNMenuWidget.cpp:482-489`.**

BEFORE:
```cpp
	if (Page != EGNMenuPage::Settings)
	{
		// One dispatcher for every action row, which is what EGNMenuAction was
		// declared for (GNMenuSystem.h:132-133: "One enum rather than a function
		// per button, so a UMG list can bind every row to the same dispatcher").
		Menu->TriggerAction(Action);
		return;
	}
```

AFTER:
```cpp
	// THE ACTION DECIDES, NOT THE PAGE. The Settings page is the only page that
	// carries BOTH kinds of row: setting rows (Action == None, :792/:816) and the
	// one Back row (Action == Back, :710). Asking the page first cannot tell them
	// apart, and it made the only way out of the settings screen write a setting.
	//
	// Asking the ACTION first is total: every row this class builds is either an
	// action row or a setting row, never both, because EGNMenuAction::None is
	// documented as exactly that sentinel - "Never dispatched; makes an unbound row
	// a no-op instead of a wrong jump" (GNMenuSystem.h:137-138). So Action != None
	// is a complete partition, and None is the correct key for "this row is a
	// setting", not an accident.
	//
	// One dispatcher for every action row, which is what EGNMenuAction was declared
	// for (GNMenuSystem.h:132-133: "One enum rather than a function per button, so
	// a UMG list can bind every row to the same dispatcher").
	if (Action != EGNMenuAction::None)
	{
		Menu->TriggerAction(Action);
		return;
	}
```

The rest of the function (`:491-517`) is unchanged and is now reached **only** by setting rows, which is
what it was written for.

### 2.3 Why action-before-page is the correct precedence — three reasons, in order of strength

1. **It is total; the old test was not.** Every row on every page is constructed by exactly one of
   three builders. `AddRow` sets a real action (`:765`); `AddDiscreteRow` (`:792`) and `AddScalarRow`
   (`:816`) both set `EGNMenuAction::None`. So `Action != None` and "is a setting row" are exact
   complements — no row can fall through wrongly, in either direction. The page-first test is *not*
   total: `Page == Settings` is true for the Back row too, and that row is not a setting. A dispatcher
   keyed on context cannot separate a row from its own page when the page legitimately contains rows
   of two different kinds.
2. **The action is the row's identity; the page is its surroundings.** `EGNMenuAction` exists precisely
   so a data-driven list can bind every row to one handler (`GNMenuSystem.h:132-133`). A Back row is a
   control the player presses, not a value they set. "What does this row mean" must beat "where does it
   sit" — otherwise a control silently reinterprets itself as a value whenever the containing screen
   happens to be the one that also holds values.
3. **The wrong behaviour is a wrong write, not a no-op.** At `:500` today's path calls
   `SelectSetting(DisplayMode, Next)` and reports success. The project's own worst family is the
   no-op that reports success; this is the same defect wearing a different hat, and the guard closes it
   at the branch rather than downstream.

### 2.4 Optional hardening — REMOVED unless you also change the header (not required)

`AddRow` hands its Back row a live, selectable `EGNSettingKind::DisplayMode` (`:765`), and that kind is
member 0 of the enum (`GNMenuSystem.h:197`) and a real entry in the model's row list
(`GNMenuSystem.cpp:1137`). So any future dispatch bug silently finds a *valid* setting to mutate. Making
that unrepresentable means adding `EGNSettingKind::None` and threading it through `DescribeSetting`,
`SelectSetting` and every `switch` on the enum — a real change with a real blast radius, and **out of
scope for this lane**. Fix 2 makes it unreachable; it does not make it impossible. Say so in a comment
at `:765` rather than expanding the enum on this fix.

---

## 3. THE REGRESSION TESTS

### 3.0 Placement, and the one thing the orchestrator must not get wrong

| Test | File | Why there |
|---|---|---|
| T1, T2, T3a, T3b, T3c, T4a, T4b | `Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp` | The non-render contract file. Its own header (`:13-15`) states every test there counts widgets because "a widget class with no authored WidgetTree still COMPILES, still LINKS, and still reports a healthy menu state machine" — these three defects are exactly that. |
| T4c (render) | `Source\GrandpaNight\Tests\GNMenuWidgetRenderTests.cpp` | Belongs with `SettingsRenders`, which is the test that went green on a broken page. |

> **⛔ SCHEDULING.** Every one of these tests lives under `Source\`, and so do both fixes. **They cannot
> be split across lanes without an ownership violation.** The whole of §1, §2 and §3 must be executed
> and built by a single lane. A separate "test lane" and "fix lane" on this defect will collide on
> `GNMenuWidget.cpp` and `GNMenuWidgetTests.cpp` — the exact failure `AGENTS.md` §2.1 rule 4 records
> from a previous wave.

**Shared helper — extend the existing one, do not add a second.** `GNMenuWidgetTests.cpp:62-67` already
has `MakeWidget(UObject* Outer)`. Reuse it. Two rules for every new test:

- **Do not use `CreateWidget`.** `MakeRow` calls it with a possibly-null owning player
  (`GNMenuWidget.cpp:738`; `GetOwningPlayer()` returns null without a `PlayerContext` —
  `UserWidget.cpp:1487-1490`). Tests build with `NewObject` + `EnsureTree`, which is the path
  `MakeWidget` already uses and the one the file header justifies at `:50-61`.
- **Do not write `const TArray<UGNMenuRowWidget*>& Rows = Widget->GetRows();`.** `GetRows()` returns
  `const TArray<TObjectPtr<UGNMenuRowWidget>>&` and the header documents at `GNMenuWidget.h:194-201` that
  the raw-pointer form "SILENTLY COPIES into a temporary and then binds a const reference to it. The
  caller gets a dangling reference and reads freed memory." **The two existing occurrences in this very
  file (`:169` and `:214`) commit that bug.** See §6.2 — it is out of this lane's ownership, but any new
  test must not copy it. Use `for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows()) { … }`
  or re-fetch `Widget->GetRows()` inline.

Both `WidgetTree` (public — `UserWidget.h:1521/:1524`) and `UWidgetTree::FindWidget<WidgetT>`
(`WidgetTree.h:41-43`) are reachable, so **no header change is needed for any test below.** Include
`Blueprint/WidgetTree.h` and `Components/TextBlock.h`.

---

### T1 — `NightWithGrandpa.Menu.Widget.SettingsRowHasAValueColumn`
**Catches:** Defect B. **File:** `GNMenuWidgetTests.cpp`.

This is the test that distinguishes a real fix from a test-only fix. It drives the row through the
**game's construction order** — tree built first, page assigned second — which is what
`UserWidget.cpp:2816` does.

```cpp
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuRowRebuildsWhenThePageArrivesLate,
	"NightWithGrandpa.Menu.Widget.SettingsRowHasAValueColumn",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuRowRebuildsWhenThePageArrivesLate::RunTest(const FString& Parameters)
{
	// The order CreateWidget imposes, reproduced exactly: UUserWidget::CreateWidgetInstance
	// calls Initialize() (UserWidget.cpp:2816), Initialize calls BuildTree()
	// (GNMenuWidget.cpp:259), and only afterwards does the caller Configure the row. A fix
	// that merely moves EnsureTree after Configure passes the page-level test and still
	// ships a menu with no value column, because this is the order the game uses.
	UGNMenuRowWidget* Row = NewObject<UGNMenuRowWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the row is constructed"), Row))
	{
		return false;
	}

	// 1. FIRST BUILD, under the default page (MainMenu). This is what CreateWidget does.
	TestTrue(TEXT("a row builds its tree before it is configured"),
		Row->EnsureTree());
	TestEqual(TEXT("an unconfigured row is button plus label and nothing else"),
		Row->GetBuiltWidgetCount(), 2);

	// 2. THE PAGE ARRIVES LATE. The value column only exists when the page is Settings
	//    (GNMenuWidget.cpp:339), and that gate is read at build time.
	Row->Configure(EGNMenuPage::Settings, EGNMenuAction::Back,
				  EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);

	// 3. THE ASSERTION. 3 = Button + Label + Value. On today's code this is 2, and a fix
	//    that only reorders MakeRow leaves it at 2.
	TestEqual(TEXT("a row reconfigured onto the settings page gains its value column"),
		Row->GetBuiltWidgetCount(), 3);

	// 4. Not just a count: the child itself, by the name BuildTree gives it (:341-342).
	TestNotNull(TEXT("the value text block exists"),
		Row->WidgetTree->FindWidget<UTextBlock>(TEXT("GNMenuRowValue")));

	// 5. The inverse, so B1 cannot be "fixed" by giving EVERY row a value column.
	Row->Configure(EGNMenuPage::MainMenu, EGNMenuAction::Play,
				  EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
	TestEqual(TEXT("a menu row has no value column - only settings rows do"),
		Row->GetBuiltWidgetCount(), 2);
	TestNull(TEXT("a menu row's value text block is absent"),
		Row->WidgetTree->FindWidget<UTextBlock>(TEXT("GNMenuRowValue")));

	return true;
}
```

**Values on today's code:** step 1 → `2` ✅ · step 3 → **`2`, FAILS** · step 4 → **null, FAILS** ·
step 5 → `2` ✅.

**Companion page-level assertion — add to the same test or as its own:**

```cpp
	UGNMenuWidget* Widget = MakeWidget(nullptr);
	Widget->ShowPage(EGNMenuPage::Settings);

	// 5 = Title (GNMenuWidget.cpp:845) + PageBox (:846) + one row's three widgets.
	// Measured today as 4 - testrun_settings_render.log:3088. That 4 IS defect B:
	// the arithmetic admits no other reading.
	TestTrue(FString::Printf(TEXT("one settings row builds five widgets (got %d)"),
		Widget->GetBuiltWidgetCount()),
		Widget->GetBuiltWidgetCount() >= 5);

	// And the converse on a page with no values at all: unchanged by this fix.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestTrue(FString::Printf(TEXT("three main-menu rows build eight widgets (got %d)"),
		Widget->GetBuiltWidgetCount()),
		Widget->GetBuiltWidgetCount() >= 8);   // Title + PageBox + 3 x (Button + Label)
```

---

### T2 — `NightWithGrandpa.Menu.Widget.SettingsLastRowIsBackAndSaysSo`
**Catches:** Defect A (the label half). **File:** `GNMenuWidgetTests.cpp`.

```cpp
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsLastRowIsBackAndSaysSo,
	"NightWithGrandpa.Menu.Widget.SettingsLastRowIsBackAndSaysSo",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsLastRowIsBackAndSaysSo::RunTest(const FString& Parameters)
{
	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}

	// No game instance, so the model cannot be enumerated and the page is exactly one
	// row (GNMenuWidget.cpp:697 skips, :710 adds Back). That is the case that shipped.
	Widget->ShowPage(EGNMenuPage::Settings);

	const TArray<TObjectPtr<UGNMenuRowWidget>>& Rows = Widget->GetRows();   // NOT the raw-pointer form
	if (!TestEqual(TEXT("the settings page built its rows"), Rows.Num(), 1))
	{
		return false;
	}
	UGNMenuRowWidget* const Row = Rows[0].Get();
	if (!TestNotNull(TEXT("the settings row is not null"), Row))
	{
		return false;
	}

	// The identity. This is what "a player can always get out of it" actually means;
	// "the page is not empty" does not, and is the assertion that shipped instead.
	TestEqual(TEXT("the only settings row is the Back action"),
		Row->GetAction(), EGNMenuAction::Back);

	// The LABEL, read off the built tree by the name BuildTree gives it (:318-319).
	// Comparing the rendered text is the whole point: the row can carry Action == Back
	// and still print "Display Mode", which is precisely what the PNG shows.
	UTextBlock* const Label =
		Cast<UTextBlock>(Row->WidgetTree->FindWidget(TEXT("GNMenuRowLabel")));
	if (!TestNotNull(TEXT("the label text block exists"), Label))
	{
		return false;
	}
	TestEqual(TEXT("the Back row renders the label 'Back'"),
		Label->GetText().ToString(), FString(TEXT("Back")));

	// Sourced from the enum rather than retyped, so a rename of the DisplayName is
	// caught here and not mistaken for a UI regression (see TextComesFromTheEnums).
	TestEqual(TEXT("that label is the enum's own DisplayName"),
		Label->GetText().ToString(), GNMenuTextForAction(EGNMenuAction::Back).ToString());

	return true;
}
```

**Values on today's code:** `Rows.Num()` → `1` ✅ · `GetAction()` → `Back` ✅ ·
label text → **`"Display Mode"`, FAILS** (the rendered PNG and `LabelTextForRow` at `:391` agree).

**Extend it to every page, not just Settings** — an action row on a non-Settings page already renders
correctly, and pinning it costs four lines:

```cpp
	Widget->ShowPage(EGNMenuPage::MainMenu);
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		UTextBlock* const L =
			Cast<UTextBlock>(RowPtr->WidgetTree->FindWidget(TEXT("GNMenuRowLabel")));
		TestEqual(FString::Printf(TEXT("main-menu row '%s' labels itself"),
			*RowPtr->GetActionToStringForTest()),   // or index the expected array
			L ? L->GetText().ToString() : FString(TEXT("<null>")),
			GNMenuTextForAction(RowPtr->GetAction()).ToString());
	}
```

---

### T3 — `NightWithGrandpa.Menu.Widget.SettingsBackRowNavigatesInsteadOfCycling`
**Catches:** Defect A (the routing half). **This one has an honest limit — read all of §3.1 before
writing it.**

`HandleClicked` is `protected` (`GNMenuWidget.h:144-145`) and begins by
`ResolveMenu()` → `GetWorld()->GetGameInstance()` (`GNMenuWidget.cpp:269-274`), which returns null for a
widget built by `NewObject` outside a world. So **the click cannot be driven headlessly as the test
suite is currently constructed.** Three levels, most to least faithful:

#### T3a — headless, no world, no subsystem. Tests the destination. ✅ RUNNABLE TODAY

The subsystem half of the contract is reachable if the game instance is created with `GEngine` as its
outer — the pattern at `GNAudioDirectorTests.cpp:617-642`, which retrieves
`GetSubsystem<UGNAudioDirector>()` from exactly that. (The null in
`GNMainMenuGateTests.cpp:88-95` is a **different** construction: `NewObject<UGameInstance>()` with *no*
outer. Do not copy that one.)

```cpp
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuBackFromSettingsLeavesTheScreen,
	"NightWithGrandpa.Menu.Widget.SettingsBackRowNavigatesInsteadOfCycling",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuBackFromSettingsLeavesTheScreen::RunTest(const FString& Parameters)
{
	UGameInstance* const GameInstance = NewObject<UGameInstance>(GEngine);
	if (!TestNotNull(TEXT("a game instance was constructed with GEngine as outer"), GameInstance))
	{
		return false;
	}
	UGNMenuSystem* const Menu = GameInstance->GetSubsystem<UGNMenuSystem>();
	if (!TestNotNull(TEXT("UGNMenuSystem is reachable headlessly"), Menu))
	{
		// Honest skip, in the render file's own words (GNMenuWidgetRenderTests.cpp:3696
		// in that log): reporting a pass without exercising anything is a lie.
		AddInfo(TEXT("SKIPPED: UGNMenuSystem is not reachable on a headless game instance. "
					 "The row-level dispatch needs T3b with a transient world."));
		return true;
	}

	Menu->OpenSettings();
	TestTrue(TEXT("the menu is on the settings screen"), Menu->IsMenuOpen());

	// The escape the row can never reach today (GNMenuSystem.cpp:528-537).
	Menu->TriggerAction(EGNMenuAction::Back);

	TestFalse(TEXT("Back from the settings screen left the settings screen"),
		Menu->GetScreen() == EGNMenuScreen::Settings);
	return true;
}
```

⚠ **This test passes on today's code.** It is not a regression test for Defect A — the subsystem half
is correct today. It is included because it is the *only* headlessly-runnable half, and because a
future break of `BackFromSettings` would otherwise be caught by nothing. Say so in the test's comment;
do not let it be counted as coverage for A.

#### T3b — needs a transient world. Tests the row's actual dispatch. ⚠ NOT RUNNABLE TODAY

To drive `HandleClicked` the row must resolve a real subsystem, which needs
`Row->GetWorld()->GetGameInstance()` — so the row's outer chain must reach a `UWorld` that has a game
instance. Construction: `NewObject<UGameInstance>(GEngine)` → `UWorld::CreateWorld(EWorldType::Game,
false)` → `World->SetGameInstance(GameInstance)` → `NewObject<UGNMenuWidget>(World)` (so
`GetOwningPlayer()`/`GetWorld()` resolve) → `ShowPage(Settings)` → invoke the row's `HandleClicked`
(protected — needs a test-only friend, a `WITH_DEV_AUTOMATION_TESTS` accessor, or a `Button->OnClicked`
broadcast).

**I did not execute this and I am not going to assert it compiles or passes.** It is specified so the
lane can attempt it in the same build; **if it does not come up green in one attempt, drop it and say
so** — do not iterate on it at the cost of T1/T2, which are the two that actually pin the defects.

The decisive assertion, once it runs:
```cpp
	// The setting value must be UNTOUCHED by a click on the only way out.
	const int32 DisplayModeBefore = /* read the settings value */;
	Row->HandleClickedForTest();
	TestEqual(TEXT("clicking the Back row did not change a setting"),
		/* read it again */, DisplayModeBefore);
	TestFalse(TEXT("and the player is no longer on the settings screen"),
		Menu->GetScreen() == EGNMenuScreen::Settings);
```

#### T3c — headless, no world. The tripwire for the *hazard*, not the symptom. ✅ RUNNABLE TODAY

Fully faithful to the brief's intent, and it needs no world because it tests the **data** that made the
bug destructive rather than the click that exposed it.

```cpp
	// WHY THIS EXISTS. AddRow hands the Back row a live, selectable kind -
	// EGNSettingKind::DisplayMode (GNMenuWidget.cpp:765) - and that kind is member 0 of
	// the enum (GNMenuSystem.h:197) and a real entry in the model's reading order
	// (GNMenuSystem.cpp:1137). So any dispatch that consults the kind on an ACTION row
	// silently finds a valid setting and writes it: today's click silently changes the
	// player's display mode. Fix 2 makes that unreachable; this test makes it VISIBLE, so
	// the next dispatch bug is caught here rather than in a player's video mode.
	//
	// NOTE: this passes once Fix 2 lands, and it does NOT fail today - the hazard is
	// latent. It is a brake, not a detector. §2.4 explains why making it structurally
	// impossible (an EGNSettingKind::None sentinel) was declined in this fix.
	UGNMenuWidget* Widget = MakeWidget(nullptr);
	Widget->ShowPage(EGNMenuPage::Settings);
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		if (RowPtr->GetAction() != EGNMenuAction::None)
		{
			// An action row must not be reachable by the settings dispatch at all.
			// After Fix 2 it is not; this asserts the model side of that agreement.
			AddInfo(FString::Printf(
				TEXT("action row '%s' carries kind '%s' - inert only because the "
					 "dispatch keys on the action, not the kind"),
				*UEnum::GetValueAsString(RowPtr->GetAction()),
				*UEnum::GetValueAsString(RowPtr->GetSettingKind())));
		}
		else
		{
			// A setting row must carry a kind the model actually knows, or
			// RefreshFromMenu greys it with QueryFailed (:439-447).
			UGNMenuSystem* const Probe = NewObject<UGNMenuSystem>();
			TestTrue(FString::Printf(TEXT("setting row '%s' is a kind the model knows"),
				*UEnum::GetValueAsString(RowPtr->GetSettingKind())),
				Probe->GetDiscreteSettingRows().Contains(RowPtr->GetSettingKind())
					|| Probe->GetScalarSettingRows().Contains(RowPtr->GetSettingKind()));
		}
	}
```

### 3.1 Honest answer to the brief's question: which defects are headlessly testable?

| Defect | Headless? | With what |
|---|---|---|
| **B** — no value column | ✅ **Yes, fully** | T1. `NewObject` + `Configure` + `EnsureTree` + `GetBuiltWidgetCount` + `FindWidget` — all pure object work, no world, no RHI. Runs under `-nullrhi` (proved by `testrun_nullrhi_final.log:3699-3701`). |
| **A (label)** — row reads "Display Mode" | ✅ **Yes, fully** | T2. Reads the built `UTextBlock` by name out of the public `WidgetTree`. No world, no RHI. |
| **A (routing)** — click writes a setting | ⚠ **Partly** | T3a (subsystem half) runs headlessly **but passes today** — it is not coverage. T3b (the row's real dispatch) needs a transient `UWorld` with a `SetGameInstance`, plus a way to invoke a `protected` handler. **I did not run it; I do not claim it works.** T3c is a brake on the hazard. |
| **C** — false green | ✅ **Yes, and this is the point** | T4a/T4b. Pure assertion-hygiene, no fixture at all. |

**The one-line honest summary:** two of the three defects are fully and cheaply headless; the third's
*observable* half is headless, its *causal* half is not, and the closest honest substitute (T3a) is a
test that is green today and must be labelled as such rather than counted as coverage.

---

## 4. WHAT THE 68-TEST SUITE AND THE PNG EACH CAUGHT — and why they are complementary

### 4.1 The measured split

| | caught | missed |
|---|---|---|
| **`testrun_pc.log` — 68 tests, 68 success, 0 fail** | nothing | **A, B, C** |
| **`testrun_settings_render.log` — 1 test, 1 success** (the run that produced the PNG) | nothing | **A, B, C** |
| **Reading the PNG** (`Saved\shots\gn_settings.png`) | **A and B** | C |

The suite's own two false greens, verbatim:

- `GNMenuWidgetRenderTests.cpp:299-303` — comment: *"Back is always offered, so the page is never empty
  and a player can always get out of it. A settings screen with no way back is the worst version of this
  bug."* Assertion: `TestTrue(TEXT("the settings page is never empty"), Rows >= 1);`
  **The comment claims an identity. The assertion counts rows.** A row that is not Back satisfies it.
- `GNMenuWidgetTests.cpp:214-221` — the same `Rows >= 1`, and a test **named
  `SettingsRowsCarryValues`** whose header promise at `:32-34` is *"a settings row has a value widget
  and a menu row does not"* — which **it never asserts.** A test named after the one thing it does not
  check is worse than no test, because it makes the gap look covered.

### 4.2 Why a contract test finds A and B without a GPU

Both defects are **decidable in memory, before a single pixel exists**:

- **A** is a *data* defect: a label derived from the wrong enum. Provable by comparing the built
  `UTextBlock`'s text against `GNMenuTextForAction(Back)` — a string comparison on an object that
  exists the moment `BuildTree` returns. T2.
- **B** is a *structural* defect: a null child in a `WidgetTree`. Provable by
  `FindWidget("GNMenuRowValue") == nullptr`, or by the arithmetic in `GetBuiltWidgetCount` that the
  project's own log already performed — `1 rows, 4 widgets` at
  `testrun_settings_render.log:3088` is defect B stated in a number, and the test read it, logged it,
  and passed anyway.

Neither needs rasterisation. That is the complementarity in one sentence: **the render gate can only
see what reached the screen; both of these defects had reached the screen and were visible only to
someone who looked, because no assertion was about the screen.**

### 4.3 Why they are complementary rather than redundant — the two disjoint classes

- **A render gate sees pixels.** It cannot see a wrong *dispatch* (A's real consequence: a soft-lock
  and a silent display-mode write — identical pixels, different code path), and it cannot see a soft-lock
  at all, because "clicked and nothing happened" leaves no trace in a still frame.
- **A contract test sees fields.** It cannot see contrast, clipping, or overlap. This project has that
  case on record: `gn_calib_screen.png` renders and is functional, and its only two defects — an
  illegible light-grey tick strip and text clipped at the left viewport edge — are invisible to every
  assertion in the suite and obvious in one `read`.
- **Neither can see the game.** The §1.2 finding is the proof: a contract test that constructs rows the
  test way goes green under a fix that leaves the game broken, because the game builds them through
  `CreateWidget` → `Initialize` → `BuildTree` (`UserWidget.cpp:2816`). T1 is written specifically to
  close that gap, and it is the reason this spec exists rather than a two-line patch note.

**The rule in one line:** *a passing assertion is a claim about a field; a render is the only claim
about the screen; and only a test that reproduces the production construction order is a claim about the
game.* All three are needed, and no two of them substitute for each other.

---

## 5. THE RENDER TEST ITSELF — one change, same file

### 5.1 T4c — assert the thing a screenshot was for
**File:** `GNMenuWidgetRenderTests.cpp`, inside `FGNMenuSettingsRenders` (`:270-323`).

The test today ends at `:319-320` with `TestTrue(TEXT("the settings page drew something on screen"),
White > 0)`. Measured: `White = 3107` out of 921 600 pixels, `opaque = 100.0%`
(`testrun_settings_render.log:3089`). A page whose only content is one wrong label clears that bar with
room to spare. Add, **after** the render succeeds:

```cpp
	// The screenshot exists so a human can look at it. These three make the looking
	// OPTIONAL for the three defects that are decidable in memory, and they make the
	// PNG a receipt rather than the only evidence.
	//   - the value column is on screen, not just in the tree
	//   - the only row is the way out
	//   - and the row is NOT the only thing drawn (a title is above it)
	// Measured today: 1 row, 4 widgets, 3107 light pixels - all of which pass the
	// existing three assertions.
	TestTrue(FString::Printf(TEXT("the settings page built a value column (rows %d, widgets %d)"),
		Rows, Built),
		Built >= 5);
```

Keep the `White > 0` assertion — it is the only one here that is genuinely about the *render*, and it is
correct for its purpose. Add the value-column and row-identity checks as **contract** assertions placed
in this test only because this is the test someone will run when they look at the PNG. The permanent
home for the identity check is T2; the permanent home for the value column is T1.

---

## 6. FOUND IN PASSING — read-only findings, NOT fixed by this lane

Each is real, each is outside my two files, each is routed.

### 6.1 A latent null-deref on the test path
`GNMenuWidget.cpp:738` calls `CreateWidget<UGNMenuRowWidget>(GetOwningPlayer())`, and
`GetOwningPlayer()` returns null without a `PlayerContext` (`UserWidget.cpp:1487-1490`). The
`APlayerController` overload then evaluates `OwnerPC.IsLocalPlayerController()`
(`UserWidget.cpp:2736`), which is `IsPlayerController() && IsLocalController()`
(`Controller.h:420-423`) — a call on a null receiver. Today's tests demonstrably survive it
(`testrun_settings_render.log:3088` shows a row was built), so something in the path tolerates it, but
**I did not trace where**, and I am not going to guess. **Action for the fixing lane:** confirm on the
first build, and consider guarding `:738` with an explicit `GetOwningPlayer() != nullptr` test. Low
severity, real, unverified mechanism.

### 6.2 The existing contract file binds a dangling reference — twice
`GNMenuWidgetTests.cpp:169` and `:214` both write
`const TArray<UGNMenuRowWidget*>& Rows = Widget->GetRows();`, which is precisely the conversion
`GNMenuWidget.h:194-201` warns about at length: the raw-pointer form copies into a temporary and binds a
const reference to it, so the caller reads freed memory — a symptom the header itself predicts as "a row
count that is occasionally one too small." **The file's own header is the documentation for the bug
living in the file.** T2's assertions read the rows those two lines produce, so this should be fixed in
the same edit. **Not mine to touch** — `Source\`.

### 6.3 The row's fill colour in the render does not match the code
Sampled from `Saved\shots\gn_settings.png` this session: row interior `#A1A1AB` at both (400,136) and
(1100,136). `GNMenuWidget.cpp:309` specifies `RowStyle.Normal.TintColor = FLinearColor(0.10, 0.11,
0.13)`, which is roughly `#595D64` through the renderer's gamma
(`sRGB(0.10) ≈ 0.349 → 89`). The backdrop, by contrast, **does** match: `:612` specifies
`(0.02, 0.02, 0.03)` at alpha `0.88`, and `0.02·0.88 + 1.0·0.12 = 0.1376 → sRGB 0.407 → 104 = 0x68`,
which is the sampled `#686872` exactly. So the backdrop tint is landing and the button style is not.

**Cause: UNVERIFIED, and not this lane's.** I am not going to invent one. Two candidates I could not
separate read-only: the test's `FWidgetRenderer` path (`GNMenuWidgetRenderTests.cpp:101-104`) not
honouring per-instance `UButton` styles, or a genuine styling defect that will ship. Note the code's own
comment at `:304-307` says the *first* screenshot of this screen showed light-grey slabs and that the
dark style was the fix — and the current PNG still shows a light slab. **Action for the render/art lane:**
open the editor on this page and look; if the game is also light grey, `SetStyle` is not reaching Slate
and that is a bigger defect than the three this lane was given.

---

## 7. Definition of done for this spec

1. §1's three sites are edited; `MakeRow` no longer builds, and `Configure` rebuilds on a page change.
2. §2's guard is in place, and the comment above it explains the precedence rather than restating the code.
3. T1, T2, T4a, T4b are added to `GNMenuWidgetTests.cpp`; T4c to `GNMenuWidgetRenderTests.cpp`. T3a and
   T3c are added if the subsystem is reachable; T3b is attempted **once** and either lands or is recorded
   as not-landed.
4. The existing weak assertions at `GNMenuWidgetRenderTests.cpp:302` and `GNMenuWidgetTests.cpp:215` are
   **replaced, not supplemented** — see T4.
5. One build. One headless run. `NightWithGrandpa.Menu.Widget.SettingsRowHasAValueColumn` FAILS on the
   pre-fix tree and PASSES on the post-fix tree; that pair is the receipt.
6. A fresh PNG with RHI up, committed, with the settings page showing 18 rows, each with a value, and a
   **"Back"** row at the bottom.
7. §6.1, §6.2, §6.3 are routed to their lanes.

---

### T4 — the assertion-hygiene fix (Defect C). Because C is not one bug, it is three.

#### T4a — replace the count with the identity
`GNMenuWidgetRenderTests.cpp:302` and `GNMenuWidgetTests.cpp:215` both assert a count under a comment that
claims an identity. **Replace, do not add.** Delete the `Rows >= 1` assertion from
`GNMenuWidgetRenderTests.cpp:302` and replace it with the T2 assertions (that file already renders the
page, so the row objects are in hand at `:294`). In `GNMenuWidgetTests.cpp`, T2 supersedes the body of
`FGNMenuWidgetSettingsRowsCarryValues`.

**The rule to write into the file header, because it is the transferable part:**
> A test may not assert `X >= 1` while its comment claims a specific identity. `>= 1` cannot tell Back
> from Display Mode, and this project's settings page shipped a soft-lock through a green suite on
> exactly that sentence.

#### T4b — delete the vacuous guard. **This is the worst of the three, and it is not in the brief.**

`GNMenuWidgetTests.cpp:218`:
```cpp
	if (Rows.Num() >= 1 && Rows[Rows.Num() - 1] != nullptr)
	{
		TestEqual(TEXT("the last settings row is Back"), …);
	}
```
If the settings page ever went **empty** — the catastrophic case, the "menu with no way out" this test
was written to prevent — then `Rows.Num() >= 1` is false, the one assertion that matters **does not
run**, and the test still passes green. **A test whose only real assertion can be skipped into
vacuity is a test that reports success about a menu that does not exist.** That is the project's
seventh instance of the family named at `GNMenuWidget.cpp:571-573`, and it is sitting in the test
written to defend against that family. Delete the guard; fail loudly on an empty page instead
(`TestEqual(TEXT("the settings page built its rows"), Rows.Num(), 1)` then an early `return false`).

#### T4c — see §5.1.
