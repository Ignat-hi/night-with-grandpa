// Night with Grandpa - the receiving half of the three Sequencer cutscenes.
// The payload contract, and the reason this file is shaped the way it is, are
// in GNCutsceneReceiver.h. Read that before editing anything here.

#include "GNCutsceneReceiver.h"

#include "Animation/AnimSequence.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GNAudioDirector.h"
#include "GNThreat.h"
#include "GNVoiceSubsystem.h"
#include "GrandpaNightGameMode.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FrameTime.h"
#include "MovieSceneSequencePlayer.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectIterator.h"

namespace GNCutscenePrivate
{
	// =========================================================================
	// The world, and the two subsystems
	// =========================================================================

	/**
	 * The world to resolve into, or null.
	 *
	 * NOT the first world context. GEngine->GetWorldContexts() is the engine's
	 * own registry (Runtime/Engine/Classes/Engine/Engine.h:3608) and
	 * CreateNewWorldContext APPENDS to it, so index 0 is the FIRST context this
	 * process ever created - in the editor that is the editor world, which has no
	 * game instance. A subsystem lookup on it returns null, which is why every
	 * audio beat logged `no-UGNAudioDirector` while the mixer was provably up.
	 *
	 * "Has a game instance" is the predicate, for two different reasons on the
	 * two subsystems, and both are the engine's own marker for a real game/PIE
	 * world:
	 *   UGNAudioDirector is a UGameInstanceSubsystem (GNAudioDirector.h:433), so
	 *     the game instance IS the route - there is no world-side lookup for it.
	 *   UGNVoiceSubsystem is a UTickableWorldSubsystem (GNVoiceSubsystem.h:85),
	 *     so World->GetSubsystem is an UNGATED lookup in THAT world's
	 *     collection: on the editor world it would not return null, it would
	 *     return a real subsystem the game never plays through.
	 *
	 * This is a verbatim copy of the idiom at GNAudioPlayMap.cpp:331
	 * ResolveWorld, which is the fix that made the beat path work, and the same
	 * loop as GNVoiceSubsystem.cpp:765. FWorldContext::World() is Engine.h:478,
	 * UWorld::GetGameInstance() is World.h:4386.
	 *
	 * The register of working instances already lives in GNAudioDirector.h:425
	 * ("GNAudioPlayMap.cpp ResolveWorld, GNSpatialDownmix.cpp:719, and
	 * GNAudioDirector.cpp GNAudioWorldForConsole()") plus the voice console
	 * path; this file is a further consumer of that idiom, not a fourth fix.
	 * GNSpatialDownmix.cpp:719 is listed there but walks the same list under a
	 * DIFFERENT predicate - Context.WorldType == Game/PIE (Engine.h:357) rather
	 * than "has a game instance". Both reject the editor world; the game-instance
	 * test is used here because it is the one the working audio path uses, and
	 * because it stays correct for a world that owns a game instance but is not
	 * the one being played.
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

	UGNAudioDirector* ResolveAudioDirector()
	{
		UWorld* const World = ResolveWorld();
		UGameInstance* const GameInstance = World ? World->GetGameInstance() : nullptr;
		return GameInstance ? GameInstance->GetSubsystem<UGNAudioDirector>() : nullptr;
	}

	UGNVoiceSubsystem* ResolveVoiceSubsystem()
	{
		UWorld* const World = ResolveWorld();
		return World ? World->GetSubsystem<UGNVoiceSubsystem>() : nullptr;
	}

	// =========================================================================
	// Voice line id: "grandpa_02" -> EGNVoiceLineId::Grandpa02
	// =========================================================================

	/**
	 * "Grandpa02" -> "grandpa_02".
	 *
	 * Derived from the reflected enum NAME rather than written out as a 22-row
	 * table. A hand-written table is a second naming scheme that drifts: adding
	 * EGNVoiceLineId::Ignat11 would leave the row missing and the line
	 * unplayable from a cutscene with no compile error and no log line, which is
	 * the same class of bug as the hardcoded "1..22" the voice console used to
	 * carry (GNVoiceSubsystem.cpp:799-802).
	 *
	 * The rule the shipped 22 names all satisfy: lowercase, with an underscore
	 * inserted before the trailing run of digits. Checked against
	 * GNNumVoiceLineIds() below, and against the real manifest again at call
	 * time, so a name that breaks the rule is a warning rather than a silent
	 * miss.
	 */
	FString VoiceEnumNameToKey(const FString& EnumName)
	{
		FString Lower = EnumName.ToLower();

		int32 DigitStart = Lower.Len();
		while (DigitStart > 0 && FChar::IsDigit(Lower[DigitStart - 1]))
		{
			--DigitStart;
		}
		if (DigitStart > 0 && DigitStart < Lower.Len())
		{
			Lower = Lower.Left(DigitStart) + TEXT("_") + Lower.Right(Lower.Len() - DigitStart);
		}
		return Lower;
	}

	/** Line key -> EGNVoiceLineId, built once from the reflected enum. */
	const TMap<FString, EGNVoiceLineId>& VoiceKeyToId()
	{
		static TMap<FString, EGNVoiceLineId> Map;
		if (Map.Num() == 0)
		{
			const UEnum* const Enum = StaticEnum<EGNVoiceLineId>();
			if (Enum)
			{
				for (int32 Index = 0; Index < Enum->NumEnums(); ++Index)
				{
					const int64 Raw = Enum->GetValueByIndex(Index);
					if (Raw == static_cast<int64>(EGNVoiceLineId::None))
					{
						continue;
					}

					// ⛔ SKIP THE UENUM _MAX SENTINEL. Measured on a live PIE run of
					// L_ParkNight, which is the only way this shows up:
					//
					//   cutscene voice id table MISMATCH derived=23 expected=22
					//   ... [egnvoicelineid_max=23 grandma_01=19 ... ignat_10=10]
					//
					// UHT appends a `_MAX` entry to a UENUM, so the reflected enum has a
					// 23rd value that is not a voice line. The skip above is by VALUE and
					// only catches None (0), so the sentinel - ordinal 23 - sailed through
					// and VoiceEnumNameToKey turned it into the key "egnvoicelineid_max".
					// The map therefore carried one phantom row and the count check fired on
					// every run.
					//
					// Two notes on how this was found, because both are the same mistake:
					//
					//  - The check was correct and the CODE was wrong. It compared a derived
					//    set against GNNumVoiceLineIds(), which is the right comparison, and
					//    it was right to complain.
					//  - ⛔ I REFUTED THE OBVIOUS HYPOTHESIS WITH A BAD INSTRUMENT. A byte
					//    scan of the built module for "_MAX" came back absent, and I took
					//    that as proof the sentinel did not exist. It did: the name is
					//    EGNVoiceLineId_MAX, and a literal substring scan for "_MAX" over a
					//    compiled binary is not evidence of absence - reflection data is not
					//    stored the way source strings are. This is the SAME trap as the
					//    cutscene assets, where a name-table hit produced a phantom
					//    bindings=1 and the real answer was binding_count 0. A grep that says
					//    "not found" in a binary has proved nothing until something else
					//    corroborates it.
					//
					// The fix is by NAME because _MAX is UHT's documented sentinel spelling
					// and the alternative - comparing against GNNumVoiceLineIds() - cannot
					// identify WHICH entry is at fault, only that one is. The map now holds
					// exactly the 22 real lines.
					const FString EnumName = Enum->GetNameStringByIndex(Index);
					if (EnumName.EndsWith(TEXT("_MAX"), ESearchCase::CaseSensitive))
					{
						continue;
					}

					const FString Key = VoiceEnumNameToKey(EnumName);
					if (!Key.IsEmpty())
					{
						Map.Add(Key, static_cast<EGNVoiceLineId>(Raw));
					}
				}
			}

			// GNNumVoiceLineIds() (GNVoiceSubsystem.h:77) is the exported count
			// of ids VoiceIdToKey recognises, so a disagreement means an enum
			// entry this file's naming rule mis-spells. Said out loud, because
			// the alternative is a line that is simply unreachable from a
			// cutscene.
			const int32 Expected = GNNumVoiceLineIds();
			if (Map.Num() != Expected)
			{
				// ⛔ AND THE WARNING NAMES THE KEYS. It reported a bare
				// "derived=23 expected=22" on a live PIE run of L_ParkNight, and a bare
				// count is not actionable: EGNVoiceLineId has exactly 22 real entries
				// (Ignat01-10, Grandpa01-08, Grandma01-04), and VoiceEnumNameToKey
				// applied to those 22 names yields 22 DISTINCT keys - so 23 is not
				// derivable by reading the source. Three hypotheses were formed and all
				// three were wrong, one of them a hidden _MAX sentinel that `_MAX`
				// being absent from the built module then refuted. A count that cannot
				// be explained by reading the code is the same defect as a layout
				// constant that cannot: it reports a number and withholds the thing the
				// reader needs. So it prints every key, and - the part that actually
				// isolates the culprit - every id's ORDINAL, because a 23rd entry can
				// only be an ordinal the switch in GNVoiceSubsystem.cpp:179-204 does
				// not cover, and the manifest names its ids in the same ordinals.
				//
				// `VoiceIdToKey` is NOT called here on purpose: it is file-static in
				// GNVoiceSubsystem.cpp and deliberately not exported, so asking it
				// "is this key real?" from here would mean widening an API for a log
				// line. GNNumVoiceLineIds() is the exported authority and it is already
				// the other half of this comparison.
				TArray<FString> Described;
				Described.Reserve(Map.Num());
				for (const TPair<FString, EGNVoiceLineId>& Pair : Map)
				{
					Described.Add(FString::Printf(TEXT("%s=%d"),
						*Pair.Key, static_cast<int32>(Pair.Value)));
				}
				Described.Sort();

				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] cutscene voice id table MISMATCH derived=%d expected=%d. "
					"Every derived key, as key=ordinal - the ordinal is what "
					"GNVoiceSubsystem::VoiceIdToKey switches on, so an entry here "
					"that is NOT a real line shows as an ordinal it does not cover: [%s]"),
					Map.Num(), Expected, *FString::Join(Described, TEXT(" ")));
			}
		}
		return Map;
	}

	// =========================================================================
	// The two numeric arguments. Both are strings; both must be REFUSED, not
	// silently zeroed, and the reason has to say which string was bad.
	// =========================================================================

	/**
	 * Strict decimal / sign / exponent validation, hand written.
	 *
	 * FString::IsNumeric does NOT exist in 5.8.3 (grep of
	 * Runtime/Core/Public/Containers/UnrealString.h.inl returns nothing for it),
	 * and FString::ToFloat / ToInt and FCString::Atof / Atoi (CString.h:500 and
	 * :510) all return 0 for unparseable text without saying so - which is
	 * exactly the "silently do nothing" failure this receiver exists to
	 * prevent. So the gate is written out.
	 *
	 * "nan", "inf" and a hex literal are rejected on purpose: none of them is
	 * what a hand-authored "0.75" or "1" turns into, and all three survive a
	 * naive isdigit-style pass.
	 */
	bool IsStrictlyNumeric(const FString& Text)
	{
		int32 Index = 0;
		int32 DigitsBefore = 0;
		int32 DigitsAfter = 0;

		if (Index < Text.Len() && (Text[Index] == TEXT('+') || Text[Index] == TEXT('-')))
		{
			++Index;
		}
		while (Index < Text.Len() && FChar::IsDigit(Text[Index]))
		{
			++Index;
			++DigitsBefore;
		}
		if (Index < Text.Len() && Text[Index] == TEXT('.'))
		{
			++Index;
			while (Index < Text.Len() && FChar::IsDigit(Text[Index]))
			{
				++Index;
				++DigitsAfter;
			}
		}
		if (DigitsBefore == 0 && DigitsAfter == 0)
		{
			return false;
		}
		if (Index < Text.Len() && (Text[Index] == TEXT('e') || Text[Index] == TEXT('E')))
		{
			++Index;
			if (Index < Text.Len() && (Text[Index] == TEXT('+') || Text[Index] == TEXT('-')))
			{
				++Index;
			}
			int32 ExponentDigits = 0;
			while (Index < Text.Len() && FChar::IsDigit(Text[Index]))
			{
				++Index;
				++ExponentDigits;
			}
			if (ExponentDigits == 0)
			{
				return false;
			}
		}
		return Index == Text.Len();
	}

	// =========================================================================
	// The six payload keys, as literals
	// =========================================================================

	// The first three are the ACTION_ constants in
	// _staging/build/author_cutscenes.py (actions at :188-190, flags at
	// :197-202, PAYLOAD_KEYS at :204); ActionPlayAnim is the w23 fourth key,
	// authored into CS_03_Dawn by the editor lane. They are duplicated rather
	// than shared because that script is a STANDALONE python that must not
	// import `unreal` and runs outside the editor; a shared header is not an
	// option, and a mismatch is caught by the unknown-action and no-such-flag
	// warnings below rather than by a compile.
	const TCHAR* const ActionPlayVoiceLine = TEXT("PlayVoiceLine");
	const TCHAR* const ActionPlaySting = TEXT("PlaySting");
	const TCHAR* const ActionPlayAnim = TEXT("PlayAnim");
	const TCHAR* const ActionSetGameplayFlag = TEXT("SetGameplayFlag");

	/**
	 * Where PlayAnim's LineId resolves: /Game/GN_Character/<LineId>.
	 *
	 * The ShortName contract is deliberate. A payload that could carry a full
	 * package path would let a sequence asset choose what plays on the
	 * antagonist, and the LineId key is already a short identifier on the other
	 * action that uses it (a subtitles.json voice key). The one authored value
	 * today is "GN_TurnHeadBack" (Content/GN_Character/GN_TurnHeadBack.uasset,
	 * a 1.0 s head tilt on GN_Grandpa_Skeleton).
	 */
	const TCHAR* const AnimAssetFolder = TEXT("/Game/GN_Character");

	const TCHAR* const FlagInputLocked = TEXT("GN_InputLocked");
	const TCHAR* const FlagInputFree = TEXT("GN_InputFree");
	const TCHAR* const FlagCarousel = TEXT("GN_CarouselTurning");
	const TCHAR* const FlagChaseArmed = TEXT("GN_ChaseArmed");
	const TCHAR* const FlagScareArmed = TEXT("GN_ScareArmed");
	const TCHAR* const FlagDawn = TEXT("GN_Dawn");
}

// =========================================================================
// Construction / teardown
// =========================================================================

UGNCutsceneReceiver::UGNCutsceneReceiver()
{
	// No tick. Everything here is a direct call from the event endpoint, and a
	// tick on a component that sits in three Director Blueprints is a per-frame
	// cost for a frame number that is only read when something is refused.
	// FTickFunction::bCanEverTick is Engine/Classes/Engine/EngineBaseTypes.h:213.
	PrimaryComponentTick.bCanEverTick = false;
}

void UGNCutsceneReceiver::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Every exit path, including a seamless travel. A lock left standing across
	// the transition is a player who cannot move in the next level, and nothing
	// else would release it.
	SetPlayerInputLocked(false);

	Super::EndPlay(EndPlayReason);
}

// =========================================================================
// The endpoint
// =========================================================================

void UGNCutsceneReceiver::OnCutsceneEvent_Implementation(const FString& Action, const FString& LineId,
	const FString& CueId, const FString& Flag, const FString& Value, const FString& IntArg)
{
	HandleCutsceneEvent(Action, LineId, CueId, Flag, Value, IntArg);
}

bool UGNCutsceneReceiver::HandleCutsceneEvent(const FString& Action, const FString& LineId,
	const FString& CueId, const FString& Flag, const FString& Value, const FString& IntArg)
{
	using namespace GNCutscenePrivate;

	const FString Site = DescribeSite();

	// Whitespace is trimmed and nothing else is normalised. A key that differs
	// from the contract in any other way is refused loudly, because a receiver
	// that guesses is a receiver that hides a typo in a 1500-frame sequence.
	const FString ActionKey = Action.TrimStartAndEnd();

	if (ActionKey.IsEmpty())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s reason=empty-action (known: %s / %s / %s / %s)"),
			*Site, ActionPlayVoiceLine, ActionPlaySting, ActionPlayAnim, ActionSetGameplayFlag);
		return false;
	}

	if (ActionKey == ActionPlayVoiceLine)
	{
		return PlayVoiceLineById(LineId, Site);
	}

	if (ActionKey == ActionPlaySting)
	{
		return PlayCueById(CueId, Site);
	}

	if (ActionKey == ActionPlayAnim)
	{
		return PlayAnimById(LineId, Site);
	}

	if (ActionKey != ActionSetGameplayFlag)
	{
		// Two things can be wrong here and neither is loud at runtime. A
		// misspelled Action reaches this function as a perfectly ordinary
		// string, and an Action key with no matching pin is stripped from the
		// payload at Blueprint compile with only a Message Log Note
		// (MovieSceneDirectorBlueprintUtils.cpp:337-347).
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s reason=unknown-action action='%s' (known: %s / %s / %s / %s)"),
			*Site, *ActionKey, ActionPlayVoiceLine, ActionPlaySting, ActionPlayAnim, ActionSetGameplayFlag);
		return false;
	}

	// Both numbers are parsed ONCE, here, for the one action that takes them,
	// and each refusal names the string that was bad. An empty string is the
	// authored form of "this beat does not use that key" and is not an error.
	float ParsedValue = 0.0f;
	bool bValueGiven = false;
	const FString ValueText = Value.TrimStartAndEnd();
	if (!ValueText.IsEmpty())
	{
		if (IsStrictlyNumeric(ValueText))
		{
			ParsedValue = FCString::Atof(*ValueText);
			bValueGiven = true;
		}
		else
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene REFUSED at %s action=SetGameplayFlag flag='%s' reason=unparseable-Value value='%s' — expected a decimal string such as \"0.75\""),
				*Site, *Flag.TrimStartAndEnd(), *ValueText);
			return false;
		}
	}

	int32 ParsedIntArg = 0;
	bool bIntArgGiven = false;
	const FString IntText = IntArg.TrimStartAndEnd();
	if (!IntText.IsEmpty())
	{
		// A fractional IntArg is refused rather than truncated. FCString::Atoi
		// (CString.h:500) would turn "1.5" into 1 and say nothing, and a chase
		// level that silently arrived one step down from the one the sequence
		// authored is a bug nobody would find by reading the sequence.
		if (IsStrictlyNumeric(IntText) && !IntText.Contains(TEXT(".")) && !IntText.Contains(TEXT("e")) && !IntText.Contains(TEXT("E")))
		{
			ParsedIntArg = FCString::Atoi(*IntText);
			bIntArgGiven = true;
		}
		else
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene REFUSED at %s action=SetGameplayFlag flag='%s' reason=unparseable-IntArg int='%s' — expected a whole decimal integer such as \"1\""),
				*Site, *Flag.TrimStartAndEnd(), *IntText);
			return false;
		}
	}

	return ApplyGameplayFlag(Flag, ParsedValue, ParsedIntArg, bValueGiven, bIntArgGiven, Site);
}

// =========================================================================
// Action: PlayVoiceLine
// =========================================================================

bool UGNCutsceneReceiver::PlayVoiceLineById(const FString& LineId, const FString& Site)
{
	using namespace GNCutscenePrivate;

	const FString Key = LineId.TrimStartAndEnd();
	if (Key.IsEmpty())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayVoiceLine reason=empty-LineId (expected a key from Audio/Voice/subtitles.json, e.g. \"grandpa_02\")"),
			*Site);
		return false;
	}

	UGNVoiceSubsystem* const Voice = ResolveVoiceSubsystem();
	if (!Voice)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayVoiceLine line_id='%s' reason=no-UGNVoiceSubsystem — the world-context loop found no world with a game instance (this is the editor-world bug, not a missing asset)"),
			*Site, *Key);
		return false;
	}

	// The manifest IS the id set, so validation is against the real file rather
	// than against a table baked into this file. LoadVoiceManifest is
	// idempotent and lazy by design (GNVoiceSubsystem.h:106-116) and
	// ResolveVoiceFile returns empty for an id the manifest does not carry, so
	// together they answer "is this a line Audio/Voice actually ships?".
	if (!Voice->LoadVoiceManifest())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayVoiceLine line_id='%s' reason=manifest-unreadable (Audio/Voice/subtitles.json)"),
			*Site, *Key);
		return false;
	}

	const EGNVoiceLineId* const Found = VoiceKeyToId().Find(Key.ToLower());
	if (!Found)
	{
		// A refused id is otherwise completely silent: the engine hands an
		// unmatched payload to this function and nothing downstream ever learns
		// the id was wrong. The count is in the line so the reader can tell a
		// typo from a key from a future build.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayVoiceLine line_id='%s' reason=not-a-voice-line-id (EGNVoiceLineId has %d playable ids; ids are the subtitles.json keys)"),
			*Site, *Key, GNNumVoiceLineIds());
		return false;
	}

	if (Voice->ResolveVoiceFile(*Found, Voice->GetLanguage()).IsEmpty())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayVoiceLine line_id='%s' reason=not-in-Audio/Voice/subtitles.json"),
			*Site, *Key);
		return false;
	}

	const bool bPlayed = Voice->PlayVoiceLine(*Found);
	if (bPlayed)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene voice at %s line_id='%s' enum=%s"),
			*Site, *Key, *UEnum::GetValueAsString(*Found));
		return true;
	}

	// PlayVoiceLine refuses for its own reasons (no world, WAV missing or
	// malformed) and has already logged them; this line only says WHICH key from
	// WHICH sequence, which the subsystem's own log does not.
	UE_LOG(LogGNLog, Warning,
		TEXT("[GNLog] cutscene REFUSED at %s action=PlayVoiceLine line_id='%s' reason=UGNVoiceSubsystem-refused (see the voice line above for which)"),
		*Site, *Key);
	return false;
}

// =========================================================================
// Action: PlaySting
// =========================================================================

bool UGNCutsceneReceiver::PlayCueById(const FString& CueId, const FString& Site)
{
	using namespace GNCutscenePrivate;

	const FString Id = CueId.TrimStartAndEnd();
	if (Id.IsEmpty())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlaySting reason=empty-CueId (expected a UGNAudioDirector registry id, e.g. \"Stinger_Whisper\" or \"CS_INTRO_Arrival\")"),
			*Site);
		return false;
	}

	UGNAudioDirector* const Director = ResolveAudioDirector();
	if (!Director)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlaySting cue_id='%s' reason=no-UGNAudioDirector — the world-context loop found no world with a game instance (this is the editor-world bug, not a missing asset)"),
			*Site, *Id);
		return false;
	}

	// The registry is the 64 literal rows of GClipTable
	// (GNAudioDirector.cpp:340-436; the count is UE_ARRAY_COUNT, :438) and KnownClips is PRIVATE
	// (GNAudioDirector.h:1043) with no public "is this id known" query, so the
	// LANE is chosen from the id's prefix. A heuristic, and a wrong guess is not
	// silent, which is the property that matters here:
	//   - a music-lane call on a generated id is refused by the director itself
	//     with `music one-shot REFUSED ... reason=not-in-music-lane`
	//     (GNAudioDirector.cpp:1328-1335);
	//   - an id in neither lane is refused by ResolveClip with
	//     `unknown clip '...'` (:1848-1854);
	//   - both are Warnings, and the second names the folder it does know.
	// All 12 music-lane ids are MUS_* (5), CS_* (3) or STG_* (4) - :320-331, so
	// the prefix test cannot miss one.
	const bool bMusicLane = Id.StartsWith(TEXT("MUS_")) || Id.StartsWith(TEXT("CS_")) || Id.StartsWith(TEXT("STG_"));

	// The music trim is passed explicitly rather than left to the 0.0 default.
	// Until this was fixed, the cutscene path was the only music caller that did
	// not apply the authored trim, so CS_INTRO_Arrival played 3 dB louder over
	// the intro dialogue than its own play-map row specified. The value is named
	// rather than cited by line, because a line number here would drift and this
	// project has already shipped three wrong pointers that way.
	const bool bPlayed = bMusicLane
		? Director->PlayMusicOneShot(FName(*Id), UGNAudioDirector::MusicStingerTrimDb)
		: Director->PlayOneShot(FName(*Id));

	if (bPlayed)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene sting at %s cue_id='%s' lane=%s"),
			*Site, *Id, bMusicLane ? TEXT("music") : TEXT("generated"));
		return true;
	}

	// Two different things can land here: an id the registry has no row for
	// (the director's own `unknown clip` line is already in the log, and THAT is
	// the one to read first), or a one-shot ring that was full. The candidate
	// list is named rather than described because a misspelled id is the
	// expected failure, and a list of what DOES exist is the whole cost of a
	// fix. Note that none of the three cues author_cutscenes.py currently
	// authors (sting_park_distant, sting_factory_press, sting_dawn_riser) is in
	// the registry: the stingers are Stinger_* and the cutscene cues are CS_*, so
	// those three keys WILL land here at runtime.
	UE_LOG(LogGNLog, Warning,
		TEXT("[GNLog] cutscene REFUSED at %s action=PlaySting cue_id='%s' reason=director-refused — read the director's line above; `unknown clip` means the id is not one of the 64 rows, which are under Audio/Generated (Park_Ambience, Rain_Bed_Heavy, Wind_Bed_Gusty, Factory_RoomTone, Footstep_*, Metal_Creak_*, Door_Swing, Chain_Rattle, Glass_Break, Stinger_Approach, Stinger_Whisper, Stinger_Jumpscare, Stinger_Death, Endo_*, Distant_Thunder*) and Audio/Music (MUS_Ambient_Park, MUS_Ambient_Factory, MUS_Chase_1, MUS_Chase_2, MUS_Menu_Title, CS_INTRO_Arrival, CS_MIDPOINT_Discovery, CS_FINALE_Escape_Dawn, STG_Jumpscare, STG_Death, STG_Lose, STG_Win_Dawn); a voice id is deliberately not routable here"),
		*Site, *Id);
	return false;
}

// =========================================================================
// Action: PlayAnim
// =========================================================================

/**
 * PlayAnim: put one animation sequence on the night's antagonist.
 *
 * THE ORDER OF THE CHECKS IS DELIBERATE, and it differs from the two actions
 * above. The asset is resolved BEFORE the world, because the two steps know
 * different things:
 *
 *   - LineId -> /Game/GN_Character/<LineId> is a pure CONTENT lookup.
 *     LoadObject needs no world, so a typo'd name is refusable in the editor
 *     world - which is exactly where `gn.cutscene.event` is typed. Resolving
 *     the world first would make the payload's own validity depend on where
 *     it was fired.
 *   - it keeps the refusal observable: `reason=no-such-anim-asset` is pinned
 *     by a headless test (GNCutsceneEndpointTests.cpp section 13), while the
 *     world-dependent refusals below stay the ones a PIE receipt owns.
 *
 * THE READBACK IS THE HONESTY. AGNThreat::PlayAnim is void (GNThreat.h:409-410)
 * and returns silently when the mesh is null (GNThreat.cpp:2012-2016), so
 * returning true on the call alone would credit a beat that did nothing -
 * the same defect RV12-F8 fixed for the input-lock flag. GetCurrentAnimSequence
 * (GNThreat.h:482-483) reads the single-node instance's CurrentAsset, which
 * PlayAnimation writes synchronously (GNThreat.cpp:2044-2045); a mismatch
 * means the asset never reached the mesh and is reported as a refusal.
 */
bool UGNCutsceneReceiver::PlayAnimById(const FString& LineId, const FString& Site)
{
	using namespace GNCutscenePrivate;

	const FString Key = LineId.TrimStartAndEnd();
	if (Key.IsEmpty())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayAnim reason=empty-LineId (expected an animation sequence name under %s, e.g. \"GN_TurnHeadBack\")"),
			*Site, AnimAssetFolder);
		return false;
	}

	const FString PackagePath = FString::Printf(TEXT("%s/%s"), AnimAssetFolder, *Key);
	UAnimSequence* const Anim = LoadObject<UAnimSequence>(nullptr, *PackagePath);
	if (!Anim)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayAnim line_id='%s' reason=no-such-anim-asset path='%s' — LineId must be the SHORT NAME of a UAnimSequence under %s"),
			*Site, *Key, *PackagePath, AnimAssetFolder);
		return false;
	}

	UWorld* const World = ResolveWorld();
	if (!World)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayAnim line_id='%s' reason=no-world — the world-context loop found no world with a game instance (this is the editor-world bug, not a missing asset)"),
			*Site, *Key);
		return false;
	}

	AGrandpaNightGameMode* const GameMode = World->GetAuthGameMode<AGrandpaNightGameMode>();
	if (!GameMode)
	{
		// A synthesized or editor world has no authority game mode - UWorld
		// exposes the getter only (World.h:3879-3889) and the game mode is
		// created by the game instance's load path, so only a real PIE,
		// commandlet or packaged world has one. That is the state
		// PlayAnimNeedsAGameMode pins.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayAnim line_id='%s' reason=no-game-mode — the world's authority game mode is not an AGrandpaNightGameMode, so there is no owner to find the night's threat through"),
			*Site, *Key);
		return false;
	}

	AGNThreat* const Threat = GameMode->Threat;
	if (!Threat)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayAnim line_id='%s' reason=no-threat — the game mode has not spawned or adopted an AGNThreat, so there is nothing to animate"),
			*Site, *Key);
		return false;
	}

	Threat->PlayAnim(Anim, /*bLooping=*/false);

	// Report what happened, not what was asked for. PlayAnim's own line
	// (`threat anim play ... live='...'`) is already in the log; this reads the
	// same live accessor and turns a silent no-op into an accepted=0 for the
	// endpoint's mirror.
	const UAnimSequence* const Live = Threat->GetCurrentAnimSequence();
	if (Live != Anim)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=PlayAnim line_id='%s' reason=play-not-applied wanted='%s' live='%s' — AGNThreat::PlayAnim returned without the asset reaching the mesh"),
			*Site, *Key, *Anim->GetName(), Live ? *Live->GetName() : TEXT("None"));
		return false;
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene anim at %s line_id='%s' path='%s' threat='%s' live='%s' looping=0"),
		*Site, *Key, *Anim->GetPathName(), *Threat->GetName(), *Live->GetName());
	return true;
}

// =========================================================================
// Action: SetGameplayFlag
// =========================================================================

bool UGNCutsceneReceiver::ApplyGameplayFlag(const FString& Flag, float Value, int32 IntArg,
	bool bValueGiven, bool bIntArgGiven, const FString& Site)
{
	using namespace GNCutscenePrivate;

	const FString Name = Flag.TrimStartAndEnd();
	if (Name.IsEmpty())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at %s action=SetGameplayFlag reason=empty-Flag (known: %s, %s, %s, %s, %s, %s)"),
			*Site, FlagInputLocked, FlagInputFree, FlagCarousel, FlagChaseArmed, FlagScareArmed, FlagDawn);
		return false;
	}

	if (Name == FlagInputLocked || Name == FlagInputFree)
	{
		// The one flag pair with a real C++ target. SetPlayerInputLocked owns
		// the stacking, the controller identity and the log line.
		const bool bWantLocked = (Name == FlagInputLocked);
		SetPlayerInputLocked(bWantLocked);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene flag at %s flag=%s target=C++ (player input) locked=%d"),
			*Site, *Name, bPlayerInputLocked ? 1 : 0);
		// ⛔ REPORT WHAT HAPPENED, NOT WHAT WAS ASKED FOR (RV12-F8). SetPlayerInputLocked
		// is void: with no player controller it logs `reason=no-player-controller` and
		// deliberately leaves the state unchanged, and until 2026-12-06 this branch
		// returned true anyway - so the mirror logged accepted=1 and MirroredEventCount
		// credited a lock that never happened, while the receiver's own line said it was
		// refused. The equality keeps an already-in-state call a SUCCESS (the idempotent
		// no-op the stacking guard exists for) and makes a refused one visible to the
		// mirror as accepted=0.
		return bPlayerInputLocked == bWantLocked;
	}

	if (Name == FlagCarousel || Name == FlagChaseArmed || Name == FlagScareArmed || Name == FlagDawn)
	{
		// NO C++ TARGET, AND THAT IS THE POINT, one reason per flag:
		//   GN_CarouselTurning  a level-side prop. There is no C++ object to call.
		//   GN_ChaseArmed      AGrandpaNightGameMode::StartChaseBeat is
		//                      deliberately NOT BlueprintCallable and is
		//                      protected (GrandpaNightGameMode.h:286) - a chase a
		//                      level can open two different ways is a chase no
		//                      test can reproduce, and that is written down at
		//                      :223-227.
		//   GN_ScareArmed      the target is OnJumpscareStarted, a
		//                      BlueprintImplementableEvent on the game mode
		//                      (GrandpaNightGameMode.h:489).
		//   GN_Dawn            a mirror of GetNightOutcome() == Survived;
		//                      there is no setter, and inventing one would be a
		//                      way to reach a win that does not exist.
		// So the receiver records it, hands it to Blueprint, and says at Log
		// level that Blueprint owns it. A Warning here would train the eye to
		// ignore the flag warning that does matter - the one below, for a flag
		// nobody implemented.
		OnGameplayFlag.Broadcast(FName(*Name), Value, IntArg);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene flag at %s flag=%s value=%.4f int=%d given=(value:%d intarg:%d) target=blueprint (no C++ target)"),
			*Site, *Name, Value, IntArg, bValueGiven ? 1 : 0, bIntArgGiven ? 1 : 0);
		return true;
	}

	UE_LOG(LogGNLog, Warning,
		TEXT("[GNLog] cutscene REFUSED at %s action=SetGameplayFlag flag='%s' reason=no-such-flag (implemented: %s, %s, %s, %s, %s, %s)"),
		*Site, *Name, FlagInputLocked, FlagInputFree, FlagCarousel, FlagChaseArmed, FlagScareArmed, FlagDawn);
	return false;
}

// =========================================================================
// Player input
// =========================================================================

void UGNCutsceneReceiver::SetPlayerInputLocked(bool bLocked)
{
	// AController::SetIgnoreMoveInput / SetIgnoreLookInput (Controller.h:360 and
	// :375) are STACKED counters, and the header says so at :356: consecutive
	// calls stack up and require the same amount of calls to undo. Two lock keys
	// in a row and one free key leaves the player locked for the rest of the
	// night with nothing in the log to explain it, so the call is idempotent
	// against a remembered bool. Same guard as
	// AGNShotDirectorActor::bPlayerInputLocked (GNShotDirector.h:263-265).
	if (bPlayerInputLocked == bLocked)
	{
		return;
	}

	APlayerController* PC = nullptr;
	if (bLocked)
	{
		UWorld* const World = GNCutscenePrivate::ResolveWorld();
		PC = World ? World->GetFirstPlayerController() : nullptr;
		if (!PC)
		{
			// The state is deliberately NOT flipped, so the next key retries
			// rather than leaving a half-applied lock.
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene input lock refused reason=no-player-controller (state left locked=%d — a later key will retry)"),
				bPlayerInputLocked ? 1 : 0);
			return;
		}
	}
	else
	{
		// The controller that TOOK the counters, not whatever is first now.
		// Possession can change mid-cutscene, the counters live on the
		// controller, and releasing on a different one strands the original.
		PC = LockedController.Get();
	}

	if (PC)
	{
		PC->SetIgnoreMoveInput(bLocked);
		PC->SetIgnoreLookInput(bLocked);
	}

	// The state flips even when PC is null on the way OUT, and that is correct
	// rather than a shortcut: a controller that has been destroyed took its
	// counters with it, so there is nothing left to release, and leaving
	// bPlayerInputLocked set would make every later GN_InputFree a no-op and
	// every later GN_InputLocked unreachable.
	bPlayerInputLocked = bLocked;
	LockedController = PC;
	if (!bLocked)
	{
		LockedController.Reset();
	}

	// The verbosity is chosen by an if and not by a ternary expression:
	// UE_LOG token-pastes its Verbosity argument into
	// UE_LOG_EXPAND_IS_FATAL_<Verbosity> (Logging/LogMacros.h:101), so
	// UE_LOG(LogGNLog, bLocked ? Log : Warning, ...) expands to a macro name
	// that does not exist and fails to compile.
	//
	// Locking is Log and RELEASING is Warning on purpose. Every cutscene locks
	// twice over in a session and releases rarely - the GN_InputFree key is one
	// authored key, and if a sequence ends early, is skipped, or is interrupted,
	// the release is the one that never arrives. It should be the noisy one.
	if (bLocked)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] cutscene input LOCKED controller=%s"),
			PC ? *PC->GetName() : TEXT("none"));
	}
	else
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] cutscene input released controller=%s"),
			PC ? *PC->GetName() : TEXT("none"));
	}

	// Scope, stated honestly and unchanged from AGNShotDirectorActor:576-591:
	// those two gate the legacy axis path only. Enhanced Input never consults
	// IsMoveInputIgnored, so this does NOT stop AGNCharacter's MoveAction or
	// LookAction. Taking the gameplay mapping context away is Blueprint's half.
}

// =========================================================================
// Diagnostics
// =========================================================================

FString UGNCutsceneReceiver::DescribeSite() const
{
	// FString on BOTH arms of the ternary, not TEXT("...") on one and
	// FName::ToString() on the other: a const TCHAR* and an FString have a
	// conversion in each direction, so that mixed ternary is ambiguous and does
	// not compile. There is no other such ternary in this module.
	const FString Seq = ActiveSequence.IsNone() ? FString(TEXT("<no-sequence>")) : ActiveSequence.ToString();

	// The frame is read LIVE off the sequence player because the payload carries
	// no frame, and a refusal without one cannot be traced back to a key. A
	// Sequencer event key fires while the player is evaluating the frame it has
	// just advanced to, so for the integer-frame keys author_cutscenes.py writes
	// (every beat in it is an integer at 30 fps) this IS the key's own frame.
	//
	// With no player bound the line says frame=? rather than claiming a frame it
	// does not have: a wrong frame in a warning is worse than an absent one,
	// because it sends the reader to the wrong key.
	int32 Frame = INDEX_NONE;
	// SequencePlayer.Get() rather than the TObjectPtr itself: Cast is declared
	// as template<To, From> To* Cast(From*), so a TObjectPtr argument would
	// have to deduce From* from a class type and the implicit conversion to
	// UObject* would happen too late. Get() is const, so this stays legal inside
	// a const method.
	if (const UMovieSceneSequencePlayer* const Player = Cast<UMovieSceneSequencePlayer>(SequencePlayer.Get()))
	{
		// The rate is GetFrameRate(), NOT GetDisplayRate(). The latter is
		// protected (declared MovieSceneSequencePlayer.h:557, under the
		// protected: at :523) and its definition carries no MOVIESCENE_API
		// (MovieSceneSequencePlayer.cpp:813), so it was unreachable from here
		// twice over - access AND link. GetFrameRate() is public
		// (MovieSceneSequencePlayer.h:255, under the public: at :230) and is
		// documented "Get this sequence's display rate".
		//
		// It is also the RIGHT rate, not merely an accessible one.
		// GetCurrentTime() returns FQualifiedFrameTime(Time,
		// PlayPosition.GetInputRate()) (MovieSceneSequencePlayer.cpp:604-608)
		// and GetFrameRate() returns that same PlayPosition.GetInputRate(), so
		// this converts a rate to itself - ConvertFrameTime early-returns on
		// SourceRate == DestinationRate (FrameRate.h:267-270) and never reaches
		// the check(SourceRate.Numerator != 0) at :275. The authored display
		// rate is 30, so what is printed is a frame and not a 24000 Hz tick
		// count, which is the whole reason for converting at all.
		//
		// The guard the removed null tick resolution used to imply, relocated
		// onto the rate: a rate we do not have is a frame we do not have, so an
		// invalid rate leaves Frame at INDEX_NONE and the line says frame=?
		// rather than dividing by a denominator that was never there.
		const FFrameRate DisplayRate = Player->GetFrameRate();
		if (DisplayRate.IsValid())
		{
			const FFrameTime DisplayFrames = Player->GetCurrentTime().ConvertTo(DisplayRate);
			// RoundToInt(double) returns int64 (GenericPlatformMath.h:325), so the
			// narrowing to int32 is explicit rather than left to the compiler's
			// warning level.
			Frame = static_cast<int32>(FMath::RoundToInt(DisplayFrames.AsDecimal()));
		}
	}

	return FString::Printf(TEXT("seq='%s' frame=%s"),
		*Seq, Frame == INDEX_NONE ? TEXT("?") : *FString::FromInt(Frame));
}

// =========================================================================
// gn.cutscene.event
// =========================================================================
//
// The acceptance path that needs no Sequencer, no endpoint and no Director
// Blueprint graph: it finds the receiver already sitting in the level and fires
// one payload at it, which exercises the same six parameters, the same dispatch
// and the same refusals. In the same spirit as gn.voice.play / gn.voice.list
// (GNVoiceSubsystem.cpp:782, :838) - one console call is the whole test.
//
//   gn.cutscene.event PlayVoiceLine grandpa_02
//   gn.cutscene.event PlaySting Stinger_Whisper
//   gn.cutscene.event PlayAnim GN_TurnHeadBack
//   gn.cutscene.event Action=SetGameplayFlag Flag=GN_InputLocked
//   gn.cutscene.event Action=SetGameplayFlag Flag=GN_ScareArmed Value=0.75
//
// ⛔ AN EMPTY "" ARGUMENT CANNOT SKIP A POSITION (RV12-F9), and the two examples
// that used `"" ""` above were never invocable. The console manager tokenises the
// command line with FParse::Token (ConsoleManager.cpp:3163) and that call returns
// `Arg.Len() > 0` (Parse.cpp:935-1016), so the FIRST empty quoted token ENDS the
// argument list: `SetGameplayFlag "" "" GN_InputLocked` arrives as one argument and
// is refused with reason=empty-Flag. The named form needs no empty tokens. Both
// forms are accepted below, so the two positional examples that always worked keep
// working; when ANY argument contains '=' the named form is used.

static FAutoConsoleCommand GNCutsceneEventCmd(
	TEXT("gn.cutscene.event"),
	TEXT("Fire one cutscene payload exactly as a Sequencer event key would.\n")
	TEXT("  positional: gn.cutscene.event <Action> <LineId> <CueId> <Flag> <Value> <IntArg>\n")
	TEXT("  named:      gn.cutscene.event Action=SetGameplayFlag Flag=GN_InputLocked\n")
	TEXT("  Action is PlayVoiceLine | PlaySting | PlayAnim | SetGameplayFlag. An EMPTY \"\" argument\n")
	TEXT("  cannot skip a position - the tokenizer stops at an empty token, so the argument\n")
	TEXT("  list is truncated there. Use the named form whenever a middle argument is unused."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		auto Arg = [&Args](int32 Index)
		{
			return Args.IsValidIndex(Index) ? Args[Index] : FString();
		};

		// ---- the two accepted forms ------------------------------------------------
		// Named (`Key=Value`, any order, absent keys stay empty) whenever any argument
		// contains '=', positional otherwise. Named is the only form that can express an
		// unused MIDDLE argument - see the empty-token note above the command (RV12-F9).
		FString Action, LineId, CueId, Flag, Value, IntArg;
		bool bNamed = false;
		for (const FString& Candidate : Args)
		{
			if (Candidate.Contains(TEXT("=")))
			{
				bNamed = true;
				break;
			}
		}
		if (bNamed)
		{
			auto Named = [&Args](const TCHAR* Key, FString& Out)
			{
				const FString Prefix = FString::Printf(TEXT("%s="), Key);
				for (const FString& Candidate : Args)
				{
					if (Candidate.StartsWith(Prefix, ESearchCase::IgnoreCase))
					{
						Out = Candidate.RightChop(Prefix.Len());
						return;
					}
				}
			};
			Named(TEXT("Action"), Action);
			Named(TEXT("LineId"), LineId);
			Named(TEXT("CueId"), CueId);
			Named(TEXT("Flag"), Flag);
			Named(TEXT("Value"), Value);
			Named(TEXT("IntArg"), IntArg);
		}
		else
		{
			Action = Arg(0);
			LineId = Arg(1);
			CueId = Arg(2);
			Flag = Arg(3);
			Value = Arg(4);
			IntArg = Arg(5);
		}

		// A TObjectIterator rather than a world scan on purpose: the receiver is
		// on a Director Blueprint, and asking "how many are there" first turns
		// the two failure modes a person actually hits - no receiver at all, and
		// two of them because an actor was copied - into two distinct lines.
		UGNCutsceneReceiver* Receiver = nullptr;
		int32 Count = 0;
		// ⛔ NO `It(It)`. That is SELF-INITIALISATION (RV12-F1): the initializer names the
		// variable being declared, so the implicitly generated copy constructor reads an
		// uninitialised TObjectIteratorBase (UObjectIterator.h:346-431) and the loop walks
		// a garbage object array - UB, a possible crash on console entry or scope exit,
		// and a possible bogus receiver. The zero-argument form is the supported idiom:
		// every parameter of that constructor defaults (UObjectIterator.h:482-485), and
		// every other TObjectIterator in this project already uses it.
		for (TObjectIterator<UGNCutsceneReceiver> It; It; ++It)
		{
			++Count;
			if (!Receiver)
			{
				Receiver = *It;
			}
		}

		if (!Receiver)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene console: no UGNCutsceneReceiver in the world — a payload is INERT until a Director Blueprint adds an Event Endpoint on the sequence's event track and points it at OnCutsceneEvent"));
			return;
		}
		if (Count > 1)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene console: %d receivers in the world, firing the first — the rest will not be driven"), Count);
		}

		Receiver->HandleCutsceneEvent(Action, LineId, CueId, Flag, Value, IntArg);
	}));
