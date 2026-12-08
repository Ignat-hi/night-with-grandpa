# Sabotage-batch rebuild launcher for the w17 merged lane.
#
# WHY THIS EXISTS AND WHY IT IS NOT build-msvc.ps1
# ------------------------------------------------
# The gate build (.buildfix/build-msvc.ps1) runs clang-tidy FIRST. A sabotage edit is
# deliberately broken product code (dead branches, inverted returns, deleted guards), so the
# lint gate can block the very build the sabotage needs -- and -SkipLint is forbidden in this
# lane. A sabotage rebuild is not a code-quality gate; it is "compile the mutated tree and run
# the named test". This script therefore invokes the SAME UBT command build-msvc.ps1 uses
# (its last line, verbatim), with no lint step.
#
# The green builds still go through build-msvc.ps1; this script is only ever used between a
# verified snapshot and its byte-identical restore.
& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
exit $LASTEXITCODE
