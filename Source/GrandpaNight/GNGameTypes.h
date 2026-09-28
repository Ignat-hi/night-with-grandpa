// Night with Grandpa — shared gameplay enums.

#pragma once

#include "CoreMinimal.h"

// MANDATORY, and it must be the LAST include in the file. Without it UHT never
// emits the `template<> UEnum* StaticEnum<EGNThreatState>()` specialisations, so
// any call to StaticEnum<EGNThreatState>() binds to the deleted fallback and
// fails with C2280 "attempting to reference a deleted function" - which reads
// like "the enum is not reflected" and is not.
#include "GNGameTypes.generated.h"

/** Threat AI state machine states. */
UENUM(BlueprintType)
enum class EGNThreatState : uint8
{
	Wander		UMETA(DisplayName = "Wander (patrol, quiet)"),
	Stalk		UMETA(DisplayName = "Stalk (heard something, creeping closer)"),
	Charge		UMETA(DisplayName = "Charge (running at the player)"),
	Attack		UMETA(DisplayName = "Attack (in range, ending the night)"),
	Retreat		UMETA(DisplayName = "Retreat (blinded by light, fleeing)")
};

/** Scene / level identity. */
UENUM(BlueprintType)
enum class EGNSceneId : uint8
{
	ParkNight		UMETA(DisplayName = "Phase 1 — Park at Night"),
	FactoryNight	UMETA(DisplayName = "Phase 2 — Abandoned Factory"),
	TowerNight		UMETA(DisplayName = "Phase 3 — Water Tower (Водокачка)"),
	HomeDawn		UMETA(DisplayName = "Phase 4 — Grandmother's Flat at Dawn (Дом)")
};

/** Proximity tiers used for audio cue mixing. */
UENUM(BlueprintType)
enum class EGNProximity : uint8
{
	Far			UMETA(DisplayName = "Far — barely audible"),
	Near		UMETA(DisplayName = "Near — wet breathing, stick taps"),
	Close		UMETA(DisplayName = "Close — panic")
};
