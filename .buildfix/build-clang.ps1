$ErrorActionPreference = 'Continue'
# Expose clang 23 to UBT (junction to C:\Program Files\LLVM was denied; env var is the documented route)
$env:LLVM_PATH = 'E:\!projects\clang'
Write-Output ("LLVM_PATH=" + $env:LLVM_PATH)
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -Compiler=Clang
exit $LASTEXITCODE
