# w71_cycle2.ps1 -- steps 2-4 of the w71 cycle. ASCII only.
#
# w71_cycle.ps1 died at step 1 with a FALSE NEGATIVE: w63_build_all.ps1 reports
# "ALL BUILDS OK" through Write-Host, which the information stream does not put
# into `& script 2>&1` output, so `$out -match 'ALL BUILDS OK'` was empty and the
# driver threw AFTER a green build. The build itself was fine - all three logs end
# in "Result: Succeeded" - so this script verifies the LOGS, not the console text.
#
#   * A SUCCESS CHECK THAT READS THE WRONG STREAM REPORTS FAILURE ON SUCCESS, and
#     that is the same class of instrument error as a zero from a broken grep.

$ErrorActionPreference = 'Stop'
Set-Location 'E:\GNight'

$runLog = 'E:\GNight\_staging\w71_cycle_run.log'
"=== CYCLE2 start=$(Get-Date -Format o)" | Out-File $runLog -Encoding ASCII

function Assert-BuildGreen {
    foreach ($l in @('_staging\w63_build_editor.log', '_staging\w63_build_game.log', '_staging\w63_build_ship.log')) {
        $m = Select-String -Path $l -Pattern 'Result: ' | Select-Object -Last 1
        if (-not $m) { throw "no Result: line in $l" }
        if ($m.Line -notmatch 'Succeeded') { throw "build not green: $l -> $($m.Line.Trim())" }
        "  green: $(Split-Path $l -Leaf) -> $($m.Line.Trim())" | Add-Content $runLog
    }
}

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

Assert-BuildGreen
"BUILD OK (verified from logs)" | Add-Content $runLog

Wait-Lane
& 'E:\GNight\_staging\run_suite.ps1' -Tag w71_nullrhi
"SUITE nullrhi done" | Add-Content $runLog

Wait-Lane
& 'E:\GNight\_staging\run_suite.ps1' -Tag w71_rhi -Rhi
"SUITE rhi done" | Add-Content $runLog

Wait-Lane
& 'E:\GNight\_staging\w63_cook.ps1'
"COOK done" | Add-Content $runLog

$devExe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
if (-not (Test-Path $devExe)) { throw "probe exe missing: $devExe" }
& 'E:\GNight\_staging\w67_lang_probe.ps1' -Exe $devExe -Tag w71
"PROBE done" | Add-Content $runLog

"=== CYCLE2 OK $(Get-Date -Format o)" | Add-Content $runLog
'CYCLE2 OK'
