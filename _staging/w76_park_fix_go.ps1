# w76_park_fix_go.ps1 -- run w76_park_fix.py inside the editor, then CHECK THE DISK.
#
# ORDER MATTERS. A live UnrealEditor holds the Live Coding mutex, so it is killed
# first and the kill is verified before the launch.  PackageRestoreData.json is
# re-armed because the editor's restore dialog otherwise blocks the script run.
#
# WHY THE DISK CHECK: `EditorAssetLibrary.save_loaded_asset` returned True on the
# previous run and wrote nothing -- the .umap came back byte-identical.  A save is
# not a save until the file's size or mtime changes, so that is the gate here.
$ErrorActionPreference = "Continue"

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Process NightWithGrandpa -ErrorAction SilentlyContinue | Stop-Process -Force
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

foreach ($f in "E:\GNight\_staging\w76_park_fix.json", "E:\GNight\_staging\w76_park_fix.log") {
    if (Test-Path $f) { Remove-Item $f -Force }
}

$umap = "E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
$before = Get-Item $umap
Write-Output ("umap_before size={0} mtime={1}" -f $before.Length, $before.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'))

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=E:\GNight\_staging\w76_park_fix.log",
    "-ExecutePythonScript=E:\GNight\_staging\w76_park_fix.py",
    "-unattended", "-nosplash",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched w76_park_fix"

# The script writes its JSON when it finishes (before it quits the editor).
$deadline = (Get-Date).AddSeconds(240)
while ((Get-Date) -lt $deadline -and -not (Test-Path "E:\GNight\_staging\w76_park_fix.json")) {
    Start-Sleep -Seconds 3
}

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (-not (Test-Path "E:\GNight\_staging\w76_park_fix.json")) {
    Write-Output "RESULT: NO JSON -- the script did not run"
    Get-Content "E:\GNight\_staging\w76_park_fix.log" -Tail 20
    exit 4
}

$after = Get-Item $umap
Write-Output ("umap_after  size={0} mtime={1}" -f $after.Length, $after.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'))
if ($after.Length -eq $before.Length -and $after.LastWriteTime -eq $before.LastWriteTime) {
    Write-Output "RESULT: DISK UNCHANGED -- the level was NOT saved"
    exit 5
}
Write-Output "RESULT: DISK CHANGED -- the level was written"
exit 0
