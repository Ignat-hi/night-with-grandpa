# w45_hoverarm.ps1 -- make the release arrive while the button is hovered, which is what SButton requires.
#
# THE MECHANISM, read from the engine rather than guessed (SButton.cpp:403-464):
#
#   bMeetsPressedRequirements && left button          -> Release()
#   bool bEventOverButton = IsHovered();               // :424
#   if (bEventOverButton) { ... ExecuteOnClick(); }    // :431-443
#
# So a press and a release at the same point still produce NO click if the widget is not hovered at the
# instant of the release. Measured here: a press turns the row red (pressed), the release turns it back
# to plain, and no click fires -- i.e. Release() ran (so bIsPressed was true) and then IsHovered() was
# false, so the click was refused at :431. That is exactly the observed shape, and it also explains why
# hover looked "dead" after every press: the row was left un-hovered, not stuck.
#
# The instrument consequence: the press must be followed by a REAL pointer move over the row before the
# release, so that Slate's hover state is re-armed from the real cursor. A posted move is not enough --
# posted messages do not come with a hit test.
#
# Everything here therefore goes: verified hover -> posted press -> real 1 px move out and back ->
# posted release -> is the menu gone?
#
# Also checked first: whether the row sets EButtonClickMethod::MouseDown, which would fire OnClicked on
# the PRESS and need no hover at all.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'hoverarm',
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
public class HA {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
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
$o = New-Object HA+POINT; $o.X = 0; $o.Y = 0
[void][HA]::ClientToScreen($h, [ref]$o)
Write-Output "window=$h clientOrigin=($($o.X),$($o.Y)) settling ${SettleSeconds}s"
Start-Sleep -Seconds $SettleSeconds
[HA]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 900
Write-Output "foreground=$([HA]::GetForegroundWindow() -eq $h)"

[void][HA]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 500
$parked = [HA]::Capture($h, "$shots`_a_parked.png")

function Place([int]$x, [int]$y) {
    for ($t = 0; $t -lt 20; $t++) {
        [void][HA]::SetCursorPos($o.X + $x, $o.Y + $y)
        Start-Sleep -Milliseconds 130
        $cp = New-Object HA+POINT
        [void][HA]::GetCursorPos([ref]$cp)
        if (($cp.X - $o.X) -eq $x -and ($cp.Y - $o.Y) -eq $y) { return $true }
    }
    return $false
}

$placed = Place $RowX $RowY
Write-Output "cursor placed on row: $placed"
$hover = [HA]::Capture($h, "$shots`_b_hover.png")
Write-Output ("hover repaint: {0} px" -f [HA]::Diff($parked, $hover, 40, 1250, 90, 290))
if (-not $placed) { Write-Output 'ABORT: could not place the cursor'; Stop-Process -Id $p.Id -Force; exit 3 }

# Press. Posted, so no input hook can eat it, and lParam puts it exactly where the hover proved the row.
[void][HA]::PostMessage($h, 0x0201, [IntPtr]1, [HA]::LP($RowX, $RowY))
Start-Sleep -Milliseconds 400
$pressed = [HA]::Capture($h, "$shots`_c_pressed.png")
Write-Output ("press accepted (pressed vs hover): {0} px" -f [HA]::Diff($hover, $pressed, 40, 1250, 90, 290))

# Re-arm hover with REAL moves: 1 px right, then back. Slate re-runs its hit test on each real move,
# so IsHovered() is true again when the release arrives -- which is the condition at SButton.cpp:424.
[void][HA]::SetCursorPos($o.X + $RowX + 1, $o.Y + $RowY)
Start-Sleep -Milliseconds 90
[void][HA]::SetCursorPos($o.X + $RowX, $o.Y + $RowY)
Start-Sleep -Milliseconds 350
$rearmed = [HA]::Capture($h, "$shots`_d_rearmed.png")
Write-Output ("after real re-arm move (vs pressed): {0} px" -f [HA]::Diff($pressed, $rearmed, 40, 1250, 90, 290))

# Release. If hover was accepted, this is where ExecuteOnClick() fires.
[void][HA]::PostMessage($h, 0x0202, [IntPtr]::Zero, [HA]::LP($RowX, $RowY))
Start-Sleep -Seconds 3
$after = [HA]::Capture($h, "$shots`_e_after.png")
$band = [HA]::Diff($parked, $after, 40, 1250, 90, 290)
$whole = [HA]::Diff($parked, $after, 0, 1280, 0, 700)
Write-Output ("after release: band={0} px whole={1} px" -f $band, $whole)
if ($band -gt 150000) { Write-Output 'RESULT: the rows are gone -- the menu closed and the night started' }
else { Write-Output 'RESULT: the menu is still up' }

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
