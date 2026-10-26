# w48_capture.ps1 -- grab the desktop (or one window's rect) to a PNG.
# ASCII only. Used for the render gate: capture -> read -> judge.
param(
    [Parameter(Mandatory = $true)][string]$Out,
    [string]$WindowTitleLike = '',
    [int]$Pad = 0
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32Rect {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT r);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
"@

$x = 0; $y = 0; $w = 0; $h = 0
$title = '(full screen)'
if ($WindowTitleLike -ne '') {
    $proc = Get-Process | Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle -like $WindowTitleLike } |
        Select-Object -First 1
    if (-not $proc) { throw "no window matching '$WindowTitleLike'" }
    $r = New-Object W32Rect+RECT
    if (-not [W32Rect]::GetWindowRect($proc.MainWindowHandle, [ref]$r)) { throw 'GetWindowRect failed' }
    $x = $r.Left - $Pad; $y = $r.Top - $Pad
    $w = ($r.Right - $r.Left) + (2 * $Pad); $h = ($r.Bottom - $r.Top) + (2 * $Pad)
    $title = $proc.MainWindowTitle + " ($($proc.ProcessName) pid=$($proc.Id))"
    [void][W32Rect]::SetForegroundWindow($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 700
} else {
    Add-Type -AssemblyName System.Windows.Forms
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $x = $b.X; $y = $b.Y; $w = $b.Width; $h = $b.Height
}

$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($x, $y, 0, 0, (New-Object System.Drawing.Size $w, $h))
$dir = Split-Path -Parent $Out
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
"captured $title -> $Out  ($w x $h)"
