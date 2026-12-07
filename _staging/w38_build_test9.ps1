# W38 lane: kill editors -> build -> run Test 9 alone headless -> report the verdict.
# Test-only change (GNClothAssetTests.cpp diagnostics + still-600 pass).
# Quoting: -ExecCmds MUST be one argv element carrying its OWN quotes.
# Copied verbatim from _staging\run_suite.ps1:513/521/522 -- do not "simplify".
$ErrorActionPreference = 'Continue'
$log = 'E:\GNight\_staging\testrun_w38_cloth9.log'

Write-Output "=== stop editors ==="
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

Write-Output "=== build ==="
Push-Location E:\GNight
$out = & "E:\GNight\.buildfix\build-msvc.ps1" 2>&1
Pop-Location
$out | Select-String -Pattern 'error|Result:|Total execution' | Select-Object -Last 8

$dll = "E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll"
if (Test-Path $dll) {
    $f = Get-Item $dll
    Write-Output ("DLL {0} bytes  {1}" -f $f.Length, $f.LastWriteTime)
}

Write-Output "=== run Test 9 (nullrhi) ==="
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
$exe = "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$proj = "E:\GNight\NightWithGrandpa.uproject"
$exec = '-ExecCmds="Automation RunTests GrandpaNight.Cloth.SimStaysFiniteAndBounded; Quit"'
$argList = @(
    "`"$proj`"",
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding', '-nullrhi',
    $exec,
    "-abslog=`"$log`""
)
Write-Output ("    filter AS THE ENGINE WILL SEE IT: {0}" -f $exec)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
if (-not $p.WaitForExit(600000)) {
    Write-Output "TEST TIMEOUT - killing"
    try { $p.Kill(); $p.WaitForExit(30000) } catch { }
}
$sw.Stop()
Write-Output ("test-exit={0} elapsed={1:N1}s" -f $p.ExitCode, $sw.Elapsed.TotalSeconds)

# The engine holds -abslog open until fully dead: copy first, then read the copy.
$copy = "$log.copy"
for ($i = 0; $i -lt 30; $i++) {
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; break }
    catch { Start-Sleep -Seconds 1 }
}
if (Test-Path $copy) {
    Select-String -Path $copy -Pattern 'automation tests based|Test Completed|Result=|engstep2|enginestep|tickonly|span sample|pin seats|authored pins rel|worst box|worst still|worst walk|sim samples|frozen |follow:|dt-sweep|still600|rawall|composed:|refbone scale gate|span diagnostic' | ForEach-Object { $_.Line }
} else {
    Write-Output "no log copy available"
}
