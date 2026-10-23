# w45_pause_probe.ps1 -- is the menu actually pausing the world in the packaged build?
#
# ApplyInputMode runs only AFTER APlayerController::SetPause succeeds (GNMenuSystem.cpp:1372-1396),
# so if the pause is refused the menu is presented with the cursor still hidden and no widget
# input -- a front end that draws correctly and cannot be operated. The measured cursor bit in the
# packaged build is visible=False while the menu is up, which is that symptom.
#
# The world's own motion decides it: a paused world renders the same frame, a running world does
# not. Two PrintWindow captures 6 s apart, compared pixel by pixel, answering "is anything moving
# behind the menu" without needing a log -- Shipping writes none.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'pause',
    [int]$GapSeconds = 6
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class PZ {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetCursorInfo(ref CURSORINFO ci);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct CURSORINFO { public int cbSize; public int flags; public IntPtr hCursor; public POINT ptScreenPos; }

    public static string Capture(IntPtr h, string path) {
        RECT cr;
        if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
        if (w <= 0 || hh <= 0) return null;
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

    // Count differing pixels between two images in a rectangle, ignoring the menu band so that a
    // static widget cannot hide a moving world.
    public static string Compare(string pa, string pb, int y0, int y1) {
        using (Bitmap a = new Bitmap(pa))
        using (Bitmap b = new Bitmap(pb)) {
            int w = Math.Min(a.Width, b.Width);
            int h = Math.Min(a.Height, b.Height);
            if (y1 > h) y1 = h;
            if (y0 < 0) y0 = 0;
            Rectangle rect = new Rectangle(0, 0, w, h);
            BitmapData da = a.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            BitmapData db = b.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            int stride = da.Stride;
            byte[] ba = new byte[stride * h];
            byte[] bb = new byte[stride * h];
            Marshal.Copy(da.Scan0, ba, 0, ba.Length);
            Marshal.Copy(db.Scan0, bb, 0, bb.Length);
            a.UnlockBits(da);
            b.UnlockBits(db);
            long diff = 0; long total = 0; int max = 0;
            for (int y = y0; y < y1; y++) {
                int row = y * stride;
                for (int x = 0; x < w; x++) {
                    int i = row + x * 4;
                    int d = Math.Abs(ba[i] - bb[i]) + Math.Abs(ba[i+1] - bb[i+1]) + Math.Abs(ba[i+2] - bb[i+2]);
                    if (d > 8) diff++;
                    if (d > max) max = d;
                    total++;
                }
            }
            return String.Format("diff={0}/{1} ({2:F2}%) maxdelta={3}", diff, total, (total == 0 ? 0.0 : 100.0 * diff / total), max);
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

$ci = New-Object PZ+CURSORINFO
$ci.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($ci)
[void][PZ]::GetCursorInfo([ref]$ci)
Write-Output "cursor visible=$((($ci.flags -band 1) -eq 1))"

$a = [PZ]::Capture($h, "$shots`_a.png")
Start-Sleep -Seconds $GapSeconds
$b = [PZ]::Capture($h, "$shots`_b.png")
Write-Output "captures: $a | $b"

# The menu panel occupies roughly the top 280 rows; compare BELOW it so a static widget cannot
# mask a moving scene.
Write-Output ("world below the menu (y 300..720): " + [PZ]::Compare($a, $b, 300, 720))
Write-Output ("whole client (y 0..720):           " + [PZ]::Compare($a, $b, 0, 720))

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
