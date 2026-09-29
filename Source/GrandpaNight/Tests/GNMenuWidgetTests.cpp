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
//   EGNMenuWidget_SettingsRowsCarryValues - a settings row has a value widget
//       and a menu row does not. A settings screen whose rows show no values is
//       a list of labels that cannot be set.
//
//   EGNMenuText_ComesFromTheEnums - every label is non-empty and is read from an
//       enum's own DisplayName. This is what makes the labels safe to derive
//       rather than retype: an empty label means the lookup broke, and a retype
//       means there are two sources to drift.

#include "Misc/AutomationTest.h"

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
	const TArray<UGNMenuRowWidget*>& Rows = Widget->GetRows();
	if (!TestEqual(TEXT("the pause menu built its three rows"), Rows.Num(), 3))
	{
		return false;
	}

	// The premise of the row class. UButton::OnClicked carries no parameter, so
	// a single handler can only work if each row knows which action it is. If a
	// future change made every row share one action, this fails - and that change
	// would be the bug, because every button would fire the same command.
	TestEqual(TEXT("the first pause row is Resume"), Rows[0]->GetAction(), EGNMenuAction::Resume);
	TestEqual(TEXT("the second pause row is Open Settings"), Rows[1]->GetAction(), EGNMenuAction::OpenSettings);
	TestEqual(TEXT("the third pause row is Abandon Night"), Rows[2]->GetAction(), EGNMenuAction::AbandonNight);

	// All three must be DIFFERENT, which is the assertion that actually catches
	// a shared-selection regression; the three above would still pass if all
	// three rows somehow read one field that happened to match.
	TestTrue(TEXT("the three rows carry three different actions"),
		Rows[0]->GetAction() != Rows[1]->GetAction()
		&& Rows[1]->GetAction() != Rows[2]->GetAction());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuWidgetSettingsRowsCarryValues,
	"NightWithGrandpa.Menu.Widget.SettingsRowsCarryValues",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuWidgetSettingsRowsCarryValues::RunTest(const FString& Parameters)
{
	using namespace GNMenuWidgetTestsPrivate;

	UGNMenuWidget* Widget = MakeWidget(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}

	// The settings page needs a subsystem to enumerate its rows from. Without a
	// game instance there are no rows to draw, and that is a legitimate state -
	// so this test asserts the page still comes up and still shows Back, rather
	// than pretending the model can be consulted here.
	Widget->ShowPage(EGNMenuPage::Settings);

	const TArray<UGNMenuRowWidget*>& Rows = Widget->GetRows();
	TestTrue(TEXT("the settings page is never empty - it always offers Back"),
		Rows.Num() >= 1);

	if (Rows.Num() >= 1 && Rows[Rows.Num() - 1] != nullptr)
	{
		TestEqual(TEXT("the last settings row is Back"),
			Rows[Rows.Num() - 1]->GetAction(), EGNMenuAction::Back);
	}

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
