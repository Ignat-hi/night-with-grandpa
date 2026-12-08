// Night with Grandpa — collected-note tracking.
//
// WHY A WORLD SUBSYSTEM
// --------------------
// "Collected" is per NIGHT and per LEVEL, and the game has no save system
// (there is no USaveGame anywhere in Source/). A world subsystem is therefore
// exactly the right lifetime: it is created with the level, it dies with the
// level, and a fresh night starts uncollected without a reset step anyone can
// forget. Cross-level persistence would need a GameInstance subsystem and a
// save file this project does not have; claiming it here would be a lie.
//
// WHY IT IS NOT ON THE ACTOR
// -------------------------
// The count is a cross-actor fact ("2 of 4 papers read in the factory"). If
// each AGNNoteActor owned its own bool, every consumer that wants the total
// would have to iterate the level's actors, and a destroyed or streamed-out
// actor would silently change the answer. One owner, one set.
//
// THE SET IS THE TRUTH; THE ACTOR ONLY REPORTS. AGNNoteActor::ReadNote calls
// MarkCollected and shows the text either way — reading a note twice must
// still show the text, it must merely not count twice.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GNNoteSubsystem.generated.h"

/** NoteId, and whether this read was the first one. */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FGNNoteCollected, FName, NoteId, bool, bFirstTime);

UCLASS()
class GRANDPANIGHT_API UGNNoteSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/**
	 * Marks a note collected.
	 *
	 * Returns true only when the id names a real table row AND this is the
	 * first time it is collected. An unknown id returns false and changes
	 * nothing — a typo in a level placement must not inflate the count, and
	 * the caller logs the refusal.
	 */
	UFUNCTION(BlueprintCallable, Category = "Narrative|Notes")
	bool MarkCollected(FName NoteId);

	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	bool IsCollected(FName NoteId) const;

	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	bool IsNoteKnown(FName NoteId) const;

	/** Total collected this world, all levels. */
	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	int32 GetCollectedCount() const;

	/** Collected notes belonging to one level, e.g. 2 of 4 in the factory. */
	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	int32 GetCollectedCountForLevel(FName Level) const;

	/** Table rows belonging to one level. Zero for the park is designed. */
	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	int32 GetTotalCountForLevel(FName Level) const;

	/** For a restart inside one world (tests, a debug replay). A shipped night
	 *  does not need it: level travel builds a new world and a new subsystem. */
	UFUNCTION(BlueprintCallable, Category = "Narrative|Notes")
	void ResetCollected();

	/** Fired for every successful MarkCollected, first time only. The HUD /
	 *  journal hook; the count above is the state. */
	UPROPERTY(BlueprintAssignable, Category = "Narrative|Notes")
	FGNNoteCollected OnNoteCollected;

private:
	TSet<FName> Collected;

	/** Ids already refused for being unknown, so a level with a typo logs once
	 *  instead of every read. Not state any consumer reads. */
	TSet<FName> WarnedUnknownIds;
};
