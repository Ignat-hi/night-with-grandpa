# w45_cursor_probe.ps1 -- does SetCursorPos hold, with and without the game running?
#
# Measured with the game running: asked for (720,308), the cursor reported (639,256), and the
# window under it was MozillaWindowClass. Either the game warps the cursor (many UE games recentre
# a captured mouse every frame), or the desktop refuses the move. The two are told apart by asking
# the same question with no game running at all -- that is this script's whole job.

param([string]$Exe = '', [string]$Tag = 'cursor')

Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CUR {
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
}
"@

function Probe-Cursor([int]$x, [int]$y) {
    $ok = [CUR]::SetCursorPos($x, $y)
    Start-Sleep -Milliseconds 350
    $p = New-Object CUR+POINT
    [void][CUR]::GetCursorPos([ref]$p)
    $q = New-Object CUR+POINT; $q.X = $p.X; $q.Y = $p.Y
    $under = [CUR]::WindowFromPoint($q)
    Write-Output ("  asked ({0},{1}) ok={2} -> got ({3},{4}) under=0x{5:X}" -f $x, $y, $ok, $p.X, $p.Y, [int64]$under)
}

Write-Output "=== control: no game running ==="
    Probe-Cursor 100 100
    Probe-Cursor 900 400
    Probe-Cursor 1500 900

if ($Exe) {
    Write-Output "=== with the game running ==="
    $p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 1
        $p.Refresh()
        if ($p.HasExited) { Write-Output "EXITED_EARLY"; exit 2 }
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
    }
    Write-Output "game window=$("0x{0:X}" -f [int64]$h)"
    Start-Sleep -Seconds 6
    Probe-Cursor 100 100
    Probe-Cursor 900 400
    Probe-Cursor 1500 900

    Write-Output "=== after minimizing the game (cursor should be free again) ==="
    [void][CUR]::ShowWindow($h, 6)
    Start-Sleep -Milliseconds 800
    Probe-Cursor 900 400
    [void][CUR]::ShowWindow($h, 9)
    Start-Sleep -Milliseconds 800

    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
}


