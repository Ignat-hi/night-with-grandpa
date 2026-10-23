# w45_pixdiff.ps1 -- count differing pixels between two PNGs inside a rectangle.
#
# Written because the first attempt looped GetPixel from PowerShell: 42 500 pixels per band times
# four comparisons did not finish in five minutes. LockBits + a C# loop does the same work in
# milliseconds, which is the difference between an instrument and a hang.

param(
    [Parameter(Mandatory = $true)][string]$A,
    [Parameter(Mandatory = $true)][string]$B,
    [int]$X0 = 40, [int]$X1 = 1250, [int]$Y0 = 198, [int]$Y1 = 232,
    [int]$Threshold = 6
)

Add-Type -AssemblyName System.Drawing
# Inline C# does NOT inherit -AssemblyName: System.Drawing must be named as a referenced assembly,
# or the compiler cannot see System.Drawing.Imaging and every call fails with 'type not found'.
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class PixDiff {
    public static string Compare(string pathA, string pathB, int x0, int x1, int y0, int y1, int threshold) {
        using (Bitmap a = new Bitmap(pathA))
        using (Bitmap b = new Bitmap(pathB)) {
            int w = Math.Min(a.Width, b.Width);
            int h = Math.Min(a.Height, b.Height);
            if (x1 > w) x1 = w;
            if (y1 > h) y1 = h;
            if (x0 < 0) x0 = 0;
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
            long diff = 0; int max = 0; long total = 0;
            for (int y = y0; y < y1; y++) {
                int row = y * stride;
                for (int x = x0; x < x1; x++) {
                    int i = row + x * 4;
                    int d = Math.Abs(ba[i] - bb[i]) + Math.Abs(ba[i+1] - bb[i+1]) + Math.Abs(ba[i+2] - bb[i+2]);
                    if (d > threshold) diff++;
                    if (d > max) max = d;
                    total++;
                }
            }
            return String.Format("diff={0}/{1} ({2:F2}%) maxdelta={3}", diff, total, (total == 0 ? 0.0 : 100.0 * diff / total), max);
        }
    }
}
"@

Write-Output ("{0} vs {1} band=({2},{3})-({4},{5}) -> {6}" -f (Split-Path $A -Leaf), (Split-Path $B -Leaf), $X0, $Y0, $X1, $Y1, [PixDiff]::Compare($A, $B, $X0, $X1, $Y0, $Y1, $Threshold))
