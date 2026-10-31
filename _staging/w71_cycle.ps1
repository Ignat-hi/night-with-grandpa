# w71_cycle.ps1 -- one serialized verification cycle after a COMMENT-ONLY source edit.
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.
#
# Why the whole cycle and not just a build: the source files changed (comments), so
# the binaries are rebuilt, and this toolchain is not byte-reproducible. The ONLY
# proof that an archive carries the current build is archive-vs-Binaries sha256
# equality, so a build invalidates every archive until it is re-cooked.
#
# Why serialized in ONE process: a live UnrealEditor.exe OR any running UBT holds
# Global\UnrealBuildTool_Mutex_*, and a second invocation fails in ~1 s with
# "ConflictingInstance" and no compile error. That trap cost a cook on 2026-11-01.
# Chaining here means each step completes before the next starts.

$ErrorActionPreference = 'Stop'
Set-Location 'E:\GNight'

$runLog = 'E:\GNight\_staging\w71_cycle_run.log'
"=== CYCLE start=$(Get-Date -Format o)" | Out-File $runLog -Encoding ASCII

function Wait-Lane {
    # "No editor running" is NOT "the build lane is free": any UBT holds the mutex.
    $names = @('UnrealEditor', 'UnrealEditor-Cmd', 'UnrealPak', 'UnrealBuildTool', 'dotnet')
    for ($i = 0; $i -lt 60; $i++) {
        $live = @(Get-Process -Name $names -ErrorAction SilentlyContinue)
        if ($live.Count -eq 0) { return }
        "  waiting for: $($live.Name -join ', ')" | Add-Content $runLog
        Start-Sleep -Seconds 5
    }
    throw "build lane still busy after 300 s"
}

# ---- 1. build ---------------------------------------------------------------
Wait-Lane
$out = & 'E:\GNight\_staging\w63_build_all.ps1' 2>&1
$out | Tee-Object -FilePath 'E:\GNight\_staging\w71_build.log'
if (-not ($out -match 'ALL BUILDS OK')) {
    "BUILD FAILED" | Add-Content $runLog
    throw "build did not report ALL BUILDS OK"
}
"BUILD OK" | Add-Content $runLog

# ---- 2. suite, both populations --------------------------------------------
Wait-Lane
& 'E:\GNight\_staging\run_suite.ps1' -Tag w71_nullrhi
"SUITE nullrhi done" | Add-Content $runLog

Wait-Lane
& 'E:\GNight\_staging\run_suite.ps1' -Tag w71_rhi -Rhi
"SUITE rhi done" | Add-Content $runLog

# ---- 3. cook both archives --------------------------------------------------
Wait-Lane
& 'E:\GNight\_staging\w63_cook.ps1'
"COOK done" | Add-Content $runLog

# ---- 4. probe the packaged build -------------------------------------------
$devExe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
if (-not (Test-Path $devExe)) { throw "probe exe missing: $devExe" }
& 'E:\GNight\_staging\w67_lang_probe.ps1' -Exe $devExe -Tag w71
"PROBE done" | Add-Content $runLog

"=== CYCLE OK $(Get-Date -Format o)" | Add-Content $runLog
'CYCLE OK'
