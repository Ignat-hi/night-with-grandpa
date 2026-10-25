# w45_press_state.ps1 -- is the PRESS reaching Slate, or is only the release/click lost?
#
# The row's own luminance is a three-state instrument, measured earlier this session:
#   idle 64.0  ->  hovered 90.0  ->  pressed ~44
# So hold the button down and capture: ~44 proves the press was delivered to the widget, 90 proves
# only the pointer arrived, 64 proves neither. That single reading separates "the press never lands"
# from "the press lands and the click does not fire", which no post-hoc "still drawn" sample can do.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'pressstate',
    # Extra command-line tokens for the target, space separated. Used to run the Development game
    # binary with its .uproject and -abslog, which is the only build that can name the branch
    # ConfirmPlay took. No -log: that opens a console window that steals the foreground.
    [string]$ExtraArgs = ''
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FP {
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
    public static string GrabSave(IntPtr h, string path) {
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

$extra = @()
if ($ExtraArgs) { $extra = $ExtraArgs -split '\s+' | Where-Object { $_ -ne '' } }
$p = Start-Process -FilePath $Exe -ArgumentList (@($extra) + @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash')) -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [FP]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=0x$($h.ToInt64().ToString('X')) found_after=${i}s pid=$($p.Id) launched=$(Get-Date -Format 'HH:mm:ss')"
Start-Sleep -Seconds 6

for ($k = 0; $k -lt 30; $k++) {
    if ([FP]::GetForegroundWindow() -eq $h) { break }
    [void][FP]::ForceForeground($h)
    Start-Sleep -Milliseconds 300
}
Write-Output "## foreground_before_wake=$([FP]::GetForegroundWindow() -eq $h)"

$wake = New-Object FP+POINT; $wake.X = 30; $wake.Y = 690
[void][FP]::ClientToScreen($h, [ref]$wake)
[void][FP]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
[FP]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FP]::Down(); Start-Sleep -Milliseconds 90; [FP]::Up()

$drawn = $false
for ($t = 0; $t -le 60; $t += 2) {
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FP]::GrabSave($h, $f)) { continue }
    $txt = [FP]::TextPixels($f, 40, 340, 55, 130, 180)
    Write-Output "## wake t=${t}s title_text_px=$txt"
    if ($txt -gt 1000) { $drawn = $true; if ($t -ge 2) { break } }
}
if (-not $drawn) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

$live = Join-Path $shotDir 'live.png'
[void][FP]::GrabSave($h, $live)
$bandText = [FP]::Bands($live, 200, 100, 320, 340)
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
$pt = New-Object FP+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FP]::ClientToScreen($h, [ref]$pt)

for ($k = 0; $k -lt 30; $k++) {
    if ([FP]::GetForegroundWindow() -eq $h) { break }
    [void][FP]::ForceForeground($h)
    Start-Sleep -Milliseconds 300
}
[void][FP]::SetCursorPos($pt.X, $pt.Y)
Start-Sleep -Milliseconds 200
[FP]::MoveTo($pt.X, $pt.Y)
Start-Sleep -Milliseconds 900
$idle = Join-Path $shotDir 'idle.png'
[void][FP]::GrabSave($h, $idle)
# pointer over row 0 already, so "idle" above should read as hover if the move registered
Write-Output "## before_press hover_lum=$([FP]::Lum($idle, 400, $rows[0][0] + 35, $rows[0][1] + 27)) cursor=$([FP]::Cursor()) foreground=$([FP]::GetForegroundWindow() -eq $h)"

# --- w45_click3: three attempts in ONE process, fingerprint per attempt. ---
# idle 64 / hovered 90,4 / pressed 58,5 (mid-animation toward 44). Success is the front end closing
# (title_text_px=0) which is the same signal the beta gate uses. A retry that recovers means the
# defect is an annoyance, not a blocker; an attempt series that never recovers means it is sticky.
$closedOn = 0
for ($a = 1; $a -le 3; $a++) {
    for ($k = 0; $k -lt 20; $k++) {
        if ([FP]::GetForegroundWindow() -eq $h) { break }
        [void][FP]::ForceForeground($h); Start-Sleep -Milliseconds 200
    }
    [void][FP]::SetCursorPos($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 200
    [FP]::MoveTo($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 700
    $idleF = Join-Path $shotDir (('a{0}_idle.png' -f $a))
    [void][FP]::GrabSave($h, $idleF)
    $hover = [FP]::Lum($idleF, 400, $rows[0][0] + 35, $rows[0][1] + 27)
    [FP]::Down(); Start-Sleep -Milliseconds 150
    $dnF = Join-Path $shotDir (('a{0}_down.png' -f $a))
    [void][FP]::GrabSave($h, $dnF)
    $dn = [FP]::Lum($dnF, 400, $rows[0][0] + 35, $rows[0][1] + 27)
    Start-Sleep -Milliseconds 120
    [FP]::Up(); Start-Sleep -Milliseconds 300
    $upF = Join-Path $shotDir (('a{0}_up.png' -f $a))
    [void][FP]::GrabSave($h, $upF)
    $up = [FP]::Lum($upF, 400, $rows[0][0] + 35, $rows[0][1] + 27)
    $ttl = [FP]::TextPixels($upF, 40, 340, 55, 130, 180)
    Write-Output "## attempt=$a hover=$hover down=$dn up=$up title_text_px=$ttl cursor=$([FP]::Cursor()) fg=$([FP]::GetForegroundWindow() -eq $h)"
    if ($ttl -lt 1000) { $closedOn = $a; break }
    Start-Sleep -Seconds 2
}
Write-Output "## CLOSED_ON_ATTEMPT=$closedOn"
$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
