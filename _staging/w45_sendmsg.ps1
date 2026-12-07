# w45_sendmsg.ps1 -- is the packaged front end's click handler alive, independent of OS activation?
#
# WHY: on the packaged Shipping build an injected click sets the pressed/hover paint on the Играть row
# (Play 90.4 -> 59.0 while held) but the menu never closes, and Shipping compiles logging out so nothing
# can name the refusing gate. The same click on the same code in editor -game mode DOES fire
# ("menu play RESUMED a night already in progress").
#
# Two mechanisms can eat a click that the window demonstrably receives:
#   (1) the app-side routing refuses it (e.g. SButton.cpp:438 HasMouseCapture() false on mouse-up), or
#   (2) the OS activation path swallows it, because a click that activates an inactive window is
#       handled by the window manager before the app sees a normal click.
#
# WM_LBUTTONDOWN/WM_LBUTTONUP posted straight to the window separate those: they bypass the OS input
# queue and the activation logic entirely, and land in FWindowsApplication::ProcessMessage. If the menu
# closes, the handler and the widget tree are fine and the only question left is activation. If it does
# not, the refusal is inside Slate and the fix is in the product.
#
# Menu presence is measured as near-white glyph pixels in the title band (auto-exposure cannot turn
# text off) and as the row luminance that separates slab 64 / hovered 90 / pressed 44.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'sendmsg',
    [int]$Row = 0
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class SM {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
    [DllImport("user32.dll")] public static extern bool InvalidateRect(IntPtr h, IntPtr r, bool erase);
    [DllImport("user32.dll")] public static extern bool UpdateWindow(IntPtr h);

    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    public static long FindWindowByPid(uint pid) {
        long found = 0;
        EnumWindows(delegate(IntPtr h, IntPtr l) {
            uint p;
            GetWindowThreadProcessId(h, out p);
            if (p == pid && IsWindowVisible(h)) {
                StringBuilder sb = new StringBuilder(256);
                GetClassName(h, sb, 256);
                if (sb.ToString() == "UnrealWindow") { found = h.ToInt64(); return false; }
            }
            return true;
        }, IntPtr.Zero);
        return found;
    }
    public static bool ForceForeground(IntPtr h) {
        keybd_event(0x12, 0, 0, IntPtr.Zero);
        keybd_event(0x12, 0, 2, IntPtr.Zero);
        IntPtr fg = GetForegroundWindow();
        uint fgTid = GetWindowThreadProcessId(fg, IntPtr.Zero);
        uint gameTid = GetWindowThreadProcessId(h, IntPtr.Zero);
        uint myTid = GetCurrentThreadId();
        AttachThreadInput(myTid, fgTid, true);
        AttachThreadInput(myTid, gameTid, true);
        bool ok = SetForegroundWindow(h);
        BringWindowToTop(h);
        SetFocus(h);
        AttachThreadInput(myTid, gameTid, false);
        AttachThreadInput(myTid, fgTid, false);
        return ok;
    }
    // lParam carries the CLIENT coordinates, which is what the app reads for a hit test.
    public static IntPtr LParam(int clientX, int clientY) {
        return (IntPtr)((clientY << 16) | (clientX & 0xFFFF));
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
    public static string Bands(string path, int x, int y0, int y1, int bgY) {
        using (Bitmap b = new Bitmap(path)) {
            int bg = (int)(0.299 * b.GetPixel(x, bgY).R + 0.587 * b.GetPixel(x, bgY).G + 0.114 * b.GetPixel(x, bgY).B);
            StringBuilder sb = new StringBuilder();
            int start = -1;
            for (int y = y0; y <= y1; y++) {
                Color c = b.GetPixel(x, y);
                int l = (int)(0.299 * c.R + 0.587 * c.G + 0.114 * c.B);
                if (l > bg + 6 && start < 0) start = y;
                if (l <= bg + 6 && start >= 0) { sb.Append(start + "-" + (y - 1) + ";"); start = -1; }
            }
            if (start >= 0) sb.Append(start + "-" + y1 + ";");
            return "bg=" + bg + " bands=" + sb.ToString();
        }
    }
    public static string Lum(string path, int x, int y0, int y1) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; int n = 0;
            for (int y = y0; y <= y1 && y < b.Height; y++) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (n == 0 ? "n/a" : (s / n).ToString("F1"));
        }
    }
    public static long TextPixels(string path, int x0, int x1, int y0, int y1, int thr) {
        using (Bitmap b = new Bitmap(path)) {
            long n = 0;
            for (int y = y0; y < y1 && y < b.Height; y++)
                for (int x = x0; x < x1 && x < b.Width; x++) {
                    Color c = b.GetPixel(x, y);
                    if (0.299 * c.R + 0.587 * c.G + 0.114 * c.B > thr) n++;
                }
            return n;
        }
    }
}
"@

$shotDir = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shotDir | Out-Null
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [SM]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s"
Start-Sleep -Seconds 18

for ($a = 0; $a -lt 12; $a++) {
    [void][SM]::ForceForeground($h)
    Start-Sleep -Milliseconds 500
    if ([SM]::GetForegroundWindow() -eq $h) { break }
}
Write-Output "## foreground_is_game=$([SM]::GetForegroundWindow() -eq $h) attempts=$($a + 1)"

$pre = Join-Path $shotDir 's0_before.png'
[void][SM]::Capture($h, $pre)
$bandText = [SM]::Bands($pre, 200, 100, 320, 340)
Write-Output "## image $bandText"
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## rows_client=$($rows.Count)"
for ($j = 0; $j -lt $rows.Count; $j++) { Write-Output "##   row[$j] client $($rows[$j][0])..$($rows[$j][1]) center=$([int](($rows[$j][0]+$rows[$j][1])/2))" }
if ($rows.Count -lt 3) { Write-Output '## FEWER_THAN_THREE_ROWS'; if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }

$cx = 400
$cy = [int](($rows[$Row][0] + $rows[$Row][1]) / 2)
$scr = New-Object SM+POINT; $scr.X = $cx; $scr.Y = $cy
[void][SM]::ClientToScreen($h, [ref]$scr)
[void][SM]::SetCursorPos($scr.X, $scr.Y)
Start-Sleep -Milliseconds 700
$f1 = Join-Path $shotDir 's1_hover.png'; [void][SM]::Capture($h, $f1)
Write-Output "## hover_before_msg Play=$([SM]::Lum($f1,400,$rows[0][0]+31+4,$rows[0][1]+31-4)) Settings=$([SM]::Lum($f1,400,$rows[1][0]+31+4,$rows[1][1]+31-4)) Exit=$([SM]::Lum($f1,400,$rows[2][0]+31+4,$rows[2][1]+31-4))"

# Make sure the app believes it is active, then deliver the click as a window message.
[void][SM]::SendMessage($h, 0x0006, [IntPtr]1, [IntPtr]::Zero)   # WM_ACTIVATE / WA_ACTIVE
[void][SM]::SendMessage($h, 0x0007, [IntPtr]::Zero, [IntPtr]::Zero) # WM_SETFOCUS
Start-Sleep -Milliseconds 300

Write-Output "## sending WM_LBUTTONDOWN/UP at client=($cx,$cy)"
[void][SM]::PostMessage($h, 0x0201, [IntPtr]1, [SM]::LParam($cx, $cy))   # WM_LBUTTONDOWN, MK_LBUTTON
Start-Sleep -Milliseconds 250
$f2 = Join-Path $shotDir 's2_pressed.png'; [void][SM]::Capture($h, $f2)
Write-Output "## press_after_msg Play=$([SM]::Lum($f2,400,$rows[0][0]+31+4,$rows[0][1]+31-4))"
[void][SM]::PostMessage($h, 0x0202, [IntPtr]0, [SM]::LParam($cx, $cy))   # WM_LBUTTONUP

for ($k = 0; $k -lt 10; $k++) {
    Start-Sleep -Milliseconds 500
    $f = Join-Path $shotDir (('s3_burst{0:d2}.png' -f $k))
    [void][SM]::Capture($h, $f)
    $txt = [SM]::TextPixels($f, 40, 340, 55, 130, 180)
    $rowL = [SM]::Lum($f, 400, $rows[0][0] + 31 + 4, $rows[0][1] + 31 - 4)
    Write-Output "## burst $k title_text_px=$txt Play_row_lum=$rowL"
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
