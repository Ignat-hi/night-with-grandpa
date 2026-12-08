#include "Subsystems/GameInstanceSubsystem.h"

class UGNProbe : public UGameInstanceSubsystem
{
public:
    void CallInit(FSubsystemCollectionBase& C) { UGameInstanceSubsystem::Initialize(C); }
};

static_assert(TIsDerivedFrom<UGNProbe, UGameInstanceSubsystem>::Value, "probe derives from GameInstanceSubsystem");
static_assert(TIsDerivedFrom<UGNProbe, UObject>::Value, "probe derives from UObject");
