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
#include "GNMenuWidget.generated.h"

class UButton;
class UTextBlock;
class UVerticalBox;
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

	/** Binds this instance to one row of the model. MUST be called before
	 *  BuildTree(), because the shape of the row decides which widgets exist. */
	void Configure(EGNMenuPage InPage, EGNMenuAction InAction,
				   EGNSettingKind InSettingKind, EGNScalarKind InScalarKind);

	/** Re-reads the value from the subsystem and redraws. Cheap enough to call
	 *  on every page build and on every apply. */
	void RefreshFromMenu();

	/** Falsifiable for tests: how many widgets this row actually built. 0 means
	 *  the row would render as an empty line, which is the failure this whole
	 *  file exists to make impossible. */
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

protected:
	virtual bool Initialize() override;

	/** The single click handler. Reads its OWN fields, which is the whole point
	 *  of one row class: no handler has to know which row it is. */
	UFUNCTION()
	void HandleClicked();

private:
	void BuildTree();
	void ApplyState();
	/** The row's left-hand text, including the refusal sentence when the model
	 *  says this row cannot be used. */
	FText LabelTextForRow() const;

	/** The menu subsystem, or null when there is no game instance (which is a
	 *  real case in a commandlet and in the tests, not an error). */
	UGNMenuSystem* ResolveMenu() const;

	UPROPERTY(Transient) TObjectPtr<UButton> Button;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> LabelText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ValueText;

	EGNMenuPage Page = EGNMenuPage::MainMenu;
	EGNMenuAction Action = EGNMenuAction::None;
	EGNSettingKind SettingKind = EGNSettingKind::DisplayMode;
	EGNScalarKind ScalarKind = EGNScalarKind::HDRPaperWhiteNits;

	bool bTreeBuilt = false;
	bool bRowSelectable = true;
	EGNSettingBlocker Blocker = EGNSettingBlocker::Available;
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

	UPROPERTY(Transient) TObjectPtr<UVerticalBox> PageBox;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
	UPROPERTY(Transient) TArray<TObjectPtr<UGNMenuRowWidget>> Rows;

	EGNMenuPage Page = EGNMenuPage::MainMenu;
	bool bTreeBuilt = false;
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
