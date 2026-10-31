# w66_verify.ps1 -- the verification lane after the final build+cook:
#   1. the suite in both populations (regression, and the new test),
#   2. the packaged night probe on the Development archive (the player-facing
#      proof: the result page appears, hovers, and its row actually travels).
#
# Sequential on purpose. One engine lane at a time: the suite runs
# UnrealEditor-Cmd and the probe runs a packaged game, and two engine instances
# fighting for the same Saved\ trees is how a "the page never appeared" verdict
# gets produced by the instrument instead of the product.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

$ErrorActionPreference = 'Stop'
$log = 'E:\GNight\_staging\w66_verify.log'
if (Test-Path $log) { Remove-Item $log -Force }

"SUITE start=$(Get-Date -Format o)" | Add-Content -Path $log -Encoding ASCII
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'E:\GNight\_staging\w65_suite.ps1'
"SUITE EXITCODE=$LASTEXITCODE" | Add-Content -Path $log -Encoding ASCII
Write-Host "SUITE EXITCODE=$LASTEXITCODE"

$exe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
if (-not (Test-Path $exe)) { throw "packaged Development exe not found: $exe" }

"PROBE start=$(Get-Date -Format o) exe=$exe" | Add-Content -Path $log -Encoding ASCII
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'E:\GNight\_staging\w60_result_probe.ps1' `
    -Exe $exe -Tag p4 2>&1 | Tee-Object -FilePath 'E:\GNight\_staging\w60_p4_out.txt'
$probe = $LASTEXITCODE
"PROBE EXITCODE=$probe end=$(Get-Date -Format o)" | Add-Content -Path $log -Encoding ASCII
Write-Host "PROBE EXITCODE=$probe"

exit 0
