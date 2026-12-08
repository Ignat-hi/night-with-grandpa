// Night with Grandpa — AGNNoteActor implementation.

#include "Narrative/GNNoteActor.h"

#include "Character/GNCharacter.h"
#include "Components/SphereComponent.h"
#include "Engine/World.h"
#include "GNAudioDirector.h" // LogGNLog
#include "GNVoiceSubsystem.h"
#include "Narrative/GNNoteSubsystem.h"
#include "Narrative/GNNoteTable.h"

namespace GNNoteActorPrivate
{
	/** The voice subsystem's language, RU when there is no world or no
	 *  subsystem (a commandlet, a bare test world) — the same default
	 *  UGNVoiceSubsystem itself ships with. */
	EGNAudioLanguage ResolveLanguage(const UWorld* World)
	{
		if (World != nullptr)
		{
			if (const UGNVoiceSubsystem* const Voice = World->GetSubsystem<UGNVoiceSubsystem>())
			{
				return Voice->GetLanguage();
			}
		}
		return EGNAudioLanguage::Russian;
	}
}

AGNNoteActor::AGNNoteActor()
{
	PrimaryActorTick.bCanEverTick = false;

	InteractBounds = CreateDefaultSubobject<USphereComponent>(TEXT("InteractBounds"));
	SetRootComponent(InteractBounds);
	InteractBounds->SetSphereRadius(InteractRadiusCm);

	// Query-only overlap, pawn-only — AGNHideVolume's collision recipe
	// (Hide/GNHideVolume.cpp): a trigger must never block the player, the
	// threat, or a trace, and no level's collision profile can turn a note
	// into a wall.
	InteractBounds->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	InteractBounds->SetCollisionObjectType(ECC_WorldDynamic);
	InteractBounds->SetCollisionResponseToAllChannels(ECR_Ignore);
	InteractBounds->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	InteractBounds->SetGenerateOverlapEvents(true);

	SetActorEnableCollision(true);
}

void AGNNoteActor::BeginPlay()
{
	Super::BeginPlay();

	// The authored radius is applied here, not only in the constructor: a
	// designer editing InteractRadiusCm per instance changes the property, and
	// the constructor already ran with the class default.
	if (InteractBounds)
	{
		InteractBounds->SetSphereRadius(InteractRadiusCm);
		InteractBounds->OnComponentBeginOverlap.AddDynamic(this, &AGNNoteActor::OnBeginOverlap);
		InteractBounds->OnComponentEndOverlap.AddDynamic(this, &AGNNoteActor::OnEndOverlap);
	}
}

void AGNNoteActor::OnBeginOverlap(UPrimitiveComponent* /*Overlapped*/, AActor* Other,
	UPrimitiveComponent* /*OtherComp*/, int32 /*OtherBodyIndex*/, bool /*bFromSweep*/,
	const FHitResult& /*Sweep*/)
{
	if (AGNCharacter* const Character = Cast<AGNCharacter>(Other))
	{
		Character->RegisterNoteActor(this);
	}
}

void AGNNoteActor::OnEndOverlap(UPrimitiveComponent* /*Overlapped*/, AActor* Other,
	UPrimitiveComponent* /*OtherComp*/, int32 /*OtherBodyIndex*/)
{
	if (AGNCharacter* const Character = Cast<AGNCharacter>(Other))
	{
		Character->UnregisterNoteActor(this);
	}
}

bool AGNNoteActor::ReadNote()
{
	FGNNoteRow Row;
	if (!UGNNoteTable::FindNote(NoteId, Row))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] note read REFUSED reason=unknown-id id=%s actor=%s (no row in GNNoteTable)"),
			*NoteId.ToString(), *GetName());
		return false;
	}

	// Reading a note twice must SHOW the text both times; the collection set is
	// what refuses to count twice. So the subsystem call is allowed to return
	// false here without blocking the read.
	bool bFirstTime = false;
	UWorld* const World = GetWorld();
	if (UGNNoteSubsystem* const Notes = World ? World->GetSubsystem<UGNNoteSubsystem>() : nullptr)
	{
		bFirstTime = Notes->MarkCollected(NoteId);
	}
	else
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] note read id=%s has no UGNNoteSubsystem — text shown, collection NOT tracked"),
			*NoteId.ToString());
	}

	const FText Title = GetNoteTitle();
	const FText Body = GetNoteBody();
	OnNoteRead(Title, Body, bFirstTime);

	UE_LOG(LogGNLog, Display,
		TEXT("[GNLog] note read id=%s level=%s first=%d title='%s' chars=%d"),
		*NoteId.ToString(), *Row.Level.ToString(), bFirstTime ? 1 : 0,
		*Title.ToString(), Body.ToString().Len());
	return true;
}

FText AGNNoteActor::GetNoteTitle() const
{
	return UGNNoteTable::GetNoteTitle(NoteId, GNNoteActorPrivate::ResolveLanguage(GetWorld()));
}

FText AGNNoteActor::GetNoteBody() const
{
	return UGNNoteTable::GetNoteBody(NoteId, GNNoteActorPrivate::ResolveLanguage(GetWorld()));
}

bool AGNNoteActor::IsCollected() const
{
	const UWorld* const World = GetWorld();
	const UGNNoteSubsystem* const Notes = World ? World->GetSubsystem<UGNNoteSubsystem>() : nullptr;
	return Notes != nullptr && Notes->IsCollected(NoteId);
}

FText AGNNoteActor::GetPromptText() const
{
	const FString Key = AGNCharacter::GetInteractKey().GetDisplayName().ToString();
	const bool bEnglish =
		GNNoteActorPrivate::ResolveLanguage(GetWorld()) == EGNAudioLanguage::English;
	return FText::FromString(bEnglish
		? FString::Printf(TEXT("Read (%s)"), *Key)
		: FString::Printf(TEXT("Прочитать (%s)"), *Key));
}
