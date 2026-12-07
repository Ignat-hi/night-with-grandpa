# w160_go.ps1 -- run the cloth census in one editor session, then kill it.
$ErrorActionPreference = 'Continue'

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$log = "E:\GNight\_staging\w160_census.log"
if (Test-Path $log) { Remove-Item $log -Force }
$out = "E:\GNight\_staging\w160_census.json"
if (Test-Path $out) { Remove-Item $out -Force }

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=$log",
    "-ExecutePythonScript=E:\GNight\_staging\w160_census.py",
    "-nosplash", "-unattended",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched w160 census"

$deadline = (Get-Date).AddSeconds(420)
while ((Get-Date) -lt $deadline) {
    if (Test-Path $out) { break }
    Start-Sleep -Seconds 4
}
Start-Sleep -Seconds 6
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (Test-Path $out) { Write-Output "RESULT: $out written" } else { Write-Output "RESULT: MISSING $out" }
