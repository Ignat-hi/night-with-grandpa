# w45_postpress.ps1 -- separate "the press was dropped by the OS" from "the press was dropped by UE".
#
# The title-bar test in w45_fg_probe.ps1 is the anchor: a click on the OS-drawn title bar did NOT make
# the window foreground, and nothing in the game can refuse a title-bar click. So injected mouse
# BUTTON events are being consumed before any application sees them (RustDesk runs four processes and
# installs an input hook), while injected MOVES are not -- which is why hover has always worked and
# clicks never have.
#
# PostMessage goes straight into the window procedure and never passes through a hook. So this probe
# posts the press with NO release and looks for the button's pressed state:
#   * pressed state appears  -> UE received the press, and the click path can be driven this way;
#   * nothing appears        -> UE drops the posted press as well, which is a different (Slate-level)
#                              question and the last one left.
# Then it posts the release and checks whether the menu closed.
#
# The press coordinates come from a verified hover, so the widget under the point is known good.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'postpress',
    [int]$SettleSeconds = 12,
    [int]$RowX = 400,
    [int]$RowY = 152
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class PP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    public static IntPtr LP(int x, int y) { return (IntPtr)((y << 16) | (x & 0xFFFF)); }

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
$o = New-Object PP+POINT; $o.X = 0; $o.Y = 0
[void][PP]::ClientToScreen($h, [ref]$o)
Write-Output "window=$h clientOrigin=($($o.X),$($o.Y)) settling ${SettleSeconds}s"
Start-Sleep -Seconds $SettleSeconds
[PP]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 900
Write-Output "foreground=$([PP]::GetForegroundWindow() -eq $h)"

# Parked reference, then a verified hover on the target row.
[void][PP]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 500
$parked = [PP]::Capture($h, "$shots`_a_parked.png")
$placed = $false
for ($t = 0; $t -lt 20; $t++) {
    [void][PP]::SetCursorPos($o.X + $RowX, $o.Y + $RowY)
    Start-Sleep -Milliseconds 140
    $cp = New-Object PP+POINT
    [void][PP]::GetCursorPos([ref]$cp)
    if (($cp.X - $o.X) -eq $RowX -and ($cp.Y - $o.Y) -eq $RowY) { $placed = $true; break }
}
Write-Output "cursor placed on the row: $placed"
$hover = [PP]::Capture($h, "$shots`_b_hover.png")
Write-Output ("hover repaint: {0} px" -f [PP]::Diff($parked, $hover, 40, 1250, 90, 290))

# A move first, so Slate's pointer state agrees with the press that follows.
[void][PP]::PostMessage($h, 0x0200, [IntPtr]::Zero, [PP]::LP($RowX, $RowY))
Start-Sleep -Milliseconds 120

# Press ONLY. No release is posted yet, so a pressed visual is unambiguous proof of delivery.
[void][PP]::PostMessage($h, 0x0201, [IntPtr]1, [PP]::LP($RowX, $RowY))
Start-Sleep -Milliseconds 500
$pressed = [PP]::Capture($h, "$shots`_c_pressed.png")
$pressDelta = [PP]::Diff($hover, $pressed, 40, 1250, 90, 290)
Write-Output ("posted press vs hover: {0} px  (0 means the press was dropped)" -f $pressDelta)

# Release: if the button was pressed, this is where OnClicked fires and the menu closes.
[void][PP]::PostMessage($h, 0x0202, [IntPtr]::Zero, [PP]::LP($RowX, $RowY))
Start-Sleep -Seconds 3
$after = [PP]::Capture($h, "$shots`_d_after.png")
Write-Output ("posted release vs hover: {0} px" -f [PP]::Diff($hover, $after, 40, 1250, 90, 290))
Write-Output ("after release vs parked: {0} px on the menu band, {1} px whole frame" -f `
    [PP]::Diff($parked, $after, 40, 1250, 90, 290), [PP]::Diff($parked, $after, 0, 1280, 0, 700))

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
