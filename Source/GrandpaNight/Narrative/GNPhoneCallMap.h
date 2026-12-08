// Night with Grandpa — the grandmother phone-call trigger map.
//
// WHY THIS FILE EXISTS
// -------------------
// Four of the 22 shipped voice lines are the phone braid — Grandma01/02/04 and
// Ignat09 — and `_staging/roadmap/design_voice_triggers.md` §2 records all
// four as UNWIRED rows with "OWNER DECISION" as their blocker. The GDD places
// the call itself:
//
//   GDD.md:225  CS_INTRO: «… → звонок бабушки (TTS озвучка RU/EN + субтитры)
//               → фонарик поднят → fade.»
//   GDD.md:113-114  «Бабушка (голос, только по телефону). Тёплый голос в
//               наушнике, просит «не сидеть у окна».»
//
// The authored shot list is Research/SEQUENCER_BUILD_SPEC.md:
//   INTRO.4   grandma_01 → grandma_02   (hand + old phone insert)
//   INTRO.5   grandma_03 → grandma_04   (the line goes dead)
//   FINALE.6  ignat_09                  (the unanswered callback at the window)
//
// WHAT SHIPS, AND WHAT DOES NOT
// -----------------------------
// The shipped CS_01_Gate asset carries grandpa_01 / ignat_02 / ignat_03 /
// grandpa_02 — NO grandmother key. CS_03_Dawn carries grandma_03 / grandpa_08
// — grandma_03 IS wired there, at t=0.8, which is why this map does NOT own
// it: re-owning it would double-fire a line the project's own rule says has
// one owner (design_voice_triggers.md §2 row 21). What is missing from the
// cutscene assets is therefore the INTRO.4/5 cluster's grandma_01, grandma_02,
// grandma_04 and FINALE.6's ignat_09.
//
// This table delivers those four as GAMEPLAY beats — the same fallback the w14
// lane used for every other cutscene-less line (design_voice_triggers.md §3.1,
// e.g. Ignat01 as a park level cue). Each row is gated by the shared
// `UGNAudioPlayMap::ShouldFireLevelCue` predicate plus an optional zone, so a
// beat cannot fire on top of a cutscene or from the wrong room.
//
// WHEN THE CUTSCENES GAIN THEIR KEYS
// ----------------------------------
// If CS_01 is later authored with INTRO.4/5's four keys and CS_03/FINALE gains
// ignat_09 (SEQUENCER_BUILD_SPEC §7 lists them as event-key work), the rows
// below MUST be retired in the same change. A line with two owners is the
// Ignat03 double-ownership mistake already recorded at
// GrandpaNightGameMode.h (the HourZeroMark note), and the cutscene veto here
// would merely hide the collision until the cutscene stopped playing.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNVoiceSubsystem.h" // EGNVoiceLineId, EGNPhoneBeat
#include "GNPhoneCallMap.generated.h"

/**
 * One row of the phone-call map.
 *
 * Plain struct, same reasoning as GNPlayMapPrivate::FGNBeatRow: build-time
 * data with no Blueprint surface. The game mode is not the reader — the
 * Narrative subsystem is (Narrative/GNPhoneCallSubsystem.h) — because the
 * GameMode and the play map are not this lane's files to extend.
 */
struct FGNPhoneBeatRow
{
	/** The beat, as the voice subsystem's `PlayPhoneCallBeat` names it. */
	EGNPhoneBeat Beat;

	/** Stable log token ("IntroShift"). */
	const TCHAR* Name;

	/** The shipped line this beat plays. Always an EXISTING EGNVoiceLineId;
	 *  no row may point at a line the pack does not have. */
	EGNVoiceLineId Line;

	/** Clean map name the beat belongs to. */
	FName Level;

	/** Night-clock second at which the beat becomes eligible. */
	float AtSeconds = 0.0f;

	/** Optional positional gate. A radius <= 0 means "anywhere on the level";
	 *  a positive radius requires the player within it (2D distance, the same
	 *  ground-plane rule the park's carousel cue uses — a crouch must not
	 *  change the answer). */
	FVector ZoneCenter = FVector::ZeroVector;
	float ZoneRadiusCm = 0.0f;

	/** What this placement is derived from. Every row names its source; none
	 *  is presented as an invention-free reading when it is authored. */
	const TCHAR* Source;
};

/**
 * The phone-call map: the beat table and the pure gate.
 */
UCLASS()
class GRANDPANIGHT_API UGNPhoneCallMap : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	static int32 NumPhoneBeats();

	/** Reads row Index. False (Out untouched) out of range. */
	static bool GetPhoneBeat(int32 Index, FGNPhoneBeatRow& Out);

	/** Row lookup BY VALUE, never by ordinal. */
	static bool FindPhoneBeat(EGNPhoneBeat Beat, FGNPhoneBeatRow& Out);

	/** The stable log token of a beat, or NAME_None. */
	static FName GetPhoneBeatName(EGNPhoneBeat Beat);

	/** The line a beat plays, or None. The read seam the tests need: a row
	 *  silently repointed must fail a test rather than agree with itself. */
	static EGNVoiceLineId GetPhoneBeatLine(EGNPhoneBeat Beat);

	/** The source citation of a beat's placement. */
	static FString GetPhoneBeatSource(EGNPhoneBeat Beat);

	/**
	 * The beat gate: past the row's second, no cutscene, and (when the row has
	 * one) the player inside its zone.
	 *
	 * The time and cutscene terms are delegated to
	 * UGNAudioPlayMap::ShouldFireLevelCue, which already owns that predicate
	 * and its four-case test — a second copy of "a clock floor that must yield
	 * to a cutscene" is how the two paths would drift. The zone term is this
	 * map's own.
	 */
	static bool ShouldFirePhoneBeat(float ElapsedSeconds, float AtSeconds,
		bool bCutscenePlaying, bool bPlayerInZone);
};
