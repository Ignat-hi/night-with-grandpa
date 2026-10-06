$ErrorActionPreference = "Continue"
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 10
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "restore guard armed"
}
Write-Output "starting regression"
$exe = "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
if (-not (Test-Path $exe)) { $exe = "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" }
Write-Output "exe = $exe"
$arg = 'E:\GNight\NightWithGrandpa.uproject -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi -log -abslog=E:\GNight\_staging\homecol_regression.log'
$p2 = Start-Process -FilePath $exe -ArgumentList $arg -PassThru -WindowStyle Hidden
Write-Output "pid=$($p2.Id)"
$p2 | Wait-Process -Timeout 3000 -ErrorAction SilentlyContinue
Write-Output "exited=$($p2.HasExited) code=$(if($p2.HasExited){$p2.ExitCode}else{'still running'})"
