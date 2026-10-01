param(
  [Parameter(Mandatory=$true)][string]$Log,
  [int]$TimeoutSec = 420
)
# Launch the editor for ONE level's PIE proof.
#
# WHY ONE PROCESS PER LEVEL: gn.night.autoplay (GNMenuSystem.cpp:1948) arms a
# core ticker, and GNNightAutoplayTick returns FALSE on success (:1944), which
# removes the ticker. It therefore fires ONCE per process. A second PIE in the
# same process gets no dismissal, so the menu presents and PAUSES the world
# (measured: runM_levels.log:23969 "menu world paused=1" on the second Tower
# PIE, with no autoplay line, and the night clock never advanced). Hence one
# editor launch per level.
#
# PackageRestoreData guard: the editor rewrites it with "RestoreEnabled": true
# whenever a session registers autosaves; on the next boot it restores those
# packages on the game thread, never enters FEngineLoop::Tick, binds :8000 and
# never services HTTP, so every MCP call times out.
# (rebuild_and_launch.ps1:1-5, :24-32)
$ErrorActionPreference = 'Continue'

$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$EDITOR = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'

Write-Output "=== stopping any editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "restore guard armed"
}

Write-Output "=== launch -> $Log ==="
Start-Process -FilePath $EDITOR -ArgumentList @(
    "`"$UPROJ`"", '-log', "-abslog=$Log",
    '-ExecCmds=gn.night.autoplay',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ResX=1280', '-ResY=720', '-windowed'
)

$deadline = (Get-Date).AddSeconds($TimeoutSec)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    try {
        $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/mcp' -Method Post `
            -Headers @{ Accept = 'application/json, text/event-stream' } `
            -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}' `
            -TimeoutSec 8
        if ($r.StatusCode -eq 200) { Write-Output 'MCP serving (HTTP 200)'; $ok = $true; break }
    } catch { }
}
if (-not $ok) { Write-Output 'MCP NOT serving' }