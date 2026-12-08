// Night with Grandpa — player character (Ignat, a boy).
// FNAF4-inspired kit: walk slowly, flashlight, stand still and LISTEN.
// Flashlight scares him off at range — but light in his eyes up close is death.
//
// THE FEAR KIT IN ONE TABLE — the resource each verb spends and what it buys.
// Two resources, four verbs, no overlap, and the pairing is the whole design:
//
//   verb     resource   gives you            costs you            key
//   LISTEN   stamina    hearing (audio)      your sprint reserve  Ctrl
//   PEEK     battery    sight (visual)       torch charge         Q
//   LIGHT    battery    sight + the beam     torch charge         F
//   SPRINT   stamina    escape               torch nothing        Shift
//
// WHY LISTEN MUST NOT COST BATTERY. It forces the light off
// (AGNCharacter::SetListening), so if it also spent the battery then an empty
// battery would delete the game's primary verb and the night would become
// unwinnable. Listening is therefore the always-available floor: it is the one
// ability that is free of the flashlight, which is exactly what makes the
// flashlight a *pressure* rather than a *gate*. Asserted in
// Tests/GNFearToolsTests.cpp ("ListenSurvivesAnEmptyBattery").
//
// WHY PEEK COSTS BATTERY. Peeking is the visual verb, and in this game looking
// means the torch — GDD.md:77 hides you in bushes, the gazebo, the toilet and the
// carousel, all of which you cannot see past without the beam. So peek spends
// the same charge the beam does, and it is refused outright when the light is
// off. That is what gives listen and peek different *meanings* and not merely
// different animations: listening is the Factory verb (GDD.md:78, «Фонарик тут
// почти бесполезен ... приходится идти на слух»), peeking is the Park verb.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputCoreTypes.h"	// FKey, for the controls legend's own key list
#include "GNCharacter.generated.h"

class UCameraComponent;
class USpotLightComponent;
class UInputMappingContext;
class UInputAction;
class AGNHideVolume;
class AGNPuddleVolume;
class AGNNoteActor;

/**
 * Charge band. The four states the battery gauge in
 * Research/ui_spec_2026-09-27.md §4.3 renders, as data.
 *
 * ⛔ WHY THIS ENUM IS HERE AND NOT IN GNGameTypes.h. That file is the project's
 * declared home for shared enums (EGNProximity, EGNThreatState) and this one
 * belongs beside them — but GNGameTypes.h is outside this change's write set, so
 * the enum is declared here, above the UCLASS it is used by, and UHT is fine
 * with that (the only structural rule is that `#include "*.generated.h"` stays
 * the LAST include, which it is). FOLLOW-UP: move this to GNGameTypes.h and
 * leave a forward declaration here. Nothing about the values may change when it
 * moves.
 *
 * The boundaries are NOT arbitrary and must not be re-picked. They are the
 * exact numbers the UI spec's own state table keys on (§4.3: `low` at
 * < 20 %, `critical` at < 5 %), because a code threshold and a widget threshold
 * that disagree produce a gauge that warns at 25 % while the beam is already
 * stuttering at 19 %.
 */
UENUM(BlueprintType)
enum class EGNBatteryBand : uint8
{
	/** At or above the low threshold. The beam is steady. */
	Full,
	/** Below the low threshold and at or above the critical one: 7 Hz flicker,
	 *  the gauge turns amber, and a dying bulb makes a noise he can hear. */
	Low,
	/** Below the critical threshold: 12 Hz flicker, the last cell goes red. */
	Critical,
	/** No charge. The light is dead and cannot be re-armed until the charge
	 *  climbs back to the low threshold. */
	Empty
};

/**
 * One line of the controls legend: WHICH input action it describes, the key caps
 * as a player reads them, the verb in both languages, and the FKeys the line
 * claims are bound.
 *
 * Declared at file scope, above the UCLASS, like EGNBatteryBand above it. Two
 * reasons, and NEITHER of them is "UHT would reject it": a nested struct of a
 * UCLASS is ordinary C++ and this project has no evidence that UHT objects to
 * one. File scope matches what this header already does for a reflection-free
 * type, and it lets every caller spell it FGNControlLegendRow instead of
 * AGNCharacter::FGNControlLegendRow - the table is read by the menu widget and
 * by a test, neither of which otherwise needs the character class.
 */
struct FGNControlLegendRow
{
	/** The UInputAction subobject this line describes, by the name its MakeAction
	 *  call in the constructor gives it: "GNIA_Crouch", "GNIA_Sprint", ...
	 *
	 *  THE IDENTITY, and it exists so a pairing is assertable. Keys, KeysRu and
	 *  the verbs are copy; without this field nothing said WHOSE copy, and review
	 *  finding M4 proved it: swapping the MappedKeys of the crouch and sprint
	 *  rows left every assertion green while the settings screen told a player
	 *  that C sprints and Shift crouches.
	 *
	 *  FName rather than an enum or a UInputAction pointer. The constructor
	 *  already names every action "GNIA_<Verb>" at its MakeAction call, so this is
	 *  the identity the source already carries; an enum would be a second list to
	 *  go stale, and a pointer would tie this static table to a CDO instance that
	 *  does not exist when the table is built. */
	FName ActionName;
	/** "W A S D", "Ctrl", "Esc" - what is printed on the key caps. */
	FString Keys;
	/** The same label in Russian, WHERE THE LABEL IS A WORD RATHER THAN A CAP.
	 *  "mouse" and "arrows" are English words on an otherwise Russian page, and
	 *  the shipped frame showed exactly that; "F" and "Ctrl" are the same in both
	 *  languages, so they leave this empty and Keys is used. */
	FString KeysRu;
	FString VerbRu;
	FString VerbEn;
	/** Every FKey this line names. The comparison test reads these. */
	TArray<FKey> MappedKeys;
};

UCLASS()
class GRANDPANIGHT_API AGNCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AGNCharacter();

	/** First-person eye. Kid height: low camera. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Camera")
	TObjectPtr<UCameraComponent> FirstPersonCamera;

	/** Grandmother's old flashlight. The only defense. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Flashlight")
	TObjectPtr<USpotLightComponent> Flashlight;

	/** --- Enhanced Input --- */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> FlashlightAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> ListenAction;

	/**
	 * Peek / lean out. Q.
	 *
	 * WHY THIS LATE. The verb has been fully built and fully tested since
	 * 2026-09-26 — SetPeeking, OnPeekingChanged, PeekMaxDuration, the FOV and
	 * camera offset, the timer, and six tests in GNFearToolsTests.cpp — but
	 * nothing in the whole module ever called SetPeeking(true). All seven
	 * in-game call sites were SetPeeking(false) releases: duration expired,
	 * flashlight input idle, flashlight on, listening takes over, Blueprint
	 * sets it before a light is assigned, and death. So the verb was
	 * unreachable and the green suite never noticed, because **no test
	 * asserted that any binding exists at all.**
	 *
	 * KEY CHOICE, and it is not a free pick. README §3 reserves **E** for
	 * "укрытие / задержать дыхание" (cover / hold-breath) — struck through
	 * there because it is unbuilt, NOT because it is abandoned. Q appears
	 * nowhere in the project and is bound to nothing, so it is the key that
	 * collides with no future verb.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> PeekAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> CrouchAction;

	/** GDD §12: Shift. Only ever does anything while a chase is open — see
	 *  SetChaseActive. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> SprintAction;

	/** GDD.md:232: «прыгает по настилам» — the decking jumps the Tower is built
	 *  around. SpaceBar, and GAMEPLAY_LOOP.md §6.5's deferral is now implemented:
	 *  inside a AGNHideVolume, Space is breath-hold instead of jump
	 *  (HandleJumpStart), and outside one it jumps exactly as before. Option iii
	 *  of that section is what this pairing is. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> JumpAction;

	/**
	 * Hide / leave cover. E, the key README §3 has reserved for
	 * "укрытие / задержать дыхание" since the verb was struck through as
	 * unbuilt. AGNHideVolume is the cover (Hide/GNHideVolume.h), this action is
	 * the toggle, and Space inside the volume is the breath.
	 *
	 * The key choice is finally spent rather than deferred: the PeekAction doc
	 * below records that Q was picked precisely so E stayed free for this.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> HideAction;

	/**
	 * Read. R. The verb that makes the 1979 work notes (Narrative/GNNoteActor.h)
	 * reachable — a note with no key is the "built, correct, never invoked"
	 * defect this project keeps shipping, one layer down.
	 *
	 * KEY CHOICE, MEASURED. Before this verb the live table was ten actions /
	 * seventeen MapKeys: move (WASD + arrows), look (Mouse2D), F flashlight,
	 * Ctrl listen, Q peek, E hide, C crouch, Shift sprint, Space jump, Esc menu.
	 * R was bound to none of them — `EKeys::R` appeared nowhere in Source/ before
	 * this change — and README §3's only reservation was E, spent on Hide. R is
	 * also the keyboard's conventional "read/reload" key, so it teaches itself.
	 *
	 * Bound Started, not Triggered: a held R must read one note once, not
	 * re-read it at the frame rate.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> InteractAction;

	/** The key the interact verb is bound to, in ONE place. The note's prompt
	 *  text reads it from here (AGNNoteActor::GetPromptText), so the sentence a
	 *  player reads and the key the pawn listens for cannot drift apart. */
	static FKey GetInteractKey();

	/**
	 * GDD §12 / UI_SPEC.md §5: Esc. The only way in and out of the pause menu,
	 * and the reason it lives on the PAWN and not on the PlayerController is
	 * that the pawn is the thing that owns the runtime mapping context built in
	 * InitializeInputBootstrap - adding a second owner for input here would mean
	 * two mapping contexts and two places to forget.
	 *
	 * Bound Started, not Triggered, so a key that autorepeats cannot re-open the
	 * menu the instant it closes.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
	TObjectPtr<UInputAction> MenuAction;

	// ---------------------------------------------------------------------
	// The controls legend. WHY IT IS DECLARED HERE AND DEFINED UNDER THE MapKey
	// CALLS IN THE .cpp.
	// ---------------------------------------------------------------------
	//
	// The keys a player can press ARE the MapKey calls in the constructor, a few
	// dozen lines above this. A legend written anywhere else is a SECOND copy
	// of that list, and a second copy is a list that goes stale the first time a
	// verb is rebound - silently, because nothing compares the two.
	//
	// So the table is defined about twenty lines under the calls it describes,
	// and NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings
	// compares it against the mapping context this constructor actually builds.
	// A key added to the context with no legend row, or a legend row naming a key
	// that is not bound, is a red test instead of a wrong sentence on the
	// settings screen.
	//
	// UI_SPEC.md 7 calls this the "Controls tab". This menu has no tab mechanism
	// at all - one page, one scroll box - so the legend renders as a SECTION on
	// the Settings page, which is the reachable honest form of the same content.
	// See Research/w89_controls_legend_2026-11-04.md.

	/** The legend, in reading order: eleven verbs - move, look, flashlight,
	 *  listen, crouch, sprint, peek, hide, read, jump, menu. */
	static const TArray<FGNControlLegendRow>& ControlLegend();

	/** --- State queries for UI / audio --- */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Flashlight")
	bool IsFlashlightOn() const { return bFlashlightOn; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Listen")
	bool IsListening() const { return bListening; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Peek")
	bool IsPeeking() const { return bPeeking; }

	/** --- Hide / breath / puddle, read side ---
	 *
	 *  These are the questions other systems ask about the DEFEND verbs: the
	 *  threat asks IsHiding() before a proximity kill (D3), the HUD asks it to
	 *  decide whether the stamina bar exists at all, and the audio director
	 *  asks the puddle pair for the same state the danger noise uses - one
	 *  getter, two consumers, so the splash and the stimulus cannot disagree. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	bool IsHiding() const { return bHiding; }

	/** True while the pawn is inside at least one live hide volume. E is
	 *  refused with reason=no-volume when this is false. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	bool HasHideVolumeInRange() const;

	/** Seconds the current hide has lasted. Zero while not hiding. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	float GetHideElapsedSeconds() const { return HideElapsed; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	bool IsHoldingBreath() const { return bHoldingBreath; }

	/** The loudness this hold is breathing at, latched once when the hold
	 *  starts. Derived, not typed: HideBreathAudibleCm / the live threat's
	 *  HearingRange (0.075 at the shipped 300 / 4000). */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	float GetHideBreathLoudness() const { return LatchedHideBreathLoudness; }

	/** How many breath noises this pawn has actually been asked to report, and
	 *  the last one. The read-what-the-pawn-was-told seam, the same shape as
	 *  LastChaseNoiseLoudness above and for the same reason: a test that
	 *  recomputes the formula from the same inputs cannot catch a hardcoded
	 *  literal at the call site. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	int32 GetBreathNoiseCount() const { return BreathNoiseCount; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	float GetLastBreathNoiseLoudness() const { return LastBreathNoiseLoudness; }

	/** GDD.md:92's 3 m rule, in centimetres. Public because the GameMode's
	 *  derivation reads it and the test asserts the derivation. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	float GetHideBreathAudibleCm() const { return HideBreathAudibleCm; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Puddle")
	bool IsInPuddle() const { return GetPuddleStrength() > 0.0f; }

	/** Max authored depth over every overlapping puddle volume, 0..1. Max and
	 *  not sum: a shallow patch inside a deep one cannot lower the step. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Puddle")
	float GetPuddleStrength() const;

	/** The rain-masking factor the GameMode owns and pushes at night start.
	 *  The character's default is 1.0 (a neutral receiver) so the CDO noise
	 *  ladder keeps its authored values; 0.75 is the GameMode's number. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Puddle")
	float GetRainMaskingFactor() const { return RainMaskingFactor; }

	void SetRainMaskingFactor(float InFactor);

	UFUNCTION(BlueprintPure, Category = "Grandpa|Puddle")
	float GetPuddleNoiseMultiplier() const { return PuddleNoiseMultiplier; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Hide")
	float GetBreathStaminaDrainRate() const { return BreathStaminaDrainRate; }

	/** The emitted gait loudness including the rain and puddle multipliers.
	 *  Static and pure so the ladder's arithmetic can be pinned without a
	 *  world; GetGaitNoiseLoudness is the instance view of the same model. */
	static float ComposeFootstepLoudness(float GaitLoudness, float InRainMaskingFactor,
		bool bInPuddle, float InPuddleNoiseMultiplier);

	/** The breath loudness the GDD's 3 m rule implies, at a given hearing range.
	 *  ONE derivation: the character latches it, the GameMode exposes it, and a
	 *  test at two ranges proves it is not a literal. */
	static float ComputeHideBreathLoudness(float AudibleCm, float HearingRangeCm);

	UFUNCTION(BlueprintPure, Category = "Grandpa|Death")
	bool IsDead() const { return bDead; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Flashlight")
	float GetFlashlightRange() const { return FlashlightRange; }

	// ---------------------------------------------------------------------
	// Battery. THE GETTER UGNUIStatics IS WAITING FOR.
	// ---------------------------------------------------------------------
	//
	// Research/ui_spec_2026-09-27.md §2.5 item N-1 files this exact signature as
	// the missing thing, and GNUIStatics::GetBatteryNormalized() returns a
	// hard-coded 0.0f with IsBatteryDataAvailable() hard-coded false
	// (GNUIStatics.cpp:126-147) precisely because it did not exist. It exists
	// now, so that pair needs a two-line change this file cannot make — see the
	// header note and the summary.
	//
	// The contract UGNUIStatics.h:83-90 states for the old placeholder — "a
	// 0 would render as 'you are exhausted', which is a gameplay statement this
	// function has no evidence for" — is honoured here in the same direction:
	// a zero-sized capacity returns 1.0f, full, because nothing is draining it.

	/** Flashlight charge, 0..1. Zero-safe: returns 1.0f (full) when
	 *  FlashlightBatteryCapacity is 0 rather than dividing by zero. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Flashlight")
	float GetFlashlightBatteryNormalized() const;

	/** Latched once the charge has reached zero. The light cannot be switched
	 *  on again until the charge recovers to BatteryRearmFraction. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Flashlight")
	bool IsBatteryExhausted() const { return bBatteryExhausted; }

	/** The band the beam, the noise and the HUD gauge all key off. One
	 *  classification, three consumers, so they cannot disagree. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Flashlight")
	EGNBatteryBand GetBatteryBand() const;

	// ---------------------------------------------------------------------
	// State-change notifications.
	//
	// These exist because the beam, the noise the AI hears, and the HUD gauge
	// are three consumers of one value, and three independent threshold tests in
	// three places is exactly how a widget ends up amber while the beam is still
	// steady. C++ fires the event and writes the [GNLog] line; a Blueprint only
	// reacts. Every one is fired AFTER its own log/evidence write so a reaction
	// can never precede the evidence it is reacting to.
	// ---------------------------------------------------------------------

	/** Fractional charge, 0..1, on every quantized change. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Flashlight")
	void OnBatteryChanged(float NormalizedBattery);

	/** Band crossed, with both sides so a widget can play the right transition. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Flashlight")
	void OnBatteryBandChanged(EGNBatteryBand BandAfter, EGNBatteryBand BandBefore);

	/** Charge reached zero and the latch closed. The beam cannot come back until
	 *  it recovers past BatteryRearmFraction. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Flashlight")
	void OnBatteryExhausted();

	/** Peek opened or closed. Carries the new state rather than forcing the
	 *  reader to poll, so the FOV blend and the HUD agree on the same frame. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Listen")
	void OnPeekingChanged(bool bIsPeeking);

	/** Hide opened or closed, and the breath state inside it. Same
	 *  carry-the-new-state shape as OnPeekingChanged, so the audio layer and
	 *  the HUD agree with the pawn on the frame it changed. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Hide")
	void OnHidingChanged(bool bIsHiding);

	/** Seconds of continuous burn at FlashlightBatteryDrainRate, 0..capacity
	 *  as spent. The HUD prints no number (ui_spec §4.4: "a шкала, not a
	 *  readout"), but the dev overlay and the pickup volumes both need the
	 *  capacity to scale a pickup's worth. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Flashlight")
	float GetFlashlightBatteryCapacity() const { return FlashlightBatteryCapacity; }

	/** Seconds of charge left, for the same callers. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Flashlight")
	float GetFlashlightBatterySeconds() const { return FlashlightBatterySeconds; }

	/**
	 * Battery pickup. GDD.md:91 «батарейки собираются по уровню».
	 *
	 * ⛔ NO PICKUP ACTOR EXISTS and this file cannot make one — it would be a
	 * .uasset under Content/, which is outside this change's write set. What
	 *  this IS, concretely, is the callable a pickup volume's Blueprint calls,
	 *  and it is not a stub: it clamps to the capacity, it clears the exhausted
	 *  latch when it re-arms the light, and it logs. The precedent for public
	 *  API that another class calls and no module-internal code does is
	 *  RefillSprintStamina and SetChaseGateOpen, both of which
	 *  AGrandpaNightGameMode calls and whose own doc names that caller.
	 *
	 * @param Seconds of charge to add. Negative values are ignored rather than
	 *        clamped to zero-drain, so a mis-wired trigger cannot silently eat
	 *        the battery it was meant to refill.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Flashlight")
	void AddFlashlightCharge(float Seconds);

	/**
	 * The ONE place the battery changes. Called from Tick; public so the
	 * automation suite can drive it.
	 *
	 * WHY IT IS PUBLIC, honestly: the tests cannot drive a Tick.
	 * AGNCharacter::Tick is a protected override (this header, below), and the
	 * headless fixture the suite uses — FScopedTestWorld, transcribed from
	 * Epic's CQTest in Tests/GNNThreatCollisionTests.cpp — builds a UWorld that
	 * nothing ever calls UWorld::Tick on, so a spawned pawn's Tick never runs.
	 * Making this one step callable is what lets the battery assertions be about
	 * the shipped arithmetic instead of about a re-implementation of it.
	 *
	 * It is also a legitimate hook in its own right: the audio lane needs to
	 * force an evaluation when it rebuilds the mixer after a state change.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Flashlight")
	void UpdateFlashlightBattery(float DeltaSeconds);

	/**
	 * Camera-relative walk direction, in world space, from a 2D move axis.
	 *
	 * PUBLIC AND STATIC so the suite can assert the arithmetic without a
	 * controller, a camera or a world. The mapping's job is to deliver the axis;
	 * this function's job is to turn that axis into a world direction; so the
	 * second half is a pure function and is tested as one.
	 *
	 * @param Axis              X = strafe (D positive), Y = forward (W positive).
	 * @param ControlYawDegrees The controller's yaw. Pitch and roll are ignored on
	 *        purpose: a walk that tilted with the camera would lift the pawn off
	 *        the floor when the player looked at the sky.
	 * @return A world-space direction of length <= 1. Diagonals are clamped, so
	 *         holding W+D is not 1.41x faster than holding W.
	 */
	static FVector ComputeCameraRelativeMove(const FVector2D& Axis, float ControlYawDegrees);

	// ---------------------------------------------------------------------
	// FLOOR CONTAINMENT - the pawn cannot leave the world.
	//
	// WHY THIS IS HERE AND NOT IN GNVerbDriver, which already has one.
	// Measured this session, and it is the whole reason this block exists:
	//
	//   * `AGNVerbDriver` is referenced by exactly three files in the module -
	//     GNVerbDriver.cpp and two test files. The GameMode never spawns it.
	//   * Its ONLY spawn is the `gn.night.verbdriver` console command
	//     (GNVerbDriver.cpp:1524, an FAutoConsoleCommand).
	//   * `VerbDriver` occurs 0 times as ASCII in all four .umap files, so no
	//     level places one.
	//
	// So the floor guard that shipped in 5bf3c84 runs ONLY on the scripted
	// verification night. A human player pressing W in the shipped park has no
	// guard on his path at all. That is why this is not a second guard stacked
	// on the first: the first is a QA harness, and this is the product.
	//
	// WHY IT IS A PAWN AND NOT A DRIVER. The thing that falls is the pawn, and
	// the ways it leaves the world are not only "a driver walked it off a
	// ledge": player input, a bad spawn, a physics shove and a level script all
	// end in the same place. One invariant on the pawn covers every path.
	//
	// WHY IT IS PUBLIC, honestly, for the reason UpdateFlashlightBattery is
	// (see its own comment): the tests cannot drive a Tick, and a containment
	// rule that no test can reach is a comment.
	//
	// WHAT IT DOES, in two halves that are deliberately not the same thing:
	//   * PREVENTION  - a floor probe ahead; with no floor ahead this tick's
	//     movement input is dropped, so the pawn decelerates AT the rim instead
	//     of being launched over it. A heuristic, and it can be wrong at a
	//     doorway or a navmesh seam.
	//   * INVARIANT    - arithmetic against a floor datum. An invariant
	//     implemented as a heuristic is not an invariant, so this half is
	//     trace-free and holds in a world with no geometry at all.
	// ---------------------------------------------------------------------

	/**
	 * One containment step. Called from Tick; public so the suite can drive it.
	 *
	 * @param DeltaSeconds Unused. Present because every other Tick step in this
	 *        class takes one and because a future damping term should not
	 *        silently change this call's signature; it is NOT read.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Movement")
	void UpdateFloorContainment(float DeltaSeconds);

	/** True once the datum has been latched from a grounded sample. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Movement")
	bool IsFloorContainmentArmed() const { return bFloorDatumSet; }

	/** The datum, or 0 before it is armed. Printed on every night. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Movement")
	float GetFloorDatumZ() const { return FloorDatumZ; }

	/** Depth in cm below the datum the pawn may be before a trip. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Movement")
	float GetFloorContainmentMarginCm() const { return FloorContainmentMarginCm; }

	/**
	 * A DEFECT COUNTER, and deliberately not clearable at runtime.
	 *
	 * A containment counter a respawn can zero is a counter that can be made to
	 * read zero by pressing the wrong button, so nothing here resets it. The
	 * same reasoning GNVerbDriver applies to FloorGuardTrips.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Movement")
	int32 GetFloorContainmentTrips() const { return FloorContainmentTrips; }

	/** How many ticks the prevention half has dropped movement input. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Movement")
	int32 GetFloorProbeBlocks() const { return FloorProbeBlocks; }

	/** The full text of the last trip, or "" if none. A receipt, not a count. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Movement")
	FString GetLastFloorContainmentLine() const { return LastFloorContainmentLine; }

	/** The one-shot probe state, so a caller can tell "no floor ever found"
	 *  from "the probe is not running". Never both, which is the ambiguity that
	 *  makes "0 blocks" unreadable on its own. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Movement")
	bool IsFloorProbeArmed() const { return bFloorProbeArmed; }

	/**
	 * The two traces, split out so the collision query shapes can be exercised
	 * by the suite without driving the whole containment step.
	 *
	 * PUBLIC for the reason `UpdateFloorContainment` above is: an instrument no
	 * test can reach is a comment, and the suite's first job is to PROVE these
	 * traces can find a floor AND can fail to find one. In a headless world with
	 * no geometry every one of them fails, so a containment rule tested only
	 * against failing traces passes vacuously - which is the failure mode
	 * `AGENTS.md` §2.5 records for `get_simple_collision_count`, an instrument
	 * that reported a confident answer and did not admit it.
	 *
	 * Both write the hit's impact Z on success and leave the out-parameter
	 * untouched on failure - so a FALSE IS UNAMBIGUOUS and a caller cannot read
	 * a stale 0 as a floor at z = 0.
	 *
	 * NOT UFUNCTIONs, deliberately: reflection cannot express a `float&`
	 * out-parameter, so marking them would either fail UHT or silently become a
	 * copy. Plain public C++ is the honest form, and nothing needs them from
	 * Blueprint.
	 *
	 * @param At    the point to trace downward from (already placed ahead, for
	 *              TraceFloorAhead).
	 * @param OutFloorZ  written only on success.
	 */
	bool TraceFloorUnder(const FVector& At, float& OutFloorZ) const;

	/** See TraceFloorUnder. Separate because the two answer DIFFERENT questions
	 *  and are measured independently: "is there ground under me" is the DATUM's
	 *  question and its answer is what the invariant compares against; "is there
	 *  ground in front of me" is the PROBE's question and its answer is what
	 *  decides whether this tick's movement input survives. */
	bool TraceFloorAhead(const FVector& At, float& OutFloorZ) const;

	// ---------------------------------------------------------------------
	// The model, as pure functions. World-free, side-effect-free, and the
	// exact code Tick runs — the tests assert THESE, not a copy of them.
	// ---------------------------------------------------------------------

	/**
	 * One integration step of the charge, in seconds.
	 *
	 * @param InCharge   seconds of charge now.
	 * @param InCapacity FlashlightBatteryCapacity; also the clamp ceiling.
	 * @param InRecoverSeconds FlashlightBatteryRecovery, passed as a TIME and not
	 *        as a rate so the rate is derived here (Capacity / this). A caller
	 *        therefore cannot desynchronise the recovery speed from the recovery
	 *        time designers are shown, which is what keeps the 50 % break-even
	 *        duty cycle in FlashlightBatteryRecovery's comment true.
	 * @param InDrainRate FlashlightBatteryDrainRate, floored at 0 inside. The
	 *        capacity is therefore "seconds of continuous burn AT THIS RATE",
	 *        which is why the shipped 1.0 is what makes the capacity literally
	 *        480 seconds of light and not merely 480 units of something.
	 * @param bSpending  the beam is lit, or a peek is running.
	 * @param bRecovering the torch is off and idle.
	 *
	 * Returns the new charge. Guarantees, each of which is asserted in
	 * Tests/GNFearToolsTests.cpp:
	 *   - never above InCapacity (recovery clamps at the top, not overshoots);
	 *   - never below 0 (drain clamps at the floor, so a 10-second frame during
	 *     a hitch cannot push the gauge negative and make the HUD read -300 %);
	 *   - a non-positive or non-finite DeltaSeconds is a no-op, so a paused
	 *     game, a dilated first frame or a NaN upstream cannot corrupt the
	 *     state;
	 *   - monotonic while spending: the result is <= the input, every frame,
	 *     forever.
	 */
	static float IntegrateBatteryCharge(float InCharge, float InCapacity, float InRecoverSeconds,
		float InDrainRate, bool bSpending, bool bRecovering, float DeltaSeconds);

	/** Band for a normalized charge. Pure so the threshold boundaries can be
	 *  asserted without a world; EGNBatteryBand's doc has the derivation. */
	static EGNBatteryBand ClassifyBattery(float Normalized, float LowThreshold, float CriticalThreshold);

	/**
	 * The dying-bulb beam.
	 *
	 * @param FlickerPhase01 0..1 sawtooth, i.e. Frac(Seconds * Hz). Passed in
	 *        rather than read from a clock so the function is pure and the
	 *        flicker is reproducible frame-for-frame in a test and in a
	 *        replay — an FMath::FRand per frame would make the beam
	 *        unreproducible and the ui_spec §4.3 requirement that the widget
	 *        strobe at the SAME rate as the beam impossible to honour.
	 *
	 * Returns BaseIntensity scaled into [BaseIntensity*FlickerFloor,
	 * BaseIntensity]. Never 0: a hard blackout is a strobe, not a failing bulb,
	 * and spec item N-8 (reduce flashing) is still unresolved, so the floor is
	 * deliberately conservative.
	 */
	static float ComputeFlashlightIntensity(float BaseIntensity, float FlickerFloor, float FlickerPhase01);

	/** --- Chase-only sprint (GDD §12) ---
	 *
	 *  Sprint is deliberately NOT part of the base loop. The constructor comment
	 *  in the .cpp ("Sprint is not part of this game's vocabulary") is the rule
	 *  for the СЛУШАЙ -> ДВИГАЙСЯ -> ОБОРОНЯЙСЯ cycle. GDD §12 carves out
	 *  exactly one exception — "стамина-спринт (Shift только в chase)" — and
	 *  §2.2 keys it to Shift. The gate is one boolean, bChaseGateOpen, evaluated
	 *  in a single place in Tick. Do not add a second path to sprint.
	 *
	 *  OWNERSHIP, RESOLVED 2026-09-27. The gate used to be `bChaseActive` with a
	 *  BlueprintCallable `SetChaseActive`, and that was a dead flag rather than
	 *  a working one: the setter had ZERO callers in C++ (module-wide grep found
	 *  only its own definition) and ZERO references in Content/ (a binary grep
	 *  over every .uasset/.umap found none), so nothing could ever open it,
	 *  `bSprintActive` was false forever, and the loudness axis topped out at
	 *  walk 0.55 — below `AGNThreat::ChargeHearingThreshold` 0.75
	 *  (GNThreat.h:66). Sprint, and with it the whole chase beat, was
	 *  unreachable. The cause was ownership, not a missing wire: the thing that
	 *  should have been raising the gate is a Chase state machine that did not
	 *  exist anywhere in the module.
	 *
	 *  So the gate now has exactly ONE writer and it is not a Blueprint:
	 *  AGrandpaNightGameMode, via SetChaseGateOpen below. The BlueprintCallable
	 *  is gone rather than deprecated, because a deprecated setter is still a
	 *  second writer and a flag with two writers is a bug waiting to happen.
	 *  Verified safe to remove: Content/GrandpaNight/ contains no BP_GNCharacter
	 *  at all, so this class has no Blueprint child to break, and the only
	 *  Blueprint in the project, BP_Threat, does not reference it.
	 */

	/** True only while a chase is open AND stamina is left AND the body is not
	 *  locked out from having just emptied the pool. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	bool IsChaseSprintActive() const { return bSprintActive; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	bool IsChaseActive() const { return bChaseGateOpen; }

	/** 0..1 for the chase HUD bar. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	float GetStaminaNormalized() const;

	/** Seconds of sprint left, 0..pool. The HUD draws the bar from the
	 *  normalized value; this is the raw number a chase log line quotes. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	float GetSprintStaminaSeconds() const { return Stamina; }

	/** Pool size in seconds. Exposed because the pool is per-chase (see
	 *  SetSprintStaminaProfile), so it is not a constant the UI may bake. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	float GetSprintStaminaPoolSeconds() const { return SprintStaminaPool; }

	/** Seconds of NOT sprinting needed to refill the pool from empty. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	float GetSprintStaminaRecoverySeconds() const { return SprintStaminaRecovery; }

	/** Fraction of the pool that must be back before sprint resumes after an
	 *  exhaustion. Exposed for the same reason as the pool and recovery above:
	 *  it is a per-class design number, and GNChaseTests.cpp has to assert the
	 *  real latch boundary rather than one it typed itself. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	float GetSprintResumeStaminaFraction() const { return SprintResumeStaminaFraction; }

	/** True once the pool has hit zero and the body is refusing sprint until
	 *  it recovers past SprintResumeStaminaFraction. The HUD turns the bar red
	 *  on this; it is also the flag the automation test asserts against, so it
	 *  is a real contract rather than a cosmetic one. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	bool IsStaminaExhausted() const { return bStaminaExhausted; }

	// --- Noise ladder, read side ---
	//
	// These exist for the same reason GetFlashlightRange() does at the top of
	// this class: the values are protected tunables whose only other reader is
	// the code that consumes them, and GNChaseTests.cpp has to assert the
	// GAIT-vs-THRESHOLD ordering against the real numbers rather than against
	// literals it typed itself. A test that re-declares 0.55 and 0.75 tests its
	// own arithmetic; a test that reads them off the CDO tests the design.
	//
	// GetGaitNoiseLoudness and EmitFootstepNoise both call ComputeGaitLoudness
	// (private, below), so asserting through the getter cannot pass while the
	// shipped path computes something else. They used to be two hand-copied
	// blocks, which made that guarantee a comment with no mechanism behind it.
	// The multipliers are read-only here; nothing outside the class writes them.

	/** Emitted loudness for a gait, exactly as EmitFootstepNoise computes it.
	 *  0.2475 crouched, 0.55 walking, 1.65 sprinting at the shipped defaults. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Noise")
	float GetGaitNoiseLoudness(bool bSprinting, bool bCrouched) const;

	UFUNCTION(BlueprintPure, Category = "Grandpa|Noise")
	float GetFootstepNoiseLoudness() const { return FootstepNoiseLoudness; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Noise")
	float GetSprintNoiseLoudnessMultiplier() const { return SprintNoiseLoudnessMultiplier; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Noise")
	float GetCrouchedNoiseMultiplier() const { return CrouchedNoiseMultiplier; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Noise")
	float GetLandingNoiseLoudness() const { return LandingNoiseLoudness; }

	/** Centimetres of travel between footstep noise emissions. Paired with the
	 *  speeds this yields the step cadence: 240/120 = 2.00 steps/s walking,
	 *  400/120 = 3.33 steps/s sprinting. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Noise")
	float GetFootstepIntervalDistance() const { return FootstepIntervalDistance; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	float GetWalkSpeed() const { return WalkSpeed; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Sprint")
	float GetSprintSpeed() const { return SprintSpeed; }

	/** Opens/closes the chase window. Sprint is refused outright while false.
	 *
	 *  THE ONLY WRITER OF bChaseGateOpen. Deliberately NOT a UFUNCTION: the
	 *  previous version was BlueprintCallable and that is precisely what let
	 *  the gate drift into a state nobody ever set. Caller:
	 *  AGrandpaNightGameMode::StartChaseBeat / EndChaseBeat, and nothing else.
	 *  A level does not get to open a chase on its own — the night clock owns
	 *  the beats (GDD §12 CHASE_1 at the Phase 1->2 handoff, CHASE_2 at
	 *  Phase 3->4), and a beat opened by hand would be a beat no test can
	 *  reproduce.
	 *
	 *  POSTCONDITION ON THE CLOSING EDGE, and it is checked by the caller rather
	 *  than on the next frame: when this returns with bOpen == false,
	 *  IsChaseSprintActive() is false and MaxWalkSpeed is WalkSpeed. The
	 *  function re-resolves the gait itself for that reason — see
	 *  ApplySprintGait. The exhaustion latch is NOT part of the postcondition
	 *  and deliberately survives: a player who emptied the bar in CHASE_1 is
	 *  still out of breath when the beat ends, and only RefillSprintStamina
	 *  clears it. */
	void SetChaseGateOpen(bool bOpen);

	/** Replaces the pool and recovery for the beat that is starting.
	 *
	 *  Per-beat because the two chases are not the same shape: CHASE_1 is 20 s
	 *  of open yard against a 520 cm/s Charge, and CHASE_2 is 26 s of vertical
	 *  tower deck where the player stands still more and has to spend stamina
	 *  in short bursts on narrow decking. One shared profile fits neither. The
	 *  numbers are the GameMode's, in FGNChaseBeatRule; the clamp is here
	 *  because SprintStaminaPool is also a divisor (GetStaminaNormalized) and
	 *  SprintStaminaRecovery is one in the recovery rate, and a zero in either
	 *  would hand the HUD a NaN or divide by zero mid-chase. */
	void SetSprintStaminaProfile(float InPoolSeconds, float InRecoverySeconds);

	/** Refills the pool and clears the exhaustion latch. Called when a chase
	 *  starts, so a player who emptied the bar in CHASE_1 does not open
	 *  CHASE_2 already broken, and so the log line for a beat start always
	 *  reports a comparable stamina figure. */
	void RefillSprintStamina();

	/** Reports a chase beat's opening noise at this actor's own position.
	 *
	 *  WHY A WRAPPER AND NOT A PUBLIC MakeNoiseForAI. The ReportNoiseEvent path
	 *  stays owned by the character, next to the gait ladder that produces
	 *  every other noise this game emits; the chase beat asks the owner for a
	 *  noise instead of reaching past it. Nothing here writes AI state - the
	 *  antagonist's own perception decides what the stimulus means, exactly as
	 *  it does for a sprint footstep.
	 *
	 *  Added for the beat's lure (GrandpaNightGameMode.h, bChaseEmitsLure):
	 *  measured in w92 run E, a silent player standing 19 m back won the night
	 *  with both beats resolving on their gates and the antagonist never
	 *  approaching. */
	void ReportChaseLureNoise(float Loudness);

	/** The loudness the last chase lure actually asked this character to report.
	 *
	 *  Exists because the first shape of the gate was not a gate: the test
	 *  recomputed `ChaseLureReachCm / HearingRange` and compared it with itself,
	 *  so a hardcoded literal at the beat's call site stayed green. Recording
	 *  what arrived here is the only way to assert what the product DID rather
	 *  than re-derive what it should have done from the same inputs (the
	 *  "formula exists three times" defect, AGENTS.md §4.1). Not a gameplay
	 *  value: nothing reads it outside tests.
	 *
	 *  STICKY on purpose: it records the last lure this character was asked to
	 *  report and is never reset, so a reader must not treat `0.0f` as "a beat
	 *  emitted nothing" - it is "nothing was ever asked of this pawn". A test
	 *  that needs the latter must reset it or read ChaseLureCount instead. */
	float LastChaseNoiseLoudness = 0.0f;

	/** Bridge for a real Enhanced Input action once IMC assets exist
	 *  (todo #0). Until then the runtime bootstrap in InitializeInputBootstrap
	 *  binds Shift. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Sprint")
	void SetSprintHeld(bool bHeld);

	/** Toggle the flashlight. Notifies the GameMode so Grandpa can react. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Flashlight")
	void SetFlashlight(bool bOn);

	/** Hold-to-listen: stand still, ears open, flashlight forced off. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Listen")
	void SetListening(bool bActive);

	/**
	 * Peek: lean out without stepping out.
	 *
	 * BOUND TO Q. This block used to say "THERE IS NO KEY FOR THIS", and that was
	 * true when it was written: peek had a full implementation, six tests, an FOV
	 * offset and a camera move, and no way in. The key, the `PeekAction` member
	 * (above) and the Q MapKey in InitializeInputBootstrap were added afterwards;
	 * the prohibition is preserved here as history, not as a rule. The current
	 * input table is eleven UInputActions and eighteen MapKey entries.
	 *
	 * ⛔ THE "E is still NOT bound" PARAGRAPH THAT USED TO SIT HERE IS NOW
	 * HISTORY, NOT A RULE. E was reserved for cover/hide (GDD.md:92 «Укрытия
	 * (E)») and is now bound to HideAction; ui_spec §2.5 item N-4's HideVolume is
	 * AGNHideVolume (Hide/GNHideVolume.h). Q was chosen precisely so this could
	 * happen, and it did. Do not re-copy the old prohibition into a new comment.
	 *
	 * Refused (each with its own [GNLog] line, and each a no-op rather than a
	 * partial entry): while dead, while hiding (the torch is forced off on entry,
	 * so the light test would report the symptom instead of the cause), while
	 * listening (listening claims the eyes and forces the torch off), while the
	 * battery is exhausted, and while the light is off — peeking is looking, and
	 * looking here means the torch.
	 * Ends by itself after PeekMaxDuration, on any movement input, when
	 * listening starts, when the light goes out, and when the battery dies.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Peek")
	void SetPeeking(bool bActive);

	/** --- Hide / breath, write side ---
	 *
	 *  The overlap handlers on AGNHideVolume call the two registration
	 *  functions; the character owns the list, the choice and the state. */
	void RegisterHideVolume(AGNHideVolume* Volume);
	void UnregisterHideVolume(AGNHideVolume* Volume);
	void RegisterPuddleVolume(AGNPuddleVolume* Volume);
	void UnregisterPuddleVolume(AGNPuddleVolume* Volume);

	/** --- Narrative: readable notes, write side ---
	 *
	 *  The overlap handlers on AGNNoteActor (Narrative/GNNoteActor.h) call the
	 *  two registration functions; the character owns the in-range list and
	 *  picks the NEAREST on R. Same split as the hide volumes: the actor is a
	 *  trigger with a payload, the pawn decides what a press means. */
	void RegisterNoteActor(AGNNoteActor* Note);
	void UnregisterNoteActor(AGNNoteActor* Note);

	/**
	 * Read the nearest note in range. R's handler, and the Blueprint-callable
	 * verb, so a sequencer or a widget can drive it too.
	 *
	 * Refusals are no-ops with their own [GNLog] line, the SetPeeking/SetHiding
	 * pattern: no-note (nothing in range), dead (a note cannot be read while
	 * the night is over). A RE-READ is not a refusal: it shows the text again
	 * and merely does not count twice (AGNNoteActor::ReadNote's contract).
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Narrative")
	bool TryInteract();

	/** Enter or leave cover. E's handler, and the Blueprint-callable verb.
	 *
	 *  Refusals, each a no-op with its own [GNLog] line (the SetPeeking
	 *  pattern): dead, no-volume, chase, volume-lost. On success the body
	 *  anchors, a held peek ends, a held sprint is dropped and the torch is
	 *  forced OFF (a light in cover defeats the verb). */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Hide")
	void SetHiding(bool bActive);

	/** Forced release with a machine-readable reason token. Death and the
	 *  opening of a chase call this; a voluntary release is SetHiding(false),
	 *  and its silence is the difference between the two. */
	void ForceExitHide(FName Reason);

	/** Hold / release breath. Space's handler while hidden.
	 *
	 *  Start requires bHiding, a live body and MinBreathToHoldSeconds of the
	 *  shared stamina pool; it ends a listen (two drains must not stack) and
	 *  latches GetHideBreathLoudness() for the whole hold. A voluntary release
	 *  is silent. Emptying the pool forces an exhale at exactly
	 *  AGNThreat::StalkHearingThreshold and locks recovery for
	 *  BreathRecoveryLockSeconds. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Hide")
	void SetHoldingBreath(bool bActive);

	/** Space, while hidden, is breath-hold instead of jump (GAMEPLAY_LOOP §6.5
	 *  option iii). PUBLIC because the deferral is a contract the suite drives
	 *  directly: FGNCharacterTestAccessor has no jump handler and the accessor
	 *  file is not this lane's to extend. */
	void HandleJumpStart();
	void HandleJumpEnd();

	/** Called by the GameMode when Grandpa catches the player. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Death")
	void TriggerDeath();

	/** --- Blueprint hooks (audio / UI layer) --- */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Flashlight")
	void OnFlashlightToggled(bool bOn);

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Listen")
	void OnListeningChanged(bool bActive);

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Footsteps")
	void OnFootstepTaken(bool bCrouched);

	/** Breath held or released. Fired on every transition including the forced
	 *  exhale, because the exhale is the one the player must hear. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Hide")
	void OnBreathHoldChanged(bool bIsHolding);

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Death")
	void OnDeath();

	/** Chase HUD bar. Quantised to 20 steps in Tick so it is not called every
	 *  frame. Caller: the chase stamina widget. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Sprint")
	void OnStaminaChanged(float Normalized);

protected:
	// The test suite has to drive Tick by hand and read two tunables that are
	// deliberately not public API, so it goes through one friended accessor
	// rather than through 25 friend declarations - and rather than making Tick
	// public, which would let gameplay code step a character outside the actor
	// tick system. See Tests/GNTestAccessors.h.
	#if WITH_DEV_AUTOMATION_TESTS
	friend struct FGNCharacterTestAccessor;
	#endif

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	/** Builds the runtime IMC + eleven UInputActions (ten verbs plus the menu).
	 *  Called from the constructor and nowhere else: SetupPlayerInputComponent
	 *  binds these actions, and the engine calls that BEFORE BeginPlay, so assets
	 *  created in BeginPlay are still null at bind time and every keypress is
	 *  silently dropped. There is no Blueprint-override path - see the function's
	 *  own comment for why the old early-return branch was unreachable. */
	void InitializeInputBootstrap();

	/** Adds DefaultMappingContext to the owning local player's Enhanced Input
	 *  subsystem, if a player controller and local player exist and the context is
	 *  not already applied.
	 *
	 *  TWO CALLERS, on purpose: BeginPlay (the initial spawn) and
	 *  SetupPlayerInputComponent (a pawn spawned into an already-begun world runs
	 *  BeginPlay before possession, so GetController() is null there; PawnClientRestart
	 *  calls SetupPlayerInputComponent after possession). HasMappingContext makes
	 *  the pair idempotent. */
	void AddRuntimeMappingContext();

	/** Fires on every touchdown. Two jobs: the fall-death check and the landing
	 *  noise. Overridden rather than polled from Tick because Landed() is the
	 *  engine's own "the character is on the ground now" edge, and a fall-death
	 *  rule that can fire twice per landing is not a rule. */
	virtual void Landed(const FHitResult& Hit) override;

	/** Records the height the current fall started from. MOVE_Falling is entered
	 *  by every jump, every walk off a ledge and every stair, so this is the
	 *  only place the fall's true drop can be measured from. */
	virtual void OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode) override;

	/** Candles of the flashlight beam. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float FlashlightIntensity = 26000.0f;

	/** Effective beam reach for Grandpa's beam-hit test. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float FlashlightRange = 2400.0f;

	// ---------------------------------------------------------------------
	// Battery (GDD.md:91) — every number justified against the
	// shipped night length. Read that derivation before changing any of them;
	// the whole set is a single argument and the numbers are not independent.
	// ---------------------------------------------------------------------
	//
	// THE PACING ANCHOR, measured not guessed. All four pointers below were
	// re-read on 2026-12-08, after the owner's P1-2 retune
	// (`_staging/roadmap/owner_rulings_2026-12-08.md:11`: 80 s/game-hour on
	// every level). AGrandpaNightGameMode advances the clock at
	// `CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour`
	// (GrandpaNightGameMode.cpp:1810) with
	// `float RealSecondsPerGameHour = 80.0f` (GrandpaNightGameMode.h:516) and
	// ends the night at `CurrentGameHour >= 6.0f` (GrandpaNightGameMode.cpp:1875).
	// So the shipped night is 6 x 80 = 480 s — it was 6 x 60 = 360 s before the
	// retune. The GameMode's own comment at :1803 states that wall-time figure
	// independently ("`6 * RealSecondsPerGameHour` seconds of WALL time whatever
	// the frame rate"). GDD.md:93 promises «фаза 2 — реальные 8 минут до 6:00»,
	// i.e. 480 s. The battery is therefore sized against 480, which since the
	// retune is exactly the shipped night: the clock and the GDD agree, and the
	// capacity invariant below is the zero-headroom case the owner accepted.

	/** Seconds of continuous burn at FlashlightBatteryDrainRate.
	 *
	 *  480 = exactly GDD.md:93's 8-minute night, and since the 2026-12-08 P1-2
	 *  retune it is exactly the shipped night too (it was 1.33x the old 360 s).
	 *  THE INVARIANT: a player who holds the beam on for the whole night
	 *  reaches dawn, and at the worst legal night length reaches it at exactly
	 *  zero — the zero-headroom case the owner accepted with the retune. The
	 *  battery may cost you margin; it may never cost you the night.
	 *  A capacity under 480 s would make "light on all night" fatal, which
	 *  contradicts GDD.md:93's «дожить» and turns a pacing pressure into a
	 *  deathtrap with no counterplay.
	 *
	 *  Also exactly divisible by the 5-cell gauge of ui_spec §4.3 (96 s/cell),
	 *  so one cell is a legible amount of time rather than a fifth of a
	 *  fraction. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float FlashlightBatteryCapacity = 480.0f;

	/** Charge units burned per second while the beam is lit or a peek is
	 *  running. 1.0 makes one unit one second, which is the same convention
	 *  UpdateSprint already uses for the stamina pool ("One stamina unit is one
	 *  second of sprint", GNCharacter.cpp:575), so the two resources are
	 *  read the same way in the HUD and in the log. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float FlashlightBatteryDrainRate = 1.0f;

	/** Seconds of torch-off time to refill the capacity from empty, so the
	 *  recovery rate is Capacity / this = 480 / 240 = 2.0 units/s.
	 *
	 *  240 makes the BREAK-EVEN DUTY CYCLE EXACTLY 50 %: over a 480 s night,
	 *  240 s in the beam and 240 s in the dark is precisely neutral, above half
	 *  you finish short and below half you finish ahead. That single number is
	 *  what turns GDD.md:91's «экономь» into arithmetic a player can do in their
	 *  head, instead of a vibe.
	 *
	 *  Recovery is 2x faster than drain on purpose: an overspend must be a
	 *  scare inside one phase, never a death spiral. At 1:1 a single bad night
	 *  segment would be unrecoverable before dawn, which is the failure mode the
	 *  capacity invariant above exists to prevent. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float FlashlightBatteryRecovery = 240.0f;

	/** Normalized charge below which the beam flickers, the gauge goes amber
	 *  and a dying bulb starts making noise he can hear. 0.20 is
	 *  ui_spec §4.3's own `low` boundary, verbatim. Not re-picked. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float BatteryLowFraction = 0.20f;

	/** Normalized charge below which the flicker doubles in rate and the last
	 *  gauge cell goes red. 0.05 is ui_spec §4.3's `critical`, verbatim. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float BatteryCriticalFraction = 0.05f;

	/** The charge must climb back to this before the light will fire again.
	 *  Deliberately EQUAL to BatteryLowFraction: "warned" and "re-armed" are then
	 *  one line in one place rather than two magic fractions that can drift. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float BatteryRearmFraction = 0.20f;

	/** Flicker rate in the low band. ui_spec §4.3 mandates the UI strip strobe
	 *  at ~7 Hz here and requires it to share the beam's rate, so this is the
	 *  single source and the widget must read it rather than own a copy. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float BatteryFlickerHz = 7.0f;

	/** Flicker rate in the critical band. ui_spec §4.3: ~12 Hz. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float BatteryFlickerHzCritical = 12.0f;

	/** Dimmest the beam ever gets, as a fraction of FlashlightIntensity.
	 *  0.25 and not 0: a hard blackout is a strobe rather than a failing bulb,
	 *  and ui_spec §2.5 item N-8 (a photosensitivity control) is still
	 *  unresolved while GDD.md:95 mandates a red flash regardless, so the
	 *  floor stays conservative until someone owns that decision. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float BatteryFlickerFloor = 0.25f;

	/** Loudness of the dying bulb, emitted through the verified
	 *  UAISense_Hearing::ReportNoiseEvent path.
	 *
	 *  0.35 is ABOVE AGNThreat::StalkHearingThreshold 0.30 (GNThreat.h:50) and
	 *  BELOW ChargeHearingThreshold 0.75 (GNThreat.h:66), so a dying flashlight
	 *  makes him COME — and never makes him charge. Exactly one band, on
	 *  purpose: the warning is «он идёт», not «ты уже мёртв». At the engine's
	 *  shipped HearingRange 4000 cm that is an audible radius of 1400 cm = 14 m
	 *  (audible distance is HearingRange * Loudness, linear —
	 *  AISense_Hearing.cpp:147), which is a nuisance you can walk out of and
	 *  not a death sentence. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float DyingFlashlightNoiseLoudness = 0.35f;

	/** Seconds between dying-bulb noise events, so the bulb is heard as a
	 *  stuttering RHYTHM and not as a continuous hum: at 1.5 s that is 0.67
	 *  events/s, and the gated burst on the band edge plus these repeats is
	 *  what tells the player the light is dying even with the HUD collapsed. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Flashlight")
	float DyingFlashlightNoiseInterval = 1.5f;

	/** Walk speed outside a chase. Was hard-coded 240 in the constructor;
	 *  promoted to a tunable so the chase sprint has something to fall back to. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Movement")
	float WalkSpeed = 240.0f;

	/** --- Chase sprint (GDD §12) ---
	 *  Every number here is [PROPOSED] unless the comment says otherwise:
	 *  GDD §12 names the sprint and its chase-only scope but gives no speeds,
	 *  no pool size and no recovery rate. The 3.0 noise multiplier is the one
	 *  value the GDD does pin down, via §2.2's 40 m / 120 m.
	 */

	/** [PROPOSED] Sprint speed, ~1.67x WalkSpeed. A kid sprinting for a few
	 *  seconds. Never applied outside a chase — the gate is evaluated in Tick. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Sprint")
	float SprintSpeed = 400.0f;

	/** [PROPOSED] Seconds of continuous sprint the pool holds, outside a chase.
	 *  CHASE_1 uses 6 and CHASE_2 uses 8 (FGNChaseBeatRule in
	 *  GrandpaNightGameMode.h), so this default is what a player sees during
	 *  traversal and before the first beat. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Sprint")
	float SprintStaminaPool = 6.0f;

	/** [PROPOSED] Seconds of not-sprinting to refill the pool from empty, outside
	 *  a chase. CHASE_1 uses 12 and CHASE_2 uses 10. Twice the pool on a chase
	 *  with flat ground, so a panicked sprint costs more than a clean one. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Sprint")
	float SprintStaminaRecovery = 12.0f;

	/** GDD §2.2: "Дед слышит на 40 м. Бег (Shift) — на 120 м, почти самоубийство."
	 *  120/40 = 3.0, so sprinting triples the emitted footstep loudness. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Sprint")
	float SprintNoiseLoudnessMultiplier = 3.0f;

	// ---------------------------------------------------------------------
	// LISTEN and PEEK — the two verbs, priced.
	//
	// They cost DIFFERENT resources on purpose, and the split is what makes them
	// two abilities rather than one ability with two animations:
	//
	//   LISTEN  stamina. Free of the battery, and it forces the light OFF, so it
	//           is the floor the game can never take away from the player.
	//   PEEK    battery. Requires the light to be ON, so it is exactly as
	 //           expensive as holding the beam and strictly cheaper than it,
	 //           because peeking does not move you and makes no noise.
	//
	// A single stamina pool serves listen and sprint (ui_spec §4.4: «no second
	// bar, no second widget»), so listening in the base loop rations the chase
	 // sprint. That tension is free — it costs no new UI, no new bar and no new
	// resource — and it is why listening is priced against the sprint's
	// recovery time rather than against the night.
	// ---------------------------------------------------------------------

	/** Stamina units per second while listening. Sprint drains 1.0/s out of a
	 *  SprintStaminaPool of 6 s, so the whole pool buys 6 / 0.35 = 17.1 s of
	 *  continuous listening.
	 *
	 *  Two constraints pick 0.35 and neither is taste:
	 *
	 *  (1) It must exceed the sprint drain's 1.0 : 1.0 ratio or listening would
	 *      be unaffordable. At 0.5 a full 6 s pool buys 12 s of listening and
	 //      refilling costs SprintStaminaRecovery 12 s, so every listen session
	 *      would finish the bar lower than it started and the verb would be
	 *      usable only inside a chase — which is sprint's scope, not its own.
	 //      At 0.35 the round trip is 12 s to spend 4.2 units and 12 s to
	 //      recover them: sustainable at a ~29 % duty cycle, so listening is a
	 //      tool you may use in the base loop at the cost of your escape
	 //      reserve.
	 *
	 *  (2) It must not outlast the vignette's own designed arc. ui_spec §4.5
	 *      ramps the heartbeat 62 -> 104 BPM over the first 6 s and then holds;
	 //      17.1 s is ~2.8x that, so a listener gets the full arc and a bounded
	 //      tail, and cannot camp in the state for the whole night.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Listen")
	float ListenStaminaDrainRate = 0.35f;

	/** Field of view while listening, in degrees. ui_spec §4.5 #1: 90 -> 74.
	 *  The 90 is NOT hardcoded: BeginPlay reads FirstPersonCamera->FieldOfView so
	 *  a level's own base FOV is respected. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Listen")
	float ListenFOV = 74.0f;

	/** Seconds for the listening FOV to travel the whole way in, and out.
	 *  0.18 / 0.30 are ui_spec §4.5's Engaging and Releasing durations, verbatim.
	 *  Release is deliberately slower than engage for the reason that spec states
	 *  at :1139 — coming out is the vulnerable moment and a snap-off reads as a
	 *  camera cut. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Listen")
	float ListenEngageSeconds = 0.18f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Listen")
	float ListenReleaseSeconds = 0.30f;

	/** Seconds a single peek may last before it ends by itself. A lean, not a
	 *  stance. [PROPOSED] 2.5 s buys 9.6 peeks out of one 5 % gauge cell (24 s
	 *  of light), against 0.6 peeks if you hold the beam for the same 24 s —
	 *  which is the pricing statement: looking is cheap, being seen while
	 *  looking is what the beam costs you. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Peek")
	float PeekMaxDuration = 2.5f;

	/** Lateral camera offset at full lean, in cm. 40 cm clears a bush and the
	 *  gazebo's edge (GDD.md:77's cover list) and stays a plausible lean rather
	 *  than a teleport.
	 *
	 *  ⛔ THE PART THAT MATTERS IS WHAT DOES NOT MOVE. This offsets the CAMERA
	 *  only; the actor's capsule and its rotation are untouched. Grandpa's beam
	 *  test reads `Player->GetActorLocation()`, `Player->GetActorForwardVector()`,
	 *  `Player->GetFlashlightRange()` and `Player->IsFlashlightOn()`
	 *  (GNThreat.cpp:2244-2247), so a leaned camera is genuinely invisible
	 *  to it: you see around the corner and the aim cone has not moved a
	 *  centimetre. That is "look without exposing yourself" as a real mechanical
	 *  property of the current threat code, not a promise. The limit to report:
	 *  making the capsule lean too would be a GNThreat.cpp + GNCharacter.h
	 //  change outside this file set. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Peek")
	float PeekLeanDistance = 40.0f;

	/** Seconds for the lean to travel out and back. Faster than listening
	 *  because a peek has to feel instant or it is a stance; still slower on
	 *  the way back, for the same reason listen's release is. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Peek")
	float PeekEngageSeconds = 0.15f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Peek")
	float PeekReleaseSeconds = 0.25f;

	/** The two ability prices, as getters. Same convention and same reason as the
	 *  noise getters above: a price is a design value that a HUD, a dev overlay
	 *  and Tests/GNFearToolsTests.cpp all have to be able to read, and reading it
	 *  off a protected UPROPERTY is not an option for any of the three. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Listen")
	float GetListenStaminaDrainRate() const { return ListenStaminaDrainRate; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|Peek")
	float GetPeekMaxDuration() const { return PeekMaxDuration; }

	// ---------------------------------------------------------------------
	// HIDE / BREATH / PUDDLE - the DEFEND verbs, priced.
	//
	// ONE POOL, THREE CLAIMANTS. Sprint (1.0/s), breath (1.2/s) and listen
	// (0.35/s) all spend the same stamina; UpdateSprint is the only arbiter and
	// the order is sprint -> breath -> listen -> recovery. Sprint and breath
	// cannot overlap because opening a chase forces the hide open (D4), and
	// breath and listen cannot overlap because starting a hold calls
	// SetListening(false). See _staging/roadmap/design_defend.md §3.1.
	// ---------------------------------------------------------------------

	/** Stamina units per second while holding breath. 1.2/s against the 6 s
	 *  pool = exactly 5.0 s of hold, which is GAMEPLAY_LOOP.md §5.3 and
	 *  reconciles LEVELS_TOWER_HOMEDAWN_SPEC.md §2.7.4's 5.0 s. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
	float BreathStaminaDrainRate = 1.2f;

	/** Minimum stamina a hold may START with. 0.6 = 10 % of the pool, and it
	 *  exists to kill the stutter-hold exploit (hold 0.05 s, release, repeat)
	 *  that would otherwise make the meter free. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
	float MinBreathToHoldSeconds = 0.6f;

	/** Seconds between quiet-breath noise emissions while hidden and NOT
	 *  holding. 1.0 s keeps the refresh cheap in events while still being a
	 *  rhythm the threat can track. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
	float BreathNoiseIntervalSeconds = 1.0f;

	/** Seconds of recovery lost after a FORCED exhale. The exhale itself is
	 *  only Stalk-loud, so this lock is the failure's real cost
	 *  (DIFFICULTY_MODEL.md:244). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
	float BreathRecoveryLockSeconds = 2.0f;

	/** GDD.md:92's «слышно Деду, если тот в 3 м», in centimetres. The emitted
	 *  loudness is DERIVED from this and the live threat's HearingRange
	 *  (ComputeHideBreathLoudness), never typed as 0.075. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
	float HideBreathAudibleCm = 300.0f;

	/** Seconds for the eye to drop into cover and come back out. Release is
	 *  slower than engage for the same reason listen's is: coming out is the
	 *  vulnerable moment and a snap reads as a camera cut. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
	float HideEngageSeconds = 0.25f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
	float HideReleaseSeconds = 0.35f;

	/** Emitted-loudness multiplier for a step taken in standing water. 1.75 is
	 *  the design's number: it lifts a crouch step from below the stalk gate to
	 *  just above it (0.2475 * 1.75 * 0.75 = 0.3248) and keeps a walk step
	 *  0.028 below the charge gate. Both margins are asserted as ordering in
	 *  GNDefendTests, not as literals. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Puddle")
	float PuddleNoiseMultiplier = 1.75f;

	/** The rain's masking of a footstep. THE CHARACTER'S DEFAULT IS 1.0 AND
	 *  THAT IS LOAD-BEARING: the authored 0.75 belongs to
	 *  AGrandpaNightGameMode::RainMaskingFactor, which pushes it at night
	 *  start. A 0.75 default here would silently change what
	 *  GetGaitNoiseLoudness reports on a CDO, where the existing chase and
	 *  fear-tools tests pin the raw 0.2475 / 0.55 / 1.65 ladder. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Puddle")
	float RainMaskingFactor = 1.0f;

private:
	void HandleMove(const struct FInputActionValue& Value);
	void HandleLook(const struct FInputActionValue& Value);
	void HandleFlashlight();
	void HandleListenStart();
	void HandleListenEnd();
	/** Q down / Q up. The input-layer path into SetPeeking(true); the verb driver
	 *  (GNVerbDriver.cpp) calls SetPeeking(true) too, and that is deliberate. */
	void HandlePeekStart();
	void HandlePeekEnd();
	void HandleCrouch();
	void HandleSprintStart();
	void HandleSprintEnd();
	/** E. One toggle, not two handlers: hiding is a single state and two
	 *  entry points would each need to know the other's condition. */
	void HandleHideToggle();

	/** R. The input-layer path into TryInteract(); the split exists for the
	 *  same reason HandlePeekStart/SetPeeking has one — the verb is callable
	 *  from outside input, the handler only ever runs for a key press. */
	void HandleInteract();

	/** The note the R press should read: nearest by 2D distance among the
	 *  registered, live actors, or nullptr. 2D because a note on a table and
	 *  a crouched player differ by 60 cm of eye height, not by 60 cm of reach. */
	AGNNoteActor* GetNearestNoteInRange() const;

	/**
	 * Esc. Opens the pause menu when the game is running and closes it when the
	 * game is already paused.
	 *
	 * Both directions live here rather than two handlers, because a single toggle
	 * is a single fact and two handlers would each need to know the other's
	 * condition. UGNMenuSystem owns the real pause, the input-mode switch and the
	 * refusal reasons; this function only decides which way to ask.
	 */
	void HandleMenuToggle();
	void EmitFootstepNoise();

	/** The gait arithmetic, in ONE place. Both the public GetGaitNoiseLoudness
	 *  getter and EmitFootstepNoise call this, so the getter measures the shipped
	 *  expression instead of a hand-copied mirror of it. */
	static float ComputeGaitLoudness(float BaseLoudness, float CrouchedMultiplier,
		float SprintMultiplier, bool bSprinting, bool bCrouched);

	/** One exit path for every way out of cover. `Reason` is the
	 *  machine-readable token (`toggle`, `left-volume`, `death`, `chase`,
	 *  `volume-lost`); a voluntary release is silent, the others log. */
	void ExitHide(FName Reason);

	/** The loudness this hold breathes at, from the LIVE threat's HearingRange
	 *  through the GameMode, or the CDO when there is no mode (a headless
	 *  fixture). One call site on the design side, one on the GameMode side,
	 *  both through ComputeHideBreathLoudness. */
	float ResolveHideBreathLoudness() const;

	/** The forced exhale's loudness: EXACTLY AGNThreat::StalkHearingThreshold,
	 *  read live when possible and off the CDO otherwise. Deriving it rather
	 *  than storing 0.30 keeps one owner of the gate. */
	float ResolveForcedExhaleLoudness() const;

	/** Report one breath noise through the real hearing sense and record what
	 *  the pawn was asked to report (the LastChaseNoiseLoudness seam). */
	void EmitBreathNoise(float Loudness);

	/** Drains or recovers the pool for this frame, and owns the [GNLog] line
	 *  about the exhaustion latch. Split out of Tick so the two halves of a
	 *  frame — the speed/stamina decision and the footstep noise that reads it
	 *  — cannot drift into the wrong order again.
	 *
	 *  The gait decision and the walk/sprint speed are NOT in here; they are in
	 *  ApplySprintGait, which is also what SetChaseGateOpen calls. The pool and
	 *  the gait have two different callers each, and the [GNLog] sprint-edge
	 *  lines moved with the decision that causes them rather than staying here
	 *  to be emitted by whoever happened to notice the transition. */
	void UpdateSprint(float DeltaSeconds);

	/**
	 * THE ONE WRITER of bSprintActive and of MaxWalkSpeed, plus the [GNLog]
	 * sprint edges. Two callers, and that is the point:
	 *
	 *   - UpdateSprint, once per frame;
	 *   - SetChaseGateOpen(false), on the frame a chase RESOLVES.
	 *
	 * ⛔ WHY THE SECOND CALLER EXISTS, since it looks like a second writer and
	 * is not. SetChaseGateOpen used to do exactly one thing on the closing edge:
	 * drop a held Shift. Both of the values above are written in one place, and
	 * that place is the per-frame path — so after the gate shut, the character
	 * still reported IsChaseSprintActive() == true and still moved at SprintSpeed
	 * 400 for the rest of the frame. Dropping the key stops the NEXT frame from
	 * sprinting; it does not undo the frame that already did. A state that is
	 * only corrected on the following tick is a state that is briefly a lie, and
	 * the GameMode that closes a beat is entitled to ask the player whether he
	 * is still sprinting.
	 *
	 * Writing MaxWalkSpeed from SetChaseGateOpen as well would have been the
	 * obvious patch and is the wrong one: two writers means the opening edge and
	 * the closing edge can disagree about what "sprint" means, and only one of
	 * them can be right. Naming the writer and calling it from both places keeps
	 * a single definition with two entry points. See the block comment above
	 * AGNCharacter::ApplySprintGait in the .cpp for the full argument.
	 */
	void ApplySprintGait();

	/** Advances both ability blends, applies the camera, and owns every
	 *  [GNLog] line about listen and peek. Split out of Tick for the same reason
	 *  UpdateSprint was: the FOV and the lean are two writers on one component,
	 *  and they must not be written from two places. */
	void UpdateAbilities(float DeltaSeconds);

	/** The single writer of FirstPersonCamera->FieldOfView and
	 *  FirstPersonCamera->SetRelativeLocation. Called only from
	 *  UpdateAbilities, and only when the composed value has actually moved, so
	 *  a level that poses the camera is not fought every frame.
	 *
	 *  ⛔ THIS IS A DELIBERATE DEVIATION FROM ui_spec §4.5, and the widget lane
	 *  needs to know. That table assigns effect #1 (FOV 90 -> 74) to a
	 *  UWidgetAnimation, while naming `UCameraComponent::FieldOfView` on
	 *  AGNCharacter::FirstPersonCamera as the property. Both cannot own it: a
	 *  widget animation and a Tick-driven blend write the same float and the
	 *  loser flickers. The camera is this class's, so this class owns it, and
	 *  the vignette widget must animate only its own elements (the edge
	 *  darkening, the letterbox, the pulse ring). */
	void UpdateCameraForAbilities();

	/** Kills the beam and fires OnFlashlightToggled + the GameMode hop, with no
	 *  bDead guard. SetFlashlight() is guarded (a dead player may not toggle the
	 *  light) but TriggerDeath() must still put the torch out *audibly* — the
	 *  death beat is the light going dark. Before this helper existed
	 *  the light-off was a silent no-op, because SetFlashlight() early-returns on
	 *  bDead and TriggerDeath() calls it after latching. One code path, no
	 *  ordering trap. */
	void ForceFlashlightOff();

	/** Hearing reports: real AI sense events. */
	UFUNCTION()
	void MakeNoiseForAI(float Loudness, FVector Location);

	UPROPERTY()
	bool bFlashlightOn = false;

	UPROPERTY()
	bool bListening = false;

	/** Peek is engaged. Requires the light, so it can only ever be true while
	 *  bFlashlightOn was true when it started — see SetPeeking. */
	UPROPERTY()
	bool bPeeking = false;

	UPROPERTY()
	bool bDead = false;

	// ---------------------------------------------------------------------
	// Battery state. Seconds of charge, not a fraction, so the drain rate is
	// literally units-per-second and no conversion is ever done twice.
	// ---------------------------------------------------------------------

	/** Charge in seconds, 0..FlashlightBatteryCapacity. Filled in BeginPlay so
	 *  the default always tracks the tunable rather than duplicating it, for
	 *  the same reason Stamina is (see its declaration below). */
	float FlashlightBatterySeconds = 0.0f;

	/** Latched when the charge reaches zero. Cleared only by recovery past
	 *  BatteryRearmFraction or by a battery pickup. Mirrors bStaminaExhausted
	 *  in shape and for the same reason: `Seconds > 0` as a per-frame gate
	 *  lets a player machine-gun the switch on a sliver of charge, and a beam
	 *  that stutters on and off at the frame rate is strobing. */
	UPROPERTY()
	bool bBatteryExhausted = false;

	/** Seconds accumulated toward the next dying-bulb noise report. */
	float DyingNoiseTimer = 0.0f;

	/** Last quantized battery value broadcast to OnBatteryChanged, 0..20, and
	 *  -1 so the first UpdateFlashlightBattery broadcasts the full gauge. */
	int32 LastBatteryStep = -1;

	// ---------------------------------------------------------------------
	// Ability state.
	// ---------------------------------------------------------------------

	/** 0..1 eased blend for the listening FOV. Driven by
	 *  FMath::FInterpConstantTo (UnrealMathUtility.h:1490) at
	 *  1 / ListenEngageSeconds or 1 / ListenReleaseSeconds, which makes the
	 *  blend reach its target in exactly the authored number of seconds rather
	 *  than asymptotically approaching it. */
	float ListenBlend = 0.0f;

	/** 0..1 eased blend for the peek lean. Same mechanism and same reason. */
	float PeekBlend = 0.0f;

	/** Seconds the current peek has been running, against PeekMaxDuration. */
	float PeekElapsed = 0.0f;

	// ---------------------------------------------------------------------
	// Hide / breath / puddle state. The volumes are non-owning weak pointers:
	// a level transition or a destroyed volume must not keep the pawn "in
	// cover", and IsValid() on every read is what makes volume-lost a real
	// exit reason rather than a crash.
	// ---------------------------------------------------------------------

	TArray<TWeakObjectPtr<class AGNHideVolume>> HideVolumesInRange;
	TWeakObjectPtr<class AGNHideVolume> CurrentHideVolume;

	/** Readable notes whose trigger sphere the pawn is inside. Non-owning, same
	 *  as the volume lists: a streamed-out note must not keep a stale pointer
	 *  alive, and IsValid() on every read is what makes that safe. */
	TArray<TWeakObjectPtr<class AGNNoteActor>> NoteActorsInRange;

	UPROPERTY()
	bool bHiding = false;

	/** Seconds the current hide has lasted, against nothing - it is the figure
	 *  the exit log quotes and the HUD may show as a held breath. */
	float HideElapsed = 0.0f;

	/** 0..1 eased blend for the eye drop. Same FInterpConstantTo mechanism as
	 *  ListenBlend and PeekBlend, same reciprocal-of-duration rate. */
	float HideBlend = 0.0f;

	/** The drop of the volume the current hide is in, cached at entry so a
	 *  volume that is destroyed mid-hide cannot make the camera jump. */
	float CurrentHideCameraDropCm = 0.0f;

	TArray<TWeakObjectPtr<class AGNPuddleVolume>> PuddleVolumesInRange;

	UPROPERTY()
	bool bHoldingBreath = false;

	/** Seconds the current hold has lasted, for the release log line. */
	float BreathHoldElapsed = 0.0f;

	/** Seconds accumulated toward the next quiet-breath emission. */
	float BreathNoiseTimer = 0.0f;

	/** Seconds of recovery still denied after a forced exhale. */
	float BreathRecoveryLock = 0.0f;

	/** The loudness latched for the current hold. Reset on exit; a hold that
	 *  started at 0.075 must not keep breathing at 0.075 after the threat's
	 *  range changed, because the next hold re-derives it. */
	float LatchedHideBreathLoudness = 0.0f;

	/** How many breath noises this pawn has been asked to report, and the last
	 *  one. Diagnostics/tests only; nothing in gameplay reads them. */
	int32 BreathNoiseCount = 0;
	float LastBreathNoiseLoudness = 0.0f;

	/** The camera's own transform before either ability touches it, captured in
	 *  BeginPlay. Composed, never overwritten: a level that poses the camera in
	 *  its own Blueprint keeps its pose and the abilities are layered on top. */
	FVector BaseCameraRelativeLocation = FVector::ZeroVector;
	float BaseCameraFOV = 90.0f;

	/** The last values written to the camera, so UpdateCameraForAbilities can
	 *  stay quiet when nothing moved. Without this the blend would write two
	 *  properties every frame for the whole night. */
	FVector LastWrittenCameraLocation = FVector::ZeroVector;
	float LastWrittenCameraFOV = 0.0f;

	/** --- Chase sprint state (GDD §12) ---
	 *  bChaseGateOpen is the master gate and the only thing that may open
	 *  sprint. It is written by SetChaseGateOpen and by nothing else — see the
	 *  ownership block above the public query functions. */
	UPROPERTY()
	bool bChaseGateOpen = false;

	/** Shift is down. Meaningless unless bChaseGateOpen. */
	UPROPERTY()
	bool bSprintHeld = false;

	/** Sprint is actually being applied this frame. BlueprintPure for the HUD. */
	UPROPERTY()
	bool bSprintActive = false;

	/** True once the pool has emptied. Latches, and is what makes the pool a
	 *  real limit rather than a per-frame test.
	 *
	 *  WHY THIS IS NOT JUST `Stamina > 0`. The pre-fix gate was
	 *  `bSprintActive = bWantsSprint && Stamina > 0.0f`, which is a
	 *  hysteretic failure of exactly one kind: a player mashing Shift on an
	 *  empty bar re-enters sprint on the single frame after any recovery tick
	 *  pushes Stamina off zero, drops it again the frame after, and so on. The
	 *  body flickers between 240 and 400 cm/s at the frequency of the
	 *  accumulator, and every one of those frames emits a sprint-loud footstep
	 *  (0.55 x 3.0 = 1.65), which is above `ChargeHearingThreshold` 0.75. So a
	 *  player who is too tired to run is repeatedly announcing to the whole park
	 *  that they are trying to run. Latching until a real reserve is back is
	 *  what turns the pool into a cost instead of a suggestion. */
	UPROPERTY()
	bool bStaminaExhausted = false;

	/** Fraction of the pool that must be back before sprint is allowed again,
	 *  measured against the pool in force when the lockout began. [PROPOSED]
	 *  0.35 = 2.1 s of the 6 s CHASE_1 pool: long enough that a player who
	 *  emptied the bar cannot trickle-sprint their way out of the lockout, short
	 *  enough that the lockout never outlives the beat it happened in. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Sprint")
	float SprintResumeStaminaFraction = 0.35f;

	/** Seconds of sprint left, 0..SprintStaminaPool. Filled in BeginPlay so the
	 *  default always tracks the tunable rather than duplicating it. */
	float Stamina = 0.0f;

	/** Last quantised value broadcast to OnStaminaChanged, 0..20. -1 forces the
	 *  first Tick to broadcast the initial full bar. */
	int32 LastStaminaStep = -1;

	/** Loudness of the last gait whose footstep noise was logged, and -1 before
	 *  the first one. Drives the gait-transition log only: a sprint step and a
	 *  walk step are 3.0x apart, so the transition is the informative event,
	 *  while a per-footstep line would be ~3/s of log for a whole night. */
	float LastLoggedGaitLoudness = -1.0f;


	/** Distance walked between footstep noise emissions. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
	float FootstepIntervalDistance = 120.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
	float FootstepNoiseLoudness = 0.55f;

	/** Crouch halves emitted noise — hiding behind bushes and crates. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
	float CrouchedNoiseMultiplier = 0.45f;

	/** --- Falling (GDD.md:232 «падение = смерть») ---
	 *
	 *  GDD.md:232 says falling is death; LEVELS_TOWER_HOMEDAWN_SPEC.md §2.7.4
	 *  fixes the tolerance at 1.5 m and is explicit that there is NO fall-damage
	 *  curve — the threshold is binary. So this is a single height, not a ramp.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Movement")
	float FallDeathHeight = 150.0f;

	/** Noise of a two-foot landing, emitted through MakeNoiseForAI from Landed().
	 *  This exists because enabling jumping (JumpZVelocity 0 -> 480) would
	 *  otherwise hand the stealth layer a free verb: a silent hop over a gap
	 *  beats walking, and LEVEL_BUILD_MASTER.md §1.2 is explicit that a jump
	 *  must make noise. [PROPOSED] 0.9 sits deliberately between a walk (0.55)
	 *  and a sprint (1.65), so the audible ordering is
	 *  crouch 0.2475 < walk 0.55 < land 0.9 < sprint 1.65, and a landing is
	 *  loud enough to cross ChargeHearingThreshold (0.75) but is not the
	 *  cataclysm a full sprint is. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
	float LandingNoiseLoudness = 0.9f;

	/** Distance the player must be from a noise's ORIGIN for it to be considered
	 *  a different noise, so the gait-transition log fires once per approach and
	 *  not once per footstep. [PROPOSED] 100 cm is smaller than the 120 cm
	 *  FootstepIntervalDistance, so it can never suppress a real transition. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
	float FootstepLogCooldownDistance = 100.0f;

	/** Actor Z when the current fall began; Landed() compares against it. */
	float FallStartZ = 0.0f;

	// ---------------------------------------------------------------------
	// Floor-containment state. See the block in the public section for WHY this
	// exists; this is only the storage.
	// ---------------------------------------------------------------------

	/**
	 * Depth below the datum the pawn may reach before containment fires.
	 *
	 * The SAME number as `FallDeathHeight` (150 cm) and deliberately a SEPARATE
	 * field, for the same reason two fields with one owner are a bug waiting to
	 * happen - GNVerbDriver.h says so on `GetBatteryChargeSeconds`. They are
	 * different contracts, not the same contract written twice:
	 *
	 *   * `FallDeathHeight` is a GAME rule ("GDD.md:232, falling is death"). It
	 *     is measured in Landed(), so it only ever runs on a pawn that LANDS.
	 *   * this margin is a SAFETY rule. It is measured every tick, and the pawn
	 *     that leaves the world never lands at all - which is exactly why the
	 *     fall-death contract never caught the 4.3 km fall.
	 *
	 * `>` and not `>=` at the trip test, so a pawn exactly this far below the
	 * datum is inside the depth the product itself tolerates.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Movement")
	float FloorContainmentMarginCm = 150.0f;

	/**
	 * How far ahead of the pawn the prevention probe looks, in cm.
	 *
	 * A property of the capsule, not a round number: the capsule radius is 34 cm
	 * (GNCharacter.cpp:47 InitCapsuleSize(34, 82)), so 200 cm reaches 166 cm
	 * past the leading edge, about five capsule radii. Retune this ratio if
	 * either number moves - not this number alone.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Movement")
	float FloorProbeAheadCm = 200.0f;

	/**
	 * How far DOWN the probe looks from the probe point, in cm.
	 *
	 * 400 cm is comfortably more than `MaxStepSize` (45 cm) and more than the
	 * 150 cm margin, so a probe that finds nothing is finding a real void and not
	 * a kerb the level means the player to step down.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Movement")
	float FloorProbeDownCm = 400.0f;

	/**
	 * How far below the pawn the datum arming trace reaches, in cm.
	 *
	 * This one is deliberately generous (1000 cm) and for a specific reason: it
	 * has to find the floor on the pawn's FIRST grounded sample, and a pawn can
	 * spawn in the air. A short arming trace would leave `bFloorDatumSet` false
	 * through the whole fall and arm the invariant only after the pawn is
	 * already unrecoverable.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Movement")
	float FloorArmingTraceCm = 1000.0f;

	/**
	 * The band around the datum within which a position may be recorded as the
	 * rescue point, in cm.
	 *
	 * ⛔ 30, not `FloorContainmentMarginCm` (150), and the difference is a measured
	 * defect rather than a preference. The rescue point used to be refreshed on
	 * `!bFalling && Z >= datum - margin`, which asks nothing about whether a floor
	 * exists under it. On a packaged night under the then-shipped 360 s clock, the
	 * pawn walked into a gap in the park floor at x≈6100 and the guard recorded the
	 * frames just after it left the ground - still `!bFalling`, still "within the
	 * margin" - as SAFE. Restoring
	 * there put the pawn back into the void, so the guard re-tripped every 1-2 s:
	 * 23 `PAWN_BELOW_FLOOR` lines, all with `restore=(6043.9,-2260.1,64.5)` against
	 * `floor_z=99.4` (`_staging\w53_devnight.log:2007`-`:2048`). A rescue point 35 cm
	 * under the floor it is meant to rescue onto is not a rescue.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Movement")
	float FloorSafeBandCm = 30.0f;

	/** The absolute floor reference. Measured, compared, never derived from the
	 *  pawn while it is in the air. See UpdateFloorContainment. */
	float FloorDatumZ = 0.0f;

	/** Set once the datum above has been latched. */
	bool bFloorDatumSet = false;

	/** Set once a floor has been found UNDER the pawn. Distinct from
	 *  `bFloorDatumSet`: the datum can be latched from a placed pawn with no
	 *  floor under it, and the two states answer different questions. */
	bool bFloorProbeArmed = false;

	/** Last known in-bounds, grounded position. Refreshed every qualifying
	 *  sample, so it is where the pawn was legitimately standing - never where
	 *  it was released. */
	FVector FloorSafeLocation = FVector::ZeroVector;

	/** Defect counters. See GetFloorContainmentTrips for why nothing clears
	 *  these. */
	int32 FloorContainmentTrips = 0;
	int32 FloorProbeBlocks = 0;

	/** Text of the last trip, kept whole so a harness can grep the receipt
	 *  instead of reconstructing it from getters that may disagree. */
	FString LastFloorContainmentLine;

	/** True once the armed/not-armed line has been printed, so it is a single
	 *  line per night rather than one per tick. */
	bool bFloorProbeArmLogged = false;

	FVector LastFootstepLocation = FVector::ZeroVector;

	/** Where the last logged footstep was emitted, for the cooldown above. */
	FVector LastFootstepLogLocation = FVector::ZeroVector;
};
