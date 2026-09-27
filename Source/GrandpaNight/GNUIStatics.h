// Night with Grandpa — UMG glue (UBlueprintFunctionLibrary).
//
// WHY THIS FILE EXISTS. Research/ui_spec_2026-09-27.md is a buildable UMG
// spec whose whole premise is that a Widget Blueprint needs no C++ to read
// game state. That premise is only true if every value the HUD and the menus
// want already has a Blueprint-callable getter. Most do. Four did not, and
// they are exactly the four this file supplies:
//
//   * the flashlight battery       -> no data source exists at all
//   * the night clock as 0..1      -> exists, but only on the GameMode
//   * UI language strings          -> a UStringTable, not a voice line
//   * the controls list            -> must be read off the live IMC
//
// Two rules govern everything below.
//
// RULE 1 — A HUD MUST NEVER BE THE THING THAT CRASHES THE GAME. Every
// function here resolves its own world, pawn, subsystem and actor, and every
// one of those four can legitimately be absent: there is no player pawn in a
// commandlet, in the editor's thumbnail, during a level transition, or in the
// 1.2 s after a death before the map travels. Each function therefore
// null-guards the whole chain and returns a documented safe value. A crash in
// a BlueprintPure is unrecoverable and takes the night with it; a zero is not.
//
// RULE 2 — NOTHING HERE INVENTS GAME STATE. Where a value the UI wants has no
// backing variable in the gameplay code, this file returns a safe default and
// says so in a comment, and the spec files the missing getter under
// "NOT YET IMPLEMENTED". No fake accessor is added to AGNCharacter, and no
// faked value is returned pretending to be real.
//
// ⛔ AND THE ONE HARD PROHIBITION. Nothing in this file exposes
// EGNProximity, a distance-to-Grandpa number, a threat compass or any other
// "how close is he" readout. Research/UI_SPEC.md §1 rule 1 and
// GNSubtitleWidget.h:40-49 both state it independently: rendering proximity
// converts a LISTENING problem into a READING problem, and the listening
// problem is the game (GDD.md:40 — he hunts by sound, there is no health bar).
// GetThreatStateForHUD() below is therefore a DIAGNOSTIC-ONLY accessor for a
// developer overlay, explicitly named as such, and the spec lists "render the
// threat state in the shipping HUD" under DO NOT BUILD. The absence of
// IsProximityAvailable() from this class is a decision, not an oversight.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNGameTypes.h"
#include "GNUIStatics.generated.h"

/**
 * Read-only accessors for the UMG layer, plus the two live toggles the audio
 * tab needs. Every function is static and BlueprintPure unless it changes
 * something.
 */
UCLASS()
class GRANDPANIGHT_API UGNUIStatics : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	// ---------------------------------------------------------------------
	// HUD — state
	// ---------------------------------------------------------------------

	/**
	 * Flashlight charge, 0..1.
	 *
	 * ⛔ RETURNS 0.0f ALWAYS. There is no battery in this game yet.
	 *
	 * Verified, not assumed: `Select-String -Path Source\GrandpaNight\*.*,
	 * Source\GrandpaNight\Character\*.* -Pattern "Batter|Батаре"` returns ONE
	 * hit across the entire module, and it is a prose comment in
	 * GNSubtitleWidget.h:147, not code. AGNCharacter declares
	 * `bool bFlashlightOn` (GNCharacter.h:228),
	 * `float FlashlightIntensity = 26000.0f` (:165),
	 * `float FlashlightRange = 2400.0f` (:169) and
	 * `bool IsFlashlightOn() const` (:65-66) — and no charge, no drain rate,
	 * no pickup, no accessor. The only flashlight queries that exist are:
	 *     bool  IsFlashlightOn() const;              // GNCharacter.h:65
	 *     float GetFlashlightRange() const;           // GNCharacter.h:74
	 *     void  SetFlashlight(bool bOn);              // GNCharacter.h:111
	 * The design wants one — GDD.md:42 «Фонарь мигает при разряде (батарейки
	 * собираются по уровню)» and GDD.md:139 lists «батарея фонаря» as required
	 * UI — so this is a gameplay-lane gap, not a UI one.
	 *
	 * The 0.0f is a safe default, NOT a reading of "empty". A widget that
	 * wants to show a gauge must gate on IsBatteryDataAvailable() first, which
	 * is exactly what the spec's HUD section does: the gauge stays Collapsed
	 * until the variable exists, rather than showing a permanently dead
	 * battery. The required getter is filed in the spec's
	 * "NOT YET IMPLEMENTED" table as
	 * `AGNCharacter::GetFlashlightBatteryNormalized() const`.
	 *
	 * @param WorldContextObject Unused, kept so the signature matches every
	 *        other getter here and so the future real implementation does not
	 *        change the node's pins. Deliberately named, not defaulted: a
	 *        WorldContext pin that silently does nothing is worse than one
	 *        that is documented to do nothing.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|HUD", meta = (WorldContext = "WorldContextObject"))
	static float GetBatteryNormalized(const UObject* WorldContextObject);

	/**
	 * False until a battery variable actually exists.
	 *
	 * This is the function that makes the safe default above safe. A gauge
	 * widget should be `Collapsed` whenever this is false, so the player never
	 * sees an element that is wired to a placeholder. Hard-coded false, and
	 * deliberately not a cvar or a settings flag: there is nothing to be
	 * configurable about "the gameplay code has no battery".
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|HUD")
	static bool IsBatteryDataAvailable();

	/**
	 * Chase-sprint stamina, 0..1.
	 *
	 * Reads the one function that already exists and is already safe:
	 *     float AGNCharacter::GetStaminaNormalized() const;  // GNCharacter.h:95
	 * which is `BlueprintPure` and which itself returns 1.0f when the pool is
	 * zero-sized, so a designer setting SprintStaminaPool to 0 cannot hand the
	 * bar a NaN (GNCharacter.cpp:511-518).
	 *
	 * Also available as a PUSH, and the push should be preferred for a bar that
	 * is only on screen during a chase:
	 *     void OnStaminaChanged(float Normalized);  // GNCharacter.h:137
	 * quantised to 20 steps in Tick (GNCharacter.cpp:267-272). Polling this
	 * getter is for the case where the widget is already ticking anyway.
	 *
	 * @return the pawn's value; **1.0f** (full) when there is no pawn. Full,
	 *         not 0: an absent pawn means nothing is draining the pool, and a
	 *         0 would render as "you are exhausted", which is a gameplay
	 *         statement this function has no evidence for. 1.0f also matches
	 *         the zero-pool contract of the accessor above, so the value is
	 *         monotonic with it.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|HUD", meta = (WorldContext = "WorldContextObject"))
	static float GetStaminaNormalized(const UObject* WorldContextObject);

	/**
	 * Night progress, 0..1 — 0 at midnight, 1 at 6 AM. Drives the dawn clock.
	 *
	 * Reads:
	 *     float AGrandpaNightGameMode::GetNightProgress() const;  // GameMode.h:40
	 * which is `BlueprintPure` and which is literally
	 * `FMath::Clamp(CurrentGameHour / 6.0f, 0.0f, 1.0f)` (GameMode.cpp:120-123),
	 * so it is already clamped and already in the right space for a progress
	 * bar. The companion hour value is
	 *     float GetCurrentGameHour() const;  // GameMode.h:36
	 * (0..6, 0 = midnight) — the clock widget formats HH:MM from that one and
	 * must not use FText::AsNumber, which would localise and group the digits.
	 *
	 * ⚠ In Phase 1 the clock is atmosphere, not the win condition (GDD.md:44
	 * «фаза 1 — дойти до подъезда (любое время)»), so the widget renders it at
	 * reduced opacity there. That is a per-level widget parameter, not a branch
	 * in this function.
	 *
	 * @return 0.0f when there is no world, no GameMode, or the GameMode is not
	 *         AGrandpaNightGameMode. 0 is midnight, which is the truthful
	 *         reading of "the night has not started".
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|HUD", meta = (WorldContext = "WorldContextObject"))
	static float GetDawnProgress01(const UObject* WorldContextObject);

	/**
	 * The subtitle line for the current moment, in the current language.
	 *
	 * Reads:
	 *     FText UGNVoiceSubsystem::GetActiveSubtitle() const;  // GNVoiceSubsystem.h:109
	 * which is `BlueprintPure` and returns the text of the ACTIVE line in
	 * `ActiveLang` — the language of the line actually playing, not of the
	 * current setting (GNVoiceSubsystem.cpp:339-362).
	 *
	 * ⚠ Two things a caller must not do, both recorded in GNSubtitleWidget.h
	 * and both worth repeating at the call site:
	 *   1. Do NOT cache a duration or run a local timer to hide the text. RU
	 *      and EN are timed on separate timelines and the measured divergence
	 *      is up to 2.857 s (grandpa_04: 5.930 s RU vs 3.073 s EN).
	 *   2. Do NOT gate visibility on UGNVoiceSubsystem::IsPlaying()
	 *      (`ActiveAudio != nullptr`, GNVoiceSubsystem.h:106). During a
	 *      cutscene the line is playing and timed but there is no audio
	 *      component, so IsPlaying() is false exactly when a subtitle matters
	 *      most. An empty FText is the only reliable "nothing is playing".
	 *
	 * ⚠ This reads the SUBSYSTEM. `UGNSubtitleWidget` already renders this
	 * text in C++ and is the preferred presentation for subtitles. This getter
	 * exists for a HUD that wants the same string elsewhere — a death card
	 * quoting the last line, for instance. Do not build a second subtitle
	 * widget out of it; see the spec, which routes subtitles to
	 * `UGNSubtitleWidget` only.
	 *
	 * @return FText::GetEmpty() when there is no world, no subsystem, or no
	 *         active line. Empty is the widget's own hide condition, so the
	 *         failure mode is an invisible line rather than an empty box.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|HUD", meta = (WorldContext = "WorldContextObject"))
	static FText GetCurrentSubtitleText(const UObject* WorldContextObject);

	// ---------------------------------------------------------------------
	// HUD — diagnostics. NOT the player-facing HUD. See the header note.
	// ---------------------------------------------------------------------

	/**
	 * Grandpa's state-machine state. ⛔ DEVELOPER OVERLAY ONLY.
	 *
	 * Reads:
	 *     EGNThreatState AGNThreat::GetThreatState() const;  // GNThreat.h:157
	 *     bool           AGNThreat::IsThreatEnabled() const;  // GNThreat.h:160
	 * which are both `BlueprintPure`.
	 *
	 * There is NO public accessor for the threat actor itself.
	 * AGrandpaNightGameMode holds it as a `private` UPROPERTY with no getter
	 * (GrandpaNightGameMode.h:131-132), so this function does what the
	 * GameMode's own SpawnThreat() does when no placed BP is found: it walks
	 * the level for the first AGNThreat (GrandpaNightGameMode.cpp:43-45,
	 * `for (TActorIterator<AGNThreat> It(GetWorld()); It; ++It)`). The first
	 * one found is the right one, because the game spawns exactly one.
	 *
	 * ⛔ WHY THIS IS NOT A HUD ELEMENT. GDD.md:40 makes listening the core
	 * verb, and a visible "he is Stalking" label hands the player the
	 * antagonist's internal state for free. Research/UI_SPEC.md §1 rule 1 and
	 * GNSubtitleWidget.h:40-49 both forbid it; the spec puts a visible threat
	 * readout on the DO NOT BUILD list. Legitimate consumers: the
	 * `WBP_DevOverlay`, the log, and a PIE assertion that the state machine is
	 * actually advancing. If a future revision wants a threat indicator it must
	 * be a directional AUDIO cue, never a pixel.
	 *
	 * @return Wander when there is no world, no threat, or the threat is
	 *         disabled. **Pair it with IsThreatPresent()** — Wander is both
	 *         the idle state and the failure value, so the two must be read
	 *         together or "no Grandpa" is indistinguishable from "he is
	 *         idling".
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|Debug", meta = (WorldContext = "WorldContextObject"))
	static EGNThreatState GetThreatStateForHUD(const UObject* WorldContextObject);

	/**
	 * True when an enabled AGNThreat was found. The disambiguator for
	 * GetThreatStateForHUD()'s Wander default. See that function's note.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|Debug", meta = (WorldContext = "WorldContextObject"))
	static bool IsThreatPresent(const UObject* WorldContextObject);

	// ---------------------------------------------------------------------
	// Localization
	// ---------------------------------------------------------------------

	/**
	 * Points the localized-text lookup at a UStringTable asset.
	 *
	 * The table does not exist yet — see the spec's "NOT YET IMPLEMENTED"
	 * table, which files `ST_GNUI` under Content/GrandpaNight/UI/. It is a
	 * table id rather than a hardcoded asset reference so the UI lane can name
	 * the asset whatever it likes without a C++ edit, and so the default below
	 * is a documented expectation rather than a broken pointer.
	 *
	 * Pass NAME_None to go back to the default.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|UI|Localization")
	static void SetUIStringTableId(FName TableId);

	/** The id GetLocalizedText() will read. Defaults to "ST_GNUI". */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|Localization")
	static FName GetUIStringTableId();

	/**
	 * False when the table is not registered, so every lookup would miss.
	 *
	 * Checks the live registry rather than caching a boolean at startup,
	 * because the asset is loaded by the game mode and a startup check can
	 * easily run before it exists.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|Localization")
	static bool IsUIStringTableAvailable();

	/**
	 * Localized UI string by key, e.g. Key "Controls/GNIA_Move".
	 *
	 * The lookup is a real UStringTable read:
	 *     FText::FromStringTable(const FName InTableId, const FTextKey& InKey,
	 *                              EStringTableLoadingPolicy = FindOrLoad)
	 * (Core/Public/Internationalization/Text.h:510), after confirming the table
	 * is registered via
	 *     UStringTable* FStringTableRegistry::FindStringTableAsset(FName) const
	 * (Core/Public/Internationalization/StringTableRegistry.h:43).
	 *
	 * The registry is consulted first on purpose. FText::FromStringTable on a
	 * missing table logs an error and returns a display-name fallback, which
	 * in a shipping build means a menu full of the literal string
	 * "MISSING STRING TABLE 'ST_GNUI'" — a worse outcome than an empty row,
	 * and one that spams the log for every widget that ticks.
	 *
	 * ⚠ This is UI text localization, which is a DIFFERENT mechanism from the
	 * one the game already has. `UGNVoiceSubsystem::SetLanguage()` switches
	 * VOICE and its subtitles and persists to Saved/GNVoice.ini
	 * (GNVoiceSubsystem.cpp:177-180) — it does not switch widget text. The
	 * string table's active language is driven by the standard UE culture
	 * pipeline, so the spec's Localization section wires the two together
	 * explicitly. Do not assume SetLanguage() moves a menu label.
	 *
	 * @return FText::GetEmpty() for a None key, an unregistered table, or a
	 *         key the table does not contain. Empty, because an empty
	 *         TextBlock is invisible whereas a wrong string is a lie.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|Localization")
	static FText GetLocalizedText(FName Key);

	// ---------------------------------------------------------------------
	// Audio tab — the one live cvar toggle
	// ---------------------------------------------------------------------

	/**
	 * True when 3D audio (the panner) is on. Reads `au.AllowAudioSpatialization`.
	 *
	 * Research/rt_audio_3d_ue58_2026-09-27.md §3.1: the cvar is registered at
	 * Engine/Source/Runtime/Engine/Private/Audio.cpp:74-80 as an int32,
	 * default 1, ECVF_Default, with the help text "0: Disable, >0: Enable".
	 * The read point is `IsSpatializationCVarEnabled()` (Audio.cpp:184-187).
	 *
	 * ⚠ Honest scope: this is the PANNER, not reverb and not a room model.
	 * The label must say "3D Audio" and must not promise surround reverb.
	 *
	 * @return true when the cvar is missing. Failing OPEN matches the project's
	 *         own DLSS probe convention (GNGameUserSettings.h:312-317: "Fails
	 *         OPEN to false: a missing cvar means the feature is not there,
	 *         never a crash and never a false positive" — read there as
	 *         "fail to the safe value, and never claim a feature that is
	 *         absent"). Here the safe value is true, i.e. do not silently
	 *         disable a player's spatial audio because a lookup failed.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|Audio")
	static bool IsSpatializationEnabled();

	/**
	 * Flips 3D audio live. Writes `au.AllowAudioSpatialization` at
	 * ECVF_SetByGameSetting.
	 *
	 * ⛔ WHY IT IS SAFE TO CALL MID-GAME. Same research §3.1: the flag is
	 * re-polled on the audio thread every buffer —
	 *     else if (!OutChannelMap.Num() || (IsSpatializationCVarEnabled() != bPrevAllowedSpatializationSetting))
	 * (AudioMixerSource.cpp:2161 and :2311) — and the channel map is recomputed
	 * the moment it changes. No restart, no reinitialisation, no device
	 * teardown. That is the whole reason this row can be a plain toggle with no
	 * "relaunch to apply" warning.
	 *
	 * ECVF_SetByGameSetting (0x03) rather than ECVF_SetByConsole (0x10) on
	 * purpose: 0x03 is the engine's own convention for a user preference
	 * (UGameUserSettings uses it for VSync, frame-rate mode and HDR enable), it
	 * is weak enough that removing a shipped ini line restores the player's
	 * choice on relaunch, and it is strong enough to beat an sg.* scalability
	 * write at 0x02. Writing at console priority is what made
	 * `r.Lumen.HardwareRayTracing` self-locking in this project
	 * (Research/UI_SPEC.md §6.2) — the row looked dead forever.
	 *
	 * ⚠ NOT PERSISTED YET. There is no UPROPERTY(Config) for it on
	 * UGNGameUserSettings — the only Audio member on that class is
	 * `float MasterLoudnessDb` (GNGameUserSettings.h:706). So this value resets
	 * on relaunch until that field is added; the spec's "NOT YET IMPLEMENTED"
	 * table files it as `UGNGameUserSettings::bAllowAudioSpatialization`. The
	 * Settings row must say so rather than implying it is remembered.
	 *
	 * Fails soft: a missing cvar logs once at Warning and leaves 3D audio on.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|UI|Audio")
	static void SetSpatializationEnabled(bool bEnabled);

	// ---------------------------------------------------------------------
	// Controls tab
	// ---------------------------------------------------------------------

	/**
	 * The controls list, built from the LIVE input mapping context.
	 *
	 * ⛔ THIS IS NOT A STRING IN THE SOURCE. It reads the same
	 * UInputMappingContext that SetupPlayerInputComponent binds, so it cannot
	 * drift from the bindings the way a hardcoded "WASD / F / Ctrl" list does
	 * the moment someone edits a key. The read is:
	 *     const TArray<FEnhancedActionKeyMapping>& UInputMappingContext::GetMappings() const;
	 * (Plugins/EnhancedInput/Source/EnhancedInput/Public/InputMappingContext.h:219)
	 * and each mapping carries
	 *     TObjectPtr<const UInputAction> Action;  // EnhancedActionKeyMapping.h:94
	 *     FKey                            Key;    // EnhancedActionKeyMapping.h:98
	 *
	 * The key text comes from
	 *     FText FKey::GetDisplayName(bool bLongDisplayName = true) const;
	 * (InputCore/Classes/InputCoreTypes.h:198), which is already localized by
	 * the engine — so "Left Shift" arrives in the player's language without
	 * this file knowing any language.
	 *
	 * Actions that share a mapping (Move is WASD *and* the arrow cluster) are
	 * collapsed onto one line with the keys joined by " / ", in the order they
	 * were mapped. That order is deterministic because MapKey() appends
	 * (InputMappingContext.h:228) and InitializeInputBootstrap maps them in a
	 * fixed sequence (GNCharacter.cpp:168-187).
	 *
	 * Per-action labels are localized through GetLocalizedText() with the key
	 * "Controls/<ActionName>", e.g. "Controls/GNIA_Move". When the string
	 * table has no entry the function falls back to the action name with its
	 * "GNIA_" prefix stripped, so the tab is reviewable before the table
	 * exists instead of being blank.
	 *
	 * @return a newline-separated block, empty when there is no pawn or the
	 *         pawn has no mapping context. An absent mapping context is a real
	 *         case: a Blueprint subclass that assigns its own assets takes the
	 *         early-out at GNCharacter.cpp:146-149 and this reads whatever that
	 *         Blueprint assigned, including nothing.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|UI|Controls", meta = (WorldContext = "WorldContextObject"))
	static FText FormatControlsList(const UObject* WorldContextObject);
};
