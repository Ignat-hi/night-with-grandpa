# w74_mat_launch.ps1 -- boot the editor once and dump the three material graphs.
# Same route as the capture launcher: `py <file>` via -ExecCmds, because
# -ExecutePythonScript is one-shot and the editor exits before a tick callback
# can run (pie_boot.py's header records that measurement).
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w74_mat_facts.json'
if (Test-Path $report) { Remove-Item $report -Force }
Get-ChildItem 'E:\GNight\Saved\shots\tex\*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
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
                  '-ExecCmds="py E:/GNight/_staging/w74_mat_facts.py"', `
                  '-log=E:\GNight\_staging\w74_mat_editor.log' `
    -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds(300)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = "phase=$($j.phase) frame=$($j.frame) mats=$($j.materials.Count) exports=$($j.exports.Count) errors=$($j.errors.Count)"
            if ("$($j.phase)" -eq 'done') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
