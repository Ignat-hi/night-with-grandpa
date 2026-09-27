# Rebuild + relaunch the editor with MCP, with the PackageRestoreData guard.
# Root cause this guards: the editor rewrites Saved/Autosaves/PackageRestoreData.json
# with "RestoreEnabled": true whenever a session registers autosaves. On the next
# boot it then restores those packages on the game thread, never enters
# FEngineLoop::Tick, binds :8000 but never services HTTP -> every MCP call times out.
$ErrorActionPreference = 'Continue'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

Write-Output "=== build ==="
Push-Location E:\GNight
$out = & "E:\GNight\.buildfix\build-msvc.ps1" 2>&1
Pop-Location
$out | Select-String -Pattern 'error|Result:|Total execution' | Select-Object -Last 8

$dll = "E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll"
if (Test-Path $dll) {
    $f = Get-Item $dll
    Write-Output ("DLL {0} bytes  {1}" -f $f.Length, $f.LastWriteTime)
}

Write-Output "=== pre-arm RestoreEnabled=false ==="
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    # UTF-16LE, no BOM - byte-identical in format to what the editor writes
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed"
}

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ModelContextProtocolStartServer", "-ModelContextProtocolPort=8000" `
    -WindowStyle Minimized

$deadline = (Get-Date).AddSeconds(360)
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
if (-not $ok) { Write-Output "MCP NOT serving" }
