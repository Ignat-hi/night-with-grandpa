# w10_launch.ps1 -- launch the editor with MCP. NO BUILD STEP.
#
# Deliberately not rebuild_and_launch.ps1: this wave has changed no C++, and the only reason to
# skip the build is that UBT is the long pole. If any lane in this wave writes a .cpp, this script
# must be replaced by rebuild_and_launch.ps1 and the DLL mtime confirmed (the Copy-Item/mtime
# trap: a copy that preserves mtime can make UBT report `Result: Succeeded` while compiling
# nothing).
#
# What IS kept from that script, because both parts are load-bearing:
#   * the PackageRestoreData pre-arm (RestoreEnabled:true on the previous boot makes :8000 bind
#     and then never service HTTP, so every MCP call times out and it looks like a dead server)
#   * the poll for a real HTTP 200 rather than a fixed sleep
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
}

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ModelContextProtocolStartServer", "-ModelContextProtocolPort=8000" `
    -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds(420)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    try {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/mcp" -Method Post `
            -Headers @{ Accept = 'application/json, text/event-stream' } `
            -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}' `
            -TimeoutSec 8
        if ($r.StatusCode -eq 200) { Write-Output "MCP serving (HTTP 200)"; $ok = $true; break }
    } catch { }
}
if (-not $ok) { Write-Output "MCP NOT serving" } else { Write-Output "elapsed: $((Get-Date))" }
