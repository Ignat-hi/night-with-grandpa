# w45_input_state.ps1 -- what does Windows think the game's input state is, and does ANY key land?
#
# "GetForegroundWindow == h" proved too weak a check: it can be true while the window is not the
# ACTIVE window of its own UI thread, and UE hides the cursor and ignores input in that state. The
# per-thread view is the precise one -- GetGUIThreadInfo reports hwndActive, hwndFocus and
# hwndCapture for the thread that owns the window.
#
# Then the blunt test: send each interesting key in turn and capture after it. A key that reaches
# the game changes something; a key that reaches nothing leaves the frame byte-identical (the world
# is paused behind the menu, so a static frame is the expected baseline, not a discovery).

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'state'
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class IS {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool GetGUIThreadInfo(uint idThread, ref GUITHREADINFO gti);
    [DllImport("user32.dll")] public static extern bool GetCursorInfo(ref CURSORINFO ci);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct CURSORINFO { public int cbSize; public int flags; public IntPtr hCursor; public POINT ptScreenPos; }
    [StructLayout(LayoutKind.Sequential)] public struct GUITHREADINFO {
        public int cbSize; public int flags;
        public IntPtr hwndActive; public IntPtr hwndFocus; public IntPtr hwndCapture;
        public IntPtr hwndMenuOwner; public IntPtr hwndMoveSize; public IntPtr hwndCaret;
        public RECT rcCaret;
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
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
Start-Sleep -Seconds 8
[void][IS]::SetForegroundWindow($h)
Start-Sleep -Seconds 1

$pid_ = 0
$tid = [IS]::GetWindowThreadProcessId($h, [ref]$pid_)
$gti = New-Object IS+GUITHREADINFO
$gti.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($gti)
[void][IS]::GetGUIThreadInfo($tid, [ref]$gti)
$ci = New-Object IS+CURSORINFO
$ci.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($ci)
[void][IS]::GetCursorInfo([ref]$ci)

Write-Output "game window     = $h  (thread $tid)"
Write-Output "foreground      = $([IS]::GetForegroundWindow() -eq $h)  (fg=$([IS]::GetForegroundWindow()))"
Write-Output "thread active   = $($gti.hwndActive -eq $h)  (hwndActive=$($gti.hwndActive))"
Write-Output "thread focus    = $($gti.hwndFocus -eq $h)  (hwndFocus=$($gti.hwndFocus))"
Write-Output "thread capture  = $($gti.hwndCapture)  (0 means no capture held)"
Write-Output "cursor visible  = $((($ci.flags -band 1) -eq 1))"

$base = [IS]::Capture($h, "$shots`_base.png")
$prev = $base
Write-Output ''
Write-Output 'key    VK    pixels-changed'
$keys = @(
    @{ n = 'ENTER'; v = 0x0D }, @{ n = 'SPACE'; v = 0x20 }, @{ n = 'DOWN'; v = 0x28 },
    @{ n = 'ESC'; v = 0x1B }, @{ n = 'W'; v = 0x57 }, @{ n = 'TAB'; v = 0x09 }, @{ n = 'F'; v = 0x46 }
)
foreach ($k in $keys) {
    [IS]::keybd_event([byte]$k.v, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 110
    [IS]::keybd_event([byte]$k.v, 0, 2, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 900
    $img = [IS]::Capture($h, ("{0}`_key_{1}.png" -f $shots, $k.n))
    $d = [IS]::Diff($prev, $img, 0, 1280, 0, 700)
    Write-Output ("{0,-6} 0x{1:X2}  {2}" -f $k.n, $k.v, $d)
    $prev = $img
}

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
