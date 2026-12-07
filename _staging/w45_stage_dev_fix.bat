@echo off
REM Development archive from the FIXED config. Shipping compiles logging out, so
REM this is the only build whose log can prove the content fix at runtime:
REM SkipPackage lines, cutscene PLAN + mirrored events, voice line, subtitle
REM widget, and whether the ambience beds start.
REM
REM Archives to _ship\Beta0Dev, NOT _ship\Beta0DevLoose - the loose tree is the
REM UNFIXED before-evidence and must survive for the receipt.
set NO_PROXY=127.0.0.1,localhost,::1,[::1]
set HTTP_PROXY=
call "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project=E:\GNight\NightWithGrandpa.uproject -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory=E:\GNight\_ship\Beta0Dev -map=/Game/GrandpaNight/Maps/L_ParkNight+/Game/GrandpaNight/Maps/L_FactoryNight+/Game/GrandpaNight/Maps/L_TowerNight+/Game/GrandpaNight/Maps/L_HomeDawn -unattended -utf8output -nocompileeditor > E:\GNight\_staging\w45_buildcookrun_devfix.log 2>&1
