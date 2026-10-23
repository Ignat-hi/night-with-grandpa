# w45_hover_probe2.ps1 -- on a CLEAN desktop, does the row see the pointer at all?
#
# Every earlier hover/press measurement was taken while the operator's maximized Firefox covered
# the screen, so it measured Firefox pixels and was worthless. This probe minimises the browser
# first, then drives the cursor against a game that genuinely owns the desktop.
#
# Three states are captured and compared inside the «Настройки» row band:
#   A parked off the rows   -> baseline
#   B cursor on the row     -> does hover repaint?      (mouse MOVE delivered?)
#   C button held down      -> does press repaint?      (button DOWN delivered?)
#   D after release         -> if the click worked, the screen is no longer the menu
# A row band that changes between A and C but not between C and D means the press arrives and the
# press state renders, while the click action does nothing -- which points at the handler, not at
# input delivery. A band that never changes means neither move nor button reaches the game.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'hover2',
    [int]$RowY = 182,          # client y of the «Настройки» row (image y 213 minus the 31 px title bar)
    [int]$RowX = 400
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class HP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"
$browsers = @()

function Hide-Browsers {
    foreach ($b in @(Get-Process firefox -ErrorAction SilentlyContinue)) {
        if ($b.MainWindowHandle -eq [IntPtr]::Zero) { continue }
        if ([HP]::IsIconic($b.MainWindowHandle)) { continue }
        [void][HP]::ShowWindow($b.MainWindowHandle, 6)
        $script:browsers += $b.MainWindowHandle
    }
    Write-Output "minimised $($script:browsers.Count) browser window(s)"
    Start-Sleep -Milliseconds 800
}

function Restore-Browsers {
    foreach ($w in $script:browsers) {
        [void][HP]::ShowWindow($w, 9)
        Write-Output ("restored browser 0x{0:X} iconic={1}" -f [int64]$w, [HP]::IsIconic($w))
    }
    $script:browsers = @()
}

function Activate([IntPtr]$win) {
    [void][HP]::SetForegroundWindow($win)
    Start-Sleep -Milliseconds 250
    if ([HP]::GetForegroundWindow() -eq $win) { return $true }
    [void][HP]::ShowWindow($win, 6); Start-Sleep -Milliseconds 400
    [void][HP]::ShowWindow($win, 9); Start-Sleep -Milliseconds 400
    [void][HP]::SetWindowPos($win, [IntPtr](-1), 0, 0, 0, 0, 0x0003)
    Start-Sleep -Milliseconds 300
    return ([HP]::GetForegroundWindow() -eq $win)
}

function Grab([string]$name) {
    $r = New-Object HP+RECT
    [void][HP]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $path = "$shots`_$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $path
}

Hide-Browsers
try {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
    Start-Sleep -Seconds 2

    $p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 1
        $p.Refresh()
        if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
    }
    Write-Output "window=$h waited=${i}s title='$($p.MainWindowTitle)'"
    Write-Output "foreground: $(Activate $h)"
    # Pin the window to the PRIMARY monitor. This desktop is 3840x1080 across two monitors and the
    # game can be placed on the second one, which puts every client-coordinate click out of reach.
    [void][HP]::SetWindowPos($h, [IntPtr]::Zero, 40, 40, 0, 0, 0x0001)
    Start-Sleep -Milliseconds 500
    Start-Sleep -Seconds 6

    $o = New-Object HP+POINT; $o.X = 0; $o.Y = 0
    [void][HP]::ClientToScreen($h, [ref]$o)
    Write-Output "client origin=($($o.X),$($o.Y))"

    # A: parked far from the rows.
    [void][HP]::SetCursorPos(60, 60); Start-Sleep -Milliseconds 800
    $a = Grab 'a_parked'
    # B: on the row.
    [void][HP]::SetCursorPos($o.X + $RowX, $o.Y + $RowY); Start-Sleep -Milliseconds 900
    $b = Grab 'b_on_row'
    $cp = New-Object HP+POINT; [void][HP]::GetCursorPos([ref]$cp)
    Write-Output "cursor asked ($($o.X + $RowX),$($o.Y + $RowY)) -> got ($($cp.X),$($cp.Y))"
    # C: held.
    [HP]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 700
    $c = Grab 'c_held'
    [HP]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Seconds 3
    $d = Grab 'd_released'
    Write-Output "shots: $a | $b | $c | $d"
}
finally {
    if ($p -and -not $p.HasExited) {
        [void][HP]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0003)
        Stop-Process -Id $p.Id -Force
    }
    Start-Sleep -Milliseconds 500
    Restore-Browsers
}
