$ErrorActionPreference = "Continue"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}
if (Test-Path "E:\GNight\_staging\homecol_ready.txt") { Remove-Item "E:\GNight\_staging\homecol_ready.txt" -Force }
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=E:\GNight\_staging\homecol_pie1.log",
    "-ExecutePythonScript=E:\GNight\_staging\homecol_load.py",
    "-ExecCmds=gn.night.autoplay",
    "-ModelContextProtocolStartServer", "-ModelContextProtocolPort=8000",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched loader+autoplay"
