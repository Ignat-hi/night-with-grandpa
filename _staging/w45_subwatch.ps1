# w45_subwatch.ps1 -- does a SUBTITLE ever appear in the packaged build?
#
# 6.8 recorded `subtitle_band_text_px=0` in 19 nightly samples and blamed the sampling schedule: the
# intro cutscene defers until the front end closes, so its four voice lines fire in the first seconds
# after PLAY and the nightly sampling began ~30 s later. The two torch frames of the 2026-10-25 gate
# are captured INSIDE that window (+2 s and +4 s) and are also empty, so the schedule explanation is
# not enough. This samples the subtitle band every ~700 ms for ~20 s from the instant PLAY lands, so
# the window in which a subtitle could be on screen is covered densely rather than argued about.
#
# Positive control for the instrument in the same process: the front end's title measures 2055 px at
# the same threshold on the same window, so "0" here cannot be a broken counter.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'subwatch',
    [int]$Samples = 30
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FB {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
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
            uint p;
            GetWindowThreadProcessId(h, out p);
            if (p == pid && IsWindowVisible(h)) {
                StringBuilder sb = new StringBuilder(256);
                GetClassName(h, sb, 256);
                if (sb.ToString() == "UnrealWindow") { found = h.ToInt64(); return false; }
            }
            return true;
        }, IntPtr.Zero);
        return found;
    }
    public static bool ForceForeground(IntPtr h) {
        keybd_event(0x12, 0, 0, IntPtr.Zero);
        keybd_event(0x12, 0, 2, IntPtr.Zero);
        IntPtr fg = GetForegroundWindow();
        uint fgTid = GetWindowThreadProcessId(fg, IntPtr.Zero);
        uint gameTid = GetWindowThreadProcessId(h, IntPtr.Zero);
        uint myTid = GetCurrentThreadId();
        AttachThreadInput(myTid, fgTid, true);
        AttachThreadInput(myTid, gameTid, true);
        bool ok = SetForegroundWindow(h);
        BringWindowToTop(h);
        SetFocus(h);
        AttachThreadInput(myTid, gameTid, false);
        AttachThreadInput(myTid, fgTid, false);
        return ok;
    }
    public static void MoveTo(int sx, int sy) {
        INPUT[] a = new INPUT[1];
        a[0].type = 0;
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Down() { INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0002; SendInput(1, a, Marshal.SizeOf(typeof(INPUT))); }
    public static void Up()   { INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0004; SendInput(1, a, Marshal.SizeOf(typeof(INPUT))); }
    public static void Key(byte vk, bool down) { keybd_event(vk, 0, down ? (uint)0 : (uint)2, IntPtr.Zero); }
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
    public static string Bands(string path, int x, int y0, int y1, int bgY) {
        using (Bitmap b = new Bitmap(path)) {
            int bg = (int)(0.299 * b.GetPixel(x, bgY).R + 0.587 * b.GetPixel(x, bgY).G + 0.114 * b.GetPixel(x, bgY).B);
            StringBuilder sb = new StringBuilder();
            int start = -1;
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
    public static double Mean(string path) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; long n = 0;
            for (int y = 31; y < b.Height; y += 2)
                for (int x = 0; x < b.Width; x += 2) {
                    Color c = b.GetPixel(x, y);
                    s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++;
                }
            return n == 0 ? 0 : s / n;
        }
    }
    public static long Diff(string a, string b) {
        using (Bitmap x = new Bitmap(a))
        using (Bitmap y = new Bitmap(b)) {
            if (x.Width != y.Width || x.Height != y.Height) return -1;
            long n = 0;
            for (int j = 0; j < y.Height; j += 2)
                for (int i = 0; i < x.Width; i += 2)
                    if (x.GetPixel(i, j).ToArgb() != y.GetPixel(i, j).ToArgb()) n++;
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
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [FB]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=0x$($h.ToInt64().ToString('X')) found_after=${i}s pid=$($p.Id)"
Start-Sleep -Seconds 6

for ($k = 0; $k -lt 30; $k++) {
    if ([FB]::GetForegroundWindow() -eq $h) { break }
    [void][FB]::ForceForeground($h); Start-Sleep -Milliseconds 300
}
Write-Output "## foreground_before_wake=$([FB]::GetForegroundWindow() -eq $h)"

$wake = New-Object FB+POINT; $wake.X = 30; $wake.Y = 690
[void][FB]::ClientToScreen($h, [ref]$wake)
[void][FB]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
[FB]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FB]::Down(); Start-Sleep -Milliseconds 90; [FB]::Up()

$drawn = $false
for ($t = 0; $t -le 60; $t += 2) {
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FB]::Capture($h, $f)) { continue }
    $txt = [FB]::TextPixels($f, 40, 340, 55, 130, 180)
    Write-Output "## wake t=${t}s title_text_px=$txt"
    if ($txt -gt 1000) { $drawn = $true; if ($t -ge 2) { break } }
}
if (-not $drawn) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

$live = Join-Path $shotDir 'live.png'
[void][FB]::Capture($h, $live)
$bandText = [FB]::Bands($live, 200, 100, 320, 340)
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## image $bandText rows_client=$($rows.Count)"
if ($rows.Count -lt 1) { Write-Output '## NO_ROWS'; Stop-Process -Id $p.Id -Force; exit 1 }

$cx = 400
$cy = [int](($rows[0][0] + $rows[0][1]) / 2)
$pt = New-Object FB+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FB]::ClientToScreen($h, [ref]$pt)
[void][FB]::SetCursorPos($pt.X, $pt.Y)
Start-Sleep -Milliseconds 200
[FB]::MoveTo($pt.X, $pt.Y)
Start-Sleep -Milliseconds 900
$hoverShot = Join-Path $shotDir 'hover.png'
[void][FB]::Capture($h, $hoverShot)
Write-Output "## hover Play=$([FB]::Lum($hoverShot, 400, $rows[0][0] + 35, $rows[0][1] + 27)) title_text_px=$([FB]::TextPixels($hoverShot, 40, 340, 55, 130, 180))"

[FB]::Down(); Start-Sleep -Milliseconds 150; [FB]::Up()
Write-Output '## CLICKED Play'

# Dense sampling of the subtitle band. Two bands are measured: the receipt's band (x 200..1080,
# y 600..700) and a wider lower-third (x 160..1120, y 480..715), so a subtitle drawn higher than the
# first band cannot be missed.
$hits = 0
for ($s = 0; $s -lt $Samples; $s++) {
    $f = Join-Path $shotDir (('s{0:d3}.png' -f $s))
    if (-not [FB]::Capture($h, $f)) { continue }
    $narrow = [FB]::TextPixels($f, 200, 1080, 600, 700, 200)
    $wide = [FB]::TextPixels($f, 160, 1120, 480, 715, 200)
    $title = [FB]::TextPixels($f, 40, 340, 55, 130, 180)
    $flag = ''
    if ($narrow -gt 50 -or $wide -gt 50) { $hits++; $flag = '  <== TEXT IN THE BAND' }
    Write-Output "## sub s=$s narrow=$narrow wide=$wide title_text_px=$title mean=$([math]::Round([FB]::Mean($f),2))$flag"
    Start-Sleep -Milliseconds 500
}
Write-Output "## SUBTITLE_BAND_HITS=$hits"
$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
