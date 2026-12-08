// Night with Grandpa — editor target.

using UnrealBuildTool;
using System.Collections.Generic;

public class GrandpaNightEditorTarget : TargetRules
{
    public GrandpaNightEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        // UE 5.9 latest = V8; see the V8 evidence block in GrandpaNight.Target.cs.
        // For this target the Tests folder is included regardless
        // (TargetRules.cs:689: Type == TargetType.Editor), so the flip changes
        // no compiled file here - it exists so the project stops carrying
        // backward-compatible settings and Game builds follow 5.9 defaults.
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        bAllowLTCG = true;
        bOverrideBuildEnvironment = true;
        ExtraModuleNames.Add("GrandpaNight");
    }
}

