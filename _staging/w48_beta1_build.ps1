# w48_beta1_build.ps1 -- BuildCookRun one archive (Shipping or Development).
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.
#
# Mirrors the invocation recorded in _staging/w45_buildcookrun_beta0d.log:4-5
# (the one that reached BUILD SUCCESSFUL). Two things are carried over on
# purpose:
#   * -map=<all four maps>  -- an explicit cook closure for every level;
#   * the loopback proxy is cleared and NO_PROXY is set for the UAT process
#     only, because beta0 failed 3x on a Zen readiness probe while a loopback
#     HTTP proxy answered for 127.0.0.1.
param(
    [string]$Config = 'Shipping',
    [Parameter(Mandatory = $true)][string]$Archive,
    [Parameter(Mandatory = $true)][string]$Log
)

$ErrorActionPreference = 'Stop'
$uat = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat'
if (-not (Test-Path $uat)) { throw "RunUAT not found: $uat" }

$env:HTTP_PROXY = ''
$env:HTTPS_PROXY = ''
$env:NO_PROXY = '127.0.0.1,localhost,::1,[::1]'

$maps = '/Game/GrandpaNight/Maps/L_ParkNight'
$maps += '+/Game/GrandpaNight/Maps/L_FactoryNight'
$maps += '+/Game/GrandpaNight/Maps/L_TowerNight'
$maps += '+/Game/GrandpaNight/Maps/L_HomeDawn'

$argv = @(
    'BuildCookRun'
    '-project=E:\GNight\NightWithGrandpa.uproject'
    '-noP4'
    '-platform=Win64'
    "-clientconfig=$Config"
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
)

# Replace, never append: a second attempt must not inherit the first one's lines.
"START $(Get-Date -Format o) config=$Config archive=$Archive [proxy env cleared; NO_PROXY=$env:NO_PROXY]" |
    Set-Content -Path $Log -Encoding ASCII
"CMD $uat $($argv -join ' ')" | Add-Content -Path $Log -Encoding ASCII

& "$uat" @argv 2>&1 | Add-Content -Path $Log -Encoding ASCII
$code = $LASTEXITCODE
"EXITCODE=$code at $(Get-Date -Format o)" | Add-Content -Path $Log -Encoding ASCII
Write-Output "EXITCODE=$code"
exit $code
