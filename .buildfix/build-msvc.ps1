$ErrorActionPreference = 'Continue'
# MSVC fallback build: MSVC 14.44.35207 (not banned), bAllowLTCG=true in Target.cs -> /GL + /LTCG
# -2022 selects the Visual Studio 2022 (MSVC) compiler per UEBuildWindows.cs CommandLine("-2022")
& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
exit $LASTEXITCODE
