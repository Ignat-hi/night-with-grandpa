# w77_gate_court_go.ps1 -- open the gate court, then CHECK THE DISK.
#
# Same order and the same disk gate as the navmesh bake that fixed the 2026-11-02
# regression: the .umap must NOT come back smaller. A save that runs before the
# load-time Recast bake has finished serialises no nav tiles at all, and the packaged
# build can only report that on screen.
$ErrorActionPreference = "Continue"

Get-Process UnrealEditor, GrandpaNight -ErrorAction SilentlyContinue | ForEach-Object {
    try { $_.Kill() } catch { }
}
Start-Sleep -Seconds 6
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    Write-Output "EDITOR STILL RUNNING -- aborting"
    exit 3
}

$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$json = "E:\GNight\_staging\w77_gate_court.json"
$log  = "E:\GNight\_staging\w77_gate_court.log"
foreach ($f in @($json, $log)) { if (Test-Path $f) { Remove-Item $f -Force } }

$umap = "E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
$before = Get-Item $umap
Write-Output ("umap_before size={0} mtime={1}" -f $before.Length, $before.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'))

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=$log",
    "-ExecutePythonScript=E:\GNight\_staging\w77_gate_court.py",
    "-nosplash",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched w77_gate_court"

$deadline = (Get-Date).AddSeconds(420)
$verdict = ""
while ((Get-Date) -lt $deadline) {
    if (Test-Path $json) {
        try {
            $probe = Get-Content $json -Raw | ConvertFrom-Json
            if ($probe.verdict) { $verdict = $probe.verdict; break }
        } catch { }
    }
    Start-Sleep -Seconds 4
}
Start-Sleep -Seconds 8
Get-Process UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object {
    try { $_.Kill() } catch { }
}
Start-Sleep -Seconds 3

if (-not (Test-Path $json)) {
    Write-Output "RESULT: NO JSON -- the script did not finish"
    if (Test-Path $log) { Get-Content $log -Tail 25 }
    exit 4
}
if (-not $verdict) {
    Write-Output "RESULT: NO VERDICT within the deadline"
    if (Test-Path $log) { Get-Content $log -Tail 25 }
    exit 6
}

$j = Get-Content $json -Raw | ConvertFrom-Json
Write-Output ("VERDICT: {0}" -f $j.verdict)
Write-Output ("hits_before={0} hits_after={1}" -f $j.hits_before, $j.hits_after)
if ($null -ne $j.clearance_before) {
    Write-Output ("clearance at new spawn: before={0} cm ({1})  after={2} cm ({3})" -f `
        $j.clearance_before[0], $j.clearance_before[1], $j.clearance_after[0], $j.clearance_after[1])
}
foreach ($e in $j.edits) {
    Write-Output ("  {0,-24} {1} -> {2}" -f $e.label, ($e.before -join ','), ($e.after -join ','))
}

$after = Get-Item $umap
Write-Output ("umap_after  size={0} mtime={1}" -f $after.Length, $after.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'))
if ($after.Length -lt ($before.Length - 5000)) {
    Write-Output ("RESULT: DISK SHRANK ({0} -> {1}) -- the nav tiles are gone again" -f $before.Length, $after.Length)
    exit 5
}
Write-Output ("RESULT: DISK OK ({0} -> {1}, delta {2} B)" -f $before.Length, $after.Length, ($after.Length - $before.Length))
exit 0
