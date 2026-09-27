$ErrorActionPreference = 'Stop'
$existing = Get-Item 'C:\Program Files\LLVM' -ErrorAction SilentlyContinue
if ($existing) {
    Write-Output ("EXISTS: " + $existing.Target)
} else {
    try {
        New-Item -ItemType Junction -Path 'C:\Program Files\LLVM' -Target 'E:\!projects\clang' | Out-Null
        Write-Output ("CREATED: " + (Get-Item 'C:\Program Files\LLVM').Target)
    } catch {
        Write-Output ("FAILED: " + $_.Exception.Message)
    }
}
