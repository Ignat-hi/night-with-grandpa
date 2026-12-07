# w94_matprobe2_go.ps1 -- run w94_matprobe2.py in the editor.
$ErrorActionPreference = "Continue"

Get-Process UnrealEditor, GrandpaNight -ErrorAction SilentlyContinue | ForEach-Object {
    try { $_.Kill() } catch { }
}
Start-Sleep -Seconds 6
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    Write-Output "EDITOR STILL RUNNING -- aborting"
    exit 3
}

$log  = "E:\GNight\_staging\w94_matprobe2.log"
if (Test-Path $log) { Remove-Item $log -Force }

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=$log",
    "-ExecutePythonScript=E:\GNight\_staging\w94_matprobe2.py",
    "-nosplash",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched w94_matprobe2"

$deadline = (Get-Date).AddSeconds(300)
while ((Get-Date) -lt $deadline) {
    if (Test-Path $log) {
        $t = Get-Content $log -Raw -ErrorAction SilentlyContinue
        if ($t -and $t -match "DONE") { break }
    }
    Start-Sleep -Seconds 4
}
Start-Sleep -Seconds 8
Get-Process UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object {
    try { $_.Kill() } catch { }
}
Start-Sleep -Seconds 3

python -c "
l=open('_staging/w94_matprobe2.log',encoding='utf-8',errors='replace').read().splitlines()
for line in l:
 if 'w94probe2' in line or 'LogPython: Error' in line or 'Traceback' in line:
  print(line)
"
