# w45_fast_click.ps1 -- did the click never fire, or did the screen close and come BACK?
#
# Every previous probe sampled title_text_px every 2 s. If the front end closes and something
# re-presents it inside 2 s, that instrument reports "still drawn" and cannot tell the two apart -
# and they are different defects: (a) the press is not delivered, (b) the press is delivered and the
# MenuSystem re-opens the screen. This samples as fast as PrintWindow allows for 4 s after the press
# and prints the whole series, with the scrim's mean luminance alongside (the veil is mean ~42 up and
# ~5 down, so it tracks the same fact on a second channel).

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'fastclick',
    [int]$Frames = 24
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FR {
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
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public MOUSEINPUT mi; }

    public static Bitmap Grab(IntPtr h) {
        RECT cr; if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
        Bitmap bmp = new Bitmap(w, hh, PixelFormat.Format32bppArgb);
        using (Graphics g = Graphics.FromImage(bmp)) {
            IntPtr hdc = g.GetHdc(); PrintWindow(h, hdc, 2); g.ReleaseHdc(hdc);
        }
        return bmp;
    }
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
    // one pass over the title box: bright-pixel count and mean, in a single bitmap
    public static string Box(Bitmap b) {
        long bright = 0; double s = 0; int n = 0;
        for (int y = 55; y < 130 && y < b.Height; y++)
            for (int x = 40; x < 340 && x < b.Width; x++) {
                Color c = b.GetPixel(x, y);
                double l = 0.299 * c.R + 0.587 * c.G + 0.114 * c.B;
                s += l; n++;
                if (l > 180) bright++;
            }
        return bright + "," + (n == 0 ? 0 : s / n).ToString("F1");
    }
    public static void Save(Bitmap b, string path) { b.Save(path, ImageFormat.Png); }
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
    $w = [FR]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=0x$($h.ToInt64().ToString('X')) found_after=${i}s pid=$($p.Id) launched=$(Get-Date -Format 'HH:mm:ss')"
Start-Sleep -Seconds 6

$fgOk = $false
for ($k = 0; $k -lt 30; $k++) {
    if ([FR]::GetForegroundWindow() -eq $h) { $fgOk = $true; break }
    [void][FR]::ForceForeground($h)
    Start-Sleep -Milliseconds 300
}
Write-Output "## foreground_before_wake=$fgOk"

$wake = New-Object FR+POINT; $wake.X = 30; $wake.Y = 690
[void][FR]::ClientToScreen($h, [ref]$wake)
[void][FR]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
[FR]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FR]::Down(); Start-Sleep -Milliseconds 90; [FR]::Up()

$drawn = $false
for ($t = 0; $t -le 60; $t += 2) {
    Start-Sleep -Seconds 2
    $b = [FR]::Grab($h)
    if ($null -eq $b) { continue }
    $box = [FR]::Box($b); $b.Dispose()
    $parts = $box.Split(',')
    Write-Output "## wake t=${t}s title_text_px=$($parts[0]) title_mean=$($parts[1])"
    if ([long]$parts[0] -gt 1000) { $drawn = $true; if ($t -ge 2) { break } }
}
if (-not $drawn) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

$live = Join-Path $shotDir 'live.png'
$b = [FR]::Grab($h); [FR]::Save($b, $live); $b.Dispose()
$bandText = [FR]::Bands($live, 200, 100, 320, 340)
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($bb in $m) {
    $y0 = [int]$bb.Groups[1].Value; $y1 = [int]$bb.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## image $bandText rows_client=$($rows.Count)"

$cx = 400
$cy = [int](($rows[0][0] + $rows[0][1]) / 2)
$pt = New-Object FR+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FR]::ClientToScreen($h, [ref]$pt)

$fgOk = $false
for ($k = 0; $k -lt 30; $k++) {
    if ([FR]::GetForegroundWindow() -eq $h) { $fgOk = $true; break }
    [void][FR]::ForceForeground($h)
    Start-Sleep -Milliseconds 300
}
[void][FR]::SetCursorPos($pt.X, $pt.Y)
Start-Sleep -Milliseconds 200
[FR]::MoveTo($pt.X, $pt.Y)
Start-Sleep -Milliseconds 900
$hov = Join-Path $shotDir 'hover.png'
$b = [FR]::Grab($h); [FR]::Save($b, $hov); $b.Dispose()
$lum = [FR]::Lum($hov, 400, $rows[0][0] + 35, $rows[0][1] + 27)
Write-Output "## hover_lum=$lum foreground_at_press=$fgOk cursor=$([FR]::Cursor())"

[FR]::Down()
Start-Sleep -Milliseconds 140
[FR]::Up()

# ---- 4 s of frames as fast as PrintWindow allows, from the instant of the release.
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$minBright = [long]::MaxValue
$minAt = -1
for ($f = 0; $f -lt $Frames; $f++) {
    $b = [FR]::Grab($h)
    if ($null -eq $b) { continue }
    $box = [FR]::Box($b)
    $ms = [int]$sw.ElapsedMilliseconds
    if ($f -eq 0 -or $f -eq 3 -or $f -eq 8 -or $f -eq $Frames - 1) {
        [FR]::Save($b, (Join-Path $shotDir (('f{0:d2}.png' -f $f))))
    }
    $b.Dispose()
    $parts = $box.Split(',')
    $bright = [long]$parts[0]
    if ($bright -lt $minBright) { $minBright = $bright; $minAt = $ms }
    Write-Output "## f=$f ms=$ms title_text_px=$bright title_mean=$($parts[1])"
    if ($ms -gt 4000) { break }
}
Write-Output "## min_title_text_px=$minBright at_ms=$minAt"
if ($minBright -lt 300) {
    Write-Output '## FRONT_END_DID_LEAVE (it was closed at some point inside the sampled window)'
} else {
    Write-Output '## FRONT_END_NEVER_LEFT_IN_4S (no frame shows a closed front end)'
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
