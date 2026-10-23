# w45_postmove.ps1 -- press, then refresh hover with a POSTED move, then release.
#
# Every ingredient is now measured, and this is the one combination the measurements point at:
#
#   * SButton.cpp:424 reads IsHovered() at the instant of the release and :431 refuses the click if it
#     is false. That is the gate that has refused every synthetic click.
#   * IsHovered() is only refreshed by a MOVE event that Slate routes. A press and a release with no
#     move between them leaves it whatever it was, and it appears to go false once the press captures.
#   * A REAL move between press and release does refresh it -- the row went from red back to bright,
#     measured in w45_hoverarm.ps1 -- but it also cancels the press (the release then finds
#     bIsPressed false and returns at SButton.cpp:408 without ever reaching the click).
#   * REAL moves are also unreliable here: the cursor warps, and a warp can leave the widget entirely.
#   * A POSTED move cannot warp. It carries its own coordinates, goes straight into the window
#     procedure, and still runs Slate's hit test, so it should refresh IsHovered() without touching
#     the real cursor and without leaving the button.
#
# So: posted DOWN, posted 2 px move inside the row, posted move back, posted UP. If the click still does
# not fire, the front end is not operable by synthetic input on this machine and that is the honest
# conclusion, recorded as UNPROVEN rather than as a defect.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'postmove',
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
public class PM {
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
$o = New-Object PM+POINT; $o.X = 0; $o.Y = 0
[void][PM]::ClientToScreen($h, [ref]$o)
Write-Output "window=$h clientOrigin=($($o.X),$($o.Y)) settling ${SettleSeconds}s"
Start-Sleep -Seconds $SettleSeconds
[PM]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 800

$b1 = [PM]::Capture($h, "$shots`_00_a.png")
Start-Sleep -Seconds 3
$b2 = [PM]::Capture($h, "$shots`_01_b.png")
$base = [PM]::Diff($b1, $b2, 0, 1280, 320, 700)
Write-Output "baseline scene drift: $base px"

[void][PM]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 400
$parked = [PM]::Capture($h, "$shots`_02_parked.png")

function Place([int]$x, [int]$y) {
    for ($t = 0; $t -lt 20; $t++) {
        [void][PM]::SetCursorPos($o.X + $x, $o.Y + $y)
        Start-Sleep -Milliseconds 130
        $cp = New-Object PM+POINT
        [void][PM]::GetCursorPos([ref]$cp)
        if (($cp.X - $o.X) -eq $x -and ($cp.Y - $o.Y) -eq $y) { return $true }
    }
    return $false
}

$started = $false
foreach ($variant in @('down-move-up', 'move-down-move-up')) {
    Write-Output ''
    Write-Output "--- $variant ---"
    $placed = Place $RowX $RowY
    if (-not $placed) { Write-Output '  cursor would not stay on the row'; continue }
    $hover = [PM]::Capture($h, "$shots`_03_hover_$variant.png")
    $hp = [PM]::Diff($parked, $hover, 40, 1250, 90, 290)
    Write-Output "  hover repaint: $hp px"
    if ($hp -lt 8000) { Write-Output '  not hovering -- skipping'; continue }

    [void][PM]::PostMessage($h, 0x0200, [IntPtr]::Zero, [PM]::LP($RowX, $RowY))
    Start-Sleep -Milliseconds 80
    if ($variant -eq 'move-down-move-up') {
        [void][PM]::PostMessage($h, 0x0200, [IntPtr]::Zero, [PM]::LP($RowX + 2, $RowY))
        Start-Sleep -Milliseconds 60
        [void][PM]::PostMessage($h, 0x0200, [IntPtr]::Zero, [PM]::LP($RowX, $RowY))
        Start-Sleep -Milliseconds 60
    }
    [void][PM]::PostMessage($h, 0x0201, [IntPtr]1, [PM]::LP($RowX, $RowY))
    Start-Sleep -Milliseconds 120

    if ($variant -eq 'down-move-up') {
        $held = [PM]::Capture($h, "$shots`_04_held_$variant.png")
        Write-Output ("  pressed state: {0} px vs hover" -f [PM]::Diff($hover, $held, 40, 1250, 90, 290))
    }

    # The posted move refreshes the hover hit test without touching the real cursor.
    [void][PM]::PostMessage($h, 0x0200, [IntPtr]::Zero, [PM]::LP($RowX + 2, $RowY))
    Start-Sleep -Milliseconds 120
    [void][PM]::PostMessage($h, 0x0200, [IntPtr]::Zero, [PM]::LP($RowX, $RowY))
    Start-Sleep -Milliseconds 120
    [void][PM]::PostMessage($h, 0x0202, [IntPtr]::Zero, [PM]::LP($RowX, $RowY))
    Start-Sleep -Seconds 2

    $after = [PM]::Capture($h, "$shots`_05_after_$variant.png")
    Write-Output ("  rows: {0} px changed vs parked" -f [PM]::Diff($parked, $after, 40, 1250, 90, 290))
    $s1 = [PM]::Capture($h, "$shots`_06_scene_a_$variant.png")
    Start-Sleep -Seconds 3
    $s2 = [PM]::Capture($h, "$shots`_07_scene_b_$variant.png")
    $drift = [PM]::Diff($s1, $s2, 0, 1280, 320, 700)
    Write-Output ("  scene drift: {0} px (baseline {1})" -f $drift, $base)
    if ($drift -gt 5000) { $started = $true; Write-Output '  RESULT: the world is running'; break }
}

Write-Output ''
Write-Output "night started: $started"
$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
