#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GNGameUserSettings.h"

class UGNProbe3 : public UGameInstanceSubsystem {};
static_assert(TIsDerivedFrom<UGNProbe3, UGameInstanceSubsystem>::Value, "a");
static_assert(TIsDerivedFrom<UGNProbe3, UObject>::Value, "b");
static_assert(TIsDerivedFrom<UGameInstanceSubsystem, UObject>::Value, "c");
