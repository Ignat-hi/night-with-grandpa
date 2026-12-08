// Night with Grandpa — UMG glue implementation.
//
// Every function here is a null-guarded read. See GNUIStatics.h for the two
// rules this file exists to enforce and for the quoted accessor signatures;
// the short version is that a HUD is the worst possible place for a null
// dereference, because it is on screen for the whole night.
//
// Nothing in this file writes gameplay state. The one thing it writes is a
// console variable, and only after finding it.

#include "GNUIStatics.h"

#include "Character/GNCharacter.h"
#include "EnhancedActionKeyMapping.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GNThreat.h"
#include "GNVoiceSubsystem.h"
#include "GrandpaNightGameMode.h"
#include "HAL/IConsoleManager.h"
#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "Internationalization/StringTableRegistry.h"
#include "Kismet/GameplayStatics.h"

namespace GNUIStaticsPrivate
{
	/** The UI string table this library reads. Overridable so the UI lane can
	 *  name the asset whatever it likes; the default is a documented
	 *  expectation, not a reference to something that exists today. */
	FName GUIStringTableId = TEXT("ST_GNUI");

	/** The one cvar the Audio tab is allowed to write. Single definition, so
	 *  the reader and the writer cannot disagree about its name. */
	const TCHAR* const AllowAudioSpatializationCVar = TEXT("au.AllowAudioSpatialization");

	/**
	 * Resolves a world from any object with one — a widget, a player
	 * controller, an actor. Returns null instead of asserting, which is the
	 * entire point: GEngine is null in commandlet teardown, and a widget can
	 * legitimately tick with no world during a map travel.
	 */
	UWorld* ResolveWorld(const UObject* WorldContextObject)
	{
		if (!WorldContextObject || !GEngine)
		{
			return nullptr;
		}
		return GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull);
	}

	/** The player's pawn, but only if it is AGNCharacter. A different pawn
	 *  class (a cutscene pawn, a spectator) resolves to null here, and every
	 *  caller treats null as "no HUD data" rather than as a different actor. */
	AGNCharacter* ResolvePlayerCharacter(const UObject* WorldContextObject)
	{
		if (!WorldContextObject)
		{
			return nullptr;
		}
		// UGameplayStatics::GetPlayerCharacter(const UObject*, int32) — GameplayStatics.h:210
		return Cast<AGNCharacter>(UGameplayStatics::GetPlayerCharacter(WorldContextObject, 0));
	}

	/**
	 * The first enabled Grandpa in the level.
	 *
	 * AGrandpaNightGameMode keeps its threat in a `private` UPROPERTY with no
	 * getter (GrandpaNightGameMode.h:1210), so the walk below is the only
	 * route — and it is the same walk the GameMode itself performs when no
	 * placed BP_Threat was found (GrandpaNightGameMode.cpp:984-988). The game
	 * spawns exactly one AGNThreat, so the first enabled match is the right
	 * one. A disabled threat (IsThreatEnabled() false, which
	 * NotifyPlayerDied() sets) counts as absent, so a death overlay reads
	 * "no threat" rather than a state frozen at the moment of the kill.
	 */
	AGNThreat* FindEnabledThreat(const UObject* WorldContextObject)
	{
		UWorld* World = ResolveWorld(WorldContextObject);
		if (!World)
		{
			return nullptr;
		}

		for (TActorIterator<AGNThreat> It(World); It; ++It)
		{
			if (AGNThreat* Candidate = *It)
			{
				// AGNThreat::IsThreatEnabled() const — GNThreat.h:176
				if (Candidate->IsThreatEnabled())
				{
					return Candidate;
				}
			}
		}
		return nullptr;
	}

	/** Display label for one input action, with a readable fallback. */
	FText ResolveActionLabel(const FName ActionName)
	{
		const FText Localized = UGNUIStatics::GetLocalizedText(FName(*FString::Printf(
			TEXT("Controls/%s"), *ActionName.ToString())));

		if (!Localized.IsEmpty())
		{
			return Localized;
		}

		// No string-table entry yet. The action objects are named GNIA_* by
		// GNCharacter::InitializeInputBootstrap (GNCharacter.cpp:177-322);
		// strip the prefix rather than showing the programmer name, so the
		// Controls tab is reviewable before the table asset exists.
		FString Fallback = ActionName.ToString();
		Fallback.RemoveFromStart(TEXT("GNIA_"));
		return FText::AsCultureInvariant(Fallback);
	}
}

// ---------------------------------------------------------------------------
// HUD — state
// ---------------------------------------------------------------------------

float UGNUIStatics::GetBatteryNormalized(const UObject* WorldContextObject)
{
	const AGNCharacter* Character = GNUIStaticsPrivate::ResolvePlayerCharacter(WorldContextObject);
	if (!Character)
	{
		// Full, not empty, for the same reason as GetStaminaNormalized below:
		// an absent pawn means nothing is draining the cell. 1.0 also matches
		// AGNCharacter's own zero-capacity contract, so the two are monotonic.
		return 1.0f;
	}

	// AGNCharacter::GetFlashlightBatteryNormalized() const — GNCharacter.h:228-247,
	// BlueprintPure and zero-safe (a zero capacity returns 1.0, because nothing
	// is draining a battery that does not exist; GNCharacter.cpp:1938-1952).
	return Character->GetFlashlightBatteryNormalized();
}

bool UGNUIStatics::IsBatteryDataAvailable(const UObject* WorldContextObject)
{
	// Availability is a property of the pawn, not of the build: the gauge is
	// only meaningful while an AGNCharacter is alive to drain a cell. A
	// different pawn class resolves to null and hides the gauge.
	return GNUIStaticsPrivate::ResolvePlayerCharacter(WorldContextObject) != nullptr;
}

float UGNUIStatics::GetStaminaNormalized(const UObject* WorldContextObject)
{
	const AGNCharacter* Character = GNUIStaticsPrivate::ResolvePlayerCharacter(WorldContextObject);
	if (!Character)
	{
		// Full, not empty. An absent pawn means nothing is draining the pool,
		// and 0 would render as "exhausted" — a gameplay statement with no
		// evidence behind it. 1.0f also matches the accessor's own zero-pool
		// contract, so the two are monotonic.
		return 1.0f;
	}

	// AGNCharacter::GetStaminaNormalized() const — GNCharacter.h:567,
	// BlueprintPure, and already zero-safe on a zero-sized pool
	// (GNCharacter.cpp:1752-1761).
	return Character->GetStaminaNormalized();
}

bool UGNUIStatics::IsHiding(const UObject* WorldContextObject)
{
	const AGNCharacter* Character = GNUIStaticsPrivate::ResolvePlayerCharacter(WorldContextObject);
	// No pawn means nobody is hiding. False, not true: the bar's visibility is
	// "a chase OR a hide", and an absent pawn must not raise it.
	return Character != nullptr && Character->IsHiding();
}

float UGNUIStatics::GetPuddleStrength(const UObject* WorldContextObject)
{
	const AGNCharacter* Character = GNUIStaticsPrivate::ResolvePlayerCharacter(WorldContextObject);
	// Dry is the honest default with no pawn.
	return Character != nullptr ? Character->GetPuddleStrength() : 0.0f;
}

float UGNUIStatics::GetDawnProgress01(const UObject* WorldContextObject)
{
	UWorld* World = GNUIStaticsPrivate::ResolveWorld(WorldContextObject);
	if (!World)
	{
		// 0 is midnight, which is the truthful reading of "the night has not
		// started". See the header for why the widget must format HH:MM from
		// GetCurrentGameHour() instead of turning this into a time.
		return 0.0f;
	}

	const AGrandpaNightGameMode* GameMode = World->GetAuthGameMode<AGrandpaNightGameMode>();
	if (!GameMode)
	{
		return 0.0f;
	}

	// AGrandpaNightGameMode::GetNightProgress() const — GrandpaNightGameMode.h:424,
	// BlueprintPure, and literally Clamp(CurrentGameHour / 6.0f, 0, 1)
	// (GrandpaNightGameMode.cpp:2237), so it is already in progress-bar space.
	return GameMode->GetNightProgress();
}

FText UGNUIStatics::GetCurrentSubtitleText(const UObject* WorldContextObject)
{
	UWorld* World = GNUIStaticsPrivate::ResolveWorld(WorldContextObject);
	if (!World)
	{
		return FText::GetEmpty();
	}

	// UWorld::GetSubsystem<T>() returns null for a world type without world
	// subsystems, so this covers the editor thumbnail and the commandlet as
	// well as teardown.
	const UGNVoiceSubsystem* Voice = World->GetSubsystem<UGNVoiceSubsystem>();
	if (!Voice)
	{
		return FText::GetEmpty();
	}

	// UGNVoiceSubsystem::GetActiveSubtitle() const — GNVoiceSubsystem.h:156,
	// BlueprintPure. Returns the text in ActiveLang, the language of the line
	// actually playing. Empty when no line is active, and empty is exactly the
	// condition the subtitle widget hides on, so the failure mode is an
	// invisible line rather than an empty box.
	//
	// Do not gate the caller on UGNVoiceSubsystem::IsPlaying()
	// (ActiveAudio != nullptr, GNVoiceSubsystem.h:152): during a cutscene the
	// line is playing and timed but has no audio component, so IsPlaying() is
	// false exactly where a subtitle matters most. See GNSubtitleWidget.cpp:132.
	return Voice->GetActiveSubtitle();
}

// ---------------------------------------------------------------------------
// HUD — diagnostics
// ---------------------------------------------------------------------------

EGNThreatState UGNUIStatics::GetThreatStateForHUD(const UObject* WorldContextObject)
{
	const AGNThreat* Threat = GNUIStaticsPrivate::FindEnabledThreat(WorldContextObject);
	if (!Threat)
	{
		// Wander is both the idle state and the failure value, so this must be
		// read together with IsThreatPresent(). Returning a distinct sentinel
		// would mean adding an enumerator to EGNThreatState, and that enum is
		// persisted-adjacent design surface — a new state would reach the AI
		// Blueprint's SwitchEnum on OnStateChanged (GNThreat.h:303) and break
		// a graph that is already wired to five branches.
		return EGNThreatState::Wander;
	}

	// AGNThreat::GetThreatState() const — GNThreat.h:173, BlueprintPure.
	//
	// ⛔ DIAGNOSTIC ONLY. This value must not reach the player-facing HUD;
	// see the header and the spec's DO NOT BUILD list.
	return Threat->GetThreatState();
}

bool UGNUIStatics::IsThreatPresent(const UObject* WorldContextObject)
{
	return GNUIStaticsPrivate::FindEnabledThreat(WorldContextObject) != nullptr;
}

// ---------------------------------------------------------------------------
// Localization
// ---------------------------------------------------------------------------

void UGNUIStatics::SetUIStringTableId(FName TableId)
{
	GNUIStaticsPrivate::GUIStringTableId = TableId.IsNone() ? FName(TEXT("ST_GNUI")) : TableId;
}

FName UGNUIStatics::GetUIStringTableId()
{
	return GNUIStaticsPrivate::GUIStringTableId;
}

bool UGNUIStatics::IsUIStringTableAvailable()
{
	// FStringTableRegistry::Get().FindStringTable(const FName) const
	// — Internationalization/StringTableRegistry.h:40, returning
	// FStringTableConstPtr. Checked live rather than cached at startup: the
	// asset is loaded by the game mode, and a startup check would very likely
	// run before it exists and then be wrong forever.
	return GNUIStaticsPrivate::GUIStringTableId != NAME_None
		&& FStringTableRegistry::Get().FindStringTable(GNUIStaticsPrivate::GUIStringTableId).IsValid();
}

FText UGNUIStatics::GetLocalizedText(FName Key)
{
	if (Key.IsNone() || !IsUIStringTableAvailable())
	{
		return FText::GetEmpty();
	}

	// FText::FromStringTable(const FName InTableId, const FTextKey& InKey,
	//                          EStringTableLoadingPolicy = FindOrLoad)
	// — Core/Public/Internationalization/Text.h:510.
	//
	// The registry is checked above first, and that check is what makes this
	// safe to call from a widget that ticks. On a missing table
	// FromStringTable logs an error and hands back a display-name fallback, so
	// in a shipping build every ticking widget would paint
	// "MISSING STRING TABLE 'ST_GNUI'" and fill the log.
	//
	// FTextKey has constructors from FStringView / const TCHAR* / FString but
	// not from FName (Internationalization/TextKey.h:77-80), so the FName is
	// stringified here. It is a per-call allocation, which is irrelevant for
	// menu and overlay use and is not on any per-frame path.
	return FText::FromStringTable(GNUIStaticsPrivate::GUIStringTableId, FTextKey(Key.ToString()));
}

// ---------------------------------------------------------------------------
// Audio tab
// ---------------------------------------------------------------------------

bool UGNUIStatics::IsSpatializationEnabled()
{
	// au.AllowAudioSpatialization — registered as an int32, default 1,
	// ECVF_Default, at Engine/Source/Runtime/Engine/Private/Audio.cpp:74-80.
	// The engine's own read is IsSpatializationCVarEnabled() (Audio.cpp:184-187).
	const IConsoleVariable* CVar =
		IConsoleManager::Get().FindConsoleVariable(GNUIStaticsPrivate::AllowAudioSpatializationCVar);

	if (!CVar)
	{
		// Fail OPEN. A missing cvar must never silently flatten a player's
		// spatial audio, and must never be reported as "3D audio is off",
		// which is a claim about their hardware.
		return true;
	}

	return CVar->GetInt() != 0;
}

void UGNUIStatics::SetSpatializationEnabled(bool bEnabled)
{
	IConsoleVariable* CVar =
		IConsoleManager::Get().FindConsoleVariable(GNUIStaticsPrivate::AllowAudioSpatializationCVar);

	if (!CVar)
	{
		// Once per session, not once per click: this is a menu toggle and a
		// player mashing it would otherwise produce a wall of identical lines.
		static bool bWarnedMissingCVar = false;
		if (!bWarnedMissingCVar)
		{
			bWarnedMissingCVar = true;
			UE_LOG(LogTemp, Warning,
				TEXT("[GNUI] %s is not registered on this build; 3D audio was left ON. ")
				TEXT("Registered at Engine/Private/Audio.cpp:74-80, so its absence means the ")
				TEXT("engine was built without it, not that the player asked for stereo."),
				GNUIStaticsPrivate::AllowAudioSpatializationCVar);
		}
		return;
	}

	// ECVF_SetByGameSetting (0x03), not ECVF_SetByConsole (0x10). Reasons, all
	// of which have already cost this project something:
	//   * 0x03 is the engine's own convention for a user preference —
	//     UGameUserSettings uses it for VSync, frame-rate mode and HDR enable.
	//   * Console priority is the STRONGEST value in the enum, so writing
	//     through it is a one-way door. That is precisely how
	//     r.Lumen.HardwareRayTracing became permanently un-toggleable in this
	//     project (Research/UI_SPEC.md §6.2): the first apply pinned it at
	//     Console and no later apply, including the menu's, could move it.
	//   * 0x03 still beats an sg.* scalability write at 0x02, so a scalability
	//     group cannot quietly override the player's audio choice.
	//
	// Safe to call mid-game: the flag is re-polled on the audio thread every
	// buffer and the channel map is recomputed when it changes
	// (AudioMixerSource.cpp:2161, :2311). No restart, no device teardown —
	// which is why the spec's Audio tab shows no "relaunch to apply" note.
	CVar->Set(bEnabled ? 1 : 0, ECVF_SetByGameSetting);
}

// ---------------------------------------------------------------------------
// Controls tab
// ---------------------------------------------------------------------------

FText UGNUIStatics::FormatControlsList(const UObject* WorldContextObject)
{
	const AGNCharacter* Character = GNUIStaticsPrivate::ResolvePlayerCharacter(WorldContextObject);
	if (!Character)
	{
		return FText::GetEmpty();
	}

	// AGNCharacter::DefaultMappingContext is a public BlueprintReadOnly
	// UPROPERTY (GNCharacter.h:121). This is the SAME object
	// SetupPlayerInputComponent binds, so this list cannot disagree with the
	// actual controls.
	const UInputMappingContext* MappingContext = Character->DefaultMappingContext;
	if (!MappingContext)
	{
		return FText::GetEmpty();
	}

	// const TArray<FEnhancedActionKeyMapping>& UInputMappingContext::GetMappings() const
	// — Plugins/EnhancedInput/Source/EnhancedInput/Public/InputMappingContext.h:219.
	// FEnhancedActionKeyMapping carries `TObjectPtr<const UInputAction> Action`
	// (:94) and `FKey Key` (:98).
	//
	// MapKey() appends (:228) and InitializeInputBootstrap maps in a fixed
	// sequence (GNCharacter.cpp:177-322: WASD, arrows, mouse, F, Ctrl, C,
	// Shift, Space), so iteration order is the declaration order and the output
	// is deterministic — the list does not reshuffle between runs or machines.
	const TArray<FEnhancedActionKeyMapping>& Mappings = MappingContext->GetMappings();

	// Actions in first-seen order, each with its keys. An array of names plus a
	// map, rather than a TMap alone, because TMap iteration order is not
	// specified and a controls list that reorders itself is a bug report.
	TArray<FName> ActionOrder;
	TMap<FName, TArray<FString>> KeysByAction;

	for (const FEnhancedActionKeyMapping& Mapping : Mappings)
	{
		const UInputAction* Action = Mapping.Action.Get();
		if (!Action)
		{
			// An unbound mapping row. Skipped rather than rendered as an empty
			// line with a missing key.
			continue;
		}

		const FName ActionName = Action->GetFName();

		// FindOrAdd, not FindChecked: the map starts EMPTY, so a lookup cannot
		// succeed on the first mapping of an action. TMap::FindChecked is
		// check(Pair) followed by a dereference (Map.h.inl:648-653), so the old
		// line was a crash on the first key of the first action, not a lookup.
		// An action enters the map only through this line and every entry gets
		// at least one key, so an empty array means "first sighting".
		TArray<FString>& Keys = KeysByAction.FindOrAdd(ActionName);
		if (Keys.Num() == 0)
		{
			ActionOrder.Add(ActionName);
		}

		// FText FKey::GetDisplayName(bool bLongDisplayName = true) const
		// — InputCore/Classes/InputCoreTypes.h:198. Already localized by the
		// engine, so "Left Shift" arrives in the player's language and this
		// function needs to know nothing about languages.
		Keys.Add(Mapping.Key.GetDisplayName().ToString());
	}

	if (ActionOrder.IsEmpty())
	{
		return FText::GetEmpty();
	}

	TArray<FString> Lines;
	Lines.Reserve(ActionOrder.Num());

	for (const FName ActionName : ActionOrder)
	{
		// One line per action, keys joined, so Move reads
		// "Move — W / A / S / D / Up / Down / Left / Right" instead of
		// occupying eight rows.
		const TArray<FString>* Keys = KeysByAction.Find(ActionName);
		if (Keys == nullptr)
		{
			continue;
		}
		Lines.Add(FString::Printf(TEXT("%s — %s"),
			*GNUIStaticsPrivate::ResolveActionLabel(ActionName).ToString(),
			*FString::Join(*Keys, TEXT(" / "))));
	}

	// AsCultureInvariant, because these are key NAMES and an em-dash — a clock
	// and a key legend are not sentences and must not be grammatically
	// rearranged by a localization pass.
	return FText::AsCultureInvariant(FString::Join(Lines, TEXT("\n")));
}
