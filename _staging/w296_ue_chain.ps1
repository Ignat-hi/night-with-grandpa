# w296_ue_chain.ps1 -- one editor launch for the three-step v4 import chain.
# Same launch shape as w185/w144/w116: py exec, -abslog, poll the orchestrator's phase.
# The two assets are copied aside first, so the shipped uassets are recoverable from disk as well as
# from git.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w296_ue_chain.json'
if (Test-Path $report) { Remove-Item $report -Force }

$bakdir = 'E:\GNight\_staging\backup'
New-Item -ItemType Directory -Force -Path $bakdir | Out-Null
foreach ($a in @('GN_Grandpa_v43.uasset', 'CA_GN_Cloak.uasset')) {
    $src = "E:\GNight\Content\GN_Character\$a"
    if (Test-Path $src) {
        Copy-Item $src (Join-Path $bakdir "$a.w296bak") -Force
        Write-Output ("asset backed up: {0} B -> {1}" -f (Get-Item $src).Length, (Join-Path $bakdir "$a.w296bak"))
    }
}

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# the autosave restore popup owns the foreground and blocks -ExecCmds
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w296_ue_chain.log'
if (Test-Path $log) { Remove-Item $log -Force }

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w296_ue_chain.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(1500)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    $state = 'none'; $step = ''
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
            $state = $j.phase; $step = $j.step
        } catch { $state = 'unreadable' }
    }
    Write-Output ("poll {0} phase={1} step={2}" -f (Get-Date -Format HH:mm:ss), $state, $step)
    if ($state -eq 'done' -or $state -eq 'failed') { Start-Sleep -Seconds 10; break }
}
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Write-Output "=== done ==="
