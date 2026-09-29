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
        // UBT refuses to build a Game target that shares build products with
        // UnrealGame while overriding a shared property. The refusal is exact and
        // arrives with ZERO compile errors in 0.74 s:
        //
        //   GrandpaNight modifies the values of properties:
        //   [ bDefineForceInlineHintToInline: True != False ]. This is not
        //   allowed, as GrandpaNight has build products in common with UnrealGame.
        //   Result: Failed (OtherCompilationError)
        //
        // GrandpaNightEditor.Target.cs already carries bOverrideBuildEnvironment
        // for exactly this reason, so the Game target was simply missing it.
        bOverrideBuildEnvironment = true;
        ExtraModuleNames.Add("GrandpaNight");
    }
}
