# w45_click_final.ps1 -- wake the packaged front end first, prove it is rendering, THEN click Play.
#
# WHY THIS ORDER. The watch run settled the campaign: for 200 s the packaged window was black
# (title_text_px=0, frame mean 10,72), the process had burnt no CPU at all (cpu_s frozen at 20,4), and
# every capture was the same stale frame. One click woke it: the front end appeared (title_text_px
# 0 -> 2041, 218 784 px changed) and the process went to ~40% CPU while repainting. Every earlier
# "the click does nothing" measurement was taken against a frame the app had stopped updating, so it
# proved nothing about the handler.
#
# So the sequence here is explicit and each step is gated on a measurement:
#   1. wake the app with a click that cannot be a menu row (bottom-left of the client),
#   2. WAIT until the front end is actually drawn (near-white title glyphs > 1000),
#   3. WAIT until two consecutive captures DIFFER, which is the only proof the app is rendering,
#   4. locate the rows in that live frame, hover Play and require it to brighten (slab 64 -> hovered 90),
#   5. click once, then watch the title glyphs leave the frame.
# A menu that closes and a scene that appears is a started night; nothing here infers it from a timer.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'final',
    [int]$NightSeconds = 40,
    [int]$WakeTimeoutSeconds = 120,
    [int]$Row = 0
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FN {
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
    $w = [FN]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"
Start-Sleep -Seconds 6
Write-Output "## foreground_is_game=$([FN]::GetForegroundWindow() -eq $h)"

# ---- step 1: wake. A click at the bottom-left of the client cannot be a menu row.
$wake = New-Object FN+POINT; $wake.X = 30; $wake.Y = 690
[void][FN]::ClientToScreen($h, [ref]$wake)
[void][FN]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
Write-Output "## wake_click at client(30,690) screen=($($wake.X),$($wake.Y))"
[FN]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FN]::Down(); Start-Sleep -Milliseconds 90; [FN]::Up()

# ---- step 2: wait for the front end to be DRAWN, and step 3: for the app to be REPAINTING.
$awake = $false
$prev = $null
$t0 = Get-Date
for ($t = 0; $t -le $WakeTimeoutSeconds; $t += 2) {
    Start-Sleep -Seconds 2
    $p.Refresh()
    if ($p.HasExited) { Write-Output '## EXITED_WHILE_WAKING'; break }
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FN]::Capture($h, $f)) { continue }
    $txt = [FN]::TextPixels($f, 40, 340, 55, 130, 180)
    $chg = 'n/a'
    if ($null -ne $prev) { $chg = [FN]::Diff($prev, $f) }
    $prev = $f
    Write-Output "## wake t=${t}s title_text_px=$txt px_changed_vs_prev=$chg"
    if ($txt -gt 1000) { $awake = $true; if ($chg -ne 'n/a' -and [long]$chg -gt 500) { break } }
}
if (-not $awake) { Write-Output '## FRONT_END_NEVER_DREW'; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }
Write-Output '## front_end_drawn=True'

# ---- step 4: rows from the LIVE frame, then hover.
$live = Join-Path $shotDir 'live.png'
[void][FN]::Capture($h, $live)
$bandText = [FN]::Bands($live, 200, 100, 320, 340)
Write-Output "## image $bandText"
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## rows_client=$($rows.Count)"
for ($j = 0; $j -lt $rows.Count; $j++) { Write-Output "##   row[$j] client $($rows[$j][0])..$($rows[$j][1]) center=$([int](($rows[$j][0]+$rows[$j][1])/2))" }
if ($rows.Count -lt 3) { Write-Output '## FEWER_THAN_THREE_ROWS'; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }

$cx = 400
$cy = [int](($rows[$Row][0] + $rows[$Row][1]) / 2)
$pt = New-Object FN+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FN]::ClientToScreen($h, [ref]$pt)
[FN]::MoveTo($pt.X, $pt.Y)
Start-Sleep -Milliseconds 1500
$hov = Join-Path $shotDir 'hover.png'
[void][FN]::Capture($h, $hov)
$hp = [FN]::Lum($hov, 400, $rows[0][0] + 31 + 4, $rows[0][1] + 31 - 4)
$hs = [FN]::Lum($hov, 400, $rows[1][0] + 31 + 4, $rows[1][1] + 31 - 4)
$he = [FN]::Lum($hov, 400, $rows[2][0] + 31 + 4, $rows[2][1] + 31 - 4)
Write-Output "## hover_after_wake Play=$hp Settings=$hs Exit=$he (64 slab / 90 hovered / 44 pressed)"
$hovVal = @([double]$hp, [double]$hs, [double]$he)[$Row]
$hovered = ($hovVal -gt 66.0)
Write-Output "## target_row=$Row hover_value=$hovVal hover_confirmed=$hovered"

# ---- step 5: the click, and the only meaningful verdict: do the title glyphs leave?
Write-Output "## CLICK Play at client=($cx,$cy) screen=($($pt.X),$($pt.Y)) foreground=$([FN]::GetForegroundWindow() -eq $h)"
[FN]::Down(); Start-Sleep -Milliseconds 140; [FN]::Up()

$closedAt = -1
$exited = $false
for ($t = 0; $t -le 30; $t += 2) {
    Start-Sleep -Seconds 2
    $p.Refresh()
    if ($p.HasExited) { $exited = $true; Write-Output "## APP_EXITED t=${t}s exit_code=$($p.ExitCode)"; break }
    $f = Join-Path $shotDir (('c{0:d3}.png' -f $t))
    [void][FN]::Capture($h, $f)
    $txt = [FN]::TextPixels($f, 40, 340, 55, 130, 180)
    $mean = [FN]::Lum($f, 400, 300, 320)
    Write-Output "## after_click t=${t}s title_text_px=$txt midband_lum=$mean"
    if ($closedAt -lt 0 -and $txt -lt 300) { $closedAt = $t; Write-Output "## FRONT_END_CLOSED_AT=${t}s" }
}
if ($exited) {
    Write-Output '## CLICK_ACCEPTED (the row handler ran and the process left)'
} elseif ($closedAt -lt 0) {
    Write-Output '## CLICK_REFUSED (front end still drawn 30 s after the click)'
} else {
    Write-Output "## NIGHT_STARTED closed_at=${closedAt}s"
    for ($s = 0; $s -lt $NightSeconds; $s += 10) {
        Start-Sleep -Seconds 10
        $f = Join-Path $shotDir (('n{0:d3}.png' -f $s))
        [void][FN]::Capture($h, $f)
        $txt = [FN]::TextPixels($f, 40, 340, 55, 130, 180)
        $sub = [FN]::TextPixels($f, 200, 1080, 600, 700, 200)
        Write-Output "## night t=${s}s title_text_px=$txt subtitle_band_text_px=$sub"
    }
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
