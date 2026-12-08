// Night with Grandpa - AGNHideVolume implementation.

#include "Hide/GNHideVolume.h"

#include "Character/GNCharacter.h"
#include "Components/BoxComponent.h"

AGNHideVolume::AGNHideVolume()
{
	PrimaryActorTick.bCanEverTick = false;

	Bounds = CreateDefaultSubobject<UBoxComponent>(TEXT("Bounds"));
	SetRootComponent(Bounds);

	// Default size; a placed volume overrides it per instance. 90 x 90 x 110 is
	// a little larger than the player capsule (34 cm radius, 164 cm tall) so the
	// overlap starts at the cover's edge rather than at its centre.
	Bounds->SetBoxExtent(FVector(90.0f, 90.0f, 110.0f));

	// Query-only overlap, pawn-only. The volume is a trigger, not geometry: it
	// must never block the player, the threat, or a trace. Everything else
	// ignores it, so a level's collision profile cannot turn cover into a wall.
	Bounds->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Bounds->SetCollisionObjectType(ECC_WorldDynamic);
	Bounds->SetCollisionResponseToAllChannels(ECR_Ignore);
	Bounds->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Bounds->SetGenerateOverlapEvents(true);

	SetActorEnableCollision(true);
}

void AGNHideVolume::BeginPlay()
{
	Super::BeginPlay();

	// Bound here and not in the constructor: a dynamic delegate needs a live
	// world, and the constructor also runs on the CDO, where there is none.
	if (Bounds)
	{
		Bounds->OnComponentBeginOverlap.AddDynamic(this, &AGNHideVolume::OnBeginOverlap);
		Bounds->OnComponentEndOverlap.AddDynamic(this, &AGNHideVolume::OnEndOverlap);
	}
}

void AGNHideVolume::OnBeginOverlap(UPrimitiveComponent* /*Overlapped*/, AActor* Other,
	UPrimitiveComponent* /*OtherComp*/, int32 /*OtherBodyIndex*/, bool /*bFromSweep*/,
	const FHitResult& /*Sweep*/)
{
	if (AGNCharacter* const Character = Cast<AGNCharacter>(Other))
	{
		Character->RegisterHideVolume(this);
	}
}

void AGNHideVolume::OnEndOverlap(UPrimitiveComponent* /*Overlapped*/, AActor* Other,
	UPrimitiveComponent* /*OtherComp*/, int32 /*OtherBodyIndex*/)
{
	if (AGNCharacter* const Character = Cast<AGNCharacter>(Other))
	{
		Character->UnregisterHideVolume(this);
	}
}
