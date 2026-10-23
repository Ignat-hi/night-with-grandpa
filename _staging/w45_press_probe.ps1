# w45_press_probe.ps1 -- does a mouse BUTTON press reach the row at all?
#
# The menu repaints on hover but nothing happens on a click, ENTER, DOWN, or PostMessage.
# Two explanations survive: the press never arrives, or it arrives and the row is disabled
# (SButton requires IsEnabled() in OnMouseButtonDown, and HandleClicked refuses when
# !bRowSelectable). Those differ in one observable way: a pressed row repaints.
#
# So: park the cursor, capture, hover, capture, press and HOLD, capture while held, release,
# capture. Then compare PIXELS inside the row bands only. The menu band is opaque and static, so
# a difference there is the widget's own drawing; the 3D backdrop behind the menu cannot leak in.

param([Parameter(Mandatory = $true)][string]$Exe, [string]$Tag = 'press')

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class PP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, int dx, int dy, uint data, UIntPtr extra);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"

function Activate([IntPtr]$win) {
    [void][PP]::ShowWindow($win, 6); Start-Sleep -Milliseconds 400
    [void][PP]::ShowWindow($win, 9); Start-Sleep -Milliseconds 400
    [void][PP]::SetWindowPos($win, [IntPtr](-1), 0, 0, 0, 0, 0x0003); Start-Sleep -Milliseconds 300
    return ([PP]::GetForegroundWindow() -eq $win)
}

function Grab([string]$name) {
    $r = New-Object PP+RECT
    [void][PP]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    if ($w -le 0 -or $hh -le 0) { return $null }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $path = "$shots`_$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $bmp
}

# Count differing pixels inside a band of the frame. $y0/$y1 are IMAGE rows (title bar included).
function BandDiff($a, $b, [int]$x0, [int]$x1, [int]$y0, [int]$y1) {
    $diff = 0; $maxd = 0
    for ($y = $y0; $y -lt $y1; $y++) {
        for ($x = $x0; $x -lt $x1; $x++) {
            $ca = $a.GetPixel($x, $y); $cb = $b.GetPixel($x, $y)
            $d = [math]::Abs($ca.R - $cb.R) + [math]::Abs($ca.G - $cb.G) + [math]::Abs($ca.B - $cb.B)
            if ($d -gt 6) { $diff++ }
            if ($d -gt $maxd) { $maxd = $d }
        }
    }
    return @{ diff = $diff; max = $maxd; total = ($x1 - $x0) * ($y1 - $y0) }
}

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
$o = New-Object PP+POINT; $o.X = 0; $o.Y = 0
[void][PP]::ClientToScreen($h, [ref]$o)
Write-Output "client origin=($($o.X),$($o.Y)) activate=$(Activate $h)"
Start-Sleep -Seconds 6

# Row bands in IMAGE coordinates (image = window rect, includes the 31 px title bar).
# Настройки measured at image y 200..230.
$bandY0 = 198; $bandY1 = 232; $bandX0 = 40; $bandX1 = 1250

[void][PP]::SetCursorPos(50, 50); Start-Sleep -Milliseconds 700
$noHover = Grab 'a_nohover'

[void][PP]::SetCursorPos($o.X + 400, $o.Y + 182); Start-Sleep -Milliseconds 900
$hover = Grab 'b_hover'

[PP]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)   # LEFTDOWN, held
Start-Sleep -Milliseconds 600
$held = Grab 'c_held'
[PP]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)   # LEFTUP
Start-Sleep -Milliseconds 900
$released = Grab 'd_released'

Write-Output ''
$r1 = BandDiff $noHover $hover $bandX0 $bandX1 $bandY0 $bandY1
Write-Output ("hover vs nohover : diff={0}/{1} maxdelta={2}" -f $r1.diff, $r1.total, $r1.max)
$r2 = BandDiff $hover $held $bandX0 $bandX1 $bandY0 $bandY1
Write-Output ("held  vs hover   : diff={0}/{1} maxdelta={2}" -f $r2.diff, $r2.total, $r2.max)
$r3 = BandDiff $held $released $bandX0 $bandX1 $bandY0 $bandY1
Write-Output ("rel   vs held    : diff={0}/{1} maxdelta={2}" -f $r3.diff, $r3.total, $r3.max)
$r4 = BandDiff $noHover $released $bandX0 $bandX1 $bandY0 $bandY1
Write-Output ("rel   vs nohover : diff={0}/{1} maxdelta={2}" -f $r4.diff, $r4.total, $r4.max)

[void][PP]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0003)
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
