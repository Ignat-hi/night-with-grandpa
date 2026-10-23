# w45_focus_probe.ps1 -- keyboard/click input does not reach the packaged game, but hover does.
#
# Measured so far: the menu repaints on hover (so the widget is hit-testable and the cursor is
# addressable), yet ENTER, DOWN and a click on a row all do nothing. Mouse MOVE needs no focus;
# keyboard and mouse BUTTON do. This probe tests three delivery paths in increasing order of
# bluntness, so the working one is identified rather than guessed:
#
#   1. PostMessage(WM_KEYDOWN/WM_KEYUP) straight to the game window -- bypasses OS focus entirely.
#   2. PostMessage(WM_LBUTTONDOWN/WM_LBUTTONUP) with client coordinates -- same, for the mouse.
#   3. Two real clicks (the first may only activate the window).

param([Parameter(Mandatory = $true)][string]$Exe, [string]$Tag = 'focus')

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class FP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, int dx, int dy, uint data, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
}
"@

$WM_KEYDOWN = 0x0100; $WM_KEYUP = 0x0101
$WM_LBUTTONDOWN = 0x0201; $WM_LBUTTONUP = 0x0202
$shots = "E:\GNight\_staging\w45_$Tag"

function Activate([IntPtr]$win) {
    [void][FP]::ShowWindow($win, 6); Start-Sleep -Milliseconds 400
    [void][FP]::ShowWindow($win, 9); Start-Sleep -Milliseconds 400
    [void][FP]::SetWindowPos($win, [IntPtr](-1), 0, 0, 0, 0, 0x0003); Start-Sleep -Milliseconds 300
    return ([FP]::GetForegroundWindow() -eq $win)
}

function Shot([string]$name) {
    $r = New-Object FP+RECT
    [void][FP]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    if ($w -le 0 -or $hh -le 0) { return $null }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $path = "$shots`_$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $path
}

function PostKey([IntPtr]$win, [int]$vk) {
    # lParam: repeat count 1, scan code (vk), key-up flag in bit 31.
    [void][FP]::PostMessage($win, $WM_KEYDOWN, [IntPtr]$vk, [IntPtr]0x00000001)
    Start-Sleep -Milliseconds 60
    [void][FP]::PostMessage($win, $WM_KEYUP, [IntPtr]$vk, [IntPtr]0xC0000001)
}

function PostClick([IntPtr]$win, [int]$x, [int]$y) {
    $lp = [IntPtr](($y -shl 16) -bor ($x -band 0xFFFF))
    [void][FP]::PostMessage($win, $WM_LBUTTONDOWN, [IntPtr]1, $lp)
    Start-Sleep -Milliseconds 80
    [void][FP]::PostMessage($win, $WM_LBUTTONUP, [IntPtr]0, $lp)
}

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
$o = New-Object FP+POINT; $o.X = 0; $o.Y = 0
[void][FP]::ClientToScreen($h, [ref]$o)
Write-Output "client origin=($($o.X),$($o.Y)) activate=$(Activate $h)"
Start-Sleep -Seconds 6

Write-Output "--- path 1: PostMessage VK_DOWN then VK_RETURN ---"
PostKey $h 0x28           # VK_DOWN
Start-Sleep -Seconds 2
$afterDown = Shot 'a_post_down'
PostKey $h 0x0D           # VK_RETURN
Start-Sleep -Seconds 4
$afterEnter = Shot 'b_post_enter'
Write-Output "afterDown=$afterDown"
Write-Output "afterEnter=$afterEnter"

Write-Output "--- path 2: PostMessage WM_LBUTTON on the Играть row (client 400,152) ---"
PostClick $h 400 152
Start-Sleep -Seconds 4
$afterPostClick = Shot 'c_post_click'
Write-Output "afterPostClick=$afterPostClick"

Write-Output "--- path 3: two real clicks on the Играть row ---"
[void][FP]::SetCursorPos($o.X + 400, $o.Y + 152)
Start-Sleep -Milliseconds 500
for ($n = 1; $n -le 2; $n++) {
    [FP]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 100
    [FP]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 600
}
Start-Sleep -Seconds 3
$afterRealClick = Shot 'd_real_click_x2'
Write-Output "afterRealClick=$afterRealClick"

Write-Output "process alive=$(-not $p.HasExited)"
[void][FP]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0003)
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
