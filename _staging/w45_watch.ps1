# w45_watch.ps1 -- is the packaged front end FROZEN, and does it thaw?
#
# WHY: the sweep measured one identical frame for 34 different cursor positions over ~17 s (Play 90.4,
# others 64.1), and the autoplay run measured a byte-identical frame mean (52,2) for 120 s. A hover that
# never moves while the cursor does is not a hit-test offset -- it is a frame that is not being repainted.
# The same click on the same code fires in editor -game mode, so the product's input path is not suspect
# yet; what is suspect is that the packaged process is not running its loop.
#
# The cheapest way to separate "idle" from "busy compiling" is CPU: a stalled PSO compile burns cores,
# a blocked/idle game does not. So this samples CPU percent and the frame together, and at t=CLICK_AT it
# tries the click again, to see whether the front end answers once the process settles.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'watch',
    [int]$TotalSeconds = 240,
    [int]$ClickAt = 200
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class WT {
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
    public static void Click() {
        INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0002;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
        System.Threading.Thread.Sleep(120);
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
    public static string Mean(string path) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; long n = 0;
            for (int y = 0; y < b.Height; y += 4)
                for (int x = 0; x < b.Width; x += 4) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (s / n).ToString("F2");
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
    // Byte-level difference between two captures: a frozen frame gives 0, anything repainted does not.
    public static long Diff(string a, string b) {
        using (Bitmap x = new Bitmap(a))
        using (Bitmap y = new Bitmap(b)) {
            if (x.Width != y.Width || x.Height != y.Height) return -1;
            long n = 0;
            for (int j = 0; j < x.Height; j += 2)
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
    $w = [WT]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"
for ($a = 0; $a -lt 12; $a++) {
    [void][WT]::ForceForeground($h)
    Start-Sleep -Milliseconds 500
    if ([WT]::GetForegroundWindow() -eq $h) { break }
}
Write-Output "## foreground_is_game=$([WT]::GetForegroundWindow() -eq $h)"

$cores = [Environment]::ProcessorCount
$prevFile = $null
$prevCpu = $null
$prevClock = $null
$clicked = $false

for ($t = 0; $t -le $TotalSeconds; $t += 10) {
    $p.Refresh()
    if ($p.HasExited) { Write-Output "## PROCESS_EXITED at t=${t}s code=$($p.ExitCode)"; break }
    $cpu = $p.TotalProcessorTime.TotalSeconds
    $now = Get-Date
    $cpuPct = -1.0
    if ($null -ne $prevCpu) {
        $wall = ($now - $prevClock).TotalSeconds
        $cpuPct = [math]::Round((($cpu - $prevCpu) / $wall) * 100.0 / $cores, 1)
    }
    $prevCpu = $cpu; $prevClock = $now

    $f = Join-Path $shotDir (('w{0:d3}.png' -f $t))
    if (-not [WT]::Capture($h, $f)) { Write-Output "## t=${t}s capture_failed"; continue }
    $mean = [WT]::Mean($f)
    $txt = [WT]::TextPixels($f, 40, 340, 55, 130, 180)
    $play = [WT]::Lum($f, 400, 170, 191)
    $changed = 'n/a'
    if ($null -ne $prevFile) { $changed = [WT]::Diff($prevFile, $f) }
    Write-Output "## t=${t}s cpu_pct=$cpuPct cpu_s=$([math]::Round($cpu,1)) mean=$mean title_text_px=$txt play_lum=$play px_changed_vs_prev=$changed"
    $prevFile = $f

    # One deliberate click, at a known foreground, once the process has had time to settle.
    if (-not $clicked -and $t -ge $ClickAt) {
        $clicked = $true
        $scr = New-Object WT+POINT; $scr.X = 400; $scr.Y = 150
        [void][WT]::ClientToScreen($h, [ref]$scr)
        [void][WT]::SetCursorPos($scr.X, $scr.Y)
        Start-Sleep -Milliseconds 600
        $c = New-Object WT+POINT; [void][WT]::GetCursorPos([ref]$c)
        Write-Output "## CLICK at client(400,150) screen=($($scr.X),$($scr.Y)) cursor_readback=($($c.X),$($c.Y)) foreground=$([WT]::GetForegroundWindow() -eq $h)"
        [WT]::MoveTo($scr.X, $scr.Y)
        Start-Sleep -Milliseconds 400
        [WT]::Click()
        Start-Sleep -Milliseconds 800
        $fc = Join-Path $shotDir 'after_click.png'
        [void][WT]::Capture($h, $fc)
        Write-Output "## after_click title_text_px=$([WT]::TextPixels($fc, 40, 340, 55, 130, 180)) play_lum=$([WT]::Lum($fc, 400, 170, 191))"
    }
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
