# run_pie.ps1 -- boot the editor, run one PIE script, wait for its JSON, kill the editor.
#   -Script w218_baseline          (name under _staging, .py, writes _staging/<name>.json)
#   -TimeoutSec 600
# Prints the phase, the errors array and any "SAMPLE"/"MEASURE" lines the script logged.
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [int]$TimeoutSec = 900,
    [switch]$KeepEditor
)
$ErrorActionPreference = 'Stop'
$root = 'E:\GNight'
$json = Join-Path $root "_staging\$Script.json"
$log = Join-Path $root "_staging\$Script.log"
$editor = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Remove-Item $json, $log -ErrorAction SilentlyContinue

# The editor's autosave restore dialog steals the first ticks and has wedged scripted boots before.
$p = Join-Path $root 'Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

Start-Process -FilePath $editor -ArgumentList `
    "`"$root\NightWithGrandpa.uproject`"", '-nosplash', `
    "-ExecCmds=`"py $root/_staging/$Script.py`"", "-abslog=$log" -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds($TimeoutSec)
$phase = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 8
    if (Test-Path $json) {
        try { $phase = (Get-Content $json -Raw | ConvertFrom-Json).phase } catch { $phase = 'unreadable' }
        if ($phase -in @('done', 'failed')) { break }
    }
}

if (Test-Path $json) {
    $j = Get-Content $json -Raw | ConvertFrom-Json
    "phase=$($j.phase)"
    if ($j.PSObject.Properties.Name -contains 'wait_for_cloth_applied_via') {
        "wait_for_cloth=$($j.wait_for_cloth_applied_via) readback=$($j.wait_for_cloth_readback)"
    }
    "errors: $(@($j.errors) -join ' || ')"
    foreach ($s in @($j.samples)) {
        "=== $($s.tag) frames=$($s.frames) threat=$($s.threat_loc | ConvertTo-Json -Compress)"
        if ($s.span) { ($s.span -split "`n") | ForEach-Object { "   $_" } }
    }
} else {
    "NO JSON -- the script never wrote $json"
}

if (-not $KeepEditor) {
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
}
