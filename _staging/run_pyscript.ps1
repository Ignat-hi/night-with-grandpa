param(
  [Parameter(Mandatory = $true)][string] $Script,
  [int] $TimeoutSeconds = 900,
  [string] $Tag = 'dry',
  [switch] $Rhi
)
# Run one editor-side Python script under -ExecutePythonScript= and report the log.
#
# WHY THIS EXISTS INSTEAD OF A BARE INVOCATION
#   * -ExecutePythonScript= forwards NEITHER trailing argv NOR the environment into the
#     script, so a script cannot be parameterised from the command line. MODE inside the
#     script is the only switch that arrives. That is why $Script takes no --real.
#   * EditorStartupMap is L_ParkNight (DefaultEngine.ini:3), so the editor boots the park
#     whatever the script believes. The scripts here assert get_editor_world() and print
#     it; they measure no level, so this is recorded rather than fought.
#   * The log is copied before reading, with a bounded retry, because the engine holds
#     -abslog open until it is fully dead and a swallowed "being used by another process"
#     turns every downstream count into 0 from a null array.

$ErrorActionPreference = 'Continue'
$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
$log  = "E:\GNight\_staging\pyscript_${Tag}.log"

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

$args = @(
  "`"$proj`"",
  '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding'
)
# -nullrhi is the default here because it is fast and headless-safe, but it is NOT neutral:
# FVertexBuffer::IsInitialized() reflects a render resource that NullRHI never brings up, so
# any probe that asks a render buffer whether it is initialised reads 0 under -nullrhi and 1
# with RHI up. Measured on this very path: the cloth author's FTransferBoneWeights
# diagnostic reported HasSkinWeights() terms ... IsInitialized=0 under -nullrhi, which made
# GN_Grandpa's skin-weight DVB look unpopulated. -Rhi is the switch that tells the
# difference. Pairing a reading from one population with an expectation from the other is
# the error AGENTS.md 3 trap 5 records for the test suite, and it applies to probes too.
if (-not $Rhi) { $args += '-nullrhi' }
$args += "-ExecutePythonScript=$Script"
$args += "-abslog=`"$log`""
Write-Output "=== python: $Script ==="
Write-Output "=== log   : $log ==="
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $args -NoNewWindow -PassThru
if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
  Write-Output "FATAL: exceeded ${TimeoutSeconds}s; killing"
  try { $p.Kill(); $p.WaitForExit(30000) } catch { }
}
$sw.Stop()
Write-Output ("elapsed {0}s exit {1}" -f [math]::Round($sw.Elapsed.TotalSeconds,1), $p.ExitCode)

$copy = "$log.copy"
$got = $false
for ($i = 0; $i -lt 20; $i++) {
  try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $got = $true; break }
  catch { Start-Sleep -Milliseconds 1500 }
}
if (-not $got) { Write-Output "FATAL: log stayed locked"; exit 2 }

$L = [System.IO.File]::ReadAllLines($copy)
Write-Output ""
Write-Output "=== [GNBodies] lines ==="
$L | Where-Object { $_ -match '\[GNBodies\]' } | ForEach-Object { ($_ -replace '^.*\[GNBodies\]\s*', '') }
Write-Output ""
Write-Output "=== errors / ensure / python tracebacks ==="
$bad = @($L | Where-Object { $_ -match 'LogPython: Error|Traceback|ensureAlways|ensure condition failed|LogPhysics: Error|LogGarbage: Error' })
if ($bad.Count -eq 0) { Write-Output "  (none)" } else { $bad | Select-Object -First 40 | ForEach-Object { "  $_" } }