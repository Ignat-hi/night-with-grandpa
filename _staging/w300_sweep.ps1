# w300_sweep.ps1 -- photograph the same subject from a list of bearings, one launch each.
#
# WHY. The park's fences have no collision, so the harness's own occlusion sweep cannot see
# them: it reports clear=1 and produces a frame of slats. The only instrument that can answer
# "is he in this frame" is the frame. Each launch costs ~15 s, so a sweep of eight bearings is
# two minutes and settles by measurement what no amount of collision logic can.
#
# Usage:
#   powershell -File _staging\w300_sweep.ps1 -Archive E:\GNight\_ship\Beta1 -Prefix E:\GNight\_staging\w300_sw
param(
    [string]$Archive = 'E:\GNight\_ship\Beta1',
    [string]$Prefix = 'E:\GNight\_staging\w300_sw',
    [int[]]$Bearings = @(0, 60, 90, 120, 180, 240, 270, 300),
    [string]$LogPath = ''
)

foreach ($b in $Bearings) {
    $out = '{0}_{1}' -f $Prefix, $b
    Remove-Item ($out + '*.png') -Force -ErrorAction SilentlyContinue
    Write-Output ("--- bearing $b ---")

    $captureArgs = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass',
        '-File', 'E:\GNight\_staging\w300_capture.ps1',
        '-OutPrefix', $out, '-Archive', $Archive,
        '-Photo', '-Bearing', "$b",
        '-Frames', '1', '-IntervalMs', '600', '-TotalSeconds', '9'
    )
    if ($LogPath -ne '') {
        $captureArgs += @('-ExtraArgs', ("-abslog={0}" -f $LogPath))
    }

    & powershell @captureArgs 2>&1 | Select-String -Pattern 'front frame|night started|did not|Exception' | ForEach-Object { '  ' + $_.Line }

    if ($LogPath -ne '' -and (Test-Path $LogPath)) {
        Select-String -Path $LogPath -Pattern 'photo capture CAMERA|photo capture VIEWTARGET' | ForEach-Object { '  >> ' + $_.Line }
        Remove-Item $LogPath -Force -ErrorAction SilentlyContinue
    }
}
Write-Output 'sweep done'
