# W17 launch: editor + MCP only. NO BUILD (HEAD a284cc8 green, Source untouched).
# Reuses the PackageRestoreData guard from rebuild_and_launch.ps1:24-32 -- without it
# the editor restores autosaves on the game thread, never ticks, binds :8000 and never
# services HTTP, so every MCP call times out.
$ErrorActionPreference = 'Continue'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

Write-Output "=== pre-arm RestoreEnabled=false ==="
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed"
} else { Write-Output "no PackageRestoreData.json (fine)" }

$dll = "E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll"
if (Test-Path $dll) {
    $f = Get-Item $dll
    Write-Output ("DLL {0} bytes  {1}" -f $f.Length, $f.LastWriteTime)
}

Write-Output "=== launch ==="
# -ExecCmds="gn.night.autoplay" makes the GameMode drive the night once a GAME world
# exists. It does NOT start PIE (measured: 400 s of "autoplay waiting for a game
# world, attempt=25200" with zero night lines) -- PIE is started over MCP by
# StartPIE with playMode=PlayMode_InViewPort, per w16_cs03_sweep.py:826-849.
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ModelContextProtocolStartServer", "-ModelContextProtocolPort=8000", `
                  "-ExecCmds=`"gn.night.autoplay`"", "-log", "-windowed", "-ResX=1280", "-ResY=720", "-NoLiveCoding" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(600)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    try {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/mcp" -Method Post `
            -Headers @{ Accept = 'application/json, text/event-stream' } `
            -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}' `
            -TimeoutSec 8 -NoProxy
        if ($r.StatusCode -eq 200) { Write-Output "MCP serving (HTTP 200)"; $ok = $true; break }
    } catch { }
}
if (-not $ok) { Write-Output "MCP NOT serving" }