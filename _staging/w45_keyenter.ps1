# w45_keyenter.ps1 -- press ENTER on the focused row, which is the path that needs neither hover nor a click.
#
# WHY THIS SHOULD WORK, read from the source rather than hoped for:
#
#   * the front end sets real keyboard focus on the selected row: ApplySlateFocus() ends in
#     RowButton->SetUserFocus(OwningPlayer) (GNMenuWidget.cpp:2650), and it is called when the menu is
#     built (:2685);
#   * SButton::OnKeyDown calls ExecuteOnClick() outright when the key is an Accept
#     (SButton.cpp:293-307) -- there is no IsHovered() test on that path, unlike the mouse-up path at
#     :424 which is what has been refusing every synthetic click;
#   * posted WM_KEYDOWN goes straight into the window procedure, so the desktop input hook that eats
#     injected mouse buttons (proven by the title-bar click that could not activate the window) never
#     sees it.
#
# The keys are the engine's own Accept set: Enter, SpaceBar, Virtual_Accept,
# Gamepad_FaceButton_Bottom. Arrow keys are tried too, because MoveSelection() is how the front end
# walks rows and the first Enter may land on a row this probe did not intend.
#
# Success is the scene region again (client y 320..700): static while the menu holds the pause, moving
# as soon as the night starts.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'keyenter',
    [int]$SettleSeconds = 12
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class KE {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    // WM_KEYDOWN lParam: repeat 1, scancode, not extended.
    public static IntPtr KeyLParam(int scan) { return (IntPtr)(0x00000001 | (scan << 16)); }
    public static IntPtr KeyUpLParam(int scan) { return (IntPtr)(unchecked((int)0xC0000001) | (scan << 16)); }

    public static void Key(IntPtr h, int vk, int scan) {
        PostMessage(h, 0x0100, (IntPtr)vk, KeyLParam(scan));
        System.Threading.Thread.Sleep(40);
        PostMessage(h, 0x0101, (IntPtr)vk, KeyUpLParam(scan));
    }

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
Write-Output "window=$h settling ${SettleSeconds}s"
Start-Sleep -Seconds $SettleSeconds
[KE]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 800
Write-Output "foreground=$([KE]::GetForegroundWindow() -eq $h)"

$b1 = [KE]::Capture($h, "$shots`_00_before_a.png")
Start-Sleep -Seconds 3
$b2 = [KE]::Capture($h, "$shots`_01_before_b.png")
$base = [KE]::Diff($b1, $b2, 0, 1280, 320, 700)
Write-Output "baseline scene drift: $base px (0 = paused)"

# vk, scancode, label
$keys = @(
    @(0x0D, 0x1C, 'Enter'),
    @(0x20, 0x39, 'Space'),
    @(0x28, 0x50, 'Down'),
    @(0x0D, 0x1C, 'Enter-again'),
    @(0x26, 0x48, 'Up'),
    @(0x0D, 0x1C, 'Enter-third')
)

$started = $false
$i = 0
foreach ($k in $keys) {
    $i++
    [KE]::Key($h, $k[0], $k[1])
    Start-Sleep -Seconds 2
    $after = [KE]::Capture($h, "$shots`_02_after_$i`_$($k[2]).png")
    $drift = [KE]::Diff($b1, $after, 0, 1280, 320, 700)
    Write-Output ("  {0,-12} scene changed {1} px vs the menu baseline" -f $k[2], $drift)
    if ($drift -gt 5000) { $started = $true; Write-Output '  RESULT: the scene moved -- the night is running'; break }
}

if (-not $started) {
    Write-Output ''
    Write-Output 'no key moved the scene; checking whether the key reaches the window at all by'
    Write-Output 'sending Escape twice and watching for any change in the menu itself'
    $e1 = [KE]::Capture($h, "$shots`_03_before_esc.png")
    [KE]::Key($h, 0x1B, 0x01)
    Start-Sleep -Seconds 2
    $e2 = [KE]::Capture($h, "$shots`_04_after_esc.png")
    Write-Output ("  Escape changed {0} px of the menu band" -f [KE]::Diff($e1, $e2, 40, 1250, 90, 290))
}

Write-Output ''
Write-Output "night started: $started"
$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
