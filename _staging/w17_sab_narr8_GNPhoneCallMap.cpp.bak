// Night with Grandpa — the phone-call trigger map. See the header for why the
// four grandma/Ignat09 rows are gameplay beats and which cutscene keys are
// still missing.

#include "Narrative/GNPhoneCallMap.h"

#include "GNAudioPlayMap.h" // ShouldFireLevelCue — the shared clock/cutscene gate

namespace GNPhonePrivate
{
	/**
	 * The author's phone braid, in the order the night reaches it.
	 *
	 * TIMING IS MEASURED, NOT ROUNDED TO TASTE. The durations below are the
	 * shipped subtitles.json values, and every gap is the tightest whole second
	 * that leaves the PREVIOUS line finished in BOTH languages:
	 *
	 *   IntroShift      grandma_01  3.351 RU / 3.119 EN  -> 12.0, ends <= 15.35
	 *   IntroNotByWindow grandma_02 1.961 RU / 1.883 EN  -> 16.0, ends <= 17.96
	 *   IntroGoodnight  grandma_04  1.757 RU / 1.811 EN  -> 18.0, ends <= 19.76
	 *   FinaleCallback  ignat_09    3.518 RU / 2.355 EN  -> 450.0 (Home's night
	 *                   clock is 480 s since the 2026-12-08 P1-2 retune; 450 is
	 *                   the first second of the last half-minute, and the line
	 *                   ends by 453.52, before CS_03 could start)
	 *
	 * grandma_03 has NO row on purpose: CS_03_Dawn already carries it at t=0.8
	 * (design_voice_triggers.md §2 row 21). One line, one owner.
	 */
	const FGNPhoneBeatRow GPhoneTable[] =
	{
		// GDD.md:225 puts the call inside CS_INTRO. The shipped CS_01 asset has
		// no grandmother key, so the cluster is delivered as a park level beat
		// after the intro cutscene — the cutscene veto in ShouldFirePhoneBeat is
		// what guarantees "after".
		{ EGNPhoneBeat::IntroShift, TEXT("IntroShift"),
			EGNVoiceLineId::Grandma01, FName(TEXT("L_ParkNight")), 12.0f,
			FVector::ZeroVector, 0.0f,
			TEXT("GDD.md:225 + SEQUENCER_BUILD_SPEC.md INTRO.4") },

		{ EGNPhoneBeat::IntroNotByWindow, TEXT("IntroNotByWindow"),
			EGNVoiceLineId::Grandma02, FName(TEXT("L_ParkNight")), 16.0f,
			FVector::ZeroVector, 0.0f,
			TEXT("GDD.md:114 + SEQUENCER_BUILD_SPEC.md INTRO.4") },

		// The sign-off. In the authored shot list it follows grandma_03; that
		// line is CS_03's, so the cluster here is 01 -> 02 -> 04 (the call's
		// opening, her one instruction, and the goodnight).
		{ EGNPhoneBeat::IntroGoodnight, TEXT("IntroGoodnight"),
			EGNVoiceLineId::Grandma04, FName(TEXT("L_ParkNight")), 18.0f,
			FVector::ZeroVector, 0.0f,
			TEXT("GDD.md:114 + SEQUENCER_BUILD_SPEC.md INTRO.5 (grandma_03 excluded: CS_03 owns it)") },

		// SEQUENCER_BUILD_SPEC.md FINALE.6: the one-take move H1 -> H6, and
		// ignat_09 at the window. The zone is the H6 alcove measured in
		// _staging/build/build_home_umap.py: H6 x 1240..1480, y -160..0, south
		// window at x 1306..1414, y=-181. Centre (1360,-80), 300 cm reaches the
		// whole alcove.
		{ EGNPhoneBeat::FinaleCallback, TEXT("FinaleCallback"),
			EGNVoiceLineId::Ignat09, FName(TEXT("L_HomeDawn")), 450.0f,
			FVector(1360.0, -80.0, 0.0), 300.0f,
			TEXT("SEQUENCER_BUILD_SPEC.md FINALE.6 + LEVELS_TOWER_HOMEDAWN_SPEC.md §3.2 H6") },
	};

	constexpr int32 GPhoneCount = UE_ARRAY_COUNT(GPhoneTable);

	const FGNPhoneBeatRow* FindRow(EGNPhoneBeat Beat)
	{
		if (Beat == EGNPhoneBeat::None || Beat == EGNPhoneBeat::Count)
		{
			return nullptr;
		}
		for (const FGNPhoneBeatRow& Row : GPhoneTable)
		{
			if (Row.Beat == Beat)
			{
				return &Row;
			}
		}
		return nullptr;
	}
}

int32 UGNPhoneCallMap::NumPhoneBeats()
{
	return GNPhonePrivate::GPhoneCount;
}

bool UGNPhoneCallMap::GetPhoneBeat(int32 Index, FGNPhoneBeatRow& Out)
{
	if (Index < 0 || Index >= GNPhonePrivate::GPhoneCount)
	{
		return false;
	}
	Out = GNPhonePrivate::GPhoneTable[Index];
	return true;
}

bool UGNPhoneCallMap::FindPhoneBeat(EGNPhoneBeat Beat, FGNPhoneBeatRow& Out)
{
	const FGNPhoneBeatRow* const Row = GNPhonePrivate::FindRow(Beat);
	if (Row == nullptr)
	{
		return false;
	}
	Out = *Row;
	return true;
}

FName UGNPhoneCallMap::GetPhoneBeatName(EGNPhoneBeat Beat)
{
	const FGNPhoneBeatRow* const Row = GNPhonePrivate::FindRow(Beat);
	return Row != nullptr ? FName(Row->Name) : NAME_None;
}

EGNVoiceLineId UGNPhoneCallMap::GetPhoneBeatLine(EGNPhoneBeat Beat)
{
	const FGNPhoneBeatRow* const Row = GNPhonePrivate::FindRow(Beat);
	return Row != nullptr ? Row->Line : EGNVoiceLineId::None;
}

FString UGNPhoneCallMap::GetPhoneBeatSource(EGNPhoneBeat Beat)
{
	const FGNPhoneBeatRow* const Row = GNPhonePrivate::FindRow(Beat);
	return Row != nullptr ? FString(Row->Source) : FString();
}

bool UGNPhoneCallMap::ShouldFirePhoneBeat(float ElapsedSeconds, float AtSeconds,
	bool bCutscenePlaying, bool bPlayerInZone)
{
	// The clock floor and the cutscene veto are NOT re-implemented here: see
	// the header. The zone term is this map's own and defaults on when a row
	// has no zone (the subsystem passes true for radius <= 0).
	return bPlayerInZone
		&& UGNAudioPlayMap::ShouldFireLevelCue(ElapsedSeconds, AtSeconds, bCutscenePlaying);
}
