# w10_run_py.ps1 -- run ONE python script inside ONE editor boot, then read the log.
#
# Derived from w8_run_py.ps1. Three things inherited deliberately, because each was learned the
# hard way and none of them is guessable from the script's name:
#
#   * `py <path>` and NOT -ExecutePythonScript. The latter goes through FEditorPythonExecuter,
#     which calls RequestExit() and closes the editor on the next tick -- so it cannot be used
#     for a script that needs the editor to stay up afterwards.
#   * NOT -WindowStyle Minimized. A minimised window has nothing to render, and both of the
#     scripts run here either render or save assets that depend on a live viewport.
#   * `-NoLiveCoding`, because a live-coding mutex makes any later UBT run fail in under a second
#     with zero compile errors.
#
# COMPLETION IS READ OFF THE LOG, not off a fixed sleep and not off a receipt file, because
# neither of these two scripts writes a receipt: author_cutscenes.py's RESULT dict is printed, and
# build_physical_materials.py returns an exit code. The marker string is passed in, so the caller
# states what "finished" means for the script it is running rather than this script guessing.
#
# The log is read with a bounded-retry COPY, never directly: the engine holds -abslog open until it
# is fully dead, so reading it while the editor runs throws "being used by another process", and a
# swallowed throw there turns every count into 0 from a null array (AGENTS.md 3 trap 5b).
param(
  [Parameter(Mandatory = $true)][string]$Script,
  [Parameter(Mandatory = $true)][string]$Marker,
  [int]$TimeoutS = 900,
  [string]$Tag = 'w10',
  [int]$GrabFrom = 0
)
$ErrorActionPreference = 'Continue'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = Join-Path $root 'NightWithGrandpa.uproject'
$log = Join-Path $root "_staging\pyscript_${Tag}.log"
$copy = "$log.copy"

Write-Output "=== killing any live editor ==="
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { Write-Output 'editor would not die'; exit 2 }

Write-Output "=== PackageRestoreData pre-arm ==="
foreach ($prd in @("$root\Saved\PackageRestoreData.json", "$root\Saved\Autosaves\PackageRestoreData.json")) {
    if (Test-Path -LiteralPath $prd) {
        try {
            $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($prd)).TrimStart([char]0xFEFF)
            $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
            [System.IO.File]::WriteAllBytes($prd, [System.Text.Encoding]::Unicode.GetBytes($t))
            Write-Output "  armed $prd"
        } catch { Write-Output "  could not arm $prd : $($_.Exception.Message)" }
    }
}

if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
$exec = '-ExecCmds="py ' + $Script + '"'
Write-Output "=== launch: -ExecCmds=$exec"
Write-Output "    waiting for marker: $Marker"
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
    '-ResX=1600', '-ResY=900', '-windowed', '-NoLiveCoding'
) | Out-Null

$done = $false
$lastLen = 0
for ($i = 0; $i -lt [int]($TimeoutS / 5); $i++) {
    Start-Sleep -Seconds 5
    $txt = ''
    for ($a = 0; $a -lt 3; $a++) {
        try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop
              $txt = [System.IO.File]::ReadAllText($copy); break } catch { Start-Sleep -Seconds 2 }
    }
    if ($txt) {
        $lastLen = $txt.Length
        if ($txt -match [regex]::Escape($Marker)) { $done = $true; Write-Output "    MARKER SEEN"; break }
        if ($txt -match 'Traceback \(most recent call last\)') {
            Write-Output '    the script RAISED -- stopping early'
            break
        }
    }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { Write-Output '    editor exited'; break }
}
Start-Sleep -Seconds 6
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

Write-Output ""
Write-Output "=== SCRIPT OUTPUT (verbatim from the log) ==="
$txt = ''
for ($a = 0; $a -lt 5; $a++) {
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop
          $txt = [System.IO.File]::ReadAllText($copy); break } catch { Start-Sleep -Seconds 3 }
}
if (-not $txt) { Write-Output "  (no log readable at $log)"; exit 4 }
Write-Output "  log bytes: $($txt.Length)"
$lines = $txt -split "`r?`n"
$started = $false
foreach ($ln in $lines) {
    if (-not $started) {
        if ($ln -match 'LogPython: ' -or $ln -match 'build_physical_materials\.py|author_cutscenes\.py') { $started = $true }
        else { continue }
    }
    $s = ($ln -replace '^.*?LogPython:\s?', '') -replace "`t", ' '
    if ($s.Trim()) { Write-Output $s }
}
Write-Output ""
Write-Output "=== python-raised errors in the log (must be zero for a clean claim) ==="
$tb = [regex]::Matches($txt, '(?m)^.*Traceback \(most recent call last\).*$')
Write-Output ("  Traceback lines: {0}" -f $tb.Count)
foreach ($m in $tb) { Write-Output ("   " + $m.Value.Trim()) }
if (-not $done) { Write-Output ''; Write-Output "=== MARKER NEVER SEEN -- the run did not complete ==="; exit 5 }
Write-Output ''
Write-Output "=== completed ==="
