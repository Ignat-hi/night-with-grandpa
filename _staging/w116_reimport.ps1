# w116_reimport.ps1 -- edit the three materials' TwoSided flag, no PIE, no tick callback.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w116_reimport.json'
if (Test-Path $report) { Remove-Item $report -Force }

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w116_reimport.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w116_reimport.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(600)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $state = 'none'
    if (Test-Path $report) {
        try { $state = (Get-Content $report -Raw | ConvertFrom-Json).phase } catch { $state = 'unreadable' }
    }
    Write-Output ("poll {0} phase={1}" -f (Get-Date -Format HH:mm:ss), $state)
    if ($state -eq 'done' -or $state -eq 'failed') { Start-Sleep -Seconds 8; break }
}
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="
