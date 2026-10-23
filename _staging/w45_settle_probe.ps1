# w45_settle_probe.ps1 -- wait out the startup transient, then click once, cleanly.
#
# MEASURED (w45_geom_probe.ps1, 16 samples one second apart): the window rect is rock stable at
# (312,125)-(1608,884) with client origin (320,156) for the whole run, but SetCursorPos to a fixed
# screen point lands somewhere else for the first ~9 seconds -- (912,313), (353,0), (336,250),
# (984,407) -- and then lands exactly 7 times in a row from t=9 onward. So the cursor warp is a
# STARTUP TRANSIENT, not a permanent condition, and every click this session was either inside it or
# sent immediately after a foreground fight that appears to re-trigger it.
#
# The protocol here is therefore deliberately boring:
#   1. launch, wait for the window, then wait 14 s and touch NOTHING;
#   2. activate once, with plain SetForegroundWindow, and verify;
#   3. prove the pointer is on the row by measuring the hover repaint, and prove it landed;
#   4. click twice 1.5 s apart -- if the window had to be activated by the first click, Windows eats
#      it, and the second is the click the player meant;
#   5. capture after each and report what changed.
#
# No AttachThreadInput, no ALT tap, no minimize/restore: each of those was suspected of restarting
# the transient, and none of them is needed if the window is simply left alone to settle.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'settle',
    [int]$RowX = 400,
    [int]$RowY = 152,
    [int]$SettleSeconds = 14
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class ST {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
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
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output 'EXITED_EARLY'; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
$o = New-Object ST+POINT; $o.X = 0; $o.Y = 0
[void][ST]::ClientToScreen($h, [ref]$o)
Write-Output "window=$h clientOrigin=($($o.X),$($o.Y)) -- settling for $SettleSeconds s"
Start-Sleep -Seconds $SettleSeconds

# Confirm the transient is over before anything is measured against the window.
$warp = 0
for ($k = 0; $k -lt 5; $k++) {
    [void][ST]::SetCursorPos($o.X + $RowX, $o.Y + $RowY)
    Start-Sleep -Milliseconds 150
    $cp = New-Object ST+POINT
    [void][ST]::GetCursorPos([ref]$cp)
    if (($cp.X - $o.X) -ne $RowX -or ($cp.Y - $o.Y) -ne $RowY) { $warp++ }
}
Write-Output "cursor round-trips that missed: $warp of 5 (0 means the cursor obeys now)"

$fg = [ST]::SetForegroundWindow($h)
Start-Sleep -Milliseconds 700
$fg = ([ST]::GetForegroundWindow() -eq $h)
Write-Output "foreground=$fg"

$menu = [ST]::Capture($h, "$shots`_a_menu.png")
Write-Output "menu=$menu"

[void][ST]::SetCursorPos(20, 20)
Start-Sleep -Milliseconds 500
$parked = [ST]::Capture($h, "$shots`_b_parked.png")
[void][ST]::SetCursorPos($o.X + $RowX, $o.Y + $RowY)
Start-Sleep -Milliseconds 600
$hover = [ST]::Capture($h, "$shots`_c_hover.png")
$hoverPx = [ST]::Diff($parked, $hover, 40, 1250, 100, 320)
Write-Output "hover repaint = $hoverPx px (a row is >8000, a miss is ~180)"

for ($click = 1; $click -le 2; $click++) {
    [void][ST]::SetCursorPos($o.X + $RowX, $o.Y + $RowY)
    Start-Sleep -Milliseconds 250
    [ST]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    [ST]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 1600
    $after = [ST]::Capture($h, "$shots`_d_click$click.png")
    $d = [ST]::Diff($menu, $after, 0, 1280, 0, 700)
    Write-Output ("click {0}: {1} px changed vs the menu" -f $click, $d)
    if ($d -gt 50000) { Write-Output "RESULT: the menu is gone after click $click"; break }
}

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
