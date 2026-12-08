// Night with Grandpa - AGNPuddleVolume: standing water that betrays a step.
//
// WHY A VOLUME AND NOT A PHYSICAL MATERIAL. The project has exactly one
// physical-material slot per surface (EGNSurfaceSlot: Default / WetConcrete /
// Gravel / MetalGrate - GNPhysicalMaterialAuthor.h) and no water slot, so the
// existing footstep trace is correct for the AUDIO surface and blind to
// wading. A box that says "this patch is standing water" is the smallest
// honest detector, and it is the same shape as AGNHideVolume.
//
// The volume holds no state; the character owns the overlap list and the
// strength (AGNCharacter::RegisterPuddleVolume). One owner, so the danger
// noise and the splash sound read the same getter.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GNPuddleVolume.generated.h"

class UBoxComponent;
class UPrimitiveComponent;
class AGNCharacter;

UCLASS()
class GRANDPANIGHT_API AGNPuddleVolume : public AActor
{
	GENERATED_BODY()

public:
	AGNPuddleVolume();

	/** Box the player capsule must overlap to be standing in this puddle. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Puddle")
	TObjectPtr<UBoxComponent> Bounds;

	/** Log identity for the placement ledger and the overlap log line. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Puddle")
	FName PuddleId;

	/** Depth, 0..1. Authored per spot; the character keeps the MAX over every
	 *  overlapping volume, so a shallow puddle inside a deep one cannot lower
	 *  the emitted loudness. The noise multiplier itself (1.75) lives on the
	 *  character, next to the gait ladder it scales. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Puddle", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float PuddleStrength = 1.0f;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnBeginOverlap(UPrimitiveComponent* Overlapped, AActor* Other,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep,
		const FHitResult& Sweep);

	UFUNCTION()
	void OnEndOverlap(UPrimitiveComponent* Overlapped, AActor* Other,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex);
};
