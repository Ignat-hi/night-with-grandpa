# w45_devgame_probe.ps1 -- run the SAME game from the editor's -game mode, where [GNLog] is live.
#
# WHY: the packaged Shipping build has logging compiled out, so "did the click reach the widget" cannot
# be answered there. This launches the identical front end through UnrealEditor.exe -game, which is a
# real standalone game window with the same UMG, the same Slate input path and the same
# UGNMenuSystem::ConfirmPlay/ConfirmQuit code -- and it WRITES LOG LINES. A click that reaches the
# handler says "menu quit requested" (GNMenuSystem.cpp:1041) or closes the menu; a click that does not
# leaves both silent. That separates "the click never arrives" from "the click arrives and is refused",
# which no amount of pixel counting could do.
#
# The pointer controls are the same ones proven in the packaged build:
#   * window found by PID via EnumWindows and the UnrealWindow class, not MainWindowHandle;
#   * foreground won and VERIFIED before any click;
#   * WindowFromPoint at the exact click coordinate must return the game;
#   * hover is verified INSIDE one frame by row luminance (Slab 64 vs SlabHovered 90), which
#     auto-exposure cannot fake;
#   * row bands are detected from the capture and converted to CLIENT coordinates with the measured
#     title-bar offset of 31 px, because -31 is where the last campaign's coordinates went wrong.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Project,
    [int]$Row = 0,                 # 0 = Play, 1 = Settings, 2 = Exit
    [string]$Tag = 'dev',
    [int]$SettleSeconds = 22,
    [string]$LogPath = 'E:\GNight\_staging\w45_devgame.log'
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class DG {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint flags);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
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
    public static long RootAt(int sx, int sy) {
        POINT p; p.X = sx; p.Y = sy;
        return GetAncestor(WindowFromPoint(p), 2).ToInt64();
    }
    public static void MoveTo(int sx, int sy) {
        INPUT[] a = new INPUT[1];
        a[0].type = 0;
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Down() {
        INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0002;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Up() {
        INPUT[] b = new INPUT[1]; b[0].type = 0; b[0].mi.dwFlags = 0x0004;
        SendInput(1, b, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Click() {
        Down();
        System.Threading.Thread.Sleep(70);
        Up();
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
if (Test-Path $LogPath) { Remove-Item $LogPath -Force }

Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'Grandpa' } | Stop-Process -Force
Start-Sleep -Seconds 2

$editor = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$launchArgs = @($Project, '-game', '-windowed', '-ResX=1280', '-ResY=720', '-nosplash', "-abslog=$LogPath")
$p = Start-Process -FilePath $editor -ArgumentList $launchArgs -PassThru
Write-Output "## launched pid=$($p.Id) log=$LogPath"

$h = [IntPtr]::Zero
for ($i = 0; $i -lt 180; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output "## EXITED_EARLY code=$($p.ExitCode)"; if (Test-Path $LogPath) { Get-Content $LogPath -Tail 15 }; exit 1 }
    $w = [DG]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) after $($i)s"
Start-Sleep -Seconds $SettleSeconds

$cr = New-Object DG+RECT; [void][DG]::GetClientRect($h, [ref]$cr)
$cw = $cr.Right - $cr.Left; $ch = $cr.Bottom - $cr.Top
Write-Output "## client ${cw}x${ch}"

# Win the foreground and prove it before anything is clicked.
$gameTid = [uint32]0
[void][DG]::GetWindowThreadProcessId($h, [ref]$gameTid)
[void][DG]::AttachThreadInput([DG]::GetCurrentThreadId(), $gameTid, $true)
[void][DG]::BringWindowToTop($h); [void][DG]::SetForegroundWindow($h); [void][DG]::SetFocus($h)
[DG]::SwitchToThisWindow($h, $true)
[void][DG]::AttachThreadInput([DG]::GetCurrentThreadId(), $gameTid, $false)
Start-Sleep -Milliseconds 800

$pre = Join-Path $shotDir 'e0_before.png'
[void][DG]::Capture($h, $pre)
$bandText = [DG]::Bands($pre, 200, 110, 320, 340)
Write-Output "## image $bandText"

# Row bands come out of the IMAGE, which includes the 31 px title bar. client = image - 31.
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if (($y1 - $y0) -ge 18) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
Write-Output "## rows_in_client=$($rows.Count)"
for ($i = 0; $i -lt $rows.Count; $i++) { Write-Output "##   row[$i] client y $($rows[$i][0])..$($rows[$i][1]) center=$([int](($rows[$i][0]+$rows[$i][1])/2))" }
if ($rows.Count -lt 3) { Write-Output '## NOT_ENOUGH_ROWS: the front end is not up'; if (Test-Path $LogPath) { Get-Content $LogPath -Tail 20 }; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }
if ($Row -ge $rows.Count) { $Row = $rows.Count - 1 }

$names = @('Play', 'Settings', 'Exit')
$cy = [int](($rows[$Row][0] + $rows[$Row][1]) / 2)
$pt = New-Object DG+POINT; $pt.X = 400; $pt.Y = $cy
[void][DG]::ClientToScreen($h, [ref]$pt)
Write-Output "## target row[$Row]=$($names[$Row]) client=(400,$cy) screen=($($pt.X),$($pt.Y))"

if ([DG]::GetForegroundWindow() -ne $h) {
    Write-Output '## activation click (consumed by Windows)'
    [void][DG]::SetCursorPos($pt.X, $pt.Y); Start-Sleep -Milliseconds 250
    [DG]::Click(); Start-Sleep -Milliseconds 900
}
Write-Output "## foreground_is_game=$([DG]::GetForegroundWindow() -eq $h)"
Write-Output "## window_at_point_is_game=$([DG]::RootAt($pt.X, $pt.Y) -eq $h.ToInt64())"

# Hover: park off the rows, then move on, then compare rows INSIDE one frame.
$park = New-Object DG+POINT; $park.X = 200; $park.Y = 600
[void][DG]::ClientToScreen($h, [ref]$park)
[DG]::MoveTo($park.X, $park.Y); Start-Sleep -Milliseconds 900
$f0 = Join-Path $shotDir 'e1_parked.png'; [void][DG]::Capture($h, $f0)
Write-Output "## parked  Play=$([DG]::Lum($f0,400,$rows[0][0]+4,$rows[0][1]-4)) Settings=$([DG]::Lum($f0,400,$rows[1][0]+4,$rows[1][1]-4)) Exit=$([DG]::Lum($f0,400,$rows[2][0]+4,$rows[2][1]-4))"

[DG]::MoveTo($pt.X, $pt.Y); Start-Sleep -Milliseconds 1100
$f1 = Join-Path $shotDir 'e2_hover.png'; [void][DG]::Capture($h, $f1)
Write-Output "## hover   Play=$([DG]::Lum($f1,400,$rows[0][0]+4,$rows[0][1]-4)) Settings=$([DG]::Lum($f1,400,$rows[1][0]+4,$rows[1][1]-4)) Exit=$([DG]::Lum($f1,400,$rows[2][0]+4,$rows[2][1]-4))   (Slab 64 / SlabHovered 90 / SlabPressed 44)"

# Press while held, so a press style would be visible even if the handler refused.
[DG]::MoveTo($pt.X, $pt.Y); Start-Sleep -Milliseconds 200
[DG]::Down()
Start-Sleep -Milliseconds 300
$f2 = Join-Path $shotDir 'e3_pressed.png'; [void][DG]::Capture($h, $f2)
Write-Output "## pressed Play=$([DG]::Lum($f2,400,$rows[0][0]+4,$rows[0][1]-4)) Settings=$([DG]::Lum($f2,400,$rows[1][0]+4,$rows[1][1]-4)) Exit=$([DG]::Lum($f2,400,$rows[2][0]+4,$rows[2][1]-4))"
[DG]::Up()
Start-Sleep -Seconds 4
$f3 = Join-Path $shotDir 'e4_after.png'; [void][DG]::Capture($h, $f3)

Write-Output '## --- log evidence (the whole point) ---'
if (Test-Path $LogPath) {
    $hits = Select-String -Path $LogPath -Pattern 'GNLog|menu|Menu|night|Night|player=' -ErrorAction SilentlyContinue
    Write-Output "## log_matches=$(@($hits).Count)"
    $hits | Select-Object -Last 25 | ForEach-Object { "##   L$($_.LineNumber): $($_.Line.Trim())" }
} else { Write-Output '## NO_LOG_FILE' }

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
