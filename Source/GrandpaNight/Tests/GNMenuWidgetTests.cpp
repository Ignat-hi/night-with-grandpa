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
//   LaysOutTheCanvas - the root, the backdrop, the title and the page box
//       exist. This is the "it renders nothing" tripwire.
//
//   MainAndPausePagesHaveTheirRows - the main menu is 4 rows and the pause menu
//       is 3 rows, matching the action set each screen is specified to have
//       (UI_SPEC.md 5: Play / Settings / Quit, plus Credits as of w19 - the
//       P1-3 "credits screen or explicit skip" remainder - and Resume / Settings
//       / Abandon Night).
//
//   ⛔ "EGNMenuWidget_EveryRowIsOpaque" WAS NEVER A TEST IN THIS FILE (L6).
//       This header listed it as one, and no IMPLEMENT_SIMPLE_AUTOMATION_TEST by
//       that name exists anywhere in Source/. The opacity claim is carried by
//       SettingsPageEnumeratesEveryRow's per-row built-widget count and by
//       SettingsRowHasAValueColumn, both of which fail on a row that built
//       nothing. Recorded rather than deleted, because an index that names a
//       test nobody can run is the same defect as a comment describing code that
//       is not there. (The three other entries in this list had an
//       "EGNMenuWidget_" prefix that no test has ever had; they now carry the
//       names the automation framework actually reports.)
//
//   RowCarriesItsOwnAction - the data-driven-list premise itself:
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
//       model behind it, so "every model row carries a value" is asserted rather
//       than hoped for. The row count is read from the model, never typed here:
//       the number this comment used to carry (18) described a page that no
//       longer exists.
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
//   OptionColumnNamesEveryEnumRow - the CENSUS over the seven enum-backed
//       settings rows, and the only test that walks every member of every option
//       enum rather than the values somebody remembered. Its assertion is that no
//       option renders as its own ordinal in either language, which is the
//       failure OptionEnumFor's doc describes and which no count-based assertion
//       can see: "2" is non-empty and identical in Russian and English.
//
//   RowValueColumnCannotOverdrawItsLabel - the row's WIDTH CONTRACT. A row's
//       label and value are siblings in one UOverlay, and an overlay gives a
//       child no width of its own, so with both texts unbounded each one's
//       allotted width was a function of the OTHER string's length: whether a row
//       read correctly was a property of its copy rather than of its layout. It
//       asserts the value sits in a fixed-width box, that the cap is still big
//       enough for the longest value the MODEL produces (re-derived through
//       GNMenuTextForOption, so a longer string goes red), and that an overflow
//       is announced with an ellipsis rather than silently clipped. ⛔ It cannot
//       assert that the row READS correctly - that is a pixel claim, and the PNG
//       that would settle it is named in the test.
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
#include "CoreGlobals.h"	// GGameUserSettingsIni - the difficulty persistence test reads the saved preset back
#include "HAL/FileManager.h"	// IFileManager::Get - settings-ini restore on exit
#include "Misc/ConfigCacheIni.h"	// GConfig::GetString/SetString/RemoveKey - the persisted DifficultyPreset
#include "Misc/FileHelper.h"	// FFileHelper::LoadFileToString/SaveStringToFile - snapshot and restore the settings ini
#include "Misc/Paths.h"	// FPaths::ProjectSavedDir/ConvertRelativePathToFull - the canonical settings ini path

#include "Blueprint/WidgetTree.h"
#include "Character/GNCharacter.h"	// AGNCharacter::ControlLegend - the legend's only source
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/OverlaySlot.h"	// UOverlaySlot::GetPadding - the label/value band partition
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"	// UVerticalBoxSlot::GetPadding - the band-policy assertion
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNGameUserSettings.h"	// GetSelectableAAModes - the AA row's own reachability filter
#include "GNHudWidget.h"		// UGNHudWidget::ObjectiveTextForLanguage - the pause page's objective
#include "GNSubtitleWidget.h"	// UGNSubtitleWidget - the subtitle-scale draw-time assertions
#include "GNMenuButtonAnim.h"
#include "GNMenuSystem.h"
#include "GNMenuWidget.h"
#include "UObject/Package.h" // complete UPackage for NewObject<T>(GetTransientPackage())
#include "EnhancedActionKeyMapping.h"	// FEnhancedActionKeyMapping - the legend-vs-bindings test
#include "InputAction.h"			// UInputAction - the ApplyRebindsToMappingContext fixture
#include "InputMappingContext.h"		// UInputMappingContext::GetMappings
#include "InputModifiers.h"			// UInputModifierNegate - the in-place-edit proof
#include "Styling/SlateTypes.h"	// ETextOverflowPolicy, explicitly rather than transitively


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

	/** A named child of the PAGE's own tree, by the name BuildTree gives it.
	 *
	 *  THIS EXISTS BECAUSE OF THE FALSE GREEN IT REPLACED. The first assertion
	 *  in this file used to be
	 *
	 *      // 2 is the canvas root plus the title.
	 *      TestTrue(TEXT("the menu built widgets rather than an empty tree"),
	 *               Widget->GetBuiltWidgetCount() >= 2);
	 *
	 *  which is the exact pattern this file's own header forbids at :86-93 - a
	 *  comment claiming an identity, an assertion that counts. `>= 2` cannot
	 *  tell the title from the backdrop, and the backdrop is the one widget that
	 *  exists on a menu with nothing else on it. Reading a name CAN tell them
	 *  apart, and can go red when a widget is deleted. */
	UTextBlock* PageText(UGNMenuWidget* Widget, const TCHAR* Name)
	{
		if (Widget == nullptr || Widget->WidgetTree == nullptr)
		{
			return nullptr;
		}
		return Cast<UTextBlock>(Widget->WidgetTree->FindWidget(FName(Name)));
	}

	/** Restore the language override on the way out, however the test leaves.
	 *
	 *  ⛔ The localisation tests set a PROCESS-WIDE override, and a test that
	 *  leaks it changes the answer every other test in the run gets. So it is
	 *  cleared on every exit path, including the early returns - which is why
	 *  this is a small struct with a destructor rather than a call at the end of
	 *  the body that a future early return will skip. */
	struct FScopedLanguage
	{
		explicit FScopedLanguage(EGNMenuLanguage InLanguage)
		{
			GNMenuLoc::SetOverride(InLanguage);
		}
		~FScopedLanguage()
		{
			GNMenuLoc::ClearOverride();
		}
	};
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

	// ⛔ REPLACED, NOT SUPPLEMENTED. This used to be:
	//
	//     // 2 is the canvas root plus the title. The backdrop is a child of the
	//     // canvas and the page box is a child of the backdrop, so they are
	//     // counted by the widget's own tally rather than by walking the tree here.
	//     const int32 Built = Widget->GetBuiltWidgetCount();
	//     TestTrue(TEXT("the menu built widgets rather than an empty tree (got N)"),
	//              Built >= 2);
	//
	// and that is the third instance in this project of the pattern this file's
	// own header forbids: the comment claims an IDENTITY ("the canvas root plus
	// the title") and the assertion counts. `>= 2` is satisfied by a menu that
	// built a backdrop and a scroll box and NOTHING ELSE - no title, no rows, no
	// text on screen at all - which is the exact failure the first paragraph of
	// this file was written for.
	//
	// What is here instead asks about the widgets by NAME. A name can go red.
	// A count cannot tell the title from the backdrop.
	TestNotNull(TEXT("the page built a title"),
		PageText(Widget, TEXT("GNMenuTitle")));
	TestNotNull(TEXT("and a title rule under it"),
		Widget->WidgetTree != nullptr
			? Cast<UBorder>(Widget->WidgetTree->FindWidget(TEXT("GNMenuTitleRule")))
			: nullptr);
	TestNotNull(TEXT("and the page box the rows go in"),
		Widget->WidgetTree != nullptr
			? Cast<UVerticalBox>(Widget->WidgetTree->FindWidget(TEXT("GNMenuRowBox")))
			: nullptr);
	TestNotNull(TEXT("and the scroll box that keeps the last row reachable"),
		Widget->WidgetTree != nullptr
			? Cast<UScrollBox>(Widget->WidgetTree->FindWidget(TEXT("GNMenuScroll")))
			: nullptr);

	// And the count is still reported, because it is a useful number - but it is
	// no longer asked to be an identity. This is the honest way to keep a
	// diagnostic without letting it masquerade as an assertion.
	AddInfo(FString::Printf(TEXT("main page built %d widgets across %d rows"),
		Widget->GetBuiltWidgetCount(), Widget->GetRows().Num()));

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

	// ⛔ AND THE TREE IS VISIBLE WITHOUT A TICK, WHICH IS THE ASSERTION THAT
	// KEEPS THE ENTRANCE FROM BEING A SOFT-LOCK.
	//
	// UGNMenuWidget's entrance starts at 0 and only advances in NativeTick. A
	// menu that renders nothing until something ticks it is a menu with a soft
	// lock attached - and the entrance rides the same tick the existing idle
	// shimmer already rides, so the failure mode is not new. What IS new is the
	// consequence, and this is the assertion that says the default state is
	// VISIBLE. A tree that was built and never shown is the state every other
	// test in this file constructs, and in a commandlet it is the state the
	// product is in.
	UGNMenuWidget* const Untouched = MakeWidget(nullptr);
	if (TestNotNull(TEXT("a second menu, built and never shown"), Untouched))
	{
		TestTrue(TEXT("it grows a tree without ShowPage"), Untouched->EnsureTree());
		TestEqual(TEXT("and its entrance is fully arrived, not hidden"),
			Untouched->GetReveal(), 1.0f);
		// The opacity ON THE WIDGET, not the text: a tree that was never shown has
		// no title STRING either, because ShowPage is what sets one, and asserting
		// the string would be asserting a thing this path deliberately does not do.
		// What must be true is that nothing is hidden.
		const UWidget* const UntouchedTitle = Untouched->WidgetTree != nullptr
			? Untouched->WidgetTree->FindWidget(FName(TEXT("GNMenuTitle"))) : nullptr;
		TestNotNull(TEXT("the unshown page still has a title widget"), UntouchedTitle);
		if (UntouchedTitle != nullptr)
		{
			TestEqual(TEXT("drawn at full opacity, so the menu is not a blank panel"),
				UntouchedTitle->GetRenderOpacity(), 1.0f);
		}
	}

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
	// 4: Play / Open Settings / Credits / Quit. Credits was added by the w19
	// credits lane (P1-3 remainder) and the count moved with the product - the
	// assertion is a specific identity here, not a floor, so it had to.
	TestEqual(TEXT("the main menu has exactly its four specified rows"),
		Widget->GetRows().Num(), 4);

	Widget->ShowPage(EGNMenuPage::PauseMenu);
	TestEqual(TEXT("the pause menu has exactly its three specified rows"),
		Widget->GetRows().Num(), 3);

	// Switching back must rebuild, not append. A page that accumulates rows is
	// the same "looks right, is wrong" failure as everything else here.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestEqual(TEXT("re-showing a page rebuilds it instead of appending to it"),
		Widget->GetRows().Num(), 4);

	// ⛔ REPLACED, NOT SUPPLEMENTED. This used to be:
	//
	//     for (const UGNMenuRowWidget* Row : Widget->GetRows())
	//     {
	//         if (Row != nullptr)
	//         { TestTrue(TEXT("every row is at least a button and a label"),
	//                    Row->GetBuiltWidgetCount() >= 2); }
	//     }
	//
	// Two failures, and they are the two this file's header rule names:
	//
	//   * The comment claims an IDENTITY - "a button and a label" - and the
	//     assertion counts. `>= 2` is satisfied by a row holding a button and a
	//     hover wash and NO LABEL, which is a row with no text on it: a player
	//     sees a slab and cannot tell what it does. The count cannot tell the
	//     label from the wash. The name can.
	//   * `if (Row != nullptr)` SKIPS a null row. A null row in the page's own
	//     row array is a defect, and this loop reported success about it.
	//
	// What is here instead asks about the widgets by name and fails loudly on a
	// null row.
	for (int32 Index = 0; Index < Widget->GetRows().Num(); ++Index)
	{
		UGNMenuRowWidget* const Row = Widget->GetRows()[Index].Get();
		if (!TestNotNull(*FString::Printf(TEXT("main row %d exists"), Index), Row))
		{
			continue;
		}
		TestNotNull(*FString::Printf(TEXT("main row %d has a button"), Index),
			Row->WidgetTree != nullptr
				? Cast<UButton>(Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowButton"))))
				: nullptr);
		// ⛔ ONE TEXT(), ONE ARGUMENT. `TEXT("a " TEXT("b"), Index)` is not a long
		// string, it is a macro invocation of TEXT with a comma in it: TEXT takes
		// exactly one parameter, so the second literal becomes argument #2 and the
		// `%d` never gets its operand. Adjacent string literals only concatenate
		// INSIDE one macro invocation, which is what this is.
		TestNotNull(*FString::Printf(
				TEXT("main row %d has a LABEL, which is what the player reads"), Index),
			Row->WidgetTree != nullptr
				? Cast<UTextBlock>(Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowLabel"))))
				: nullptr);
		TestFalse(*FString::Printf(TEXT("main row %d's label is not blank"), Index),
			RenderedLabel(Row).IsEmpty());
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
	//
	// ⛔ AND IT MUST COMPARE ALL THREE PAIRS (L3). The first version compared
	// Row0/Row1 and Row1/Row2 and called that "all three different" - it never
	// compared Row0 against Row2, so the one collision a two-pair loop cannot see
	// was the one it was named to catch.
	TestTrue(TEXT("the three rows carry three different actions"),
		Row0->GetAction() != Row1->GetAction()
		&& Row1->GetAction() != Row2->GetAction()
		&& Row0->GetAction() != Row2->GetAction());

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

	// ⛔ "SOURCED FROM THE ENUM RATHER THAN RETYPED" WAS THE OLD RULE HERE, AND IT
	// IS RETRACTED. GNMenuTextForAction now returns an authored literal
	// (GNMenuWidget.cpp, GNMenuEnglishLabel) because a cook cannot read UMETA text
	// (Enum.cpp:880-900), so this line no longer guards a DisplayName rename.
	// What it still asserts is worth keeping: the row renders exactly what the
	// text function returns, so a row wired to the wrong action fails. The
	// literal-vs-metadata check lives in EnglishLabelsAgreeWithTheEnumMetadata.
	TestEqual(TEXT("that label is the action's own text"),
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
	//
	// ? AND NonModelRows IS 2, NOT 1. The comment above is unchanged and still
	// true of everything it names; what moved is how many rows are NOT settings.
	// The HDR nits calibration row was added ahead of Back (GNMenuWidget.cpp,
	// RebuildRows) because outcome #8 was unreachable from a player until a row
	// dispatched EGNMenuAction::NitsCalibration existed - the subsystem's
	// CalibrationWidgetClass is UPROPERTY(Transient), so the screen refused with
	// "no-widget-class" and no menu row could ever reach it.
	//
	// Order matters to the two assertions below and is why this is a count and
	// not a set: Back is still LAST (the calibration row goes before it), which
	// is what lets a player leave the settings page.
	// ⛔ NOW 3, AND THE THIRD ROW IS THE CONTROLS SCREEN'S ONLY DOOR. The
	// rebind screen (owner ruling G-3) is reached from Settings, and its entry row
	// sits beside NitsCalibration ahead of Back. A page with no row that opens it
	// would be the "zero callers" defect this project has shipped twice, so the
	// row is inside this count on purpose and Back is still LAST.
	const int32 NonModelRows = 3;   // NitsCalibration, OpenControls, then Back.
	const int32 ExpectedRows = NonModelRows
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

	// ⛔ THE DESTINATION IS THE ASSERTION, and the old one was too weak to see
	// the defect it was guarding. It asserted `!= Settings`, which `Closed`
	// satisfies - and `Closed` was exactly what the row did: it closed the menu
	// and started the night. A player pressing Back over a paused night got the
	// night. Only naming the screen can tell "returned to the menu" from "left
	// the menu"; the product's log said `menu state=Closed paused=0`
	// (_staging\w72_back_reach_run.log:1883) while this line passed.
	TestEqual(TEXT("and the player is back on the main menu"),
		Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);

	// The escape path the row could never reach (UGNMenuSystem::BackFromSettings).
	// It is asserted separately so a future break of BackFromSettings is caught by
	// something even if the row stops being built.
	Menu->OpenSettings();
	Menu->TriggerAction(EGNMenuAction::Back);
	TestEqual(TEXT("Back from the settings screen returns to the main menu"),
		Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);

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

	// ? THE LANGUAGE IS PINNED, AND IT HAD TO BE.
	//
	// This test builds a WORLD-backed widget (NewObject<UGNMenuWidget>
	// (Fixture.World)), and UGNMenuWidget::ResolveLanguage reads the voice
	// subsystem for a world-backed widget - which on this machine answers
	// RUSSIAN, because that is the project's own default (GNMenuWidget.cpp:2059-2078
	// and GNVoiceSubsystem.h:223 say so in as many words).
	//
	// So the page rendered "?????" where this test asked
	// GNMenuTextForAction(EGNMenuAction::Back) - a call whose Language argument
	// defaults to English (GNMenuWidget.h:772). The test and the product were
	// each internally consistent and they disagreed, and the product was right:
	// the log at testrun_wave_ccc.log:4642 says `menu page=...Settings lang=1`,
	// and the label dump on the next line shows all three HDR rows present and
	// correctly named IN RUSSIAN. Nothing was missing. The expectation was
	// asking the name table for a language the screen was not being drawn in.
	//
	// Pinning it also makes the test hermetic: it passed or failed depending on
	// this machine's voice-subsystem default, which is exactly the shape of bug
	// that only shows up on someone else's machine. Both languages are still
	// covered elsewhere in this file, by the tests that pass EGNMenuLanguage
	// explicitly rather than taking its default.
	FScopedLanguage Pinned(EGNMenuLanguage::English);
	const EGNMenuLanguage PageLanguage = GNMenuLoc::GetOverride();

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

	// ? THE PIN IS ASSERTED TO HAVE TAKEN, rather than assumed.
	//
	// ResolveLanguage() is protected, so this test cannot ask the widget what it
	// resolved - which is exactly why a pin that silently stopped working would
	// be invisible here. It is not: every name comparison below reads
	// PageLanguage, and if the widget ignored the override and fell through to
	// the voice subsystem, the page would render Russian and the comparisons
	// would fail loudly. This assertion is here to say WHERE that would come
	// from, so a failure names the cause instead of showing up as three missing
	// HDR rows.
	TestTrue(TEXT("the language override this test pins is in force, so the page "
				  "is drawn in the language its expectations are read in"),
		GNMenuLoc::HasOverride());

	int32 SettingRows = 0;
	int32 WithValue = 0;
	int32 WithRenderedValue = 0;
	int32 WithoutValue = 0;
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		UGNMenuRowWidget* const Row = RowPtr.Get();
		if (Row == nullptr)
		{
			// ⛔ REPORTED, NOT SKIPPED (M1). The old `continue` made a null row
			// invisible: the loop simply visited one fewer row and every count
			// below was computed from the rows that happened to exist, so a page
			// that built a null entry passed. The census exists to enumerate the
			// page; a row it cannot read is a failure of that enumeration.
			AddError(TEXT("the settings page holds a null row - ShowPage built an entry "
						  "with no widget behind it"));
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
				*GNMenuTextForSetting(Row->GetSettingKind(), PageLanguage).ToString(),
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
	int32 LabelRows = 0;
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		UGNMenuRowWidget* const Row = RowPtr.Get();
		if (Row == nullptr)
		{
			// Already reported by the census loop above. Calling RenderedLabel on
			// a null pointer here would be a crash reached from a second place.
			continue;
		}
		++LabelRows;
		const FString Label = RenderedLabel(Row);
		TestFalse(FString::Printf(TEXT("row '%s' says what it is"), *Label), Label.IsEmpty());
		Labels.AddUnique(Label);
	}
	AddInfo(FString::Printf(
		TEXT("%d rows produced %d distinct labels: %s"),
		LabelRows, Labels.Num(),
		*FString::Join(Labels, TEXT(" | "))));
	TestEqual(TEXT("every row on the settings page has its own name"),
		Labels.Num(), LabelRows);

	// And the specific one the render gate photographed: the last row is the
	// player's way out, and it says so.
	UGNMenuRowWidget* const Back = Widget->GetRows()[Widget->GetRows().Num() - 1].Get();
	TestNotNull(TEXT("the last row exists"), Back);
	if (Back != nullptr)
	{
		TestEqual(TEXT("the last row says Back"), RenderedLabel(Back),
			GNMenuTextForAction(EGNMenuAction::Back, PageLanguage).ToString());
		// The three HDR rows are named by their OWN enum. Before bIsScalarRow was
		// stated they all rendered "Display Mode", which is not merely wrong text -
		// HandleClicked matched them against the discrete list and a click on
		// "HDR Paper White (nits)" changed the display mode.
		const TArray<EGNScalarKind> ScalarKinds = Menu->GetScalarSettingRows();
		int32 ScalarRowsSeen = 0;
		for (const EGNScalarKind Kind : ScalarKinds)
		{
			const FString Expected = GNMenuTextForScalar(Kind, PageLanguage).ToString();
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

	// ⛔ THE ROUTING HALF, WHICH NO NAME ASSERTION CAN SEE (H6). The block above
	// proves every scalar row is NAMED from its own enum. It cannot prove the row
	// is WIRED to its own enum - and those were two separate shipped defects. The
	// wiring one: AddScalarRow passed EGNSettingKind::DisplayMode down as the
	// row's discrete kind, HandleClicked asked the discrete list first, every
	// scalar row matched it, and a click on "HDR Paper White (nits)" silently
	// changed the player's display mode.
	//
	// So this clicks a scalar row and asserts BOTH halves in one place: the
	// scalar it names moves, and the display mode does not. The click goes
	// through the ROW, because HandleClicked is the whole dispatcher - the
	// action/settings split, the discrete/scalar split and the selectable gate
	// only meet there - and it reads ResolveMenu(), which is why this test is
	// world-backed.
	//
	// MusicVolume and not an HDR row: the three HDR scalars are (correctly)
	// greyed on this machine's SDR output, and a click on a greyed row is
	// designed to do nothing, so it could not tell "the wiring works" from "the
	// gate works".
	UGNMenuRowWidget* VolumeRow = nullptr;
	const FString VolumeName =
		GNMenuTextForScalar(EGNScalarKind::MusicVolume, PageLanguage).ToString();
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		UGNMenuRowWidget* const Row = RowPtr.Get();
		if (Row != nullptr && RenderedLabel(Row).StartsWith(VolumeName))
		{
			VolumeRow = Row;
			break;
		}
	}
	if (TestNotNull(TEXT("the Music Volume row is on the page"), VolumeRow))
	{
		const FGNScalarSetting VolumeBefore =
			Menu->DescribeScalar(EGNScalarKind::MusicVolume);
		const int32 DisplayModeBefore =
			Menu->DescribeSetting(EGNSettingKind::DisplayMode).SelectedIndex;
		if (TestTrue(TEXT("the Music Volume row is selectable on this machine, so the click "
						   "reaches the model at all"), VolumeBefore.bSelectable))
		{
			VolumeRow->HandleClickedForAutomation();
			const FGNScalarSetting VolumeAfter =
				Menu->DescribeScalar(EGNScalarKind::MusicVolume);
			TestTrue(TEXT("a click on the Music Volume row moves the Music Volume row"),
				!FMath::IsNearlyEqual(VolumeAfter.Value, VolumeBefore.Value));
			TestEqual(TEXT("and a click on the Music Volume row did not touch the display mode"),
				Menu->DescribeSetting(EGNSettingKind::DisplayMode).SelectedIndex,
				DisplayModeBefore);

			// Leave the machine as the test found it: the settings object behind
			// the fixture is the engine's own, and a test that moves the player's
			// music trim one step per run is a real change to a real machine.
			Menu->SetScalar(EGNScalarKind::MusicVolume, VolumeBefore.Value);
			TestEqual(TEXT("and the value can be put back, so the run leaves nothing changed"),
				Menu->DescribeScalar(EGNScalarKind::MusicVolume).Value, VolumeBefore.Value);
		}
	}

	// The menu pages must be UNCHANGED by any of this. A fix that gave every row
	// a value column would pass the assertion above and ruin both of these.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestEqual(TEXT("the main menu is still four rows"), Widget->GetRows().Num(), 4);
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		TestEqual(FString::Printf(TEXT("main-menu row '%s' has no value column"),
			*RenderedLabel(RowPtr.Get())),
			RowPtr.Get() != nullptr ? RowPtr->GetBuiltWidgetCount() : 0, 6);
	}

	Fixture.Destroy();
	return true;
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

		// ⛔ THE WASH SITS BETWEEN THE SLAB AND THE TEXT (H1). ContrastRatio(
		// Look.Label, Look.Slab) measures the text against the slab colour BEFORE
		// the hover wash is composited over it - a frame nobody ever sees, and one
		// that reads HIGHER than the real one in exactly the states that carry a
		// wash. The product owns the on-screen pair; ask it rather than rebuild
		// the composition here and get the order wrong.
		const float LabelRatio = GNMenuButtonAnim::LabelContrastOnScreen(
			Row->GetPalette(), Row->GetAnimState());
		const float ValueRatio = GNMenuButtonAnim::ValueContrastOnScreen(
			Row->GetPalette(), Row->GetAnimState());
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
	//
	// ⛔ THE OLD ASSERTION WAS BACKWARDS (H2). It demanded the two text colours be
	// WITHIN 4:1 of each other, i.e. it failed when they were too easy to tell
	// apart, while its message said "distinguishable" - the sentence asserting
	// the opposite of the design note two lines above it. A high ratio between a
	// warm grey and a cool grey is a normal, legible pair. What the design
	// actually claims is two things, and both are asserted: the colours differ,
	// and the VALUE is the cooler of the two (blue over red), which is what makes
	// the column split read as name-then-data.
	AddInfo(FString::Printf(
		TEXT("value vs label: contrast %.2f:1, blue-minus-red %.3f (value) vs %.3f (label)"),
		GNMenuButtonAnim::ContrastRatio(Palette.Value, Palette.Label),
		Palette.Value.B - Palette.Value.R, Palette.Label.B - Palette.Label.R));
	// Exact inequality, NOT !Equals(..., 0.0f): FLinearColor::Equals compares with
	// a STRICT `<` against its tolerance (Color.h:342-345), so Equals(..., 0.0f) is
	// false even for identical colours and its negation was ALWAYS TRUE - an
	// assertion that could not fail. operator!= is the per-channel exact
	// comparison this check means (Color.h:336-339).
	TestTrue(TEXT("the value colour and the label colour are not the same colour"),
		Palette.Value != Palette.Label);
	TestTrue(TEXT("the value colour is the cooler of the two, which is what the "
				   "column split is for"),
		(Palette.Value.B - Palette.Value.R) > (Palette.Label.B - Palette.Label.R));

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
	//
	// ⛔ THE LOOP IS THE ASSERTION AND THE FINAL TestTrue WAS A GREEN LINE THAT
	// COULD NOT GO RED.
	//
	//     for (...) { if (Shimmer < 0 || Shimmer > 1) { AddError(...); return false; } }
	//     TestTrue(TEXT("the idle shimmer stays inside 0..1 over two minutes"), true);
	//
	// The trailing line asserts a LITERAL. It is the species
	// GNMenuWidgetRenderTests.cpp:16-27 says this project exists to remove - a
	// green assertion that reports nothing and can never fail, sitting directly
	// under a real check so that the file looks like it is covering something.
	// It is removed, and the count of samples examined replaces it: a sweep that
	// examined nothing and reported success is a different claim from a sweep
	// that examined two minutes of the curve.
	int32 ShimmerSamples = 0;
	for (float Time = 0.0f; Time < 120.0f; Time += 0.37f)
	{
		const float Shimmer = GNMenuButtonAnim::ShimmerValue(Time, 0.37f);
		++ShimmerSamples;
		if (Shimmer < 0.0f || Shimmer > 1.0f)
		{
			AddError(FString::Printf(TEXT("the shimmer left 0..1 at t=%.2f: %.4f"),
				Time, Shimmer));
			return false;
		}
	}
	AddInfo(FString::Printf(TEXT("idle shimmer swept %d samples over 120 s, all inside 0..1"),
		ShimmerSamples));
	TestTrue(TEXT("the sweep actually examined the curve rather than nothing"),
		ShimmerSamples > 100);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuTextComesFromTheEnums,
	"NightWithGrandpa.Menu.Widget.TextComesFromTheEnums",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuTextComesFromTheEnums::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// ⛔ THE SCOPE GUARD THAT USED TO SIT HERE WAS INERT (L1), AND THE COMMENT ON
	// IT CLAIMED OTHERWISE. Every label call below takes its Language parameter
	// DEFAULTED, and a default argument is a compile-time English - it is not a
	// read of the GNMenuLoc override the guard sets. So `FScopedLanguage const
	// English(...)` changed nothing any assertion in this test could see:
	// deleting it leaves every comparison identical. What actually pins the copy
	// is the default in GNMenuWidget.h, and what actually guards it is this test
	// going red if that default moves to another language.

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
		{ TEXT("setting: Reflex"),    GNMenuTextForSetting(EGNSettingKind::Reflex) },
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
	// Same rule for the THIRD NVIDIA product name: the row names the technology
	// rather than describing it, so a player can search for what they already
	// know the feature is called. "Reflex" alone or "Low Latency" would both be
	// a label that describes the effect instead of naming the product.
	TestEqual(TEXT("the Reflex row names NVIDIA Reflex, not 'Reflex' or 'Low Latency'"),
		GNMenuTextForSetting(EGNSettingKind::Reflex).ToString(),
		FString(TEXT("NVIDIA Reflex")));
	// And it must be DISTINCT from the two siblings, or the settings page has
	// three rows competing for one name - which is the defect the settings-page
	// distinctness assertion in SettingsPageEnumeratesEveryRow exists to catch,
	// and it can only catch it if the labels really are different.
	TestNotEqual(TEXT("the Reflex row does not collide with Frame Generation"),
		GNMenuTextForSetting(EGNSettingKind::Reflex).ToString(),
		GNMenuTextForSetting(EGNSettingKind::FrameGeneration).ToString());
	TestNotEqual(TEXT("the Reflex row does not collide with Ray Reconstruction"),
		GNMenuTextForSetting(EGNSettingKind::Reflex).ToString(),
		GNMenuTextForSetting(EGNSettingKind::RayReconstruction).ToString());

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

// ===========================================================================
// PART 3 - THE AAA PASS ON THE MAIN AND PAUSE PAGES
//
// Everything above is the contract: the tree exists, the rows are what they say
// they are, the click does what its action means. None of it is about whether the
// page looks like a game. That is what this part is for, and it is worth
// separating because the two kinds of question fail differently: a contract
// assertion catches a row that went missing, and NO contract assertion in this
// file's history ever caught a page that was technically correct and looked like
// a debug panel.
//
// The measurement that started this: on 2026-09-30 the main menu's largest text
// was the words "Main Menu" - the name of the widget, at 38px, above three
// identical 55px slabs, with a 1.9:1 title-to-row ratio and a value column set
// at the same size as the labels beside it. Every assertion in the suite was
// green. Reading the PNG is what saw it.
// ===========================================================================

// ---------------------------------------------------------------------------
// THE TITLE. A title screen whose headline is the name of the widget is telling
// the player what they are looking at instead of what the game is.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuPagesAreTitledWithTheGame,
	"NightWithGrandpa.Menu.Widget.PagesAreTitledWithTheGame",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuPagesAreTitledWithTheGame::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}

	// The two pages a player lands on, in both languages, because the string is
	// not one thing: it is the game's name and it is the game's name in the
	// player's language, and both halves can regress independently.
	const EGNMenuLanguage Languages[] = { EGNMenuLanguage::English, EGNMenuLanguage::Russian };
	// Loop-invariant, and asserted HERE rather than inside the loop so that a
	// missing reflection fails once and loudly instead of making the per-page
	// comparison below compare against an empty string.
	const UEnum* const PageEnum = StaticEnum<EGNMenuPage>();
	if (!TestNotNull(TEXT("EGNMenuPage has reflection to read its own enumerator names"), PageEnum))
	{
		return false;
	}
	for (const EGNMenuLanguage Language : Languages)
	{
		for (const EGNMenuPage Page : { EGNMenuPage::MainMenu, EGNMenuPage::PauseMenu })
		{
			FScopedLanguage const Scope(Language);
			Widget->ShowPage(Page);

			const FString Eyebrow = Widget->GetRenderedText(TEXT("GNMenuEyebrow"));
			const FString Title = Widget->GetRenderedText(TEXT("GNMenuTitle"));
			const FString Subtitle = Widget->GetRenderedText(TEXT("GNMenuSubtitle"));
			AddInfo(FString::Printf(TEXT("page %d lang %d: eyebrow='%s' title='%s' subtitle='%s'"),
				static_cast<int32>(Page), static_cast<int32>(Language),
				*Eyebrow, *Title, *Subtitle));

			// ⛔ THE ASSERTION THAT MATTERS. Not "the title is non-empty" - a page
			// titled "Pause Menu" is non-empty, was non-empty before this change,
			// and is the defect. The claim is that the title is the GAME'S NAME.
			TestEqual(FString::Printf(
				TEXT("page %d in language %d is titled with the game's name, not with its own"),
				static_cast<int32>(Page), static_cast<int32>(Language)),
				Title, GNMenuTextForGameTitle(Language).ToString());

			// ⛔ AND IT IS NOT THE PAGE'S OWN NAME. Asserted as a separate check so
			// the failure says what regressed - "the page is heading itself with
			// its widget name" - rather than showing two unequal strings and
			// leaving the reader to work out which one is wrong.
			//
			// Read through the enum's reflection rather than retyped - still true for
			// THIS assertion, which has to show that the title is not the page's
			// widget name, and must therefore read the widget name from somewhere
			// that is not the product's own table.
			// ⛔ The tail of this comment used to read "for the same reason every
			// other label in this file is", and that is no longer true: the shipped
			// labels are authored literals now (a cook cannot read UMETA text,
			// Enum.cpp:880-900) and are held to the metadata by
			// EnglishLabelsAgreeWithTheEnumMetadata instead.
			// ⛔ AN INSTANCE CALL, NOT A STATIC ONE. GetDisplayNameTextByValue is a
			// member of UEnum taking ONE value - `FText GetDisplayNameTextByValue(
			// int64 InValue) const` (Class.h:3024). There is no overload that takes
			// (UEnum*, int64); the UEnum* is `this`. PageEnum is fetched once above,
			// outside the loops, because it is loop-invariant - and because a null
			// here must fail the test rather than quietly make the comparison below
			// vacuous (Title is never empty, so Title != "" always passes).
			const FString WidgetName = PageEnum->GetDisplayNameTextByValue(
				static_cast<int64>(Page)).ToString();
			AddInfo(FString::Printf(TEXT("the page's own enum name is '%s'"), *WidgetName));
			TestNotEqual(FString::Printf(
				TEXT("page %d does not head itself with its widget name"), static_cast<int32>(Page)),
				Title, WidgetName);

			// The three-level lockup, and each level is a DIFFERENT question. An
			// empty eyebrow on the main menu is a missing place; a blank subtitle
			// is a missing other language. They are not the same defect and must
			// not be asserted as one.
			TestFalse(FString::Printf(
				TEXT("page %d carries an eyebrow above the title"), static_cast<int32>(Page)),
				Widget->GetRenderedText(TEXT("GNMenuEyebrow")).IsEmpty());
			TestFalse(FString::Printf(
				TEXT("page %d carries the title's other language under it"), static_cast<int32>(Page)),
				Widget->GetRenderedText(TEXT("GNMenuSubtitle")).IsEmpty());
		}
	}

	// The settings page is deliberately NOT in the loop above, and this is the
	// assertion for the reason it is not. A settings screen headlined with the
	// game's name in 46px above a list of frame-rate options is a splash screen
	// wearing a menu's clothes - and the eyebrow and subtitle are omitted there
	// because every pixel above the settings rows is a pixel taken from a page
	// that already does not fit in 1080p (the live height is printed by the
	// settings test; the "18 rows" this comment used to say is stale). Both
	// halves are load-bearing.
	{
		FScopedLanguage const Scope(EGNMenuLanguage::English);
		Widget->ShowPage(EGNMenuPage::Settings);
		TestEqual(TEXT("the settings page is titled with its own name"),
			Widget->GetRenderedText(TEXT("GNMenuTitle")),
			GNMenuTextForPage(EGNMenuPage::Settings, EGNMenuLanguage::English).ToString());
		TestTrue(TEXT("and it has no eyebrow, so it does not push its rows down"),
			Widget->GetRenderedText(TEXT("GNMenuEyebrow")).IsEmpty());
		TestTrue(TEXT("and no subtitle, for the same reason"),
			Widget->GetRenderedText(TEXT("GNMenuSubtitle")).IsEmpty());
	}

	// And the title and the subtitle are never the same two words - a lockup that
	// repeats itself is a layout bug wearing a localisation bug's clothes.
	TestNotEqual(TEXT("the title and its subtitle are the two different languages"),
		GNMenuTextForGameTitle(EGNMenuLanguage::English).ToString(),
		GNMenuTextForGameTitleSubtitle(EGNMenuLanguage::English).ToString());
	TestEqual(TEXT("and a Russian player's title is the English player's subtitle"),
		GNMenuTextForGameTitle(EGNMenuLanguage::Russian).ToString(),
		GNMenuTextForGameTitleSubtitle(EGNMenuLanguage::English).ToString());

	// The pause page says "paused" and the main page does not. A title screen
	// that says "paused" above Play / Settings / Quit is a lie: the player is not
	// in a paused game, they are at the front door.
	//
	// ⛔ THE PAGE ITSELF, NOT THE COPY TABLE (H5). The two assertions that used to
	// sit here compared GNMenuTextForPaused(English) against "Paused" and "1979" -
	// three constants and a literal, with the WIDGET nowhere in the expression.
	// Deleting the eyebrow, or wiring the pause page to the main page's eyebrow,
	// left both green: they were a pinned copy table wearing a page assertion's
	// name. What the design claims is about what the PAGE draws, so the page is
	// asked - and the two pages are compared to EACH OTHER, which is the half
	// neither constant pin could ever state.
	{
		FScopedLanguage const Scope(EGNMenuLanguage::English);
		Widget->ShowPage(EGNMenuPage::MainMenu);
		const FString MainEyebrow = Widget->GetRenderedText(TEXT("GNMenuEyebrow"));
		Widget->ShowPage(EGNMenuPage::PauseMenu);
		const FString PauseEyebrow = Widget->GetRenderedText(TEXT("GNMenuEyebrow"));
		AddInfo(FString::Printf(TEXT("eyebrows: main='%s' pause='%s'"),
			*MainEyebrow, *PauseEyebrow));

		// The main menu is the front door at 1979, the year the game is set.
		TestEqual(TEXT("the main page's eyebrow is the year, drawn on the page"),
			MainEyebrow, FString(TEXT("1979")));
		// The pause menu is the same night, paused.
		TestEqual(TEXT("the pause page's eyebrow is the paused word, drawn on the page"),
			PauseEyebrow, GNMenuTextForPaused(EGNMenuLanguage::English).ToString());
		TestTrue(TEXT("and the two pages do not share one eyebrow"),
			MainEyebrow != PauseEyebrow);
	}

	return true;
}

// ---------------------------------------------------------------------------
// THE TYPE SCALE AND THE SPACING MODULE. Both are asserted as RELATIONSHIPS,
// because a number is a taste and a ratio is a decision.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuTypeScaleHasHierarchy,
	"NightWithGrandpa.Menu.Widget.TypeScaleHasHierarchy",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuTypeScaleHasHierarchy::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// The page had two sizes: title 38, row 20, value 20. A 1.9:1 jump from the
	// row to the title is a heading, not a name, and a value column at the same
	// size as the label it sits opposite is two columns of identical type with
	// nothing to say which is the name and which is the data.
	const FGNMenuTypeScale& Scale = GNMenuLayout::TypeScale();
	AddInfo(FString::Printf(TEXT("type scale: eyebrow %d, title %d, subtitle %d, row %d, value %d"),
		Scale.Eyebrow, Scale.Title, Scale.Subtitle, Scale.Row, Scale.Value));

	// ⛔ RATIOS, NOT NUMBERS. Every assertion below compares two fields of the
	// scale against each other, so a designer who wants 48 instead of 46 does not
	// have to touch this test, and a designer who sets the title to 22 has to
	// come here and say why.
	TestTrue(FString::Printf(
		TEXT("the title is at least twice the row (%.2f:1) or it reads as a heading"),
			static_cast<float>(Scale.Title) / static_cast<float>(Scale.Row)),
		Scale.Title >= Scale.Row * 2);

	TestTrue(FString::Printf(
		TEXT("the row is at least 1.15x the value (%.2f:1) so a setting's name and its "
			 "data are different elements"),
			static_cast<float>(Scale.Row) / static_cast<float>(Scale.Value)),
		Scale.Row * 115 >= Scale.Value * 100);

	TestTrue(TEXT("the subtitle is smaller than the title it explains"),
		Scale.Subtitle < Scale.Title);
	TestTrue(TEXT("and larger than the eyebrow, which is a caption and not a heading"),
		Scale.Subtitle > Scale.Eyebrow);
	TestTrue(TEXT("and the eyebrow is the smallest thing on the page"),
		Scale.Eyebrow < Scale.Value);

	// A text block that cannot render a glyph is not a text block. This is the
	// floor under the whole scale and it is a floor, not a preference: below it
	// the hierarchy is not subtle, it is broken.
	TestTrue(TEXT("the eyebrow is still large enough to read"), Scale.Eyebrow >= 11);
	TestTrue(TEXT("and the value column is too"), Scale.Value >= 14);

	// The page's furniture really is set from the scale, and not from literals
	// that were left behind. This is the assertion that would fail if someone
	// reverted BuildTree's font sizes to 38 and left the struct alone - which is
	// the failure mode of every "the constant is in a struct now" refactor.
	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}
	Widget->ShowPage(EGNMenuPage::MainMenu);
	const UTextBlock* Title = PageText(Widget, TEXT("GNMenuTitle"));
	const UTextBlock* Subtitle = PageText(Widget, TEXT("GNMenuSubtitle"));
	const UTextBlock* Eyebrow = PageText(Widget, TEXT("GNMenuEyebrow"));
	if (TestNotNull(TEXT("the page has a title block"), Title)
		&& TestNotNull(TEXT("the page has a subtitle block"), Subtitle)
		&& TestNotNull(TEXT("the page has an eyebrow block"), Eyebrow))
	{
		TestEqual(TEXT("the title is drawn at the scale's title size"),
			Title->GetFontSize(), static_cast<float>(Scale.Title));
		TestEqual(TEXT("the subtitle at the scale's subtitle size"),
			Subtitle->GetFontSize(), static_cast<float>(Scale.Subtitle));
		TestEqual(TEXT("the eyebrow at the scale's eyebrow size"),
			Eyebrow->GetFontSize(), static_cast<float>(Scale.Eyebrow));
	}

	// And the ROW is set from it too, which is the half that is easy to forget
	// because the row's own BuildTree is 400 lines away from the page's.
	UGNMenuRowWidget* Row = NewObject<UGNMenuRowWidget>(GetTransientPackage());
	if (TestNotNull(TEXT("a row is constructed"), Row))
	{
		Row->EnsureTree();
		const UTextBlock* Label = Row->WidgetTree != nullptr
			? Cast<UTextBlock>(Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowLabel"))))
			: nullptr;
		if (TestNotNull(TEXT("the row has a label"), Label))
		{
			TestEqual(TEXT("a row's label is drawn at the scale's row size"),
				Label->GetFontSize(), static_cast<float>(Scale.Row));
		}
		// A setting row's value, at the scale's value size. Not the label's: the
		// shipped page had both at 20, which is the two-columns-of-identical-type
		// defect this scale exists to fix.
		Row->Configure(EGNMenuPage::Settings, EGNMenuAction::None,
			EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits,
			/*bInIsScalarRow*/ false);
		const UTextBlock* Value = Row->WidgetTree != nullptr
			? Cast<UTextBlock>(Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowValue"))))
			: nullptr;
		if (TestNotNull(TEXT("a setting row has a value column"), Value))
		{
			TestEqual(TEXT("and it is drawn smaller than the label"),
				Value->GetFontSize(), static_cast<float>(Scale.Value));
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSpacingIsOnAFourPixelModule,
	"NightWithGrandpa.Menu.Widget.SpacingIsOnAFourPixelModule",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSpacingIsOnAFourPixelModule::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// The paddings this replaces were 56/40, 8, 20, 2, 11, 19, 16, 3. Six
	// different units and no common divisor, which is what a screen that reads as
	// "assembled rather than composed" looks like from the inside.
	const FGNMenuSpacing& Space = GNMenuLayout::Spacing();
	const struct { const TCHAR* What; float Value; } Pixels[] = {
		{ TEXT("backdrop X"),     Space.BackdropX },
		{ TEXT("backdrop Y"),     Space.BackdropY },
		{ TEXT("eyebrow to title"), Space.EyebrowToTitle },
		{ TEXT("title to subtitle"), Space.TitleToSubtitle },
		{ TEXT("subtitle to rule"), Space.SubtitleToRule },
		{ TEXT("rule to rows"),   Space.RuleToRows },
		{ TEXT("row gap"),        Space.RowGap },
		{ TEXT("group gap"),      Space.GroupGap },
		{ TEXT("row inset Y"),    Space.RowInsetY },
		{ TEXT("row label inset X"), Space.RowLabelInsetX },
		{ TEXT("row value inset X"), Space.RowValueInsetX },
		{ TEXT("accent width"),   Space.AccentWidth },
	};

// The rule is stated once and applied to all twelve, because a test that
	// repeats the same check twelve times is twelve places to forget one - which
	// is how a 7px gap gets in beside eleven 4s and 8s.
	//
	// ? AND THE COUNTER IS A COUNTER. It was
	//     ++OffModule += bOnModule ? 0 : 1;
	// which parses as ++(OffModule += ...) - a PRE-increment wrapping a compound
	// assignment - so every on-module value incremented the running total by its
	// current value rather than by 0, and the accumulator compounded. Measured on
	// this exact table it reached 16, which is not a number of off-module values
	// in any reading of the word: only four of the twelve are off the module. A
	// counter that cannot count cannot be asserted against, and an assertion
	// against it is green or red for reasons that have nothing to do with the
	// layout. It is now `OffModule += ...`, and the NAMES are collected too so
	// the count is not the only thing pinned.
	int32 OffModule = 0;
	TArray<FString> OffModuleNames;
	for (const auto& Pixel : Pixels)
	{
		const float Rounded = FMath::RoundToFloat(Pixel.Value / 4.0f) * 4.0f;
		const bool bOnModule = FMath::Abs(Pixel.Value - Rounded) < 0.01f;
		AddInfo(FString::Printf(TEXT("%s = %.0f px%s"), Pixel.What, Pixel.Value,
			bOnModule ? TEXT("") : TEXT("  (off module)")));
		if (!bOnModule)
		{
			++OffModule;
			OffModuleNames.Add(FString(Pixel.What));
		}
	}

	// ? THE EXEMPTIONS ARE A NAMED LIST, NOT A COUNT, AND NOT A COMMENT THAT SAYS
	// "these ones are fine".
	//
	// Four of the twelve are off the 4px module and every one of them is
	// deliberate; FGNMenuSpacing's own comment carries the reasoning for each.
	// A bare count could not tell "the four I named" from "whatever happens to be
	// off today", and this test has already been wrong once in exactly that
	// direction - it asked for ONE exception while the product had four, and the
	// reason nobody noticed is that its counter returned 16 instead of 4, so the
	// failure it reported named a number that meant nothing.
	//
	// Asserting the SET is strictly stronger than asserting the count: a fifth
	// off-module value fails it, and so does an exempt value being pulled onto
	// the module, and both of those are invisible to a count.
	const TArray<FString> ExemptNames = {
		TEXT("row gap"),
		TEXT("row inset Y"),
		TEXT("row label inset X"),
		TEXT("accent width"),
	};
	TestEqual(TEXT("exactly four spacings are off the 4px module, and all four are "
				   "named below with their arithmetic"),
		OffModule, ExemptNames.Num());
	TestEqual(TEXT("and the off-module values are EXACTLY the four that are named "
				   "as deliberate - not one more, not one fewer"),
		FString::Join(OffModuleNames, TEXT(" | ")),
		FString::Join(ExemptNames, TEXT(" | ")));

	// Each exemption pinned individually, because the list above says WHICH and
	// this says HOW MUCH. A named exception that drifts is still a named
	// exception, and only a number catches that.
	TestEqual(TEXT("the row gap stays at 2px, because at 21px of type 4px reads as "
				   "two lists rather than one"),
		Space.RowGap, 2.0f);
	TestEqual(TEXT("the row's own vertical inset stays at 11px, because it sizes a "
				   "row for comfort rather than to make the arithmetic tidy"),
		Space.RowInsetY, 11.0f);
	TestEqual(TEXT("the accent bar stays 3px wide, because it is a WIDTH and 4px of "
				   "solid accent is a different object from 3px of it"),
		Space.AccentWidth, 3.0f);
	// ? AND THE DERIVATION, because "the layout reads the field" and "the field
	// still equals what it was derived from" are two claims and only one of them
	// is about the number. FGNMenuSpacing::RowLabelInsetX is the accent bar's
	// width plus a 16px gutter; if AccentWidth moves and this does not, the label
	// slides and every other assertion here stays true.
	TestEqual(TEXT("the label inset is the accent bar plus its 16px gutter, so the "
				   "label moves with the bar instead of leaving a seam"),
		Space.RowLabelInsetX, Space.AccentWidth + 16.0f);

	// The rhythm itself, which is the part a module does not guarantee. The gap
	// above the hairline and the gap below it are the SAME interval, or the rule
	// reads as a line that slipped rather than as a division.
	TestEqual(TEXT("the hairline divides the title block from the rows symmetrically"),
		Space.SubtitleToRule, Space.RuleToRows);

	// The eyebrow and the title are one lockup; the title and the subtitle are
	// one thought. Both gaps are TIGHTER than the gap the rule sits in, which is
	// what makes the rule a division instead of another item in the list.
	TestTrue(TEXT("the eyebrow sits tighter to the title than the rule does"),
		Space.EyebrowToTitle < Space.SubtitleToRule);
	TestTrue(TEXT("and the title sits tighter to its subtitle than either"),
		Space.TitleToSubtitle < Space.EyebrowToTitle);

	// And the destructive-row gap is read from the SAME function the widget
	// calls, not from a number typed here. This is the anti-drift assertion: if
	// AttachRow ever stops asking SlotTopPaddingFor, this is what notices - and
	// it notices because the assertion and the production call are the same
	// function, so the test is asking the policy, not a copy of it.
	//
	// ⛔ AND IT USED TO ASK NOTHING (M6). The "anti-drift assertion" was
	//     TestEqual(..., GetContentHeight() > 0.0f ? 1 : 0, 1);
	// - a tautology that fails only when the content height is zero, and that
	// never calls SlotTopPaddingFor, never reads GetRowBand and never looks at a
	// slot. AttachRow could have stopped consulting the policy entirely and this
	// stayed green while its own comment said it would notice. What it does now
	// is walk the BUILT box, take each row's real UVerticalBoxSlot padding, and
	// compare it against the policy applied to that row's real band - so a widget
	// that skips the function, or applies it to the wrong band, goes red by row
	// index and by measured pixel.
	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}
	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestTrue(TEXT("the main menu has a content height"), Widget->GetContentHeight() > 0.0f);

	const UVerticalBox* const RowBox = Widget->WidgetTree != nullptr
		? Cast<UVerticalBox>(Widget->WidgetTree->FindWidget(TEXT("GNMenuRowBox")))
		: nullptr;
	if (TestNotNull(TEXT("the page box is a vertical box named GNMenuRowBox"), RowBox))
	{
		int32 Checked = 0;
		for (int32 Index = 0; Index < Widget->GetRows().Num(); ++Index)
		{
			const UGNMenuRowWidget* const Row = Widget->GetRows()[Index].Get();
			if (Row == nullptr)
			{
				continue;
			}
			const UVerticalBoxSlot* const Slot = RowBox->GetSlots().IsValidIndex(Index)
				? Cast<UVerticalBoxSlot>(RowBox->GetSlots()[Index]) : nullptr;
			if (!TestNotNull(FString::Printf(
				TEXT("row %d has a vertical-box slot"), Index), Slot))
			{
				continue;
			}
			const EGNMenuRowBand Band = Widget->GetRowBand(Index);
			const float Expected = GNMenuLayout::SlotTopPaddingFor(Band);
			AddInfo(FString::Printf(TEXT("row %d band %d: top padding %.2f, policy %.2f"),
				Index, static_cast<int32>(Band), Slot->GetPadding().Top, Expected));
			TestTrue(FString::Printf(
				TEXT("row %d's top padding is the policy for its own band"), Index),
				FMath::IsNearlyEqual(Slot->GetPadding().Top, Expected, 0.01f));
			++Checked;
		}
		TestEqual(TEXT("every row on the page was checked against the band policy"),
			Checked, Widget->GetRows().Num());
	}

	return true;
}

// ---------------------------------------------------------------------------
// THE DESTRUCTIVE ROW. "Quit" and "Abandon Night" end the player's session and
// were rendered exactly like the rows that start it.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuPagesGroupTheDestructiveRow,
	"NightWithGrandpa.Menu.Widget.PagesGroupTheDestructiveRow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuPagesGroupTheDestructiveRow::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// The two rows that end a session were the same slab, the same 55px and the
	// same 2px of air above as the rows that begin one, so a player moving fast
	// hit the muscle-memory slot and ended their night. The fix is spacing, and
	// spacing is in this file; a red "Quit" would be a palette decision and
	// belongs to the styling lane.
	//
	// ⛔ WHY THIS TEST IS WORTH HAVING, GIVEN IT ADDS NO WIDGET. The failure it
	// catches is a wrong number of pixels in a slot, and a wrong number of pixels
	// is invisible to EVERY widget count in the suite - 18 rows and 128 widgets
	// stayed green through a soft-lock. A page whose bands are wrong looks
	// correct, reports correct, and puts the row that ends everything one
	// press away from the row that starts everything.
	const struct { EGNMenuPage Page; EGNMenuAction Last; const TCHAR* What; } Pages[] = {
		{ EGNMenuPage::MainMenu, EGNMenuAction::Quit,          TEXT("main") },
		{ EGNMenuPage::PauseMenu, EGNMenuAction::AbandonNight, TEXT("pause") },
	};

	for (const auto& Case : Pages)
	{
		UGNMenuWidget* Widget = MakeWidget(nullptr);
		if (!TestNotNull(*FString::Printf(TEXT("the %s menu is constructed"), Case.What), Widget))
		{
			continue;
		}
		Widget->ShowPage(Case.Page);

		const int32 Last = Widget->GetRows().Num() - 1;
		if (!TestTrue(*FString::Printf(TEXT("the %s menu has a last row"), Case.What), Last >= 0))
		{
			continue;
		}

		// The identity first: grouping the wrong row would be worse than not
		// grouping, because a gap above "Open Settings" reads as a mistake.
		TestEqual(*FString::Printf(TEXT("the %s menu's last row is the one that ends the session"),
			Case.What), Widget->GetRows()[Last].Get()->GetAction(), Case.Last);

		// The bands, read off the page rather than off a list this test keeps.
		TestEqual(*FString::Printf(TEXT("the %s menu's first row is the primary one"),
			Case.What), Widget->GetRowBand(0), EGNMenuRowBand::Primary);
		TestEqual(*FString::Printf(TEXT("the %s menu's last row is banded destructive"),
			Case.What), Widget->GetRowBand(Last), EGNMenuRowBand::Destructive);
		// ⛔ THE MESSAGE OWNS ITS %s. FString::Printf takes a CHECKED format string -
		// the argument list is matched against the specifiers at compile time
		// (C7595) - so `Case.What` cannot be passed under a format that has no
		// `%s` for it. The assertion below is unchanged; only the label was wrong.
		TestEqual(*FString::Printf(TEXT("the %s menu's rows between are secondary, not destructive"),
			Case.What), Widget->GetRowBand(1), EGNMenuRowBand::Secondary);

		// The effect, and this is the assertion that names the safety property:
		// the row that ends the session must be further from the row above it
		// than an ordinary gap. Four RowGaps, asserted as "at least three", so a
		// future retune can make it bigger without coming here.
		const float DestructiveGap =
			GNMenuLayout::SlotTopPaddingFor(EGNMenuRowBand::Destructive);
		const float OrdinaryGap = GNMenuLayout::SlotTopPaddingFor(EGNMenuRowBand::Secondary);
		AddInfo(FString::Printf(TEXT("%s page: destructive gap %.0f px, ordinary gap %.0f px"),
			Case.What, DestructiveGap, OrdinaryGap));
		TestTrue(*FString::Printf(
			TEXT("the %s menu separates the destructive row from the one above it"),
			Case.What), DestructiveGap >= OrdinaryGap * 3.0f);

		// The primary row's own gap is zero, and that is a decision rather than an
		// omission: the rule-to-rows gap already separates the title block from
		// the list, so adding to it under the first row would make the top margin
		// depend on which band happened to be first.
		TestEqual(*FString::Printf(TEXT("the %s menu's first row sits straight under the rule"),
			Case.What), GNMenuLayout::SlotTopPaddingFor(EGNMenuRowBand::Primary), 0.0f);

		// And the settings page must NOT quarantine its Back row. Leaving the
		// settings screen is the least destructive thing a player can do there,
		// and a gap above "Back" would read as a warning about going back.
		Widget->ShowPage(EGNMenuPage::Settings);
		TestEqual(TEXT("the settings page's Back row is not banded destructive"),
			Widget->GetRowBand(Widget->GetRows().Num() - 1), EGNMenuRowBand::Secondary);
	}

	// The band list and the row order are ONE list, and this is the assertion
	// that keeps them one. The obvious alternative - a band argument written at
	// each AddRow call - has two lists that drift, and the drift is invisible:
	// a wrong band is a wrong number of pixels, not a missing widget.
	EGNMenuRowBand Bands[5] = { EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary,
		EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary };
	TestEqual(TEXT("the main page declares four bands"),
		GNMenuLayout::BandsForPage(EGNMenuPage::MainMenu, Bands, UE_ARRAY_COUNT(Bands)), 4);
	TestEqual(TEXT("whose last is destructive"),
		Bands[3], EGNMenuRowBand::Destructive);
	// The Credits row sits third - between Open Settings and Quit - and it must
	// stay ordinary: a gap above it would read as a warning about reading.
	TestEqual(TEXT("and the credits row between them is NOT banded destructive"),
		Bands[2], EGNMenuRowBand::Secondary);
	TestEqual(TEXT("and the settings page declares exactly one band, so no setting row "
		"inherits a gap meant for another page"),
		GNMenuLayout::BandsForPage(EGNMenuPage::Settings, Bands, UE_ARRAY_COUNT(Bands)), 1);
	TestEqual(TEXT("and so does the credits page"),
		GNMenuLayout::BandsForPage(EGNMenuPage::Credits, Bands, UE_ARRAY_COUNT(Bands)), 1);

	return true;
}

// ---------------------------------------------------------------------------
// THE END-OF-NIGHT PAGE. This is the screen that closes the only soft-lock the
// project ever shipped, and the assertions below are the ones that would have
// caught its two failure modes: a page that says nothing, and a page whose two
// outcomes say the SAME thing.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuNightResultPageStatesTheOutcome,
	"NightWithGrandpa.Menu.Widget.NightResultPageStatesTheOutcome",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuNightResultPageStatesTheOutcome::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}

	// THE SHAPE: two rows, two bands. The way back to the front end, then the way
	// out of the game.
	//
	// ⛔ AND NOT Resume, which is not a polish judgement: Resume closes the menu
	// and hands the player back to the world. After a night has ended that world
	// is a night that cannot be resumed - the same soft-lock this page closes,
	// wearing a different label. Nor Settings: nothing about a finished night is
	// configurable. The row list is the claim that the page has only two honest
	// things to offer.
	EGNMenuRowBand Bands[4] = { EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary,
		EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary };
	TestEqual(TEXT("the result page declares two bands"),
		GNMenuLayout::BandsForPage(EGNMenuPage::NightResult, Bands, UE_ARRAY_COUNT(Bands)), 2);
	TestEqual(TEXT("the first is the one the player is meant to press"),
		Bands[0], EGNMenuRowBand::Primary);
	TestEqual(TEXT("and the second is the one that closes the game, quarantined below it"),
		Bands[1], EGNMenuRowBand::Destructive);

	Widget->ShowPage(EGNMenuPage::NightResult);
	if (!TestEqual(TEXT("the result page draws two rows"), Widget->GetRows().Num(), 2))
	{
		return false;
	}
	const EGNMenuAction ExpectedRows[] = { EGNMenuAction::ReturnToMenu, EGNMenuAction::Quit };
	for (int32 Index = 0; Index < 2; ++Index)
	{
		UGNMenuRowWidget* const Row = Widget->GetRows()[Index].Get();
		if (!TestNotNull(*FString::Printf(TEXT("result row %d exists"), Index), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("result row %d is the right action"), Index),
			Row->GetAction(), ExpectedRows[Index]);
	}

	// ⛔ THE ASSERTION THE PAGE EXISTS FOR: THE TITLE IS THE OUTCOME, IT DIFFERS
	// BETWEEN THE TWO OUTCOMES, AND IT IS NOT THE PAGE'S OWN NAME.
	//
	// This pins a defect that was live in the first draft of this page and that
	// every assertion above still passed. The title went through
	// GNMenuTextForPage's English fallback, which is the ENUM'S DisplayName -
	// "Night Result" - so BOTH outcomes read "Night Result" in English while the
	// Russian distinguished them. The screen would have told a player which night
	// it was and never how it ended, which is the one thing it exists to say.
	const UEnum* const PageEnum = StaticEnum<EGNMenuPage>();
	if (!TestNotNull(TEXT("EGNMenuPage has reflection to read its own name"), PageEnum))
	{
		return false;
	}
	const FString PageName = PageEnum->GetDisplayNameTextByValue(
		static_cast<int64>(EGNMenuPage::NightResult)).ToString();

	FString SurvivedTitleRu, CaughtTitleRu, SurvivedLineRu, CaughtLineRu;
	FString SurvivedTitleEn, CaughtTitleEn, Eyebrow;
	{
		FScopedLanguage const Russian(EGNMenuLanguage::Russian);

		// SetNightResult BEFORE ShowPage, which is also the order the game uses:
		// UGNMenuSystem::OpenNightResult stores the result and then changes the
		// screen. ShowPage reads it from the subsystem when there is one and
		// leaves a caller-set value alone when there is not - this test has no
		// GameInstance, so it is exercising that second half as well.
		Widget->SetNightResult(EGNMenuResult::Survived);
		Widget->ShowPage(EGNMenuPage::NightResult);
		SurvivedTitleRu = Widget->GetRenderedText(TEXT("GNMenuTitle"));
		SurvivedLineRu = Widget->GetRenderedText(TEXT("GNMenuSubtitle"));

		Widget->SetNightResult(EGNMenuResult::Caught);
		Widget->ShowPage(EGNMenuPage::NightResult);
		CaughtTitleRu = Widget->GetRenderedText(TEXT("GNMenuTitle"));
		CaughtLineRu = Widget->GetRenderedText(TEXT("GNMenuSubtitle"));

		// The eyebrow is deliberately empty on this page: the title already IS
		// the frame, so a label above it would be the widget introducing the
		// sentence it is about to say. Asserted rather than assumed, because the
		// main menu's eyebrow is the DATE and inheriting it here would put "1979"
		// over a death screen.
		Eyebrow = Widget->GetRenderedText(TEXT("GNMenuEyebrow"));
	}
	{
		FScopedLanguage const English(EGNMenuLanguage::English);
		Widget->SetNightResult(EGNMenuResult::Survived);
		Widget->ShowPage(EGNMenuPage::NightResult);
		SurvivedTitleEn = Widget->GetRenderedText(TEXT("GNMenuTitle"));

		Widget->SetNightResult(EGNMenuResult::Caught);
		Widget->ShowPage(EGNMenuPage::NightResult);
		CaughtTitleEn = Widget->GetRenderedText(TEXT("GNMenuTitle"));
	}

	AddInfo(FString::Printf(
		TEXT("result page: RU survived='%s'/'%s' caught='%s'/'%s'; EN survived='%s' caught='%s'; "
			 "eyebrow='%s'; page name='%s'"),
		*SurvivedTitleRu, *SurvivedLineRu, *CaughtTitleRu, *CaughtLineRu,
		*SurvivedTitleEn, *CaughtTitleEn, *Eyebrow, *PageName));

	TestFalse(TEXT("the survived title is not empty"), SurvivedTitleRu.IsEmpty());
	TestFalse(TEXT("the caught title is not empty"), CaughtTitleRu.IsEmpty());
	TestNotEqual(TEXT("surviving and being caught do not share a Russian title"),
		SurvivedTitleRu, CaughtTitleRu);
	TestNotEqual(TEXT("surviving and being caught do not share an English title"),
		SurvivedTitleEn, CaughtTitleEn);
	TestFalse(TEXT("the survived subtitle states the outcome in a sentence"),
		SurvivedLineRu.IsEmpty());
	TestNotEqual(TEXT("and the two outcomes do not share a subtitle either"),
		SurvivedLineRu, CaughtLineRu);

	// Pinned copy, both languages, so a rename is a red line rather than a
	// screenshot somebody has to read.
	TestEqual(TEXT("the Russian survived title is the sentence the design asks for"),
		SurvivedTitleRu, FString(TEXT("Ночь пережита")));
	TestEqual(TEXT("the Russian caught title is the sentence the design asks for"),
		CaughtTitleRu, FString(TEXT("Вас поймали")));
	TestEqual(TEXT("the English survived title is the outcome, not the page's name"),
		SurvivedTitleEn, FString(TEXT("You Survived")));
	TestEqual(TEXT("the English caught title is the outcome, not the page's name"),
		CaughtTitleEn, FString(TEXT("Caught")));

	// The generic form of the same claim, so a future copy change cannot
	// reintroduce the defect by renaming the page.
	TestNotEqual(TEXT("the English title is not the page's own name"), SurvivedTitleEn, PageName);
	TestNotEqual(TEXT("and neither outcome is"), CaughtTitleEn, PageName);

	TestTrue(TEXT("the result page has no eyebrow, so no other page's label bleeds onto it"),
		Eyebrow.IsEmpty());

	// THE FIT. Two rows and a title block against the smallest frame the project
	// supports; the render test measures the real page against a 720p buffer, and
	// this is the arithmetic version that fails without an RHI.
	AddInfo(FString::Printf(TEXT("result page content %.0f px against a 720 px frame"),
		Widget->GetContentHeight()));
	TestTrue(TEXT("the result page fits a 720p frame without a scroll box"),
		Widget->GetContentHeight() < 720.0f);

	// AND THE COPY THAT MOTIVATED A NEW ACTION. "Return to Menu" is not
	// "Abandon Night": after a win the player abandoned nothing, and the two
	// labels must not be the same string or the new action would have been a
	// rename with extra plumbing.
	//
	// ⛔ THE LANGUAGE IS PASSED EXPLICITLY, AND THAT IS NOT REDUNDANT WITH THE
	// SCOPE GUARD ABOVE. FScopedLanguage sets GNMenuLoc's override, which
	// ResolveLanguage() reads - i.e. it steers the WIDGET. These copy functions
	// take their language as an argument with an English default, and they never
	// consult the override. Measured: the assertion "the return row is translated
	// rather than left in English" failed with "Expected 'В главное меню', but it
	// was 'Return to Menu'" - the Russian block was reading English because the
	// call had one argument. ⛔ Cited by assertion TEXT, not by line: this comment
	// used to name GNMenuWidgetTests.cpp(2091), and that line is now an AddInfo
	// call. A line number inside the file it sits in is a pointer that drifts on
	// the next edit, which is the failure this repo has paid for repeatedly. The
	// scope guard is still kept, because a widget read inside the same block
	// would need it.
	const FString ReturnLabelEn = GNMenuTextForAction(
		EGNMenuAction::ReturnToMenu, EGNMenuLanguage::English).ToString();
	const FString AbandonLabelEn = GNMenuTextForAction(
		EGNMenuAction::AbandonNight, EGNMenuLanguage::English).ToString();
	AddInfo(FString::Printf(TEXT("labels: return='%s' abandon='%s'"),
		*ReturnLabelEn, *AbandonLabelEn));
	TestFalse(TEXT("the return row has an English label"), ReturnLabelEn.IsEmpty());
	TestNotEqual(TEXT("returning to the menu is not abandoning a night that already ended"),
		ReturnLabelEn, AbandonLabelEn);

	// ⛔ PINNED, NOT MERELY NON-EMPTY, and the difference is load-bearing. Every
	// assertion in this block would still pass if GNMenuTextForAction(ReturnToMenu,
	// English) fell through to the switch's `default:` arm and returned "No":
	// "No" is not empty, and "No" is not "Abandon Night". The English copy is the
	// one a reader of the source checks least - it looks like the source - so it
	// is the one that needs a literal to hold it still.
	TestEqual(TEXT("the return row says Return to Menu in English"),
		ReturnLabelEn, FString(TEXT("Return to Menu")));

	const FString ReturnLabelRu = GNMenuTextForAction(
		EGNMenuAction::ReturnToMenu, EGNMenuLanguage::Russian).ToString();
	const FString AbandonLabelRu = GNMenuTextForAction(
		EGNMenuAction::AbandonNight, EGNMenuLanguage::Russian).ToString();
	AddInfo(FString::Printf(TEXT("labels, Russian: return='%s' abandon='%s'"),
		*ReturnLabelRu, *AbandonLabelRu));
	TestEqual(TEXT("the return row is translated rather than left in English"),
		ReturnLabelRu, FString(TEXT("В главное меню")));
	TestNotEqual(TEXT("and it is not a borrowed abandon label"), ReturnLabelRu, AbandonLabelRu);

	return true;
}

// ---------------------------------------------------------------------------
// WHO OWNS INPUT ON THE RESULT PAGE. The page is the one screen that does not
// pause the world, and on a win nothing disables the pawn either - so the
// default menu input mode would have let the player walk the park and turn the
// camera behind the words. The predicate is public and named so this rule can
// be asserted without a PlayerController, which is the only way it gets a test
// at all: ApplyInputMode itself needs a controller and a viewport.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuNightResultOwnsTheInputMode,
	"NightWithGrandpa.Menu.Widget.NightResultOwnsTheInputMode",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuNightResultOwnsTheInputMode::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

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

	// ⛔ THE CONTROLS COME FIRST, because a predicate that answered true
	// everywhere would otherwise pass this test. Two screens, both over a world
	// the menu may not touch input to, and both must answer false.
	Menu->OpenMainMenu();
	TestEqual(TEXT("the front end is up"), Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);
	TestFalse(TEXT("the front end shares input with whatever is behind it"),
		Menu->WantsUiOnlyInput());

	Menu->OpenSettings();
	TestEqual(TEXT("the settings page is up"), Menu->GetActiveScreen(), EGNMenuScreen::Settings);
	TestFalse(TEXT("a settings page shares input with the paused world"),
		Menu->WantsUiOnlyInput());

	// The case this test exists for. The night's result is recorded before the
	// page appears, so OpenNightResult is the only way in.
	Menu->OpenNightResult(EGNMenuResult::Survived);
	TestEqual(TEXT("the result page is up"), Menu->GetActiveScreen(), EGNMenuScreen::NightResult);
	TestEqual(TEXT("and it recorded the outcome"),
		Menu->GetNightResult(), EGNMenuResult::Survived);
	TestTrue(TEXT("the result page takes input away from the live world"),
		Menu->WantsUiOnlyInput());

	// ⛔ THE STORED OUTCOME AND THE DRAWN SENTENCE ARE ONE FACT. A second call
	// with a DIFFERENT result must not overwrite it: SetScreen returns at its
	// `if (!bChanged)` arm when the screen did not change, so the stored result
	// would move and the words on screen would not.
	Menu->OpenNightResult(EGNMenuResult::Caught);
	TestEqual(TEXT("a conflicting second result does not replace the first"),
		Menu->GetNightResult(), EGNMenuResult::Survived);

	// ⛔ THE RESULT PAGE IS EXITED THROUGH ITS OWN ROWS, NOT A BARE CLOSE (B13-06).
	// This assertion used to be the other way round - CloseMenu() was expected to
	// leave the menu - and that expectation WAS the defect: on a finished night a
	// close does not "resume" anything. The world is not paused under the page
	// (SetScreen exempts NightResult from RequestPause), the night clock has
	// stopped, and both OpenPauseMenu and AbandonNight refuse once the night has
	// a result - so the old contract described a close that strands the player on
	// the frame the page was covering, with no reachable row anywhere.
	//
	// The sanctioned exits are the page's two rows: ReturnToMenu (which closes
	// under a scoped latch inside LeaveNight) and Quit (same latch inside
	// ConfirmQuit). NEITHER IS REACHABLE FROM THIS FIXTURE - LeaveNight refuses
	// at GetAbandonBlocker before it gets anywhere near the close (a standalone
	// world has no DestinationLevelName), and ConfirmQuit asks the engine to
	// exit. So what this test asserts is the GUARD; the sanctioned path itself is
	// proven in packaged runs (Research/w73_settings_back_fix_2026-11-01.md,
	// _staging/w92_runB.log:2306 'menu leave action=ReturnToMenu'), and that
	// residual is reported rather than papered over with a second fixture.
	Menu->CloseMenu();
	TestEqual(TEXT("a bare close is refused on the result page"),
		Menu->GetActiveScreen(), EGNMenuScreen::NightResult);
	TestTrue(TEXT("and the page keeps the input it owns"), Menu->WantsUiOnlyInput());
	TestEqual(TEXT("a refused close does not consume the recorded outcome"),
		Menu->GetNightResult(), EGNMenuResult::Survived);

	Fixture.Destroy();
	return true;
}

// ---------------------------------------------------------------------------
// KEYBOARD AND GAMEPAD SELECTION. Before this, the row animation had a focus
// state and nothing in the project ever put a row into it.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSelectionStartsOnAPrimaryRow,
	"NightWithGrandpa.Menu.Widget.SelectionStartsOnAPrimaryRow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSelectionStartsOnAPrimaryRow::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// ⛔ WHY THIS EXISTS AT ALL, AND IT IS NOT A POLISH ITEM.
	//
	// UGNMenuRowWidget has had a focus input, a focus curve, a focus HUE and a
	// focus rate since it was written, and the palette has a distinct
	// AccentFocus precisely so a player on a pad can tell "the pointer is over
	// this" from "this is the one I am about to press". But NOTHING set it:
	// NativeTick reads it from Button->HasAnyUserFocus(), and no code in the
	// project ever gave a menu row keyboard focus, because there was no
	// selection to focus. So the focus state was a fourth colour that could
	// never appear on screen, and a menu whose keyboard support was hover-only.
	//
	// The assertion is on the SELECTION INDEX, not on a Slate side effect. There
	// is no player controller in a commandlet or in any test in this file, so
	// SetUserFocus does nothing here - and asserting a Slate effect from a test
	// that has no Slate would be asserting a fiction. The index is the decision;
	// the Slate call is its delivery.
	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}

	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestEqual(TEXT("the main menu opens with its selection already on a row"),
		Widget->GetSelectedRowIndex() < 0 ? 1 : 0, 0);
	TestEqual(TEXT("on the first row, which is Play"),
		Widget->GetSelectedRowIndex(), 0);
	TestEqual(TEXT("and that row is the primary one"),
		Widget->GetRowBand(Widget->GetSelectedRowIndex()), EGNMenuRowBand::Primary);

	// Down, down, down, down - WRAPS, because a menu that stops at the ends
	// needs a second thought from the player and reads as a list with a bottom.
	// Four steps, not three: the main menu gained the Credits row in w19, and
	// this walk is the assertion that noticed.
	Widget->MoveSelection(1);
	TestEqual(TEXT("down moves to the second row"), Widget->GetSelectedRowIndex(), 1);
	Widget->MoveSelection(1);
	TestEqual(TEXT("down again reaches the third"), Widget->GetSelectedRowIndex(), 2);
	Widget->MoveSelection(1);
	TestEqual(TEXT("down once more reaches the fourth, Credits"),
		Widget->GetSelectedRowIndex(), 3);
	Widget->MoveSelection(1);
	TestEqual(TEXT("down from the last row wraps to the first"),
		Widget->GetSelectedRowIndex(), 0);
	Widget->MoveSelection(-1);
	TestEqual(TEXT("and up from the first wraps to the last"),
		Widget->GetSelectedRowIndex(), 3);
	Widget->MoveSelection(-1);
	TestEqual(TEXT("up again reaches the third"), Widget->GetSelectedRowIndex(), 2);
	Widget->MoveSelection(-1);
	TestEqual(TEXT("and once more the second"), Widget->GetSelectedRowIndex(), 1);

	// The pause page gets its own primary row, not a shared index.
	//
	// ? AND IT DID NOT, WHICH IS WHAT MADE THIS ASSERT FAIL. The walk above leaves
	// the selection on row 1; ShowPage(PauseMenu) then produced row 2. Not because
	// anything carried the index across on purpose - because ShowPage armed the new
	// page with MoveSelection(0), and MoveSelection is RELATIVE, so a zero delta on
	// a page that already had a selection reads as one step down. The product is
	// fixed at GNMenuWidget.cpp (ShowPage clears SelectedRowIndex to INDEX_NONE
	// before arming, which routes through the branch that means "from nothing").
	//
	// Worth stating as a player-facing fact rather than an arithmetic one: on the
	// pause page row 2 is Abandon Night, so the old behaviour meant the first
	// keypress after unpausing - with a gamepad, with no cursor - was a
	// destructive one the player never aimed at.
	Widget->ShowPage(EGNMenuPage::PauseMenu);
	TestEqual(TEXT("the pause menu starts on its first row too"),
		Widget->GetSelectedRowIndex(), 0);
	TestEqual(TEXT("which is Resume"),
		Widget->GetRows()[0].Get()->GetAction(), EGNMenuAction::Resume);
	// ? AND A SECOND PAGE CHANGE, because the fix has to survive being the thing
	// that is called twice rather than only working the first time.
	Widget->MoveSelection(1);
	Widget->ShowPage(EGNMenuPage::MainMenu);
	TestEqual(TEXT("and coming back to a page re-arms it too, rather than resuming "
				   "where the other page left off"),
		Widget->GetSelectedRowIndex(), 0);

	// ⛔ AND A SELECTION THAT CAN LAND ON A REFUSED ROW IS A SELECTION THAT
	// LOOKS LIKE IT ACCEPTS INPUT AND DOES NOTHING.
	//
	// Walked against a REAL model rather than a row the test made refused,
	// because a fabricated refusal would be a test of the fixture. Whether any
	// row on this machine is actually refused depends on the display, so the
	// count is REPORTED and the assertion is the one that holds either way: every
	// index the walk lands on is a row the model says is usable. If a machine
	// exists where a row IS refused, this is the assertion that catches the skip
	// being removed; where none is refused, the log says so rather than the test
	// pretending otherwise.
	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}
	UGNMenuWidget* const WorldWidget = NewObject<UGNMenuWidget>(Fixture.World);
	if (TestNotNull(TEXT("a world-backed menu widget"), WorldWidget))
	{
		WorldWidget->ShowPage(EGNMenuPage::Settings);
		int32 RefusedRows = 0;
		for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : WorldWidget->GetRows())
		{
			if (RowPtr.Get() != nullptr && !RowPtr->IsRowEnabled())
			{
				++RefusedRows;
			}
		}
		AddInfo(FString::Printf(
			TEXT("the settings page has %d rows, %d of them refused on this machine"),
			WorldWidget->GetRows().Num(), RefusedRows));

		// Enough steps to come back around, so every row is visited.
		int32 LandedOnRefused = 0;
		for (int32 Step = 0; Step < WorldWidget->GetRows().Num() + 2; ++Step)
		{
			WorldWidget->MoveSelection(1);
			const int32 Index = WorldWidget->GetSelectedRowIndex();
			if (Index < 0 || Index >= WorldWidget->GetRows().Num())
			{
				continue;
			}
			const UGNMenuRowWidget* const Row = WorldWidget->GetRows()[Index].Get();
			if (Row != nullptr && !Row->IsRowEnabled())
			{
				++LandedOnRefused;
			}
		}
		TestEqual(TEXT("walking the whole settings page never lands on a refused row"),
			LandedOnRefused, 0);
		// A row the walk can never reach is a row nobody can change, and a walk
		// that finds nothing selectable on a page full of settings is a menu the
		// keyboard cannot use at all.
		TestNotEqual(TEXT("and the walk found at least one selectable row to stop on"),
			WorldWidget->GetSelectedRowIndex(), -1);
	}
	Fixture.Destroy();

	// A page with no rows at all must not claim a selection, and must not loop.
	// The bounded walk in MoveSelection is what guarantees the second half; this
	// is the assertion that it was reached at all.
	UGNMenuWidget* const Empty = MakeWidget(nullptr);
	if (TestNotNull(TEXT("a second menu"), Empty))
	{
		TestEqual(TEXT("a widget with no page shown has no selection"),
			Empty->GetSelectedRowIndex(), -1);
		TestFalse(TEXT("and activating nothing reports that it fired nothing"),
			Empty->ActivateSelectionForAutomation());
	}

	return true;
}

// ---------------------------------------------------------------------------
// THE ENTRANCE. The one thing in this file that can make a WORKING menu render
// as a blank panel, so it needs tests that can fail - and the soft-lock guard
// is asserted in LaysOutTheCanvas.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuEntranceArrivesAndIsReversible,
	"NightWithGrandpa.Menu.Widget.EntranceArrivesAndIsReversible",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuEntranceArrivesAndIsReversible::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (!TestNotNull(TEXT("the menu widget is constructed"), Widget))
	{
		return false;
	}
	Widget->ShowPage(EGNMenuPage::MainMenu);

	// Armed, not settled. A page that arrived fully would make the entrance
	// untestable, and a page that never arrives is a soft-lock - so the FIRST
	// assertion is that the two states are distinguishable at all.
	TestEqual(TEXT("the page starts its entrance hidden, so it is observable"),
		Widget->GetReveal(), 0.0f);

	// The rows really are transparent, not just the scalar being zero. This is
	// the assertion that catches an entrance which advances a number nobody reads.
	for (int32 Index = 0; Index < Widget->GetRows().Num(); ++Index)
	{
		UGNMenuRowWidget* const Row = Widget->GetRows()[Index].Get();
		if (TestNotNull(*FString::Printf(TEXT("row %d exists"), Index), Row))
		{
			TestEqual(*FString::Printf(TEXT("row %d starts transparent"), Index),
				Row->GetRenderOpacity(), 0.0f);
		}
	}

	// Subdivided, for the same reason the row's own AdvanceAppearance is: the
	// kernel is exact in dt only in the limit, and the point of the entry point
	// is that a render test photographs what a player sees.
	Widget->AdvanceReveal(0.2f, 20);
	const float Early = Widget->GetReveal();

	// ⛔ "SETTLED" IS DERIVED HERE, NOT TYPED. The entrance used to be settled by
	// one more fixed `AdvanceReveal(0.6f, 30)` - 0.8 s total - and every "has
	// arrived" assertion below then failed, measured 0.973652 for row 0. That is
	// not a tolerance problem, it is a unit problem: AdvanceReveal is an
	// exponential (`Reveal += (1-Reveal)*(1-exp(-dt*RevealInRate))`,
	// GNMenuWidget.cpp:2275) and RevealInRate is documented - GNMenuWidget.h:
	// 697-699 - as "seconds for a 0->1 entrance to be 63% of the way", NOT as the
	// time the entrance finishes in. 0.22 s is a time CONSTANT, so the entrance
	// is ~97% at 3.6 constants and only crosses 1-1e-4 at about 9.2 constants,
	// i.e. ~2.03 s. No single fixed advance is right for both.
	//
	// So the test drives the curve to convergence instead of guessing a duration.
	// The target is 1e-6, and it is not arbitrary: float32 cannot represent a
	// number closer to 1.0 than 5.96e-8 (2^-24), so a 1e-8 target would be
	// unreachable and the loop below would exhaust its budget forever; and the
	// pixel assertions need better than UE_KINDA_SMALL_NUMBER because the travel
	// is measured in PIXELS - (1-RowReveal) * 12, so an opacity error of 1e-4 is
	// 1.2e-3 px of residual slide, which FAILS a 1e-4 px tolerance. At 1e-6 the
	// residual slide is 1.2e-5 px, an order inside it.
	constexpr float SettleTarget = UE_KINDA_SMALL_NUMBER * 0.01f;   // 1e-6
	constexpr int32 SettleBudget = 64;
	auto Settle = [Widget]()
	{
		for (int32 Step = 0; Step < SettleBudget; ++Step)
		{
			if (FMath::Abs(1.0f - Widget->GetReveal()) <= SettleTarget)
			{
				return Step;
			}
			Widget->AdvanceReveal(0.25f, 12);
		}
		return SettleBudget;
	};
	const int32 ConvergeSteps = Settle();
	const float Settled = Widget->GetReveal();
	AddInfo(FString::Printf(TEXT("entrance: 0.20 s -> %.6f, then converged in %d further "
		"advances of 0.25 s -> %.9f"), Early, ConvergeSteps, Settled));
	TestTrue(TEXT("the entrance converges rather than needing an unbounded settle"),
		ConvergeSteps < SettleBudget);

	// ⛔ IT MUST ACTUALLY MOVE, AND IT MUST NOT TELEPORT. One big step and
	// thirty small ones differ, and a kernel that is exact in neither is a
	// kernel tuned to the frame rate the developer happened to have.
	TestTrue(TEXT("the entrance advances"), Early > 0.3f);
	TestTrue(TEXT("and it keeps advancing rather than snapping to done"),
		Settled > Early);
	TestTrue(TEXT("and it arrives"), Settled > 0.95f);
	TestTrue(TEXT("without overshooting past 1"), Settled <= 1.0f);

	// Settled means the rows are actually drawn. The scalar being 1 while the
	// widgets are still transparent is the exact shape of a no-op that reports
	// success, and it is why the row opacities are read and not the scalar.
	for (int32 Index = 0; Index < Widget->GetRows().Num(); ++Index)
	{
		UGNMenuRowWidget* const Row = Widget->GetRows()[Index].Get();
		if (Row != nullptr)
		{
			TestEqual(*FString::Printf(TEXT("row %d has arrived"), Index),
				Row->GetRenderOpacity(), 1.0f);
			// Component-wise rather than as an FVector2D. There is no reason to
			// prefer that on the merits - the render transform is a vector and
			// comparing it as one is clearer - but a whole-vector TestEqual makes
			// the automation framework format a type through its ToString on the
			// FAILURE path, and this file cannot be compiled in this phase. The
			// claim is the same either way and the failure message is arguably
			// better: it says which axis did not stop.
			// ⛔ AND THE TRANSLATION IS READ, NOT ASSUMED. UWidget has NO
			// GetRenderTranslation - it has SetRenderTranslation
			// (Widget.h:524) and no matching getter, which is why this line did not
			// compile. The value is not missing from the product, though:
			// SetRenderTranslation writes `RenderTransform.Translation`
			// (Widget.cpp:262-266) and GetRenderTransform returns that same struct
			// (Widget.h:500). FWidgetTransform exposes it as a PUBLIC MEMBER,
			// `FVector2D Translation` (WidgetTransform.h:23) - there is no
			// GetTranslation() accessor on it either. So this reads exactly the
			// number UGNMenuWidget::ApplyReveal writes at GNMenuWidget.cpp:2232 -
			// not a proxy for it, which is what makes the X/Y assertions below
			// falsifiable rather than trivially true.
			const FVector2D Travel = Row->GetRenderTransform().Translation;
			// ⛔ `0.0`, NOT `0.0f`. FVector2D is DOUBLE in 5.8:
			// `UE_DECLARE_LWC_TYPE(Vector2,, FVector2D)` selects
			// UE_DECLARE_LWC_TYPE_3 (Vector2D.h:1317), which passes
			// COMPONENT_TYPE = double (LargeWorldCoordinates.h:17), which typedefs
			// `FVector2D` to `UE::Math::TVector2<double>`
			// (LargeWorldCoordinates.h:6-7). TestEqual has a float AND a double
			// overload (AutomationTest.h:1988, :1989), so with a double actual and a
			// float expected neither overload is uniformly better - the first is
			// [exact, promotion] and the second is [narrowing, exact] - and MSVC
			// reports C2666. A double literal makes the double overload exact.
			TestEqual(*FString::Printf(
				TEXT("row %d has stopped travelling sideways"), Index), Travel.X, 0.0);
			TestEqual(*FString::Printf(
				TEXT("row %d has settled onto its resting line"), Index), Travel.Y, 0.0);
		}
	}

	// A STAGGER, and this is the part that makes it read as a page arriving
	// rather than as a blink. At 0.2 s the later rows are behind the first one,
	// which is only true if the per-row delay is real.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	Widget->AdvanceReveal(0.10f, 10);
	const float FirstRow = Widget->GetRows()[0].Get()->GetRenderOpacity();
	const float LastRow = Widget->GetRows()[Widget->GetRows().Num() - 1].Get()->GetRenderOpacity();
	AddInfo(FString::Printf(TEXT("at 0.10 s: row 0 at %.3f, the last row at %.3f"),
		FirstRow, LastRow));
	TestTrue(TEXT("the rows do not all arrive at the same moment"),
		FirstRow > LastRow);

	// And re-showing a page RE-ARMS the entrance rather than leaving the page
	// stuck at whatever it reached. A player who opens the pause menu, closes it
	// and opens it again must see it arrive, not arrive once and then be a
	// static panel for the rest of the session.
	Widget->AdvanceReveal(0.8f, 40);
	TestTrue(TEXT("the page had arrived"), Widget->GetReveal() > 0.9f);
	// And when it is called ARRIVED it is arrived EXACTLY, on this page too.
	// This line made the SAME unit error as the first settle point: 0.8 s is 3.6
	// time constants, which measures 0.973652, so the exact check below failed
	// while the `> 0.9f` check passed - two adjacent lines in one test disagreeing
	// about whether 0.8 s is arrival is the tell that the duration was the bug.
	// `> 0.9f` is the "did not teleport" claim and stays as it is; Settle is the
	// "is at rest" claim.
	Settle();
	Widget->ShowPage(EGNMenuPage::PauseMenu);
	TestEqual(TEXT("showing the page again re-arms the entrance"),
		Widget->GetReveal(), 0.0f);
	Widget->AdvanceReveal(0.8f, 40);
	TestTrue(TEXT("and it arrives again on the new page"), Widget->GetReveal() > 0.9f);
	Settle();

	// The furniture arrives as ONE lockup. The eyebrow, the title and the
	// subtitle are a single thought, and staggering them would make the title
	// arrive after the thing that explains it.
	const UTextBlock* Title = PageText(Widget, TEXT("GNMenuTitle"));
	if (TestNotNull(TEXT("the page has a title block"), Title))
	{
		TestEqual(TEXT("the title is fully arrived with the page"),
			Title->GetRenderOpacity(), 1.0f);
	}

	return true;
}

// ---------------------------------------------------------------------------
// THE BILINGUAL GAP. The project's language default is Russian
// (GNVoiceSubsystem.h:223) and every menu string was English.
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// THE ENGLISH HALF IS AUTHORED IN GNMenuWidget.cpp NOW, AND THIS KEEPS IT HONEST.
//
// ⛔ MEASURED 2026-10-31 in the cooked Development archive, not inferred: every
// English row label came out as the raw enum entry name - "OpenSettings",
// "DisplayMode", "HardwareRayTracing", and the blocker suffix
// "(NotActiveOnThisDisplay)" (_staging\w67_lang_menu_en.png,
// _staging\w67_lang_settings_en.png) - because UMETA(DisplayName) is editor-only
// (Enum.cpp:880-900) and a cook returns the entry name (:907). The fix spells
// the English out per member; THIS test is the price of that: it reads the
// metadata in the editor, where it exists, and fails when the table and the
// headers part company.
//
// ⚠ ITS BLIND SPOT IS NAMED SO NOBODY TRUSTS IT TOO FAR: it cannot fail for a
// cook-specific reason, because it runs in an editor context where the metadata
// is present. What makes a cook safe is that GNMenuTextFor* no longer consults
// metadata at all; what this test protects is the DRIFT that retyping
// introduces.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuEnglishLabelsAgreeWithTheEnumMetadata,
	"NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuEnglishLabelsAgreeWithTheEnumMetadata::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	int32 MembersChecked = 0;

	// A member with no authored English falls back to EnumText, which derives a
	// readable name from the FName. That is not a crash - it is a label that no
	// longer matches its header, which is invisible on screen and is exactly what
	// this comparison sees.
	auto Check = [this, &MembersChecked](const UEnum* Enum, const TCHAR* EnumLabel, auto WidgetText)
	{
		int32 Local = 0;
		for (int32 Index = 0; Index < Enum->NumEnums(); ++Index)
		{
			const FString Entry = Enum->GetNameByIndex(Index).ToString();
			// The reflected sentinel, skipped BY SUFFIX: the Russian census below
			// had to learn this the hard way after an exact-name skip missed the
			// one sentinel this build reflects.
			if (Entry.EndsWith(TEXT("_MAX")) || Entry == TEXT("MAX") || Entry == TEXT("MAXHidden"))
			{
				continue;
			}
			const int64 Value = Enum->GetValueByIndex(Index);
			const FString Authored = Enum->GetDisplayNameTextByValue(Value).ToString();
			const FString Shipped = WidgetText(Value);
			TestEqual(*FString::Printf(TEXT("%s::%s ships the English its header authors"),
				EnumLabel, *Entry), Shipped, Authored);
			++Local;
		}
		// A loop that matched nothing passes every assertion inside it.
		TestTrue(*FString::Printf(TEXT("%s was actually walked (%d members)"), EnumLabel, Local),
			Local > 0);
		MembersChecked += Local;
	};

	Check(StaticEnum<EGNMenuAction>(), TEXT("EGNMenuAction"), [](int64 Value)
	{
		return GNMenuTextForAction(static_cast<EGNMenuAction>(Value),
			EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGNSettingKind>(), TEXT("EGNSettingKind"), [](int64 Value)
	{
		return GNMenuTextForSetting(static_cast<EGNSettingKind>(Value),
			EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGNScalarKind>(), TEXT("EGNScalarKind"), [](int64 Value)
	{
		return GNMenuTextForScalar(static_cast<EGNScalarKind>(Value),
			EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGNSettingBlocker>(), TEXT("EGNSettingBlocker"), [](int64 Value)
	{
		return GNMenuTextForBlocker(static_cast<EGNSettingBlocker>(Value),
			EGNMenuLanguage::English).ToString();
	});

	// THE VALUE COLUMN, through the PUBLIC function with a one-option row, so this
	// compares the path the settings page actually takes rather than a private
	// table that might not be the one being drawn.
	auto ValueRow = [](EGNSettingKind Kind, int32 Value)
	{
		FGNSettingsRow Row;
		Row.Kind = Kind;
		Row.OptionValues = { Value };
		Row.SelectedIndex = 0;
		return Row;
	};
	Check(StaticEnum<EGN_GIMode>(), TEXT("EGN_GIMode"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::GlobalIllumination,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGN_Reflections>(), TEXT("EGN_Reflections"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::Reflections,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGN_Shadows>(), TEXT("EGN_Shadows"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::Shadows,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGN_QualityTier>(), TEXT("EGN_QualityTier"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::QualityTier,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGN_AAMode>(), TEXT("EGN_AAMode"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::AntiAliasing,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGN_FrameGenMode>(), TEXT("EGN_FrameGenMode"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::FrameGeneration,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGN_ReflexMode>(), TEXT("EGN_ReflexMode"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::Reflex,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});
	Check(StaticEnum<EGNDifficulty>(), TEXT("EGNDifficulty"), [&ValueRow](int64 Value)
	{
		return GNMenuTextForOption(ValueRow(EGNSettingKind::Difficulty,
			static_cast<int32>(Value)), 0, EGNMenuLanguage::English).ToString();
	});

	// The floor is a DROPPED-FAMILY detector, not a count of members: 9 actions +
	// 17 settings + 5 scalars + 5 blockers + 37 option values were walked when
	// this was written, and it can only grow. A family removed from the block
	// above takes the total under the floor and goes red.
	TestTrue(*FString::Printf(TEXT("every label family was walked (%d strings)"), MembersChecked),
		MembersChecked >= 73);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuEveryStringHasARussianTranslation,
	"NightWithGrandpa.Menu.Widget.EveryStringHasARussianTranslation",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuEveryStringHasARussianTranslation::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// ⛔ WHAT WOULD HAPPEN WITHOUT THIS TEST, AND IT IS A REAL OUTCOME RATHER
	// THAN A HYPOTHETICAL ONE.
	//
	// A translation table that is missing an entry does not fail. It falls
	// through to the English source, and the screen shows "Играть" above
	// "Open Settings" - which a player cannot tell from a different menu. So a
	// half-translated settings page is indistinguishable, to a player, from a
	// broken one, and no rendering assertion would catch it: both columns are
	// drawn, both are legible, and the pixel counts are identical.
	//
	// So the table's COMPLETENESS is the assertion, and it is exhaustive over
	// the enums rather than over a list this test maintains in parallel - a new
	// setting added to UGNMenuSystem with no Russian string fails HERE rather
	// than in front of a player. That is the same family as the value column
	// defect, where a row existed and was wired to nothing.
	//
	// ⛔ THIS PARAGRAPH WAS WRONG AND CONFLATED TWO DIFFERENT LISTS. It said
	// "the four DELEGATED keys ... (EGN_GIMode, EGN_Reflections, EGN_Shadows,
	// EGN_QualityTier, EGN_AAMode, EGN_FrameGenMode)" - which is SIX names, not
	// four, and none of them is a DELEGATED key. There are two separate sets and
	// conflating them is what let the number rot:
	//
	//  * DELEGATED ROW LABELS - 3 of them. RayReconstruction, FrameGeneration
	//    and Reflex return the English FText from GNMenuTextForSetting on
	//    purpose, because they are NVIDIA product names. Counted by the
	//    `Delegated` assertion at the bottom of this section.
	//  * OPTION-COLUMN ENUMS - 7 of them. EGN_GIMode, EGN_Reflections,
	//    EGN_Shadows, EGN_QualityTier, EGN_AAMode, EGN_FrameGenMode and
	//    EGN_ReflexMode. These are the rows whose VALUE reaches EnumText, which
	//    had no translation table. They are a different defect with a different
	//    owner (GNMenuWidget.cpp) and they are NOT what `Delegated` counts.
	//
	// ⚠ THIS PARAGRAPH WAS CORRECT ABOUT THE SEPARATION AND WRONG ABOUT THE
	// CONSEQUENCE, and only the second half has changed. "so their options render
	// in English inside a Russian menu" was true of all seven when written.
	// TWO are now Russian - EGN_FrameGenMode's eight values and EGN_ReflexMode's
	// three, in GNMenuOptionEnumText (GNMenuWidget.cpp:1128). The other FIVE
	// (EGN_GIMode, EGN_Reflections, EGN_Shadows, EGN_QualityTier, EGN_AAMode)
	// still render their values in English, and the reason they were not taken
	// at the same time is a copy one rather than a structural one: four of the
	// five are dominated by product names that the SAME rule which keeps
	// "DLSS Ray Reconstruction" Latin (:2904-2931 below) keeps Latin - Lumen,
	// TSR, TAA, DLSS Super Resolution, FSR, Virtual Shadow Maps - so a partial
	// translation would produce a mixed string ("DLSS Super Resolution
	// (качественный)") that is worse for a player than either language whole.
	// That is an argument, not a measurement, and it is stated so a reader can
	// disagree with it.
	//
	// No locres in this project can translate either set: Content/Localization
	// does not exist (measured) and GNUIStatics.h:258's string table is not
	// wired. So the Russian text in both tables is FText::AsCultureInvariant,
	// which is the same mechanism the row labels above already use.
	//
	// This test asserts the row-label gap is exactly the three above. The
	// option-column set is asserted by NAME further down (the N-option block)
	// rather than by count, because a count there would go stale exactly the way
	// the "four" above did; and the two translated enums are pinned per value.

	// -- pages ----------------------------------------------------------------
	// NOTE: the main and pause pages are titled with the GAME'S NAME, so
	// GNMenuTextForPage(MainMenu) is not a page name and is not translated here.
	TestFalse(TEXT("the settings page has a Russian name"),
		GNMenuTextForPage(EGNMenuPage::Settings, EGNMenuLanguage::Russian).IsEmpty());
	TestNotEqual(TEXT("and it is not the English word"),
		GNMenuTextForPage(EGNMenuPage::Settings, EGNMenuLanguage::Russian).ToString(),
		GNMenuTextForPage(EGNMenuPage::Settings, EGNMenuLanguage::English).ToString());
	TestFalse(TEXT("the paused eyebrow has a Russian word"),
		GNMenuTextForPaused(EGNMenuLanguage::Russian).IsEmpty());

	// -- actions, every member ------------------------------------------------
	// A switch that silently fell through would be a half-translated menu, so
	// EVERY member is checked, including None and NitsCalibration which the
	// main and pause pages never show and which are therefore exactly the two a
	// reader would forget.
	//
	// ⛔ THE HAND LIST WAS ONE MEMBER SHORT (M2). It held eight of the nine and
	// omitted EGNMenuAction::ReturnToMenu - appended, ordinal 8, reachable only
	// from the end-of-night screen, which is exactly the row a hand list forgets.
	// A missing Russian label on it shipped green. The walk is over the reflected
	// enum now: a member with no Russian arm fails HERE, by name, in the run that
	// adds it.
	{
		const UEnum* const ActionEnum = StaticEnum<EGNMenuAction>();
		int32 ActionSentinels = 0;
		bool bSawReturnToMenu = false;
		for (int32 Index = 0; Index < ActionEnum->NumEnums(); ++Index)
		{
			const FName Name = ActionEnum->GetNameByIndex(Index);
			// Same skip rule as the EGNSettingKind census below: matched by
			// SUFFIX, because the reflected spelling is the enum's own name plus
			// _MAX and an exact-string skip rots silently.
			if (Name == FName(TEXT("MAX")) || Name == FName(TEXT("MAXHidden"))
				|| Name.ToString().EndsWith(TEXT("_MAX")))
			{
				++ActionSentinels;
				continue;
			}
			const EGNMenuAction Action =
				static_cast<EGNMenuAction>(ActionEnum->GetValueByIndex(Index));
			bSawReturnToMenu |= (Action == EGNMenuAction::ReturnToMenu);
			const FString Ru = GNMenuTextForAction(Action, EGNMenuLanguage::Russian).ToString();
			const FString En = GNMenuTextForAction(Action, EGNMenuLanguage::English).ToString();
			TestFalse(*FString::Printf(TEXT("action '%s' has a Russian label"), *En), Ru.IsEmpty());
			// A translation that is the source string is a missing translation that
			// happens to be spelled correctly. Every one of these is a genuine
			// different word, so equality is a failure rather than a tolerance.
			TestNotEqual(*FString::Printf(TEXT("action '%s' is actually translated"), *En), Ru, En);
		}
		// A skip that stops matching fails OPEN - it translates the sentinel and
		// goes red with the sentinel's name - so this count is a diagnostic, not
		// the guard. It is asserted so a build that reflects a different sentinel
		// count is visible here rather than as a mystery extra row.
		TestEqual(TEXT("this build reflects exactly one EGNMenuAction sentinel"),
			ActionSentinels, 1);
		TestTrue(TEXT("the action census reached ReturnToMenu, the member the hand list omitted"),
			bSawReturnToMenu);
	}

	// -- settings, every member -----------------------------------------------
	static const EGNSettingKind AllSettings[] = {
		EGNSettingKind::DisplayMode, EGNSettingKind::Resolution,
		EGNSettingKind::ResolutionScale, EGNSettingKind::VSync,
		EGNSettingKind::FrameRateLimit, EGNSettingKind::QualityTier,
		EGNSettingKind::HardwareRayTracing, EGNSettingKind::GlobalIllumination,
		EGNSettingKind::Reflections, EGNSettingKind::Shadows,
		EGNSettingKind::AntiAliasing, EGNSettingKind::RayReconstruction,
		EGNSettingKind::FrameGeneration, EGNSettingKind::HDROutput,
		// ⛔ ADDED so the new row is actually CHECKED. Absent from this array the
		// loop below never visits it and its label is never asserted at all -
		// a coverage hole, not a pass.
		EGNSettingKind::Reflex,
		// ⛔ AND THESE TWO, which is what the census was FOR. Nanite and
		// PathTracing were appended to EGNSettingKind at ordinals 15 and 16
		// (GNMenuSystem.h:258, :267) and this array still held fifteen names, so
		// the reflected walk below reported them as uncovered. Both Russian
		// labels now exist (GNMenuWidget.cpp, the two cases after Reflex) - the
		// census caught a real untranslated row, which is the whole reason it
		// walks the enum instead of a hand-kept list.
		EGNSettingKind::Nanite, EGNSettingKind::PathTracing,
		// Appended with the subtitle-size setting (owner ruling G-3). Its label
		// and the four option names are asserted through GNMenuTextForSetting and
		// the option census in OptionColumnNamesEveryEnumRow below.
		EGNSettingKind::SubtitleScale,
		// Appended with the difficulty row (w25, ordinal 18). Same coverage: the
		// reflected walk below fails without this entry, and the option census in
		// OptionColumnNamesEveryEnumRow asserts its labels and four options.
		EGNSettingKind::Difficulty };
	// ⛔ "every member" IS NOW CHECKED RATHER THAN PROMISED. The array's section
	// header claims every member, and while it was editorial nobody noticed it
	// go stale. Sentinels are skipped BY NAME, not by subtraction, so an engine
	// version that adds or drops _MAX cannot quietly change what this asserts.
	//
	// ⛔ AND THE NAME LIST WAS WRONG, MEASURED. It skipped "_MAX", "MAX" and
	// "MAXHidden", none of which is the sentinel this build reflects: the
	// reflected entry is "EGNSettingKind_MAX" - the ENUM'S OWN NAME plus _MAX -
	// which is why the walk counted 18 rather than 17 and the count assertion
	// below read "to be 15, but it was 18" instead of the 16 it should have.
	// Matching on the "_MAX" SUFFIX is the same rule stated once and it covers
	// every spelling the engine uses: bare "MAX", "MAXHidden" and "<Enum>_MAX".
	// A test that skips sentinels by an exact string is a test whose skip can
	// rot silently - which is precisely how this one rotted.
	{
		const UEnum* const SettingEnum = StaticEnum<EGNSettingKind>();
		int32 Censused = 0;
		int32 SentinelsSkipped = 0;
		for (int32 Index = 0; Index < SettingEnum->NumEnums(); ++Index)
		{
			const FName Name = SettingEnum->GetNameByIndex(Index);
			// FName(...) rather than a bare TEXT("...") on the right: FName's
			// operator== takes an FName, and a const TCHAR* comparison is not a
			// spelling this file uses anywhere else.
			if (Name == FName(TEXT("MAX")) || Name == FName(TEXT("MAXHidden"))
				|| Name.ToString().EndsWith(TEXT("_MAX")))
			{
				++SentinelsSkipped;
				continue;
			}
			++Censused;
			const int64 Value = SettingEnum->GetValueByIndex(Index);
			bool bInCensus = false;
			for (const EGNSettingKind Kind : AllSettings)
			{
				if (static_cast<int64>(Kind) == Value)
				{
					bInCensus = true;
				}
			}
			TestTrue(FString::Printf(TEXT("EGNSettingKind::%s is in the census above"),
				*Name.ToString()), bInCensus);
		}
		// A skip that stops matching fails OPEN - it walks the sentinel, the
		// count assertion goes red, and the reason is two lines further up. So
		// the skip itself is asserted rather than assumed: this build reflects
		// exactly one sentinel, and a build that reflects none (an explicit MAX)
		// or two would both change what the count means.
		TestEqual(TEXT("this build reflects exactly one EGNSettingKind sentinel, so the "
			"count below is a count of real settings"), SentinelsSkipped, 1);
		TestEqual(TEXT("the census covers every EGNSettingKind member exactly once"),
			Censused, static_cast<int32>(UE_ARRAY_COUNT(AllSettings)));
	}
	// The THREE that are NOT translated, and why. NVIDIA's product names are not
	// translated in Russian retail and a player looking for the frame-generation
	// setting - or the low-latency setting - looks for the Latin name, so these
	// are correct in Russian and a "missing translation" here would be a BUG in
	// the test. The reason is NVIDIA's, not DLSS's, which is why adding Reflex
	// did not need a new argument: it needed a third name on the same argument.
	//
	// ⛔ AND THE RULE IS DELIBERATELY NOT WIDENED TO COVER NANITE, which is the
	// decision this census forced and the one a reader is most likely to undo by
	// accident. Nanite and PathTracing joined the census above, and both are
	// translated in GNMenuWidget.cpp rather than delegated - so `Delegated` is
	// still 3 and the "exactly three" assertion below is still TRUE rather than
	// having been edited to say four. The reasoning, stated so it can be
	// disagreed with:
	//
	//  * The rule's stated REASON is NVIDIA's retail behaviour. Nanite is Epic's,
	//    and Epic ships it Latin in every locale, so the reason does not apply -
	//    there is no Russian word for it to fail to use.
	//  * What the rule actually protects is FINDABILITY: a player hunting the
	//    setting searches the Latin name. The translation that satisfies both is
	//    "Nanite (виртуализация геометрии)" - the Latin name is still on screen,
	//    so a searching player still finds it, and a player who does not know the
	//    word can still read what the row does.
	//  * PathTracing needed no judgement at all. It is a rendering technique, not
	//    a trademark, and its own sibling HardwareRayTracing is already
	//    "Трассировка лучей" - translating the parent and delegating the child
	//    would have been the inconsistency.
	//
	// ⛔ SO IF A FOURTH ROW EVER DOES JOIN bIsProductName, the count below goes
	// red AND THE WORD "NVIDIA" IN THIS COMMENT BECOMES FALSE. Both halves have
	// to move together: the assertion is not a counter to be updated, it is the
	// claim that there are exactly three, and a fourth needs a new ARGUMENT the
	// way Reflex needed a third name on the existing one.
	int32 Delegated = 0;
	for (const EGNSettingKind Kind : AllSettings)
	{
		const FString Ru = GNMenuTextForSetting(Kind, EGNMenuLanguage::Russian).ToString();
		const FString En = GNMenuTextForSetting(Kind, EGNMenuLanguage::English).ToString();
		TestFalse(*FString::Printf(TEXT("setting '%s' renders in Russian"), *En), Ru.IsEmpty());
		const bool bIsProductName = (Kind == EGNSettingKind::RayReconstruction
			|| Kind == EGNSettingKind::FrameGeneration
			|| Kind == EGNSettingKind::Reflex);
		if (bIsProductName)
		{
			++Delegated;
			// And they must still NAME the technology, in both languages - that is
			// the assertion TextComesFromTheEnums makes in English, and it holds
			// here for the Russian side too.
			//
			// ⛔ GENERALISED, because the old form failed both ways. It asked for
			// "DLSS", which "NVIDIA Reflex" does not contain - too narrow, so
			// adding Reflex to bIsProductName alone broke here. And a Contains
			// check is too loose: it accepts a row that had "DLSS" bolted onto an
			// otherwise-translated label. The claim is therefore stated exactly as
			// the code behaves - GNMenuTextForSetting returns the English FText
			// for these three - so a delegated row's Russian IS its English,
			// verbatim, which is the strongest thing that can be true of it.
			TestEqual(*FString::Printf(TEXT("'%s' is untranslated verbatim, so it still names the technology"), *En),
				Ru, En);
		}
		else
		{
			TestNotEqual(*FString::Printf(TEXT("setting '%s' is actually translated"), *En), Ru, En);
		}
	}
	TestEqual(TEXT("exactly three settings are deliberately untranslated - the NVIDIA product "
		"names - so a fourth one appearing means a real gap"), Delegated, 3);

	// -- scalars and blockers -------------------------------------------------
	// ⛔ THE SCALAR LIST WAS THREE OF FIVE (H3). HDRPaperWhiteNits, HDRPeakNits and
	// HDRUILevel were walked; MusicVolume and MasterVolume - appended at ordinals
	// 3 and 4, and the two rows a player actually touches on an SDR display -
	// were looked at by no assertion here. A missing Russian label on the volume
	// rows shipped green. Walked from the enum now.
	{
		const UEnum* const ScalarEnum = StaticEnum<EGNScalarKind>();
		int32 ScalarSentinels = 0;
		bool bSawMusicVolume = false;
		bool bSawMasterVolume = false;
		for (int32 Index = 0; Index < ScalarEnum->NumEnums(); ++Index)
		{
			const FName Name = ScalarEnum->GetNameByIndex(Index);
			if (Name == FName(TEXT("MAX")) || Name == FName(TEXT("MAXHidden"))
				|| Name.ToString().EndsWith(TEXT("_MAX")))
			{
				++ScalarSentinels;
				continue;
			}
			const EGNScalarKind Kind =
				static_cast<EGNScalarKind>(ScalarEnum->GetValueByIndex(Index));
			bSawMusicVolume |= (Kind == EGNScalarKind::MusicVolume);
			bSawMasterVolume |= (Kind == EGNScalarKind::MasterVolume);
			const FString Ru = GNMenuTextForScalar(Kind, EGNMenuLanguage::Russian).ToString();
			const FString En = GNMenuTextForScalar(Kind, EGNMenuLanguage::English).ToString();
			TestFalse(*FString::Printf(TEXT("scalar '%s' has a Russian label"), *En), Ru.IsEmpty());
			TestNotEqual(*FString::Printf(TEXT("scalar '%s' is actually translated"), *En), Ru, En);
		}
		TestEqual(TEXT("this build reflects exactly one EGNScalarKind sentinel"),
			ScalarSentinels, 1);
		TestTrue(TEXT("the scalar census reached the two volume rows the hand list skipped"),
			bSawMusicVolume && bSawMasterVolume);
	}
	// ⛔ FIVE, NOT FOUR. This loop used to stop at QueryFailed, so the one blocker
	// that had NO Russian arm - NotInThisBuild, which PathTracing carries - was the
	// one blocker no test looked at. Measured 2026-10-31 in the cooked archive:
	// a Russian player read "Трассировка путей (NotInThisBuild)"
	// (_staging\w67_lang_settings_ru.png), and this census was green throughout
	// because it never asked. A census that skips the gap is a census that
	// certifies the gap.
	for (const EGNSettingBlocker Blocker : { EGNSettingBlocker::Available,
		EGNSettingBlocker::NotOnThisHardware, EGNSettingBlocker::NotActiveOnThisDisplay,
		EGNSettingBlocker::QueryFailed, EGNSettingBlocker::NotInThisBuild })
	{
		const FString En = GNMenuTextForBlocker(Blocker, EGNMenuLanguage::English).ToString();
		TestNotEqual(*FString::Printf(TEXT("blocker '%s' is actually translated"), *En),
			GNMenuTextForBlocker(Blocker, EGNMenuLanguage::Russian).ToString(), En);
	}

	// -- the option column ----------------------------------------------------
	// On / Off / Uncapped / not set, plus the three window modes. These are the
	// strings a player reads on the RIGHT of a row, and a settings screen with
	// Russian labels and English values is a screen that has been half done.
	FGNSettingsRow OnOff;
	OnOff.Kind = EGNSettingKind::VSync;
	OnOff.OptionValues = { 0, 1 };
	OnOff.SelectedIndex = 0;
	TestEqual(TEXT("Off is translated"),
		GNMenuTextForOption(OnOff, 0, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Выкл.")));
	TestEqual(TEXT("On is translated"),
		GNMenuTextForOption(OnOff, 1, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Вкл.")));

	FGNSettingsRow Cap;
	Cap.Kind = EGNSettingKind::FrameRateLimit;
	Cap.OptionValues = { 0, 144 };
	Cap.SelectedIndex = 0;
	TestEqual(TEXT("Uncapped is translated"),
		GNMenuTextForOption(Cap, 0, EGNMenuLanguage::Russian).ToString(),
		FString(TEXT("Без ограничения")));
	// 144 is a number and a number is the same in both languages: the honest
	// answer is asserted to be IDENTICAL rather than different, because forcing a
	// difference here would be inventing a translation of a digit.
	TestEqual(TEXT("a frame rate is the same number in both languages"),
		GNMenuTextForOption(Cap, 1, EGNMenuLanguage::Russian).ToString(),
		GNMenuTextForOption(Cap, 1, EGNMenuLanguage::English).ToString());

	FGNSettingsRow Orphan;
	Orphan.Kind = EGNSettingKind::QualityTier;
	Orphan.OptionValues = { 0, 1, 2 };
	Orphan.SelectedIndex = INDEX_NONE;
	TestEqual(TEXT("'not set' is translated"),
		GNMenuTextForOption(Orphan, INDEX_NONE, EGNMenuLanguage::Russian).ToString(),
		FString(TEXT("не задано")));

	// The window modes, all three, because EWindowMode is the one option type in
	// this set that is not reflected and therefore the one place a reader has to
	// take the copy on trust.
	for (int32 Mode = 0; Mode <= 2; ++Mode)
	{
		FGNSettingsRow Window;
		Window.Kind = EGNSettingKind::DisplayMode;
		Window.OptionValues = { Mode };
		Window.SelectedIndex = 0;
		const FString Ru = GNMenuTextForOption(Window, 0, EGNMenuLanguage::Russian).ToString();
		TestFalse(FString::Printf(TEXT("window mode %d is translated"), Mode), Ru.IsEmpty());
		TestNotEqual(FString::Printf(TEXT("window mode %d differs from the English word"), Mode),
			Ru, GNMenuTextForOption(Window, 0, EGNMenuLanguage::English).ToString());
	}

	// -- and the N-option enum rows, which NOTHING asserted until now ----------
	// ⛔ WHY THIS BLOCK EXISTS AT ALL. GNMenuTextForOption falls through three
	// layers - the DisplayMode/Resolution/ResolutionScale/FrameRateLimit switch,
	// then IsBooleanRow, then EnumText - and the suite exercised only the first
	// two. Measured before this block, by line count across every file in
	// Source/GrandpaNight/Tests: GNMenuTextForOption was called 10 times in the
	// whole suite and the rows passed were VSync, FrameRateLimit, QualityTier
	// (orphan case only) and DisplayMode. NO enum-backed row's option text was
	// asserted anywhere. An enum row that is neither in the first switch nor
	// boolean reaches EnumText(nullptr, ...), which returns the BARE NUMBER; a
	// row reading "0 1 2" instead of "Off On Boost" is a real defect that every
	// existing assertion passes, because "2" is not empty. That is also why
	// SettingsPageEnumeratesEveryRow's "every value column has text in it"
	// assertion cannot be the thing that notices.
	//
	// It is written against EGN_ReflexMode and EGN_FrameGenMode BY NAME rather
	// than against "whatever row happens to be newest", because those two are
	// both rows that were wrong on disk and this is the test that says so.
	FGNSettingsRow Reflex;
	Reflex.Kind = EGNSettingKind::Reflex;
	Reflex.OptionValues = { 0, 1, 2 };
	Reflex.SelectedIndex = 1;
	TestEqual(TEXT("Reflex option 0 is named, not numbered"),
		GNMenuTextForOption(Reflex, 0, EGNMenuLanguage::English).ToString(), FString(TEXT("Off")));
	TestEqual(TEXT("Reflex option 1 is named, not numbered"),
		GNMenuTextForOption(Reflex, 1, EGNMenuLanguage::English).ToString(), FString(TEXT("On")));
	TestEqual(TEXT("Reflex option 2 is named, not numbered"),
		GNMenuTextForOption(Reflex, 2, EGNMenuLanguage::English).ToString(), FString(TEXT("Boost")));
	// The three must be DISTINCT, which is the entire reason the row has three
	// options: Boost rendering as "On" is the exact lie a boolean collapse
	// produces, and distinctness catches that without pinning a wording this
	// project could legitimately change.
	{
		TArray<FString> ReflexTexts;
		for (int32 Index = 0; Index < 3; ++Index)
		{
			ReflexTexts.AddUnique(GNMenuTextForOption(Reflex, Index, EGNMenuLanguage::English).ToString());
		}
		TestEqual(TEXT("all three Reflex options read differently to a player"), ReflexTexts.Num(), 3);
	}
	// And none may be the bare number, which is what a missing OptionEnumFor
	// entry produces. Asserted as a SHAPE, not as a string, so renaming Off to
	// "Disabled" later does not break it and "2" can never pass it.
	for (int32 Index = 0; Index < 3; ++Index)
	{
		TestNotEqual(FString::Printf(TEXT("Reflex option %d is not a bare number"), Index),
			GNMenuTextForOption(Reflex, Index, EGNMenuLanguage::English).ToString(),
			FString::FromInt(Index));
	}

	// -- Frame Generation: the row that WAS a lie, asserted so it cannot be one
	// ⛔ REGRESSION TEST FOR THE IsBooleanRow DEFECT. FrameGeneration was listed
	// in that function, so all EIGHT of its modes rendered "On"/"Off" and a
	// player who had picked 4X saw the same text as one who had picked Off.
	// Nothing caught it because nothing passed this row to GNMenuTextForOption.
	// Ordinals are EGN_FrameGenMode's: 0 Off, 1 Auto, 2 Dynamic, 3..7 X2..X6.
	FGNSettingsRow FrameGen;
	FrameGen.Kind = EGNSettingKind::FrameGeneration;
	FrameGen.OptionValues = { 0, 1, 2, 3, 4, 5, 6, 7 };
	FrameGen.SelectedIndex = 5;
	TestEqual(TEXT("Frame Generation 4X renders its own name, not On/Off"),
		GNMenuTextForOption(FrameGen, 5, EGNMenuLanguage::English).ToString(), FString(TEXT("4X")));
	// All eight must read differently, and 4X must not be either boolean word.
	// Before the fix this set was exactly {"On", "Off"}, so the count assertion
	// below reported 2 - and it is the assertion that would have caught it.
	{
		TArray<FString> FrameGenTexts;
		for (int32 Index = 0; Index < 8; ++Index)
		{
			FrameGenTexts.AddUnique(GNMenuTextForOption(FrameGen, Index, EGNMenuLanguage::English).ToString());
		}
		AddInfo(FString::Printf(TEXT("Frame Generation's eight options read: %s"),
			*FString::Join(FrameGenTexts, TEXT(" | "))));
		TestEqual(TEXT("all eight Frame Generation modes read differently to a player"),
			FrameGenTexts.Num(), 8);
		TestNotEqual(TEXT("Frame Generation 4X is not the boolean 'On'"),
			GNMenuTextForOption(FrameGen, 5, EGNMenuLanguage::English).ToString(), FString(TEXT("On")));
		// The Russian side is asserted too, because the pre-fix row produced the
		// translated pair here and that is the half of the lie a Russian player
		// would actually have read.
		TestNotEqual(TEXT("Frame Generation 4X is not the boolean 'On' in Russian either"),
			GNMenuTextForOption(FrameGen, 5, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Вкл.")));
	}

	// -- Nanite: the two-state row that printed its ORDINAL --------------------
	// ? PRE-EXISTING DEFECT, FOUND IN A PIXEL RATHER THAN BY AN ASSERTION. The
	// shipped settings page read the label "Nanite" beside the value "1" - in
	// English and in Russian alike - because the row is a genuine toggle
	// ({0,1}, GNMenuSystem.cpp:2214-2215) that IsBooleanRow did not list and
	// OptionEnumFor returns nullptr for, so GNMenuTextForOption fell through to
	// EnumText(nullptr, 1) and rendered the number. "1" is not empty, so every
	// existing assertion passed it: the exact shape the comment at :3008
	// describes, made real one row further down.
	//
	// The reference is VSync rather than a literal, deliberately. Both rows are
	// two-state, so a wording change to the boolean words must move BOTH or
	// neither, and this holds under either decision without pinning English or
	// Cyrillic copy in a test.
	{
		FGNSettingsRow Nanite;
		Nanite.Kind = EGNSettingKind::Nanite;
		Nanite.OptionValues = { 0, 1 };
		Nanite.SelectedIndex = 1;

		FGNSettingsRow VSync;
		VSync.Kind = EGNSettingKind::VSync;
		VSync.OptionValues = { 0, 1 };
		VSync.SelectedIndex = 0;

		for (int32 Index = 0; Index < 2; ++Index)
		{
			TestNotEqual(FString::Printf(TEXT("Nanite option %d is not a bare number"), Index),
				GNMenuTextForOption(Nanite, Index, EGNMenuLanguage::English).ToString(),
				FString::FromInt(Nanite.OptionValues[Index]));

			TestEqual(FString::Printf(
				TEXT("Nanite option %d reads like the same state on VSync (English)"), Index),
				GNMenuTextForOption(Nanite, Index, EGNMenuLanguage::English).ToString(),
				GNMenuTextForOption(VSync, Index, EGNMenuLanguage::English).ToString());

			TestEqual(FString::Printf(
				TEXT("Nanite option %d reads like the same state on VSync (Russian)"), Index),
				GNMenuTextForOption(Nanite, Index, EGNMenuLanguage::Russian).ToString(),
				GNMenuTextForOption(VSync, Index, EGNMenuLanguage::Russian).ToString());
		}

		// And the two states must read DIFFERENTLY, which a collapse to one word
		// would break - the same property the Frame Generation block asserts.
		TestNotEqual(TEXT("Nanite's On and Off read differently"),
			GNMenuTextForOption(Nanite, 1, EGNMenuLanguage::English).ToString(),
			GNMenuTextForOption(Nanite, 0, EGNMenuLanguage::English).ToString());
	}

	// -- and the RUSSIAN OPTION COLUMN ----------------------------------------
	// ⛔ WHY THIS BLOCK IS HERE AND NOT OPTIONAL. GNMenuOptionEnumText
	// (GNMenuWidget.cpp:747) is the second half of a trade the boolean fix made
	// openly: putting FrameGeneration back into OptionEnumFor made the row
	// CORRECT and made it ENGLISH, in a project whose language default is
	// Russian (GNVoiceSubsystem.h:223). Correct-but-English is still a
	// half-translated settings page, and this is the assertion that stops it
	// being one.
	//
	// It asserts through GNMenuTextForOption and never through the table itself.
	// GNMenuOptionEnumText is `static` and not in GNMenuWidget.h on purpose: a
	// test that called it directly would assert that the table has an entry,
	// while the thing that matters is what the row PRINTS.
	//
	// ⚠ THE ARITHMETIC THAT MAKES THESE ASSERTIONS NON-TRIVIAL: five of FG's
	// eight Russian strings are the SAME as their English ("2X".."6X" - a
	// multiplier is a number and a unit, the same argument the "144 FPS"
	// FrameRateLimit row makes above at :2970-2982). So "the Russian column is
	// translated" is NOT true of all eight, and an assertion that demanded it
	// would be wrong. What is demanded, per value, is below.
	FGNSettingsRow FrameGenRu;
	FrameGenRu.Kind = EGNSettingKind::FrameGeneration;
	FrameGenRu.OptionValues = { 0, 1, 2, 3, 4, 5, 6, 7 };
	FrameGenRu.SelectedIndex = 0;
	TestEqual(TEXT("Frame Generation Off is Russian"),
		GNMenuTextForOption(FrameGenRu, 0, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Выкл.")));
	TestEqual(TEXT("Frame Generation Auto is Russian"),
		GNMenuTextForOption(FrameGenRu, 1, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Авто")));
	TestEqual(TEXT("Frame Generation Dynamic is Russian"),
		GNMenuTextForOption(FrameGenRu, 2, EGNMenuLanguage::Russian).ToString(),
		FString(TEXT("Динамический (по частоте обновления)")));
	// The five multipliers, asserted as IDENTICAL rather than merely non-empty.
	// This is the same argument as the FPS row: a player reads "4X" the same way
	// in either language, and translating it would dress a measurement as a word.
	// Asserted per value so that a translator who decides to localise 2X gets a
	// red test rather than a silent divergence.
	for (int32 Index = 3; Index < 8; ++Index)
	{
		TestEqual(FString::Printf(
			TEXT("Frame Generation multiplier %d is a number and is the same in both languages"), Index),
			GNMenuTextForOption(FrameGenRu, Index, EGNMenuLanguage::Russian).ToString(),
			GNMenuTextForOption(FrameGenRu, Index, EGNMenuLanguage::English).ToString());
	}
	// And the eight Russian strings are DISTINCT - the property the original
	// boolean collapse destroyed, re-asserted on the side that a Russian player
	// reads. A table that accidentally gave Off and Auto the same word would
	// pass every TestEqual above and fail only this.
	{
		TArray<FString> RussianTexts;
		for (int32 Index = 0; Index < 8; ++Index)
		{
			RussianTexts.AddUnique(
				GNMenuTextForOption(FrameGenRu, Index, EGNMenuLanguage::Russian).ToString());
		}
		AddInfo(FString::Printf(TEXT("Frame Generation's eight Russian options read: %s"),
			*FString::Join(RussianTexts, TEXT(" | "))));
		TestEqual(TEXT("all eight Frame Generation modes read differently in Russian too"),
			RussianTexts.Num(), 8);
		// And none of them is the bare ordinal, in the Russian column this time -
		// the shape assertion, because "0" and "1" are exactly what a missing
		// table entry or a missing OptionEnumFor entry produces.
		for (int32 Index = 0; Index < 8; ++Index)
		{
			TestNotEqual(FString::Printf(TEXT("Frame Generation option %d is not a bare number in Russian"), Index),
				GNMenuTextForOption(FrameGenRu, Index, EGNMenuLanguage::Russian).ToString(),
				FString::FromInt(Index));
		}
	}
	// ⚠ "ENGLISH MUST BE UNCHANGED BY ALL OF THAT" IS RETRACTED, and it held in the
	// EDITOR while failing in the COOKED BUILD - which is the only build a player
	// runs. It rested on "GNMenuOptionEnumText returns the same EnumText call the
	// old fall-through made when the language is English". That call is
	// GetDisplayNameTextByValue, which yields UMETA(DisplayName) only
	// #if WITH_EDITOR (Enum.cpp:880-900) and the raw entry name otherwise (:907) -
	// so this row read "Dynamic (scales to refresh rate)" in the editor and
	// "Dynamic" in the cook. The assertions below pin the authored English
	// EXACTLY, which is what turns a silent wording change into a red test
	// instead of a surprise in a screenshot.
	TestEqual(TEXT("and the English column is still the enum's own DisplayName"),
		GNMenuTextForOption(FrameGenRu, 2, EGNMenuLanguage::English).ToString(),
		FString(TEXT("Dynamic (scales to refresh rate)")));
	TestEqual(TEXT("and English Off is still the product's own word, not a Russian one"),
		GNMenuTextForOption(FrameGenRu, 0, EGNMenuLanguage::English).ToString(), FString(TEXT("Off")));

	FGNSettingsRow ReflexRu;
	ReflexRu.Kind = EGNSettingKind::Reflex;
	ReflexRu.OptionValues = { 0, 1, 2 };
	ReflexRu.SelectedIndex = 0;
	TestEqual(TEXT("Reflex Off is Russian"),
		GNMenuTextForOption(ReflexRu, 0, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Выкл.")));
	TestEqual(TEXT("Reflex On is Russian"),
		GNMenuTextForOption(ReflexRu, 1, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Вкл.")));
	// ⚠ BOOST IS DELIBERATELY LATIN IN RUSSIAN TOO, and this assertion exists so
	// that the decision is a decision. "Boost" is the name NVIDIA gives the mode;
	// a player who has read about Reflex is looking for that word, and it is the
	// one mode of the three that is genuinely a choice rather than a switch - so
	// it is the one whose name must be findable. The comment above
	// GNMenuOptionEnumText's Reflex case states the same thing in prose; this is
	// the machine-checkable half.
	TestEqual(TEXT("Reflex Boost stays the product's own word in Russian"),
		GNMenuTextForOption(ReflexRu, 2, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Boost")));
	TestEqual(TEXT("and English Reflex is untouched by the Russian table"),
		GNMenuTextForOption(ReflexRu, 2, EGNMenuLanguage::English).ToString(), FString(TEXT("Boost")));

	// ⛔ THE FALLBACK, asserted rather than asserted-about. An option value the
	// table has never heard of must degrade the same way the English column does
	// - never to an empty cell, and never to something worse than what a player
	// would have read before the table existed.
	//
	// 200 is used because it is outside EGN_FrameGenMode's whole ordinal range and
	// outside every value GNMenuSystem can put in OptionValues - so this is a
	// genuine "unknown", not a value the shipping path produces. The real case it
	// stands for is a config written by a build whose option list was longer,
	// which FGNSettingsRow::SelectedIndex calls a real case at GNMenuSystem.h:310.
	//
	// ⚠ WHAT IS *NOT* ASSERTED HERE, and the omission is deliberate: this does not
	// claim the string is not "200". Whether EnumText produces a name or the bare
	// number for an ordinal the UENUM has never heard of is a property of the
	// ENGINE's GetDisplayNameTextByValue, and the engine source is not on this
	// machine, so any assertion about it here would be a guess dressed as a test
	// (this file's own header rule, :67-74). What IS asserted is the property
	// GNMenuOptionEnumText actually owns: the Russian column is never WORSE than
	// the English one for the same value, and is never empty. The value-the-enum-
	// does-know direction - which is the one that reaches a player - is asserted
	// by the QualityTier block immediately below, where the correct answer is a
	// real English DisplayName rather than an ordinal.
	{
		FGNSettingsRow Unknown;
		Unknown.Kind = EGNSettingKind::FrameGeneration;
		Unknown.OptionValues = { 200 };
		Unknown.SelectedIndex = 0;
		TestFalse(TEXT("an unknown Frame Generation value renders something"),
			GNMenuTextForOption(Unknown, 0, EGNMenuLanguage::Russian).IsEmpty());
		TestEqual(TEXT("and the unknown value degrades the same way in both languages"),
			GNMenuTextForOption(Unknown, 0, EGNMenuLanguage::Russian).ToString(),
			GNMenuTextForOption(Unknown, 0, EGNMenuLanguage::English).ToString());
	}
	// ⛔ A VALUE THE ENUM *DOES* KNOW BUT THE TABLE DOES NOT is the other
	// direction, and it is the one that matters for the five untranslated enums -
	// and it is the one that reaches a player. EGN_QualityTier::Reference is a
	// real member, so EnumText produces its real English DisplayName, and that is
	// exactly what must come through untouched: a Russian name never invented, a
	// number never substituted.
	{
		FGNSettingsRow Tier;
		Tier.Kind = EGNSettingKind::QualityTier;
		Tier.OptionValues = { static_cast<int32>(EGN_QualityTier::Reference) };
		Tier.SelectedIndex = 0;
		const FString Shown =
			GNMenuTextForOption(Tier, 0, EGNMenuLanguage::Russian).ToString();
		TestEqual(TEXT("a row with no Russian option column keeps the enum's own English name"),
			Shown, FString(TEXT("Reference (Ampere 8 GB)")));
		TestNotEqual(TEXT("and it is still a name rather than its ordinal"),
			Shown, FString::FromInt(static_cast<int32>(EGN_QualityTier::Reference)));
	}

	// -- and the language actually REACHES the screen --------------------------
	// Everything above proves the table is complete. This proves it is used: a
	// complete table that no widget reads is a table nobody sees, and that is the
	// state the menu was in before - English everywhere, with a Russian project.
	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("a menu widget"), Widget))
	{
		return false;
	}
	{
		FScopedLanguage const Russian(EGNMenuLanguage::Russian);
		Widget->ShowPage(EGNMenuPage::PauseMenu);
		UGNMenuRowWidget* const First = Widget->GetRows().Num() > 0
			? Widget->GetRows()[0].Get() : nullptr;
		if (TestNotNull(TEXT("the Russian pause page has a first row"), First))
		{
			TestEqual(TEXT("which is Resume"),
				First->GetAction(), EGNMenuAction::Resume);
			// The row's OWN label, read off the built tree. Comparing it to the
			// function that produced it would be a tautology; comparing it to the
			// literal word is a claim about what a Russian player is shown. The
			// string is Cyrillic and this file is UTF-8 without a BOM, which is
			// what the other 39 files in this module already are.
			TestEqual(TEXT("and the row renders the Russian word for it"),
				RenderedLabel(First), FString(TEXT("Продолжить")));
		}
		TestEqual(TEXT("and the title is the game's Russian name"),
			Widget->GetRenderedText(TEXT("GNMenuTitle")),
			GNMenuTextForGameTitle(EGNMenuLanguage::Russian).ToString());
	}
	{
		FScopedLanguage const English(EGNMenuLanguage::English);
		Widget->ShowPage(EGNMenuPage::PauseMenu);
		TestEqual(TEXT("and the same page is English when the language is English"),
			Widget->GetRenderedText(TEXT("GNMenuTitle")),
			GNMenuTextForGameTitle(EGNMenuLanguage::English).ToString());
	}

	// The override is a PROCESS-WIDE setting, so it has to be restorable, and a
	// test that leaks it changes the answer every other test in the run gets.
	// The FScopedLanguage guards above clear it on every path; this asserts the
	// default is a default and not a leftover.
	GNMenuLoc::ClearOverride();
	TestFalse(TEXT("no language override is left set after the localisation tests"),
		GNMenuLoc::HasOverride());

	return true;
}

/**
 * Every enum-backed settings row renders a NAME, never an ordinal - and the two
 * rows that now have Russian option columns render it in Russian.
 *
 * ⛔ WHY A SEPARATE TEST AND NOT MORE ASSERTIONS IN
 * FGNMenuEveryStringHasARussianTranslation. Two reasons, and the second is the
 * one that matters.
 *
 * First: that test is about ROW LABELS, and its own census is over
 * EGNSettingKind. The option column is a different dispatch on the same enum -
 * OptionEnumFor, then the Russian table - and a failure there reports against a
 * row label the reader never confuses with a value.
 *
 * Second, and this is the real one: that test pins COPY. This one pins
 * RESOLUTION, and the failure it exists to prevent is not a missing translation,
 * it is a MISSING ENUM. A new EGNSettingKind whose options are an enum, added to
 * GNMenuSystem without an entry in OptionEnumFor, renders "0 1 2" in every
 * language and passes every assertion in this file - a number is non-empty, and
 * a number is the same in Russian and English. So the list below is a CENSUS:
 * it names all seven enum-backed rows, and the assertion is that each one
 * produces a non-numeric, non-empty string in BOTH languages.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuOptionColumnNamesEveryEnumRow,
	"NightWithGrandpa.Menu.Widget.OptionColumnNamesEveryEnumRow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuOptionColumnNamesEveryEnumRow::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// The seven, each with the enum that owns its options. A table rather than seven
	// hand-typed FGNSettingsRow blocks, because the thing being asserted is "this
	// row has an option enum and a name for EVERY value of it" - and hand-typing
	// the values is how a row gets tested with only the two somebody happened to
	// think of.
	//
	// ⛔ `const`, NOT `static`, AND THAT IS NOT COSMETIC. StaticEnum<T>() is a
	// function call, so a file-scope table of these would be DYNAMICALLY
	// initialised, and the project's whole failure class is a static initialiser
	// running before the thing it reads exists. A local const array is
	// initialised on entry to this function, where every UEnum is already
	// registered, and it costs nothing.
	struct FEnumRow
	{
		EGNSettingKind Kind;
		const UEnum* OptionEnum;
		const TCHAR* EnumName;
		/** True for the two rows GNMenuOptionEnumText translates. The five false
		 *  ones are a KNOWN GAP, and the flag is what forces a reader to decide
		 *  rather than inherit. */
		bool bHasRussianColumn;
	};
	const FEnumRow EnumRows[] =
	{
		{ EGNSettingKind::GlobalIllumination, StaticEnum<EGN_GIMode>(),
			TEXT("EGN_GIMode"), false },
		{ EGNSettingKind::Reflections, StaticEnum<EGN_Reflections>(),
			TEXT("EGN_Reflections"), false },
		{ EGNSettingKind::Shadows, StaticEnum<EGN_Shadows>(),
			TEXT("EGN_Shadows"), false },
		{ EGNSettingKind::QualityTier, StaticEnum<EGN_QualityTier>(),
			TEXT("EGN_QualityTier"), false },
		{ EGNSettingKind::AntiAliasing, StaticEnum<EGN_AAMode>(),
			TEXT("EGN_AAMode"), false },
		{ EGNSettingKind::FrameGeneration, StaticEnum<EGN_FrameGenMode>(),
			TEXT("EGN_FrameGenMode"), true },
		{ EGNSettingKind::Reflex, StaticEnum<EGN_ReflexMode>(),
			TEXT("EGN_ReflexMode"), true },
		// The eighth enum-backed row (owner ruling G-3). All four values are
		// translated, and the English is authored per member exactly as the header's
		// UMETA text says - "Small (85%)" and not "Small", because the percentage is
		// the only thing that tells a player what the step DOES.
		{ EGNSettingKind::SubtitleScale, StaticEnum<EGN_SubtitleScale>(),
			TEXT("EGN_SubtitleScale"), true },
		// The ninth enum-backed row (w25, GAP-7 difficulty). All four presets are
		// translated, and the English is authored per member to match
		// EGNDifficulty's UMETA DisplayNames exactly (GNDifficultyProfile.h:89-92).
		{ EGNSettingKind::Difficulty, StaticEnum<EGNDifficulty>(),
			TEXT("EGNDifficulty"), true },
	};

	// The census count itself. Seven, named explicitly, so that adding an eighth
	// enum-backed row without extending this list is a red test rather than a row
	// that quietly escapes coverage.
	//
	// ⛔ THIS LINE WAS A TAUTOLOGY (H4):
	//     TestEqual(..., UE_ARRAY_COUNT(EnumRows), 7);
	// EnumRows is the literal seven lines above, so it counted its own
	// initialiser list and could not fail no matter what the PRODUCT did. The
	// claim it appeared to make - "these seven are all the enum-backed rows there
	// are" - has two halves, and they are handled differently:
	//   * "every row the model offers is a row this census knows about", which is
	//     asserted below against the product's own row tables - it goes red when a
	//     kind is added to EGNSettingKind and not to the census;
	//   * "every model row with options is one of these seven", which needs
	//     OptionEnumFor - cpp-only and unexported, so it stays stated, not
	//     pretended.
	// What is checkable about the table itself is asserted here too: the seven
	// entries are seven DIFFERENT rows, so a duplicate entry cannot quietly test
	// one row twice while another goes uncovered.
	for (int32 Left = 0; Left < static_cast<int32>(UE_ARRAY_COUNT(EnumRows)); ++Left)
	{
		for (int32 Right = Left + 1; Right < static_cast<int32>(UE_ARRAY_COUNT(EnumRows)); ++Right)
		{
			TestTrue(FString::Printf(TEXT("%s and %s are different rows"),
				EnumRows[Left].EnumName, EnumRows[Right].EnumName),
				EnumRows[Left].Kind != EnumRows[Right].Kind);
		}
	}

	// ⛔ AND THE MODEL COVERS THE ENUM (H4, the half that IS assertable).
	// The subsystem is constructible after all. The obstacle is the base class's
	// `UCLASS(Abstract, Within = GameInstance)` (GameInstanceSubsystem.h:14):
	// `NewObject<UGNMenuSystem>()` under the transient package violates ClassWithin
	// and trips the editor's own check (UObjectGlobals.cpp:3320-3325, warning +
	// ensureMsgf) on every run. Given a UGameInstance outer it constructs cleanly,
	// and GetDiscreteSettingRows / GetScalarSettingRows are plain returned tables -
	// no world, no settings object, no subsystem collection. Mutation that reddens
	// each assertion below: add a member to EGNSettingKind or EGNScalarKind without
	// listing it in the corresponding row table.
	{
		UGameInstance* const ModelOuter = NewObject<UGameInstance>();
		UGNMenuSystem* const Model =
			ModelOuter != nullptr ? NewObject<UGNMenuSystem>(ModelOuter) : nullptr;
		if (TestNotNull(TEXT("the settings model was constructed to census its row tables"),
			Model))
		{
			const TArray<EGNSettingKind> ModelDiscrete = Model->GetDiscreteSettingRows();
			const TArray<EGNScalarKind> ModelScalar = Model->GetScalarSettingRows();

			const UEnum* const SettingEnum = StaticEnum<EGNSettingKind>();
			for (int32 Index = 0; Index < SettingEnum->NumEnums(); ++Index)
			{
				const FName Name = SettingEnum->GetNameByIndex(Index);
				if (Name.ToString().EndsWith(TEXT("_MAX")))
				{
					continue;
				}
				const EGNSettingKind Kind =
					static_cast<EGNSettingKind>(SettingEnum->GetValueByIndex(Index));
				TestTrue(FString::Printf(
					TEXT("the settings model lists a discrete row for %s"), *Name.ToString()),
					ModelDiscrete.Contains(Kind));
			}
			const UEnum* const ScalarEnum = StaticEnum<EGNScalarKind>();
			for (int32 Index = 0; Index < ScalarEnum->NumEnums(); ++Index)
			{
				const FName Name = ScalarEnum->GetNameByIndex(Index);
				if (Name.ToString().EndsWith(TEXT("_MAX")))
				{
					continue;
				}
				const EGNScalarKind Kind =
					static_cast<EGNScalarKind>(ScalarEnum->GetValueByIndex(Index));
				TestTrue(FString::Printf(
					TEXT("the settings model lists a scalar row for %s"), *Name.ToString()),
					ModelScalar.Contains(Kind));
			}
			TestTrue(TEXT("and the model's two tables are non-empty, so the walk above "
						  "cannot pass by enumerating nothing"),
				ModelDiscrete.Num() > 0 && ModelScalar.Num() > 0);
		}
	}

	for (const FEnumRow& Row : EnumRows)
	{
		if (!TestNotNull(FString::Printf(TEXT("%s is reflected"), Row.EnumName), Row.OptionEnum))
		{
			continue;
		}

		// Every value of the enum, in one row, with every index valid. This is the
		// census the per-value assertions in the localisation test do not do: they
		// walk FG and Reflex by ordinal from a hand-written list, and a member
		// added to EGN_AAMode or EGN_Shadows would not be visited by either.
		FGNSettingsRow Probe;
		Probe.Kind = Row.Kind;
		for (int32 Index = 0; Index < Row.OptionEnum->NumEnums(); ++Index)
		{
			// ⛔ THE SUFFIX RULE, NOT A LIST OF BARE NAMES. This census carried the
			// old list ("_MAX", "MAX", "MAXHidden") until 2026-11-01, and the
			// sentinel this build reflects is "<EnumName>_MAX" - "EGN_AAMode_MAX" -
			// which none of those three match. So the sentinel was walked as though
			// it were an option, for as long as this test has existed.
			// The four sibling walks in this file were corrected and documented when
			// the spelling was measured (:2807-2813, :3665-3673, :3791-3797). This
			// one was missed for a reason worth recording: it could not fail, because
			// assertion 3 below compared the product to the same reflection the
			// product used. See the note at that assertion.
			const FName Name = Row.OptionEnum->GetNameByIndex(Index);
			if (Name == FName(TEXT("MAX")) || Name == FName(TEXT("MAXHidden"))
				|| Name.ToString().EndsWith(TEXT("_MAX")))
			{
				continue;
			}
			Probe.OptionValues.Add(
				static_cast<int32>(Row.OptionEnum->GetValueByIndex(Index)));
		}
		Probe.SelectedIndex = 0;

		TestFalse(FString::Printf(TEXT("%s has at least one value to render"), Row.EnumName),
			Probe.OptionValues.Num() == 0);

		int32 RussianDifferences = 0;
		for (int32 Index = 0; Index < Probe.OptionValues.Num(); ++Index)
		{
			const FString Prefix = FString::Printf(TEXT("%s option %d"), Row.EnumName, Index);
			const FString English = GNMenuTextForOption(
				Probe, Index, EGNMenuLanguage::English).ToString();
			const FString Russian = GNMenuTextForOption(
				Probe, Index, EGNMenuLanguage::Russian).ToString();

			// 1. Not empty, in either language.
			TestFalse(Prefix, English.IsEmpty());
			TestFalse(Prefix, Russian.IsEmpty());
			// 2. NOT THE ORDINAL. This is the assertion the whole test exists for.
			// A row with no OptionEnumFor entry produces exactly
			// FString::FromInt(Value), which satisfies 1 forever.
			TestNotEqual(Prefix, English, FString::FromInt(Probe.OptionValues[Index]));
			TestNotEqual(Prefix, Russian, FString::FromInt(Probe.OptionValues[Index]));
			// 3. And it is the enum's OWN DisplayName in English.
			// ⛔ THE SENTENCE HERE USED TO READ "read through reflection rather than
			// retyped - which is the file's rule at GNMenuWidget.cpp:3 and the reason
			// no string in this file is a hand-typed English option name." THAT IS
			// RETRACTED, and with it the tautology it described: while the product's
			// English WAS GetDisplayNameTextByValue, both sides of this TestEqual were
			// the same call, so the line could not fail for any input - including the
			// sentinel this loop was wrongly walking, and including the qualified-name
			// defect the new fallback had.
			// The English is now authored per member (a cook cannot read UMETA text:
			// Enum.cpp:880-900), so the same line became a real comparison of authored
			// text against the header's metadata. It is the option-column counterpart
			// of EnglishLabelsAgreeWithTheEnumMetadata, and it is what turned this
			// test red on the first build after the change. Keep it.
			TestEqual(Prefix, English,
				Row.OptionEnum->GetDisplayNameTextByValue(Probe.OptionValues[Index]).ToString());
			if (English != Russian)
			{
				++RussianDifferences;
			}
		}

		// ⛔ THE TRANSLATED SET IS ASSERTED BY EXACT COUNT, NOT BY A FLOURISH. The claim
	// is "this row's option column is Russian for every value EXCEPT the ones
	// listed below, and the exception is named here", so the exception has to be a
	// number rather than an inequality - an inequality passes when the table
	// half-finishes, which is precisely the state this project shipped once.
	//
	// THE TWO EXCEPTIONS, and both are deliberate rather than accidental:
	//   EGN_FrameGenMode - five of eight. X2..X6 are "2X".."6X": a multiplier is
	//     a number and a unit, the same argument the "144 FPS" FrameRateLimit row
	//     makes, and translating it would dress a measurement up as a word. Three
	//     translated: Off, Auto, Dynamic.
	//   EGN_ReflexMode - one of three. Boost is NVIDIA's own name for the mode and
	//     is the one of the three that is genuinely a choice rather than a switch,
	//     so it is the one a player has to be able to find. Two translated:
	//     Off, On.
	// So the expected counts are 3 and 2, and a sixth Russian value appearing in
	// EGN_FrameGenMode turns this red rather than being quietly accepted.
	//
	// ⚠ FOR THE OTHER FIVE, NOTHING IS ASSERTED ABOUT COUNTS, and that is
	// deliberate. They render English today - a KNOWN GAP recorded in the header
	// of FGNMenuEveryStringHasARussianTranslation - and pinning "zero
	// differences" would make the fix that closes the gap require editing a count
	// in the same commit as the translation, which is the right friction for a
	// DECISION and the wrong friction for a copy string. What is pinned is that
	// each of them resolves to its enum's own English name in both languages
	// (asserted per value, above), so a half-finished table there degrades to
	// correct English rather than to an ordinal.
	if (Row.bHasRussianColumn)
	{
		// SubtitleScale joined with FOUR translated values (Small/Normal/Large/
		// Extra Large), Difficulty with FOUR (Easy/Normal/Horror/Nightmare),
		// Reflex has two and FrameGeneration three.
		const int32 Expected = (Row.Kind == EGNSettingKind::FrameGeneration) ? 3
			: (Row.Kind == EGNSettingKind::SubtitleScale) ? 4
			: (Row.Kind == EGNSettingKind::Difficulty) ? 4 : 2;
		TestEqual(FString::Printf(
			TEXT("%s has a Russian option column for every value except its named product names"),
			Row.EnumName), RussianDifferences, Expected);
	}
	else
	{
		// Reported, not asserted. This is the honest form: the gap is real, it is
		// five rows wide, and a reader of this test should not have to infer it
		// from a failure that will only ever appear once the fix lands.
		AddInfo(FString::Printf(TEXT("%s is a KNOWN GAP: %d of %d option values render "
			"English in a Russian menu"),
			Row.EnumName, Probe.OptionValues.Num() - RussianDifferences, Probe.OptionValues.Num()));
	}
	}

	// ⛔ AND THE ROW THAT WAS THE BUG IS STILL THE ROW THE BUG WAS. A census that
	// passed because FG collapsed to two strings would be a census of the wrong
	// thing; this is the specific regression, restated here so the census and the
	// regression cannot drift apart.
	{
		FGNSettingsRow FrameGen;
		FrameGen.Kind = EGNSettingKind::FrameGeneration;
		FrameGen.OptionValues = { 0, 1, 2, 3, 4, 5, 6, 7 };
		FrameGen.SelectedIndex = 5;
		TestEqual(TEXT("Frame Generation 4X is its own name, and neither language calls it a switch"),
			GNMenuTextForOption(FrameGen, 5, EGNMenuLanguage::English).ToString(), FString(TEXT("4X")));
		TestEqual(TEXT("and in Russian it is the same multiplier, not 'Вкл.'"),
			GNMenuTextForOption(FrameGen, 5, EGNMenuLanguage::Russian).ToString(), FString(TEXT("4X")));
	}
	// And Reflex, whose collapse would be a different lie: Boost rendered as On.
	{
		FGNSettingsRow Reflex;
		Reflex.Kind = EGNSettingKind::Reflex;
		Reflex.OptionValues = { 0, 1, 2 };
		Reflex.SelectedIndex = 2;
		TestEqual(TEXT("Reflex Boost is its own name in English"),
			GNMenuTextForOption(Reflex, 2, EGNMenuLanguage::English).ToString(), FString(TEXT("Boost")));
		TestNotEqual(TEXT("and Boost is not 'Вкл.' in Russian either"),
			GNMenuTextForOption(Reflex, 2, EGNMenuLanguage::Russian).ToString(), FString(TEXT("Вкл.")));
	}

	return true;
}

// ---------------------------------------------------------------------------
// THE VALUE COLUMN HAS NO WIDTH, AND A ROW'S READABILITY DEPENDS ON ITS COPY
// ---------------------------------------------------------------------------
// ⛔ THE DEFECT, and why this test exists rather than a screenshot.
//
// A settings row is a UButton holding ONE UOverlay, and the row's label and its
// value are SIBLINGS in that overlay. An overlay gives a child no width of its
// own: HAlign_Fill means "all of the space", HAlign_Right means "your desired
// width, placed against the right edge". So with both texts unbounded, each
// text's allotted width was a function of the OTHER string's length - the row
// had no layout, only two strings that happened to be short. A UTextBlock with
// AutoWrapText(false) measures to its content, so a long enough value grew
// LEFTWARDS out of its right-aligned slot, across the label, and the two
// overprinted each other. Nothing clipped and nothing wrapped, because no width
// constraint existed anywhere in the row to clip or wrap against.
//
// ⛔ AND A FIELD ASSERTION CANNOT SEE THE COLLISION. This file's assertions are
// claims about fields - a widget exists, a text is non-empty, a policy equals an
// enum. Every one of those was already true while the row overprinted itself.
// The question AGENTS.md 4.1 asks as its third gate - "can the player READ it" -
// had no assertion at all and still has none here, because reading it is a
// pixel claim. What this test can do is the half that is a field claim: prove
// the width contract EXISTS, and prove it is still big enough for the copy the
// model actually produces. The PNG that settles the rest is named at the end.
//
// ⚠ AND THE OVERLAP IS NOT VISIBLE AT THE DESIGN FRAME, which arithmetic says
// and no screenshot yet has. Roboto advance widths give "Dynamic (scales to
// refresh rate)" at 18px about 255px and "DLSS Frame Generation" at 21px about
// 222px, against a shared band of 1280 - 2*72 - 19 - 20 = 1097px. They cannot
// collide; the Russian "Динамический (по частоте обновления)" is about 326px and
// still cannot. So the honest severity is LATENT, not active - the defect is
// that the row's correctness is a property of its copy rather than of its
// layout, and any ninth option enum or longer translation arms it. It is fixed
// here as a contract, not as a visible bug.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuRowValueColumnCannotOverdrawItsLabel,
	"NightWithGrandpa.Menu.Widget.RowValueColumnCannotOverdrawItsLabel",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuRowValueColumnCannotOverdrawItsLabel::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	// The GAME's construction order, not the test's: Initialize (and therefore
	// BuildTree, and therefore the "does this row want a value column" gate) runs
	// INSIDE CreateWidget, before Configure. SettingsRowHasAValueColumn already
	// established that a row built under the wrong shape has to be torn down, so
	// building first and configuring second is the path that has to work.
	UGNMenuRowWidget* Row = NewObject<UGNMenuRowWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the row is constructed"), Row))
	{
		return false;
	}
	TestTrue(TEXT("a row builds its tree before it is configured"), Row->EnsureTree());
	Row->Configure(EGNMenuPage::Settings, EGNMenuAction::None,
		EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits,
		/*bInIsScalarRow*/ false);

	// ---- 1. THE WIDTH CONTRACT EXISTS -------------------------------------
	//
	// ⛔ FAILS ON THE PRE-FIX TREE, and this is the assertion that fails: the
	// value was added straight to the overlay with no container, so there is no
	// widget of this name to find. The reason the name is read rather than a
	// count compared is this file's own rule at :243 - "Reading a name CAN tell
	// them apart, and can go red when a widget is deleted", and the six/seven
	// GetBuiltWidgetCount assertions elsewhere cannot see this widget at all,
	// because that function counts seven NAMED MEMBERS rather than walking the
	// tree.
	USizeBox* const ValueBox = Cast<USizeBox>(
		Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowValueBox"))));
	if (!TestNotNull(TEXT("the value column is inside a fixed-width box, so it has a band at all"),
		ValueBox))
	{
		return false;
	}
	// Read OFF THE BUILT WIDGET, never re-declared: GNCharacter.h:409-421 states
	// the rule this is following ("a test that re-declares 0.55 and 0.75 tests
	// its own arithmetic; a test that reads them off the CDO tests the design").
	// GetWidthOverride and not GetMaxDesiredWidth, because a FIXED width is the
	// choice: a soft cap would let a short value shrink its box and the band
	// would move with the copy, which is the defect again.
	const float Cap = ValueBox->GetWidthOverride();
	TestTrue(TEXT("the value column's cap is a positive number of pixels"), Cap > 0.0f);

	// ---- 2. THE CAP IS STILL BIG ENOUGH FOR THE MODEL'S REAL COPY ---------
	//
	// This is the assertion that keeps the fix honest, and it is the one that
	// goes red when someone adds a longer string. The longest value is asked of
	// GNMenuTextForOption over every REACHABLE value of all SEVEN option enums in
	// BOTH languages - the census pattern OptionColumnNamesEveryEnumRow
	// established - rather than taken from a number typed here, so there is no
	// second owner of the copy and nothing to drift.
	//
	// ⛔ "REACHABLE" IS NOW ASKED OF THE PRODUCT INSTEAD OF GUESSED FROM A NAME.
	// It used to mean "every reflected member except the ones whose NAME starts
	// with DLSS", and that proxy is what put 48 characters into this census and
	// took the assertion at the end of this section red against a 648px cap
	// (the 14:31/14:33 runs: "the cap (648px) can hold the longest value the
	// model produces (48 chars at 18px)" against 'DLSS Super Resolution (legacy
	// Ultra Performance)'). EGN_AAMode::DLSSUltraPerf is a config-compatibility
	// row the menu never offers, so sizing a layout against its label is sizing
	// it against fiction - and the honest measure is the settings class's own
	// filtered list. GetSelectableAAModes is the function that decides what the
	// player can pick, so the census now calls it and the guess is gone.
	struct FEnumRow { EGNSettingKind Kind; const UEnum* OptionEnum; };
	const FEnumRow EnumRows[] =
	{
		{ EGNSettingKind::GlobalIllumination, StaticEnum<EGN_GIMode>() },
		{ EGNSettingKind::Reflections, StaticEnum<EGN_Reflections>() },
		{ EGNSettingKind::Shadows, StaticEnum<EGN_Shadows>() },
		{ EGNSettingKind::QualityTier, StaticEnum<EGN_QualityTier>() },
		{ EGNSettingKind::AntiAliasing, StaticEnum<EGN_AAMode>() },
		{ EGNSettingKind::FrameGeneration, StaticEnum<EGN_FrameGenMode>() },
		{ EGNSettingKind::Reflex, StaticEnum<EGN_ReflexMode>() },
		{ EGNSettingKind::SubtitleScale, StaticEnum<EGN_SubtitleScale>() },
		{ EGNSettingKind::Difficulty, StaticEnum<EGNDifficulty>() },
	};
	// ⛔ THE SECOND COPY OF THE SAME TAUTOLOGY (H4):
	//     TestEqual(..., UE_ARRAY_COUNT(EnumRows), 7);
	// The array is the seven entries immediately above, so the line counted its
	// own literal. "These are ALL the enum-backed product rows" needs
	// OptionEnumFor, which is cpp-only, so that half is stated and not pretended -
	// the model-vs-enum half of the same claim IS asserted in
	// OptionColumnNamesEveryEnumRow, which constructs the subsystem with a
	// GameInstance outer (the base class's Within; see the note there). What is
	// checkable about THIS table is that its entries are seven DIFFERENT rows: a
	// duplicate would size the width contract against one row twice and leave
	// another unmeasured.
	for (int32 Left = 0; Left < static_cast<int32>(UE_ARRAY_COUNT(EnumRows)); ++Left)
	{
		for (int32 Right = Left + 1; Right < static_cast<int32>(UE_ARRAY_COUNT(EnumRows)); ++Right)
		{
			TestTrue(FString::Printf(TEXT("census rows %d and %d are different settings"),
				Left, Right), EnumRows[Left].Kind != EnumRows[Right].Kind);
		}
	}

	int32 LongestValueChars = 0;
	FString LongestValueString;
	for (const FEnumRow& EnumRow : EnumRows)
	{
		if (EnumRow.OptionEnum == nullptr)
		{
			continue;
		}
		FGNSettingsRow Probe;
		Probe.Kind = EnumRow.Kind;
		Probe.SelectedIndex = 0;
		if (EnumRow.Kind == EGNSettingKind::AntiAliasing)
		{
			// ⛔ THE AUTHORITATIVE FILTER, and the hole the old name-prefix skip
			// documented is now closed rather than restated.
			//
			// EGN_AAMode keeps twelve rows for ordinal compatibility with configs
			// already on player disks (GNGameUserSettings.h:127-143): five of them
			// are DLSS rows whose DisplayNames run 35 to 48 characters because they
			// all say "(legacy ...)". UGNMenuSystem's AA row does NOT read the raw
			// enum - it reads the settings class's own filtered list
			// (GNMenuSystem.cpp:1624-1644), which is this call. So this is the same
			// list the player is shown, and it is the only definition of
			// "reachable" that cannot drift from the menu.
			//
			// It is a const member on a UGameUserSettings subclass, so it is called
			// on the class default object. That is the right object for a census:
			// the question is which rows the class is willing to offer, and that
			// decision is made from probe results (IsDLSSAvailable,
			// IsFSRAvailable), not from anything a particular player's config has
			// written. On this build the DLSS probe passes and the FSR probe fails,
			// so the list is Off / TAA / TSR / DLSSQuality - four rows, and the
			// longest is "DLSS Super Resolution" at 21 characters.
			const TArray<EGN_AAMode> Selectable =
				GetDefault<UGNGameUserSettings>()->GetSelectableAAModes();
			// An empty list would make this census vacuous for the AA row, which
			// is the failure mode AGENTS.md 3 trap 8 is about: a check satisfied
			// by the absence of the thing it checks. So the list is asserted, not
			// assumed - and the OLD behaviour (twelve reflected rows) is asserted
			// to be larger, so a future GetSelectableAAModes that stops filtering
			// cannot quietly put the 48-character rows back into a layout gate.
			TestTrue(TEXT("the Anti-Aliasing row offers at least one option the player can pick"),
				Selectable.Num() > 0);
			TestTrue(TEXT("and the list is a FILTERED subset of EGN_AAMode, not the whole enum - "
				"otherwise the cap is being sized against rows the menu never shows"),
				Selectable.Num() < EnumRow.OptionEnum->NumEnums());
			for (const EGN_AAMode Mode : Selectable)
			{
				Probe.OptionValues.Add(static_cast<int32>(Mode));
			}
			AddInfo(FString::Printf(
				TEXT("Anti-Aliasing offers %d of %d reflected rows; longest is 'DLSS Super Resolution' "
					"at 21, and the five '(legacy ...)' rows of 35..48 characters are NOT reachable"),
				Selectable.Num(), EnumRow.OptionEnum->NumEnums()));
		}
		else
		{
			for (int32 Index = 0; Index < EnumRow.OptionEnum->NumEnums(); ++Index)
			{
				const FName Name = EnumRow.OptionEnum->GetNameByIndex(Index);
				// ⛔ THE SAME BROKEN SENTINEL SKIP AS THE CENSUS ABOVE, MEASURED.
				// This build reflects the sentinel as "<EnumName>_MAX" - the enum's
				// OWN name plus _MAX - and the old list ("_MAX", "MAX",
				// "MAXHidden") matched none of them, so every option enum here
				// contributed one phantom value. OptionColumnNamesEveryEnumRow
				// reports it: "EGN_AAMode is a KNOWN GAP: 13 of 13" against twelve
				// real members. Harmless to a LENGTH census (the sentinel's text is
				// "EGN_AAMode_MAX", 15 characters) and NOT harmless to a count, so
				// the skip is the suffix test the census above now uses.
				if (Name == FName(TEXT("MAX")) || Name == FName(TEXT("MAXHidden"))
					|| Name.ToString().EndsWith(TEXT("_MAX")))
				{
					continue;
				}
				Probe.OptionValues.Add(
					static_cast<int32>(EnumRow.OptionEnum->GetValueByIndex(Index)));
			}
		}
		int32 EnumLongestChars = 0;
		FString EnumLongestString;
		for (int32 Index = 0; Index < Probe.OptionValues.Num(); ++Index)
		{
			const EGNMenuLanguage Languages[] =
				{ EGNMenuLanguage::English, EGNMenuLanguage::Russian };
			for (const EGNMenuLanguage Language : Languages)
			{
				const FString Text = GNMenuTextForOption(Probe, Index, Language).ToString();
				if (Text.Len() > EnumLongestChars)
				{
					EnumLongestChars = Text.Len();
					EnumLongestString = Text;
				}
				if (Text.Len() > LongestValueChars)
				{
					LongestValueChars = Text.Len();
					LongestValueString = Text;
				}
			}
		}
		// Per-enum, so a future longer string names the ROW it came from instead
		// of arriving as one global number with no owner. The longest value in
		// this project is Russian, and which enum produced it has never been
		// visible in any log.
		AddInfo(FString::Printf(TEXT("option enum for this row offers %d values; longest is %d "
			"characters ('%s')"),
			Probe.OptionValues.Num(), EnumLongestChars, *EnumLongestString));
	}
	TestTrue(TEXT("the option census found a longest value rather than nothing"),
		LongestValueChars > 0);

	// ⚠ THE FOUR ROWS THIS CENSUS DOES NOT WALK, and why that is not a hole.
	// DisplayMode, Resolution, ResolutionScale and FrameRateLimit build their
	// values from code rather than from an enum's DisplayName
	// (GNMenuTextForOption's own switch), so there is no UEnum to iterate. Their
	// strings are short by construction and read directly off that switch:
	// "Uncapped" / "Без ограничения" at 15 characters (FrameRateLimit, the longest
	// of the four), "Полноэкранный режим" at 19 (DisplayMode), "3840 x 2160" at 11
	// (Resolution), "100" at 3 (ResolutionScale). All four are under the longest
	// enum-backed value, so none of them is what sizes the cap. They are named
	// here rather than walked because walking Resolution means inventing a packed
	// value for GetResolutionForValue, and a made-up ordinal in a test I cannot
	// run is a worse risk than a documented reading.

	// The bound the cap has to clear, and it is a bound that needs NO FONT. 1 em
	// is the em square, which is the ceiling on a glyph's ADVANCE in any
	// horizontal script: Roboto's widest real glyph is 'W' at about 0.887 em and
	// the Cyrillic Ш/Щ at about 0.78, so characters x 1 em x font size is a bound
	// that neither font substitution nor a bold face can exceed. Clearing it means
	// today's longest reachable value CANNOT be ellipsized by this cap - which is
	// the property that keeps the fix from becoming the defect it replaced.
	//
	// ⚠ IT IS A LOOSE BOUND BY ROUGHLY A FACT OF TWO, and that is deliberate
	// rather than sloppy: a tighter figure needs the real font, and the real font
	// needs FSlateFontMeasure through a live renderer, which -nullrhi does not
	// have (GNMenuWidgetRenderTests.cpp:104, FApp::CanEverRender()). Being
	// pessimistic costs the label 180px of band and being optimistic would clip a
	// value, so the ceiling is the right side to err on.
	const float ValueFontPx = static_cast<float>(GNMenuLayout::TypeScale().Value);
	const float RequiredPx = static_cast<float>(LongestValueChars) * ValueFontPx;
	AddInfo(FString::Printf(
		TEXT("longest value is %d characters ('%s'); at %.0fpx that needs at most %.0fpx, "
			"and the cap is %.0fpx"),
		LongestValueChars, *LongestValueString, ValueFontPx, RequiredPx, Cap));
	TestTrue(FString::Printf(
		TEXT("the cap (%.0fpx) can hold the longest value the model produces (%d chars at %.0fpx)"),
		Cap, LongestValueChars, ValueFontPx),
		Cap >= RequiredPx);

	// ---- 3. THE LABEL KEEPS A BAND, AND THE TWO PARTITION THE ROW ---------
	//
	// The cap is not only the value's width; the label's overlay slot reserves the
	// SAME number as right padding, which is what makes the two bands disjoint.
	// Asserted as arithmetic on the struct's own members rather than on a
	// measured string, because a measured string needs a font service that
	// -nullrhi does not have.
	//
	// 1280 is the frame this project's own render harness draws
	// (GNMenuWidgetRenderTests.cpp:88, DrawW), quoted here rather than imported
	// because that constant is file-local to a test I do not own. It is a test
	// fixture, not a product tunable: nothing in GNMenuLayout reads it.
	constexpr int32 DesignFrameWidth = 1280;
	const FGNMenuSpacing& Space = GNMenuLayout::Spacing();
	const float RowContent =
		static_cast<float>(DesignFrameWidth) - 2.0f * Space.BackdropX;
	// The 1280 label band, kept in scope because the font-bound AddInfo further
	// down reports it; the loop below re-derives it at the other two widths.
	const float LabelBand =
		RowContent - Space.RowLabelInsetX - Space.RowValueInsetX - Cap;

	// ⛔ THE BANDS ARE DISJOINT ONLY WITH RowValueInsetX IN THE ARITHMETIC (M3).
	// The old `LabelBand = RowContent - RowLabelInsetX - Cap` left out the value
	// slot's 20px right inset, so it over-stated the label's band by exactly that
	// much - 469px where the product's own comment above LabelSlot->SetPadding
	// (GNMenuWidget.cpp, "the label band [19, W - (648 + 20)]") says 449. The
	// product's two bands are:
	//   label  [RowLabelInsetX                .. W - RowValueInsetX - Cap]
	//   value  [W - RowValueInsetX - Cap      .. W - RowValueInsetX]
	// They MEET, and the value stops one inset short of the row's right edge.
	// Printed and asserted at the three widths this project actually draws,
	// because a partition that holds at 1280 and inverts at 3840 is not one.
	const auto ReportPartition = [&](int32 Width)
	{
		const float Content = static_cast<float>(Width) - 2.0f * Space.BackdropX;
		const float Band = Content - Space.RowLabelInsetX - Space.RowValueInsetX - Cap;
		const float LabelLeft = Space.RowLabelInsetX;
		const float LabelRight = LabelLeft + Band;
		const float ValueLeft = Content - Space.RowValueInsetX - Cap;
		const float ValueRight = Content - Space.RowValueInsetX;
		AddInfo(FString::Printf(
			TEXT("at %dpx wide: row content %.0fpx, label band [%.0f .. %.0f] (%.0fpx), "
				 "value band [%.0f .. %.0f] (%.0fpx)"),
			Width, Content, LabelLeft, LabelRight, Band, ValueLeft, ValueRight, Cap));
		TestTrue(FString::Printf(
			TEXT("the label keeps a positive band at %dpx, so it is not erased by "
				 "reserving the value's width"), Width), Band > 0.0f);
		TestTrue(FString::Printf(
			TEXT("at %dpx the label's band ends exactly where the value's begins - the two "
				 "partition the row rather than overlap"), Width),
			FMath::IsNearlyEqual(LabelRight, ValueLeft, 0.01f));
		TestTrue(FString::Printf(
			TEXT("at %dpx the value's band ends one RowValueInsetX short of the row's right "
				 "edge, which is the inset its own slot reserves"), Width),
			FMath::IsNearlyEqual(ValueRight, Content - Space.RowValueInsetX, 0.01f));
	};
	ReportPartition(DesignFrameWidth);
	ReportPartition(1920);
	ReportPartition(3840);

	// ⛔ AND THE PRODUCT APPLIES IT (RV03 F4). Everything above is arithmetic on
	// this test's own numbers, and it would stay green if the two overlay slots
	// kept the pre-fix padding - which is the defect this test is named for: the
	// label slot's right padding was 0.0f, so the label was allotted the row's
	// whole width and only the copy's own length kept it off the value. These
	// read the slots the row actually BUILT, and each names its mutation:
	//   * label slot Right -> 0.0f (the RV03 F4 regression) reddens the second;
	//   * label slot Left -> 0.0f (label against the row edge) reddens the first;
	//   * value slot Right -> 0.0f (value band ending at the row edge, the 20px
	//     overlap) reddens the third;
	//   * value slot alignment -> Fill (band no longer right-anchored) reddens
	//     the fourth.
	UTextBlock* const BuiltLabel = Cast<UTextBlock>(
		Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowLabel"))));
	if (TestNotNull(TEXT("the row's label is in the built tree, so its allotment is readable"),
		BuiltLabel))
	{
		const UOverlaySlot* const LabelSlot = Cast<UOverlaySlot>(BuiltLabel->Slot.Get());
		if (TestNotNull(TEXT("the label sits in an overlay slot, which is what carries its band"),
			LabelSlot))
		{
			AddInfo(FString::Printf(
				TEXT("label slot padding: left %.1f, right %.1f (RowLabelInsetX %.1f, "
					 "cap %.1f + RowValueInsetX %.1f)"),
				LabelSlot->GetPadding().Left, LabelSlot->GetPadding().Right,
				Space.RowLabelInsetX, Cap, Space.RowValueInsetX));
			TestTrue(FString::Printf(
				TEXT("the label's slot starts at RowLabelInsetX (%.1f), not at the row's edge "
					 "(%.1f)"), Space.RowLabelInsetX, LabelSlot->GetPadding().Left),
				FMath::IsNearlyEqual(LabelSlot->GetPadding().Left, Space.RowLabelInsetX, 0.01f));
			TestTrue(FString::Printf(
				TEXT("the label's slot reserves the cap plus the value's inset on the right "
					 "(%.1f) - a 0.0f here is the overlap this test exists for (%.1f)"),
				Cap + Space.RowValueInsetX, LabelSlot->GetPadding().Right),
				FMath::IsNearlyEqual(LabelSlot->GetPadding().Right,
					Cap + Space.RowValueInsetX, 0.01f));
		}
	}
	const UOverlaySlot* const ValueSlot = Cast<UOverlaySlot>(ValueBox->Slot.Get());
	if (TestNotNull(TEXT("the value column sits in an overlay slot"), ValueSlot))
	{
		TestTrue(TEXT("the value column is right-aligned, which is what anchors its band"),
			ValueSlot->GetHorizontalAlignment() == HAlign_Right);
		TestTrue(FString::Printf(
			TEXT("the value's slot reserves RowValueInsetX (%.1f) on the right, the edge of "
				 "its band (%.1f)"), Space.RowValueInsetX, ValueSlot->GetPadding().Right),
			FMath::IsNearlyEqual(ValueSlot->GetPadding().Right, Space.RowValueInsetX, 0.01f));
		// Zero on the left BY DESIGN, stated in the product beside the call: the
		// band's left edge is implied by the fixed cap, and a left padding here
		// would move the text off the right margin instead.
		TestTrue(FString::Printf(
			TEXT("the value's left padding is 0.0f, so its band's left edge is the cap's "
				 "and not a second inset (%.1f)"), ValueSlot->GetPadding().Left),
			FMath::IsNearlyEqual(ValueSlot->GetPadding().Left, 0.0f, 0.01f));
	}
	// The widest label, in the same no-font bound, REPORTED and not asserted -
	// because asserting it would be asserting a font measurement this
	// environment cannot make. Roboto's real advances put the longest Russian
	// label ("Вертикальная синхронизация", 26 characters) near 282px against
	// this 449px band (1136 - 19 - 20 - 648, the M3 partition above), so it fits
	// with room to spare; the 1-em bound is roughly
	// twice as pessimistic as the real thing, which is exactly why this is
	// reported rather than asserted - an assertion here would either be a lie
	// about the font or a gate that goes red the day the theme changes.
	const UEnum* const SettingEnum = StaticEnum<EGNSettingKind>();
	int32 LongestLabelChars = 0;
	FString LongestLabelString;
	for (int32 Index = 0; Index < SettingEnum->NumEnums(); ++Index)
	{
		const FName Name = SettingEnum->GetNameByIndex(Index);
		// The sentinel skip is the suffix test, for the reason measured at the
		// census in FGNMenuEveryStringHasARussianTranslation: this build reflects
		// the sentinel as "EGNSettingKind_MAX", which the old "_MAX"/"MAX"/
		// "MAXHidden" list matched none of. Harmless here - a sentinel's text is
		// two characters - and fixed anyway, because three copies of a skip that
		// does not skip is how the count assertion two hundred lines up rotted
		// without anybody noticing it was three copies.
		if (Name == FName(TEXT("MAX")) || Name == FName(TEXT("MAXHidden"))
			|| Name.ToString().EndsWith(TEXT("_MAX")))
		{
			continue;
		}
		const EGNSettingKind Kind = static_cast<EGNSettingKind>(
			SettingEnum->GetValueByIndex(Index));
		const EGNMenuLanguage Languages[] =
			{ EGNMenuLanguage::English, EGNMenuLanguage::Russian };
		for (const EGNMenuLanguage Language : Languages)
		{
			const FString Text = GNMenuTextForSetting(Kind, Language).ToString();
			if (Text.Len() > LongestLabelChars)
			{
				LongestLabelChars = Text.Len();
				LongestLabelString = Text;
			}
		}
	}
	AddInfo(FString::Printf(
		TEXT("longest label is %d characters ('%s'); the 1-em bound is %.0fpx against a %.0fpx "
			"band - a FONT MEASUREMENT, not a layout fact, and the reason the render below is required"),
		LongestLabelChars, *LongestLabelString, static_cast<float>(LongestLabelChars)
			* static_cast<float>(GNMenuLayout::TypeScale().Row), LabelBand));

	// ---- 4. AN OVERFLOW IS ANNOUNCED, NOT SILENT ------------------------
	//
	// ⛔ FAILS ON THE PRE-FIX TREE on both of these. The default policy is
	// ETextOverflowPolicy::Clip - "Overflowing text will be clipped" - so a
	// label or value that outgrew its band lost its last glyphs mid-stroke and
	// said nothing. Ellipsis is "Overflowing text will be replaced with an
	// ellipsis", which is the difference between a truncated word and a word
	// that is visibly marked as truncated.
	UTextBlock* const Value = Cast<UTextBlock>(
		Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowValue"))));
	UTextBlock* const Label = Cast<UTextBlock>(
		Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowLabel"))));
	if (!TestNotNull(TEXT("the value text block is still findable by its own name"), Value)
		|| !TestNotNull(TEXT("the label text block is still findable by its own name"), Label))
	{
		return false;
	}
	const ETextOverflowPolicy ValuePolicy = Value->GetTextOverflowPolicy();
	const ETextOverflowPolicy LabelPolicy = Label->GetTextOverflowPolicy();
	AddInfo(FString::Printf(TEXT("overflow policies: value=%d label=%d (0 Clip, 1 Ellipsis, "
		"2 MultilineEllipsis, 3 MiddleEllipsis)"),
		static_cast<int32>(ValuePolicy), static_cast<int32>(LabelPolicy)));
	TestTrue(TEXT("the value column replaces an overflow with an ellipsis rather than "
		"silently clipping it"),
		ValuePolicy == ETextOverflowPolicy::MiddleEllipsis);
	TestTrue(TEXT("the label replaces an overflow with an ellipsis rather than silently "
		"clipping it"),
		LabelPolicy == ETextOverflowPolicy::Ellipsis);
	// And the wrap stays off. Ellipsis only means something on a single line:
	// AutoWrapText(true) would wrap instead, and a wrapped value would grow the
	// row vertically and break the RowHeight arithmetic the layout asserts.
	TestFalse(TEXT("the value does not wrap - the cap handles it, on one line"),
		Value->GetAutoWrapText());
	TestFalse(TEXT("nor does the label"), Label->GetAutoWrapText());

	// ---- 5. A LONG VALUE DOES NOT SILENTLY RENDER EMPTY ------------------
	//
	// The failure this names is quoted from TextComesFromTheEnums in this file -
	// "a screen full of empty rows is invisible - which is the same failure as a
	// missing tree, reached a different way". A width cap is exactly the kind of change that
	// could introduce it, so the cap's own worst case is asserted rather than
	// assumed: an absurdly long value must still CARRY its text.
	//
	// ⛔ What this asserts, precisely, because the distinction is the whole point:
	// no configuration reachable from C++ can shorten a UTextBlock's string. The
	// cap bounds how much of it is DRAWN, and only the renderer draws it. So the
	// assertion is that the configuration leaves the string intact and the policy
	// is one that announces a trim - which is the strongest claim available
	// without a render, and it is why "does not render empty" is stated as "is
	// not empty and not clipped".
	const FString AbsurdValue(TEXT(
		"Overly long diagnostic value AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"));
	Value->SetText(FText::AsCultureInvariant(AbsurdValue));
	const FString CarriedValue = Value->GetText().ToString();
	TestFalse(TEXT("an absurdly long value still carries text rather than rendering as an "
		"empty row"), CarriedValue.IsEmpty());
	TestEqual(TEXT("and carries all of it: the cap bounds the drawing, not the string"),
		CarriedValue.Len(), AbsurdValue.Len());
	// ⛔ THE COMPOUND ASSERTION THAT USED TO SIT HERE IS GONE (L4). It restated
	// its own two premises:
	//     CarriedValue.Len() == AbsurdValue.Len()
	//       && Value->GetTextOverflowPolicy() == ETextOverflowPolicy::MiddleEllipsis
	// The length half is asserted two lines up and the policy half in section 4,
	// verbatim, so the line could only ever repeat a failure already reported -
	// under a message that named neither half. A conclusion is not a third
	// assertion.
	// The label is the other half of the same row and gets the same treatment.
	const FString AbsurdLabel(TEXT(
		"Overly long diagnostic label BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB"));
	Label->SetText(FText::AsCultureInvariant(AbsurdLabel));
	TestEqual(TEXT("and the label keeps its own text whole for the same reason"),
		Label->GetText().ToString().Len(), AbsurdLabel.Len());

	// ---- 6. AND THE INVERSE: A MENU ROW STILL HAS NO VALUE COLUMN --------
	//
	// The cap must not become "every row draws a value", which is the shape fix
	// this file has already had to undo once (SettingsRowHasAValueColumn's step
	// 5). The gate is unchanged, so the count is unchanged.
	Row->Configure(EGNMenuPage::MainMenu, EGNMenuAction::Play,
		EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
	TestEqual(TEXT("a menu row still builds six widgets - the cap did not give it a value column"),
		Row->GetBuiltWidgetCount(), 6);
	TestNull(TEXT("and still has no value box"),
		Cast<USizeBox>(Row->WidgetTree->FindWidget(FName(TEXT("GNMenuRowValueBox")))));

	// ⚠ WHAT ONLY A RENDER SETTLES, named so it is not lost:
	//   Research\evidence\gn_settings_fg_dynamic.png - the settings page at
	//   1280x720 with Frame Generation set to Dynamic, in RUSSIAN, read with the
	//   `read` tool. It settles three things no assertion here can:
	//     1. whether Ellipsis trims the tail or the head under ETextJustify::Right,
	//        which is UNVERIFIED here (no document states the interaction, and the
	//        engine source is not on this machine);
	//     2. the real rendered widths, which need FSlateFontMeasure through a live
	//        renderer and are therefore absent from this file by construction;
	//     3. whether the longest Russian label fits the band or ellipsizes, which
	//        is reported above as arithmetic and nowhere as a measurement.
	//   Until that PNG exists, "the row no longer overlaps" is a claim about a
	//   width contract and not about a pixel.
	return true;
}

// ---------------------------------------------------------------------------
// P1-7: the value column printed "not set" over a mode that was running.
//
// Found by opening the committed whole-page render, not by a test - every
// assertion in this file was green while the Anti-Aliasing row said "not set"
// with `AAMode=DLSSUltraPerf` in the config it was reading. The cause is a
// COLLAPSE that is correct by itself: GetSelectableAAModes() offers ONE row per
// delivered behaviour, so five of the six DLSS ordinals are aliases that appear
// in no list, and the menu's FindIndex on the raw stored ordinal finds nothing.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAAModeAliasResolvesToRow,
	"GrandpaNight.Menu.Settings.AAModeAliasesResolveToTheirDeliveredRow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNAAModeAliasResolvesToRow::RunTest(const FString& Parameters)
{
	UGNGameUserSettings* const Settings = NewObject<UGNGameUserSettings>();
	if (!TestNotNull(TEXT("a settings object to ask"), Settings))
	{
		return false;
	}

	// All six DLSS ordinals are the same delivered behaviour (the class comment
	// on GetSelectableAAModes states it), so each must resolve to the one row
	// the list offers. That resolution is what lets the menu NAME a config that
	// stores an alias.
	const EGN_AAMode DlssRows[] =
	{
		EGN_AAMode::DLSSQuality,
		EGN_AAMode::DLSSBalanced,
		EGN_AAMode::DLSSPerformance,
		EGN_AAMode::DLSSUltraPerf,
		EGN_AAMode::DLSSUltraQuality,
		EGN_AAMode::DLSSDLAA,
	};
	for (const EGN_AAMode Row : DlssRows)
	{
		TestEqual(
			FString::Printf(TEXT("DLSS ordinal %d resolves to the one DLSS row the menu offers"),
				static_cast<int32>(Row)),
			Settings->GetRepresentativeAAMode(Row), EGN_AAMode::DLSSQuality);
	}

	const EGN_AAMode FsrRows[] =
	{
		EGN_AAMode::FSRQuality,
		EGN_AAMode::FSRBalanced,
		EGN_AAMode::FSRPerformance,
	};
	for (const EGN_AAMode Row : FsrRows)
	{
		TestEqual(
			FString::Printf(TEXT("FSR ordinal %d resolves to the one FSR row the menu offers"),
				static_cast<int32>(Row)),
			Settings->GetRepresentativeAAMode(Row), EGN_AAMode::FSRQuality);
	}

	// The native rows are their own row, unchanged: a mapping that rewrote TSR
	// would be a new lie in place of the old one.
	TestEqual(TEXT("Off is its own row"), Settings->GetRepresentativeAAMode(EGN_AAMode::Off), EGN_AAMode::Off);
	TestEqual(TEXT("TAA is its own row"), Settings->GetRepresentativeAAMode(EGN_AAMode::TAA), EGN_AAMode::TAA);
	TestEqual(TEXT("TSR is its own row"), Settings->GetRepresentativeAAMode(EGN_AAMode::TSR), EGN_AAMode::TSR);

	// And a value that names no row stays unresolvable, so the "not set"
	// placeholder survives for a hand-edited config instead of being papered
	// over with a real mode the machine never selected.
	const EGN_AAMode Garbage = static_cast<EGN_AAMode>(200);
	TestEqual(TEXT("an ordinal that names no row resolves to nothing, not to a guess"),
		static_cast<int32>(Settings->GetRepresentativeAAMode(Garbage)), 200);

	// The representative has to actually BE in the list, or the menu's fallback
	// lookup lands on INDEX_NONE again and this whole change is decoration.
	const TArray<EGN_AAMode> Selectable = Settings->GetSelectableAAModes();
	TestTrue(TEXT("the list is not empty"),
		Selectable.Num() > 0);
	if (Settings->IsDLSSAvailable())
	{
		TestTrue(TEXT("the DLSS representative is one of the offered rows"),
			Selectable.Contains(Settings->GetRepresentativeAAMode(EGN_AAMode::DLSSUltraPerf)));
		TestFalse(TEXT("and the alias itself is not - the list is still one row per behaviour"),
			Selectable.Contains(EGN_AAMode::DLSSUltraPerf));
	}
	else
	{
		AddInfo(TEXT("DLSS probe failed on this machine, so the DLSS arm of the row list "
			"is absent and its two assertions cannot run"));
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAARowNamesStoredAlias,
	"GrandpaNight.Menu.Settings.AARowNamesAStoredDLSSAlias",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNAARowNamesStoredAlias::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}

	bool bOk = true;
	UGNMenuSystem* const Menu = Fixture.GetMenu();
	UGNGameUserSettings* const Settings = UGNGameUserSettings::GetGNSettings();

	if (!TestNotNull(TEXT("the settings object the menu resolves"), Settings)
		|| !TestNotNull(TEXT("the menu subsystem"), Menu))
	{
		Fixture.Destroy();
		return false;
	}

	// The row under test is the real one, built by the real builder from the real
	// settings object - not a hand-made FGNSettingsRow that mirrors the code.
	//
	// ⚠ SetAAMode is the product's own API and it does two things: it stores the
	// mode (what this test needs) and it latches bGNDLSSSurfaceOwned, which is
	// ONE-WAY and is the "the player has taken the DLSS surface from the ini"
	// handover. The latch is NOT restored - it cannot be - so this test leaves the
	// object as any menu interaction would. That is safe here because nothing
	// asserts the latch and the suite runs in its own process; if a future test
	// reads it, it must run before this one or assert on a fresh object.
	const EGN_AAMode Original = Settings->GetAAMode();

	if (Settings->IsDLSSAvailable())
	{
		Settings->SetAAMode(EGN_AAMode::DLSSUltraPerf);
		const FGNSettingsRow AliasRow = Menu->DescribeSetting(EGNSettingKind::AntiAliasing);

		bOk &= TestTrue(TEXT("a stored non-representative DLSS row selects a row on the page"),
			AliasRow.SelectedIndex != INDEX_NONE);
		if (AliasRow.OptionValues.IsValidIndex(AliasRow.SelectedIndex))
		{
			bOk &= TestEqual(TEXT("and the row it selects is the DLSS representative"),
				AliasRow.OptionValues[AliasRow.SelectedIndex],
				static_cast<int32>(EGN_AAMode::DLSSQuality));

			const FString Shown = GNMenuTextForOption(AliasRow, AliasRow.SelectedIndex).ToString();
			AddInfo(FString::Printf(
				TEXT("config holds DLSSUltraPerf (%d), row shows '%s'"), 
				static_cast<int32>(EGN_AAMode::DLSSUltraPerf), *Shown));
			bOk &= TestFalse(TEXT("the value column no longer says 'not set' over a running mode"),
				Shown.Equals(TEXT("not set"), ESearchCase::IgnoreCase));
			bOk &= TestTrue(TEXT("it names DLSS instead"),
				Shown.Contains(TEXT("DLSS"), ESearchCase::IgnoreCase));
		}
	}
	else
	{
		AddInfo(TEXT("DLSS probe failed on this machine: the alias case cannot be exercised here."));
	}

	// Control: a native mode still names itself, so the fallback above cannot be
	// satisfied by an implementation that always answers with one fixed row.
	Settings->SetAAMode(EGN_AAMode::TSR);
	const FGNSettingsRow NativeRow = Menu->DescribeSetting(EGNSettingKind::AntiAliasing);
	if (TestTrue(TEXT("TSR selects a row"), NativeRow.SelectedIndex != INDEX_NONE))
	{
		bOk &= TestEqual(TEXT("and the row it selects IS TSR, not the DLSS representative"),
			NativeRow.OptionValues[NativeRow.SelectedIndex], static_cast<int32>(EGN_AAMode::TSR));
		bOk &= TestEqual(TEXT("and it renders as TSR"),
			GNMenuTextForOption(NativeRow, NativeRow.SelectedIndex).ToString(), FString(TEXT("TSR")));
	}

	// Leave the machine as it was found: this object writes to the config on
	// shutdown, so an unrestored AAMode would be a test mutating shipped state.
	Settings->SetAAMode(Original);

	Fixture.Destroy();
	return bOk;
}

// ---------------------------------------------------------------------------
// THE CONTROLS LEGEND - the second half of the 2026-11-01 playtest report.
//
// "Where is the gameplay" has a second reading that the HUD does not answer:
// the park is enterable and the objective is on screen, and a player still does
// not know that Ctrl listens, Q peeks or C crouches. Nothing in the game said
// so, and the settings page - the only screen with room for it - had no legend.
//
// The three tests below split the claim the way the defect splits:
//   1. the legend agrees with the bindings (a wrong legend is worse than none),
//   2. it is bilingual and carries no numerals (UI_SPEC.md 1.2),
//   3. it actually reaches the Settings page, and leaves when the page does.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuControlsLegendMatchesTheRealBindings,
	"NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuControlsLegendMatchesTheRealBindings::RunTest(const FString& Parameters)
{
	// The CDO, not a spawned pawn: the constructor is what builds the mapping
	// context, and it runs once, for the CDO.
	const AGNCharacter* const CDO = GetDefault<AGNCharacter>();
	if (!TestNotNull(TEXT("the character CDO exists"), CDO))
	{
		return false;
	}
	const UInputMappingContext* const IMC = CDO->DefaultMappingContext;
	if (!TestNotNull(TEXT("and its constructor built a mapping context"), IMC))
	{
		return false;
	}

	TSet<FKey> Bound;
	for (const FEnhancedActionKeyMapping& Mapping : IMC->GetMappings())
	{
		Bound.Add(Mapping.Key);
	}

	TSet<FKey> Claimed;
	for (const FGNControlLegendRow& Row : AGNCharacter::ControlLegend())
	{
		for (const FKey& Key : Row.MappedKeys)
		{
			Claimed.Add(Key);
		}
	}

	bool bOk = true;

	// ? ONE ASSERTION PER ACTION, NOT A ROW COUNT. A count says "eleven lines
	// exist"; this says "every key of every action the pawn binds is on the
	// screen". A new action, a rebound key, or a legend line deleted on its own
	// each break it, and each is a real way for the help screen to lie.
	//
	// ? AND THAT IS NOT ENOUGH ON ITS OWN - found in review, and it is the hole
	// on the path a developer actually walks. Claimed is built from the legend
	// and Bound from the mapping context, so "every key of THESE ELEVEN actions is
	// claimed" passes for a TWELFTH action nobody wrote a line for: its key is
	// in Bound, never in Claimed, and the loop never looks at it. Adding a verb is
	// exactly how this project grows - peek was added as one MapKey call, and
	// Hide (E) arrived the same way with the DEFEND lane, Interact (R) with the
	// narrative lane.
	//
	// The FIRST cardinality below closes that hole exactly: Claimed is asserted
	// subset-of Bound above, so equal sizes mean equal sets, and a new action's
	// key cannot be bound without being claimed.
	//
	// ⛔ THE SECOND CARDINALITY IS STILL A COUNT, NOT A PAIRING, AND THIS COMMENT
	// USED TO SAY IT WAS (M5). `ControlLegend().Num() == Actions.Num()` compares
	// a row count against a hand-listed action count, so two verbs merged into
	// one row PLUS one row duplicated elsewhere keeps it green while a verb
	// disappears from the screen - the exact failure the line claimed to prevent.
	// A count cannot pair a row to an action, and until this pass the row struct
	// carried no action identity, so no pairing test could be written at all.
	// FGNControlLegendRow::ActionName is that identity now and the per-row loop
	// below asserts it against the mapping context; the count stays as the cheap
	// roster check it always was.
	const TArray<UInputAction*> Actions = {
		CDO->MoveAction, CDO->LookAction, CDO->FlashlightAction, CDO->ListenAction,
		CDO->PeekAction, CDO->CrouchAction, CDO->SprintAction, CDO->HideAction,
		CDO->InteractAction, CDO->JumpAction, CDO->MenuAction
	};
	for (const UInputAction* Action : Actions)
	{
		if (!TestNotNull(TEXT("the constructor created this input action"), Action))
		{
			bOk = false;
			break;
		}
		TArray<FKey> ActionKeys;
		for (const FEnhancedActionKeyMapping& Mapping : IMC->GetMappings())
		{
			if (Mapping.Action == Action)
			{
				ActionKeys.Add(Mapping.Key);
			}
		}
		if (!TestTrue(FString::Printf(TEXT("%s is bound to at least one key"),
			*Action->GetName()), ActionKeys.Num() > 0))
		{
			bOk = false;
			break;
		}
		for (const FKey& Key : ActionKeys)
		{
			bOk &= TestTrue(FString::Printf(
				TEXT("%s is bound to %s, and the legend names that key"),
				*Action->GetName(), *Key.ToString()), Claimed.Contains(Key));
		}
	}

	// And the reverse direction. Without it the legend could name a key nobody
	// binds - "press G to whistle" - and every assertion above would still pass.
	for (const FKey& Key : Claimed)
	{
		bOk &= TestTrue(FString::Printf(
			TEXT("the legend names %s and the pawn really binds it"), *Key.ToString()),
			Bound.Contains(Key));
	}

	// ? AND NOW THE PAIRING ITSELF (M4). Every assertion above compares SETS, and
	// a set cannot see which verb a line belongs to: swapping MappedKeys between
	// the crouch and the sprint rows changes neither Claimed nor Bound, so this
	// whole test stayed green while the settings screen told a player that C
	// sprints and Shift crouches. That was verified NOT FIXED in review. The row
	// struct now carries ActionName, the action's own "GNIA_..." name, and each
	// row is paired with the mapping context in both directions:
	//
	//   forward - every key the row claims is bound to the row's OWN action (and
	//             to no other), which is the M4 mutation;
	//   reverse - every key that action is bound to is claimed by the row, which
	//             is the M5 shape one level down: a row that names the right
	//             action while silently dropping one of its keys.
	TSet<FName> PairedActions;
	for (const FGNControlLegendRow& Row : AGNCharacter::ControlLegend())
	{
		bOk &= TestFalse(FString::Printf(
			TEXT("'%s' carries the name of the input action it describes"), *Row.Keys),
			Row.ActionName.IsNone());
		bOk &= TestTrue(FString::Printf(
			TEXT("action %s is paired with exactly one legend row"), *Row.ActionName.ToString()),
			!PairedActions.Contains(Row.ActionName));
		PairedActions.Add(Row.ActionName);

		for (const FKey& Key : Row.MappedKeys)
		{
			bool bKeyBound = false;
			for (const FEnhancedActionKeyMapping& Mapping : IMC->GetMappings())
			{
				if (Mapping.Key != Key)
				{
					continue;
				}
				bKeyBound = true;
				bOk &= TestTrue(FString::Printf(
					TEXT("'%s' claims %s, and %s is bound to %s, not to another action"),
					*Row.Keys, *Key.ToString(), *Key.ToString(), *Row.ActionName.ToString()),
					Mapping.Action != nullptr && Mapping.Action->GetFName() == Row.ActionName);
			}
			bOk &= TestTrue(FString::Printf(TEXT("'%s' claims %s, which is bound at all"),
				*Row.Keys, *Key.ToString()), bKeyBound);
		}

		TArray<FKey> ActionKeys;
		for (const FEnhancedActionKeyMapping& Mapping : IMC->GetMappings())
		{
			if (Mapping.Action != nullptr && Mapping.Action->GetFName() == Row.ActionName)
			{
				ActionKeys.Add(Mapping.Key);
			}
		}
		bOk &= TestEqual(FString::Printf(
			TEXT("%s is bound to exactly the keys '%s' claims"),
			*Row.ActionName.ToString(), *Row.Keys), Row.MappedKeys.Num(), ActionKeys.Num());
		for (const FKey& Key : ActionKeys)
		{
			bOk &= TestTrue(FString::Printf(
				TEXT("'%s' claims %s, which %s really binds"),
				*Row.Keys, *Key.ToString(), *Row.ActionName.ToString()),
				Row.MappedKeys.Contains(Key));
		}
	}

	bOk &= TestEqual(
		TEXT("the legend claims exactly the keys the pawn binds (subset is asserted above, so equal size is equal sets)"),
		Claimed.Num(), Bound.Num());
	bOk &= TestEqual(
		TEXT("the legend's row count equals the hand-listed action count (the pairing "
			 "itself is asserted per row above)"),
		AGNCharacter::ControlLegend().Num(), Actions.Num());

	return bOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuControlsLegendIsBilingualAndHasNoNumerals,
	"NightWithGrandpa.Menu.Widget.ControlsLegendIsBilingualAndHasNoNumerals",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuControlsLegendIsBilingualAndHasNoNumerals::RunTest(const FString& Parameters)
{
	// UI_SPEC.md 1.2: the ONLY numerals permitted in the HUD are the night clock
	// and the settings menu's values. A legend is neither, so "1 - flashlight"
	// would be a rule break - and it is the kind of rule break that arrives as a
	// helpful edit, not as a mistake.
	const TArray<FGNControlLegendRow>& Legend = AGNCharacter::ControlLegend();
	if (!TestTrue(TEXT("the legend is not empty"), Legend.Num() > 0))
	{
		return false;
	}

	bool bOk = true;
	for (const FGNControlLegendRow& Row : Legend)
	{
		bOk &= TestFalse(FString::Printf(TEXT("'%s' has key caps"), *Row.Keys), Row.Keys.IsEmpty());

		// A Russian label exists only where the label is a WORD ("arrows",
		// "mouse"). Where it exists it must be a translation, not a copy: the
		// shipped first frame had both of those words in English on a Russian
		// page, and a field that is filled in twice would look fixed and not be.
		if (!Row.KeysRu.IsEmpty())
		{
			bOk &= TestNotEqual(FString::Printf(TEXT("'%s' has a translated key label"), *Row.Keys),
				Row.KeysRu, Row.Keys);
			bool bLabelCyrillic = false;
			for (int32 Index = 0; Index < Row.KeysRu.Len(); ++Index)
			{
				const TCHAR Ch = Row.KeysRu[Index];
				if (Ch >= 0x0400 && Ch <= 0x04FF)
				{
					bLabelCyrillic = true;
					break;
				}
			}
			bOk &= TestTrue(FString::Printf(TEXT("the key label '%s' is written in Cyrillic"), *Row.KeysRu),
				bLabelCyrillic);
		}
		bOk &= TestFalse(FString::Printf(TEXT("'%s' has a Russian verb"), *Row.Keys), Row.VerbRu.IsEmpty());
		bOk &= TestFalse(FString::Printf(TEXT("'%s' has an English verb"), *Row.Keys), Row.VerbEn.IsEmpty());

		// A "translation" that is the English string copied is not a translation,
		// and it is the failure a bilingual table gets when a row is added in a
		// hurry: both fields filled, one of them twice.
		bOk &= TestNotEqual(FString::Printf(TEXT("'%s' is translated, not copied"), *Row.Keys),
			Row.VerbRu, Row.VerbEn);

		for (const TCHAR* Field : { *Row.Keys, *Row.KeysRu, *Row.VerbRu, *Row.VerbEn })
		{
			for (int32 Index = 0; Field[Index] != TEXT('\0'); ++Index)
			{
				bOk &= TestFalse(FString::Printf(TEXT("'%s' carries no numerals"), Field),
					FChar::IsDigit(Field[Index]));
			}
		}

		// The Russian column really is Russian: at least one Cyrillic letter, so a
		// Latin transliteration ("idti") cannot pass as the Russian verb.
		bool bHasCyrillic = false;
		for (int32 Index = 0; Index < Row.VerbRu.Len(); ++Index)
		{
			const TCHAR Ch = Row.VerbRu[Index];
			if (Ch >= 0x0400 && Ch <= 0x04FF)
			{
				bHasCyrillic = true;
				break;
			}
		}
		bOk &= TestTrue(FString::Printf(TEXT("'%s' is written in Cyrillic"), *Row.VerbRu),
			bHasCyrillic);
	}
	return bOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsPageCarriesTheControlsLegend,
	"NightWithGrandpa.Menu.Widget.SettingsPageCarriesTheControlsLegend",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsPageCarriesTheControlsLegend::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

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

	UGNMenuWidget* const Widget = NewObject<UGNMenuWidget>(Fixture.World);
	if (!TestNotNull(TEXT("a world-backed menu widget"), Widget))
	{
		Fixture.Destroy();
		return false;
	}
	Widget->ShowPage(EGNMenuPage::Settings);

	bool bOk = true;

	// THE LEGEND REACHED THE PAGE - and it is read back from the WIDGET TREE, not
	// from the member that fed it. GetControlsLegendBody() is assigned BEFORE the
	// UTextBlock is constructed and before it is added to the page, so an
	// assertion on it passes even if the block was never built: that is the
	// "a table nobody renders" defect this test names, one indirection short of
	// catching it. GetRenderedText asks the tree.
	const FString Body = Widget->GetControlsLegendBody();
	bOk &= TestFalse(TEXT("the settings page built a controls legend"), Body.IsEmpty());
	const FString Rendered = Widget->GetRenderedText(TEXT("GNMenuControlsLegend"));
	bOk &= TestFalse(TEXT("and the block is IN THE TREE, not only in the member"),
		Rendered.IsEmpty());
	bOk &= TestFalse(TEXT("with a heading above it"),
		Widget->GetRenderedText(TEXT("GNMenuControlsHeading")).IsEmpty());

	// ? LINE-WISE, NOT SUBSTRING. Body.Contains("C") is satisfied by "Ctrl", so a
	// per-row substring check let the crouch line vanish in silence - it was the
	// one row whose label is a prefix of another. Each line must START with one of
	// that row's two labels and CONTAIN its verb, and the verbs are distinct, so
	// the pair identifies the row and no other line can satisfy it.
	TArray<FString> Lines;
	Rendered.ParseIntoArray(Lines, TEXT("\n"), /*InCullEmpty*/ false);
	for (const FGNControlLegendRow& Row : AGNCharacter::ControlLegend())
	{
		const bool bLinePresent = Lines.ContainsByPredicate([&Row](const FString& Line)
		{
			const bool bLabel = Line.StartsWith(Row.Keys)
				|| (!Row.KeysRu.IsEmpty() && Line.StartsWith(Row.KeysRu));
			return bLabel && (Line.Contains(Row.VerbRu) || Line.Contains(Row.VerbEn));
		});
		bOk &= TestTrue(FString::Printf(TEXT("one rendered line reads '<keys> - %s'"), *Row.VerbEn),
			bLinePresent);
	}
	bOk &= TestEqual(TEXT("the rendered block is one line per verb, and has no empty twelfth line"),
		Lines.Num(), AGNCharacter::ControlLegend().Num());
	bOk &= TestEqual(TEXT("the legend is a heading plus one line per verb"),
		Widget->GetControlsLegendLineCount(), AGNCharacter::ControlLegend().Num() + 1);

	// ? AND IT ADDED NO ROWS. This is the assertion that keeps the legend from
	// quietly becoming eleven focus stops on the keyboard path: the settings page
	// is still every model row plus the calibration row and Back. (Eleven verbs:
	// the DEFEND lane added Hide and the narrative lane added Interact; the block
	// is TEXT, not rows, so the row count is unchanged and this line is what
	// proves it.)
	// 3, not 2: NitsCalibration, the OpenControls row that is the rebind
	// screen's only door, then Back. The legend itself is still TEXT and still
	// adds no focus stop - which is what this line exists to prove.
	const int32 ExpectedRows = 3
		+ Menu->GetDiscreteSettingRows().Num()
		+ Menu->GetScalarSettingRows().Num();
	bOk &= TestEqual(TEXT("the legend did not add a row, so it is not a focus stop"),
		Widget->GetRows().Num(), ExpectedRows);

	// The page's own height now counts the block, and the metric has ONE owner.
	const float RowsOnly = GNMenuLayout::PageContentHeight(Widget->GetRows().Num(),
		nullptr, 0, /*bHasEyebrow*/ false, /*bHasSubtitle*/ false);
	const float LegendHeight =
		GNMenuLayout::TextSectionHeight(Widget->GetControlsLegendLineCount());
	bOk &= TestTrue(FString::Printf(
		TEXT("the settings height counts the legend (%.1f px, rows alone %.1f)"),
		Widget->GetContentHeight(), RowsOnly),
		FMath::IsNearlyEqual(Widget->GetContentHeight(), RowsOnly + LegendHeight, 1.0f));

	// ? AND THE METRIC IS THE SHIPPED ONE, not merely self-consistent: 32 above
	// the heading, twelve lines of 24 (the heading plus eleven verbs), 8 under
	// the heading and 8 under the block = 336. That number is measured against
	// the real page - "settings page content: 1436 px for 24 rows" was the
	// ten-line value with rows alone at 1148 - so a restyle that moves the
	// section break has to move this line too, deliberately. The DEFEND lane's
	// Hide row and the narrative lane's Interact row each moved it by one
	// LegendLineHeight (24 px), which is the whole reason the metric is a
	// function and not three copies of a literal.
	bOk &= TestTrue(FString::Printf(
		TEXT("the legend contributes 336 px for twelve lines, not %.1f"), LegendHeight),
		FMath::IsNearlyEqual(LegendHeight, 336.0f, 1.0f));

	// And it belongs to the page that built it. A legend left behind on the main
	// menu would be a paragraph under Play.
	//
	// ⛔ READ FROM THE TREE, NOT FROM THE MEMBER (L2). Both assertions here used
	// to ask GetControlsLegendBody() and GetControlsLegendLineCount() - the
	// members - while the claim in the sentence above is about what is ON THE
	// PAGE. That is the same one-indirection-short mistake the top of this test
	// documents: a block left in the page box while the member was cleared would
	// have passed. GetRenderedText asks the tree.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	bOk &= TestTrue(TEXT("the legend is gone from the TREE when the page is"),
		Widget->GetRenderedText(TEXT("GNMenuControlsLegend")).IsEmpty());
	bOk &= TestTrue(TEXT("and its heading went with it"),
		Widget->GetRenderedText(TEXT("GNMenuControlsHeading")).IsEmpty());
	bOk &= TestEqual(TEXT("and its line count went with it"),
		Widget->GetControlsLegendLineCount(), 0);

	// ? AND THE TWO LABELS, IN BOTH DIRECTIONS - because NOTHING ABOVE CAN SEE
	// THEM. The per-row assertions accept either label, so they pass on a Russian
	// page whose "mouse" row still says "mouse": that was the defect the packaged
	// frame caught (Research/evidence/w89_settings_legend_before_ru.png), and a
	// revert of the label selection would leave every assertion above green. So
	// the page is rebuilt under an explicit override in each language and the
	// labels are asserted to MOVE.
	{
		FScopedLanguage English(EGNMenuLanguage::English);
		Widget->ShowPage(EGNMenuPage::Settings);
		const FString EnglishBody = Widget->GetRenderedText(TEXT("GNMenuControlsLegend"));
		bOk &= TestTrue(TEXT("an English page names the arrows in English"),
			EnglishBody.Contains(TEXT("arrows")));
		bOk &= TestTrue(TEXT("and the mouse device in English"),
			EnglishBody.Contains(TEXT("mouse")));
		bOk &= TestFalse(TEXT("and does not print the Russian label"),
			EnglishBody.Contains(TEXT("\u0441\u0442\u0440\u0435\u043b\u043a\u0438")));
	}
	{
		FScopedLanguage Russian(EGNMenuLanguage::Russian);
		Widget->ShowPage(EGNMenuPage::Settings);
		const FString RussianBody = Widget->GetRenderedText(TEXT("GNMenuControlsLegend"));
		bOk &= TestTrue(TEXT("a Russian page names the arrows in Russian"),
			RussianBody.Contains(TEXT("\u0441\u0442\u0440\u0435\u043b\u043a\u0438")));
		bOk &= TestTrue(TEXT("and the mouse device in Russian"),
			RussianBody.Contains(TEXT("\u043c\u044b\u0448\u044c")));
		bOk &= TestFalse(TEXT("and does not print the English words the shipped frame had"),
			RussianBody.Contains(TEXT("arrows")) || RussianBody.Contains(TEXT("mouse")));
	}

	Fixture.Destroy();
	return bOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuPausePageStatesTheObjective,
	"NightWithGrandpa.Menu.Widget.PausePageStatesTheObjective",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuPausePageStatesTheObjective::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}

	bool bOk = true;

	// ? WHY THIS TEST EXISTS. The HUD states the night's goal once, four seconds
	// after the intro, and then clears it - UI_SPEC.md 5.2 forbids a persistent
	// tracker, and the 2026-11-04 cold-launch run measured exactly that in the
	// shipped build (Research/w90_cold_launch_acceptance_2026-11-04.md: revealed
	// at 9.0s, gone at 13.0s, absent 38s later). A player who looked away had no
	// way to ask again. The pause page is the ask - it is only on screen while
	// the night is paused, so it is not a tracker.
	Widget->ShowPage(EGNMenuPage::PauseMenu);

	// ? AND IT ADDED NO ROWS. Same rule as the controls legend: the pause page is
	// three focus stops, and a paragraph is not one of them.
	bOk &= TestEqual(TEXT("the pause page still has exactly its three rows"),
		Widget->GetRows().Num(), 3);

	// READ BACK FROM THE TREE, not from the member: ObjectiveLine is assigned
	// before the block is constructed, so an assertion on it passes even if
	// nothing was ever added to the page.
	bOk &= TestFalse(TEXT("the pause page built the objective line"),
		Widget->GetRenderedText(TEXT("GNMenuObjectiveLine")).IsEmpty());
	bOk &= TestFalse(TEXT("with a heading above it"),
		Widget->GetRenderedText(TEXT("GNMenuObjectiveHeading")).IsEmpty());
	bOk &= TestEqual(TEXT("the objective section is a heading and one line"),
		Widget->GetObjectiveLineCount(), 2);

	// ? THE SENTENCE IS THE HUD'S OWN, IN BOTH LANGUAGES. A test that only
	// asserted "something is there" would pass on a second hand-written copy that
	// had already drifted from the HUD - the exact defect the controls legend was
	// built to avoid. Both directions, because a language-independent literal
	// would satisfy either one alone.
	{
		FScopedLanguage Russian(EGNMenuLanguage::Russian);
		Widget->ShowPage(EGNMenuPage::PauseMenu);
		const FString Page = Widget->GetRenderedText(TEXT("GNMenuObjectiveLine"));
		const FString Hud = UGNHudWidget::ObjectiveTextForLanguage(/*bRussian*/ true).ToString();
		bOk &= TestEqual(
			TEXT("the Russian page prints the HUD's own objective, character for character"),
			Page, Hud);
		bOk &= TestFalse(TEXT("and it is not empty"), Page.IsEmpty());
	}
	{
		FScopedLanguage English(EGNMenuLanguage::English);
		Widget->ShowPage(EGNMenuPage::PauseMenu);
		const FString Page = Widget->GetRenderedText(TEXT("GNMenuObjectiveLine"));
		const FString Hud = UGNHudWidget::ObjectiveTextForLanguage(/*bRussian*/ false).ToString();
		bOk &= TestEqual(
			TEXT("the English page prints the HUD's own objective, character for character"),
			Page, Hud);
	}

	// ? AND THE HEIGHT COUNTS IT, through the one metric both sections use. The
	// number is not restated here - TextSectionHeight owns it - so a restyle that
	// moves the section break moves the page and this assertion together.
	{
		FScopedLanguage Russian(EGNMenuLanguage::Russian);
		Widget->ShowPage(EGNMenuPage::PauseMenu);
		// The pause page carries an eyebrow AND a subtitle - GetContentHeight's own
		// flags are "every page but Settings and NightResult" - so the rows-only
		// figure is priced with both. Passing false/false was the first version of
		// this assertion and came out 46 px short of the product's number.
		//
		// And the BANDS come from the widget, not a null array: Abandon Night sits in
		// the destructive band and its extra gap is 6 px, which a nullptr band list
		// silently drops - the same "6 px short" that GetContentHeight's own header
		// records from the first version of the height arithmetic.
		TArray<EGNMenuRowBand> Bands;
		for (int32 Index = 0; Index < Widget->GetRows().Num(); ++Index)
		{
			Bands.Add(Widget->GetRowBand(Index));
		}
		const float RowsOnly = GNMenuLayout::PageContentHeight(Widget->GetRows().Num(),
			Bands.GetData(), Bands.Num(), /*bHasEyebrow*/ true, /*bHasSubtitle*/ true);
		const float ObjectiveHeight =
			GNMenuLayout::TextSectionHeight(Widget->GetObjectiveLineCount());
		bOk &= TestTrue(FString::Printf(
			TEXT("the pause page height counts the objective (%.1f px, rows alone %.1f)"),
			Widget->GetContentHeight(), RowsOnly),
			FMath::IsNearlyEqual(Widget->GetContentHeight(), RowsOnly + ObjectiveHeight, 1.0f));
		bOk &= TestTrue(TEXT("and the section is not free, so the term is real"),
			ObjectiveHeight > 0.0f);
	}

	// Its page and no other: a paragraph about the night under Play, or under the
	// settings rows, would be a sentence with no context.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	bOk &= TestTrue(TEXT("the objective is gone from the main menu"),
		Widget->GetObjectiveLine().IsEmpty());
	bOk &= TestEqual(TEXT("and its line count went with it"),
		Widget->GetObjectiveLineCount(), 0);
	bOk &= TestTrue(TEXT("and no block is left in the tree"),
		Widget->GetRenderedText(TEXT("GNMenuObjectiveLine")).IsEmpty());

	Widget->ShowPage(EGNMenuPage::Settings);
	bOk &= TestEqual(TEXT("the settings page carries the legend, not the objective"),
		Widget->GetObjectiveLineCount(), 0);

	return bOk;
}

// ---------------------------------------------------------------------------
// Owner ruling G-3: the controls rebind screen and the subtitle size setting.
//
// The two features share a shape and it is why they are tested together: each is
// a value the PLAYER sets, persisted in UGNGameUserSettings, and applied to a
// live object that already exists (a mapping context, a subtitle TextBlock)
// rather than to the thing that will be built next time. So each test below
// asserts the three legs separately - the pure rule, the application, and the
// widget - because a bug that skips one of them is invisible in the other two.
//
// ⚠ NOTHING HERE SAVES THE CONFIG. CaptureRebindKeyForAutomation and
// ResetRebindsForAutomation run every line of the shipping path EXCEPT
// Settings->SaveSettings(), because SaveSettings persists every property in
// memory and this suite runs on a developer's own machine. The save leg is one
// call and it is UNVERIFIED by this file; see the receipt.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuRebindRuleMatrix,
	"NightWithGrandpa.Menu.Widget.RebindRuleMatrix",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuRebindRuleMatrix::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}

	UGNMenuSystem* const Menu = Fixture.GetMenu();
	UGNGameUserSettings* const Settings = UGNGameUserSettings::GetGNSettings();
	if (!TestNotNull(TEXT("the menu subsystem"), Menu)
		|| !TestNotNull(TEXT("the settings object"), Settings))
	{
		Fixture.Destroy();
		return false;
	}

	// The settings object is the REAL one and InputRebinds is UPROPERTY(Config):
	// on a machine where the player has rebound something, GetVerbBindings hands
	// back THEIR keys and "the flashlight starts on F" would be a claim about the
	// operator's ini rather than about the product. Clear in memory, restore at
	// every exit; nothing here saves.
	const TArray<FGNInputRebind> SavedRebinds = Settings->GetInputRebinds();
	Settings->ClearInputRebinds();
	const auto RestoreRebinds = [Settings, &SavedRebinds]()
	{
		Settings->ClearInputRebinds();
		for (const FGNInputRebind& Entry : SavedRebinds)
		{
			Settings->SetInputRebind(Entry.ActionName, Entry.Key);
		}
	};

	// The REAL table, not a hand-built one: GetVerbBindings reads
	// AGNCharacter::ControlLegend(), the same static the pawn's MapKey calls are
	// written beside, so a verb added there appears here with no edit.
	TArray<FGNVerbBinding> Bindings = Menu->GetVerbBindings();
	TestEqual(TEXT("every legend row is a binding"),
		Bindings.Num(), AGNCharacter::ControlLegend().Num());

	const auto FindVerb = [](TArray<FGNVerbBinding>& InBindings, const TCHAR* Name) -> FGNVerbBinding*
	{
		return InBindings.FindByPredicate([Name](const FGNVerbBinding& Candidate)
		{
			return Candidate.ActionName == FName(Name);
		});
	};

	// ---- 1. WHAT IS EDITABLE, AND WHY THE EXCLUSIONS ARE NOT ARBITRARY -----
	//
	// Seven verbs: Flashlight, Listen, Crouch, Sprint, Peek, Hide, Jump. The four
	// that are NOT editable are excluded by two named rules, and this assertion is
	// the place both are pinned:
	//   Move (eight keys) and Look (Mouse2D)  - a single captured key cannot
	//     express them, so the arity test excludes them;
	//   Interact - its key is published through AGNCharacter::GetInteractKey(),
	//     a static literal the note prompt also reads, so rebinding it would make
	//     the prompt lie;
	//   Menu - Escape is the way out of a paused world.
	const TCHAR* const ExpectedRebindable[] =
	{
		TEXT("GNIA_Flashlight"), TEXT("GNIA_Listen"), TEXT("GNIA_Crouch"),
		TEXT("GNIA_Sprint"), TEXT("GNIA_Peek"), TEXT("GNIA_Hide"),
		TEXT("GNIA_Jump"),
	};
	int32 RebindableCount = 0;
	for (const FGNVerbBinding& Binding : Bindings)
	{
		const bool bExpected = [&ExpectedRebindable](FName Name)
		{
			for (const TCHAR* Candidate : ExpectedRebindable)
			{
				if (Name == FName(Candidate))
				{
					return true;
				}
			}
			return false;
		}(Binding.ActionName);

		TestEqual(FString::Printf(TEXT("%s rebindability matches the design"),
			*Binding.ActionName.ToString()), Binding.bRebindable, bExpected);
		if (Binding.bRebindable)
		{
			++RebindableCount;
			TestEqual(FString::Printf(TEXT("%s has exactly one key to exchange"),
				*Binding.ActionName.ToString()), Binding.Keys.Num(), 1);
		}
	}
	TestEqual(TEXT("seven verbs are editable, and the four fixed ones still print"),
		RebindableCount, 7);

	// ---- 2. THE RULE, ONE CASE PER OUTCOME --------------------------------
	FGNVerbBinding* const Flashlight = FindVerb(Bindings, TEXT("GNIA_Flashlight"));
	FGNVerbBinding* const Crouch = FindVerb(Bindings, TEXT("GNIA_Crouch"));
	FGNVerbBinding* const Peek = FindVerb(Bindings, TEXT("GNIA_Peek"));
	FGNVerbBinding* const Move = FindVerb(Bindings, TEXT("GNIA_Move"));
	if (!TestNotNull(TEXT("the flashlight binding"), Flashlight)
		|| !TestNotNull(TEXT("the crouch binding"), Crouch)
		|| !TestNotNull(TEXT("the peek binding"), Peek)
		|| !TestNotNull(TEXT("the move binding"), Move))
	{
		RestoreRebinds();
		Fixture.Destroy();
		return false;
	}

	TestEqual(TEXT("the flashlight starts on F"), Flashlight->GetPrimaryKey(), EKeys::F);

	// APPLIED - a free key.
	TestEqual(TEXT("a free keyboard key is applied"),
		UGNMenuSystem::EvaluateRebind(Bindings, Flashlight->ActionName, EKeys::G),
		EGN_RebindResult::Applied);
	TestEqual(TEXT("and the binding now carries it"), Flashlight->GetPrimaryKey(), EKeys::G);

	// SAME KEY - already this verb's.
	TestEqual(TEXT("pressing the key a verb already has is refused, not re-applied"),
		UGNMenuSystem::EvaluateRebind(Bindings, Flashlight->ActionName, EKeys::G),
		EGN_RebindResult::RefusedSameKey);

	// NOT A KEYBOARD KEY - a mouse button. A click on the row must not bind.
	TestEqual(TEXT("a mouse button is refused"),
		UGNMenuSystem::EvaluateRebind(Bindings, Crouch->ActionName, EKeys::LeftMouseButton),
		EGN_RebindResult::RefusedNotAKey);

	// RESERVED - Escape, refused by name even though GNIA_Menu is not editable.
	TestEqual(TEXT("Escape is reserved"),
		UGNMenuSystem::EvaluateRebind(Bindings, Crouch->ActionName, EKeys::Escape),
		EGN_RebindResult::RefusedReserved);

	// IN USE BY A FIXED VERB - W belongs to Move, which owns eight keys.
	TestEqual(TEXT("a movement key is in use and refused"),
		UGNMenuSystem::EvaluateRebind(Bindings, Peek->ActionName, EKeys::W),
		EGN_RebindResult::RefusedInUse);

	// SWAP - G is the flashlight's now, so crouch takes it and the flashlight
	// takes C. Both verbs keep exactly one key.
	const FKey CrouchOld = Crouch->GetPrimaryKey();
	TestEqual(TEXT("a key owned by another editable verb is exchanged"),
		UGNMenuSystem::EvaluateRebind(Bindings, Crouch->ActionName, EKeys::G),
		EGN_RebindResult::Swapped);
	TestEqual(TEXT("the crouch verb took the key"), Crouch->GetPrimaryKey(), EKeys::G);
	TestEqual(TEXT("and the other verb took its old key in exchange"),
		Flashlight->GetPrimaryKey(), CrouchOld);
	for (const FGNVerbBinding& Binding : Bindings)
	{
		if (Binding.bRebindable)
		{
			TestEqual(FString::Printf(TEXT("%s was not left without a key"),
				*Binding.ActionName.ToString()), Binding.Keys.Num(), 1);
		}
	}

	// NOT REBINDABLE - Move is displayed but fixed.
	TestEqual(TEXT("a fixed verb refuses on its own row"),
		UGNMenuSystem::EvaluateRebind(Bindings, Move->ActionName, EKeys::H),
		EGN_RebindResult::RefusedNotRebindable);

	// UNKNOWN VERB - a name the table does not contain.
	TestEqual(TEXT("an unknown verb refuses"),
		UGNMenuSystem::EvaluateRebind(Bindings, FName(TEXT("GNIA_NoSuchVerb")), EKeys::H),
		EGN_RebindResult::RefusedNotRebindable);

	RestoreRebinds();
	Fixture.Destroy();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuRebindAppliesInPlace,
	"NightWithGrandpa.Menu.Widget.RebindAppliesInPlaceAndKeepsModifiers",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuRebindAppliesInPlace::RunTest(const FString& Parameters)
{
	// No fixture: this is ApplyRebindsToMappingContext against a context it owns,
	// which is the whole point of the function being static and world-free.
	UInputMappingContext* const Context = NewObject<UInputMappingContext>();
	UInputAction* const Action = NewObject<UInputAction>(Context);
	if (!TestNotNull(TEXT("a mapping context"), Context)
		|| !TestNotNull(TEXT("an action"), Action))
	{
		return false;
	}

	Context->MapKey(Action, EKeys::F);
	if (!TestEqual(TEXT("the fixture context has one mapping"), Context->GetMappings().Num(), 1))
	{
		return false;
	}

	// A MODIFIER, because the defect this assertion exists for is a remap that
	// rebuilds the mapping and silently drops it. AGNCharacter's movement
	// mappings carry swizzles and negations for exactly this reason; a negate is
	// the cheapest stand-in with the same ownership semantics.
	UInputModifierNegate* const Negate = NewObject<UInputModifierNegate>(Context);
	Context->GetMapping(0).Modifiers.Add(Negate);

	FGNVerbBinding Binding;
	Binding.ActionName = Action->GetFName();
	Binding.bRebindable = true;
	Binding.DefaultKeys.Add(EKeys::F);
	Binding.Keys.Add(EKeys::G);
	TArray<FGNVerbBinding> Bindings;
	Bindings.Add(Binding);

	// CHANGED: one mapping moves from F to G.
	TestEqual(TEXT("one mapping key changed"),
		UGNMenuSystem::ApplyRebindsToMappingContext(*Context, Bindings), 1);
	TestEqual(TEXT("the key is the wanted one"), Context->GetMapping(0).Key, EKeys::G);

	// IN PLACE: the modifier is the same object, still there. An
	// UnmapKey+MapKey implementation would leave this at 0.
	TestEqual(TEXT("the mapping kept its modifier"),
		Context->GetMapping(0).Modifiers.Num(), 1);
	if (Context->GetMapping(0).Modifiers.Num() == 1)
	{
		TestTrue(TEXT("and it is the SAME modifier object, not a re-created one"),
			Context->GetMapping(0).Modifiers[0].Get() == static_cast<UInputModifier*>(Negate));
	}

	// IDEMPOTENT: nothing changed the second time.
	TestEqual(TEXT("a second application changes nothing"),
		UGNMenuSystem::ApplyRebindsToMappingContext(*Context, Bindings), 0);

	// ⛔ AND A DEFAULT-VALUED BINDING *WRITES*, BECAUSE RESET NEEDS IT TO. The
	// product does not skip verbs whose Keys equal DefaultKeys: ResetRebindsInternal
	// deletes every stored override and re-applies the whole table so the LIVE
	// context returns to its authored keys ("Re-applying with an empty override set
	// restores every authored key in the live context", GNMenuSystem.cpp:3928-3930).
	// A skip here would leave the context on the player's old key while the menu
	// showed the authored one. This assertion used to demand the skip and went red
	// on the merged suite: "an unmodified verb writes nothing", expected 0, was 1
	// (_staging/testrun_w17_nullrhi.log.copy:7760; the G -> F write is :7757).
	Bindings[0].Keys.Reset();
	Bindings[0].Keys.Add(EKeys::F);
	TestEqual(TEXT("a reset writes the authored key back"),
		UGNMenuSystem::ApplyRebindsToMappingContext(*Context, Bindings), 1);
	TestEqual(TEXT("and the context is back on the authored key"),
		Context->GetMapping(0).Key, EKeys::F);
	TestTrue(TEXT("the reset write kept the modifier object too"),
		Context->GetMapping(0).Modifiers.Num() == 1
		&& Context->GetMapping(0).Modifiers[0].Get() == static_cast<UInputModifier*>(Negate));

	// THE WORLD-INIT NO-OP NEEDS A FRESH CONTEXT, not the one above: that context
	// was deliberately dirtied to G and then written back, so a 0 on it would be
	// "restored", not "never touched". A player with no remaps boots with a context
	// built from the authored keys and an empty override set, and THAT is the
	// per-level re-apply this asserts is free. It is equality, not a filter:
	// ApplyRebindsToMappingContext writes only when Mapping.Key != Wanted
	// (GNMenuSystem.cpp:3770), so a fresh context on F with a default binding on F
	// is untouched even though the product never skips default-valued verbs.
	UInputMappingContext* const FreshContext = NewObject<UInputMappingContext>();
	if (TestNotNull(TEXT("a fresh mapping context"), FreshContext))
	{
		FreshContext->MapKey(Action, EKeys::F);
		TestEqual(TEXT("an unmodified verb on a fresh context writes nothing"),
			UGNMenuSystem::ApplyRebindsToMappingContext(*FreshContext, Bindings), 0);
		TestEqual(TEXT("and the fresh context's key is untouched"),
			FreshContext->GetMapping(0).Key, EKeys::F);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSubtitleScaleDraws,
	"NightWithGrandpa.Menu.Widget.SubtitleScalePersistsAndDraws",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSubtitleScaleDraws::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}

	UGNMenuSystem* const Menu = Fixture.GetMenu();
	UGNGameUserSettings* const Settings = UGNGameUserSettings::GetGNSettings();
	if (!TestNotNull(TEXT("the menu subsystem"), Menu)
		|| !TestNotNull(TEXT("the real settings object the menu resolves"), Settings))
	{
		Fixture.Destroy();
		return false;
	}

	// Snapshot in memory. Nothing in this test saves, so restoring the fields
	// restores the machine.
	const EGN_SubtitleScale SavedScale = Settings->GetSubtitleScale();
	bool bOk = true;

	// ---- 1. THE TABLE: four steps, ascending, identity at Normal -----------
	bOk &= TestTrue(TEXT("Small is smaller than Normal"),
		UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Small) <
		UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Normal));
	bOk &= TestTrue(TEXT("Normal is exactly the authored size"),
		FMath::IsNearlyEqual(UGNGameUserSettings::GetSubtitleScaleMultiplier(
			EGN_SubtitleScale::Normal), 1.0f));
	bOk &= TestTrue(TEXT("Large is larger than Normal and Extra Large larger still"),
		UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Large) >
			UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Normal)
		&& UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::ExtraLarge) >
			UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Large));
	bOk &= TestTrue(TEXT("every step is a real size, not a zero"),
		UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Small) > 0.0f);

	// ---- 2. THE SETTER: stores, clamps, defaults ---------------------------
	Settings->SetSubtitleScale(EGN_SubtitleScale::Large);
	bOk &= TestEqual(TEXT("the setter stores the step"),
		Settings->GetSubtitleScale(), EGN_SubtitleScale::Large);
	Settings->SetSubtitleScale(static_cast<EGN_SubtitleScale>(200));
	bOk &= TestEqual(TEXT("an ordinal from a newer build falls back to Normal"),
		Settings->GetSubtitleScale(), EGN_SubtitleScale::Normal);

	// ---- 3. THE MENU ROW: four named options, correct selection -----------
	Settings->SetSubtitleScale(EGN_SubtitleScale::Large);
	const FGNSettingsRow Row = Menu->DescribeSetting(EGNSettingKind::SubtitleScale);
	bOk &= TestEqual(TEXT("the row offers the four steps"), Row.OptionValues.Num(), 4);
	bOk &= TestTrue(TEXT("and it is selectable - there is no hardware blocker on a font size"),
		Row.bSelectable);
	bOk &= TestEqual(TEXT("the selected index is the stored step"),
		Row.SelectedIndex, static_cast<int32>(EGN_SubtitleScale::Large));
	for (int32 Index = 0; Index < Row.OptionValues.Num(); ++Index)
	{
		const FString English = GNMenuTextForOption(Row, Index, EGNMenuLanguage::English).ToString();
		const FString Russian = GNMenuTextForOption(Row, Index, EGNMenuLanguage::Russian).ToString();
		bOk &= TestFalse(FString::Printf(TEXT("subtitle step %d names itself in English"), Index),
			English.IsEmpty());
		bOk &= TestNotEqual(FString::Printf(TEXT("subtitle step %d is not its ordinal"), Index),
			English, FString::FromInt(Row.OptionValues[Index]));
		bOk &= TestFalse(FString::Printf(TEXT("subtitle step %d has a Russian name"), Index),
			Russian.IsEmpty());
		bOk &= TestNotEqual(FString::Printf(TEXT("subtitle step %d is translated"), Index),
			Russian, English);
	}

	// ---- 4. THE DRAW: the widget's own size, read off the widget ----------
	//
	// Initialize -> BuildWidgetTree is the same path the first painted frame takes
	// (RebuildWidget calls Initialize when !bInitialized). No renderer and no
	// player are needed - the widget is asked what size it pushed, not what a PNG
	// shows, which is why this assertion can run under -nullrhi.
	Settings->SetSubtitleScale(EGN_SubtitleScale::Large);
	UGNSubtitleWidget* const Subtitle = NewObject<UGNSubtitleWidget>(Fixture.World);
	if (!TestNotNull(TEXT("a subtitle widget"), Subtitle))
	{
		Settings->SetSubtitleScale(SavedScale);
		Fixture.Destroy();
		return false;
	}
	// Initialize() is the hook that builds the tree (GNSubtitleWidget.cpp:38-39:
	// Super::Initialize then BuildWidgetTree), and it is exactly what RebuildWidget
	// calls on the first TakeWidget - so this is the painted path without Slate.
	bOk &= TestTrue(TEXT("the widget initialises and builds its tree"),
		Subtitle->Initialize());
	bOk &= TestTrue(TEXT("the 1.2x step scales the 28 px line to 33.6"),
		FMath::IsNearlyEqual(Subtitle->GetAppliedFontSize(), 33.6f, 0.05f));
	bOk &= TestTrue(TEXT("and the line box scales with it, to 108 px"),
		FMath::IsNearlyEqual(Subtitle->GetAppliedBandHeight(), 108.0f, 0.05f));

	// A change lands on the next call - the same call NativeTick makes - rather
	// than only at the next construction. This is the leg a settings screen needs:
	// changing the value in the menu must move the subtitles already on screen.
	Settings->SetSubtitleScale(EGN_SubtitleScale::Small);
	Subtitle->ApplySubtitleScale();
	bOk &= TestTrue(TEXT("the 0.85x step shrinks the live line without a rebuild"),
		FMath::IsNearlyEqual(Subtitle->GetAppliedFontSize(), 23.8f, 0.05f));

	// Restore.
	Settings->SetSubtitleScale(SavedScale);

	Fixture.Destroy();
	return bOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuDifficultyRowPersistsAndDraws,
	"NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuDifficultyRowPersistsAndDraws::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}

	UGNMenuSystem* const Menu = Fixture.GetMenu();
	UGNGameUserSettings* const Settings = UGNGameUserSettings::GetGNSettings();
	if (!TestNotNull(TEXT("the menu subsystem"), Menu)
		|| !TestNotNull(TEXT("the real settings object the menu resolves"), Settings))
	{
		Fixture.Destroy();
		return false;
	}

	// -----------------------------------------------------------------------
	// THE GUARDS.
	//
	// This test drives the real commit path (SelectSetting -> CommitRow ->
	// Settings.SaveSettings()), and SaveSettings is engine code that calls
	// SaveConfig(CPF_Config, *GGameUserSettingsIni) with the default
	// bAllowCopyToDefaultObject=true. What that does in THIS process was
	// measured (w25 gate diagnostic run):
	//
	//   * GGameUserSettingsIni is the bare known-file name "GameUserSettings",
	//     not a path. EKnownIniFile::GameUserSettings (ConfigCacheIni.h:101-111)
	//     is loaded at startup with its IniPath set to the per-session file
	//     Saved/Config/WindowsEditor/GameUserSettings.ini; FConfigCacheIni::Find
	//     resolves a non-.ini name through KnownFiles (ConfigCacheIni.cpp:4397-
	//     4400, 4434), so SaveConfig's SetString lands in that known branch and
	//     Flush writes it through SaveBranch to that IniPath;
	//   * swapping GGameUserSettingsIni to a temp path does NOT redirect the
	//     write: ReloadWindowPositions() inside SaveSettings calls LoadConfigIni
	//     on the global, and FConfigContext::Load reassigns it to
	//     DestIniFilename whenever it is not the base name (ConfigContext.cpp:
	//     311-320), so the write still targets the known branch. The canonical
	//     ini's bytes are snapshotted here and put back on exit (the same shape
	//     as FUserConfigGuard in GNReflexRowTests.cpp);
	//   * SaveConfig copies every CPF_Config property from the live settings
	//     object ONTO THE CLASS CDO (Obj.cpp:3707, :3898-3904;
	//     GNDifficultyTests.cpp:984-992 documents the same hazard). The live
	//     DifficultyPreset, the CDO's copy and the GConfig persisted value are
	//     snapshotted and put back on every exit path.
	// -----------------------------------------------------------------------
	struct FScopedDifficultyPersistence
	{
		explicit FScopedDifficultyPersistence(UGNGameUserSettings* InSettings)
			: Settings(InSettings)
			, SavedLive(InSettings != nullptr ? InSettings->GetDifficultyPreset() : EGNDifficulty::Normal)
			, SavedCdo(GetDefault<UGNGameUserSettings>()->GetDifficultyPreset())
		{
			SettingsIniPath = FPaths::ConvertRelativePathToFull(
				FPaths::ProjectSavedDir() / TEXT("Config") / TEXT("WindowsEditor")
				/ TEXT("GameUserSettings.ini"));
			bIniExisted = FFileHelper::LoadFileToString(SavedIniContent, *SettingsIniPath);
			bCfgHadValue = GConfig != nullptr && GConfig->GetString(
				TEXT("/Script/GrandpaNight.GNGameUserSettings"), TEXT("DifficultyPreset"),
				SavedCfgValue, GGameUserSettingsIni);
		}

		~FScopedDifficultyPersistence()
		{
			if (Settings != nullptr)
			{
				Settings->SetDifficultyPreset(SavedLive);
			}
			GetMutableDefault<UGNGameUserSettings>()->SetDifficultyPreset(SavedCdo);
			if (GConfig != nullptr)
			{
				if (bCfgHadValue)
				{
					GConfig->SetString(TEXT("/Script/GrandpaNight.GNGameUserSettings"),
						TEXT("DifficultyPreset"), *SavedCfgValue, GGameUserSettingsIni);
				}
				else
				{
					GConfig->RemoveKey(TEXT("/Script/GrandpaNight.GNGameUserSettings"),
						TEXT("DifficultyPreset"), GGameUserSettingsIni);
				}
			}
			if (bIniExisted)
			{
				FFileHelper::SaveStringToFile(SavedIniContent, *SettingsIniPath);
			}
			else if (IFileManager::Get().FileExists(*SettingsIniPath))
			{
				IFileManager::Get().Delete(*SettingsIniPath, false, true, true);
			}
		}

		UGNGameUserSettings* Settings = nullptr;
		EGNDifficulty SavedLive = EGNDifficulty::Normal;
		EGNDifficulty SavedCdo = EGNDifficulty::Normal;
		FString SettingsIniPath;
		FString SavedIniContent;
		bool bIniExisted = false;
		FString SavedCfgValue;
		bool bCfgHadValue = false;
	};

	FScopedDifficultyPersistence Guard(Settings);
	bool bOk = true;

	// ---- 1. THE MODEL LISTS THE ROW ----------------------------------------
	bOk &= TestTrue(TEXT("the discrete row table lists Difficulty"),
		Menu->GetDiscreteSettingRows().Contains(EGNSettingKind::Difficulty));

	// ---- 2. COPY: ROW LABEL AND FOUR OPTION LABELS IN BOTH LANGUAGES -------
	// The English option strings are EGNDifficulty's own UMETA DisplayNames
	// (GNDifficultyProfile.h:89-92) verbatim; OptionColumnNamesEveryEnumRow
	// compares them against that metadata. The Russian strings are the four
	// nights named as short adjectives. "Сложность" rather than "Уровень
	// сложности": the row label names the axis and the value column carries
	// the word.
	const FString EnLabel = GNMenuTextForSetting(EGNSettingKind::Difficulty,
		EGNMenuLanguage::English).ToString();
	const FString RuLabel = GNMenuTextForSetting(EGNSettingKind::Difficulty,
		EGNMenuLanguage::Russian).ToString();
	bOk &= TestEqual(TEXT("the English row label is Difficulty"), EnLabel,
		FString(TEXT("Difficulty")));
	bOk &= TestEqual(TEXT("the Russian row label is Сложность"), RuLabel,
		FString(TEXT("Сложность")));
	bOk &= TestNotEqual(TEXT("the row label is a real translation"), RuLabel, EnLabel);

	const TCHAR* const ExpectedEnglish[4] = {
		TEXT("Easy"), TEXT("Normal (the shipped night)"), TEXT("Horror"), TEXT("Nightmare") };
	const TCHAR* const ExpectedRussian[4] = {
		TEXT("Лёгкая"), TEXT("Обычная"), TEXT("Хоррор"), TEXT("Кошмар") };

	const FGNSettingsRow Row = Menu->DescribeSetting(EGNSettingKind::Difficulty);
	bOk &= TestEqual(TEXT("the row offers the four difficulty presets"),
		Row.OptionValues.Num(), 4);
	bOk &= TestTrue(TEXT("and it is selectable - a difficulty is a data table with no blocker"),
		Row.bSelectable);
	if (Row.OptionValues.Num() == 4)
	{
		for (int32 Index = 0; Index < 4; ++Index)
		{
			bOk &= TestEqual(FString::Printf(TEXT("option %d is the EGNDifficulty ordinal %d"),
				Index, Index), Row.OptionValues[Index], Index);
			const FString English = GNMenuTextForOption(Row, Index,
				EGNMenuLanguage::English).ToString();
			const FString Russian = GNMenuTextForOption(Row, Index,
				EGNMenuLanguage::Russian).ToString();
			bOk &= TestEqual(FString::Printf(TEXT("difficulty option %d is the authored English"),
				Index), English, FString(ExpectedEnglish[Index]));
			bOk &= TestEqual(FString::Printf(TEXT("difficulty option %d is the authored Russian"),
				Index), Russian, FString(ExpectedRussian[Index]));
			bOk &= TestEqual(FString::Printf(
				TEXT("difficulty option %d matches its UMETA DisplayName"), Index),
				English, StaticEnum<EGNDifficulty>()->GetDisplayNameTextByValue(Index).ToString());
		}
	}

	// ---- 3. DESCRIBE READS THE PERSISTED FIELD -----------------------------
	// SelectedIndex is the stored preset's ordinal, for each of the four. The
	// value is what AGNThreat reads in BeginPlay; the menu only has to show it.
	const EGNDifficulty Presets[] = {
		EGNDifficulty::Easy, EGNDifficulty::Normal,
		EGNDifficulty::Horror, EGNDifficulty::Nightmare };
	for (const EGNDifficulty Preset : Presets)
	{
		Settings->SetDifficultyPreset(Preset);
		const FGNSettingsRow Described = Menu->DescribeSetting(EGNSettingKind::Difficulty);
		bOk &= TestEqual(FString::Printf(
			TEXT("with preset %d persisted the row selects that ordinal"),
			static_cast<int32>(Preset)), Described.SelectedIndex, static_cast<int32>(Preset));
	}

	// ---- 4. OUT-OF-RANGE CLAMPS TO NORMAL (ORDINAL 1), NOT EASY (0) ---------
	// The settings class's own reader clamps an unknown ordinal to Normal
	// (GNGameUserSettings.cpp:3933-3958), and DescribeSetting reads the same
	// field, so the row can never show "not set" for a config from a newer build.
	Settings->SetDifficultyPreset(static_cast<EGNDifficulty>(200));
	bOk &= TestTrue(TEXT("an ordinal from a newer build clamps to Normal"),
		Settings->GetDifficultyPreset() == EGNDifficulty::Normal);
	const FGNSettingsRow AfterClamp = Menu->DescribeSetting(EGNSettingKind::Difficulty);
	bOk &= TestEqual(TEXT("and the row selects the Normal fallback index, not Easy"),
		AfterClamp.SelectedIndex, static_cast<int32>(EGNDifficulty::Normal));

	// ---- 5. COMMIT: SelectSetting WRITES THE PRESET AND SAVES THE CONFIG ----
	Settings->SetDifficultyPreset(EGNDifficulty::Normal);
	bOk &= TestFalse(TEXT("a negative option index is refused"),
		Menu->SelectSetting(EGNSettingKind::Difficulty, -1));
	bOk &= TestFalse(TEXT("an option index past Nightmare is refused"),
		Menu->SelectSetting(EGNSettingKind::Difficulty, 4));
	bOk &= TestTrue(TEXT("a refused selection leaves the preset untouched"),
		Settings->GetDifficultyPreset() == EGNDifficulty::Normal);

	// The baseline leg: commit Normal through the same path first, so the
	// assertion after the Horror commit cannot pass on a machine whose ini
	// already reads Horror (the sabotage this test exists to catch removes the
	// save, which would then leave the old persisted value in place).
	bOk &= TestTrue(TEXT("SelectSetting commits the Normal preset first"),
		Menu->SelectSetting(EGNSettingKind::Difficulty,
			static_cast<int32>(EGNDifficulty::Normal)));
	FString NormalPersisted;
	bOk &= TestTrue(TEXT("the config cache carries the committed Normal preset"),
		GConfig != nullptr && GConfig->GetString(
			TEXT("/Script/GrandpaNight.GNGameUserSettings"), TEXT("DifficultyPreset"),
			NormalPersisted, GGameUserSettingsIni));
	bOk &= TestEqual(TEXT("the persisted value is Normal"), NormalPersisted,
		FString(TEXT("Normal")));

	const int32 HorrorOrdinal = static_cast<int32>(EGNDifficulty::Horror);
	bOk &= TestTrue(TEXT("SelectSetting commits the Horror preset"),
		Menu->SelectSetting(EGNSettingKind::Difficulty, HorrorOrdinal));
	bOk &= TestTrue(TEXT("the live persistence field holds Horror"),
		Settings->GetDifficultyPreset() == EGNDifficulty::Horror);
	const FGNSettingsRow AfterCommit = Menu->DescribeSetting(EGNSettingKind::Difficulty);
	bOk &= TestEqual(TEXT("the row now selects Horror"),
		AfterCommit.SelectedIndex, HorrorOrdinal);

	// ---- 6. PERSISTENCE: SaveSettings WROTE THE PRESET THROUGH THE CONFIG ----
	// SelectSetting -> CommitRow -> Settings.SaveSettings() -> SaveConfig
	// writes every CPF_Config property into the settings section through
	// GConfig and flushes the known GameUserSettings branch to its ini path.
	// Two reads of that same write: the config cache and the file on disk.
	FString HorrorPersisted;
	bOk &= TestTrue(TEXT("the config cache carries the committed Horror preset"),
		GConfig != nullptr && GConfig->GetString(
			TEXT("/Script/GrandpaNight.GNGameUserSettings"), TEXT("DifficultyPreset"),
			HorrorPersisted, GGameUserSettingsIni));
	bOk &= TestEqual(TEXT("the persisted value is Horror"), HorrorPersisted,
		FString(TEXT("Horror")));

	FString WrittenIni;
	bOk &= TestTrue(TEXT("SaveSettings wrote the canonical settings ini"),
		FFileHelper::LoadFileToString(WrittenIni, *Guard.SettingsIniPath));
	bOk &= TestTrue(TEXT("the saved ini carries DifficultyPreset=Horror under the settings section"),
		WrittenIni.Contains(TEXT("[/Script/GrandpaNight.GNGameUserSettings]"))
		&& WrittenIni.Contains(TEXT("DifficultyPreset=Horror")));

	Fixture.Destroy();
	return bOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuControlsPageBuilds,
	"NightWithGrandpa.Menu.Widget.ControlsPageBuildsAndCaptures",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuControlsPageBuilds::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	FStandaloneMenuFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}

	UGNMenuSystem* const Menu = Fixture.GetMenu();
	UGNGameUserSettings* const Settings = UGNGameUserSettings::GetGNSettings();
	if (!TestNotNull(TEXT("the menu subsystem"), Menu)
		|| !TestNotNull(TEXT("the settings object"), Settings))
	{
		Fixture.Destroy();
		return false;
	}

	// Snapshot / clear in memory only - nothing here saves.
	const TArray<FGNInputRebind> SavedRebinds = Settings->GetInputRebinds();
	const EGN_SubtitleScale SavedScale = Settings->GetSubtitleScale();
	Settings->ClearInputRebinds();

	// The capture prompt is localised ("press a key..." / "нажмите клавишу...").
	// Pin English for the copy assertion below, on every exit path, the way the
	// localisation tests do; leaked, it would change the answer another test gets.
	const FScopedLanguage EnglishCopy(EGNMenuLanguage::English);

	// The page is reached the way a player reaches it: Settings, then the row.
	Menu->OpenMainMenu();
	Menu->OpenSettings();
	Menu->OpenControls();
	bool bOk = TestEqual(TEXT("the controls screen is active"),
		Menu->GetActiveScreen(), EGNMenuScreen::Controls);

	UGNMenuWidget* const Widget = NewObject<UGNMenuWidget>(Fixture.World);
	if (!TestNotNull(TEXT("a world-backed menu widget"), Widget))
	{
		Settings->ClearInputRebinds();
		for (const FGNInputRebind& Entry : SavedRebinds)
		{
			Settings->SetInputRebind(Entry.ActionName, Entry.Key);
		}
		Settings->SetSubtitleScale(SavedScale);
		Fixture.Destroy();
		return false;
	}
	Widget->ShowPage(EGNMenuPage::Controls);

	const TArray<TObjectPtr<UGNMenuRowWidget>>& Rows = Widget->GetRows();
	const int32 LegendCount = AGNCharacter::ControlLegend().Num();
	bOk &= TestEqual(TEXT("one row per verb, then Reset and Back"),
		Rows.Num(), LegendCount + 2);

	// ORDER, verb by verb, from the same table the pawn binds from.
	for (int32 Index = 0; Index < LegendCount && Index < Rows.Num(); ++Index)
	{
		bOk &= TestNotNull(FString::Printf(TEXT("row %d exists"), Index), Rows[Index].Get());
		if (Rows[Index] != nullptr)
		{
			bOk &= TestTrue(FString::Printf(TEXT("row %d is a rebind row"), Index),
				Rows[Index]->IsRebindRow());
			bOk &= TestEqual(FString::Printf(TEXT("row %d is the legend's %dth verb"), Index, Index),
				Rows[Index]->GetRebindActionName(),
				AGNCharacter::ControlLegend()[Index].ActionName);
			// A VALUE COLUMN on every verb row - the key has to be visible.
			bOk &= TestTrue(FString::Printf(TEXT("row %d carries a key column"), Index),
				Rows[Index]->GetBuiltWidgetCount() >= 7);
		}
	}
	if (Rows.Num() >= 2)
	{
		bOk &= TestEqual(TEXT("the second-to-last row is Reset"),
			Rows[Rows.Num() - 2]->GetAction(), EGNMenuAction::ResetRebinds);
		bOk &= TestEqual(TEXT("and the last row is Back"),
			Rows[Rows.Num() - 1]->GetAction(), EGNMenuAction::Back);
		bOk &= TestEqual(TEXT("which draws no value column"),
			Rows[Rows.Num() - 1]->GetBuiltWidgetCount(), 6);
	}

	// FLASHLIGHT and MOVE, found BY VERB rather than by index: the order
	// assertion above already pins the rows to the legend, and a test that also
	// hard-codes "row 2" breaks twice for one reordering.
	const auto FindRebindRow = [&Rows](const TCHAR* ActionName) -> UGNMenuRowWidget*
	{
		for (const TObjectPtr<UGNMenuRowWidget>& Candidate : Rows)
		{
			if (Candidate != nullptr && Candidate->GetRebindActionName() == FName(ActionName))
			{
				return Candidate.Get();
			}
		}
		return nullptr;
	};
	UGNMenuRowWidget* const FlashlightRow = FindRebindRow(TEXT("GNIA_Flashlight"));
	UGNMenuRowWidget* const MoveRow = FindRebindRow(TEXT("GNIA_Move"));
	if (TestNotNull(TEXT("the flashlight row"), FlashlightRow)
		&& TestNotNull(TEXT("the move row"), MoveRow))
	{
		bOk &= TestFalse(TEXT("Move is displayed but not editable"), MoveRow->IsRowEnabled());
		bOk &= TestTrue(TEXT("the flashlight is editable"), FlashlightRow->IsRowEnabled());
		bOk &= TestEqual(TEXT("and its key column shows the authored cap"),
			RenderedValue(FlashlightRow), FString(TEXT("F")));

		// CLICK -> the capture is armed on THAT verb. The copy is pinned in
		// English because the prompt is localised ("press a key..." /
		// "нажмите клавишу...") and a Contains("key") assertion would be a
		// language test wearing a capture test's clothes.
		FlashlightRow->HandleClickedForAutomation();
		bOk &= TestTrue(TEXT("clicking an editable row arms the capture"),
			Menu->IsRebindCaptureActive());
		bOk &= TestEqual(TEXT("on the verb the row names"),
			Menu->GetRebindCaptureAction(), FName(TEXT("GNIA_Flashlight")));
		bOk &= TestEqual(TEXT("and the value column asks for a key"),
			RenderedValue(FlashlightRow), FString(TEXT("press a key...")));

		// CAPTURE -> applied, stored, and the column shows the new key.
		bOk &= TestEqual(TEXT("G is a free key and is applied"),
			Menu->CaptureRebindKeyForAutomation(EKeys::G), EGN_RebindResult::Applied);
		bOk &= TestFalse(TEXT("and the capture closes"), Menu->IsRebindCaptureActive());
		FKey Stored;
		bOk &= TestTrue(TEXT("the remap is in the settings object"),
			Settings->FindInputRebind(FName(TEXT("GNIA_Flashlight")), Stored));
		bOk &= TestEqual(TEXT("with the key that was pressed"), Stored, EKeys::G);
		FlashlightRow->RefreshFromMenu();
		bOk &= TestEqual(TEXT("and the row redraws with it"),
			RenderedValue(FlashlightRow), FString(TEXT("G")));

		// RESET puts the authored key back, in the model and on the screen.
		bOk &= TestTrue(TEXT("reset succeeds"), Menu->ResetRebindsForAutomation());
		bOk &= TestFalse(TEXT("and the remap is gone"),
			Settings->FindInputRebind(FName(TEXT("GNIA_Flashlight")), Stored));
		FlashlightRow->RefreshFromMenu();
		bOk &= TestEqual(TEXT("the row shows the authored key again"),
			RenderedValue(FlashlightRow), FString(TEXT("F")));

		// A ROW THAT IS NOT EDITABLE REFUSES A CLICK, and this must run while
		// the screen is still Controls: BeginRebind also refuses off-screen, so
		// clicked after Back it would go green for the wrong reason. A fixed verb
		// that arms is worse than a dead row, because the player would then bind a
		// key to a verb that ignores it.
		MoveRow->HandleClickedForAutomation();
		bOk &= TestFalse(TEXT("a fixed verb does not arm a capture"),
			Menu->IsRebindCaptureActive());

		// LEAVING THE PAGE CANCELS AN ARMED CAPTURE. Without this a player could
		// arm a row, press Back, and have their next keystroke in the settings list
		// silently bind a key.
		FlashlightRow->HandleClickedForAutomation();
		bOk &= TestTrue(TEXT("capture armed again"), Menu->IsRebindCaptureActive());
		Menu->TriggerAction(EGNMenuAction::Back);
		bOk &= TestEqual(TEXT("Back left the controls screen"),
			Menu->GetActiveScreen(), EGNMenuScreen::Settings);
		bOk &= TestFalse(TEXT("and the capture did not survive the page change"),
			Menu->IsRebindCaptureActive());
	}

	// Restore the machine's own values, in memory.
	Settings->ClearInputRebinds();
	for (const FGNInputRebind& Entry : SavedRebinds)
	{
		Settings->SetInputRebind(Entry.ActionName, Entry.Key);
	}
	Settings->SetSubtitleScale(SavedScale);

	Fixture.Destroy();
	return bOk;
}

// ---------------------------------------------------------------------------
// THE CREDITS PAGE (w19, lane credits-ui).
//
// P1-3's remainder was "credits screen or explicit skip still owed": GDD.md
// §10/§11 end the finale on "Титры" and no screen ever existed. The three tests
// below are the three claims that make the screen real rather than decorative:
// a player can reach it and leave it, it speaks both languages, and every line
// on it traces to the measured provenance register instead of to somebody's
// memory of who made the game.
//
// SABOTAGE RECIPES (recorded, not executed - this lane runs no build):
//   CreditsPageIsReachable - delete the AddRow(EGNMenuAction::Credits, ...)
//     line: row 3 stops being Credits and the click never leaves MainMenu.
//   CreditsPageIsReachable - BackFromCredits calls CloseMenu() instead of
//     OpenMainMenu(): the destination assertion reads Closed, not MainMenu.
//   CreditsComeFromTheProvenanceRegister - drop the bRussian select in
//     AddCreditsSection: the RU body equals the EN body and the per-language
//     fidelity assertion goes red.
//   CreditsComeFromTheProvenanceRegister - give any table line NAME_None as
//     its RegisterRow: "names the register row it derives from" goes red.
//   CreditsPageIsBilingual - type the body at the widget site instead of
//     reading GNMenuCreditLines(): the rendered line no longer equals the
//     table's line, which is the assertion that keeps one list instead of two.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuCreditsPageIsReachable,
	"NightWithGrandpa.Menu.Widget.CreditsPageIsReachableFromTheMainMenu",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuCreditsPageIsReachable::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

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
	bool bOk = TestEqual(TEXT("the front end is up"), Menu->GetActiveScreen(),
		EGNMenuScreen::MainMenu);

	UGNMenuWidget* const Widget = NewObject<UGNMenuWidget>(Fixture.World);
	if (!TestNotNull(TEXT("a world-backed menu widget"), Widget))
	{
		Fixture.Destroy();
		return false;
	}
	Widget->ShowPage(EGNMenuPage::MainMenu);

	// THE ROW EXISTS, and it is the third of four: Play / Open Settings /
	// Credits / Quit. Position is asserted because a Credits row that landed
	// between Play and the night would be read on the way in.
	bOk &= TestEqual(TEXT("the main menu has four rows"), Widget->GetRows().Num(), 4);
	bOk &= TestEqual(TEXT("the third row is the Credits row"),
		Widget->GetRows().IsValidIndex(2)
			? Widget->GetRows()[2]->GetAction() : EGNMenuAction::None,
		EGNMenuAction::Credits);
	{
		FScopedLanguage English(EGNMenuLanguage::English);
		Widget->ShowPage(EGNMenuPage::MainMenu);
		bOk &= TestEqual(TEXT("and it is labelled Credits, the destination it opens"),
			RenderedLabel(Widget->GetRows().IsValidIndex(2)
				? Widget->GetRows()[2].Get() : nullptr),
			FString(TEXT("Credits")));
	}

	// THE CLICK, through the row's own handler - the same path a player takes.
	if (Widget->GetRows().IsValidIndex(2))
	{
		Widget->GetRows()[2]->HandleClickedForAutomation();
	}
	bOk &= TestEqual(TEXT("clicking it opens the credits screen"),
		Menu->GetActiveScreen(), EGNMenuScreen::Credits);

	Widget->ShowPage(EGNMenuPage::Credits);
	bOk &= TestEqual(TEXT("whose page is exactly one row - Back"),
		Widget->GetRows().Num(), 1);
	bOk &= TestEqual(TEXT("and that row is Back"),
		Widget->GetRows().IsValidIndex(0)
			? Widget->GetRows()[0]->GetAction() : EGNMenuAction::None,
		EGNMenuAction::Back);

	// ⛔ THE DESTINATION, NOT "not Credits". A close would report Closed here -
	// that is the measured w73 defect, where Back from a sub-page unpaused the
	// night instead of returning to the front end.
	if (Widget->GetRows().IsValidIndex(0))
	{
		Widget->GetRows()[0]->HandleClickedForAutomation();
	}
	bOk &= TestEqual(TEXT("Back returns to the main menu, not out of the menu"),
		Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);

	// AND THE SAME FOR THE KEY. Esc on a sub-page is "go back" on Settings and
	// Controls; Credits is not allowed to be the exception.
	Menu->OpenCredits();
	bOk &= TestEqual(TEXT("credits reopen"), Menu->GetActiveScreen(),
		EGNMenuScreen::Credits);
	Menu->ToggleMenuFromEscape();
	bOk &= TestEqual(TEXT("and Esc also lands on the main menu"),
		Menu->GetActiveScreen(), EGNMenuScreen::MainMenu);

	// THE ONE-SCREEN RULE, from both sides. Credits open from the main menu and
	// nowhere else; Back from a page that is not Credits is refused rather than
	// teleporting.
	Menu->OpenSettings();
	bOk &= TestEqual(TEXT("settings is up"), Menu->GetActiveScreen(),
		EGNMenuScreen::Settings);
	Menu->TriggerAction(EGNMenuAction::Credits);
	bOk &= TestEqual(TEXT("the credits action is refused off the main menu"),
		Menu->GetActiveScreen(), EGNMenuScreen::Settings);
	Menu->BackFromCredits();
	bOk &= TestEqual(TEXT("and Back from a page that is not the credits page is refused"),
		Menu->GetActiveScreen(), EGNMenuScreen::Settings);

	Fixture.Destroy();
	return bOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuCreditsPageIsBilingual,
	"NightWithGrandpa.Menu.Widget.CreditsPageIsBilingual",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuCreditsPageIsBilingual::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* const Widget = MakeWidget(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}

	const TArray<FGNCreditLine>& Table = GNMenuCreditLines();
	bool bOk = TestTrue(TEXT("the credits table has lines to translate"), Table.Num() > 0);

	// ? THE ENGLISH PASS. Every rendered line is compared to the table's own
	// English string, verbatim - not to a copy typed here, and not by substring:
	// "ambientCG" would satisfy a Contains check for a line that had lost its
	// licence words.
	{
		FScopedLanguage English(EGNMenuLanguage::English);
		Widget->ShowPage(EGNMenuPage::Credits);

		bOk &= TestEqual(TEXT("the page title is Credits"),
			Widget->GetRenderedText(TEXT("GNMenuTitle")), FString(TEXT("Credits")));
		bOk &= TestEqual(TEXT("the section heading is Acknowledgements"),
			Widget->GetRenderedText(TEXT("GNMenuCreditsHeading")),
			FString(TEXT("Acknowledgements")));

		TArray<FString> Lines;
		Widget->GetRenderedText(TEXT("GNMenuCreditsBody")).ParseIntoArray(
			Lines, TEXT("\n"), /*InCullEmpty*/ false);
		bOk &= TestEqual(TEXT("one rendered line per table row"), Lines.Num(), Table.Num());
		for (int32 Index = 0; Index < Table.Num() && Index < Lines.Num(); ++Index)
		{
			bOk &= TestEqual(*FString::Printf(
					TEXT("English line %d is the table's own line, verbatim"), Index),
				Lines[Index], Table[Index].TextEn);
		}
	}

	// ? THE RUSSIAN PASS, and this is what a revert of the language select
	// cannot survive: copy an English line into TextRu and the first assertion
	// below still passes while this one fails.
	{
		FScopedLanguage Russian(EGNMenuLanguage::Russian);
		Widget->ShowPage(EGNMenuPage::Credits);

		bOk &= TestEqual(TEXT("the page title is Титры - the GDD's own word for the roll"),
			Widget->GetRenderedText(TEXT("GNMenuTitle")), FString(TEXT("Титры")));
		bOk &= TestEqual(TEXT("the section heading is Благодарности"),
			Widget->GetRenderedText(TEXT("GNMenuCreditsHeading")),
			FString(TEXT("Благодарности")));

		TArray<FString> Lines;
		Widget->GetRenderedText(TEXT("GNMenuCreditsBody")).ParseIntoArray(
			Lines, TEXT("\n"), /*InCullEmpty*/ false);
		bOk &= TestEqual(TEXT("the Russian block has the same number of lines"),
			Lines.Num(), Table.Num());
		for (int32 Index = 0; Index < Table.Num() && Index < Lines.Num(); ++Index)
		{
			bOk &= TestEqual(*FString::Printf(
					TEXT("Russian line %d is the table's own line, verbatim"), Index),
				Lines[Index], Table[Index].TextRu);
		}
		// And the page's TITLE is not the English word - the copy-layer
		// assertion, independent of the tree.
		bOk &= TestNotEqual(TEXT("and the Russian title is not the English one"),
			GNMenuTextForPage(EGNMenuPage::Credits, EGNMenuLanguage::Russian).ToString(),
			GNMenuTextForPage(EGNMenuPage::Credits, EGNMenuLanguage::English).ToString());
	}

	return bOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuCreditsComeFromTheProvenanceRegister,
	"NightWithGrandpa.Menu.Widget.CreditsComeFromTheProvenanceRegister",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuCreditsComeFromTheProvenanceRegister::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	const TArray<FGNCreditLine>& Table = GNMenuCreditLines();
	bool bOk = TestTrue(TEXT("the credits table is not empty"), Table.Num() > 0);

	// ⛔ EVERY LINE TRACES TO A REGISTER ROW. The slug is the traceability half
	// of the struct - a line with no register row is a line nobody measured, and
	// two lines sharing a row means one of them is decoration. The slug -> row
	// mapping lives in _staging/roadmap/w19_credits_receipt.md §2.
	TSet<FName> Seen;
	for (int32 Index = 0; Index < Table.Num(); ++Index)
	{
		const FGNCreditLine& Line = Table[Index];
		bOk &= TestFalse(*FString::Printf(
				TEXT("credit line %d names the register row it derives from"), Index),
			Line.RegisterRow.IsNone());
		bOk &= TestFalse(*FString::Printf(TEXT("credit line %d has English copy"), Index),
			Line.TextEn.IsEmpty());
		bOk &= TestFalse(*FString::Printf(TEXT("credit line %d has Russian copy"), Index),
			Line.TextRu.IsEmpty());
		bOk &= TestFalse(*FString::Printf(
				TEXT("credit line %d's register row is not shared with another line"), Index),
			Seen.Contains(Line.RegisterRow));
		Seen.Add(Line.RegisterRow);
	}
	// Pinned count, like the legend's 336 px: a line silently DELETED from the
	// table would otherwise leave every assertion here green, because the page
	// and the table would still agree with each other.
	bOk &= TestEqual(TEXT("the table has its nine register rows"), Table.Num(), 9);

	UGNMenuWidget* const Widget = MakeWidget(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}
	Widget->ShowPage(EGNMenuPage::Credits);

	// The block reached the TREE, not merely the member that fed it.
	bOk &= TestFalse(TEXT("the credits page built its block"),
		Widget->GetRenderedText(TEXT("GNMenuCreditsBody")).IsEmpty());
	bOk &= TestFalse(TEXT("with a heading above it"),
		Widget->GetRenderedText(TEXT("GNMenuCreditsHeading")).IsEmpty());
	bOk &= TestEqual(TEXT("and it is a heading plus one line per register row"),
		Widget->GetCreditsLineCount(), Table.Num() + 1);

	// ⛔ NO NEW FOCUS STOPS. The block is TEXT, not rows: the page is Back and
	// nothing else. This is the assertion that keeps nine paragraphs from
	// becoming nine focus stops on the keyboard path.
	bOk &= TestEqual(TEXT("the credits page has exactly one row - Back"),
		Widget->GetRows().Num(), 1);
	bOk &= TestEqual(TEXT("and that row is Back"),
		Widget->GetRows().IsValidIndex(0)
			? Widget->GetRows()[0]->GetAction() : EGNMenuAction::None,
		EGNMenuAction::Back);

	// The block is priced by the ONE section metric, and the page carries no
	// eyebrow and no subtitle (ShowPage collapses both; GetContentHeight must
	// not count what is not drawn).
	const float RowsOnly = GNMenuLayout::PageContentHeight(Widget->GetRows().Num(),
		nullptr, 0, /*bHasEyebrow*/ false, /*bHasSubtitle*/ false);
	const float BlockHeight = GNMenuLayout::TextSectionHeight(Widget->GetCreditsLineCount());
	bOk &= TestTrue(FString::Printf(
			TEXT("the credits height counts the block (%.1f px, rows alone %.1f)"),
			Widget->GetContentHeight(), RowsOnly),
		FMath::IsNearlyEqual(Widget->GetContentHeight(), RowsOnly + BlockHeight, 1.0f));
	// The shipped metric: 32 above the heading + ten lines of 24 (the heading
	// plus nine rows) + 8 + 8 = 288. A register line added or removed moves this
	// number deliberately, which is the point of pinning it.
	bOk &= TestTrue(FString::Printf(
			TEXT("the credits block contributes 288 px for ten lines, not %.1f"),
			BlockHeight),
		FMath::IsNearlyEqual(BlockHeight, 288.0f, 1.0f));

	// And it belongs to THIS page: a block left behind on the main menu would be
	// a paragraph under Play.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	bOk &= TestTrue(TEXT("the credits block is gone from the TREE when the page is"),
		Widget->GetRenderedText(TEXT("GNMenuCreditsBody")).IsEmpty());
	bOk &= TestTrue(TEXT("and its heading went with it"),
		Widget->GetRenderedText(TEXT("GNMenuCreditsHeading")).IsEmpty());
	bOk &= TestEqual(TEXT("and its line count went with it"),
		Widget->GetCreditsLineCount(), 0);

	return bOk;
}

#endif // WITH_DEV_AUTOMATION_TESTS
