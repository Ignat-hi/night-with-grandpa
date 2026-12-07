<#
  w17_night.ps1 -- ONE instrumented 360 s PIE night on L_ParkNight.

  Yields two jobs in one run:
    JOB 4  the `pawn_fits` verdict for PlayerStart_0, read from the engine's own log
           line, AFTER the giant-trunk and ApronTree_07 fixes
    JOB 5  the count of "Failed to write back clothing simulation data" (:988 -- NOT
           the ensure at :989, which dedupes)

  Launch pattern is copied from _staging\w16_cs03_sweep.ps1:188-192 because two
  things there are load-bearing and measured:
    * `py <script>` and NOT -ExecutePythonScript. FEditorPythonExecuter calls
      RequestExit() (EditorPythonExecuter.cpp:71-78) unless KeepPythonScriptAlive,
      and that flag is not settable here, so the editor quits ~30 s in.
    * the editor is launched NORMAL, not minimised: a minimised window has nothing to
      render and take_high_res_screenshot then succeeds while writing 0 files.
    * PackageRestoreData.json is pre-armed to RestoreEnabled=false, or the editor
      binds :8000 and never services HTTP.
#>
param(
    [int]$NightSeconds = 400,
    [string]$MapName = 'L_ParkNight'
)
$ErrorActionPreference = 'Continue'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$stamp = (Get-Date -Format 'HHmmss')
$log = "E:\GNight\_staging\w17_pie_${MapName}_$stamp.log"

# The engine holds -abslog open for the whole run. ReadAllLines throws "being used by
# another process" until it is dead, and a swallowed throw turns every count into 0
# from a null array -- which looks exactly like a clean run. Share the handle instead,
# and every count below checks for $null rather than counting a null array.
function Read-Text([string]$Path) {
    try {
        $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
        try { $sr = New-Object System.IO.StreamReader($fs); return $sr.ReadToEnd() }
        finally { $fs.Dispose() }
    } catch { return $null }
}

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$restore = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $restore) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($restore)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($restore, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output 'armed PackageRestoreData'
}

Write-Output "log: $log"
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '/Game/GrandpaNight/Maps/' + $MapName, '-log', "-abslog=`"$log`"",
    '-ExecCmds="gn.night.autoplay"', '-ForceEnablePython',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed', '-NoLiveCoding'
)

Write-Output "waiting ${NightSeconds}s for the night to play out..."
$deadline = (Get-Date).AddSeconds($NightSeconds)
while ((Get-Date) -lt $deadline) { Start-Sleep -Seconds 15 }

$t = Read-Text $log
if ($null -eq $t) { Write-Output 'LOG UNREADABLE (still locked?) - counting nothing'; exit 2 }
$lines = $t -split "`r?`n"
Write-Output "log lines: $($lines.Count)"

# ---- JOB 4: the spawn verdict, from the engine's own line ------------------
Write-Output ''
Write-Output '=== JOB 4: playerstart ==='
$lines | Select-String -Pattern 'playerstart' | ForEach-Object { Write-Output $_.Line }

# ---- JOB 5: cloth ---------------------------------------------------------
# ":988 -- NOT the ensure at :989, which dedupes" is the brief's instruction: count
# the write-back failure lines, not the ensure.
$clothWrite = ($lines | Select-String -Pattern 'Failed to write back clothing simulation data').Count
$clothEnsure = ($lines | Select-String -Pattern 'SimulationDataCheckFinite|NaN|non-finite').Count
Write-Output ''
Write-Output "=== JOB 5: cloth ==="
Write-Output "  'Failed to write back clothing simulation data' : $clothWrite"
Write-Output "  ensure/NaN/non-finite lines (separate)          : $clothEnsure"

# ---- night outcome, for context -------------------------------------------
Write-Output ''
Write-Output '=== night outcome ==='
$lines | Select-String -Pattern 'OnNightSurvived|night survived|Win |night_hours' |
    Select-Object -Last 4 | ForEach-Object { Write-Output $_.Line }

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output ''
Write-Output "DONE. log preserved at $log"