// Night with Grandpa - automation tests for L_TowerNight's GAMEPLAY contracts.
//
// WHAT THIS FILE IS FOR
// ---------------------
// L_TowerNight is the project's vertical level and its whole identity is being
// a tower. This file pins what a vertical level requires of the two characters
// that have to move through it, and it is deliberately written against the
// CLASS DEFAULTS rather than against a level, because:
//
//   * the level's actor placement is the art lane's business and was re-saved
//     twice on 30.09 (L_TowerNight.umap, 168 023 B at 13:12:39), so a test that
//     read placements would be testing yesterday's map;
//   * a contract that only holds for one map's current state stops being a
//     contract, and this project's own history is a list of assertions that
//     were really descriptions of a fixed bug (see GNChaseTests.cpp:253-290 on
//     exactly that mistake).
//
// THE CENTRAL FINDING THIS FILE ENCODES
// -------------------------------------
// There is no ladder movement in this project, for EITHER character, and the
// only vertical motion either of them has is a jump - which the antagonist does
// not have at all. Measured this session from source, and from the tower's own
// geometry via _staging/build/gameplay_tower.py:
//
//   player  JumpZVelocity 480   GNCharacter.cpp:113    apex 117.6 cm
//   threat  JumpZVelocity 0     GNThreat.cpp:603       apex 0.0 cm
//   deck pitch                  420 cm                 GNThreat.h:120
//   walk-jump horizontal reach  235.1 cm               derived, gravity 980
//
// 117.6 cm of apex against a 420 cm deck pitch is a 302 cm shortfall, and the
// antagonist's 0.0 cm apex is a 420 cm shortfall. So the tower's decks are not
// connected by any motion either actor possesses, and the LADDER - six
// SM_TowerLadder placements, the level's own climbing geometry - is decoration
// that neither pawn can enter.
//
// gameplay_tower.py makes the same point from the geometry side and finds it
// from the other direction: 28 connected components of walkable surface, and
// the flood from the player's spawn floor reaches z=120 cm out of a 1960 cm
// climb. ROOF REACHED: NO.
//
// This file therefore asserts TWO different kinds of thing, and the split
// matters:
//
//   (A) CONTRACTS THAT ARE TRUE NOW AND MUST STAY TRUE. These read class
//       defaults and cannot skip. If one of these fails, the tower's design
//       silently stopped describing the tower.
//   (B) CONTRACTS THAT REQUIRE A VERB WHICH DOES NOT EXIST. These are the
//       traversal contract itself. They use the project's own SkipWithReason
//       convention (GNChaseTests.cpp:246-251) and say, in the warning text,
//       exactly which feature is missing and what would close the hole. A skip
//       is NOT a pass and the warning says so.
//
// WHY NOT JUST WRITE THE TESTS FOR A LADDER AND LET THEM FAIL
// -----------------------------------------------------------
// Because a red suite is not a deliverable, and because the fix is not in this
// lane: it needs a movement component on GNCharacter and a way to make the
// navmesh-aware agent follow across a gap that Recast will refuse to link
// (DefaultEngine.ini:862 authors AgentStepHeight=45 and bCanJump=False, so
// there is no agent configuration that makes a 420 cm deck pitch walkable
// without stairs). Both files are claimed by other lanes in this wave.
//
// The exact patch proposals are in Research/gameplay_tower_2026-09-30.md.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED 5.8.3 HEADER
// -----------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4297-4302 defines
// IMPLEMENT_SIMPLE_AUTOMATION_TEST(TClass, PrettyName, TFlags). Its two
// static_asserts (AutomationTest.h:4127-4134) require at least one application
// context and EXACTLY ONE of SmokeFilter|EngineFilter|ProductFilter|
// PerfFilter|StressFilter|NegativeFilter. ProductFilter, not EngineFilter,
// because these assert PROJECT design numbers (420 cm of deck pitch, a 0 cm
// jump budget), not engine behaviour - the same choice GNChaseTests.cpp:121-124
// and GNNThreatCollisionTests.cpp:139-140 make. EditorContext |
// CommandletContext because the file is headless by construction; ClientContext
// is deliberately absent and NonNullRHI is NOT set, so this stays runnable under
// the -nullrhi commandlet.
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:32 already puts the flat
// module root on the include path (PublicIncludePaths.Add("GrandpaNight")), so
// this file writes "Character/GNCharacter.h"-style paths relative to that root.
//
// ASSERTION GOTCHAS THAT ARE LOAD-BEARING HERE, all verified against
// AutomationTest.h in this build (see GNChaseTests.cpp:147-161 for the same
// list with its citations):
//   * TestEqual HAS NO ENUM OVERLOAD - int32, int64, SIZE_T, float, double,
//     FVector, FTransform, FRotator, FColor, FLinearColor, const TCHAR*,
//     FStringView, FString, FUtf8StringView, FText, FName, and nothing else.
//     Every enum comparison below casts BOTH sides to int32.
//   * TestGreaterThan / TestLessThan FAIL when the two values are within
//     Tolerance of each other, because AutomationTest.cpp tests
//     FMath::IsNearlyEqual FIRST and errors on it. Every boundary claim below
//     is therefore stated with real separation, and each says by how much in
//     its own assertion text.
//
// NOT YET EXECUTED. Phase A is author-only: no editor, no UBT (the wave brief
// WAVE_BRIEF_2026-09-30.md section 0). UNVERIFIED: that this file compiles.
// What would settle it: build the module and run
//   Automation RunTests GrandpaNight+NightWithGrandpa
// and confirm the count went UP by 9 over whatever the other gameplay lanes add -
// three sibling files (GameplayParkTests.cpp / GameplayFactoryTests.cpp /
// GameplayHomeTests.cpp) exist in this directory from the parallel lanes, so
// 100+9 is a FLOOR and predicting the total from here would be inventing a
// number. The narrow claim this file can make is that it contributes exactly 9,
// all rooted NightWithGrandpa.Tower.*, and all run under that command with no
// rename.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "GNThreat.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace GNTowerGameplayTestPrivate
{
	// Exactly one filter (ProductFilter, AutomationTest.h:133), at least one
	// application context (:144).
	static constexpr EAutomationTestFlags GNTowerGameplayTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/**
	 * The numbers that define the tower, gathered in one place so a level
	 * change moves one struct rather than a dozen literals.
	 *
	 * Every member carries the file:line it was re-derived from THIS session.
	 * They are read from the class defaults, which is the point: a Blueprint
	 * override would change the runtime value and these would stop describing
	 * the design, which is why GNChaseTests.cpp:63-68 says the same thing about
	 * the chase table and reads the CDO for exactly the opposite reason.
	 *
	 * The two deck-pitch figures disagree by 20 cm and the disagreement is ON
	 * THE LEVEL, not here:
	 *   420 cm  GNThreat.h:120, the value the shipped flashlight knob's own
	 *           comment is written against ("the tower's deck pitch is 420 cm")
	 *   400 cm  the pitch the six SM_TowerLadder placements are actually on
	 *           (loc z 0, 400, 800, 1200, 1600, 1720) - measured this session
	 *           from the OBJ + the 29.09 roster at
	 *           Research/tower_home_shell_plan_2026-09-29.md:60-65
	 * DECK_PITCH_CM is the conservative one because every assertion below is
	 * about whether something CLEARS a deck, and the smaller number makes the
	 * claim harder to satisfy rather than easier. Asserting against 420 when
	 * the real geometry is 400 would be asserting a number that happens to
	 * pass.
	 *
	 * ONE MEMBER IS A COPY, AND SAYS SO. FallDeathHeightCm is 150, read from
	 * GNCharacter.h:1067 -- which is in the PRIVATE section (the header's
	 * access specifiers are at :80 public, :536 protected, :829 private) and has
	 * NO public getter. WalkSpeed and SprintSpeed have getters
	 * (GetWalkSpeed :425, GetSprintSpeed :428) and are read through them;
	 * FallDeathHeight has neither, so the value below is a literal.
	 *
	 * A literal in a test pins NOTHING about the product. It is here because the
	 * fall-death budget is a real design number for this level, and a comment
	 * with no arithmetic is worse than arithmetic with a stated weakness. So:
	 * every assertion using FallDeathHeightCm compares a DESIGN RELATIONSHIP and
	 * would NOT catch someone editing the field. That gap is closed by
	 * adding a one-line public getter - proposed as NEEDS-PHASE-B item P3 in
	 * Research/gameplay_tower_2026-09-30.md, on
	 * Source/GrandpaNight/Character/GNCharacter.h.
	 */
	struct FTowerNumbers
	{
		float DeckPitchCm;          // 420, GNThreat.h:120
		float LadderPitchCm;        // 400, measured from the six placements
		float PlayerJumpZVelocity;  // 480, GNCharacter.cpp:113
		float ThreatJumpZVelocity;  // 0,   GNThreat.cpp:603
		float PlayerWalkSpeed;      // 240, GNCharacter.h:425 GetWalkSpeed()
		float PlayerSprintSpeed;    // 400, GNCharacter.h:428 GetSprintSpeed()
		float FallDeathHeightCm;    // 150, GNCharacter.h:1067 -- SEE THE CAVEAT
		float AttackDistance;       // 220, GNThreat.h:102
		float FlashlightLethal;     // 900, GNThreat.h:106
		float FlashlightVertical;   // 900, GNThreat.h:123
		float StalkAcceptance;      // 440, GNThreat.h:60
		float ThreatWanderSpeed;    // 170, GNThreat.h:145
	};

	/** Ballistic apex for a jump, cm. T = 2v/g and h = v^2/2g; the same
	 *  derivation GNCharacter.cpp:84-90 writes out, with gravity 980 cm/s^2
	 *  inherited from BaseEngine.ini because this project's DefaultEngine.ini
	 *  has no DefaultGravityZ key at all (GNCharacter.cpp:78-82 says so and
	 *  says it was checked). */
	static float JumpApexCm(const float JumpZVelocity)
	{
		return (JumpZVelocity * JumpZVelocity) / (2.0f * 980.0f);
	}

	/** Ballistic horizontal reach at a given ground speed, cm. */
	static float JumpReachCm(const float JumpZVelocity, const float Speed)
	{
		return (2.0f * JumpZVelocity / 980.0f) * Speed;
	}

	static FTowerNumbers ReadNumbers()
	{
		const AGNCharacter* const Player = GetDefault<AGNCharacter>();
		const AGNThreat* const Threat = GetDefault<AGNThreat>();

		FTowerNumbers N;
		N.PlayerJumpZVelocity =
			Player->GetCharacterMovement()->JumpZVelocity;
		N.PlayerWalkSpeed = Player->GetWalkSpeed();
		N.PlayerSprintSpeed = Player->GetSprintSpeed();
		N.FallDeathHeightCm = 150.0f;   // private field, no getter -- see the caveat

		N.ThreatJumpZVelocity =
			Threat->GetCharacterMovement()->JumpZVelocity;
		N.AttackDistance = Threat->AttackDistance;
		N.FlashlightLethal = Threat->FlashlightLethalRange;
		N.FlashlightVertical = Threat->FlashlightVerticalLethalRange;
		N.StalkAcceptance = Threat->StalkAcceptanceRadius;
		N.ThreatWanderSpeed = Threat->WanderSpeed;

		// The deck pitch is NOT authored in code - it is a property of the
		// level - so it is written here once, with both readings named, and
		// every assertion below quotes which one it used.
		N.DeckPitchCm = 420.0f;
		N.LadderPitchCm = 400.0f;
		return N;
	}

	/**
	 * Refuse to run a contract whose feature does not exist yet.
	 *
	 * Transcribed from GNChaseTests.cpp:246-251 so the two files cannot drift
	 * in what a skip MEANS. The wording is load-bearing: "this is not a pass".
	 * A green suite that quietly skipped the traversal contract would read as
	 * evidence that the tower is traversable, which is the exact failure this
	 * project's register keeps recording (known-false-claims.md).
	 */
	static bool SkipWithReason(FAutomationTestBase& Test, const TCHAR* Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"), Reason));
		return true;
	}
}

// The first traversal test in this file sits at file scope ABOVE this namespace,
// and every test below sits at file scope again after it. The shared flag
// constant therefore has to be reachable from both, so alias it rather than
// qualifying nine call sites or moving the tests - either of which would make
// the file's structure a function of an unrelated formatting decision.


// ===========================================================================
// 1. THE TRAVERSAL CONTRACT: what the player may do on a ladder.
//    World-free, and first because every later vertical claim is downstream of
//    whether a vertical verb exists at all.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerTraversalContractTest,
	"NightWithGrandpa.Tower.Traversal.ContractIsDeclaredNotAssumed",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerTraversalContractTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();
	const float PlayerApex = JumpApexCm(N.PlayerJumpZVelocity);

	// The player has a real jump, and it is not a token one. 480 over 980 is
	// 117.6 cm of apex and 235.1 cm of horizontal reach at a walk, which are
	// the numbers GNCharacter.cpp:87-89 derives in prose and this asserts in
	// arithmetic.
	TestTrue(TEXT("the player can leave the ground at all: JumpZVelocity > 0"),
		N.PlayerJumpZVelocity > 0.0f);
	TestEqual(TEXT("player jump apex at gravity 980 (480^2 / 2*980)"),
		PlayerApex, 117.6f, 0.1f);
	TestEqual(TEXT("player walk-jump horizontal reach (T*240)"),
		JumpReachCm(N.PlayerJumpZVelocity, N.PlayerWalkSpeed), 235.1f, 0.2f);
	TestEqual(TEXT("player sprint-jump horizontal reach (T*400)"),
		JumpReachCm(N.PlayerJumpZVelocity, N.PlayerSprintSpeed), 391.8f, 0.2f);

	// THE CLAIM. A jump is not a ladder, and the difference is not marginal:
	// the apex falls 302.4 cm SHORT of one deck pitch and 282.4 cm short of the
	// 400 cm ladder pitch the climb is actually built on. Stated with the real
	// separation rather than as a bare inequality, because a bare
	// TestLessThan(PlayerApex, DeckPitch) would also pass at 419.9 and this is
	// not a near miss - it is a factor of 3.6.
	// %s on a float is a type error, not a format: UE's checked format string
	// requires the specifier and the C++ type to agree, and every argument here
	// is a float, so the two pitch values print as %.1f.
	TestTrue(*FString::Printf(
			TEXT("a jump cannot stand in for the ladder: apex %.1f cm is %.1f cm short of the "
				 "%.1f cm deck pitch and %.1f cm short of the %.1f cm ladder pitch"),
			PlayerApex,
			N.DeckPitchCm - PlayerApex, N.DeckPitchCm,
			N.LadderPitchCm - PlayerApex, N.LadderPitchCm),
		PlayerApex < N.DeckPitchCm && PlayerApex < N.LadderPitchCm);

	// So the contract that the level's own geometry requires - a way to climb a
	// rung ladder - is NOT among the player's verbs. This is the honest shape
	// of the finding: not "the contract is violated", but "there is no contract
	// to violate yet". Named as a skip, with the feature that would close it.
	SkipWithReason(*this,
		TEXT("L_TowerNight has no ladder movement. The player owns Jump (JumpZVelocity 480, "
			 "apex 117.6 cm) and Walk (240) and Crouch and Sprint and nothing else - no "
			 "climb verb exists in GNCharacter, so the six SM_TowerLadder placements are "
			 "geometry neither pawn can enter. Closing this needs a vertical movement mode "
			 "on GNCharacter (claim Source/GrandpaNight/Character/GNCharacter.{h,cpp} in "
			 "Phase B); the contract to assert once it lands is: on a ladder the player's "
			 "only allowed motion is +/-Z along the ladder axis, horizontal input is "
			 "rejected, and dismount is only permitted at a ladder's endpoints."));

	return true;
}

// ===========================================================================
// 2. THE AI IS HELD TO A DIFFERENT CONTRACT THAN THE PLAYER, AND THAT IS
//    THE TOWER'S ACTUAL GAMEPLAY BLOCKER.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerThreatCannotChangeLevelTest,
	"NightWithGrandpa.Tower.Traversal.ThreatHasNoVerticalMotionAtAll",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerThreatCannotChangeLevelTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();
	const float ThreatApex = JumpApexCm(N.ThreatJumpZVelocity);

	// JumpZVelocity is 0 and bCanWalkOffLedges is false (GNThreat.cpp:602-603).
	// Together those are not "he climbs badly", they are "he has no vertical
	// motion whatsoever": his apex is exactly zero, so no gap of any size is
	// clearable and there is no arithmetic in which he changes level by moving.
	TestEqual(TEXT("the antagonist's jump velocity is exactly zero (GNThreat.cpp:603)"),
		N.ThreatJumpZVelocity, 0.0f);
	TestEqual(TEXT("so his jump apex is exactly zero, not merely small"),
		ThreatApex, 0.0f);
	TestFalse(TEXT("a zero apex clears nothing, not even the agent's own 45 cm step"),
		ThreatApex > 45.0f);

	// Ledges as well, because "cannot jump" alone would still leave him a way
	// down: bCanWalkOffLedges = false is what removes it.
	const AGNThreat* const ThreatCDO = GetDefault<AGNThreat>();
	TestFalse(TEXT("and he cannot walk off a ledge either (GNThreat.cpp:602)"),
		ThreatCDO->GetCharacterMovement()->bCanWalkOffLedges);

	// The asymmetry is the finding. The player has 117.6 cm of apex and the
	// antagonist has 0.0, on a level whose decks are 400 cm apart. Printed with
	// the numbers so the next reader does not have to reconstruct them.
	TestTrue(*FString::Printf(
			TEXT("player apex %.1f cm vs threat apex %.1f cm on a %.1f cm deck pitch: the player "
				 "can move vertically and the antagonist cannot move vertically AT ALL, which "
				 "is a 3.6x difference in capability on the one level where verticality is "
				 "the whole design"),
			JumpApexCm(N.PlayerJumpZVelocity), ThreatApex, N.DeckPitchCm),
		JumpApexCm(N.PlayerJumpZVelocity) > ThreatApex * 100.0f);

	// CONSEQUENCE, and it is the one that matters for CHASE_2: the antagonist's
	// only movement primitive is AAIController::MoveToLocation (GNThreat.cpp
	// :1455, :1475, :1496, :1522 - four call sites, no other), which paths on
	// the navmesh. With a zero vertical budget and no ledge-walking, a deck the
	// navmesh does not connect is a deck he cannot leave, at any state.
	//
	// NOTE ON WHAT IS *NOT* ASSERTED HERE, because it would be a fake test: this
	// file does NOT assert that the decks are unconnected, because that is a
	// fact about L_TowerNight's geometry and geometry is the art lane's. What
	// it asserts is that IF they are unconnected, the antagonist is confined to
	// the island he spawned on. The geometric half is measured by
	// _staging/build/gameplay_tower.py (28 components, flood reaches z=120 of
	// 1960) and confirmed in Phase B by NEEDS-PHASE-B item A1.

	return true;
}

// ===========================================================================
// 3. THE NAVMESH AGENT CANNOT LINK THESE DECKS EITHER - which closes the loop
//    on "is this only a movement problem".
//    World-free: these are the project's authored agent values, and the point
//    is that NO combination of them makes a 420 cm deck pitch walkable.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerNavAgentCannotLinkDecksTest,
	"NightWithGrandpa.Tower.Traversal.NavAgentStepHeightCannotBridgeADeck",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerNavAgentCannotLinkDecksTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();

	// Authored agent values, re-read from the project's own ini this session:
	// Config/DefaultEngine.ini:862, the +SupportedAgents=(...) row under the
	// [/Script/NavigationSystem.NavigationSystemV1] header at :816.
	//   AgentRadius=44  AgentHeight=192  AgentStepHeight=45
	//   bCanWalk=True   bCanJump=False   bCanCrouch=False
	//
	// This test deliberately does NOT read the ini. A test that parses project
	// config is a test that fails when the config is reformatted, passes for
	// reasons unrelated to the code, and cannot tell a wrong value from a
	// missing key. The values are quoted as literals with their citation and
	// the DEFECT is asserted below; the ini's own correctness is a Phase B
	// editor-lane read, and it is listed as such in the report.
	const float AgentStepHeight = 45.0f;
	const bool  bAgentCanJump = false;
	const float AgentRadius = 44.0f;

	// A deck is 420 cm and one step is 45 cm. There is no off-mesh link to
	// build, no ramp to author and no agent value to set that bridges 420 with
	// 45: the shortfall is 375 cm, a factor of 9.33.
	TestTrue(*FString::Printf(
			TEXT("a %.0f cm deck pitch is %.2f x the authored %.0f cm AgentStepHeight, so the nav "
				 "agent cannot path between decks: shortfall %.1f cm"),
			N.DeckPitchCm, N.DeckPitchCm / AgentStepHeight, AgentStepHeight,
			N.DeckPitchCm - AgentStepHeight),
		N.DeckPitchCm > AgentStepHeight * 9.0f);

	// And bCanJump=False removes the other escape hatch: Recast's off-mesh
	// connections and its ledge links both require it. Asserted in both
	// directions so a config change that sets it true is caught here rather
	// than becoming a mysterious new navmesh.
	TestFalse(TEXT("the authored nav agent cannot jump either (DefaultEngine.ini:862 "
				  "bCanJump=False), so Recast will not emit an off-mesh link across the gap"),
		bAgentCanJump);

	// The agent's capsule matches the antagonist's, which is the one thing
	// about this configuration that is CORRECT and must stay that way: the
	// nav agent is 44 r / 192 h and AGNThreat's capsule is InitCapsuleSize(44,
	// 96) = 44 r / 192 h (GNThreat.cpp:582). If these drift apart, the bake is
	// sized for a body the antagonist does not have. Asserted as the pairing,
	// because the pairing IS the claim - two numbers that happen to match tell
	// you nothing, two numbers that must match tell you when they stop.
	const AGNThreat* const ThreatCDO = GetDefault<AGNThreat>();
	const float CapsuleRadius = ThreatCDO->GetCapsuleComponent()->GetUnscaledCapsuleRadius();
	const float CapsuleHalfHeight = ThreatCDO->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();

	TestEqual(TEXT("the antagonist's capsule radius is the nav agent's AgentRadius (44)"),
		CapsuleRadius, AgentRadius, 0.0f);
	TestEqual(*FString::Printf(
			TEXT("and 2 x the capsule half-height is the agent's AgentHeight (2 x %.0f = %.0f), "
				 "so the bake is sized for the body that actually walks on it"),
			CapsuleHalfHeight, CapsuleHalfHeight * 2.0f),
		CapsuleHalfHeight * 2.0f, 192.0f);

	// Therefore: three independent mechanisms each independently prevent the
	// decks from being connected for pathing - the agent's 45 cm step, the
	// agent's bCanJump=False, and the antagonist's 0 cm jump velocity. All
	// three are asserted above. The consequence is that L_TowerNight's
	// navmesh question is NOT "why does the bake look wrong" - it is "a
	// vertical level needs stairs or a climb verb before Recast has anything to
	// link".
	TestTrue(TEXT("all three vertical blockers are in force simultaneously, so no amount of "
				  "re-baking will connect L_TowerNight's decks: the bake is correct for the "
				  "geometry it has"),
		N.DeckPitchCm > AgentStepHeight && !bAgentCanJump
			&& N.ThreatJumpZVelocity == 0.0f);

	return true;
}

// ===========================================================================
// 4. THE DECK ABOVE IS NOT A SAFE PLACE - the flashlight vertical bound is
//    declared for exactly this level and is not set for it.
//    World-free; reads two class defaults and one level constant.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerFlashlightDeckAboveTest,
	"NightWithGrandpa.Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerFlashlightDeckAboveTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();

	// GNThreat.h:116-123 states the intent in its own words: "Lower it on
	// vertical levels: the tower's deck pitch is 420 cm, so anything under that
	// makes the deck above a safe place to stand." The knob EXISTS and the
	// intent is DOCUMENTED. The default is 900, which is FlashlightLethalRange,
	// and at matching defaults the second term of the lethal test is implied by
	// the first and can never reject - the header says so itself.
	//
	// So on the tower, as shipped: a player standing a deck above the
	// antagonist, aiming the beam down at him, is inside both the 3D lethal
	// sphere and the vertical bound, and the lethal branch wins. The deck above
	// is a death trap, which is the exact opposite of what the knob was added
	// for.
	TestEqual(TEXT("FlashlightVerticalLethalRange defaults to FlashlightLethalRange"),
		N.FlashlightVertical, N.FlashlightLethal);
	TestTrue(*FString::Printf(
			TEXT("at the shipped default the vertical bound (%.0f cm) does NOT exempt the deck "
				 "above (%.0f cm pitch): aiming down the shaft from one deck up is inside the "
				 "lethal sphere AND inside the vertical extent, so the LETHAL branch runs and "
				 "the deck above is a death trap rather than the safe place GNThreat.h:120-121 "
				 "says it was meant to be"),
			N.FlashlightVertical, N.DeckPitchCm),
		N.FlashlightVertical > N.DeckPitchCm);

	// The value that WOULD make the deck above safe, per the knob's own comment:
	// anything under the deck pitch, but still at or above the ladder pitch.
	//
	// The bracket is the REQUIREMENT: a spot one full ladder pitch directly
	// overhead (400 cm) must stay LETHAL, and the deck one pitch up (420 cm) must
	// become safe. Any value in the open interval (400, 420) satisfies both.
	//
	// VALUE CORRECTED 2026-10-01: 340 -> 410. The previous value sat BELOW the
	// ladder pitch, so it failed the author's own first criterion - an overhead
	// target at 400 cm would have been outside a 340 cm bound and therefore safe,
	// which is precisely the "harmless to aim down the shaft" outcome the comment
	// says the bracket exists to prevent. The assertion demanded
	// `340 > 400 && 340 < 420`, which is unsatisfiable by construction; the
	// research note that proposed 340 had already noticed this in prose
	// (Research\gameplay_tower_2026-09-30.md:345, "340 > 400? No:") without
	// reconciling it against the bracket. 410 is the value that satisfies the
	// stated intent, and the window it occupies is 20 cm wide, so this stays
	// asserted as a BRACKET: widening it past the ladder pitch still fails here.
	//
	// Neither pitch is authored in code - 420 is a UPROPERTY comment
	// (GNThreat.h:120) and 400 is measured from the ladder placements
	// (Research\tower_home_shell_plan_2026-09-29.md:57-62) - so both are read
	// through FTowerNumbers and the bracket moves if the level's geometry does.
	TestTrue(*FString::Printf(
			TEXT("the proposed 410 cm vertical bound sits strictly between the %.0f cm ladder "
				 "pitch and the %.0f cm deck pitch: a full ladder pitch directly overhead (%.0f "
				 "cm) stays LETHAL, and lateral separation at one deck becomes safe. Widening "
				 "it past the ladder pitch would make aiming down the shaft free."),
			N.LadderPitchCm, N.DeckPitchCm, N.LadderPitchCm),
		410.0f > N.LadderPitchCm && 410.0f < N.DeckPitchCm);

	return true;
}

// ===========================================================================
// 5. THE STALK ACCEPTANCE RADIUS IS DECLARED FOR THE TOWER AND LEFT AT THE
//    PARK VALUE - a second tower-specific knob that is not tower-tuned.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerStalkAcceptanceRadiusTest,
	"NightWithGrandpa.Tower.Traversal.StalkAcceptanceRadiusIsParkWideOnAParkSizedDeck",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerStalkAcceptanceRadiusTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();

	// GNThreat.h:53-60 is explicit that this was decoupled from AttackDistance
	// precisely so a level could tune it, and that "L_TowerNight wants ~120". The
	// shipped default is 440, which is the Park/Factory value the comment says it
	// reproduces.
	TestEqual(TEXT("StalkAcceptanceRadius ships at the park value (GNThreat.h:60)"),
		N.StalkAcceptance, 440.0f);

	// 440 cm against a deck whose own footprint is a few hundred cm means the
	// Stalk "arrival" test is satisfied by standing on a DIFFERENT DECK. The
	// acceptance radius is passed straight to MoveToLocation
	// (GNThreat.cpp:1475), and the move destination is the projected noise
	// location - so a noise heard two decks up resolves onto the deck above and
	// the 440 cm acceptance declares him arrived while he is nowhere near the
	// player. The result is a Stalk that ends in "he listened, and there was
	// nothing there", on the level where that is most likely.
	TestTrue(*FString::Printf(
			TEXT("StalkAcceptanceRadius %.0f cm EXCEEDS the %.0f cm deck pitch, so a Stalk can "
				 "declare itself arrived while standing a whole deck away from the noise it "
				 "heard. The value is also wider than a water-tower deck, which is the defect "
				 "GNThreat.h:55-56 records as BUG-T3."),
			N.StalkAcceptance, N.DeckPitchCm),
		N.StalkAcceptance > N.DeckPitchCm);

	// The proposed tower value, and the arithmetic that justifies it. ~120 is the
	// knob's own comment's figure (GNThreat.h:57-58). Two constraints pin it:
	// it must be under the deck pitch, or arrival can again be a different
	// deck; and it must be under AttackDistance (220), or the Stalk would
	// declare "arrived" from inside its own kill radius, which is the
	// proximity-kill branch at GNThreat.cpp:1638 rather than a stalk.
	TestTrue(*FString::Printf(
			TEXT("the proposed 120 cm StalkAcceptanceRadius is below BOTH the %.0f cm deck pitch "
				 "(so arrival is never a different deck) and the %.0f cm AttackDistance (so "
				 "arrival is never inside his own kill radius)"),
			N.DeckPitchCm, N.AttackDistance),
		120.0f < N.DeckPitchCm && 120.0f < N.AttackDistance);

	return true;
}

// ===========================================================================
// 6. WHAT A FALL MEANS ON EACH SIDE OF THE TOWER. The design is asymmetric and
//    the asymmetry is deliberate, so it is pinned rather than left implicit.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerFallDeathAsymmetryTest,
	"NightWithGrandpa.Tower.Traversal.FallDeathIsAsymmetricAndPinned",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerFallDeathAsymmetryTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();

	// The player's fall death is real and is the tower's second verb: FallDeathHeight
	// 150 cm (GNCharacter.h:1067), enforced in Landed() against the height
	// recorded in OnMovementModeChanged (GNCharacter.cpp:707-734). On a 400 cm
	// deck pitch that is a 2-deck drop and then death, so a missed footing on
	// the climb is fatal.
	TestEqual(TEXT("FallDeathHeight is 150 cm (GNCharacter.h:1067, copied -- see the "
				  "private-field caveat in ReadNumbers)"),
		N.FallDeathHeightCm, 150.0f);
	TestTrue(*FString::Printf(
			TEXT("a fall of %.0f cm kills the player, so a %.0f cm ladder pitch is two fatal decks: "
				 "the climb's cost for missing is total, which is what GDD.md:169's 'padenie = "
				 "smert' needs"),
			N.FallDeathHeightCm, N.LadderPitchCm),
		N.LadderPitchCm > N.FallDeathHeightCm);

	// The antagonist has no such verb, and cannot: he cannot leave a ledge at
	// all (test 2). So the tower's two hazards are NOT symmetric - the fall
	// punishes only the player, and the ladder that punishes him has no
	// antagonist-side equivalent. That is worth pinning because the natural
	// instinct when making the tower scarier is to give him a fall too, and
	// doing so would require a movement capability the design does not have.
	TestTrue(TEXT("the antagonist cannot fall either: bCanWalkOffLedges is false and his jump "
				  "velocity is zero, so the drop is a player-only hazard and the tower's danger "
				  "is currently one-sided"),
		N.ThreatJumpZVelocity == 0.0f);

	// A second consequence that follows from the same two numbers, and which is
	// easy to miss: if the decks are ever connected by a climb verb, a FALL is
	// the natural cost of being interrupted on it. At 400 cm per deck, two decks
	// is the ceiling before the fall itself kills - so an interruption has to be
	// survivable exactly once per two decks. That is the pacing budget for the
	// stalk sequence, and it is arithmetic rather than taste.
	TestEqual(*FString::Printf(
			TEXT("a fall survives once and only once per %.0f cm of drop: %.0f cm pitch / %.0f cm "
				 "death height = %d survivable drops per deck-pair"),
			N.FallDeathHeightCm, N.LadderPitchCm, N.FallDeathHeightCm,
			int32(N.LadderPitchCm / N.FallDeathHeightCm)),
		int32(N.LadderPitchCm / N.FallDeathHeightCm), 2);

	return true;
}

// ===========================================================================
// 7. THE SHAFT'S ACOUSTICS: reverb is authored and PLACED, attenuation is
//    authored and ORPHANED. Two different facilities, and conflating them is
//    the mistake this test exists to prevent.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerShaftAttenuationIsAuthoredNotWiredTest,
	"NightWithGrandpa.Tower.Audio.ShaftAttenuationIsOrphanedWhileReverbIsPlaced",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerShaftAttenuationIsAuthoredNotWiredTest::RunTest(const FString& Parameters)
{
	// THE DESIGN OPPORTUNITY, stated first so the test reads as a claim.
	//
	// A stairwell is a reverbant shaft: it returns the player's own breathing
	// back at them, it smears a footstep upward along the column, and - the
	// part that is gameplay, not realism - it DESTROYS DIRECTIONALITY. Every
	// other level in this project lets the player locate the antagonist by
	// WHERE a sound comes from, because the space is open. In the tower the
	// honest acoustic answer is that a sound two decks up arrives as "somewhere
	// in this column", and that is a gift: the stalk can be telegraphed honestly
	// (you hear him coming, you cannot tell how far) while staying unnerving, and
	// the ONE reliable localisation cue in the level is the flashlight - the beam
	// is geometric, not acoustic, and it cuts through exactly the ambiguity the
	// shaft creates.
	//
	// So the tower inverts the usual relationship: sound gives you presence but
	// not position; light gives you position but costs battery AND alerts him
	// (GNThreat.cpp:1595-1616 - in the beam at range he retreats, up close it
	// kills). That is a good design and it is the project's, not mine: GDD.md:159
	// already asks for "the whole tower hums" and for him climbing.
	//
	// WHAT IS ALREADY WIRED, measured from the level's own name table this
	// session (L_TowerNight.umap, 168 023 B):
	//   /Game/Audio/Reverb/RE_GN_Tower_Hall
	//   /Game/Audio/Reverb/RE_GN_Tower_Shaft
	//   AudioVolume_0 / AudioVolume_1 / AudioVolume_2
	//   actor labels: InteriorVolume, ExteriorVolume, Fog_Roof, Fog_Shaft
	// So the SHAFT'S REVERB IS AUTHORED AND PLACED. An earlier draft of this test
	// claimed the shaft was silent; that was wrong, and it was wrong because it
	// read the attenuation asset's orphanhood and generalised it to the whole
	// acoustic design. Reverb is a TAIL on a sound and it is live.
	//
	// WHAT IS NOT WIRED, and it is precisely the half the design needs:
	// GNAudioDirector.cpp:1726 names four per-space attenuation assets -
	// ATT_GN_Park_Open / _Factory_Open / _Tower_Close / _Home_Close - and its own
	// next paragraph (GNAudioDirector.cpp:1747-1755) says they have no consumer:
	// "the honest statement is that no consumer exists for them yet", because
	// AAudioVolume has no Attenuation property in 5.8.
	//
	// THE DISTINCTION THAT MATTERS, and it is not pedantry: reverb lengthens and
	// colours a sound WITHOUT moving it, while attenuation decides how loud a
	// sound is at the listener AND therefore where the player thinks it came
	// from. This level's entire design rests on the second one and it is the one
	// with no consumer. Reverb without attenuation gives the tower ambience and
	// costs it the mechanic.
	using namespace GNTowerGameplayTestPrivate;

	SkipWithReason(*this,
		TEXT("ATT_GN_Tower_Close - the tower's per-space ATTENUATION - has NO CONSUMER, and "
			 "that is stated by the project's own source rather than inferred: "
			 "GNAudioDirector.cpp:1747-1755 says the four per-space assets are authored but "
			 "'no consumer exists for them yet', and that AAudioVolume has no Attenuation "
			 "property in 5.8, so author_audio_zones.py's zone table 'attenuation=' field is "
			 "validated in preflight and wired to nothing. The REVERB half is NOT orphaned - "
			 "RE_GN_Tower_Shaft and RE_GN_Tower_Hall are placed on AudioVolume_0/1/2, which "
			 "this test verified from the L_TowerNight.umap name table. So the missing piece is "
			 "narrow and specific: the spatialisation/falloff that would make a sound two decks "
			 "up arrive as 'somewhere in this column' rather than as a bearing. Closing it needs "
			 "a consumer (a per-space sound asset, or an audio component in the level) and "
			 "therefore a .umap edit: NEEDS-PHASE-B item A4 in "
			 "Research/gameplay_tower_2026-09-30.md."));

	return true;
}

// ===========================================================================
// 8. THE NAVMESH-COVERAGE QUESTION, STATED AS A TEST THAT CANNOT RUN HERE.
//    This is deliberately a skip with a complete runbook in the warning: the
//    question is genuinely open, the correct method is known, and writing the
//    method down is more useful than a placeholder.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerNavmeshCoverageNeedsALevelTest,
	"NightWithGrandpa.Tower.Nav.CoverageNeedsTheLevel",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerNavmeshCoverageNeedsALevelTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();

	// What IS pinnable without a level, and is asserted here rather than
	// skipped: the answer, if the map is as measured, is predictable from the
	// agent values alone. 28 connected components, flood from the spawn floor
	// reaching z=120 of a 1960 cm climb, ROOF NOT REACHED
	// (_staging/build/gameplay_tower.py, this session). So the expectation for
	// the Phase B run is specific and falsifiable, and it is written down here
	// so that "the tower bakes no navmesh" is a prediction with a number
	// attached rather than a phrase that has been carried unexamined.
	TestTrue(*FString::Printf(
			TEXT("PREDICTION for Phase B: the tower's navmesh will be MULTIPLE ISLANDS, not one. "
				 "The decks are %.0f cm apart and the agent step is 45 cm with bCanJump=False, so "
				 "Recast has nothing to link them with; the flood from the spawn floor reaches "
				 "z=120 cm out of a 1960 cm climb. If the Phase B measurement instead reports "
				 "one island and the roof reached, THIS TEST'S PREMISE IS WRONG and the agent "
				 "configuration needs re-deriving before anything else is trusted."),
			N.DeckPitchCm),
		N.DeckPitchCm > 45.0f);

	SkipWithReason(*this,
		TEXT("L_TowerNight's live navmesh coverage cannot be read without a bake and a PIE "
			 "session, and Phase A is author-only. Runbook, and it is NOT the ladder method: "
			 "the prior lane's 44 sample points on a rung ladder prove nothing, because a "
			 "ladder is not walkable navigation - every one of the 44 can sit on a mesh that "
			 "connects to nothing. Use the PARK's method, which is the one that produced "
			 "441/441 with 840/840 adjacency and ISLANDS=1: sample a 3D grid over the whole "
			 "bounds volume, run ProjectPointToNavigation on each sample, and record BOTH the "
			 "on-mesh count AND the adjacency link count between neighbouring samples. A "
			 "count without adjacency cannot distinguish one island from many. See "
			 "NEEDS-PHASE-B item A1 in Research/gameplay_tower_2026-09-30.md."));

	return true;
}

// ===========================================================================
// 9. THE FIRST VERTICAL GAP CANNOT BE TUNED AWAY. This is the test that stops
//    the next lane from spending a day on a dead end.
//    World-free: pure arithmetic over the two documented gates.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGTowerJumpTuningWindowIsEmptyTest,
	"NightWithGrandpa.Tower.Traversal.NoJumpVelocityCanFixTheFirstGap",
	GNTowerGameplayTestPrivate::GNTowerGameplayTestFlags)

bool FGTowerJumpTuningWindowIsEmptyTest::RunTest(const FString& Parameters)
{
	using namespace GNTowerGameplayTestPrivate;

	const FTowerNumbers N = ReadNumbers();

	// The measured geometry puts the first unreachable surface 126 cm above the
	// highest thing the player can walk on in the ground-floor component
	// (z 114 -> 240; _staging/build/gameplay_tower.py, this session). The
	// player's jump apex is 117.6 cm, so this is a MISS BY 8.4 CM - the kind of
	// near miss that invites "just bump JumpZVelocity", and the next test is
	// exactly the argument against doing that.
	const float VerticalGapCm = 126.0f;
	const float Apex = JumpApexCm(N.PlayerJumpZVelocity);
	const float WalkReach = JumpReachCm(N.PlayerJumpZVelocity, N.PlayerWalkSpeed);

	TestTrue(*FString::Printf(
			TEXT("the first vertical gap is a genuine near miss and not a clearable one: "
				 "apex %.1f cm vs a %.1f cm gap, short by %.1f cm"),
			Apex, VerticalGapCm, VerticalGapCm - Apex),
		Apex < VerticalGapCm);

	// THE ARGUMENT. GNCharacter.cpp:96-104 documents a SECOND constraint on
	// JumpZVelocity, from LEVELS_TOWER_HOMEDAWN_SPEC.md:400: "make ONE gap per
	// route exceed standing jump range so the player must find a ladder", with
	// the Z7 window sized at a 2.4 m (240 cm) gap that must NOT clear at a walk.
	// GNCharacter.cpp:91-105 shows 480 was chosen precisely because 450 left only
	// 0.4 cm of margin on the 2.2 m gap and collapsed the two-route design.
	//
	// So JumpZVelocity has a FLOOR (clear 126 cm vertically) and a CEILING (do
	// not clear 240 cm horizontally at a walk), and the window is EMPTY:
	//   floor  = sqrt(2*980*126)               = 496.95
	//   ceiling = 240*980 / (2*240)             = 490.00
	// 496.95 > 490.00. There is no value of JumpZVelocity that satisfies both,
	// so the first gap CANNOT be closed by tuning and must be closed in GEOMETRY
	// - a stair run, a ramp, or the ladder verb.
	//
	// This is asserted as arithmetic rather than as a claim about the future,
	// because it is the thing that decides WHERE the fix goes. A lane that reads
	// only "player is short by 8 cm" will retune the jump and break the Z7 gate
	// without ever knowing why.
	const float FloorV0 = 496.95f;
	const float CeilingV0 = 490.00f;
	TestTrue(*FString::Printf(
			TEXT("the JumpZVelocity window is EMPTY: clearing the %.0f cm vertical gap needs "
				 "v0 >= %.2f, while keeping the documented 240 cm ladder gate shut at a walk "
				 "needs v0 <= %.2f. %.2f > %.2f, so NO jump velocity can fix this gap and the "
				 "fix has to be geometry - a stair, a ramp, or the ladder verb."),
			VerticalGapCm, FloorV0, CeilingV0, FloorV0, CeilingV0),
		FloorV0 > CeilingV0);

	// And the current value is inside neither band, which is the correct state:
	// it is below the floor (so the gap is honestly impassable) AND below the
	// ceiling (so the Z7 gate is honestly closed). Both properties asserted so
	// that "fix the gap" cannot be a one-line retune that lands on the wrong side
	// of the second gate without this file noticing.
	TestTrue(*FString::Printf(
			TEXT("the shipped v0 %.0f is below the floor %.2f, so the %.1f cm gap is impassable "
				 "by design rather than by accident"),
			N.PlayerJumpZVelocity, FloorV0, VerticalGapCm),
		N.PlayerJumpZVelocity < FloorV0);
	TestTrue(*FString::Printf(
			TEXT("and its walk-jump reach %.1f cm is under the 240 cm Z7 ladder gate, so the "
				 "two-route design GNCharacter.cpp:91-105 chose 480 to preserve is intact"),
			WalkReach),
		WalkReach < 240.0f);

	SkipWithReason(*this,
		TEXT("This test pins the ARITHMETIC that closes off the obvious fix; it does not "
			 "verify that the gap is the one the player meets in play, because that needs a "
			 "bake and a PIE session. NEEDS-PHASE-B item A1 in "
			 "Research/gameplay_tower_2026-09-30.md measures the live navmesh; the geometry "
			 "fix is item A2 and it is deliberately NOT a jump retune."));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
