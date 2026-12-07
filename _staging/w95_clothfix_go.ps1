# w95_clothfix_go.ps1 -- one-shot RepairClothSimConstraints call.
$ErrorActionPreference = 'Continue'

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$log = 'E:\GNight\_staging\w95_clothfix.log'
if (Test-Path $log) { Remove-Item $log -Force }

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output '=== launch ==='
Start-Process -FilePath 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w95_clothfix.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(420)
while ((Get-Date) -lt $deadline) {
    if (Test-Path $log) {
        $t = Get-Content $log -Raw -ErrorAction SilentlyContinue
        if ($t -and $t -match 'w95cloth\] DONE') { break }
    }
    Start-Sleep -Seconds 4
}
Start-Sleep -Seconds 10
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

python -c "
l=open('_staging/w95_clothfix.log',encoding='utf-8',errors='replace').read().splitlines()
for line in l:
 if 'w95cloth' in line or 'LogPython: Error' in line or 'GNCloth' in line or 'Traceback' in line:
  print(line)
"
