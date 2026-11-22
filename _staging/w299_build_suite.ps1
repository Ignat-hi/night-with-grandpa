# w299_build_suite.ps1 -- kill the editor, rebuild, then run the full automation suite.
#
# WHY THIS EXISTS AS ONE SCRIPT. The order is not optional (AGENTS.md 2.3): a live
# UnrealEditor.exe holds the Live Coding mutex and any UBT run after it fails in under a
# second with "Unable to build while Live Coding is active" and ZERO compile errors.
# And the suite must run against the DLL this build just produced, not the previous one,
# because two assertions in Tests/GNClothAssetTests.cpp changed in this pass.
$ErrorActionPreference = 'Continue'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$dll = "E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll"
$before = if (Test-Path $dll) { (Get-Item $dll).LastWriteTime } else { [datetime]::MinValue }
Write-Output ("DLL before: {0}" -f $before)

Write-Output "=== build ==="
Push-Location E:\GNight
$out = & "E:\GNight\.buildfix\build-msvc.ps1" 2>&1
Pop-Location
$out | Select-String -Pattern 'error|Result:|Total execution' | Select-Object -Last 12 | ForEach-Object { $_.Line }

$after = if (Test-Path $dll) { (Get-Item $dll).LastWriteTime } else { [datetime]::MinValue }
Write-Output ("DLL after : {0}  ({1} bytes)" -f $after, (Get-Item $dll).Length)
if ($after -le $before) {
    Write-Output "WARNING: the DLL was NOT rewritten by this build -- the suite below would test stale code"
}

Write-Output "=== suite ==="
& powershell -NoProfile -ExecutionPolicy Bypass -File E:\GNight\_staging\run_suite.ps1 -Tag w299
Write-Output ("SUITE EXIT: {0}" -f $LASTEXITCODE)
