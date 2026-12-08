// Night with Grandpa — game target.

using UnrealBuildTool;
using System.Collections.Generic;

public class GrandpaNightTarget : TargetRules
{
    public GrandpaNightTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        // UE 5.9's latest build settings are V8 (TargetRules.cs:179-189:
        // "New defaults for 5.9 ... Latest = V8"). The engine printed the
        // upgrade directive verbatim on 2026-12-07 (_staging/w9_build_1.log
        // [Upgrade] block): "Suppress this message by setting
        // 'DefaultBuildSettings = BuildSettingsVersion.V8;'".
        // V8's only default change is IncludeTestsFolder = false for non-Editor
        // targets (TargetRules.cs:689), so the Game/Shipping binary stops
        // compiling Source/GrandpaNight/Tests/. The automation suite is
        // unaffected: run_suite.ps1:482 drives UnrealEditor-Cmd.exe, and the
        // Editor target includes the Tests folder unconditionally.
        DefaultBuildSettings = BuildSettingsVersion.V8;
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

        // ⛔ bUseLoggingInShipping = true is NOT usable in this project, and the failure is
        // instructive rather than incidental. Logging is compiled out of Shipping by default
        // (Build.h:323: NO_LOGGING is (!USE_LOGGING_IN_SHIPPING)), so a packaged game cannot
        // write a log even with -log -abslog=... . Turning the flag on recompiles THIS module
        // with logging but leaves the engine modules shared with UnrealGame, so the link dies:
        //
        //   Module.GrandpaNight.2.cpp.obj : error LNK2001: unresolved external symbol
        //     "struct FLogCategoryLogTemp LogTemp"
        //     Hint: "struct FNoLoggingCategory LogTemp"   <- what Core actually defines
        //
        // Only 74 actions rebuilt; Core was not among them. Making it link means a full engine
        // rebuild for a unique build environment, which is not worth it for a friends-only beta.
        // The packaged build is therefore verified from screenshots, not from its own log.

        ExtraModuleNames.Add("GrandpaNight");
    }
}
