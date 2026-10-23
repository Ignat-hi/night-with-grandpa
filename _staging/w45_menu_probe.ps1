# w45_menu_probe.ps1 -- find out what actually starts the night in the PACKAGED build.
#
# The packaged driver sent ENTER to the focused default row and the menu stayed up for 140 s.
# In the editor the same action logs "menu play RESUMED" (GNMenuSystem.cpp:961), so the question
# is which part of the chain is missing in a packaged build: keyboard focus on the row, or input
# focus on the viewport entirely.
#
# This probe launches the game, activates it the measured way (minimize/restore), then tries one
# action at a time and hashes the frame after each. The first action that changes the frame is the
# answer -- no inference from source, just a before/after.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'menprobe'
)

Add-Type -AssemblyName System.Drawing

Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class MP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, int dx, int dy, uint data, UIntPtr extra);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"
$h = [IntPtr]::Zero

function Activate([IntPtr]$win) {
    [void][MP]::ShowWindow($win, 6); Start-Sleep -Milliseconds 400
    [void][MP]::ShowWindow($win, 9); Start-Sleep -Milliseconds 400
    [void][MP]::SetWindowPos($win, [IntPtr](-1), 0, 0, 0, 0, 0x0003); Start-Sleep -Milliseconds 300
    return ([MP]::GetForegroundWindow() -eq $win)
}

function Shot([string]$name) {
    $r = New-Object MP+RECT
    [void][MP]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $path = "$shots`_$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    $hash = (Get-FileHash $path -Algorithm SHA256).Hash.Substring(0, 12)
    Write-Output "  shot $name -> $hash ($((Get-Item $path).Length) B)"
    return $hash
}

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
$r = New-Object MP+RECT
[void][MP]::GetWindowRect($h, [ref]$r)
Write-Output "window=$h title='$($p.MainWindowTitle)' rect=($($r.Left),$($r.Top))-($($r.Right),$($r.Bottom))"

Write-Output "activate: $(Activate $h)"
Start-Sleep -Seconds 6
$base = Shot 'a_baseline'

# 1. ENTER on the presumed-focused row (what the driver did, but with a settled window)
[void][MP]::SetForegroundWindow($h)
[MP]::keybd_event(0x0D, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 80
[MP]::keybd_event(0x0D, 0, 2, [UIntPtr]::Zero)
Start-Sleep -Seconds 4
$afterEnter = Shot 'b_after_enter'

# 2. click the Играть row (measured at ~650,182 inside the window rect)
$cx = $r.Left + 650; $cy = $r.Top + 182
Write-Output "click at screen ($cx,$cy)"
[void][MP]::SetCursorPos($cx, $cy)
Start-Sleep -Milliseconds 300
[MP]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)   # LEFTDOWN
Start-Sleep -Milliseconds 90
[MP]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)   # LEFTUP
Start-Sleep -Seconds 5
$afterClick = Shot 'c_after_click'

# 3. ENTER again, now that the viewport has certainly been clicked
[MP]::keybd_event(0x0D, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 80
[MP]::keybd_event(0x0D, 0, 2, [UIntPtr]::Zero)
Start-Sleep -Seconds 4
$afterEnter2 = Shot 'd_after_enter2'

Write-Output ''
Write-Output "baseline=$base"
Write-Output "enter   =$afterEnter   changed=$($afterEnter -ne $base)"
Write-Output "click   =$afterClick   changed=$($afterClick -ne $afterEnter)"
Write-Output "enter2  =$afterEnter2  changed=$($afterEnter2 -ne $afterClick)"

[void][MP]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0003)
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
