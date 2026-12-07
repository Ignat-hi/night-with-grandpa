<#
  w20_launch.ps1 -- kill + relaunch the editor with MCP, WITHOUT rebuilding.

  This is `_staging\rebuild_and_launch.ps1` with exactly ONE thing removed: the
  `=== build ===` stage at :12-16. The brief says "start with
  rebuild_and_launch.ps1 (do NOT rebuild; Source unchanged)", and the reason the
  build stage has to be skipped rather than "allowed to be a no-op" is that
  rebuild_and_launch.ps1:14 shells into .buildfix\build-msvc.ps1, which is the
  only path in this project that takes the Live Coding mutex into account -- it
  is a >30 s UBT invocation and the brief forbids it.

  Everything that makes the editor actually serve MCP is kept verbatim:
    :8-10   kill and wait 6 s
    :18-21  the DLL size/timestamp, so the receipt can show the binary is the
            same one W19's night ran against
    :24-32  the PackageRestoreData guard (rebuild_and_launch.ps1:24-32) -- without
            it the editor binds :8000 and then never services HTTP
    :35-37  launch with -ModelContextProtocolStartServer
    :39-50  poll for a REAL HTTP 200 on initialize, not for a process

  ⛔ The window is launched NORMAL, not Minimized. Measured and recorded at
  w16_cs03_sweep.ps1:181-187: a minimised window has nothing to render, so
  take_high_res_screenshot returns a valid task, writes nothing, and reports no
  error -- an instrument that returns success and produces no data.
#>
param(
    [int]$WaitSeconds = 420,
    [switch]$NoKill
)
$ErrorActionPreference = 'Continue'

$exe  = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
$dll  = 'E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll'

Write-Output '=== BINARY BEFORE (no build will run) ==='
if (Test-Path $dll) {
    $f = Get-Item $dll
    Write-Output ("  {0} bytes  {1}" -f $f.Length, $f.LastWriteTime)
    Write-Output ("  SHA256 {0}" -f (Get-FileHash $dll -Algorithm SHA256).Hash)
}

if (-not $NoKill) {
    Write-Output '=== stopping editor ==='
    Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 6
}

Write-Output '=== pre-arm RestoreEnabled=false ==='
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output '  armed'
} else {
    Write-Output '  no PackageRestoreData.json (nothing to arm)'
}

Write-Output '=== launch ==='
$proc = Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    '-ForceEnablePython', '-NoLiveCoding', '-ResX=1280', '-ResY=720', '-windowed'
) -PassThru
Write-Output ("  pid {0}" -f $proc.Id)

$deadline = (Get-Date).AddSeconds($WaitSeconds)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 8
    try {
        $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/mcp' -Method Post `
            -ContentType 'application/json' `
            -Headers @{ Accept = 'application/json, text/event-stream' } `
            -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"w20","version":"1"}}}' `
            -NoProxy -TimeoutSec 10
        if ($r.StatusCode -eq 200) { Write-Output '  MCP serving (HTTP 200)'; $ok = $true; break }
    } catch { }
}
if (-not $ok) { Write-Output '  MCP NOT serving'; exit 2 }
Write-Output '  LAUNCH OK'