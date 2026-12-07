# w76_nav_rebuild_go.ps1 -- bake the park's navmesh in the editor, then CHECK THE DISK.
#
# The gate is the .umap on disk GROWING.  The previous save shrank it by 77 559 B
# (669 675 -> 592 116) because it ran before the load-time bake finished, and a
# packaged build cannot re-bake Recast, so the shipped park had no navmesh and said
# so on screen.  A save is not a save until the file's size or mtime changes, and a
# NAVMESH bake is not a bake until the package carries the tiles.
$ErrorActionPreference = "Continue"

Get-Process UnrealEditor, GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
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

foreach ($f in "E:\GNight\_staging\w76_nav_rebuild.json") {
    if (Test-Path $f) { Remove-Item $f -Force }
}

$umap = "E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
$before = Get-Item $umap
Write-Output ("umap_before size={0} mtime={1}" -f $before.Length, $before.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'))

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=E:\GNight\_staging\w76_nav_rebuild.log",
    "-ExecutePythonScript=E:\GNight\_staging\w76_nav_rebuild.py",
    "-nosplash",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched w76_nav_rebuild"

$json = "E:\GNight\_staging\w76_nav_rebuild.json"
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

# grace for the save to flush, then stop the editor
Start-Sleep -Seconds 6
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (-not (Test-Path $json)) {
    Write-Output "RESULT: NO JSON -- the script did not finish"
    Get-Content "E:\GNight\_staging\w76_nav_rebuild.log" -Tail 25
    exit 4
}
if (-not $verdict) {
    Write-Output "RESULT: NO VERDICT within the deadline -- the bake never answered"
    Get-Content "E:\GNight\_staging\w76_nav_rebuild.log" -Tail 25
    exit 6
}

$j = Get-Content "E:\GNight\_staging\w76_nav_rebuild.json" -Raw | ConvertFrom-Json
Write-Output ("VERDICT: {0}" -f $j.verdict)
if ($null -ne $j.hits_after) { Write-Output ("hits_after={0}  waited_ticks={1}" -f $j.hits_after, $j.waited_ticks) }
Write-Output ("save_routes: {0}" -f ($j.save_routes | ConvertTo-Json -Compress))

$after = Get-Item $umap
Write-Output ("umap_after  size={0} mtime={1}" -f $after.Length, $after.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'))
if ($after.Length -le $before.Length) {
    Write-Output ("RESULT: DISK DID NOT GROW ({0} -> {1}) -- the nav tiles are still not in the package" -f $before.Length, $after.Length)
    exit 5
}
Write-Output ("RESULT: DISK GREW by {0} B -- tiles written" -f ($after.Length - $before.Length))
exit 0
