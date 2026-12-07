# w45_hoversweep.ps1 -- what row does the packaged front end think the pointer is on, for a known cursor?
#
# WHY: two measurements contradict each other. With the OS cursor parked on the painted Играть row
# (client y 150) the highlight was on НАСТРОЙКИ (one row BELOW), and 500 ms later, with the cursor
# still, NO row was highlighted at all. A hover that moves without the pointer is either a hit-test
# offset, or the app warping the cursor and using its own position.
#
# So this walks the cursor down the panel and, at each step, prints three things together:
#   * the requested client y,
#   * the cursor readback (GetCursorPos -> client), because a warp shows up here as a delta,
#   * which painted row is brightest in the same frame.
# Run twice (down, then up) because a one-way sweep cannot distinguish an offset from a drift.
#
# Rows are painted at image 166..195 / 198..227 / 235..265 (client 135..164 / 167..196 / 204..234);
# they are measured at fixed image bands rather than re-detected, so a miss is visible as 64.1 (= slab).
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'sweep'
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class SW {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);

    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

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
    public static int[] CursorClient(IntPtr h) {
        POINT p;
        GetCursorPos(out p);
        POINT c = p;
        ScreenToClient(h, ref c);
        return new int[] { p.X, p.Y, c.X, c.Y };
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
    // Mean luminance of a horizontal slice at x, in IMAGE coordinates.
    public static string Lum(string path, int x, int y0, int y1) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; int n = 0;
            for (int y = y0; y <= y1 && y < b.Height; y++) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (n == 0 ? "n/a" : (s / n).ToString("F1"));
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
    $w = [SW]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"
Start-Sleep -Seconds 20
for ($a = 0; $a -lt 12; $a++) {
    [void][SW]::ForceForeground($h)
    Start-Sleep -Milliseconds 500
    if ([SW]::GetForegroundWindow() -eq $h) { break }
}
Write-Output "## foreground_is_game=$([SW]::GetForegroundWindow() -eq $h)"

# Image bands of the three painted rows, measured once and fixed for the whole sweep.
$imgBands = @(@(166,195), @(198,227), @(235,265))

$passes = @(@('down', @(120,130,140,150,160,170,180,190,200,210,220,230,240,250,260,270,280)), @('up', @(280,270,260,250,240,230,220,210,200,190,180,170,160,150,140,130,120)))
foreach ($pass in $passes) {
    $label = $pass[0]
    foreach ($cy in $pass[1]) {
        $scr = New-Object SW+POINT; $scr.X = 400; $scr.Y = $cy
        [void][SW]::ClientToScreen($h, [ref]$scr)
        [void][SW]::SetCursorPos($scr.X, $scr.Y)
        Start-Sleep -Milliseconds 420
        $cb = [SW]::CursorClient($h)
        $f = Join-Path $shotDir (('p_{0}_{1}.png' -f $label, $cy))
        [void][SW]::Capture($h, $f)
        $l0 = [SW]::Lum($f, 400, $imgBands[0][0], $imgBands[0][1])
        $l1 = [SW]::Lum($f, 400, $imgBands[1][0], $imgBands[1][1])
        $l2 = [SW]::Lum($f, 400, $imgBands[2][0], $imgBands[2][1])
        $vals = @([double]$l0, [double]$l1, [double]$l2)
        $best = 0
        for ($j = 1; $j -lt 3; $j++) { if ($vals[$j] -gt $vals[$best]) { $best = $j } }
        # A row is only "hovered" if it is meaningfully above slab (64.1); 66 is the floor.
        $hover = 'none'; if ($vals[$best] -gt 66.0) { $hover = @('Play','Settings','Exit')[$best] }
        Write-Output "## $label req_client_y=$cy cursor_screen=($($cb[0]),$($cb[1])) cursor_client=($($cb[2]),$($cb[3])) rows=($l0,$l1,$l2) hovered=$hover"
    }
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
