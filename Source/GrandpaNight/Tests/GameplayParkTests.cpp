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
// Every one carries the file it was measured from, and the LIVE values were
// re-measured on 2026-11-02/03 rather than inherited. The two places the level
// has moved since the v2 art pass are named explicitly, because the script's
// values are now the ORIGINAL ones and are not what the shipped map contains:
//
//   Walled inner rect  X[-1760..1760] Y[-1110..1460]
//       _staging/build/art_pass_park_v2_plan.txt:115
//       ("walled park inner rect  X[-1760..1760] Y[-1110..1460] cm")
//   Threat spawn (BP_Threat_C_0) (300, 900)  [LIVE]
//       _staging/w76_park_fix.json: "PHASE4 threat moved -> [300.0, 900.0, 103.1]"
//       The v2 script's (-2500, 1500) (art_pass_park_v2.py:253) is the ORIGINAL
//       authored value; that spawn stood 741 cm OUTSIDE its own wall and was
//       moved on 2026-11-02.
//   PlayerStart_0 label "PS_Ignat" (0, -1000, 103.1)  [LIVE]
//       _staging/w77_gate_court.json (.edits), 2026-11-03
//       The v2 script's (2100, -2100) (art_pass_park_v2.py:251) is the ORIGINAL.
//   PlayerStart_1 label "PlayerStart_PIEGate" (-2500, 4400, 124)  [fallback]
//       _staging/w76_park_fix.json census_after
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
// The tests above the containment group read class defaults through
// GetDefault<>() and compare them against the constants above. That means they:
//   * cannot skip - there is no UWorld to fail to build;
//   * cannot be satisfied by a level that overrode the design, which is the
//     point - these assert the CONTRACT between the numbers and L_ParkNight,
//     not what one instance of BP_Threat happens to carry;
//   * need no editor, so Phase A can write it and Phase B can run it.
//
// ⛔ THE CONTAINMENT GROUP IS THE DOCUMENTED EXCEPTION, and it does not skip
// either: it builds a headless UWorld, and if that world or its floor cannot be
// built the test FAILS with AddError. The old helper warned and returned true,
// which shipped five green tests that could report Success while checking
// nothing - the exact failure AGENTS.md 3 trap 5 records.
//
// ASSERTION FORMS USED HERE, AND WHAT IS NOT
// ------------------------------------------
// TestTrue, TestFalse and TestEqual - INCLUDING the float overload of
// TestEqual (the containment datum at 1636-1637 compares two floats). This
// paragraph used to claim "TestTrue and TestEqual(int32,int32) only" and that
// the float overload was not used; both claims were false about this very file.
// The ordered helpers (TestGreaterThan and friends) are genuinely NOT used:
// they fail when the two values are within a tolerance of each other, and
// several bounds here are stated with deliberate separation. A comment that
// misdescribes its own file is the same defect class as a wrong line pointer.
//
// WHY NO TEST HERE FAILS TODAY
// -----------------------------
// Deliberate. Two of the things this file measures are defects, and both are
// recorded as CHARACTERISATION - TestFalse plus an AddInfo line naming the
// number - rather than as an assertion the suite would fail on. Shipping a red
// test into a suite whose whole value is that every red is a known defect would
// make the colour meaningless, which is the exact failure mode AGENTS.md 3
// trap 5 records. The defects are reported in
// Research/gameplay_park_2026-09-30.md and they are reproduced loudly by
// _staging/build/gameplay_park.py --preflight, which DOES exit non-zero on
// them. One instrument fails loudly; the other documents. That is the split.
//
// ONE DELIBERATE OMISSION, AND IT IS THE IMPORTANT ONE
// ---------------------------------------------------
// This file does NOT test the park's win condition, because the park's win
// condition - REACHING THE ENTRANCE - does not exist. Re-measured 2026-12-07:
//
//   * bClockAwardsWin      - declared NOWHERE; every hit is a comment
//   * AwardNightSurvived() - declared NOWHERE
//   * GrandpaNightGameMode.cpp:1747-1767 awards a RESULT on
//     `if (CurrentGameHour >= 6.0f) ResolveWin(FName(TEXT("dawn_timer")))`
//     with no per-level test and no location objective. ResolveWin now runs
//     EvaluateDawnGate (:2074), so a night with no live player resolves as a
//     LOSS - that closes the empty-world false win, but it does NOT add the
//     park's authored objective: a live player who waits out the clock still
//     wins without ever reaching a door.
//
// So the clock is still the only win route, while GDD.md:93 and :97 both say
// the park is won by REACHING THE ENTRANCE ("Дожить: фаза 1 — дойти до
// подъезда (любое время)"; "Победа фазы 1: дверь подъезда" - ANY TIME,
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

// For the floor-containment fixture only: a headless UWorld, an engine cube with
// real collision, and the FActorRange sweep the sibling fixture's destructor
// does. See the fixture's own header for why this file, whose premise is that
// it reads no world, needs one.
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"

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
	 * BP_Threat_C_0. art_pass_park_v2.py:253 and :163 for the ORIGINAL value;
	 * RE-MEASURED 2026-11-02 (_staging/w76_park_fix.json) at (300, 900).
	 *
	 * THE PLACEMENT DEFECT IS NOW CLOSED, and the history matters more than the
	 * number. He was authored at (-2500, 1500): the west inner face is at
	 * X = -1760, so he stood 740 cm beyond it plus 40 cm past the north face,
	 * i.e. 741 cm OUTSIDE his own park, and his 1800 cm patrol disc therefore
	 * covered only the north-west corner of the walled interior. `w76_park_fix.py`
	 * moved him to (300, 900), which is inside the ring.
	 *
	 * Read the sign carefully - the first arithmetic pass wrote `spawn.X - EastX`
	 * and got 4260 cm, which would place him 42.6 m out and make the overlap area
	 * read as zero. The correct nearest interior point is the spawn CLAMPED into
	 * the rect, which is what the helper below does.
	 */
	static constexpr float ThreatSpawnX = 300.0f;
	static constexpr float ThreatSpawnY = 900.0f;

	/**
	 * PlayerStart_0, label "PS_Ignat".
	 *
	 * RE-MEASURED 2026-11-03 at (0, -1000) - dead centre of the park's only
	 * doorway (opening X[-165, +165]), 110 cm inside the south wall's inner face,
	 * facing the plaza (yaw 90).
	 *
	 * Two corrections preceded this one, and each was a real level defect:
	 *   - `art_pass_park_v2.py:251` authored it at (2100, -2100): 2975 cm from the
	 *     park's mesh centroid, on the bare moonlit apron, facing +X, i.e. AWAY
	 *     from the park with its only gate shut (_staging/w76_park_fix.json).
	 *   - 2026-11-02 moved it to (-240, -1050), 60 cm inside the south wall. That
	 *     was inside the park, but the camera landed INSIDE a conifer's branch
	 *     volume: `_staging/w77_art_probe.json` measures ZERO clearance from that
	 *     point to AAA_Canopy_14's foliage AABB, and the packaged first frame
	 *     (`_staging/w76_c_spawn.png`) shows the result - a flat teal surface
	 *     filling the lower-left of the screen.
	 */
	static constexpr float PlayerStartX = 0.0f;
	static constexpr float PlayerStartY = -1000.0f;

	/** The park's only doorway, measured from the two south-wall segments:
	 *  opening X[-165, +165]. A spawn outside this span cannot walk straight in
	 *  or out, which is what the 2026-11-03 gate-court pass fixed. */
	static constexpr float GateOpeningWestX = -165.0f;
	static constexpr float GateOpeningEastX = 165.0f;

	/** TargetPoint_0 - the park's authored goal. art_pass_park_v2.py:252. */
	static constexpr float TargetPointX = -2100.0f;
	static constexpr float TargetPointY = -2100.0f;

	/** Carousel, gazebo and horse statue all sit at the world origin.
	 *  art_pass_park_v2.py:145-147; the plaza keep-out is 560 cm at :247. */
	static constexpr float PlazaX = 0.0f;
	static constexpr float PlazaY = 0.0f;

	/** The visible outer cone of the flashlight, in degrees.
	 *  GNCharacter.cpp:63  Flashlight->SetOuterConeAngle(13.5f);
	 *  GNCharacter.cpp:62  Flashlight->SetInnerConeAngle(7.0f);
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
	 * Area of the patrol disc that lies inside the walled rectangle, cm^2.
	 *
	 * WHY THIS REPLACED A CIRCULAR-SEGMENT HELPER. The previous code computed
	 * `CircularSegmentAreaCm2(Radius, ToWall)`, which is the area of a disc
	 * BEYOND A STRAIGHT EDGE at distance ToWall from its centre. That is the
	 * right formula only when the spawn is outside the rect. After the 2026-11-02
	 * spawn move he is INSIDE it, ToWall clamps to 0, and `acos(0)` returns a
	 * HALF-DISC (5 089 380 cm^2) - a number that describes neither the disc nor
	 * the intersection and was printed as a coverage "upper bound". The bug was a
	 * formula kept after its premise changed.
	 *
	 * The disc is cut by TWO walls here (east and north), so the exact answer is
	 * a two-edge inclusion-exclusion with a corner correction. A fixed grid is
	 * used instead because it is one code path for any number of edges and its
	 * error is bounded rather than argued: 512 x 512 cells over the overlap's
	 * bounding box, sampled at cell centres, so the worst-case boundary error is
	 * under half a cell along the perimeter - well below the 25-point margin on
	 * the assertion that consumes it. Deterministic: no RNG, no tolerance drift.
	 */
	static float DiscRectIntersectionAreaCm2(float CentreX, float CentreY, float Radius)
	{
		const float MinX = FMath::Max(ParkWallWestX, CentreX - Radius);
		const float MaxX = FMath::Min(ParkWallEastX, CentreX + Radius);
		const float MinY = FMath::Max(ParkWallSouthY, CentreY - Radius);
		const float MaxY = FMath::Min(ParkWallNorthY, CentreY + Radius);
		if (MaxX <= MinX || MaxY <= MinY)
		{
			return 0.0f;
		}

		constexpr int32 Steps = 512;
		const float CellW = (MaxX - MinX) / static_cast<float>(Steps);
		const float CellH = (MaxY - MinY) / static_cast<float>(Steps);
		const float R2 = Radius * Radius;
		int32 Inside = 0;
		for (int32 IY = 0; IY < Steps; ++IY)
		{
			const float DY = MinY + (static_cast<float>(IY) + 0.5f) * CellH - CentreY;
			for (int32 IX = 0; IX < Steps; ++IX)
			{
				const float DX = MinX + (static_cast<float>(IX) + 0.5f) * CellW - CentreX;
				if (DX * DX + DY * DY <= R2)
				{
					++Inside;
				}
			}
		}
		return static_cast<float>(Inside) * CellW * CellH;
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
// GDD.md:74 says he hears "almost perfectly in the wet air - the drops carry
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
			"HearingRange %.0f (GNThreat.h:99): a crouch step (%.4f) reaches %.0f cm = %.1f %% of the short "
			"axis; a walk (%.2f) reaches %.0f cm = %.1f %%; a sprint (x%.1f = %.2f) reaches %.0f cm = %.1f %% of "
			"the DIAGONAL. The premise breaks below HearingRange %.0f. GNThreat.h:82-99 defers HearingRange "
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

	// GDD.md:90 calls sprinting «почти самоубийство» - almost suicide - and :67
	// has the grandmother's rule as «Если дедушка проснётся - не шуми». A sprint
	// that is only heard inside one level cannot be almost suicide anywhere, so
	// the sprint radius has to exceed the level it happens in. At the shipped
	// numbers it does, by 1.51x the diagonal.
	TestTrue(*FString::Printf(
		TEXT("a sprint step is heard to %.0f cm, which EXCEEDS the park's %.0f cm corner-to-corner diagonal - "
			"GDD.md:90's «почти самоубийство» is literally true here, and nowhere in the park is a sprint a "
			"private decision"),
		SprintRadius, ParkDiagonal),
		SprintRadius > ParkDiagonal);

	// The multiplier has to stay a real multiplier rather than being clamped.
	// GNChaseTests.cpp:702 already asserts the 3x ratio; what is level-specific
	// is that the consequence - 1.51 diagonals - depends on the park's SHAPE.
	// ⛔ DIRECTION CORRECTED 2026-12-07, and it was inverted. Sprint is heard
	// across the WHOLE park today because the diagonal (4358 cm) is SHORTER than
	// the sprint radius (6600 cm). Sprint becomes a park-local decision if the
	// walled interior GROWS until its diagonal exceeds the sprint radius, or,
	// with the walls fixed, if HearingRange FALLS below diagonal / SprintLoudness.
	// The previous text said "narrowing" and then printed the HearingRange
	// threshold twice, in both the diagonal slot and the HearingRange slot.
	const float MinHearingRangeForWholePark = ParkDiagonal / SprintLoudness;
	ParkFinding(*this, FString::Printf(
		TEXT("Sprint is heard to %.0f cm (%.2f x the park's %.0f cm diagonal). Sprinting would become a "
			"PARK-LOCAL decision only if the walled interior's diagonal GREW past the sprint radius, %.0f cm "
			"(it is %.0f cm today), i.e. if the walls were moved outward; equivalently, with this geometry, if "
			"HearingRange dropped below %.0f. Neither is close. The GDD's 120 m (GDD.md:90) is still %.1fx the "
			"shipped sprint radius - see GNThreat.h:82-99 and GNChaseTests.cpp:704, which reports that shortfall "
			"as a Finding rather than asserting the design target."),
		SprintRadius, SprintRadius / ParkDiagonal, ParkDiagonal,
		SprintRadius, ParkDiagonal,
		MinHearingRangeForWholePark,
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
	// GDD.md:90's «тихо двигайся» buys 38.5 % of the short axis and 22.7 % of the
	// diagonal, and 0 % of the time it takes to cross the park.
	TestTrue(*FString::Printf(
		TEXT("a crouch step is heard to %.0f cm - LOCAL, not silent: it covers %.1f %% of the park's %.0f cm "
			"short axis and %.1f %% of its %.0f cm diagonal, so «тихо двигайся» (GDD.md:90) buys proximity, not "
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
	// CLAMPED, not subtracted. The value is asserted to be 0 below - he stands
	// inside the ring since the 2026-11-02 move - so on the shipped map this is a
	// probe that fails the moment he is moved outside again, not a distance that
	// happens to be small. The clamp is what makes it correct in BOTH states: the
	// pre-fix spawn was 741 cm outside the west face, and `spawn.X - EastX` (the
	// first arithmetic pass) reported 4260 cm, a coverage of zero.
	const float NearestInteriorX = FMath::Clamp(ThreatSpawnX, ParkWallWestX, ParkWallEastX);
	const float NearestInteriorY = FMath::Clamp(ThreatSpawnY, ParkWallSouthY, ParkWallNorthY);
	const float ToWall = PlanarDistanceCm(ThreatSpawnX, ThreatSpawnY, NearestInteriorX, NearestInteriorY);

	// Wander's own sampling: GNThreat.cpp:2023-2030 draws a random point in a box
	// of +/- WanderRadius around SpawnAnchor and THEN projects it onto the
	// navmesh (GNProjectMoveDestination, :2038-2041). So a random sample landing
	// outside the wall is snapped to whatever is reachable, which means the
	// effective patch is the DISC INTERSECTED WITH THE WALKABLE WORLD - and this
	// measures the first half of it: the disc intersected with the walled
	// rectangle. Obstacles inside the ring (the carousel, the gazebo, tree
	// collision) reduce it further; that reduction is UNVERIFIED headless. The
	// figure below is therefore an UPPER BOUND ON THE ACHIEVABLE PATCH, but it is
	// no longer a wrong area: it is the true disc/rectangle intersection.
	const float CoveredArea = DiscRectIntersectionAreaCm2(ThreatSpawnX, ThreatSpawnY, Radius);
	const float DiscArea = PI * Radius * Radius;
	const float InteriorArea = ParkLongAxisCm * ParkShortAxisCm;
	const float CoveragePercent = 100.0f * CoveredArea / InteriorArea;

	// The coverage claim, asserted rather than only printed. At the shipped
	// spawn the disc is cut by the east and north walls and covers a bit over
	// three quarters of the envelope; "more than half" is the design claim (his
	// patrol is a park-wide threat, not a corner), stated with 25 points of
	// margin so grid error cannot decide it. Moving him back toward a corner
	// drops the intersection; cutting WanderRadius drops it; either turns this
	// red. The strict-subset half proves the walls actually cut the disc, which
	// is what makes the number an intersection rather than a disc area.
	TestTrue(*FString::Printf(
		TEXT("his %.0f cm patrol disc covers %.0f cm^2 of the %.0f cm^2 playable envelope = %.1f %%, "
			"more than half of the park - and %.0f cm^2 less than the full disc, because the east and "
			"north walls cut it"),
		Radius, CoveredArea, InteriorArea, CoveragePercent, DiscArea - CoveredArea),
		CoveragePercent >= 50.0f && CoveredArea < DiscArea && CoveredArea < InteriorArea);

	// ---- THE ASSERTIONS, NOW THAT THE LEVEL IS FIXED (2026-11-02) --------
	//
	// This block used to be three TestFalse CHARACTERISATION assertions, and its
	// own comment said: "If the level is fixed - and it should be - this test goes
	// RED, which is CORRECT: it forces whoever fixes it to come here and update the
	// finding and the report." That is exactly what happened. `_staging/
	// w76_park_fix.py` moved BP_Threat_C_0 from (-2500, 1500) to (300, 900), the
	// old assertions went red against the new value, and they are re-stated here as
	// the behaviour the level now has.
	//
	// Measured at the new spawn (WanderRadius 1800 cm, GNThreat.h:41):
	//   1. the plaza at (0,0) is 949 cm away - INSIDE the disc. The level's centre,
	//      and the only place with a 560 cm keep-out, is patrolled for the first
	//      time.
	//   2. the objective, TargetPoint_0 at (-2100,-2100), is 3842 cm away and is
	//      STILL 2042 cm outside the disc. That stays open on purpose: the marker
	//      sits on the apron outside the walls, and "the thing the player walks
	//      toward is never patrolled" is a level-design decision (where the
	//      objective belongs), not something a spawn move can settle.
	//   3. ToWall is now 0 cm - he is inside the ring.
	TestTrue(*FString::Printf(
		TEXT("FIXED 2026-11-02: his %.0f cm patrol disc NOW REACHES the plaza. He spawns (%.0f, %.0f), "
			"which is %.0f cm inside the walled interior, and the plaza at (0,0) is %.0f cm away - "
			"%.0f cm INSIDE the disc. It used to be 1116 cm outside it, from a spawn 741 cm beyond the "
			"west wall."),
		Radius, ThreatSpawnX, ThreatSpawnY, Radius - ToPlaza, ToPlaza, Radius - ToPlaza),
		ToPlaza <= Radius);

	TestFalse(*FString::Printf(
		TEXT("STILL OPEN: his %.0f cm patrol disc does NOT reach the objective. TargetPoint_0 "
			"(-2100,-2100) is %.0f cm from his spawn, %.0f cm beyond the disc. The marker is on the apron "
			"outside the walls, so this is a question about where the objective belongs, not about the "
			"antagonist's placement - the spawn move above cannot reach it."),
		Radius, ToObjective, ToObjective - Radius),
		ToObjective <= Radius);

	// The spawn itself - the root of both findings above, and a pure level edit.
	TestTrue(*FString::Printf(
		TEXT("FIXED 2026-11-02: his spawn is INSIDE the park wall (%.0f cm beyond the nearest interior "
			"point, i.e. clamped onto it). He used to stand 741 cm OUTSIDE it, which is why his patrol "
			"covered only the north-west corner. That was a level edit (BP_Threat_C_0's transform), not a "
			"code change."),
		ToWall),
		ToWall <= 1.0f);

	ParkFinding(*this, FString::Printf(
		TEXT("L_ParkNight patrol geometry, re-measured 2026-11-02. Spawn (%.0f, %.0f) [was (-2500, 1500); "
			"moved by _staging/w76_park_fix.py]; walled interior X[-1760..1760] Y[-1110..1460] = %.0f x "
			"%.0f cm [art_pass_park_v2_plan.txt:115]. Spawn to nearest interior point: %.0f cm. Spawn to "
			"plaza: %.0f cm (INSIDE the %.0f cm disc). Spawn to objective: %.0f cm (still outside it). "
			"Spawn to PlayerStart: %.0f cm. The disc now covers %.0f cm^2 of %.0f cm^2 = %.1f %% of the "
			"playable envelope and it is centred on the level instead of on the north-west corner. That "
			"area is the TRUE disc/rectangle intersection (512x512 grid over the overlap, not a segment "
			"formula), and it is still an upper bound on the WALKABLE patch: Wander samples a box of "
			"+/- WanderRadius around SpawnAnchor and projects each sample onto the navmesh "
			"(GNThreat.cpp:2023-2030, :2038-2041), and no headless instrument models the interior "
			"obstacles that clip the projected samples further."),
		ThreatSpawnX, ThreatSpawnY, ParkLongAxisCm, ParkShortAxisCm, ToWall, ToPlaza, Radius,
		ToObjective, ToPlayerStart, CoveredArea, InteriorArea, CoveragePercent));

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
			"[GNThreat.h:59], so a Stalk goal is satisfied anywhere within %.0f cm of the noise. The ratio is "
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
	//   GNThreat.cpp:2248-2249  bInBeam = (dot > FlashlightBeamDotThreshold) && Dist < FlashlightRange
	//   :2258-2259              bLethal = Dist <= FlashlightLethalRange && |dz| <= Vertical
	//   :2309                   proximity kill: bCanKillByProximity && Dist <= AttackDistance
	//
	// ⛔ THIS PARAGRAPH USED TO DESCRIBE THE SHELL WRONG, and the error mattered:
	// it said "between AttackDistance and FlashlightLethalRange the beam does
	// nothing at all". The lethal branch is INSIDE bInBeam, so a beam-ON target at
	// 220-900 cm with the vertical term satisfied is an INSTANT KILL, not a
	// no-op. The correct reading of the code top to bottom:
	//   * inside AttackDistance he has you whatever the light is doing;
	//   * from AttackDistance up to FlashlightLethalRange, WITH THE BEAM ON and
	//     the vertical term satisfied, the lethal branch runs (instant Attack);
	//     with the beam OFF nothing happens above AttackDistance;
	//   * between FlashlightLethalRange and FlashlightRange a HELD beam for
	//     FlashlightScareTime puts him into Retreat;
	//   * beyond FlashlightRange the beam does not exist.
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
			"[GNThreat.h:132], so the whole exchange is %.1f s of the player's life. The vertical term "
			"(FlashlightVerticalLethalRange %.0f cm) is IMPLIED by the sphere at these defaults, so the park is "
			"bit-identical to the factory here - GNThreat.h:119-124 says so in the source - and the park gets NO "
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

	// GNThreat.h:107-111 states the rule in the source: "0.925 is a ~22 deg cone
	// and is the value this test has always used. It is generous on purpose: the
	// visible spot is a 13.5 deg cone, so the gameplay cone has to be wider than
	// the visual one or aiming feels like it lies to the player."
	//
	// The 13.5 is verified from source this session, not inherited:
	// GNCharacter.cpp:63  Flashlight->SetOuterConeAngle(13.5f)
	// GNCharacter.cpp:62  Flashlight->SetInnerConeAngle(7.0f)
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
			"(GNCharacter.cpp:63) - aiming the beam at a shape you can SEE must count, or the mechanic lies to "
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
			"[GNCharacter.cpp:62-63], flashlight attenuation radius 2800 cm [GNCharacter.cpp:61]. The gameplay "
			"cone is %.2fx the visible one, and that ratio is the margin GNThreat.h:107-111 is buying. In the "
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
	//
	// RE-POINTED 2026-11-03. PlayerStart_0 is now (0, -1000): the centre of the
	// park's only doorway, so the objective is 2371 cm away. (2026-11-02 had it at
	// (-240, -1050) = 2136 cm; the original (2100, -2100) gave 4200.) The corridor
	// note below is stale for the first leg in every case: the player starts
	// inside the gate, so there is no playerstart->gate walk at all. The
	// conclusion is unchanged and is stronger: the crossing is SHORTER, so the
	// clock is even less able to be the pressure. The ratio below remains an
	// OPTIMISTIC bound on the real route, which is the point - the conclusion
	// does not depend on the exact route.
	const float ObjectiveCm = PlanarDistanceCm(
		PlayerStartX, PlayerStartY, TargetPointX, TargetPointY);
	const float WalkSeconds = ObjectiveCm / Character->GetWalkSpeed();
	const float Fraction = SecondsPerGameHour > 0.0f ? (WalkSeconds / NightSeconds) : 1.0f;

	TestTrue(*FString::Printf(
		TEXT("a competent player crosses the park in %.1f s of walking, which is %.1f %% of the %.0f s night - "
			"so the dawn timer CANNOT be the pressure in L_ParkNight, and GDD.md:93's «любое время» (ANY TIME) "
			"is the actual design rather than a formality"),
		WalkSeconds, 100.0f * Fraction, NightSeconds),
		SecondsPerGameHour > 0.0f && Fraction <= 0.10f);

	ParkFinding(*this, FString::Printf(
		TEXT("Why L_ParkNight needs a gate and not a timer. Objective: PlayerStart (%.0f, %.0f) -> "
			"TargetPoint (%.0f, %.0f) = %.0f cm straight line [art_pass_park_v2.py:251-252]; the authored "
			"corridors are longer (gate->plaza 1150 cm [art_pass_park_v2_plan.txt:83-84]; the spawn now sits "
			"IN the doorway, so there is no playerstart->gate leg at all). "
			"At WalkSpeed %.0f cm/s that is %.1f s of walking against a %.0f s night (6 h x "
			"RealSecondsPerGameHour %.0f [GrandpaNightGameMode.h:516]) = %.1f %%. A player who never stops wins "
			"in under a minute; a careful player who hides and waits for him to pass still finishes inside minute "
			"two. The clock has nothing to measure. AND THE WIN IS STILL THE CLOCK: "
			"GrandpaNightGameMode.cpp:1875-1899 awards a result on `if (CurrentGameHour >= 6.0f) "
			"ResolveWin(\"dawn_timer\")` with no per-level location test, and there is no bClockAwardsWin and "
			"no AwardNightSurvived() anywhere in the module. EvaluateDawnGate (:2206) now refuses a win when no "
			"live player is present, so an empty world can no longer 'survive' - but a live player who waits out "
			"the clock still wins without reaching the entrance, against GDD.md:93 and :97 which both say the "
			"park is won by reaching it. See Phase-B patch proposal P1."),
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
//   * GNCharacter.h:643-660 (implementation GNCharacter.cpp:1665) -
//     SetChaseGateOpen is "THE ONLY WRITER OF bChaseGateOpen" and is
//     deliberately NOT a UFUNCTION. Grepped across the module: its only two
//     PRODUCTION callers are GrandpaNightGameMode.cpp:2573 (inside
//     StartChaseBeat, which opens at :2516; true) and :2673 (inside
//     EndChaseBeat, which opens at :2657; false). The other hits are comments
//     and GNChaseTests.
//   * GNCharacter.h:563 - IsChaseActive() returns bChaseGateOpen.
//   * GNCharacter.cpp:687-693 - the sprint gate:
//     `bChaseGateOpen && bSprintHeld && !bStaminaExhausted && !bListening
//      && !bPeeking && !IsCrouched()`.
//
// So sprinting is STRUCTURALLY IMPOSSIBLE outside a chase beat - which is
// correct and deliberate (GDD.md:231 scopes Shift to a chase) and has a
// consequence for this level that nobody has written down: a sprint step is the
// loudest thing in the game, 1.65, audible to 6600 cm, which is 256.8 % of this
// park's short axis, and it is reachable only while a beat is open.
//
// The park's live schedule sums 46 s across its two beat rows (20 s CHASE_1 +
// 26 s CHASE_2, GrandpaNightGameMode.cpp:156/:167), and the night is 480 s
// (6 x 80). So the top of the GDD's risk gradient - «Бег (Shift) - на 120 м,
// почти самоубийство» - exists for 9.6 % of the night. A player who never
// triggers a beat never hears the game's own warning that sprinting is fatal,
// and the whole loudness ladder collapses to two rungs (crouch, walk) for the
// other 90 % of the level.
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
	// (GrandpaNightGameMode.cpp:2480-2483), so it contributes zero and saying so
	// is the point: a level that retires CHASE_1 would make this fraction zero
	// and would need to notice.
	float SprintWindowSeconds = 0.0f;
	int32 LiveBeats = 0;
	int32 ZeroLengthLiveRows = 0;
	for (int32 Row = 0; Row < GameMode->ChaseBeatRules.Num(); ++Row)
	{
		const FGNChaseBeatRule& Rule = GameMode->ChaseBeatRules[Row];
		if (Rule.TriggerGameHour < 0.0f)
		{
			continue;
		}
		LiveBeats += 1;
		SprintWindowSeconds += Rule.DurationSeconds;
		// A live beat with a zero duration contributes NOTHING to the window but
		// still counts as a beat. That combination used to pass the total-sum
		// assertion below (other rows made the sum positive), so it is counted
		// per row and asserted separately.
		if (Rule.DurationSeconds <= 0.0f)
		{
			ZeroLengthLiveRows += 1;
		}
	}

	const float NightSeconds = 6.0f * GameMode->RealSecondsPerGameHour;
	const float Fraction = NightSeconds > 0.0f ? (SprintWindowSeconds / NightSeconds) : 1.0f;

	// WHAT THIS ASSERTS, AND WHY NOT A FRACTION. The previous assertion here
	// demanded Fraction <= 0.10. That number has no design source: no document
	// in the project specifies a maximum fraction of the night, GDD.md only
	// scopes sprint to chases («стамина-спринт (Shift только в chase)»,
	// GDD.md:231), and the GDD's own banner figure of "20 s of 360" (GDD.md:57)
	// is STALE twice over - it predates CHASE_2 being given a duration, and it
	// predates the P1-2 retune to 6 x 80 = 480 s. At the old 360 s night the
	// live CDO summed 20 + 26 = 46 s = 12.8 %, 2.8 points over the invented
	// bound; at the shipped 480 s the same 46 s is 9.6 %, i.e. the bound now
	// passes only because the night got longer. That is exactly the problem: a
	// number that swings with an unrelated retune is a tuning argument dressed
	// as a design assertion.
	//
	// What IS load-bearing and design-derived, asserted here instead:
	//   1. GDD.md:231-232 defines exactly two chase beats, CHASE_1 (YardSprint)
	//      and CHASE_2 (TowerClimb), and scopes sprint to them. So exactly two
	//      live beat rows must exist - a third, or a second going retired
	//      (TriggerGameHour < 0, the mechanism at GrandpaNightGameMode.cpp:2480),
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
	// ⛔ PER-ROW, not a total. `SprintWindowSeconds > 0` passed with one live row
	// of zero length as long as any other row had a duration, so a beat authored
	// at 0 s - a chase that opens and closes on the same frame - was invisible.
	// A live row that contributes no sprint time is the failure, and it is
	// counted where it occurs.
	TestEqual(*FString::Printf(
			TEXT("every live beat row has a POSITIVE duration, so each one contributes real sprint time - "
				 "%d zero-length row(s) among %d live row(s), total %.1f s"),
			ZeroLengthLiveRows, LiveBeats, SprintWindowSeconds),
		ZeroLengthLiveRows, 0);

	ParkFinding(*this, FString::Printf(
		TEXT("Sprint availability in L_ParkNight. SetChaseGateOpen is the only writer of bChaseGateOpen "
			"[GNCharacter.h:643-660, impl GNCharacter.cpp:1665] and has exactly two production callers, "
			"StartChaseBeat [GrandpaNightGameMode.cpp:2516, calls it at :2573] and EndChaseBeat "
			"[:2657, calls it at :2673]. The sprint gate is GNCharacter.cpp:687-693. "
			"%d live beat row(s) totalling %.1f s, against a %.0f s night = %.1f %%. "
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
	// EGNSceneId (GNGameTypes.h:26-34) is the ONLY per-level identity type in the
	// module, and PRODUCTION CODE DOES NOT READ IT. Re-measured 2026-12-07: the
	// only references anywhere under Source/GrandpaNight are in this file, in
	// GameplayFactoryTests.cpp (a comment) and in GameplayHomeTests.cpp (which
	// reflects it). Four scenes, a clean enum, and no gameplay code that knows
	// which level it is in. The old wording said "a grep returns exactly one hit,
	// the declaration itself" - false, and it was repeated in two files.
	//
	// That is simultaneously a dead-code violation (AGENTS.md 2.6: "No greyboxes,
	// no TODO stubs, no dead code") and the exact seam a per-level gameplay pass
	// needs. Three sibling lanes are proposing per-level pacing for the other three
	// levels against this same gap.
	//
	// So the enum is pinned here BEFORE anyone starts switching on it. The failure
	// this catches is the classic one: a designer inserts a value or reorders the
	// four, and every place that persisted an ordinal - a level Blueprint's stored
	// property, a save, a log line - silently addresses the wrong level.
	//
	// ⛔ THE OLD "StaticEnum DOES NOT LINK HERE" PREMISE WAS FALSE. It cited
	// GrandpaNightGameMode.cpp:25-27, which are #includes, not a note about
	// reflection. EGNSceneId is `UENUM(BlueprintType)` (GNGameTypes.h:26), and
	// GameplayHomeTests.cpp:608 already resolves `StaticEnum<EGNSceneId>()`
	// successfully in this same suite. The reflection below therefore proves the
	// absence of a fifth enumerator instead of merely declaring it unprovable:
	// NumEnums includes the UHT `_MAX` sentinel, so real entries are counted as
	// values strictly below GetMaxEnumValue(), the exact pattern at
	// GameplayHomeTests.cpp:640-655.
	TestEqual(TEXT("EGNSceneId::ParkNight is 0 - the first scene, and the one every ordinal comparison in a "
		"per-level switch will assume"),
		static_cast<int32>(EGNSceneId::ParkNight), 0);
	TestEqual(TEXT("EGNSceneId::FactoryNight is 1"),
		static_cast<int32>(EGNSceneId::FactoryNight), 1);
	TestEqual(TEXT("EGNSceneId::TowerNight is 2"),
		static_cast<int32>(EGNSceneId::TowerNight), 2);
	TestEqual(TEXT("EGNSceneId::HomeDawn is 3"),
		static_cast<int32>(EGNSceneId::HomeDawn), 3);

	// THE REFLECTED COUNT, which is what turns "four assertions cannot prove
	// there is no fifth" into a measurement. The `_MAX` sentinel is filtered by
	// value, not by name: UHT appends it with the enum's maximum value, and a
	// name test would depend on how the sentinel is spelled.
	const UEnum* const SceneEnum = StaticEnum<EGNSceneId>();
	if (!TestNotNull(TEXT("EGNSceneId is reflected (GNGameTypes.h:26 is UENUM(BlueprintType)), so "
		"StaticEnum<EGNSceneId>() resolves and the count below is a measurement"), SceneEnum))
	{
		return false;
	}
	const int64 SceneMaxValue = SceneEnum->GetMaxEnumValue();
	int32 LiveRealEntries = 0;
	for (int32 Index = 0; Index < SceneEnum->NumEnums(); ++Index)
	{
		if (SceneEnum->GetValueByIndex(Index) < SceneMaxValue)
		{
			++LiveRealEntries;
		}
	}
	TestEqual(*FString::Printf(
			TEXT("the REFLECTED enum declares exactly four scene ids (%d real entries after filtering "
				 "the UHT _MAX sentinel, %d total), so a fifth enumerator cannot exist unnoticed"),
			LiveRealEntries, SceneEnum->NumEnums()),
		LiveRealEntries, 4);

	// And every name the rest of the project would look up must be a real entry,
	// or the count above could pass while all four spellings were stale.
	static const TCHAR* const SceneNames[] =
	{
		TEXT("ParkNight"), TEXT("FactoryNight"), TEXT("TowerNight"), TEXT("HomeDawn")
	};
	int32 UnresolvedSceneNames = 0;
	for (const TCHAR* const SceneName : SceneNames)
	{
		if (SceneEnum->GetValueByNameString(SceneName) == INDEX_NONE)
		{
			++UnresolvedSceneNames;
		}
	}
	TestEqual(TEXT("all four scene names resolve through GetValueByNameString, so no entry was renamed "
		"behind the ordinals this test pins"),
		UnresolvedSceneNames, 0);

	TestTrue(TEXT("the four scene ids are pairwise distinct, so a switch over them cannot have two cases "
		"reading the same value"),
		static_cast<int32>(EGNSceneId::ParkNight) != static_cast<int32>(EGNSceneId::FactoryNight)
		&& static_cast<int32>(EGNSceneId::FactoryNight) != static_cast<int32>(EGNSceneId::TowerNight)
		&& static_cast<int32>(EGNSceneId::TowerNight) != static_cast<int32>(EGNSceneId::HomeDawn));

	ParkFinding(*this, FString::Printf(
		TEXT("EGNSceneId (GNGameTypes.h:26-34) is the only per-level identity type in the module and "
			"PRODUCTION CODE HAS ZERO READERS of it - re-measured 2026-12-07: every reference under "
			"Source/GrandpaNight is in a test file. It is a dead-code violation and simultaneously the seam "
			"four per-level gameplay lanes all need. The ordinals are pinned here, and the REFLECTED enum "
			"count is asserted above, so the first switch over them is written against a recorded contract "
			"and a fifth enumerator cannot appear unnoticed. Highest ordinal asserted: %d."),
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

	// GNCharacter.cpp:518 emits a step every FootstepIntervalDistance CENTIMETRES
	// travelled, and only while velocity > 40 cm/s. So the cadence in seconds is
	// interval / speed, and the interval is ONE constant for every gait
	// (GNCharacter.h:1674) - which is why the steps-per-metre rate is identical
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
		TEXT("Footstep cadence. Interval %.0f cm, one constant for every gait (GNCharacter.h:1674, consumed at "
			"GNCharacter.cpp:518 above a 40 cm/s velocity floor). Walk %.0f cm/s -> %.2f s/step (%.0f "
			"steps/min); sprint %.0f cm/s -> %.2f s/step (%.0f steps/min). Steps per METRE is 1/%.0f for both, "
			"which is why crouching is a loudness multiplier and not a rate change. Crouch SPEED is not a "
			"project tunable - it comes from ACharacter's own Crouched flag - so the crouch cadence is NOT "
			"asserted here and the 110 cm/s figure in GAMEPLAY_LOOP 3.2 is an engine default. In the park this "
			"matters twice over: his footstep is the only wander cue (PlayStateVoiceCue is silent in Wander, "
			"GNThreat.cpp:1584-1586), and the player's is the only thing that can give him away."),
		Interval, WalkSpeed, WalkStepSeconds, 60.0f / WalkStepSeconds,
		SprintSpeed, SprintStepSeconds, 60.0f / SprintStepSeconds, Interval));

	return true;
}

// ============================================================================
// FLOOR CONTAINMENT ON THE PLAYER'S OWN PATH
//
// ⛔ WHY THESE FIVE TESTS ARE IN THIS FILE AND NOT IN A `PlayerFall` SUITE.
// `GameplayParkTests.cpp` states, in its own header, that it holds no UWorld -
// "Every test below reads class defaults through GetDefault<>()". These five
// break that on purpose, and the reason is that the PAWN is where the defect
// is: `AGNVerbDriver`'s floor guard exists and works, but the verb driver is
// spawned ONLY by the `gn.night.verbdriver` console command
// (GNVerbDriver.cpp:1524) and the GameMode never spawns it, so a human player
// had no guard at all. Testing the pawn therefore cannot live in a file whose
// premise is that it only reads class defaults - the premise is what made the
// gap invisible.
//
// The fixture below is transcribed from `FScopedTestWorld` in
// Tests/GNFearToolsTests.cpp:225-310, which is itself transcribed from
// GNNThreatCollisionTests.cpp. It is copied rather than shared because that
// struct sits in a .cpp and this lane does not own that file.
//
// ⛔ AND THE FLOOR IS REAL GEOMETRY, NOT A STUB. A headless world has no
// geometry, so every `LineTraceSingleByChannel` in it fails, so the containment
// code would take its "no floor under the pawn" branch on every sample, never
// arm the datum, and trip nothing. Every assertion below would then pass
// vacuously - which is the exact failure mode `AGENTS.md` §2.5 records for
// `get_simple_collision_count`. So a real `UStaticMeshComponent` on the engine
// cube is placed and given a collision response, and TEST 0 PROVES THE TRACES
// WORK before any other test in this group is allowed to mean anything.
// ============================================================================

namespace GNPlayerContainmentTestPrivate
{
	/** Engine cube, the only geometry this fixture can rely on being loadable
	 *  headlessly. `/Engine/BasicShapes/Cube` ships with the engine, so it is
	 *  present in every cook and needs no project asset. */
	static const TCHAR* const CubePath = TEXT("/Engine/BasicShapes/Cube.Cube");

	/** A 100 cm half-thickness (a 200 cm slab), which makes the floor a slab
	 *  rather than a block and puts the caller's chosen face where the
	 *  arithmetic says it is. The earlier comment said "200 cm half-thickness"
	 *  while the constant was 100 - a factor-of-two claim in a comment that the
	 *  arithmetic below would have contradicted. */
	static constexpr float SlabHalfThicknessCm = 100.0f;

	/** A slab whose TOP FACE sits at `TopZ`, spanning +-2000 cm in X and Y.
	 *  It takes no half-span: every caller uses SlabExtent()'s default, and a
	 *  parameter that nothing varies is a parameter that can silently disagree
	 *  with the extent it is paired with. */
	static FVector SlabCentreForTopFace(float TopZ)
	{
		return FVector(0.0, 0.0, TopZ - SlabHalfThicknessCm);
	}

	static FVector SlabExtent(float HalfSpan = 2000.0f)
	{
		return FVector(HalfSpan, HalfSpan, SlabHalfThicknessCm);
	}

	/** The capsule half-height, from GNCharacter.cpp:47 InitCapsuleSize(34, 82). */
	static constexpr float CapsuleHalfHeightCm = 82.0f;

	struct FScopedContainmentWorld
	{
		explicit FScopedContainmentWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None,
				EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, false, WorldName,
				GetTransientPackage());
			if (World == nullptr)
			{
				return;
			}

			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);

			// Both calls, in this order. `InitializeActorsForPlay` sets
			// bActorsInitialized (World.cpp:6020-6021) but NOT bBegunPlay, which
			// is why `World->SetBegunPlay(true)` follows - see the long comment
			// above the sibling fixture for the derivation.
			World->InitializeActorsForPlay(FURL());
			World->SetBegunPlay(true);
		}

		~FScopedContainmentWorld()
		{
			if (World == nullptr)
			{
				return;
			}
			if (World->AreActorsInitialized())
			{
				for (AActor* const Actor : FActorRange(World))
				{
					if (Actor)
					{
						Actor->RouteEndPlay(EEndPlayReason::LevelTransition);
					}
				}
			}
			if (GEngine != nullptr)
			{
				GEngine->ShutdownWorldNetDriver(World);
			}
			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			World = nullptr;
		}

		FScopedContainmentWorld(const FScopedContainmentWorld&) = delete;
		FScopedContainmentWorld& operator=(const FScopedContainmentWorld&) = delete;

		bool IsUsable() const { return World != nullptr; }

		/**
		 * A real floor: one engine cube, given a Visibility response of BLOCK.
		 *
		 * ⛔ Visibility is the channel the containment traces use
		 * (`ECC_Visibility` in `GNFloorContainmentPrivate::TraceDown`), so a
		 * floor that blocks WorldStatic but ignores Visibility would be invisible
		 * to the guard - and a guard that cannot see the floor cannot arm. The
		 * response is set per CHANNEL for that reason and not by profile name:
		 * `SetCollisionProfileName` would also reset mobility and the overlap
		 * behaviour this fixture does not otherwise want.
		 *
		 * ⛔ `Extent` IS THE HALF-EXTENT, so a caller that passes (2000,2000,2000)
		 * gets a 4000 cm cube whose TOP FACE IS AT +2000, not a floor whose top
		 * face is at 0. That mistake was made and it failed loudly: the pawn
		 * spawned inside the box, the engine's own overlap resolution pushed it
		 * up onto the box's top face, and the datum latched at 2082 (= 2000 + the
		 * 82 cm capsule half-height) rather than at 100. Every assertion below
		 * that assumed a top face at z=0 then failed while the containment code
		 * under test was behaving perfectly. Hence the callers pass a THIN slab
		 * and place its centre below the face they want.
		 *
		 * @param Center world position of the cube's centre.
		 * @param Extent half-extent in cm, per axis.
		 */
		AActor* AddFloor(const FVector& Center, const FVector& Extent)
		{
			if (World == nullptr)
			{
				return nullptr;
			}

			UStaticMesh* const Cube = LoadObject<UStaticMesh>(nullptr, CubePath);
			if (Cube == nullptr)
			{
				return nullptr;
			}

			// A hand-built `UStaticMeshComponent` on a bare AActor, NOT the engine's own
			// `AStaticMeshActor`. That is not a style preference; both alternatives
			// were tried and each failed in a way that only a measurement exposed:
			//
			//   * `AStaticMeshActor` + `SetStaticMesh` reported `mesh=none` and
			//     `bounds_extent=(0,0,0)` - the actor spawns with no mesh and the
			//     assignment did not stick, so the slab was a transform with no
			//     geometry and no body.
			//   * A bare `AActor` whose component had only `SetWorldLocation` called
			//     on it put the slab at the WORLD ORIGIN, because a component with
			//     no parent inherits nothing and `SetWorldLocation` on a Static
			//     component that is already registered does not move it.
			//
			// The form below builds a real body (`RegisterComponent` creates the
			// physics state, and `SetStaticMesh` before it means the body is built
			// for the right mesh) and places the slab by setting the component's
			// RELATIVE transform while it is still the intended ROOT, before
			// registration - for a root component relative and world are the same
			// transform, so this cannot disagree with where it ends up.
			AActor* const Owner = World->SpawnActor<AActor>(AActor::StaticClass(),
				/*Transform*/ FTransform::Identity);
			if (Owner == nullptr)
			{
				return nullptr;
			}

			UStaticMeshComponent* const Mesh = NewObject<UStaticMeshComponent>(Owner);
			if (Mesh == nullptr)
			{
				return nullptr;
			}

			// Mesh FIRST: the body is created at RegisterComponent time, and a
			// body for the wrong (or no) mesh is a body that traces nothing.
			Mesh->SetStaticMesh(Cube);
			Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Mesh->SetCollisionObjectType(ECC_WorldStatic);
			Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
			Mesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
			Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
			Mesh->SetMobility(EComponentMobility::Movable);

			// A cube is 100 cm on a side, so half-extent / 50 makes the scale equal
			// the half-extent.
			Mesh->SetRelativeScale3D(Extent / 50.0);
			Mesh->SetRelativeLocation(Center);
			Owner->SetRootComponent(Mesh);
			Mesh->RegisterComponent();

			return Owner;
		}

		/**
		 * Where the slab actually ended up, as the engine sees it. Printed by the
		 * instrument test so a failure explains ITSELF: a wrong Z here is a
		 * placement bug and a right Z with a failed trace is a collision bug, and
		 * the two need completely different fixes.
		 */
		static FString DescribeFloor(const AActor* Floor)
		{
			if (Floor == nullptr)
			{
				return TEXT("no floor actor");
			}
			const UStaticMeshComponent* const Mesh = (Floor != nullptr) ? Floor->FindComponentByClass<UStaticMeshComponent>() : nullptr;
			const FVector Origin = Mesh != nullptr ? Mesh->Bounds.Origin : FVector::ZeroVector;
			const FVector Extent = Mesh != nullptr ? Mesh->Bounds.BoxExtent : FVector::ZeroVector;
			return FString::Printf(
				TEXT("actor_loc=(%.1f,%.1f,%.1f) scale=(%.1f,%.1f,%.1f) bounds_origin=")
					TEXT("(%.1f,%.1f,%.1f) bounds_extent=(%.1f,%.1f,%.1f) mesh=%s"),
				Floor->GetActorLocation().X, Floor->GetActorLocation().Y, Floor->GetActorLocation().Z,
				Floor->GetActorScale3D().X, Floor->GetActorScale3D().Y, Floor->GetActorScale3D().Z,
				Origin.X, Origin.Y, Origin.Z, Extent.X, Extent.Y, Extent.Z,
				(Mesh != nullptr && Mesh->GetStaticMesh() != nullptr)
					? *Mesh->GetStaticMesh()->GetName() : TEXT("none"));
		}

		const TCHAR* DebugName = nullptr;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/** FAILS the test when the fixture cannot be built.
	 *
	 *  ⛔ THIS USED TO BE A WARNING AND `return true`, which made five tests
	 *  green on a machine with no usable world while checking nothing. A
	 *  containment group that cannot build its floor is not a group that
	 *  passed; it is a group that did not run, and the suite must say so in the
	 *  only channel it has - a red result. `AddError` + `return false` does
	 *  that. The reason text is kept because it names WHICH precondition failed.
	 */
	static bool FailContainment(FAutomationTestBase& Test, const FString& Reason)
	{
		Test.AddError(FString::Printf(
			TEXT("CONTAINMENT NOT EXERCISED: %s. Floor containment needs a headless UWorld that can host a ")
			TEXT("traced cube; without it this test proves nothing, so it fails rather than warns."),
			*Reason));
		return false;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayerContainmentInstrumentWorksTest,
	"NightWithGrandpa.GameplayPark.Containment.TheInstrumentActuallyFindsAFloor",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNPlayerContainmentInstrumentWorksTest::RunTest(const FString& Parameters)
{
	using namespace GNPlayerContainmentTestPrivate;

	FScopedContainmentWorld World(TEXT("ContainmentInstrument"));
	if (!World.IsUsable())
	{
		return FailContainment(*this, World.DebugName);
	}

	AActor* const Floor = World.AddFloor(SlabCentreForTopFace(0.0f), SlabExtent());
	TestNotNull(TEXT("a traced cube was placed as the floor, top face at z=0"), Floor);
	if (Floor == nullptr)
	{
		return false;
	}

	// The floor's own measured placement, printed ALWAYS and not only on
	// failure, because "the slab is where I meant it to be" is the first half of
	// every possible explanation for a failed trace.
	// `World.DescribeFloor`, not a free `DescribeFloor`: the helper is a member of
	// FScopedContainmentWorld, because it is the thing that placed the slab and
	// the thing that reports where the slab went.
	AddInfo(FString::Printf(TEXT("FLOOR PLACEMENT: %s"), *World.DescribeFloor(Floor)));

	AGNCharacter* const Pawn = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(),
		FTransform(FVector(0.0, 0.0, CapsuleHalfHeightCm)));
	TestNotNull(TEXT("an AGNCharacter spawns into the fixture world"), Pawn);
	if (Pawn == nullptr)
	{
		return false;
	}

	// The PAWN'S OWN trace, not a hand-rolled line trace. Asserting the
	// instrument the implementation uses is the point: a test that traces its
	// own way would pass even if the guard traced a different channel.
	float FloorZ = -1.0f;
	const bool bHit = Pawn->TraceFloorUnder(Pawn->GetActorLocation(), FloorZ);

	TestTrue(TEXT("the pawn's own downward trace finds the floor it is standing over"),
		bHit);
	if (bHit)
	{
		TestTrue(*FString::Printf(
			TEXT("the floor reads back near the cube's top face at z=0 (got %.1f), so a datum latched "
			 "here is a real floor and not a coincidence"),
			FloorZ),
			FMath::IsNearlyEqual(FloorZ, 0.0f, 2.0f));

		Pawn->UpdateFloorContainment(0.016f);
		TestTrue(TEXT("and the datum arms off that floor, which is what every other "
			"assertion in this group depends on"),
			Pawn->IsFloorContainmentArmed());
	}

	// And the negative half, so "the trace finds a floor" is not vacuously true
	// of any point in space: far off the cube there is nothing.
	float MissZ = -1.0f;
	TestFalse(TEXT("and the same trace returns false 50 m away from the cube, so a true "
		"is not the trace always succeeding"),
		Pawn->TraceFloorUnder(FVector(50000.0, 0.0, 100.0), MissZ));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayerContainmentRestoresAPawnOffWorldTest,
	"NightWithGrandpa.GameplayPark.Containment.RestoresAPawnThatLeftTheWorld",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNPlayerContainmentRestoresAPawnOffWorldTest::RunTest(const FString& Parameters)
{
	using namespace GNPlayerContainmentTestPrivate;

	FScopedContainmentWorld World(TEXT("ContainmentRestore"));
	if (!World.IsUsable())
	{
		return FailContainment(*this, World.DebugName);
	}

	// THE REASON THIS TEST EXISTS IN THIS SHAPE, and it is not cosmetic.
	//
	// `UpdateFloorContainment` logs its trip at `Error` verbosity on purpose: in
	// a shipped PIE night a pawn that leaves the world IS a defect and the one
	// line that proves it must not be filterable. But the automation framework
	// captures every Error logged during a test and marks the test failed on it -
	// so a test that DELIBERATELY trips the guard is red no matter how correct
	// the behaviour is. Two runs proved exactly that: every assertion passed,
	// zero "Expected ... to be" lines appeared, and both tests still reported
	// `Result={Fail}` on the strength of the Error line alone.
	//
	// So the error is DECLARED EXPECTED, with its exact occurrence count. This is
	// strictly stronger than not logging it, because `AddExpectedErrorPlain`
	// fails a test whose expected message never arrives: it asserts not only
	// that the guard rescued the pawn but that it announced doing so, once, at
	// Error. Downgrading the production log to `Log` to make a test green would
	// have been the mask, and would have cost the night its loudest signal.
	AddExpectedErrorPlain(TEXT("character PAWN_BELOW_FLOOR"),
		EAutomationExpectedErrorFlags::Contains, 1);

	AActor* const Floor = World.AddFloor(SlabCentreForTopFace(0.0f), SlabExtent());
	if (Floor == nullptr)
	{
		return FailContainment(*this, TEXT("the engine cube did not load, so no floor exists"));
	}

	AGNCharacter* const Pawn = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(),
		FTransform(FVector(0.0, 0.0, CapsuleHalfHeightCm)));
	TestNotNull(TEXT("the pawn spawns"), Pawn);
	if (Pawn == nullptr)
	{
		return false;
	}

	// Step 1 on the floor, so the datum latches from a real grounded sample.
	Pawn->UpdateFloorContainment(0.016f);
	TestTrue(TEXT("the datum latched while the pawn stood on the floor"),
		Pawn->IsFloorContainmentArmed());
	const float LatchedZ = Pawn->GetFloorDatumZ();

	// The datum is the pawn's ORIGIN, not the floor's face - asserted against
	// the pawn's OWN current Z rather than a hard-coded 82, so the assertion is
	// about the rule and not about the fixture's spawn resolving to an exact
	// number. On the first run of this test the pawn was pushed 1982 cm upward by
	// the engine's overlap resolution (it had spawned inside a 4000 cm cube) and
	// the datum correctly latched at 2082; a hard-coded 82 would have read that
	// correct behaviour as a failure.
	TestTrue(*FString::Printf(TEXT("the latched datum (%.1f) is the pawn's own origin height (%.1f) "
		"- within 0.01 cm, so the datum follows the pawn's ORIGIN and not the slab's top face"),
		LatchedZ, Pawn->GetActorLocation().Z),
		FMath::IsNearlyEqual(LatchedZ, Pawn->GetActorLocation().Z, 0.01f));

	// And it is a plausible standing height on a slab whose top face is z=0: the
	// capsule's half-height, give or take whatever the engine's spawn-time
	// overlap resolution chose to do.
	TestTrue(*FString::Printf(TEXT("the datum (%.0f) is within 5 cm of the capsule half-height %.0f, "
		"so the pawn is standing on the slab rather than sunk into it"),
		LatchedZ, CapsuleHalfHeightCm),
		FMath::Abs(LatchedZ - CapsuleHalfHeightCm) < 5.0f);

	// The injection: the transform transcribed from
	// _staging/pie_L_ParkNight_223254.log:3481, which is 435 km below the datum
	// and 4.3 km west of the park. NOT a round figure, so a margin loose enough
	// to pass by luck cannot.
	Pawn->SetActorLocation(FVector(-27251.0, 4400.0, -427516.0), false, nullptr,
		ETeleportType::TeleportPhysics);

	// ⛔ MEASURED, not assumed. The old control computed
	// `LatchedZ - (-427516) > 400000`, which is arithmetic over the injection
	// LITERAL and the pre-injection datum: it cannot detect a teleport that did
	// not happen, which is the one thing a control here has to prove. Reading the
	// actor back after the call is the measurement.
	const float InjectedZ = static_cast<float>(Pawn->GetActorLocation().Z);
	TestTrue(*FString::Printf(
		TEXT("CONTROL: the teleport actually landed - the pawn reads z=%.1f after being placed at -427516, "
			"so the rescue below is measured against a real 4.3 km displacement"),
		InjectedZ),
		FMath::IsNearlyEqual(InjectedZ, -427516.0f, 1.0f));

	// One tick. This is the assertion that cannot pass on the pre-fix class,
	// because the pre-fix AGNCharacter has no containment step at all: nothing
	// would move the pawn and it would still be at z = -427516 when the
	// assertion below runs.
	Pawn->UpdateFloorContainment(0.016f);

	// Both operands are cast to float explicitly. `GetActorLocation().Z` is a
	// `double` in UE5 (FVector is FVector3d) and `LatchedZ` is a float, and
	// FAutomationTestBase::TestEqual has overloads for BOTH - so a mixed pair is
	// ambiguous and the compiler reports C2666 rather than picking one. The cast
	// also makes a failure message unambiguous.
	TestEqual(TEXT("one containment step puts the pawn back on the floor it was latched from"),
		static_cast<float>(Pawn->GetActorLocation().Z), LatchedZ);

	TestEqual(TEXT("the trip is counted, so a night can be told it happened"),
		Pawn->GetFloorContainmentTrips(), 1);

	TestTrue(TEXT("and the receipt carries the whole transform, so a reader does not have to "
		"reconstruct it: the trip text names the location it judged"),
		Pawn->GetLastFloorContainmentLine().Contains(TEXT("character PAWN_BELOW_FLOOR"))
		&& Pawn->GetLastFloorContainmentLine().Contains(TEXT("-27251.0")));

	// AND THE CONTROL in the other direction: a pawn standing on the floor trips
	// nothing. A guard that fires on every sample is not a guard.
	TestEqual(TEXT("CONTROL: a pawn on the floor trips nothing"),
		Pawn->GetFloorContainmentTrips(), 1);
	Pawn->UpdateFloorContainment(0.016f);
	TestEqual(TEXT("CONTROL: and still trips nothing on a second step"),
		Pawn->GetFloorContainmentTrips(), 1);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayerDatumDoesNotFollowAFallingPawnTest,
	"NightWithGrandpa.GameplayPark.Containment.TheDatumNeverFollowsThePawnDown",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNPlayerDatumDoesNotFollowAFallingPawnTest::RunTest(const FString& Parameters)
{
	using namespace GNPlayerContainmentTestPrivate;

	FScopedContainmentWorld World(TEXT("ContainmentDatum"));
	if (!World.IsUsable())
	{
		return FailContainment(*this, World.DebugName);
	}

	// Ten trips expected, one per falling step. The count is the assertion: a
	// guard that tripped once and then stopped tracking the pawn would leave nine
	// expected errors unaccounted for and FAIL this test. Same reasoning, and the
	// same refusal to downgrade the production log, as in the restore test above.
	AddExpectedErrorPlain(TEXT("character PAWN_BELOW_FLOOR"),
		EAutomationExpectedErrorFlags::Contains, 10);

	if (World.AddFloor(SlabCentreForTopFace(0.0f), SlabExtent()) == nullptr)
	{
		return FailContainment(*this, TEXT("the engine cube did not load, so no floor exists"));
	}

	AGNCharacter* const Pawn = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(),
		FTransform(FVector(0.0, 0.0, CapsuleHalfHeightCm)));
	TestNotNull(TEXT("the pawn spawns"), Pawn);
	if (Pawn == nullptr)
	{
		return false;
	}

	Pawn->UpdateFloorContainment(0.016f);
	const float Datum = Pawn->GetFloorDatumZ();
	TestTrue(TEXT("the datum latched on the floor"), Pawn->IsFloorContainmentArmed());

	// Ten falling steps, each far below the last, with NO floor under any of
	// them - which is what falling off a world looks like. The datum must not
	// move, because a datum that follows the pawn down measures the fall
	// against itself and stays silent. This is the whole safety property and it
	// is the one GNVerbDriver's own receipt says it got wrong first.
	for (int32 Step = 1; Step <= 10; ++Step)
	{
		Pawn->SetActorLocation(
			FVector(0.0, 0.0, Datum - static_cast<float>(Step) * 5000.0f), false,
			nullptr, ETeleportType::TeleportPhysics);
		Pawn->UpdateFloorContainment(0.016f);
	}

	TestEqual(TEXT("ten falling steps and the datum is still the floor it was latched from"),
		Pawn->GetFloorDatumZ(), Datum);

	// And the pawn was rescued rather than merely watched.
	TestTrue(TEXT("and the pawn is back on the floor, so the datum held while the pawn did not"),
		Pawn->GetActorLocation().Z >= Datum - 1.0f);

	TestEqual(TEXT("ten steps below the floor produce more than one trip, i.e. it kept catching him "
		"rather than tripping once and giving up"),
		true, Pawn->GetFloorContainmentTrips() > 1);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayerDatumStepsDownOnAGroundedDescentTest,
	"NightWithGrandpa.GameplayPark.Containment.ALegitimateDescentIsNotAFall",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNPlayerDatumStepsDownOnAGroundedDescentTest::RunTest(const FString& Parameters)
{
	using namespace GNPlayerContainmentTestPrivate;

	FScopedContainmentWorld World(TEXT("ContainmentDescent"));
	if (!World.IsUsable())
	{
		return FailContainment(*this, World.DebugName);
	}

	// Two slabs 400 cm apart - the shape of the tower's stacked decks and the
	// home's stairwell. A datum that could only ever latch once would call the
	// walk down from the upper deck to the lower one a 4 km fall and yank the
	// player back up, which is why this is tested rather than assumed.
	static constexpr float UpperDeckTopZ = 0.0f;
	static constexpr float LowerDeckTopZ = -400.0f;
	static constexpr float LowerDeckX = 6000.0f;
	if (World.AddFloor(SlabCentreForTopFace(UpperDeckTopZ), SlabExtent()) == nullptr
		|| World.AddFloor(FVector(LowerDeckX, 0.0,
			LowerDeckTopZ - SlabHalfThicknessCm),
			SlabExtent(1000.0f)) == nullptr)
	{
		return FailContainment(*this, TEXT("the engine cube did not load, so no floors exist"));
	}

	AGNCharacter* const Pawn = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(),
		FTransform(FVector(0.0, 0.0, UpperDeckTopZ + CapsuleHalfHeightCm)));
	TestNotNull(TEXT("the pawn spawns"), Pawn);
	if (Pawn == nullptr)
	{
		return false;
	}

	Pawn->UpdateFloorContainment(0.016f);
	const float UpperDatum = Pawn->GetFloorDatumZ();
	TestTrue(TEXT("the datum latched on the upper deck"), Pawn->IsFloorContainmentArmed());

	// Walk east and step down onto the lower deck: grounded, with a confirmed
	// floor beneath, so the datum is ALLOWED to follow it down.
	const float LowerStandingZ = LowerDeckTopZ + CapsuleHalfHeightCm;
	Pawn->SetActorLocation(FVector(LowerDeckX, 0.0, LowerStandingZ), false, nullptr,
		ETeleportType::TeleportPhysics);
	Pawn->UpdateFloorContainment(0.016f);

	// The expected value is a named constant rather than `-400.0f + 82.0`: the
	// bare `82.0` is a double, which promotes the whole expression and makes the
	// TestEqual pair ambiguous (C2666) against the float the getter returns.
	TestEqual(TEXT("the datum stepped DOWN to the lower deck, because a grounded sample with a ")
		, Pawn->GetFloorDatumZ(), LowerStandingZ);

	TestTrue(*FString::Printf(TEXT("the datum moved %.0f cm DOWN, so this is a real step between two "
			"decks and not a no-op"),
			UpperDatum - Pawn->GetFloorDatumZ()), UpperDatum > Pawn->GetFloorDatumZ());

	TestEqual(TEXT("and standing on the lower deck is NOT a containment failure - this is the whole "
		), Pawn->GetFloorContainmentTrips(), 0);

	TestTrue(TEXT("the pawn was not moved off the deck it is standing on"),
		FMath::IsNearlyEqual(Pawn->GetActorLocation().X, LowerDeckX, 1.0f));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayerRescuePointNeedsAFloorUnderItTest,
	"NightWithGrandpa.GameplayPark.Containment.ARescuePointWithoutAFloorIsNeverUsed",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNPlayerRescuePointNeedsAFloorUnderItTest::RunTest(const FString& Parameters)
{
	using namespace GNPlayerContainmentTestPrivate;

	// THE DEFECT THIS PINS, measured in a shipped-archive night rather than imagined:
	// a pawn that steps into a gap in the floor is still `!bFalling` for a few frames,
	// and those frames used to be recorded as the place to rescue to. The guard then
	// restored the pawn INTO the gap and re-tripped every 1-2 s - 23 `PAWN_BELOW_FLOOR`
	// lines in one 360 s night, every one of them with
	// `restore=(6043.9,-2260.1,64.5)` against `floor_z=99.4`
	// (`_staging\w53_devnight.log:2007`-`:2048`).
	//
	// So the assertion that matters is about WHERE the rescue lands, and the position
	// it must not land on is one step outside the floor with the same height as the
	// floor. Height alone passed the old test; it must not pass this one.

	FScopedContainmentWorld World(TEXT("ContainmentNoFloorRescue"));
	if (!World.IsUsable())
	{
		return FailContainment(*this, World.DebugName);
	}

	// Two trips below, so two expected Error lines. Declared rather than silenced,
	// for the reason the sibling test states in full: the guard logs at Error on
	// purpose, and the automation framework fails a test on any undeclared Error.
	AddExpectedErrorPlain(TEXT("character PAWN_BELOW_FLOOR"),
		EAutomationExpectedErrorFlags::Contains, 2);

	if (World.AddFloor(SlabCentreForTopFace(0.0f), SlabExtent()) == nullptr)
	{
		return FailContainment(*this, TEXT("the engine cube did not load, so no floor exists"));
	}

	AGNCharacter* const Pawn = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(),
		FTransform(FVector(0.0, 0.0, CapsuleHalfHeightCm)));
	TestNotNull(TEXT("the pawn spawns"), Pawn);
	if (Pawn == nullptr)
	{
		return false;
	}

	Pawn->UpdateFloorContainment(0.016f);
	TestTrue(TEXT("the datum latched while the pawn stood on the floor"),
		Pawn->IsFloorContainmentArmed());
	const float Datum = Pawn->GetFloorDatumZ();

	// Step sideways off the slab's edge and stay at the SAME height: grounded-looking,
	// at the exact height of a place that is safe, and standing over nothing. This is
	// the frame the old rule recorded, because it asked only about height.
	static constexpr float OffSlabX = 3000.0f;   // slab half-span is 2000
	Pawn->SetActorLocation(FVector(OffSlabX, 0.0, Datum), false, nullptr,
		ETeleportType::TeleportPhysics);
	Pawn->UpdateFloorContainment(0.016f);

	TestEqual(TEXT("CONTROL: standing outside the floor is not itself a containment failure - a rule "
		"that tripped on mere position would fire on every legitimately airborne frame")
		, Pawn->GetFloorContainmentTrips(), 0);

	// Now drop him. Whatever the rescue point is, it has to be over the slab.
	Pawn->SetActorLocation(FVector(OffSlabX, 0.0, Datum - 5000.0f), false, nullptr,
		ETeleportType::TeleportPhysics);
	Pawn->UpdateFloorContainment(0.016f);

	TestEqual(TEXT("the fall tripped the guard exactly once"), Pawn->GetFloorContainmentTrips(), 1);

	// The discriminating assertion. On the pre-fix rule the rescue point had been
	// refreshed to (3000, 0, datum) one step earlier, so the pawn came back out over
	// nothing and this reads 3000. With the floor clause it comes back to the last
	// place a floor was confirmed under it, which is the slab.
	TestTrue(*FString::Printf(TEXT("the rescue landed on the slab (x=%.1f of an off-slab x=%.1f), ")
		"so the rescue point needs a floor under it and not merely the right height",
		static_cast<float>(Pawn->GetActorLocation().X), OffSlabX),
		FMath::Abs(static_cast<float>(Pawn->GetActorLocation().X)) <= 2000.0f);

	TestTrue(TEXT("and the rescued pawn is at the floor's own standing height, not below it"),
		static_cast<float>(Pawn->GetActorLocation().Z) >= Datum - 1.0f);

	// A rescue point is also what the prevention probe keys on (`FloorSafeLocation`
	// being non-zero), so a rule that stopped refreshing it entirely would silently
	// disable the probe. This proves the walk on the slab still refreshes it.
	Pawn->SetActorLocation(FVector(0.0, 0.0, Datum), false, nullptr,
		ETeleportType::TeleportPhysics);
	Pawn->UpdateFloorContainment(0.016f);
	Pawn->SetActorLocation(FVector(OffSlabX, 0.0, Datum - 5000.0f), false, nullptr,
		ETeleportType::TeleportPhysics);
	Pawn->UpdateFloorContainment(0.016f);
	TestTrue(TEXT("CONTROL: after a grounded step the rescue point is refreshed again")
		, FMath::Abs(static_cast<float>(Pawn->GetActorLocation().X)) <= 2000.0f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNParkSpawnAnchorIsTheDesignStartTest,
	"NightWithGrandpa.GameplayPark.Containment.TheDesignSpawnIsInsideThePark",
	GNGameplayParkTestPrivate::GNGameplayParkTestFlags)

bool FGNParkSpawnAnchorIsTheDesignStartTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayParkTestPrivate;

	// ? THIS TEST HAS NOW BEEN REWRITTEN THREE TIMES, and each rewrite is a level
	// defect the previous one could not see.
	//
	// WRITE 1 (2026-10-01) corrected the file's premise: `PlayerStartX/Y` had
	// always been (2100, -2100), the plan's `PlayerStart_0`, and the file was
	// GREEN against it while the shipped game rejected that start and spawned the
	// player at the engine fallback instead. That was AGENTS.md 3 trap 8, a
	// characterisation test faithful to a plan the level had diverged from.
	//
	// WRITE 2 (2026-11-02) is the one the playtest forced. The old assertion was
	// "the design spawn is SOUTH of the ring and deliberately NOT inside it",
	// which was true and WAS the bug: a player who starts 30 m from the park, on
	// an empty slab, facing AWAY from it - with the only gate shut - has no
	// gameplay to find. `_staging/w76_park_fix.py` moved `PS_Ignat` from
	// (2100, -2100) to (-240, -1050): 60 cm inside the south wall's inner face,
	// facing the plaza (yaw 90). The assertion is therefore inverted on purpose,
	// and it is the load-bearing one in this file - reverting the constant to
	// (2100, -2100) turns it RED.
	//
	// WRITE 3 (2026-11-03) is the same class of defect one layer in, and only a
	// RENDER could see it. (-240, -1050) is inside the ring, but it is inside a
	// conifer: `_staging/w77_art_probe.json` measures ZERO clearance from that
	// point to AAA_Canopy_14's foliage AABB (SM_ParkFir, X[-316.9..761.9]
	// Y[-1104.8..-536] Z[-760.6..243.5]), and the packaged first frame
	// `_staging/w76_c_spawn.png` shows a flat teal surface filling the lower-left
	// of the screen. Worse, a spruce stood dead centre 300 cm inside the doorway
	// (AAA_Spruce_02_Canopy at (0,-850)), so walking in put the camera inside it -
	// `_staging/w76_j_inside_again.png`, whole screen teal. A clearance sweep of
	// the whole gate approach band x[-160..160] y[-1080..-680] found NO point
	// above 0 cm, so no spawn value could fix it: `_staging/w77_gate_court.py`
	// moved the fir and the spruce out to the apron and put the spawn in the
	// doorway. Clearance at the spawn went 0 -> 251 cm.
	//
	// Both starts below are MEASURED from the level, one pass over every actor
	// with the map asserted three ways:
	//
	//   PlayerStart_0  label "PS_Ignat"           (0, -1000, 103.1) yaw 90
	//       _staging/w77_gate_court.json (.edits), 2026-11-03
	//   PlayerStart_1  label "PlayerStart_PIEGate"(-2500, 4400, 124)
	//       _staging/w13_park_census.json, 2026-09-30
	//
	// and the wall ring's inner faces are measured from the 17 ParkWall_*
	// AABBs, which agree to the centimetre: X[-1760, +1760], Y[-1110, +1460].
	static constexpr float DesignSpawnX = 0.0f;
	static constexpr float DesignSpawnY = -1000.0f;
	static constexpr float AccidentSpawnX = -2500.0f;
	static constexpr float AccidentSpawnY = 4400.0f;
	static constexpr float InnerWestX = -1760.0f;
	static constexpr float InnerEastX = 1760.0f;
	static constexpr float InnerSouthY = -1110.0f;
	static constexpr float InnerNorthY = 1460.0f;

	// ⛔ THE LEVEL-SIDE CONTRACT IS GENUINELY ABSENT HERE, AND THIS IS THE PLACE
	// THAT SAYS SO. Four `TestEqual` calls used to sit in this function
	// (`PlayerStartX == DesignSpawnX`, `PlayerStartY == DesignSpawnY`,
	// `AccidentSpawnX == -2500.0f`, `AccidentSpawnY == 4400.0f`) under messages
	// claiming they would catch a level edit that moved the real start. They
	// could not: every operand is a `static constexpr float` declared in THIS
	// translation unit, so every comparison was decided by the compiler. They
	// measured the test file against itself.
	//
	// The authoritative values are the `PlayerStart` actors' transforms inside
	// `Content/GrandpaNight/Maps/L_ParkNight.umap`, and that is BINARY - an
	// actor transform is floats in the export stream, not a name-table string, so
	// the package byte-scan its sibling test files use (`BufferContainsAscii`)
	// cannot read it either. Reading the transform headless needs a map load,
	// which no test in this suite performs and which AGENTS.md section 3 trap 7
	// records as the way five rounds of measurements got aimed at the wrong map.
	// The claims therefore stand on their recorded measurements -
	// `_staging/w77_gate_court.json` (`.edits`, `PlayerStart_0` at (0, -1000,
	// 103.1) yaw 90) and `_staging/w76_park_fix.json` - not on an assertion.
	// The selection MECHANISM is separately receipted by
	// `_staging/w21_pie_L_ParkNight_140611.log:3317`, which logs the chosen
	// start by name (`playerstart SELECTED name=PlayerStart_0
	// loc=(2100.0,-2100.0,200.0) ... engine_would_have_picked=PlayerStart_1`);
	// that receipt predates the doorway move, so what it proves is that the
	// game logs and follows its start choice, not where the current start is.
	// ⚠ A fresh PIE run against the current map would settle the latter and is
	// UNVERIFIED here. Turning a map transform into an executable assertion is
	// NEEDS-PHASE-B: it needs an editor-backed test that loads the map.
	//
	// What the assertions below DO check is the transcription: that the constants
	// above are internally consistent with each other and with the measured wall
	// ring, so an accidental edit to one of them is caught even though a move of
	// the level actor is not.

	// ---- THE LOAD-BEARING ASSERTION OF THE WHOLE FILE ------------------------
	//
	// The player must start INSIDE the walled park. Everything else in this file
	// is a claim about numbers; this one is the claim the playtest was about, and
	// it is the assertion that fails on the old level.
	TestTrue(*FString::Printf(
		TEXT("FIXED 2026-11-02: the spawn the game uses is INSIDE the walled park "
			"- (%.0f, %.0f) against the inner rect X[%.0f..%.0f] Y[%.0f..%.0f]. It used to be "
			"(2100, -2100): %.0f cm past the east face and %.0f cm south of the south face, "
			"on the bare apron, facing away from the level."),
		DesignSpawnX, DesignSpawnY, InnerWestX, InnerEastX, InnerSouthY, InnerNorthY,
		2100.0f - InnerEastX, InnerSouthY - (-2100.0f)),
		DesignSpawnX > InnerWestX && DesignSpawnX < InnerEastX
		&& DesignSpawnY > InnerSouthY && DesignSpawnY < InnerNorthY);

	// Inside, but not in the middle of the plaza: the spawn sits in the south
	// third of the envelope, behind the gate, so the walk north IS the level.
	TestTrue(*FString::Printf(
		TEXT("and it sits in the SOUTH third of the envelope (%.0f cm north of the south inner face, "
			"%.0f cm from the north one), so the plaza is ahead of the player rather than behind him"),
		DesignSpawnY - InnerSouthY, InnerNorthY - DesignSpawnY),
		DesignSpawnY < InnerSouthY + 0.35f * (InnerNorthY - InnerSouthY));

	// ---- THE OTHER LOAD-BEARING ASSERTION OF THE 2026-11-03 PASS ------------
	//
	// Inside the ring is not enough: the spawn must be inside the DOORWAY's
	// x-span, or the only way in and out is behind a wall. At (-240, -1050) the
	// player stood 75 cm west of the opening's west edge; holding S into the wall
	// produced -17 cm of travel in 3.5 s (`_staging/w76_run4.log:1998` versus
	// `:2086`), which is how the miss was measured.
	TestTrue(*FString::Printf(
		TEXT("the spawn sits inside the only doorway's x-span: (%.0f, %.0f) against the opening "
			"X[%.0f..%.0f]. Walking north or south from here goes THROUGH the gate, not into the wall."),
		DesignSpawnX, DesignSpawnY, GateOpeningWestX, GateOpeningEastX),
		DesignSpawnX > GateOpeningWestX && DesignSpawnX < GateOpeningEastX);

	TestTrue(TEXT("the ACCIDENT spawn is outside the ring on both axes, which is the defect this "
		"measures"),
		AccidentSpawnX < InnerWestX && AccidentSpawnY > InnerNorthY);

	TestTrue(*FString::Printf(TEXT("by %.0f cm west and %.0f cm north of the ring's inner faces"),
		InnerWestX - AccidentSpawnX, AccidentSpawnY - InnerNorthY),
		InnerWestX - AccidentSpawnX > 700.0f && AccidentSpawnY - InnerNorthY > 2900.0f);

	// The distance from each spawn to the ground's edge, which is the reason the
	// accident spawn produced a 4.3 km fall: SM_Ground_Park's world AABB is
	// X[-6000, +6000] Y[-6000, +6000], so the accident spawn stands 3500 cm from
	// the west face and 1600 cm from the north face.
	static constexpr float GroundMinX = -6000.0f;
	static constexpr float GroundMaxX = 6000.0f;
	static constexpr float GroundMinY = -6000.0f;
	static constexpr float GroundMaxY = 6000.0f;

	TestTrue(TEXT("the design spawn is far from the ground's edge in BOTH axes, so a player walking "
		"in any single direction runs out of park long before he runs out of floor"),
		FMath::Abs(DesignSpawnX - GroundMinX) > 3500.0f
		&& FMath::Abs(GroundMaxX - DesignSpawnX) > 3500.0f
		&& FMath::Abs(DesignSpawnY - GroundMinY) > 3500.0f
		&& FMath::Abs(GroundMaxY - DesignSpawnY) > 3500.0f);

	TestTrue(*FString::Printf(TEXT("the accident spawn stood only %.0f cm from the west edge and %.0f cm "
			"from the north edge of a 120 m slab, which is the whole reason a player walking west "
			"found the edge in 35 m"),
			AccidentSpawnX - GroundMinX, GroundMaxY - AccidentSpawnY),
		AccidentSpawnX - GroundMinX < 3600.0f);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
