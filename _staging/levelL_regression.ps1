# runV_regression.ps1 - the whole-suite automation run.
#
# THE QUOTE TRAP (this is why the command is written here and not typed at a
# prompt): RunTests is a PREFIX FILTER. The bare 'NightWithGrandpa' cannot
# select the 16 tests rooted at GrandpaNight.* - they do not fail, do not warn,
# and do not appear in any count, while the run still exits 0. The '+' is
# load-bearing.
#
# The quotes must be EMBEDDED LITERALLY in the argument string. If PowerShell
# or Start-Process strips them the editor receives a bare `Automation`, finds
# 0 tests, and hangs ~7 minutes reporting nothing.
$ErrorActionPreference = 'Continue'

$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$EDITOR = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$LOG    = 'E:\GNight\Saved\Logs\runV_regression.log'

Write-Output "=== stopping any editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "restore guard armed"
}

# Single-quoted so the inner double quotes stay LITERAL characters.
$exec = '-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"'
Write-Output "exec arg: $exec"

Write-Output "=== launch ==="
Start-Process -FilePath $EDITOR -ArgumentList @(
    "`"$UPROJ`"",
    '-unattended', '-nopause', '-nosplash', '-nullrhi', '-log',
    "-abslog=$LOG",
    $exec
)

# Poll for the process to exit, printing progress as the log grows.
$deadline = (Get-Date).AddSeconds(2400)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 30
    $alive = @(Get-Process UnrealEditor -ErrorAction SilentlyContinue).Count
    if (Test-Path $LOG) {
        $n = 0
        try {
            $fs = [System.IO.File]::Open($LOG, [System.IO.FileMode]::Open,
                    [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
            $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8)
            while ($null -ne $sr.ReadLine()) { $n++ }
            $sr.Close(); $fs.Close()
        } catch { }
        Write-Output ("  t={0}s lines={1} editor_alive={2}" -f `
            [int]((Get-Date) - (Get-Date).Date).TotalSeconds, $n, $alive)
    }
    if ($alive -eq 0 -and (Test-Path $LOG)) { Write-Output "editor exited"; break }
}
Write-Output "done"