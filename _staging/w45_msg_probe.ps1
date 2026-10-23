# w45_msg_probe.ps1 -- drive the game by POSTED MESSAGES and capture by PrintWindow.
#
# Why this shape. Three desktop-level facts wrecked every earlier attempt:
#   * the virtual desktop is 3840x1080 across two monitors, and the game can come up on the second
#     one, so client+origin coordinates produced x>2600 and the cursor never landed there;
#   * the cursor does not stay where SetCursorPos puts it;
#   * a maximized browser covers whichever monitor the game is on, so screen grabs photograph the
#     browser.
#
# Both problems are avoidable at the message level. MEASURED in the engine source: the deferred
# mouse-button handler takes its position from lParam and ClientToScreen it
# (WindowsApplication.cpp:3429-3432), so PostMessage places the click exactly where the caller says.
# PrintWindow with PW_RENDERFULLCONTENT captures a window's own pixels whether or not it is on top.
#
# The probe is deliberately blunt: post a move, then a click on the «Играть» row, then look. If the
# menu is gone, the packaged build is drivable; if it is still there, the defect is in the game.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'msg',
    [int]$RowX = 400,
    [int]$RowY = 152,
    [switch]$NoClick
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class MSG {
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }

    public static IntPtr LP(int x, int y) {
        return (IntPtr)((y << 16) | (x & 0xFFFF));
    }

    // PW_RENDERFULLCONTENT (2) makes PrintWindow work for D3D-backed windows. Returns null when the
    // window refuses, so a black frame is never mistaken for a dark scene.
    public static string Capture(IntPtr h, string path) {
        RECT cr;
        if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
        if (w <= 0 || hh <= 0) return null;
        using (Bitmap bmp = new Bitmap(w, hh, PixelFormat.Format32bppArgb)) {
            using (Graphics g = Graphics.FromImage(bmp)) {
                IntPtr hdc = g.GetHdc();
                bool ok = PrintWindow(h, hdc, 2);
                g.ReleaseHdc(hdc);
                if (!ok) return null;
            }
            bmp.Save(path, ImageFormat.Png);
        }
        return path;
    }
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"

Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
$cr = New-Object MSG+RECT
[void][MSG]::GetClientRect($h, [ref]$cr)
$wr = New-Object MSG+RECT
[void][MSG]::GetWindowRect($h, [ref]$wr)
Write-Output "window=$h waited=${i}s title='$($p.MainWindowTitle)'"
Write-Output "client=$($cr.Right)x$($cr.Bottom)  rect=($($wr.Left),$($wr.Top))-($($wr.Right),$($wr.Bottom))"
Start-Sleep -Seconds 8

$a = [MSG]::Capture($h, "$shots`_a_menu.png")
Write-Output "capture(a_menu) = $a"

if (-not $NoClick) {
    # Move first so Slate's pointer state and the row's hover agree with the press that follows.
    [void][MSG]::PostMessage($h, 0x0200, [IntPtr]::Zero, [MSG]::LP($RowX, $RowY))
    Start-Sleep -Milliseconds 150
    [void][MSG]::PostMessage($h, 0x0201, [IntPtr]1, [MSG]::LP($RowX, $RowY))
    Start-Sleep -Milliseconds 140
    [void][MSG]::PostMessage($h, 0x0202, [IntPtr]::Zero, [MSG]::LP($RowX, $RowY))
    Write-Output "posted move+click at client ($RowX,$RowY)"
    Start-Sleep -Seconds 6
    $b = [MSG]::Capture($h, "$shots`_b_after_click.png")
    Write-Output "capture(b_after_click) = $b"
}

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
