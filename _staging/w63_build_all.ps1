# w63_build_all.ps1 -- kill, then build editor + Development + Shipping in order.
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.
#
# The live UnrealEditor.exe holds the Live Coding mutex, and a UBT run started
# against it fails in under a second with zero compile errors (project rule,
# AGENTS.md 2.3). Kill first, then build, then (separately) cook.
#
# Stops at the first failure: building Shipping on a broken Development module
# produces a second confusing log for one defect.

$ErrorActionPreference = 'Stop'
$build = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat'
if (-not (Test-Path $build)) { throw "Build.bat not found: $build" }

$stamp = Get-Date -Format o
"KILL at $stamp" | Set-Content -Path '_staging\w63_build_run.log' -Encoding ASCII

foreach ($name in @('UnrealEditor', 'UnrealEditor-Cmd', 'GrandpaNight', 'UnrealPak', 'CrashReportClient', 'UnrealInsights')) {
    Get-Process -Name $name -ErrorAction SilentlyContinue | ForEach-Object {
        "kill $($_.ProcessName) pid=$($_.Id)" | Add-Content -Path '_staging\w63_build_run.log' -Encoding ASCII
        try { $_.Kill() } catch { "kill failed: $($_.Exception.Message)" | Add-Content -Path '_staging\w63_build_run.log' -Encoding ASCII }
    }
}
Start-Sleep -Seconds 6

$jobs = @(
    @{ Target = 'GrandpaNightEditor'; Config = 'Development'; Log = '_staging\w63_build_editor.log' },
    @{ Target = 'GrandpaNight';       Config = 'Development'; Log = '_staging\w63_build_game.log'   },
    @{ Target = 'GrandpaNight';       Config = 'Shipping';    Log = '_staging\w63_build_ship.log'   }
)

foreach ($job in $jobs) {
    $line = "BUILD target=$($job.Target) config=$($job.Config) log=$($job.Log) start=$(Get-Date -Format o)"
    $line | Add-Content -Path '_staging\w63_build_run.log' -Encoding ASCII
    Write-Host $line

    $argv = @($job.Target, 'Win64', $job.Config,
        '-Project=E:\GNight\NightWithGrandpa.uproject', '-WaitMutex', '-2022')
    & $build @argv 2>&1 | Set-Content -Path $job.Log -Encoding ASCII
    $code = $LASTEXITCODE

    $result = (Select-String -Path $job.Log -Pattern '^Result:' | Select-Object -Last 1)
    "EXITCODE=$code RESULT=$($result.Line)" | Add-Content -Path '_staging\w63_build_run.log' -Encoding ASCII
    Write-Host "EXITCODE=$code $($result.Line)"

    if ($code -ne 0) {
        "STOPPED at $($job.Target) $($job.Config)" | Add-Content -Path '_staging\w63_build_run.log' -Encoding ASCII
        Write-Host "STOPPED at $($job.Target) $($job.Config)"
        exit $code
    }
}

"ALL BUILDS OK at $(Get-Date -Format o)" | Add-Content -Path '_staging\w63_build_run.log' -Encoding ASCII
Write-Host 'ALL BUILDS OK'
exit 0
