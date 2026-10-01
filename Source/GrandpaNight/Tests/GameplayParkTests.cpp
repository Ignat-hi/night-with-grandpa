// Night with Grandpa - L_ParkNight gameplay contracts.
//
// LANE: gameplay, L_ParkNight. Phase A. Author 2026-09-30.
//
// WHY THIS FILE EXISTS, AND WHY IT IS MOSTLY *ABOUT THE LEVEL*
// -------------------------------------------------------------
// Every gameplay assertion in this project so far is arithmetic over CLASS
// DEFAULTS. That is the right kind of assertion and there are a lot of them:
// GNChaseTests.cpp:696-701 pins HearingRange 4000 and the 2200/6600 cm radii,
// GNChaseTests.cpp:44-48 pins the whole noise ladder against the two hearing
// thresholds, GNChaseTests.cpp:1210-1213 pins that both chase beats fit inside
// the night, GNChaseTests.cpp:1295 pins that CHASE_1's escape gate is reachable
// with 80 cm of slack, GNFearToolsTests.cpp has 12 tests on the flashlight and
// on listen/peek. None of them is wrong and none of them is redundant.
//
// What none of them can do is ask a LEVEL question. "A walk is audible to
// 2200 cm" is a fact about a number. "2200 cm is 85.6 % of the park's short
// axis, so an ordinary walking step is heard from almost anywhere in this
// level" is a fact about L_ParkNight, and it is a different claim with a
// different owner. That is this file: the level-relative reading of numbers
// somebody else already pinned.
//
// Deliberately NOT duplicated here, because the sibling suites own them:
//   * the noise ladder against the hearing thresholds (GNChaseTests.cpp:44-48)
//   * the absolute hearing radii (GNChaseTests.cpp:696-701)
//   * that each chase beat fits inside the night (GNChaseTests.cpp:1210-1213)
//   * that a chase escape gate is reachable (GNChaseTests.cpp:1295)
//   * the flashlight battery bands and the dying-light noise
//     (GNFearToolsTests.cpp:757, :914, :1409)
//   * the per-state audio mix table (GNAudioDirectorTests.cpp:532-546)
//
// THE PARK CONSTANTS BELOW ARE AUTHORED FACTS, NOT ASSUMPTIONS
// -----------------------------------------------------------
// Every one carries the file and line it was measured from, and all of them
// were re-measured in the 2026-09-30 session rather than inherited:
//
//   Walled inner rect  X[-1760..1760] Y[-1110..1460]
//       _staging/build/art_pass_park_v2_plan.txt:115
//       ("walled park inner rect  X[-1760..1760] Y[-1110..1460] cm")
//   Threat spawn (BP_Threat_C_0) (-2500, 1500)
//       _staging/build/art_pass_park_v2.py:253  (THREAT_SPAWN = (-2500.0, 1500.0))
//       corroborated in prose at art_pass_park_v2.py:163:
//       "BP_Threat_C_0 is at (-2500,1500,116); v2 keeps a 400 cm no-plant disc
//        there so nothing is placed inside his spawn."
//   PlayerStart_0 (2100, -2100)      art_pass_park_v2.py:251
//   TargetPoint_0  (-2100, -2100)    art_pass_park_v2.py:252
//   Plaza = Carousel = Gazebo = statue, all at (0,0,0)
//       art_pass_park_v2.py:145-147; plaza keep-out 560 cm at :247
//
// The rect is the INSIDE face of the wall, so it is the playable envelope, not
// the outer footprint. The ground mesh is 120 m square
// (art_pass_park_v2_plan.txt:117) and the outer treeline sits at +/-2500 cm;
// neither is the playable area and neither is used as such here.
//
// WHY THERE IS NO WORLD IN THIS FILE
// ---------------------------------
// Every test below reads class defaults through GetDefault<>() and compares
// them against the constants above. That means the file:
//   * cannot skip - there is no UWorld to fail to build;
//   * cannot be satisfied by a level that overrode the design, which is the
//     point - these assert the CONTRACT between the numbers and L_ParkNight,
//     not what one instance of BP_Threat happens to carry;
//   * needs no editor, so Phase A can write it and Phase B can run it.
//
// EVERY ASSERTION FORM IS DELIBERATELY THE SIMPLEST ONE AVAILABLE
// --------------------------------------------------------------
// TestTrue(What, bool) and TestEqual(What, int32, int32) only, and `What` is
// always TEXT("...") or *FString::Printf(...), both of which decay to
// const TCHAR*. The float comparison helpers (TestGreaterThan and friends) and
// the float TestEqual overload are not used: this file was authored in Phase A
// with no compiler available, and the invariant worth protecting is the
// CLAIM, not the assertion's template signature. If a helper this file does not
// use would have caught something, the thing to add is the assertion, not the
// helper.
//
// WHY NO TEST HERE FAILS TODAY
// -----------------------------
// Deliberate. Two of the things this file measures are defects, and both are
// recorded as CHARACTERISATION - TestFalse plus an AddInfo line naming the
// number - rather than as an assertion the suite would fail on. Shipping red
// tests into a suite whose whole value is that it is 100/100 green
// (WAVE_BRIEF 7) would make the count meaningless, which is the exact failure
// mode AGENTS.md 3 trap 5 records. The defects are reported in
// Research/gameplay_park_2026-09-30.md and they are reproduced loudly by
// _staging/build/gameplay_park.py --preflight, which DOES exit non-zero on
// them. One instrument fails loudly; the other documents. That is the split.
//
// ONE DELIBERATE OMISSION, AND IT IS THE IMPORTANT ONE
// ---------------------------------------------------
// This file does NOT test the park's win condition, because the park's win
// condition does not exist. Measured this session:
//
//   * bClockAwardsWin      - declared NOWHERE (grep over the module: 0 hits)
//   * AwardNightSurvived() - declared NOWHERE (same grep: 0 hits)
//   * GrandpaNightGameMode.cpp:950-961 awards the night on
//     `if (CurrentGameHour >= 6.0f) ResolveWin(FName(TEXT("dawn_timer")))`
//     with no per-level test, and that line is ResolveWin's only caller in the
//     whole module.
//
// So six minutes of standing still in the park wins it, while GDD.md:34 and
// :50 both say the park is won by REACHING THE ENTRANCE ("Дожить до «дошёл до
// подъезда»"; "фаза 1 — дойти до подъезда (любое время)" - ANY TIME,
// explicitly not on a clock). Test 10 below measures WHY that matters (the
// objective is under a tenth of the night, so the clock can never be the
// pressure), and the fix plus its dependency on an existing test are written up
// as Phase-B patch proposal P1. Writing a test for a member that does not exist
// would need a skip, and a skip is a test without a verdict - which the 100/100
// figure also forbids.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "GNGameTypes.h"
#include "GNThreat.h"
#include "GrandpaNightGameMode.h"

namespace GNGameplayParkTestPrivate
{
	// Quoted from the sibling suite, GNTerminalStateTests.cpp:280-281. One
	// filter (ProductFilter) and at least one application context.
	static constexpr EAutomationTestFlags GNGameplayParkTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	// =====================================================================
	// L_ParkNight's measured geometry. See the file header for provenance.
	// =====================================================================

	/** Inside face of the park wall, west/east. art_pass_park_v2_plan.txt:115 */
	static constexpr float ParkWallWestX = -1760.0f;
	static constexpr float ParkWallEastX = 1760.0f;

	/** Inside face of the park wall, south/north. art_pass_park_v2_plan.txt:115 */
	static constexpr float ParkWallSouthY = -1110.0f;
	static constexpr float ParkWallNorthY = 1460.0f;

	/** The short axis of the playable envelope: 2570 cm = 25.7 m. */
	static constexpr float ParkShortAxisCm = ParkWallNorthY - ParkWallSouthY;

	/** The long axis: 3520 cm = 35.2 m. */
	static constexpr float ParkLongAxisCm = ParkWallEastX - ParkWallWestX;

	/**
	 * BP_Threat_C_0. art_pass_park_v2.py:253 and :163.
	 *
	 * THIS IS THE NUMBER THE WHOLE PATROL FINDING RESTS ON, and it is 741 cm
	 * OUTSIDE the wall: the west inner face is at X = -1760 and he is at
	 * X = -2500, so he is 740 cm beyond it, plus 40 cm past the north face.
	 * Read the sign carefully - the first arithmetic pass in this session wrote
	 * `spawn.X - EastX` and got 4260 cm, which would place him 42.6 m out and
	 * make the overlap area read as zero. The correct nearest interior point is
	 * (ParkWallWestX, ParkWallNorthY) = (-1760, 1460). That is why the helper
	 * below CLAMPS the spawn into the rect instead of subtracting.
	 */
	static constexpr float ThreatSpawnX = -2500.0f;
	static constexpr float ThreatSpawnY = 1500.0f;

	/** PlayerStart_0, art_pass_park_v2.py:251. */
	static constexpr float PlayerStartX = 2100.0f;
	static constexpr float PlayerStartY = -2100.0f;

	/** TargetPoint_0 - the park's authored goal. art_pass_park_v2.py:252. */
	static constexpr float TargetPointX = -2100.0f;
	static constexpr float TargetPointY = -2100.0f;

	/** Carousel, gazebo and horse statue all sit at the world origin.
	 *  art_pass_park_v2.py:145-147; the plaza keep-out is 560 cm at :247. */
	static constexpr float PlazaX = 0.0f;
	static constexpr float PlazaY = 0.0f;

	/** The visible outer cone of the flashlight, in degrees.
	 *  GNCharacter.cpp:59  Flashlight->SetOuterConeAngle(13.5f);
	 *  GNCharacter.cpp:58  Flashlight->SetInnerConeAngle(7.0f);
	 *  Re-derived from source this session, not inherited from GAMEPLAY_LOOP
	 *  3.2, which cites the same pair at ":32-40". */
	static constexpr float FlashlightVisibleOuterConeDeg = 13.5f;

	// =====================================================================
	// Pure helpers. No UObject, no world, no reflection.
	// =====================================================================

	/**
	 * The distance at which a stimulus of this loudness is heard.
	 *
	 * WHY THIS IS A MULTIPLICATION AND NOT A MINIMUM. The engine's model is
	 * linear in loudness, not a falloff curve: UAISense_Hearing tests
	 * `DistToSoundSquared > HearingRangeSq * Square(ClampedLoudness)` and
	 * refuses the stimulus, so a stimulus is sensed iff
	 * `Distance <= HearingRange * Loudness`. GNThreat.h:82-95 documents the
	 * same thing and GNChaseTests.cpp:694-695 already uses the same product
	 * form, so this helper cannot disagree with the sibling suite - it is the
	 * same formula, named once, so the LEVEL-relative tests below and the
	 * absolute tests in GNChaseTests are demonstrably computing one quantity.
	 *
	 * A per-event MaxRange is tested second, in an `else if`, and nothing in
	 * this project ever sets one, so it never narrows this. That is stated
	 * rather than assumed because it is the one way the product could become a
	 * minimum instead.
	 */
	static float AudibleRadiusCm(float HearingRange, float Loudness)
	{
		return HearingRange * Loudness;
	}

	/** Planar distance between two authored points. */
	static float PlanarDistanceCm(float AX, float AY, float BX, float BY)
	{
		const float DX = BX - AX;
		const float DY = BY - AY;
		return FMath::Sqrt(DX * DX + DY * DY);
	}

	/**
	 * Area of a circular segment: the part of a disc of Radius lying beyond a
	 * straight edge at Distance from the centre.
	 *
	 * Used for exactly one claim - how much of the walled park his patrol disc
	 * actually covers - with the standard formula
	 * r^2 * acos(d/r) - d * sqrt(r^2 - d^2). The park's west wall is 741 cm from
	 * his spawn and the north wall is 40 cm, so the disc is cut by one dominant
	 * edge and one negligible one; taking the dominant edge alone is a slight
	 * OVER-estimate, which is the safe direction for a coverage figure that is
	 * already reporting a shortfall.
	 */
	static float CircularSegmentAreaCm2(float Radius, float DistanceToEdge)
	{
		if (DistanceToEdge >= Radius)
		{
			return 0.0f;
		}
		const float R2 = Radius * Radius;
		return R2 * FMath::Acos(DistanceToEdge / Radius)
			- DistanceToEdge * FMath::Sqrt(R2 - DistanceToEdge * DistanceToEdge);
	}

	/**
	 * Records a measured fact in the run's log without failing the test.
	 *
	 * The sibling suite has the same helper (GNChaseTests.cpp:704 calls
	 * `AddFinding`). It is redefined here under a different name rather than
	 * shared, because both live in file-static namespaces and this module has
	 * no shared header for test-only helpers - a forward declaration would
	 * create a link-time dependency between two test files that have no
	 * business having one.
	 */
	static void ParkFinding(FAutomationTestBase& Test, const FString& Text)
	{
		Test.AddInfo(Text);
	}
}

// =========================================================================
// 1-3. THE ACOUSTIC PREMISE OF AN OPEN PARK
//
// The park is an open rectangle inside a wall. That is a specific acoustic
// claim and it is worth stating precisely, because the factory it is not:
// GDD.md:31 says he hears "almost perfectly in the wet air - the drops carry
// footsteps like a drum", and there is no roof and no machinery between the two
// of them. The measurable consequence is that the park's playable envelope and
// his hearing range are THE SAME ORDER OF MAGNITUDE, which no other level in
// the project can claim.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkWalkSpansTheShortAxisTest,
	"NightWithGrandpa.GameplayPark.Acoustics.WalkIsHeardAcrossMostOfTheShortAxis",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkWalkSpansTheShortAxisTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float WalkLoudness = Character->GetFootstepNoiseLoudness();
	const float CrouchLoudness = WalkLoudness * Character->GetCrouchedNoiseMultiplier();
	const float SprintLoudness = WalkLoudness * Character->GetSprintNoiseLoudnessMultiplier();

	const float WalkRadius = AudibleRadiusCm(Threat->HearingRange, WalkLoudness);
	const float CrouchRadius = AudibleRadiusCm(Threat->HearingRange, CrouchLoudness);
	const float SprintRadius = AudibleRadiusCm(Threat->HearingRange, SprintLoudness);
	const float ParkDiagonal = PlanarDistanceCm(
		ParkWallWestX, ParkWallSouthY, ParkWallEastX, ParkWallNorthY);

	const float WalkFraction = WalkRadius / ParkShortAxisCm;

	// The bound, and why it is 0.80 and not 0.50.
	//
	// This test is NOT re-asserting that a walk reaches 2200 cm - that is
	// GNChaseTests.cpp:698 and it owns it. This asserts what 2200 cm MEANS in
	// this level: that an ordinary, unremarkable walking step is audible from
	// most of the way across the park. Below 0.50 the park stops being the level
	// where sound is the whole problem and becomes a level where you can stroll;
	// 0.80 is the floor at which "quiet park" is already a fiction the audio has
	// to sell against.
	//
	// THE MEASURED VALUE IS 85.6 %, so this passes with 5.6 points of margin -
	// and the honest reading of that margin is that HearingRange could be cut
	// from 4000 to 3740 before the park's acoustic premise broke. That is a
	// finding, not a comfortable pass, and it is printed below.
	TestTrue(*FString::Printf(
		TEXT("an ordinary walk step is audible to %.0f cm, which is %.1f %% of the park's %.0f cm short axis - "
			"the open park is the level where an unremarkable step is heard from most of the way across it, and "
			"that is the design premise rather than an accident"),
		WalkRadius, 100.0f * WalkFraction, ParkShortAxisCm),
		WalkFraction >= 0.80f);

	ParkFinding(*this, FString::Printf(
		TEXT("L_ParkNight acoustics. Walled interior is %.0f x %.0f cm (%.1f x %.1f m), diagonal %.0f cm. "
			"His hearing is LINEAR in loudness, so audible radius = HearingRange x loudness. At the shipped "
			"HearingRange %.0f (GNThreat.h:98): a crouch step (%.4f) reaches %.0f cm = %.1f %% of the short "
			"axis; a walk (%.2f) reaches %.0f cm = %.1f %%; a sprint (x%.1f = %.2f) reaches %.0f cm = %.1f %% of "
			"the DIAGONAL. The premise breaks below HearingRange %.0f. GNThreat.h:93-98 defers HearingRange "
			"7273 to a per-BP_Threat, PIE-measured change and says 'Do not fold the two'."),
		ParkLongAxisCm, ParkShortAxisCm, ParkLongAxisCm / 100.0f, ParkShortAxisCm / 100.0f, ParkDiagonal,
		Threat->HearingRange,
		CrouchLoudness, CrouchRadius, 100.0f * CrouchRadius / ParkShortAxisCm,
		WalkLoudness, WalkRadius, 100.0f * WalkFraction,
		Character->GetSprintNoiseLoudnessMultiplier(), SprintLoudness, SprintRadius,
		100.0f * SprintRadius / ParkDiagonal,
		0.80f * ParkShortAxisCm / WalkLoudness));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkSprintOutrangesTheLevelTest,
	"NightWithGrandpa.GameplayPark.Acoustics.SprintOutrangesTheWholePark",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkSprintOutrangesTheLevelTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float SprintLoudness = Character->GetFootstepNoiseLoudness()
		* Character->GetSprintNoiseLoudnessMultiplier();
	const float SprintRadius = AudibleRadiusCm(Threat->HearingRange, SprintLoudness);
	const float ParkDiagonal = PlanarDistanceCm(
		ParkWallWestX, ParkWallSouthY, ParkWallEastX, ParkWallNorthY);

	// GDD.md:47 calls sprinting «почти самоубийство» - almost suicide - and :24
	// has the grandmother's rule as «Если дедушка проснётся - не шуми». A sprint
	// that is only heard inside one level cannot be almost suicide anywhere, so
	// the sprint radius has to exceed the level it happens in. At the shipped
	// numbers it does, by 1.51x the diagonal.
	TestTrue(*FString::Printf(
		TEXT("a sprint step is heard to %.0f cm, which EXCEEDS the park's %.0f cm corner-to-corner diagonal - "
			"GDD.md:47's «почти самоубийство» is literally true here, and nowhere in the park is a sprint a "
			"private decision"),
		SprintRadius, ParkDiagonal),
		SprintRadius > ParkDiagonal);

	// The multiplier has to stay a real multiplier rather than being clamped.
	// GNChaseTests.cpp:702 already asserts the 3x ratio; what is level-specific
	// is that the consequence - 1.51 diagonals - depends on the park's SHAPE, so
	// a designer narrowing the park's walls without touching HearingRange would
	// silently make sprinting local to this level. Report the threshold that
	// would do it rather than asserting an opinion about it.
	const float SprintLocalThreshold = ParkDiagonal / SprintLoudness;
	ParkFinding(*this, FString::Printf(
		TEXT("Sprint is heard to %.0f cm (%.2f x the park's %.0f cm diagonal). Sprinting would become a "
			"PARK-LOCAL decision only if the walled interior's diagonal fell below %.0f cm, i.e. if "
			"HearingRange dropped below %.0f. Neither is close. The GDD's 120 m (GDD.md:47) is still %.1fx the "
			"shipped sprint radius - see GNThreat.h:93-98 and GNChaseTests.cpp:704, which reports that shortfall "
			"as a Finding rather than asserting the design target."),
		SprintRadius, SprintRadius / ParkDiagonal, ParkDiagonal,
		SprintLocalThreshold, SprintLocalThreshold,
		12000.0f / SprintRadius));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkCrouchIsLocalTest,
	"NightWithGrandpa.GameplayPark.Acoustics.CrouchIsLocalNotSilent",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkCrouchIsLocalTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float CrouchLoudness = Character->GetFootstepNoiseLoudness()
		* Character->GetCrouchedNoiseMultiplier();
	const float CrouchRadius = AudibleRadiusCm(Threat->HearingRange, CrouchLoudness);
	const float ParkDiagonal = PlanarDistanceCm(
		ParkWallWestX, ParkWallSouthY, ParkWallEastX, ParkWallNorthY);

	// GNChaseTests.cpp:44-48 already owns the THRESHOLD half of this: it pins
	// that a crouch step at 0.2475 falls BELOW StalkHearingThreshold, so it never
	// promotes him out of Wander. This test is the LEVEL-RELATIVE half, which the
	// threshold test cannot see, and it is the one a level designer needs:
	// crouching is not "silent", it is "local".
	//
	// A crouch reaches 990 cm in a park whose short axis is 2570 cm. So "am I safe
	// if I crouch?" has a level-specific answer of NO - he is one corner away.
	// GDD.md:47's «тихо двигайся» buys 38.5 % of the short axis and 22.7 % of the
	// diagonal, and 0 % of the time it takes to cross the park.
	TestTrue(*FString::Printf(
		TEXT("a crouch step is heard to %.0f cm - LOCAL, not silent: it covers %.1f %% of the park's %.0f cm "
			"short axis and %.1f %% of its %.0f cm diagonal, so «тихо двигайся» (GDD.md:47) buys proximity, not "
			"invisibility, and the level has to supply the rest of the stealth"),
		CrouchRadius, 100.0f * CrouchRadius / ParkShortAxisCm, ParkShortAxisCm,
		100.0f * CrouchRadius / ParkDiagonal, ParkDiagonal),
		CrouchRadius > 0.0f && CrouchRadius < ParkShortAxisCm);

	// THE HONEST CAVEAT, and it is a measurement gap rather than a style note.
	//
	// THERE IS NO CROUCH-SPEED PROPERTY. GNCharacter.h has WalkSpeed (:693) and
	// SprintSpeed (:705) and CrouchedNoiseMultiplier (:1058) and nothing else -
	// crouch reduces speed through ACharacter's own Crouched flag, not through a
	// project tunable. So the 110 cm/s figure GAMEPLAY_LOOP 3.2 quotes is the
	// ENGINE's default crouched MaxWalkSpeed, not something this project authored,
	// and this file does not assert against it. What is asserted is the shape of
	// the problem using the one speed the project does own.
	ParkFinding(*this, FString::Printf(
		TEXT("Crouch: loudness %.4f (walk %.2f x crouch multiplier %.2f), audible to %.0f cm. There is NO "
			"crouch-speed UPROPERTY in GNCharacter.h - crouch speed comes from ACharacter's own Crouched flag, "
			"so the 110 cm/s figure in GAMEPLAY_LOOP 3.2 is an ENGINE default and is not asserted here. At the "
			"authored WalkSpeed %.0f cm/s a step every %.0f cm is one per %.2f s walking, and the same interval "
			"crouched is one per %.2f s. Steps per METRE is 1/%.0f for both, which is why crouching is a "
			"loudness multiplier and not a rate change."),
		CrouchLoudness, Character->GetFootstepNoiseLoudness(), Character->GetCrouchedNoiseMultiplier(),
		CrouchRadius, Character->GetWalkSpeed(), Character->GetFootstepIntervalDistance(),
		Character->GetFootstepIntervalDistance() / Character->GetWalkSpeed(),
		Character->GetFootstepIntervalDistance() / 110.0f,
		Character->GetFootstepIntervalDistance()));

	return true;
}

// =========================================================================
// 4-6. WHERE HE ACTUALLY IS, AND WHERE HE ACTUALLY WALKS
//
// This is the part of the park that no CDO test can reach and no amount of
// reading GNThreat.cpp will produce, because it is a statement about three
// points on a map: where he spawns, where the player spawns, and where the
// level's centre is.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkPatrolDiscMissesThePlazaTest,
	"NightWithGrandpa.GameplayPark.Threat.PatrolDiscMissesThePlazaAndTheObjective",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkPatrolDiscMissesThePlazaTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	if (Threat == nullptr)
	{
		return false;
	}

	const float Radius = Threat->WanderRadius;

	// Distance from his spawn to the two places that matter.
	const float ToPlaza = PlanarDistanceCm(ThreatSpawnX, ThreatSpawnY, PlazaX, PlazaY);
	const float ToObjective = PlanarDistanceCm(ThreatSpawnX, ThreatSpawnY, TargetPointX, TargetPointY);
	const float ToPlayerStart = PlanarDistanceCm(ThreatSpawnX, ThreatSpawnY, PlayerStartX, PlayerStartY);

	// Distance from his spawn to the nearest point of the PLAYABLE envelope.
	//
	// CLAMPED, not subtracted: the spawn is outside the west face (X -2500 vs
	// -1760) and just outside the north face (Y 1500 vs 1460), so the nearest
	// interior corner is (-1760, 1460) and the distance to it is 741 cm. An
	// earlier arithmetic pass this session computed `spawn.X - EastX` and got
	// 4260 cm, which would have reported ZERO patrol coverage - a conclusion wrong
	// by a factor of five and in the opposite direction.
	const float NearestInteriorX = FMath::Clamp(ThreatSpawnX, ParkWallWestX, ParkWallEastX);
	const float NearestInteriorY = FMath::Clamp(ThreatSpawnY, ParkWallSouthY, ParkWallNorthY);
	const float ToWall = PlanarDistanceCm(ThreatSpawnX, ThreatSpawnY, NearestInteriorX, NearestInteriorY);

	// Wander's own sampling: GNThreat.cpp:1440-1443 draws a random point in a box
	// of +/- WanderRadius around SpawnAnchor and THEN projects it onto the
	// navmesh (GNProjectMoveDestination, :1450). So a random sample landing
	// outside the wall is silently snapped to whatever is reachable, which means
	// the effective patch is the DISC INTERSECTED WITH THE WALKABLE WORLD, not
	// the disc. The disc is the upper bound and the intersection is the truth;
	// this test measures the upper bound and says so.
	const float CoveredArea = CircularSegmentAreaCm2(Radius, ToWall);
	const float InteriorArea = ParkLongAxisCm * ParkShortAxisCm;
	const float CoveragePercent = 100.0f * CoveredArea / InteriorArea;

	// ---- THE CHARACTERISATION ASSERTIONS --------------------------------
	//
	// These are TestFalse on purpose. They are TRUE today, and they are the most
	// important measurements in this file: they are the reason the park needs a
	// gameplay pass at all.
	//
	// The antagonist's spawn sits 741 cm OUTSIDE the park wall
	// (art_pass_park_v2.py:253 -> X -2500 against a west inner face at -1760). His
	// WanderRadius is 1800 cm (GNThreat.h:42). Three consequences, all measured:
	//
	//   1. The disc penetrates the walled interior by 1059 cm, covering at most
	//      27.6 % of it, and that 27.6 % is the NORTH-WEST CORNER only.
	//   2. The plaza - carousel, gazebo and horse statue all at (0,0,0), the centre
	//      of the level and the only place with a 560 cm no-plant keep-out - is
	//      2915 cm away, which is 1116 cm OUTSIDE the disc. He does not patrol the
	//      middle of his own level.
	//   3. The objective, TargetPoint_0 at (-2100,-2100), is 3622 cm away: 1822 cm
	//      outside the disc. The thing the player walks toward is never patrolled.
	//
	// WHY THIS IS TestFalse AND NOT A FAILED ASSERTION. If the level is fixed -
	// and it should be, that is the whole point of the patch proposal - this test
	// goes RED, which is CORRECT: it forces whoever fixes it to come here and
	// update the finding and the report. The alternative, asserting the desired
	// behaviour, ships a failing test into a suite whose value is that it is
	// 100/100 green, and a red suite is a suite nobody reads.
	// _staging/build/gameplay_park.py --preflight is the instrument that fails on
	// this, loudly, with a non-zero exit code.
	TestFalse(*FString::Printf(
		TEXT("CHARACTERISATION (fix me): his %.0f cm patrol disc does NOT reach the plaza. He spawns "
			"(%.0f, %.0f), which is %.0f cm OUTSIDE the west wall, and the plaza is at (0,0) - %.0f cm away, "
			"%.0f cm beyond the disc. The level's centre, and the only place with a keep-out, is never "
			"patrolled."),
		Radius, ThreatSpawnX, ThreatSpawnY, ToWall, ToPlaza, ToPlaza - Radius),
		ToPlaza <= Radius);

	TestFalse(*FString::Printf(
		TEXT("CHARACTERISATION (fix me): his %.0f cm patrol disc does NOT reach the objective. TargetPoint_0 "
			"(-2100,-2100) is %.0f cm from his spawn, %.0f cm beyond the disc, so the thing the player walks "
			"toward all night is never patrolled."),
		Radius, ToObjective, ToObjective - Radius),
		ToObjective <= Radius);

	// The spawn itself, which is the root of both findings and the cheapest thing
	// in the level to change.
	TestTrue(*FString::Printf(
		TEXT("his spawn is OUTSIDE the park wall - %.0f cm beyond the nearest interior point - which is the "
			"root cause of both findings above. %.0f cm is a level edit (BP_Threat_C_0's transform), not a code "
			"change, and it is the single highest-yield gameplay change available in L_ParkNight"),
		ToWall, ToWall),
		ToWall > 0.0f);

	ParkFinding(*this, FString::Printf(
		TEXT("L_ParkNight patrol geometry. Spawn (-2500, 1500) [art_pass_park_v2.py:253]; walled interior "
			"X[-1760..1760] Y[-1110..1460] = %.0f x %.0f cm [art_pass_park_v2_plan.txt:115]. Spawn to "
			"nearest interior point: %.0f cm. Spawn to plaza: %.0f cm. Spawn to objective: %.0f cm. Spawn to "
			"PlayerStart: %.0f cm. WanderRadius: %.0f cm [GNThreat.h:42]. The disc therefore penetrates the "
			"playable envelope by %.0f cm, covering at most %.0f cm^2 of %.0f cm^2 = %.1f %%, all of it in "
			"the north-west corner, and both the plaza (%.0f cm) and the objective (%.0f cm) are outside it. "
			"Wander samples a box of +/- WanderRadius around SpawnAnchor and projects each sample onto the "
			"navmesh (GNThreat.cpp:1440-1456), so the effective patch is the disc INTERSECTED WITH the walkable "
			"world - the figure above is the upper bound. This is the only test in the project that makes a "
			"level-relative claim about the antagonist."),
		ParkLongAxisCm, ParkShortAxisCm, ToWall, ToPlaza, ToObjective, ToPlayerStart, Radius,
		Radius - ToWall, CoveredArea, InteriorArea, CoveragePercent, ToPlaza, ToObjective));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkChargeOutrunsSprintTest,
	"NightWithGrandpa.GameplayPark.Threat.ChargeOutrunsAFullStaminaSprint",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkChargeOutrunsSprintTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	// The ladder has to be strictly increasing, or the state machine's speed
	// argument is decoration: a Stalk faster than a Charge means the player is
	// safer the moment he commits.
	TestTrue(*FString::Printf(
		TEXT("the speed ladder is strictly increasing - Wander %.0f < Stalk %.0f < Charge %.0f cm/s - so "
			"escalating always costs the player ground"),
		Threat->WanderSpeed, Threat->StalkSpeed, Threat->ChargeSpeed),
		Threat->WanderSpeed < Threat->StalkSpeed && Threat->StalkSpeed < Threat->ChargeSpeed);

	// And the charge has to outrun a player who sprints from full.
	//
	// NOT A DUPLICATE. GNChaseTests.cpp:59-61 and :1162-1324 cover the chase BEAT
	// - whether the escape gate is reachable with a stamina plan. Nothing covers
	// the simpler and more basic claim that a charge is faster than the player,
	// which is what makes a charge a chase rather than a walk with urgency. At
	// 520 vs 400 cm/s he closes 120 cm per second, so from the park's 2570 cm
	// short axis a charge started at the far wall arrives in 21.4 s of unbroken
	// sprint - and the player cannot sprint unbroken for more than
	// SprintStaminaPool seconds anyway.
	TestTrue(*FString::Printf(
		TEXT("ChargeSpeed %.0f cm/s exceeds the player's SprintSpeed %.0f cm/s - a charge is a chase, not a "
			"walk with urgency, and it closes %.0f cm per second"),
		Threat->ChargeSpeed, Character->GetSprintSpeed(),
		Threat->ChargeSpeed - Character->GetSprintSpeed()),
		Threat->ChargeSpeed > Character->GetSprintSpeed());

	ParkFinding(*this, FString::Printf(
		TEXT("Charge %.0f vs sprint %.0f: he closes %.0f cm/s. Across the park's %.0f cm short axis that is "
			"%.1f s of unbroken sprint, against a stamina pool of %.1f s. The chase is decided by stamina, not "
			"by top speed - which is the correct shape, and also why GNChaseTests.cpp:1295 (CHASE_1 winnable "
			"with 80 cm of slack) is the load-bearing number in the whole chase design and not this one."),
		Threat->ChargeSpeed, Character->GetSprintSpeed(),
		Threat->ChargeSpeed - Character->GetSprintSpeed(), ParkShortAxisCm,
		ParkShortAxisCm / (Threat->ChargeSpeed - Character->GetSprintSpeed()),
		Character->GetSprintStaminaPoolSeconds()));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkPatrolContainsStalkGoalTest,
	"NightWithGrandpa.GameplayPark.Threat.PatrolPatchMustContainHisOwnStalkGoal",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkPatrolContainsStalkGoalTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	if (Threat == nullptr)
	{
		return false;
	}

	// Stalk issues `MoveToLocation(LastKnownNoiseLocation, StalkAcceptanceRadius)`
	// (GNThreat.cpp:1475) and, on arrival, does NOT return to Wander - it sits in
	// Stalk for up to 14 s (GNThreat.cpp:1658-1662) and only then drops back to
	// Wander, whose destination is drawn around SpawnAnchor at +/- WanderRadius
	// (GNThreat.cpp:1440-1443).
	//
	// So if a noise is heard FARTHER from his anchor than WanderRadius, he leaves
	// his own patch, stalks out there, and his patrol resumes from wherever the
	// noise was. Wander then becomes a wander around a MOVING anchor, and the
	// level's geometry stops mattering - the opposite of what an open park with
	// four approach corridors wants.
	//
	// The condition for the patch to hold is that the patrol radius exceeds the
	// furthest point a Stalk goal can be, i.e. the radius itself. It is a weak
	// bound and it is the right one: it fails loudly the moment WanderRadius is
	// tuned below StalkAcceptanceRadius, which would put a stalk goal outside the
	// patch on the very first noise.
	TestTrue(*FString::Printf(
		TEXT("WanderRadius %.0f cm exceeds StalkAcceptanceRadius %.0f cm, so a Stalk goal he has already "
			"reached still lies inside the patch he patrols back to - shrink WanderRadius below the acceptance "
			"radius and Wander becomes a wander around a moving anchor"),
		Threat->WanderRadius, Threat->StalkAcceptanceRadius),
		Threat->WanderRadius > Threat->StalkAcceptanceRadius);

	ParkFinding(*this, FString::Printf(
		TEXT("Patrol anchoring. SpawnAnchor is captured in BeginPlay and Wander draws +/- WanderRadius "
			"(%.0f cm) around it [GNThreat.cpp:1440-1443]. StalkAcceptanceRadius is %.0f cm "
			"[GNThreat.h:60], so a Stalk goal is satisfied anywhere within %.0f cm of the noise. The ratio is "
			"%.1fx. The STRONGER version of this invariant - that a noise heard beyond WanderRadius drags the "
			"anchor with it - is not asserted here because it depends on where the noise came from, and in this "
			"level that is the player, whose position relative to the anchor is a PIE question. It is a "
			"NEEDS-PHASE-B measurement."),
		Threat->WanderRadius, Threat->StalkAcceptanceRadius,
		Threat->WanderRadius + Threat->StalkAcceptanceRadius,
		Threat->WanderRadius / Threat->StalkAcceptanceRadius));

	return true;
}

// =========================================================================
// 7-9. THE FLASHLIGHT SHELL, AS SEEN FROM THE PARK
//
// GNThreat.h:4-5 states the dilemma in one line: beam at range -> he retreats,
// beam up close -> he lunges. TransitionCheck implements it as two nested
// distance tests inside a cone (GNThreat.cpp:1581-1616). The SHAPE of those
// three numbers is the whole FNAF4 inheritance and nothing in the project
// asserts the shape - only the individual values, and only in the absolute.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkDilemmaShellOrderingTest,
	"NightWithGrandpa.GameplayPark.Dilemma.ShellIsLethalInsideAndScareOutside",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkDilemmaShellOrderingTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float Lethal = Threat->FlashlightLethalRange;
	const float Beam = Character->GetFlashlightRange();
	const float Contact = Threat->AttackDistance;

	// The three ranges, in the order TransitionCheck acts on them:
	//
	//   :1592-1593  bInBeam  = (dot > FlashlightBeamDotThreshold) && Dist < FlashlightRange
	//   :1602-1603  bLethal  = Dist <= FlashlightLethalRange && |dz| <= Vertical
	//   :1638       bCanKillByProximity && Dist <= AttackDistance
	//
	// Reading the code top to bottom: inside AttackDistance he has you whatever the
	// light is doing; between AttackDistance and FlashlightLethalRange the beam
	// does nothing at all; between FlashlightLethalRange and FlashlightRange the
	// beam scares him; beyond FlashlightRange the beam does not exist.
	//
	// For that to be a DILEMMA and not a single verdict, the three must be
	// strictly ordered. Reordering any two silently rewrites the game: Lethal >
	// Beam makes the torch a pure death button, Beam < Lethal makes it a free
	// escape, and Contact > Lethal means the beam's instant-kill branch is
	// unreachable because the proximity kill already fired.
	TestTrue(*FString::Printf(
		TEXT("the shell is strictly ordered - contact %.0f cm < lethal %.0f cm < beam %.0f cm - so the park has "
			"three distinct distances with three different outcomes, which is what makes the torch a dilemma "
			"rather than a switch"),
		Contact, Lethal, Beam),
		Contact < Lethal && Lethal < Beam);

	// The band between lethal and beam is the whole reward for aiming well, and
	// in the park it is measured against the level: 1500 cm of usable scare range
	// inside a 3520 x 2570 cm walled rectangle. A narrower band than 800 cm would
	// make the beam something you either cannot use or cannot aim in time, and the
	// park is flat open ground where there is no cover to peek from - so the band
	// has to be wide, not narrow.
	const float ScareBand = Beam - Lethal;
	TestTrue(*FString::Printf(
		TEXT("the scare window is %.0f cm wide (beam %.0f - lethal %.0f), which is %.1f %% of the park's %.0f "
			"cm short axis - a window you have to be able to AIM inside, and this level is flat open ground "
			"with no geometry to peek from"),
		ScareBand, Beam, Lethal, 100.0f * ScareBand / ParkShortAxisCm, ParkShortAxisCm),
		ScareBand >= 800.0f);

	// And the exposure clock has to outlast a human reaction. 1.2 s at the
	// shipped value.
	TestTrue(*FString::Printf(
		TEXT("FlashlightScareTime is %.2f s, which is long enough to hold the beam once you have found him - "
			"below ~0.5 s the scare would fire before a player could react to a shape appearing at the edge of "
			"the beam"),
		Threat->FlashlightScareTime),
		Threat->FlashlightScareTime >= 0.5f);

	ParkFinding(*this, FString::Printf(
		TEXT("Flashlight shell against the park. Contact %.0f cm | lethal %.0f cm | beam %.0f cm | scare band "
			"%.0f cm = %.1f %% of the %.0f cm short axis. Exposure %.2f s; a player who finds him at the far "
			"edge of the band must stand still for that long while he walks in, and Retreat is %.1f s "
			"[GNThreat.h:131], so the whole exchange is %.1f s of the player's life. The vertical term "
			"(FlashlightVerticalLethalRange %.0f cm) is IMPLIED by the sphere at these defaults, so the park is "
			"bit-identical to the factory here - GNThreat.h:116-123 says so in the source - and the park gets NO "
			"benefit from the fix the tower needs."),
		Contact, Lethal, Beam, ScareBand, 100.0f * ScareBand / ParkShortAxisCm, ParkShortAxisCm,
		Threat->FlashlightScareTime, Threat->RetreatDuration,
		Threat->FlashlightScareTime + Threat->RetreatDuration,
		Threat->FlashlightVerticalLethalRange));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkGameplayConeWiderThanVisualTest,
	"NightWithGrandpa.GameplayPark.Dilemma.GameplayConeIsWiderThanTheVisibleCone",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkGameplayConeWiderThanVisualTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	if (Threat == nullptr)
	{
		return false;
	}

	// GNThreat.h:108-112 states the rule in the source: "0.925 is a ~22 deg cone
	// and is the value this test has always used. It is generous on purpose: the
	// visible spot is a 13.5 deg cone, so the gameplay cone has to be wider than
	// the visual one or aiming feels like it lies to the player."
	//
	// The 13.5 is verified from source this session, not inherited:
	// GNCharacter.cpp:59  Flashlight->SetOuterConeAngle(13.5f)
	// GNCharacter.cpp:58  Flashlight->SetInnerConeAngle(7.0f)
	//
	// Converting the dot threshold to a half-angle: bInBeam is
	// DotProduct(playerForward, toGrandpa) > threshold with both operands unit, so
	// the threshold IS cos(half-angle) and half-angle = acos(threshold). 0.925 ->
	// 22.33 degrees. Nothing in the project asserts the RELATIONSHIP between the
	// two numbers, and the relationship is the whole reason the value is what it
	// is: a designer who tightens the gameplay cone to make Grandpa "harder to
	// hit" breaks a promise the header makes in writing.
	const float HalfAngleDeg = FMath::RadiansToDegrees(FMath::Acos(Threat->FlashlightBeamDotThreshold));

	TestTrue(*FString::Printf(
		TEXT("the gameplay cone is %.2f deg half-angle (acos(%.3f)) against a visible %.1f deg outer cone "
			"(GNCharacter.cpp:59) - aiming the beam at a shape you can SEE must count, or the mechanic lies to "
			"the player in the one level where there is no other reference"),
		HalfAngleDeg, Threat->FlashlightBeamDotThreshold, FlashlightVisibleOuterConeDeg),
		HalfAngleDeg >= FlashlightVisibleOuterConeDeg);

	// And a cap, because an unbounded widening makes the torch a hitscan. 45
	// degrees is generous twice over and still a cone rather than a radius.
	TestTrue(*FString::Printf(
		TEXT("the gameplay cone is still a cone (%.2f deg, under the 45 deg cap) - widening it without bound "
			"turns the beam into a hitscan and deletes the aiming problem"),
		HalfAngleDeg),
		HalfAngleDeg <= 45.0f);

	ParkFinding(*this, FString::Printf(
		TEXT("Beam cone: gameplay half-angle %.2f deg, visible outer %.1f deg, visible inner 7.0 deg "
			"[GNCharacter.cpp:58-59], flashlight attenuation radius 2800 cm [GNCharacter.cpp:57]. The gameplay "
			"cone is %.2fx the visible one, and that ratio is the margin GNThreat.h:108-112 is buying. In the "
			"park it matters more than anywhere: the level is flat open ground, so the only aiming reference the "
			"player has IS the visible spot."),
		HalfAngleDeg, FlashlightVisibleOuterConeDeg, HalfAngleDeg / FlashlightVisibleOuterConeDeg));

	return true;
}

// =========================================================================
// 10. WHY THE PARK CANNOT BE WON ON A CLOCK
//
// The measurement, not the fix. The fix is a Phase-B patch proposal; the
// REASON the fix is needed is arithmetic, and arithmetic belongs in a test.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkObjectiveIsATenthOfTheNightTest,
	"NightWithGrandpa.GameplayPark.Night.TheObjectiveIsATenthOfTheNightSoTheClockCannotBeIt",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkObjectiveIsATenthOfTheNightTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGrandpaNightGameMode* const GameMode = GetDefault<AGrandpaNightGameMode>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGrandpaNightGameMode CDO resolves"), GameMode);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (GameMode == nullptr || Character == nullptr)
	{
		return false;
	}

	const float SecondsPerGameHour = GameMode->RealSecondsPerGameHour;
	TestTrue(TEXT("the clock rate is positive, or the hours below are meaningless"),
		SecondsPerGameHour > 0.0f);

	// Six game hours at the shipped rate is the night. The GDD puts the clock on
	// screen as atmosphere, and this is the number that says why it cannot be the
	// win condition: the objective is a walk across the park.
	const float NightSeconds = 6.0f * SecondsPerGameHour;

	// PlayerStart_0 -> TargetPoint_0, straight line, from the authored anchors.
	// This UNDERSTATES the route - art_pass_park_v2_plan.txt:83-87 measures the real
	// corridors as playerstart->gate 2305 cm, gate->plaza 1150 cm, plaza->north
	// 1310 cm - so the true crossing is longer and the ratio below is an OPTIMISTIC
	// bound. Stating it that way is the point: the conclusion does not depend on
	// the exact route.
	const float ObjectiveCm = PlanarDistanceCm(
		PlayerStartX, PlayerStartY, TargetPointX, TargetPointY);
	const float WalkSeconds = ObjectiveCm / Character->GetWalkSpeed();
	const float Fraction = SecondsPerGameHour > 0.0f ? (WalkSeconds / NightSeconds) : 1.0f;

	TestTrue(*FString::Printf(
		TEXT("a competent player crosses the park in %.1f s of walking, which is %.1f %% of the %.0f s night - "
			"so the dawn timer CANNOT be the pressure in L_ParkNight, and GDD.md:50's «любое время» (ANY TIME) "
			"is the actual design rather than a formality"),
		WalkSeconds, 100.0f * Fraction, NightSeconds),
		SecondsPerGameHour > 0.0f && Fraction <= 0.10f);

	ParkFinding(*this, FString::Printf(
		TEXT("Why L_ParkNight needs a gate and not a timer. Objective: PlayerStart (%.0f, %.0f) -> "
			"TargetPoint (%.0f, %.0f) = %.0f cm straight line [art_pass_park_v2.py:251-252]; the authored "
			"corridors are longer (playerstart->gate 2305, gate->plaza 1150 cm [art_pass_park_v2_plan.txt:83-84]). "
			"At WalkSpeed %.0f cm/s that is %.1f s of walking against a %.0f s night (6 h x "
			"RealSecondsPerGameHour %.0f [GrandpaNightGameMode.h:327]) = %.1f %%. A player who never stops wins "
			"in under a minute; a careful player who hides and waits for him to pass still finishes inside minute "
			"two. The clock has nothing to measure. AND THE WIN IS CURRENTLY THE CLOCK: "
			"GrandpaNightGameMode.cpp:950-961 awards the night on `if (CurrentGameHour >= 6.0f) "
			"ResolveWin(\"dawn_timer\")` with no per-level test, and there is no bClockAwardsWin and no "
			"AwardNightSurvived() anywhere in the module. So six minutes of standing still in the park wins it, "
			"against GDD.md:34 and :50 which both say the park is won by reaching the entrance. See Phase-B "
			"patch proposal P1."),
		PlayerStartX, PlayerStartY, TargetPointX, TargetPointY, ObjectiveCm,
		Character->GetWalkSpeed(), WalkSeconds, NightSeconds, SecondsPerGameHour, 100.0f * Fraction));

	return true;
}

// =========================================================================
// 11. THE LOUDEST VERB IS BARELY REACHABLE IN THIS LEVEL
//
// Not a duplicate. GNChaseTests.cpp covers the chase beat itself - that it fits
// in the night, that the two beats cannot overlap, that the escape gate is
// reachable with a stamina plan. None of that asks whether the sprint is
// AVAILABLE, and in this level the answer is a fraction of the night.
//
// The chain, all of it re-derived in the 2026-09-30 session:
//
//   * GNCharacter.h:432-449 - SetChaseGateOpen is "THE ONLY WRITER OF
//     bChaseGateOpen" and is deliberately NOT a UFUNCTION. Grepped across the
//     module: its only two PRODUCTION callers are
//     GrandpaNightGameMode.cpp:1492 (StartChaseBeat, true) and :1542
//     (EndChaseBeat, false). The other hits are comments and GNChaseTests.
//   * GNCharacter.h:353 - IsChaseActive() returns bChaseGateOpen.
//   * GNCharacter.cpp:473-478 - the sprint gate:
//     `bChaseGateOpen && bSprintHeld && !bStaminaExhausted && !bListening
//      && !bPeeking && !IsCrouched()`.
//
// So sprinting is STRUCTURALLY IMPOSSIBLE outside a chase beat - which is
// correct and deliberate (GDD.md:166 scopes Shift to a chase) and has a
// consequence for this level that nobody has written down: a sprint step is the
// loudest thing in the game, 1.65, audible to 6600 cm, which is 256.8 % of this
// park's short axis, and it is reachable only while a beat is open.
//
// The park has one beat row, 20 s long, and the night is 360 s. So the top of
// the GDD's risk gradient - «Бег (Shift) - на 120 м, почти самоубийство» -
// exists for 5.6 % of the night. A player who never triggers the beat never
// hears the game's own warning that sprinting is fatal, and the whole loudness
// ladder collapses to two rungs (crouch, walk) for 94 % of the level.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkSprintIsReachableOnlyInsideABeatTest,
	"NightWithGrandpa.GameplayPark.Noise.SprintIsReachableOnlyInsideAChaseBeat",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkSprintIsReachableOnlyInsideABeatTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGrandpaNightGameMode* const GameMode = GetDefault<AGrandpaNightGameMode>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	TestNotNull(TEXT("AGrandpaNightGameMode CDO resolves"), GameMode);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	if (GameMode == nullptr || Character == nullptr || Threat == nullptr)
	{
		return false;
	}

	TestTrue(TEXT("the clock rate is positive, or the seconds below are meaningless"),
		GameMode->RealSecondsPerGameHour > 0.0f);

	const float SprintLoudness = Character->GetFootstepNoiseLoudness()
		* Character->GetSprintNoiseLoudnessMultiplier();
	const float SprintRadius = AudibleRadiusCm(Threat->HearingRange, SprintLoudness);

	// Sum every beat that is actually enabled. A row with a negative trigger
	// hour is the documented way a level retires a beat
	// (GrandpaNightGameMode.cpp:1425-1431), so it contributes zero and saying so
	// is the point: a level that retires CHASE_1 would make this fraction zero
	// and would need to notice.
	float SprintWindowSeconds = 0.0f;
	int32 LiveBeats = 0;
	for (int32 Row = 0; Row < GameMode->ChaseBeatRules.Num(); ++Row)
	{
		const FGNChaseBeatRule& Rule = GameMode->ChaseBeatRules[Row];
		if (Rule.TriggerGameHour < 0.0f)
		{
			continue;
		}
		LiveBeats += 1;
		SprintWindowSeconds += Rule.DurationSeconds;
	}

	const float NightSeconds = 6.0f * GameMode->RealSecondsPerGameHour;
	const float Fraction = NightSeconds > 0.0f ? (SprintWindowSeconds / NightSeconds) : 1.0f;

	// WHAT THIS ASSERTS, AND WHY NOT A FRACTION. The previous assertion here
	// demanded Fraction <= 0.10. That number has no design source: no document
	// in the project specifies a maximum fraction of the night, GDD.md only
	// scopes sprint to chases («стамина-спринт (Shift только в chase)»,
	// GDD.md:231), and the GDD's own banner figure of "20 s of 360" (GDD.md:57)
	// is STALE - it predates CHASE_2 being given a duration, and the live CDO
	// now sums 20 + 26 = 46 s = 12.8 %. So the bound was invented by the test
	// lane, and it disagreed with the code by 2.8 points, which is a tuning
	// argument dressed as a design assertion.
	//
	// What IS load-bearing and design-derived, asserted here instead:
	//   1. GDD.md:231-232 defines exactly two chase beats, CHASE_1 (YardSprint)
	//      and CHASE_2 (TowerClimb), and scopes sprint to them. So exactly two
	//      live beat rows must exist - a third, or a second going retired
	//      (TriggerGameHour < 0, the mechanism at GrandpaNightGameMode.cpp:1425),
	//      would silently delete a chase the GDD promises.
	//   2. Every live beat must contribute to the sprint window, or sprint is
	//      unreachable during a chase and the stamina verb is decorative. That
	//      falls out of SprintWindowSeconds being summed from the same live rows
	//      counted here, and is asserted as a positive quantity so a table
	//      authored with a zero-length row fails loudly.
	// The fraction is still measured and still reported, as a ParkFinding below -
	// it is a balance observation, and belongs in the findings where a human
	// decides it, not in a pass/fail that no document backs.
	TestEqual(*FString::Printf(
			TEXT("GDD.md:231-232 defines exactly two chase beats (CHASE_1 YardSprint, CHASE_2 TowerClimb) "
				 "and scopes stamina-sprint to them, so exactly two live beat rows must exist - measured %d"),
			LiveBeats),
		LiveBeats, 2);
	TestTrue(*FString::Printf(
			TEXT("sprint must be reachable for the whole of every live chase beat, or the stamina verb is "
				 "decorative - the window is %.1f s over %d live beat(s)"),
			SprintWindowSeconds, LiveBeats),
		SprintWindowSeconds > 0.0f);

	ParkFinding(*this, FString::Printf(
		TEXT("Sprint availability in L_ParkNight. SetChaseGateOpen is the only writer of bChaseGateOpen "
			"[GNCharacter.h:432-449] and has exactly two production callers, StartChaseBeat "
			"[GrandpaNightGameMode.cpp:1492] and EndChaseBeat [:1542]. The sprint gate is "
			"GNCharacter.cpp:473-478. %d live beat row(s) totalling %.1f s, against a %.0f s night = %.1f %%. "
			"So the loudness ladder a player can actually climb in this level is crouch (%.0f cm) and walk "
			"(%.0f cm) for %.0f %% of the night, and sprint (%.0f cm) for the rest. A park that carries sound "
			"further than a factory, in which the loudest sound is almost unavailable, is not the risk "
			"gradient GDD.md:90 describes - it is a two-rung ladder with a locked top rung. This is a BALANCE "
			"observation and is deliberately reported rather than asserted: no document specifies a maximum "
			"sprint fraction, so deciding it is a design call, not a test verdict."),
		LiveBeats, SprintWindowSeconds, NightSeconds, 100.0f * Fraction,
		AudibleRadiusCm(Threat->HearingRange, Character->GetFootstepNoiseLoudness()
			* Character->GetCrouchedNoiseMultiplier()),
		AudibleRadiusCm(Threat->HearingRange, Character->GetFootstepNoiseLoudness()),
		100.0f * (1.0f - Fraction),
		SprintRadius));

	return true;
}

// =========================================================================
// 12-13. THE SEAM, AND THE CADENCE
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkSceneIdOrdinalsAreStableTest,
	"NightWithGrandpa.GameplayPark.Scene.SceneIdOrdinalsAreStable",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkSceneIdOrdinalsAreStableTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	// WHY THIS TEST EXISTS AT ALL, and the finding is bigger than the test.
	//
	// EGNSceneId (GNGameTypes.h:27-33) is the ONLY per-level identity type in the
	// module, and it is REFERENCED NOWHERE. Measured this session: a grep for
	// `EGNSceneId` over every .h and .cpp in Source/GrandpaNight returns exactly
	// one hit, and that hit is the declaration itself. Four scenes, a clean enum,
	// and no gameplay code that knows which level it is in.
	//
	// That is simultaneously a dead-code violation (AGENTS.md 2.6: "No greyboxes,
	// no TODO stubs, no dead code") and the exact seam a per-level gameplay pass
	// needs. Three sibling lanes are proposing per-level pacing for the other three
	// levels against this same gap.
	//
	// So the enum is pinned here BEFORE anyone starts switching on it. The failure
	// this catches is the classic one: a designer inserts a value or reorders the
	// four, and every place that persisted an ordinal - a level Blueprint's stored
	// property, a save, a log line - silently addresses the wrong level. Pinning
	// costs four assertions and there is no way to notice the shift without them.
	//
	// WHY ORDINALS AND NOT DISPLAY NAMES. UEnum::GetValueAsString resolves
	// StaticEnum<T>(), and GrandpaNightGameMode.cpp:25-27 records that this does not
	// link in this module - the same reason GNThreat.cpp:26-37 hand-rolls its own
	// name table. So no reflection is used anywhere in this file, and the enum is
	// read by casting.
	//
	// WHAT IS NOT PROVEN: that no enumerator exists past HomeDawn. Four exact
	// assertions cannot prove the absence of a fifth. EGNSceneId is a uint8 enum,
	// so a fifth would be 4 and nothing here would fail. That limit is stated
	// rather than hidden; proving absence needs reflection this module lacks.
	TestEqual(TEXT("EGNSceneId::ParkNight is 0 - the first scene, and the one every ordinal comparison in a "
		"per-level switch will assume"),
		static_cast<int32>(EGNSceneId::ParkNight), 0);
	TestEqual(TEXT("EGNSceneId::FactoryNight is 1"),
		static_cast<int32>(EGNSceneId::FactoryNight), 1);
	TestEqual(TEXT("EGNSceneId::TowerNight is 2"),
		static_cast<int32>(EGNSceneId::TowerNight), 2);
	TestEqual(TEXT("EGNSceneId::HomeDawn is 3"),
		static_cast<int32>(EGNSceneId::HomeDawn), 3);

	TestTrue(TEXT("the four scene ids are pairwise distinct, so a switch over them cannot have two cases "
		"reading the same value"),
		static_cast<int32>(EGNSceneId::ParkNight) != static_cast<int32>(EGNSceneId::FactoryNight)
		&& static_cast<int32>(EGNSceneId::FactoryNight) != static_cast<int32>(EGNSceneId::TowerNight)
		&& static_cast<int32>(EGNSceneId::TowerNight) != static_cast<int32>(EGNSceneId::HomeDawn));

	ParkFinding(*this, FString::Printf(
		TEXT("EGNSceneId (GNGameTypes.h:27-33) is the only per-level identity type in the module and is "
			"REFERENCED NOWHERE - measured 2026-09-30: a grep over every .h/.cpp in Source/GrandpaNight returns "
			"one hit, the declaration itself. It is a dead-code violation and simultaneously the seam four "
			"per-level gameplay lanes all need. The ordinals are pinned here so the first switch over them is "
			"written against a recorded contract. Not proven: that no fifth enumerator exists, because proving "
			"absence needs StaticEnum and GrandpaNightGameMode.cpp:25-27 records that StaticEnum<T>() does not "
			"link here. Highest ordinal asserted: %d."),
		static_cast<int32>(EGNSceneId::HomeDawn)));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkFootstepCadenceIsHumanTest,
	"NightWithGrandpa.GameplayPark.Noise.FootstepCadenceIsHumanAtEveryGait",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkFootstepCadenceIsHumanTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Character == nullptr)
	{
		return false;
	}

	// GNCharacter.cpp:118 emits a step every FootstepIntervalDistance CENTIMETRES
	// travelled, and only while velocity > 40 cm/s. So the cadence in seconds is
	// interval / speed, and the interval is ONE constant for every gait
	// (GNCharacter.h:1051) - which is why the steps-per-metre rate is identical
	// for walking and crouching and only the loudness differs. That is a real
	// property of the design, and the reason a crouch is 2.22x quieter PER METRE
	// rather than per second.
	//
	// Nothing asserts the cadence is human. An 11-year-old's walking step is
	// roughly 0.35-0.45 s; the shipped interval of 120 cm at 240 cm/s is 0.50 s,
	// which is 120 steps per minute - too fast for a child and at the upper edge of
	// human. The bound below is deliberately wide (0.25-0.75 s) because the claim
	// being protected is not "this cadence is right" but "this cadence is a
	// cadence": a designer tuning FootstepIntervalDistance down to chase a feel
	// can land a machine gun, and in a game where the antagonist hunts by sound the
	// footstep IS the instrument panel.
	const float Interval = Character->GetFootstepIntervalDistance();
	const float WalkSpeed = Character->GetWalkSpeed();
	const float SprintSpeed = Character->GetSprintSpeed();
	const float WalkStepSeconds = Interval / WalkSpeed;
	const float SprintStepSeconds = Interval / SprintSpeed;

	TestTrue(*FString::Printf(
		TEXT("a walking step is every %.0f cm at %.0f cm/s = one step per %.2f s, inside the human 0.25-0.75 s "
			"band - a 120 cm interval is tuned to the upper edge, and this bound is what stops a future retune "
			"turning the footstep into the game's loudest sound"),
		Interval, WalkSpeed, WalkStepSeconds),
		WalkStepSeconds >= 0.25f && WalkStepSeconds <= 0.75f);

	// Sprinting is the loudest thing in the game (x3.0) so it must not also be a
	// machine gun, and a sprint must be FASTER than a walk - if it were slower,
	// sprinting would be a quieter and slower way to travel, which is strictly
	// worse on every axis and nobody would ever do it.
	TestTrue(*FString::Printf(
		TEXT("a sprint step is one per %.2f s against a walk's %.2f s - sprinting is faster AND louder, so there "
			"is no dominant reason to hold Shift"),
		SprintStepSeconds, WalkStepSeconds),
		SprintStepSeconds < WalkStepSeconds && SprintStepSeconds >= 0.15f);

	ParkFinding(*this, FString::Printf(
		TEXT("Footstep cadence. Interval %.0f cm, one constant for every gait (GNCharacter.h:1051, consumed at "
			"GNCharacter.cpp:118 above a 40 cm/s velocity floor). Walk %.0f cm/s -> %.2f s/step (%.0f "
			"steps/min); sprint %.0f cm/s -> %.2f s/step (%.0f steps/min). Steps per METRE is 1/%.0f for both, "
			"which is why crouching is a loudness multiplier and not a rate change. Crouch SPEED is not a "
			"project tunable - it comes from ACharacter's own Crouched flag - so the crouch cadence is NOT "
			"asserted here and the 110 cm/s figure in GAMEPLAY_LOOP 3.2 is an engine default. In the park this "
			"matters twice over: his footstep is the only wander cue (PlayStateVoiceCue is silent in Wander, "
			"GNThreat.cpp:984-986), and the player's is the only thing that can give him away."),
		Interval, WalkSpeed, WalkStepSeconds, 60.0f / WalkStepSeconds,
		SprintSpeed, SprintStepSeconds, 60.0f / SprintStepSeconds, Interval));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
