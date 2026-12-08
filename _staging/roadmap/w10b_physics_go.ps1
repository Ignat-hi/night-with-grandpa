# w10b_physics_go.ps1 -- the unitsfix_physics_runbook.md §3 wrapper, verbatim shape,
# parameterised by run number. Run 1 = write, run 2 = fresh-process read-back gate.
# Usage: pwsh -NoProfile -File E:\GNight\_staging\roadmap\w10b_physics_go.ps1 -Run 1
param([int]$Run = 1)

$ErrorActionPreference = 'Continue'
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# re-arm PackageRestoreData (load-bearing; w99_e1_clothfix_go.ps1:16-21)
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t2 = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    if ($t2 -ne $t) {
        [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t2))
        Write-Output 'PackageRestoreData: RestoreEnabled true -> false'
    } else { Write-Output 'PackageRestoreData: already disarmed' }
} else { Write-Output 'PackageRestoreData: absent' }

$log = "E:\GNight\_staging\physicsasset_v2_run$Run.log"
if (Test-Path $log) { Remove-Item $log -Force }

$exe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not (Test-Path $exe)) { Write-Output "FATAL: no editor at $exe"; exit 2 }

Write-Output "=== launching run $Run -> $log ==="
Start-Process -FilePath $exe `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-unattended', '-nopause', '-NoLiveCoding', '-nullrhi', `
                  '-ExecCmds="py E:/GNight/_staging/build/rebuild_physics_v2.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$start = Get-Date
$deadline = $start.AddSeconds(600)
$done = $false
while ((Get-Date) -lt $deadline) {
    if (Test-Path $log) {
        $t = Get-Content $log -Raw -ErrorAction SilentlyContinue
        if ($t -and $t -match 'rebuild_physics_v2\] DONE') { $done = $true; break }
    }
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    Write-Output "t=$([int]((Get-Date)-$start).TotalSeconds)s editor_up=$up"
    if (-not $up -and [int]((Get-Date)-$start).TotalSeconds -gt 30) {
        Write-Output 'editor exited before DONE'
        break
    }
    Start-Sleep -Seconds 5
}
Write-Output "=== done=$done ==="
Start-Sleep -Seconds 10
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Write-Output '=== receipt ==='
if (Test-Path $log) {
    Select-String -Path $log -Pattern 'rebuild_physics_v2' | ForEach-Object { $_.Line }
} else {
    Write-Output "NO LOG AT $log"
}
if (-not $done) { exit 1 }
exit 0
