@echo off
REM Drive the UNFIXED Development archive through the packaged gate and keep its
REM engine log, so the cutscene/voice/subtitle failure is observed in a packaged
REM process rather than inferred from the pak listing.
REM
REM powershell.exe (5.1), NOT pwsh: the probe's Add-Type needs System.Drawing,
REM which .NET 10 refuses (CS1069 System.Drawing.Common).
set NO_PROXY=127.0.0.1,localhost,::1,[::1]
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "E:\GNight\_staging\w45_beta_probe.ps1" -Exe "E:\GNight\_ship\Beta0DevLoose\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe" -Tag devpre -SkipPauseTest -NightSeconds 25 -AbsLog "E:\GNight\_staging\w45_devpre_fix.log" > "E:\GNight\_staging\w45_devpre_out.txt" 2>&1
