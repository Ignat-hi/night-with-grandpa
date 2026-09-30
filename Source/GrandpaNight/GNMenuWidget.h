// Night with Grandpa - the menu's visual tree, built in C++.
//
// WHY THIS FILE IS C++ AND NOT A WIDGET BLUEPRINT
// ================================================
// The project has ZERO WidgetBlueprint assets, and that single fact blocks four
// outcomes at once: #5 (main menu + pause + settings), #2 and #3 (the settings
// screen is where RT / DLSS / Reflex are user-selectable) and #8 (the HDR nits
// calibration screen is presented by the same seam). So the menu is the highest
// leverage missing asset class in the project, not a cosmetic gap.
//
// The obvious route is "author a WBP", and this project cannot: the MCP bridge
// authors assets and properties but has no way to build a Blueprint graph, and
// UMG's real content IS a graph plus a tree. A WBP whose widget graph cannot be
// written is a WBP that shows nothing.
//
// The route that works is already PROVEN in this project and is one class away:
// UGNSubtitleWidget (GNSubtitleWidget.cpp:42) builds its own WidgetTree in C++
// with WidgetTree->ConstructWidget, and subtitles demonstrably render from it.
// This file follows that pattern exactly, including its two documented traps:
//
//  1. Build in Initialize(), NEVER in NativeConstruct(). RebuildWidget reads
//     WidgetTree->RootWidget to build the Slate widget, and it only calls
//     Initialize() first when !bInitialized - so a tree added in NativeConstruct
//     arrives too late and the widget falls back to an empty SSpacer
//     (GNSubtitleWidget.cpp:30-40).
//  2. Be idempotent and deferential: if a root already exists (a future WBP
//     child) or our bindings are already in place, do nothing rather than
//     clobbering it. Then a WBP can still parent this class and win.
//
// WHY THERE IS NO COPY IN GNMenuSystem
// ==================================
// FGNSettingsRow::Label and FGNScalarSetting::Label are documented as ALWAYS
// EMPTY, on purpose: "Every player-facing string in this project belongs to the
// UI lane (UI_SPEC.md 2), so this C++ layer supplies the value and the widget
// supplies the sentence" (GNMenuSystem.h:249-252). So the labels here are
// presentation and belong in this file.
//
// They are NOT hand-typed. Every one is read from the UMETA(DisplayName) of the
// enum it renders - EGNMenuAction::AbandonNight already says "Abandon Night",
// EGNSettingKind::AntiAliasing already says "Anti-Aliasing / Upscaling". The
// previous lane authored that copy; retyping it would create a second source to
// drift, and a screen that says "Frame Generation" where the data layer says
// "DLSS Frame Generation" is exactly the kind of small lie that is hard to see.
//
// WHY THE ROW IS ITS OWN CLASS
// ============================
// UButton::OnClicked is a DYNAMIC multicast with no parameters, so a
// data-driven list cannot bind one handler to N buttons and know which fired.
// The three ways out are N near-identical UFUNCTIONs, a lookup keyed on
// something the delegate does not carry, or one row CLASS instantiated N times
// where each instance reads its own fields. The third is what shipping UMG
// lists actually do, it needs exactly one handler, and it is the only option
// that stays correct when the model grows a row - which it will, because
// GetDiscreteSettingRows() and GetScalarSettingRows() are the model's own
// reading order, not a hardcoded list.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"

// NOT a forward declaration. This header stores EGNSettingKind, EGNScalarKind and
// EGNSettingBlocker BY VALUE and takes a const FGNSettingsRow&, and it exposes
// label functions keyed on all three. A forward declaration compiles for a
// pointer and fails for everything else, which is how the first build of this
// file died with 54 errors that all pointed at these four names.
// GNMenuSystem.h is in this same module, so this is not a layering violation.
#include "GNMenuSystem.h"
#include "GNMenuButtonAnim.h"
#include "GNMenuWidget.generated.h"

class UButton;
class UTextBlock;
class UVerticalBox;
class UBorder;
class UHorizontalBox;
class UOverlay;
class USizeBox;
class UScrollBox;
class UGNMenuRowWidget;

/** Which menu screen a page is showing. Mirrors UGNMenuSystem::EGNMenuScreen
 *  but is a distinct type on purpose: the row needs to know how to interpret
 *  itself without holding a subsystem pointer, and the widget must be able to
 *  render a page for a subsystem it does not own. */
UENUM(BlueprintType)
enum class EGNMenuPage : uint8
{
	MainMenu	UMETA(DisplayName = "Main Menu"),
	PauseMenu	UMETA(DisplayName = "Pause Menu"),
	Settings	UMETA(DisplayName = "Settings")
};

/**
 * One row of a menu page.
 *
 * Three shapes share the class because they differ only in what they draw and
 * what their click means, and three classes would differ only in that too:
 *   Action   - a label, a click that dispatches an EGNMenuAction.
 *   Discrete - a label, a value, a click that advances one EGNSettingKind.
 *   Scalar   - a label, a value with its range, a click that nudges a
 *              EGNScalarKind by one step.
 */
UCLASS(BlueprintType)
class GRANDPANIGHT_API UGNMenuRowWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UGNMenuRowWidget(const FObjectInitializer& ObjectInitializer);

	/** Binds this instance to one row of the model, and - CRITICALLY - makes the
	 *  tree match the page it has just been given.
	 *
	 *  Order matters and is NOT the caller's problem. UUserWidget::CreateInstance
	 *  calls Initialize() inside CreateWidget (UserWidget.cpp:2816), and
	 *  Initialize calls BuildTree, so in game the tree is BUILT before Configure
	 *  is ever reached - with the row's default page. The value column only
	 *  exists on a settings row and that gate is read at build time, so a tree
	 *  born under the wrong shape has to be torn down and rebuilt, not
	 *  re-flagged. See the body for the whole argument.
	 *
	 *  @param bInIsScalarRow  Whether this row's value comes from
	 *      EGNScalarKind rather than EGNSettingKind. It has to be stated rather
	 *      than inferred: both kind enums have a member 0 that is a REAL setting
	 *      (DisplayMode and HDRPaperWhiteNits), so "which model owns this row" is
	 *      not answerable by looking at the kinds - and the previous version
	 *      inferred it, matched every scalar row against the discrete list, and
	 *      left all three HDR rows on the settings page displaying, labelling and
	 *      writing the DISPLAY MODE. */
	void Configure(EGNMenuPage InPage, EGNMenuAction InAction,
				   EGNSettingKind InSettingKind, EGNScalarKind InScalarKind,
				   bool bInIsScalarRow = false);

	/** Re-reads the value from the subsystem and redraws. Cheap enough to call
	 *  on every page build and on every apply. */
	void RefreshFromMenu();

	/** Falsifiable for tests: how many widgets this row actually built. 0 means
	 *  the row would render as an empty line, which is the failure this whole
	 *  file exists to make impossible.
	 *
	 *  Counts the WHOLE authored tree, not just the three that used to be here:
	 *  Button, Fields, AccentBox, Accent, HoverWash, Label and, on a setting row,
	 *  Value. A menu row is therefore 6 and a setting row is 7, and that
	 *  difference is the point of the count - it is the shape of the row, not a
	 *  proxy for it. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	int32 GetBuiltWidgetCount() const;

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	EGNMenuAction GetAction() const { return Action; }

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	EGNSettingKind GetSettingKind() const { return SettingKind; }

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	bool IsRowEnabled() const;

	/** Ensures this row's tree exists and returns whether it does.
	 *
	 *  Public, and NOT a wrapper for Initialize(): UUserWidget::Initialize is
	 *  protected and the owning widget needs the same self-heal its rows get.
	 *  BuildTree is idempotent, so calling this after CreateWidget - which has
	 *  already called Initialize - costs nothing. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	bool EnsureTree();

	/** Where this row sits in its page, as a 0..1 offset into the idle shimmer
	 *  cycle. The menu owns it because the menu is what knows the order; without
	 *  it every row breathes in lockstep and the screen reads as a screensaver
	 *  instead of as a menu. */
	void SetAnimPhase(float InPhase) { Anim.Phase = InPhase; }

	/** The colours this row is painting right now. Read-only, and public because
	 *  it is the only way to check the styling without a GPU - see
	 *  NightWithGrandpa.Menu.Widget.RowAppearanceFollowsItsState. */
	FGNMenuButtonAnim::FAppearance GetAppearance() const
	{
		return GNMenuButtonAnim::Evaluate(Palette, Anim);
	}

	const FGNMenuButtonAnim& GetAnimState() const { return Anim; }

	const FGNMenuButtonPalette& GetPalette() const { return Palette; }

	/** Drives the hover/press/focus inputs directly. The delegates below are what
	 *  call this in game; a render test has no world and therefore no
	 *  SObjectWidget tick, so it has to say what state to be in. */
	void SetVisualInput(bool bHover, bool bPress, bool bFocus, bool bEnabled);

	/** Advances the curve by an exact amount and repaints. Same code path the
	 *  per-frame tick uses; exposed so a render test can reach a settled
	 *  mid-hover frame deterministically instead of photographing frame one. */
	void AdvanceAppearance(float Seconds, int32 Steps = 8);

#if WITH_DEV_AUTOMATION_TESTS
	/** Invokes the click handler exactly the way UButton::OnClicked does.
	 *
	 *  HandleClicked is protected for a real reason - it is not API - but the
	 *  soft-lock it caused is a DISPATCH defect, and the only way to pin a
	 *  dispatch is to make the dispatch. This is guarded by
	 *  WITH_DEV_AUTOMATION_TESTS so a Shipping build never sees the symbol, and
	 *  it is one forwarding function rather than a friend declaration, so a
	 *  renamed handler breaks this line instead of silently un-testing the
	 *  defect. See the reasoning in Tests/GNTestAccessors.h. */
	void HandleClickedForAutomation() { HandleClicked(); }
#endif

protected:
	virtual bool Initialize() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	/** The single click handler. Reads its OWN fields, which is the whole point
	 *  of one row class: no handler has to know which row it is. */
	UFUNCTION()
	void HandleClicked();

	/** UButton::OnHovered / OnUnhovered / OnPressed / OnReleased. They are
	 *  DYNAMIC delegates, so AddDynamic reaches them; OnReceivedFocus and
	 *  OnLostFocus are FSimpleDelegate and are NOT, which is why focus is polled
	 *  in NativeTick via UWidget::HasAnyUserFocus instead of bound. */
	UFUNCTION()
	void HandleHovered();
	UFUNCTION()
	void HandleUnhovered();
	UFUNCTION()
	void HandlePressed();
	UFUNCTION()
	void HandleReleased();

private:
	void BuildTree();
	void ApplyState();
	/** Writes Anim onto the brushes and the two labels. Separated from
	 *  ApplyState so that a row which is never ticked still shows its RESTING
	 *  appearance correctly - which is the only state a single-frame render can
	 *  photograph, and the state a player sees most. */
	void ApplyAppearance();
	/** The row's left-hand text, including the refusal sentence when the model
	 *  says this row cannot be used. */
	FText LabelTextForRow() const;

	/** True when this row draws a value column: a setting row on the settings
	 *  page. An ACTION row on the settings page - which is the Back row, and the
	 *  only way out of the screen - must NOT, because a value printed beside the
	 *  word Back is a claim about a setting the row does not have. */
	bool RowWantsValueColumn() const;

	/** The menu subsystem, or null when there is no game instance (which is a
	 *  real case in a commandlet and in the tests, not an error). */
	UGNMenuSystem* ResolveMenu() const;

	UPROPERTY(Transient) TObjectPtr<UButton> Button;
	/** Everything inside the button: the hover wash, the accent column, the label
	 *  and - on a setting row - the value. */
	UPROPERTY(Transient) TObjectPtr<UOverlay> Fields;
	/** The 3px column the accent bar lives in. */
	UPROPERTY(Transient) TObjectPtr<USizeBox> AccentBox;
	/** The accent bar itself, and the one thing on screen that animates while
	 *  the player is not touching anything. */
	UPROPERTY(Transient) TObjectPtr<UBorder> Accent;
	/** The hover wash, behind the text, inside the fields. */
	UPROPERTY(Transient) TObjectPtr<UBorder> HoverWash;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> LabelText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ValueText;


	EGNMenuPage Page = EGNMenuPage::MainMenu;
	EGNMenuAction Action = EGNMenuAction::None;
	EGNSettingKind SettingKind = EGNSettingKind::DisplayMode;
	EGNScalarKind ScalarKind = EGNScalarKind::HDRPaperWhiteNits;

	bool bTreeBuilt = false;
	bool bRowSelectable = true;
	/** Which model this row's value comes from. Stated by Configure, never
	 *  inferred - see its parameter list. */
	bool bIsScalarRow = false;
	EGNSettingBlocker Blocker = EGNSettingBlocker::Available;

	FGNMenuButtonPalette Palette;
	FGNMenuButtonAnim Anim;
};

/**
 * The menu screen. Builds one page at a time from UGNMenuSystem's own reading
 * order; holds no setting value and writes no console variable, because
 * UGNMenuSystem and UGNGameUserSettings already own that (GNMenuSystem.h:11-17).
 */
UCLASS(BlueprintType)
class GRANDPANIGHT_API UGNMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UGNMenuWidget(const FObjectInitializer& ObjectInitializer);

	/** Switches page and rebuilds. Safe to call every time the menu opens: the
	 *  tree is torn down and rebuilt from the model, so a row added to
	 *  UGNMenuSystem appears here with no change to this file. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void ShowPage(EGNMenuPage InPage);

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	EGNMenuPage GetPage() const { return Page; }

	/** The rows currently on screen, in order.
	 *
	 *  Returns TArray<TObjectPtr<...>>& and NOT const TArray<UGNMenuRowWidget*>&,
	 *  which looks equivalent and is not: TArray has a converting constructor
	 *  from an array of a different element type, so the pointer version
	 *  SILENTLY COPIES into a temporary and then binds a const reference to it.
	 *  The caller gets a dangling reference and reads freed memory, which in
	 *  practice reads as a row count that is occasionally one too small.
	 *
	 *  NOT a UFUNCTION, and that is a UHT rule rather than a style choice:
	 *  "UFunctions cannot take a TObjectPtr as a function parameter or return
	 *  value" (UnrealHeaderTool, reported at GNMenuWidget.h on 2026-09-29). So
	 *  this is C++ only, which is all it was ever for - the tests and the widget
	 *  itself. ShowPage, GetPage and GetBuiltWidgetCount remain BlueprintCallable
	 *  because those are the API a Blueprint would actually use. */
	const TArray<TObjectPtr<UGNMenuRowWidget>>& GetRows() const { return Rows; }

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	int32 GetBuiltWidgetCount() const;

	/** Ensures the widget tree exists and returns whether it does. See
	 *  UGNMenuRowWidget::EnsureTree for why this is public and not Initialize. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	bool EnsureTree();

	/** The colours the page's own furniture is painted in, so a test can read
	 *  the title's contrast without a GPU. Same reasoning as
	 *  UGNMenuRowWidget::GetPalette. */
	const FGNMenuButtonPalette& GetPalette() const { return Palette; }

	/** The colour actually on the backdrop right now. */
	FLinearColor GetBackdropColor() const { return BackdropColor; }

protected:
	virtual bool Initialize() override;

private:
	void BuildTree();
	void RebuildRows();
	/** One row, constructed the way this environment allows. See the body for
	 *  why CreateWidget alone is not enough outside a running game. */
	UGNMenuRowWidget* MakeRow();
	UGNMenuRowWidget* AddRow(EGNMenuAction Action);
	UGNMenuRowWidget* AddDiscreteRow(EGNSettingKind Kind);
	UGNMenuRowWidget* AddScalarRow(EGNScalarKind Kind);
	UGNMenuSystem* ResolveMenu() const;

	/** The rows live in here, and the reason they live in here rather than straight
	 *  in the column is the measured 720px overflow documented in the .cpp: the Back
	 *  row was below the fold, which is the soft-lock by another route. */
	UPROPERTY(Transient) TObjectPtr<UScrollBox> PageScroller;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> PageBox;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
	/** The 1px accent rule under the title. The cheapest possible thing that
	 *  turns a list of buttons into a screen: a title with a baseline under it
	 *  reads as composed, and the same list without one reads as a debug panel. */
	UPROPERTY(Transient) TObjectPtr<UBorder> TitleRule;
	UPROPERTY(Transient) TArray<TObjectPtr<UGNMenuRowWidget>> Rows;

	EGNMenuPage Page = EGNMenuPage::MainMenu;
	bool bTreeBuilt = false;

	FGNMenuButtonPalette Palette;
	/** UNCHANGED from the measured-correct value of 2026-09-30
	 *  (0.02, 0.02, 0.03) at alpha 0.88, which sampled as #686872 and matched
	 *  the code exactly. Everything in this file that needed changing was the
	 *  BUTTON, and the one thing that was already right was left alone. */
	FLinearColor BackdropColor = FLinearColor(0.02f, 0.02f, 0.03f, 0.88f);
};

/** Page titles, read from EGNMenuPage's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForPage(EGNMenuPage Page);
/** Action row labels, read from EGNMenuAction's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForAction(EGNMenuAction Action);
/** Discrete row labels, read from EGNSettingKind's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForSetting(EGNSettingKind Kind);
/** Scalar row labels, read from EGNScalarKind's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForScalar(EGNScalarKind Kind);
/** The refusal sentence, read from EGNSettingBlocker's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForBlocker(EGNSettingBlocker Blocker);

/**
 * The value a discrete row shows.
 *
 * Four of UGNMenuSystem's discrete rows are NOT enums - Resolution is a packed
 * FIntPoint, ResolutionScale and FrameRateLimit are numbers, and the rest are
 * booleans (GNMenuSystem.h:256-260 says so explicitly). So this renders an
 * option by its own enum's DisplayName where one exists, and otherwise by a
 * truthful number rather than by a made-up name. The one thing it never does is
 * show a value for a row whose stored value is not one of its options: the model
 * returns SelectedIndex == INDEX_NONE for that real case and the honest answer
 * is to say so.
 */
GRANDPANIGHT_API FText GNMenuTextForOption(const FGNSettingsRow& Row, int32 OptionIndex);
