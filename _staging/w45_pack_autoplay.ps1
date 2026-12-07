# w45_pack_autoplay.ps1 -- can the packaged Shipping build reach a night WITHOUT a mouse click?
#
# WHY: in editor -game mode (Development, logged) a single injected click on Играть fires the handler
# ("menu play RESUMED a night already in progress", 6 cutscene events, threat navigating). In the
# packaged Shipping build the same click sets the pressed style (Play 90.4 -> 59.0 while held) but the
# menu never closes, and Shipping has logging compiled out, so nothing can say which gate refused.
#
# The project already ships the answer to "how does an unattended run start a night": gn.night.autoplay
# (Source/GrandpaNight/GNMenuSystem.cpp:2442, registered at :2585), which dismisses the front end and
# unpauses the world. It is an FAutoConsoleCommand, and UEngine::Init parses -ExecCmds
# (Engine/Source/Runtime/Engine/Private/UnrealEngine.cpp:2552) with no Shipping guard.
#
# So this probe asks one question with one signal: does the front end disappear when the only input is
# the command line? Menu presence is measured as near-white glyph pixels in the title band, which
# auto-exposure cannot turn off, plus the row luminance that distinguishes slab (64) from hovered (90).
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'autoplay',
    [string]$ExecCmd = 'gn.night.autoplay',
    [int]$MaxWaitSeconds = 120
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class AP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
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
    public static string Lum(string path, int x, int y0, int y1) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; int n = 0;
            for (int y = y0; y <= y1 && y < b.Height; y++) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (n == 0 ? "n/a" : (s / n).ToString("F1"));
        }
    }
    public static string Mean(string path) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; long n = 0;
            for (int y = 0; y < b.Height; y += 4)
                for (int x = 0; x < b.Width; x += 4) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (s / n).ToString("F1");
        }
    }
}
"@

$shotDir = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shotDir | Out-Null
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

# One argument element containing the quoted command: UE parses -ExecCmds="..." as one value.
$exec = "-ExecCmds=`"$ExecCmd`""
$launchArgs = @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash', $exec)
Write-Output "## launch_args=$($launchArgs -join ' ')"
$p = Start-Process -FilePath $Exe -ArgumentList $launchArgs -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [AP]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"

# The menu is presented within a few seconds of the first frame; then the command either closes it or not.
$closedAt = -1
for ($t = 0; $t -le $MaxWaitSeconds; $t += 2) {
    Start-Sleep -Seconds 2
    $f = Join-Path $shotDir (('t{0:d3}.png' -f $t))
    if (-not [AP]::Capture($h, $f)) { Write-Output "## t=${t}s capture_failed"; continue }
    $txt = [AP]::TextPixels($f, 40, 340, 55, 130, 180)
    $mean = [AP]::Mean($f)
    Write-Output "## t=${t}s title_text_px=$txt frame_mean=$mean"
    if ($closedAt -lt 0 -and $txt -lt 300) { $closedAt = $t; Write-Output "## FRONT_END_GONE_AT=${t}s" }
    if ($closedAt -ge 0 -and $t -ge ($closedAt + 12)) { break }
}

if ($closedAt -lt 0) { Write-Output '## FRONT_END_NEVER_CLOSED' } else { Write-Output "## closed_at=$($closedAt)s" }

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
