# w45_focus_click.ps1 -- is the press eaten because the game lost the FOREGROUND, or is the path dead?
#
# The asymmetry to explain: mouse MOVES arrive (row 0 measures 64.0 with the pointer away and 90.0
# hovered) while the press+release fire nothing. Windows sends WM_MOUSEMOVE to the window under the
# cursor regardless of activation, but a button press on an inactive window is subject to activation
# and can be consumed. So: print the foreground state AT THE PRESS, re-assert it if it is wrong, and
# click again. No helper function may Write-Output - that bug ate the diagnostic last run.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'focusclick'
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FF {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public MOUSEINPUT mi; }

    public static long FindWindowByPid(uint pid) {
        long found = 0;
        EnumWindows(delegate(IntPtr h, IntPtr l) {
            uint p; GetWindowThreadProcessId(h, out p);
            if (p == pid && IsWindowVisible(h)) {
                StringBuilder sb = new StringBuilder(256); GetClassName(h, sb, 256);
                if (sb.ToString() == "UnrealWindow") { found = h.ToInt64(); return false; }
            }
            return true;
        }, IntPtr.Zero);
        return found;
    }
    public static string Describe(IntPtr h) {
        StringBuilder sb = new StringBuilder(256); GetWindowText(h, sb, 256);
        return "0x" + h.ToInt64().ToString("X") + " title='" + sb.ToString() + "'";
    }
    public static bool ForceForeground(IntPtr h) {
        keybd_event(0x12, 0, 0, IntPtr.Zero); keybd_event(0x12, 0, 2, IntPtr.Zero);
        IntPtr fg = GetForegroundWindow();
        uint fgTid = GetWindowThreadProcessId(fg, IntPtr.Zero);
        uint gameTid = GetWindowThreadProcessId(h, IntPtr.Zero);
        uint myTid = GetCurrentThreadId();
        AttachThreadInput(myTid, fgTid, true); AttachThreadInput(myTid, gameTid, true);
        bool ok = SetForegroundWindow(h); BringWindowToTop(h); SetFocus(h);
        AttachThreadInput(myTid, gameTid, false); AttachThreadInput(myTid, fgTid, false);
        return ok;
    }
    public static void MoveTo(int sx, int sy) {
        INPUT[] a = new INPUT[1]; a[0].type = 0;
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Down() { INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0002; SendInput(1, a, Marshal.SizeOf(typeof(INPUT))); }
    public static void Up()   { INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0004; SendInput(1, a, Marshal.SizeOf(typeof(INPUT))); }
    public static string Cursor() { POINT p; GetCursorPos(out p); return p.X + "," + p.Y; }
    public static string Capture(IntPtr h, string path) {
        RECT cr; if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
        using (Bitmap bmp = new Bitmap(w, hh, PixelFormat.Format32bppArgb)) {
            using (Graphics g = Graphics.FromImage(bmp)) {
                IntPtr hdc = g.GetHdc(); bool ok = PrintWindow(h, hdc, 2); g.ReleaseHdc(hdc);
                if (!ok) return null;
            }
            bmp.Save(path, ImageFormat.Png);
        }
        return path;
    }
    public static string Bands(string path, int x, int y0, int y1, int bgY) {
        using (Bitmap b = new Bitmap(path)) {
            int bg = (int)(0.299 * b.GetPixel(x, bgY).R + 0.587 * b.GetPixel(x, bgY).G + 0.114 * b.GetPixel(x, bgY).B);
            StringBuilder sb = new StringBuilder(); int start = -1;
            for (int y = y0; y <= y1; y++) {
                Color c = b.GetPixel(x, y);
                int l = (int)(0.299 * c.R + 0.587 * c.G + 0.114 * c.B);
                if (l > bg + 6 && start < 0) start = y;
                if (l <= bg + 6 && start >= 0) { sb.Append(start + "-" + (y - 1) + ";"); start = -1; }
            }
            if (start >= 0) sb.Append(start + "-" + y1 + ";");
            return "bg=" + bg + " bands=" + sb.ToString();
        }
    }
    public static string Lum(string path, int x, int y0, int y1) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; int n = 0;
            for (int y = y0; y <= y1 && y < b.Height; y++) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (n == 0 ? "n/a" : (s / n).ToString("F1"));
        }
    }
    public static long TextPixels(string path, int x0, int x1, int y0, int y1, int thr) {
        using (Bitmap b = new Bitmap(path)) {
            long n = 0;
            for (int y = y0; y < y1 && y < b.Height; y++)
                for (int x = x0; x < x1 && x < b.Width; x++) {
                    Color c = b.GetPixel(x, y);
                    if (0.299 * c.R + 0.587 * c.G + 0.114 * c.B > thr) n++;
                }
            return n;
        }
    }
}
"@

$shotDir = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shotDir | Out-Null
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 3

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [FF]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$([FF]::Describe($h)) found_after=${i}s pid=$($p.Id)"
Start-Sleep -Seconds 6
[void][FF]::ForceForeground($h)
Write-Output "## after_force foreground_is_game=$([FF]::GetForegroundWindow() -eq $h)"

$wake = New-Object FF+POINT; $wake.X = 30; $wake.Y = 690
[void][FF]::ClientToScreen($h, [ref]$wake)
[void][FF]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
[FF]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FF]::Down(); Start-Sleep -Milliseconds 90; [FF]::Up()
Write-Output "## wake_click cursor=$([FF]::Cursor())"

$prev = $null; $drawn = $false
for ($t = 0; $t -le 60; $t += 2) {
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FF]::Capture($h, $f)) { continue }
    $txt = [FF]::TextPixels($f, 40, 340, 55, 130, 180)
    Write-Output "## wake t=${t}s title_text_px=$txt"
    if ($txt -gt 1000) { $drawn = $true; if ($t -ge 2) { break } }
}
if (-not $drawn) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

$live = Join-Path $shotDir 'live.png'
[void][FF]::Capture($h, $live)
$bandText = [FF]::Bands($live, 200, 100, 320, 340)
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## image $bandText rows_client=$($rows.Count)"

$cx = 400
$cy = [int](($rows[0][0] + $rows[0][1]) / 2)
$pt = New-Object FF+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FF]::ClientToScreen($h, [ref]$pt)
Write-Output "## target client=($cx,$cy) screen=($($pt.X),$($pt.Y))"

# --- attempt 1: pointer only, foreground state printed AT THE PRESS
[void][FF]::SetCursorPos($pt.X, $pt.Y)
Start-Sleep -Milliseconds 200
[FF]::MoveTo($pt.X, $pt.Y)
Start-Sleep -Milliseconds 900
$h1 = Join-Path $shotDir 'hover1.png'
[void][FF]::Capture($h, $h1)
$lum1 = [FF]::Lum($h1, 400, $rows[0][0] + 35, $rows[0][1] + 27)
$fgBefore = ([FF]::GetForegroundWindow() -eq $h)
Write-Output "## attempt1 hover_lum=$lum1 cursor=$([FF]::Cursor()) foreground_is_game_at_press=$fgBefore"
[FF]::Down(); Start-Sleep -Milliseconds 140; [FF]::Up()
$closed = $false
for ($t = 0; $t -le 6; $t += 2) {
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('c1_{0:d3}.png' -f $t))
    [void][FF]::Capture($h, $f)
    $txt = [FF]::TextPixels($f, 40, 340, 55, 130, 180)
    Write-Output "## attempt1 t=${t}s title_text_px=$txt"
    if ($txt -lt 300) { Write-Output "## CLOSED_ON_ATTEMPT1_AT=${t}s"; $closed = $true; break }
}
if (-not $closed) {
    # --- attempt 2: re-assert the foreground FIRST, so the press cannot be an activation press
    Write-Output "## attempt1 failed; foreground_is_game_now=$([FF]::GetForegroundWindow() -eq $h) reasserting"
    [void][FF]::ForceForeground($h)
    [void][FF]::SwitchToThisWindow($h, $true)
    Start-Sleep -Milliseconds 600
    Write-Output "## after_reassert foreground_is_game=$([FF]::GetForegroundWindow() -eq $h) cursor=$([FF]::Cursor())"
    [void][FF]::SetCursorPos($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 300
    [FF]::MoveTo($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 900
    $h2 = Join-Path $shotDir 'hover2.png'
    [void][FF]::Capture($h, $h2)
    Write-Output "## attempt2 hover_lum=$([FF]::Lum($h2, 400, $rows[0][0] + 35, $rows[0][1] + 27)) foreground_is_game_at_press=$([FF]::GetForegroundWindow() -eq $h)"
    [FF]::Down(); Start-Sleep -Milliseconds 140; [FF]::Up()
    for ($t = 0; $t -le 8; $t += 2) {
        Start-Sleep -Seconds 2
        $f = Join-Path $shotDir (('c2_{0:d3}.png' -f $t))
        [void][FF]::Capture($h, $f)
        $txt = [FF]::TextPixels($f, 40, 340, 55, 130, 180)
        Write-Output "## attempt2 t=${t}s title_text_px=$txt"
        if ($txt -lt 300) { Write-Output "## CLOSED_ON_ATTEMPT2_AT=${t}s"; $closed = $true; break }
    }
}
if (-not $closed) { Write-Output '## NEITHER_ATTEMPT_CLOSED (foreground re-asserted on the second)' }
$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
