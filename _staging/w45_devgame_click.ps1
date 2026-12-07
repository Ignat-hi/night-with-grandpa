# w45_devgame_click.ps1 -- click the front end in editor -game mode, where the handler LOGS.
#
# WHY: the packaged Shipping build has logging compiled out, so "did the click reach the handler"
# cannot be answered there. In -game mode the same UGNMenuSystem / same UMG / same Slate runs and
# writes [GNLog]. ConfirmPlay logs one of exactly three things:
#     "menu play RESUMED a night already in progress"   (bNightAlreadyStarted branch, L960)
#     "menu play level=<name>"                          (travel branch, L984)
#     "menu refusal action=Play reason=..."             (LogRefusal, L968/L975)
# Silence + a surviving menu means the click never arrived.
#
# ORDER MATTERS HERE. In the -game run that already succeeded, the click that worked was the one
# that ALSO activated the window (foreground_before != game). In the packaged run every click came
# AFTER the window was already foreground, and none of them closed the menu. So this probe forces
# the foreground with NO click (Alt tap + AttachThreadInput), VERIFIES it, hovers to prove the
# pointer is live, and only then presses once -- isolating "already-foreground" as the variable.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Project,
    [string]$Tag = 'devclick',
    [int]$SettleSeconds = 20,
    [int]$Row = 0,
    [string]$LogPath = 'E:\GNight\_staging\w45_devclick.log'
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class DK {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint flags);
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
}
"@

$shotDir = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shotDir | Out-Null
if (Test-Path $LogPath) { Remove-Item $LogPath -Force }
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'Grandpa|UnrealEditor' } | Stop-Process -Force
Start-Sleep -Seconds 3

$editor = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$launchArgs = @($Project, '-game', '-windowed', '-ResX=1280', '-ResY=720', '-nosplash', "-abslog=$LogPath")
$p = Start-Process -FilePath $editor -ArgumentList $launchArgs -PassThru
Write-Output "## launched pid=$($p.Id)"

$h = [IntPtr]::Zero
for ($i = 0; $i -lt 180; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; if (Test-Path $LogPath) { Get-Content $LogPath -Tail 12 }; exit 1 }
    $w = [DK]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"
Start-Sleep -Seconds $SettleSeconds

$fgBefore = [DK]::GetForegroundWindow()
# The foreground lock is not deterministic, so retry before resorting to a click. The Alt tap is what
# authorises the change; AttachThreadInput (inside ForceForeground) covers thread-input isolation.
$fgAfter = $fgBefore
for ($a = 0; $a -lt 12; $a++) {
    [void][DK]::ForceForeground($h)
    Start-Sleep -Milliseconds 500
    $fgAfter = [DK]::GetForegroundWindow()
    if ($fgAfter -eq $h) { break }
}
Write-Output "## foreground_before=$($fgBefore.ToInt64()) foreground_after=$($fgAfter.ToInt64()) is_game=$($fgAfter -eq $h) attempts=$($a + 1)"
if ($fgAfter -ne $h) {
    # Last resort, and the ordering a human uses: activate with a click that is NOWHERE near a row.
    $safe = New-Object DK+POINT; $safe.X = 640; $safe.Y = 620
    [void][DK]::ClientToScreen($h, [ref]$safe)
    [DK]::MoveTo($safe.X, $safe.Y); Start-Sleep -Milliseconds 250
    [DK]::Down(); Start-Sleep -Milliseconds 80; [DK]::Up()
    Start-Sleep -Milliseconds 900
    $fgAfter = [DK]::GetForegroundWindow()
    Write-Output "## activation_click_at_client(640,620) foreground_after=$($fgAfter.ToInt64()) is_game=$($fgAfter -eq $h)"
}

$pre = Join-Path $shotDir 'g0_start.png'
[void][DK]::Capture($h, $pre)
$bandText = [DK]::Bands($pre, 200, 100, 330, 345)
Write-Output "## image $bandText"
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    # A menu row slab is ~30-40 px tall. The banner text above the panel produces 15-20 px bands, and a
    # bare '>= 18' filter let a 19 px banner band become row[0] in the previous run, so the click landed
    # on the banner instead of on Играть. Height is the discriminator; width is not.
    if ((($y1 - $y0) -ge 28) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
Write-Output "## rows_client=$($rows.Count)"
# The panel's title/annotation bands can survive the height filter on some layouts; the three rows are
# the LAST three slabs in the panel, so keep those rather than guessing by index.
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)]; Write-Output '## kept the last 3 bands as the rows' }
for ($j = 0; $j -lt $rows.Count; $j++) { Write-Output "##   row[$j] client $($rows[$j][0])..$($rows[$j][1]) center=$([int](($rows[$j][0]+$rows[$j][1])/2))" }
if ($rows.Count -lt 3) { Write-Output '## FEWER_THAN_THREE_ROWS'; if (Test-Path $LogPath) { Get-Content $LogPath -Tail 12 }; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }

$cy = [int](($rows[$Row][0] + $rows[$Row][1]) / 2)
$pt = New-Object DK+POINT; $pt.X = 400; $pt.Y = $cy
[void][DK]::ClientToScreen($h, [ref]$pt)
Write-Output "## target row[$Row] client=(400,$cy) screen=($($pt.X),$($pt.Y)) window_at_point_is_game=$([DK]::RootAt($pt.X, $pt.Y) -eq $h.ToInt64())"

$park = New-Object DK+POINT; $park.X = 200; $park.Y = 600
[void][DK]::ClientToScreen($h, [ref]$park)
[DK]::MoveTo($park.X, $park.Y); Start-Sleep -Milliseconds 1000
$f1 = Join-Path $shotDir 'g1_parked.png'; [void][DK]::Capture($h, $f1)
Write-Output "## parked Play=$([DK]::Lum($f1,400,$rows[0][0]+31+4,$rows[0][1]+31-4)) Settings=$([DK]::Lum($f1,400,$rows[1][0]+31+4,$rows[1][1]+31-4)) Exit=$([DK]::Lum($f1,400,$rows[2][0]+31+4,$rows[2][1]+31-4))"

[DK]::MoveTo($pt.X, $pt.Y); Start-Sleep -Milliseconds 1200
$f2 = Join-Path $shotDir 'g2_hover.png'; [void][DK]::Capture($h, $f2)
Write-Output "## hover  Play=$([DK]::Lum($f2,400,$rows[0][0]+31+4,$rows[0][1]+31-4)) Settings=$([DK]::Lum($f2,400,$rows[1][0]+31+4,$rows[1][1]+31-4)) Exit=$([DK]::Lum($f2,400,$rows[2][0]+31+4,$rows[2][1]+31-4))  (64 slab / 90 hovered / 44 pressed)"

$before = @(Select-String -Path $LogPath -Pattern 'menu play' -ErrorAction SilentlyContinue).Count
Write-Output "## menu_play_lines_before_click=$before"

[DK]::MoveTo($pt.X, $pt.Y); Start-Sleep -Milliseconds 150
[DK]::Down(); Start-Sleep -Milliseconds 300
$f3 = Join-Path $shotDir 'g3_pressed.png'; [void][DK]::Capture($h, $f3)
Write-Output "## press  Play=$([DK]::Lum($f3,400,$rows[0][0]+31+4,$rows[0][1]+31-4))"
[DK]::Up()
Write-Output '## released'
Start-Sleep -Seconds 3

$after = @(Select-String -Path $LogPath -Pattern 'menu play' -ErrorAction SilentlyContinue).Count
Write-Output "## menu_play_lines_after_click=$after delta=$($after - $before)"
Write-Output '## --- every menu play / refusal / state line ---'
Select-String -Path $LogPath -Pattern 'menu play|menu refusal|menu state=|resumed|RESUMED' | ForEach-Object { "##   L$($_.LineNumber): $($_.Line.Trim())" }

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
