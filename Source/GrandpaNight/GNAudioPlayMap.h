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
// It holds no state. Every entry point DISCOVERS the two subsystems it needs
// (the director and the voice subsystem) through ResolveWorld(), which walks
// GEngine->GetWorldContexts() for the first context that has a game instance —
// the library is handed nothing, and a Blueprint static call has nowhere to
// hand it anything. So there is no Initialize to get wrong, no lifetime to get
// wrong, and no CDO to keep out of the tickable list. A stateless table should
// not be a subsystem.
//
// THE VOICE BOUNDARY — WHY THIS FILE AND NOT THE DIRECTOR
// GNAudioDirector's registry spans Audio/Generated/ and Audio/Music/ and
// deliberately does NOT span Audio/Voice/: the 44 VoxCPM2 lines are owned by
// UGNVoiceSubsystem, and the reason is documented in the director's own header
// (a REAPER audit of an earlier mix found voice sitting inside the ambience
// reverb bus). So the voice lane is reached HERE, through the subsystem that
// owns it, and never through the director. Routing a voice line through
// PlayOneShot would silently mix it into the spatial bed and undo that fix.
//
// GDD LINE NUMBERS
// Every row cites GDD.md by CURRENT line number. Re-anchored 2026-12-06 against
// the file as it is on disk: 233 lines (`wc -l`), every anchor spotted by
// reading the cited line. The coverage matrix cites a 170-line revision, and
// the older header here was itself anchored to a 175-line revision — so the
// whole table was two revisions stale, not one. The mapping a reader needs
// when comparing against the matrix: listen mode is GDD.md:89 (matrix says
// :40), the silent fail state is :95 (matrix says :46), Grandpa's single
// canonical line is :110 (matrix says :61). Anyone reconciling this table
// against the matrix needs to know that, or they will conclude the two
// disagree when they do not.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNVoiceSubsystem.h"
#include "GNAudioPlayMap.generated.h"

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

	// --- Phase 1, the park (GDD.md:77) ---
	ParkAmbience,				/**< Music bed for the park. GDD.md:77. */
	ParkOpening,				/**< "Grandpa?.. Is that you?" GDD.md:69. */
	CarouselTurnsByItself,		/**< The opening scare. GDD.md:69, :225. */
	GrandpaChecksCarousel,		/**< "I always check the carousel. Always." GDD.md:81. */
	IgnatHearsBoots,				/**< "I can hear his boots." GDD.md:110. */
	IgnatRainHidesSteps,			/**< "The rain hides my footsteps." GDD.md:90. */
	IgnatHeIsListening,			/**< "He stopped. He's listening." GDD.md:89. */

	// --- The night clock (GDD.md:87) ---
	HourZeroMark,				/**< 0:00, "just six hours till dawn". GDD.md:87. */
	HourMark,					/**< Every later hour boundary. GDD.md:87. */

	// --- Verbs (GDD.md:90-92) ---
	FlashlightFirstUse,			/**< "Never point it at his face." GDD.md:91. */
	HoldBreath,					/**< Cover + hold breath. GDD.md:92. */
	IgnatFlashlightWarning,		/**< GDD.md:91. */

	// --- The antagonist (GDD.md:108-111) ---
	GrandpaHush,				/**< "тс-с-с" — the chase/lunge incantation. GDD.md:110. */
	GrandpaBootsSoaked,			/**< "My boots are soaked." GDD.md:110. */
	GrandpaRain,					/**< "The rain... my rain." GDD.md:67. */
	GrandpaInWorkshop,			/**< "It's dark in the workshop." GDD.md:78. */

	// --- Grandma, by telephone (GDD.md:113-114, :225) ---
	GrandmaCallPickup,			/**< CS_INTRO's phone call. GDD.md:113, :225. */
	GrandmaNotByWindow,			/**< "Don't sit by the window." GDD.md:114. */
	GrandmaFlashlight,			/**< "Your grandpa's flashlight is in the closet." GDD.md:65. */
	GrandmaGoodnight,			/**< "Kisses. Sleep tight, dear." GDD.md:114. */
	IgnatAnswersPhone,			/**< "Grandma, pick up..." GDD.md:114. */

	// --- Phase 2, the factory (GDD.md:78) ---
	FactoryAmbience,			/**< Music bed + foley. GDD.md:78. */
	FactoryFoley,				/**< Machines, leather, dryers, barrels. GDD.md:78. */
	IgnatSmellsLeather,			/**< "Leather. He worked here." GDD.md:78, :226. */
	IgnatDontMakeNoise,			/**< "Don't make noise... he hunts by sound." GDD.md:67. */

	// --- Phase 3, the tower (GDD.md:204) ---
	TowerAmbience,				/**< "the whole tower hums". GDD.md:204. */
	GrandpaClimbing,			/**< GDD.md:204. */

	// --- Phase 4, the flat (GDD.md:208) ---
	FlatAmbience,				/**< "the flat protects Ignat with familiar sounds". GDD.md:208. */
	HoldTheDoor,				/**< Ear to the door. GDD.md:208. */
	PeepholeWatch,				/**< Flashlight as a peephole. GDD.md:208. */

	// --- Chases (GDD.md:231-232) ---
	ChaseOneStart,				/**< Yard to the gates, heartbeat music. GDD.md:231. */
	ChaseTwoStart,				/**< The vertical tower climb. GDD.md:232. */
	ChaseSurvived,				/**< GDD.md:233. */

	// --- Terminal beats (GDD.md:95, :97) ---
	DoorWin,					/**< Phase 1 win: the entrance door. GDD.md:97. */
	DawnWin,					/**< Game win: 6:00. GDD.md:97. */
	DeathSilence,				/**< The fail state IS silence. GDD.md:95. Plays NOTHING. */
	Jumpscare,					/**< White noise on the scare. GDD.md:95. */

	// --- Cutscenes (GDD.md:225-227) ---
	CutsceneIntro,				/**< ~60 s, camera over the park. GDD.md:225. */
	CutsceneMidpoint,			/**< ~45 s, the work-order wall. GDD.md:226. */
	CutsceneFinale,				/**< ~90 s, rain stops, carousel stops. GDD.md:227. */

	// --- Menu (roadmap item 6, GDD.md:189) ---
	MenuTitle,					/**< Not a GDD beat. Roadmap item 6 (GDD.md:189). */

	Count
};

/**
 * One row of the LEVEL-CUE table: a beat that fires once a level's night clock
 * has reached a given second, provided no cutscene is playing.
 *
 * A plain struct, not a USTRUCT, for the same reason GNPlayMapPrivate::FGNBeatRow
 * is one: it is build-time data with no Blueprint surface, and the table is
 * read by C++ (the game mode's Tick, and the tests) rather than by a level.
 *
 * `Level` is the CLEAN map name — "L_ParkNight", never "UEDPIE_0_L_ParkNight" —
 * because the game mode resolves it through
 * UGameplayStatics::GetCurrentLevelName(this, true) with bRemovePrefixString at its default,
 * the same call AGrandpaNightGameMode::SpawnCutsceneEndpoint and
 * ShouldPresentMainMenu already use.
 */
struct FGNLevelCueRow
{
	/** Clean map name this row belongs to. */
	FName Level;

	/** Night-clock second (NightElapsedSeconds) at which the row becomes eligible. */
	float AtSeconds = 0.0f;

	/** The beat to fire. Its voice is read through GetBeatVoiceId. */
	EGNBeatCue Beat = EGNBeatCue::None;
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

	/** The GDD line this beat serves, e.g. "GDD.md:231". Empty = no GDD beat. */
	UFUNCTION(BlueprintPure, Category = "Audio|Beats")
	static FString GetBeatGddRef(EGNBeatCue Beat);

	// ---------------------------------------------------------------------
	// LEVEL CUES — added by the w14 voice-trigger lane.
	//
	// A level cue is a voice beat that fires from the NIGHT CLOCK rather than
	// from a player action: ParkOpening at 10 s on the park, the two factory
	// lines at 10 s and 13 s, and HourZeroMark on the tower (the only level
	// with no cutscene, so the only level where the clock can own Ignat03 —
	// see AGrandpaNightGameMode::PlayNightClockBeat).
	//
	// The table lives here, beside the beat table, for the same reason the
	// beat table does: "when does this line play" must be one readable list,
	// not a set of call sites scattered through Tick.
	//
	// NOT a UFUNCTION set. UHT cannot carry a plain struct through a
	// Blueprint signature, and Blueprint has no consumer for this table —
	// the game mode's Tick is the only shipping reader.
	// ---------------------------------------------------------------------

	/** Number of rows in the level-cue table. */
	static int32 NumLevelCues();

	/** Reads row Index. Returns false (Out untouched) for an out-of-range index,
	 *  the same null-instead-of-shifted-row contract FindRow uses. */
	static bool GetLevelCue(int32 Index, FGNLevelCueRow& Out);

	/**
	 * The level-cue gate: past the row's second, and no cutscene.
	 *
	 * Copied deliberately from UGNHudWidget::ShouldRevealObjective, which
	 * already solves exactly this shape (a time floor that must yield to a
	 * cutscene) and is covered by a four-case headless test. The cutscene half
	 * is load-bearing here for the same measured reason it is there: a new
	 * voice line REPLACES the active one (UGNVoiceSubsystem::PlayVoiceLine
	 * stops the current line), so a cue that fired on top of CS_01's
	 * `grandpa_02` at t=7.0 would cut a delivered line mid-word.
	 */
	static bool ShouldFireLevelCue(float ElapsedSeconds, float AtSeconds, bool bCutscenePlaying);

	/**
	 * The voice line a beat's row carries, or None.
	 *
	 * This is the read seam the tests were missing: without it a row silently
	 * repointed to Voice=None keeps every FireBeat-returns-true assertion
	 * green, because FireBeat can return true off a music or SFX layer while
	 * the voice arm does nothing. Read-only; no behaviour change.
	 */
	static EGNVoiceLineId GetBeatVoiceId(EGNBeatCue Beat);

	/**
	 * The generated-lane SFX id a beat's row resolves to, or NAME_None.
	 *
	 * The read seam that makes the carousel wiring assertable: a row silently
	 * repointed to SfxClip=NAME_None keeps every FireBeat-returns-true assertion
	 * green whenever the beat has another layer (voice, music), which three of
	 * the carousel rows do. Read-only; no behaviour change.
	 */
	static FName GetBeatSfxClip(EGNBeatCue Beat);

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
