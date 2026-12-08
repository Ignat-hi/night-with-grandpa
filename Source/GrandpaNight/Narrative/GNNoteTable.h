// Night with Grandpa — the 1979 work-note braid, as a data table.
//
// WHY THIS FILE EXISTS
// -------------------
// GDD.md:81 names the game's only collectible narrative device:
//
//   «Сюжетная прялка: записки деда в заводе (рабочие накладные 1979–1991,
//    «проверил карусели, всё чисто», «грипп, в цех не пошёл», «внук родился,
//    карусели починил») — piecing together: улица повторяет не злость, а
//    привычку.»
//
// Until this file there was no note or collectible code in the module — a
// source search for `1979|JobSlip|WorkNote` returned comments only, and
// `_staging/roadmap/docs_4_spec.md:60` records the braid as UNVERIFIED /
// MISSING.
//
// WHAT THIS TABLE IS, AND WHAT IT IS NOT
//   * It IS the text payload (RU + EN), the stable note id, the level that
//     owns the note, and the authored world position that anchors it.
//   * It is NOT an asset. No Content/ write, no mesh, no material: the note
//     ACTOR (Narrative/GNNoteActor.h) is a trigger with a text payload, and a
//     level designer may attach a paper prop to it later. The braid is
//     playable without any new .uasset, which is the same constraint that
//     decided AGNHideVolume's shape (Hide/GNHideVolume.h).
//
// THE TEXT RULE
// -------------
// Three bodies carry GDD.md:81's work-order phrases, and the phrase is kept
// VERBATIM in Russian (matching is case-insensitive only on the first letter,
// because a sentence starts with a capital). Those three rows are marked
// `bGddQuote`. The other rows are authored from the same braid and say so;
// nothing here is presented as a GDD quote that is not one. The test file
// transcribes the three GDD phrases INDEPENDENTLY and asserts they are
// substrings of the shipped bodies, so a re-worded note is a red test rather
// than a silently rewritten GDD.
//
// PLACEMENT PROVENANCE — every coordinate was measured, not invented:
//   * L_FactoryNight: `_staging/eo_full_factory.json` actor transforms
//     (SM_Machine_1 (0,-3000,150) top z=300; SM_Machine_4 (0,2500,150) top
//     z=300; SM_Shelf_NW (-5000,-5000,300) bounds x -5400..-4600, y
//     -5100..-4900, z 0..600; SM_Barrel_1 (-3182,3182,100) top z=200).
//   * L_TowerNight: `_staging/build/build_tower_umap.py` mesh bounds —
//     Z4 deck top z=1600 (SM_TowerDecks z 240..1721), walkable ring outside
//     the tank (SM_Tower_Tank radius 348). Research/level_tower_spec_2026-09-27.md
//     :94 assigns the 1979–1991 work tickets to the Z4 tank ring.
//   * L_HomeDawn: `_staging/build/build_home_umap.py` mesh bounds in WORLD
//     space (all home meshes are pre-placed at identity) — SM_Home_Chest
//     x 18.5..113.9, y 197..247.9, z 0..49.4 inside H1 (x 0..320, y 0..260);
//     SM_Home_Bed x 700..900.4, y 240..380.4, z 0..76.2 inside H5
//     (x 640..1020, y 180..520).
//   * L_ParkNight: deliberately NO note. GDD.md:81 puts the notes in the
//     factory; the park's authored paper props do not exist, and inventing a
//     placement to fill a table row would be fabrication.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNVoiceSubsystem.h" // EGNAudioLanguage — the project's one language enum
#include "GNNoteTable.generated.h"

/**
 * One note of the braid.
 *
 * A plain struct, not a USTRUCT, for the same reason GNPlayMapPrivate::FGNBeatRow
 * is one: it is build-time data with no Blueprint surface. Blueprint reaches the
 * TEXT through UGNNoteTable's getters and the row's id; it has no business
 * holding a row of TCHAR pointers across a VM boundary.
 */
struct FGNNoteRow
{
	/** Stable id, e.g. "factory_workorder_1979". Also the collected-set key. */
	FName NoteId;

	/** Clean map name: L_FactoryNight / L_TowerNight / L_HomeDawn. */
	FName Level;

	/** Authored zone / anchor, in the level spec's own vocabulary ("H1",
	 *  "Z4", or the prop the note is pinned to). Documentation and the
	 *  placement test; not a runtime lookup key. */
	const TCHAR* Zone;

	/** World position in centimetres. 1 UE unit = 1 cm (AGENTS.md §2.2). */
	FVector Location;

	const TCHAR* TitleRu;
	const TCHAR* TitleEn;
	const TCHAR* BodyRu;
	const TCHAR* BodyEn;

	/** Where the row comes from: "GDD.md:81" for the three quotes, the spec
	 *  section for the placements, "authored" for the braid entries the GDD
	 *  names only by date range. */
	const TCHAR* Source;

	/** True when BodyRu carries GDD.md:81's phrase verbatim (case-insensitive
	 *  on the first character only). Exactly three rows are quotes. */
	bool bGddQuote;
};

/**
 * The note table: one readable list, greppable, diffable, and the only source
 * of note text and placement.
 */
UCLASS()
class GRANDPANIGHT_API UGNNoteTable : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Number of rows in the table. */
	static int32 NumNotes();

	/** Reads row Index. Returns false (Out untouched) out of range — the same
	 *  null-instead-of-shifted-row contract as UGNAudioPlayMap::GetLevelCue. */
	static bool GetNote(int32 Index, FGNNoteRow& Out);

	/** Row lookup BY VALUE, never by ordinal: the table order is a reading
	 *  order, not an id contract, and an id search makes a future reorder
	 *  harmless. Returns false (Out untouched) when the id is unknown. */
	static bool FindNote(FName NoteId, FGNNoteRow& Out);

	/** How many notes belong to a level. Zero for L_ParkNight is a designed
	 *  answer, not a missing row. */
	static int32 NumNotesForLevel(FName Level);

	/** The localized title of a note, or an empty text for an unknown id. */
	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	static FText GetNoteTitle(FName NoteId, EGNAudioLanguage Language);

	/** The localized body of a note, or an empty text for an unknown id. */
	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	static FText GetNoteBody(FName NoteId, EGNAudioLanguage Language);

	/** The level a note belongs to, or NAME_None for an unknown id. */
	UFUNCTION(BlueprintPure, Category = "Narrative|Notes")
	static FName GetNoteLevel(FName NoteId);
};
