# w45_click_retry.ps1 -- characterise a click that hovers but does not fire, and get a lit frame.
#
# Run 2 of w45_beta_probe (tag betafix2) measured the same row as run 1 - hover settled at 90,4, the
# window held the foreground - and the front end did not leave for 20 s. Same binary, same coordinates,
# same wake: so either the click is flaky or the app refuses early clicks. This instrument separates
# those by (a) reading the cursor back immediately before the press and after the release, to catch a
# warp in between, and (b) retrying once, which tells "swallowed while starting" from "path broken".
#
# Then, if the front end does leave, it measures the torch (F) - the one thing that makes the night
# legible - and samples the night for 60 s.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'clickretry',
    [int]$SettleSeconds = 6
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FC {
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
    [DllImport("user32.dll")] public static extern IntPtr GetCapture();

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
    public static void Key(byte vk, bool down) { keybd_event(vk, 0, down ? (uint)0 : (uint)2, IntPtr.Zero); }
    public static string Cursor() { POINT p; GetCursorPos(out p); return p.X + "," + p.Y; }
    public static long CaptureHolder(IntPtr h) { return GetCapture().ToInt64(); }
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
    public static double Mean(string path) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; long n = 0;
            for (int y = 31; y < b.Height; y += 2)
                for (int x = 0; x < b.Width; x += 2) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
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
Start-Sleep -Seconds 3

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [FC]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s pid=$($p.Id) launched=$(Get-Date -Format 'HH:mm:ss')"
Start-Sleep -Seconds 6
[void][FC]::ForceForeground($h)

# wake, bottom-left of the client
$wake = New-Object FC+POINT; $wake.X = 30; $wake.Y = 690
[void][FC]::ClientToScreen($h, [ref]$wake)
[void][FC]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
[FC]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FC]::Down(); Start-Sleep -Milliseconds 90; [FC]::Up()
Write-Output "## wake_click at client(30,690) cursor=$([FC]::Cursor())"

# drawn?
$prev = $null; $drawn = $false
for ($t = 0; $t -le 60; $t += 2) {
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FC]::Capture($h, $f)) { continue }
    $txt = [FC]::TextPixels($f, 40, 340, 55, 130, 180)
    $chg = 'n/a'; if ($null -ne $prev) { $chg = [FC]::Diff($prev, $f) }
    $prev = $f
    Write-Output "## wake t=${t}s title_text_px=$txt px_changed_vs_prev=$chg"
    if ($txt -gt 1000) { $drawn = $true; if ($chg -ne 'n/a' -and [long]$chg -gt 500) { break } }
}
if (-not $drawn) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

# THE SETTLE. Run 1 spent ~5 s here and its click worked; run 2 spent the same and its click did not,
# so time alone is not the variable this isolates - it removes the variable it can.
Write-Output "## settling ${SettleSeconds}s before the first click"
Start-Sleep -Seconds $SettleSeconds

$live = Join-Path $shotDir 'live.png'
[void][FC]::Capture($h, $live)
$bandText = [FC]::Bands($live, 200, 100, 320, 340)
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## image $bandText rows_client=$($rows.Count)"
if ($rows.Count -lt 3) { Write-Output '## FEWER_THAN_THREE_ROWS'; Stop-Process -Id $p.Id -Force; exit 1 }

$cx = 400
$cy = [int](($rows[0][0] + $rows[0][1]) / 2)
$pt = New-Object FC+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FC]::ClientToScreen($h, [ref]$pt)

function Invoke-ClickAttempt([int]$Attempt, [int]$SX, [int]$SY, [string]$Dir) {
    [void][FC]::SetCursorPos($SX, $SY)
    Start-Sleep -Milliseconds 150
    [FC]::MoveTo($SX, $SY)
    Start-Sleep -Milliseconds 500
    $hov = Join-Path $Dir (('hover{0}.png' -f $Attempt))
    [void][FC]::Capture($h, $hov)
    $hp = [FC]::Lum($hov, 400, $rows[0][0] + 31 + 4, $rows[0][1] + 31 - 4)
    $before = [FC]::Cursor()
    [FC]::Down()
    Start-Sleep -Milliseconds 60
    $mid = [FC]::Cursor()
    $holder = [FC]::CaptureHolder($h)
    Start-Sleep -Milliseconds 120
    [FC]::Up()
    Start-Sleep -Milliseconds 60
    $after = [FC]::Cursor()
    Write-Output "## attempt$Attempt hover=$hp foreground=$([FC]::GetForegroundWindow() -eq $h) cursor_before=$before cursor_during=$mid cursor_after=$after capture_holder_is_game=$($holder -eq $h.ToInt64())"
    return $hp
}

$closedAt = -1
for ($attempt = 1; $attempt -le 2; $attempt++) {
    Write-Output "## CLICK attempt=$attempt at client=($cx,$cy) screen=($($pt.X),$($pt.Y))"
    $hp = Invoke-ClickAttempt $attempt $pt.X $pt.Y $shotDir
    $closedAt = -1
    for ($t = 0; $t -le 8; $t += 2) {
        Start-Sleep -Seconds 2
        $f = Join-Path $shotDir (('c{0}{1:d3}.png' -f $attempt, $t))
        [void][FC]::Capture($h, $f)
        $txt = [FC]::TextPixels($f, 40, 340, 55, 130, 180)
        Write-Output "## attempt$attempt after t=${t}s title_text_px=$txt"
        if ($txt -lt 300) { $closedAt = $t; Write-Output "## FRONT_END_CLOSED_ON_ATTEMPT_${attempt}_AT=${t}s"; break }
    }
    if ($closedAt -ge 0) { break }
    Start-Sleep -Seconds 2
}
if ($closedAt -lt 0) { Write-Output '## CLICK_NEVER_TAKES (both attempts)'; Stop-Process -Id $p.Id -Force; exit 1 }

# ---- the torch: off, then on, both measured.
Start-Sleep -Seconds 2
$off = Join-Path $shotDir 'torch_off.png'
[void][FC]::Capture($h, $off)
$mOff = [FC]::Mean($off)
[FC]::Key(0x46, $true); Start-Sleep -Milliseconds 80; [FC]::Key(0x46, $false)
Start-Sleep -Seconds 2
$on = Join-Path $shotDir 'torch_on.png'
[void][FC]::Capture($h, $on)
$mOn = [FC]::Mean($on)
Write-Output "## torch off_mean=$([math]::Round($mOff,2)) on_mean=$([math]::Round($mOn,2)) px_changed=$([FC]::Diff($off, $on))"
if ($mOn -gt ($mOff * 1.5)) { Write-Output '## TORCH_LIGHTS_THE_SCENE' } else { Write-Output '## TORCH_NO_MEASURABLE_EFFECT' }

# ---- the night is alive: 60 s of samples.
$prevN = $null
for ($s = 0; $s -lt 60; $s += 10) {
    Start-Sleep -Seconds 10
    $f = Join-Path $shotDir (('n{0:d3}.png' -f $s))
    [void][FC]::Capture($h, $f)
    $chg = 'n/a'; if ($null -ne $prevN) { $chg = [FC]::Diff($prevN, $f) }
    $prevN = $f
    Write-Output "## night t=${s}s mean=$([math]::Round([FC]::Mean($f),2)) px_changed_vs_prev=$chg subtitle_px=$([FC]::TextPixels($f, 200, 1080, 560, 720, 200))"
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
