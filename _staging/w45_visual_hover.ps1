# w45_visual_hover.ps1 -- three frames that can be read by eye: parked, on the first row, on the last row.
#
# The numeric hover score has been ambiguous because a "parked" baseline can itself contain a
# highlighted row, which makes a real hover measure ~180 px and look like a dead widget. Instead of
# arguing with the number, this probe saves three frames with the cursor in three known places and
# reports the pairwise diffs. Reading them settles which row is where and what hover looks like.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'vis',
    [int]$SettleSeconds = 12
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class VH {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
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
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output 'EXITED_EARLY'; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
Start-Sleep -Seconds $SettleSeconds
[VH]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 800
Write-Output "foreground=$([VH]::GetForegroundWindow() -eq $h)"

$o = New-Object VH+POINT; $o.X = 0; $o.Y = 0
[void][VH]::ClientToScreen($h, [ref]$o)
Write-Output "clientOrigin=($($o.X),$($o.Y))"

function Snap([string]$name, [int]$x, [int]$y) {
    [void][VH]::SetCursorPos($o.X + $x, $o.Y + $y)
    Start-Sleep -Milliseconds 650
    $cp = New-Object VH+POINT
    [void][VH]::GetCursorPos([ref]$cp)
    $img = [VH]::Capture($h, "$shots`_$name.png")
    # Return one object, not a path plus a log line: the first version wrote the log line into the
    # pipeline too, so the caller's $a became an ARRAY and every Diff() call failed with
    # "Illegal characters in path" while the images themselves were fine.
    return [pscustomobject]@{ Name = $name; Image = $img; LandedX = ($cp.X - $o.X); LandedY = ($cp.Y - $o.Y) }
}

$a = Snap 'a_parked' 20 20
$b = Snap 'b_play' 400 152
$c = Snap 'c_quit' 400 215
$d = Snap 'd_settings' 400 182
foreach ($s in @($a, $b, $c, $d)) {
    Write-Output ("  {0}: landed ({1},{2}) -> {3}" -f $s.Name, $s.LandedX, $s.LandedY, $s.Image)
}

Write-Output ''
Write-Output ("parked vs play    : {0} px" -f [VH]::Diff($a.Image, $b.Image, 40, 1250, 90, 290))
Write-Output ("play vs settings  : {0} px" -f [VH]::Diff($b.Image, $d.Image, 40, 1250, 90, 290))
Write-Output ("play vs quit      : {0} px" -f [VH]::Diff($b.Image, $c.Image, 40, 1250, 90, 290))
Write-Output ("parked vs settings: {0} px" -f [VH]::Diff($a.Image, $d.Image, 40, 1250, 90, 290))

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
