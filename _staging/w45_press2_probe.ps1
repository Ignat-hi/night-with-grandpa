# w45_press2_probe.ps1 -- get the press and the release to land in the same place.
#
# WHAT IS ALREADY MEASURED, on a clean desktop, with the window inspected rather than screenshotted:
#   * hover works: moving onto the Play row repaints ~35 600 px of the menu band, and ~180 px on a
#     miss. So WM_MOUSEMOVE reaches Slate and routes to the row widget;
#   * the row's OnClicked is bound (GNMenuWidget.cpp:1490) and the handler chain has no refusal on
#     the Play path (HandleClicked :1719-1757 -> TriggerAction -> ConfirmPlay :941-963 -> CloseMenu);
#   * after a press the row STOPS reacting to hover, and the cursor is sometimes found tens of pixels
#     or hundreds of pixels from where SetCursorPos put it, both before and after the press.
#
# That combination has one shape that fits: SButton fires OnClicked only when the release arrives
# over the same widget that took the press. A cursor that moves between the two turns the click into
# a stuck press -- which is exactly "hover dies afterwards and nothing opens".
#
# So two methods are tried, each preceded by a measured hover so the coordinate is known good:
#   (a) a real press and release with NO delay between them, the closest thing to a human click;
#   (b) posted WM_LBUTTONDOWN / WM_LBUTTONUP carrying the SAME lParam, which the engine reads for
#       the position (WindowsApplication.cpp:3429-3432) and which therefore cannot be moved by a
#       cursor warp.
#
# Foreground is won with AttachThreadInput plus an ALT tap, because plain SetForegroundWindow is
# refused often enough to have produced several false "the menu ignores clicks" readings.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'press2',
    [int]$RowX = 400,
    [int[]]$Candidates = @(152, 145, 160, 175, 185, 220)
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class P2 {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr SetActiveWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool attach);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetGUIThreadInfo(uint idThread, ref GUITHREADINFO gti);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct GUITHREADINFO {
        public int cbSize; public int flags;
        public IntPtr hwndActive; public IntPtr hwndFocus; public IntPtr hwndCapture;
        public IntPtr hwndMenuOwner; public IntPtr hwndMoveSize; public IntPtr hwndCaret;
        public RECT rcCaret;
    }

    public static IntPtr LP(int x, int y) { return (IntPtr)((y << 16) | (x & 0xFFFF)); }

    public static string Capture(IntPtr h, string path) {
        RECT cr;
        if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
        if (w <= 0 || hh <= 0) return null;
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

    // Win the foreground the way a launcher does: an ALT tap releases the foreground lock, and
    // attaching to the current foreground thread makes SetForegroundWindow legal for this thread.
    public static bool Force(IntPtr h) {
        if (GetForegroundWindow() == h) return true;
        uint fgThread = GetWindowThreadProcessId(GetForegroundWindow(), IntPtr.Zero);
        uint myThread = GetCurrentThreadId();
        keybd_event(0x12, 0, 0, UIntPtr.Zero);
        keybd_event(0x12, 0, 2, UIntPtr.Zero);
        bool attached = false;
        if (fgThread != 0 && fgThread != myThread) attached = AttachThreadInput(myThread, fgThread, true);
        BringWindowToTop(h);
        SetForegroundWindow(h);
        SetActiveWindow(h);
        if (attached) AttachThreadInput(myThread, fgThread, false);
        return GetForegroundWindow() == h;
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
Start-Sleep -Seconds 8
$fg = [P2]::Force($h)
Start-Sleep -Milliseconds 500
$fg2 = [P2]::Force($h)
$tid = [P2]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
$gti = New-Object P2+GUITHREADINFO
$gti.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($gti)
[void][P2]::GetGUIThreadInfo($tid, [ref]$gti)
Write-Output "window=$h foreground=$fg,$fg2 threadActive=$($gti.hwndActive -eq $h) capture=$($gti.hwndCapture)"

$o = New-Object P2+POINT; $o.X = 0; $o.Y = 0
[void][P2]::ClientToScreen($h, [ref]$o)
Write-Output "client origin=($($o.X),$($o.Y))"

$menu = [P2]::Capture($h, "$shots`_menu.png")
Write-Output "menu=$menu"

$started = $false
for ($attempt = 1; $attempt -le 4 -and -not $started; $attempt++) {
    Write-Output ''
    Write-Output "--- attempt $attempt ---"
    $null = [P2]::Force($h)

    # Establish the baseline with the pointer parked away from every row.
    [void][P2]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 400
    $parked = [P2]::Capture($h, "$shots`_a${attempt}_parked.png")

    $hit = 0
    foreach ($y in $Candidates) {
        [void][P2]::SetCursorPos($o.X + $RowX, $o.Y + $y)
        Start-Sleep -Milliseconds 380
        $img = [P2]::Capture($h, "$shots`_a${attempt}_y$y.png")
        $score = [P2]::Diff($parked, $img, 40, 1250, 100, 320)
        $cp = New-Object P2+POINT
        [void][P2]::GetCursorPos([ref]$cp)
        Write-Output ("  y={0}: repaint={1} cursor=({2},{3})" -f $y, $score, ($cp.X - $o.X), ($cp.Y - $o.Y))
        if ($score -gt 8000) { $hit = $y; break }
    }
    if ($hit -eq 0) {
        Write-Output '  no row repaints on hover -- the widget layer is not taking pointer input this attempt'
        continue
    }
    Write-Output "  hover proven at client ($RowX,$hit)"

    # (a) real press+release, zero gap.
    [void][P2]::SetCursorPos($o.X + $RowX, $o.Y + $hit)
    Start-Sleep -Milliseconds 250
    [P2]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    [P2]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Seconds 3
    $a = [P2]::Capture($h, "$shots`_a${attempt}_real.png")
    $da = [P2]::Diff($menu, $a, 0, 1280, 0, 700)
    Write-Output ("  (a) real zero-gap click: {0} px changed" -f $da)
    if ($da -gt 50000) { $started = $true; Write-Output '  RESULT: menu dismissed by a real click'; break }

    # (b) posted press+release with identical lParam: a cursor warp cannot separate them.
    [void][P2]::PostMessage($h, 0x0200, [IntPtr]::Zero, [P2]::LP($RowX, $hit))
    Start-Sleep -Milliseconds 60
    [void][P2]::PostMessage($h, 0x0201, [IntPtr]1, [P2]::LP($RowX, $hit))
    Start-Sleep -Milliseconds 60
    [void][P2]::PostMessage($h, 0x0202, [IntPtr]::Zero, [P2]::LP($RowX, $hit))
    Start-Sleep -Seconds 3
    $b = [P2]::Capture($h, "$shots`_a${attempt}_posted.png")
    $db = [P2]::Diff($menu, $b, 0, 1280, 0, 700)
    Write-Output ("  (b) posted click (same lParam): {0} px changed" -f $db)
    if ($db -gt 50000) { $started = $true; Write-Output '  RESULT: menu dismissed by a posted click'; break }
}

Write-Output ''
Write-Output "night started: $started"
$final = [P2]::Capture($h, "$shots`_final.png")
Write-Output "final=$final"
$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
