// Night with Grandpa — the menu state machine.
//
// WHAT THIS FILE IS, AND WHAT IT DELIBERATELY IS NOT
// ====================================================
// Outcome 5 ("main menu + pause + settings") had LITERAL ZERO presentation:
// no menu, no pause, no settings screen. The DATA layer underneath is large and
// finished — UGNGameUserSettings is a real UGameUserSettings subclass with HDR
// calibration, DLSS/Reflex, Lumen and audio tiers, and UGNNitCalibration is a
// finished calibration screen. So the gap is PRESENTATION, and the correct move
// is to bind what exists rather than re-implement any of it.
//
// Therefore: this class owns NO setting value, writes NO console variable and
// holds NO copy of a display mode. Every row it offers is read from, and written
// through, UGNGameUserSettings and UGameUserSettings. One owner per cvar is the
// project's standing rule (GNGameUserSettings.h:1-23 documents four dead cvars
// this project shipped by writing one twice), and a second writer from a menu
// would be exactly that mistake again.
//
// It owns the four things the data layer genuinely has no opinion about:
//   * WHICH screen is up (main / pause / settings / closed)
//   * whether the world is PAUSED, as a real pause
//   * the input mode that matches, including before a PlayerController exists
//   * the order of an apply, and the refusal reporting
//
// WHY A UGameInstanceSubsystem, AGAINST AHUD / APlayerController
// =============================================================
// Considered and rejected:
//
//  1. AHUD. A HUD is spawned per-world and dies with it. A menu that must
//     survive OpenLevel — which is exactly what "ABANDON NIGHT" does — cannot
//     live there. A HUD is also not created until a PlayerController exists, and
//     the main menu is up BEFORE a pawn is possessed, i.e. often before a
//     PlayerController. The whole "cannot be dismissed" hazard lives inside
//     that design.
//  2. A UActorComponent on an APlayerController. Also per-world, so it has the
//     same travel problem, AND it cannot be reached at all before a
//     PlayerController exists — which is the one moment the menu is needed.
//  3. UGameInstanceSubsystem. Instantiated by the engine's subsystem collection
//     when the UGameInstance is created (FSubsystemCollectionBase walks
//     UGameInstance::InitializeSubsystems), which is BEFORE any world has a
//     PlayerController and therefore before any pawn. Its lifetime is the
//     game instance's, so it spans every travel. The project already has one
//     (UGNAudioDirector, GNAudioDirector.h:542) and the same argument is
//     documented there at :55-62.
//
//     The cost is real and is stated rather than hidden: input mode and pause
//     can ONLY be applied through a PlayerController, so "the menu is up" and
//     "the world is paused" are two different facts for the first few frames of
//     boot. Both are held as INTENT here and applied by a retry loop
//     (TryApplyPendingState) until a PlayerController appears, which is why
//     this class can be asked to open the main menu at a point where there is
//     nothing to pause yet and still end up correctly paused.
//
// WHY THE PAUSE DOES NOT BREAK THE TIMED NIGHT
// =============================================
// AGrandpaNightGameMode advances its clock from Tick:
//     CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour
// and accumulates NightElapsedSeconds from the SAME DeltaSeconds
// (GrandpaNightGameMode.h:354-362 says the two are deliberately integrated
// separately so a mid-night rate change cannot desync the reported figure).
// A REAL pause — APlayerController::SetPause — stops the world tick, so the
// clock stops, the chase timers stop, and the audio director's beds (driven by
// state-change notifications, not by an unscaled clock) hold. Nothing in that
// class needs to be changed, and this class changes none of it: it only ever
// READS AGrandpaNightGameMode, to refuse a pause over a night that already has
// a result. That read is the entire coupling, and it is a read.
//
// The overlay-that-lets-the-world-run alternative is refused outright: an
// eight-minute night (480 s: 6 game hours x RealSecondsPerGameHour 80 s,
// GrandpaNightGameMode.h:516) with the clock ticking behind a settings screen
// is not a pause, it is a bug that costs the player their night.
//
// WHAT IS DELIBERATELY NOT HERE
// =============================
//  * No UMG. A C++ UUserWidget subclass with no authored WidgetTree is an empty
//    box, and a half-authored widget is worse than none. Every screen is a
//    state plus a BlueprintImplementableEvent seam; PresentScreen() is how a
//    later lane hands this class a widget without editing it.
//  * No player-facing copy. Every FText this class fills in a row or an event
//    is left EMPTY, on the same rule UGNNitCalibration::OnStepChanged already
//    follows ("Instruction is passed EMPTY and that is deliberate, not a stub",
//    GNNitCalibration.h:721): the UI lane owns every string (UI_SPEC.md §2).
//    Instead of prose, rows carry an EGNSettingBlocker, which is a value the UI
//    maps to its own localized sentence.
//  * No duplicate ownership of a cvar. See the top of this file.
//
// ACCESS-SPECIFIER NOTE, kept as history because it bit this session
// ==================================================================
// HISTORY, and it is written in the past tense on purpose. UGNGameUserSettings
// used to close `public:` at its graphics surface, which put the ENTIRE audio
// surface behind that specifier — SetMasterLoudnessDb, GetMasterLoudnessDb,
// SetAudioQuality, GetAudioQuality, GetAppliedAudioQuality, ApplyAudioQuality,
// IsAudioQualitySelectable, IsLossyAudioTierImported, GetLosslessAudioRoot,
// GetLossyAudioRoot, ResolveAudioTierWave and ApplyAudioQualityToComponent. In
// that state this class could not bind master loudness or the audio quality
// tier, and Research/menu_system_plan_2026-09-29.md §6 recorded the one-word
// fix that would be needed.
//
// ⛔ THAT GAP IS CLOSED, and this block used to claim the opposite. The
// settings class re-opens `public:` before its audio API (measured
// 2026-12-07: GNGameUserSettings.h:1612, `public:`; the `protected:` it escapes
// is :1338), and this menu ships both volume rows — MusicVolume and
// MasterVolume in GetScalarSettingRows / DescribeScalar / SetScalar. The audio
// QUALITY TIER is still not one of this screen's rows, but the specifier is no
// longer the reason: nothing about the current class layout prevents it.
//
// ⚠ GNGameUserSettings.h:1595-1596 (measured the same day) still cites this
// block as "the gap" and says closing it is the only change needed. That
// sentence was true before the specifier moved; correcting it belongs to that
// file's owner. The citation points HERE, so this block states the current
// contract instead of deleting the history.

#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
// TSubclassOf<UGNNitCalibrationWidget> at :1150. Without this include the class
// body is ill-formed, clang marks UGNMenuSystem itself invalid, and every use of
// it (Super::, TIsDerivedFrom, delegates) fails far from the real line. Unity
// builds had SubclassOf.h from another blob; the non-unity compile database does not.
#include "Templates/SubclassOf.h"
#include "GNGameUserSettings.h"
#include "GNMenuSystem.generated.h"

class AGrandpaNightGameMode;
class APlayerController;
class UGNNitCalibrationWidget;
class UInputMappingContext;
class UUserWidget;
class UWorld;

/** Which menu is on screen.
 *
 *  ⛔ TWO screens deliberately do NOT pause the world, and this comment used to
 *  claim only one did:
 *    * Closed — no menu, so there is nothing to protect the world from.
 *    * NightResult — the night has already ended, and the death fade and the
 *      dawn beat are driven by the world tick, so freezing them is the exact
 *      failure that screen exists to avoid (see SetScreen's NightResult arm in
 *      GNMenuSystem.cpp for the measured rationale).
 *  The pause intent is still held as its own bool (bPauseRequested), so a
 *  screen change and a pause change cannot be written in two places and drift.
 *  It is DERIVED from the screen in SetScreen, never set independently. */
UENUM(BlueprintType)
enum class EGNMenuScreen : uint8
{
	/** No menu. Input is game-only and the world is running. */
	Closed			UMETA(DisplayName = "Closed"),
	/** Title, PLAY, SETTINGS, CREDITS, QUIT. */
	MainMenu		UMETA(DisplayName = "Main Menu"),
	/** RESUME, SETTINGS, ABANDON NIGHT. */
	PauseMenu		UMETA(DisplayName = "Pause Menu"),
	/** The graphics/display screen. Reachable from either menu. */
	Settings		UMETA(DisplayName = "Settings"),
	/** APPENDED, ordinal 4. The end-of-night screen: who won, and the way out.
	 *
	 *  It is a SCREEN and not a pause with a different title because the two
	 *  answer different questions. A pause asks "do you want to continue"; this
	 *  one states a fact the night has already recorded and offers the only two
	 *  things left to do with it (leave, or quit). GetPauseBlocker's own comment
	 *  (GNMenuSystem.cpp:1590-1592) has named this screen as the owner of the
	 *  frame since before it existed: "A win or a death screen owns that frame,
	 *  and pausing over it would freeze the presentation that exists to end the
	 *  night." */
	NightResult		UMETA(DisplayName = "Night Result"),
	/** APPENDED, ordinal 5. The controls rebind screen: one row per verb, the
	 *  key-capture flow, and reset-to-defaults.
	 *
	 *  It is a SCREEN and not a section of the settings page because it has its
	 *  own modal behaviour: while a row is capturing, a keypress means "bind
	 *  this key", not "navigate the page". Sharing the settings screen would
	 *  put that mode on the page whose scroll box and Back row are the way out,
	 *  and a capture that swallowed Escape would be a soft-lock. It lives one
	 *  level under Settings (Settings -> Controls -> Back -> Settings) so the
	 *  origin menu is preserved without a second settings-origin field. */
	Controls		UMETA(DisplayName = "Controls"),
	/** APPENDED, ordinal 6. The credits page: what the build is made of, one
	 *  line per provenance-register row, and one Back row. Reachable from the
	 *  main menu only.
	 *
	 *  It is a SCREEN and not a section of the main menu because the front page
	 *  is three verbs and the title lockup, and a nine-line credits block under
	 *  QUIT would be read by every player who never asked for it. It is not a
	 *  child of Settings because credits are not a setting: nothing on the page
	 *  changes anything, which is exactly why it needs no origin field and Back
	 *  can land on the main menu unconditionally (BackFromCredits,
	 *  GNMenuSystem.cpp - OpenMainMenu, never CloseMenu: the measured w72 rule
	 *  BackFromSettings documents). */
	Credits		UMETA(DisplayName = "Credits")
};

/** How the night ended, as the RESULT SCREEN needs it. Deliberately NOT
 *  EGNTerminalState: that enum carries the presentation's internal beats
 *  (Jumpscare, Death, then Lose) and a widget that switched on it would have to
 *  decide what "Jumpscare" looks like. This one has exactly the two answers a
 *  player can be shown, and the game mode maps its terminal state onto it in
 *  one place. */
UENUM(BlueprintType)
enum class EGNMenuResult : uint8
{
	/** No result to show. The screen is not the result screen, or the night is
	 *  still running. */
	None		UMETA(DisplayName = "None"),
	/** Survived to 6:00. */
	Survived	UMETA(DisplayName = "Survived the night"),
	/** Caught. */
	Caught		UMETA(DisplayName = "Caught")
};

/** A thing the player pressed. One enum rather than a function per button, so a
 *  UMG list can bind every row to the same dispatcher. */
UENUM(BlueprintType)
enum class EGNMenuAction : uint8
{
	/** Never dispatched; makes an unbound row a no-op instead of a wrong jump. */
	None				UMETA(DisplayName = "None"),
	Play				UMETA(DisplayName = "Play"),
	OpenSettings		UMETA(DisplayName = "Open Settings"),
	Quit				UMETA(DisplayName = "Quit"),
	Resume				UMETA(DisplayName = "Resume"),
	AbandonNight		UMETA(DisplayName = "Abandon Night"),
	Back				UMETA(DisplayName = "Back"),
	NitsCalibration		UMETA(DisplayName = "Nits Calibration"),
	/** APPENDED, ordinal 8. "Return to Menu" on the end-of-night screen.
	 *
	 *  Not AbandonNight, and the difference is not a synonym: abandoning is
	 *  something you do to a night that is still running, and after a win the
	 *  player did not abandon anything. The two also take DIFFERENT blocker
	 *  answers - AbandonNight refuses once the night has a result
	 *  (GetAbandonBlocker), while this action exists precisely for that state.
	 *  Sharing one action would mean either a lie in the copy or a second
	 *  meaning smuggled into the blocker, and this file's rule is that an action
	 *  is one verb. */
	ReturnToMenu		UMETA(DisplayName = "Return to Menu"),
	/** APPENDED, ordinal 9. Opens the controls rebind screen from Settings.
	 *
	 *  Its own action rather than a direct SetScreen call from the row, for the
	 *  reason every row here dispatches through TriggerAction: one dispatcher,
	 *  and a refusal is logged in one place. */
	OpenControls		UMETA(DisplayName = "Controls"),
	/** APPENDED, ordinal 10. Clears every persisted remap and re-applies the
	 *  authored defaults. A row on the controls screen, and its own action
	 *  because it is destructive-ish (it throws away a player's choices) and
	 *  therefore wants a refusal path and a log line, not an inline lambda. */
	ResetRebinds		UMETA(DisplayName = "Reset to Defaults"),
	/** APPENDED, ordinal 11. Opens the credits page from the main menu.
	 *
	 *  Its own action for the reason OpenControls has one: every row dispatches
	 *  through TriggerAction, so a refusal is logged in one place. The different
	 *  part is the guard - credits open ONLY from the main menu, because
	 *  BackFromCredits lands on the main menu and there is no second origin to
	 *  record. */
	Credits				UMETA(DisplayName = "Credits")
};

/** Why a row cannot be used. A value, not a sentence: the UI owns the words. */
UENUM(BlueprintType)
enum class EGNSettingBlocker : uint8
{
	/** Usable. */
	Available				UMETA(DisplayName = "Available"),
	/** The feature is not on this machine (no RT, no DLSS plugin, no FG). */
	NotOnThisHardware		UMETA(DisplayName = "Not available on this hardware"),
	/** The display or the project is not delivering the feature right now. */
	NotActiveOnThisDisplay	UMETA(DisplayName = "Not active on this display"),
	/** The engine query that should produce the options failed, so there is
	 *  nothing to offer and guessing would be worse than grey. */
	QueryFailed				UMETA(DisplayName = "The platform query failed"),
	/** ⛔ APPENDED, ordinal 4, and never inserted: the block comment above
	 *  EGNSettingKind explains that these ordinals are written into configs
	 *  already on player disks, and that rule binds this enum too.
	 *
	 *  "This build cannot express it as a setting at all", which is a fourth
	 *  thing and was unrepresentable until now. The three existing values
	 *  each answer "can this MACHINE / DISPLAY / QUERY do it", and all three
	 *  are false for Path Tracing - probe 4 (GetSupportsPathTracing) is TRUE
	 *  on this RTX 3070, nothing failed, and the display is irrelevant to a
	 *  renderer. So the row would have reported itself selectable and then
	 *  refused on click, which is worse than grey.
	 *
	 *  The player-facing sentence is the UI lane's to write, per the
	 *  no-player-facing-copy rule above; the DisplayName here is a fallback
	 *  for a UI that has not supplied one. */
	NotInThisBuild			UMETA(DisplayName = "Not available in this build")
};

/** Why a MENU action would be refused. Distinct from EGNSettingBlocker on
 *  purpose: "the night already has a result" and "this GPU has no RT" are not
 *  the same kind of sentence, and a UI that gets one enum for both has to
 *  write copy for the union. */
UENUM(BlueprintType)
enum class EGNMenuBlocker : uint8
{
	/** Would be accepted. */
	Available				UMETA(DisplayName = "Available"),
	/** No world, so nothing can be paused or travelled in. */
	NoWorld					UMETA(DisplayName = "No world"),
	/** No local PlayerController yet, so the pause has nowhere to land. */
	NoPlayerController		UMETA(DisplayName = "No local player yet"),
	/** The night already has a result; a win or a death screen owns the frame. */
	NightAlreadyOver		UMETA(DisplayName = "The night already has a result"),
	/** The loaded map is not AGrandpaNightGameMode, so there is no night to
	 *  abandon and this is not the pause menu's business. */
	NotANightLevel			UMETA(DisplayName = "This map is not a night level"),
	/** No destination level name has been supplied. See SetDestinationLevelName. */
	NoDestinationLevel		UMETA(DisplayName = "No destination level set")
};

/** Discrete settings, i.e. everything the player picks one option out of.
 *
 *  THE ROW LIST IS DATA, NOT CONTROL FLOW, so adding a setting cannot require
 *  touching the screen logic, and the same reason
 *  UGNGameUserSettings::GetSelectableAAModes exists: the enum keeps its rows for
 *  ordinal compatibility with configs already on player disks while only a
 *  handful are distinct behaviours, and re-deriving that collapse in a second
 *  place is how a menu drifts from what the class actually does. */
UENUM(BlueprintType)
enum class EGNSettingKind : uint8
{
	/** EWindowMode::Type. Fullscreen / borderless / windowed. */
	DisplayMode			UMETA(DisplayName = "Display Mode"),
	/** Native resolution, from the display's own list. */
	Resolution			UMETA(DisplayName = "Resolution"),
	/** Render scale, as a percentage of the display mode. */
	ResolutionScale		UMETA(DisplayName = "Resolution Scale"),
	VSync				UMETA(DisplayName = "VSync"),
	/** 0 = uncapped. */
	FrameRateLimit		UMETA(DisplayName = "Frame Rate Limit"),
	/** EGN_QualityTier, the one-click hardware preset. */
	QualityTier			UMETA(DisplayName = "Quality Tier"),
	/** ⚠ A COMPOSITE, and named as one. See DescribeSetting. */
	HardwareRayTracing	UMETA(DisplayName = "Hardware Ray Tracing (composite)"),
	/** EGN_GIMode. Its Path Tracing option is refused by the settings class. */
	GlobalIllumination	UMETA(DisplayName = "Global Illumination"),
	Reflections			UMETA(DisplayName = "Reflections"),
	Shadows				UMETA(DisplayName = "Shadows"),
	/** EGN_AAMode, already filtered by the settings class. This is the row that
	 *  owns r.NGX.DLSS.Enable, so choosing it transfers the DLSS surface from
	 *  the project config to the player (GNGameUserSettings.h:429-434). */
	AntiAliasing		UMETA(DisplayName = "Anti-Aliasing / Upscaling"),
	/** The DLSS denoiser. Gated on real RT hardware. */
	RayReconstruction	UMETA(DisplayName = "DLSS Ray Reconstruction"),
	/** EGN_FrameGenMode, already filtered by the plugin's own support query. */
	FrameGeneration		UMETA(DisplayName = "DLSS Frame Generation"),
	/** HDR swapchain output on/off. */
	HDROutput			UMETA(DisplayName = "HDR Output"),
	/** EGN_ReflexMode - THREE options, not a boolean. Appended when the Reflex
	 *  lane landed it, so it was ordinal 14; Nanite and PathTracing were appended
	 *  AFTER it and are now 15 and 16. It is no longer last.
	 *  The block comment above forbids inserting mid-enum, because these
	 *  ordinals are written into configs already on player disks - which is
	 *  exactly why the two rows below had to go on the end rather than in
	 *  beside the RT rows where they read more naturally.
	 *  "NVIDIA Reflex" is the product's own name, which is why this is not
	 *  "Reflex" alone, and why the row is deliberately left untranslated. */
	Reflex				UMETA(DisplayName = "NVIDIA Reflex"),
	/** ⛔ APPENDED, ordinal 15. Never inserted beside HardwareRayTracing or
	 *  GlobalIllumination where it reads more naturally - see the rule above.
	 *  A GENUINE TWO-STATE ROW (0 off / 1 on), and the first honest statement
	 *  about Nanite this project has made: r.Nanite is a real registered cvar,
	 *  writable, ECVF_Scalability, default 1, and it carries an OnChanged
	 *  delegate that builds a FGlobalComponentRecreateRenderStateContext, so it
	 *  takes effect immediately rather than at next launch.
	 *  Named as a composite-free single feature on purpose: this is the Nanite
	 *  GEOMETRY switch only. Ray-traced GI is EGN_GIMode, one row up. */
	Nanite				UMETA(DisplayName = "Nanite"),
	/** ⛔ APPENDED, ordinal 16, and appended for a different reason than the two
	 *  above: this row is UNREACHABLE BY CONSTRUCTION and exists only to keep
	 *  the switches exhaustive. r.PathTracing is ECVF_ReadOnly and, in 5.8, is
	 *  a VIEW MODE (VMI_PathTracing), not a render switch - see the case in
	 *  GNMenuSystem.cpp for the full derivation. CommitRow has no default:,
	 *  so an unhandled kind falls through and reports the PREVIOUS apply as
	 *  this row's success. The row is permanently grey with
	 *  EGNSettingBlocker::NotInThisBuild, and that is the honest state. */
	PathTracing			UMETA(DisplayName = "Path Tracing"),
	/** ⛔ APPENDED, ordinal 17, and appended for the same rule as the three rows
	 *  above: these ordinals are written into configs already on player disks,
	 *  so nothing may be inserted mid-enum.
	 *
	 *  Subtitle size. A DISCRETE row (EGN_SubtitleScale: Small / Normal / Large /
	 *  Extra Large) rather than a scalar, because
	 *  NightWithGrandpa.Audio.VolumeRowsAreOnTheSettingsPage pins
	 *  GetScalarSettingRows() at exactly five entries and that file belongs to
	 *  another lane. See EGN_SubtitleScale's doc block for the whole argument.
	 *
	 *  The value is persisted in UGNGameUserSettings::SubtitleScale and applied
	 *  by UGNSubtitleWidget at draw time; unlike every other row here it writes
	 *  no cvar, so its apply path is a save rather than a settings apply. */
	SubtitleScale		UMETA(DisplayName = "Subtitle Size"),
	/** ⛔ APPENDED, ordinal 18, and appended for the same rule as the rows
	 *  above: these ordinals are written into configs already on player disks,
	 *  so nothing may be inserted mid-enum.
	 *
	 *  Night difficulty. A DISCRETE row (EGNDifficulty: Easy / Normal / Horror /
	 *  Nightmare), persisted in UGNGameUserSettings::DifficultyPreset and read
	 *  by AGNThreat in BeginPlay (GNGameUserSettings.h:1702-1707): a change
	 *  applies on the next spawned threat, not mid-chase. Like SubtitleScale it
	 *  writes no cvar, so its CommitRow arm saves and returns early rather than
	 *  falling through to the graphics apply. */
	Difficulty			UMETA(DisplayName = "Difficulty")
};

/** Continuous settings. Split from EGNSettingKind because a slider cannot be
 *  expressed as an option index without inventing a fake step count. */
UENUM(BlueprintType)
enum class EGNScalarKind : uint8
{
	HDRPaperWhiteNits	UMETA(DisplayName = "HDR Paper White (nits)"),
	HDRPeakNits			UMETA(DisplayName = "HDR Peak Brightness (nits)"),
	/** r.HDR.UI.Level. 1.0 is the engine default and reads washed out; 1.5-2
	 *  is Epic's recommendation, and this is a GAIN multiplied into UI
	 *  luminance, not a replacement for it (GNGameUserSettings.h:954-958). */
	HDRUILevel			UMETA(DisplayName = "HDR UI Level"),
	/** ⛔ APPENDED, ordinal 3, and appended rather than inserted beside the audio
	 *  rows for the rule stated above this enum: these ordinals are written into
	 *  configs already on player disks.
	 *
	 *  The music-lane trim, in dB. NOT a duplicate of the master row below: this
	 *  one moves the music/dialogue RATIO, which is the thing a listener means by
	 *  "the music is too loud" (Research/beta1_receipt_2026-10-26.md section 2.1).
	 *  Applied by UGNAudioDirector to EGNVoiceRole::Music only. */
	MusicVolume			UMETA(DisplayName = "Music Volume (dB)"),
	/** ⛔ APPENDED, ordinal 4. The global mixer trim, -60..+12 dB, applied through
	 *  FAudioDevice::SetTransientPrimaryVolume. This row is the reason the class
	 *  carries MasterLoudnessDb with full plumbing and no caller: the setter,
	 *  the applier and the persistence all existed, and nothing ever exposed
	 *  them, so the knob was unreachable by a player. */
	MasterVolume		UMETA(DisplayName = "Master Volume (dB)")
};

// ⛔ EGN_ReflexMode USED TO BE DECLARED HERE, immediately above this line, and
// that could not compile. Recorded rather than deleted silently, because the
// reasoning that put it here was sound in one direction and unexamined in the
// other.
//
// The argument for declaring it here was: "FGNSettingsRow::OptionValues holds
// it, this header owns FGNSettingsRow, and GNGameUserSettings.h does NOT include
// this header, so an enum declared over there cannot be used by the menu layer
// without a new include." All true. But the same fact cuts the other way, and
// that is what was missed: THIS HEADER ALREADY INCLUDES GNGameUserSettings.h
// (:117), so the menu layer sees an enum declared over there perfectly well,
// with no new include on this side. Meanwhile UGNGameUserSettings needs the
// enum BACK, for the UPROPERTY(Config) that persists the player's choice, and
// it cannot have it - it cannot include this header, because that would make
// the two mutually dependent. UHT refuses the pair outright:
//
//   GNMenuSystem.h(1): Error: Circular dependency detected:
//   GNMenuSystem.h(1): Error: includes/requires '...\GNGameUserSettings.h'
//   GNGameUserSettings.h(1): Error: includes/requires '...\GNMenuSystem.h'
//
// UHT resolves a property's enum type to the header that declares it, so merely
// NAMING the type in a UPROPERTY creates that "requires" edge - an include in
// the .cpp is not enough, which was the original mistaken remedy.
//
// So EGN_ReflexMode now lives in GNGameUserSettings.h beside its six siblings
// (EGN_GIMode, EGN_Reflections, EGN_Shadows, EGN_QualityTier, EGN_AAMode,
// EGN_FrameGenMode), where it is declared ONCE, where UHT can see it without a
// cycle, and where this header's :117 include already delivers it. Nothing
// here needed to change to keep reading it: OptionEnumFor() and the settings
// layer both reach it through that existing include. GNMenuWidget.cpp and
// GNMenuWidgetTests.cpp are unaffected and were not modified.

/** One discrete row, resolved: the options, which one is stored, and whether
 *  the row can be used at all. */
USTRUCT(BlueprintType)
struct FGNSettingsRow
{
	GENERATED_BODY()

	/** Echoes the request, so a UI list can carry one struct per row. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	EGNSettingKind Kind = EGNSettingKind::DisplayMode;

	/** ⛔ ALWAYS EMPTY, on purpose. Every player-facing string in this project
	 *  belongs to the UI lane (UI_SPEC.md §2), so this C++ layer supplies the
	 *  value and the widget supplies the sentence. Same rule as
	 *  UGNNitCalibration::OnStepChanged (GNNitCalibration.h:721). */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	FText Label;

	/** Option values in display order, cast to this kind's own underlying
	 *  type. Resolution is packed (see GetResolutionValue); ResolutionScale and
	 *  FrameRateLimit are plain numbers; every other row is an enum ordinal. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	TArray<int32> OptionValues;

	/** Index into OptionValues of what is stored right now, or INDEX_NONE when
	 *  the stored value is not one of the options — which is a real case, not a
	 *  bug: a config written by a build whose option list was longer will land
	 *  here, and rendering "no option selected" is the honest answer. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	int32 SelectedIndex = INDEX_NONE;

	/** Index of the single option this row refuses, or INDEX_NONE. One per row
	 *  by construction: the GI row's Path Tracing option is the only such case
	 *  in the shipped set, because r.PathTracing is ECVF_ReadOnly and only a
	 *  boot-time config can ever turn it on (GNGameUserSettings.h:524-545). */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	int32 UnavailableIndex = INDEX_NONE;

	/** False when the WHOLE row must be greyed. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	bool bSelectable = false;

	/** Why bSelectable is false. Available when it is true. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	EGNSettingBlocker Blocker = EGNSettingBlocker::Available;
};

/** One continuous row, resolved. */
USTRUCT(BlueprintType)
struct FGNScalarSetting
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	EGNScalarKind Kind = EGNScalarKind::HDRPaperWhiteNits;

	/** ⛔ ALWAYS EMPTY. See FGNSettingsRow::Label. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	FText Label;

	/** Current stored value, already clamped into [MinValue, MaxValue]. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	float Value = 0.0f;

	/** The bounds the SETTINGS class itself enforces, not numbers invented
	 *  here. Peak nits are 1000..2000 because those are the only PQ output
	 *  nit values r.HDR.Display.OutputDevice can encode
	 *  (GNGameUserSettings.h:1543-1570); paper white is 100..400. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	float MinValue = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	float MaxValue = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	bool bSelectable = false;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
	EGNSettingBlocker Blocker = EGNSettingBlocker::Available;
};

/** What happened to one key-capture attempt. A value rather than a sentence, so
 *  the widget owns the copy and the log owns the token. */
UENUM(BlueprintType)
enum class EGN_RebindResult : uint8
{
	/** Nothing was being captured, so the key was not consumed. */
	NoCapture			UMETA(DisplayName = "No capture in progress"),
	/** The verb took the key; nothing else moved. */
	Applied				UMETA(DisplayName = "Applied"),
	/** The key belonged to another rebindable verb and the two were exchanged,
	 *  so no verb is left without a key. */
	Swapped				UMETA(DisplayName = "Swapped with the other verb"),
	/** Already this verb's key; no change. */
	RefusedSameKey		UMETA(DisplayName = "Already bound to this verb"),
	/** Escape. Reserved for the menu and refused on purpose - binding it would
	 *  let a player make the pause menu unreachable. */
	RefusedReserved		UMETA(DisplayName = "Reserved key"),
	/** The key belongs to a verb that cannot give it up (a movement key, the
	 *  mouse axis, or a secondary key of a multi-key verb). */
	RefusedInUse		UMETA(DisplayName = "Already used by a fixed binding"),
	/** This verb is displayed but not editable (Move, Look, Menu). */
	RefusedNotRebindable UMETA(DisplayName = "This verb cannot be rebound"),
	/** Not a keyboard key at all (a mouse button, an axis, an unknown key). */
	RefusedNotAKey		UMETA(DisplayName = "Not a keyboard key")
};

/**
 * One controls-screen row, resolved: the verb, its keys, and whether the player
 * may change it.
 *
 * A plain C++ struct rather than a USTRUCT, because it is a VIEW over two
 * sources (the authored legend and the persisted remaps) and not a persisted
 * record. FGNInputRebind is the persisted half and lives in the settings class
 * where UHT can serialise it; this one is rebuilt on demand and never leaves
 * the process.
 */
struct FGNVerbBinding
{
	/** The UInputAction subobject name, e.g. "GNIA_Flashlight". The identity
	 *  AGNCharacter::ControlLegend() already uses. */
	FName ActionName;

	/** The verb in both languages, from the legend. */
	FString VerbEn;
	FString VerbRu;

	/** The authored caps ("Ctrl", "W A S D / arrows") and their Russian form.
	 *  Shown whenever the key is still the authored one, so the screen reads
	 *  exactly like the legend it replaces. */
	FString DefaultCaps;
	FString DefaultCapsRu;

	/** The authored keys - the reset target and the set the conflict rules
	 *  treat as fixed for a verb that is not rebindable. */
	TArray<FKey> DefaultKeys;

	/** The keys in force now: DefaultKeys with the persisted override applied
	 *  to a single-key verb. */
	TArray<FKey> Keys;

	/** True when this verb can be changed by the player: exactly one authored
	 *  key, that key is a keyboard key, and the verb is not the menu key. */
	bool bRebindable = false;

	FKey GetPrimaryKey() const { return Keys.Num() > 0 ? Keys[0] : EKeys::Invalid; }

	bool IsCustomised() const
	{
		return bRebindable && Keys.Num() == 1 && DefaultKeys.Num() == 1
			&& !(Keys[0] == DefaultKeys[0]);
	}
};

/**
 * Owns the menu state machine, the real pause, the input-mode switch and the
 * binding of UGNGameUserSettings onto a settings screen. See the header block
 * for the reasoning and, in particular, for the access-specifier HISTORY that
 * used to keep the audio rows out — it is closed, and the two volume rows ship.
 */
UCLASS(BlueprintType)
class GRANDPANIGHT_API UGNMenuSystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	// ---------------------------------------------------------------------
	// USubsystem
	// ---------------------------------------------------------------------

	/** A dedicated server has no viewport, no input and no player, so a menu
	 *  there is a second copy of a thing nobody can see. Skipping it also keeps
	 *  the subsystem off the object a replication test would otherwise have to
	 *  account for. */
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;

	/** Arms the world-initialisation hook that retries a pending input-mode and
	 *  pause request across a PIE start or a travel, while there is no
	 *  PlayerController to apply it to. */
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	/** Unarms both the world hook and the retry ticker, and drops the widget
	 *  reference. A subsystem that survives its own teardown is a crash in a
	 *  commandlet. */
	virtual void Deinitialize() override;

	// ---------------------------------------------------------------------
	// Lookup
	// ---------------------------------------------------------------------

	/**
	 * The menu system for the game instance that owns WorldContextObject.
	 *
	 * ⛔ NULL-SAFE ON PURPOSE, and this is the function a widget binds.
	 * GetWorldFromContextObject can return null (a widget in the asset editor, a
	 *  commandlet, an editor-preview world), and GetSubsystem can return null
	 * (Subsystem.h:50-52 requires exactly this null check for any subsystem
	 * whose ShouldCreateSubsystem can return false). A UMG node that
	 *  dereferences null takes the whole game with it; returning null shows an
	 *  empty panel.
	 *
	 * The WorldContext meta is what makes this callable from a Widget Blueprint
	 * without a hand-written GetGameInstance hop, and what lets the engine pass
	 * the right world in a PIE world. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu", meta = (WorldContext = "WorldContextObject"))
	static UGNMenuSystem* GetMenuSystem(const UObject* WorldContextObject);

	// ---------------------------------------------------------------------
	// Where PLAY and ABANDON NIGHT go
	// ---------------------------------------------------------------------

	/**
	 * The map both PLAY and ABANDON NIGHT travel to.
	 *
	 * ⛔ THIS IS NOT GUESSED AND IT IS NOT READ FROM ENGINE SETTINGS.
	 * UGameMapsSettings lives in the EngineSettings module, which is NOT a
	 * dependency of GrandpaNight (GrandpaNight.Build.cs:12-30), and reading the
	 * project's own default map would mean an INI the game owns instead of a
	 * fact this class can be sure of. So the name is supplied by the lane that
	 * owns level selection, and until it does, PLAY and ABANDON NIGHT refuse
	 * with a [GNLog] line and a BlueprintImplementableEvent rather than
	 * travelling somewhere arbitrary. See Research/menu_system_plan_2026-09-29.md
	 * §7 — this is the one value a menu cannot invent, and a menu that invents it
	 * is a menu that launches the wrong level.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void SetDestinationLevelName(FName InLevelName);

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	FName GetDestinationLevelName() const { return DestinationLevelName; }

	// ---------------------------------------------------------------------
	// Screen control
	// ---------------------------------------------------------------------

	/** Title / PLAY / SETTINGS / CREDITS / QUIT. Idempotent, and safe before
	 *  any PlayerController exists. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void OpenMainMenu();

	/** RESUME / SETTINGS / ABANDON NIGHT. Refused while a night already has a
	 *  result — a win or a death screen owns that frame, and a pause over it
	 *  would freeze the presentation it exists to end. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void OpenPauseMenu();

	/** The settings screen. Records which menu it came from, so BackFromSettings
	 *  returns there rather than dropping the player out of a menu entirely. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void OpenSettings();

	/** The controls rebind screen, one level under Settings. Refused unless the
	 *  settings screen is actually up: its only entry point is a row there, and
	 *  opening it from a pause screen would strand BackOnControls with no
	 *  settings origin to return through. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void OpenControls();

	/** The credits page. Refused unless the MAIN MENU is actually up: its only
	 *  entry point is a row there, and BackFromCredits returns to the main menu
	 *  unconditionally - an entry from the pause screen would make Back land on
	 *  a page the player never opened this one from, which is the stranding
	 *  OpenControls' guard exists to prevent, arriving from the other side. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void OpenCredits();

	/** THE END-OF-NIGHT SCREEN, and the ONLY screen control here that ignores
	 *  GetPauseBlocker on purpose.
	 *
	 *  ⛔ It has to, and this is the defect it closes: the night's result is
	 *  recorded first (ResolveWin / ResolveLose latch bNightOver), so by the time
	 *  anything wants to show the player what happened, GetPauseBlocker answers
	 *  NightAlreadyOver and OpenPauseMenu refuses. Before this function existed
	 *  a dead player sat in front of a black screen with NO reachable UI at all -
	 *  not even Abandon Night, which refuses on the same answer. A soft-lock is
	 *  exactly what that comment at GetPauseBlocker:1590-1592 describes as the
	 *  thing this screen exists to prevent; the screen itself was never written.
	 *
	 *  It does NOT pause. The night is over, so there is nothing to protect the
	 *  world from, and the two presentations that run at this instant - the death
	 *  fade on the PlayerCameraManager and the dawn beat - are driven by the
	 *  world tick. Pausing would freeze them mid-transition, which is the exact
	 *  failure the blocker's comment warns about, arrived at from the other side.
	 *  On death the pawn cannot walk anyway: AGNCharacter::TriggerDeath calls
	 *  DisableInput (GNCharacter.cpp:2335).
	 *
	 *  Idempotent, and TOTAL: a second call with the same result is a no-op, and
	 *  a second call with a DIFFERENT result is REFUSED rather than drawn. The
	 *  recorded outcome is what the page says, so letting a later call overwrite
	 *  it would leave GetNightResult() disagreeing with the sentence on screen -
	 *  and the night can only end once, because ResolveWin and ResolveLose both
	 *  latch bNightOver (GrandpaNightGameMode.cpp:2935-2937, reached from :2193
	 *  and :2219), so a conflicting
	 *  call is a bug upstream and is logged as one.
	 *
	 *  There is deliberately NO "already left" latch. Returning to the front end
	 *  closes the screen, and a later call would reopen it. Nothing can make
	 *  that call - FinishNight is the only caller and it runs once per night -
	 *  but this sentence is here so the next reader does not assume a guard
	 *  exists that does not. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void OpenNightResult(EGNMenuResult Result);

	/** Which result the screen is showing. None unless OpenNightResult ran. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	EGNMenuResult GetNightResult() const { return NightResult; }

	/** Closes whichever screen is up: restores game-only input, unpauses, and
	 *  fires OnMenuHidden. Refuses when nothing is open. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void CloseMenu();

	/** Back out of settings to the menu it was opened from: the pause menu, or
	 *  the main menu. ⛔ NOT the same as CloseMenu for a main-menu origin - a
	 *  close unpauses into the night, because the main menu is presented over
	 *  the running level rather than standing in for a front-end map. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void BackFromSettings();

	/** Back out of the controls screen to the settings page that opened it.
	 *  Cancels any capture in progress first - a hidden capture still armed
	 *  would eat the next keypress on the settings page. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void BackFromControls();

	/** Back out of the credits page to the main menu - via OpenMainMenu(), NOT
	 *  CloseMenu(), for the measured w72 reason BackFromSettings documents at
	 *  length: the front end is layered over the running night, so closing this
	 *  page would unpause into the night instead of returning to the front end. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void BackFromCredits();

	/**
	 * THE ESCAPE POLICY, in one place. What the menu key does depends on which
	 * screen is up, and until this existed the policy was "close whatever is
	 * open" — so Esc on the settings page dismissed the whole menu and started
	 * or resumed the night instead of going back, and Esc on the front end was
	 * an undocumented Play shortcut.
	 *
	 * The policy, and there is deliberately no second copy of it:
	 *   * Closed        → OpenPauseMenu() (its own refusals are logged there).
	 *   * Settings      → BackFromSettings(): pause origin → PauseMenu,
	 *                     main-menu origin → MainMenu. NOT CloseMenu: Esc on a
	 *                     settings page is "go back", and closing unpauses into
	 *                     the night (the measured w72 defect that BackFromSettings
	 *                     exists for).
	 *   * Credits       → BackFromCredits(): MainMenu, for the same reason and by
	 *                     the same call. Credits has one origin by construction.
	 *   * PauseMenu     → CloseMenu(): resume the night.
	 *   * MainMenu      → CloseMenu(), documented rather than changed. On this
	 *                     build the front end is layered OVER the running night
	 *                     (GrandpaNightGameMode's PresentMainMenu), so closing
	 *                     the front end starts the night — the same outcome as
	 *                     Play's already-started branch. It is NOT routed
	 *                     through ConfirmPlay() on purpose: when no night has
	 *                     started, ConfirmPlay travels to the destination level,
	 *                     and Esc must never travel.
	 *   * NightResult   → inert. The result page requires a choice, it is the
	 *                     one UIOnly screen, and a dismiss would leave a finished
	 *                     night with no reachable row.
	 *
	 * A caller that already knows which verb it means (a row click, a Blueprint
	 * button) should call the specific function; this is for the ONE key that
	 * has no row behind it.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void ToggleMenuFromEscape();

	/** The one call a UMG button makes. Every refusal inside is logged, so a
	 *  button that does nothing is never silent. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void TriggerAction(EGNMenuAction Action);

	// ---------------------------------------------------------------------
	// The three confirmations, separated from TriggerAction so a caller that
	// already knows the context does not have to go through the dispatcher
	// ---------------------------------------------------------------------

	/** Leave the menu and start the night. Refuses with no destination name.
	 *
	 *  ⚠ THIS TRAVELS TO DestinationLevelName, and that is only correct when
	 *  there is no night running yet. When the world already started one - which
	 *  is this project's arrangement, because UI_SPEC.md:304 sanctioned "a
	 *  widget added to an empty default map, OR LAYERED OVER THE FIRST LEVEL'S
	 *  BeginPlay" and this build took the second option - travelling to the
	 *  current level reloads it, re-runs BeginPlay, presents the menu again, and
	 *  the player can press Play forever without entering the night.
	 *
	 *  SetNightAlreadyStarted is what tells the two cases apart. Without it the
	 *  only way to know is to look at whether the world is a night in progress,
	 *  and the only code that knows that is the game mode that started it. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void ConfirmPlay();

	/**
	 * Tell this subsystem that the world it lives in has ALREADY begun a night -
	 * character spawned, threat placed, clock running.
	 *
	 * Set by AGrandpaNightGameMode immediately before it presents the menu, and
	 * set to false by nothing, because a game instance outlives a level: a second
	 * night legitimately has a fresh game mode that sets it again.
	 *
	 * The effect is that Play CLOSES THE MENU and leaves the running night
	 * alone, rather than reloading the level the player is standing in. This is
	 * the difference between a Play button and a Play button that traps you.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void SetNightAlreadyStarted(bool bInStarted) { bNightAlreadyStarted = bInStarted; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	bool HasNightAlreadyStarted() const { return bNightAlreadyStarted; }

	/** Give up the current night and travel to the destination map. Unpauses
	 *  first, because a travel while paused is a travel the loading screen
	 *  cannot animate. Refuses when the night has no GameMode, or no
	 *  destination. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void ConfirmAbandonNight();

	/** The result screen's way out: travel to the destination map after the
	 *  night has already recorded a result.
	 *
	 *  Same travel as ConfirmAbandonNight, different blocker answer - see
	 *  GetAbandonBlocker's bAllowFinishedNight. Separate function rather than a
	 *  parameter on ConfirmAbandonNight because a Blueprint row binds to one
	 *  zero-argument callable, and a row that has to pass "true" through a
	 *  K2Node is a row that will one day pass false. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void ConfirmReturnToMenu();

	/** Quit the game. Goes through the platform's own request, which is what
	 *  honours a console's close button and the engine's own save-on-exit. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void ConfirmQuit();

	// ---------------------------------------------------------------------
	// The nits calibration screen, which already exists
	// ---------------------------------------------------------------------

	/** The widget class to instantiate for the calibration screen. NULL until a
	 *  lane sets it, and OpenNitsCalibration refuses without it. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void SetCalibrationWidgetClass(TSubclassOf<UGNNitCalibrationWidget> InClass);

	/**
	 * Opens the project's existing UGNNitCalibrationWidget over the settings
	 * screen and calls its BeginCalibration().
	 *
	 * ⚠ The widget is NOT a menu screen and is deliberately not in EGNMenuScreen:
	 * it is a modal leaf, it has no menu state of its own, and adding it to the
	 * screen enum would give it a CloseMenu() path that has nothing to close.
	 * It inherits the pause and the mouse-visible input mode the settings screen
	 * already set, which is why it can never let the night run.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	bool OpenNitsCalibration();

	/** Cancels the calibration, which restores its own snapshot exactly
	 *  (GNNitCalibration.h:591-593, :625-634), and drops the widget. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	void CloseNitsCalibration();

	// ---------------------------------------------------------------------
	// Presentation. See the header block on why there is no UMG here.
	// ---------------------------------------------------------------------

	/**
	 * Hands this class the widget for the current screen: adds it to the
	 * viewport, derives its VISIBILITY and its PAGE from ActiveScreen exactly
	 * as SetScreen does, and re-applies the input mode so the new widget is
	 * what gets keyboard focus.
	 *
	 * ⛔ Visibility and page are derived HERE rather than assumed from the
	 * caller. Presenting while the screen is Closed now leaves the widget
	 * collapsed (a visible menu with no cursor and no click events is worse
	 * than an honest nothing), and presenting while a screen is up pages the
	 * widget to that screen instead of showing whichever page was last drawn.
	 *
	 * @param InWidget  the widget to present. NULL detaches whatever is up.
	 * @param ZOrder    viewport Z order. 100 by default, above a HUD, and a
	 *                  parameter rather than a constant so a death card can
	 *                  come later without a C++ edit.
	 * @return true when a widget is presented and in the viewport right now.
	 *         false for a NULL request and for an add that did not land — a
	 *         headless run and a detached menu are the same answer here, and
	 *         both are honest.
	 *
	 * Not a BlueprintImplementableEvent on purpose: a BI cannot take an argument
	 * it has to store, and the widget is state this class must own so that GC
	 * keeps it alive and CloseMenu can remove it.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu")
	bool PresentScreen(UUserWidget* InWidget, int32 ZOrder = 100);

	/** The widget currently presented, or null. UPROPERTY, so the garbage
	 *  collector keeps it alive between PresentScreen and the next one. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	UUserWidget* GetPresentedWidget() const { return PresentedWidget; }

	// ---------------------------------------------------------------------
	// State
	// ---------------------------------------------------------------------

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	EGNMenuScreen GetActiveScreen() const { return ActiveScreen; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	bool IsMenuOpen() const { return ActiveScreen != EGNMenuScreen::Closed; }

	/** True when the screen that is up must take input AWAY from the game rather
	 *  than share it, i.e. ApplyInputMode should seat FInputModeUIOnly.
	 *
	 *  Exactly one screen qualifies: the end-of-night result. Every other screen
	 *  here arrives over a paused world, where GameAndUI cannot leak input to
	 *  anything. The result screen does not pause (SetScreen's NightResult arm)
	 *  and on a win nothing disables the pawn, so sharing input there means the
	 *  mouse turns the camera and WASD walks the park behind the page.
	 *
	 *  A named predicate rather than an inline comparison, for the reason this
	 *  file keeps repeating: the rule is then testable without a
	 *  PlayerController. The test proves it is not always-true by asking two
	 *  other screens the same question - the main menu and the settings page -
	 *  and NOT the pause menu, because OpenPauseMenu refuses in the standalone
	 *  fixture world the tests use (GetPauseBlocker answers NotANightLevel), so
	 *  a pause-menu control there would be a test of the fixture. */
	bool WantsUiOnlyInput() const { return ActiveScreen == EGNMenuScreen::NightResult; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	bool IsNitsCalibrationOpen() const { return CalibrationWidget != nullptr; }

	/** True while the requested pause/input state has not been applied yet.
	 *  A UI can show "waiting" instead of pretending the world is already
	 *  stopped.
	 *
	 *  ⚠ THE NAME IS NARROWER THAN THE FACT, and the old comment here said it
	 *  was only "no PlayerController yet". bStatePending is set in TWO cases:
	 *  (a) there is no local PlayerController to apply through at all, and
	 *  (b) a controller exists but the pause did not take or was not observed
	 *  to have taken (TryApplyPendingState's verify step). A UI keyed on this
	 *  predicate must therefore not claim the controller is missing — the
	 *  timeout line carries the actual last failure instead. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	bool IsAwaitingPlayerControl() const { return bStatePending; }

	/** Whether the world is actually paused right now, as the engine reports
	 *  it. False when there is no world. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	bool IsWorldPaused() const;

	/** Whether OpenPauseMenu would be accepted, and why not. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	EGNMenuBlocker GetPauseBlocker() const;

	/** Whether ConfirmAbandonNight would be accepted, and why not.
	 *
	 *  bAllowFinishedNight is what separates the pause menu's ABANDON NIGHT from
	 *  the result screen's RETURN TO MENU. Abandoning a night that already has a
	 *  result is nonsense (there is nothing left to abandon, and the result is
	 *  already recorded) so the pause menu keeps the refusal. LEAVING a finished
	 *  night is the only thing there is to do, so the result screen passes true
	 *  and the night-over answer stops being a prohibition. Every other blocker
	 *  still applies to both - no destination level is still no destination
	 *  level, and a travel with nowhere to go is the bug this predicate exists
	 *  to prevent. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	EGNMenuBlocker GetAbandonBlocker(bool bAllowFinishedNight = false) const;

	// ---------------------------------------------------------------------
	// Settings binding. Every value is read from and written to
	// UGNGameUserSettings / UGameUserSettings; none is cached here.
	// ---------------------------------------------------------------------

	/** The rows a settings screen should draw, in a sensible reading order.
	 *  Data, so the screen logic never has to know the list. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	TArray<EGNSettingKind> GetDiscreteSettingRows() const;

	/** Resolve one row: options, selected, availability. Never asserts, never
	 *  null-derefs: a missing settings object yields an empty, unselectable row
	 *  rather than a crash, because this is called from widget construction. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	FGNSettingsRow DescribeSetting(EGNSettingKind Kind) const;

	/** Apply one option.
	 *
	 *  @return true when the value was written AND the apply pass ran. false on
	 *          a bad index, an unavailable option, a missing settings object, or
	 *          an apply the settings class reported as not taking effect — and
	 *          in every one of those cases there is a [GNLog] line, so a toggle
	 *          that visibly does nothing is always diagnosable.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Graphics")
	bool SelectSetting(EGNSettingKind Kind, int32 OptionIndex);

	/** The scalar rows, same contract as the discrete list. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	TArray<EGNScalarKind> GetScalarSettingRows() const;

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	FGNScalarSetting DescribeScalar(EGNScalarKind Kind) const;

	/** True for the scalar rows that are HDR-OUTPUT numbers, i.e. the ones that
	 *  are (correctly) greyed on an SDR display. Static and public so the gate
	 *  can be asserted without a world: the failure it prevents — a volume
	 *  slider that cannot be moved on the build a player has — is invisible to
	 *  every other test because a greyed row still renders. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	static bool IsHDROnlyScalar(EGNScalarKind Kind);

	/** Write a scalar, clamped into the settings class's own bounds, then
	 *  apply. Returns false when the value was not finite — a NaN reaching a
	 *  clamp becomes the TOP of the range in 5.8 (UnrealMathUtility.h:594 with
	 *  GenericPlatformMath.h:949-971), which is the failure mode
	 *  GNNitCalibration.h:129-174 exists to remove. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Graphics")
	bool SetScalar(EGNScalarKind Kind, float Value);

	/** The full, single apply path. UGameUserSettings::ApplySettings reaches
	 *  ApplyNonResolutionSettings(), which is UGNGameUserSettings' own override
	 *  (GNGameUserSettings.cpp:1810-1844) and therefore carries graphics, frame
	 *  generation, audio loudness, audio tier and HDR in ONE pass.
	 *
	 *  Command-line overrides are deliberately NOT honoured (the argument is
	 *  false): a menu choice is the player's most recent statement of intent
	 *  and must not lose to a -dpcvars= line they typed once. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Graphics")
	void ApplyAndSaveSettings();

	/** What the last apply could not confirm, in the settings class's own words.
	 *  Empty after a clean apply. This is the one line a settings screen needs
	 *  for "requested but not applied" (UI_SPEC.md §6.9). */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	TArray<FString> GetUnappliedSettingNames() const;

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	bool DidLastApplyTakeEffect() const;

	// ---------------------------------------------------------------------
	// Controls rebind
	//
	// THE MECHANISM, stated once. Enhanced Input's own user-settings registry
	// cannot rebind this project's actions (they are runtime C++ objects with no
	// player-mappable metadata; see UGNGameUserSettings::InputRebinds for the
	// engine citations), so this layer persists the player's choices in
	// UGNGameUserSettings and applies them to the LIVE mapping context with the
	// public mutation API: UInputMappingContext::GetMapping(Index) returns a
	// mutable FEnhancedActionKeyMapping&, and
	// IEnhancedInputSubsystemInterface::RequestRebuildControlMappings is the
	// sanctioned rebuild call. Nothing here writes a key by hand or fabricates
	// an API.
	// ---------------------------------------------------------------------

	/** The controls screen's rows, in the legend's reading order: every verb,
	 *  including the three that cannot be rebound, so the screen still teaches
	 *  the fixed keys.
	 *
	 *  Plain C++ rather than a UFUNCTION because FGNVerbBinding is a view type,
	 *  not a reflected one. A widget reads this and owns the copy. */
	TArray<FGNVerbBinding> GetVerbBindings() const;

	/** Arm the key-capture flow for one verb. Refused when the controls screen
	 *  is not up, when the verb is not in the table, or when it is displayed
	 *  but fixed. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Input")
	bool BeginRebind(FName ActionName);

	/** Disarm the capture flow without changing anything. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Input")
	void CancelRebind();

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Input")
	bool IsRebindCaptureActive() const { return !RebindCaptureAction.IsNone(); }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Input")
	FName GetRebindCaptureAction() const { return RebindCaptureAction; }

	/** Consume one captured key. Applies it, exchanges keys with another
	 *  rebindable verb when it already owns one, refuses reserved/in-use/
	 *  non-keyboard input, persists the result and re-applies it to the live
	 *  mapping context. Logs one [GNLog] line per outcome. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Input")
	EGN_RebindResult CaptureRebindKey(FKey Key);

	/** Drop every persisted remap and re-apply the authored defaults. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Input")
	bool ResetRebinds();

#if WITH_DEV_AUTOMATION_TESTS
	/** The capture and reset paths WITHOUT the SaveSettings call.
	 *
	 *  A test that drives CaptureRebindKey as-is would rewrite the operator's real
	 *  GameUserSettings.ini - SaveSettings persists every property in memory, not
	 *  just the one being tested - and ResetRebinds would erase rebinds a player
	 *  on this machine had actually configured. Both are unacceptable side effects
	 *  for a suite that runs on a developer's own machine, so the persistence is
	 *  parameterised: the shipping entry points pass true, these pass false, and
	 *  every OTHER line of the two functions is the same code. The save leg itself
	 *  is then the only untested line, and it is one call.
	 *
	 *  Guarded by WITH_DEV_AUTOMATION_TESTS so a Shipping build never sees the
	 *  symbols, the same contract Tests/GNTestAccessors.h documents. */
	EGN_RebindResult CaptureRebindKeyForAutomation(FKey Key)
	{
		return CaptureRebindKeyInternal(Key, /*bPersist*/ false);
	}

	bool ResetRebindsForAutomation()
	{
		return ResetRebindsInternal(/*bPersist*/ false);
	}
#endif

	/** Write the current remaps into the live pawn's mapping context and request
	 *  a rebuild through UEnhancedInputLibrary::RequestRebuildControlMappings-
	 *  UsingContext. Idempotent; returns true only when at least one mapping key
	 *  actually changed, so "false" means "nothing to do" or "no pawn yet" and
	 *  never "the player's remap was silently dropped". Called at world
	 *  initialisation, when the main menu / settings / controls screens open,
	 *  and after every capture/reset. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Menu|Input")
	bool ApplyInputRebinds();

	/** THE PURE RULE. Mutates InOutBindings only when the result is Applied or
	 *  Swapped, and returns what it did. Static and world-free so the conflict
	 *  matrix is testable without a pawn, a settings file or a render. */
	static EGN_RebindResult EvaluateRebind(TArray<FGNVerbBinding>& InOutBindings,
		FName ActionName, FKey Key);

	/** Write every rebindable verb's primary key into a mapping context.
	 *  Returns the number of mappings whose key changed. Preserves the mapping's
	 *  own Triggers and Modifiers by editing the mapping in place rather than
	 *  unmapping and re-mapping it - a re-map would drop the movement swizzles
	 *  and negations AGNCharacter builds for W/S/A/D. */
	static int32 ApplyRebindsToMappingContext(UInputMappingContext& Context,
		const TArray<FGNVerbBinding>& Bindings);

	/** A key this screen will accept: a real keyboard key. Mouse buttons and
	 *  axes are excluded (a click on the row itself would capture the left mouse
	 *  button), and so is anything the key registry does not know. */
	static bool IsKeyboardRebindKey(FKey Key);

	/** Pack/unpack a resolution for the TArray<int32> option list. X * 10000 + Y
	 *  fits int32 for any real mode (3840 * 10000 = 38,400,000). The packing is
	 *  public because a UI list has to be able to read the row it was handed. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	static int32 GetResolutionValue(FIntPoint Resolution);

	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu|Graphics")
	static FIntPoint GetResolutionForValue(int32 Value);

	// ---------------------------------------------------------------------
	// The UMG seams. One per screen, so a later lane attaches visuals without
	// editing this file. All of them are optional: an unimplemented event is a
	// no-op and the state machine still runs, which is why a menu with no UMG
	// yet is a menu that is invisible but correct rather than broken.
	// ---------------------------------------------------------------------

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnMainMenuShown();

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnPauseMenuShown();

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnSettingsShown();

	/** The controls rebind screen came up. Its own seam for the same reason
	 *  every screen has one: a Blueprint that showed a settings layout would
	 *  draw a scroll box where the capture flow needs a row list. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnControlsShown();

	/** The credits page came up. Its own seam for the same reason every screen
	 *  has one: a Blueprint that showed a settings layout would draw a scroll
	 *  box and a row list over a page whose content is one block of text and a
	 *  Back row. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnCreditsShown();

	/** The end-of-night screen came up, and which way the night ended. Its own
	 *  seam rather than a reuse of OnPauseMenuShown: a Blueprint that shows a
	 *  pause layout would draw RESUME over a night that cannot be resumed. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnNightResultShown(EGNMenuResult Result);

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnMenuHidden();

	/** A request was refused. The reason is in the [GNLog] line, not here, for
	 *  the same reason FGNSettingsRow::Label is empty.
	 *
	 *  ⛔ CONST IS LOAD-BEARING, and it is not decoration. This event reports to
	 *  the Blueprint layer and mutates nothing in this object, so it is a
	 *  logically const operation. LogRefusal is const (:1057) because it is
	 *  called from DescribeSetting and DescribeScalar, which MUST stay const
	 *  because they are BlueprintPure queries. If this event were non-const,
	 *  the whole chain would have to lose const to fire a notification, which
	 *  is backwards: a refusal has to be reportable from a pure query. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnActionRefused(EGNMenuAction RefusedAction) const;

	/** A widget was put on screen. Fires even for the null widget, so a
	 *  Blueprint can run its own "nothing is presented" state.
	 *
	 *  ⛔ The parameter is InWidget, NOT PresentedWidget, and the name is load-
	 *  bearing. UHT copies the declared parameter name verbatim into the
	 *  generated definition (GNMenuSystem.gen.cpp:2917), so a parameter named
	 *  PresentedWidget shadows the private state member of the same name (:1143)
	 *  INSIDE generated code that this file cannot annotate, which MSVC rejects
	 *  with C4458. InWidget is also this class's own convention for an inbound
	 *  argument (see PresentScreen at :778). Renaming a BlueprintImplementableEvent
	 *  parameter is invisible to Blueprint: a graph binds by position and type,
	 *  not by parameter name. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Menu")
	void OnScreenPresented(UUserWidget* InWidget);

private:
	// ---------------------------------------------------------------------
	// Resolution helpers. Every one of these can legitimately come back null:
	// there is no PlayerController in a commandlet, in the editor's thumbnail,
	// or in the frame between a travel and the next one.
	// ---------------------------------------------------------------------

	UWorld* ResolveWorld() const;
	/** The shared bodies of CaptureRebindKey / ResetRebinds, parameterised on the
	 *  one line a test must not run - Settings->SaveSettings(). See the
	 *  WITH_DEV_AUTOMATION_TESTS block above for why. */
	EGN_RebindResult CaptureRebindKeyInternal(FKey Key, bool bPersist);
	bool ResetRebindsInternal(bool bPersist);

	APlayerController* ResolveLocalPlayerController() const;
	AGrandpaNightGameMode* ResolveNightGameMode() const;
	UGNGameUserSettings* ResolveSettings() const;

	/** The one travel out of a night. Both public exits - ConfirmAbandonNight
	 *  and ConfirmReturnToMenu - are this function with a different answer to
	 *  "is a finished night a reason to refuse". Kept in one place because the
	 *  two must unpause, close and travel in the same order: a copy that got
	 *  the order wrong would travel from a paused world and freeze the loading
	 *  screen, which is the bug the comment at ConfirmAbandonNight describes. */
	void LeaveNight(EGNMenuAction Action, bool bAllowFinishedNight);

	/** The single writer of ActiveScreen, bPauseRequested and the dirty flags.
	 *  Split out so the four public screen calls cannot disagree about the
	 *  pause, which is the one piece of state a player would notice. */
	void SetScreen(EGNMenuScreen NewScreen);

	/** Asks for the pause, and applies it if there is a controller. */
	void RequestPause(bool bShouldBePaused);

	/** Swaps the input mode to match the current screen. Only ever called from
	 *  TryApplyPendingState, and only when bInputModeDirty is set, because
	 *  re-applying an input mode re-seats keyboard focus and doing it every
	 *  frame would eat the keypress that opened the menu. */
	void ApplyInputMode(APlayerController& PC);

	/** One attempt at the deferred state: input mode, the pause request, and
	 *  the OBSERVED pause state. Returns true when all of them hold.
	 *
	 *  The input mode is applied INDEPENDENTLY of the pause outcome — an open
	 *  screen derives its input mode from being open — and the pause is
	 *  verified against PC->IsPaused() rather than trusted from SetPause's
	 *  return value, which is true even when the world did not pause. */
	bool TryApplyPendingState();

	/** One TryApplyPendingState attempt, then arm or disarm the retry ticker
	 *  accordingly. This block used to be written out at four call sites
	 *  (RequestPause, PresentScreen, OpenNitsCalibration, CloseNitsCalibration);
	 *  one arm fixed and three missed was a real divergence risk. */
	void ApplyPendingStateOrArm();

	/** Ticker body. Returns true to keep ticking. */
	bool TickPendingState(float DeltaSeconds);

	void ArmPendingStateTicker();
	void DisarmPendingStateTicker();

	/** Logs one refusal and fires OnActionRefused. Every refused path in this
	 *  class goes through here, because a refusal that only shows up as a
	 *  missing reaction is indistinguishable from a button that is not wired.
	 *
	 *  @param Action  the menu action the Blueprint is told about. None for a
	 *                 settings refusal, because a settings row is not a menu
	 *                 action and inventing one would be a lie the UI would
	 *                 have to guess around.
	 *  @param What    a stable, greppable token — an action name for a menu
	 *                 refusal, a row name for a settings refusal. Both are
	 *                 hand-rolled table entries rather than
	 *                 UEnum::GetValueAsString, for the reason the project
	 *                 already gives at GNThreat.cpp:26-37: a fixed string per
	 *                 value is what makes the log evidence stable across a UHT
	 *                 rename.
	 *  @param Reason  a fixed token, not prose. The log is machine evidence and
	 *                 the player-facing sentence belongs to the UI lane. */
	void LogRefusal(EGNMenuAction Action, const TCHAR* What, const TCHAR* Reason) const;

	// ---------------------------------------------------------------------
	// Settings binding internals
	// ---------------------------------------------------------------------

	/** Builds a row with no options and no selection, so every path returns the
	 *  same shape even when it fails. */
	FGNSettingsRow MakeEmptyRow(EGNSettingKind Kind) const;

	/** The one write path for a discrete row: bounds-check the option index
	 *  (HERE, not in the caller — this comment used to claim a check that only
	 *  SelectSetting performed, and the first statement below indexes the
	 *  array), call the settings class's setter, apply, save, and report. */
	bool CommitRow(const TCHAR* What, UGNGameUserSettings& Settings, const FGNSettingsRow& Row, int32 OptionIndex);

	/** Stable name per action and per screen, for the [GNLog] lines. */
	static const TCHAR* GNMenuActionName(EGNMenuAction Action);
	static const TCHAR* GNMenuScreenName(EGNMenuScreen Screen);
	static const TCHAR* GNSettingKindName(EGNSettingKind Kind);

	// ---------------------------------------------------------------------
	// State
	// ---------------------------------------------------------------------

	EGNMenuScreen ActiveScreen = EGNMenuScreen::Closed;

	/** How the night ended, for the result screen's copy. Lives here rather than
	 *  on the widget for the same reason the screen does: the subsystem is what
	 *  the game mode talks to, and a widget that guessed the outcome from the
	 *  game mode would be reading a second source. */
	EGNMenuResult NightResult = EGNMenuResult::None;

	/** The menu the settings screen was opened from, so BackFromSettings has
	 *  somewhere real to go. */
	EGNMenuScreen SettingsOriginScreen = EGNMenuScreen::Closed;

	/** Whether the world is supposed to be frozen right now. DERIVED from the
	 *  screen in SetScreen and set nowhere else, held as its own fact so a
	 *  screen change and a pause change cannot be written in two places and
	 *  drift.
	 *
	 *  ⛔ It is true for every screen EXCEPT two, and the exceptions are the
	 *  design: Closed (nothing is up) and NightResult (the night is over, and
	 *  the death fade and the dawn beat must keep ticking). This comment used
	 *  to say "exactly when a screen is up", which NightResult has never
	 *  obeyed. */
	bool bPauseRequested = false;

	/** Set when the requested state has not landed yet, so the retry loop keeps
	 *  trying. TWO cases, not one: (a) there is no local PlayerController to
	 *  apply through, and (b) a controller exists but the pause did not take or
	 *  was not observed to have taken. Cleared only when the input mode has
	 *  been applied AND PC->IsPaused() equals bPauseRequested. */
	bool bStatePending = false;

	/** The last reason TryApplyPendingState returned false, as a fixed token.
	 *  Carried into the timeout line so it names the failure that actually
	 *  happened instead of always blaming a missing controller — the old
	 *  timeout always said `no-local-player-controller-within-timeout` even
	 *  when a controller existed and the pause call was what refused. Every
	 *  token is a string literal, so the raw pointer is stable. Null until the
	 *  first failure. */
	const TCHAR* LastPendingFailureReason = nullptr;

	/** Input mode only needs re-applying when the SCREEN changed, not every
	 *  frame: re-applying resets which widget has keyboard focus, so doing it
	 *  unconditionally would eat a keypress a moment after the player pressed it. */
	bool bInputModeDirty = true;

	/** Seconds the retry loop has been running. Bounds the wait, so a session
	 *  that never gets a PlayerController logs once instead of spinning forever. */
	float PendingStateSeconds = 0.0f;

	FTSTicker::FDelegateHandle PendingTickerHandle;

	/** FWorldDelegates::OnPostWorldInitialization, so a PIE start or a travel
	 *  gets one immediate retry instead of waiting for the next tick. */
	FDelegateHandle WorldInitHandle;

	/** The widget on screen. A UPROPERTY because the garbage collector knows
	 *  nothing about a widget pointer this class happens to hold. No in-class
	 *  initialiser, matching the project's other TObjectPtr UPROPERTYs
	 *  (GrandpaNightGameMode.h:823-836) — TObjectPtr already default-constructs
	 *  to null, so the initialiser would be a second spelling of nothing. */
	UPROPERTY(Transient)
	TObjectPtr<UUserWidget> PresentedWidget;

	/** The calibration modal, same lifetime reasoning as PresentedWidget. */
	UPROPERTY(Transient)
	TObjectPtr<UGNNitCalibrationWidget> CalibrationWidget;

	UPROPERTY(Transient)
	TSubclassOf<UGNNitCalibrationWidget> CalibrationWidgetClass;

	FName DestinationLevelName = NAME_None;

	/** The verb whose key the next captured keypress belongs to, or None.
	 *
	 *  THE ONE PIECE OF STATE THE CAPTURE FLOW NEEDS, and it is deliberately
	 *  held here rather than in the widget: the widget can be rebuilt between
	 *  the click and the keypress (a page refresh does exactly that), and a
	 *  capture that lived on a row would be lost by its own rebuild. It is also
	 *  why the row asks the subsystem whether a capture is active instead of
	 *  owning a bool.
	 *
	 *  Cleared by BackFromControls, by CloseMenu through SetScreen's screen
	 *  change, and by the capture itself. Never persisted. */
	FName RebindCaptureAction = NAME_None;

	/**
	 * Whether the world this subsystem's menu sits in has already begun a night.
	 *
	 * A plain bool and not a UPROPERTY because it is a fact about the game mode's
	 * work, not a reference to it - the same reason the session state on
	 * UGNNitCalibrationWidget is a plain bool (GNNitCalibration.h:1073). It is
	 * deliberately NOT persisted and NOT config: a stale true here would turn
	 * every future Play into a no-op, which is a worse failure than the travel it
	 * prevents.
	 */
	bool bNightAlreadyStarted = false;
};
