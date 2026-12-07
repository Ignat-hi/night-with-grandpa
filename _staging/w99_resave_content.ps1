# w99 migration lane: resave every /Game package under UE 5.9 so 5.8-authored
# assets and maps are upgraded and serialized by the new editor.
#
# Invocation follows _staging\run_suite.ps1:482-522 (the project's established
# UnrealEditor-Cmd pattern) and AGENTS.md 2.3's kill -> run order.
# -run=ResavePackages with no explicit PACKAGE/PACKAGEFOLDER/MAP switch scans
# the asset registry for every .uasset and .umap under the project (measured in
# ContentCommandlets.cpp:328-345) and, by default, saves each package it loads
# (ContentCommandlets.cpp:863 "the default behavior is to ALWAYS save the package").
#
# Bound: 2 hours. The engine holds -abslog open until fully dead, so the log is
# read only after WaitForExit.
param(
  [int] $TimeoutMinutes = 120
)
$ErrorActionPreference = 'Continue'
$exe  = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
$log  = 'E:\GNight\_staging\w99_resave_all.log'

if (-not (Test-Path $exe)) {
  Write-Output "FATAL: no UnrealEditor-Cmd at $exe"
  exit 2
}

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

# ⛔ SCOPED TO THE PROJECT. Without -PACKAGEFOLDER the commandlet scans the WHOLE
# asset registry and resaves ENGINE plugin content too. Measured on attempt 2
# (2026-12-06): 5 419 packages saved of which only 4 were project content, then it
# crashed on nDisplay content. The project has ~651 packages; never scan the engine.
$argList = @(
  "`"$proj`"",
  '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding', '-nullrhi',
  '-run=ResavePackages',
  '-PACKAGEFOLDER=E:\GNight\Content',
  "-abslog=`"$log`""
)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
$exited = $p.WaitForExit($TimeoutMinutes * 60 * 1000)
$sw.Stop()

if (-not $exited) {
  Write-Output ("RESAVE_TIMEOUT after {0:n1} min; killing" -f $sw.Elapsed.TotalMinutes)
  try { $p.Kill(); $p.WaitForExit(30000) } catch {}
  exit 124
}

Write-Output ("RESAVE_EXIT={0}  elapsed_min={1:n1}" -f $p.ExitCode, $sw.Elapsed.TotalMinutes)
if (Test-Path $log) {
  $saved  = (Select-String -LiteralPath $log -Pattern 'Correctly saved' -SimpleMatch).Count
  $resave = (Select-String -LiteralPath $log -Pattern 'Resaving package' -SimpleMatch).Count
  $loads  = (Select-String -LiteralPath $log -Pattern 'LogContentCommandlet: Display: Loading' -SimpleMatch).Count
  $errs   = (Select-String -LiteralPath $log -Pattern 'Critical error' -SimpleMatch).Count
  Write-Output ("RESAVE_LOG loading={0} resaving={1} saved={2} critical_errors={3}" -f $loads, $resave, $saved, $errs)
}
