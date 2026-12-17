// Night with Grandpa — survival GameMode.
// The loop: survive from midnight to 6 AM. Grandpa hunts by sound.
// Flashlight at range scares him; light in his eyes up close kills you.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"

class APlayerStart;
class AController;
#include "GNGameTypes.h"
// EGNBeatCue and FGNLevelCueRow, for the voice-trigger layer below. Included
// rather than forward-declared because GetVoiceTriggerFireCount is a UFUNCTION
// whose parameter type UHT must be able to resolve; the play-map header is
// declaration-only and pulls in no state.
#include "GNAudioPlayMap.h"
// FTimerHandle, for the nav-projection retry loop. CoreMinimal does not carry
// it on every configuration, and naming the header is cheaper than discovering
// that in a build.
#include "TimerManager.h"
#include "GrandpaNightGameMode.generated.h"

class AGNCharacter;
class AGNThreat;
class UGNMenuSystem;
class UUserWidget;
class UGNAudioDirector;
class AGNCutsceneEndpoint;
class UGNHudWidget;
class UGNLoadingScreen;
class UGNGameUserSettings;

/**
 * Where the night has got to.
 *
 * WHY THIS IS A NEW ENUM AND NOT A FLAG ON bNightOver
 * ----------------------------------------------------
 * `IsNightOver()` (GrandpaNightGameMode.h:45) has always been true for BOTH
 * outcomes, because FinishNight() set it for both (GrandpaNightGameMode.cpp:185
 * before this pass). That is exactly the gap the PIE harness reports at
 * `_staging/build/verify_loop.py:1466-1467` ("IsNightOver() alone cannot tell a
 * win from a loss") and again at :1585-1586, and it is why S20 and S24 each have
 * to pair `is_night_over()` with `pawn.is_dead()` from the outside. A single
 * bool cannot be a discriminator, so the state is a value.
 *
 * The four terminal beats and what each one is FOR:
 *   Jumpscare — the scare. NOT terminal: the night is already lost, but the beat
 *               still has to run, because the Grab one-shot it exists to show
 *               needs real time on screen (Research/threat_anim_pie_2026-09-27.md
 *               F9: SetState(Attack) used to hide Grandpa in the same frame the
 *               lunge was issued).
 *   Death     — the death beat is committed. Terminal for the beat chain.
 *   Win       — survived to 6:00. Terminal.
 *   Lose      — caught. Terminal, and mutually exclusive with Win.
 *
 * Death and Lose are two lines out of ONE transition on purpose. `state=Death`
 * answers "is the death presentation committed?", `state=Lose` answers "what was
 * the night's result?". They are different facts with different consumers — the
 * death screen wants the first, a results/replay system wants the second — and
 * the harness needs one greppable line each.
 *
 * Death does NOT persist as the reported state: CommitDeath sets it and then
 * calls ResolveLose, which overwrites it, both inside one call chain. That is
 * deliberate — being caught IS the loss, and collapsing them is what guarantees a
 * single path to a single result. Death stays readable in two places, both of
 * them deliberate: from inside OnDeathCommitted, which fires while the state is
 * still Death, and in the `[GNLog] ... state=Death` line. Read
 * GetNightOutcome() for the result; read GetTerminalState() for the phase.
 *
 * `bNightOver` remains the single RESULT latch and is deliberately not replaced
 * by this enum: IsNightOver() is already public Blueprint API that the shipped
 * Blueprint hooks and the harness both read, and changing its meaning would be a
 * behaviour change. It keeps meaning "the night has a result".
 */
UENUM(BlueprintType)
enum class EGNTerminalState : uint8
{
	/** The night is running. */
	None		UMETA(DisplayName = "None (night running)"),
	/** The scare beat is playing. Non-terminal. */
	Jumpscare	UMETA(DisplayName = "Jumpscare (scare beat playing)"),
	/** The death beat is committed; the night is lost. */
	Death		UMETA(DisplayName = "Death (death beat committed)"),
	/** Survived to 6:00. Terminal. */
	Win			UMETA(DisplayName = "Win (survived to dawn)"),
	/** Caught by Grandpa. Terminal. */
	Lose		UMETA(DisplayName = "Lose (caught)")
};

/** The two chases of GDD §12 (GDD.md:166-170). None = no beat running. */
UENUM(BlueprintType)
enum class EGNChaseBeat : uint8
{
	None		UMETA(DisplayName = "None — no chase running"),
	YardSprint	UMETA(DisplayName = "CHASE_1 — Phase 1 to 2, yard sprint to the factory gates"),
	TowerClimb	UMETA(DisplayName = "CHASE_2 — Phase 3 to 4, vertical climb up the tower")
};

/** How a chase beat resolved. GDD.md:170 makes two of these losses. */
UENUM(BlueprintType)
enum class EGNChaseOutcome : uint8
{
	None		UMETA(DisplayName = "None — no chase has resolved yet"),
	Escape		UMETA(DisplayName = "Escape — reached the gates / the top"),
	LosesHim	UMETA(DisplayName = "Lost him — the gap grew past the limit"),
	Timeout		UMETA(DisplayName = "Timeout — the beat ran out of time"),
	Captured	UMETA(DisplayName = "Captured — he reached you"),
	/** The night itself ended (dawn or a lose) while the beat was still open.
	 *  Appended last so existing serialized values keep their ordinals.
	 *  FinishNight closes an overlapping beat with this instead of reusing
	 *  Timeout, which would claim the beat ran out of time when it did not. */
	NightEnded	UMETA(DisplayName = "Night ended — a result closed the beat")
};

/**
 * Everything one chase beat needs, as data.
 *
 * A USTRUCT rather than a dozen named properties because the two beats are
 * genuinely a TABLE — same columns, different values — and a table is the only
 * shape in which "are CHASE_1 and CHASE_2 actually different beats?" is a
 * question with an answer. AGrandpaNightGameMode::ChaseBeatRules is populated
 * from the GDD in the constructor and is EditAnywhere, so a level can retune or
 * add a beat with no recompile. GNChaseTests.cpp reads the CDO's array, so a
 * designer changing a number here changes what the tests assert against: the
 * test cannot drift from the design it is supposed to police.
 */
USTRUCT(BlueprintType)
struct FGNChaseBeatRule
{
	GENERATED_BODY()

	/** Game hour (0..6, 0 = midnight) at which this beat fires — the Phase 1->2
	 *  and Phase 3->4 handoffs of GDD.md:168-169. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float TriggerGameHour = 0.0f;

	/** Seconds the beat lasts before it resolves as Timeout. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float DurationSeconds = 20.0f;

	/** The threat state this beat is DESIGNED around. Declared, logged and
	 *  asserted — and deliberately NOT forced; see StartChaseBeat for why. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	EGNThreatState ExpectedThreatState = EGNThreatState::Charge;

	/** Stamina pool in seconds for this beat. The two beats differ on purpose;
	 *  see the header block on AGrandpaNightGameMode. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float StaminaPoolSeconds = 6.0f;

	/** Seconds of not-sprinting to refill the pool from empty. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float StaminaRecoverySeconds = 12.0f;

	/** Success gate as DISTANCE FROM THE BEAT'S ORIGIN, in cm. CHASE_1 is the
	 *  yard — «через двор к воротам завода», GDD.md:168 — so it is a radius.
	 *  CHASE_2 is the tower climb, so it is a HEIGHT and the horizontal term is
	 *  ignored: the deck pitch is 420 cm (GNThreat.h:120), so 2400 cm is about
	 *  six decks up. A zero height on a row is what tells the two shapes apart
	 *  at runtime, which is why there is no second enum. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float EscapeRadiusCm = 0.0f;

	/** CHASE_2 only: how far up, in cm from the beat origin's Z, counts as
	 *  escaped. Zero for a radial beat. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float EscapeHeightCm = 0.0f;

	/** GDD.md:170 «Провал погони если Дед потерял (дистанция + время)».
	 *  Measured player-to-threat, NOT from the beat origin: it is HE who loses
	 *  YOU. The two references are deliberately different, and the tension
	 *  between them is the beat — run for the gates to escape, but not so far
	 *  that you break contact. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float LoseDistanceCm = 4500.0f;

	/** Seconds the gap must stay open before it counts as losing him, so one
	 *  bad corner cannot end a 20-second beat. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float LoseGraceSeconds = 3.0f;
};

/**
 * The night's RESULT, which is a strictly coarser thing than EGNTerminalState
 * and is the only one of the two that never gets overwritten.
 *
 * It exists because Death is transient: CommitDeath sets Death and then calls
 * ResolveLose, so the state a caller sees after the death chain finishes is Lose
 * and never Death. A result screen that wants "did he make it" wants this, not
 * the phase. Deriving it from EGNTerminalState is exact, not a guess — Win and
 * Lose are both terminal and neither is ever replaced.
 */
UENUM(BlueprintType)
enum class EGNNightOutcome : uint8
{
	/** The night is still running. */
	None		UMETA(DisplayName = "None (night running)"),
	/** Reached 6:00. */
	Survived	UMETA(DisplayName = "Survived to dawn"),
	/** Caught by Grandpa. */
	Caught		UMETA(DisplayName = "Caught")
};

/**
 * Master of the night. Owns the clock, the phases and the rules.
 */
UCLASS()
class GRANDPANIGHT_API AGrandpaNightGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AGrandpaNightGameMode();

	/** Player access for the threat. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Player")
	AGNCharacter* GetPlayerCharacter() const { return PlayerCharacter; }

	// ======================================================================
	// DEFEND - rain masking and the hidden-breath loudness.
	//
	// RAIN MASKING'S VALUE IS OWNED BY THE DIFFICULTY PRESET (w25). At night
	// start BeginPlay pushes ResolveRainMaskingFactor(GetGNSettings(),
	// RainMaskingFactor) to the character, which is a neutral receiver (its
	// own default is 1.0). The RainMaskingFactor UPROPERTY below is the
	// fallback only when no settings object exists (commandlet, headless
	// fixture); with settings it is the persisted preset's RainMaskingFactor.
	// The alternatives were rejected in design_defend.md §4.3: reading the
	// audio bed's clip name couples a gameplay number to an asset id, a CVar
	// would be a second owner, and an occlusion model in the character would
	// be a second hearing model.
	// ======================================================================

	/** Fallback multiplier applied to every footstep and landing the player
	 *  emits, used only when no UGNGameUserSettings object exists. When
	 *  settings exist, the persisted difficulty preset owns the number:
	 *  Easy 0.60 / Normal 0.75 / Horror 0.85 / Nightmare 0.95
	 *  (GNDifficultyProfile.cpp; DIFFICULTY_MODEL.md:221). The 0.75 default
	 *  here is the Normal column. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Defend")
	float RainMaskingFactor = 0.75f;

	/** The rain-masking multiplier BeginPlay pushes at night start: the
	 *  preset's RainMaskingFactor when Settings exists, else Fallback (the
	 *  RainMaskingFactor UPROPERTY above). Pure and public so a test can pin
	 *  the wiring without a world. */
	static float ResolveRainMaskingFactor(const UGNGameUserSettings* Settings, float Fallback);

	/** The emitted loudness at which GDD.md:92's «слышно Деду, если тот в 3 м»
	 *  is true: HideBreathAudibleCm / the LIVE threat's HearingRange
	 *  (0.075 at 300 / 4000).
	 *
	 *  Reads the threat LIVE rather than the CDO, for the same reason the chase
	 *  lure does (StartChaseBeat): BP_Threat may override HearingRange, and a
	 *  CDO-derived constant would then describe a different antagonist than the
	 *  one in the level. Falls back to the CDO only when there is no threat to
	 *  ask, which is a headless fixture and not a shipped state. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Defend")
	float GetHideBreathLoudness() const;

	// ======================================================================
	// GDD §12 — ПОГОНИ. See the EGNChaseBeat / FGNChaseBeatRule docs above.
	//
	// OWNERSHIP, ARGUED. The GameMode owns the gate; the character owns the
	// body. In order of weight:
	//
	//  1. The gate's VALUE is a level-design fact — which beat, at which hour,
	//     for how long. This class is the only object already holding all three
	//     inputs: the night clock (CurrentGameHour), the threat (Threat) and
	//     the player (PlayerCharacter). A gate owned by the character can only
	//     be raised by something outside, and "something outside" is exactly
	//     what was missing: before this pass nothing in the module ever called
	//     the setter, so the loudness axis topped out at walk 0.55 against a
	//     ChargeHearingThreshold of 0.75 and sprint was unreachable.
	//  2. The competing owner was the character's own noise/stamina logic, and
	//     it loses for a gameplay reason. GDD.md:41 makes sprint LOUD
	//     («Бег (Shift) — на 120 м, почти самоубийство»): sprinting is what
	//     CAUSES a charge, not what a chase is. If noise opened the chase,
	//     every panicked sprint in the park would open a window and the beat
	//     would become a symptom of the player's fear. Noise belongs to
	//     AGNThreat and already works (GNThreat.cpp:700); untouched here.
	//  3. Stamina stays in the character because stamina IS the body: its Tick
	//     integrates the pool against DeltaSeconds and writes MaxWalkSpeed.
	//     Hoisting it would create a second per-frame writer of body state —
	//     a larger version of the bug being fixed.
	//
	// ONE WRITER. StartChaseBeat/EndChaseBeat are the only callers of
	// AGNCharacter::SetChaseGateOpen, and that is the only writer of
	// bChaseGateOpen. There is deliberately no BlueprintCallable on this half:
	// a chase a level can open two different ways is a chase no test can
	// reproduce, which is the exact shape of the flag that was dead.
	// ======================================================================

	/** The beat table. Two rows by default, from GDD §12. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	TArray<FGNChaseBeatRule> ChaseBeatRules;

	/** Does opening a beat make a NOISE at the player's position?
	 *
	 *  WHY THIS EXISTS, and it is a correction measured in a packaged build
	 *  (w92 run E, 2026-11-05): a beat used to change the music, open the
	 *  sprint gate and write its evidence line, and the antagonist - who only
	 *  ever moves on what he HEARS - was told nothing. A player who walked
	 *  19 m back and then stood still won the night with both beats resolving
	 *  on their gates (`_staging/w92_runE.log:2039`/`:2178`,
	 *  `night survived ... elapsed_s=359.939` at `:2381`). A scheduled chase
	 *  that cannot reach a silent player is not a chase; it is a stinger.
	 *
	 *  This does NOT force the AI's state. That contract is unchanged and
	 *  still asserted (`Tests/GNChaseTests.cpp:81-82`,
	 *  NightWithGrandpa.GNChase.Beats.ThreatStateMappingIsDeclaredNotForced):
	 *  the beat reports a hearing stimulus through the real sense, exactly as
	 *  a sprint footstep does, and the AI decides what to make of it. The
	 *  loudness derived from the reach below is sprint-class on purpose - the
	 *  beat hands the player a sprint pool, so the antagonist answering a
	 *  sprint-class noise is the rule the player already lives under.
	 *
	 *  One property, defaulted on, so turning it off is one edit and no code
	 *  archaeology. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	bool bChaseEmitsLure = true;

	/** How far the beat's opening noise must carry, in cm.
	 *
	 *  A REACH, not a loudness, and that distinction is the first version's
	 *  bug: `ChaseLureLoudness = 1.65` carried 1.65 x HearingRange = 6 600 cm,
	 *  and the packaged run opened CHASE_1 at `contact=6676cm` - 76 cm past the
	 *  reach, so the antagonist never heard the beat at all
	 *  (`_staging/w93_lure_run1.log:2048` `contact=6676cm`, `:2049`
	 *  `chase lure ... reach=6600cm`, `:2060` the beat ends with him still in
	 *  `threatState=Wander`). A threshold that is 76 cm short is
	 *  indistinguishable from no threshold at all.
	 *
	 *  8 000 is the park's own span, not a round number chosen for comfort:
	 *  the WORST opening measured across the two packaged runs is 6 883 cm
	 *  (`_staging/w93_lure_run2.log:2050`; run A opened 2 058 cm nearer at
	 *  `_staging/w93_lure_run.log:2045`), the park's wander box spans roughly
	 *  y = -3 000..4 500 against the spawn, and CHASE_1's own escape radius is
	 *  6 000. The loudness is computed at emission from AGNThreat::HearingRange
	 *  using the engine's own linear test — `HearingRange * Loudness` is the
	 *  audible distance, quoted from AISense_Hearing.cpp:147 at
	 *  GNThreat.h:81-86 — so the range stays owned by the threat and is never
	 *  restated here: a beat with no threat (or an unset range) emits no lure
	 *  rather than falling back to a copy of GNThreat's default. Pinned by
	 *  NightWithGrandpa.GNChase.Beats.ChaseLureReachesItsOwnGates, which reads
	 *  the loudness the character was actually asked to report and re-checks it
	 *  against a second hearing range so a constant cannot pass. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Chase")
	float ChaseLureReachCm = 8000.0f;

	/** How many lures the night has emitted. Evidence for the test and the
	 *  [GNLog] line; not a gameplay value. */
	int32 ChaseLureCount = 0;

	/** True while a beat is running. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	bool IsChaseActive() const { return ActiveChaseBeat != EGNChaseBeat::None; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	EGNChaseBeat GetActiveChaseBeat() const { return ActiveChaseBeat; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	EGNChaseOutcome GetLastChaseOutcome() const { return LastChaseOutcome; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	EGNChaseBeat GetLastChaseBeat() const { return LastChaseBeat; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	float GetChaseElapsedSeconds() const { return ChaseElapsedSeconds; }

	/** 0..1 through the running beat, for a chase HUD timer. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	float GetChaseProgress() const;

	/** Player-to-threat distance right now, 0 when either actor is absent. One
	 *  function rather than two expressions, because the chase log lines and
	 *  the Lose test both read it and must not be able to disagree. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	float GetChaseContactDistance() const;

	/** Has the running beat ever had the player inside its own lose distance?
	 *
	 *  Public because the gate it unlocks is the difference between a beat you
	 *  survived and a beat you were never in; GNChaseTests.cpp asserts both
	 *  halves through it. See bChaseContactEstablished, private below, for the
	 *  packaged-run measurement that made it necessary. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Chase")
	bool HasChaseContactBeenEstablished() const { return bChaseContactEstablished; }

	/** The rule row for a beat, or nullptr when the level authored none. Public
	 *  so GNChaseTests.cpp walks the same accessor the runtime does — that is
	 *  what stops the test asserting against a fiction.
	 *
	 *  Deliberately NOT a UFUNCTION. Blueprint cannot return a pointer to a
	 *  USTRUCT, and UHT rejects the declaration outright ("Inappropriate '*'
	 *  on variable of type 'FGNChaseBeatRule', cannot have an exposed pointer
	 *  to this type"). Nothing in Blueprint needs it: the beat table is
	 *  authored as data, and C++ is the only consumer. */
	const FGNChaseBeatRule* FindChaseBeatRule(EGNChaseBeat Beat) const;

	/** Opens a beat. Public, and C++-only by design: the night clock calls it
	 *  automatically, and a level with a bespoke trigger can call it too, but
	 *  there is exactly one entry and therefore exactly one writer of the
	 *  character's gate.
	 *
	 *  Why the threat's state is DECLARED and not FORCED. GDD.md:168 puts
	 *  CHASE_1 in Charge and GDD.md:169 has CHASE_2 following up a ladder.
	 *  AGNThreat::SetState is private to GNThreat.cpp — outside this change set
	 *  — and forcing it would be wrong anyway: a chase that dragged the AI into
	 *  Charge by fiat would delete the noise ladder the stealth game runs on.
	 *  So the mapping stays data, GNChaseTests.cpp asserts it, and the [GNLog]
	 *  chase lines print the threat's ACTUAL state beside it — strictly more
	 *  useful than a forced state, because a mismatch between "the beat wanted"
	 *  and "he actually did" is exactly what a PIE run needs to see.
	 *
	 *  What the beat DOES do is make itself heard: bChaseEmitsLure reports a
	 *  sprint-class noise at the player's position through the real hearing
	 *  sense, so a player who stands still is still hunted by a beat that is
	 *  scheduled to hunt them. The AI's state is written by its own perception
	 *  and nothing else. This paragraph used to argue that reaching a silent
	 *  player would be wrong; a packaged run showed the opposite failure — a
	 *  night won by standing still — and the lure is the correction.
	 *
	 *  Returns TRUE iff the beat actually opened. Every refusal (no rule row,
	 *  another beat already active) logs and returns false, and the caller must
	 *  treat false as "not started": CheckChaseTriggers only marks a row fired
	 *  on true, so a trigger that arrives during an open beat is deferred
	 *  instead of being consumed (RV04-04). */
	bool StartChaseBeat(EGNChaseBeat Beat);

	/** Closes a beat and records how it went. The only caller of
	 *  AGNCharacter::SetChaseGateOpen(false). */
	void EndChaseBeat(EGNChaseOutcome Outcome);

	/** Fired at the end of StartChaseBeat, AFTER the [GNLog] chase start line.
	 *
	 *  Why an event and not a log-only path: the beat table is data, so a level
	 *  that wants a stinger, a camera move or a Sequencer cue on a specific beat
	 *  should not have to edit C++. The evidence line is printed first so a
	 *  Blueprint that reacts cannot precede the log entry it is reacting to. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Chase")
	void OnChaseBeatStarted(EGNChaseBeat Beat);

	/** Fired at the end of EndChaseBeat, AFTER the [GNLog] chase end line, with
	 *  the beat that just closed and how it resolved. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Chase")
	void OnChaseBeatResolved(EGNChaseBeat FinishedBeat, EGNChaseOutcome Outcome);

	/** The chase half of Tick, split from the trigger half because the triggers
	 *  are two comparisons against the clock that must run every frame while
	 *  the update only does work while a beat is open. */
	void CheckChaseTriggers();
	void UpdateChase(float DeltaSeconds);

	// ======================================================================
	// VOICE TRIGGERS (w14) — the P1-10 caller layer.
	//
	// WHY THIS LIVES IN THE GAME MODE. The play map already authors a row for
	// almost every unwired voice line; what was missing was a caller. The
	// night clock and the player state this layer reads are both owned here
	// (CurrentGameHour / NightElapsedSeconds / PlayerCharacter), so the caller
	// belongs here too — no second audio system, and every dispatch still goes
	// through UGNAudioPlayMap::FireBeat.
	//
	// The three triggers, and where each condition comes from:
	//   * LEVEL CUES — the table in GNAudioPlayMap.cpp, gated on the night
	//     clock and vetoed by a running cutscene (ShouldFireLevelCue).
	//   * FLASHLIGHT — the first bOn of the night, from NotifyFlashlightToggled.
	//   * SPRINT / CAROUSEL — polled state, latched once per night.
	//
	// Every latch is a bool plus a monotonic per-beat dispatch counter. The
	// counter is the observation seam: a test can prove "the flashlight beat
	// was dispatched exactly once" without parsing the process log, which the
	// automation controller owns (the same reason TerminalAuditLog exists).
	// ======================================================================

	/**
	 * Fires this level's unbilled level cues whose second has arrived.
	 *
	 * `CurrentLevelName` is PASSED IN rather than read here, for the reason
	 * ShouldPresentMainMenu passes its level list in: a headless test world has
	 * no meaningful map name, and a gate whose input cannot be varied from a
	 * test is a gate only ever observed along one path.
	 */
	void CheckLevelVoiceCues(const FString& CurrentLevelName);

	/**
	 * The two state-polled latches: the sprint rising edge and the carousel
	 * proximity. Same passed-in level name as above; the carousel cue is
	 * park-only.
	 */
	void CheckStateVoiceTriggers(const FString& CurrentLevelName);

	/** Pure rising-edge predicate for the sprint cue: first false -> true of
	 *  the night, once. Static and world-free so the contract is assertable. */
	static bool ShouldFireSprintCue(bool bAlreadyFired, bool bWasSprinting, bool bIsSprinting);

	/** Pure carousel predicate: park only, and within RadiusCm of the park
	 *  origin in 2D. `<=` is deliberate — the boundary is inside. */
	static bool ShouldFireCarouselCue(const FString& CurrentLevelName, const FVector& PlayerLocation, float RadiusCm);

	/** The play-map cue a chase beat fires. One mapping, read by both
	 *  PlayChaseMusicBeat and the double-ownership test, so the test observes
	 *  the shipped mapping instead of a copy of it. None = no cue. */
	static EGNBeatCue ChaseMusicCue(EGNChaseBeat Beat);

	/** The beat each latch fires. Named constants so the double-ownership test
	 *  reads the same value the runtime dispatches, not a transcription. */
	static constexpr EGNBeatCue FlashlightCueBeat = EGNBeatCue::FlashlightFirstUse;
	static constexpr EGNBeatCue RainCueBeat = EGNBeatCue::IgnatRainHidesSteps;
	static constexpr EGNBeatCue CarouselCueBeat = EGNBeatCue::CarouselTurnsByItself;

	/** How many times this night's voice-trigger layer dispatched Beat.
	 *  Observation seam, never branched on by gameplay. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Debug")
	int32 GetVoiceTriggerFireCount(EGNBeatCue Beat) const;

	/** Stable, greppable beat name, mirroring GNThreat.cpp's GNThreatStateName.
	 *  Same reason: UEnum::GetValueAsString resolves StaticEnum<T>(), which
	 *  does not link in this module, and a hand-rolled table pins one string
	 *  per beat for the PIE evidence. */
	static const TCHAR* GNChaseBeatName(EGNChaseBeat Beat);

	/** --- Night clock --- */
	// One real minute twenty = one game hour by default: 80 s/hour, so the
	// six-hour night is 6 x 80 = 480 s — the GDD's 8 real minutes (GDD.md:93).
	// Owner ruling P1-2, 2026-12-08: "EIGHT — retune to 80 s/game-hour".
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Night")
	float RealSecondsPerGameHour = 80.0f;

	/** Current game hour, 0..6 where 0 = midnight. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Night")
	float GetCurrentGameHour() const { return CurrentGameHour; }

	/** Normalized night progress 0..1 for UI. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Night")
	float GetNightProgress() const;

	/** True once the clock passes 6 AM — the sun rises, you won. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Night")
	bool IsNightOver() const { return bNightOver; }

	/**
	 * Where the night has got to. This is the discriminator IsNightOver() is
	 * not: a win is Win, a caught death is Death-then-Lose, and None means the
	 * night is still running.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Terminal")
	EGNTerminalState GetTerminalState() const { return TerminalState; }

	/**
	 * The night's result, and the read a results screen should use.
	 *
	 * IsNightOver() cannot answer this — it is true for both outcomes — which is
	 * the gap the PIE harness names at verify_loop.py:1466-1467 and :1585-1586,
	 * where S20 and S24 each have to pair it with pawn.is_dead() from outside.
	 * This is that discriminator, on the inside.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Terminal")
	EGNNightOutcome GetNightOutcome() const;

	/** Real seconds of night elapsed, accumulated from the same DeltaSeconds as
	 *  CurrentGameHour. Reported in every terminal log line so a logged
	 *  `elapsed_s` can be checked against RealSecondsPerGameHour * 6.
	 *  A second accumulator rather than CurrentGameHour * RealSecondsPerGameHour
	 *  because the rate is EditAnywhere and is changed mid-night by the PIE
	 *  harness (verify_loop.py:1518-1519), which would make the derived figure
	 *  disagree with the wall clock it is supposed to describe. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Night")
	float GetNightElapsedSeconds() const { return NightElapsedSeconds; }

	/** --- Terminal states: jumpscare, death, win, lose --- */

	/**
	 * Length of the scare beat, in seconds.
	 *
	 * 0.8 s is the Grab sequence's own length: the beat exists to give that
	 * one-shot time to render (threat_anim_pie_2026-09-27.md F9), so it must not
	 * be shorter than the clip. AGENTS.md §3.2 records Grab as 24 frames at
	 * 30 fps = 0.80 s, and §6 step 3 of that diagnosis lists `len=0.80s` as the
	 * value the runtime log must print.
	 * UNVERIFIED: 0.80 s, because threat_anim_pie_2026-09-27.md §8 still marks
	 * the sequence lengths as unmeasured from the binaries. What would settle
	 * it: the `len=` field of the `[GNLog] threat anim play` line for
	 * GN_Grandpa_Anim_GN_Endo_GN_Grab in one PIE run. If it comes out at a
	 * different length, set this to that length — nothing else in the code
	 * depends on the value.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Terminal", meta = (ClampMin = "0.05", Units = "s"))
	float JumpscareDuration = 0.8f;

	/** How long the screen stays black once the death beat lands. 1.2 s is the
	 *  fade-to-black the death-screen spec names (ui_spec_2026-09-27.md §3.5
	 *  "Timing: fade to black over 1.2 s"), and that document is explicit that
	 *  the 1.2 s is load-bearing: cutting instantly throws the scare away. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Terminal", meta = (ClampMin = "0.0", Units = "s"))
	float DeathFadeToBlackSeconds = 1.2f;

	/** Clip played on the scare. A real member of the 51-file
	 *  Audio/Generated/ batch, registered in UGNAudioDirector's whitelist at
	 *  GNAudioDirector.cpp:195, so ResolveClip() will find it.
	 *  GDD.md:46 asks for «белый шум, красный экран» on death. */
	/** Default set in the constructor, not here: a UPROPERTY FName default is
	 *  parsed by UHT out of the header text, and `FName(TEXT("..."))` is a
	 *  constructor call rather than a literal it can round-trip. Every other
	 *  tunable in this class is a plain scalar literal for the same reason. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Terminal")
	FName JumpscareStingerClip;

	/** Trim on the scare clip, in dB. 0.0 is not a neutral guess: it is what
	 *  UGNAudioDirector::BuildStateMix already asks for on EGNThreatAudioState::
	 *  Attack (GNAudioDirector.cpp:443-444), which records that the file is
	 *  normalised on measured true peak to -1.50 dBTP and adding trim would only
	 *  throw that headroom away. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Terminal", meta = (ClampMin = "-24.0", ClampMax = "12.0"))
	float JumpscareStingerGainDb = 0.0f;

	/** True while the scare beat is playing. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Terminal")
	bool IsJumpscarePlaying() const { return TerminalState == EGNTerminalState::Jumpscare; }

	/** Seconds into the scare beat, 0 when no beat is running. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Terminal")
	float GetJumpscareElapsed() const { return JumpscareElapsed; }

	/** Seconds left on the scare beat, 0 when no beat is running. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Terminal")
	float GetJumpscareRemaining() const;

	/**
	 * Starts the scare beat. Idempotent: the second call in the same night is
	 * refused and the refusal is logged, because a caller that cannot tell
	 * whether it already fired is exactly the caller that will fire twice.
	 *
	 * This is BlueprintCallable because a level's chase trigger is a legitimate
	 * second entry point. The three resolvers below deliberately are NOT.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Terminal")
	void BeginJumpscare(FName Trigger);

	/**
	 * Commits the death beat. Reached two ways: by the scare beat's hand-off
	 * (the normal path) or directly, when there is no beat to hand off from.
	 */
	void CommitDeath(FName Trigger);

	/**
	 * Records the night's result as Survived and broadcasts OnNightSurvived.
	 *
	 * NOT BlueprintCallable, and not for a UHT reason: a win must not be
	 * declarable from a Blueprint. The only legal source of a win is the dawn
	 * timer reaching 6:00, and a callable that ends the night on demand is an
	 * outcome a level can fake. The public getter above is the read side; this is
	 * deliberately write-only from C++.
	 */
	void ResolveWin(FName Trigger);

	/** Records the night's result as Caught and broadcasts OnNightFailed. Same
	 *  no-Blueprint reasoning as ResolveWin. */
	void ResolveLose(FName Trigger);

	/** --- Notifications from the character --- */
	void NotifyFlashlightToggled(bool bOn, FVector PlayerLocation, FVector PlayerForward);

	/**
	 * The player died. Starts the scare beat rather than ending the night on the
	 * spot — see the note in the .cpp for why the scare has to have a length.
	 */
	void NotifyPlayerDied();

	/** Grandpa reports his state for audio/UI layer. */
	void NotifyThreatStateChanged(EGNThreatState NewState);

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Night")
	void OnThreatStateChanged(EGNThreatState NewState);

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Night")
	void OnNightSurvived();

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Night")
	void OnNightFailed();

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Night")
	void OnGameHourPassed(int32 Hour);

	/**
	 * The scare beat has begun. The presentation hook for the future
	 * jumpscare screen: this is where letterbox, the antag.png face and the
	 * input lock belong. DurationSeconds is passed in so the screen can time
	 * itself without polling.
	 *
	 * C++ has already done its half before this fires — camera snapped, red fade
	 * started, stinger queued — so a Blueprint that implements nothing still
	 * gets a real beat. See the ordering note in the .cpp.
	 */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Terminal")
	void OnJumpscareStarted(float DurationSeconds);

	/**
	 * The death beat is committed. Distinct from OnNightFailed, which is the
	 * night's RESULT: the death screen wants this one, and it fires once, on the
	 * hand-off out of the scare.
	 */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Terminal")
	void OnDeathCommitted();

protected:
	// Test-only accessor for the protected Tick, for the terminal-state and
	// dawn-timer clock contracts. See Tests/GNTestAccessors.h.
	#if WITH_DEV_AUTOMATION_TESTS
	friend struct FGNGameModeTestAccessor;
	#endif

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/**
	 * Creates the night HUD once a local PlayerController exists, and adds it at
	 * Z 10 — above the game, below the pause menu (200) and the main menu (100).
	 *
	 * Deferred to Tick for the reason UGNVoiceSubsystem::EnsureSubtitleWidget
	 * records (GNVoiceSubsystem.cpp:678-686): AGameModeBase::BeginPlay is not
	 * guaranteed to run after controller creation, and CreateWidget returns
	 * nullptr without a local controller that has a Player. A nullptr there is
	 * how a HUD stays invisible for a whole build.
	 */
	void EnsureHudWidget();

	/** The night HUD. UPROPERTY so the viewport's reference keeps it alive. */
	UPROPERTY(Transient)
	TObjectPtr<UGNHudWidget> HudWidget;

	/**
	 * Render opacity of the night clock. 0.5 is the Phase 1 value: UI_SPEC.md
	 * §3.2 rules that in `L_ParkNight` the clock is atmosphere, not a countdown
	 * the player is being timed against (GDD.md:93 — Phase 1 is "any time").
	 * A property here rather than a branch on the level's name inside the
	 * widget, which the spec forbids.
	 *
	 * ⛔ THE SPEC'S PER-LEVEL ROUTE IS NOT IMPLEMENTED, AND THAT GAP IS RECORDED
	 * RATHER THAN PAPERED OVER (RV16-F11). UI_SPEC.md:126 says the per-level
	 * value is "set by the level Blueprint, not a hardcoded branch"; what ships
	 * is ONE GameMode-wide value applied to every map by EnsureHudWidget
	 * (GrandpaNightGameMode.cpp:3436). So L_FactoryNight's Phase 2 clock would
	 * still render at 50 %, and there is no data path to change it per level
	 * without a GameMode subclass or a level-placed override actor — neither of
	 * which exists today. This is a Phase 2 item, not a defect at the shipped
	 * Phase 1 values.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|HUD")
	float HudClockOpacity = 0.5f;

	/**
	 * MINIMUM real seconds of night before the objective line appears.
	 *
	 * UI_SPEC.md 5.2 puts the line "past the intro cutscene". This delay alone
	 * does NOT achieve that, and the claim it used to carry here - "the
	 * cutscene ends about five seconds after the click" - was inherited and
	 * wrong. Measured in a packaged process: `menu play RESUMED` at frame 171
	 * and `cutscene endpoint FINISHED` at frame 710, so `CS_01_Gate` runs about
	 * 9.0 s, and an 8.0 s delay revealed the line at frame 649 - 61 frames
	 * BEFORE the cutscene ended, on top of its last shot
	 * (`_staging/w84_hud.log:1936` reveal vs `:1942` FINISHED).
	 *
	 * So the delay is a floor and IsCutscenePlaying() is a veto: see
	 * UGNHudWidget::ShouldRevealObjective. Eight seconds stays the floor
	 * because the intro releases input at 1.0 s, so a cutscene shorter than
	 * that must still not put the line up the instant the player can move.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|HUD")
	float ObjectiveRevealDelaySeconds = 8.0f;

	/** One reveal per night; the widget refuses a second while one is running. */
	bool bObjectiveShown = false;

	/**
	 * True once the deferral has been logged, so the reason the line is late
	 * appears exactly once instead of every frame the cutscene outlasts it.
	 * A log throttle, never a behaviour switch.
	 */
	bool bObjectiveDeferredLogged = false;

	/**
	 * True while a `CS_*` cutscene owns the camera.
	 *
	 * Iterates rather than reading a cached pointer, for the reason
	 * SpawnCutsceneEndpoint() records (:2635-2637): a level may place an
	 * endpoint by hand and a cache would be null in exactly the case that
	 * matters. Only called until the objective has been revealed once, so the
	 * cost is bounded to the first ten seconds of a night.
	 */
	bool IsCutscenePlaying() const;

	// --- THE NIGHT-START LOADING SCREEN (Q7 G1) -------------------------------
	//
	// ⛔ WHY IT IS WIRED HERE, AND WHY THAT IS THE HONEST SEAM. The loading-screen
	// audit (`_staging/roadmap/loading_screen_audit.md`, G1) measured that the
	// class was never instantiated anywhere: no GameMode reference, no Content
	// asset, no Config key. It could not lie or soft-lock only because it never
	// appeared. This product has NO level travel on the Play path -
	// PresentMainMenu() marks the night already started and
	// UGNMenuSystem::ConfirmPlay() resumes it in place - so the seam that exists
	// is the front end closing onto the first frame of the night. The screen is
	// shown there, driven by its own NativeTick, and removed HERE when
	// CanDismissNow() says so; the class deliberately never removes itself.

	/**
	 * Creates and shows the night-start loading screen, once per night.
	 *
	 * A no-op when the level is not one of the four authored nights: the hero
	 * line is the AREA and an area this build cannot name is a worse screen than
	 * none (GNLoadingPhaseForLevelName). Also a no-op without a local player,
	 * because there is nowhere to draw it.
	 */
	void PresentNightStartLoadingScreen();

	/**
	 * The seam, evaluated once per night, plus the one teardown question a flow
	 * owner is allowed to ask.
	 *
	 * Called from Tick ABOVE the night-over early-out, so a night that resolves
	 * while the screen is still holding its dwell cannot leave it pinned over the
	 * result.
	 */
	void TickNightStartLoadingScreen();

	/**
	 * The screen, once shown, as a UPROPERTY so the viewport's reference keeps it
	 * alive. Null for the rest of the night after the removal.
	 */
	UPROPERTY(Transient)
	TObjectPtr<UGNLoadingScreen> NightStartLoadingScreen;

	/**
	 * How long the night-start screen stays up once its real load has completed -
	 * or been honestly refused. The class's own default is 0.75 s; this is the
	 * GameMode's writing of the same number, so the transition's length is tuned
	 * from the GameMode's data without editing the widget.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Loading")
	float NightStartLoadingDwellSeconds = 0.75f;

	/**
	 * Armed in BeginPlay only when a front end actually came up.
	 *
	 * ⛔ THE FLAG IS THE MEMORY, NOT A TIMER. PresentMainMenu() pauses the world,
	 * and a paused world does not tick this actor - so the OPEN state of the menu
	 * is never observable from in here. The first tick this actor runs with the
	 * menu gone is therefore the Play transition, and the flag is what tells it
	 * apart from a later pause-menu close. Cleared the frame it fires, so the
	 * seam cannot open twice in one night.
	 */
	bool bNightStartLoadingArmed = false;

	/**
	 * WHICH PlayerStart the game spawns at. See the .cpp for the measurement.
	 *
	 * The short version: there is no engine source on this machine, so the
	 * reason the engine rejected the authored start was UNVERIFIED, and the
	 * fix does not guess at it. This override exists to make the choice
	 * deterministic and to PRINT the whole candidate set every night, so the
	 * reason becomes a measurement instead of an assumption.
	 *
	 * SIGNATURE, and it is not the one most snippets show. The compiler reports
	 * the base as
	 *     `AActor* AGameModeBase::ChoosePlayerStart_Implementation(AController*)`
	 * - ONE parameter, no trailing `bool bOnlyValid`, and returning `AActor*`
	 * rather than `APlayerStart*`. Declaring the older
	 * `APlayerStart*(AController*, bool)` fails to compile with C3668 and also
	 * HIDES the base declaration (C2644). The return is a widened `AActor*` so
	 * a GameMode may return a non-PlayerStart spawn actor; this one only ever
	 * returns an `APlayerStart*`, narrowed once, with the cast stated.
	 */
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

	/**
	 * Can a default pawn actually be spawned at this marker's transform?
	 *
	 * The engine's own question, asked the engine's own way: does the pawn's
	 * capsule overlap static geometry here? This is the half of the selection
	 * rule that decides whether there is a player in the game at all.
	 *
	 * MEASURED, and it is the answer to the open question in
	 * Research/park_play_space_resolution_2026-10-06.md §8.1 - the mechanism by
	 * which the engine ended up on `PlayerStart_1`. It is NOT a preference, NOT a
	 * reachability test and NOT a score. `PlayerStart_0` is UNSPAWNABLE because
	 * two authored trees occupy it:
	 *
	 *   AAA_Treeline_05   SM_ParkTree_Decid  X[  935, 2310] Y[-2794,-1719] Z[-469, 958]
	 *   AAA_ApronTree_07  SM_ParkTree_Broad  X[ 1547, 2259] Y[-2224,-1956] Z[-100, 695]
	 *
	 * so a "pick the better marker" rule with no fit test removes the player from
	 * the game entirely. See `ChoosePlayerStart_Implementation` in the .cpp.
	 *
	 * @return true when nothing static overlaps the pawn capsule here. An
	 *         uninspectable world returns TRUE, so this never removes a
	 *         candidate the engine itself would have used.
	 */
	bool CanPawnFitAt(const APlayerStart& Start);

	/**
	 * Centroid of the level's authored static geometry, in XY.
	 *
	 * Cached per world and computed once, because ChoosePlayerStart is called on
	 * every pawn spawn and the scan is O(actors). This is the definition of
	 * "inside the park": the middle of what the level actually built.
	 */
	const FVector& GetAuthoredCentroidXY() const;

	/** True once the centroid above has been computed for this world. */
	mutable bool bAuthoredCentroidComputed = false;
	mutable FVector AuthoredCentroidXY = FVector::ZeroVector;
	mutable int32 AuthoredStaticMeshCount = 0;

	/** Grandpa class to spawn (set per-phase in level, or via SpawnThreat). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Threat")
	TSubclassOf<AGNThreat> ThreatClass;

	/** Where Grandpa starts the phase. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Threat")
	FVector ThreatSpawnLocation = FVector::ZeroVector;

	/** Navmesh snap radius (cm) for the spawn point. Grandpa's only movement
	 *  primitive is MoveToLocation, which fails from an off-navmesh point, so a
	 *  spawn that lands a few cm inside a floor would leave him unable to walk
	 *  at all. Projected onto the navmesh before spawning; the raw request is
	 *  used unchanged if the projection fails. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Threat")
	float ThreatSpawnNavSnapRadius = 200.0f;

	/** How close Grandpa must be for the "close" audio tier. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Audio")
	float CloseProximityDistance = 1200.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Audio")
	float NearProximityDistance = 3600.0f;

	/** Audio/UI tier for Grandpa's distance, resolved from the two properties
	 *  above. LIVE as of this wiring: the two were UPROPERTY(EditAnywhere) with
	 *  no BlueprintReadOnly and zero C++ readers, which made them decorative
	 *  while LEVELS_TOWER_HOMEDAWN_SPEC.md §2.7.2/§3.7.2 built two per-level
	 *  tables around setting them. EGNProximity already had the correct tier
	 *  semantics (GNGameTypes.h) and only the reader was missing.
	 *  Returns Far when either actor is absent, so it is safe to poll from
	 *  anywhere. Caller: the audio Blueprint, and RefreshProximityTier() below. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Audio")
	EGNProximity GetProximityTier() const;

	/** Last tier broadcast, so the audio layer only reacts on a change. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Audio")
	EGNProximity GetCurrentProximityTier() const { return CurrentProximityTier; }

	/** Fired only when the tier actually changes. Mirrors the existing
	 *  OnThreatStateChanged pattern rather than adding a per-frame event. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Audio")
	void OnProximityTierChanged(EGNProximity NewTier);

private:
	void SpawnThreat();

	/**
	 * Puts an ADOPTED, level-placed Grandpa onto the navmesh.
	 *
	 * Split out of SpawnThreat because the projection it performs is the same
	 * one the spawn branch already does (GrandpaNightGameMode.cpp:192-200) and
	 * must not drift into a second, subtly different implementation — but the
	 * spawn branch cannot be reused for an actor that already exists, so the
	 * body lives here and both paths call equivalent code. Every skip is logged;
	 * see the .cpp for why a failed projection is the most informative line in
	 * the whole night.
	 */
	void ProjectAdoptedThreatOntoNavMesh(AGNThreat& InThreat);

	/** Called by the bake-retry timer. Gives up after
	 *  ThreatNavProjectionRetryCount attempts and says so out loud. */
	void RetryAdoptedThreatProjection();

	/** Grandpa being re-projected, held weakly: a level teardown must not leave
	 *  a timer pointing at a destroyed character. */
	TWeakObjectPtr<AGNThreat> PendingNavProjection;

	/** Attempts already spent. */
	int32 NavProjectionAttempts = 0;

	/** The loop that re-arms the projection. Cleared on success and on give-up. */
	FTimerHandle NavProjectionRetryTimer;

	/**
	 * PHOTO HARNESS - a deterministic subject for a packaged capture.
	 *
	 * Armed only when the process was launched with -gnphoto, and then only once:
	 * one second after the front end closes, the adopted Grandpa is re-positioned
	 * in front of the player at a fixed distance and left to his own AI. Nothing
	 * else changes, and a process without the switch never reaches either body.
	 *
	 * See the .cpp for the measurement that made this necessary: letting a charge
	 * bring him into frame is not reliable enough to gate a visual change on.
	 */
	void ArmPhotoCapture();
	void PlaceThreatForPhotoCapture();

	/** One-shot handle for the placement above. */
	FTimerHandle PhotoCaptureTimer;

	/** How long between attempts, and how many.
	 *
	 *  Sized from a measurement, not a guess. The park bake logged
	 *  "FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time:
	 *  269.32s" - four and a half minutes - and the earlier budget of 10 x 4.0s
	 *  = 40 s gave up while the bake was still 15% done, so the antagonist stood
	 *  inert for a level that was about to work. A budget has to outlive the
	 *  slowest bake you have actually seen, with room to spare, because giving up
	 *  is indistinguishable from success in the log until someone reads it.
	 *
	 *  8.0s x 60 = 480 s, which is ~1.8x the worst bake measured so far. */
	UPROPERTY(EditDefaultsOnly, Category = "Grandpa|Navigation", meta = (ClampMin = "0.25"))
	float ThreatNavProjectionRetryDelaySeconds = 8.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Grandpa|Navigation", meta = (ClampMin = "1"))
	int32 ThreatNavProjectionRetryCount = 60;

	void FinishNight(bool bSurvived);
	void CheckHourBoundary();

	// --- GDD §12 chase state (see the ownership block in the public section) ---

	EGNChaseBeat ActiveChaseBeat = EGNChaseBeat::None;
	EGNChaseBeat LastChaseBeat = EGNChaseBeat::None;
	EGNChaseOutcome LastChaseOutcome = EGNChaseOutcome::None;
	float ChaseElapsedSeconds = 0.0f;

	/** Seconds the player-to-threat gap has been over the rule's LoseDistanceCm.
	 *  Compared against LoseGraceSeconds, so one bad corner cannot end a
	 *  20-second beat. */
	float ChaseOutOfContactSeconds = 0.0f;

	/** Has the gap been inside the rule's LoseDistanceCm at least once this
	 *  beat?
	 *
	 *  THE GATE THIS EXISTS FOR, measured in a packaged build (w93, 2026-11-05):
	 *  CHASE_1 opened at `contact=6676cm` against `lose=4500cm/3.0s` and
	 *  resolved `outcome=LosesHim elapsed=3.00s of 20.0s` while the gap had
	 *  never been under 6 279 cm (`_staging/w93_lure_run1.log:2048`, `:2060`).
	 *  He had not been near the player, was not charging, and the beat still
	 *  awarded "you lost him" - a success outcome handed out for a distance the
	 *  player was standing at when the bell rang.
	 *
	 *  The same run's CHASE_2 is the sharper case, because there he DID hear:
	 *  the beat opened at `contact=3641cm`, the lure promoted him
	 *  (`:2186` then `:2195` `threat state -> Charge`), and the beat still
	 *  resolved `outcome=LosesHim elapsed=2.02s of 26.0s ... contact=3901cm
	 *  threatState=Charge` (`:2209`) - a charging antagonist, closing, scored
	 *  as lost. A gap that was never closed cannot be broken: the
	 *  out-of-contact clock may only run after contact has been established
	 *  once. Until then the beat can only end Escape, Captured or Timeout, and
	 *  the antagonist has the whole beat to actually arrive.
	 *
	 *  Reset in StartChaseBeat, latched in UpdateChase, never cleared mid-beat. */
	bool bChaseContactEstablished = false;

	/** Where the beat began. The escape gate is measured from HERE, while the
	 *  lose gate is measured from the threat — two different references on
	 *  purpose, and the tension between them is the beat. */
	FVector ChaseOrigin = FVector::ZeroVector;

	/** Index-keyed record of which rows have already fired, so a trigger hour
	 *  cannot fire twice and adding a third row to ChaseBeatRules needs no new
	 *  member. A level retires a beat by setting its TriggerGameHour negative. */
	TArray<bool> ChaseBeatsFired;

	// --- Voice triggers (w14) ---
	//
	// Sized lazily against UGNAudioPlayMap::NumLevelCues(), re-synced on a size
	// mismatch like ChaseBeatsFired above, so a table that grows needs no new
	// member. Rows for OTHER levels are left false forever by design: a night
	// belongs to one map, and marking them fired would be a write with no fact
	// behind it.
	TArray<bool> LevelCuesFired;

	/** Monotonic per-beat dispatch counts. Indexed by the EGNBeatCue ordinal;
	 *  sized to EGNBeatCue::Count on first use. */
	TArray<int32> VoiceTriggerFireCounts;

	/** Ignat04 latch: the first torch-on of the night has fired its line. */
	bool bFlashlightIntroFired = false;

	/** Ignat07 latch: the sprint rising edge has fired its line. */
	bool bRainCueFired = false;

	/** Ignat06 latch: the carousel proximity line has fired. */
	bool bCarouselCueFired = false;

	/** Last frame's sprint state, for the rising edge above. */
	bool bWasSprinting = false;

	/**
	 * The only dispatcher the voice-trigger layer uses: records the dispatch in
	 * the counter, fires the beat through UGNAudioPlayMap, and writes one
	 * [GNLog] line that is greppable even when the mixer is absent (FireBeat's
	 * own line is skipped when there is no world or no director).
	 */
	void FireVoiceTrigger(EGNBeatCue Beat);

	/** Re-reads GetProximityTier() and fires OnProximityTierChanged on a change.
	 *  Gives the two distance properties a real C++ reader; call sites are
	 *  NotifyThreatStateChanged and Tick. */
	void RefreshProximityTier();

	/** Advances the scare beat and hands off to CommitDeath when it runs out.
	 *  Called from Tick ABOVE the night-over early-out, because its hand-off is
	 *  the one thing that must still happen after the night has a result. */
	void TickJumpscare(float DeltaSeconds);

	/** Stops any live AGNShotDirectorActor cutscene and returns the view target
	 *  and the input, so a dying player is never left inside a cinematic.
	 *  Returns true if a cutscene was actually running. */
	bool ClearLiveCutscene();

	/**
	 * Spawns the Sequencer cutscene endpoint for this level and keeps the pointer.
	 *
	 * THE NAMED CALLER for the cutscene stack. AGNShotDirectorActor::PlayCutscene
	 * had zero callers across all 62 source files (line-scanned 2026-10-01) and no
	 * cutscene asset was ever played, so a full 360 s night produced zero cutscene
	 * lines with every test green. This is the call that makes a cutscene a thing
	 * that happens.
	 *
	 * The endpoint cues its own cutscene on the first tick after the front end
	 * closes, which is why this can run while the menu is still open.
	 *
	 * Never spawned twice: an existing one is reused, because two endpoints would
	 * both mirror the same payloads and speak every line twice.
	 */
	void SpawnCutsceneEndpoint();

	/** The camera half of the scare: snap the view onto Grandpa, then fade the
	 *  screen red. Every step is guarded and every skip is logged, because a
	 *  jumpscare that silently does nothing is the failure this whole beat
	 *  exists to remove. */
	void PlayJumpscareCameraAction();

	/** Fades from whatever the fade currently is to black over
	 *  DeathFadeToBlackSeconds. The 1.2 s comes from ui_spec_2026-09-27.md §3.5. */
	void PlayDeathFadeToBlack();

	/** Queues JumpscareStingerClip on the project's audio director. */
	void PlayJumpscareStinger();

	// =========================================================================
	// Audio beat wiring — ADDED 2026-09-28
	//
	// What this class does NOT do is the point. It owns the night clock and the
	// chase state machine, and those are the only two places in the game where a
	// beat fires on a schedule rather than in response to a player action, so
	// they are the only two this class is allowed to trigger audio from. Every
	// other beat is either player-driven (a footstep, a torch click) or
	// enemy-driven (his steps, his voice), and those call sites belong to
	// AGNCharacter and AGNThreat — neither of which this wave may edit. The
	// exact required change in each is in the audio report; the beats they need
	// already exist in UGNAudioPlayMap and are reachable from Blueprint today.
	//
	// Each helper is a thin forward: it resolves a beat and fires it. No audio
	// decision — trim, bus, crossfade, voice choice — lives in this file, because
	// the moment it does, the trigger map is no longer the single place a design
	// beat can be read from.
	// =========================================================================

	/**
	 * The project's audio director, resolved ONCE and cached.
	 *
	 * WHY THERE IS NO SPAWN HERE, STATED PLAINLY BECAUSE THE BRIEF ASKED FOR ONE.
	 * UGNAudioDirector is a UGameInstanceSubsystem (GNAudioDirector.h:396), not a
	 * UActorComponent and not an AActor. The engine's subsystem collection
	 * instantiates every UGameInstanceSubsystem subclass when the game instance
	 * is created, before any actor's BeginPlay runs, so there is nothing to
	 * spawn, nothing to attach, and no `IsValid` race to guard against a second
	 * instance appearing. Spawning one by hand would create a SECOND mixer and
	 * split the voice pool in half.
	 *
	 * THE PIE EVIDENCE THAT IT IS ALREADY ALIVE. From the 2026-09-28 10:22:55
	 * PIE session (Saved/Logs/NightWithGrandpa_2.log):
	 *   [GNLog] director up: registry=61 clips (generated=49 music=12), ... path=E:/GNight/
	 *   [GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:Park_Ambience@-6.0dB]
	 *          [wind:Wind_Bed_Low@-9.0dB][room:silent] ... pool=0/12 cached=2/2.20MB
	 * The director is up and the ambience beds are playing. The
	 * `BEAT ... skipped reason=no-UGNAudioDirector` lines in the same session are
	 * NOT a missing director — see ResolveAudioDirector's body.
	 *
	 * Cached rather than re-resolved per call for the reason the class already
	 * documents for itself (GNAudioDirector.h:12-16): the ambience bed must
	 * survive a level transition, so there is exactly one instance and asking the
	 * game instance for it is a hash lookup that answers identically every time.
	 * The cache exists so the ONE [GNLog] line that proves the wire is live is
	 * emitted once, at BeginPlay, instead of once per beat.
	 */
	UGNAudioDirector* ResolveAudioDirector();

	/**
	 * UGNMenuSystem, resolved the same two-step way as the audio director: out of
	 * THIS actor to the game instance that owns this world, then the subsystem
	 * collection. Both nulls logged, for the same reason both are logged above -
	 * a headless test world has no game instance, and neither call may fail
	 * silently. It is a UGameInstanceSubsystem, so there is nothing to duplicate.
	 */
	UGNMenuSystem* ResolveMenuSystem();

	/**
	 * Create the menu widget, show the main page, and hand it to the subsystem.
	 *
	 * This is the line outcome #5 was missing. UGNMenuWidget builds a real
	 * WidgetTree and UGNMenuSystem is a finished state machine, and between them
	 * NOTHING called either one - so the menu existed, was correct, had been
	 * verified by 63 assertions and then by an actual rendered PNG, and had never
	 * been shown to anyone. A feature that is built, correct and never invoked is
	 * not a feature.
	 *
	 * Presented with ADD_TO_SCREEN and not ADD_TO_VIEWPORT, deliberately: the menu
	 * covers a world that is still running behind it, and a viewport widget in
	 * the same layer as the game HUD draws under or over unpredictably once a HUD
	 * exists. UGNMenuSystem::PresentScreen also takes a ZOrder and owns the
	 * widget's lifetime as a UPROPERTY, so the subsystem, not this function, is
	 * what keeps it alive.
	 *
	 * Returns the widget it presented, or null with a reason logged. Null is a
	 * normal outcome, not an error: a commandlet has no local player, so there is
	 * no PlayerController to own a widget and nothing to draw on.
	 */
	UUserWidget* PresentMainMenu();

	/**
	 * Whether this world is the FIRST night of a session, and therefore the one
	 * that should come up on the main menu.
	 *
	 * PUBLIC and STATIC, and both are deliberate. Static because it is a pure
	 * decision over three values and needs no actor, no world and no tick - which
	 * is what makes it testable at all. Public because a gate whose inputs cannot
	 * be varied from a test is a gate only ever observed along one path, and this
	 * gate has to be right in BOTH directions: opening over a night in progress
	 * and refusing to open at all are both silent failures.
	 *
	 * The night-level list is passed in rather than read from a member, so a test
	 * controls the input directly and the function owns no second copy of the
	 * fact that belongs to UGNMenuSystem.
	 */
public:
	static bool ShouldPresentMainMenu(const UGameInstance* GameInstance, const FString& LevelName,
									  const TArray<FName>& NightLevels);

private:

	/**
	 * The night clock's audible half. GDD.md:49 makes the scale and the
	 * on-screen clock the night's only progress bar, and row 1 of the coverage
	 * matrix records seven boundaries with nothing attached.
	 *
	 * ⛔ HOUR 0 IS DESIGNED FOR HourZeroMark (ignat_03, "just six hours till
	 * dawn" — the one line in the pack that is about the clock) AND DOES NOT GET
	 * IT THROUGH THIS PATH TODAY. LastAnnouncedHour starts at 0 (below) and the
	 * boundary test is a strict `>`, so the 0:00 boundary is never announced.
	 * In the shipped build the line is instead delivered by the CS_01_Gate
	 * cutscene's event track at t=5.000 s; on a level with no intro cutscene the
	 * clock row has no owner at all. Measured: no `hour=0` line in the 360 s
	 * w92_runE.log.
	 *
	 * ⛔ DO NOT "FIX" THAT BY INITIALIZING LastAnnouncedHour TO -1. It makes
	 * hour 0 fire on the first tick, and the park's cutscene then restarts the
	 * same ignat_03 about five seconds later (UGNVoiceSubsystem::PlayVoiceLine
	 * stops the active line and starts the new one; there is no dedupe). The
	 * row and the cutscene are two owners of one line, and the ownership
	 * decision belongs to GNAudioPlayMap.cpp (the HourZeroMark row) and the
	 * cutscene asset (CS_01_Gate.json) — neither is this file. Until that is
	 * decided, the honest state is: cutscene owns the park, clock announces 1..6.
	 *
	 * Later hours get HourMark, which is currently SILENT and says so in the
	 * log: there is no clock-tick asset in any lane, and faking one out of an
	 * unrelated prop would be worse than the gap. At the 6:00 boundary the cue
	 * index is clamped to the last row while the log prints the real hour.
	 */
	void PlayNightClockBeat(int32 Hour);

	/**
	 * The chase's music. GDD.md:173 wants "heartbeat-музыка" for CHASE_1 and
	 * GDD.md:174 a vertical climb for CHASE_2; the cues exist and until now
	 * nothing in the engine could reach Audio/Music/ at all.
	 */
	void PlayChaseMusicBeat(EGNChaseBeat Beat);

	/**
	 * The other half of a chase, and the fail state. GDD.md:95 designs death to
	 * end in silence, so an ESCAPE stops the music and a CAPTURE fires
	 * DeathSilence, which plays nothing on purpose.
	 */
	void PlayChaseResolveBeat(EGNChaseOutcome Outcome);

	/** The win stinger. GDD.md:53. */
	void PlayWinBeat();

	/**
	 * True when there is no world, or the world is being dismantled.
	 *
	 * UWorld::bIsTearingDown is public (Engine/Classes/Engine/World.h:1347, under
	 * the `public:` at :1323) and the module already reads it —
	 * GNShotDirector.cpp:142 and :439 both guard on it — so this is the
	 * project's own established teardown test, not a new one.
	 */
	bool IsWorldUnavailable() const;

	/** Stable, greppable name per state. Deliberately a hand-rolled table, not
	 *  UEnum::GetValueAsString, for the same reason GNThreat.cpp:26-37 has one:
	 *  that template resolves StaticEnum<T>(), which does not link in this
	 *  module, and a fixed string per state is what makes the log evidence
	 *  stable across a UHT rename.
	 *
	 *  The table itself is a file-static free function in the .cpp, under a
	 *  DIFFERENT name. A file-static function called GNTerminalStateName would be
	 *  shadowed by this member inside every method of this class, so the member
	 *  body would resolve the unqualified call to itself and recurse forever. */
	static const TCHAR* GNTerminalStateName(EGNTerminalState State);

	/**
	 * THE evidence line. One per transition, never per frame.
	 *
	 * The format is a contract, not a style. `_staging/build/verify_loop.py:1505-1506`
	 * counts a night as won by `"OnNightSurvived" in l or "night survived" in l.lower()`
	 * and a night as lost by `"OnNightFailed" in l or "night failed" in l.lower()`
	 * — note that the second test is a raw substring on the lower-cased line, NOT
	 * whitespace-insensitive (that is LogCursor.has() at :323-324, which S21 does
	 * not use). So the prose half must be lower-case AND space-separated, and the
	 * event-name half must keep its exact casing. Both are emitted, so either
	 * test can pass.
	 *
	 * Every line carries the four things the brief asks for: the state, the
	 * trigger, the elapsed night time (game hour AND real seconds) and the
	 * outcome.
	 */
	void LogTerminal(EGNTerminalState State, const TCHAR* Trigger, const TCHAR* Outcome) const;

	/** One line for every refused transition. A guard that fires silently is
	 *  indistinguishable from a guard that is not there, and the whole point of
	 *  these latches is that they are load-bearing. */
	void LogTerminalRefused(const TCHAR* What, const TCHAR* Reason) const;

	// ---------------------------------------------------------------------
	// Test-observable audit ledger.
	//
	// WHY THIS EXISTS. The terminal contracts (exactly one win line, N refusals,
	// mutual exclusion, idempotence) were asserted by capturing the process log
	// through an `FOutputDevice` attached to `FOutputDeviceRedirector`. That
	// works in a PIE session and DOES NOT WORK under the automation controller:
	// the controller owns log capture, `Serialize` is never dispatched to our
	// device, and five tests read 0 from every count. The game was provably
	// correct - the same lines appear in `Saved\Logs` and in the test's own
	// captured warnings - but the test was measuring a channel the harness had
	// taken away.
	//
	// So the ledger records the SAME lines the log records, in memory, on the
	// object that produced them. The UE_LOG stays exactly as it is: this is an
	// observation seam, not a second source of truth about the design, and
	// nothing branches on it.
	//
	// `mutable` because both log helpers are const. One entry per transition
	// and per refusal - never per frame, same as the log lines.
	//
	// Deliberately NOT a UPROPERTY. This sits in a private section, and UHT
	// rejects `BlueprintReadOnly` on a private member outright. The three
	// accessors below are the entire public surface, which is the right shape
	// anyway: a test needs to COUNT and to CLEAR, never to rewrite the ledger.
	mutable TArray<FString> TerminalAuditLog;

public:
	/** Entries in TerminalAuditLog containing Needle, case-SENSITIVE.
	 *
	 *  Case-sensitive on purpose: FString::Contains defaults to IgnoreCase, so a
	 *  helper written with it is silently case-insensitive and an "exact token"
	 *  assertion stops being one. The tokens themselves carry a leading space
	 *  (" state=Win") so they cannot be matched as substrings of a longer key
	 *  such as "current_state=". */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Debug")
	int32 CountTerminalAuditContaining(const FString& Needle) const;

	/** Drops every entry. Test fixtures call this between phases so a count can
	 *  never see a previous phase's lines. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Debug")
	void ClearTerminalAuditLog() { TerminalAuditLog.Reset(); }

	/** True when the ledger has seen any line at all. A test that expects five
	 *  transitions and gets zero should be told the CHANNEL is dead, not left to
	 *  read five zeroes as five game defects. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Debug")
	bool IsTerminalAuditLive() const { return TerminalAuditLog.Num() > 0; }

	float CurrentGameHour = 0.0f;

	/** Real seconds of night, accumulated alongside CurrentGameHour. */
	float NightElapsedSeconds = 0.0f;

	/**
	 * The CLEAN map name this night belongs to, resolved ONCE in BeginPlay.
	 *
	 * Public for the same reason CurrentGameHour is: the level-cue driver is a
	 * shipped function whose behaviour depends on it, and a headless test world
	 * has no meaningful map name to resolve — so the test sets the fact the
	 * driver reads instead of building a level. Nothing in gameplay writes this
	 * outside BeginPlay.
	 */
	FString NightLevelName;

	/** The night's RESULT latch. True for a win and for a loss alike; see the
	 *  enum comment for why GetTerminalState() exists alongside it. */
	bool bNightOver = false;

	/** The death path has run once. Re-entrancy latch for NotifyPlayerDied,
	 *  which the character's own TriggerDeath already calls AND which
	 *  GNThreat::SetState(Attack) calls again (GNThreat.cpp:480-487) — two
	 *  callers, one night. */
	bool bNotifiedDeath = false;

	/** True once a non-positive RealSecondsPerGameHour has been reported, so the
	 *  warning is a single line per night rather than 60 of them. */
	bool bLoggedBadClockRate = false;

	/** The last boundary CheckHourBoundary announced. Starts at 0, NOT -1, and
	 *  the difference is a cross-file ownership decision rather than a bug in
	 *  this initializer: -1 would announce hour 0 here while the CS_01_Gate
	 *  cutscene also plays ignat_03, restarting the line ~5 s later. See the
	 *  PlayNightClockBeat doc above for the full account and the two owners. */
	int32 LastAnnouncedHour = 0;

	EGNProximity CurrentProximityTier = EGNProximity::Far;

	EGNTerminalState TerminalState = EGNTerminalState::None;

	/** Seconds into the scare beat. Reset to 0 by BeginJumpscare and left there
	 *  once the beat is over, so a stale value cannot be read as a running one. */
	float JumpscareElapsed = 0.0f;

	UPROPERTY()
	TObjectPtr<AGNThreat> Threat;

	UPROPERTY()
	TObjectPtr<AGNCharacter> PlayerCharacter;

	// --- Cutscene containment (CS_03_Dawn) -----------------------------------
	//
	// The game mode OWNS the cutscene -> mark mapping; the endpoint only says
	// "this cutscene started/stopped". One row today, and a cutscene that is not
	// in the table is not staged at all - that scoping is the reason a cutscene
	// added later cannot silently freeze the antagonist.
	//
	// The mark data lives in the .cpp beside the function, not here: it is one
	// datum with one owner, and a header is a thing every file including this one
	// recompiles.
	//
	// @return true when a live threat was actually put on hold.
	bool StageThreatForCutscene(FName CutsceneName);

	/** Release the hold if there is one. Idempotent; safe on a null or
	 *  not-staged threat, which is every teardown path that is not a cutscene. */
	void ReleaseStagedThreat();

	/**
	 * The ambience / SFX director, resolved in BeginPlay. UPROPERTY + Transient
	 * so the GC keeps it alive for the game instance's lifetime, and so a PIE
	 * restart drops the stale pointer rather than reusing it — the same shape and
	 * the same reason as Threat and PlayerCharacter directly above.
	 */
	UPROPERTY(Transient)
	TObjectPtr<UGNAudioDirector> AudioDirector;

	/**
	 * The presented menu, held here as well as on the subsystem.
	 *
	 * Two owners is normally this project's forbidden pattern - one owner per
	 * fact, the rule that exists because four dead cvars were once shipped by
	 * writing one twice. This is not a second WRITER: UGNMenuSystem owns the
	 * screen state and this pointer owns nothing but a reference that keeps the
	 * widget alive between a level's BeginPlay and the player's first click. The
	 * alternative - letting a local UPROPERTY be the only owner - is a widget
	 * that is garbage collected the moment BeginPlay returns, which is the same
	 * class of bug as a value with no owner, in the opposite direction.
	 */
	UPROPERTY(Transient)
	TObjectPtr<UUserWidget> MenuWidget;
};
