# w45_imgdiff.ps1 -- count changed pixels between two PNGs inside a region.
#
# Used to answer "what did that key actually do" without another 60 s game launch. The region is given
# in image coordinates; the captures are client-sized with the title bar at the top, so the menu band
# is y 90..290 (rows at image y 168..262).
#
#   powershell -File _staging\w45_imgdiff.ps1 -A a.png -B b.png [-X0 40 -X1 1250 -Y0 90 -Y1 290]

param(
    [Parameter(Mandatory = $true)][string]$A,
    [Parameter(Mandatory = $true)][string]$B,
    [int]$X0 = 40,
    [int]$X1 = 1250,
    [int]$Y0 = 90,
    [int]$Y1 = 290,
    [int]$Threshold = 8
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class ID {
    public static long Diff(string pa, string pb, int x0, int x1, int y0, int y1, int th) {
        using (Bitmap a = new Bitmap(pa))
        using (Bitmap b = new Bitmap(pb)) {
            int w = Math.Min(a.Width, b.Width), h = Math.Min(a.Height, b.Height);
            if (x1 > w) x1 = w; if (y1 > h) y1 = h;
            if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0;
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
                    if (Math.Abs(ba[i]-bb[i]) + Math.Abs(ba[i+1]-bb[i+1]) + Math.Abs(ba[i+2]-bb[i+2]) > th) diff++;
                }
            }
            return diff;
        }
    }
    // Per-row changed counts, so a band can be attributed to the row that moved rather than summed.
    public static string Rows(string pa, string pb, int y0, int y1, int th) {
        using (Bitmap a = new Bitmap(pa))
        using (Bitmap b = new Bitmap(pb)) {
            int w = Math.Min(a.Width, b.Width), h = Math.Min(a.Height, b.Height);
            if (y1 > h) y1 = h;
            Rectangle rect = new Rectangle(0, 0, w, h);
            BitmapData da = a.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            BitmapData db = b.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            int stride = da.Stride;
            byte[] ba = new byte[stride * h]; byte[] bb = new byte[stride * h];
            Marshal.Copy(da.Scan0, ba, 0, ba.Length);
            Marshal.Copy(db.Scan0, bb, 0, bb.Length);
            a.UnlockBits(da); b.UnlockBits(db);
            System.Text.StringBuilder sb = new System.Text.StringBuilder();
            int runStart = -1; long runSum = 0;
            for (int y = y0; y < y1; y++) {
                int row = y * stride; long c = 0;
                for (int x = 40; x < 1250 && x < w; x++) {
                    int i = row + x * 4;
                    if (Math.Abs(ba[i]-bb[i]) + Math.Abs(ba[i+1]-bb[i+1]) + Math.Abs(ba[i+2]-bb[i+2]) > th) c++;
                }
                if (c > 50) { if (runStart < 0) runStart = y; runSum += c; }
                else if (runStart >= 0) { sb.AppendFormat("y {0}-{1}: {2} px  ", runStart, y - 1, runSum); runStart = -1; runSum = 0; }
            }
            if (runStart >= 0) sb.AppendFormat("y {0}-{1}: {2} px  ", runStart, y1 - 1, runSum);
            return sb.ToString().Trim();
        }
    }
}
"@

$d = [ID]::Diff($A, $B, $X0, $X1, $Y0, $Y1, $Threshold)
Write-Output ("region ({0},{1})-({2},{3}): {4} px changed" -f $X0, $Y0, $X1, $Y1, $d)
Write-Output ("row runs: " + [ID]::Rows($A, $B, $Y0, $Y1, $Threshold))
