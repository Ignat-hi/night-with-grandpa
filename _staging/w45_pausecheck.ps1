# w45_pausecheck.ps1 -- did the click fire? The answer is not "is the menu gone", it is "is the world running".
#
# Two hypotheses survive the press/release evidence and they are not the same bug:
#
#   (A) OnClicked never fired. SButton.cpp:431 refuses the click unless IsHovered() is true at the
#       instant of the release, and the row does go plain afterwards.
#   (B) OnClicked fired, ConfirmPlay ran, CloseMenu ran and LIFTED THE PAUSE, but the menu widget was
#       never removed from the viewport. Then the night is running behind a front end that will not go
#       away -- worse than (A), and invisible to any screenshot that only looks at the rows.
#
# The discriminator is the scene BELOW the menu. With the menu up and correct, the world is paused and
# that region is static (measured earlier: 0 of 486 400 px changed over 3 s). If the world is running,
# rows of scene pixels change every frame and the count is large.
#
# So: verified hover -> posted press -> posted release with NO real move in between (a real move cancels
# the press, measured) -> then two captures 3 s apart, diffed on the scene region only.
#
# Also tried, in order, because they are cheap and each isolates one condition:
#   attempt 1: post DOWN, post UP 20 ms later, no move in between (hover from the real move just taken)
#   attempt 2: the same, but with the press and the release in the SAME posted burst, 0 ms apart
#   attempt 3: real press + real release, both delivered by the OS as one burst

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'pausecheck',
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
public class PC {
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
$o = New-Object PC+POINT; $o.X = 0; $o.Y = 0
[void][PC]::ClientToScreen($h, [ref]$o)
Write-Output "window=$h clientOrigin=($($o.X),$($o.Y)) settling ${SettleSeconds}s"
Start-Sleep -Seconds $SettleSeconds
[PC]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 800

# Baseline: world paused behind the menu, measured on the scene region so it can be compared later.
Start-Sleep -Milliseconds 400
$p1 = [PC]::Capture($h, "$shots`_00_pause_a.png")
Start-Sleep -Seconds 3
$p2 = [PC]::Capture($h, "$shots`_01_pause_b.png")
$pausedDrift = [PC]::Diff($p1, $p2, 0, 1280, 320, 700)
Write-Output "baseline scene drift over 3 s with the menu up: $pausedDrift px (0 means paused)"

[void][PC]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 400
$parked = [PC]::Capture($h, "$shots`_02_parked.png")

function Place([int]$x, [int]$y) {
    for ($t = 0; $t -lt 20; $t++) {
        [void][PC]::SetCursorPos($o.X + $x, $o.Y + $y)
        Start-Sleep -Milliseconds 130
        $cp = New-Object PC+POINT
        [void][PC]::GetCursorPos([ref]$cp)
        if (($cp.X - $o.X) -eq $x -and ($cp.Y - $o.Y) -eq $y) { return $true }
    }
    return $false
}

$attempts = @(
    @{ Name = 'post20ms';  Gap = 20  },
    @{ Name = 'post0ms';   Gap = 0   },
    @{ Name = 'post200ms'; Gap = 200 }
)

$started = $false
foreach ($a in $attempts) {
    Write-Output ''
    Write-Output "--- attempt $($a.Name) (press, then release after $($a.Gap) ms) ---"
    $placed = Place $RowX $RowY
    if (-not $placed) { Write-Output '  cursor would not stay on the row'; continue }
    $hover = [PC]::Capture($h, "$shots`_03_hover_$($a.Name).png")
    $hp = [PC]::Diff($parked, $hover, 40, 1250, 90, 290)
    Write-Output "  hover repaint: $hp px"
    if ($hp -lt 8000) { Write-Output '  the row is not hovering -- skipping'; continue }

    # No real move between these two: a real move cancels the press (measured in w45_hoverarm.ps1).
    [void][PC]::PostMessage($h, 0x0201, [IntPtr]1, [PC]::LP($RowX, $RowY))
    if ($a.Gap -gt 0) { Start-Sleep -Milliseconds $a.Gap }
    [void][PC]::PostMessage($h, 0x0202, [IntPtr]::Zero, [PC]::LP($RowX, $RowY))
    Start-Sleep -Seconds 2

    $after = [PC]::Capture($h, "$shots`_04_after_$($a.Name).png")
    $band = [PC]::Diff($parked, $after, 40, 1250, 90, 290)
    Write-Output ("  rows: {0} px changed vs parked" -f $band)

    # THE question: is the world running now?
    $s1 = [PC]::Capture($h, "$shots`_05_scene_a_$($a.Name).png")
    Start-Sleep -Seconds 3
    $s2 = [PC]::Capture($h, "$shots`_06_scene_b_$($a.Name).png")
    $drift = [PC]::Diff($s1, $s2, 0, 1280, 320, 700)
    Write-Output ("  scene drift over 3 s AFTER the click: {0} px (baseline was {1})" -f $drift, $pausedDrift)
    if ($drift -gt 5000) {
        $started = $true
        Write-Output '  RESULT: the world is RUNNING -- the click fired and the pause was lifted'
        break
    }
    if ($band -gt 150000) {
        $started = $true
        Write-Output '  RESULT: the rows are gone -- the menu closed'
        break
    }
}

Write-Output ''
Write-Output "night started: $started"
$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
