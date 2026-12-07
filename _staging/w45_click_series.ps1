# w45_click_series.ps1 -- how reliable is a synthetic click on a hovered row, and what state
# distinguishes a click that fires from one that is swallowed?
#
# Two packaged runs closed the front end on the first click (0 s), two did not close it at all
# (betafix2: 20 s of samples; clickretry1: two attempts, 16 s of samples). The one instrumented
# press that worked printed foreground=True. So this run presses SIX times, 4 s apart, and prints
# every time: the hover luminance (is the pointer landing?), the foreground state (can a press be
# an activation press?), the cursor read-back (did it warp?), and whether the front end left.
# Nothing here is wrapped in a function that also returns a value.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'clickseries',
    [int]$Attempts = 6
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FQ {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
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
    public static string ForegroundTitle() {
        IntPtr fg = GetForegroundWindow();
        StringBuilder sb = new StringBuilder(256); GetWindowText(fg, sb, 256);
        return "0x" + fg.ToInt64().ToString("X") + " '" + sb.ToString() + "'";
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
    $w = [FQ]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=0x$($h.ToInt64().ToString('X')) found_after=${i}s pid=$($p.Id) launched=$(Get-Date -Format 'HH:mm:ss')"
Start-Sleep -Seconds 6
[void][FQ]::ForceForeground($h)
Write-Output "## after_force foreground_is_game=$([FQ]::GetForegroundWindow() -eq $h) foreground=$([FQ]::ForegroundTitle())"

$wake = New-Object FQ+POINT; $wake.X = 30; $wake.Y = 690
[void][FQ]::ClientToScreen($h, [ref]$wake)
[void][FQ]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
[FQ]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FQ]::Down(); Start-Sleep -Milliseconds 90; [FQ]::Up()
Write-Output "## wake_click cursor=$([FQ]::Cursor()) foreground_is_game=$([FQ]::GetForegroundWindow() -eq $h)"

$prev = $null; $drawn = $false
for ($t = 0; $t -le 60; $t += 2) {
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FQ]::Capture($h, $f)) { continue }
    $txt = [FQ]::TextPixels($f, 40, 340, 55, 130, 180)
    Write-Output "## wake t=${t}s title_text_px=$txt"
    if ($txt -gt 1000) { $drawn = $true; if ($t -ge 2) { break } }
}
if (-not $drawn) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

$live = Join-Path $shotDir 'live.png'
[void][FQ]::Capture($h, $live)
$bandText = [FQ]::Bands($live, 200, 100, 320, 340)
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
$pt = New-Object FQ+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FQ]::ClientToScreen($h, [ref]$pt)
Write-Output "## target client=($cx,$cy) screen=($($pt.X),$($pt.Y))"

$closed = $false
for ($a = 1; $a -le $Attempts; $a++) {
    [void][FQ]::SetCursorPos($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 250
    [FQ]::MoveTo($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 900
    $shot = Join-Path $shotDir (('hover{0}.png' -f $a))
    [void][FQ]::Capture($h, $shot)
    $lum = [FQ]::Lum($shot, 400, $rows[0][0] + 35, $rows[0][1] + 27)
    $cur = [FQ]::Cursor()
    $fg = ([FQ]::GetForegroundWindow() -eq $h)
    $fgTitle = [FQ]::ForegroundTitle()
    [FQ]::Down(); Start-Sleep -Milliseconds 140; [FQ]::Up()
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('c{0}.png' -f $a))
    [void][FQ]::Capture($h, $f)
    $txt = [FQ]::TextPixels($f, 40, 340, 55, 130, 180)
    Write-Output "## attempt=$a hover_lum=$lum cursor=$cur foreground_is_game=$fg fg=$fgTitle title_text_px_after=$txt"
    if ($txt -lt 300) {
        $closed = $true
        Write-Output "## CLOSED_ON_ATTEMPT_$a"
        break
    }
}

if (-not $closed) { Write-Output "## NEVER_CLOSED_IN_${Attempts}_ATTEMPTS" }
$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
