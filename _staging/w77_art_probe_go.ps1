# w77_art_probe_go.ps1 -- run the READ-ONLY park art probe and prove it changed nothing.
#
# The probe answers "which actor is the teal surface in the first frame" and "what does
# the gate->plaza corridor pass through". It never saves, so the disk gate here is the
# opposite of the bake's: the .umap must be BYTE-IDENTICAL afterwards. If it moved, the
# run was not read-only and its JSON must not be trusted.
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

$json = "E:\GNight\_staging\w77_art_probe.json"
$log  = "E:\GNight\_staging\w77_art_probe.log"
foreach ($f in @($json, $log)) { if (Test-Path $f) { Remove-Item $f -Force } }

$umap = "E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
$before = Get-Item $umap
$hash_before = (Get-FileHash $umap -Algorithm SHA256).Hash
Write-Output ("umap_before size={0} mtime={1} sha={2}" -f $before.Length, $before.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'), $hash_before.Substring(0,16))

Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList @("`"E:\GNight\NightWithGrandpa.uproject`"", "-log",
    "-abslog=$log",
    "-ExecutePythonScript=E:\GNight\_staging\w77_art_probe.py",
    "-nosplash",
    "-ResX=1280", "-ResY=720", "-windowed")
Write-Output "launched w77_art_probe"

$deadline = (Get-Date).AddSeconds(300)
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
Start-Sleep -Seconds 5
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (-not (Test-Path $json)) {
    Write-Output "RESULT: NO JSON -- the probe did not finish"
    if (Test-Path $log) { Get-Content $log -Tail 25 }
    exit 4
}
if (-not $verdict) {
    Write-Output "RESULT: NO VERDICT within the deadline"
    if (Test-Path $log) { Get-Content $log -Tail 25 }
    exit 6
}

$after = Get-Item $umap
$hash_after = (Get-FileHash $umap -Algorithm SHA256).Hash
Write-Output ("VERDICT: {0}" -f $verdict)
Write-Output ("umap_after  size={0} mtime={1} sha={2}" -f $after.Length, $after.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'), $hash_after.Substring(0,16))
if ($hash_after -ne $hash_before) {
    Write-Output "RESULT: DISK CHANGED -- the probe was not read-only"
    exit 5
}
Write-Output "RESULT: DISK UNCHANGED -- read-only confirmed"
exit 0
