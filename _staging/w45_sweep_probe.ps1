# w45_sweep_probe.ps1 -- where, if anywhere, does the pointer reach the menu?
#
# The measured facts are now: the menu is up, the world is paused (0 pixels changed over 3 s across 486 400 px of scene,
# verified by w45_pausecheck.ps1), the OS cursor is visible, and the input mode is GameAndUI (GNMenuSystem.cpp:1335-1355). Yet
# neither a click nor ENTER does anything. That leaves the pointer position itself.
#
# So this probe walks the cursor down the window in 10 px steps and captures after each step with
# PrintWindow (which photographs the window, not the desktop, so a browser on top cannot lie). The
# capture is compared with the first one inside the menu band only. A step that repaints the rows is
# a step where the pointer is over a row -- and that is the coordinate a click has to use.
#
# Reported per step: the cursor position read back (a warp shows up as a mismatch) and the diff.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'sweep',
    [int]$X = 400,
    [int]$YFrom = 110,
    [int]$YTo = 300,
    [int]$YStep = 10
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class SW {
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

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

    public static long Diff(string pa, string pb, int x0, int x1, int y0, int y1) {
        using (Bitmap a = new Bitmap(pa))
        using (Bitmap b = new Bitmap(pb)) {
            int w = Math.Min(a.Width, b.Width), h = Math.Min(a.Height, b.Height);
            if (x1 > w) x1 = w; if (y1 > h) y1 = h;
            Rectangle rect = new Rectangle(0, 0, w, h);
            BitmapData da = a.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            BitmapData db = b.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            int stride = da.Stride;
            byte[] ba = new byte[stride * h]; byte[] bb = new byte[stride * h];
            Marshal.Copy(da.Scan0, ba, 0, ba.Length);
            Marshal.Copy(db.Scan0, bb, 0, bb.Length);
            a.UnlockBits(da); b.UnlockBits(db);
            long diff = 0;
            for (int y = y0; y < y1; y++) {
                int row = y * stride;
                for (int x = x0; x < x1; x++) {
                    int i = row + x * 4;
                    if (Math.Abs(ba[i]-bb[i]) + Math.Abs(ba[i+1]-bb[i+1]) + Math.Abs(ba[i+2]-bb[i+2]) > 8) diff++;
                }
            }
            return diff;
        }
    }
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
Start-Sleep -Seconds 8

$o = New-Object SW+POINT; $o.X = 0; $o.Y = 0
[void][SW]::ClientToScreen($h, [ref]$o)
Write-Output "client origin=($($o.X),$($o.Y))"

# Park away from the rows first: that frame is the reference every step is compared against.
[void][SW]::SetCursorPos(20, 20)
Start-Sleep -Milliseconds 400
$base = [SW]::Capture($h, "$shots`_base.png")
Write-Output "base=$base"

$rows = @()
for ($y = $YFrom; $y -le $YTo; $y += $YStep) {
    [void][SW]::SetCursorPos($o.X + $X, $o.Y + $y)
    Start-Sleep -Milliseconds 260
    $cp = New-Object SW+POINT
    [void][SW]::GetCursorPos([ref]$cp)
    $img = [SW]::Capture($h, ("{0}`_y{1}.png" -f $shots, $y))
    $d = [SW]::Diff($base, $img, 40, 1250, 100, 300)
    $rows += [pscustomobject]@{ clientY = $y; landedX = $cp.X - $o.X; landedY = $cp.Y - $o.Y; menuDiff = $d }
}

Write-Output ''
Write-Output 'clientY  landedX  landedY  diff-in-menu-band(100..300)'
foreach ($r in $rows) {
    Write-Output ("{0,7}  {1,7}  {2,7}  {3}" -f $r.clientY, $r.landedX, $r.landedY, $r.menuDiff)
}

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
