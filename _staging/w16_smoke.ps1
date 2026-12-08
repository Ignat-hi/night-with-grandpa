# w16_smoke.ps1 -- packaged Shipping smoke driver for the w16 release waypoint.
#
# Method is w8c's (launcher exe, real input, frames as the only instrument: a Shipping build
# writes no log) plus the window-control helpers proven in w45_beta_smoke.ps1 / w300_capture.ps1:
#   * the window is found with EnumWindows matched by PROCESS NAME, because the launcher hands
#     off and the window is not owned by the PID Start-Process returned;
#   * a shot is only taken when GetForegroundWindow() is the game window, because CopyFromScreen
#     of a covered window photographs the covering window (the beta0 "CurseForge gameplay" run).
#
# Actions: launch | shot | enter | click | kill | status
param(
    [Parameter(Mandatory = $true)][ValidateSet('launch','shot','enter','click','kill','status')][string]$Action,
    [string]$Name = 'frame',
    [int]$X = 960,
    [int]$Y = 232,
    [string]$Archive = 'E:\GNight\_ship\Roadmap',
    [string]$OutDir = 'E:\GNight\Research\evidence'
)

$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

Add-Type @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public class W16 {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr p);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);

  public static List<IntPtr> WindowsOfPids(uint[] pids) {
    List<IntPtr> hits = new List<IntPtr>();
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      if (!IsWindowVisible(h)) return true;
      uint pid; GetWindowThreadProcessId(h, out pid);
      foreach (uint p in pids) { if (p == pid) { hits.Add(h); break; } }
      return true;
    }, IntPtr.Zero);
    return hits;
  }
}
"@

function Say($m) { Write-Output $m }

function Get-GamePids {
    @(Get-Process -ErrorAction SilentlyContinue |
        Where-Object { $_.ProcessName -eq 'GrandpaNight-Win64-Shipping' -or $_.ProcessName -eq 'GrandpaNight' } |
        ForEach-Object { [uint32]$_.Id })
}

function Get-GameWindow {
    $pids = Get-GamePids
    if ($pids.Count -eq 0) { return [IntPtr]::Zero }
    $wins = [W16]::WindowsOfPids($pids)
    $best = [IntPtr]::Zero; $bestArea = 0
    foreach ($h in $wins) {
        $r = New-Object W16+RECT
        if (-not [W16]::GetWindowRect($h, [ref]$r)) { continue }
        $area = ($r.Right - $r.Left) * ($r.Bottom - $r.Top)
        if ($area -gt $bestArea) { $best = $h; $bestArea = $area }
    }
    return $best
}

function Activate([IntPtr]$h) {
    if ($h -eq [IntPtr]::Zero) { return $false }
    [void][W16]::SetForegroundWindow($h)
    Start-Sleep -Milliseconds 250
    if ([W16]::GetForegroundWindow() -eq $h) { return $true }
    for ($i = 0; $i -lt 3; $i++) {
        [void][W16]::ShowWindow($h, 6)   # SW_MINIMIZE
        Start-Sleep -Milliseconds 400
        [void][W16]::ShowWindow($h, 9)   # SW_RESTORE
        [void][W16]::SetWindowPos($h, [IntPtr](-1), 0, 0, 0, 0, 0x0003)  # TOPMOST, NOMOVE|NOSIZE
        Start-Sleep -Milliseconds 300
        if ([W16]::GetForegroundWindow() -eq $h) { return $true }
        $fg = [W16]::GetForegroundWindow()
        $fgT = [W16]::GetWindowThreadProcessId($fg, [IntPtr]::Zero)
        $meT = [W16]::GetCurrentThreadId()
        if ($fgT -ne 0 -and $fgT -ne $meT) {
            [void][W16]::AttachThreadInput($meT, $fgT, $true)
            [void][W16]::SetForegroundWindow($h)
            [void][W16]::AttachThreadInput($meT, $fgT, $false)
            Start-Sleep -Milliseconds 250
            if ([W16]::GetForegroundWindow() -eq $h) { return $true }
        }
    }
    return $false
}

switch ($Action) {
    'kill' {
        foreach ($p in Get-GamePids) {
            try { Stop-Process -Id $p -Force -ErrorAction Stop; Say "killed $p" } catch { Say "kill failed $p : $($_.Exception.Message)" }
        }
        Start-Sleep -Seconds 2
        $left = Get-GamePids
        if ($left.Count -eq 0) { Say 'no GrandpaNight processes remain' } else { Say ("STILL RUNNING: " + ($left -join ',')) }
    }
    'status' {
        Say ("pids=" + ((Get-GamePids) -join ','))
        $h = Get-GameWindow
        Say ("window=0x{0:X}" -f [int64]$h)
        if ($h -ne [IntPtr]::Zero) {
            $r = New-Object W16+RECT
            [void][W16]::GetWindowRect($h, [ref]$r)
            $sb = New-Object System.Text.StringBuilder 512
            [void][W16]::GetWindowText($h, $sb, 512)
            Say ("rect=({0},{1})-({2},{3}) title='{4}' fg={5}" -f $r.Left, $r.Top, $r.Right, $r.Bottom, $sb.ToString(), ([W16]::GetForegroundWindow() -eq $h))
        }
    }
    'launch' {
        $exe = Join-Path $Archive 'Windows\GrandpaNight.exe'
        if (-not (Test-Path $exe)) { Say "FATAL: no launcher at $exe"; exit 2 }
        foreach ($p in Get-GamePids) { try { Stop-Process -Id $p -Force -ErrorAction Stop } catch {} }
        Start-Sleep -Seconds 2
        $p = Start-Process -FilePath $exe -WorkingDirectory (Join-Path $Archive 'Windows') -PassThru
        Say ("launched launcher pid={0} at {1}" -f $p.Id, (Get-Date -Format o))
        $h = [IntPtr]::Zero
        $deadline = (Get-Date).AddSeconds(150)
        while ((Get-Date) -lt $deadline) {
            $h = Get-GameWindow
            if ($h -ne [IntPtr]::Zero) { break }
            Start-Sleep -Milliseconds 1500
        }
        if ($h -eq [IntPtr]::Zero) { Say 'FATAL: no visible game window after 150 s'; exit 3 }
        Say ("window found 0x{0:X}; pids={1}" -f [int64]$h, ((Get-GamePids) -join ','))
        Start-Sleep -Seconds 6
        Say ("activate=" + (Activate $h))
    }
    'shot' {
        $h = Get-GameWindow
        if ($h -eq [IntPtr]::Zero) { Say 'FATAL: no game window'; exit 3 }
        if (-not (Activate $h)) { Say 'FATAL: game window could not be foregrounded; refusing a wrong-window shot'; exit 4 }
        $r = New-Object W16+RECT
        if (-not [W16]::GetWindowRect($h, [ref]$r)) { Say 'FATAL: GetWindowRect failed'; exit 5 }
        $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
        $bmp = New-Object System.Drawing.Bitmap $w, $hh
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
        if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }
        $path = Join-Path $OutDir ("w16_{0}.png" -f $Name)
        $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
        Say ("shot {0} {1}x{2} rect=({3},{4})-({5},{6}) at {7}" -f $path, $w, $hh, $r.Left, $r.Top, $r.Right, $r.Bottom, (Get-Date -Format o))
    }
    'enter' {
        $h = Get-GameWindow
        if ($h -eq [IntPtr]::Zero) { Say 'FATAL: no game window'; exit 3 }
        if (-not (Activate $h)) { Say 'FATAL: not foregrounded; refusing to type blind'; exit 4 }
        [W16]::keybd_event(0x0D, 0, 0, [UIntPtr]::Zero)          # VK_RETURN down
        Start-Sleep -Milliseconds 120
        [W16]::keybd_event(0x0D, 0, 2, [UIntPtr]::Zero)          # up
        Say ("sent Enter at {0}" -f (Get-Date -Format o))
    }
    'click' {
        $h = Get-GameWindow
        if ($h -eq [IntPtr]::Zero) { Say 'FATAL: no game window'; exit 3 }
        if (-not (Activate $h)) { Say 'FATAL: not foregrounded; refusing to click blind'; exit 4 }
        [void][W16]::SetCursorPos($X, $Y)
        Start-Sleep -Milliseconds 250
        [W16]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 120
        [W16]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
        Say ("clicked screen ($X,$Y) at {0}" -f (Get-Date -Format o))
    }
}
exit 0
