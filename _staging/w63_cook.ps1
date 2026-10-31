# w63_cook.ps1 -- re-cook both archives, Development then Shipping, in order.
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.
#
# Why a re-cook is mandatory after ANY source edit, including comment-only ones:
# this toolchain is not byte-reproducible, so a rebuild returns the same size
# with different bytes and the archive-vs-Binaries sha256 equality - which is the
# ONLY proof an archive carries the current build - is broken the moment a build
# runs. Re-establishing it means re-cooking.
#
# -Archive must be an ABSOLUTE path: a bare name resolves inside the engine
# install, which is how a stray Beta1 directory appeared next to UE_5.8.
#
# Each BuildCookRun does -stage then -archive in one invocation on purpose. A
# -archive cook reuses Saved\StagedBuilds\Windows, so running the stage for one
# config and the archive for another would ship the wrong bytes.

$ErrorActionPreference = 'Stop'
$wrapper = 'E:\GNight\_staging\w48_beta1_build.ps1'
if (-not (Test-Path $wrapper)) { throw "cook wrapper not found: $wrapper" }

$runs = @(
    @{ Config = 'Development'; Archive = 'E:\GNight\_ship\Beta1Dev'; Log = 'E:\GNight\_staging\w63_cook_dev.log'  },
    @{ Config = 'Shipping';    Archive = 'E:\GNight\_ship\Beta1';    Log = 'E:\GNight\_staging\w63_cook_ship.log' }
)

if (Test-Path '_staging\w63_cook_run.log') { Remove-Item '_staging\w63_cook_run.log' -Force }

foreach ($run in $runs) {
    $tag = "COOK config=$($run.Config) archive=$($run.Archive) start=$(Get-Date -Format o)"
    $tag | Add-Content -Path '_staging\w63_cook_run.log' -Encoding ASCII
    Write-Host $tag

    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $wrapper `
        -Config $run.Config -Archive $run.Archive -Log $run.Log
    $code = $LASTEXITCODE

    $dev = if ($run.Config -eq 'Development') { 'DEV_EXIT' } else { 'SHIP_EXIT' }
    "$dev=$code" | Add-Content -Path '_staging\w63_cook_run.log' -Encoding ASCII
    Write-Host "$dev=$code"

    if ($code -ne 0) { "STOPPED on $($run.Config)" | Add-Content -Path '_staging\w63_cook_run.log' -Encoding ASCII; exit $code }
}

'ALL COOKS OK' | Add-Content -Path '_staging\w63_cook_run.log' -Encoding ASCII
Write-Host 'ALL COOKS OK'
exit 0
