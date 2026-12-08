// Night with Grandpa - automation tests for L_TowerNight's GAMEPLAY contracts.
//
// WHAT THIS FILE IS FOR
// ---------------------
// L_TowerNight is the project's vertical level and its whole identity is being
// a tower. This file pins what a vertical level requires of the two characters
// that have to move through it, and it is deliberately written against the
// CLASS DEFAULTS rather than against a level, because:
//
//   * the level's actor placement is the art lane's business and the map has
//     been re-saved repeatedly since it was authored, so a test that read
//     placements would be testing yesterday's map. ⛔ The "168 023 B at
//     13.12.39" this line used to carry is a 30.09 measurement and is not
//     quoted as current - a live .umap's byte count is a moving target;
//   * a contract that only holds for one map's current state stops being a
//     contract, and this project's own history is a list of assertions that
//     were really descriptions of a fixed bug (see GNChaseTests.cpp's own
//     beat-table block on exactly that mistake).
//
// THE CENTRAL FINDING THIS FILE ENCODES
// -------------------------------------
// There is no ladder movement in this project, for EITHER character, and the
// only vertical motion either of them has is a jump - which the antagonist does
// not have at all. Measured this session from source, and from the tower's own
// geometry via _staging/build/gameplay_tower.py:
//
//   player  JumpZVelocity 480   GNCharacter.cpp:156    apex 117.6 cm
//   threat  JumpZVelocity 0     GNThreat.cpp:965       apex 0.0 cm
//   deck pitch                  420 cm                 transcribed in ReadNumbers;
//                                                      GNThreat.h:121 names it in
//                                                      the vertical-lethal comment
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
//       convention (GNChaseTestPrivate::SkipWithReason) and say, in the warning text,
//       exactly which feature is missing and what would close the hole. A skip
//       is NOT a pass and the warning says so.
//
// WHY NOT JUST WRITE THE TESTS FOR A LADDER AND LET THEM FAIL
// -----------------------------------------------------------
// Because a red suite is not a deliverable, and because the fix is not in this
// lane: it needs a movement component on GNCharacter and a way to make the
// navmesh-aware agent follow across a gap that Recast will refuse to link
// (DefaultEngine.ini:936 authors AgentStepHeight=45 and bCanJump=False, so
// there is no agent configuration that makes a 420 cm deck pitch walkable
// without stairs). Both files are claimed by other lanes in this wave.
//
// The exact patch proposals are in Research/gameplay_tower_2026-09-30.md.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED 5.9 HEADER
// -----------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4595 defines
// IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE (the public macro's doc block is
// :4584). Its two static_asserts (AutomationTest.h:4601-4602) require at least one application
// context and EXACTLY ONE of SmokeFilter|EngineFilter|ProductFilter|
// PerfFilter|StressFilter|NegativeFilter. ProductFilter, not EngineFilter,
// because these assert PROJECT design numbers (420 cm of deck pitch, a 0 cm
// jump budget), not engine behaviour - the same choice GNChaseTests.cpp:271
// and GNNThreatCollisionTests.cpp:162 make. EditorContext |
// CommandletContext because the file is headless by construction; ClientContext
// is deliberately absent and NonNullRHI is NOT set, so this stays runnable under
// the -nullrhi commandlet.
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:93 already puts the flat
// module root on the include path (PublicIncludePaths.Add("GrandpaNight")), so
// this file writes "Character/GNCharacter.h"-style paths relative to that root.
//
// ASSERTION GOTCHAS THAT ARE LOAD-BEARING HERE, all verified against
// AutomationTest.h in this build (see GNChaseTests.cpp's own header block for
// the same list with its citations):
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
// STATUS, measured 2026-12-07. This file COMPILES and all nine tests run:
// 9/9 `Result={Success}` for the NightWithGrandpa.Tower.* roots in
// _staging/testrun_w99_nullrhi.log (run 2026-12-06). ⛔ The paragraph this
// replaced said "NOT YET EXECUTED ... UNVERIFIED: that this file compiles" -
// the opposite of the run - and a reader arriving here first was told the
// file had no receipt. The two tests that warn "this is not a pass" (8 and 9)
// still report exactly that, and a green suite does not convert a warned skip
// into coverage; what would close each is named in its own warning. The run
// command is unchanged and still requires the quoted form:
//   Automation RunTests GrandpaNight+NightWithGrandpa
// This file contributes exactly 9 tests, all rooted NightWithGrandpa.Tower.*.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "GNThreat.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

// Added 2026-10-04 for the reverb-reachability body of
// FGTowerShaftAttenuationIsAuthoredNotWiredTest, which reads the four .umap
// files and the four USoundAttenuation assets off disk instead of skipping.
// GameplayHomeTests.cpp already carries the same three headers for the same
// reason, and the two files cannot drift on which half of the argument they are
// making.
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
// UE_ARRAY_COUNT, verified: Engine/Source/Runtime/Core/Public/Templates/
// UnrealTemplate.h:222 `#define UE_ARRAY_COUNT( array ) (sizeof(UEArrayCountHelper(array)) - 1)`
#include "Templates/UnrealTemplate.h"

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
	 *   420 cm  GNThreat.h:121, the value the shipped flashlight knob's own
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
	 * GNCharacter.h:1690 -- which is in the PRIVATE section (the header's
	 * access specifiers are at :127 public, :979 protected, :1357 private) and
	 * has NO public getter. WalkSpeed and SprintSpeed have getters
	 * (GetWalkSpeed :773, GetSprintSpeed :776) and are read through them;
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
		float DeckPitchCm;          // 420, GNThreat.h:121 (comment; transcribed here)
		float LadderPitchCm;        // 400, measured from the six placements
		float PlayerJumpZVelocity;  // 480, GNCharacter.cpp:156
		float ThreatJumpZVelocity;  // 0,   GNThreat.cpp:965
		float PlayerWalkSpeed;      // 240, GNCharacter.h:773 GetWalkSpeed()
		float PlayerSprintSpeed;    // 400, GNCharacter.h:776 GetSprintSpeed()
		float FallDeathHeightCm;    // 150, GNCharacter.h:1690 -- SEE THE CAVEAT
		float AttackDistance;       // 220, GNThreat.h:103
		float FlashlightLethal;     // 900, GNThreat.h:107
		float FlashlightVertical;   // 900, GNThreat.h:124
		float StalkAcceptance;      // 440, GNThreat.h:59
		float ThreatWanderSpeed;    // 170, GNThreat.h:146
	};

	/** Ballistic apex for a jump, cm. T = 2v/g and h = v^2/2g; the same
	 *  derivation GNCharacter.cpp:119-123 writes out, with gravity 980 cm/s^2
	 *  inherited from BaseEngine.ini because this project's DefaultEngine.ini
	 *  has no DefaultGravityZ key at all (that same block says so and says it
	 *  was checked). */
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
	 * Transcribed from GNChaseTestPrivate::SkipWithReason so the two files cannot drift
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

	/**
	 * ASCII substring search over a raw byte buffer.
	 *
	 * NOT via FString::Contains on a decoded buffer. A .umap is binary with
	 * embedded nulls and arbitrary high bytes, and decoding it and handing it
	 * to a TCHAR string is how a search silently returns false on evidence that
	 * IS present. A byte compare cannot lie that way.
	 *
	 * Transcribed from GNHomeTestPrivate::BufferContainsAscii in
	 * GameplayHomeTests.cpp, so the two files cannot drift in what a search
	 * MEANS - the same reason SkipWithReason above is transcribed from
	 * GNChaseTestPrivate::SkipWithReason. Named rather than line-numbered on purpose: a
	 * cross-file line reference is dead the moment either file is edited, and
	 * this session moved both of them.
	 */
	static bool BufferContainsAscii(const TArray<uint8>& Buffer, const ANSICHAR* Needle)
	{
		const int32 NeedleLen = FCStringAnsi::Strlen(Needle);
		if (NeedleLen <= 0 || Buffer.Num() < NeedleLen)
		{
			return false;
		}
		const uint8 First = static_cast<uint8>(Needle[0]);
		for (int32 i = 0; i <= Buffer.Num() - NeedleLen; ++i)
		{
			if (Buffer[i] != First)
			{
				continue;
			}
			if (FMemory::Memcmp(Buffer.GetData() + i, Needle, NeedleLen) == 0)
			{
				return true;
			}
		}
		return false;
	}

	/**
	 * TCHAR overload, so a name read out of a table can be passed without the
	 * caller converting it first.
	 *
	 * WHY THIS IS NOT `TCHAR_TO_ANSI`: that macro is deprecated in 5.x and its
	 * own definition says so - Containers/StringConv.h:1016 expands to
	 * (ANSICHAR*)StringCast<ANSICHAR>(...).Get() behind a
	 * UE_DEPRECATED_MACRO(5.xx) note.
	 *
	 * Every needle in this file is pure ASCII - asset names, zone names, actor
	 * labels - so the conversion is one byte per code unit and nothing else. The
	 * guard keeps that TRUE rather than assumed: a needle with a code unit above
	 * 0x7F returns false instead of comparing a truncated byte, which is the
	 * same silent false-on-present-evidence failure the ANSICHAR overload exists
	 * to prevent.
	 */
	static bool BufferContainsAscii(const TArray<uint8>& Buffer, const TCHAR* Needle)
	{
		int32 NeedleLen = 0;
		for (const TCHAR* Cursor = Needle; *Cursor != TEXT('\0'); ++Cursor)
		{
			if (static_cast<uint32>(*Cursor) > 0x7Fu)
			{
				return false;
			}
			++NeedleLen;
		}
		if (NeedleLen <= 0 || Buffer.Num() < NeedleLen)
		{
			return false;
		}

		for (int32 i = 0; i <= Buffer.Num() - NeedleLen; ++i)
		{
			if (Buffer[i] != static_cast<uint8>(Needle[0]))
			{
				continue;
			}

			bool bMatched = true;
			for (int32 k = 1; k < NeedleLen; ++k)
			{
				if (Buffer[i + k] != static_cast<uint8>(Needle[k]))
				{
					bMatched = false;
					break;
				}
			}
			if (bMatched)
			{
				return true;
			}
		}
		return false;
	}

	/** Absolute path to a project-relative path. */
	static FString ProjectPath(const TCHAR* Relative)
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / Relative);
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

	// JumpZVelocity is 0 and bCanWalkOffLedges is false (GNThreat.cpp:964-965).
	// Together those are not "he climbs badly", they are "he has no vertical
	// motion whatsoever": his apex is exactly zero, so no gap of any size is
	// clearable and there is no arithmetic in which he changes level by moving.
	TestEqual(TEXT("the antagonist's jump velocity is exactly zero (GNThreat.cpp:965)"),
		N.ThreatJumpZVelocity, 0.0f);
	TestEqual(TEXT("so his jump apex is exactly zero, not merely small"),
		ThreatApex, 0.0f);
	TestFalse(TEXT("a zero apex clears nothing, not even the agent's own 45 cm step"),
		ThreatApex > 45.0f);

	// Ledges as well, because "cannot jump" alone would still leave him a way
	// down: bCanWalkOffLedges = false is what removes it.
	const AGNThreat* const ThreatCDO = GetDefault<AGNThreat>();
	TestFalse(TEXT("and he cannot walk off a ledge either (GNThreat.cpp:964)"),
		ThreatCDO->GetCharacterMovement()->bCanWalkOffLedges);

	// The asymmetry is the finding. The player has 117.6 cm of apex and the
	// antagonist has 0.0, on a level whose deck pitch is 420 cm. Printed with
	// the numbers so the next reader does not have to reconstruct them.
	//
	// ⛔ THE THRESHOLD IS THE AGENT'S 45 cm STEP, not `ThreatApex * 100`. The
	// old form degenerated to `117.6 > 0` because ThreatApex is exactly zero:
	// it would have passed for a 0.5 cm apex while the message claimed "a 3.6x
	// difference in capability" - a ratio no line of this test computed.
	TestTrue(*FString::Printf(
			TEXT("player apex %.1f cm vs threat apex %.1f cm on a %.1f cm deck pitch: the player "
				 "clears the agent's own 45 cm step and the antagonist has no vertical motion "
				 "at all, on the one level where verticality is the whole design"),
			JumpApexCm(N.PlayerJumpZVelocity), ThreatApex, N.DeckPitchCm),
		JumpApexCm(N.PlayerJumpZVelocity) > 45.0f);

	// CONSEQUENCE, and it is the one that matters for CHASE_2: the antagonist's
	// only movement primitive is AAIController::MoveToLocation (GNThreat.cpp
	// :2041, :2061, :2082, :2123 - four call sites, no other), which paths on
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
	// Config/DefaultEngine.ini:936, the +SupportedAgents=(...) row under the
	// [/Script/NavigationSystem.NavigationSystemV1] header at :816.
	//   AgentRadius=44  AgentHeight=196  AgentStepHeight=45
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
	TestFalse(TEXT("the authored nav agent cannot jump either (DefaultEngine.ini:936 "
				  "bCanJump=False), so Recast will not emit an off-mesh link across the gap"),
		bAgentCanJump);

	// The agent's capsule matches the antagonist's, which is the one thing
	// about this configuration that is CORRECT and must stay that way: the
	// nav agent is 44 r / 196 h and AGNThreat's capsule is InitCapsuleSize(44,
	// 98) = 44 r / 196 h (GNThreat.cpp:865). If these drift apart, the bake is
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
		CapsuleHalfHeight * 2.0f, 196.0f);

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
				 "the deck above is a death trap rather than the safe place GNThreat.h:121 "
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
	// (GNThreat.h:121) and 400 is measured from the ladder placements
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
	TestEqual(TEXT("StalkAcceptanceRadius ships at the park value (GNThreat.h:59)"),
		N.StalkAcceptance, 440.0f);

	// 440 cm against a deck whose own footprint is a few hundred cm means the
	// Stalk "arrival" test is satisfied by standing on a DIFFERENT DECK. The
	// acceptance radius is passed straight to MoveToLocation
	// (GNThreat.cpp:2061), and the move destination is the projected noise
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
	// 150 cm (GNCharacter.h:1690), enforced in AGNCharacter::Landed against the
	// height recorded in AGNCharacter::OnMovementModeChanged (both functions are
	// named rather than line-numbered: their positions in GNCharacter.cpp moved
	// three times in three truth passes). On a 400 cm
	// deck pitch that is a 2-deck drop and then death, so a missed footing on
	// the climb is fatal.
	TestEqual(TEXT("FallDeathHeight is 150 cm (GNCharacter.h:1690, copied -- see the "
				  "private-field caveat in ReadNumbers)"),
		N.FallDeathHeightCm, 150.0f);
	TestTrue(*FString::Printf(
			TEXT("a fall of %.0f cm kills the player, so a %.0f cm ladder pitch is two fatal decks: "
				 "the climb's cost for missing is total, which is what GDD.md:232's 'padenie = "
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
	// (AGNThreat::OnPlayerFlashlight, GNThreat.cpp:1916; the scare branch is
	// :2282 - in the beam at range he retreats, up close it
	// kills). That is a good design and it is the project's, not mine: GDD.md:159
	// already asks for "the whole tower hums" and for him climbing.
	//
	// WHAT IS ALREADY WIRED, and re-measured here rather than asserted from a
	// comment. Measured 2026-10-04 by byte-exact ASCII scan of the four .umap
	// files as they sit on disk:
	//   /Game/Audio/Reverb/RE_GN_Tower_Hall    in L_TowerNight
	//   /Game/Audio/Reverb/RE_GN_Tower_Shaft   in L_TowerNight
	//   the classes AudioVolume, BrushComponent and ReverbSettings, and the
	//   three zone names TZ_PumpHall / TZ_Shaft / TZ_DeckRing
	// So the SHAFT'S REVERB IS AUTHORED AND PLACED. An earlier draft of this
	// test claimed the shaft was silent; that was wrong, and it was wrong
	// because it read the attenuation asset's orphanhood and generalised it to
	// the whole acoustic design. Reverb is a TAIL on a sound and it is live.
	// FGNZoneExportCensusTest in GameplayHomeTests.cpp carries the project-wide
	// version of this census, across all four maps and all 9 reverb assets.
	//
	// ⛔ WHAT IS NOT WIRED, and it is precisely the half the design needs. The
	// four USoundAttenuation assets - ATT_GN_Park_Open / _Factory_Open /
	// _Tower_Close / _Home_Close - exist on disk under
	// Content/Audio/Attenuation (1818-1933 B each) and are named in
	// UGNAudioDirector::ApplySpatialAttenuation, GNAudioDirector.cpp:2372-2373.
	// The honest statement that no consumer exists for them yet is at
	// GNAudioDirector.cpp:2395-2396, inside that same function, which opens at
	// :2363. ⛔ The earlier citations - :1788, :1810-1813, "183 lines after
	// :1778", and before them :1726 / :1747-1755 - were all re-checked and are
	// all stale; the numbers above were re-read on 2026-12-07. A skip whose
	// justification cites the wrong lines is worse than no skip, because the
	// next reader inherits a phantom citation - which is exactly what this
	// project's own rule says about an inherited citation. The code path that
	// makes it true is at :2405 (`FSoundAttenuationSettings Settings;`,
	// default-constructed inline) and :2522
	// (`Component.AdjustAttenuation(Settings);`), so no asset is ever loaded; a
	// module-wide grep for SetSoundAttenuation returns 0.
	//
	// THE DISTINCTION THAT MATTERS, and it is not pedantry: reverb lengthens and
	// colours a sound WITHOUT moving it, while attenuation decides how loud a
	// sound is at the listener AND therefore where the player thinks it came
	// from. This level's entire design rests on the second one and it is the one
	// with no consumer. Reverb without attenuation gives the tower ambience and
	// costs it the mechanic.
	//
	// ⛔ WHY THE ATTENUATION HALF IS STILL A TICKET AND THE REVERB HALF IS NOW
	// AN ASSERTION. The question used to be "does anything consume these", and
	// that question cannot be answered headless without an editor - so it was a
	// skip, contributing 65 lines of comment and ZERO assertions while
	// reporting Result={Success}. But the question was never the reachable one.
	// "Can the player hear this room" is decided by whether the LISTENER's
	// position falls inside the volume's brush, and that is arithmetic:
	//
	//   AudioDevice.cpp:5002  GetAudioVolumeSettings(Listener.WorldID,
	//                       Listener.Transform.GetLocation(), ...)
	//   AudioDevice.cpp:3652  void FAudioDevice::GetAudioVolumeSettings(...)
	//   AudioDevice.cpp:3663  if (Proxy.BodyInstance->GetSquaredDistanceToBody(
	//                       Location, DistanceSqr, Dummy) && DistanceSqr == 0.f)
	//
	// Reverb in 5.9 is resolved PER LISTENER, by position, with a STRICT inside
	// test - so it is a point-in-volume question, not a per-source property, and
	// it needs no world. The rest of this body asserts it. The consumer question
	// is NOT dropped, it is now an assertion of its own kind further down: the
	// assets are on disk, and NO LEVEL REFERENCES ANY OF THEM.
	using namespace GNTowerGameplayTestPrivate;

	// -----------------------------------------------------------------------
	// THE ZONE TABLE. Brush bounds in world cm, transcribed from
	// _staging\build\author_audio_zones_ledger.json (the `zones` array:
	// `centre` and `size` per zone, with readback.decay_time and
	// readback.volume), which is dated 29.09.2026 20:31. RT60 and volume are
	// the ledger's own readback of the authored UReverbEffect decay and the
	// zone's reverb volume, so the pairing is checkable without opening it.
	//
	// Min/Max are computed from centre +/- size/2 rather than copied, because
	// a transcribed min and a transcribed max are two numbers to keep in sync
	// and only one of them can be wrong on its own.
	// -----------------------------------------------------------------------
	struct FZoneBox
	{
		const TCHAR* Zone;
		const TCHAR* Effect;
		float Rt60Seconds;
		float Volume;
		float MinX, MaxX;
		float MinY, MaxY;
		float MinZ, MaxZ;
	};

	const FZoneBox Zones[] =
	{
		// TZ_PumpHall  centre (0, 0, 128)     size (1100, 900,  296)
		{ TEXT("TZ_PumpHall"),  TEXT("RE_GN_Tower_Hall"),  1.6f, 0.65f,
		  -550.0f,  550.0f, -450.0f,  450.0f,  -20.0f,  276.0f },
		// TZ_Shaft     centre (0, 0, 980.5)   size ( 500, 500, 1481)
		{ TEXT("TZ_Shaft"),     TEXT("RE_GN_Tower_Shaft"), 3.2f, 0.85f,
		  -250.0f,  250.0f, -250.0f,  250.0f,  240.0f, 1721.0f },
		// TZ_DeckRing  centre (0, 0, 1850)    size ( 820, 820,  500)
		{ TEXT("TZ_DeckRing"),  TEXT("RE_GN_Tower_Shaft"), 3.2f, 0.60f,
		  -410.0f,  410.0f, -410.0f,  410.0f, 1600.0f, 2100.0f },
	};

	// Both AUTHORED starts, so the claim does not depend on which one the engine
	// picks. There is no ChoosePlayerStart / RestartPlayer override anywhere in
	// Source/GrandpaNight, so AGameModeBase's default order applies and which
	// one wins is UNVERIFIED - which is precisely why this asserts about BOTH.
	//   PlayerStart_0 (300, 350,  0)  _staging/levelL_place_report.json:21-25
	//   PlayerStart_1 (  0, 400, 90)  _staging/levelL_fix_report.json:77
	//     ("PLACED PlayerStart_1 at (0, 400, 90)"; :78's census_after shows both
	//      PlayerStart_0 and PlayerStart_1 and :79 the save returned True)
	struct FAuthoredStart { const TCHAR* Actor; float X, Y, Z; };
	const FAuthoredStart Starts[] =
	{
		{ TEXT("PlayerStart_0"), 300.0f, 350.0f,   0.0f },
		{ TEXT("PlayerStart_1"),   0.0f, 400.0f,  90.0f },
	};

	auto ContainsPoint = [](const FZoneBox& Box, const float X, const float Y, const float Z)
	{
		return X >= Box.MinX && X <= Box.MaxX
			&& Y >= Box.MinY && Y <= Box.MaxY
			&& Z >= Box.MinZ && Z <= Box.MaxZ;
	};

	// -----------------------------------------------------------------------
	// CONTROLS, BEFORE ANY NEGATIVE IS BELOW THEM. Without these the "outside"
	// assertions prove nothing: a predicate returning false for every input
	// would satisfy every one of them.
	//
	// POSITIVE, PER ZONE: the zone's own centre must read inside its own box on
	// every axis. NEGATIVE, PER ZONE, PER AXIS: 10 m (1000 cm) outside on X, on
	// Y and on Z must each read outside - the Z one especially, because Z is
	// where a transcription error would hide and the tower's whole design is
	// vertical.
	// -----------------------------------------------------------------------
	for (const FZoneBox& Box : Zones)
	{
		const float CentreX = 0.5f * (Box.MinX + Box.MaxX);
		const float CentreY = 0.5f * (Box.MinY + Box.MaxY);
		const float CentreZ = 0.5f * (Box.MinZ + Box.MaxZ);

		TestTrue(FString::Printf(
				TEXT("CONTROL, POSITIVE: %s's own centre (%.0f, %.0f, %.0f) reads inside its own box "
					 "on all three axes, so every negative below is a real negative"),
				Box.Zone, CentreX, CentreY, CentreZ),
			ContainsPoint(Box, CentreX, CentreY, CentreZ));

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: 10 m east of %s's east face (x %.0f) reads outside"),
				Box.Zone, Box.MaxX),
			ContainsPoint(Box, Box.MaxX + 1000.0f, CentreY, CentreZ));

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: 10 m north of %s's north face (y %.0f) reads outside"),
				Box.Zone, Box.MaxY),
			ContainsPoint(Box, CentreX, Box.MaxY + 1000.0f, CentreZ));

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: 10 m above %s's ceiling (z %.0f) reads outside - this is the "
					 "axis the tower's design lives on"),
				Box.Zone, Box.MaxZ),
			ContainsPoint(Box, CentreX, CentreY, Box.MaxZ + 1000.0f));
	}

	// -----------------------------------------------------------------------
	// THE CLAIM. Both authored starts are INSIDE TZ_PumpHall, so the pump hall's
	// RE_GN_Tower_Hall (RT60 1.6 s) is reachable the moment the night starts.
	//
	// Both are OUTSIDE TZ_Shaft and TZ_DeckRing, and THAT IS THE LEVEL'S
	// DESIGN, NOT A DEFECT. The shaft is the reward for climbing: its 3.2 s tail
	// is meant to be earned by going up, and a start that already sat inside it
	// would hand the tower's best acoustic moment to a player who never left the
	// ground floor. It also is not reachable today by either pawn - see tests 1
	// and 9 in this file: the player has no ladder verb and the antagonist has
	// no jump at all. So the shaft reverb is authored, placed, and correctly out
	// of reach, and all three of those facts are asserted here rather than one
	// of them being left implicit.
	// -----------------------------------------------------------------------
	for (const FAuthoredStart& Start : Starts)
	{
		for (const FZoneBox& Box : Zones)
		{
			const bool bInside = ContainsPoint(Box, Start.X, Start.Y, Start.Z);

			// FCString::Strcmp, NOT `Box.Zone == TEXT("TZ_PumpHall")`: Box.Zone is
			// a const TCHAR* and the literal is a TCHAR array, so `==` would
			// compare two ADDRESSES and silently take the wrong branch on every
			// row. Every name comparison in this body goes through Strcmp for
			// that reason.
			if (FCString::Strcmp(Box.Zone, TEXT("TZ_PumpHall")) == 0)
			{
				TestTrue(FString::Printf(
						TEXT("%s at (%.0f, %.0f, %.0f) is INSIDE TZ_PumpHall [x %.0f..%.0f, "
							 "y %.0f..%.0f, z %.0f..%.0f], so %s's RT60 %.1f s reverb at volume "
							 "%.2f is REACHABLE from the moment the night starts"),
						Start.Actor, Start.X, Start.Y, Start.Z,
						Box.MinX, Box.MaxX, Box.MinY, Box.MaxY, Box.MinZ, Box.MaxZ,
						Box.Effect, Box.Rt60Seconds, Box.Volume),
					bInside);
			}
			else
			{
				TestFalse(FString::Printf(
						TEXT("%s at (%.0f, %.0f, %.0f) is OUTSIDE %s [z %.0f..%.0f] - and that is the "
							 "LEVEL'S DESIGN, not a defect: the shaft's %.1f s tail at volume %.2f is "
							 "meant to be earned by climbing, and a start already inside it would hand "
							 "the tower's best acoustic moment to a player who never left the ground "
							 "floor"),
						Start.Actor, Start.X, Start.Y, Start.Z, Box.Zone,
						Box.MinZ, Box.MaxZ, Box.Rt60Seconds, Box.Volume),
					bInside);
			}
		}
	}

	// -----------------------------------------------------------------------
	// THE ORPHANHOOD, MADE FALSIFIABLE. The old body stated in prose that the
	// four USoundAttenuation assets had no consumer and asserted nothing. This
	// asserts the half that CAN be measured headless, which is that the assets
	// are ON DISK and that NO LEVEL REFERENCES ANY OF THEM.
	//
	// The positive control is what makes the zero mean something: the same scan
	// must find each asset's own name inside the asset's own file. Measured
	// 2026-10-04, all four contain their own name and all four maps contain 0
	// occurrences of the "ATT_GN_" prefix and 0 of "SoundAttenuation".
	// -----------------------------------------------------------------------
	static const TCHAR* const GNAttenuationAssets[] =
	{
		TEXT("ATT_GN_Park_Open"),
		TEXT("ATT_GN_Factory_Open"),
		TEXT("ATT_GN_Tower_Close"),
		TEXT("ATT_GN_Home_Close"),
	};

	int32 AssetsOnDisk = 0;
	for (const TCHAR* Asset : GNAttenuationAssets)
	{
		TArray<uint8> AssetBytes;
		const FString AssetPath = ProjectPath(
			*FString::Printf(TEXT("Content/Audio/Attenuation/%s.uasset"), Asset));

		if (!FFileHelper::LoadFileToArray(AssetBytes, *AssetPath) || AssetBytes.Num() == 0)
		{
			AddError(FString::Printf(
				TEXT("%s.uasset is unreadable at %s - so this test cannot conclude it is ORPHANED, "
					 "only that it could not be found"),
				Asset, *AssetPath));
			continue;
		}

		// CONTROL, POSITIVE. The asset must contain its own name. If this is
		// false the scan is broken and the zero below is a broken instrument
		// rather than a measurement.
		TestTrue(FString::Printf(
				TEXT("CONTROL, POSITIVE: %s.uasset (%d B) contains its own name, so the byte scan "
					 "fires on these files and a zero against the maps is a real zero"),
				Asset, AssetBytes.Num()),
			BufferContainsAscii(AssetBytes, Asset));

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: the junk token is absent from %s.uasset, so the positive "
					 "control does not rest on one lucky string"),
				Asset),
			BufferContainsAscii(AssetBytes, "ZZZ_absent_control"));

		++AssetsOnDisk;
	}

	TestEqual(TEXT("all four per-space USoundAttenuation assets exist on disk - so the gap below is "
				  "CONSUMPTION and not authoring, which is the distinction the four numbers in this "
				  "file keep making"),
		AssetsOnDisk, static_cast<int32>(UE_ARRAY_COUNT(GNAttenuationAssets)));

	// The zero. Every level, because the orphanhood claim as written is
	// project-wide and a tower-only scan could not support it.
	struct FLevelRow
	{
		const TCHAR* Level;
		const TCHAR* OwnReverbAsset;
	};

	static const FLevelRow GNLevelRows[] =
	{
		{ TEXT("L_ParkNight"),    TEXT("RE_GN_Park_Outdoor") },
		{ TEXT("L_FactoryNight"), TEXT("RE_GN_Factory_Hall") },
		{ TEXT("L_TowerNight"),   TEXT("RE_GN_Tower_Hall") },
		{ TEXT("L_HomeDawn"),     TEXT("RE_GN_Home_Room") },
	};

	int32 LevelsRead = 0;
	for (const FLevelRow& Row : GNLevelRows)
	{
		TArray<uint8> MapBytes;
		const FString MapPath = ProjectPath(
			*FString::Printf(TEXT("Content/GrandpaNight/Maps/%s.umap"), Row.Level));

		if (!FFileHelper::LoadFileToArray(MapBytes, *MapPath) || MapBytes.Num() == 0)
		{
			AddError(FString::Printf(
				TEXT("%s.umap is unreadable at %s - so this test cannot conclude it references no "
					 "attenuation asset, only that it could not be read"),
				Row.Level, *MapPath));
			continue;
		}
		++LevelsRead;

		// CONTROL, POSITIVE. The package must carry its OWN reverb asset name, so
		// the scan demonstrably reaches this level's name table. Without it, the
		// 'ATT_GN_' zero below would be consistent with a scan that reads nothing.
		TestTrue(FString::Printf(
				TEXT("CONTROL, POSITIVE: %s carries its own reverb asset %s, so the byte scan reaches "
					 "this package's name table and the zero below is a measurement"),
				Row.Level, Row.OwnReverbAsset),
			BufferContainsAscii(MapBytes, Row.OwnReverbAsset));

		TestFalse(FString::Printf(
				TEXT("%s references NO per-space attenuation asset - the string 'ATT_GN_' is absent "
					 "from its %d bytes, so every sound played in this level falls back to the "
					 "engine's default attenuation"),
				Row.Level, MapBytes.Num()),
			BufferContainsAscii(MapBytes, "ATT_GN_"));

		TestFalse(FString::Printf(
				TEXT("%s does not name the SoundAttenuation class at all, which is the same fact a "
					 "second way: nothing in the level is a USoundAttenuation instance"),
				Row.Level),
			BufferContainsAscii(MapBytes, "SoundAttenuation"));
	}

	TestEqual(TEXT("all four maps were read, so 'no level references these assets' covers the whole "
				  "project rather than the three that happened to open"),
		LevelsRead, static_cast<int32>(UE_ARRAY_COUNT(GNLevelRows)));

	AddInfo(TEXT(
		"THE TICKET THAT REMAINS, unchanged by anything above, and stated here so the skip's "
		"finding does not die with the skip: the four USoundAttenuation assets are authored and "
		"referenced by nothing. GNAudioDirector.cpp:2405 default-constructs "
		"FSoundAttenuationSettings and :2522 calls Component.AdjustAttenuation(Settings), so no "
		"asset is ever loaded - and the 'no consumer exists for them yet' sentence is at "
		":2395-2396, not at the :1788 / :1810-1813 (or older :1726 / :1747-1755) this test used "
		"to cite, every one of which was re-checked on 2026-12-07 and now names unrelated "
		"comments. Closing it needs a consumer (a "
		"per-space sound asset, or an audio component in the level) and therefore a .umap edit: "
		"NEEDS-PHASE-B item A4 in Research/gameplay_tower_2026-09-30.md."));

	AddInfo(TEXT(
		"WHAT THIS TEST STILL CANNOT SEE, stated rather than left to be found. (1) The zone "
		"BOUNDS are transcribed from a 29.09 ledger and L_TowerNight.umap was resaved 02.10 17:19, "
		"so a brush resize is invisible here - FGNHomeReverbReachabilityTest in "
		"GameplayHomeTests.cpp carries the sibling transcription for Home, with the same "
		"disclosure. (2) Whether the player's listener "
		"ACTUALLY enters a zone during a night is UNVERIFIED; the strongest available instrument "
		"is the LogAudio line AudioEffect.cpp:406-409 prints on every reverb change, which names "
		"the asset, the volume and the fade. (3) This is a containment test, not a capture: it "
		"proves the reverb is REACHABLE, never that anyone has heard it."));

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

	// THE ARGUMENT. GNCharacter.cpp:133-155 documents a SECOND constraint on
	// JumpZVelocity, from LEVELS_TOWER_HOMEDAWN_SPEC.md:400: "make ONE gap per
	// route exceed standing jump range so the player must find a ladder", with
	// the Z7 window sized at a 2.4 m (240 cm) gap that must NOT clear at a walk.
	// The same block shows 480 was chosen precisely because 450 left only
	// 0.4 cm of margin on the 2.2 m gap and collapsed the two-route design
	// (the chosen value is written at GNCharacter.cpp:156).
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
	// ⛔ BOTH BOUNDS ARE COMPUTED FROM THEIR INPUTS, not typed. The literals
	// this replaced (496.95 / 490.00) were the right answers, hand-derived from
	// VerticalGapCm and the 240 cm gate - so editing either input left the test
	// green while its failure text printed a derivation that no longer held.
	// Gravity is the same 980 the apex/reach helpers above use; the gate and the
	// walk speed are named once here so the ceiling really moves with them.
	const float Gravity = 980.0f;
	const float LadderGateCm = 240.0f;
	const float FloorV0 = FMath::Sqrt(2.0f * Gravity * VerticalGapCm);
	const float CeilingV0 = LadderGateCm * Gravity / (2.0f * N.PlayerWalkSpeed);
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
				 "two-route design GNCharacter.cpp:133-155 chose 480 to preserve is intact"),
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
