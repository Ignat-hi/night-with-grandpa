# w45_fg_probe.ps1 -- can the game window be made foreground at all, and does a click activate it?
#
# Everything else this session hangs off this one question. Hover reaches the menu (36 000 px row
# repaint, measured), the row's OnClicked is bound, and the Play handler chain has no refusal -- yet
# SetForegroundWindow reports false, GetForegroundWindow names some other window, and a click changes
# nothing but the hover. Two possibilities remain and they separate cleanly here:
#
#   * the window cannot be activated (a hook or a style), in which case every press is being eaten by
#     the activation attempt and NO conclusion about the game is available;
#   * the window activates normally and the press is still ignored, which is a product statement.
#
# The title bar is the discriminator: clicking it is handled by the OS non-client code, so nothing in
# the game can refuse it, and activation is the OS's own job. If the title-bar click does not make
# the window foreground, the desktop is eating input and the game is not on trial.
#
# Four activation routes are tried in order, and the foreground owner is named after each.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [int]$SettleSeconds = 14
)

Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class FG {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern IntPtr GetWindow(IntPtr h, uint cmd);
    [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool GetGUIThreadInfo(uint idThread, ref GUITHREADINFO gti);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct GUITHREADINFO {
        public int cbSize; public int flags;
        public IntPtr hwndActive; public IntPtr hwndFocus; public IntPtr hwndCapture;
        public IntPtr hwndMenuOwner; public IntPtr hwndMoveSize; public IntPtr hwndCaret;
        public RECT rcCaret;
    }

    public static string Name(IntPtr h) {
        if (h == IntPtr.Zero) return "(null)";
        StringBuilder t = new StringBuilder(200); GetWindowText(h, t, 200);
        StringBuilder c = new StringBuilder(200); GetClassName(h, c, 200);
        return String.Format("{0} class='{1}' title='{2}'", h, c.ToString(), t.ToString());
    }

    public static string Focus() { return Name(GetForegroundWindow()); }
}
'@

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
Write-Output "game window: $([FG]::Name($h))"
Start-Sleep -Seconds $SettleSeconds

$r = New-Object FG+RECT
[void][FG]::GetWindowRect($h, [ref]$r)
$titleY = $r.Top + 14
$midX = [int](($r.Left + $r.Right) / 2)
Write-Output "foreground at start: $([FG]::Focus())"
Write-Output ''

function Click-At([int]$x, [int]$y) {
    [void][FG]::SetCursorPos($x, $y)
    Start-Sleep -Milliseconds 220
    [FG]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    [FG]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 900
}

Write-Output "--- 1. click the TITLE BAR at ($midX,$titleY) (OS-handled, cannot be refused by UE) ---"
Click-At $midX $titleY
Write-Output "foreground now: $([FG]::Focus())"
Write-Output "is the game: $([FG]::GetForegroundWindow() -eq $h)"
Write-Output ''

Write-Output "--- 2. click the CLIENT AREA at ($midX,320) ---"
Click-At $midX 320
Write-Output "foreground now: $([FG]::Focus())"
Write-Output "is the game: $([FG]::GetForegroundWindow() -eq $h)"
Write-Output ''

Write-Output '--- 3. SwitchToThisWindow ---'
[FG]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 900
Write-Output "foreground now: $([FG]::Focus())"
Write-Output "is the game: $([FG]::GetForegroundWindow() -eq $h)"
Write-Output ''

Write-Output '--- 4. minimize then restore ---'
[void][FG]::ShowWindow($h, 6)
Start-Sleep -Milliseconds 800
[void][FG]::ShowWindow($h, 9)
Start-Sleep -Milliseconds 1200
Write-Output "foreground now: $([FG]::Focus())"
Write-Output "is the game: $([FG]::GetForegroundWindow() -eq $h)"
Write-Output ''

$tid = [FG]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
$gti = New-Object FG+GUITHREADINFO
$gti.cbSize = [System.Runtime.InteropServices.Marshal]::SizeOf($gti)
[void][FG]::GetGUIThreadInfo($tid, [ref]$gti)
Write-Output "game thread: active=$($gti.hwndActive) focus=$($gti.hwndFocus) capture=$($gti.hwndCapture)"
Write-Output "game window: $h"

$p.Refresh()
Write-Output "alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
