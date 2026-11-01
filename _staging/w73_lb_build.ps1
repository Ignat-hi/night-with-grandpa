# w73_lb_build.ps1 -- editor-target-only build for the load-bearing check.
# Deliberately NOT w63_build_all.ps1: this build is expected to be thrown away (the product call is
# temporarily reverted), and the archive refresh afterwards must come from w63_build_all.ps1.
# No UnrealEditor is running at this point (the suite runs are done), so the Live Coding mutex is
# free; -WaitMutex is still passed because that is cheap and it is the standing rule.
$ErrorActionPreference = 'Stop'
$build = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat'
& $build GrandpaNightEditor Win64 Development -Project=E:\GNight\NightWithGrandpa.uproject -WaitMutex -2022 *> E:\GNight\_staging\w73_lb_build.log
"EXIT=$LASTEXITCODE"
Select-String -Path E:\GNight\_staging\w73_lb_build.log -Pattern 'Result: Succeeded|Result: Failed|error C|error LNK' |
    ForEach-Object { $_.Line.Trim() }
