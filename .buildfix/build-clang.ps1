$ErrorActionPreference = 'Continue'
# Expose clang 23 to UBT (junction to C:\Program Files\LLVM was denied; env var is the documented route)
$env:LLVM_PATH = 'E:\!projects\clang'
Write-Output ("LLVM_PATH=" + $env:LLVM_PATH)
& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -Compiler=Clang
exit $LASTEXITCODE
