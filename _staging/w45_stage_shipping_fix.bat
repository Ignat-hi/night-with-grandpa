@echo off
REM Rebuild the SHIPPING beta after Config\DefaultGame.ini learned which assets and
REM which loose audio folders the runtime actually reads.
REM
REM Two environment variables are load-bearing on this machine:
REM   NO_PROXY must contain ::1, because UAT's Zen readiness probe is
REM     GET http://[::1]:8558/health/ready (ZenUtils.cs:302) and HTTP_PROXY points
REM     at 127.0.0.1:4444 with NO_PROXY=127.0.0.1,localhost. The probe then goes
REM     through the proxy, fails, and IoStore staging reports "ZenServer not ready"
REM     three times and dies - with a healthy server listening.
REM   HTTP_PROXY is cleared for the same reason.
set NO_PROXY=127.0.0.1,localhost,::1,[::1]
set HTTP_PROXY=
call "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project=E:\GNight\NightWithGrandpa.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory=E:\GNight\_ship\Beta0 -map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight+/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn -unattended -utf8output -nocompileeditor > E:\GNight\_staging\w45_buildcookrun_beta0h2.log 2>&1
