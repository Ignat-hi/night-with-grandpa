# w45_click2_probe.ps1 -- a click on a row that is PROVEN to receive hover.
#
# The sweep established that the pointer reaches the menu: client y 140..190 repaints the Play row
# and 210..230 repaints Settings, and the cursor lands exactly where it is put. Earlier clicks all
# failed, but every one of them was sent when GetForegroundWindow was some other window, and Windows
# eats the first click on a window it has to activate.
#
# So this probe keeps the foreground check, clicks the row that is proven hot, and captures while the
# button is HELD. A held press that renders the pressed state proves the press is delivered and puts
# the defect inside the action handler; a held press that renders nothing proves the button-down
# never arrives even though the move does.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'click2',
    [int]$X = 400,
    [int]$Y = 165
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class CK {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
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

# Win the foreground properly; retry with a restore cycle if the plain call is refused.
[void][CK]::SetForegroundWindow($h)
Start-Sleep -Milliseconds 400
if ([CK]::GetForegroundWindow() -ne $h) {
    [void][CK]::ShowWindow($h, 6); Start-Sleep -Milliseconds 500
    [void][CK]::ShowWindow($h, 9); Start-Sleep -Milliseconds 600
}
Write-Output "foreground=$([CK]::GetForegroundWindow() -eq $h)"

$o = New-Object CK+POINT; $o.X = 0; $o.Y = 0
[void][CK]::ClientToScreen($h, [ref]$o)
Write-Output "client origin=($($o.X),$($o.Y))"

# Park, then hover the target row: the hover frame is the reference for the press.
[void][CK]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 350
$parked = [CK]::Capture($h, "$shots`_a_parked.png")
[void][CK]::SetCursorPos($o.X + $X, $o.Y + $Y); Start-Sleep -Milliseconds 500
$hover = [CK]::Capture($h, "$shots`_b_hover.png")
Write-Output ("hover vs parked (menu band 100..320): {0} px" -f [CK]::Diff($parked, $hover, 40, 1250, 100, 320))

$cp = New-Object CK+POINT; [void][CK]::GetCursorPos([ref]$cp)
Write-Output "cursor at ($($cp.X - $o.X),$($cp.Y - $o.Y)) client"

# Press and HOLD, capturing while held: the pressed state is the proof that button-down arrives.
[CK]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 450
$held = [CK]::Capture($h, "$shots`_c_held.png")
Write-Output ("held vs hover (menu band 100..320):  {0} px" -f [CK]::Diff($hover, $held, 40, 1250, 100, 320))

[CK]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Seconds 5
$released = [CK]::Capture($h, "$shots`_d_after_release.png")
Write-Output ("after release vs hover (whole):      {0} px" -f [CK]::Diff($hover, $released, 0, 1280, 0, 700))
Write-Output "shots: $parked | $hover | $held | $released"

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
