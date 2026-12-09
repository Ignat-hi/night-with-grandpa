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
	Settings	UMETA(DisplayName = "Settings"),
	/** APPENDED, ordinal 3. The end-of-night screen: the outcome in words, and
	 *  the two things left to do with it (return to the front end, or quit).
	 *
	 *  ⛔ IT IS A PAGE AND NOT A NEW WIDGET CLASS, because the page already
	 *  carries everything this screen needs - an eyebrow, a title, a subtitle,
	 *  a rule and a row list - and a second widget class would be a second
	 *  copy of the type scale, the band policy and the entrance animation.
	 *  The copy is the only thing that differs, and GNMenuTextForPage is where
	 *  copy already lives. */
	NightResult	UMETA(DisplayName = "Night Result"),
	/** APPENDED, ordinal 4. The rebind screen: one row per bound verb, then
	 *  Reset and Back.
	 *
	 *  It is a page rather than a dialog for the same reason the calibration
	 *  screen is reached from Settings and not from the front end: rebinding is
	 *  a configuration act, and it lives one step under the page that says what
	 *  the keys are. The rows are built from UGNMenuSystem::GetVerbBindings(),
	 *  which reads AGNCharacter::ControlLegend() - the table the pawn's own
	 *  MapKey calls are written beside - so this screen cannot print a key the
	 *  pawn does not listen for. */
	Controls	UMETA(DisplayName = "Controls"),
	/** APPENDED, ordinal 5. The credits page: one text block from
	 *  GNMenuCreditLines() and a Back row.
	 *
	 *  It is a page and not a section of the settings page for the same reason
	 *  the objective and the legend ARE sections there: those sit under the page
	 *  that owns the question they answer, and nobody opens Settings to find out
	 *  who made the game. It is also not the main menu's section because the
	 *  front page is three verbs and the title lockup, and a nine-line block
	 *  under QUIT is read by every player who never asked for it. */
	Credits		UMETA(DisplayName = "Credits")
};

/**
 * Which language the menu's PLAYER-FACING COPY is in.
 *
 * A separate type from EGNAudioLanguage on purpose, and the reason is the same
 * one that produced EGNMenuPage next to EGNMenuScreen: the row must be able to
 * name its own language without holding a subsystem pointer, and the widget must
 * be able to render a menu in a language it does not own. GNMenuWidget.cpp maps
 * one onto the other and includes GNVoiceSubsystem.h for exactly that - so this
 * header, which is included by everything, does not drag the voice subsystem in.
 *
 * The DEFAULT is Russian and that is a measured fact, not a preference:
 * GNVoiceSubsystem.h:223 initialises `Language = EGNAudioLanguage::Russian` and
 * GNVoiceSubsystem.cpp:251-253 loads the same "ru" out of GNVoice.ini. The
 * subtitle widget already answers in Russian by default (GNSubtitleWidget.cpp
 * reads the subsystem), so a main menu that renders English is the anomaly, not
 * the rule. Every no-world context - the tests, a commandlet - falls back to
 * English, because there the language is genuinely unknown and inventing a
 * preference is worse than admitting there isn't one.
 */
UENUM(BlueprintType)
enum class EGNMenuLanguage : uint8
{
	English		UMETA(DisplayName = "English"),
	Russian		UMETA(DisplayName = "Русский")
};

/**
 * Which band of the page a row sits in.
 *
 * This exists for ONE reason and it is a safety reason. "Quit" and "Abandon
 * Night" are the two rows on this project's two pages that end the player's
 * session, and they are currently rendered identically to "Play" and "Resume" -
 * a flat stack of identical slabs, so the row that ends everything is exactly as
 * easy to hit as the row that starts everything. The band is read by exactly one
 * thing, GNMenuLayout::SlotTopPaddingFor, and the effect is a larger gap ABOVE
 * the destructive row. It adds no widget, so a row's widget count is unchanged
 * at 6 (or 7 with a value) and no existing assertion moves.
 *
 * A UENUM, and that is not decoration: the automation framework formats a failed
 * TestEqual through an enum's reflection, and a plain enum class has none - so a
 * plain one would turn a FAILING band assertion into a compile error, which is
 * the worst possible moment to find out. */
UENUM(BlueprintType)
enum class EGNMenuRowBand : uint8
{
	/** The row the page exists for. Play, Resume. */
	Primary,
	/** Everything else: settings, calibration. */
	Secondary,
	/** Ends the session. Quit, Abandon Night. */
	Destructive
};

/**
 * The page's typographic scale, in one struct so the RATIOS are assertable.
 *
 * Before this existed the page had two sizes: title 38, rows 20, value 20
 * (GNMenuWidget.cpp:1056 and :550/:575 as they stood). A 1.9:1 title-to-row
 * ratio and a value column the same size as the label it sits opposite is a
 * screen with no hierarchy at all - and hierarchy is the single cheapest thing
 * that separates a title screen from a debug panel, so it is worth a struct and
 * a test rather than four literals scattered through BuildTree.
 *
 * ⛔ FONT SIZE IS NOT THE STYLING LANE'S TO SET, AND THIS IS THE REASON.
 * The old FGNMenuStyle::FontSize returned 34/18/18/14 for the same four roles -
 * a SECOND type scale, with zero production call sites, now deleted
 * (GNMenuStyle.h). Two type scales on one screen is the same "second source to
 * drift" the enum DisplayNames exist to avoid, and the tie is broken this way:
 * FGNMenuStyle's colours are derived from FGNMenuButtonPalette now, and a title
 * set in a stale copy's colour at GNMenuLayout's size would be a third
 * combination nobody chose. The rows on this screen are painted entirely from
 * FGNMenuButtonPalette (GNMenuButtonAnim.h:286-353), so the type scale that
 * goes with them lives here. REPORTED AS A DEPENDENCY, not resolved
 * unilaterally.
 */
struct FGNMenuTypeScale
{
	/** The date, above the title. The place, stated as a fact rather than
	 *  described. 13px: it must be readable and it must not compete. */
	int32 Eyebrow = 13;
	/** The game's name. 46px against a 21px row is 2.19:1 - the number is
	 *  asserted in NightWithGrandpa.Menu.Widget.TypeScaleHasHierarchy, and the
	 *  floor there is 2.0 because below that the title reads as a heading rather
	 *  than as a name. */
	int32 Title = 46;
	/** The title in the OTHER language. 19px, tighter than the title and looser
	 *  than nothing: a second line of type under a display line has to be
	 *  visibly subordinate or the two compete. */
	int32 Subtitle = 19;
	/** A row's label. 21, not the 20 it was: odd, so it never sits on the same
	 *  pixel row as the 18px value column and the two read as different
	 *  elements even where they are vertically centred together. */
	int32 Row = 21;
	/** A row's value. Smaller and cooler than the label, because it is DATA
	 *  beside a NAME and the size difference is what says so before the colour
	 *  does. */
	int32 Value = 18;
};

/**
 * The page's spacing, on a 4px module.
 *
 * The paddings this replaces were 56/40 on the backdrop, 8 under the title, 20
 * under the rule, 2 above and below every row, 11 inside every row. Six numbers,
 * four different units, no common divisor - which is what a screen that reads as
 * "assembled rather than composed" looks like from the inside.
 *
 * ? EIGHT OF THE TWELVE ARE MULTIPLES OF 4. THE OTHER FOUR ARE NOT, AND THAT IS
 * THE DECISION - it is not an oversight left over from the paddings above, and
 * the sentence this paragraph used to carry ("Every value here is a multiple of
 * 4") was measurably false and is retracted.
 *
 * NightWithGrandpa.Menu.Widget.SpacingIsOnAFourPixelModule names all four by
 * name and asserts that the off-module set is EXACTLY those four, so a fifth
 * off-module value cannot arrive unnoticed and a fourth cannot be quietly pulled
 * onto the module. Two rules were in tension and the resolution is that a
 * deliberate exception has to be spelled out with its arithmetic:
 *
 *   RowGap = 2          a BETWEEN-element gap, kept at 2 on purpose: at 21px of
 *                       type, 4px reads as two lists rather than one.
 *   RowInsetY = 11      a row's own vertical inset. A row is
 *                       TypeScale.Row + 2 * RowInsetY, and 21 + 22 = 43; the 55
 *                       measured on 2026-09-30 included the line box the font
 *                       actually produces, which is not a number a struct can
 *                       know. Sized for comfort, not for tidy arithmetic.
 *   RowLabelInsetX = 19 the accent bar's width (3) plus a 16px gutter. Derived,
 *                       and the derivation is asserted - see below.
 *   AccentWidth = 3     a WIDTH, not a spacing step at all. 4px of solid accent
 *                       on every hovered row is a different visual object from a
 *                       3px one, and this value is the accent bar's single fact
 *                       for the whole screen.
 */
struct FGNMenuSpacing
{
	/** The backdrop's inset. 72x48 on a 1280x720 frame leaves a 7% left margin,
	 *  which is where the title wants to sit; the old 56 was a 4.4% margin and
	 *  the composition read as centred-on-nothing. */
	float BackdropX = 72.0f;
	float BackdropY = 48.0f;

	/** Eyebrow to title. Tight: they are one lockup. */
	float EyebrowToTitle = 8.0f;
	/** Title to subtitle. Tighter still - both are the name, at two sizes. */
	float TitleToSubtitle = 4.0f;
	/** Subtitle to the rule. The break between "this is what the game is called"
	 *  and "this is what you can do". */
	float SubtitleToRule = 24.0f;
	/** Rule to the first row. The same interval, so the gap above and below the
	 *  hairline is symmetric and the rule reads as a division rather than as a
	 *  line that happened to be there. */
	float RuleToRows = 24.0f;

	/** Between two rows of the same band. OFF MODULE, deliberately: two pixels
	 *  was the old value and it is right, because at 21px of type a 4px gap
	 *  reads as two lists. */
	float RowGap = 2.0f;
	/** Between bands, and above a destructive row. Four RowGaps: enough that a
	 *  player's eye registers a seam before it registers a word. */
	float GroupGap = 8.0f;

	/** The rows' own vertical inset. RowHeight() is 21 + 2*11 = 43; the 55px
	 *  measured in the 2026-09-30 render was the FONT'S line box, not this
	 *  arithmetic, and the previous wording here ("together with the 21px label
	 *  is what makes a row 55px tall") claimed 21+22=55 when it is 43. The
	 *  measured 18x55 overflow is kept as history, not as this struct's sum.
	 *  OFF MODULE, deliberately: a comfort value, not a spacing step. */
	float RowInsetY = 11.0f;
	/** The accent bar's gutter to the label. OFF MODULE because it is DERIVED:
	 *  it is AccentWidth (3) plus a 16px gutter, and 19 is what that sums to.
	 *
	 *  ? AND IT IS READ BY THE LAYOUT, which is the point. It used not to be:
	 *  the row built its label padding as `AccentWidth + 16.0f` at
	 *  GNMenuWidget.cpp:1003 and this member sat here asserting a number nothing
	 *  consulted. They agree today, so the test was checking a dead constant
	 *  against itself - and the day AccentWidth moved, the label would have
	 *  shifted with it while this member and the test that reads it stayed put,
	 *  which is a green test over a stale number. The layout reads this field
	 *  now, and the derivation is asserted rather than commented. */
	float RowLabelInsetX = 19.0f;
	/** The value column's right inset. 20 was the old value. */
	float RowValueInsetX = 20.0f;
	/** The accent bar's own width - a WIDTH, not a spacing step. */
	float AccentWidth = 3.0f;
};

/**
 * The layout POLICY, as functions.
 *
 * Not a struct of numbers, because a struct would be a second copy: the widget
 * would set the padding from a member and the test would read the same member,
 * which asserts nothing except that both were compiled. As functions, the
 * production path provably calls what the test asserts on, and the test can
 * assert RELATIONSHIPS - "the destructive row gets at least four times the gap
 * of an ordinary row", "the pause page fits a 720p frame" - which is the claim
 * worth pinning and is not a taste anyone can re-litigate.
 */
namespace GNMenuLayout
{
	/** The type scale. A function so there is exactly one instance. */
	GRANDPANIGHT_API const FGNMenuTypeScale& TypeScale();
	GRANDPANIGHT_API const FGNMenuSpacing& Spacing();

	/** Vertical space above a row, in pixels. This is what the destructive-row
	 *  quarantine actually IS - there is no widget and no colour involved. */
	GRANDPANIGHT_API float SlotTopPaddingFor(EGNMenuRowBand Band);

	/** How tall one row is, derived rather than guessed: Row + 2 * RowInsetY =
	 *  43. The 55px measured in the 2026-09-30 render was the font's LINE BOX,
	 *  which is taller than its point size and is not a number this module can
	 *  compute; 43 is the floor the arithmetic can defend. */
	GRANDPANIGHT_API float RowHeight();

	/** How tall a whole page is, for a given number of rows and bands.
	 *  720 and 1080 are the two heights that have to work. */
	GRANDPANIGHT_API float PageContentHeight(int32 RowCount, const EGNMenuRowBand* Bands,
		int32 BandCount, bool bHasEyebrow, bool bHasSubtitle);

	/** One line of the controls legend, in pixels: 24 = the 18px value face plus
	 *  6px of leading, on the 4px module.
	 *
	 *  The legend is a BLOCK of text rather than nine rows - it has no action, no
	 *  value column and no slot padding - so Rows.Num() cannot see it and
	 *  PageContentHeight cannot count it. GetContentHeight adds this per line, or
	 *  the settings page's height would under-report by the whole block, and this
	 *  arithmetic exists to be the honest one. */
	GRANDPANIGHT_API float LegendLineHeight();

	/** The section break above the legend heading: four GroupGaps. The widget's
	 *  heading slot and GetContentHeight both read it, so a restyled section
	 *  moves the painted page and the arithmetic together. */
	GRANDPANIGHT_API float LegendSectionGap();

	/** The padding under the heading and under the block - the same 8 px twice,
	 *  named once, for the same reason. */
	GRANDPANIGHT_API float LegendBlockPad();

	/** ONE section's whole contribution to the page height: the section gap, its
	 *  lines, and the padding above and below. ONE owner, because this was first
	 *  written three times (the widget, GetContentHeight and a test copy), and
	 *  changing the heading's padding then moved the painted page while every
	 *  assertion stayed green. Named TextSection rather than Legend because the
	 *  Pause page's objective is a section of the same shape. */
	GRANDPANIGHT_API float TextSectionHeight(int32 LineCount);

	/** The bands the two pages are laid out in, in reading order. Public so a
	 *  test can ask the page's own policy what its grouping is, instead of
	 *  hardcoding a list that would drift from RebuildRows. */
	GRANDPANIGHT_API int32 BandsForPage(EGNMenuPage Page, EGNMenuRowBand* Out, int32 MaxCount);
}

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
				   bool bInIsScalarRow = false,
				   FName InRebindActionName = NAME_None);

	/** Binds this row to ONE rebindable verb on the controls page. A thin wrapper
	 *  over Configure, and it exists so the six-way call above is not spelled out
	 *  at the page site: a rebind row is an Action==None row whose value column
	 *  comes from the verb table rather than from a setting, and the only way to
	 *  state that without a second configuration path is the rebind name.
	 *
	 *  The value column is decided by RowWantsValueColumn(), which now has a
	 *  Controls arm - so the shape decision still has ONE owner and this wrapper
	 *  cannot drift from it. */
	void ConfigureRebindRow(EGNMenuPage InPage, FName InActionName);

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	bool IsRebindRow() const { return bIsRebindRow; }

	/** The verb this row edits, or None on every other kind of row. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	FName GetRebindActionName() const { return RebindActionName; }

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

	/** Which colour band this row paints in. Pushed by the page at attach time
	 *  from the same band that decides its spacing, so a row the page groups as
	 *  destructive also paints the destructive accent and wash — before this
	 *  existed, `Anim.Band` was written only by tests and by EvaluateSettled,
	 *  which has no production caller, so every shipped row painted Primary. */
	void SetBand(EGNMenuButtonBand InBand) { Anim.Band = InBand; }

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

	/** Fires this row exactly as a click does, for a caller that is not a
	 *  pointer. This is the keyboard/gamepad path and it is a real API, not a
	 *  test hook: before it existed the only way to press a menu row was a
	 *  mouse, because UButton::OnClicked is driven by Slate and the menu's own
	 *  selection had no way to reach the handler it dispatches. HandleClicked is
	 *  protected for a defensible reason - it is not API - and a keyboard-driven
	 *  menu is precisely the caller that has a legitimate claim on it.
	 *
	 *  The one forwarding function rather than a friend declaration, for the
	 *  same reason as HandleClickedForAutomation: a renamed handler breaks THIS
	 *  line at compile time instead of silently un-firing every keypress. */
	void Activate();

	/** The button, for a caller that must hand Slate a real focus target. Null
	 *  before the tree is built, which is a legitimate state and not an error. */
	UButton* GetButton() const { return Button; }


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

	/** THE CAPTURE, and the reason it lives on the ROW rather than on the page.
	 *
	 *  UUserWidget::NativeOnKeyDown is reached from SObjectWidget::OnKeyDown
	 *  (SObjectWidget.cpp:231-238), i.e. only for the widget that OWNS Slate
	 *  focus. A rebind row is the focus target while it is capturing - see
	 *  HandleClicked's SetUserFocus call - so the row is the one object that can
	 *  see the key the player pressed. Routing it up to the page would need the
	 *  page to know which row was armed, which is the binding UGNMenuSystem
	 *  already holds (GetRebindCaptureAction), and reading it there would work -
	 *  but the event itself arrives HERE, and handing it upward would be a
	 *  forwarder whose only job is to undo the focus decision.
	 *
	 *  While this row is the armed one, EVERY key is consumed: Escape cancels,
	 *  anything else is offered to UGNMenuSystem::CaptureRebindKey, which owns
	 *  the conflict rule. Unhandled would let Space activate the row's button
	 *  and re-arm capture instead of binding Space. */
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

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

	/** Which language this row draws itself in. Same three-step rule as
	 *  UGNMenuWidget::ResolveLanguage and for the same reason: the row and the
	 *  page must never disagree about what language the screen is in, and there
	 *  is exactly one place each of them asks. Both read the same override and
	 *  the same subsystem, so a test that sets the override moves both. */
	EGNMenuLanguage ResolveLanguage() const;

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
	/** True only on the controls page's verb rows. Stated by Configure from the
	 *  rebind name it is given, and never inferred from the page: the Controls
	 *  page also carries Reset and Back, and a page-keyed test would make those
	 *  two claim a value column whose text they do not have. */
	bool bIsRebindRow = false;
	FName RebindActionName;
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

	/** Switches page and rebuilds the ROWS from the model. Safe to call every
	 *  time the menu opens: a row added to UGNMenuSystem appears here with no
	 *  change to this file.
	 *
	 *  ⛔ "REBUILDS" DOES NOT MEAN THE WHOLE TREE. BuildTree runs once - from
	 *  UUserWidget::Initialize, while Page is still its default MainMenu - and
	 *  every later call returns on bTreeBuilt. So on the shipped route the page
	 *  furniture (title, eyebrow, subtitle, rule) is built once with the DEFAULT
	 *  page, and ShowPage only rebuilds the rows and collapses or shows the
	 *  furniture it finds. A widget constructed with NewObject and then shown
	 *  without CreateWidget takes the other route: its first BuildTree runs with
	 *  the requested page already assigned, so the furniture is page-aware. The
	 *  two trees are structurally different - the Settings eyebrow and subtitle
	 *  are never added to the column on that route, and are collapsed column
	 *  children on the shipped one - and that divergence is reported rather than
	 *  concealed. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void ShowPage(EGNMenuPage InPage);

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	EGNMenuPage GetPage() const { return Page; }

	/** Which way the night ended, for the result page's copy.
	 *
	 *  The widget OWNS this copy rather than reading it from the subsystem at
	 *  draw time, because the render tests build a widget with no GameInstance
	 *  at all - and a screen whose title depends on a subsystem that is not
	 *  there would render "None" and still pass every count assertion. The
	 *  subsystem's OpenNightResult is what sets it in game; this setter is how a
	 *  test (or a Blueprint preview) states the same fact without one. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void SetNightResult(EGNMenuResult InResult) { NightResult = InResult; }

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	EGNMenuResult GetNightResult() const { return NightResult; }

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

	/** The settings page's scroll box, for the numeric scroll proof.
	 *
	 *  PageScroller is UPROPERTY(Transient) on this class's private state, and
	 *  UE 5.9 Python REFUSES to read such a property -- "is protected and cannot
	 *  be read" -- because PropertyAccessUtil::CanGetPropertyValue requires
	 *  CPF_Edit | CPF_BlueprintVisible | CPF_BlueprintAssignable
	 *  (PropertyAccessUtil.cpp:425-433, measured 2026-12-09 in the w18 E2 gate).
	 *  That refusal silently cost the settings-bottom scroll proof
	 *  (render_capture.py: get_scroll_offset vs get_scroll_offset_of_end is the
	 *  w73 evidence), so this accessor is the seam.  Null until BuildTree has
	 *  run. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	UScrollBox* GetPageScroller() const { return PageScroller; }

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

	/** The page's own furniture, so a test can ask what is on screen without a
	 *  GPU: the eyebrow, the title, the subtitle, the rule. Returns an EMPTY
	 *  string for a widget that is not there, because "the subtitle is blank" and
	 *  "there is no subtitle" are different outcomes and a test that cannot tell
	 *  them apart is a test that cannot catch a deleted widget. */
	FString GetRenderedText(const FName WidgetName) const;

	/** The page's entrance, 0..1. 0 is the first frame after ShowPage and 1 is
	 *  fully arrived. Falsifiable without a renderer, and deliberately so: the
	 *  entrance is the only thing in this file that can make a working menu
	 *  render as a blank panel, so it needs a test that can fail. */
	float GetReveal() const { return Reveal; }

	/** Advances the entrance by an exact amount and repaints the furniture. Same
	 *  reason and same shape as UGNMenuRowWidget::AdvanceAppearance: the reveal
	 *  is driven by an exponential kernel, which is only exact in the limit, and
	 *  a render test must be able to photograph a SETTLED frame rather than frame
	 *  one. Steps subdivides for exactly that reason. */
	void AdvanceReveal(float Seconds, int32 Steps = 8);

	/** The row the page's keyboard/gamepad selection is on, or INDEX_NONE.
	 *  Never a refused row: a selection that can land on a greyed row is a
	 *  selection that appears to accept input and does nothing. */
	int32 GetSelectedRowIndex() const { return SelectedRowIndex; }

	/** Moves the selection by Delta rows and wraps. Skips refused rows.
	 *
	 *  ⛔ NO PRODUCTION INPUT BINDS THIS, and the old text claiming "this is what
	 *  Up and Down do ... the whole of the menu's keyboard support" described a
	 *  wiring that does not exist. The keyboard and gamepad reach the menu
	 *  through Slate's own button focus; this API's product caller is ShowPage's
	 *  re-arm, plus tests and automation. It exists because the rows' own visuals
	 *  read the selection, and because a future explicit key binding should have
	 *  a correct function to call rather than a new one to invent. */
	void MoveSelection(int32 Delta);

	/** Fires the selected row through the same path a click does, and says
	 *  whether it fired. False when there is no selectable row, which is the
	 *  honest answer for an empty page rather than a silent no-op. */
	bool ActivateSelection();

#if WITH_DEV_AUTOMATION_TESTS
	/** The keyboard path's entry point for a test. Same shape as
	 *  UGNMenuRowWidget::HandleClickedForAutomation and the same reasoning: the
	 *  defect this pins is a DISPATCH defect, so the only way to pin it is to
	 *  make the dispatch. */
	bool ActivateSelectionForAutomation() { return ActivateSelection(); }
#endif

	/** The band the page placed a row in, or Secondary for an index that is not a
	 *  row. Read-only, and public so a test can close the chain
	 *  policy -> band -> padding: the padding itself is private inside a
	 *  UVerticalBoxSlot, and a test that asserted a copy of it would be asserting
	 *  the copy. This asks the page what it decided, and
	 *  GNMenuLayout::SlotTopPaddingFor is the one function that turns the answer
	 *  into pixels. */
	EGNMenuRowBand GetRowBand(int32 Index) const
	{
		return RowBands.IsValidIndex(Index) ? RowBands[Index] : EGNMenuRowBand::Secondary;
	}

	/** How tall this page's content is, from the layout policy rather than from
	 *  a render. 720 and 1080 are the heights that have to work; the settings
	 *  page's overflow is the reason that question is asked at all - 24 rows at
	 *  the model's 43px row height is 1148px of rows alone, 1436 with the
	 *  controls legend. The old "1120px" was the 2026-09-30 measurement of an
	 *  18-row page that no longer exists. */
	float GetContentHeight() const;

	/** The controls legend as the Settings page drew it, or an empty string on
	 *  any other page. Public so a test can prove the legend reached the SCREEN
	 *  rather than merely the class that owns it: a table nobody renders is the
	 *  same defect as a table that is wrong. */
	const FString& GetControlsLegendBody() const { return ControlsLegendBody; }

	/** How many text lines the legend occupied on the page just built. Zero on
	 *  every page that does not carry one. GetContentHeight counts these. */
	int32 GetControlsLegendLineCount() const { return ControlsLegendLineCount; }

	/** The credits block as the Credits page drew it, or empty on any other
	 *  page. Read from the widget, not from the table, so a page that forgot to
	 *  render it is distinguishable from a table that exists. */
	const FString& GetCreditsBody() const { return CreditsBody; }

	/** How many lines the credits section took, heading included. Zero on every
	 *  other page. */
	int32 GetCreditsLineCount() const { return CreditsLineCount; }

	/** The night's objective as the Pause page drew it, or empty on every other
	 *  page. ⛔ THE TEXT IS NOT A SECOND COPY: it is
	 *  UGNHudWidget::ObjectiveTextForLanguage's own string. The HUD states the
	 *  night's goal once, for four seconds (UI_SPEC.md §5.2 forbids a persistent
	 *  HUD tracker), and a player who looked away had no way to ask again. The
	 *  pause menu is the place they ask - player-invoked by definition, and not
	 *  on screen while play is running. */
	FText GetObjectiveLine() const { return ObjectiveLine; }

	/** How many lines the objective section took. GetContentHeight counts it. */
	int32 GetObjectiveLineCount() const { return ObjectiveLineCount; }

protected:
	virtual bool Initialize() override;
	/** The page's entrance. A native UUserWidget with no Widget Blueprint counts
	 *  as requiring a native tick, so this is not dead code in game - and it
	 *  rides the SAME tick the rows' idle shimmer already rides, so the entrance
	 *  introduces no failure mode the menu did not already have. If Slate stops
	 *  ticking this menu, the shimmer is dead too, and that is a separate bug
	 *  with a separate log line. */
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	/** The page title for the CURRENT page, which is not always the page's name.
	 *  The main menu's title is the game's name and the pause page's is the word
	 *  "paused"; only the settings page is titled with its own enum name, because
	 *  a settings screen that says "Night with Grandpa" in 46px above a list of
	 *  frame-rate options is a splash screen wearing a menu's clothes. */
	FText TitleTextForPage() const;
	/** The eyebrow and the subtitle, or an empty FText when the page has none. */
	FText EyebrowTextForPage() const;
	FText SubtitleTextForPage() const;

	/** Which language this page is drawn in: the test override if one is set,
	 *  else the voice subsystem's own language if there is a world, else English.
	 *  English is the no-world fallback on purpose - see EGNMenuLanguage. */
	EGNMenuLanguage ResolveLanguage() const;

private:
	void BuildTree();
	void RebuildRows();
	/** One row, constructed the way this environment allows. See the body for
	 *  why CreateWidget alone is not enough outside a running game. */
	UGNMenuRowWidget* MakeRow();
	UGNMenuRowWidget* AddRow(EGNMenuAction Action, EGNMenuRowBand Band = EGNMenuRowBand::Secondary);
	UGNMenuRowWidget* AddDiscreteRow(EGNSettingKind Kind);
	UGNMenuRowWidget* AddScalarRow(EGNScalarKind Kind);
	/** One controls-page row for one verb, in the legend's reading order. */
	UGNMenuRowWidget* AddRebindRow(FName ActionName);
	/** The part of adding a row that is identical for all three shapes: the brake
	 *  on a silent no-op, the shimmer phase, the resting appearance, the slot
	 *  padding from the band, and the bookkeeping.
	 *
	 *  It was three near-identical copies, and that is three places for the row's
	 *  padding to be right in two of them. The copies were byte-identical in the
	 *  padding line, which is exactly the shape of a bug: someone changes the gap
	 *  above a destructive row in one of them. */
	UGNMenuRowWidget* AttachRow(UGNMenuRowWidget* Row, EGNMenuRowBand Band);
	UGNMenuSystem* ResolveMenu() const;

	/** The controls legend: a heading and one line per verb, as TEXT BLOCKS in
	 *  PageBox rather than rows. Not rows on purpose - a row is a button with a
	 *  value column and a click, and none of those are true here, and a
	 *  non-selectable row would put a keyboard focus stop on a paragraph.
	 *
	 *  The text comes from AGNCharacter::ControlLegend(), which is defined under
	 *  the MapKey calls it describes. Nothing here knows a key name. */
	void AddControlsLegendSection();

	/** The night's objective, on the Pause page: a heading and one line, built
	 *  exactly like the legend above (text blocks, not rows) so the page gains no
	 *  focus stop and no row count change.
	 *
	 *  WHY IT EXISTS. The HUD shows the objective once, four seconds after the
	 *  cutscene, and then clears it - UI_SPEC.md §5.2 forbids a persistent
	 *  tracker, and the 2026-11-04 cold-launch run confirmed the shipped
	 *  behaviour is exactly that. What the spec does not forbid is the player
	 *  ASKING for it: this page is only on screen while the night is paused. */
	void AddObjectiveSection();

	/** The credits page's whole content above Back: a heading and one line per
	 *  entry of GNMenuCreditLines(), built exactly like the controls legend
	 *  (text blocks, not rows) so the page gains no focus stop. The text is not
	 *  written here - the table is the single source, and the test compares the
	 *  rendered block to that same table line by line. */
	void AddCreditsSection();

	/** Puts Slate's focus on the selected row, if there is one, this widget has
	 *  an owning player, and the row has a cached Slate widget. Without a player
	 *  controller it does nothing, which is a real case in a commandlet and in
	 *  every test here - the selection is recorded in SelectedRowIndex REGARDLESS
	 *  and a test asserts the index rather than a Slate side effect it cannot
	 *  observe. If the player exists but the row is not in the Slate tree yet,
	 *  the request is recorded in bFocusRequestPending and NativeTick retries it;
	 *  the shipped ShowPage-before-AddToPlayerScreen sequence used to drop it
	 *  silently. */
	void ApplySlateFocus();

	/** Writes the entrance onto the page's furniture and its rows. Split from the
	 *  tick so a render test can reach a settled frame deterministically. */
	void ApplyReveal();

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
	/** The date, above the title. A screen that says nothing about where or when
	 *  is a menu for any game; "1979" is the whole of the place this project's
	 *  setting is stated to be, and it costs one text block. */
	UPROPERTY(Transient) TObjectPtr<UTextBlock> EyebrowText;
	/** The title in the OTHER language, under the title in this one. A lockup,
	 *  and the reason a Russian player is not reading a transliteration of the
	 *  English title. */
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SubtitleText;
	UPROPERTY(Transient) TArray<TObjectPtr<UGNMenuRowWidget>> Rows;
	/** The band each row was placed in, parallel to Rows. Kept because the
	 *  destructive-row gap is a layout POLICY and a policy that cannot be
	 *  queried cannot be tested. */
	TArray<EGNMenuRowBand> RowBands;

	EGNMenuPage Page = EGNMenuPage::MainMenu;
	/** Which way the night ended. Only the NightResult page reads it, and its
	 *  default is None so a page that is not the result page cannot accidentally
	 *  render a result. */
	EGNMenuResult NightResult = EGNMenuResult::None;
	bool bTreeBuilt = false;

	/** 0..1, advanced by the tick. Starts at 1 so a tree that was built and
	 *  never shown is fully visible - see ApplyReveal for why that default is a
	 *  soft-lock guard and not a convenience. */
	float Reveal = 1.0f;
	/** Seconds for a 0->1 entrance to be 63% of the way. 0.22s: long enough to
	 *  read as a page arriving, short enough that a player who taps Play
	 *  immediately does not feel they waited. */
	static constexpr float RevealInRate = 1.0f / 0.22f;
	/** How far each row lags the one above it, in seconds. The stagger is the
	 *  whole of the entrance's character: a page whose rows arrive together is a
	 *  page that blinks. */
	static constexpr float RevealRowStagger = 0.035f;
	/** How far a row travels as it arrives, in pixels. Twelve is under a fifth of
	 *  a row's height, so it reads as settling rather than as flying. */
	static constexpr float RevealRowTravel = 12.0f;

	int32 SelectedRowIndex = INDEX_NONE;
	/** A Slate focus request that could not be made yet. ShowPage arms the
	 *  selection before AddToPlayerScreen, and UWidget::SetUserFocus returns
	 *  silently when the widget has no cached Slate widget; NativeTick retries
	 *  until the request is made or the selection changes. */
	bool bFocusRequestPending = false;

	/** The legend's body text as it was drawn on the last Settings page, and how
	 *  many lines it took. Cleared by every RebuildRows so a stale count cannot
	 *  inflate another page's height. */
	FString ControlsLegendBody;
	int32 ControlsLegendLineCount = 0;

	/** The objective as the Pause page drew it, and how many lines it took.
	 *  Cleared by every RebuildRows, like the legend above and for the same
	 *  reason: a stale value would report text from the previous page. */
	FText ObjectiveLine;
	int32 ObjectiveLineCount = 0;

	/** The credits block as the Credits page drew it, and how many lines it took
	 *  (heading included). Cleared by every RebuildRows, like the two above and
	 *  for the same reason: a stale value would report another page's text. */
	FString CreditsBody;
	int32 CreditsLineCount = 0;

	FGNMenuButtonPalette Palette;
	/** UNCHANGED from the measured-correct value of 2026-09-30
	 *  (0.02, 0.02, 0.03) at alpha 0.88, which sampled as #686872 and matched
	 *  the code exactly. Everything in this file that needed changing was the
	 *  BUTTON, and the one thing that was already right was left alone.
	 *
	 *  The numbers live in GNMenuButtonAnim::BackdropColor so this member,
	 *  FGNMenuStyle::Backdrop() and the tests' backdrop all read one constant
	 *  instead of three copies kept equal by comments. */
	FLinearColor BackdropColor = GNMenuButtonAnim::BackdropColor;
};

/**
 * The localisation seam, and the one place a test can say what language the menu
 * is in.
 *
 * WHY A LANGUAGE PARAMETER AND NOT A GLOBAL READ EVERYWHERE. The label functions
 * are pure and this is deliberate - "every label is read from an enum's own
 * DisplayName" is the property that makes them safe to derive rather than retype
 * (GNMenuWidget.h:38-43), and a function that reached for a subsystem would stop
 * being derivable and become another thing to keep in sync. So the language is
 * an ARGUMENT with a default, the widget supplies it from ResolveLanguage(), and
 * a test supplies it directly. Nothing has to guess.
 *
 * WHY THERE IS NO STRING TABLE. GNUIStatics.h:258 already has
 * SetUIStringTableId and IsUIStringTableAvailable, and GNUIStatics.h:11 says UI
 * language strings belong in a UStringTable. That is the RIGHT long-term home
 * for this and it is not reachable from this file: the table is a CONTENT asset
 * and the wiring is in GNUIStatics.cpp, and neither is in this lane. So the
 * translations live here, in a switch, where they are complete, reviewable and
 * TESTED - and the move to a UStringTable is a deletion of this switch once the
 * table exists, with no other change. NightWithGrandpa.Menu.Widget.EveryMenuString
 * HasARussianTranslation is what makes the incompleteness impossible to ship:
 * a new setting added to UGNMenuSystem without a Russian string fails that test
 * rather than producing a half-translated screen.
 */
namespace GNMenuLoc
{
	/** Force a language for every label, for a test or a preview. Pass
	 *  EGNMenuLanguage::English... no - use ClearOverride(), because "English"
	 *  is a real answer and a sentinel is not. */
	GRANDPANIGHT_API void SetOverride(EGNMenuLanguage Language);
	GRANDPANIGHT_API void ClearOverride();
	GRANDPANIGHT_API bool HasOverride();
	GRANDPANIGHT_API EGNMenuLanguage GetOverride();
}

/** The game's own name, in both languages. The main menu's title. */
GRANDPANIGHT_API FText GNMenuTextForGameTitle(EGNMenuLanguage Language = EGNMenuLanguage::English);
/** The game's name in the OTHER language - the subtitle under the title. */
GRANDPANIGHT_API FText GNMenuTextForGameTitleSubtitle(EGNMenuLanguage Language = EGNMenuLanguage::English);

/** Page titles. Read from EGNMenuPage's own DisplayName on the settings page,
 *  and from GNMenuTextForGameTitle / the paused word on the other two - see
 *  UGNMenuWidget::TitleTextForPage.
 *
 *  Result is only read by the NightResult page, where the title IS the outcome.
 *  It is a parameter rather than a member read for the reason the whole copy
 *  layer is free functions: a title that a caller could not state is a title a
 *  test cannot pin, and "the win screen says the player was caught" is a defect
 *  no widget count would ever catch. Defaulting it to None keeps every existing
 *  two-argument call compiling and keeps the neutral fallback explicit. */
GRANDPANIGHT_API FText GNMenuTextForPage(EGNMenuPage Page,
	EGNMenuLanguage Language = EGNMenuLanguage::English,
	EGNMenuResult Result = EGNMenuResult::None);
/** The word a paused game says. Its own function because it is not a page name
 *  and reusing one would put "Pause Menu" back on the pause screen. */
GRANDPANIGHT_API FText GNMenuTextForPaused(EGNMenuLanguage Language = EGNMenuLanguage::English);
/** Action row labels, read from EGNMenuAction's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForAction(EGNMenuAction Action,
	EGNMenuLanguage Language = EGNMenuLanguage::English);
/** Discrete row labels, read from EGNSettingKind's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForSetting(EGNSettingKind Kind,
	EGNMenuLanguage Language = EGNMenuLanguage::English);
/** Scalar row labels, read from EGNScalarKind's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForScalar(EGNScalarKind Kind,
	EGNMenuLanguage Language = EGNMenuLanguage::English);
/** The refusal sentence, read from EGNSettingBlocker's own DisplayName. */
GRANDPANIGHT_API FText GNMenuTextForBlocker(EGNSettingBlocker Blocker,
	EGNMenuLanguage Language = EGNMenuLanguage::English);

/**
 * One line of the credits page: the same sentence in both languages, and the
 * provenance-register row it derives from.
 *
 * ⛔ RegisterRow IS NOT DECORATION. This project ships only CC0 and own-work
 * assets (docs/topic/licensing-and-provenance.md §6.1, measured 2026-12-08:
 * 672 `.uasset`, "0 Fab assets, 0 third-party-seller assets, 0 attribution
 * obligations, 0 DO-NOT-SHIP"), so a credits screen that invented a studio, an
 * author or a "special thanks" would be the one false string in the build.
 * Every line names the register row that licenses it, the slug is unique
 * across the table, and the test fails on an entry whose RegisterRow is empty
 * - a line with no provenance is a line nobody measured. The slug -> document
 * row -> citation mapping lives in `_staging/roadmap/w19_credits_receipt.md`
 * §2, because the register is a document and not a code type.
 */
struct GRANDPANIGHT_API FGNCreditLine
{
	/** The sentence as an English player reads it. */
	FString TextEn;

	/** The same sentence in Russian. Equal to TextEn only for proper nouns
	 *  (product and company names), which is why nothing here asserts that the
	 *  two differ. */
	FString TextRu;

	/** The provenance-register row this line traces to, as a unique slug. */
	FName RegisterRow;
};

/**
 * The credits table, in reading order. The page renders this table and the test
 * compares the RENDERED text back to THIS table - one list, so "the credits say
 * something the register does not" is a red test rather than a review note.
 *
 * The strings are a PROPOSAL: GDD.md §10/§11 (`:208`, `:227`) name the roll
 * ("Титры") and specify no wording, so every line is written from the measured
 * register and is flagged for owner sign-off in the w19 receipt §2 and §6.
 */
GRANDPANIGHT_API const TArray<FGNCreditLine>& GNMenuCreditLines();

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
GRANDPANIGHT_API FText GNMenuTextForOption(const FGNSettingsRow& Row, int32 OptionIndex,
	EGNMenuLanguage Language = EGNMenuLanguage::English);
