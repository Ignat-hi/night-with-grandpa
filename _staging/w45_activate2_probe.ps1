# w45_activate2_probe.ps1 -- click only after proving the game window owns the point AND the foreground.
#
# WHY THIS EXISTS
# ---------------
# The previous run measured three facts that invalidate its own click:
#   * foreground_before = 329064, which is NOT the game window -- the probe never brought the game
#     forward, so the hardware click may have landed on whatever window was on top;
#   * hovering produced 60 px of change, and the baseline frame shows why: the Play row is ALREADY
#     highlighted at startup (ApplySlateFocus focuses the first row), so "hover" cannot be measured
#     against that baseline -- the 35 934 px the click appeared to cause was the whole scene dimming
#     as auto-exposure adapted, not the button changing state;
#   * the UIA tree has 0 descendants, so accessibility is not exposed in this build and UI Automation
#     cannot invoke anything. That route is closed by measurement, not by assumption.
#
# So this probe fixes the instrument before it touches the button:
#   1. WindowFromPoint is checked at the exact screen coordinate that will be clicked. That is the
#      direct statement "this click lands on the game", which hover pixels only implied.
#   2. The foreground is won and then VERIFIED (fg == game) before any click is judged. Windows eats
#      the first click on an inactive window to activate it, so the first click is treated as
#      activation and the second as the real one.
#   3. The press is captured between LEFTDOWN and LEFTUP, so "the press reached the widget" is
#      observed rather than inferred, and the release is captured separately.
#   4. Success is NOT judged by a pixel count: auto-exposure moves ~35 000 px on its own. Each
#      capture is saved and read by eye, and the only numeric claim made is the scene drift that
#      separates a paused world (0 px) from a running night.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page and a Cyrillic literal
# would truncate a string and fail on an unrelated line.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'act2',
    [int]$RowX = 400,
    [int]$RowY = 152,
    [int]$SettleSeconds = 15
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class A2 {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint flags);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public MOUSEINPUT mi; }

    static INPUT Move(int sx, int sy) {
        INPUT a = new INPUT();
        a.type = 0;
        a.mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a.mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a.mi.dwFlags = 0x0001 | 0x8000 | 0x4000;      // MOVE | ABSOLUTE | VIRTUALDESK
        return a;
    }
    static INPUT Btn(uint flag) {
        INPUT a = new INPUT();
        a.type = 0;
        a.mi.dwFlags = flag;                          // 0x0002 down, 0x0004 up
        return a;
    }
    public static void MoveTo(int sx, int sy) {
        INPUT[] a = new INPUT[1]; a[0] = Move(sx, sy);
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Down() {
        INPUT[] a = new INPUT[1]; a[0] = Btn(0x0002);
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Up() {
        INPUT[] a = new INPUT[1]; a[0] = Btn(0x0004);
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static long RootAt(int sx, int sy) {
        POINT p; p.X = sx; p.Y = sy;
        IntPtr w = WindowFromPoint(p);
        IntPtr r = GetAncestor(w, 2);                 // GA_ROOT
        return r.ToInt64();
    }
    public static string Capture(IntPtr h, string path) {
        RECT cr;
        if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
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
    public static long Diff(string pa, string pb, int x0, int x1, int y0, int y1) {
        using (Bitmap a = new Bitmap(pa))
        using (Bitmap b = new Bitmap(pb)) {
            long n = 0;
            for (int y = y0; y < y1 && y < a.Height && y < b.Height; y++)
                for (int x = x0; x < x1 && x < a.Width && x < b.Width; x++) {
                    Color ca = a.GetPixel(x, y), cb = b.GetPixel(x, y);
                    if (Math.Abs(ca.R - cb.R) > 8 || Math.Abs(ca.G - cb.G) > 8 || Math.Abs(ca.B - cb.B) > 8) n++;
                }
            return n;
        }
    }
}
"@

$shotDir = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shotDir | Out-Null

Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) pid=$($p.Id)"
Start-Sleep -Seconds $SettleSeconds

$cr = New-Object A2+RECT; [void][A2]::GetClientRect($h, [ref]$cr)
$cw = $cr.Right - $cr.Left; $ch = $cr.Bottom - $cr.Top
$pt = New-Object A2+POINT; $pt.X = $RowX; $pt.Y = $RowY
[void][A2]::ClientToScreen($h, [ref]$pt)
Write-Output "## client ${cw}x${ch} target_client=($RowX,$RowY) target_screen=($($pt.X),$($pt.Y))"

# WIN THE FOREGROUND, then prove it. Every mechanism here has failed at least once alone; together
# they cover the OS foreground lock and the thread-input isolation that causes it.
$gameTid = [A2]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
$myTid = [A2]::GetCurrentThreadId()
[void][A2]::AttachThreadInput($myTid, $gameTid, $true)
[void][A2]::BringWindowToTop($h)
[void][A2]::SetForegroundWindow($h)
[void][A2]::SetFocus($h)
[A2]::SwitchToThisWindow($h, $true)
[void][A2]::AttachThreadInput($myTid, $gameTid, $false)
Start-Sleep -Milliseconds 800

$fg = [A2]::GetForegroundWindow()
$rootAt = [A2]::RootAt($pt.X, $pt.Y)
Write-Output "## foreground=$($fg.ToInt64()) is_game=$($fg -eq $h)"
Write-Output "## window_from_point_root=$rootAt is_game=$($rootAt -eq $h.ToInt64())  (THE control: this is the window that will receive the click)"

if ($fg -ne $h) {
    # A click on an inactive window is eaten by Windows to activate it. Use that deliberately.
    Write-Output '## activating with a click on the row (expected to be consumed)'
    [A2]::MoveTo($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 300
    [A2]::Down(); Start-Sleep -Milliseconds 60; [A2]::Up()
    Start-Sleep -Milliseconds 900
    $fg = [A2]::GetForegroundWindow()
    Write-Output "## foreground_after_activation_click=$($fg.ToInt64()) is_game=$($fg -eq $h)"
}

[void][A2]::SetCursorPos($pt.X, $pt.Y)
Start-Sleep -Milliseconds 250
$now = New-Object A2+POINT; [void][A2]::GetCursorPos([ref]$now)
Write-Output "## cursor_now=($($now.X),$($now.Y)) wants=($($pt.X),$($pt.Y))"

# PRESS captured while held, so delivery is observed rather than inferred.
$b0 = Join-Path $shotDir 'b0_before.png';  [void][A2]::Capture($h, $b0)
[A2]::MoveTo($pt.X, $pt.Y)
Start-Sleep -Milliseconds 350
$b1 = Join-Path $shotDir 'b1_hover.png';   [void][A2]::Capture($h, $b1)
[A2]::Down()
Start-Sleep -Milliseconds 250
$b2 = Join-Path $shotDir 'b2_pressed.png'; [void][A2]::Capture($h, $b2)
[A2]::Up()
Start-Sleep -Milliseconds 600
$b3 = Join-Path $shotDir 'b3_released.png'; [void][A2]::Capture($h, $b3)
Start-Sleep -Seconds 3
$b4 = Join-Path $shotDir 'b4_after3s.png'; [void][A2]::Capture($h, $b4)

Write-Output "## diff before->hover   $([A2]::Diff($b0,$b1,0,$cw,90,280)) px"
Write-Output "## diff hover->pressed  $([A2]::Diff($b1,$b2,0,$cw,90,280)) px"
Write-Output "## diff pressed->released $([A2]::Diff($b2,$b3,0,$cw,90,280)) px"
Write-Output "## (these are for the eye, not for a verdict: auto-exposure moves ~35000 px by itself)"

# The question that matters: is the world ticking?
$s1 = Join-Path $shotDir 'b5_scene_t0.png'; [void][A2]::Capture($h, $s1)
Start-Sleep -Seconds 20
$s2 = Join-Path $shotDir 'b6_scene_t20.png'; [void][A2]::Capture($h, $s2)
Write-Output "## scene_drift_20s_px=$([A2]::Diff($s1,$s2,0,$cw,320,700)) of $((700-320)*$cw)"

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
