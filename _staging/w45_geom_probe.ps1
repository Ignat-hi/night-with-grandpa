# w45_geom_probe.ps1 -- does the game window stay where it was first measured?
#
# Symptom that prompted this: SetCursorPos to a client coordinate keeps landing at a DIFFERENT
# client coordinate, and several landings have a negative client y -- i.e. above the window's client
# area. A cursor warp cannot produce a consistent offset pattern like that; a window that moved after
# its origin was read produces exactly it, because client = screen - origin, and origin is stale.
#
# So the window is sampled once a second: its rect, its client origin, and a cursor round-trip to a
# fixed SCREEN point. If the rect changes, every client-coordinate click in this session was aimed
# with a stale origin, and the fix is to read the origin immediately before each move and to prove
# the cursor landed.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [int]$Seconds = 20
)

Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class G {
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern IntPtr MonitorFromWindow(IntPtr h, uint flags);
    [DllImport("user32.dll")] public static extern bool GetMonitorInfo(IntPtr hm, ref MONITORINFO mi);
    [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr h);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct MONITORINFO { public int cbSize; public RECT rcMonitor; public RECT rcWork; public uint dwFlags; }
}
"@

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
Write-Output "window=$h dpi=$([G]::GetDpiForWindow($h))"
$mi = New-Object G+MONITORINFO
$mi.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($mi)
[void][G]::GetMonitorInfo([G]::MonitorFromWindow($h, 2), [ref]$mi)
Write-Output "on monitor ($($mi.rcMonitor.Left),$($mi.rcMonitor.Top))-($($mi.rcMonitor.Right),$($mi.rcMonitor.Bottom))"
Write-Output ''
Write-Output 't    window-rect              client-origin   asked-screen  got-screen    got-client'

# A fixed SCREEN point under the primary monitor; the client coordinate it implies changes when the
# origin changes, which is the point of the exercise.
$askX = 720
$askY = 300
for ($t = 0; $t -lt $Seconds; $t++) {
    $r = New-Object G+RECT
    [void][G]::GetWindowRect($h, [ref]$r)
    $o = New-Object G+POINT; $o.X = 0; $o.Y = 0
    [void][G]::ClientToScreen($h, [ref]$o)
    [void][G]::SetCursorPos($askX, $askY)
    Start-Sleep -Milliseconds 120
    $cp = New-Object G+POINT
    [void][G]::GetCursorPos([ref]$cp)
    Write-Output ("{0,-4} ({1},{2})-({3},{4})    ({5},{6})    ({7},{8})   ({9},{10})   ({11},{12})" -f `
        $t, $r.Left, $r.Top, $r.Right, $r.Bottom, $o.X, $o.Y, $askX, $askY, $cp.X, $cp.Y, ($cp.X - $o.X), ($cp.Y - $o.Y))
    Start-Sleep -Seconds 1
}

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
