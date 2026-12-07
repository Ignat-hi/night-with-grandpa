@echo off
REM Same packaged gate, run against the FIXED Development archive, keeping the
REM engine log. This is the run that has to show, in a packaged process's own
REM words: no SkipPackage for the cutscene / music / v43 / Idle families, a
REM cutscene PLAN with mirrored events, a voice line, and the subtitle widget.
set NO_PROXY=127.0.0.1,localhost,::1,[::1]
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "E:\GNight\_staging\w45_beta_probe.ps1" -Exe "E:\GNight\_ship\Beta0Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe" -Tag devpost -SkipPauseTest -NightSeconds 25 -AbsLog "E:\GNight\_staging\w45_devpost.log" > "E:\GNight\_staging\w45_devpost_out.txt" 2>&1
