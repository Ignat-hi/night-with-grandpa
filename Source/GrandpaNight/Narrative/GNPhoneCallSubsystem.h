// Night with Grandpa — UGNPhoneCallSubsystem: the clock that makes the phone
// beats actually fire.
//
// WHY THIS EXISTS
// ---------------
// Narrative/GNPhoneCallMap.h owns the four rows (which line, which level, at
// which second, in which zone) and is pure data. Nothing was ever going to read
// it: `_staging/roadmap/design_voice_triggers.md` §2 records every one of these
// four lines as an UNWIRED row, and a table with no caller is the exact defect
// this project keeps shipping. This subsystem is the caller, and it is a
// world subsystem rather than a GameMode edit for two reasons:
//
//   * the GameMode is not this lane's file, and its level-cue driver
//     (CheckLevelVoiceCues) has its own latch array with one owner;
//   * a night is one world, so "which beats have fired" is a world fact —
//     the same lifetime argument that makes UGNNoteSubsystem world-scoped.
//
// THE VETO IS READ FROM ITS OWNER, NOT RE-IMPLEMENTED
// ---------------------------------------------------
// The clock floor and the cutscene veto live in
// UGNAudioPlayMap::ShouldFireLevelCue; the zone term lives in the map. This
// class adds no predicate of its own — it gathers the world's facts and calls
// the map. "A cutscene is playing" is read as AGNCutsceneEndpoint::IsPlaying()
// (GNCutsceneEndpoint.h:181), the public per-actor fact that the GameMode's own
// protected helper iterates; the iteration is repeated here rather than calling
// that helper because it is protected and the GameMode is not this lane's file.
// The iteration is bounded: it only runs on frames where some row's CLOCK term
// is already satisfied (12/16/18 s on the park, 450 s on Home), so the steady
// state pays one accessor per frame, not an actor iterator.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GNVoiceSubsystem.h" // EGNPhoneBeat
#include "GNPhoneCallSubsystem.generated.h"

UCLASS()
class GRANDPANIGHT_API UGNPhoneCallSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	// --- UTickableWorldSubsystem ---
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/**
	 * The whole decision, with the world's facts passed in.
	 *
	 * Split from Tick so the battery in Tests/GNNarrativeTests.cpp can drive
	 * every branch (wrong level, before the second, cutscene veto, out of zone,
	 * line already speaking, unknown beat) without a GameMode, a cutscene asset
	 * or a wall clock. Tick is a thin gatherer over this function; there is no
	 * second copy of the rules.
	 *
	 * `bHasPlayer=false` (no pawn yet) refuses every ZONE-GATED row — the zone
	 * cannot be proven — and still fires rows with no zone, which is the same
	 * "no pawn is not a refusal" contract PlayVoiceLine documents for cutscenes.
	 *
	 * Returns the number of beats fired by this call.
	 */
	int32 EvaluateBeats(float ElapsedSeconds, FName LevelName, bool bCutscenePlaying,
		const FVector& PlayerLocation, bool bHasPlayer);

	/** True once this beat has been dispatched (or latched on failure). The
	 *  seam the tests read: a latch nobody can observe is not a latch. */
	bool HasFired(EGNPhoneBeat Beat) const { return Fired.Contains(Beat); }

	/** How many distinct beats this world has dispatched. */
	int32 GetFiredCount() const { return Fired.Num(); }

	/**
	 * Clears every latch.
	 *
	 * A level travel destroys the world and with it this subsystem, so the
	 * product path does not need this; it exists for the tests (which reuse one
	 * world across cases) and for a future in-place night restart, which must
	 * call it or silence the second night's calls.
	 */
	void ResetForNewNight();

private:
	/** Beats already dispatched, or latched after a dispatch failure. */
	TSet<EGNPhoneBeat> Fired;

	/**
	 * This world's persistent level name, resolved once.
	 *
	 * A world's persistent level does not change without the world being
	 * rebuilt, so this is a constant for the subsystem's lifetime, not a cache
	 * with an invalidation problem.
	 */
	FName CachedLevel;
};
