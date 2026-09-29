# Kill + relaunch the editor WITHOUT a build (no source changed this wave).
# Same procedure as _staging\rebuild_and_launch.ps1, minus the UBT step, plus
# one extra: land the node-deleted BP_Threat package that the editor's own
# SavePackage produced but could not swap into place.
$ErrorActionPreference = 'Continue'

$NEW = 'E:\GNight\_staging\BP_Threat_edited_saveattempt_1600.tmp'
$TGT = 'E:\GNight\Content\GN_Character\BP_Threat.uasset'
$BAK = 'E:\GNight\_staging\BP_Threat_ORIGINAL_2609.uasset'

Write-Output '=== stopping editor (all UnrealEditor, per project script) ==='
Get-Process UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Output ("  killing PID {0}" -f $_.Id)
    Stop-Process -Id $_.Id -Force
}
Start-Sleep -Seconds 8

Write-Output '=== lock released? ==='
foreach ($p in @($TGT, 'E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap')) {
    try {
        $fs = [IO.File]::Open($p, 'Open', 'ReadWrite', 'None'); $fs.Close()
        Write-Output ("  {0} FREE" -f (Split-Path $p -Leaf))
    } catch { Write-Output ("  {0} STILL LOCKED" -f (Split-Path $p -Leaf)) }
}

if ((Test-Path $NEW) -and (Test-Path $BAK)) {
    Copy-Item $NEW $TGT -Force
    Write-Output ("=== landed edited package: {0} bytes" -f (Get-Item $TGT).Length)
    Write-Output ("    sha256 now    = {0}" -f (Get-FileHash $TGT -Algorithm SHA256).Hash)
    Write-Output ("    sha256 edited = {0}" -f (Get-FileHash $NEW -Algorithm SHA256).Hash)
    Write-Output ("    sha256 origin = {0}  (backup at {1})" -f `
            (Get-FileHash $BAK -Algorithm SHA256).Hash, $BAK)
}

Write-Output '=== pre-arm RestoreEnabled=false ==='
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output '  armed'
}

Write-Output '=== launch ==='
Start-Process -FilePath 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000' `
    -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds(300)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    try {
        $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/mcp' -Method Post `
            -Headers @{ Accept = 'application/json, text/event-stream' } `
            -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}' `
            -NoProxy -TimeoutSec 8
        if ($r.StatusCode -eq 200) { Write-Output 'MCP serving (HTTP 200)'; $ok = $true; break }
    } catch { }
}
if (-not $ok) { Write-Output 'MCP NOT serving' }
