# w45_clickrow.ps1 -- does ANY row react, and does the click reach the widget at all?
#
# WHAT IS ALREADY PROVEN (do not re-test):
#   * WindowFromPoint at the target coordinate returns the game window, so the click lands on it;
#   * the foreground IS the game at click time, verified after an activation click;
#   * the cursor reads back at the exact target pixel;
#   * the UIA tree has 0 descendants, so UI Automation cannot invoke anything;
#   * auto-exposure moves ~35 000 px on its own, so a pixel count cannot say whether a button reacted.
#
# That leaves one question this can answer by CONSTRUCTION rather than by pixels: the EXIT row kills
# the process if it is activated. A process that dies is not an exposure artefact.
#
#   exit row -> process exits   => the menu receives clicks, and Play's inertness is a product path
#   exit row -> process lives   => no row receives pointer input, and the menu is inert for a human too
#
# Row rectangles are DETECTED from the captured frame (bright bands against the panel background at
# a column that crosses no text), not assumed from an earlier measurement: the earlier numbers were
# carried from another session and this probe refuses to inherit them.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [int]$RowIndex = 2,          # 0 = Play, 1 = Settings, 2 = Exit, by detected order top to bottom
    [string]$Tag = 'row',
    [int]$SettleSeconds = 15
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
using System.Collections.Generic;
public class CR {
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

    public static long RootAt(int sx, int sy) {
        POINT p; p.X = sx; p.Y = sy;
        return GetAncestor(WindowFromPoint(p), 2).ToInt64();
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
    // Contiguous bright bands down a column: the row backgrounds are lighter than the panel.
    public static string Bands(string path, int x, int y0, int y1, int bgY) {
        using (Bitmap b = new Bitmap(path)) {
            int bg = (int)(0.299 * b.GetPixel(x, bgY).R + 0.587 * b.GetPixel(x, bgY).G + 0.114 * b.GetPixel(x, bgY).B);
            StringBuilder sb = new StringBuilder();
            int start = -1;
            for (int y = y0; y <= y1; y++) {
                Color c = b.GetPixel(x, y);
                int l = (int)(0.299 * c.R + 0.587 * c.G + 0.114 * c.B);
                bool bright = l > bg + 6;
                if (bright && start < 0) start = y;
                if (!bright && start >= 0) { sb.Append(start + "-" + (y - 1) + ";"); start = -1; }
            }
            if (start >= 0) sb.Append(start + "-" + y1 + ";");
            return "bg=" + bg + " bands=" + sb.ToString();
        }
    }
    public static void ClickAt(int sx, int sy) {
        INPUT[] a = new INPUT[2];
        a[0].type = 0;
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;
        a[1].type = 0;
        a[1].mi.dwFlags = 0x0002;
        SendInput(2, a, Marshal.SizeOf(typeof(INPUT)));
        System.Threading.Thread.Sleep(70);
        INPUT[] c = new INPUT[1];
        c[0].type = 0;
        c[0].mi.dwFlags = 0x0004;
        SendInput(1, c, Marshal.SizeOf(typeof(INPUT)));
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

$cr = New-Object CR+RECT; [void][CR]::GetClientRect($h, [ref]$cr)
$cw = $cr.Right - $cr.Left
$pre = Join-Path $shotDir 'c0_before.png'
[void][CR]::Capture($h, $pre)

# Detect the rows. x=120 crosses the row background but sits left of the Cyrillic labels, which
# start around x=68 and are short.
Write-Output "## $([CR]::Bands($pre, 200, 110, 300, 330))"

$bandText = [CR]::Bands($pre, 200, 110, 300, 330)
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$bands = @()
foreach ($b in $m) { $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value; if (($y1 - $y0) -ge 18) { $bands += ,@($y0, $y1) } }
Write-Output "## rows_detected=$($bands.Count)"
for ($i = 0; $i -lt $bands.Count; $i++) { Write-Output "##   row[$i] y $($bands[$i][0])..$($bands[$i][1]) center=$([int](($bands[$i][0]+$bands[$i][1])/2))" }

if ($bands.Count -eq 0) { Write-Output '## NO_ROWS_DETECTED'; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }
if ($RowIndex -ge $bands.Count) { Write-Output "## RowIndex $RowIndex out of range"; $RowIndex = $bands.Count - 1 }
$cy = [int](($bands[$RowIndex][0] + $bands[$RowIndex][1]) / 2)
$pt = New-Object CR+POINT; $pt.X = 400; $pt.Y = $cy
[void][CR]::ClientToScreen($h, [ref]$pt)
Write-Output "## clicking row[$RowIndex] client_y=$cy screen=($($pt.X),$($pt.Y))"

# foreground + ownership, verified
$gameTid = [CR]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
[void][CR]::AttachThreadInput([CR]::GetCurrentThreadId(), $gameTid, $true)
[void][CR]::BringWindowToTop($h); [void][CR]::SetForegroundWindow($h); [void][CR]::SetFocus($h)
[CR]::SwitchToThisWindow($h, $true)
[void][CR]::AttachThreadInput([CR]::GetCurrentThreadId(), $gameTid, $false)
Start-Sleep -Milliseconds 700
if ([CR]::GetForegroundWindow() -ne $h) {
    Write-Output '## activation click (consumed by Windows)'
    [void][CR]::SetCursorPos($pt.X, $pt.Y); Start-Sleep -Milliseconds 250
    [CR]::ClickAt($pt.X, $pt.Y); Start-Sleep -Milliseconds 900
}
Write-Output "## foreground_is_game=$([CR]::GetForegroundWindow() -eq $h)"
Write-Output "## window_at_point_is_game=$([CR]::RootAt($pt.X, $pt.Y) -eq $h.ToInt64())"

[void][CR]::SetCursorPos($pt.X, $pt.Y)
Start-Sleep -Milliseconds 300
$now = New-Object CR+POINT; [void][CR]::GetCursorPos([ref]$now)
Write-Output "## cursor=($($now.X),$($now.Y))"

[CR]::ClickAt($pt.X, $pt.Y)
for ($i = 0; $i -lt 12; $i++) {
    Start-Sleep -Milliseconds 500
    $p.Refresh()
    if ($p.HasExited) { break }
}
$p.Refresh()
Write-Output "## exited=$($p.HasExited)"
$post = Join-Path $shotDir 'c1_after.png'
if (-not $p.HasExited) { [void][CR]::Capture($h, $post); Write-Output "## capture=$post" }
else { Write-Output "## exit_code=$($p.ExitCode)" }
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
