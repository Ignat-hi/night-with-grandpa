# w45_hover_probe.ps1 -- is the menu widget receiving mouse input at all?
#
# The menu ignores ENTER, DOWN and a click. ApplyInputMode (GNMenuSystem.cpp:1335-1355) asks for
# FInputModeGameAndUI + SetWidgetToFocus + bEnableClickEvents, so if that ran, a click would land.
# The cheapest observable that needs no menu logic is the HOVER WASH: FGNMenuButtonAnim evaluates
# a hover state, so moving the cursor onto a row should repaint that row.
#
# Coordinates here are derived from the CLIENT origin (measured: client_origin=(320,156) for a
# window at (312,125)), and the row y values are client-relative, because the window rect includes
# a 31 px title bar that the earlier click forgot.

param([Parameter(Mandatory = $true)][string]$Exe, [string]$Tag = 'hover')

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class HV {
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
    [void][HV]::ShowWindow($win, 6); Start-Sleep -Milliseconds 400
    [void][HV]::ShowWindow($win, 9); Start-Sleep -Milliseconds 400
    [void][HV]::SetWindowPos($win, [IntPtr](-1), 0, 0, 0, 0, 0x0003); Start-Sleep -Milliseconds 300
    return ([HV]::GetForegroundWindow() -eq $win)
}

function Shot([string]$name) {
    $r = New-Object HV+RECT
    [void][HV]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    if ($w -le 0 -or $hh -le 0) { Write-Output "  shot $name FAILED (empty rect)"; return $null }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $path = "$shots`_$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Output "  shot $name -> $path"
    return $path
}

# Row geometry in CLIENT coordinates, read off the captured frames: the image has a 31 px title
# bar, so image_y - 31 = client_y.
#   Играть     image y 170..196 -> client y 139..165
#   Настройки  image y 200..226 -> client y 169..195
#   Выход      image y 230..256 -> client y 199..225
$rowPlay = 152
$rowSettings = 182
$rowQuit = 212
$rowX = 400

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
$o = New-Object HV+POINT; $o.X = 0; $o.Y = 0
[void][HV]::ClientToScreen($h, [ref]$o)
Write-Output "client origin = ($($o.X),$($o.Y))"
Write-Output "activate: $(Activate $h)"
Start-Sleep -Seconds 6

# Park the cursor far away so nothing is hovered, then capture the reference.
[void][HV]::SetCursorPos(50, 50)
Start-Sleep -Milliseconds 600
$ref = Shot 'a_nohover'

# Hover «Настройки» (the middle row) -- if the widget sees the mouse, this row repaints.
[void][HV]::SetCursorPos($o.X + $rowX, $o.Y + $rowSettings)
Start-Sleep -Milliseconds 900
$hov = Shot 'b_hover_settings'

# Click it: the settings screen is a different screen entirely.
[HV]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 120
[HV]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Seconds 3
$clicked = Shot 'c_after_click_settings'

# Hover «Играть» and click it, in case the settings row is disabled for a reason.
[void][HV]::SetCursorPos($o.X + $rowX, $o.Y + $rowPlay)
Start-Sleep -Milliseconds 700
[HV]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 120
[HV]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Seconds 4
$play = Shot 'd_after_click_play'

Write-Output ''
Write-Output "reference      = $ref"
Write-Output "hover_settings = $hov"
Write-Output "click_settings = $clicked"
Write-Output "click_play     = $play"

[void][HV]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0003)
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
