<#
  OS-level screen grabber, armed by the live engine log.

  Why this exists at all: the engine's own two UI-compositing capture routes are both
  unreachable from a plain -ExecutePythonScript session -

    AutomationBlueprintFunctionLibrary.cpp:830
      "Screenshot not captured - screenshots are only taken during automation tests"
    GameViewportClient.cpp:2413  FSlateApplication::TakeScreenshot  is gated on
      FScreenshotRequest::ShouldShowUI(), and the only writer of that flag is
      UGameViewportClient::HandleScreenshotCommand, whose Exec is called from exactly
      one place in the whole engine (AutomationCommon.cpp:1129, inside
      WITH_AUTOMATION_TESTS).

  So the frame has to come from outside the engine's screenshot API: grab the window
  itself, at the instant the subtitle is at full opacity. That is ALSO the control for
  the capture-route question - if the text is visible on the desktop but absent from
  take_high_res_screenshot's PNG, then the PNG is missing UI rather than the UI being
  missing.

  Reads the live log through a shared handle, because the engine holds it open until it
  is dead and a plain ReadAllLines throws "being used by another process".
#>
param(
  [string]$Tag = 'subtitle_ui',
  [int]$TimeoutS = 3600,
  [int]$BurstFrames = 14,
  [int]$BurstGapMs = 90
)
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class W32 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
}
'@

$log = 'E:\GNight\Saved\Logs\NightWithGrandpa.log'
$outDir = 'E:\GNight\Research\evidence'
New-Item -ItemType Directory -Path $outDir -Force | Out-Null
# ⛔ React to the ENGINE's own line, not to the harness's. 'voice play id=' is written by
# UGNVoiceSubsystem at the exact instant a line starts - which is when the subtitle first
# appears - and it keeps arriving for the whole night, so the grabber never depends on the
# harness still being alive.
$marker = 'voice play id='
# A marker is only worth bursting on if it is RECENT. Without this the grabber re-acts on
# whatever history the log already holds: measured, the first run burst on a marker that was
# 100 s old and produced 16 frames with no subtitle in any of them. 'Near the end of the
# log' is used rather than a clock comparison because in-log timestamps run ~5 h behind
# wall-clock (AGENTS.md 2.4).
$recencyLines = 40

function Read-LiveLog {
    try {
        $fs = [System.IO.File]::Open($log, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read,
            [System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete)
        $sr = New-Object System.IO.StreamReader($fs)
        $t = $sr.ReadToEnd(); $sr.Close(); $fs.Close()
        return $t
    } catch { return $null }
}

# Bring the editor forward and maximise it: CopyFromScreen reads whatever is on TOP, so
# an occluded editor yields a picture of something else entirely.
$deadline = (Get-Date).AddSeconds($TimeoutS)
$editor = $null
while ((Get-Date) -lt $deadline) {
    $p = Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p -and $p.MainWindowHandle -ne 0) { $editor = $p; break }
    Start-Sleep -Seconds 3
}
if (-not $editor) { Write-Output 'ABORT: no editor window found'; exit 1 }
$h = [IntPtr]$editor.MainWindowHandle
[void][W32]::ShowWindow($h, 3)          # SW_MAXIMIZE
Start-Sleep -Seconds 2
[void][W32]::SetForegroundWindow($h)
Start-Sleep -Seconds 2
$r = New-Object W32+RECT
[void][W32]::GetWindowRect($h, [ref]$r)
$ww = $r.R - $r.L; $wh = $r.B - $r.T
Write-Output "editor window pid=$($editor.Id) rect=($($r.L),$($r.T)) ${ww}x${wh}"
if ($ww -lt 200 -or $wh -lt 200) { Write-Output 'ABORT: window rect is degenerate'; exit 1 }

$seenMarkers = @{}
$shot = 0
$deadline = (Get-Date).AddSeconds($TimeoutS)
while ((Get-Date) -lt $deadline) {
    $txt = Read-LiveLog
    if (-not $txt) { Start-Sleep -Milliseconds 400; continue }
    $lines = $txt -split "`r?`n"

    # Re-focus periodically: the editor can lose the foreground to the very act of
    # grabbing, and then every later frame is a picture of another window.
    [void][W32]::SetForegroundWindow($h)

    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -like "*$marker*") {
            if ($i -lt ($lines.Count - $recencyLines)) { continue }   # stale history
            $key = "$i"
            if (-not $seenMarkers.ContainsKey($key)) {
                $seenMarkers[$key] = $true
                Write-Output ("MARKER at log line {0}: {1}" -f ($i + 1), $lines[$i])
                for ($k = 0; $k -lt $BurstFrames; $k++) {
                    $bmp = New-Object System.Drawing.Bitmap($ww, $wh)
                    $g = [System.Drawing.Graphics]::FromImage($bmp)
                    $g.CopyFromScreen($r.L, $r.T, 0, 0, (New-Object System.Drawing.Size($ww, $wh)))
                    $g.Dispose()
                    $shot++
                    $p2 = Join-Path $outDir ("{0}_screen{1:d2}.png" -f $Tag, $shot)
                    $bmp.Save($p2, [System.Drawing.Imaging.ImageFormat]::Png)
                    $bmp.Dispose()
                    Start-Sleep -Milliseconds $BurstGapMs
                }
                Write-Output "  burst of $BurstFrames saved (cumulative $shot)"
            }
            break
        }
    }
    Start-Sleep -Milliseconds 250
}
Write-Output "TOTAL SCREEN FRAMES: $shot"
exit 0