// Night with Grandpa — editor target.

using UnrealBuildTool;
using System.Collections.Generic;

public class GrandpaNightEditorTarget : TargetRules
{
    public GrandpaNightEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V7;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        bAllowLTCG = true;
        bOverrideBuildEnvironment = true;
        ExtraModuleNames.Add("GrandpaNight");
    }
}

