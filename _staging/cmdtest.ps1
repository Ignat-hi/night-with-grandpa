# cmdtest.ps1 — does the editor core work at all? Run a trivial commandlet.
$ErrorActionPreference = 'Continue'

Write-Output "=== killing editor ==="
Get-Process UnrealEditor,LiveCodingConsole -EA SilentlyContinue | ForEach-Object {
  Write-Output ("  kill " + $_.Name + " " + $_.Id); Stop-Process -Id $_.Id -Force -EA SilentlyContinue
}
Start-Sleep 3

Write-Output "=== run ResavePackages -help equivalent: list automation via commandlet ==="
$exe = "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
Write-Output ("  UnrealEditor-Cmd exists: {0}" -f (Test-Path $exe))

$sw = [Diagnostics.Stopwatch]::StartNew()
$out = & $exe "E:\GNight\NightWithGrandpa.uproject" -run=DerivedDataCache -fill -help 2>&1 | Select-Object -First 25
$sw.Stop()
Write-Output ("  exit={0} elapsed={1}s" -f $LASTEXITCODE, [math]::Round($sw.Elapsed.TotalSeconds,1))
$out | ForEach-Object { Write-Output ("  " + $_) }
