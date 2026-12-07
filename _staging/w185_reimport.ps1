# w185_reimport.ps1 -- run the in-place reimport of the w174 repaired FBX, then the ref-pose sync.
# Same launch shape as w144/w127/w116 (py exec, -abslog, poll the report's phase). The asset is
# copied aside first, so the uasset as shipped is recoverable from disk as well as from git.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w185_reimport.json'
if (Test-Path $report) { Remove-Item $report -Force }

$asset = 'E:\GNight\Content\GN_Character\GN_Grandpa_v43.uasset'
$bak = 'E:\GNight\_staging\backup\GN_Grandpa_v43.uasset.w185bak'
New-Item -ItemType Directory -Force -Path (Split-Path $bak) | Out-Null
if (Test-Path $asset) {
    Copy-Item $asset $bak -Force
    Write-Output ("asset backed up: {0} B -> {1}" -f (Get-Item $asset).Length, $bak)
}

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w185_reimport.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w185_reimport.py"', `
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
