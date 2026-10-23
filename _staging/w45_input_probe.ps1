# w45_input_probe.ps1 -- does ANY input reach the packaged game, and are my coordinates real?
#
# The menu ignores both ENTER and a click, so one of two things is true:
#   (a) input never reaches the game (focus / viewport / DPI), or
#   (b) input arrives and the menu does not act on it.
# This probe separates them with a DOWN arrow, which only has to move the highlighted row -- a
# change visible in a screenshot and independent of ConfirmPlay's logic. It also round-trips
# SetCursorPos/GetCursorPos, because a DPI-unaware process gets its coordinates virtualized and
# then clicks somewhere other than where it thinks.

param([Parameter(Mandatory = $true)][string]$Exe, [string]$Tag = 'inprobe')

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class IP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, int dx, int dy, uint data, UIntPtr extra);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"

function Activate([IntPtr]$win) {
    [void][IP]::ShowWindow($win, 6); Start-Sleep -Milliseconds 400
    [void][IP]::ShowWindow($win, 9); Start-Sleep -Milliseconds 400
    [void][IP]::SetWindowPos($win, [IntPtr](-1), 0, 0, 0, 0, 0x0003); Start-Sleep -Milliseconds 300
    return ([IP]::GetForegroundWindow() -eq $win)
}

function Shot([string]$name) {
    $r = New-Object IP+RECT
    [void][IP]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $path = "$shots`_$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $path
}

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}

$r = New-Object IP+RECT; [void][IP]::GetWindowRect($h, [ref]$r)
$cr = New-Object IP+RECT; [void][IP]::GetClientRect($h, [ref]$cr)
$origin = New-Object IP+POINT; $origin.X = 0; $origin.Y = 0
[void][IP]::ClientToScreen($h, [ref]$origin)
Write-Output "window rect  =($($r.Left),$($r.Top))-($($r.Right),$($r.Bottom)) size=$($r.Right-$r.Left)x$($r.Bottom-$r.Top)"
Write-Output "client rect  =$($cr.Right)x$($cr.Bottom) client_origin=($($origin.X),$($origin.Y))"
Write-Output "dpi_scale_note: if the client origin is not equal to the window rect origin, a title bar exists"

# Cursor round-trip: does SetCursorPos put the cursor where I asked?
[void][IP]::SetCursorPos(900, 400)
Start-Sleep -Milliseconds 200
$cp = New-Object IP+POINT; [void][IP]::GetCursorPos([ref]$cp)
Write-Output "cursor round-trip: asked (900,400) got ($($cp.X),$($cp.Y)) match=$($cp.X -eq 900 -and $cp.Y -eq 400)"

Write-Output "activate: $(Activate $h)"
Start-Sleep -Seconds 5
$a = Shot 'a_before_down'

# DOWN should move the highlighted row: the selection model is MoveSelection(Delta).
[IP]::keybd_event(0x28, 0, 0, [UIntPtr]::Zero)   # VK_DOWN
Start-Sleep -Milliseconds 120
[IP]::keybd_event(0x28, 0, 2, [UIntPtr]::Zero)
Start-Sleep -Seconds 2
$b = Shot 'b_after_down'

# A click on the SECOND row, computed from the CLIENT origin (not the window rect), to remove the
# title-bar offset from the coordinate maths.
$clickX = $origin.X + 650
$clickY = $origin.Y + 213
Write-Output "click at client-relative (650,213) -> screen ($clickX,$clickY)"
[void][IP]::SetCursorPos($clickX, $clickY)
Start-Sleep -Milliseconds 400
$c1 = Shot 'c_hover_second_row'
[IP]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 100
[IP]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Seconds 3
$c = Shot 'd_after_click2'

Write-Output ''
Write-Output "before_down   = $a"
Write-Output "after_down    = $b"
Write-Output "hover_row2    = $c1"
Write-Output "after_click2  = $c"

[void][IP]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0003)
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
