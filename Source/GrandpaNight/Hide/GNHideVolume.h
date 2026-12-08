// Night with Grandpa - AGNHideVolume: the cover a player can enter with E.
//
// WHY A VOLUME AND NOT A "COVER" FLAG ON A PROP. Hiding is a body state (the
// pawn anchors, the camera drops, the torch goes out, Space becomes breath),
// and the set of places that allow it is authored content. A volume is the
// smallest thing that expresses "this box is cover" without teaching every
// prop mesh a new interface, and it is placeable with no .uasset - the same
// constraint that decided AGNVerbDriver's shape.
//
// OWNERSHIP. The volume holds no state. It reports overlap enter/leave to the
// character, which owns the list, the choice of volume, and the hide state
// itself (AGNCharacter::RegisterHideVolume). One owner, so "am I hidden" has
// exactly one answer and it is on the pawn.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GNHideVolume.generated.h"

class UBoxComponent;
class UPrimitiveComponent;
class AGNCharacter;

UCLASS()
class GRANDPANIGHT_API AGNHideVolume : public AActor
{
	GENERATED_BODY()

public:
	AGNHideVolume();

	/** Box the player capsule must overlap to be offered the hide. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Hide")
	TObjectPtr<UBoxComponent> Bounds;

	/** Log identity and the ledger a placement script prints. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Hide")
	FName HideId;

	/** How far the eye drops while hidden, composed onto the rest pose.
	 *  55 cm: the capsule is 164 cm (InitCapsuleSize(34, 82) in the character
	 *  constructor), and a crouched eye in cover reads as "inside", not
	 *  "standing behind". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Hide")
	float CameraDropCm = 55.0f;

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
