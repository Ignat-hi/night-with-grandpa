// Night with Grandpa — the audio trigger map. See GNAudioPlayMap.h for why the
// table lives in its own file and not in the mixer.

#include "GNAudioPlayMap.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"
#include "GNVoiceSubsystem.h"
#include "GameFramework/Actor.h"
#include "Kismet/GameplayStatics.h"

namespace GNPlayMapPrivate
{
	/**
	 * One row of the trigger map.
	 *
	 * Plain struct in a named namespace, not a USTRUCT: it is build-time data
	 * with no Blueprint surface and no reflection, and putting 40 rows of it into
	 * the reflection system would add startup cost and a UHT surface for
	 * something a human edits rather than a game inspects.
	 */
	struct FGNBeatRow
	{
		EGNBeatCue Beat;
		const TCHAR* Name;
		const TCHAR* GddRef;
		/** Music bed to crossfade to, or NAME_None. */
		FName MusicClip;
		float MusicGainDb;
		/** Fade the music bus out instead of crossfading (a beat that ENDS a cue). */
		bool bStopMusic;
		/**
		 * Music-lane ONE-SHOT — the stingers and the three cutscene cues, which
		 * live on Audio/Music/ but are not beds. A separate slot from MusicClip
		 * because they go through PlayMusicOneShot (the one-shot ring, dry 2D,
		 * SOUNDGROUP_Music) rather than SetMusicBed (its own crossfade pair, so a
		 * 60 s cue cannot be stolen by the player's own footsteps).
		 */
		FName MusicStingerClip;
		float MusicStingerGainDb;
		/** Generated-lane SFX one-shot on the dry 2D bus, or NAME_None. */
		FName SfxClip;
		float SfxGainDb;
		/** Voice line through UGNVoiceSubsystem, or None. */
		EGNVoiceLineId Voice;
	};

	// -------------------------------------------------------------------------
	// MUSIC TRIM — A PLACEHOLDER, AND SAYING SO IS THE POINT
	//
	// Research/audio_coverage_gap_2026-09-28.md §3a records, in the music lane's
	// OWN words, that nobody has listened to these files: "Musical and aesthetic
	// quality is UNVERIFIED. No one has listened to these files." The same report
	// records that five of the twelve cues ship at exactly 0.00 dBFS peak, 4 dB
	// ABOVE the REAPER master bus's -4 dBFS true-peak ceiling
	// (GNGameUserSettings.cpp:3143-3153, the "Audio loudness" section comment
	// above UGNGameUserSettings::GetMasterLoudnessGain), contradicting the SFX
	// lane's published -1.50 dBTP standard (MANIFEST.md §4).
	//
	// WHY THAT ANCHOR AND NOT THE OTHER TWO. The class mentions -4 dBFS in three
	// places, and only this one ESTABLISHES the ceiling rather than leaning on it:
	// it names the bus, the tool and both parameters — "a true-peak brickwall at
	// -4 dBFS (ReaLimit, Threshold and Ceiling both at -4 dB)" — and closes on
	// "the reason the -4 dBFS ceiling exists at all". The other two are both in
	// GNGameUserSettings.h, and both are deliberately cited here BY CONTENT
	// RATHER THAN BY LINE, which is not squeamishness: while this comment was
	// being written another agent inserted an HDR block into that header and both
	// mentions slid 18 lines (:1150 -> :1168, :1162 -> :1180). One is a passing
	// aside that justifies a UPROPERTY default and hands off to
	// Research/AUDIO_MASTERING.md; the other is a back-reference from the gain to a
	// ceiling already established elsewhere. Citing either would be citing a
	// reference to the source, and citing either by number would have shipped two
	// fresh stale pointers inside the very change meant to delete them. The .cpp
	// number above is verified current and the symbol beside it is the durable
	// half.
	//
	// So these gains are NOT a mix decision. They are a conservative trim chosen
	// so an unmeasured cue cannot swamp a measured one, and every row carrying a
	// music clip logs its gain so a human can A/B it. Fixing this properly needs
	// one person with headphones, not another table.
	// -------------------------------------------------------------------------
	constexpr float GMusicBedTrimDb = -8.0f;
	// One source of truth for the music one-shot trim, shared with the cutscene
	// path (UGNAudioDirector::MusicStingerTrimDb) so the same file cannot play at
	// two different levels depending on which caller reached it.
	constexpr float GMusicStingerTrimDb = UGNAudioDirector::MusicStingerTrimDb;

	const FGNBeatRow GBeatTable[] =
	{
		// ---- Phase 1, the park (GDD.md:77) ----
		{ EGNBeatCue::ParkAmbience, TEXT("ParkAmbience"), TEXT("GDD.md:77"),
			FName(TEXT("MUS_Ambient_Park")), GMusicBedTrimDb, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// "Grandpa?.. Is that you?" — the first line Ignat says, and the one that
		// names the thing the whole night is about. GDD.md:69 puts the carousel
		// creak "in time with steps nobody can see", so this is the beat where the
		// player first hears something and does not yet know what it is.
		{ EGNBeatCue::ParkOpening, TEXT("ParkOpening"), TEXT("GDD.md:69"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat01 },

		// The opening scare. "NO CAROUSEL SFX EXISTS IN ANY LANE" was TRUE when
		// this row was written and is FALSE since w19/w20: the carousel cues were
		// generated in Batch2, registered in GClipTable and imported. The night
		// loop is Carousel_Running (8 s, 4 revolutions at 0.5 rev/s, registered
		// looped), and it is emitted from the carousel ACTOR rather than the
		// listener — see the carousel branch in FireBeat. The beat still plays
		// the player's reaction (Ignat06) on top, which is the point: the creak is
		// the world and the line is what Ignat says about it.
		{ EGNBeatCue::CarouselTurnsByItself, TEXT("CarouselTurnsByItself"), TEXT("GDD.md:69"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Carousel_Running")), 0.0f, EGNVoiceLineId::Ignat06 },

		// GDD.md:81's own work-order text is "проверил карусели, всё чисто".
		// grandpa_04 says exactly that out loud. It is the most on-design line in
		// the whole grandfather pack and it had NO trigger at all.
		{ EGNBeatCue::GrandpaChecksCarousel, TEXT("GrandpaChecksCarousel"), TEXT("GDD.md:81"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa04 },

		// The line that NAMES the identity sound: "I can hear his boots.
		// Splashing through the water" (GDD.md:110's "шлёп по воде").
		{ EGNBeatCue::IgnatHearsBoots, TEXT("IgnatHearsBoots"), TEXT("GDD.md:110"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat05 },

		{ EGNBeatCue::IgnatRainHidesSteps, TEXT("IgnatRainHidesSteps"), TEXT("GDD.md:90"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat07 },

		// GDD.md:89: the ear-mode listen verb ("мир сужается… шаги Деда становятся
		// громче/направленнее"), which is the mechanic this line reacts to.
		{ EGNBeatCue::IgnatHeIsListening, TEXT("IgnatHeIsListening"), TEXT("GDD.md:89"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat08 },

		// ---- The night clock (GDD.md:87) ----
		// NO CLOCK TICK ASSET EXISTS. Row 1 of the matrix, and the cheapest win
		// in it: seven boundaries, zero cues. ignat_03 is the one line in the pack
		// that is literally about the clock, so hour 0 gets it; the later hours
		// have nothing to play and say so rather than faking a tick out of an
		// unrelated prop.
		{ EGNBeatCue::HourZeroMark, TEXT("HourZeroMark"), TEXT("GDD.md:87"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat03 },
		{ EGNBeatCue::HourMark, TEXT("HourMark"), TEXT("GDD.md:87"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// ---- Verbs (GDD.md:90-92) ----
		// NO TORCH CLICK AND NO FLICKER BUZZ EXIST. GDD.md:91 specifies a VISUAL
		// flicker, so this is not a GDD violation — but ForceFlashlightOff is
		// documented as having to be audible, and there is nothing to be audible
		// with.
		{ EGNBeatCue::FlashlightFirstUse, TEXT("FlashlightFirstUse"), TEXT("GDD.md:91"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat04 },
		{ EGNBeatCue::IgnatFlashlightWarning, TEXT("IgnatFlashlightWarning"), TEXT("GDD.md:91"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat04 },

		// STINGER_WHISPER IS GRANDPA'S BREATH, NOT IGNAT'S. Row 40 of the matrix:
		// MANIFEST.md §2 is one 1.9 s breathy bed, while GDD.md:92 wants a player
		// air gauge that is silent on the side that matters. Deliberately routed
		// to NAME_None rather than to Stinger_Whisper, because playing the
		// antagonist's breath as the protagonist's held breath would be worse than
		// silence.
		{ EGNBeatCue::HoldBreath, TEXT("HoldBreath"), TEXT("GDD.md:92"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// ---- The antagonist (GDD.md:108-111) ----
		// "тс-с-с" — GDD.md:110 calls it his ONLY line, and this is the beat the
		// design puts it on. The canonical line, the one the GDD names, was the
		// one line the engine never fired. See the report for the owner question
		// about grandpa_03 / grandpa_08.
		{ EGNBeatCue::GrandpaHush, TEXT("GrandpaHush"), TEXT("GDD.md:110"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa01 },
		{ EGNBeatCue::GrandpaBootsSoaked, TEXT("GrandpaBootsSoaked"), TEXT("GDD.md:110"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa06 },
		{ EGNBeatCue::GrandpaRain, TEXT("GrandpaRain"), TEXT("GDD.md:67"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa05 },

		// GDD.md:78: the cobbler's workshop is where he worked for fifty years,
		// and the manifest records that the bench has NO foley at all. At least
		// the line exists.
		{ EGNBeatCue::GrandpaInWorkshop, TEXT("GrandpaInWorkshop"), TEXT("GDD.md:78"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa07 },

		// ---- Grandma, by telephone (GDD.md:113-114, :225) ----
		// All four grandmother lines are wired here and all four had NO trigger.
		// NO TELEPHONE TREATMENT EXISTS: no ring, no handset band-pass, no
		// line-quality cue. GDD.md:113's only characterisation of her is "тёплый
		// голос в наушнике" and that sound is not in the project. The exact
		// GNVoiceSubsystem change needed is in the report.
		{ EGNBeatCue::GrandmaCallPickup, TEXT("GrandmaCallPickup"), TEXT("GDD.md:113"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandma01 },
		{ EGNBeatCue::GrandmaNotByWindow, TEXT("GrandmaNotByWindow"), TEXT("GDD.md:114"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandma02 },
		{ EGNBeatCue::GrandmaFlashlight, TEXT("GrandmaFlashlight"), TEXT("GDD.md:65"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandma03 },
		{ EGNBeatCue::GrandmaGoodnight, TEXT("GrandmaGoodnight"), TEXT("GDD.md:114"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandma04 },
		{ EGNBeatCue::IgnatAnswersPhone, TEXT("IgnatAnswersPhone"), TEXT("GDD.md:114"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat09 },

		// ---- Phase 2, the factory (GDD.md:78) ----
		{ EGNBeatCue::FactoryAmbience, TEXT("FactoryAmbience"), TEXT("GDD.md:78"),
			FName(TEXT("MUS_Ambient_Factory")), GMusicBedTrimDb, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// Machines, leather, dryers, barrels (GDD.md:78). Row 14 of the matrix
		// calls these 4 props for 6 named sets.
		{ EGNBeatCue::FactoryFoley, TEXT("FactoryFoley"), TEXT("GDD.md:78"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Ratchet_Clank")), -4.0f, EGNVoiceLineId::None },

		// CS_MIDPOINT's own line: "Leather. He worked here. Half a century."
		{ EGNBeatCue::IgnatSmellsLeather, TEXT("IgnatSmellsLeather"), TEXT("GDD.md:78"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Paper_Rustle")), -2.0f, EGNVoiceLineId::Ignat10 },

		// ignat_02 is the closest thing the pack has to GDD.md:67's thesis line
		// ("если дедушка проснётся — не шуми"). It is NOT the same line: the
		// "он всегда ходит, когда дождь" half of GDD.md:67 is in no file at all.
		{ EGNBeatCue::IgnatDontMakeNoise, TEXT("IgnatDontMakeNoise"), TEXT("GDD.md:67"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat02 },

		// ---- Phase 3, the tower (GDD.md:204) ----
		// NO TOWER INTERIOR BED EXISTS. "дождь барабанит по крыше — вся башня
		// гудит" is the phase's defining acoustic and there is no file for it. Row
		// 17 of the matrix, HIGH. Reusing the park bed here would lie about the
		// level, so the row is honest and silent.
		{ EGNBeatCue::TowerAmbience, TEXT("TowerAmbience"), TEXT("GDD.md:204"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// The best-covered beat in the project (row 18): the metal-grate
		// footsteps and Ladder_Rung are real and well matched.
		{ EGNBeatCue::GrandpaClimbing, TEXT("GrandpaClimbing"), TEXT("GDD.md:204"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Ladder_Rung")), -6.0f, EGNVoiceLineId::Grandpa07 },

		// ---- Phase 4, the flat (GDD.md:208) ----
		// NO DOMESTIC AMBIENCE OF ANY KIND EXISTS. "дом защищает Игната знакомыми
		// звуками" — an entire phase with no sonic identity. Row 20, HIGH.
		{ EGNBeatCue::FlatAmbience, TEXT("FlatAmbience"), TEXT("GDD.md:208"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// "держи дверь: подслушивание (ухо к двери)". Door_Swing is the only door
		// sound in the project and there is no hold loop (row 21).
		{ EGNBeatCue::HoldTheDoor, TEXT("HoldTheDoor"), TEXT("GDD.md:208"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Door_Swing")), -3.0f, EGNVoiceLineId::None },
		{ EGNBeatCue::PeepholeWatch, TEXT("PeepholeWatch"), TEXT("GDD.md:208"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// ---- Chases (GDD.md:231-232) ----
		// GDD.md:231 says 20 s. MUS_Chase_1.wav is 60 s, 3x over, so either the
		// GDD beat or the cue is wrong. Left as the file, because re-cutting a
		// generated cue is the owner's call. The beat stops it at the chase's own
		// resolution, so the overshoot is bounded by the chase beat, not the file.
		// "heartbeat-музыка" is arguably met by a music cue, but no DISCRETE
		// heartbeat SFX exists — the manifest says so outright.
		{ EGNBeatCue::ChaseOneStart, TEXT("ChaseOneStart"), TEXT("GDD.md:231"),
			FName(TEXT("MUS_Chase_1")), GMusicBedTrimDb, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa01 },

		// Serves L_TowerNight, which DOES exist as a .umap. The note that used to
		// sit here said it did not, and it was wrong in the same way a stale line
		// number is wrong: a claim that was true when it was written and that
		// nobody re-checked afterwards. Content/L_TowerNight.umap is 109 063 bytes
		// on disk, the size AGENTS.md §4 records, alongside SM_TowerLadder — the
		// ladder the row above drives — and MUS_Chase_2.uasset is imported at
		// 6.5 MB. So the cue is NOT orphan-by-reality (row 25's premise is void).
		// What remains genuinely open is narrower and is not a table defect: no
		// PIE session has been logged in the tower, and AGENTS.md §2.4 leaves the
		// open navmesh item unresolved — Grandpa does not leave spawn — so
		// whether this row ever fires there is UNVERIFIED either way.
		{ EGNBeatCue::ChaseTwoStart, TEXT("ChaseTwoStart"), TEXT("GDD.md:232"),
			FName(TEXT("MUS_Chase_2")), GMusicBedTrimDb, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa01 },
		{ EGNBeatCue::ChaseSurvived, TEXT("ChaseSurvived"), TEXT("GDD.md:233"),
			NAME_None, 0.0f, true, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// ---- Terminal beats (GDD.md:95, :97) ----
		{ EGNBeatCue::DoorWin, TEXT("DoorWin"), TEXT("GDD.md:97"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Door_Swing")), 0.0f, EGNVoiceLineId::None },

		// STG_Win_Dawn is a music-lane one-shot, not a bed: a 14 s cue that should
		// play once and hand the night back to the rain. It is NOT one of the five
		// 0.00 dBFS files, so it needs no peak trim.
		{ EGNBeatCue::DawnWin, TEXT("DawnWin"), TEXT("GDD.md:97"),
			NAME_None, 0.0f, false, FName(TEXT("STG_Win_Dawn")), GMusicStingerTrimDb, NAME_None, 0.0f, EGNVoiceLineId::None },

		// GDD.md:95 in full: «Просто тишина: красное уходит в чёрное, и на чёрном —
		// тихое "Вас поймали. Дед догнал вас.", отсюда игрок сам возвращается в меню».
		// This row has NO SFX, NO MUSIC AND NO VOICE, ON PURPOSE. Read the block
		// in FireBeat before adding any of the three.
		{ EGNBeatCue::DeathSilence, TEXT("DeathSilence"), TEXT("GDD.md:95"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },

		// GDD.md:95's "белый шум" is the SFX lane's Stinger_Jumpscare (0.78 s,
		// -1.50 dBTP), NOT the music lane's STG_Jumpscare (5.12 s, 0.00 dBFS).
		// Row 27 of the matrix: covered twice, by two lanes, with incompatible peak
		// policy. The short one is wired; the musical one deliberately is not, and
		// that is an owner decision.
		{ EGNBeatCue::Jumpscare, TEXT("Jumpscare"), TEXT("GDD.md:95"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Stinger_Jumpscare")), 0.0f, EGNVoiceLineId::None },

		// ---- Cutscenes (GDD.md:225-227) ----
		// Lengths are 1:1 against the beats: 60 s cue for a ~60 s beat, 45 for 45.
		//
		// TWO CALLERS CAN REACH CS_INTRO_Arrival: this row, and the Sequencer
		// cutscene's mirrored event payload (UGNCutsceneReceiver dispatches
		// CS_INTRO_Arrival as a music event — measured 6 mirrored events in a
		// 360 s PIE night). They are alternative paths, not layers: the play map
		// row is the fallback for a night driven without a Sequencer player (the
		// headless/no-cutscene path), and when the receiver is live it has already
		// started the cue, so FireBeat must not be called with CutsceneIntro on
		// the same beat. Firing both would restart the cue from the top under the
		// cutscene. No behaviour change here — the caller already chooses one —
		// this records which one owns the cue so the next reader does not "fix"
		// the apparent duplicate.
		// CS_INTRO's «карусель крутится сама» (GDD.md:225) gets its spin-up on the
		// carousel actor, under the music sting. NOTE: this row has no shipping
		// caller today (grep FireBeat(CutsceneIntro): zero); the Sequencer player
		// owns the cue when it is live. The row is the fallback path, and it now
		// carries the complete cue instead of half of it.
		{ EGNBeatCue::CutsceneIntro, TEXT("CutsceneIntro"), TEXT("GDD.md:225"),
			NAME_None, 0.0f, false, FName(TEXT("CS_INTRO_Arrival")), GMusicStingerTrimDb, FName(TEXT("Carousel_SpinUp")), 0.0f, EGNVoiceLineId::None },
		{ EGNBeatCue::CutsceneMidpoint, TEXT("CutsceneMidpoint"), TEXT("GDD.md:226"),
			NAME_None, 0.0f, false, FName(TEXT("CS_MIDPOINT_Discovery")), GMusicStingerTrimDb, FName(TEXT("Paper_Rustle")), -2.0f, EGNVoiceLineId::Ignat10 },
		// The suffix "Escape" names a different game — GDD.md:227's finale is Ignat
		// AT A WINDOW watching Grandpa take off his cap, and nothing violent
		// happens. The carousel STOP now has a cue (Carousel_Stop, registered
		// one-shot); the rain stop still does not (row 33), and that half stays
		// open. Like CutsceneIntro, this row has no shipping caller today.
		{ EGNBeatCue::CutsceneFinale, TEXT("CutsceneFinale"), TEXT("GDD.md:227"),
			NAME_None, 0.0f, false, FName(TEXT("CS_FINALE_Escape_Dawn")), GMusicStingerTrimDb, FName(TEXT("Carousel_Stop")), 0.0f, EGNVoiceLineId::None },

		// ---- Menu (roadmap item 6, GDD.md:189) ----
		{ EGNBeatCue::MenuTitle, TEXT("MenuTitle"), TEXT("GDD.md:189"),
			FName(TEXT("MUS_Menu_Title")), GMusicBedTrimDb, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },
	};

	constexpr int32 GBeatTableCount = UE_ARRAY_COUNT(GBeatTable);

	/**
	 * The LEVEL-CUE table (w14): one row per level+beat, fired by the game
	 * mode's night clock through CheckLevelVoiceCues.
	 *
	 * EVERY ROW REUSES A BEAT THAT WAS ALREADY AUTHORED in GBeatTable. This
	 * table adds no text, no audio and no cutscene edit; it only supplies the
	 * caller those rows never had. That is why the count is four and not four
	 * plus whatever else looked tempting:
	 *
	 *   L_ParkNight    10.0  ParkOpening         Ignat01 — after CS_01's
	 *                                              grandpa_02 at t=7.0, so the
	 *                                              two read as an exchange
	 *   L_FactoryNight 10.0  IgnatSmellsLeather  Ignat10 — the factory's
	 *                                              opening line
	 *   L_FactoryNight 13.0  GrandpaInWorkshop   Grandpa07 — 3 s after, so the
	 *                                              factory opens on a two-line
	 *                                              exchange
	 *   L_TowerNight   10.0  HourZeroMark        Ignat03 — the tower has NO
	 *                                              cutscene (CutsceneForLevel
	 *                                              returns NAME_None), so
	 *                                              without this row the clock
	 *                                              line has no owner there at
	 *                                              all. If a tower cutscene is
	 *                                              ever authored, DELETE this
	 *                                              row in the same change.
	 *
	 * ⛔ DO NOT ADD A ROW FOR A LINE ANOTHER OWNER ALREADY DELIVERS. In
	 * particular the park must not get HourZeroMark (CS_01 owns Ignat03
	 * there) and the carousel proximity cue must not fire
	 * GrandpaChecksCarousel (CS_02 owns Grandpa04). The Ignat03 double-owner
	 * bug is already documented in GrandpaNightGameMode.h at PlayNightClockBeat
	 * ("DO NOT 'FIX' THAT BY INITIALIZING LastAnnouncedHour TO -1"), and
	 * NightWithGrandpa.Voice.PlayMap.CutsceneOwnedLinesAreNotDoubleOwned is the
	 * guard that keeps Phase 1 from re-creating it.
	 */
	const FGNLevelCueRow GLevelCueTable[] =
	{
		{ FName(TEXT("L_ParkNight")),    10.0f, EGNBeatCue::ParkOpening },
		{ FName(TEXT("L_FactoryNight")), 10.0f, EGNBeatCue::IgnatSmellsLeather },
		{ FName(TEXT("L_FactoryNight")), 13.0f, EGNBeatCue::GrandpaInWorkshop },
		{ FName(TEXT("L_TowerNight")),   10.0f, EGNBeatCue::HourZeroMark },
	};

	constexpr int32 GLevelCueCount = UE_ARRAY_COUNT(GLevelCueTable);

	/**
	 * Row lookup BY VALUE, not by ordinal.
	 *
	 * An earlier version indexed GBeatTable[Ordinal - 1], which silently couples
	 * the table's order to the enum's — and that coupling is exactly the kind that
	 * breaks: the header declares FlashlightFirstUse, HoldBreath,
	 * IgnatFlashlightWarning while the table was written in a different order, so
	 * FireBeat(HoldBreath) would have returned IgnatFlashlightWarning's row and
	 * played the wrong line for a beat, with no error anywhere. A value search is
	 * 41 string compares on an event that is not per-frame, which is free, and it
	 * makes a future reordering of either list harmless.
	 *
	 * The bounds check is kept because an out-of-range ordinal must not read past
	 * the table, matching the guard style of
	 * AGrandpaNightGameMode::FindChaseBeatRule (GrandpaNightGameMode.cpp): an
	 * early `return nullptr` for a value the table has no row for, in the same
	 * lookup-a-value-for-a-row shape as the function above, and documented there
	 * as "out-of-range still returns nullptr rather than a shifted row".
	 *
	 * NOT :734, which is what this line used to cite. That is a prose comment
	 * inside ResolveWin about setting the terminal state before FinishNight — no
	 * guard, not even a guard-shaped statement. The bad number was PROPAGATED
	 * rather than invented here: PlayChaseMusicBeat's own comment
	 * (GrandpaNightGameMode.cpp:1590) points at "the same way CheckChaseTriggers
	 * guards it (:734)" for the identical shifted-row rationale, so one wrong
	 * pointer was copied into a second file. :926 in that function is the wrong
	 * shape as well — a ternary-return-nullptr, where this is an early return —
	 * which is why the fix was to find the true guard and name it, not to shift a
	 * number. Symbol-anchored: the next edit to that file cannot rot this.
	 */
	const FGNBeatRow* FindRow(EGNBeatCue Beat)
	{
		if (Beat == EGNBeatCue::None)
		{
			return nullptr;
		}
		for (const FGNBeatRow& Row : GBeatTable)
		{
			if (Row.Beat == Beat)
			{
				return &Row;
			}
		}
		return nullptr;
	}

	/**
	 * The world to play into, or null.
	 *
	 * NOT the first world context. GEngine->GetWorldContexts() is the engine's
	 * own registry (Engine.h:3597) and CreateNewWorldContext APPENDS to it, so
	 * index 0 is the FIRST context this process ever created — in the editor that
	 * is the editor world, which has no game instance. GetSubsystem on it returns
	 * null, which is why every beat logged `reason=no-UGNAudioDirector` while the
	 * mixer was provably up (GrandpaNightGameMode.cpp:962 logs the director as
	 * resolved, and names this pattern in the same line as the wrong one).
	 *
	 * The director is a UGameInstanceSubsystem
	 * (`class GRANDPANIGHT_API UGNAudioDirector : public UGameInstanceSubsystem`,
	 * GNAudioDirector.h:507), so the only context worth returning is one that
	 * actually HAS a game instance — which is exactly the resolution the working
	 * path uses, GetGameInstance() then GetSubsystem<>
	 * (GrandpaNightGameMode.cpp:942 and :949). Same loop idiom as
	 * GNSpatialDownmix.cpp:743. FWorldContext::World() is Engine.h:478,
	 * UWorld::GetGameInstance() is World.h:4387. All six pointers re-read from
	 * disk on 2026-12-06 — the previous set (`:3608`, `:196`, `:433`, `:176-183`,
	 * `:719`, `:4386`) was inherited and every one of them was wrong, the class
	 * line while the sentence beside it claimed the number was "still current".
	 * The symbol is the durable half; the number is re-checked or it is not
	 * written.
	 *
	 * First match wins. Correct for this project, which is single-player; under
	 * multi-client PIE there is more than one valid answer and this stays
	 * arbitrary rather than wrong.
	 */
	UWorld* ResolveWorld()
	{
		if (IsRunningDedicatedServer() || !GEngine)
		{
			return nullptr;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* const World = Context.World();
			if (World != nullptr && World->GetGameInstance() != nullptr)
			{
				return World;
			}
		}
		return nullptr;
	}

	UGNAudioDirector* ResolveDirector()
	{
		UWorld* World = ResolveWorld();
		UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
		return GameInstance ? GameInstance->GetSubsystem<UGNAudioDirector>() : nullptr;
	}

	/**
	 * Is this id a CAROUSEL cue? The carousel family is positional; every other
	 * generated id belongs on the dry 2D bus. Decided by the id NAMESPACE rather
	 * than by a second list of three names, so a fourth carousel cue added to the
	 * clip table is positional the moment it is registered — a list here could
	 * silently drift from GClipTable, which is the failure this avoids.
	 */
	bool IsCarouselClip(FName ClipId)
	{
		return ClipId.ToString().StartsWith(TEXT("Carousel_"), ESearchCase::CaseSensitive);
	}

	/**
	 * The carousel's world position, from the level actor tagged GNAudioCarousel.
	 *
	 * There is no C++ object for the carousel: GNCutsceneReceiver.cpp records the
	 * GN_CarouselTurning flag and hands it to Blueprint, and the level-side prop
	 * owns the mesh. So the audio side asks the WORLD, not a hard-coded vector —
	 * a constant here would be a second owner of a level position. The game
	 * mode's proximity predicate measures from the world origin
	 * (GrandpaNightGameMode.cpp ShouldFireCarouselCue, FVector::ZeroVector),
	 * which is where the park's plaza props sit; the tag is what the level wave
	 * must add to the prop, and until it does the cue REFUSES by name rather
	 * than falling back to 2D.
	 *
	 * Deterministic with more than one tagged actor: actor name order, and a
	 * warning, because two anchors is a level bug that should be heard.
	 */
	bool ResolveCarouselAnchor(UWorld* World, FVector& OutLocation)
	{
		if (World == nullptr)
		{
			return false;
		}

		TArray<AActor*> Anchors;
		UGameplayStatics::GetAllActorsWithTag(World, FName(TEXT("GNAudioCarousel")), Anchors);
		if (Anchors.Num() == 0)
		{
			return false;
		}

		Anchors.Sort([](const AActor& A, const AActor& B) { return A.GetName() < B.GetName(); });
		if (Anchors.Num() > 1)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] carousel anchor is ambiguous: %d actors carry the tag GNAudioCarousel; using '%s'"),
				Anchors.Num(), *Anchors[0]->GetName());
		}

		OutLocation = Anchors[0]->GetActorLocation();
		return true;
	}
}

bool UGNAudioPlayMap::FireBeat(EGNBeatCue Beat)
{
	using namespace GNPlayMapPrivate;

	const FGNBeatRow* Row = FindRow(Beat);
	if (!Row)
	{
		// The row count is in the refusal line on purpose: a beat with no row is
		// almost always an enum entry that was added without a table entry, and
		// printing both counts makes that visible in one grep instead of two.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] BEAT REFUSED name=%s reason=no-table-row (table has %d rows, EGNBeatCue::Count=%d)"),
			*UEnum::GetValueAsString(Beat), GNPlayMapPrivate::GBeatTableCount, static_cast<int32>(EGNBeatCue::Count));
		return false;
	}

	UWorld* const World = ResolveWorld();
	if (!World)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] BEAT %s gdd=%s skipped reason=no-world"), Row->Name, Row->GddRef);
		return false;
	}

	UGNAudioDirector* const Audio = ResolveDirector();
	if (!Audio)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] BEAT %s gdd=%s skipped reason=no-UGNAudioDirector"), Row->Name, Row->GddRef);
		return false;
	}

	// Four independent layers. "At least one played" is the return value, and
	// each layer's own outcome is in the log, so a beat that half-lands is
	// legible rather than silently partial.
	//
	// A LAYER REPORTS WHAT IT DID, NOT WHAT IT ASKED FOR. Every arm below used to
	// print `clip@dB` unconditionally while discarding the call's bool, so a
	// refused id — unknown name, no free voice, refused music lane — logged a
	// clip exactly like a successful one. `:FAIL` is appended only on a false
	// return, so `clip@-3.0dB` now means the call returned true and
	// `clip@-3.0dB:FAIL` means it was asked for and refused. This is the same
	// distinction RV14-12 drew for the voice line's `component=`.
	bool bAnyPlayed = false;
	FString MusicResult = TEXT("none");
	FString StingerResult = TEXT("none");
	FString SfxResult = TEXT("none");
	FString VoiceResult = TEXT("none");

	// --- music bed (or a stop) ---
	if (Row->bStopMusic)
	{
		Audio->StopMusicBed();
		MusicResult = TEXT("stopped");
		// A stop is a success: the beat asked for silence on the bus and got it.
		bAnyPlayed = true;
	}
	else if (!Row->MusicClip.IsNone())
	{
		const bool bBed = Audio->SetMusicBed(Row->MusicClip, Row->MusicGainDb);
		bAnyPlayed |= bBed;
		MusicResult = FString::Printf(TEXT("%s@%.1fdB%s"), *Row->MusicClip.ToString(), Row->MusicGainDb,
			bBed ? TEXT("") : TEXT(":FAIL"));
	}

	// --- music-lane stinger ---
	if (!Row->MusicStingerClip.IsNone())
	{
		const bool bStinger = Audio->PlayMusicOneShot(Row->MusicStingerClip, Row->MusicStingerGainDb);
		bAnyPlayed |= bStinger;
		StingerResult = FString::Printf(TEXT("%s@%.1fdB%s"),
			*Row->MusicStingerClip.ToString(), Row->MusicStingerGainDb,
			bStinger ? TEXT("") : TEXT(":FAIL"));
	}

	// --- generated-lane sfx ---
	if (!Row->SfxClip.IsNone())
	{
		if (IsCarouselClip(Row->SfxClip))
		{
			// GDD.md:170 «точечный 3D»: the carousel is a POINT SOURCE in the
			// park, so its cues go to the director's spatial carousel voice with
			// the anchor's location, never to PlayOneShot's dry 2D bus.
			FVector CarouselLocation;
			if (ResolveCarouselAnchor(World, CarouselLocation))
			{
				const bool bSfx = Audio->PlayCarouselCue(Row->SfxClip, CarouselLocation, Row->SfxGainDb);
				bAnyPlayed |= bSfx;
				SfxResult = FString::Printf(TEXT("%s@%.1fdB@(%.0f,%.0f,%.0f)%s"),
					*Row->SfxClip.ToString(), Row->SfxGainDb,
					CarouselLocation.X, CarouselLocation.Y, CarouselLocation.Z,
					bSfx ? TEXT("") : TEXT(":FAIL"));
			}
			else
			{
				// NO 2D FALLBACK. A cue that quietly loses its direction sounds
				// like it is playing correctly and is the wrong mix; the beat names
				// the missing anchor instead. The level hookup is one actor tag
				// (GNAudioCarousel) — see ResolveCarouselAnchor.
				SfxResult = TEXT("carousel-anchor-missing(tag GNAudioCarousel)");
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] BEAT %s carousel cue '%s' refused reason=no-anchor — no actor in '%s' carries the tag GNAudioCarousel"),
					Row->Name, *Row->SfxClip.ToString(), *World->GetMapName());
			}
		}
		else
		{
			const bool bSfx = Audio->PlayOneShot(Row->SfxClip, Row->SfxGainDb);
			bAnyPlayed |= bSfx;
			SfxResult = FString::Printf(TEXT("%s@%.1fdB%s"), *Row->SfxClip.ToString(), Row->SfxGainDb,
				bSfx ? TEXT("") : TEXT(":FAIL"));
		}
	}
	else
	{
		// WHY A REASON INSTEAD OF A BLANK. A beat that is silent on purpose and a
		// beat that is silent because an asset is missing look IDENTICAL in a log
		// that just says "nothing played", and that is exactly the confusion that
		// let 61 files sit unreferenced for weeks. So the absence names itself.
		switch (Beat)
		{
		case EGNBeatCue::DeathSilence:
			SfxResult = TEXT("none-BY-DESIGN(GDD.md:95 the fail state is silence)");
			break;
		case EGNBeatCue::HourMark:
			SfxResult = TEXT("none-no-clock-tick-asset");
			break;
		case EGNBeatCue::HoldBreath:
			SfxResult = TEXT("none-no-player-breath-asset(Stinger_Whisper is Grandpa's)");
			break;
		case EGNBeatCue::FlashlightFirstUse:
		case EGNBeatCue::IgnatFlashlightWarning:
			SfxResult = TEXT("none-no-torch-click-asset");
			break;
		case EGNBeatCue::TowerAmbience:
			SfxResult = TEXT("none-no-tower-bed-asset(GDD.md:204)");
			break;
		case EGNBeatCue::FlatAmbience:
			SfxResult = TEXT("none-no-domestic-bed-asset(GDD.md:208)");
			break;
		case EGNBeatCue::PeepholeWatch:
		case EGNBeatCue::CutsceneFinale:
		case EGNBeatCue::HourZeroMark:
		default:
			SfxResult = TEXT("none");
			break;
		}
	}

	// --- voice, through the subsystem that owns the lane ---
	if (Row->Voice != EGNVoiceLineId::None)
	{
		bAnyPlayed |= PlayVoiceLine(Row->Voice);
		VoiceResult = UEnum::GetValueAsString(Row->Voice);
	}

	// The one line that names the beat, the GDD clause it serves, and what each
	// layer actually did. A beat that produced no sound is greppable here by its
	// REASON, which is how a coverage gap stays a log entry instead of becoming
	// an absence.
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] BEAT name=%s gdd=%s music=%s stinger=%s sfx=%s voice=%s played=%d"),
		Row->Name, Row->GddRef, *MusicResult, *StingerResult, *SfxResult, *VoiceResult,
		bAnyPlayed ? 1 : 0);

	return bAnyPlayed;
}

void UGNAudioPlayMap::StopMusic(const FString& Reason)
{
	if (UGNAudioDirector* const Audio = GNPlayMapPrivate::ResolveDirector())
	{
		Audio->StopMusicBed();
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] music stop reason='%s'"), *Reason);
		return;
	}
	UE_LOG(LogGNLog, Warning, TEXT("[GNLog] music stop skipped reason='%s' cause=no-UGNAudioDirector"), *Reason);
}

FName UGNAudioPlayMap::GetBeatName(EGNBeatCue Beat)
{
	const GNPlayMapPrivate::FGNBeatRow* Row = GNPlayMapPrivate::FindRow(Beat);
	return Row ? FName(Row->Name) : NAME_None;
}

FString UGNAudioPlayMap::GetBeatGddRef(EGNBeatCue Beat)
{
	const GNPlayMapPrivate::FGNBeatRow* Row = GNPlayMapPrivate::FindRow(Beat);
	return Row ? FString(Row->GddRef) : FString();
}

int32 UGNAudioPlayMap::NumLevelCues()
{
	return GNPlayMapPrivate::GLevelCueCount;
}

bool UGNAudioPlayMap::GetLevelCue(int32 Index, FGNLevelCueRow& Out)
{
	if (Index < 0 || Index >= GNPlayMapPrivate::GLevelCueCount)
	{
		return false;
	}
	Out = GNPlayMapPrivate::GLevelCueTable[Index];
	return true;
}

bool UGNAudioPlayMap::ShouldFireLevelCue(float ElapsedSeconds, float AtSeconds, bool bCutscenePlaying)
{
	// The floor first, exactly as UGNHudWidget::ShouldRevealObjective orders it:
	// a cue inside the delay is not a cue that is waiting for the cutscene, and
	// reporting it as one would make the log lie about why nothing played.
	if (ElapsedSeconds < AtSeconds)
	{
		return false;
	}
	return !bCutscenePlaying;
}

EGNVoiceLineId UGNAudioPlayMap::GetBeatVoiceId(EGNBeatCue Beat)
{
	const GNPlayMapPrivate::FGNBeatRow* Row = GNPlayMapPrivate::FindRow(Beat);
	return Row ? Row->Voice : EGNVoiceLineId::None;
}

FName UGNAudioPlayMap::GetBeatSfxClip(EGNBeatCue Beat)
{
	const GNPlayMapPrivate::FGNBeatRow* Row = GNPlayMapPrivate::FindRow(Beat);
	return Row ? Row->SfxClip : NAME_None;
}

bool UGNAudioPlayMap::PlayVoiceLine(EGNVoiceLineId LineId)
{
	if (LineId == EGNVoiceLineId::None)
	{
		return false;
	}

	UWorld* const World = GNPlayMapPrivate::ResolveWorld();
	if (!World)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] VOICE line=%s skipped reason=no-world"),
			*UEnum::GetValueAsString(LineId));
		return false;
	}

	// The OWNER of the voice lane. UGNVoiceSubsystem is a UTickableWorldSubsystem
	// (GNVoiceSubsystem.h, `class UGNVoiceSubsystem` — the previous pointer, :77,
	// was GRANDPANIGHT_API int32 GNNumVoiceLineIds(), a free function; symbol-
	// anchored so the next edit to that header cannot rot it), so it is reached
	// from the world, not from the game instance the director lives on. Routing
	// through it rather than through the director is the whole point: the
	// director's registry has no voice lane precisely so a voice line can never
	// be mixed into the spatial bed.
	UGNVoiceSubsystem* const Voice = World->GetSubsystem<UGNVoiceSubsystem>();
	if (!Voice)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] VOICE line=%s skipped reason=no-UGNVoiceSubsystem"),
			*UEnum::GetValueAsString(LineId));
		return false;
	}

	const bool bPlayed = Voice->PlayVoiceLine(LineId);
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] VOICE line=%s played=%d"),
		*UEnum::GetValueAsString(LineId), bPlayed ? 1 : 0);
	return bPlayed;
}

void UGNAudioPlayMap::SetListenMode(bool bEnabled)
{
	if (UGNAudioDirector* const Audio = GNPlayMapPrivate::ResolveDirector())
	{
		Audio->SetEarMode(bEnabled);
	}
	else
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] listen mode skipped reason=no-UGNAudioDirector"));
	}
}

bool UGNAudioPlayMap::IsListenMode()
{
	const UGNAudioDirector* const Audio = GNPlayMapPrivate::ResolveDirector();
	return Audio ? Audio->IsEarMode() : false;
}

// =========================================================================
// Console trigger
// -------------------------------------------------------------------------
// `gn.beat <name>` exists so any row can be fired on demand from a PIE session
// with no editor round-trip. Ordinals would be shorter but they move every time
// a beat is inserted into the enum; names do not, and a name is what the log
// prints anyway, so the console and the log speak the same word.
// =========================================================================

static FAutoConsoleCommand GNAudioBeatCmd(
	TEXT("gn.beat"),
	TEXT("Fire one beat from GNAudioPlayMap by NAME (e.g. ChaseOneStart, DeathSilence, "
	     "CarouselTurnsByItself). `gn.beat` with no argument lists every beat."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		if (Args.Num() < 1)
		{
			// Every row, name and GDD ref, so the table can be read off the console
			// rather than off the source.
			for (uint8 Index = 1; Index < static_cast<uint8>(EGNBeatCue::Count); ++Index)
			{
				const EGNBeatCue Beat = static_cast<EGNBeatCue>(Index);
				UE_LOG(LogGNLog, Log, TEXT("[GNLog] BEAT LIST name=%s gdd=%s"),
					*UGNAudioPlayMap::GetBeatName(Beat).ToString(),
					*UGNAudioPlayMap::GetBeatGddRef(Beat));
			}
			return;
		}

		const FName Wanted(*Args[0]);
		for (uint8 Index = 1; Index < static_cast<uint8>(EGNBeatCue::Count); ++Index)
		{
			const EGNBeatCue Beat = static_cast<EGNBeatCue>(Index);
			if (UGNAudioPlayMap::GetBeatName(Beat) == Wanted)
			{
				UGNAudioPlayMap::FireBeat(Beat);
				return;
			}
		}
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] BEAT REFUSED name='%s' reason=no-such-beat — `gn.beat` with no argument lists them"),
			*Args[0]);
	}));
