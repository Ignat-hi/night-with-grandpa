# w16_cook.ps1 -- cook + pak + stage + archive into E:\GNight\_ship\Roadmap for the w16 release waypoint.
# Argv is the w8b final cook invocation (_staging/w8b_cook.log:2), which is the last
# BUILD SUCCESSFUL run on this machine (123.04 s, archive 395 files / 1 845 358 436 B).
# The -AdditionalCookerOptions memory guard is w8b's own fix for the attempt-1 cook OOM.
# Bounded: RunUAT runs as a background job polled against a deadline; exit 124 on timeout.
param(
    [string] $ClientConfig = 'Shipping',
    [string] $Archive = 'E:\GNight\_ship\Roadmap',
    [int]    $TimeoutSeconds = 3600
)

$ErrorActionPreference = 'Continue'
$HERE = 'E:\GNight\_staging'
$UAT  = 'E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat'
$LOG  = Join-Path $HERE "w16_cook_$ClientConfig.log"

function Say($m) { Write-Output $m }

Say '=== w16 cook + pak + stage + archive ==='
if (-not (Test-Path $UAT)) { Say "FATAL: no RunUAT at $UAT"; exit 2 }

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
    '-AdditionalCookerOptions=-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=10'
)

Say ''
Say "UAT   : $UAT"
Say "argv  : $($argv -join ' ')"
Say "log   : $LOG"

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
    if (Test-Path $LOG) { $tail = (Get-Content $LOG -Tail 1 -ErrorAction SilentlyContinue) }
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
exit $code
