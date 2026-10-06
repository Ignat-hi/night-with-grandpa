# Launch the editor with MCP only -- NO build. Use when the editor is already closed
# and the build is known green (_staging/b20.log, Result: Succeeded).
# Keeps the PackageRestoreData.json guard from rebuild_and_launch.ps1:24-32, which is
# the thing that makes the editor bind :8000 and then never service HTTP.
$ErrorActionPreference = 'Continue'

# Hardcoded, not a parameter: an ExtraArgs value starting with '-' gets parsed as a
# parameter name by `pwsh -File` and fails to bind to [string]. That killed the first
# REPL launch silently (empty stdout, editor never restarted).
$ExtraArgs = '-ExecutePythonScript=E:\GNight\_staging\gnq_bootstrap.py'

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
} else {
    Write-Output "no PackageRestoreData.json (nothing to arm)"
}

Write-Output "=== launch ==="
$argList = @(
    '"E:\GNight\NightWithGrandpa.uproject"',
    "-ModelContextProtocolStartServer",
    "-ModelContextProtocolPort=8000"
)
if ($ExtraArgs -ne '') { $argList += $ExtraArgs }
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList $argList -WindowStyle Minimized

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
if (-not $ok) { Write-Output "MCP NOT serving" }