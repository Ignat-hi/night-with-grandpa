// Night with Grandpa — the antagonist: Grandpa.
// Hunts by SOUND (AI Perception / hearing). Sight is nearly useless to him —
// old, wet eyes. The flashlight is the player's only lever:
//   - beam at range  -> he shields his face, backs off (Retreat)
//   - beam up close  -> he lunges through it (Attack -> night over)
// State machine: Wander -> Stalk -> Charge -> Attack / Retreat.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Perception/AIPerceptionComponent.h"
#include "GNGameTypes.h"
// EGNDifficulty is the type of GetAppliedDifficulty() and of the member the
// resolution writes; the profile header is a leaf (it includes GNGameTypes.h
// and Kismet/BlueprintFunctionLibrary.h and nothing of ours), so this creates
// no cycle and costs UHT nothing.
#include "GNDifficultyProfile.h"
#include "GNThreat.generated.h"

class AGrandpaNightGameMode;
class UGNGameUserSettings;
class UAIPerceptionComponent;
class UAISenseConfig_Hearing;
class UAIPerceptionStimuliSourceComponent;
class UAnimSequence;

UCLASS()
class GRANDPANIGHT_API AGNThreat : public ACharacter
{
	GENERATED_BODY()

public:
	AGNThreat();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Perception")
	TObjectPtr<UAIPerceptionComponent> Perception;

	/** Makes Grandpa himself audible to nothing, but lets him register as a stimuli source for future sight. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Perception")
	TObjectPtr<UAIPerceptionStimuliSourceComponent> StimuliSource;

	// --- Tuning knobs (designers: touch these) ---

	/** Wander patrol radius around spawn. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float WanderRadius = 1800.0f;

	/** How loud a footstep must register before Grandpa starts stalking.
	 *  LIVE as of the loudness wire: compared against FAIStimulus::Strength in
	 *  OnPerceptionUpdated. The three gaits straddle it — crouch 0.2475 is
	 *  below it and is therefore genuinely silent, walk 0.55 is above it. That
	 *  asymmetry is GDD.md:90's «Тихо двигайся» made real; before the wire this
	 *  value was declared and read by nobody. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkHearingThreshold = 0.3f;

	/** Radius at which a Stalk creep counts as "arrived" and he listens again.
	 *  Was hard-coded as AttackDistance * 2.0f (440 cm at the default
	 *  AttackDistance), which is wider than a water-tower deck — see
	 *  LEVELS_TOWER_HOMEDAWN_SPEC.md BUG-T3. Decoupled from AttackDistance on
	 *  purpose so a level can tune the two independently; L_TowerNight wants
	 *  ~120. The default reproduces today's Park/Factory value exactly. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkAcceptanceRadius = 440.0f;

	/** If Grandpa hears a strong noise event, he runs at it.
	 *  LIVE as of the loudness wire. Sprint emits 1.65 (0.55 x 3.0) and so
	 *  crosses this on the spot, which is what makes GDD.md:90's «Бег — на
	 *  120 м, почти самоубийство» literally true rather than decorative. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float ChargeHearingThreshold = 0.75f;

	/** Kill switch for charge-on-loud-noise, so a level can turn the escalation
	 *  off from a Blueprint with no recompile. False restores the pre-wire
	 *  behaviour: a loud noise still wakes him into a Stalk, but it does not
	 *  escalate, and Stalk -> Charge falls back to the time-only commit in
	 *  TransitionCheck. This is the escape hatch for L_ParkNight — see
	 *  GAMEPLAY_LOOP.md §3.4 step 2. [PROPOSED] */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	bool bChargeOnLoudNoise = true;

	/** Half the hearing model, promoted from a hard-coded literal in the
	 *  constructor (the single-source assignment is `HearingConfig->HearingRange =
	 *  HearingRange;` in the constructor, re-applied in BeginPlay) so a level
	 *  can actually reach it.
	 *
	 *  The engine's model is LINEAR in loudness, not a falloff curve —
	 *  AISense_Hearing.cpp:147 tests
	 *  `DistToSoundSquared > HearingRangeSq * Square(ClampedLoudness)`, and Epic
	 *  documents it at AISense_Hearing.h:100. So audible distance is exactly
	 *  `HearingRange * Loudness`, and a per-event MaxRange can only ever narrow
	 *  it further (it is tested second, in an `else if`).
	 *
	 *  GDD.md:90 states 40 m walk and 120 m sprint. Emitted loudness is 0.55
	 *  walking (GNCharacter.h:1677) and 0.55 x 3.0 = 1.65 sprinting
	 *  (GNCharacter.h:1184), so BOTH figures are delivered by one value:
	 *  4000 / 0.55 = 7273, and 7273 x 1.65 = 12000. [PROPOSED] target 7273.
	 *
	 *  The default is deliberately still 4000. Raising it changes L_ParkNight's
	 *  feel by +82 % and that is an editor-side, PIE-measured decision — see
	 *  GAMEPLAY_LOOP.md §3.4, which splits this into a zero-behaviour promotion
	 *  (this) and a separate per-BP_Threat value change. Do not fold the two. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float HearingRange = 4000.0f;

	/** Attack trigger distance to the player. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float AttackDistance = 220.0f;

	/** Within this range the flashlight triggers an instant kill-lunge instead of a scare. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float FlashlightLethalRange = 900.0f;

	/** Cosine of the half-angle that counts as "he is in the beam". 0.925 is a
	 *  ~22 deg cone and is the value this test has always used. It is generous
	 *  on purpose: the visible spot is a 13.5 deg cone (GNCharacter.cpp), so
	 *  the gameplay cone has to be wider than the visual one or aiming feels
	 *  like it lies to the player. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float FlashlightBeamDotThreshold = 0.925f;

	/** Vertical extent (cm) of the "light in his eyes is lethal" volume.
	 *  The lethal test is the legacy 3D sphere AND this vertical bound. At the
	 *  default of 900 (= FlashlightLethalRange) the second term is implied by
	 *  the sphere and can never reject, so Park/Factory are bit-identical.
	 *  Lower it on vertical levels: the tower's deck pitch is 420 cm, so
	 *  anything under that makes the deck above a safe place to stand. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float FlashlightVerticalLethalRange = 900.0f;

	/** How long the beam must stay on him at range before he retreats. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float FlashlightScareTime = 1.2f;

	/** After a retreat, Grandpa is dormant this long before hunting again. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float RetreatDuration = 8.0f;

	// --- the six promoted state-machine timers (AI_TUNING.md §A.3 H2-H7) -----
	//
	// These were literals inside AGNThreat::TransitionCheck and the constructor
	// (`SetMaxAge(4.0f)`, `StateTimer > 16.0f`, `:14.0f`, `:2.0f`, `:3.0f`,
	// `:12.0f`), which is why GNDifficultyTests could only RESTATE them. The
	// difficulty table cannot drive a literal, so the promotion AI_TUNING §F.1
	// item 10 asked for is the precondition of consumption, and it is done here.
	//
	// ⚠ A Blueprint's value now wins over the preset, exactly as it does for the
	// other tuning members: the preset is written in BeginPlay, after all
	// property initialisation (the hearing re-apply in BeginPlay documents the
	// same precedence).

	/** Perception refresh window — the literal that used to be `SetMaxAge(4.0f)`. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float HearingMaxAge = 4.0f;

	/** Wander forget time — was `StateTimer > 16.0f`. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float WanderForgetTime = 16.0f;

	/** Stalk give-up time — was `StateTimer > 14.0f`. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkGiveUpTime = 14.0f;

	/** Stalk -> Charge commit delay — was `StateTimer > 2.0f`. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkCommitDelay = 2.0f;

	/** Silence window that makes a spot cold — was `> 3.0f`. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float NoiseSilenceWindow = 3.0f;

	/** How long a Charge runs before giving up — was `StateTimer > 12.0f`. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float ChargeTimeout = 12.0f;

	/** How far he tries to put between himself and the beam when blinded. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float RetreatDistance = 2400.0f;

	/** Wander speed (m/s of terror: slow). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float WanderSpeed = 170.0f;

	/** Navmesh snap radius (cm) when hunting for a retreat spot. Deliberately
	 *  tight so a projection grabs the floor of the deck he is standing on and
	 *  not the deck above.
	 *
	 *  ⛔ IT KEEPS ITS SPECIFIER, AND IT IS THE ONE `EditAnywhere` FLOAT ON THIS
	 *  CLASS THAT IS NOT A DIFFICULTY KNOB. It is nav geometry, not balance: no
	 *  preset field maps to it, so the difficulty table neither owns it nor
	 *  writes it. The "Normal changes nothing" sweep skips it BY NAME for that
	 *  reason (GNDifficultyTests.cpp, SnapshotTunables), rather than by removing
	 *  the specifier — deleting a UPROPERTY from a shipped actor class would
	 *  silently drop any override a Blueprint child carries, and this lane
	 *  cannot open the editor to prove BP_Threat carries none. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float RetreatNavSnapRadius = 200.0f;

	/** How long the path following component must report MOVING before Wander
	 *  switches to the walk cycle, in seconds. A leg of travel is shorter than
	 *  this, so a patrol that keeps re-targeting plays one continuous walk
	 *  instead of restarting the animation on every new destination. */
	float WanderMovingAnimDelay = 0.6f;

	/** The matching OFF delay, in seconds. Deliberately about twice the ON delay
	 *  so the two thresholds cannot be crossed in a single frame and thrash. */
	float WanderIdleAnimDelay = 1.2f;

	/** Accumulated time in each condition. Reset by the opposite transition, and
	 *  private because they are bookkeeping, not tuning - the two delays above
	 *  are what a designer changes. */
	float WanderMovingSeconds = 0.0f;
	float WanderIdleSeconds = 0.0f;

	/** Stalk speed (he heard something — deliberate creep). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StalkSpeed = 260.0f;

	/** Charge speed (sprinting old man — worse than any nightmare). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float ChargeSpeed = 520.0f;

	// --- Difficulty consumption (G-4, the follow-up to the data layer) --------
	//
	// The preset table lives in GNDifficultyProfile.h and the ACTIVE SELECTION is
	// owned by UGNGameUserSettings (DifficultyPreset, persisted in
	// GameUserSettings.ini). This class is the CONSUMER: it reads the selected
	// preset and the current phase row ONCE, in BeginPlay, into the tuning
	// members above, so there is exactly one owner of each number.
	//
	// ⛔ WHY APPLY-ONCE-INTO-THE-MEMBERS AND NOT A GETTER ON EVERY READ.
	// Every read site in GNThreat.cpp then keeps reading the member it always
	// read, which means:
	//   * the NORMAL preset writes the values those members already had, so the
	//     whole thing is a no-op under Normal (asserted by
	//     `GrandpaNight.Difficulty.NormalWritesTheShippedValues`);
	//   * a Blueprint (BP_Threat) or a level can still override a member AFTER
	//     BeginPlay and be believed, the same precedence the hearing re-apply
	//     in BeginPlay already documents;
	//   * the six state-machine timer literals are promoted to UPROPERTYs in the
	//     same act, because a preset row that cannot be reached by the state
	//     machine is a table with no consumer.
	//
	// ⛔ AND WHY THE PHASE ROW IS APPLIED HERE TOO. There is no GameMode at
	// runtime on this project (`GetAuthGameMode` is null in PIE and in the
	// packaged game), so the scene identity comes from the loaded level's own
	// map name — the same signal AGNCutsceneEndpoint::CutsceneForLevel already
	// keys off (GNCutsceneEndpoint.cpp:164-185). The settings read is
	// null-guarded at the source: a headless fixture with no GameUserSettings
	// simply keeps the CDO defaults, which ARE the Normal preset.

	/** The difficulty preset this instance resolved in BeginPlay. Read-only;
	 *  exists so a test and a log line can say which row was applied. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	EGNDifficulty GetAppliedDifficulty() const { return AppliedDifficulty; }

	/** The narrative phase this instance resolved in BeginPlay, from the loaded
	 *  level's map name. ParkNight is the fallback, and it is the identity row. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	EGNSceneId GetAppliedScene() const { return AppliedScene; }

	/** The state the phase row names as its start state. BeginPlay enters it
	 *  instead of a literal Wander, so AI_TUNING §D.3's "Phase 4 starts in
	 *  Retreat" is a row a test can read rather than a comment. Wander for the
	 *  first three phases, which is the shipped behaviour. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	EGNThreatState GetAppliedStartState() const { return AppliedStartState; }

	/**
	 * Resolve the active difficulty preset and the phase row, and write them into
	 * the tuning members. Called from BeginPlay; public so a test can drive the
	 * resolution without a world (there is no other way to reach it headlessly —
	 * UHT only scans headers, so a private member cannot be reached from Tests/).
	 *
	 * Idempotent in the sense that matters: it always recomputes from the preset
	 * table, never from the members it wrote, so applying twice cannot compound a
	 * multiplier.
	 */
	void ApplyDifficultyProfile();

	/**
	 * The same resolution with the settings object supplied, so "which selection
	 * does the consumer read" is a deterministic question instead of a read of
	 * whatever the running process has in its ini.
	 *
	 * `nullptr` means NO settings object exists (a commandlet, a dedicated server,
	 * a headless fixture) and resolves the documented default — which is Normal,
	 * the shipped night, never Easy or Nightmare. BeginPlay calls the no-argument
	 * overload, which simply passes GetGNSettings(); this overload is the seam
	 * that makes both branches reachable from a test.
	 */
	void ApplyDifficultyProfile(const UGNGameUserSettings* Settings);

	/**
	 * The PURE half: write a preset row and a phase row into the tuning members.
	 *
	 * Split from ApplyDifficultyProfile() so the arithmetic is reachable without
	 * a UWorld and without the live GameUserSettings object — the two inputs
	 * ApplyDifficultyProfile() resolves from ambient state. That is also what
	 * makes "each phase multiplier actually flows to the consumer" assertable
	 * headlessly instead of by inspecting a PIE run.
	 *
	 * Every value is read from the TABLE, never from the member it writes, so
	 * calling this twice cannot compound a multiplier.
	 */
	void ApplyDifficultyValues(EGNDifficulty Difficulty, EGNSceneId Scene);

	// --- State access ---

	UFUNCTION(BlueprintPure, Category = "Grandpa|State")
	EGNThreatState GetThreatState() const { return State; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|State")
	bool IsThreatEnabled() const { return bEnabled; }

	/** GameMode wiring. */
	void SetGameMode(AGrandpaNightGameMode* InGM);
	void SetThreatEnabled(bool bInEnabled);

	// --- Staged hold (CS_03_Dawn containment) --------------------------------
	//
	// WHY THIS EXISTS. The dawn cutscene's camera is static and the shot is
	// behaviour-sensitive: AFTER1 passed its eye count (24/32) and AFTER2 failed
	// on the SAME camera and light because his route differed (1.44 deg -> 22.39
	// deg over 55 samples, 6/55 outside the 17.7 deg half-FOV). The shot needs him
	// held at a chosen mark for the 11 s cut, through the SHIPPING mechanism, so
	// the re-shoot measures something the game really does.
	//
	// PAUSE, DON'T HIDE. SetThreatEnabled(false) is the night-over contract: it
	// hides the actor and stops its tick (see its definition), which would
	// also stop the cloth and anim. Staging keeps bEnabled = true and instead
	// deactivates perception, pauses the move, stops dead, teleports to the mark
	// and replays the standstill sequence.
	//
	// NOT SetState(Wander), deliberately. SetState early-outs on a no-op change
	// once bHasEnteredState is set (see its definition), so it would not
	// replay the idle on the common case - and the pose is the whole point.
	// PlayAnim(AnimWander, true) is called directly instead; the state machine is
	// left untouched and the tick guard stops it running (see Tick).
	//
	// ⛔ AND PERCEPTION->Deactivate() IS NOT THE SUSPENSION. On this engine
	// UAIPerceptionComponent overrides neither Activate nor Deactivate, so the
	// call only flips the component's own active flag (ActorComponent.cpp:2829-
	// 2838) and leaves the listener registered with UAIPerceptionSystem
	// (AIPerceptionSystem.cpp:295-320); ProcessStimuli has no active check
	// (AIPerceptionComponent.cpp:482-599). OnPerceptionUpdated therefore also
	// early-outs while staged, which is what makes the state hold at the handler
	// level and what the headless test can reach (its synthesised stimulus goes
	// straight to that handler).
	//
	// @param MarkLocation  actor (capsule-centre) location, exactly the threat_loc
	//                      the re-shoot receipts record.
	// @param FaceYawDeg    world yaw to hold, so he faces the lens.
	UFUNCTION(BlueprintCallable, Category = "Grandpa|State")
	void BeginStagedHold(const FVector& MarkLocation, float FaceYawDeg);

	/** Release the hold: clear the flag, reactivate perception, resume the move,
	 *  reset the state timer and forget any noise heard before the cut, so a
	 *  stale stimulus cannot promote him on release. Idempotent by the flag. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|State")
	void EndStagedHold();

	UFUNCTION(BlueprintPure, Category = "Grandpa|State")
	bool IsStagedHold() const { return bStagedHold; }

	/** Player flashlight toggled — the core FNAF4 dilemma. */
	void OnPlayerFlashlight(bool bOn, FVector PlayerLocation, FVector PlayerForward);

	// --- Animation ------------------------------------------------------------
	//
	// WHY THIS EXISTS, and what the Blueprint actually does. CORRECTED 27.09:
	// the note that used to sit here claimed BP_Threat's EventGraph contains an
	// OnStateChanged -> SwitchEnum with five branches calling a function with
	// pins named `NewAnimToPlay` and `bLooping`, and that those calls referenced
	// a function that had never been written. The first half is now known to be
	// wrong and the second is moot. Measured from BP_Threat.uasset's name table
	// (214 KB, 26.09 00:38) on 27.09:
	//
	//   present:  K2Node_Event_NewState, K2Node_SwitchEnum, all five
	//             EGNThreatState.* cases, K2Node_CallFunction, PlayAnimation,
	//             AnimationAsset, bLooping, and the asset references
	//             GN_Grandpa_Anim_GN_Endo_GN_{Charge,Grab,Walk}
	//   absent:   PlayAnim, PlayAnimForState, and the category "Grandpa|Anim"
	//
	// So the five branches call the ENGINE's
	// USkeletalMeshComponent::PlayAnimation(AnimationAsset, bLooping) - a node
	// on the mesh reference, not on the threat - and they never call the two
	// functions declared below. There is also no BlueprintAssignable delegate on
	// this class at all (the only one in the module is GNVoiceSubsystem.h:117);
	// the handover is a BlueprintImplementableEvent call-out, not a binding.
	//
	// That is precisely why animation is driven from C++ instead: it does not
	// depend on a Blueprint graph being correct. The graph's anim half is dead
	// weight and should be deleted - see threat_anim_pie_2026-09-27.md §6.
	//
	// The sequences are the four already imported from Blender:
	//   GN_Grandpa_Anim_GN_Endo_GN_Idle / _Walk / _Charge / _Grab
	// Left null they are skipped, so a level that has not had them assigned yet
	// degrades to "no animation" instead of crashing.
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")
	void PlayAnimForState(EGNThreatState NewState);

	/** Play one sequence directly. Looping sequences (Idle/Walk/Charge) pass
	 *  true; the terminal one-shot (Grab) passes false. Silently does nothing
	 *  when NewAnimToPlay is null, except for a [GNLog] warning naming whatever
	 *  the mesh is still holding - which is the only way to tell a null
	 *  assignment from a sequence that resolved and then failed to play. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")
	void PlayAnim(UAnimSequence* NewAnimToPlay, bool bLooping);

	/**
	 * The Wander Idle/Walk hysteresis gate, extracted from UpdateMovement so it is
	 * callable from a test.
	 *
	 * It used to live inline in the tick, which is how it shipped broken for so
	 * long: the body is ~20 lines of accumulator bookkeeping and one comparison,
	 * and nothing could reach it. The bug was one token - the already-patrolling
	 * branch read WanderMovingSeconds where it must read WanderIdleSeconds, so
	 * past 1.2 s of continuous patrol both arms became constants pointing opposite
	 * ways and PlayAnim fired EVERY FRAME. FAnimSingleNodeInstanceProxy::
	 * SetAnimationAsset assigns CurrentTime = 0.f
	 * (AnimSingleNodeInstanceProxy.cpp:217), so a 1.30 s walk was rewound every
	 * 13.3 ms frame and he never advanced past ~1% of the cycle - a statue that
	 * the log reported as "playing", because live= matched intent on all 24,831
	 * frames of a full night.
	 *
	 * Public so the gate is testable, not because a Blueprint should call it.
	 * UHT only scans headers, so a test cannot reach a private member and cannot
	 * subclass around it from a .cpp either - that constraint is why this is
	 * declared here at all.
	 *
	 * @param DeltaSeconds  frame time.
	 * @param bMoveIdle     true when he is NOT issuing move requests.
	 * @return true if this call changed the sequence.
	 */
	bool UpdateWanderAnimHysteresis(float DeltaSeconds, bool bMoveIdle);

	/** Per-state sequence overrides. A null entry falls back to the built-in
	 *  default for that state, so a level can repoint Grandpa at a different walk
	 *  without touching code. Editable per-instance in the Details panel. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Anim")
	TObjectPtr<UAnimSequence> AnimWander;

	/** The PATROL gait, played while Wander is actually moving.
	 *
	 *  AnimWander is the STANDSTILL sequence (idle) and this is the locomotion
	 *  one, and UpdateMovement picks between them off the path following
	 *  component's status with a 0.6 s / 1.2 s hysteresis band.
	 *
	 *  It is a separate property rather than a reuse of AnimStalk so that a level
	 *  can give Stalk a distinct creep without silently changing what Wander
	 *  looks like, and so the two are visible separately in the Details panel.
	 *  All three default to the same on-disk asset, which is the only walk cycle
	 *  this project has. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Anim")
	TObjectPtr<UAnimSequence> AnimPatrol;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Anim")
	TObjectPtr<UAnimSequence> AnimStalk;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Anim")
	TObjectPtr<UAnimSequence> AnimCharge;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Anim")
	TObjectPtr<UAnimSequence> AnimAttack;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Anim")
	TObjectPtr<UAnimSequence> AnimRetreat;

	/** Which sequence is playing right now, or null if none. Read-only.
	 *  Exists purely so the anim can be VERIFIED rather than inferred: the
	 *  underlying UAnimSingleNodeInstance::CurrentAsset is a private member and
	 *  the MCP property bridge cannot reach it, so without this the only way to
	 *  tell whether a cycle is playing is to diff screenshots. This makes it a
	 *  single call. Returns the asset, so a caller can compare it against the
	 *  Anim* properties.
	 *  CORRECTED 26.09: it used to read ThreatMesh->AnimationData.AnimToPlay and
	 *  reported None forever. UE 5.8 PlayAnimation (SkeletalMeshComponent.cpp:4278)
	 *  hands the asset to the UAnimSingleNodeInstance and never writes that legacy
	 *  struct, so the old probe produced a false negative on a working animation. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Anim")
	UAnimSequence* GetCurrentAnimSequence() const;

	// --- Blueprint hooks (audio/anim layer) ---

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|State")
	void OnStateChanged(EGNThreatState NewState);

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Attack")
	void OnAttackLunge();

	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Retreat")
	void OnScaredOff();

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void PossessedBy(AController* NewController) override;

private:
	UFUNCTION()
	void OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus);

	void SetState(EGNThreatState NewState);
	void UpdateMovement(float DeltaSeconds);
	void TransitionCheck(float DeltaSeconds);

	/** The narrative phase this instance is in, from the loaded level's map
	 *  name (PIE prefix stripped). Pure but for GetWorld(); see the definition
	 *  for why the level name is the only signal available at runtime. */
	EGNSceneId ResolveSceneFromWorld() const;

	/** Puts the endoskeleton's own collision bodies on the Pawn channel, and on
	 *  nothing else. Called from the constructor AND from BeginPlay; see the
	 *  definition in GNThreat.cpp for why the second call is mechanical
	 *  necessity and not just symmetry with the hearing re-apply.
	 *
	 *  WHY THE MESH NEEDS A PROFILE AT ALL. ACharacter puts its mesh on
	 *  "CharacterMesh" in its own constructor
	 *  (Character.cpp:130-131), and that profile is
	 *  `CollisionEnabled=QueryOnly` with `Pawn=ECR_Ignore`
	 *  (BaseEngine.ini:3112). QueryOnly is documented "Only used for spatial
	 *  queries (raycasts, sweeps, and overlaps). Cannot be used for simulation
	 *  (rigid body, constraints)" (EngineTypes.h:1811-1812), and the engine's
	 *  own intersection matrix resolves QueryAndPhysics x QueryOnly to
	 *  QueryOnly (EngineTypes.h:1884). So against the player's QueryAndPhysics
	 *  capsule the limb bodies cannot produce a contact constraint at all: they
	 *  are detectable and they cannot obstruct. Adding physics bodies without
	 *  changing this profile would change nothing a player can feel. */
	void ApplyEndoskeletonCollision();

	/** Speaks the line that belongs to the state Grandpa just entered. Called
	 *  from SetState, which is the single funnel for every transition and
	 *  already early-outs on a no-op change — so a cue can never double-fire.
	 *  Silent in Wander: patrol is ambience, not a beat. */
	void PlayStateVoiceCue();

	/** Master switch for state voice cues, so a cutscene or a no-voice test
	 *  pass can mute him without touching the state machine. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	bool bVoiceCues = true;

	/** Picks a walkable spot to flee to. Returns false when nothing ahead of
	 *  him is on the navmesh, in which case the caller must issue no move
	 *  request at all rather than a hopeless one. */
	bool FindRetreatDestination(const FVector& MyLoc, const FVector& AwayDir, FVector& OutDestination);

	EGNThreatState State = EGNThreatState::Wander;

	/** Set once SetState has run its switch at least once. State already
	 *  defaults to Wander, so without this the BeginPlay call to
	 *  SetState(Wander) early-outs and never applies WanderSpeed — leaving him
	 *  at the ACharacter default of 600 cm/s for the entire first patrol. */
	bool bHasEnteredState = false;

	UPROPERTY()
	TObjectPtr<AGrandpaNightGameMode> GM;

	UPROPERTY()
	TObjectPtr<UAISenseConfig_Hearing> HearingConfig;

	FVector LastKnownNoiseLocation = FVector::ZeroVector;
	float LastNoiseLoudness = 0.0f;
	float LastNoiseTime = -1000.0f;

	/** True once a noise has actually been heard, i.e. LastKnownNoiseLocation is
	 *  meaningful. This replaces a FVector::IsZero() test, which silently made
	 *  the world origin a safe spot: a noise genuinely emitted at (0,0,0) was
	 *  indistinguishable from "nothing heard yet", and the world origin of
	 *  L_ParkNight is the gazebo. Named per GAMEPLAY_LOOP.md §3.5. */
	bool bHasNoiseLocation = false;

	FVector SpawnAnchor = FVector::ZeroVector;
	float StateTimer = 0.0f;
	float FlashlightExposureTimer = 0.0f;
	bool bEnabled = true;

	/** What ApplyDifficultyProfile() resolved and stamped into the tuning
	 *  members. Wander/ParkNight is what an instance that never reached the
	 *  resolution reports, and it is the identity row, not a silent extra
	 *  difficulty tier. */
	EGNDifficulty AppliedDifficulty = EGNDifficulty::Normal;
	EGNSceneId AppliedScene = EGNSceneId::ParkNight;

	/** The phase row's StartState, written by ApplyDifficultyValues and entered
	 *  by BeginPlay. Wander is both the member initialiser and the shipped
	 *  start, so an instance that never resolved reports the shipped state. */
	EGNThreatState AppliedStartState = EGNThreatState::Wander;

	/** True between BeginStagedHold and EndStagedHold. Read by Tick (re-pin and
	 *  early-out) and by OnPerceptionUpdated (ignore stimuli). */
	bool bStagedHold = false;

	/** The held pose. Re-applied every tick by the guard in Tick, which defeats
	 *  gravity and any residual move. */
	FVector StagedMark = FVector::ZeroVector;
	float StagedYaw = 0.0f;

	// bPlayerLitThisFrame / bPlayerWasInBeam stood here and were never read or
	// written anywhere in Source/ - the live beam state is FlashlightExposureTimer
	// above. Deleted per RV07-F4: their names promised a per-frame flag that did
	// not exist.

	// Random stream seeded per-instance so no two Grandpas wander alike.
	FRandomStream RandStream;

#if WITH_DEV_AUTOMATION_TESTS
	// Test-only accessor, for the PERCEPTION contracts. See
	// Tests/GNTestAccessors.h for why this is a friended struct rather than a
	// public method or 25 friend classes.
	//
	// WHY IT IS NEEDED: OnPerceptionUpdated above is where every escalation in
	// the game actually happens - Wander -> Stalk on a walk, Stalk/Wander ->
	// Charge on a sprint - and it is private, so it was untestable. Three of the
	// five antagonist states had therefore never been observed executing, and
	// "never observed" is indistinguishable from "does not work" from the
	// outside. A public SetState would let a test promote him by fiat, which
	// verifies nothing; what needed proving is the LOUDNESS GATE, and that lives
	// behind this handler.
	friend struct FGNThreatTestAccessor;
#endif
};
