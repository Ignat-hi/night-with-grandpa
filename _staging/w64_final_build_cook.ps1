# w64_final_build_cook.ps1 -- the final pass: build all three targets, then re-cook
# both archives, in one sequential run.
#
# Why a SECOND pass exists at all: the first cook was started, and two source
# comments were corrected while it ran. A comment-only edit still invalidates the
# archives on this toolchain, because a rebuild is not byte-reproducible - so the
# archives produced by that cook no longer correspond to HEAD and the only honest
# fix is to rebuild and re-cook from the final source. The alternative is an
# archive that is one comment away from the tree it claims to carry.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

$ErrorActionPreference = 'Stop'
$log = 'E:\GNight\_staging\w64_final.log'
if (Test-Path $log) { Remove-Item $log -Force }

function Step([string]$Name, [string]$Script) {
    "STEP $Name start=$(Get-Date -Format o)" | Add-Content -Path $log -Encoding ASCII
    Write-Host "STEP $Name"
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $Script
    $code = $LASTEXITCODE
    "STEP $Name EXITCODE=$code end=$(Get-Date -Format o)" | Add-Content -Path $log -Encoding ASCII
    Write-Host "STEP $Name EXITCODE=$code"
    if ($code -ne 0) {
        "STOPPED on $Name" | Add-Content -Path $log -Encoding ASCII
        Write-Host "STOPPED on $Name"
        exit $code
    }
}

Step 'build' 'E:\GNight\_staging\w63_build_all.ps1'
Step 'cook'  'E:\GNight\_staging\w63_cook.ps1'

'FINAL PASS OK' | Add-Content -Path $log -Encoding ASCII
Write-Host 'FINAL PASS OK'
exit 0
