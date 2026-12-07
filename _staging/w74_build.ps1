# w74_build.ps1 -- editor-target-only build for iterating on the movement fix.
# The full three-target build is w63_build_all.ps1 and runs once the code is final; this one exists
# so a compile error is found in ~90 s instead of after three links.
# No UnrealEditor may be running (Live Coding mutex); -WaitMutex is passed anyway per the standing rule.
$ErrorActionPreference = 'Stop'
$build = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat'
& $build GrandpaNightEditor Win64 Development -Project=E:\GNight\NightWithGrandpa.uproject -WaitMutex -2022 *> E:\GNight\_staging\w74_build.log
"EXIT=$LASTEXITCODE"
Select-String -Path E:\GNight\_staging\w74_build.log -Pattern 'Result: Succeeded|Result: Failed|error C|error LNK|warning C' |
    ForEach-Object { $_.Line.Trim() } | Select-Object -First 30
