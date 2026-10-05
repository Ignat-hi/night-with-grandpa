<#
    w5_los.ps1 -- line-of-sight probe per level, in its own editor boot, before any asset is
    rewritten.

    WHY A SEPARATE BOOT AND NOT PART OF THE SCOUT
    ==============================================
    w5_line_of_sight.py traces with trace_complex=True against the level's own meshes, and
    w5_load_level.py blocks the game thread while it polls. Both are dispatched from one
    -ExecCmds value, so running them in the same boot as the screenshot scout means the tracer can
    stall the very thread the MCP capture needs. Two boots cost ~75 s each and remove the
    interaction entirely.

    WHY THIS EXISTS: the re-authored CS_01_Gate key certifies 271/271 frames in frustum with a
    worst off-axis of 1.98 degrees -- and its render shows a park FENCE across the frame. In-frustum
    and visible are different claims. The antagonist does not exist in the editor world (he is a
    PIE-only pawn), so no editor render can show whether he is occluded; only a trace can.

    AND THE TRACER IS PROBED FIRST. AGENTS.md 2.5 records the MCP bridge's line_trace_single
    returning null at 0/5 points in the park. That verdict is about the BRIDGE, not about
    Python's SystemLibrary, and inheriting it would be swapping one unverified claim for another.
    w5_line_of_sight.py fires a segment that MUST hit the ground and one that must not, and
    reports the API as unusable rather than letting it contribute silent zeros.
#>
param(
    [Parameter(Mandatory)][string[]]$MapName
)

$ErrorActionPreference = 'Stop'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = Join-Path $root 'NightWithGrandpa.uproject'

foreach ($map in $MapName) {
    $log = Join-Path $root "_staging\w5_los_$map.log"
    $copy = "$log.copy"
    $cfg = Join-Path $root '_staging\w5_scout_config.json'
    @{ map = $map; timeout_s = 240 } | ConvertTo-Json | Set-Content -LiteralPath $cfg -Encoding utf8

    Write-Output ''
    Write-Output ('=' * 78)
    Write-Output "== LINE OF SIGHT  $map"
    Write-Output ('=' * 78)

    Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 5

    $py1 = Join-Path $root '_staging\build\w5_load_level.py'
    $py2 = Join-Path $root '_staging\build\w5_line_of_sight.py'
    $exec = '-ExecCmds="py ' + $py1 + ',py ' + $py2 + '"'
    Write-Output "  launch -ExecCmds=$exec"
    Start-Process -FilePath $exe -ArgumentList @(
        "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
        '-NoLiveCoding', '-ResX=1280', '-ResY=720', '-windowed'
    ) | Out-Null

    $done = $false
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 3
        $txt = ''
        try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $txt = [System.IO.File]::ReadAllText($copy) } catch { }
        if ($txt -match '\[W5LOS\] wrote ') { $done = $true; break }
        if ($txt -match '\[W5LOS\] no usable tracer') { $done = $true; break }
        if ($txt -match '\[W5LOAD\] LOAD_FAILED') {
            Write-Output '  LEVEL LOAD FAILED -- see _staging/w5_los_<map>.log.copy'
            break
        }
        if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { break }
    }
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 3

    if (-not $done) { Write-Output "  $map : PROBE DID NOT REPORT -- treat occlusion as UNKNOWN, not clear"; continue }
    $txt = [System.IO.File]::ReadAllText($copy)
    foreach ($m in [regex]::Matches($txt, '(?m)^.*\[W5LOS\].*$')) { Write-Output ('  ' + $m.Value.Trim()) }
}
