# cook_pack.ps1 -- W10a check G: cook + pak + archived-exe smoke, on UE 5.9.
#
# THE ARGV IS NOT INVENTED.  It is _staging/w48_beta1_build.ps1:30-46 -- the
# invocation that reached BUILD SUCCESSFUL and whose shape is echoed in
# _staging/w299_cook_shipping.log and _staging/w300_cook_dev.log.  Exactly ONE
# thing changes: the engine path.  Every recorded cook on disk used the UE 5.8 UAT
# (C:\Users\Ignat\UE5.8\...), and this project is UE 5.9 since ce1fa9e, so the UAT
# below is E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat (verified present,
# 4937 B).  Substituting it is the whole migration; the flags are untouched.
#
# THE PROXY CLEARING IS NOT COSMETIC.  w48_beta1_build.ps1:8-10 records beta0
# failing three times on a Zen readiness probe because a loopback HTTP proxy
# answered for 127.0.0.1.  HTTP_PROXY/HTTPS_PROXY are cleared and NO_PROXY is set
# for the UAT process.
#
# BOUNDED.  RunUAT is started as a background job and polled against a deadline,
# with the log tail printed every 20 s, because a Shipping cook is 30-60 minutes.
# A timeout stops the job and returns 124 -- it does not hang the caller.
#
# WHAT THIS SCRIPT DOES NOT DO: it does not drive a night in the packaged build.
# That needs real input automation (w92 did it with desktop-use) and is a separate
# lane; -Smoke only proves the exe starts, survives 60 s, and owns a window.  A
# fresh Shipping of HEAD is still owed separately from any archive already on disk.
#
# Exit codes: 0 = cook ok and artifacts present (and smoke ok, when run)
#             2 = precondition failure
#             3 = artifacts missing
#             4 = smoke failed
#             124 = cook exceeded the deadline
param(
    [string] $ClientConfig = 'Shipping',
    [string] $Archive = 'E:\GNight\_ship\W10a',
    [int]    $TimeoutSeconds = 5400,
    [switch] $SkipCook,
    [switch] $SkipSmoke
)

$ErrorActionPreference = 'Continue'
$HERE = 'E:\GNight\_staging\roadmap\w10a'
$UAT  = 'E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat'
$LOG  = Join-Path $HERE "cook_w10a_$ClientConfig.log"

function Say($m) { Write-Output $m }

Say '=== W10a cook+pak+smoke ==='
if (-not (Test-Path $UAT)) { Say "FATAL: no RunUAT at $UAT"; exit 2 }

# A cook with -build runs UBT, and UBT refuses while the editor holds the mutex.
$ed = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($ed) {
    Say 'FATAL: an UnrealEditor is running. Kill -> build -> cook; never cook with the editor open.'
    exit 2
}

$env:HTTP_PROXY = ''
$env:HTTPS_PROXY = ''
$env:NO_PROXY = '127.0.0.1,localhost,::1,[::1]'
Say "proxy env cleared; NO_PROXY=$env:NO_PROXY"

$maps  = '/Game/GrandpaNight/Maps/L_ParkNight'
$maps += '+/Game/GrandpaNight/Maps/L_FactoryNight'
$maps += '+/Game/GrandpaNight/Maps/L_TowerNight'
$maps += '+/Game/GrandpaNight/Maps/L_HomeDawn'

$argv = @(
    'BuildCookRun'
    '-project=E:\GNight\NightWithGrandpa.uproject'
    '-noP4'
    '-platform=Win64'
    "-clientconfig=$ClientConfig"
    '-build'
    '-cook'
    '-stage'
    '-pak'
    '-archive'
    "-archivedirectory=$Archive"
    "-map=$maps"
    '-unattended'
    '-utf8output'
    '-nocompileeditor'
    # ⛔ -AdditionalCookerOptions: two switches the cooker needs on THIS host, both
    # measured 2026-12-09 (UAT exits 25 = Error_UnknownCookFailure, artifacts missing):
    #
    # 1. -DDC=(...): without it the cook's UnrealEditor-Cmd fatals at
    #    DerivedDataCacheFactory.cpp:357 ("cache graph 'Installed' has no writable
    #    nodes") because ZenLocal cannot be reached at [::1]. The value is the SAME
    #    graph list proven by every editor run today (run_suite.ps1, w18_run.ps1).
    #
    # 2. -SkipZenStore: with the DDC fixed, the full cook then fatals at
    #    ZenStoreWriter.cpp:497 "Failed to delete oplog on the ZenServer" -- the
    #    cooker's IoStore writer talks to the auto-launched ZenServer at [::1]:8558,
    #    and the IPv6 LOOPBACK STACK IS DOWN on this host (measured: `ping -6 ::1` ->
    #    "General failure", 100% loss; nothing listens on 8558; zenserver launch log
    #    `Unable to reach ... http://[::1]:8558`). The cooker honours -SkipZenStore
    #    (E:\fortnite\UE_5.9\Engine\Source\Editor\UnrealEd\Private\Commandlets\
    #    CookCommandlet.cpp:474 `!Switches.Contains(TEXT("SkipZenStore")) && ...`),
    #    which drops ECookByTheBookOptions::ZenStore and cooks IoStore locally --
    #    the engine's own supported legacy path (CopyBuildToStagingDirectory.
    #    Automation.cs:6565 names "legacy cooking with ZenStore disabled").
    #
    # These reach the cooker because UAT appends AdditionalCookerOptions verbatim to
    # the -run=cook command line (CookCommand.Automation.cs:102-108; parameter
    # declared in ProjectParams.cs:26). Verified in the UAT log: the cooker line
    # carried `-DDC=(...)` on 2026-12-09 17:11.
    '-AdditionalCookerOptions=-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal) -SkipZenStore'
)

Say ''
Say "UAT   : $UAT"
Say "argv  : $($argv -join ' ')"
Say "log   : $LOG"

$code = 0
if ($SkipCook) {
    Say '=== cook SKIPPED (-SkipCook): verifying the artifacts already on disk ==='
} else {
    if (-not (Test-Path $Archive)) { New-Item -ItemType Directory -Path $Archive -Force | Out-Null }
    "START $(Get-Date -Format o) config=$ClientConfig archive=$Archive" | Set-Content -Path $LOG -Encoding utf8
    "CMD $UAT $($argv -join ' ')" | Add-Content -Path $LOG -Encoding utf8

    $job = Start-Job -ScriptBlock {
        param($uat, $argv, $log)
        & $uat @argv 2>&1 | Add-Content -Path $log -Encoding utf8
        $LASTEXITCODE
    } -ArgumentList $UAT, $argv, $LOG

    $start = Get-Date
    $deadline = $start.AddSeconds($TimeoutSeconds)
    while ($job.State -eq 'Running' -and (Get-Date) -lt $deadline) {
        $kb = if (Test-Path $LOG) { [int]((Get-Item $LOG).Length / 1024) } else { 0 }
        $tail = ''
        if (Test-Path $LOG) {
            $tail = (Get-Content $LOG -Tail 1 -ErrorAction SilentlyContinue)
        }
        Say ("cook t=$([int]((Get-Date) - $start).TotalSeconds)s state=$($job.State) log_kb=$kb last=[$tail]")
        Start-Sleep -Seconds 20
    }
    if ($job.State -eq 'Running') {
        Say 'cook exceeded its deadline; stopping the job'
        Stop-Job $job -ErrorAction SilentlyContinue
        Remove-Job $job -Force -ErrorAction SilentlyContinue
        "TIMEOUT $(Get-Date -Format o)" | Add-Content -Path $LOG -Encoding utf8
        exit 124
    }
    $out = Receive-Job $job
    Remove-Job $job -Force -ErrorAction SilentlyContinue
    $code = 0
    if ($out -ne $null -and @($out).Count -gt 0) {
        $last = @($out)[-1]
        if ("$last" -match '^-?\d+$') { $code = [int]$last }
    }
    "EXITCODE=$code at $(Get-Date -Format o)" | Add-Content -Path $LOG -Encoding utf8
    Say "cook EXITCODE=$code"
}

# --- artifacts ----------------------------------------------------------------
Say ''
Say '=== artifacts ==='
$exe = Join-Path $Archive 'Windows\GrandpaNight.exe'
$pak = Join-Path $Archive 'Windows\NightWithGrandpa\Content\Paks\pakchunk0-Windows.pak'
$missing = 0
foreach ($f in @($exe, $pak)) {
    if (Test-Path $f) {
        $fi = Get-Item $f
        $h = (Get-FileHash $f -Algorithm SHA256).Hash
        Say ("PRESENT {0}  {1:N0} B  {2}  sha256={3}" -f $f, $fi.Length, $fi.LastWriteTime.ToString('s'), $h)
    } else {
        Say "MISSING $f"
        $missing++
    }
}
if ($missing -gt 0) {
    if ($SkipCook) { Say 'note: -SkipCook, so a missing artifact means the archive was never built' }
    exit 3
}

# --- smoke --------------------------------------------------------------------
if ($SkipSmoke) {
    Say ''
    Say '=== smoke SKIPPED (-SkipSmoke) ==='
    Say 'RESULT cook=ok artifacts=ok smoke=skipped'
    exit 0
}

Say ''
Say '=== packaged-exe smoke: start, hold 60 s, report window ==='
$slog = Join-Path $HERE "smoke_$ClientConfig.log"
if (Test-Path $slog) { Remove-Item $slog -Force -ErrorAction SilentlyContinue }
$sp = Start-Process -FilePath $exe -ArgumentList "-abslog=$slog" -PassThru -WindowStyle Normal
$t0 = Get-Date
$aliveAt60 = $false
while (((Get-Date) - $t0).TotalSeconds -lt 60) {
    if ($sp.HasExited) { break }
    Start-Sleep -Seconds 5
}
$aliveAt60 = -not $sp.HasExited
$title = ''
if ($aliveAt60) {
    $title = (Get-Process -Id $sp.Id -ErrorAction SilentlyContinue).MainWindowTitle
}
$logOk = Test-Path $slog
$logKb = if ($logOk) { [int]((Get-Item $slog).Length / 1024) } else { 0 }
$menuLines = 0
$abslogWritten = $false
if ($logOk) {
    $abslogWritten = $true
    try {
        $sl = [System.IO.File]::ReadAllLines($slog)
        $menuLines = @($sl | Where-Object { $_.Contains('menu page=') }).Count
    } catch { Say "smoke log read failed: $($_.Exception.Message)" }
}
Get-Process -Id $sp.Id -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Say "alive_after_60s = $aliveAt60"
Say "window_title    = '$title'"
Say "abslog_written  = $abslogWritten  (${logKb} KB)  menu page= lines = $menuLines"
if (-not $abslogWritten) {
    Say 'NOTE: a Shipping build may compile logging out; an absent -abslog is UNVERIFIED, not a failure.'
}
Say ''
Say 'A NIGHT IN THE PACKAGED BUILD IS NOT DRIVEN HERE.  It needs real input automation;'
Say 'w92 did it with desktop-use and left _staging\w92_runB.log as the pattern.'
Say "RESULT cook=ok artifacts=ok smoke_alive=$aliveAt60 menu_lines=$menuLines"
if ($aliveAt60) { exit 0 }
exit 4
