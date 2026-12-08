// Night with Grandpa — collected-note tracking. See the header for the
// lifetime argument (world subsystem, no save system) and the ownership rule.

#include "Narrative/GNNoteSubsystem.h"

#include "GNAudioDirector.h" // LogGNLog — the project's single [GNLog] category
#include "Narrative/GNNoteTable.h"

bool UGNNoteSubsystem::MarkCollected(FName NoteId)
{
	FGNNoteRow Row;
	if (!UGNNoteTable::FindNote(NoteId, Row))
	{
		if (!WarnedUnknownIds.Contains(NoteId))
		{
			WarnedUnknownIds.Add(NoteId);
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] note collect REFUSED reason=unknown-id id=%s (not in GNNoteTable; logged once)"),
				*NoteId.ToString());
		}
		return false;
	}

	if (Collected.Contains(NoteId))
	{
		return false;
	}

	Collected.Add(NoteId);
	const int32 LevelCount = GetCollectedCountForLevel(Row.Level);
	UE_LOG(LogGNLog, Display,
		TEXT("[GNLog] note collect id=%s level=%s level_count=%d/%d total=%d"),
		*NoteId.ToString(), *Row.Level.ToString(),
		LevelCount, UGNNoteTable::NumNotesForLevel(Row.Level), Collected.Num());

	OnNoteCollected.Broadcast(NoteId, /*bFirstTime*/ true);
	return true;
}

bool UGNNoteSubsystem::IsCollected(FName NoteId) const
{
	return !NoteId.IsNone() && Collected.Contains(NoteId);
}

bool UGNNoteSubsystem::IsNoteKnown(FName NoteId) const
{
	FGNNoteRow Row;
	return UGNNoteTable::FindNote(NoteId, Row);
}

int32 UGNNoteSubsystem::GetCollectedCount() const
{
	return Collected.Num();
}

int32 UGNNoteSubsystem::GetCollectedCountForLevel(FName Level) const
{
	if (Level.IsNone())
	{
		return 0;
	}
	int32 Count = 0;
	for (const FName& NoteId : Collected)
	{
		if (UGNNoteTable::GetNoteLevel(NoteId) == Level)
		{
			++Count;
		}
	}
	return Count;
}

int32 UGNNoteSubsystem::GetTotalCountForLevel(FName Level) const
{
	return UGNNoteTable::NumNotesForLevel(Level);
}

void UGNNoteSubsystem::ResetCollected()
{
	Collected.Reset();
}
