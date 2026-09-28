// Night with Grandpa — the audio TRIGGER MAP.
//
// A separate file from GNAudioDirector.* on purpose. The director is the
// MIXER: it knows how to stream a file, crossfade a bus, filter a source and
// report what it is playing. It does not know what a "beat" is, and it must not
// — the moment a design cue leaks into the mixer, the mixer stops being
// testable in isolation and every new beat becomes a change to the component
// that plays footsteps.
//
// So the split is:
//   GNAudioDirector  — HOW a sound is played. No design knowledge.
//   GNAudioPlayMap  — WHAT plays, and WHEN. All design knowledge, in one table.
//
// WHY A TABLE AND NOT CALL SITES
// A design beat that is written as a call site is a design beat that cannot be
// enumerated. The 42-beat coverage matrix in
// Research/audio_coverage_gap_2026-09-28.md is only maintainable if there is one
// row per beat somewhere, and a row is greppable, reviewable, and diffable in a
// way that a scattered set of PlayOneShot() calls is not. Every row also names
// the GDD line it serves, so "is this beat in the design?" is a lookup rather
// than an archaeology exercise.
//
// WHY IT IS A BlueprintFunctionLibrary AND NOT A SUBSYSTEM
// It holds no state. Every entry point resolves the two subsystems it needs
// (the director and the voice subsystem) from the world it is handed, so there
// is no Initialize to get wrong, no lifetime to get wrong, and no CDO to keep
// out of the tickable list. A stateless table should not be a subsystem.
//
// THE VOICE BOUNDARY — WHY THIS FILE AND NOT THE DIRECTOR
// GNAudioDirector's registry spans Audio/Generated/ and Audio/Music/ and
// deliberately does NOT span Audio/Voice/: the 44 XTTS lines are owned by
// UGNVoiceSubsystem, and the reason is documented in the director's own header
// (a REAPER audit of an earlier mix found voice sitting inside the ambience
// reverb bus). So the voice lane is reached HERE, through the subsystem that
// owns it, and never through the director. Routing a voice line through
// PlayOneShot would silently mix it into the spatial bed and undo that fix.
//
// GDD LINE NUMBERS
// Every row cites GDD.md by CURRENT line number. The coverage matrix cites a
// 170-line revision of the GDD; the file is now 175 lines and the numbers have
// all moved — e.g. listen mode is GDD.md:45 (matrix says :40), the silent fail
// state is :51 (matrix says :46), Grandpa's single canonical line is :66 (matrix
// says :61). Anyone reconciling this table against the matrix needs to know
// that, or they will conclude the two disagree when they do not.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNVoiceSubsystem.h"
#include "GNAudioPlayMap.generated.h"

class UGNAudioDirector;

/**
 * One named audio beat.
 *
 * Grouped by the phase of GDD.md §1/§9/§10 they belong to, in the order a night
 * actually reaches them. Count = None is the sentinel, as it is for
 * EGNVoiceLineId, so "no beat" is representable and a caller cannot accidentally
 * fire the first row.
 */
UENUM(BlueprintType)
enum class EGNBeatCue : uint8
{
	None = 0,

	// --- Phase 1, the park (GDD.md:33) ---
	ParkAmbience,				/**< Music bed for the park. GDD.md:33. */
	ParkOpening,				/**< "Grandpa?.. Is that you?" GDD.md:25. */
	CarouselTurnsByItself,		/**< The opening scare. GDD.md:25, :167. */
	GrandpaChecksCarousel,		/**< "I always check the carousel. Always." GDD.md:37. */
	IgnatHearsBoots,				/**< "I can hear his boots." GDD.md:66. */
	IgnatRainHidesSteps,			/**< "The rain hides my footsteps." GDD.md:46. */
	IgnatHeIsListening,			/**< "He stopped. He's listening." GDD.md:34. */

	// --- The night clock (GDD.md:49) ---
	HourZeroMark,				/**< 0:00, "just six hours till dawn". GDD.md:49. */
	HourMark,					/**< Every later hour boundary. GDD.md:49. */

	// --- Verbs (GDD.md:46-48) ---
	FlashlightFirstUse,			/**< "Never point it at his face." GDD.md:47. */
	HoldBreath,					/**< Cover + hold breath. GDD.md:48. */
	IgnatFlashlightWarning,		/**< GDD.md:47. */

	// --- The antagonist (GDD.md:64-67) ---
	GrandpaHush,				/**< "тс-с-с" — the chase/lunge incantation. GDD.md:66. */
	GrandpaBootsSoaked,			/**< "My boots are soaked." GDD.md:66. */
	GrandpaRain,					/**< "The rain... my rain." GDD.md:30. */
	GrandpaInWorkshop,			/**< "It's dark in the workshop." GDD.md:37. */

	// --- Grandma, by telephone (GDD.md:70, :167) ---
	GrandmaCallPickup,			/**< CS_INTRO's phone call. GDD.md:167. */
	GrandmaNotByWindow,			/**< "Don't sit by the window." GDD.md:70. */
	GrandmaFlashlight,			/**< "Your grandpa's flashlight is in the closet." GDD.md:21. */
	GrandmaGoodnight,			/**< "Kisses. Sleep tight, dear." GDD.md:21. */
	IgnatAnswersPhone,			/**< "Grandma, pick up..." GDD.md:70. */

	// --- Phase 2, the factory (GDD.md:34) ---
	FactoryAmbience,			/**< Music bed + foley. GDD.md:34. */
	FactoryFoley,				/**< Machines, leather, dryers, barrels. GDD.md:34. */
	IgnatSmellsLeather,			/**< "Leather. He worked here." GDD.md:37, :168. */
	IgnatDontMakeNoise,			/**< "Don't make noise... he hunts by sound." GDD.md:23. */

	// --- Phase 3, the tower (GDD.md:159) ---
	TowerAmbience,				/**< "the whole tower hums". GDD.md:159. */
	GrandpaClimbing,			/**< GDD.md:159. */

	// --- Phase 4, the flat (GDD.md:163) ---
	FlatAmbience,				/**< "the flat protects Ignat with familiar sounds". GDD.md:163. */
	HoldTheDoor,				/**< Ear to the door. GDD.md:163. */
	PeepholeWatch,				/**< Flashlight as a peephole. GDD.md:163. */

	// --- Chases (GDD.md:173-174) ---
	ChaseOneStart,				/**< Yard to the gates, heartbeat music. GDD.md:173. */
	ChaseTwoStart,				/**< The vertical tower climb. GDD.md:174. */
	ChaseSurvived,				/**< GDD.md:175. */

	// --- Terminal beats (GDD.md:51, :53) ---
	DoorWin,					/**< Phase 1 win: the entrance door. GDD.md:53. */
	DawnWin,					/**< Game win: 6:00. GDD.md:53. */
	DeathSilence,				/**< The fail state IS silence. GDD.md:51. Plays NOTHING. */
	Jumpscare,					/**< White noise on the scare. GDD.md:51. */

	// --- Cutscenes (GDD.md:167-169) ---
	CutsceneIntro,				/**< ~60 s, camera over the park. GDD.md:167. */
	CutsceneMidpoint,			/**< ~45 s, the work-order wall. GDD.md:168. */
	CutsceneFinale,				/**< ~90 s, rain stops, carousel stops. GDD.md:169. */

	// --- Menu (roadmap item 6, GDD.md:144) ---
	MenuTitle,					/**< Not a GDD beat. Roadmap item 6. */

	Count
};

/**
 * A static Blueprint library: the beat table, the dispatch, and the voice bridge.
 */
UCLASS()
class GRANDPANIGHT_API UGNAudioPlayMap : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Fires every layer this beat is composed of: the music bed (or a music
	 * crossfade-stop), a music-lane one-shot stinger, the SFX one-shot, and the
	 * voice line — each independently optional, because most beats want only one
	 * of them.
	 *
	 * Returns true when AT LEAST ONE layer actually played. A false is a normal
	 * outcome and is always logged with the reason: an asset that is absent, a
	 * beat that is deliberately silent by design, or no world. Nothing in this
	 * path is fatal, because audio must never be able to take a beat down with
	 * it.
	 *
	 * Idempotent-safe to call from a Blueprint every frame? NO. Unlike
	 * SetThreatState, a beat is an EVENT and firing it twice is two events. The
	 * guards live in the layers (the music bed is idempotent, the footstep rate
	 * limit is a gate), not here.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Beats")
	static bool FireBeat(EGNBeatCue Beat);

	/**
	 * Fades the music bus out, logging a reason. Separate from FireBeat because
	 * "the chase is over" and "the night is over" are events that end a cue
	 * rather than start one, and because GNAudioPlayMap must be able to stop
	 * music without inventing a fake beat row for it.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Beats")
	static void StopMusic(const FString& Reason);

	/**
	 * The stable name of a beat, e.g. "ChaseOneStart". Used as the log token and
	 * by the console trigger, so a grep can name a beat without a numeric
	 * ordinal — ordinals move, names do not.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio|Beats")
	static FName GetBeatName(EGNBeatCue Beat);

	/** The GDD line this beat serves, e.g. "GDD.md:173". Empty = no GDD beat. */
	UFUNCTION(BlueprintPure, Category = "Audio|Beats")
	static FString GetBeatGddRef(EGNBeatCue Beat);

	/**
	 * Fires a voice line through UGNVoiceSubsystem, which owns that lane.
	 *
	 * Exposed rather than kept private so a caller that has a line id but no
	 * beat row for it (a Blueprint event, a cutscene subtitle cue) can still
	 * reach voice WITHOUT going near the director's SFX bus.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Beats")
	static bool PlayVoiceLine(EGNVoiceLineId LineId);

	/**
	 * The listen-mode toggle, forwarded to the director.
	 *
	 * Here purely so a level Blueprint has ONE audio entry point: a designer
	 * wiring the Ctrl key should not have to know that listening is a mixer
	 * concern and beats are a table concern.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Beats")
	static void SetListenMode(bool bEnabled);

	UFUNCTION(BlueprintPure, Category = "Audio|Beats")
	static bool IsListenMode();
};
