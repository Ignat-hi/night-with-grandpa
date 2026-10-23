# w45_inject_probe.ps1 -- is my input injection working at all, and does the menu take a click?
#
# The posted WM_LBUTTONDOWN at the right client coordinate did nothing, and so did every real click.
# Two explanations remain and they are separable:
#   (a) injection never reaches this window, or
#   (b) it reaches the window and the game's menu ignores it.
#
# The separator is the window's own CLOSE BUTTON. A click there is handled by the OS non-client
# code, not by UE -- nothing in the game can refuse it. If the process exits after a click on the X,
# injection demonstrably works on this window and the failure is inside the game. If it does not
# exit, the instrument is broken and no conclusion about the game is available.
#
# Also reported: whether the game has hidden the OS cursor. A hidden cursor while the window is
# foreground means the engine is in a captured/game-only mouse mode, which by construction does not
# deliver pointer input to UMG widgets -- that would explain hover AND click failing together.
#
# NOTE ON ENCODING: this file is deliberately ASCII-only. PowerShell 5.1 reads a BOM-less file with
# the ANSI code page, and on this machine that is CP1251, where UTF-8 Cyrillic decodes into smart
# quotes that the parser accepts as string delimiters. A Cyrillic word inside a string literal
# therefore truncates it and produces "The string is missing the terminator", pointing at an
# unrelated line. Keep scripts ASCII or write them with a BOM.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'inject'
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class INJ {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool GetCursorInfo(ref CURSORINFO ci);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct CURSORINFO { public int cbSize; public int flags; public IntPtr hCursor; public POINT ptScreenPos; }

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
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"

Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
Start-Sleep -Seconds 3
[void][INJ]::SetForegroundWindow($h)
Start-Sleep -Seconds 2
Write-Output "window=$h title='$($p.MainWindowTitle)' foreground=$([INJ]::GetForegroundWindow() -eq $h)"

$ci = New-Object INJ+CURSORINFO
$ci.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($ci)
[void][INJ]::GetCursorInfo([ref]$ci)
Write-Output "cursor visible=$((($ci.flags -band 1) -eq 1)) at ($($ci.ptScreenPos.X),$($ci.ptScreenPos.Y))"

$wr = New-Object INJ+RECT; [void][INJ]::GetWindowRect($h, [ref]$wr)
$or = New-Object INJ+POINT; $or.X = 0; $or.Y = 0
[void][INJ]::ClientToScreen($h, [ref]$or)
Write-Output "rect=($($wr.Left),$($wr.Top))-($($wr.Right),$($wr.Bottom)) clientOrigin=($($or.X),$($or.Y))"

# --- 1. real click on the PLAY row: client y 137..171 per the PrintWindow frame ---------------
Write-Output '--- real click on the Play row (client 400,154) ---'
[void][INJ]::SetCursorPos($or.X + 400, $or.Y + 154)
Start-Sleep -Milliseconds 400
[INJ]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 130
[INJ]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Seconds 4
$afterRow = [INJ]::Capture($h, "$shots`_a_after_row_click.png")
Write-Output "capture: $afterRow"

$ci = New-Object INJ+CURSORINFO
$ci.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($ci)
[void][INJ]::GetCursorInfo([ref]$ci)
Write-Output "cursor visible after click=$((($ci.flags -band 1) -eq 1)) at ($($ci.ptScreenPos.X),$($ci.ptScreenPos.Y))"

# --- 2. real click on the CLOSE button: OS-handled, nothing in the game can refuse it ----------
$closeX = $wr.Right - 22
$closeY = $wr.Top + 15
Write-Output "--- real click on the close button at ($closeX,$closeY) ---"
[void][INJ]::SetCursorPos($closeX, $closeY)
Start-Sleep -Milliseconds 500
[INJ]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 130
[INJ]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Seconds 6
$p.Refresh()
Write-Output "after close-button click: alive=$(-not $p.HasExited)"
if (-not $p.HasExited) {
    Write-Output 'INJECTION NOT PROVEN -- the game did not close on its own X button; no conclusion about the menu is available'
    Stop-Process -Id $p.Id -Force
} else {
    Write-Output 'INJECTION PROVEN -- the X closed the game, so real clicks do reach this window'
    Write-Output '  => the menu ignoring a click at client 400,154 is a GAME defect, not an instrument defect'
}
