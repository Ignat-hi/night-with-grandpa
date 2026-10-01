# levelL_launch.ps1 - launch the editor for the three-level playable proof.
#
# Two traps this guards, both measured in this project:
#
#  1. PackageRestoreData: the editor rewrites Saved/Autosaves/PackageRestoreData.json
#     with "RestoreEnabled": true whenever a session registers autosaves. On the next
#     boot it restores those packages on the game thread, never enters
#     FEngineLoop::Tick, binds :8000 but never services HTTP -> every MCP call times
#     out. (rebuild_and_launch.ps1:1-5, :24-32)
#
#  2. Startup map: Config/DefaultEngine.ini:3 pins EditorStartupMap to
#     L_ParkNight, so the editor always boots the PARK. Level selection is my job,
#     via LevelEditorSubsystem.load_level, never assumed.
#
# gn.night.autoplay (GNMenuSystem.cpp:1949) only calls UGNMenuSystem::CloseMenu()
# once a game world exists - it starts no PIE. Starting PIE is mine, over MCP.
$ErrorActionPreference = 'Continue'

$UPROJ  = 'E:\GNight\NightWithGrandpa.uproject'
$EDITOR = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$LOG    = 'E:\GNight\Saved\Logs\runM_levels.log'

Write-Output "=== stopping any editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

Write-Output "=== pre-arm RestoreEnabled=false ==="
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed (file existed)"
} else {
    Write-Output "no PackageRestoreData.json - nothing to arm"
}

Write-Output "=== launch ==="
# ExecCmds carries no spaces, so no embedded quotes are needed here. (The regression
# run DOES need them - that is a separate script.)
$argList = @(
    "`"$UPROJ`"",
    '-log',
    "-abslog=$LOG",
    '-ExecCmds=gn.night.autoplay',
    '-ModelContextProtocolStartServer',
    '-ModelContextProtocolPort=8000',
    '-ResX=1280',
    '-ResY=720',
    '-windowed'
)
Start-Process -FilePath $EDITOR -ArgumentList $argList
Write-Output ("launched; log -> " + $LOG)

$deadline = (Get-Date).AddSeconds(420)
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

Write-Output "=== boot log head ==="
if (Test-Path $LOG) {
    $lines = [System.IO.File]::ReadAllLines($LOG)
    Write-Output ("log lines: " + $lines.Count)
    $lines | Select-String -Pattern 'LogInit: Command Line|autoplay armed|autoplay world=' | Select-Object -First 4 |
        ForEach-Object { Write-Output ("  " + $_.Line.Trim()) }
}