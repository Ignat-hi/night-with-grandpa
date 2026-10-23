# w45_click3_probe.ps1 -- press only when the cursor is provably still on the row.
#
# State of the evidence:
#   * the window rect is stable at (312,125)-(1608,884), client origin (320,156);
#   * the cursor warp is a startup transient that mostly clears by ~9-14 s, but a round-trip test
#     still misses 2 in 5, so a press sent "after SetCursorPos" is a press sent from an unknown place;
#   * hover repaint on the Play row is 35 600-36 800 px, and a miss is ~180 px, so hover is a
#     reliable "the pointer is on the row" proof;
#   * a click never produces more than the hover-sized change, i.e. the menu never closes;
#   * SetForegroundWindow is refused about as often as it succeeds, and the first press on a window
#     that has to be activated is eaten by Windows.
#
# So each press here is gated on a cursor round-trip, and each method is measured on the MENU BAND
# (client y 90..280). Closing the menu replaces ~320 000 px of rows with scene; hovering a row
# changes ~36 000 px. Those two numbers cannot be confused.
#
# Two injection methods are tried because they are different code paths in the OS: mouse_event is the
# legacy call, SendInput is the one that produces a full input record. If neither dismisses the menu
# while hover demonstrably works, the pointer is reaching the widget and the button is not, and that
# is a product statement rather than an instrument one.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'click3',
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
public class C3 {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);

    [StructLayout(LayoutKind.Sequential)]
    public struct MOUSEINPUT { public int dx; public int dy; public uint mouseData; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)]
    public struct INPUT { public uint type; public MOUSEINPUT mi; }
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    // A full input record: press or release, at wherever the cursor already is.
    public static uint SendClick(bool down) {
        INPUT[] inp = new INPUT[1];
        inp[0].type = 0; // INPUT_MOUSE
        inp[0].mi.dx = 0; inp[0].mi.dy = 0;
        inp[0].mi.mouseData = 0;
        inp[0].mi.dwFlags = down ? 0x0002u : 0x0004u;
        inp[0].mi.time = 0;
        inp[0].mi.dwExtraInfo = IntPtr.Zero;
        return SendInput(1, inp, Marshal.SizeOf(typeof(INPUT)));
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
$o = New-Object C3+POINT; $o.X = 0; $o.Y = 0
[void][C3]::ClientToScreen($h, [ref]$o)
Write-Output "window=$h clientOrigin=($($o.X),$($o.Y)) settling ${SettleSeconds}s"
Start-Sleep -Seconds $SettleSeconds

# Park first so the baseline frame has no row hovered: hover is then a pure 36 000 px delta and a
# closed menu is a 300 000 px delta.
[void][C3]::SetCursorPos(20, 20)
Start-Sleep -Milliseconds 500
$parked = [C3]::Capture($h, "$shots`_a_parked.png")

# Cursor round-trip gate: retry until the cursor is exactly on the row, up to 25 tries.
function Place-OnRow([IntPtr]$h, [int]$x, [int]$y, [int]$ox, [int]$oy) {
    for ($t = 0; $t -lt 25; $t++) {
        [void][C3]::SetCursorPos($ox + $x, $oy + $y)
        Start-Sleep -Milliseconds 120
        $cp = New-Object C3+POINT
        [void][C3]::GetCursorPos([ref]$cp)
        if (($cp.X - $ox) -eq $x -and ($cp.Y - $oy) -eq $y) { return $true }
    }
    return $false
}

$methods = @('mouse_event', 'SendInput', 'mouse_event', 'SendInput')
$round = 0
foreach ($m in $methods) {
    $round++
    Write-Output ''
    Write-Output "--- round $round : $m ---"
    $placed = Place-OnRow $h $RowX $RowY $o.X $o.Y
    Write-Output "  cursor placed on row: $placed"
    if (-not $placed) { continue }

    $hover = [C3]::Capture($h, "$shots`_r${round}_hover.png")
    $hp = [C3]::Diff($parked, $hover, 40, 1250, 90, 280)
    Write-Output "  hover repaint: $hp px"

    if ($m -eq 'mouse_event') {
        [C3]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
        [C3]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    } else {
        $n1 = [C3]::SendClick($true)
        $n2 = [C3]::SendClick($false)
        Write-Output "  SendInput records accepted: $n1 + $n2 (0 means the call was rejected)"
    }
    Start-Sleep -Seconds 2
    $after = [C3]::Capture($h, "$shots`_r${round}_after.png")
    $band = [C3]::Diff($parked, $after, 40, 1250, 90, 280)
    $whole = [C3]::Diff($parked, $after, 0, 1280, 0, 700)
    $fgAfter = ([C3]::GetForegroundWindow() -eq $h)
    Write-Output ("  after press: band={0} whole={1} foreground={2}" -f $band, $whole, $fgAfter)
    if ($band -gt 150000) { Write-Output '  RESULT: the rows are gone -- the menu closed'; break }
}

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
