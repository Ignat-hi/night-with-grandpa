@echo off
REM Stage the already-cooked Development data with paks.
REM The NO_PROXY entry for ::1 is load-bearing: HTTP_PROXY is set to 127.0.0.1:4444 on this
REM machine and NO_PROXY only lists 127.0.0.1,localhost, so UAT's HttpClient sends the Zen
REM health probe for http://[::1]:8558/health/ready through the proxy and reports the server
REM as "not ready" forever. With ::1 in NO_PROXY the same probe answers 200 OK!.
set NO_PROXY=127.0.0.1,localhost,::1,[::1]
set HTTP_PROXY=
call "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project=E:\GNight\NightWithGrandpa.uproject -noP4 -platform=Win64 -clientconfig=Development -skipbuild -skipcook -stage -pak -archive -archivedirectory=E:\GNight\_ship\Beta0DevLoose -map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight+/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn -unattended -utf8output -nocompileeditor > E:\GNight\_staging\w45_stage_devpak4.log 2>&1
