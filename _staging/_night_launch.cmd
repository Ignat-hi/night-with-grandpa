@echo off
REM Detached launcher for the verbdriver PIE night.
REM
REM WHY WMI-PARENTED AND NOT Start-Process: a child of the calling shell dies with
REM that shell's process tree. On 2026-10-04 that killed the editor 50 s into the
REM run, which is why the first attempt produced a 3198-line log with no
REM `autoplay armed` line and no night at all - a harness failure that reads
REM exactly like "the machinery does not work". A process created through
REM Win32_Process::Create is parented by WmiPrvSE and survives.
REM
REM WHY THE STDOUT NAME IS AN ARGUMENT AND NOT A CONSTANT: the first attempt wrote
REM to a fixed night_verbs_stdout.txt that an ORPHANED run of this same script still
REM held open, so `del` failed, the redirect failed, and this launcher exited having
REM run nothing. Two attempts, two silent no-ops, both of which look like a dead
REM editor. Passed in as %1 so no two runs can ever share a file again.
set LOG=%1
if "%LOG%"=="" set LOG=E:\GNight\_staging\night_verbs_stdout.txt
pwsh -NoProfile -File E:\GNight\_staging\run_level_pie.ps1 -MapName L_ParkNight -NightSeconds 540 -CamCutCaptureSeconds 45 > "%LOG%" 2> "%LOG%.err"
echo EXITCODE=%ERRORLEVEL% >> "%LOG%"
