# w45_click5.ps1 -- win the foreground WITHOUT clicking, then press and watch the press style.
#
# THE MEASUREMENTS THIS IS BUILT ON (all from this session, all on the packaged build):
#   * the front end paints its rows at CLIENT y 135..164 / 167..196 / 204..234 -- the capture image
#     includes the 31 px title bar, so client = image - 31. The packaged palette is Slab 64 /
#     SlabHovered 90 / SlabPressed 44, and hover was MEASURED at 90.4 in this build.
#   * every prior attempt clicked first and hovered second, and a click on an inactive window makes
#     Windows activate it. After that click, hover measured 64.1 -- i.e. DEAD -- which is what a stuck
#     pointer capture looks like, and SButton.cpp:424/438 refuses the click when hover is false.
#   * in -game mode the FIRST click on the Play row closed the menu and the night started
#     ("menu play RESUMED a night already in progress", 6 cutscene events, threat navigating).
#     So a first click is enough when nothing has poisoned the pointer state first.
#
# So this probe tries the one ordering not yet tried: get the foreground with NO click at all (Alt tap
# plus AttachThreadInput, the documented way around the foreground lock), VERIFY it, verify hover at
# 90, and only then press once. The press is captured while held, so SlabPressed (44) is direct
# evidence that the press reached SButton -- and the burst afterwards says whether the menu closed.
#
# Menu presence is measured as BRIGHT TEXT PIXELS in the title band (near-white glyphs, threshold 180),
# not as a frame difference: auto-exposure cannot turn text off.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'click5',
    [int]$SettleSeconds = 18,
    [int]$Row = 0
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class CK {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint flags);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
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
    // The documented way past the foreground lock: a synthetic Alt tap authorises the calling thread
    // to change the foreground window, and AttachThreadInput covers the thread-input isolation.
    public static bool ForceForeground(IntPtr h) {
        keybd_event(0x12, 0, 0, IntPtr.Zero);          // VK_MENU down
        keybd_event(0x12, 0, 2, IntPtr.Zero);          // VK_MENU up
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
    public static long RootAt(int sx, int sy) { POINT p; p.X = sx; p.Y = sy; return GetAncestor(WindowFromPoint(p), 2).ToInt64(); }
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
            for (int y = y0; y <= y1; y++) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (s / n).ToString("F1");
        }
    }
    // Near-white glyph count: the menu's title and row labels are near-white; the scene is not.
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
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [CK]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"
Start-Sleep -Seconds $SettleSeconds

$cr = New-Object CK+RECT; [void][CK]::GetClientRect($h, [ref]$cr)
$cw = $cr.Right - $cr.Left

# FOREGROUND WITH NO CLICK.
$fgBefore = [CK]::GetForegroundWindow()
$ok = [CK]::ForceForeground($h)
Start-Sleep -Milliseconds 700
$fgAfter = [CK]::GetForegroundWindow()
Write-Output "## foreground_before=$($fgBefore.ToInt64()) setforeground_returned=$ok foreground_after=$($fgAfter.ToInt64()) is_game=$($fgAfter -eq $h)"
Write-Output "## NO_CLICK_SENT_YET=True"

$pre = Join-Path $shotDir 'f0_start.png'
[void][CK]::Capture($h, $pre)
$bandText = [CK]::Bands($pre, 200, 100, 320, 340)
Write-Output "## image $bandText"
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) { $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value; if (($y1 - $y0) -ge 18) { $rows += ,@(($y0 - 31), ($y1 - 31)) } }
Write-Output "## rows_client=$($rows.Count) (client = image - 31)"
for ($j = 0; $j -lt $rows.Count; $j++) { Write-Output "##   row[$j] client $($rows[$j][0])..$($rows[$j][1]) center=$([int](($rows[$j][0]+$rows[$j][1])/2))" }
if ($rows.Count -lt 3) { Write-Output '## FEWER_THAN_THREE_ROWS'; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }

$cy = [int](($rows[$Row][0] + $rows[$Row][1]) / 2)
$pt = New-Object CK+POINT; $pt.X = 400; $pt.Y = $cy
[void][CK]::ClientToScreen($h, [ref]$pt)
Write-Output "## target row[$Row] client=(400,$cy) screen=($($pt.X),$($pt.Y)) window_at_point_is_game=$([CK]::RootAt($pt.X, $pt.Y) -eq $h.ToInt64())"

# Park off the rows, then hover, so hover is earned rather than inherited.
$park = New-Object CK+POINT; $park.X = 200; $park.Y = 600
[void][CK]::ClientToScreen($h, [ref]$park)
[CK]::MoveTo($park.X, $park.Y); Start-Sleep -Milliseconds 900
$f1 = Join-Path $shotDir 'f1_parked.png'; [void][CK]::Capture($h, $f1)
$parked = @(); for ($j = 0; $j -lt 3; $j++) { $parked += [CK]::Lum($f1, 400, $rows[$j][0] + 31 + 4, $rows[$j][1] + 31 - 4) }
Write-Output "## parked rows Play=$($parked[0]) Settings=$($parked[1]) Exit=$($parked[2])"

[CK]::MoveTo($pt.X, $pt.Y); Start-Sleep -Milliseconds 1100
$f2 = Join-Path $shotDir 'f2_hover.png'; [void][CK]::Capture($h, $f2)
$hov = @(); for ($j = 0; $j -lt 3; $j++) { $hov += [CK]::Lum($f2, 400, $rows[$j][0] + 31 + 4, $rows[$j][1] + 31 - 4) }
Write-Output "## hover  rows Play=$($hov[0]) Settings=$($hov[1]) Exit=$($hov[2])   (64 slab / 90 hovered / 44 pressed)"
$brightest = 0; for ($j = 1; $j -lt 3; $j++) { if ([double]$hov[$j] -gt [double]$hov[$brightest]) { $brightest = $j } }
Write-Output "## hover_brightest_row=$brightest expected=$Row"

# Press and hold, so SlabPressed (44) is observed rather than inferred.
[CK]::MoveTo($pt.X, $pt.Y); Start-Sleep -Milliseconds 150
[CK]::Down(); Start-Sleep -Milliseconds 320
$f3 = Join-Path $shotDir 'f3_pressed.png'; [void][CK]::Capture($h, $f3)
$prs = @(); for ($j = 0; $j -lt 3; $j++) { $prs += [CK]::Lum($f3, 400, $rows[$j][0] + 31 + 4, $rows[$j][1] + 31 - 4) }
Write-Output "## press  rows Play=$($prs[0]) Settings=$($prs[1]) Exit=$($prs[2])"
[CK]::Up()
Write-Output '## released'

# Burst: does the menu close? Text pixels in the title band answer that.
for ($k = 0; $k -lt 12; $k++) {
    Start-Sleep -Milliseconds 400
    $f = Join-Path $shotDir ("f4_burst{0:d2}.png" -f $k)
    [void][CK]::Capture($h, $f)
    $txt = [CK]::TextPixels($f, 40, 340, 55, 130, 180)
    $rowL = [CK]::Lum($f, 400, $rows[0][0] + 31 + 4, $rows[0][1] + 31 - 4)
    Write-Output "## burst $k  title_text_px=$txt  Play_row_lum=$rowL"
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
