# w212_census.ps1 -- boot the editor with the w212 census, poll for its JSON, kill.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w212_census.json'
$log = 'E:\GNight\_staging\w212_census.log'
if (Test-Path $report) { Remove-Item $report -Force }
if (Test-Path $log) { Remove-Item $log -Force }

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w212_census.py"', `
                  "-abslog=$log" `
    -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds(900)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $state = 'none'
    if (Test-Path $report) {
        try { $state = [string](Get-Content $report -Raw | ConvertFrom-Json).phase } catch { $state = 'unreadable' }
    }
    Write-Output ("poll {0} phase={1}" -f (Get-Date -Format HH:mm:ss), $state)
    if ($state -eq 'done' -or $state -eq 'failed') { break }
}
Start-Sleep -Seconds 5
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="
