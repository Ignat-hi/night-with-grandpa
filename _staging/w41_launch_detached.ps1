# W41: launch the MCP editor OUTSIDE the caller's process tree.
#
# WHY A NEW LAUNCHER
#   _staging/launch_editor_mcp.ps1 uses plain Start-Process. Measured 2026-10-17:
#   the launcher printed "MCP serving (HTTP 200)", the caller exited, and the editor
#   died ~2 s later in Saved/Logs/NightWithGrandpa.log with
#       [2026.10.17-17.11.45:342][  3]LogCore: Engine exit requested
#         (reason: UUnrealEdEngine::CloseEditor())
#   and no crash bundle. That is a graceful CloseEditor on a kill-on-close job, i.e.
#   the launcher shell was the parent and its tree was torn down.
#   Win32_Process.Create runs through the WMI service, so the editor is NOT a
#   descendant of this shell and survives it.
#
# Keeps the PackageRestoreData guard (launch_editor_mcp.ps1:16-23) and the
# gnq_bootstrap.py REPL install. NO build -- the build is green for 6d43e68.

$ErrorActionPreference = 'Continue'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$prj = 'E:\GNight\NightWithGrandpa.uproject'
$boot = 'E:\GNight\_staging\gnq_bootstrap.py'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue |
    Stop-Process -Force
Start-Sleep -Seconds 6

Write-Output "=== pre-arm RestoreEnabled=false ==="
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed"
} else {
    Write-Output "no PackageRestoreData.json (nothing to arm)"
}

$cmd = '"{0}" "{1}" -ModelContextProtocolStartServer -ModelContextProtocolPort=8000 -ExecutePythonScript={2}' -f $exe, $prj, $boot
Write-Output "COMMAND: $cmd"
$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd }
Write-Output ("WMI Create returnValue={0} pid={1}" -f $r.ReturnValue, $r.ProcessId)

$deadline = (Get-Date).AddSeconds(300)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 8
    try {
        $resp = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/mcp' -Method Post `
            -Headers @{ Accept = 'application/json, text/event-stream' } `
            -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}' `
            -TimeoutSec 8
        if ($resp.StatusCode -eq 200) { Write-Output 'MCP serving (HTTP 200)'; $ok = $true; break }
    } catch { }
}
if (-not $ok) { Write-Output 'MCP NOT serving' }
$alive = (Get-Process UnrealEditor -ErrorAction SilentlyContinue).Id -join ','
Write-Output "editor pids alive at poll end: $alive"
