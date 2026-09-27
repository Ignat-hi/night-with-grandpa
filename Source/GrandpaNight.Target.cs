// Night with Grandpa — game target.

using UnrealBuildTool;
using System.Collections.Generic;

public class GrandpaNightTarget : TargetRules
{
    public GrandpaNightTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V7;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        bAllowLTCG = true;
        ExtraModuleNames.Add("GrandpaNight");
    }
}
