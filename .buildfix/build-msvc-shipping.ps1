$ErrorActionPreference = 'Continue'
# Shipping build. Mirrors .buildfix\build-msvc.ps1 exactly - same Build.bat, same
# -2022 toolchain selector, same -WaitMutex - and differs ONLY in the target.
#
# Why this file exists rather than a hand-typed UBT line: AGENTS.md 2.3 forbids
# hand-rolling a UBT invocation, and the rule exists because a hand-typed one
# silently drops a flag. The prior receipt (_staging\build_shipping_final.log:2)
# proves the exact argument list that produced a green Shipping link, so that is
# what is reproduced here verbatim:
#     Build.bat GrandpaNight Win64 Shipping -Project=... -WaitMutex -2022
#
# KILL THE EDITOR FIRST. A live UnrealEditor.exe holds the Live Coding mutex and
# UBT then fails in under a second with "Unable to build while Live Coding is
# active", Failed (OtherCompilationError), and ZERO compile errors.
$ErrorActionPreference = 'Continue'
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat" GrandpaNight Win64 Shipping "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
exit $LASTEXITCODE