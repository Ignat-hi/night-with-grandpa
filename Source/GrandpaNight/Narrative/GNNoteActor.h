// Night with Grandpa — AGNNoteActor: a readable 1979 work note.
//
// WHAT IT IS
// ----------
// The placeable half of the note braid. It holds an id, a trigger sphere and
// the interaction protocol; the TEXT lives in the one table
// (Narrative/GNNoteTable.h), and the COLLECTED state lives in the one world
// subsystem (Narrative/GNNoteSubsystem.h). The actor owns neither, for the
// same reason AGNHideVolume owns no hide state: "which notes have I read" must
// have exactly one answer, and it cannot be a bool scattered across N actors.
//
// NO ASSET REQUIRED
// -----------------
// The actor is a trigger with a text payload — the same constraint that
// decided AGNHideVolume's shape (Hide/GNHideVolume.h). A level designer may
// attach a paper prop later; until then the note is still readable, still
// tracked, and still part of a night. Nothing here writes to Content/.
//
// HOW THE PLAYER READS IT
// -----------------------
// The sphere overlaps the pawn and calls AGNCharacter::RegisterNoteActor, the
// character keeps the in-range list, and R (GNIA_Interact) reads the NEAREST
// one. Registration, not a per-frame scan, is the same pattern the hide
// volumes already use and it keeps the query O(1) per press.
//
// Language is the voice subsystem's language (EGNAudioLanguage), so a note and
// its neighbour's subtitle cannot disagree about what language the game is in.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GNNoteActor.generated.h"

class USphereComponent;
class UPrimitiveComponent;
class AGNCharacter;

UCLASS()
class GRANDPANIGHT_API AGNNoteActor : public AActor
{
	GENERATED_BODY()

public:
	AGNNoteActor();

	/** Sphere the player capsule must overlap to be offered the read. A sphere
	 *  and not a box because a note is pinned at a point and the range is a
	 *  distance, not a room. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Narrative")
	TObjectPtr<USphereComponent> InteractBounds;

	/** Row id in UGNNoteTable. An unknown id is a placement typo: the actor
	 *  logs it once and refuses, and the count is not inflated. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Narrative")
	FName NoteId;

	/** Read range in centimetres. 300 cm: a paper you walk up to, not a room
	 *  trigger — the player's capsule is 34 cm and the authored props put the
	 *  note's face ~1-2 m from a standing position. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Narrative")
	float InteractRadiusCm = 300.0f;

	/**
	 * Shows this note's text and marks it collected.
	 *
	 * Returns false ONLY when the id names no table row — a re-read of a known
	 * note returns true and shows the text again, it merely does not count
	 * twice (UGNNoteSubsystem::MarkCollected returns false the second time and
	 * the event carries bFirstTime=false).
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Narrative")
	bool ReadNote();

	/** Localized title/body of this note, empty for an unknown id. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Narrative")
	FText GetNoteTitle() const;
	UFUNCTION(BlueprintPure, Category = "Grandpa|Narrative")
	FText GetNoteBody() const;

	/** True once the world's note subsystem has this id collected. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Narrative")
	bool IsCollected() const;

	/** What the HUD may show while the player is in range, e.g.
	 *  "Прочитать (R)". The key is read from AGNCharacter::GetInteractKey(),
	 *  never typed here, so the prompt and the binding cannot drift. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Narrative")
	FText GetPromptText() const;

	/** The UI hook. Fired on every successful read; bFirstTime distinguishes
	 *  the first read from a re-read. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Narrative")
	void OnNoteRead(const FText& Title, const FText& Body, bool bFirstTime);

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
