param(
  [Parameter(Mandatory = $true)][string] $Script,
  [int] $TimeoutSeconds = 1800,
  [string] $Tag = 'w6',
  [switch] $Rhi
)
# Run one editor-side Python script under -ExecutePythonScript= and report the [W6] lines.
# Derived from run_pyscript.ps1 (same kill-first, same bounded-retry log copy), but it
# greps [W6] instead of [GNBodies] so any lane can use it.
#
# WHY THE BOUNDED RETRY: the engine holds -abslog open until it is fully dead, so reading it
# right after exit throws "being used by another process". A swallowed throw turns every
# count into 0 from a null array - a verdict that looks like a clean run.

$ErrorActionPreference = 'Continue'
$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
$log  = "E:\GNight\_staging\w6_${Tag}.log"

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

$argl = @(
  "`"$proj`"",
  '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding'
)
if (-not $Rhi) { $argl += '-nullrhi' }
$argl += "-ExecutePythonScript=$Script"
$argl += "-abslog=`"$log`""
Write-Output "=== python: $Script ==="
Write-Output "=== log   : $log ==="
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $argl -NoNewWindow -PassThru
if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
  Write-Output "FATAL: exceeded ${TimeoutSeconds}s; killing"
  try { $p.Kill(); $p.WaitForExit(60000) } catch { }
}
$sw.Stop()
Write-Output ("elapsed {0}s exit {1}" -f [math]::Round($sw.Elapsed.TotalSeconds,1), $p.ExitCode)

$copy = "$log.copy"
$got = $false
for ($i = 0; $i - 20; $i++) {
  try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $got = $true; break }
  catch { Start-Sleep -Milliseconds 1500 }
}
if (-not $got) { Write-Output "FATAL: log stayed locked"; exit 2 }

$L = [System.IO.File]::ReadAllLines($copy)
Write-Output "log lines: $($L.Length)"
Write-Output ""
Write-Output "=== [W6] lines ==="
$w6 = @($L | Where-Object { $_ -match '\[W6\]' })
if ($w6.Count -eq 0) { Write-Output "  (NONE - the script did not report)" } else {
  $w6 | ForEach-Object { ($_ -replace '^.*\[W6\]\s*', '') }
}
Write-Output ""
Write-Output "=== errors / ensure / tracebacks ==="
$bad = @($L | Where-Object { $_ -match 'LogPython: Error|Traceback|ensureAlways|ensure condition failed|LogAudio: Error|LogSound: Error|Error:' })
if ($bad.Count -eq 0) { Write-Output "  (none)" } else { $bad | Select-Object -First 30 | ForEach-Object { "  $_" } }