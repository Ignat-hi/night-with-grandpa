# w94_final4_go.ps1 -- one-shot reimport from cmanim3 + materials/cloth fix.
$ErrorActionPreference = 'Continue'

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    Write-Output "EDITOR STILL RUNNING -- aborting"
    exit 3
}

$json = 'E:\GNight\_staging\w94_final4.json'
$log  = 'E:\GNight\_staging\w94_final4.log'
foreach ($f in @($json, $log)) { if (Test-Path $f) { Remove-Item $f -Force } }

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Start-Process -FilePath 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' `
  -ArgumentList @('"E:\GNight\NightWithGrandpa.uproject"', '-log',
    "-abslog=$log",
    '-ExecutePythonScript=E:\GNight\_staging\w94_final4.py',
    '-nosplash',
    '-ResX=1280', '-ResY=720', '-windowed')
Write-Output 'launched w94_final4'

$deadline = (Get-Date).AddSeconds(600)
while ((Get-Date) -lt $deadline) {
    if (Test-Path $json) { break }
    Start-Sleep -Seconds 4
}
Start-Sleep -Seconds 8
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (-not (Test-Path $json)) {
    Write-Output 'RESULT: NO JSON'
    if (Test-Path $log) { Get-Content $log -Tail 25 }
    exit 4
}
Get-Content $json -Raw
