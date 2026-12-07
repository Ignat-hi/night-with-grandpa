# w94_skdump_go.ps1 -- one-shot dump of the new skeleton reference pose.
$ErrorActionPreference = 'Continue'

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$log = "E:\GNight\_staging\w94_skdump.log"
if (Test-Path $log) { Remove-Item $log -Force }

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=$log",
    "-ExecutePythonScript=E:\GNight\_staging\w94_skdump.py",
    "-nosplash",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched w94_skdump"

$deadline = (Get-Date).AddSeconds(300)
while ((Get-Date) -lt $deadline) {
    if (Test-Path 'E:\GNight\_staging\w94_skel.json') { break }
    Start-Sleep -Seconds 4
}
Start-Sleep -Seconds 8
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

python -c "
l=open('_staging/w94_skdump.log',encoding='utf-8',errors='replace').read().splitlines()
for line in l:
 if 'w94sk' in line or 'LogPython: Error' in line:
  print(line)
"
