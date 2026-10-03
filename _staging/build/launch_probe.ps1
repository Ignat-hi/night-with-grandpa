# Launch the editor once for a read-only probe script and summarise the receipt.
# Modelled on launch_py_once.ps1, with two changes:
#   1. it requires "done": true on the receipt, because existence alone fired on a partial write
#      once already (launch_eyes_flicker_e4_pie.ps1:50-67 records that lesson);
#   2. it prints a SUMMARY, not the whole receipt -- these receipts carry a transcript and a full
#      expression census, and dumping one into the console costs more than it teaches.
#
# No build step: this lane changes no Source/ file, and UBT refuses to run while an editor is live
# anyway (AGENTS.md 2.3).  The build leg is empty by design.
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [Parameter(Mandatory = $true)][string]$Receipt,
    [int]$TimeoutSeconds = 900,
    [switch]$NoMcp
)

$ErrorActionPreference = 'Continue'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# NOT optional: with RestoreEnabled true the editor restores packages on the game thread, never
# enters FEngineLoop::Tick, and the run never completes while the port still looks healthy.
Write-Output "=== pre-arm RestoreEnabled=false ==="
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed"
} else {
    Write-Output "no PackageRestoreData.json present; nothing to arm"
}

if (Test-Path $Receipt) {
    $bak = "$Receipt.prev_$(Get-Date -Format yyyyMMdd_HHmmss)"
    Move-Item -LiteralPath $Receipt -Destination $bak
    Write-Output "previous receipt -> $bak"
}

Write-Output "=== launch: $Script ==="
$started = Get-Date
$argl = @("`"E:\GNight\NightWithGrandpa.uproject`"")
if (-not $NoMcp) { $argl += @("-ModelContextProtocolStartServer", "-ModelContextProtocolPort=8000") }
$argl += "-ExecutePythonScript=$Script"
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList $argl -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    if (Test-Path $Receipt) {
        $age = ((Get-Date) - (Get-Item $Receipt).LastWriteTime).TotalSeconds
        if ($age -lt 90) {
            $ok = $false
            try { $ok = [bool]((Get-Content -LiteralPath $Receipt -Raw | ConvertFrom-Json).done) } catch { $ok = $false }
            if ($ok) { Write-Output "RECEIPT WRITTEN AND MARKED done (age ${age}s)"; $done = $true; break }
            Write-Output "receipt young (age ${age}s) but not done -- still running"
        }
    }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output "editor exited; receipt present=$(Test-Path $Receipt)"; break
    }
    Write-Output ("t={0}s waiting" -f [int]((Get-Date) - $started).TotalSeconds)
}

Write-Output "=== stopping editor so the next process reads assets cold ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8

Write-Output "=== done=$done after $([int]((Get-Date) - $started).TotalSeconds)s ==="
if (Test-Path $Receipt) {
    $j = Get-Content -LiteralPath $Receipt -Raw | ConvertFrom-Json
    Write-Output "  done=$($j.done)  failures=$(@($j.failures).Count)  warnings=$(@($j.warnings).Count)"
    foreach ($f in @($j.failures)) { Write-Output "  FAILURE: $f" }
    foreach ($w in @($j.warnings)) { Write-Output "  WARN: $w" }
    Write-Output "  transcript lines: $(@($j.transcript).Count)"
} else { Write-Output "NO RECEIPT" }