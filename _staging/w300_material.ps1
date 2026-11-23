# w300_material.ps1 -- darken GN_Cloth's inputs. Same recipe as w111_fix_mat.ps1
# (kill editor -> disable the autosave restore -> -ExecCmds py -> poll the json -> kill).
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w300_material.json'
if (Test-Path $report) { Remove-Item $report -Force }

# Back up the one asset this touches, beside the run, so the revert is not
# "check it out of git and hope that was the shipped version".
$bak = 'E:\GNight\_staging\backup_w300'
New-Item -ItemType Directory -Force -Path $bak | Out-Null
Copy-Item 'E:\GNight\Content\GN_Character\GN_Cloth.uasset' (Join-Path $bak 'GN_Cloth.uasset.before') -Force
Write-Output ("backup: {0} bytes -> {1}" -f (Get-Item (Join-Path $bak 'GN_Cloth.uasset.before')).Length, $bak)

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output 'PackageRestoreData: RestoreEnabled -> false'
}

$log = 'E:\GNight\_staging\w300_material.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w300_material.py"', `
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
    if ($state -eq 'done' -or $state -eq 'failed') { Start-Sleep -Seconds 10; break }
}
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="
