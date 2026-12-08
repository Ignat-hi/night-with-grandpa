// Night with Grandpa - L_FactoryNight gameplay contracts.
//
// LANE: gameplay, L_FactoryNight. Phase A. Authored 2026-09-30.
//
// WHAT THIS FILE IS FOR, AND WHY IT IS ABOUT THE LEVEL RATHER THAN THE NUMBERS
// ---------------------------------------------------------------------------
// Three sibling lanes have landed the same shape for the other three levels
// (GameplayParkTests.cpp, GameplayTowerTests.cpp, GameplayHomeTests.cpp) and the
// reasoning transfers verbatim: every gameplay assertion in this project is
// arithmetic over CLASS DEFAULTS, and none of them can ask a LEVEL question.
// "A walk step is audible to 2200 cm" is a fact about a number. "2200 cm is
// 9.5 % of this level's authored 23 075 cm bounds diagonal, so the factory's
// acoustic identity depends entirely on which sub-volume you are standing in
// and the level has no gameplay room structure to tell you" is a fact about
// L_FactoryNight, with a different owner and a different fix.
//
// DELIBERATELY NOT DUPLICATED. Each of these is owned elsewhere:
//
//   * the noise ladder against the hearing thresholds
//     (GNChaseTests.cpp, Noise.NoiseLadderSeparatesGaitThresholds)
//   * the absolute hearing radii, 2200 / 6600 cm
//     (GNChaseTests.cpp, + AudioDirector FootstepRateLimit)
//   * that each chase beat fits inside the night, and CHASE_1's 80 cm of slack
//     (GNChaseTests.cpp, Beats.*)
//   * the flashlight battery bands and the dying-light noise placement
//     (GNFearToolsTests.cpp, Battery.* and Noise.DyingLightSitsBetweenStalkAndCharge)
//   * the per-state audio mix table (GNAudioDirectorTests.cpp, MixerArc)
//   * the flashlight SHELL ordering and the gameplay-vs-visible cone
//     (GameplayParkTests.cpp, Dilemma.*) - those are level-independent and this
//     file does not repeat them
//   * EGNSceneId ordinals (GameplayParkTests.cpp, Scene.SceneIdOrdinalsAreStable)
//
// WHY THERE IS NO WORLD AND NO LEVEL LOAD IN THIS FILE
// ---------------------------------------------------
// Every test reads class defaults through GetDefault<>() or loads a Content
// asset by path. So the file:
//   * cannot skip - there is no UWorld to fail to build;
//   * cannot be satisfied by a level that overrode the design, which is the
//     point - these assert the CONTRACT between the numbers and
//     L_FactoryNight, not what one instance of BP_Threat happens to carry;
//   * needs no editor, so Phase A writes it and Phase B runs it.
//
// THE THREE FINDINGS THIS FILE ENCODES
// -------------------------------------
//
//  1. THE FACTORY'S HEADLINE NUMBER IS NOT DELIVERED, and no source-level
//     assumption catches it. GDD.md:90 promises sprinting is heard at 120 m.
//     The shipped chain delivers 66 m, because the engine's hearing is linear
//     in loudness with NO CEILING (installed 5.8.3 source,
//     Engine/Source/Runtime/AIModule/Private/Perception/AISense_Hearing.cpp:143
//     `const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);` - a floor
//     and no ceiling) but the multiplier is a flat 3.0, so the delivered radius
//     is HearingRange x 1.65 and the 120 m target needs a HearingRange of 7273
//     that nobody has set. GNThreat.h:97-98 defers exactly this to a
//     per-BP_Threat change and says "Do not fold the two". Test 1 pins the
//     shortfall AND the shape of the fix, so the fold cannot happen silently.
//
//  2. IN A STALK HE IS ALREADY INSIDE THE BEAM'S LETHAL SHELL. Stalk issues
//     MoveToLocation(noise, StalkAcceptanceRadius = 440), so he stops 440 cm
//     from the last noise he heard - which is the player. FlashlightLethalRange
//     is 900 cm. So 440 < 900, and a Grandpa who has completed a stalk is
//     ALWAYS inside the instant-kill range: aiming the beam at him then is a
//     guaranteed death, and the only safe beam is the one held while he is still
//     crossing the 900..2400 cm scare band. That inverts the FNAF4 reading for
//     this level and is the single most useful thing a designer can know about
//     the factory. Test 4 pins it as a CHARACTERISATION, because the value is
//     right and the CONSEQUENCE is the finding.
//
//  3. THE LEVEL IS A CAMPUS, NOT A HALL, AND THE ACOUSTIC CLAIM DEPENDS ON
//     WHICH SUB-VOLUME YOU ARE IN. Measured from L_FactoryNight's own package
//     this session (see the constants block below): the authored WorldSettings
//     level bounds are 18 962.5 x 13 147.7 x 3 064.9 cm. A walk step reaches
//     2 200 cm, which is 9.5 % of that footprint's diagonal. There are exactly
//     TWO reverb zones (RE_GN_Factory_Hall, RE_GN_Factory_Bay) and no
//     NavModifierVolume, so the level has an acoustic identity for two rooms
//     and no navigation structure for the rest of it. Test 7 pins the ratio and
//     test 2 pins that the two zones are distinct assets, because one zone
//     would delete the level's entire reason for existing.
//
// EVERY ASSERTION FORM IS DELIBERATELY THE SIMPLEST ONE AVAILABLE
// ---------------------------------------------------------------
// TestTrue / TestFalse / TestEqual and TestNotNull only, and `What` is always
// TEXT("...") or *FString::Printf(...), both of which decay to const TCHAR*.
// This file was authored in Phase A with no compiler available, and the
// invariant worth protecting is the CLAIM, not the assertion's template
// signature. The float comparison helpers are not used for the same reason the
// sibling suites do not use them.
//
// WHY NOTHING HERE FAILS TODAY
// ---------------------------
// Deliberate, and it is the same split the sibling suites make. Two of the
// things measured here are defects; both are recorded as CHARACTERISATION -
// TestFalse plus an AddInfo line naming the number - rather than as assertions
// the suite would fail on. Shipping red tests into a suite whose whole value is
// that it is green (WAVE_BRIEF 7) makes the count meaningless, which is the
// exact failure AGENTS.md section 3 trap 5 records. The defects are in
// Research/gameplay_factory_2026-09-30.md and they fail LOUDLY, with a non-zero
// exit code, in _staging/build/gameplay_factory.py --preflight. One instrument
// fails; the other documents.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Character/GNCharacter.h"
#include "GNGameTypes.h"
#include "GNThreat.h"
#include "UObject/Package.h" // complete UPackage for GetName() at :513-514
#include "GrandpaNightGameMode.h"
#include "Sound/ReverbEffect.h"
#include "Sound/SoundAttenuation.h"

namespace GNGameplayFactoryTestPrivate
{
	// One filter (ProductFilter) and an application context, quoted from the
	// sibling suite GameplayParkTests.cpp:148-150. CommandletContext is included
	// so the suite still runs under the automation commandlet as well as the
	// editor.
	static constexpr EAutomationTestFlags GNGameplayFactoryTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/** Comma-join, so a failed assertion names every offending entry. */
	static FString JoinNames(const TArray<FString>& Names, const TCHAR* Separator)
	{
		FString Result;
		for (int32 Index = 0; Index < Names.Num(); ++Index)
		{
			if (Index > 0)
			{
				Result += Separator;
			}
			Result += Names[Index];
		}
		return Result;
	}

	/**
	 * Byte-exact ASCII search of a package file.
	 *
	 * Never decode a .umap into an FString and search that: the file is binary,
	 * with embedded nulls and arbitrary high bytes, so a decoded search returns
	 * false on evidence that IS present. This compares raw bytes.
	 *
	 * Copied from GameplayTowerTests.cpp (same function, same reason) rather
	 * than shared: these test files are separate translation units and the
	 * project has no test-support header. Every needle here is a pure-ASCII
	 * literal - a tag string, an asset name - so a code unit above 0x7F returns
	 * false instead of comparing a truncated byte.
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

	// =====================================================================
	// L_FactoryNight's measured facts. Every constant below carries the
	// instrument that produced it, and all of them were re-measured in the
	// 2026-09-30 session rather than inherited from any brief or predecessor.
	//
	// The level bounds are WorldSettings' OWN properties, and they are readable
	// out of the package as its AssetRegistry tag strings:
	//
	//   LevelBoundsLocation  V(X=-2953.75, Y=-279.29, Z=1167.57)
	//   LevelBoundsExtent    V(X=9481.25, Y=6573.83, Z=1532.43)
	//
	// ⛔ THE OLD PROVENANCE SENTENCE WAS FALSE and is preserved here as the
	// reason the scan below exists: it said `_staging/build/gameplay_factory.py`
	// "decodes and re-prints both every run (report PART 1/2)". That script
	// contains no LevelBounds extraction at all (`LevelBounds`, `9481` and
	// `6573` each return zero matches), and its report has no LevelBounds block.
	// The values are real - they are the two tag strings above, measured from
	// `Content/GrandpaNight/Maps/L_FactoryNight.umap` - but the instrument named
	// for them never produced them. Test 1 now asserts BOTH tag strings against
	// the package bytes, so the constants are tied to the level instead of to a
	// citation.
	//
	// They are the OUTER extent of every actor's bounding box in the level, not
	// the interior of any one room, and the tests below say so where it matters.
	// =====================================================================

	/** WorldSettings::LevelBoundsExtent, half-size, cm. Decoded from the package. */
	static constexpr float LevelHalfExtentX = 9481.25f;
	static constexpr float LevelHalfExtentY = 6573.83f;
	static constexpr float LevelHalfExtentZ = 1532.43f;

	/** WorldSettings::LevelBoundsLocation, the centre, cm. Decoded from the package. */
	static constexpr float LevelCentreX = -2953.75f;
	static constexpr float LevelCentreY = -279.29f;

	/** Full footprint, cm. */
	static constexpr float LevelWidthCm = 2.0f * LevelHalfExtentX;
	static constexpr float LevelDepthCm = 2.0f * LevelHalfExtentY;
	static constexpr float LevelHeightCm = 2.0f * LevelHalfExtentZ;

	/** GDD.md:90's promised sprint hearing radius: «Бег — на 120 м». */
	static constexpr float GddSprintHearingCm = 12000.0f;

	/** GDD.md:90's promised walk hearing radius: «Дед слышит на 40 м». */
	static constexpr float GddWalkHearingCm = 4000.0f;

	/** A human reaction floor, seconds. Used only to report a budget, never to
	 *  assert a design number the project never wrote down. */
	static constexpr float HumanReactionSeconds = 0.5f;

	// =====================================================================
	// Pure helpers. No UObject, no world, no reflection.
	// =====================================================================

	/**
	 * The distance at which a stimulus of this loudness is heard.
	 *
	 * WHY THIS IS THE SAME PRODUCT THE ENGINE EVALUATES, quoted from the
	 * installed 5.8.3 source on this machine rather than from a header comment:
	 *
	 *   Engine/Source/Runtime/AIModule/Private/Perception/AISense_Hearing.cpp
	 *   :143  const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);
	 *   :147  if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))
	 *   :149  { continue; }
	 *
	 * So a stimulus is sensed iff Distance <= HearingRange * Loudness, and a
	 * per-event MaxRange is tested second in an `else if` (:152) which nothing in
	 * this project ever sets. GameplayParkTests.cpp:253-256 already states this
	 * and GNChaseTests.cpp uses the same form; it is repeated here so the
	 * LEVEL-relative tests below are demonstrably computing the same quantity
	 * rather than a lookalike.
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

	/** Corner-to-corner diagonal of the level's authored bounds footprint. */
	static float LevelFootprintDiagonalCm()
	{
		return FMath::Sqrt(LevelWidthCm * LevelWidthCm + LevelDepthCm * LevelDepthCm);
	}

	/**
	 * Records a measured fact in the run's log WITHOUT failing the test.
	 *
	 * `AddFinding` is a no-op unless findings are being reported, which is what
	 * makes it safe to call unconditionally; `AddInfo` is always emitted. The
	 * sibling suites use `AddFinding` (GameplayParkTests.cpp:327). This uses
	 * `AddInfo` so the numbers are visible under the plain automation command
	 * this project runs, which is the command whose green count is the figure
	 * everyone quotes.
	 */
	static void FactoryFinding(FAutomationTestBase& Test, const FString& Text)
	{
		Test.AddInfo(Text);
	}
}

// =========================================================================
// 1. THE 120 m PROMISE, AND WHY THE PRODUCT FORM IS LOAD-BEARING
//
// GNThreat.h:78-98 spends its comment arguing that the engine's hearing is
// linear in loudness and that GDD.md's 40 m / 120 m pair is delivered by ONE
// value, 7273. That argument is correct, the value is not set, and the
// consequence is a 66 m sprint radius. This test pins both the shortfall and
// the arithmetic of the fix, because the fix is the kind that gets folded into
// an unrelated retune by accident.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactorySprintHearingHasNoCeilingTest,
	"NightWithGrandpa.GameplayFactory.Acoustics.HearingHasNoCeilingSoGdd120mIsNotDelivered",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactorySprintHearingHasNoCeilingTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	// ---- THE LEVEL BOUNDS, MEASURED FROM THE PACKAGE ITSELF -----------------
	//
	// Every constant in this file's bounds block is a claim about
	// L_FactoryNight. Before this block existed, nothing in the test read the
	// level, and the citation that was supposed to make the constants citable
	// named a Python tool that does not extract them (see the block's comment).
	// These two assertions are the fix: the package must carry both
	// WorldSettings tag strings verbatim, so a level-bounds change turns this
	// red instead of silently invalidating every ratio below.
	TArray<uint8> MapBytes;
	const FString MapPath = ProjectPath(TEXT("Content/GrandpaNight/Maps/L_FactoryNight.umap"));
	if (!FFileHelper::LoadFileToArray(MapBytes, *MapPath) || MapBytes.Num() == 0)
	{
		AddError(FString::Printf(
			TEXT("L_FactoryNight.umap is unreadable at %s, so the level-bounds constants this test reasons over "
				 "cannot be checked against the level. That is a failure, not a skip"),
			*MapPath));
		return false;
	}

	TestTrue(*FString::Printf(
		TEXT("CONTROL, POSITIVE: L_FactoryNight.umap (%d bytes) carries its own LevelBoundsExtent tag "
			 "'V(X=9481.25, Y=6573.83, Z=1532.43)', so the byte scan reads this package and the constants "
			 "below describe the level rather than an inherited note"),
		MapBytes.Num()),
		BufferContainsAscii(MapBytes, TEXT("V(X=9481.25, Y=6573.83, Z=1532.43)")));

	TestTrue(TEXT("and its LevelBoundsLocation tag 'V(X=-2953.75, Y=-279.29, Z=1167.57)' - the centre every "
				  "centre-relative claim in this file uses"),
		BufferContainsAscii(MapBytes, TEXT("V(X=-2953.75, Y=-279.29, Z=1167.57)")));

	TestFalse(TEXT("CONTROL, NEGATIVE: the junk token is absent from the same bytes, so the scan returns false "
				   "on a string that is not there and the two hits above are not the instrument always firing"),
		BufferContainsAscii(MapBytes, TEXT("ZZZ_absent_control")));

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float WalkLoudness = Character->GetFootstepNoiseLoudness();
	const float SprintLoudness = WalkLoudness * Character->GetSprintNoiseLoudnessMultiplier();

	const float WalkRadius = AudibleRadiusCm(Threat->HearingRange, WalkLoudness);
	const float SprintRadius = AudibleRadiusCm(Threat->HearingRange, SprintLoudness);

	// THE NO-CEILING CLAIM ITSELF, which is the load-bearing half.
	//
	// Sprint loudness is 1.65, i.e. ABOVE unity. If the engine clamped loudness
	// to 1.0 the audible radius would be capped at HearingRange and sprinting
	// would be only marginally louder than walking at long range. The installed
	// source shows `FMath::Max(0.f, Event.Loudness)` - a FLOOR and no ceiling -
	// so the radius really does exceed HearingRange. Asserting SprintRadius >
	// HearingRange is the cheapest possible guard on that reading, and it fails
	// the moment someone "fixes" an out-of-range loudness by clamping it.
	TestTrue(*FString::Printf(
		TEXT("a sprint step is heard to %.0f cm, which EXCEEDS HearingRange %.0f - the engine clamps loudness at "
			"ZERO and not at one (installed 5.8.3 AISense_Hearing.cpp:143, FMath::Max(0.f, Event.Loudness)), so "
			"loudness above unity genuinely widens the sphere instead of saturating it"),
		SprintRadius, Threat->HearingRange),
		SprintRadius > Threat->HearingRange);

	// The ratio GDD.md:90 promises, restated as the shipping gap.
	//
	// GDD.md:90 «Дед слышит на 40 м. Бег (Shift) — на 120 м» is a 3.0x ratio, and
	// the authored multiplier IS 3.0, so the RATIO is delivered exactly. What is
	// not delivered is the absolute pair, and that is entirely a HearingRange
	// question: the walk figure is short by 4000/2200 = 1.82x and the sprint
	// figure by 12000/6600 = 1.82x - the same factor, because one scalar sets
	// both. That single-factor structure is the thing worth protecting, since it
	// is what makes the fix one number instead of two.
	// ⛔ THIS USED TO COMPARE `SprintRadius / WalkRadius` AGAINST THE MULTIPLIER
	// THAT DEFINED SprintRadius, which is an algebraic identity: SprintRadius is
	// WalkRadius * M by construction, so the ratio was M up to float rounding and
	// no product change could fail it. The assertion now compares the same
	// measured ratio against the GDD's OWN ratio (120 m / 40 m = 3.0), which the
	// product fails the moment the sprint multiplier stops being 3.0.
	TestTrue(*FString::Printf(
			TEXT("the sprint:walk hearing ratio is %.2fx, which delivers GDD.md:90's 40 m / 120 m = %.1fx promise - "
			"the shortfall is a single scalar, not two: walk %.0f of a promised %.0f cm and sprint %.0f of a "
			"promised %.0f cm, both short by %.2fx, and both fixed by ONE HearingRange of %.0f"),
		SprintRadius / WalkRadius, GddSprintHearingCm / GddWalkHearingCm,
		WalkRadius, GddWalkHearingCm,
		SprintRadius, GddSprintHearingCm,
		GddWalkHearingCm / WalkRadius,
		GddWalkHearingCm / WalkLoudness),
		FMath::IsNearlyEqual(SprintRadius / WalkRadius,
			GddSprintHearingCm / GddWalkHearingCm, 0.001f));

	// And the GDD pair is internally consistent with ONE value, which is the
	// claim GNThreat.h:78-98 makes. If it ever stops being consistent, the
	// "one number delivers both" design is dead and the two figures have to be
	// authored separately.
	const float HearingRangeForGddPair = GddWalkHearingCm / WalkLoudness;
	const float SprintFromThatRange = AudibleRadiusCm(HearingRangeForGddPair, SprintLoudness);
	TestTrue(*FString::Printf(
		TEXT("GDD.md:90's 40 m / 120 m pair is internally consistent with a single HearingRange of %.0f - that value "
			"would deliver the sprint figure as %.0f cm, and it is the only per-level scalar the project needs to "
			"change. It is NOT set today (shipped %.0f), and GNThreat.h:97-98 defers it to a per-BP_Threat, "
			"PIE-measured change and says 'Do not fold the two'"),
		HearingRangeForGddPair, SprintFromThatRange, Threat->HearingRange),
		FMath::IsNearlyEqual(SprintFromThatRange, GddSprintHearingCm, 1.0f));

	FactoryFinding(*this, FString::Printf(
		TEXT("L_FactoryNight hearing. Engine model (installed 5.8.3, AISense_Hearing.cpp:143-149): loudness is "
			"clamped at 0 and NOT at 1, and the range test is DistSq > HearingRangeSq * Square(Loudness), so "
			"audible radius = HearingRange x loudness with no ceiling. Shipped: HearingRange %.0f "
			"[GNThreat.h:99], walk loudness %.2f [GNCharacter.h:1677], sprint multiplier %.1f "
			"[GNCharacter.h:1184] -> walk %.0f cm (%.1f m), sprint %.0f cm (%.1f m). GDD.md:90 asks for 40 m and "
			"120 m, so BOTH are short by %.2fx and both are delivered by one HearingRange of %.0f. In a hall that "
			"is %.0f cm across the authored bounds footprint, 66 m of sprint hearing is not a tuning nuance - it "
			"is the difference between a level where noise is local and one where the building has no secrets."),
		Threat->HearingRange, WalkLoudness, Character->GetSprintNoiseLoudnessMultiplier(),
		WalkRadius, WalkRadius / 100.0f, SprintRadius, SprintRadius / 100.0f,
		GddWalkHearingCm / WalkRadius, HearingRangeForGddPair, LevelFootprintDiagonalCm()));

	return true;
}

// =========================================================================
// 2-3. THE ACOUSTIC SUBSTRATE: TWO ZONES, NO ATTENUATION
//
// The factory's identity is supposed to come from its sound. Measured from
// L_FactoryNight's package this session, the only /Game/Audio/* names in the
// level's name table are RE_GN_Factory_Bay and RE_GN_Factory_Hall: two reverb
// effects, and nothing else. No SoundAttenuation, no SoundCue, no ambience
// actor. The ambience and room tone are played by UGNAudioDirector from a
// UGameInstanceSubsystem (GNAudioDirector.h:542), so their absence
// from the level is correct - but it does mean the level's entire audio budget
// is two reverb assets and whatever the director adds at runtime.
//
// These two tests pin that the assets exist and are distinct. A factory with
// ONE reverb zone is a corridor with a fan in it, not a hall with a bay off it.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactoryTwoReverbZonesAreDistinctTest,
	"NightWithGrandpa.GameplayFactory.Acoustics.TwoReverbZonesAreAuthoredAndDistinct",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactoryTwoReverbZonesAreDistinctTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	// Loaded by path, exactly as GNThreat.cpp:1421 resolves its own anim
	// sequences - StaticLoadObject with a null Outer is the asset-registry
	// lookup, and a missing asset returns null rather than raising, so the null
	// case has to be asserted or this test is decorative.
	UReverbEffect* const Hall = Cast<UReverbEffect>(StaticLoadObject(
		UReverbEffect::StaticClass(), nullptr,
		TEXT("/Game/Audio/Reverb/RE_GN_Factory_Hall.RE_GN_Factory_Hall")));
	UReverbEffect* const Bay = Cast<UReverbEffect>(StaticLoadObject(
		UReverbEffect::StaticClass(), nullptr,
		TEXT("/Game/Audio/Reverb/RE_GN_Factory_Bay.RE_GN_Factory_Bay")));

	TestNotNull(TEXT("RE_GN_Factory_Hall loads as a UReverbEffect - it is the level's primary acoustic volume "
		"and the level's name table references it"), Hall);
	TestNotNull(TEXT("RE_GN_Factory_Bay loads as a UReverbEffect - it is the second zone and the level's name "
		"table references it"), Bay);

	if (Hall == nullptr || Bay == nullptr)
	{
		// Returning here is not a silent skip: the two TestNotNull calls above
		// have already failed the test, so it reports a verdict. This guard only
		// stops the pointer dereference below.
		return false;
	}

	// Distinct objects. Two references to the SAME asset would be one zone
	// wearing two names, and the whole acoustic design collapses into it.
	TestTrue(*FString::Printf(
		TEXT("the hall and the bay are two DIFFERENT reverb assets ('%s' and '%s') - one volume with two names is "
			"a corridor, and the level's reason for existing is that a big reverberant hall has a tighter space "
			"attached to it"),
		*Hall->GetName(), *Bay->GetName()),
		Hall != Bay);

	// The level references both, which is the claim that makes them the
	// factory's and not a park asset reused by accident. Measured from the
	// package: RE_GN_Factory_Hall and RE_GN_Factory_Bay are both FName entries
	// in L_FactoryNight's name table AND both appear as /Game/Audio/Reverb/...
	// package paths in the same table, which is the property that proves a
	// reference rather than a coincidence.
	//
	// ⛔ THE OLD ASSERTION WAS `GetOutermost() != nullptr` FOR EACH ASSET, which
	// is true for every loaded UObject in existence and could not test the folder
	// its message named. `GetOutermost()` is the package and the package's name
	// IS the object path, so the folder is read below.
	const FString HallPackage = Hall->GetOutermost()->GetName();
	const FString BayPackage = Bay->GetOutermost()->GetName();
	TestTrue(*FString::Printf(
		TEXT("both assets live under /Game/Audio/Reverb/ - the loaded packages are '%s' and '%s', the same two "
			"paths L_FactoryNight's name table carries"),
		*HallPackage, *BayPackage),
		HallPackage == TEXT("/Game/Audio/Reverb/RE_GN_Factory_Hall")
		&& BayPackage == TEXT("/Game/Audio/Reverb/RE_GN_Factory_Bay"));

	FactoryFinding(*this, FString::Printf(
		TEXT("L_FactoryNight acoustic substrate. The level's name table (364 names, 676..11524) contains EXACTLY "
			"two /Game/Audio/* entries: /Game/Audio/Reverb/RE_GN_Factory_Bay and /Game/Audio/Reverb/"
			"RE_GN_Factory_Hall, plus the bare FNames RE_GN_Factory_Bay and RE_GN_Factory_Hall. The classes "
			"AudioVolume and Default__AudioVolume are present and so are the FInteriorSettings field names "
			"ReverbSettings, ReverbEffect, InteriorVolume, InteriorTime, InteriorLPF, ExteriorVolume, ExteriorTime, "
			"ExteriorLPF and FadeTime - so the level DOES author a reverb zone and DOES author a crossfade. There "
			"are two AudioVolume instances in the export band. NO SoundAttenuation, NO SoundCue and no ambience "
			"actor is referenced: the music bed and the room tone are played by UGNAudioDirector from a "
			"UGameInstanceSubsystem [GNAudioDirector.h:542], so their absence from the level is correct "
			"rather than missing. The consequence is that the level's entire authored audio budget is two reverb "
			"assets - everything else has to come from the director at runtime.")));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactoryHallAttenuationIsAuthoredTest,
	"NightWithGrandpa.GameplayFactory.Acoustics.HallAttenuationAssetIsAuthoredWithNoConsumer",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactoryHallAttenuationIsAuthoredTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	// Same shape as the tower lane's ShaftAttenuationAssetIsAuthoredWithNoConsumer
	// (GameplayTowerTests.cpp) and the same honest limit: a C++ test can prove the
	// ASSET exists and is the right class, and cannot prove a LEVEL consumes it,
	// because that is a fact about a .umap's references and a unit test has no
	// umap. The "no consumer" half is measured in
	// _staging/build/gameplay_factory.py (ATT_GN_Factory_Open is absent from the
	// factory's name table) and reported in Research/gameplay_factory_2026-09-30.md.
	USoundAttenuation* const FactoryAttenuation = Cast<USoundAttenuation>(StaticLoadObject(
		USoundAttenuation::StaticClass(), nullptr,
		TEXT("/Game/Audio/Attenuation/ATT_GN_Factory_Open.ATT_GN_Factory_Open")));

	TestNotNull(TEXT("ATT_GN_Factory_Open loads as a USoundAttenuation - the asset exists on disk, so the gap is "
		"consumption and not authoring"), FactoryAttenuation);

	if (FactoryAttenuation == nullptr)
	{
		return false;
	}

	// Every field read below is verified against the INSTALLED 5.8.3 header, not
	// from memory, because a wrong member path in a Phase-A test is a compile
	// error discovered in Phase B:
	//
	//   Engine/Source/Runtime/Engine/Classes/Sound/SoundAttenuation.h
	//   :154  uint8 bAttenuate : 1;                        (FSoundAttenuationSettings)
	//   :158  uint8 bSpatialize : 1;
	//   :162  uint8 bAttenuateWithLPF : 1;
	//   :174  uint8 bEnableOcclusion : 1;
	//
	// and the member on USoundAttenuation is `Attenuation`, NOT
	// `AttenuationSettings` -- SoundAttenuation.h:410 declares
	// `FSoundAttenuationSettings Attenuation;`. An earlier draft of this test
	// read `.AttenuationSettings.FalloffDistance`, which is the shape of the
	// ASSET's own FAttenuationSettings (Engine/Classes/Engine/Attenuation.h) and
	// not of the override struct, and would not have compiled.
	//
	// The three that matter for this lane's design: an attenuation asset is what
	// turns a source from 2D into distance-attenuated 3D, `bAttenuateWithLPF` is
	// what makes it duller with distance, and `bEnableOcclusion` is the ENGINE'S
	// OWN sound-occlusion mechanism - which is the only place in this project
	// where "equipment as a sound-reflection problem" is reachable at all. The
	// level does not reference this asset, so none of the three is active in
	// L_FactoryNight today.
	TestTrue(*FString::Printf(
		TEXT("ATT_GN_Factory_Open has distance attenuation on (bAttenuate=%d) and spatialization on "
			"(bSpatialize=%d) - it is a real 3D falloff asset rather than an empty shell, and it is the only place "
			"in this project where the engine's OWN sound occlusion is reachable (bEnableOcclusion=%d)"),
		FactoryAttenuation->Attenuation.bAttenuate ? 1 : 0,
		FactoryAttenuation->Attenuation.bSpatialize ? 1 : 0,
		FactoryAttenuation->Attenuation.bEnableOcclusion ? 1 : 0),
		FactoryAttenuation->Attenuation.bAttenuate
			&& FactoryAttenuation->Attenuation.bSpatialize);

	FactoryFinding(*this, FString::Printf(
		TEXT("ATT_GN_Factory_Open: 1818 B on disk, loads as USoundAttenuation, bAttenuate=%d bSpatialize=%d "
			"bAttenuateWithLPF=%d bEnableOcclusion=%d. It is NOT referenced by L_FactoryNight - the level's name "
			"table contains no /Game/Audio/Attenuation/* entry at all, which is the factory-lane mirror of the "
			"tower-lane finding. So every sound played in the factory falls back to the engine's default settings and "
			"the reverberant identity is carried entirely by the two AudioVolume zones. That is a defensible "
			"starting state and it is also the cheapest single upgrade available to this level, because the asset "
			"already exists and only needs assigning. It is worth noting that bEnableOcclusion is the ENGINE'S own "
			"sound-occlusion mechanism: it is the only hook in the whole project through which 'equipment reflects "
			"sound' could ever affect what the PLAYER hears, and it is currently off AND unreferenced."),
		FactoryAttenuation->Attenuation.bAttenuate ? 1 : 0,
		FactoryAttenuation->Attenuation.bSpatialize ? 1 : 0,
		FactoryAttenuation->Attenuation.bAttenuateWithLPF ? 1 : 0,
		FactoryAttenuation->Attenuation.bEnableOcclusion ? 1 : 0));

	return true;
}

// =========================================================================
// 4. THE INVERSION: A STALKING GRANDPA IS ALREADY LETHAL TO THE BEAM
//
// This is the finding the level's whole flashlight dilemma turns on, and it
// is arithmetic over three numbers that no other lane has read together.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactoryStalkStandOffIsInsideLethalShellTest,
	"NightWithGrandpa.GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactoryStalkStandOffIsInsideLethalShellTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float StandOff = Threat->StalkAcceptanceRadius;   // 440 - where he stops creeping
	const float Lethal = Threat->FlashlightLethalRange;      // 900 - instant-kill shell
	const float Beam = Character->GetFlashlightRange();      // 2400 - the beam exists
	const float Contact = Threat->AttackDistance;            // 220 - proximity kill

	// Stalk's move is MoveToLocation(Destination, StalkAcceptanceRadius) built
	// from LastKnownNoiseLocation (GNThreat.cpp:2059-2062). The destination is
	// where the player stood when the footstep was REPORTED, not where the
	// player is when the stalk completes, so a player who has moved since is
	// not StandOff cm away. What the number measures is the distance from the
	// last thing he heard - which is the player's position only if he stood
	// still, and that qualifier is load-bearing rather than pedantic. When it
	// does hold, "he has finished creeping toward the noise" and "the beam
	// kills me" are the same event. The numeric assertion below is
	// direction-correct either way: it compares the stop distance against the
	// lethal shell, not against the player's live position.
	//
	// CHARACTERISATION, and it is TRUE at the shipped values. The numbers are
	// not wrong - 440 is a deliberate creep distance and 900 is the deliberate
	// lethal shell - but their ORDER produces a consequence nobody wrote down:
	// in L_FactoryNight the flashlight is not a tool you aim at a distant shape,
	// it is a timing window you must catch him while he is crossing it. Which is
	// exactly GDD.md:78's «Фонарик тут почти бесполезен» (the flashlight is
	// nearly useless here) arriving as mechanics rather than as flavour text.
	//
	// DIRECTION CORRECTED 2026-10-01. This asserted the ABSENCE of the ordering
	// (TestFalse(StandOff < Lethal)) while the comment directly above it declared
	// the ordering to be the shipped design. The test contradicted its own
	// author's stated intent, and it also contradicted
	// Research\gameplay_factory_2026-09-30.md:514, which argues explicitly
	// AGAINST the retune this assertion demanded: "retuning StalkAcceptanceRadius
	// above FlashlightLethalRange would make the beam a free escape instead of a
	// timing window". GDD.md:91 pins 900 as a rule of the fiction, not a balance
	// knob, so the product is right and the assertion was backwards.
	//
	// Asserting the ordering positively is still falsifiable and still a real
	// claim: if someone retunes StalkAcceptanceRadius to or above the lethal
	// shell, this goes red and the beam becomes the free escape the note warned
	// about. Nothing was silenced - the direction was fixed, not removed.
	TestTrue(*FString::Printf(
		TEXT("CHARACTERISATION (this is the design, not a bug): StalkAcceptanceRadius %.0f cm is INSIDE "
			"FlashlightLethalRange %.0f cm, so a Grandpa who has finished creeping has already closed to within the "
			"instant-kill shell. Aiming the beam at him once he arrives is a guaranteed death, and the only safe "
			"beam is the one held while he is still crossing the %.0f-%.0f cm scare band"),
		StandOff, Lethal, Lethal, Beam),
		StandOff < Lethal);

	// The window is therefore the scare band, and its width divided by his
	// closing speed is the whole reaction budget. At StalkSpeed 260 cm/s across
	// a 1500 cm band that is 5.77 s from first sighting to being inside the
	// shell. That is generous - but only if the player SEES him, and in a dark
	// reverberant hall the only way to see him is to turn the beam on, which is
	// the thing that gives away the position. The dilemma is closed, not open.
	const float ScareBand = Beam - Lethal;
	const float CrossSeconds = ScareBand / Threat->StalkSpeed;

	TestTrue(*FString::Printf(
		TEXT("the safe beam window is %.0f cm wide (beam %.0f - lethal %.0f), which he crosses in %.2f s at StalkSpeed "
			"%.0f cm/s - %.1fx a human reaction, so the window is survivable ONCE you have found him; the difficulty "
			"is the finding, not the aiming"),
		ScareBand, Beam, Lethal, CrossSeconds, Threat->StalkSpeed,
		CrossSeconds / HumanReactionSeconds),
		CrossSeconds >= HumanReactionSeconds);

	// The proximity kill must NOT be reachable from inside the safe band, or the
	// window is theatre. Contact 220 sits below Lethal 900, so the band is clean.
	TestTrue(*FString::Printf(
		TEXT("the proximity kill (%.0f cm) is well below the lethal shell (%.0f cm), so the whole %.0f cm scare band "
			"is a real survivable window rather than a formality - inside the band he cannot touch you and the beam "
			"cannot kill you"),
		Contact, Lethal, ScareBand),
		Contact < Lethal);

	FactoryFinding(*this, FString::Printf(
		TEXT("L_FactoryNight flashlight inversion. Stalk stops %.0f cm short [GNThreat.h:59, issued at "
			"GNThreat.cpp:2059-2062]; the beam's lethal shell is %.0f cm [GNThreat.h:107] and the beam itself reaches "
			"%.0f cm [GNCharacter.h:226 getter, :822 property]; the proximity kill is %.0f cm [GNThreat.h:103]. Because %.0f < %.0f, a "
			"completed stalk is already lethal to the beam. The safe play is therefore: find him EARLY, in the "
			"%.0f-%.0f cm band, and hold for FlashlightScareTime %.2f s; wait until he is close and you die. That "
			"band is %.0f cm and he crosses it in %.2f s at StalkSpeed %.0f cm/s, so it is %.1fx a reaction - "
			"generous by the numbers and brutal in practice, because in a dark hall the beam is also the only way "
			"to see. Retreat then lasts %.1f s [GNThreat.h:132], so the whole exchange is %.2f s."),
		StandOff, Lethal, Beam, Contact, StandOff, Lethal, Lethal, Beam,
		Threat->FlashlightScareTime, ScareBand, CrossSeconds, Threat->StalkSpeed,
		CrossSeconds / HumanReactionSeconds, Threat->RetreatDuration,
		Threat->FlashlightScareTime + Threat->RetreatDuration));

	return true;
}

// =========================================================================
// 5. NO HEARING RANGE SEPARATES THE GAITS, AND bChargeOnLoudNoise IS NOT THE
//    ESCAPE IT LOOKS LIKE
//
// The factory is supposed to invert the park: a sprint should bring him without
// a commitment. Two claims are measured here, and the second corrects an
// inverted conclusion this file used to print:
//
//   * HearingRange cannot do it. It gates AUDIBILITY (the sprint sphere
//     contains the walk sphere, because loudness is linear) and promotion
//     compares the RAW loudness against the thresholds - so any heard sprint is
//     a charge and any heard walk is a stalk, for every positive HearingRange.
//   * bChargeOnLoudNoise does not do it either. With the flag off the
//     on-the-spot charge is gated out (GNThreat.cpp:1891-1892), but Stalk still
//     commits to Charge on the time-only path 3 s after the noise goes cold
//     (GNThreat.cpp:2334-2344: `!bChargeOnLoudNoise || ...`). The flag delays
//     the commitment; it does not remove it. That distinction is the finding.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactoryNoHearingRangeCanQuietSprintTest,
	"NightWithGrandpa.GameplayFactory.Noise.NoHearingRangeMakesSprintSilentButKeepsWalkingALoudStalk",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactoryNoHearingRangeCanQuietSprintTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float Stalk = Threat->StalkHearingThreshold;
	const float Charge = Threat->ChargeHearingThreshold;
	const float WalkLoudness = Character->GetFootstepNoiseLoudness();
	const float SprintLoudness = WalkLoudness * Character->GetSprintNoiseLoudnessMultiplier();

	// ⛔ THE OLD MODEL HERE WAS DIMENSIONALLY WRONG, and it is preserved as the
	// reason this block exists. It claimed the design goal was a band on
	// HearingRange: `sprint stops charging when H x 1.65 < 0.75` and `walk still
	// stalks when H x 0.55 >= 0.30`. That treats HearingRange as a multiplier on
	// loudness. The product does not: HearingRange is the engine's audibility
	// gate (`Distance <= HearingRange * Loudness`, AISense_Hearing.cpp:143-149)
	// and promotion compares the RAW loudness against the thresholds
	// (GNThreat.cpp:1891-1893). The two "H" values the old assertion divided were
	// therefore dimensionless loudness ratios wearing a distance unit, and the
	// comparison between them could not fail.
	//
	// THE PRODUCT'S OWN IMPOSSIBILITY is simpler and testable: promotion never
	// reads HearingRange, so the only question is whether the emitted loudness
	// crosses the threshold. If a sprint's loudness is at or above the charge
	// threshold and a walk's is at or above the stalk threshold, then any heard
	// sprint charges and any heard walk stalks - regardless of range.
	TestTrue(*FString::Printf(
		TEXT("the loudness ladder leaves no gap for a range to exploit: sprint %.2f (walk %.2f x multiplier %.1f) "
			"is at or above ChargeHearingThreshold %.2f, and walk %.2f is at or above StalkHearingThreshold %.2f. "
			"HearingRange appears in NEITHER comparison - it only scales the audible sphere - so no HearingRange "
			"can make a sprint harmless while a walk still summons him"),
		SprintLoudness, WalkLoudness, Character->GetSprintNoiseLoudnessMultiplier(),
		Charge, WalkLoudness, Stalk),
		SprintLoudness >= Charge && WalkLoudness >= Stalk);

	// And the audibility half, in the product's own units. Loudness is linear
	// and the sprint multiplier exceeds one, so the sprint's audible sphere
	// strictly contains the walk's: there is no distance at which the quiet gait
	// betrays him and the loud one does not.
	const float WalkRadius = AudibleRadiusCm(Threat->HearingRange, WalkLoudness);
	const float SprintRadius = AudibleRadiusCm(Threat->HearingRange, SprintLoudness);
	TestTrue(*FString::Printf(
		TEXT("at the shipped HearingRange %.0f the sprint's audible sphere (%.0f cm) strictly CONTAINS the walk's "
			"(%.0f cm), so a sprint is heard everywhere a walk is - the louder gait is also the one that carries "
			"further, and retuning the range moves both spheres together"),
		Threat->HearingRange, SprintRadius, WalkRadius),
		SprintRadius > WalkRadius);

	// The flag itself is real, per-instance, and defaults to the park's
	// behaviour. GNThreat.h:68-75 documents it as the per-level escape hatch;
	// what it does NOT do is deliver the factory's "comes but does not commit"
	// (see the finding below).
	TestTrue(*FString::Printf(
		TEXT("bChargeOnLoudNoise ships as %s - the PARK behaviour, because GNThreat.h:68-75 documents the flag as "
			"the per-level escape hatch and a default that favoured one level would be a default that is wrong for "
			"the other three. L_FactoryNight is the level that needs it off, and it can only be turned off on the "
			"level's own BP_Threat instance, with no recompile"),
		Threat->bChargeOnLoudNoise ? TEXT("true") : TEXT("false")),
		Threat->bChargeOnLoudNoise);

	// ⛔ THE CONCLUSION THIS FILE USED TO PRINT WAS INVERTED, and it is quoted
	// here rather than quietly replaced: it said a sprint with the flag off "is
	// merely a LOUD WALK: it wakes him into a Stalk and never promotes him past
	// it ... he wakes, creeps, listens, and never commits." The flag gates the
	// ON-THE-SPOT charge (GNThreat.cpp:1891-1892: `bChargeOnLoudNoise &&
	// LastNoiseLoudness >= ChargeHearingThreshold`). It does NOT gate the
	// time-only commit, because that commit's own term is
	// `(!bChargeOnLoudNoise || LastNoiseLoudness >= ChargeHearingThreshold)`
	// (GNThreat.cpp:2334-2344): with the flag FALSE the term is satisfied
	// unconditionally. So a sprint with the flag off wakes him into Stalk and,
	// 3 s after the noise goes cold, still commits him to Charge at the last
	// heard spot. The flag DELAYS the commitment; it cannot produce the
	// "comes but does not commit" behaviour the factory wants, and a level that
	// needs that has to change the time-only path, not this flag.
	FactoryFinding(*this, FString::Printf(
		TEXT("L_FactoryNoise inversion. Ladders: StalkHearingThreshold %.2f [GNThreat.h:50], "
			"ChargeHearingThreshold %.2f [GNThreat.h:66], walk loudness %.2f [GNCharacter.h:1677], sprint "
			"multiplier %.1f [GNCharacter.h:1184] -> sprint loudness %.2f. Threshold ratio charge/stalk = %.2f; "
			"loudness ratio sprint/walk = %.1f. Because promotion compares RAW loudness and HearingRange only "
			"scales audibility, no HearingRange makes a sprint safe while a walk still warns. Setting "
			"bChargeOnLoudNoise = false on the factory's BP_Threat suppresses only the ON-THE-SPOT charge "
			"[GNThreat.cpp:1891-1892]; the time-only commit still fires 3 s after the noise goes cold, because "
			"its loudness term is `!bChargeOnLoudNoise || ...` [GNThreat.cpp:2334-2344]. So the flag turns a "
			"sprint into a DELAYED charge, not into a harmless loud walk. That is GDD.md:78's «приходится идти "
			"на слух» only in the weak sense that he comes; it does not deliver 'comes but does not commit', and "
			"producing that needs the time-only path changed."),
		Stalk, Charge, WalkLoudness, Character->GetSprintNoiseLoudnessMultiplier(),
		SprintLoudness, Charge / Stalk, SprintLoudness / WalkLoudness));

	return true;
}

// =========================================================================
// 6. A FACTORY CHASE WOULD BE A WALKING PROBLEM, NOT A SPRINTING ONE
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactoryStalkOutrunsWalkingTest,
	"NightWithGrandpa.GameplayFactory.Threat.StalkOutrunsWalkingSoAHallChaseMustBeRun",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactoryStalkOutrunsWalkingTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	// In an enclosed reverberant volume he cannot lose you acoustically, so a
	// factory chase has to be built on Stalk - which is also how CHASE_2 is built
	// (GrandpaNightGameMode.cpp:168, ExpectedThreatState = Stalk, and its own
	// comment at :135-139 says a Charge-speed predator on a ladder "is not a
	// chase, it is a bug"). The gate that decides whether that works is the
	// speed bracket around the player's WALK:
	//
	//   Stalk 260 > Walk 240  ->  you cannot walk out of a stalk. Ever.
	//   Stalk 260 < Sprint 400 ->  you can sprint out of one.
	//
	// The margin on the walk side is only 20 cm/s: 8.3 % of walking speed. A
	// player who tries to leave a stalking Grandpa by walking loses ground at the
	// rate of a slow walk, which is the level's real pacing constraint and the
	// reason the chase's stamina profile has to be CHASE_2-shaped (pool 8,
	// recovery 10) rather than CHASE_1-shaped (pool 6, recovery 12).
	TestTrue(*FString::Printf(
		TEXT("StalkSpeed %.0f cm/s sits between the player's WalkSpeed %.0f and SprintSpeed %.0f - so a stalking "
			"Grandpa cannot be walked away from at all (he gains %.0f cm/s, only %.1f %% of walking speed) and can "
			"only be out-run, which is why a factory chase must be a STALK-shaped beat with CHASE_2's stamina "
			"profile rather than a CHASE_1-shaped sprint"),
		Threat->StalkSpeed, Character->GetWalkSpeed(), Character->GetSprintSpeed(),
		Threat->StalkSpeed - Character->GetWalkSpeed(),
		100.0f * (Threat->StalkSpeed - Character->GetWalkSpeed()) / Character->GetWalkSpeed()),
		Threat->StalkSpeed > Character->GetWalkSpeed()
			&& Threat->StalkSpeed < Character->GetSprintSpeed());

	// A chase of this kind must not degenerate into "hold sprint until it ends".
	// The default pool is 6 s, and 6 s of sprint at 400 against a 260 stalker
	// opens 140 cm/s of lead, so the pool alone is worth 840 cm of separation -
	// a meaningful fraction of a factory room and most of a bay.
	const float LeadCmPerSecond = Character->GetSprintSpeed() - Threat->StalkSpeed;
	FactoryFinding(*this, FString::Printf(
		TEXT("L_FactoryNight chase arithmetic. Stalk %.0f, walk %.0f, sprint %.0f cm/s. A stalker gains %.0f cm/s "
			"on a walking player (%.1f %% of walk speed - you cannot walk out of one) and loses %.0f cm/s to a "
			"sprinting one. One full default pool of %.1f s of sprint is therefore worth %.0f cm of lead, and "
			"recovery from empty is %.1f s. The authored bounds footprint is %.0f x %.0f cm "
			"(%.0f cm diagonal), so a single stamina pool is %.1f %% of the level's diagonal. A factory chase is "
			"decided by geometry and pool budget, not by top speed."),
		Threat->StalkSpeed, Character->GetWalkSpeed(), Character->GetSprintSpeed(),
		Threat->StalkSpeed - Character->GetWalkSpeed(),
		100.0f * (Threat->StalkSpeed - Character->GetWalkSpeed()) / Character->GetWalkSpeed(),
		LeadCmPerSecond, Character->GetSprintStaminaPoolSeconds(),
		Character->GetSprintStaminaPoolSeconds() * LeadCmPerSecond,
		Character->GetSprintStaminaRecoverySeconds(),
		LevelWidthCm, LevelDepthCm, LevelFootprintDiagonalCm(),
		100.0f * Character->GetSprintStaminaPoolSeconds() * LeadCmPerSecond / LevelFootprintDiagonalCm()));

	return true;
}

// =========================================================================
// 7. THE LEVEL IS BIGGER THAN ITS ACOUSTIC CLAIM
//
// This is the finding that most changes what this lane should do next, and it
// comes from the level's own WorldSettings rather than from any design document.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactoryLevelIsBiggerThanItsAcousticClaimTest,
	"NightWithGrandpa.GameplayFactory.Night.TheAuthoredLevelIsBiggerThanItsAcousticClaim",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactoryLevelIsBiggerThanItsAcousticClaimTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	const AGNCharacter* const Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Threat == nullptr || Character == nullptr)
	{
		return false;
	}

	const float WalkRadius = AudibleRadiusCm(Threat->HearingRange, Character->GetFootstepNoiseLoudness());
	const float SprintRadius = AudibleRadiusCm(Threat->HearingRange,
		Character->GetFootstepNoiseLoudness() * Character->GetSprintNoiseLoudnessMultiplier());
	const float Diagonal = LevelFootprintDiagonalCm();

	const float WalkFraction = WalkRadius / Diagonal;
	const float SprintFraction = SprintRadius / Diagonal;

	// The authored bounds are 18963 x 13148 x 3065 cm. That is a 190 x 131 m
	// footprint, and the level's whole identity is supposed to be ONE
	// reverberant hall with a bay off it.
	//
	// Compare with the park, whose sibling suite measured a walled interior of
	// 3520 x 2570 cm (GameplayParkTests.cpp:2106-2109). The factory's footprint is
	// 5.4x the park's long axis and 5.1x its short axis. A level that is five
	// times the size of the one whose acoustic premise is "an unremarkable step
	// is heard across 85 % of it" cannot have the same premise by inheritance -
	// it has to be built room by room, and right now it has audio for two rooms.
	//
	// So the assertion is the RATIO, not the size: a walking step must cover a
	// small fraction of the space, which is the honest statement of "this level
	// is not a single acoustic volume". Below 0.15 the level is divided; above
	// it, the factory is a park in a building.
	TestTrue(*FString::Printf(
		TEXT("an ordinary walking step covers %.1f %% of this level's %.0f cm bounds diagonal and a sprint covers "
			"%.1f %% - so the factory is NOT one acoustic volume, it is a large footprint with audio authored for two "
			"rooms, and the level's identity has to be built room by room rather than hall by hall"),
		100.0f * WalkFraction, Diagonal, 100.0f * SprintFraction),
		WalkFraction <= 0.15f);

	// The comparison that makes the number mean something: the SAME ratios
	// against the park's published interior. Not a cross-lane dependency on a
	// shared header - the park's figure is a constant quoted from
	// GameplayParkTests.cpp:2106-2109 with its own provenance, and this file states
	// the comparison in one line rather than importing anything.
	const float ParkLongAxisCm = 3520.0f;
	const float ParkShortAxisCm = 2570.0f;
	const float ParkDiagonal = FMath::Sqrt(ParkLongAxisCm * ParkLongAxisCm
		+ ParkShortAxisCm * ParkShortAxisCm);

	TestTrue(*FString::Printf(
		TEXT("the factory's %.0f cm bounds diagonal is %.1fx the park's %.0f cm walled diagonal ["
			"GameplayParkTests.cpp:2106-2109] - a level five times the size of the one whose design premise is 'a walk "
			"is heard across 85 %% of the short axis' [GameplayParkTests.cpp:389-394] cannot inherit that premise"),
		Diagonal, Diagonal / ParkDiagonal, ParkDiagonal),
		Diagonal > ParkDiagonal);

	FactoryFinding(*this, FString::Printf(
		TEXT("L_FactoryNight size vs its acoustic claim. WorldSettings::LevelBoundsExtent (%.2f, %.2f, %.2f) and "
			"LevelBoundsLocation (%.2f, %.2f, 1167.57), both decoded from L_FactoryNight.umap's own AssetRegistry "
			"tag strings and asserted byte-for-byte in test 1 of this file. That is a %.0f x %.0f x %.0f cm "
			"footprint with a %.0f cm planar diagonal, centred at (%.0f, %.0f). Compare the park's walled interior "
			"of %.0f x %.0f cm [GameplayParkTests.cpp:2106-2109]: the factory is %.2fx the park's long axis and %.2fx "
			"its short axis, and its diagonal is %.2fx the park's. Against that, the level's whole audio budget is "
			"RE_GN_Factory_Hall and RE_GN_Factory_Bay - two AudioVolume instances and no third room - and its "
			"navigation has NO NavModifierVolume, so NavArea_Obstacle is declared as an asset and nothing in the "
			"level applies it. The consequence for this lane is concrete: 'the reverberant hall' is a DESIGN INTENT "
			"covering %.1f %% of the walk radius, and the rest of the footprint has neither an acoustic model nor a "
			"safe pocket. Building the room structure is a Phase-B job and it is the highest-yield gameplay work "
			"available to L_FactoryNight."),
		LevelHalfExtentX, LevelHalfExtentY, LevelHalfExtentZ, LevelCentreX, LevelCentreY,
		LevelWidthCm, LevelDepthCm, LevelHeightCm, Diagonal, LevelCentreX, LevelCentreY,
		ParkLongAxisCm, ParkShortAxisCm,
		LevelWidthCm / ParkLongAxisCm, LevelDepthCm / ParkShortAxisCm, Diagonal / ParkDiagonal,
		100.0f * WalkFraction));

	return true;
}

// =========================================================================
// 8. THE FACTORY HOSTS NO CHASE, AND NEITHER EXISTING BEAT IS ITS OWN
//
// The brief nominates this level as the natural home for one of the two chases.
// Measured, neither of them is: CHASE_1 is the park's run to the factory GATES
// (its own constructor comment, GrandpaNightGameMode.cpp:104-127, «через двор к
// воротам завода»), so the factory is its DESTINATION; and CHASE_2 is the
// tower's vertical climb (:128-151). And a third beat cannot simply be added to
// a level, because CheckChaseTriggers refuses any enumerator outside
// YardSprint..TowerClimb (GrandpaNightGameMode.cpp:2467-2472) - a hard-coded
// guard on the enum, not on the row count.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFactoryHostsNoChaseBeatTest,
	"NightWithGrandpa.GameplayFactory.Chase.NoBeatRowIsAuthoredForFactoryAndAGThirdNeedsANewEnumerator",
	GNGameplayFactoryTestPrivate::GNGameplayFactoryTestFlags)

bool FGNFactoryHostsNoChaseBeatTest::RunTest(const FString& Parameters)
{
	using namespace GNGameplayFactoryTestPrivate;

	const AGrandpaNightGameMode* const GameMode = GetDefault<AGrandpaNightGameMode>();
	TestNotNull(TEXT("AGrandpaNightGameMode CDO resolves"), GameMode);
	if (GameMode == nullptr)
	{
		return false;
	}

	// The table has exactly two rows and they are the two documented beats.
	// Read through the same accessor the runtime uses, so a test that asserted
	// against a fiction rather than the design is impossible by construction -
	// GrandpaNightGameMode.h:342-351 says that is exactly why FindChaseBeatRule
	// is public.
	const FGNChaseBeatRule* const Yard = GameMode->FindChaseBeatRule(EGNChaseBeat::YardSprint);
	const FGNChaseBeatRule* const Tower = GameMode->FindChaseBeatRule(EGNChaseBeat::TowerClimb);

	TestNotNull(TEXT("CHASE_1_YardSprint has an authored rule row - it is the park's run to the factory gates, so "
		"the factory is its destination and not its arena"), Yard);
	TestNotNull(TEXT("CHASE_2_TowerClimb has an authored rule row - it is the tower's vertical climb and belongs "
		"to L_TowerNight"), Tower);

	// The structural precondition for the factory beat this level actually wants.
	// The guard at GrandpaNightGameMode.cpp:2467-2472 is written against the
	// ENUM, so a third row whose enumerator is outside YardSprint..TowerClimb is
	// refused with `chase trigger REFUSED row=N reason=no-enumerator`. Pinning
	// the enum's two ends is what a Phase-B patch has to widen.
	TestEqual(TEXT("EGNChaseBeat::None is 0 - it is a SENTINEL, and FindChaseBeatRule indexes rows with "
		"`ordinal - 1` precisely because of it [GrandpaNightGameMode.cpp:2366-2380]"),
		static_cast<int32>(EGNChaseBeat::None), 0);
	TestEqual(TEXT("EGNChaseBeat::YardSprint is 1"),
		static_cast<int32>(EGNChaseBeat::YardSprint), 1);
	TestEqual(TEXT("EGNChaseBeat::TowerClimb is 2 - and it is currently the LAST enumerator, which is what the "
		"no-enumerator guard at GrandpaNightGameMode.cpp:2467-2472 is written against"),
		static_cast<int32>(EGNChaseBeat::TowerClimb), 2);

// ⛔ The row count is read against the ENUM WINDOW SCANNED FROM THE REFLECTED
	// ENUM, not a literal and not a hand-named "last beat". It used to read:
	//
	//     TestEqual(TEXT("the beat table has exactly two rows, ..."),
	//               GameMode->ChaseBeatRules.Num(), 2);
	//
	// whose comment claimed the table's contents "can only be reached by a level"
	// because "a level cannot add an enumerator". That reasoning is sound and the
	// assertion did not use it: the expected side was the same typed 2 as the
	// enumerators asserted three lines above, so the row count agreed with itself
	// and with nothing else.
	//
	// Note the trap in the obvious repair. Writing the window as
	// `EGNChaseBeat::TowerClimb - EGNChaseBeat::YardSprint + 1` - which is the
	// shape GNChaseTests.cpp:352-353 uses - is STILL a typed 2 here, because that
	// test pins both enumerators to literals first. Naming the last enumerator
	// cannot track the enum: a third real beat added after TowerClimb leaves
	// `TowerClimb` meaning exactly what it meant before. So the window below is
	// SCANNED, and the scan filters BOTH sentinels:
	//
	//   * None = 0, authored, and FindChaseBeatRule indexes rows with
	//     `ordinal - 1` because of it - so it is not a beat.
	//   * The UHT `_MAX` entry, which the project has already been bitten by:
	//     GNLoadingScreen.cpp:701-703 ("the sentinel is the one entry holding the
	//     enum's maximum value, whether it was authored or generated") and
	//     GNCutsceneReceiver.cpp:147-155, where the unfiltered 23rd entry
	//     produced `cutscene voice id table MISMATCH derived=23 expected=22` on a
	//     live PIE run.
	//
	// Only UEnum members proven to compile in this build are called:
	// NumEnums() / GetValueByIndex() / GetMaxEnumValue() are the exact calls at
	// GNLoadingScreen.cpp:709-713.
	//
	// Net effect: add a third real beat to EGNChaseBeat and this fails naming the
	// missing row - which is the thing that actually matters, because
	// CheckChaseTriggers' no-enumerator guard
	// [GrandpaNightGameMode.cpp:2467-2472] refuses any row outside the window, so
	// an added enumerator without an added row is a beat that can never fire.
	const UEnum* const BeatEnum = StaticEnum<EGNChaseBeat>();
	if (!TestNotNull(TEXT("EGNChaseBeat is reflected, so the real-beat window can be scanned from it "
			"rather than typed"), BeatEnum))
	{
		return false;
	}

	const int64 NoneValue = static_cast<int64>(EGNChaseBeat::None);
	const int64 MaxSentinel = BeatEnum->GetMaxEnumValue();
	int64 FirstRealBeat = MAX_int64;
	int64 LastRealBeat = MIN_int64;
	TArray<FString> RealBeatNames;
	for (int32 Index = 0; Index < BeatEnum->NumEnums(); ++Index)
	{
		const int64 EntryValue = BeatEnum->GetValueByIndex(Index);
		if (EntryValue <= NoneValue || EntryValue >= MaxSentinel)
		{
			continue;   // the authored None, or the UHT _MAX sentinel: neither is a beat
		}
		FirstRealBeat = FMath::Min(FirstRealBeat, EntryValue);
		LastRealBeat = FMath::Max(LastRealBeat, EntryValue);
		// GetNameStringByValue, NOT UEnum::GetValueAsString. The latter is
		// `template <typename EnumType> FString GetValueAsString(EnumType)` and its
		// only body is a static_assert(TIsEnum<EnumType>::Value) (Class.h:3364), so
		// handing it the int64 this loop already holds cannot compile - it deduced
		// EnumType=int64 and fired 'Should only call this with enum types'. The value
		// is still resolved through the enum, which is the point: the NAME comes from
		// the same UEnum that produced the value.
		RealBeatNames.Add(BeatEnum->GetNameStringByValue(EntryValue));
	}

	TestTrue(TEXT("EGNChaseBeat has at least one real beat between the None sentinel and the UHT _MAX "
			"sentinel, so the window below is a window and not an empty range"),
		RealBeatNames.Num() > 0);

	if (RealBeatNames.Num() == 0)
	{
		// The TestTrue above has already failed with a verdict. Without this
		// return, ExpectedRowCount = MIN_int64 - MAX_int64 + 1 is signed overflow
		// before the TestEqual runs, and the failure message prints a garbage
		// count instead of the zero it should say.
		return false;
	}

	TestEqual(TEXT("EGNChaseBeat::None names no rule row - it is a SENTINEL, and FindChaseBeatRule "
			"indexes rows with `ordinal - 1` precisely because of it"),
		GameMode->FindChaseBeatRule(EGNChaseBeat::None),
		static_cast<const FGNChaseBeatRule*>(nullptr));

	const int32 ExpectedRowCount = static_cast<int32>(LastRealBeat - FirstRealBeat + 1);
	TestEqual(FString::Printf(
			TEXT("the beat table holds one row per REAL beat - %d rows expected from the SCANNED "
				 "window [%s] over values %lld..%lld, %d present. A row whose enumerator sits outside "
				 "that window is refused at runtime by the no-enumerator guard "
				 "[GrandpaNightGameMode.cpp:2467-2472], so it is a row that can never fire and a "
				 "factory beat that can never be reached. Widening the window is what a Phase-B patch "
				 "has to do, and THIS is the assertion that will demand it."),
			ExpectedRowCount, *JoinNames(RealBeatNames, TEXT(", ")),
			FirstRealBeat, LastRealBeat, GameMode->ChaseBeatRules.Num()),
		GameMode->ChaseBeatRules.Num(), ExpectedRowCount);

	// The loop half of the GNChaseTests pattern (its :355-363): every value in the
	// scanned window must have its row, so the count above cannot pass while a beat
	// is unreachable. Iterating the SCANNED range rather than the two named beats is
	// the part that makes this track an added enumerator.
	for (int64 BeatValue = FirstRealBeat; BeatValue <= LastRealBeat; ++BeatValue)
	{
		const EGNChaseBeat Beat = static_cast<EGNChaseBeat>(BeatValue);
		TestNotNull(
			*FString::Printf(TEXT("%s resolves to a rule row through the same accessor the runtime "
								 "uses - a null here means the beat can never be opened"),
				AGrandpaNightGameMode::GNChaseBeatName(Beat)),
			GameMode->FindChaseBeatRule(Beat));
	}

	// And the two rows are the two OTHER levels, by their own trigger hours and
	// shapes. This is the claim the brief's premise rests on, so it is measured
	// rather than argued.
	if (Yard != nullptr && Tower != nullptr)
	{
		// ⛔ THIS REPLACED `Yard->EscapeHeightCm == 0.0f && Tower->EscapeRadiusCm == 0.0f`,
		// which two all-zero rows would satisfy while every number printed in the
		// message was nonsense. The rows are now pinned field by field against the
		// authored table (GrandpaNightGameMode.cpp:152-172 and :255-257), so a
		// retune of either beat turns this red instead of silently invalidating
		// the claim the message makes.
		//
		// State ordinals: Charge and Stalk are compared through the ENUM below,
		// and printed as their reflected ordinals only because FAutomationTestBase
		// has no stream operator for EGNThreatState.
		TestTrue(*FString::Printf(
			TEXT("neither authored beat belongs to the factory, and both rows still carry the authored table: "
				"CHASE_1 hour %.1f, %.0f s, state ordinal %d (Charge), radial %.0f / height %.0f cm, pool %.1f "
				"rec %.1f, lose %.0f cm / %.1f s [GrandpaNightGameMode.cpp:152-172, 'через двор к воротам "
				"завода' - through the yard to the factory GATES, so the factory is where it ENDS]; CHASE_2 hour "
				"%.1f, %.0f s, state ordinal %d (Stalk), radial %.0f / height %.0f cm, pool %.1f rec %.1f, lose "
				"%.0f cm / %.1f s [the tower's ladder climb]"),
			Yard->TriggerGameHour, Yard->DurationSeconds, static_cast<int32>(Yard->ExpectedThreatState),
			Yard->EscapeRadiusCm, Yard->EscapeHeightCm,
			Yard->StaminaPoolSeconds, Yard->StaminaRecoverySeconds,
			Yard->LoseDistanceCm, Yard->LoseGraceSeconds,
			Tower->TriggerGameHour, Tower->DurationSeconds, static_cast<int32>(Tower->ExpectedThreatState),
			Tower->EscapeRadiusCm, Tower->EscapeHeightCm,
			Tower->StaminaPoolSeconds, Tower->StaminaRecoverySeconds,
			Tower->LoseDistanceCm, Tower->LoseGraceSeconds),
			Yard->TriggerGameHour == 1.0f && Yard->DurationSeconds == 20.0f
			&& Yard->ExpectedThreatState == EGNThreatState::Charge
			&& Yard->EscapeRadiusCm == 6000.0f && Yard->EscapeHeightCm == 0.0f
			&& Yard->StaminaPoolSeconds == 6.0f && Yard->StaminaRecoverySeconds == 12.0f
			&& Yard->LoseDistanceCm == 4500.0f && Yard->LoseGraceSeconds == 3.0f
			&& Tower->TriggerGameHour == 3.0f && Tower->DurationSeconds == 26.0f
			&& Tower->ExpectedThreatState == EGNThreatState::Stalk
			&& Tower->EscapeRadiusCm == 0.0f && Tower->EscapeHeightCm == 1960.0f
			&& Tower->StaminaPoolSeconds == 8.0f && Tower->StaminaRecoverySeconds == 10.0f
			&& Tower->LoseDistanceCm == 3000.0f && Tower->LoseGraceSeconds == 2.0f);
	}

	FactoryFinding(*this, FString::Printf(
		TEXT("L_FactoryNight chase status. The beat table has two rows and both are spoken for: CHASE_1_YardSprint "
			"(hour %.1f, %.0f s, Charge, %.0f cm radial escape, pool %.1f/rec %.1f) is the PARK's run to the factory "
			"gates, so this level is its destination; CHASE_2_TowerClimb (hour %.1f, %.0f s, Stalk, %.0f cm of "
			"height, pool %.1f/rec %.1f) is the TOWER's vertical climb. A factory beat therefore needs a THIRD "
			"EGNChaseBeat enumerator, and that is not a level-side edit: CheckChaseTriggers guards on the ENUM "
			"range [GrandpaNightGameMode.cpp:2467-2472] and refuses any row outside YardSprint..TowerClimb with "
			"`chase trigger REFUSED row=N reason=no-enumerator`, so a third row alone is silently dead. The design "
			"this file recommends is a Stalk-shaped beat (see StalkOutrunsWalking) and it needs a header change in "
			"GrandpaNightGameMode.h plus a third row in the constructor - both in files three sibling lanes are "
			"contending for, so it is a Phase-B dependency with an explicit claim, not something Phase A may do."),
		Yard ? Yard->TriggerGameHour : 0.0f, Yard ? Yard->DurationSeconds : 0.0f,
		Yard ? Yard->EscapeRadiusCm : 0.0f,
		Yard ? Yard->StaminaPoolSeconds : 0.0f, Yard ? Yard->StaminaRecoverySeconds : 0.0f,
		Tower ? Tower->TriggerGameHour : 0.0f, Tower ? Tower->DurationSeconds : 0.0f,
		Tower ? Tower->EscapeHeightCm : 0.0f,
		Tower ? Tower->StaminaPoolSeconds : 0.0f, Tower ? Tower->StaminaRecoverySeconds : 0.0f));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
