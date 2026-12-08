// Night with Grandpa — the 1979 work-note table. See the header for the
// provenance rule: three bodies carry GDD.md:81's phrases verbatim, the rest
// are authored from the same braid and marked as such.

#include "Narrative/GNNoteTable.h"

namespace GNNotePrivate
{
	/**
	 * The braid, in reading order: factory 1979 → 1991, the tower's rounds
	 * board, then the two papers waiting at home.
	 *
	 * READING ORDER IS NOT AN ID CONTRACT. FindNote searches by value, so a
	 * future reorder cannot repoint anything. The order here is the order the
	 * player meets the papers in a night that follows the GDD's phases.
	 */
	const FGNNoteRow GNoteTable[] =
	{
		// ---- L_FactoryNight: the drying shop, where he worked half a century ----
		// GDD.md:81, quoted. Pinned to the south machine line's centre machine:
		// SM_Machine_1 at (0,-3000,150), bounds x -200..200, y -3100..-2900,
		// z 0..300 (_staging/eo_full_factory.json). The note sits on the face
		// toward the room centre, at chest height: 20 cm proud of y=-2900.
		{ FName(TEXT("factory_workorder_1979")), FName(TEXT("L_FactoryNight")),
			TEXT("SM_Machine_1 (south machine line)"),
			FVector(0.0, -2880.0, 220.0),
			TEXT("Накладная · 1979"), TEXT("Work order · 1979"),
			TEXT("Проверил карусели, всё чисто. Подшипник на третьей смазал."),
			TEXT("Checked the carousels, all clean. Greased the bearing on the third one."),
			TEXT("GDD.md:81"), /*bGddQuote*/ true },

		// GDD.md:81, quoted. The far machine line: SM_Machine_4 at (0,2500,150),
		// bounds y 2400..2600; the note sits 20 cm proud of the face at y=2400.
		{ FName(TEXT("factory_workorder_1983")), FName(TEXT("L_FactoryNight")),
			TEXT("SM_Machine_4 (north machine line)"),
			FVector(0.0, 2380.0, 220.0),
			TEXT("Накладная · 1983"), TEXT("Work order · 1983"),
			TEXT("Грипп, в цех не пошёл. Три дня дома, чай с малиной."),
			TEXT("Flu, didn't go to the workshop. Three days at home, tea with raspberries."),
			TEXT("GDD.md:81"), /*bGddQuote*/ true },

		// GDD.md:81, quoted. The drying racks: SM_Shelf_NW at (-5000,-5000,300),
		// bounds x -5400..-4600, y -5100..-4900, z 0..600. The note sits on the
		// east face (x=-4600) toward the room, at shelf height.
		{ FName(TEXT("factory_workorder_1987")), FName(TEXT("L_FactoryNight")),
			TEXT("SM_Shelf_NW (drying racks)"),
			FVector(-4580.0, -5000.0, 300.0),
			TEXT("Накладная · 1987"), TEXT("Work order · 1987"),
			TEXT("Внук родился, карусели починил. Теперь есть кому передать ключи."),
			TEXT("A grandson was born, fixed the carousels. Now there is someone to pass the keys to."),
			TEXT("GDD.md:81"), /*bGddQuote*/ true },

		// Authored from GDD.md:81's 1979–1991 range: the last entry. Pinned to
		// SM_Barrel_1 at (-3182,3182,100), top z=200, in the north-west corner
		// where the barrel stands.
		{ FName(TEXT("factory_workorder_1991")), FName(TEXT("L_FactoryNight")),
			TEXT("SM_Barrel_1 (north-west corner)"),
			FVector(-3182.0, 3182.0, 210.0),
			TEXT("Накладная · 1991"), TEXT("Work order · 1991"),
			TEXT("Смена окончена. Ключи сдал. Карусели проверил в последний раз."),
			TEXT("Shift over. Handed in the keys. Checked the carousels one last time."),
			TEXT("authored from GDD.md:81's 1979–1991 range"), /*bGddQuote*/ false },

		// ---- L_TowerNight: the Z4 tank ring ----
		// Research/level_tower_spec_2026-09-27.md:94 assigns the work tickets to
		// the Z4 tank ring (its own `GDD.md:31` pointer is STALE — GDD.md:31 is in
		// the truth-pass header; the wall of orders really is GDD.md:81 and the
		// CS_MIDPOINT panorama at GDD.md:226). Z4 deck top z=1721.01, deck floor
		// z=1600.01 (SM_TowerDecks z 240.01..1721.01); the walkable ring is
		// outside the tank (SM_Tower_Tank X -348..348, Y -352.58..348) and inside
		// the 500 cm shaft (SM_TowerShaft X -499.99..500.01). A bundle of orders
		// lying on the deck at x=-430 (radius 430: 77 cm clear of the tank, 70 cm
		// inside the shaft), the west side, away from both ladders (Z3→Z4 at
		// y=400, Z4→Z5 at y=120 — _staging/build/build_tower_umap.py).
		{ FName(TEXT("tower_workorder_rounds")), FName(TEXT("L_TowerNight")),
			TEXT("Z4 tank ring"),
			FVector(-430.0, 0.0, 1620.0),
			TEXT("Накладная без года"), TEXT("Work order, undated"),
			TEXT("Обход каруселей — каждый вечер. Если дождь — тем более."),
			TEXT("Carousel rounds — every evening. Especially in rain."),
			TEXT("GDD.md:226 + level_tower_spec_2026-09-27.md:94 (Z4 tank ring)"), /*bGddQuote*/ false },

		// ---- L_HomeDawn: the flat the night ends in ----
		// LEVELS_TOWER_HOMEDAWN_SPEC.md §3.2 H1: "work-order papers on a shelf …
		// GDD §1's work-order wall lands on this shelf. It is the story-prop and
		// it is one click from the finale." The authored H1 container is
		// SM_Home_Chest (x 18.5..113.9, y 197..247.9, z 0..49.4) — the spec's
		// shelf has no mesh, so the stack sits on the chest it does have.
		{ FName(TEXT("home_workorder_stack")), FName(TEXT("L_HomeDawn")),
			TEXT("H1 vestibule (SM_Home_Chest)"),
			FVector(66.0, 222.0, 55.0),
			TEXT("Стопка накладных"), TEXT("A stack of work orders"),
			TEXT("1979–1991. Все подписаны одной рукой. Верхняя — за 1991-й."),
			TEXT("1979–1991. All signed in the same hand. The top one is from 1991."),
			TEXT("LEVELS_TOWER_HOMEDAWN_SPEC.md §3.2 H1 + GDD.md:81"), /*bGddQuote*/ false },

		// LEVELS_TOWER_HOMEDAWN_SPEC.md §3.2 H5: "Cardboard / paper on the
		// dresser" in grandmother's bedroom. The authored H5 furniture is
		// SM_Home_Bed (x 700..900.4, y 240..380.4, z 0..76.2); no dresser mesh
		// exists, so the memo sits on the bed. It ties the telephone braid
		// (GDD.md:113-114) to the room she is absent from.
		{ FName(TEXT("home_pharmacy_memo")), FName(TEXT("L_HomeDawn")),
			TEXT("H5 bedroom (SM_Home_Bed)"),
			FVector(800.0, 310.0, 82.0),
			TEXT("Записка у телефона"), TEXT("Note by the telephone"),
			TEXT("Аптека, ночная смена. Звонить после шести утра."),
			TEXT("Pharmacy, night shift. Call after six in the morning."),
			TEXT("LEVELS_TOWER_HOMEDAWN_SPEC.md §3.2 H5 + GDD.md:113"), /*bGddQuote*/ false },
	};

	constexpr int32 GNoteCount = UE_ARRAY_COUNT(GNoteTable);

	const FGNNoteRow* FindRow(FName NoteId)
	{
		if (NoteId.IsNone())
		{
			return nullptr;
		}
		for (const FGNNoteRow& Row : GNoteTable)
		{
			if (Row.NoteId == NoteId)
			{
				return &Row;
			}
		}
		return nullptr;
	}
}

int32 UGNNoteTable::NumNotes()
{
	return GNNotePrivate::GNoteCount;
}

bool UGNNoteTable::GetNote(int32 Index, FGNNoteRow& Out)
{
	if (Index < 0 || Index >= GNNotePrivate::GNoteCount)
	{
		return false;
	}
	Out = GNNotePrivate::GNoteTable[Index];
	return true;
}

bool UGNNoteTable::FindNote(FName NoteId, FGNNoteRow& Out)
{
	const FGNNoteRow* const Row = GNNotePrivate::FindRow(NoteId);
	if (Row == nullptr)
	{
		return false;
	}
	Out = *Row;
	return true;
}

int32 UGNNoteTable::NumNotesForLevel(FName Level)
{
	if (Level.IsNone())
	{
		return 0;
	}
	int32 Count = 0;
	for (const FGNNoteRow& Row : GNNotePrivate::GNoteTable)
	{
		if (Row.Level == Level)
		{
			++Count;
		}
	}
	return Count;
}

FText UGNNoteTable::GetNoteTitle(FName NoteId, EGNAudioLanguage Language)
{
	const FGNNoteRow* const Row = GNNotePrivate::FindRow(NoteId);
	if (Row == nullptr)
	{
		return FText::GetEmpty();
	}
	return FText::FromString(Language == EGNAudioLanguage::English
		? FString(Row->TitleEn) : FString(Row->TitleRu));
}

FText UGNNoteTable::GetNoteBody(FName NoteId, EGNAudioLanguage Language)
{
	const FGNNoteRow* const Row = GNNotePrivate::FindRow(NoteId);
	if (Row == nullptr)
	{
		return FText::GetEmpty();
	}
	return FText::FromString(Language == EGNAudioLanguage::English
		? FString(Row->BodyEn) : FString(Row->BodyRu));
}

FName UGNNoteTable::GetNoteLevel(FName NoteId)
{
	const FGNNoteRow* const Row = GNNotePrivate::FindRow(NoteId);
	return Row != nullptr ? Row->Level : NAME_None;
}
