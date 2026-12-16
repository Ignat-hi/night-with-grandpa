# w8b_build.ps1 -- BuildCookRun one archive (Shipping or Development), UE 5.9.
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.
#
# Corrected sibling of _staging/w48_beta1_build.ps1. Before the w24 GAP-3 sweep
# (2026-12-10, _staging/roadmap/w24/w24_gap3_receipt.md) that script's line 18
# pointed RunUAT at C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat,
# which does not exist: C:\Users\Ignat\UE5.8 is an EMPTY directory; the sweep has
# since retargeted it to E:\fortnite\UE_5.9. The engine on this machine is
# E:\fortnite\UE_5.9 (NightWithGrandpa.uproject:3 reads "5.9").
#
# The argv array below is carried over from w48_beta1_build.ps1:30-46 verbatim:
# an explicit -map cook closure over all four maps, and the same loopback proxy
# clearing (beta0 failed 3x on a Zen readiness probe while a loopback HTTP proxy
# answered for 127.0.0.1).
param(
    [string]$Config = 'Shipping',
    [Parameter(Mandatory = $true)][string]$Archive,
    [Parameter(Mandatory = $true)][string]$Log,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

$uat = 'E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat'
$uproject = 'E:\GNight\NightWithGrandpa.uproject'
# The current engine's UnrealPak, derived from the UAT path so the two cannot drift.
$engineDir = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $uat))
$unrealPak = Join-Path $engineDir 'Binaries\Win64\UnrealPak.exe'

if (-not [System.IO.Path]::IsPathRooted($Archive)) {
    throw "-Archive must be an absolute path, got: $Archive"
}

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

$cmdLine = "$uat $($argv -join ' ')"

if ($DryRun) {
    $checks = @(
        @{ Name = 'RunUAT.bat'; Path = $uat },
        @{ Name = 'uproject';   Path = $uproject },
        @{ Name = 'UnrealPak';  Path = $unrealPak }
    )
    $allPresent = $true
    Write-Output 'DRYRUN -- no cook, no UAT process will be started'
    Write-Output "ENGINE_DIR $engineDir"
    foreach ($c in $checks) {
        if (Test-Path -LiteralPath $c.Path -PathType Leaf) {
            Write-Output "EXISTS  $($c.Name) $($c.Path)"
        } else {
            Write-Output "MISSING $($c.Name) $($c.Path)"
            $allPresent = $false
        }
    }
    Write-Output "CMD $cmdLine"
    "DRYRUN $(Get-Date -Format o) config=$Config archive=$Archive (no UAT process started)" |
        Set-Content -LiteralPath $Log -Encoding UTF8
    "CMD $cmdLine" | Add-Content -LiteralPath $Log -Encoding UTF8
    if ($allPresent) { exit 0 } else { exit 1 }
}

if (-not (Test-Path -LiteralPath $uat -PathType Leaf)) {
    throw "RunUAT not found: $uat (UE 5.9 lives at E:\fortnite\UE_5.9; the old UE5.8 path was empty)"
}

# Replace, never append: a second attempt must not inherit the first one's lines.
"START $(Get-Date -Format o) config=$Config archive=$Archive [proxy env cleared; NO_PROXY=$env:NO_PROXY]" |
    Set-Content -LiteralPath $Log -Encoding UTF8
"CMD $cmdLine" | Add-Content -LiteralPath $Log -Encoding UTF8

& $uat @argv 2>&1 | Add-Content -LiteralPath $Log -Encoding UTF8
$code = $LASTEXITCODE
"EXITCODE=$code at $(Get-Date -Format o)" | Add-Content -LiteralPath $Log -Encoding UTF8
Write-Output "EXITCODE=$code"
exit $code
