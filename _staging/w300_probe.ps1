# w300_probe.ps1 -- run a read-only python probe in the editor and wait for its json.
# Same recipe as w300_material.ps1 (kill -> disable the autosave restore -> -ExecCmds py ->
# poll the json -> kill), because that sequence is the one measured to work on this build.
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [Parameter(Mandatory = $true)][string]$Json,
    [Parameter(Mandatory = $true)][string]$Log,
    [int]$TimeoutSeconds = 600
)
$ErrorActionPreference = 'Continue'

if (Test-Path $Json) { Remove-Item $Json -Force }

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

if (Test-Path $Log) { Remove-Item $Log -Force }

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  ("-ExecCmds=`"py {0}`"" -f $Script), `
                  "-abslog=$Log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    if (Test-Path $Json) {
        Start-Sleep -Seconds 8
        break
    }
}
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
if (Test-Path $Json) { Write-Output ("json: {0}" -f $Json) } else { Write-Output "NO JSON WRITTEN" }
