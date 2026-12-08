// Night with Grandpa — UGNPhoneCallSubsystem implementation.

#include "Narrative/GNPhoneCallSubsystem.h"

#include "Engine/World.h"
#include "EngineUtils.h" // TActorIterator<AGNCutsceneEndpoint>
#include "GNAudioDirector.h" // LogGNLog
#include "GNCutsceneEndpoint.h"
#include "GNPhoneCallMap.h"
#include "GrandpaNightGameMode.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Stats/Stats.h" // RETURN_QUICK_DECLARE_CYCLE_STAT
#include "UObject/Class.h" // UEnum::GetValueAsString

namespace GNPhoneSubsystemPrivate
{
	/** True while ANY placed cutscene endpoint says it is playing. The
	 *  per-actor predicate is public (GNCutsceneEndpoint.h:181); the GameMode's
	 *  own helper over this iteration is protected, which is why the two lines
	 *  of iteration are repeated rather than borrowed. */
	bool IsAnyCutscenePlaying(const UWorld* World)
	{
		if (World == nullptr)
		{
			return false;
		}
		for (TActorIterator<AGNCutsceneEndpoint> It(World); It; ++It)
		{
			if (const AGNCutsceneEndpoint* const Endpoint = *It)
			{
				if (Endpoint->IsPlaying())
				{
					return true;
				}
			}
		}
		return false;
	}
}

TStatId UGNPhoneCallSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGNPhoneCallSubsystem, STATGROUP_Tickables);
}

void UGNPhoneCallSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return;
	}

	const AGrandpaNightGameMode* const GameMode = World->GetAuthGameMode<AGrandpaNightGameMode>();
	if (GameMode == nullptr)
	{
		// An editor world, a menu world, or a test world with no mode: no night
		// clock exists, so no beat can be due. Not an error.
		return;
	}

	// Resolved once per world. A world's persistent level is fixed for its
	// lifetime, so this is a constant, not a cache that can go stale.
	if (CachedLevel.IsNone())
	{
		CachedLevel = FName(*UGameplayStatics::GetCurrentLevelName(World, /*bRemovePrefixString=*/true));
	}

	const float ElapsedSeconds = GameMode->GetNightElapsedSeconds();

	// Cheap early-out. The endpoint iteration and the pawn lookup below cost
	// more than a table walk, and for most of a night no row is even past its
	// second yet — on the park the last phone beat is at 18 s of 480.
	bool bAnyDue = false;
	FGNPhoneBeatRow Row;
	for (int32 Index = 0; Index < UGNPhoneCallMap::NumPhoneBeats(); ++Index)
	{
		if (UGNPhoneCallMap::GetPhoneBeat(Index, Row)
			&& Row.Level == CachedLevel
			&& !Fired.Contains(Row.Beat)
			&& ElapsedSeconds >= Row.AtSeconds)
		{
			bAnyDue = true;
			break;
		}
	}
	if (!bAnyDue)
	{
		return;
	}

	const bool bCutscenePlaying = GNPhoneSubsystemPrivate::IsAnyCutscenePlaying(World);

	// Never queue behind a line that is already speaking: PlayPhoneCallBeat
	// would refuse and log DEFERRED, and a refusal log per frame is a flood,
	// not evidence. The row stays pending and fires when the lane frees up.
	const UGNVoiceSubsystem* const Voice = World->GetSubsystem<UGNVoiceSubsystem>();
	if (Voice != nullptr && Voice->GetActiveLineId() != EGNVoiceLineId::None)
	{
		return;
	}

	const APawn* const Pawn = UGameplayStatics::GetPlayerPawn(World, 0);
	EvaluateBeats(ElapsedSeconds, CachedLevel, bCutscenePlaying,
		Pawn != nullptr ? Pawn->GetActorLocation() : FVector::ZeroVector,
		Pawn != nullptr);
}

int32 UGNPhoneCallSubsystem::EvaluateBeats(float ElapsedSeconds, FName LevelName,
	bool bCutscenePlaying, const FVector& PlayerLocation, bool bHasPlayer)
{
	UWorld* const World = GetWorld();
	UGNVoiceSubsystem* const Voice = World ? World->GetSubsystem<UGNVoiceSubsystem>() : nullptr;

	int32 FiredNow = 0;
	FGNPhoneBeatRow Row;
	for (int32 Index = 0; Index < UGNPhoneCallMap::NumPhoneBeats(); ++Index)
	{
		if (!UGNPhoneCallMap::GetPhoneBeat(Index, Row))
		{
			continue;
		}
		if (Row.Level != LevelName || Fired.Contains(Row.Beat))
		{
			continue;
		}

		// The zone term, computed here and decided in the map. A row with no
		// zone (radius <= 0) is anywhere on the level; a row with one requires
		// the player INSIDE it, and an unprovable zone is a refusal.
		const bool bPlayerInZone = Row.ZoneRadiusCm <= 0.0f
			|| (bHasPlayer && FVector::Dist2D(PlayerLocation, Row.ZoneCenter) <= Row.ZoneRadiusCm);

		if (!UGNPhoneCallMap::ShouldFirePhoneBeat(ElapsedSeconds, Row.AtSeconds,
			bCutscenePlaying, bPlayerInZone))
		{
			continue;
		}

		// One line at a time across the whole game: if a beat fired a moment
		// ago, or a level cue owns the lane, this row waits. No latch here —
		// this is the retryable refusal.
		if (Voice != nullptr && Voice->GetActiveLineId() != EGNVoiceLineId::None)
		{
			break;
		}

		if (!Voice)
		{
			// No voice lane, no phone. Latch anyway for the reason the level-cue
			// driver latches on a failed dispatch: the alternative is a skip
			// line every frame for the rest of the night.
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] phone beat LATCHED-ON-FAILURE beat=%s reason=no-voice-subsystem"),
				Row.Name);
			Fired.Add(Row.Beat);
			continue;
		}

		if (Voice->PlayPhoneCallBeat(Row.Beat))
		{
			Fired.Add(Row.Beat);
			++FiredNow;
			UE_LOG(LogGNLog, Display,
				TEXT("[GNLog] phone beat fired beat=%s line=%s level=%s at=%.1fs elapsed=%.1fs"),
				Row.Name, *UEnum::GetValueAsString(Row.Line), *Row.Level.ToString(),
				Row.AtSeconds, ElapsedSeconds);
		}
		else
		{
			// The voice lane already named its own reason. Latch, per the rule
			// above: a permanent refusal retried every frame is a flood.
			Fired.Add(Row.Beat);
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] phone beat LATCHED-ON-FAILURE beat=%s reason=voice-refused"), Row.Name);
		}
	}
	return FiredNow;
}

void UGNPhoneCallSubsystem::ResetForNewNight()
{
	Fired.Reset();
}
