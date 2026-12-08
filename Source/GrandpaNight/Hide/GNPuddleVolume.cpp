// Night with Grandpa - AGNPuddleVolume implementation.

#include "Hide/GNPuddleVolume.h"

#include "Character/GNCharacter.h"
#include "Components/BoxComponent.h"

AGNPuddleVolume::AGNPuddleVolume()
{
	PrimaryActorTick.bCanEverTick = false;

	Bounds = CreateDefaultSubobject<UBoxComponent>(TEXT("Bounds"));
	SetRootComponent(Bounds);

	// Wide and shallow by default: a puddle is an area, not a column. A placed
	// volume overrides it.
	Bounds->SetBoxExtent(FVector(220.0f, 220.0f, 30.0f));

	// Same profile as AGNHideVolume: query-only, pawn-only, ignored by
	// everything else, so water never blocks a walk or a trace.
	Bounds->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Bounds->SetCollisionObjectType(ECC_WorldDynamic);
	Bounds->SetCollisionResponseToAllChannels(ECR_Ignore);
	Bounds->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Bounds->SetGenerateOverlapEvents(true);

	SetActorEnableCollision(true);
}

void AGNPuddleVolume::BeginPlay()
{
	Super::BeginPlay();

	if (Bounds)
	{
		Bounds->OnComponentBeginOverlap.AddDynamic(this, &AGNPuddleVolume::OnBeginOverlap);
		Bounds->OnComponentEndOverlap.AddDynamic(this, &AGNPuddleVolume::OnEndOverlap);
	}
}

void AGNPuddleVolume::OnBeginOverlap(UPrimitiveComponent* /*Overlapped*/, AActor* Other,
	UPrimitiveComponent* /*OtherComp*/, int32 /*OtherBodyIndex*/, bool /*bFromSweep*/,
	const FHitResult& /*Sweep*/)
{
	if (AGNCharacter* const Character = Cast<AGNCharacter>(Other))
	{
		Character->RegisterPuddleVolume(this);
	}
}

void AGNPuddleVolume::OnEndOverlap(UPrimitiveComponent* /*Overlapped*/, AActor* Other,
	UPrimitiveComponent* /*OtherComp*/, int32 /*OtherBodyIndex*/)
{
	if (AGNCharacter* const Character = Cast<AGNCharacter>(Other))
	{
		Character->UnregisterPuddleVolume(this);
	}
}
