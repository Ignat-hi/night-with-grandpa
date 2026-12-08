# w8b_cook.ps1 -- Shipping BuildCookRun + archive for the W8b release lane.
# Owned by the W8b build lane. ASCII only: PowerShell 5.1 reads a BOM-less script
# in the ANSI code page.
#
# Derived from _staging/w48_beta1_build.ps1 with exactly two deliberate changes:
#   * the engine path is the REAL one (E:\fortnite\UE_5.9). w48 pointed at
#     C:\Users\Ignat\UE5.8\UE_5.8, which is an EMPTY directory -- the brief's
#     inherited-pointer trap.
#   * the archive directory is a new one (_ship\Roadmap); Beta0/Beta1 are not touched.
# Everything else is carried over verbatim on purpose:
#   * -map=<all four maps> -- an explicit cook closure for every level;
#   * proxy env cleared + NO_PROXY for the UAT process only, because beta0 failed
#     3x on a Zen readiness probe while a loopback HTTP proxy answered for 127.0.0.1.
param(
    [string]$Config = 'Shipping',
    [string]$Archive = 'E:\GNight\_ship\Roadmap',
    [string]$Log = 'E:\GNight\_staging\w8b_cook.log'
)

$ErrorActionPreference = 'Stop'
$uat = 'E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat'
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
    # Memory guard, added after attempt 1 died of commit exhaustion at 16
    # ShaderCompileWorker processes (Ran out of memory ... VirtualMemoryAvailable=165MiB).
    # The cook runs in "game" mode, where BaseEngine.ini:2182 reserves
    # NumUnusedShaderCompilingThreadsDuringGame=4 of 20 logical cores -> 16 workers.
    # Reserving 10 leaves 10 workers and a smaller peak.
    '-AdditionalCookerOptions=-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=10'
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
