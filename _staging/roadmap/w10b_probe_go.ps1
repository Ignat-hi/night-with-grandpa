# w10b_probe_go.ps1 -- Stage B READ-ONLY probe, one throwaway -nullrhi editor.
#
# Shape copied from w10b_physics_go.ps1 (the Stage B launcher that produced the
# rc=4 no-write receipt): kill -> re-arm PackageRestoreData -> launch -unattended
# -nullrhi -> poll the log -> kill WITHOUT SAVING -> print the receipt.
# The probe creates GN_Grandpa_v43_PhysicsAsset in memory only; Stop-Process
# discards it.  After the kill the caller must verify the target .uasset is still
# absent -- that check is printed here as well.
#
# Exit codes: 0 = PROBE DONE marker seen, 1 = no marker, 2 = infrastructure.
param(
    [string] $Log = 'E:\GNight\_staging\roadmap\w10b_probe_editor.log',
    [int]    $TimeoutSeconds = 900
)

$ErrorActionPreference = 'Continue'
$HERE   = 'E:\GNight\_staging\roadmap'
$DRIVER = Join-Path $HERE 'w10b_probe.py'
$REPORT = Join-Path $HERE 'w10b_probe.json'
$EXE    = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$TARGET = 'E:\GNight\Content\GN_Character\GN_Grandpa_v43_PhysicsAsset.uasset'

function Say($m) { Write-Output $m }

Say '=== W10b probe preconditions ==='
if (-not (Test-Path $EXE))    { Say "FATAL: no editor at $EXE"; exit 2 }
if (-not (Test-Path $DRIVER)) { Say "FATAL: no probe driver at $DRIVER"; exit 2 }
Say "driver : $DRIVER"
Say ("target on disk BEFORE: " + [bool](Test-Path $TARGET))

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6
if (Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    Say 'FATAL: an editor survived Stop-Process'; exit 2
}
Say 'no editor process is running'

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t2 = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    if ($t2 -ne $t) {
        [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t2))
        Say 'PackageRestoreData: RestoreEnabled true -> false'
    } else { Say 'PackageRestoreData: already disarmed' }
} else { Say 'PackageRestoreData: absent' }

if (Test-Path $Log)    { Remove-Item $Log    -Force -ErrorAction SilentlyContinue }
if (Test-Path $REPORT) { Remove-Item $REPORT -Force -ErrorAction SilentlyContinue }

Say ''
Say '=== launch (-nullrhi probe; no save) ==='
Start-Process -FilePath $EXE `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-unattended', '-nopause', '-NoLiveCoding', '-nullrhi', `
                  '-ExecCmds="py E:/GNight/_staging/roadmap/w10b_probe.py"', `
                  "-abslog=$Log" `
    -WindowStyle Normal

$start = Get-Date
$deadline = $start.AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    if (Test-Path $Log) {
        $t = Get-Content $Log -Raw -ErrorAction SilentlyContinue
        if ($t -and $t -match 'w10b\] PROBE DONE') { $done = $true; break }
    }
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    Say "t=$([int]((Get-Date)-$start).TotalSeconds)s editor_up=$up"
    if (-not $up -and [int]((Get-Date)-$start).TotalSeconds -gt 30) {
        Say 'editor exited before PROBE DONE'
        break
    }
    Start-Sleep -Seconds 5
}
Say "=== done=$done ==="
Start-Sleep -Seconds 10

# KILL WITHOUT SAVING -- this is what makes the probe read-only on disk.
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Say ''
Say '=== receipt ==='
if (Test-Path $Log) {
    Select-String -Path $Log -Pattern 'w10b\]' | ForEach-Object { $_.Line }
} else {
    Say "NO LOG AT $Log"
}
Say ("target on disk AFTER : " + [bool](Test-Path $TARGET))
Say ("report     : " + $REPORT + "  exists=" + [bool](Test-Path $REPORT))
if (-not $done) { exit 1 }
exit 0
