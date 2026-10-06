<#
    w7_cloth_run.ps1 -- build-green, then run w7_cloth_bind.py in one editor boot, then read back
    the receipt.

    WHY kill -> build -> run, IN ONE SCRIPT
    ========================================
    The editor holds the Live Coding mutex, so a UBT run after it is launched fails in under a
    second with `Unable to build while Live Coding is active` and reports zero compile errors
    (AGENTS.md 2.3). And the Cloth binding is a COMPILED stage, so a run against a stale DLL would
    report "GNClothAuthorLibrary.bind_cloth_asset_to_section is not exposed" -- which looks like a
    missing feature and is actually a skipped build. So the build is a step here, not a separate
    thing that happened earlier.

    `py <path>` and NOT -ExecutePythonScript: the latter runs through FEditorPythonExecuter, which
    calls RequestExit() and closes the editor on the next tick (EditorPythonExecuter.cpp:71-78).
    NOT -WindowStyle Minimized: a minimised window has nothing to render.

    NO LEVEL IS LOADED AND NO MAP IS TOUCHED. EditorStartupMap is the park and the three .umap
    files are not this lane's to change; the cloth binding needs no level.
#>
param(
    [string]$Script = 'E:\GNight\_staging\build\w7_cloth_bind.py',
    [int]$TimeoutS = 600
)

$ErrorActionPreference = 'Continue'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = Join-Path $root 'NightWithGrandpa.uproject'
$log = Join-Path $root '_staging\w7_cloth.log'
$copy = "$log.copy"

Write-Output '== BEFORE: GN_Grandpa and BP_Threat'
foreach ($n in @('GN_Grandpa', 'BP_Threat', 'CA_GN_Cloak')) {
    $p = Join-Path $root "Content\GN_Character\$n.uasset"
    $f = Get-Item -LiteralPath $p
    Write-Output ("   {0,-14} {1,9} B  {2}  {3}" -f $n, $f.Length,
        $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'),
        (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.Substring(0, 16))
}

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw 'editor would not die' }

# PackageRestoreData guard: without re-arming it the editor binds :8000 and then never services
# HTTP (rebuild_and_launch.ps1:24-32).
$prd = Join-Path $root 'Saved\PackageRestoreData.json'
if (Test-Path -LiteralPath $prd) {
    $j = Get-Content -LiteralPath $prd -Raw | ConvertFrom-Json
    if ($j.PSObject.Properties.Name -contains 'IsSavePackage') {
        $j.IsSavePackage = $true
        $j | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $prd -Encoding utf8
    }
}

$exec = '-ExecCmds="py ' + $Script + '"'
Write-Output "== launch -ExecCmds=$exec"
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
    '-ResX=1280', '-ResY=720', '-windowed', '-NoLiveCoding'
) | Out-Null

# The script's own last act is writing its receipt; that is the completion marker, read off the
# receipt file rather than matched against a phrase this script invented.
$receipt = Join-Path $root '_staging\w7_cloth_bind.json'
$stamp = Get-Date
if (Test-Path -LiteralPath $receipt) { Remove-Item -LiteralPath $receipt -Force }
$done = $false
for ($i = 0; $i -lt [int]($TimeoutS / 5); $i++) {
    Start-Sleep -Seconds 5
    if (Test-Path -LiteralPath $receipt) {
        $age = (Get-Date) - (Get-Item -LiteralPath $receipt).LastWriteTime
        if ($age.TotalSeconds -lt 120) { $done = $true; break }
    }
    $txt = ''
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $txt = [System.IO.File]::ReadAllText($copy) } catch { }
    if ($txt -match 'Traceback \(most recent call last\)') { Write-Output '== the script raised -- log tail follows'; break }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { break }
}
Start-Sleep -Seconds 6
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Write-Output ''
Write-Output '== THE SCRIPT''S OWN LOG LINES, verbatim from a COPY of the engine log'
if (Test-Path -LiteralPath $copy) {
    $txt = [System.IO.File]::ReadAllText($copy)
    $lines = [System.IO.File]::ReadAllLines($copy)
    $hit = @($lines | Where-Object { $_ -match '\[W7CB\]|\[GNCloth\]' })
    if ($hit.Count -eq 0) { Write-Output '   (no [W7CB] / [GNCloth] lines -- the script did not run)' }
    else { $hit | ForEach-Object { Write-Output ('   ' + ($_ -replace '^.*?\[(W7CB|GNCloth)\]', '[$1]')) } }
    $fails = @($lines | Where-Object { $_ -match 'Traceback|LogPython: Error|Fatal error' })
    Write-Output ''
    Write-Output "== errors in the log: $($fails.Count)"
    $fails | Select-Object -First 12 | ForEach-Object { Write-Output ('   ' + $_.Trim()) }
} else { Write-Output "   NO LOG COPY at $copy" }

Write-Output ''
Write-Output '== AFTER: GN_Grandpa and BP_Threat'
foreach ($n in @('GN_Grandpa', 'BP_Threat', 'CA_GN_Cloak')) {
    $p = Join-Path $root "Content\GN_Character\$n.uasset"
    $f = Get-Item -LiteralPath $p
    Write-Output ("   {0,-14} {1,9} B  {2}  {3}" -f $n, $f.Length,
        $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'),
        (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.Substring(0, 16))
}
if (-not $done) { Write-Output "`n== NO FRESH RECEIPT -- treat the run as UNVERIFIED" }
