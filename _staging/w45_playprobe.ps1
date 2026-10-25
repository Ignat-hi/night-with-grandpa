# w45_playprobe.ps1 -- after clicking Play, is the NIGHT actually running behind the front end?
#
# WHY THIS EXISTS. Two readings of the same packaged fact are both consistent with a static frame:
#   (a) ConfirmPlay refused and the world is still paused (menu legitimately up), or
#   (b) ConfirmPlay closed the screen and unpaused the world, but nothing hides the UGNMenuWidget,
#       so the menu keeps drawing over a running night.
# A paused world and a night with a motionless camera both look still. What cannot be confused is
# INPUT: if the world is running and the input mode went GameOnly, holding W moves the player and the
# park shifts under the overlay. If the world is still paused, W can do nothing at all.
#
# So: wake -> prove drawn+repainting -> hover Play -> click -> hold W 3 s -> diff the frames.
# Calibrated against a PAUSED baseline captured while the menu was up, in the same run.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'playprobe'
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
    public static long DiffBox(string a, string b, int x0, int y0, int x1, int y1) {
        using (Bitmap x = new Bitmap(a))
        using (Bitmap y = new Bitmap(b)) {
            if (x.Width != y.Width || x.Height != y.Height) return -1;
            long n = 0;
            for (int j = y0; j < y1 && j < y.Height; j += 2)
                for (int i = x0; i < x1 && i < x.Width; i += 2)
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
    $w = [FP]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"
Start-Sleep -Seconds 6

$wake = New-Object FP+POINT; $wake.X = 30; $wake.Y = 690
[void][FP]::ClientToScreen($h, [ref]$wake)
[void][FP]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
Write-Output "## wake_click at client(30,690)"
[FP]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FP]::Down(); Start-Sleep -Milliseconds 90; [FP]::Up()

$awake = $false; $prev = $null
for ($t = 0; $t -le 120; $t += 2) {
    Start-Sleep -Seconds 2
    $p.Refresh()
    if ($p.HasExited) { Write-Output '## EXITED_WHILE_WAKING'; exit 1 }
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FP]::Capture($h, $f)) { continue }
    $txt = [FP]::TextPixels($f, 40, 340, 55, 130, 180)
    $chg = 'n/a'
    if ($null -ne $prev) { $chg = [FP]::Diff($prev, $f) }
    $prev = $f
    Write-Output "## wake t=${t}s title_text_px=$txt px_changed_vs_prev=$chg"
    if ($txt -gt 1000) { $awake = $true; if ($chg -ne 'n/a' -and [long]$chg -gt 500) { break } }
}
if (-not $awake) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

$live = Join-Path $shotDir 'live.png'
[void][FP]::Capture($h, $live)
$bandText = [FP]::Bands($live, 200, 100, 320, 340)
Write-Output "## image $bandText"
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## rows_client=$($rows.Count)"
for ($j = 0; $j -lt $rows.Count; $j++) { Write-Output "##   row[$j] client $($rows[$j][0])..$($rows[$j][1])" }
if ($rows.Count -lt 3) { Write-Output '## FEWER_THAN_THREE_ROWS'; Stop-Process -Id $p.Id -Force; exit 1 }

# ---- a PAUSED baseline, measured in this same run: the menu is up and nothing should move.
$bA = Join-Path $shotDir 'baseA.png'
[void][FP]::Capture($h, $bA)
Start-Sleep -Seconds 3
$bB = Join-Path $shotDir 'baseB.png'
[void][FP]::Capture($h, $bB)
Write-Output "## paused_baseline px_changed_over_3s=$([FP]::Diff($bA, $bB)) (menu up, world paused)"

$cx = 400
$cy = [int](($rows[0][0] + $rows[0][1]) / 2)
$pt = New-Object FP+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FP]::ClientToScreen($h, [ref]$pt)
[FP]::MoveTo($pt.X, $pt.Y)
Start-Sleep -Milliseconds 1500
$hov = Join-Path $shotDir 'hover.png'
[void][FP]::Capture($h, $hov)
$hp = [FP]::Lum($hov, 400, $rows[0][0] + 31 + 4, $rows[0][1] + 31 - 4)
Write-Output "## hover Play=$hp (64 slab / 90 hovered / 44 pressed)"
if ([double]$hp -lt 66.0) { Write-Output '## NOT_HOVERED (not clicking)'; Stop-Process -Id $p.Id -Force; exit 1 }

Write-Output "## CLICK Play at client=($cx,$cy)"
[FP]::Down(); Start-Sleep -Milliseconds 140; [FP]::Up()
Start-Sleep -Seconds 8

$mvA = Join-Path $shotDir 'mvA.png'
[void][FP]::Capture($h, $mvA)
$txtA = [FP]::TextPixels($mvA, 40, 340, 55, 130, 180)
Write-Output "## before_W title_text_px=$txtA"

# ---- HOLD W. A paused world cannot move; an unpaused one must.
[FP]::Key(0x57, $true)
Start-Sleep -Milliseconds 3000
[FP]::Key(0x57, $false)
Start-Sleep -Milliseconds 800
$mvB = Join-Path $shotDir 'mvB.png'
[void][FP]::Capture($h, $mvB)
$txtB = [FP]::TextPixels($mvB, 40, 340, 55, 130, 180)
$dAll = [FP]::Diff($mvA, $mvB)
$dLeft = [FP]::DiffBox($mvA, $mvB, 0, 400, 150, 700)
$dLow = [FP]::DiffBox($mvA, $mvB, 500, 600, 800, 780)
Write-Output "## after_W title_text_px=$txtB px_changed=$dAll left_edge=$dLeft lower_right=$dLow"

# ---- and a mouse sweep, which is the other GameOnly channel.
$pt2 = New-Object FP+POINT; $pt2.X = 900; $pt2.Y = 400
[void][FP]::ClientToScreen($h, [ref]$pt2)
[FP]::MoveTo($pt2.X, $pt2.Y)
Start-Sleep -Milliseconds 1200
$mvC = Join-Path $shotDir 'mvC.png'
[void][FP]::Capture($h, $mvC)
Write-Output "## after_mousemove px_changed=$([FP]::Diff($mvB, $mvC)) title_text_px=$([FP]::TextPixels($mvC, 40, 340, 55, 130, 180))"

if ($dAll -gt 3000) {
    Write-Output '## GAME_RUNNING (input moved the view: Play closed the screen and unpaused the world)'
} else {
    Write-Output '## GAME_NOT_RUNNING (W changed nothing: the world is still paused behind the menu)'
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
