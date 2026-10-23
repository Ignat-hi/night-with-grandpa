# w45_native_probe.ps1 -- is my own activation hack what breaks the menu?
#
# Evidence so far: mouse MOVE repaints a row (so Slate routes to the widget), but ENTER, DOWN,
# PostMessage(WM_KEYDOWN) and clicks all do nothing. In UE, mouse-move routing and mouse-button /
# key routing are gated differently: FSlateApplication processes button and key events only when
# the app believes it is ACTIVE, and that flag is set from WM_ACTIVATE. If minimize/restore leaves
# Slate thinking it is inactive, hover still works and nothing else does -- exactly what is seen.
#
# So this probe does NOT minimize, does NOT set topmost, and does NOT call SetForegroundWindow
# before the first ENTER. It reports the foreground state as it is, types one ENTER only if the
# game genuinely owns the foreground, and screenshots. If the night starts here, the driver's
# activation sequence was the defect; if it does not, the defect is in the game.

param([Parameter(Mandatory = $true)][string]$Exe, [string]$Tag = 'native')

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

$shots = "E:\GNight\_staging\w45_$Tag"

function Shot([string]$name) {
    $r = New-Object NP+RECT
    [void][NP]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    if ($w -le 0 -or $hh -le 0) { Write-Output "  shot $name FAILED (empty rect)"; return $null }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $path = "$shots`_$name.png"
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $path
}

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; exit 2 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}

# Report the state WITHOUT touching it.
$fgNow = [NP]::GetForegroundWindow()
Write-Output "window=$h waited=${i}s title='$($p.MainWindowTitle)'"
Write-Output "foreground before any activation: is_game=$($fgNow -eq $h)"

Start-Sleep -Seconds 8
$fgNow = [NP]::GetForegroundWindow()
Write-Output "foreground after 8s settle: is_game=$($fgNow -eq $h)"

$a = Shot 'a_menu'
Write-Output "menu shot: $a"

if ([NP]::GetForegroundWindow() -eq $h) {
    Write-Output 'game owns foreground -- sending ENTER with NO activation hack'
    [NP]::keybd_event(0x0D, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 90
    [NP]::keybd_event(0x0D, 0, 2, [UIntPtr]::Zero)
    Start-Sleep -Seconds 5
    $b = Shot 'b_after_enter'
    Write-Output "after ENTER: $b"
} else {
    Write-Output 'game does NOT own foreground -- refusing to type; no ENTER sent'
}

Write-Output "process alive=$(-not $p.HasExited)"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
