# w45_hover3.ps1 -- does Slate route the pointer to the rows AT ALL?
#
# Everything before this compared whole frames, and auto-exposure moves ~35 000 px on its own, so
# "hover repaint" was never separated from "the scene dimmed". This measures INSIDE one frame
# instead: it reports the luminance of all three row bands in the SAME capture, at a column that
# crosses every row (x=400). If Slate hover works, the row under the pointer is brighter than its
# neighbours in that frame. Exposure cannot fake a brightness ORDER between rows of one frame, and
# it cannot hide one either.
#
# This also corrects the coordinates: the rows were detected from the frame at 166..195 / 198..227 /
# 235..265 client. The inherited 137/169/202 triple from an earlier session is ~20 px high, which is
# why every click in the campaign landed in the gap above the Play row.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'hov',
    [int]$SettleSeconds = 15
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class HV {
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
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public MOUSEINPUT mi; }

    public static long RootAt(int sx, int sy) { POINT p; p.X = sx; p.Y = sy; return GetAncestor(WindowFromPoint(p), 2).ToInt64(); }
    public static void MoveTo(int sx, int sy) {
        INPUT[] a = new INPUT[1];
        a[0].type = 0;
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Click() {
        INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0002;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
        System.Threading.Thread.Sleep(70);
        INPUT[] b = new INPUT[1]; b[0].type = 0; b[0].mi.dwFlags = 0x0004;
        SendInput(1, b, Marshal.SizeOf(typeof(INPUT)));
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
    // Mean luminance of a row band, sampled inside one frame. Order between rows is the signal.
    public static string RowLum(string path, int x, int y0, int y1) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; int n = 0;
            for (int y = y0; y <= y1; y++) {
                Color c = b.GetPixel(x, y);
                s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++;
            }
            return (s / n).ToString("F1");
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

$cr = New-Object HV+RECT; [void][HV]::GetClientRect($h, [ref]$cr)
$cw = $cr.Right - $cr.Left

# Win the foreground once, verified, then keep it: a pointer over an inactive window is not routed.
$gameTid = [HV]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
[void][HV]::AttachThreadInput([HV]::GetCurrentThreadId(), $gameTid, $true)
[void][HV]::BringWindowToTop($h); [void][HV]::SetForegroundWindow($h); [void][HV]::SetFocus($h)
[HV]::SwitchToThisWindow($h, $true)
[void][HV]::AttachThreadInput([HV]::GetCurrentThreadId(), $gameTid, $false)
Start-Sleep -Milliseconds 700
if ([HV]::GetForegroundWindow() -ne $h) {
    $tmp = New-Object HV+POINT; $tmp.X = 400; $tmp.Y = 180
    [void][HV]::ClientToScreen($h, [ref]$tmp)
    [HV]::MoveTo($tmp.X, $tmp.Y); Start-Sleep -Milliseconds 200; [HV]::Click()
    Start-Sleep -Milliseconds 900
}
Write-Output "## foreground_is_game=$([HV]::GetForegroundWindow() -eq $h)"

$rows = @(@(166,195), @(198,227), @(235,265))
$names = @('Play', 'Settings', 'Exit')
function Report([string]$path, [string]$label) {
    $vals = @()
    for ($i = 0; $i -lt $rows.Count; $i++) { $vals += [HV]::RowLum($path, 400, $rows[$i][0], $rows[$i][1]) }
    $maxIdx = 0
    for ($i = 1; $i -lt $vals.Count; $i++) { if ([double]$vals[$i] -gt [double]$vals[$maxIdx]) { $maxIdx = $i } }
    Write-Output "## $label  Play=$($vals[0]) Settings=$($vals[1]) Exit=$($vals[2])  brightest=$($names[$maxIdx])"
}

# Park the pointer OFF the rows first, so the first real move is a real delta and produces a
# WM_MOUSEMOVE. SendInput from the same position generates none, which would leave the hover stale.
$park = New-Object HV+POINT; $park.X = 200; $park.Y = 600
[void][HV]::ClientToScreen($h, [ref]$park)
[HV]::MoveTo($park.X, $park.Y)
Start-Sleep -Milliseconds 1200
$f0 = Join-Path $shotDir 'd0_parked_below.png'; [void][HV]::Capture($h, $f0)
Report $f0 'parked at (200,600)'

foreach ($i in 0,1,2) {
    $t = New-Object HV+POINT; $t.X = 400; $t.Y = [int](($rows[$i][0] + $rows[$i][1]) / 2)
    [void][HV]::ClientToScreen($h, [ref]$t)
    Write-Output "## --- move onto $($names[$i]) at client (400,$($t.Y - $cr.Top)) screen ($($t.X),$($t.Y)) ---"
    [HV]::MoveTo($park.X, $park.Y)          # leave the rows first: hover must be re-earned
    Start-Sleep -Milliseconds 350
    [HV]::MoveTo($t.X, $t.Y)
    Start-Sleep -Milliseconds 1100
    $f = Join-Path $shotDir ("d1_hover_" + $names[$i] + ".png")
    [void][HV]::Capture($h, $f)
    Report $f "pointer on $($names[$i])"
    Write-Output "##   window_at_pointer_is_game=$([HV]::RootAt($t.X, $t.Y) -eq $h.ToInt64())"
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
