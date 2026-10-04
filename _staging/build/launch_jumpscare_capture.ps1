# Detached jumpscare-framing capture launcher.
#
# WHY A FILE AND NOT AN INLINE COMMAND. Launching the editor from the tool's own shell ties
# the editor's lifetime to that shell's stdout pipe, and the pipe holder kills the editor
# mid-run (observed twice: "ChildProcess.kill ... pwsh.exe"). Start-Process with the work in
# this file detaches cleanly.
#
# The editor is NOT killed at the end on purpose. The capture script does not call quit, so the
# process lingers with a PIE session in it; leaving it for the caller to stop keeps this script
# from racing a save. Nothing is written to disk by the capture -- the runtime mesh override is
# a measurement, and no package is saved.
param(
    [Parameter(Mandatory = $true)][string] $Prefix,
    [Parameter(Mandatory = $true)][string] $Result,
    [string] $ForceMesh = "",
    [int]    $CamCm = 55,
    [string] $Az = "0",
    [int]    $WaitSeconds = 600
)

$ErrorActionPreference = 'Continue'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# Not optional: with RestoreEnabled true the editor restores packages on the game thread, never
# enters FEngineLoop::Tick, and binds :8000 without ever servicing HTTP -- which looks exactly
# like "MCP is down" and makes every capture time out.
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output 'restore guard armed'
}

if (Test-Path $Result) { Remove-Item -LiteralPath $Result -Force }

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $exe
$psi.Arguments = 'E:\GNight\NightWithGrandpa.uproject -ModelContextProtocolStartServer ' +
                 '-ModelContextProtocolPort=8000 ' +
                 '-ExecutePythonScript=E:/GNight/_staging/build/face_yaw_pie_capture.py -log'
$psi.UseShellExecute = $false
$psi.EnvironmentVariables['GN_PIE_CAM_CM'] = "$CamCm"
$psi.EnvironmentVariables['GN_PIE_AZ'] = $Az
$psi.EnvironmentVariables['GN_PIE_PREFIX'] = $Prefix
$psi.EnvironmentVariables['GN_PIE_RESULT'] = $Result
if ($ForceMesh -ne '') { $psi.EnvironmentVariables['GN_FORCE_MESH'] = $ForceMesh }

$proc = [System.Diagnostics.Process]::Start($psi)
Write-Output "launched PID=$($proc.Id)  prefix=$Prefix  cam=${CamCm}cm  az=$Az  force=$ForceMesh"

$deadline = (Get-Date).AddSeconds($WaitSeconds)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    if (Test-Path $Result) {
        Write-Output "RESULT WRITTEN after $([int]((Get-Date) - $proc.StartTime).TotalSeconds)s"
        exit 0
    }
    if ($proc.HasExited) {
        Write-Output "editor exited early, code $($proc.ExitCode); no result"
        exit 1
    }
}
Write-Output "TIMEOUT after ${WaitSeconds}s with no result"
exit 2
