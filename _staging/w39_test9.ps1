# W39 lane: run Test 9 alone, correctly quoted (trap 5b), in a fresh process.
# Quoting copied verbatim from _staging\run_suite.ps1:513/521/522 -- the quotes
# inside the single-quoted element are load-bearing.
$ErrorActionPreference = 'Continue'
$log = 'E:\GNight\_staging\testrun_w39_cloth9.log'
$exe = "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$proj = "E:\GNight\NightWithGrandpa.uproject"

Write-Output "=== stop editors ==="
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5

if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

$exec = '-ExecCmds="Automation RunTests GrandpaNight.Cloth.SimStaysFiniteAndBounded; Quit"'
$argList = @(
    "`"$proj`"",
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding', '-nullrhi',
    $exec,
    "-abslog=`"$log`""
)
Write-Output "    filter AS THE ENGINE WILL SEE IT:"
Write-Output ("      {0}" -f $exec)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
if (-not $p.WaitForExit(600000)) {
    Write-Output "TEST TIMEOUT - killing"
    try { $p.Kill(); $p.WaitForExit(30000) } catch { }
}
$sw.Stop()
Write-Output ("test-exit={0} elapsed={1:N1}s" -f $p.ExitCode, $sw.Elapsed.TotalSeconds)

# Copy the log before reading: the engine holds -abslog open until fully dead.
$copy = "$log.copy"
for ($i = 0; $i -lt 30; $i++) {
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; break }
    catch { Start-Sleep -Seconds 1 }
}
if (Test-Path $copy) {
    Select-String -Path $copy -Pattern 'automation tests based|Test Completed|Result=|span sample|pin seats|authored pins rel|worst box|worst still box|worst walk box|sim samples|frozen |follow:|dt-sweep|rawall|composed:' | ForEach-Object { $_.Line }
} else {
    Write-Output "no log copy available"
}
