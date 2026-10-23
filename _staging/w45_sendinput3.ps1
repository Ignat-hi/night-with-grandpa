# w45_sendinput3.ps1 -- one burst: absolute move onto the row, press, release. As close to a real mouse as software gets.
#
# WHY THIS IS DIFFERENT FROM EVERY EARLIER CLICK. SButton.cpp:424 gates the click on IsHovered() at the
# instant of the release, and Slate only refreshes hover from a MOVE event. Every previous attempt sent
# the press and release as separate messages with the cursor already parked, so the release could be
# judged against a hover state nobody had refreshed -- and the one attempt that refreshed it (a real
# 1 px move between press and release) cancelled the press instead (measured: the row went from red back
# to bright, and no click).
#
# SendInput lets all three records go in ONE call: an absolute move to the row, then the press, then the
# release, in that order, with the same coordinates. The OS turns them into a normal mouse input
# sequence, the application processes them in order inside one message batch, and hover is armed by the
# move before the press is ever routed. There is no window between events for anything to be cancelled.
#
# Success is measured on the SCENE REGION (client y 320..700), not on the rows: with the menu up and the
# game paused that region is static (0 of 486 400 px over 3 s, measured), so any drift means the pause
# was lifted and the night is running. Rows gone is also success.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'si3',
    [int]$SettleSeconds = 12,
    [int]$RowX = 400,
    [int[]]$Candidates = @(152, 182, 215)
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class SI {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int index);

    [StructLayout(LayoutKind.Sequential)]
    public struct MOUSEINPUT { public int dx; public int dy; public uint mouseData; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)]
    public struct INPUT { public uint type; public MOUSEINPUT mi; }
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    const uint MOVE = 0x0001, LEFTDOWN = 0x0002, LEFTUP = 0x0004, ABSOLUTE = 0x8000;

    static INPUT Rec(int nx, int ny, uint extra) {
        INPUT i = new INPUT();
        i.type = 0;
        i.mi.dx = nx; i.mi.dy = ny;
        i.mi.mouseData = 0;
        i.mi.dwFlags = MOVE | ABSOLUTE | extra;
        i.mi.time = 0;
        i.mi.dwExtraInfo = IntPtr.Zero;
        return i;
    }

    // Move onto the point, press, release: one call, one batch, no gap.
    public static uint ClickBurst(int screenX, int screenY) {
        int vx = GetSystemMetrics(76), vy = GetSystemMetrics(77);
        int vw = GetSystemMetrics(78), vh = GetSystemMetrics(79);
        if (vw <= 1) vw = 1920; if (vh <= 1) vh = 1080;
        int nx = (int)Math.Round((screenX - vx) * 65535.0 / (vw - 1));
        int ny = (int)Math.Round((screenY - vy) * 65535.0 / (vh - 1));
        INPUT[] seq = new INPUT[3];
        seq[0] = Rec(nx, ny, 0);
        seq[1] = Rec(nx, ny, LEFTDOWN);
        seq[2] = Rec(nx, ny, LEFTUP);
        return SendInput(3, seq, Marshal.SizeOf(typeof(INPUT)));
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
$o = New-Object SI+POINT; $o.X = 0; $o.Y = 0
[void][SI]::ClientToScreen($h, [ref]$o)
Write-Output "window=$h clientOrigin=($($o.X),$($o.Y)) settling ${SettleSeconds}s"
Start-Sleep -Seconds $SettleSeconds
[SI]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 800
Write-Output "foreground=$([SI]::GetForegroundWindow() -eq $h)"

$p1 = [SI]::Capture($h, "$shots`_00_a.png")
Start-Sleep -Seconds 3
$p2 = [SI]::Capture($h, "$shots`_01_b.png")
$base = [SI]::Diff($p1, $p2, 0, 1280, 320, 700)
Write-Output "baseline scene drift: $base px"

[void][SI]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 400
$parked = [SI]::Capture($h, "$shots`_02_parked.png")

$started = $false
foreach ($y in $Candidates) {
    Write-Output ''
    Write-Output "--- burst at client ($RowX,$y) ---"
    # Verify the row hovers first, so the burst's coordinates are known to be over it.
    [void][SI]::SetCursorPos($o.X + $RowX, $o.Y + $y)
    Start-Sleep -Milliseconds 500
    $hover = [SI]::Capture($h, "$shots`_03_hover_y$y.png")
    $hp = [SI]::Diff($parked, $hover, 40, 1250, 90, 290)
    Write-Output "  hover repaint: $hp px"
    if ($hp -lt 8000) { Write-Output '  no hover here -- different row, skipping'; continue }

    $n = [SI]::ClickBurst($o.X + $RowX, $o.Y + $y)
    Write-Output "  SendInput records accepted: $n of 3"
    Start-Sleep -Seconds 2

    $after = [SI]::Capture($h, "$shots`_04_after_y$y.png")
    Write-Output ("  rows: {0} px changed vs parked" -f [SI]::Diff($parked, $after, 40, 1250, 90, 290))

    $s1 = [SI]::Capture($h, "$shots`_05_scene_a_y$y.png")
    Start-Sleep -Seconds 3
    $s2 = [SI]::Capture($h, "$shots`_06_scene_b_y$y.png")
    $drift = [SI]::Diff($s1, $s2, 0, 1280, 320, 700)
    Write-Output ("  scene drift after the burst: {0} px (baseline {1})" -f $drift, $base)
    if ($drift -gt 5000) {
        $started = $true
        Write-Output '  RESULT: the world is running'
        break
    }
}

Write-Output ''
Write-Output "night started: $started"
$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
