// Night with Grandpa - the menu tree must not be a facade.
//
// WHAT THIS FILE IS FOR
// ===================
// Outcome 5 ("main menu + pause + settings") had LITERAL ZERO presentation for
// most of the project's life, and the reason it survived so long is that a
// widget class with no authored WidgetTree still COMPILES, still LINKS, and
// still reports a healthy menu state machine. UGNMenuSystem was already the
// finished data layer; nothing drew it. So the failure this file exists to catch
// is not a crash and not a failed assert - it is a menu that logs its transitions
// correctly, reports itself open, and puts nothing on the screen.
//
// Therefore every test here is written against the TREE, not against the state
// machine. Each one would still pass if the state machine were perfect and the
// widgets were missing, which is exactly the bug, so each one counts widgets.
//
//   EGNMenuWidget_LaysOutTheCanvas - the root, the backdrop, the title and the
//       page box exist. This is the "it renders nothing" tripwire.
//
//   EGNMenuWidget_MainAndPausePagesHaveTheirRows - the main menu is 3 rows and
//       the pause menu is 3 rows, matching the action set each screen is
//       specified to have (UI_SPEC.md 5: Play / Settings / Quit, and
//       Resume / Settings / Abandon Night).
//
//   EGNMenuWidget_EveryRowIsOpaque - a row that built 0 widgets is an invisible
//       line, so every row must carry at least a button and a label.
//
//   EGNMenuWidget_RowCarriesItsOwnAction - the data-driven-list premise itself:
//       two rows on one page carry different actions, which is only possible if
//       each row reads its OWN fields rather than a shared current-selection.
//
//   NightWithGrandpa.Menu.Widget.SettingsRowsCarryValues - the PAGE-level half
//       of the value column, and the reason this test exists at all: it was named
//       after "a settings row has a value widget and a menu row does not" and it
//       never asserted that. It asserted `Rows >= 1` under a comment claiming an
//       identity, which is a count wearing a promise's clothes. It is now
//       SettingsLastRowIsBackAndSaysSo plus SettingsPageEnumeratesEveryRow.
//
//   SettingsRowHasAValueColumn - Defect B. Reproduces the GAME's construction
//       order (tree built first, page assigned second) rather than the test's,
//       which is the only reason it distinguishes a real fix from a test-only
//       one. FAILED on the pre-fix tree; see Research/menu_aaa_2026-09-30.md.
//
//   SettingsLastRowIsBackAndSaysSo - Defect A, the label half. FAILED on the
//       pre-fix tree: the row read "Display Mode".
//
//   SettingsBackRowNavigatesInsteadOfCycling - Defect A, the routing half, and
//       the only test that drives the actual click handler.
//
//   SettingsPageEnumeratesEveryRow - the page-level value column, with a real
//       model behind it, so "18 rows each with a value" is asserted rather than
//       hoped for.
//
//   RowPaletteMeetsWCAAG - the shipped row label measured about 2.24:1 against
//       the slab it actually rendered on. Contrast is arithmetic, so it is
//       asserted here and cannot be re-broken by a taste change.
//
//   RowAppearanceFollowsItsState - the animation is driven by real state, so
//       hover/press/focus/disabled must each produce a different appearance, and
//       the curve must be frame-rate independent.
//
//   GNMenuText_ComesFromTheEnums - every label is non-empty and is read from an
//       enum's own DisplayName. This is what makes the labels safe to derive
//       rather than retype: an empty label means the lookup broke, and a retype
//       means there are two sources to drift.
//
// A RULE THIS FILE ENFORCES, LEARNED THE HARD WAY
// ================================================
// A test may not assert `X >= 1` while its comment claims a specific identity.
// `>= 1` cannot tell Back from Display Mode, and this project's settings page
// shipped a soft-lock through a fully green suite on exactly that sentence. Nor
// may a test guard its only real assertion behind the very condition that
// assertion exists to catch - `if (Rows.Num() >= 1) { assert(rows are Back) }` is
// a test that reports success about a menu that does not exist.

#include "Misc/AutomationTest.h"

#include "Blueprint/WidgetTree.h"
#include "Components/TextBlock.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNMenuButtonAnim.h"
#include "GNMenuSystem.h"
#include "GNMenuWidget.h"


#if WITH_DEV_AUTOMATION_TESTS

namespace GNMenuWidgetTestsPrivate
{
	/** A widget built outside a world, which is a real case and not a
	 *  shortcut: the commandlet and the tests both have no game instance, and
	 *  the widget must still produce a tree rather than returning early because
	 *  it could not find a subsystem.
	 *
	 *  EnsureTree() is called rather than Initialize(), which is protected on
	 *  UUserWidget and is what CreateWidget calls in production. Leaving the
	 *  whole lifecycle out is not a shortcut, it is a different construction
	 *  path, and it is what made the first version of these tests report "the
	 *  main menu has exactly its three specified rows ... but it was 0". The
	 *  widget self-heals a missing WidgetTree, and this exercises that the way
	 *  an editor utility or a commandlet would. */
	UGNMenuWidget* MakeWidget(UObject* Outer)
	{
		UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(
			Outer ? Outer : GetTransientPackage());
		return Widget;
	}

	/**
	 * A standalone game instance, which is the only way to reach a real
	 * UGNMenuSystem - and therefore a real settings row list - from a test.
	 *
	 * NewObject<UGameInstance>(GEngine) is not the same as
	 * NewObject<UGameInstance>(): the second has no outer, so GetGameInstance()
	 * finds nothing and GetSubsystem returns null. InitializeStandalone is what
	 * builds the world, the world context and the local player slot that the
	 * subsystem hangs off. The pattern is the one GNAudioDirectorTests.cpp:609-643
	 * already uses, and it is copied here rather than reinvented.
	 *
	 * The teardown is not optional: a subsystem that outlives its world is a
	 * crash in a commandlet, and the pause retry ticker this menu arms on every
	 * screen change would outlive the test that armed it.
	 */
	struct FStandaloneMenuFixture
	{
		UGameInstance* GameInstance = nullptr;
		UWorld* World = nullptr;

		bool Create(FAutomationTestBase& Test)
		{
			if (GEngine == nullptr)
			{
				Test.AddError(TEXT("GEngine is null: there is no engine context to host a "
								   "game instance. These tests need EditorContext, not a "
								   "bare commandlet."));
				return false;
			}
			GameInstance = NewObject<UGameInstance>(GEngine, UGameInstance::StaticClass(),
				NAME_None, RF_Transient);
			if (!Test.TestNotNull(TEXT("a standalone game instance"), GameInstance))
			{
				return false;
			}
			GameInstance->InitializeStandalone(TEXT("GNMenuTestWorld"));
			World = GameInstance->GetWorld();
			return Test.TestNotNull(TEXT("InitializeStandalone produced a world"), World);
		}

		UGNMenuSystem* GetMenu() const
		{
			return GameInstance ? GameInstance->GetSubsystem<UGNMenuSystem>() : nullptr;
		}

		void Destroy()
		{
			if (GameInstance != nullptr)
			{
				GameInstance->Shutdown();
				GameInstance = nullptr;
			}
			if (World != nullptr)
			{
				if (GEngine != nullptr)
				{
					GEngine->DestroyWorldContext(World);
				}
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};

	/** The label a row actually RENDERED, read out of the built tree by the name
	 *  BuildTree gives it. Comparing the text is the whole point: a row can carry
	 *  Action == Back and still print "Display Mode", which is what the shipped
	 *  PNG showed. */
	FString RenderedLabel(UGNMenuRowWidget* Row)
	{
		if (Row == nullptr || Row->WidgetTree == nullptr)
		{
			return FString(TEXT("<no tree>"));
		}
		const UTextBlock* Label = Cast<UTextBlock>(
			Row->WidgetTree->FindWidget(TEXT("GNMenuRowLabel")));
		return Label != nullptr ? Label->GetText().ToString() : FString(TEXT("<null>"));
	}

	/** The value a settings row actually RENDERED, or an empty string. Same
	 *  reasoning as RenderedLabel: the child being present and the child being
	 *  non-empty are different claims, and "it has no value" and "its value is
	 *  blank" must not read the same. */
	FString RenderedValue(UGNMenuRowWidget* Row)
	{
		if (Row == nullptr || Row->WidgetTree == nullptr)
		{
			return FString();
		}
		const UTextBlock* Value = Cast<UTextBlock>(
			Row->WidgetTree->FindWidget(TEXT("GNMenuRowValue")));
		return Value != nullptr ? Value->GetText().ToString() : FString();
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuWidgetLaysOutTheCanvas,
	"NightWithGrandpa.Menu.Widget.LaysOutTheCanvas",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuWidgetLaysOutTheCanvas::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	TestNotNull(TEXT("the menu widget is constructed"), Widget);
	if (Widget == nullptr)
	{
		return false;
	}

	Widget->ShowPage(EGNMenuPage::MainMenu);

	// 2 is the canvas root plus the title. The backdrop is a child of the canvas
	// and the page box is a child of the backdrop, so they are counted by the
	// widget's own tally rather than by walking the tree here.
	const int32 Built = Widget->GetBuiltWidgetCount();
	TestTrue(TEXT("the menu built widgets rather than an empty tree (got ") + Built + TCHAR(')'),
		Built >= 2);

	// The self-heal, pinned. A widget constructed WITHOUT Initialize() - which is
	// every NewObject path, and UUserWidget::Initialize is only called by
	// CreateWidget - must still produce a root. When this file was first written
	// the build tree bailed on a null WidgetTree and the whole menu rendered as
	// nothing while the state machine behind it reported itself healthy. That is
	// the exact failure this whole file exists to catch, so it gets its own
	// assertion rather than being left implicit in the row count.
	TestTrue(TEXT("a widget built without Initialize() still grows a tree"),
		Widget->EnsureTree());

	TestEqual(TEXT("the page is the one that was asked for"),
		Widget->GetPage(), EGNMenuPage::MainMenu);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuWidgetMainAndPausePagesHaveTheirRows,
	"NightWithGrandpa.Menu.Widget.MainAndPausePagesHaveTheirRows",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuWidgetMainAndPausePagesHaveTheirRows::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}

	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestEqual(TEXT("the main menu has exactly its three specified rows"),
		Widget->GetRows().Num(), 3);

	Widget->ShowPage(EGNMenuPage::PauseMenu);
	TestEqual(TEXT("the pause menu has exactly its three specified rows"),
		Widget->GetRows().Num(), 3);

	// Switching back must rebuild, not append. A page that accumulates rows is
	// the same "looks right, is wrong" failure as everything else here.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestEqual(TEXT("re-showing a page rebuilds it instead of appending to it"),
		Widget->GetRows().Num(), 3);

	// A row that built nothing is an invisible line: a menu of invisible lines
	// reports a perfectly healthy state machine and shows a blank screen.
	for (const UGNMenuRowWidget* Row : Widget->GetRows())
	{
		if (Row != nullptr)
		{
			TestTrue(TEXT("every row is at least a button and a label"),
				Row->GetBuiltWidgetCount() >= 2);
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuWidgetRowCarriesItsOwnAction,
	"NightWithGrandpa.Menu.Widget.RowCarriesItsOwnAction",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuWidgetRowCarriesItsOwnAction::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}

	Widget->ShowPage(EGNMenuPage::PauseMenu);
	// ⛔ NOT `const TArray<UGNMenuRowWidget*>& Rows = Widget->GetRows();`
	// GetRows returns `const TArray<TObjectPtr<UGNMenuRowWidget>>&`, and TArray has
	// a converting constructor from an array of a different element type, so the
	// raw-pointer form SILENTLY COPIES into a temporary and then binds a const
	// reference to it. The caller reads freed memory - which in practice reads as
	// a row count that is occasionally one too small. GNMenuWidget.h:194-201
	// documents this at length, and this file was committing the bug the header
	// warns about. Indexed access to the real array has no temporary.
	if (!TestEqual(TEXT("the pause menu built its three rows"),
		Widget->GetRows().Num(), 3))
	{
		return false;
	}
	UGNMenuRowWidget* Row0 = Widget->GetRows()[0].Get();
	UGNMenuRowWidget* Row1 = Widget->GetRows()[1].Get();
	UGNMenuRowWidget* Row2 = Widget->GetRows()[2].Get();
	if (!TestNotNull(TEXT("pause row 0"), Row0)
		|| !TestNotNull(TEXT("pause row 1"), Row1)
		|| !TestNotNull(TEXT("pause row 2"), Row2))
	{
		return false;
	}

	// The premise of the row class. UButton::OnClicked carries no parameter, so
	// a single handler can only work if each row knows which action it is. If a
	// future change made every row share one action, this fails - and that change
	// would be the bug, because every button would fire the same command.
	TestEqual(TEXT("the first pause row is Resume"), Row0->GetAction(), EGNMenuAction::Resume);
	TestEqual(TEXT("the second pause row is Open Settings"), Row1->GetAction(), EGNMenuAction::OpenSettings);
	TestEqual(TEXT("the third pause row is Abandon Night"), Row2->GetAction(), EGNMenuAction::AbandonNight);

	// All three must be DIFFERENT, which is the assertion that actually catches
	// a shared-selection regression; the three above would still pass if all
	// three rows somehow read one field that happened to match.
	TestTrue(TEXT("the three rows carry three different actions"),
		Row0->GetAction() != Row1->GetAction()
		&& Row1->GetAction() != Row2->GetAction());

	// And every one of them says what it is, read off the built tree rather than
	// off the enum. A row that dispatches correctly and renders the wrong word is
	// a bug an action-only test cannot see - and that is exactly how the settings
	// page's Back row shipped.
	for (int32 Index = 0; Index < Widget->GetRows().Num(); ++Index)
	{
		UGNMenuRowWidget* Row = Widget->GetRows()[Index].Get();
		if (Row == nullptr)
		{
			continue;
		}
		TestEqual(FString::Printf(TEXT("pause row %d labels itself"), Index),
			RenderedLabel(Row), GNMenuTextForAction(Row->GetAction()).ToString());
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsRowsCarryValues,
	"NightWithGrandpa.Menu.Widget.SettingsRowsCarryValues",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsRowsCarryValues::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// ⛔ THIS BODY USED TO BE A FALSE GREEN AND NO LONGER IS.
	//
	// It was named SettingsRowsCarryValues, its header claimed "a settings row has
	// a value widget and a menu row does not", and it asserted neither. What it
	// asserted was:
	//
	//     TestTrue(TEXT("the settings page is never empty - it always offers Back"),
	//              Rows.Num() >= 1);
	//     if (Rows.Num() >= 1 && Rows[Rows.Num() - 1] != nullptr)
	//     { TestEqual(TEXT("the last settings row is Back"), ...); }
	//
	// Three separate failures in four lines:
	//   * `>= 1` cannot tell Back from Display Mode, and Display Mode is what the
	//     Back row actually WAS on screen.
	//   * the `if` guard means the one assertion that matters does not run when
	//     the page is EMPTY - the catastrophic case this test was written to
	//     prevent. A test that skips its only real assertion into vacuity reports
	//     success about a menu that does not exist.
	//   * `const TArray<UGNMenuRowWidget*>& Rows = Widget->GetRows();` binds a
	//     const reference to a temporary - the exact conversion
	//     GNMenuWidget.h:194-201 documents as reading freed memory.
	//
	// The two things this test name actually promised now have their own tests
	// below: the value column is SettingsRowHasAValueColumn and
	// SettingsPageEnumeratesEveryRow, and the row identity is
	// SettingsLastRowIsBackAndSaysSo. What is left here is the claim this test
	// has always been able to make honestly, asserted so it fails loudly:
	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}

	// No game instance, so the model cannot be enumerated and the settings page
	// is exactly one row - the Back row. That is a legitimate state and it is
	// the case that shipped.
	Widget->ShowPage(EGNMenuPage::Settings);

	if (!TestEqual(TEXT("the settings page built its rows"),
		Widget->GetRows().Num(), 1))
	{
		// NO GUARD. An empty settings page is the bug, not a precondition, and
		// this used to be exactly where the test stopped looking.
		return false;
	}
	UGNMenuRowWidget* const Row = Widget->GetRows()[0].Get();
	if (!TestNotNull(TEXT("the settings row is not null"), Row))
	{
		return false;
	}

	// The page-level half of "values exist", done honestly: with no model there
	// are no setting rows, so the one row is an action row and it must NOT carry
	// a value column. A value printed beside the word Back is a claim that Back
	// changes a setting - the same confusion that made it dispatch to one.
	TestEqual(TEXT("an action row on the settings page has no value column"),
		Row->GetBuiltWidgetCount(), 6);
	TestEqual(TEXT("and its value text block is absent"),
		RenderedValue(Row), FString());
	TestEqual(TEXT("a settings page with no model has no setting rows, so the row IS the way out"),
		Row->GetAction(), EGNMenuAction::Back);

	return true;
}

// ---------------------------------------------------------------------------
// DEFECT B - the value column was never built, because BuildTree ran before
// Configure ever knew which page the row was on.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsRowHasAValueColumn,
	"NightWithGrandpa.Menu.Widget.SettingsRowHasAValueColumn",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsRowHasAValueColumn::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// THE TEST THAT DISTINGUISHES A REAL FIX FROM A TEST-ONLY FIX.
	//
	// It drives the row through the GAME's construction order, which is not the
	// test's: UUserWidget::CreateInstance calls Initialize() inside CreateWidget
	// (UserWidget.cpp:2816), Initialize calls BuildTree, and only then does the
	// caller Configure the row. A fix that merely reorders MakeRow passes a
	// page-level test and still ships a menu with no value column, because this is
	// the order the game uses and not the order a test happens to use.
	UGNMenuRowWidget* Row = NewObject<UGNMenuRowWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the row is constructed"), Row))
	{
		return false;
	}

	// 1. FIRST BUILD, under the default page. This is what CreateWidget does.
	TestTrue(TEXT("a row builds its tree before it is configured"), Row->EnsureTree());
	TestEqual(TEXT("an unconfigured row builds a button, an overlay, an accent column, a bar, a wash and a label"),
		Row->GetBuiltWidgetCount(), 6);

	// 2. THE PAGE ARRIVES LATE, and with it the kind. The value column exists only
	//    on a setting row, and that gate is read at BUILD time.
	Row->Configure(EGNMenuPage::Settings, EGNMenuAction::None,
		EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits,
		/*bInIsScalarRow*/ false);

	// 3. THE ASSERTION. On the pre-fix tree this was 6, not 7: the tree was
	//    already built under MainMenu and BuildTree returned at its
	//    `RootWidget != nullptr` guard.
	TestEqual(TEXT("a row reconfigured onto the settings page gains its value column"),
		Row->GetBuiltWidgetCount(), 7);

	// 4. Not just a count: the child itself, by the name BuildTree gives it.
	TestNotNull(TEXT("the value text block exists"),
		Cast<UTextBlock>(Row->WidgetTree->FindWidget(TEXT("GNMenuRowValue"))));

	// 5. The inverse, so the fix cannot be "give EVERY row a value column".
	Row->Configure(EGNMenuPage::MainMenu, EGNMenuAction::Play,
		EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
	TestEqual(TEXT("a menu row has no value column - only settings rows do"),
		Row->GetBuiltWidgetCount(), 6);
	TestNull(TEXT("a menu row's value text block is absent"),
		Cast<UTextBlock>(Row->WidgetTree->FindWidget(TEXT("GNMenuRowValue"))));

	// 6. And the third shape, which is the one that shipped: an ACTION row on the
	//    settings page. It is a setting row's page, so a page-only gate gives it a
	//    value column, and its hardcoded kind is DisplayMode - so the screen would
	//    render "Back   Fullscreen". That is a visible lie about what Back does,
	//    and it is why the gate is Action-aware.
	Row->Configure(EGNMenuPage::Settings, EGNMenuAction::Back,
		EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
	TestEqual(TEXT("the Back row is a command, not a setting, so it gets no value column"),
		Row->GetBuiltWidgetCount(), 6);
	TestNull(TEXT("and no value text block"),
		Cast<UTextBlock>(Row->WidgetTree->FindWidget(TEXT("GNMenuRowValue"))));

	// 7. And the label, because a row can have the right SHAPE and the wrong
	//    NAME. This one failed after the shape was already fixed: LabelTextForRow
	//    still switched on Page, so the Back row rendered "Display Mode" over a
	//    perfectly correct 6-widget tree.
	TestEqual(TEXT("the Back row labels itself Back, not with its placeholder kind"),
		RenderedLabel(Row), GNMenuTextForAction(EGNMenuAction::Back).ToString());

	// 8. The fourth member of the family: a SCALAR row names itself from its own
	//    enum. With the discrete/scalar split inferred rather than stated, this
	//    row rendered "Display Mode" - and, worse, a click on it wrote the display
	//    mode. The label assertion is the cheap half; the routing half is in
	//    SettingsBackRowNavigatesInsteadOfCycling's siblings.
	Row->Configure(EGNMenuPage::Settings, EGNMenuAction::None,
		EGNSettingKind::DisplayMode, EGNScalarKind::HDRPeakNits,
		/*bInIsScalarRow*/ true);
	TestEqual(TEXT("a scalar settings row names itself from EGNScalarKind"),
		RenderedLabel(Row), GNMenuTextForScalar(EGNScalarKind::HDRPeakNits).ToString());
	TestEqual(TEXT("and it still carries a value column"), Row->GetBuiltWidgetCount(), 7);

	// 9. A same-shape re-Configure is a value refresh, not a rebuild, and must
	//    not accumulate widgets.
	Row->Configure(EGNMenuPage::Settings, EGNMenuAction::None,
		EGNSettingKind::Resolution, EGNScalarKind::HDRPeakNits,
		/*bInIsScalarRow*/ true);
	TestEqual(TEXT("a same-shape reconfigure does not accumulate widgets"),
		Row->GetBuiltWidgetCount(), 7);

	// 10. And the shape DOES change when only the action changes on the same page,
	//     which was a real hole the first version of the fix left open.
	Row->Configure(EGNMenuPage::Settings, EGNMenuAction::Back,
		EGNSettingKind::DisplayMode, EGNScalarKind::HDRPeakNits);
	TestEqual(TEXT("turning a setting row into a command on the same page rebuilds it"),
		Row->GetBuiltWidgetCount(), 6);

	return true;
}

// ---------------------------------------------------------------------------
// DEFECT A, THE LABEL HALF - the only way out of the settings page rendered
// "Display Mode" instead of "Back".
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsLastRowIsBackAndSaysSo,
	"NightWithGrandpa.Menu.Widget.SettingsLastRowIsBackAndSaysSo",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsLastRowIsBackAndSaysSo::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}

	// No game instance, so the model cannot be enumerated and the page is exactly
	// one row. That is the case that shipped.
	Widget->ShowPage(EGNMenuPage::Settings);

	if (!TestEqual(TEXT("the settings page built its rows"), Widget->GetRows().Num(), 1))
	{
		return false;
	}
	UGNMenuRowWidget* const Row = Widget->GetRows()[0].Get();
	if (!TestNotNull(TEXT("the settings row is not null"), Row))
	{
		return false;
	}

	// The identity. "A player can always get out of it" is the claim; "the page
	// is not empty" was the assertion that shipped in its place, and the page was
	// not empty - it had one row, and that row was not Back.
	TestEqual(TEXT("the only settings row is the Back action"),
		Row->GetAction(), EGNMenuAction::Back);

	// ⛔ THIS FAILED ON THE PRE-FIX TREE: the rendered text was "Display Mode",
	// which is what the PNG shows and what LabelTextForRow produced once the row
	// was configured onto a page it had not been built for.
	TestEqual(TEXT("the Back row renders the label 'Back'"),
		RenderedLabel(Row), FString(TEXT("Back")));

	// Sourced from the enum rather than retyped, so a rename of the DisplayName is
	// caught here and not mistaken for a UI regression (see TextComesFromTheEnums).
	TestEqual(TEXT("that label is the enum's own DisplayName"),
		RenderedLabel(Row), GNMenuTextForAction(EGNMenuAction::Back).ToString());

	// The tripwire for the residual hazard lives in
	// SettingsBackRowNavigatesInsteadOfCycling, which has a REAL UGNMenuSystem to
	// ask. It is not here because a UGNMenuSystem is a UGameInstanceSubsystem with
	// ClassWithin = GameInstance, so NewObject<UGNMenuSystem>() against the
	// transient package trips a hard engine ensure (UObjectGlobals.cpp:3321) and
	// fails the test - which is what the first version of this block did.

	return true;
}

// ---------------------------------------------------------------------------
// DEFECT A, THE ROUTING HALF - a click on the only way out changed the player's
// display mode and left them on the screen.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsBackRowNavigatesInsteadOfCycling,
	"NightWithGrandpa.Menu.Widget.SettingsBackRowNavigatesInsteadOfCycling",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsBackRowNavigatesInsteadOfCycling::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

#if !WITH_DEV_AUTOMATION_TESTS
	return true;
#else
	// The decisive test for Defect A, and the one the spec could not run: it
	// needs a world, because HandleClicked begins at ResolveMenu() and
	// ResolveMenu() needs GetWorld()->GetGameInstance(). The other two halves of
	// this defect are pure object work and were cheap; this one is the only place
	// the actual CLICK happens, which is the only place the soft-lock happened.
	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}

	UGNMenuSystem* const Menu = Fixture.GetMenu();
	if (!TestNotNull(TEXT("UGNMenuSystem is live on the standalone game instance"), Menu))
	{
		Fixture.Destroy();
		return false;
	}

	Menu->OpenMainMenu();
	Menu->OpenSettings();
	if (!TestEqual(TEXT("the menu is on the settings screen"),
		Menu->GetActiveScreen(), EGNMenuScreen::Settings))
	{
		Fixture.Destroy();
		return false;
	}

	// The page is built with the WORLD as its outer, so UUserWidget::GetWorld()
	// resolves through the outer chain (UserWidget.cpp:476-514) and every row's
	// ResolveMenu() finds this same subsystem - which is what makes the click
	// below the same click the player makes.
	UGNMenuWidget* const Widget = NewObject<UGNMenuWidget>(Fixture.World);
	if (!TestNotNull(TEXT("a world-backed menu widget"), Widget))
	{
		Fixture.Destroy();
		return false;
	}
	Widget->ShowPage(EGNMenuPage::Settings);

	// With a real model the page is every setting the model knows plus Back. The
	// count is read from the model, not written down, so a setting added to
	// UGNMenuSystem cannot make this test fail for the wrong reason.
	const int32 ExpectedRows = 1
		+ Menu->GetDiscreteSettingRows().Num()
		+ Menu->GetScalarSettingRows().Num();
	if (!TestEqual(FString::Printf(TEXT("the settings page enumerates every model row (%d expected)"),
		ExpectedRows), Widget->GetRows().Num(), ExpectedRows))
	{
		Fixture.Destroy();
		return false;
	}

	UGNMenuRowWidget* const Back = Widget->GetRows()[Widget->GetRows().Num() - 1].Get();
	if (!TestNotNull(TEXT("the last settings row exists"), Back))
	{
		Fixture.Destroy();
		return false;
	}
	if (!TestEqual(TEXT("and it is Back"), Back->GetAction(), EGNMenuAction::Back))
	{
		Fixture.Destroy();
		return false;
	}

	// Read Display Mode's stored option BEFORE the click, through the model rather
	// than through the widget, so the assertion cannot be satisfied by the same
	// object the click writes through.
	const int32 DisplayModeBefore =
		Menu->DescribeSetting(EGNSettingKind::DisplayMode).SelectedIndex;

	Back->HandleClickedForAutomation();

	// ⛔ THIS FAILED ON THE PRE-FIX TREE. The old code branched on Page, so a row
	// on the settings page never reached TriggerAction; it fell through to
	// SelectSetting(EGNSettingKind::DisplayMode, Next) - which SUCCEEDED, so the
	// only way out of the settings screen silently changed the display mode and
	// left the player exactly where they were.
	TestEqual(TEXT("clicking the Back row did not change a setting"),
		Menu->DescribeSetting(EGNSettingKind::DisplayMode).SelectedIndex,
		DisplayModeBefore);

	TestNotEqual(TEXT("and the player is no longer on the settings screen"),
		Menu->GetActiveScreen(), EGNMenuScreen::Settings);

	// The escape path the row could never reach (GNMenuSystem.cpp:528-537). It is
	// asserted separately so a future break of BackFromSettings is caught by
	// something even if the row stops being built.
	Menu->OpenSettings();
	Menu->TriggerAction(EGNMenuAction::Back);
	TestNotEqual(TEXT("Back from the settings screen leaves the settings screen"),
		Menu->GetActiveScreen(), EGNMenuScreen::Settings);

	// The tripwire for the residual hazard, asked of a REAL subsystem.
	//
	// AddRow hands its Back row a live, selectable kind - EGNSettingKind::
	// DisplayMode, member 0 of the enum and a genuine entry in the model's
	// reading order (the two log lines above show the model querying it). So any
	// dispatch that consults the kind on an ACTION row silently finds a valid
	// setting and writes it. Making that unrepresentable needs an
	// EGNSettingKind::None threaded through DescribeSetting, SelectSetting and
	// every switch on the enum - a real change with a real blast radius, and out
	// of scope for the fix that closed the soft-lock. Fix 2 makes it unreachable;
	// this assertion makes it VISIBLE, so the next dispatch bug is caught here
	// rather than in a player's video mode.
	AddInfo(FString::Printf(
		TEXT("the Back row carries kind '%s' - inert only because the dispatch keys "
			 "on the ACTION, not on the page and not on the kind"),
		*UEnum::GetValueAsString(Back->GetSettingKind())));
	TestTrue(TEXT("that kind really is a live model setting, so the hazard is real"),
		Menu->GetDiscreteSettingRows().Contains(Back->GetSettingKind()));

	Fixture.Destroy();
	return true;
#endif
}

// ---------------------------------------------------------------------------
// The page-level value column, with a REAL model behind it. The 2026-09-30
// measurement "1 row, 4 widgets" came from a page with no model, where the
// arithmetic admits only one reading - but the honest assertion of "every setting
// row shows a value" needs the rows to exist.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsPageEnumeratesEveryRow,
	"NightWithGrandpa.Menu.Widget.SettingsPageEnumeratesEveryRow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsPageEnumeratesEveryRow::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

#if !WITH_DEV_AUTOMATION_TESTS
	return true;
#else
	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}
	UGNMenuSystem* const Menu = Fixture.GetMenu();
	if (!TestNotNull(TEXT("UGNMenuSystem is live on the standalone game instance"), Menu))
	{
		Fixture.Destroy();
		return false;
	}

	UGNMenuWidget* const Widget = NewObject<UGNMenuWidget>(Fixture.World);
	if (!TestNotNull(TEXT("a world-backed menu widget"), Widget))
	{
		Fixture.Destroy();
		return false;
	}
	Widget->ShowPage(EGNMenuPage::Settings);

	int32 SettingRows = 0;
	int32 WithValue = 0;
	int32 WithRenderedValue = 0;
	int32 WithoutValue = 0;
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		UGNMenuRowWidget* const Row = RowPtr.Get();
		if (Row == nullptr)
		{
			continue;
		}
		if (Row->GetAction() != EGNMenuAction::None)
		{
			// The Back row. It is the way out; it is not a setting.
			continue;
		}
		++SettingRows;
		if (Row->GetBuiltWidgetCount() >= 7)
		{
			++WithValue;
		}
		else
		{
			++WithoutValue;
			AddError(FString::Printf(TEXT("setting row '%s' built only %d widgets - "
										 "it has no value column, so it is a label the "
										 "player cannot change"),
				*GNMenuTextForSetting(Row->GetSettingKind()).ToString(),
				Row->GetBuiltWidgetCount()));
		}
		if (!RenderedValue(Row).IsEmpty())
		{
			++WithRenderedValue;
		}
	}

	AddInfo(FString::Printf(
		TEXT("settings page: %d rows, %d setting rows, %d with a value column, "
			 "%d with text in it, %d without, %d widgets in the whole page"),
		Widget->GetRows().Num(), SettingRows, WithValue, WithRenderedValue,
		WithoutValue, Widget->GetBuiltWidgetCount()));

	TestTrue(TEXT("the model offered setting rows to enumerate"), SettingRows > 0);
	TestEqual(TEXT("every setting row has a value column"), WithoutValue, 0);
	TestEqual(TEXT("and every value column has text in it"),
		WithRenderedValue, SettingRows);

	// ⛔ ONE ASSERTION FOR THE WHOLE FAMILY. The shipped settings page had a Back
	// row labelled "Display Mode" because the Back row carries a hardcoded
	// SettingKind, and all three HDR rows labelled "Display Mode" too because a
	// scalar row also carried EGNSettingKind::DisplayMode. Both are the same
	// defect - a row labelled and wired from a field that is not its own - and
	// both are invisible to a row COUNT. Distinctness catches every member of the
	// family at once: if two rows on a page claim the same name, one of them is
	// lying about what it is.
	TArray<FString> Labels;
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		const FString Label = RenderedLabel(RowPtr.Get());
		TestFalse(FString::Printf(TEXT("row '%s' says what it is"), *Label), Label.IsEmpty());
		Labels.AddUnique(Label);
	}
	AddInfo(FString::Printf(
		TEXT("%d rows produced %d distinct labels: %s"),
		Widget->GetRows().Num(), Labels.Num(),
		*FString::Join(Labels, TEXT(" | "))));
	TestEqual(TEXT("every row on the settings page has its own name"),
		Labels.Num(), Widget->GetRows().Num());

	// And the specific one the render gate photographed: the last row is the
	// player's way out, and it says so.
	UGNMenuRowWidget* const Back = Widget->GetRows()[Widget->GetRows().Num() - 1].Get();
	TestNotNull(TEXT("the last row exists"), Back);
	if (Back != nullptr)
	{
		TestEqual(TEXT("the last row says Back"), RenderedLabel(Back),
			GNMenuTextForAction(EGNMenuAction::Back).ToString());
		// The three HDR rows are named by their OWN enum. Before bIsScalarRow was
		// stated they all rendered "Display Mode", which is not merely wrong text -
		// HandleClicked matched them against the discrete list and a click on
		// "HDR Paper White (nits)" changed the display mode.
		const TArray<EGNScalarKind> ScalarKinds = Menu->GetScalarSettingRows();
		int32 ScalarRowsSeen = 0;
		for (const EGNScalarKind Kind : ScalarKinds)
		{
			const FString Expected = GNMenuTextForScalar(Kind).ToString();
			// STARTS WITH, not equals: a refused row renders its own name FOLLOWED
			// BY THE MODEL'S REASON ("HDR Paper White (nits)  (Not active on this
			// display)"). That suffix is the project's own rule - a refused row says
			// why - so an equality test here would have been asserting that the
			// blocker sentence does not exist. The NAME is the part that was wrong
			// before: all three of these rendered "Display Mode".
			int32 Matches = 0;
			for (const FString& Label : Labels)
			{
				if (Label.StartsWith(Expected))
				{
					++Matches;
				}
			}
			TestEqual(FString::Printf(
				TEXT("exactly one row is named '%s', from its own enum"), *Expected),
				Matches, 1);
			if (Matches == 1)
			{
				++ScalarRowsSeen;
			}
		}
		TestEqual(TEXT("every scalar row the model knows is on the page by name"),
			ScalarRowsSeen, ScalarKinds.Num());
	}

	// The menu pages must be UNCHANGED by any of this. A fix that gave every row
	// a value column would pass the assertion above and ruin both of these.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestEqual(TEXT("the main menu is still three rows"), Widget->GetRows().Num(), 3);
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		TestEqual(FString::Printf(TEXT("main-menu row '%s' has no value column"),
			*RenderedLabel(RowPtr.Get())),
			RowPtr.Get() != nullptr ? RowPtr->GetBuiltWidgetCount() : 0, 6);
	}

	Fixture.Destroy();
	return true;
#endif
}

// ---------------------------------------------------------------------------
// PART 2 - the styling. Both of these are arithmetic, so both are asserted here
// rather than being described in a comment where nobody re-checks them.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuRowPaletteMeetsWCAAG,
	"NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuRowPaletteMeetsWCAAG::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// The shipped row label measured about 2.24:1 against the slab it ACTUALLY
	// rendered on (#A1A1AB, 0.356 linear) - well under WCAG AA's 4.5:1. Against
	// the slab the code ASKED for it would have been 5.7:1, which is the point:
	// the number that matters is the one on screen, and the one on screen was the
	// engine's.
	//
	// So this measures the EVALUATED appearance of a real built row in each of
	// the four states it can be in, not pairs of constants out of a palette. That
	// distinction is not pedantry: the first version of this test compared
	// Palette.Label against Palette.SlabHovered and called it 5.42:1, and it was
	// not 5.42:1 on screen - the hover WASH sits between the slab and the text, so
	// the real number is lower. A contrast test that reads the constants it is
	// meant to be checking is a comment with a green line.
	const FGNMenuButtonPalette Palette;

	// AA is 4.5:1 for body text and is the bar the brief names. AAA's 7:1 is
	// asserted for the RESTING state only, because that is the state a player
	// looks at for as long as they read the menu, and because 7:1 against a slab
	// that is already lifting under a hover wash is not a target worth designing
	// a worse-looking menu for. Every measured number is printed either way.
	UGNMenuRowWidget* Row = NewObject<UGNMenuRowWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the row is constructed"), Row))
	{
		return false;
	}
	Row->EnsureTree();

	struct FState
	{
		const TCHAR* What;
		bool bHover;
		bool bPress;
		bool bFocus;
		bool bEnabled;
		float Minimum;
	};
	const FState States[] = {
		{ TEXT("resting"),               false, false, false, true,  7.0f },
		{ TEXT("hovered"),               true,  false, false, true,  4.5f },
		{ TEXT("pressed"),               true,  true,  false, true,  4.5f },
		{ TEXT("keyboard focused"),      false, false, true,  true,  4.5f },
		{ TEXT("refused (not selectable)"), true, true,  true,  false, 4.5f },
	};

	for (const FState& State : States)
	{
		Row->SetVisualInput(State.bHover, State.bPress, State.bFocus, State.bEnabled);
		// Long enough to settle: every rate in the palette is under 0.25 s, and
		// 0.6 s of a 0.11 s rate is 99.6% of the way there.
		Row->AdvanceAppearance(0.6f, 30);
		const FGNMenuButtonAnim::FAppearance Look = Row->GetAppearance();

		const float LabelRatio = GNMenuButtonAnim::ContrastRatio(Look.Label, Look.Slab);
		const float ValueRatio = GNMenuButtonAnim::ContrastRatio(Look.Value, Look.Slab);
		AddInfo(FString::Printf(
			TEXT("%s: label on the slab %.2f:1, value on the slab %.2f:1, "
				 "wash alpha %.3f, accent alpha %.3f"),
			State.What, LabelRatio, ValueRatio, Look.Wash.A, Look.Accent.A));

		TestTrue(FString::Printf(TEXT("a %s row's label reaches %.1f:1 (got %.2f:1)"),
			State.What, State.Minimum, LabelRatio), LabelRatio >= State.Minimum);
		TestTrue(FString::Printf(TEXT("a %s row's value reaches %.1f:1 (got %.2f:1)"),
			State.What, State.Minimum, ValueRatio), ValueRatio >= State.Minimum);
	}

	// The title, against the backdrop the page actually uses rather than against
	// a constant typed here. A readable title over a readable row and an
	// unreadable title over the same row is a real outcome, and this is the only
	// assertion on it.
	UGNMenuWidget* const Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}
	const FLinearColor Backdrop = Widget->GetBackdropColor();
	// The backdrop is translucent, so what the title actually sits on is the
	// backdrop composited over the black clear colour.
	const FLinearColor Composited(
		Backdrop.R * Backdrop.A, Backdrop.G * Backdrop.A, Backdrop.B * Backdrop.A, 1.0f);
	const float TitleRatio = GNMenuButtonAnim::ContrastRatio(Palette.Title, Composited);
	AddInfo(FString::Printf(TEXT("title on the backdrop: %.2f:1"), TitleRatio));
	TestTrue(TEXT("the page title reaches 7:1 against the backdrop"),
		TitleRatio >= 7.0f);

	// A contrast ratio is a statement about a PAIR of colours, and a palette
	// whose two text colours are indistinguishable is legible and useless. The
	// value column is a cooler hue than the label on purpose, so a player can see
	// at a glance which side of the row is the name and which is the data.
	TestTrue(TEXT("the value colour is distinguishable from the label colour"),
		GNMenuButtonAnim::ContrastRatio(Palette.Value, Palette.Label) < 4.0f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuRowAppearanceFollowsItsState,
	"NightWithGrandpa.Menu.Widget.RowAppearanceFollowsItsState",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuRowAppearanceFollowsItsState::RunTest(const FString& Parameters)
{
	// The animation is a claim about four real states, so it is tested as four
	// real states on a real built row rather than as a description.
	UGNMenuRowWidget* Row = NewObject<UGNMenuRowWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the row is constructed"), Row))
	{
		return false;
	}
	Row->EnsureTree();

	const FGNMenuButtonAnim::FAppearance Rest = Row->GetAppearance();
	AddInfo(FString::Printf(TEXT("rest: accent alpha %.3f, wash alpha %.3f"),
		Rest.Accent.A, Rest.Wash.A));

	// The rest state must not be nothing: an accent bar at alpha 0 is a feature
	// that costs three widgets and renders nothing.
	TestTrue(TEXT("a row at rest still shows its accent bar"), Rest.Accent.A > 0.05f);
	TestTrue(TEXT("and shows no hover wash"), Rest.Wash.A < 0.01f);

	// Settle a full hover, the way a player holding the pointer there would see it.
	Row->SetVisualInput(true, false, false, true);
	Row->AdvanceAppearance(0.5f);
	const FGNMenuButtonAnim::FAppearance Hovered = Row->GetAppearance();
	AddInfo(FString::Printf(TEXT("hovered: accent alpha %.3f, wash alpha %.3f"),
		Hovered.Accent.A, Hovered.Wash.A));

	TestTrue(TEXT("hovering raises the accent bar's alpha"),
		Hovered.Accent.A > Rest.Accent.A + 0.3f);
	TestTrue(TEXT("hovering raises the wash's alpha"), Hovered.Wash.A > 0.2f);
	TestTrue(TEXT("hovering brightens the label"),
		Hovered.Label.R > Rest.Label.R);

	// Hovering out must come back DOWN. An ease-in with no ease-out is the single
	// most common way a hand-written tween ships a stuck hover.
	Row->SetVisualInput(false, false, false, true);
	Row->AdvanceAppearance(0.6f);
	TestTrue(TEXT("un-hovering brings the wash back down"),
		Row->GetAppearance().Wash.A < Hovered.Wash.A * 0.5f);

	// Focus is a different signal from hover, and a player on a pad must be able
	// to tell them apart. So focus shifts the HUE, not only the intensity.
	Row->SetVisualInput(false, false, true, true);
	Row->AdvanceAppearance(0.5f);
	const FGNMenuButtonAnim::FAppearance Focused = Row->GetAppearance();
	TestTrue(TEXT("focus shifts the accent toward the focus hue"),
		Focused.Accent.G > Rest.Accent.G + 0.05f);

	// And a refused row cannot be left looking live by any combination of inputs.
	Row->SetVisualInput(true, true, true, false);
	Row->AdvanceAppearance(0.5f);
	const FGNMenuButtonAnim::FAppearance Refused = Row->GetAppearance();
	TestTrue(TEXT("a refused row's label is dimmed"), Refused.Label.R < Rest.Label.R);
	TestTrue(TEXT("a refused row shows no hover wash"), Refused.Wash.A < 0.01f);

	// The curve itself. This is the assertion that would fail if someone replaced
	// the exponential kernel with a fixed per-frame step, which looks identical at
	// one frame rate and wrong at every other.
	const float OneBigStep = GNMenuButtonAnim::SmoothAlpha(0.5f, 4.0f);
	const float ThirtySmall = GNMenuButtonAnim::SmoothAlpha(1.0f / 30.0f, 4.0f);
	AddInfo(FString::Printf(TEXT("smooth kernel: one 0.5s step %.4f, one 1/30s step %.4f"),
		OneBigStep, ThirtySmall));
	TestNotEqual(TEXT("the smoothing kernel returns non-zero for a positive step"),
		GNMenuButtonAnim::SmoothAlpha(0.016f, 4.0f), 0.0f);
	TestEqual(TEXT("a zero step moves nothing"), GNMenuButtonAnim::SmoothAlpha(0.0f, 4.0f), 0.0f);
	TestEqual(TEXT("a negative step moves nothing"), GNMenuButtonAnim::SmoothAlpha(-1.0f, 4.0f), 0.0f);

	// And the idle breath is bounded, so the accent can never be driven to a
	// negative alpha by a long session.
	for (float Time = 0.0f; Time < 120.0f; Time += 0.37f)
	{
		const float Shimmer = GNMenuButtonAnim::ShimmerValue(Time, 0.37f);
		if (Shimmer < 0.0f || Shimmer > 1.0f)
		{
			AddError(FString::Printf(TEXT("the shimmer left 0..1 at t=%.2f: %.4f"), Time, Shimmer));
			return false;
		}
	}
	TestTrue(TEXT("the idle shimmer stays inside 0..1 over two minutes"), true);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuTextComesFromTheEnums,
	"NightWithGrandpa.Menu.Widget.TextComesFromTheEnums",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuTextComesFromTheEnums::RunTest(const FString& Parameters)
{
	// Every label the screen can show. An empty one means the DisplayName
	// lookup broke, and a screen full of empty rows is invisible - which is the
	// same failure as a missing tree, reached a different way.
	const struct { const TCHAR* What; FText Text; } Cases[] = {
		{ TEXT("page: main menu"),   GNMenuTextForPage(EGNMenuPage::MainMenu) },
		{ TEXT("page: pause menu"),  GNMenuTextForPage(EGNMenuPage::PauseMenu) },
		{ TEXT("page: settings"),    GNMenuTextForPage(EGNMenuPage::Settings) },
		{ TEXT("action: play"),      GNMenuTextForAction(EGNMenuAction::Play) },
		{ TEXT("action: resume"),    GNMenuTextForAction(EGNMenuAction::Resume) },
		{ TEXT("action: quit"),      GNMenuTextForAction(EGNMenuAction::Quit) },
		{ TEXT("action: back"),      GNMenuTextForAction(EGNMenuAction::Back) },
		{ TEXT("action: abandon"),   GNMenuTextForAction(EGNMenuAction::AbandonNight) },
		{ TEXT("action: settings"),  GNMenuTextForAction(EGNMenuAction::OpenSettings) },
		{ TEXT("setting: RT"),       GNMenuTextForSetting(EGNSettingKind::HardwareRayTracing) },
		{ TEXT("setting: GI"),       GNMenuTextForSetting(EGNSettingKind::GlobalIllumination) },
		{ TEXT("setting: AA"),       GNMenuTextForSetting(EGNSettingKind::AntiAliasing) },
		{ TEXT("setting: FG"),       GNMenuTextForSetting(EGNSettingKind::FrameGeneration) },
		{ TEXT("scalar: paper"),     GNMenuTextForScalar(EGNScalarKind::HDRPaperWhiteNits) },
		{ TEXT("scalar: peak"),      GNMenuTextForScalar(EGNScalarKind::HDRPeakNits) },
		{ TEXT("blocker: hardware"), GNMenuTextForBlocker(EGNSettingBlocker::NotOnThisHardware) },
		{ TEXT("blocker: read only"),GNMenuTextForBlocker(EGNSettingBlocker::NotActiveOnThisDisplay) },
	};

	for (const auto& Case : Cases)
	{
		TestFalse(FString::Printf(TEXT("%s has a label"), Case.What), Case.Text.IsEmpty());
	}

	// The two enum values the objective names explicitly must name themselves
	// honestly in the UI, because the whole point of outcome #3 is documenting
	// the Ampere limit in the product rather than in a notes file.
	TestEqual(TEXT("the Frame Generation row names DLSS, not 'Frame Generation'"),
		GNMenuTextForSetting(EGNSettingKind::FrameGeneration).ToString(),
		FString(TEXT("DLSS Frame Generation")));
	TestEqual(TEXT("the Ray Reconstruction row names DLSS"),
		GNMenuTextForSetting(EGNSettingKind::RayReconstruction).ToString(),
		FString(TEXT("DLSS Ray Reconstruction")));

	// A row whose stored value matches none of its options must say so rather
	// than invent one. This is the model returning SelectedIndex == INDEX_NONE,
	// which the row struct documents as a real case and not a bug.
	FGNSettingsRow Orphan;
	Orphan.Kind = EGNSettingKind::QualityTier;
	Orphan.OptionValues = { 0, 1, 2 };
	Orphan.SelectedIndex = INDEX_NONE;
	TestEqual(TEXT("an unmatched value renders as 'not set', not as a guess"),
		GNMenuTextForOption(Orphan, INDEX_NONE).ToString(), FString(TEXT("not set")));

	// An out-of-range index is the other half of the same honesty requirement.
	TestEqual(TEXT("an out-of-range option index renders as 'not set'"),
		GNMenuTextForOption(Orphan, 99).ToString(), FString(TEXT("not set")));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
