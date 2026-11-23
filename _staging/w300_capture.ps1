# w300_capture.ps1 -- drive the SHIPPED exe and photograph Grandpa.
#
# WHY IT WORKS THIS WAY.
#   * The Shipping build strips -log/-abslog and -ExecCmds (measured 2026-11-23: no log file
#     appeared, and `gn.night.autoplay` left the menu up). So the only instrument available in
#     the shipped exe is the screen plus real input.
#   * The window is NOT owned by the process Start-Process returned. Measured 2026-11-23: the
#     launcher hands off, so $p.MainWindowHandle stayed 0 for 60 s while a real 1280x720 window
#     was on screen. Windows are therefore found with EnumWindows and matched by PROCESS NAME,
#     which survives the hand-off.
#   * He cannot be framed by waiting and hoping. The chase beat's lure promotes him to Charge
#     and he commits to the PLAYER'S POSITION (w93), so standing still from Play guarantees he
#     arrives -- but from an unknown bearing. The camera is therefore rotated through a full
#     turn while frames are taken, so he must cross the view.
#   * Frames are saved as a numbered burst and assembled into one contact sheet afterwards,
#     because reading 30 full frames costs 30 image reads and one sheet costs one.
#
# Usage: w300_capture.ps1 -OutPrefix E:\GNight\_staging\w300_before -Archive E:\GNight\_ship\Beta1
param(
    [Parameter(Mandatory = $true)][string]$OutPrefix,
    [Parameter(Mandatory = $true)][string]$Archive,
    [switch]$Photo,
    [int]$Bearing = -1,
    [int]$PhotoDist = -1,
    [int]$PhotoLift = -99999,
    [int]$PhotoSide = 0,
    [switch]$PhotoWalk,
    [int]$PhotoFrontSeconds = 8,
    [string[]]$ExtraArgs = @(),
    [int]$Frames = 30,
    [int]$StartSeconds = 55,
    [int]$IntervalMs = 1800,
    [int]$TurnPerStep = 300,
    [int]$TotalSeconds = 215
)

$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public class W300 {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,IntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte scan,uint flags,IntPtr extra);
  public const uint LD=0x02, LU=0x04, KU=0x02, MOVE=0x0001;

  public static List<IntPtr> Find(IntPtr ignored) {
    List<IntPtr> found = new List<IntPtr>();
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      if (!IsWindowVisible(h)) return true;
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == 0) return true;
      try {
        System.Diagnostics.Process pr = System.Diagnostics.Process.GetProcessById((int)pid);
        string n = pr.ProcessName;
        if (n.IndexOf("GrandpaNight", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("NightWithGrandpa", StringComparison.OrdinalIgnoreCase) >= 0) {
          RECT r; GetWindowRect(h, out r);
          if ((r.Right - r.Left) > 200 && (r.Bottom - r.Top) > 200) found.Add(h);
        }
      } catch { }
      return true;
    }, IntPtr.Zero);
    return found;
  }

  public static string Title(IntPtr h) {
    int n = GetWindowTextLength(h);
    StringBuilder sb = new StringBuilder(n + 2);
    GetWindowText(h, sb, sb.Capacity);
    return sb.ToString();
  }
}
"@
Add-Type -AssemblyName System.Windows.Forms,System.Drawing

function Shot($path, $rect) {
    $w = $rect.Right - $rect.Left
    $h = $rect.Bottom - $rect.Top
    if ($w -lt 100 -or $h -lt 100) { Write-Output "  !! window rect too small ($w x $h), skipping"; return $false }
    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($rect.Left, $rect.Top, 0, 0, (New-Object System.Drawing.Size $w, $h))
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $true
}

$exe = Join-Path $Archive 'Windows\GrandpaNight.exe'
# Launch the real binary, not the launcher. The launcher is a bootstrap that hands off to
# GrandpaNight-Win64-<Config>.exe, and a bootstrap is one more place for -gnphoto to be dropped.
$real = Get-ChildItem (Join-Path $Archive 'Windows') -Filter 'GrandpaNight-Win64-*.exe' -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -notmatch 'CrashReport' } | Select-Object -First 1
if ($real) { $exe = $real.FullName }
if (-not (Test-Path $exe)) { throw "not found: $exe" }
Write-Output ("exe: {0}" -f $exe)

Get-Process GrandpaNight*,NightWithGrandpa* -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$launchArgs = @('-windowed', '-resx=1280', '-resy=720', '-nosplash', '-nosound')
if ($Photo) { $launchArgs += '-gnphoto' }
# Its own parameter, not a member of -ExtraArgs: on 2026-11-23 a sweep passed the bearing
# through -ExtraArgs and every one of eight runs photographed the same bearing, because the
# value never reached the process. A named parameter is checked once instead of hoped for.
if ($Bearing -ge 0) { $launchArgs += ("-gnphotobearing={0}" -f $Bearing) }
if ($PhotoDist -gt 0) { $launchArgs += ("-gnphotodist={0}" -f $PhotoDist) }
if ($PhotoLift -ne -99999) { $launchArgs += ("-gnphotolift={0}" -f $PhotoLift) }
if ($PhotoSide -ne 0) { $launchArgs += ("-gnphotoside={0}" -f $PhotoSide) }
if ($PhotoWalk) { $launchArgs += "-gnphotowalk" }
if ($ExtraArgs.Count -gt 0) { $launchArgs += $ExtraArgs }

$p = Start-Process -FilePath $exe -WorkingDirectory (Join-Path $Archive 'Windows') -PassThru `
    -ArgumentList $launchArgs
Write-Output ("launched pid={0} args={1}" -f $p.Id, ($launchArgs -join ' '))

# Find the window by process name; the launcher's own PID owns nothing.
$hwnd = [IntPtr]::Zero
$rect = New-Object W300+RECT
$deadline = (Get-Date).AddSeconds(90)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    $handles = [W300]::Find([IntPtr]::Zero)
    if ($handles.Count -gt 0) {
        $hwnd = $handles[0]
        [W300]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
        Write-Output ("window found hwnd={0} title='{1}' rect={2},{3} {4}x{5}" -f `
            $hwnd, [W300]::Title($hwnd), $rect.Left, $rect.Top, ($rect.Right - $rect.Left), ($rect.Bottom - $rect.Top))
        break
    }
}
if ($hwnd -eq [IntPtr]::Zero) { throw "no game window after 90 s" }

$w = $rect.Right - $rect.Left; $h = $rect.Bottom - $rect.Top
if ($w -lt 400) { throw "window too small: ${w}x${h}" }

# MEASURED, not assumed. The first run clicked at 26% of the window height and the menu stayed
# up for all 30 frames: the rows sit far higher than that. Read off _staging/w300_menu_crop.png
# (a crop of w300_before_01.png at 1296x759):
#   title "Ночь с Дедом"   y 85..110
#   rule                   y ~145
#   "Играть"   bar 163..193, centre y 178  ->  178/759 = 23.5% of the window height
#   "Настройки"            centre y 212
#   "Выход"                centre y 245
# and the row bar spans 4.4%..50% of the width, so 25% across is comfortably inside it.
#
# THESE ARE IMAGE COORDINATES AND THE IMAGE STARTS AT THE WINDOW RECT, so they are ALREADY
# window-relative. Subtracting rect.Top from them a second time is what put the first two clicks
# in the gap between "Играть" and "Настройки" (0.070 * 759 = 53 px, which is above the title).
# The fraction is y/height, never (y - rect.Top)/height.
#
# A menu probe guards the run: if the front end is still up after activation, this THROWS rather
# than spending four minutes photographing a paused world. That is exactly the mistake the first
# attempt made, and it produced 30 frames of a menu that looked like "he never arrived".
#
# The same probe runs before EVERY burst frame, because this game PAUSES ON FOCUS LOSS and the
# pause page is the main page (clicking "Играть" resumes the night in progress). Measured
# 2026-11-23: a background Blender run stole focus at t+65 s and frames 06..30 were the menu
# again. A capture that cannot survive that is a capture that silently measures nothing.
function MenuPixels($r) {
    $mw = $r.Right - $r.Left; $mh = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap $mw, $mh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size $mw, $mh))
    $n = 0
    for ($y = [int]($mh * 0.08); $y -lt [int]($mh * 0.38); $y += 2) {
        for ($x = 0; $x -lt [int]($mw * 0.55); $x += 2) {
            $c = $bmp.GetPixel($x, $y)
            if ($c.R -gt 200 -and $c.G -gt 200 -and $c.B -gt 200) { $n++ }
        }
    }
    $g.Dispose(); $bmp.Dispose()
    return $n
}

function ClickPlay($r) {
    $mw = $r.Right - $r.Left; $mh = $r.Bottom - $r.Top
    [W300]::SetCursorPos([int]($r.Left + 0.25 * $mw), [int]($r.Top + 0.2345 * $mh)) | Out-Null
    Start-Sleep -Milliseconds 250
    [W300]::mouse_event([W300]::LD, 0, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Milliseconds 90
    [W300]::mouse_event([W300]::LU, 0, 0, 0, [IntPtr]::Zero)
}

[W300]::SetForegroundWindow($hwnd) | Out-Null
Start-Sleep -Milliseconds 600

# WAIT FOR THE FRONT END TO EXIST BEFORE CLICKING IT. The Development build reaches its
# menu much later than Shipping: on 2026-11-23 the click at 0.6 s landed while the level
# was still loading, the menu then faded in three seconds later, and the whole run was
# spent paused behind it - the log showed `photo capture ARMED` and never `PLACED`,
# which reads exactly like a broken harness and is really a mistimed click.
$menuSeen = $false
for ($k = 0; $k -lt 60; $k++) {
    [W300]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    if ((MenuPixels $rect) -gt 300) { $menuSeen = $true; break }
    Start-Sleep -Milliseconds 500
}
Write-Output ("menu pixels before activation: {0} (menu seen={1})" -f (MenuPixels $rect), $menuSeen)

[W300]::SetCursorPos([int]($rect.Left + 0.25 * $w), [int]($rect.Top + 0.2345 * $h)) | Out-Null
Start-Sleep -Milliseconds 250
[W300]::mouse_event([W300]::LD, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 90
[W300]::mouse_event([W300]::LU, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Seconds 3
$afterClick = MenuPixels $rect
Write-Output ("menu pixels after click: {0}" -f $afterClick)

if ($afterClick -gt 300) {
    # The Play row is already focused (it is the lighter bar), so Enter activates it.
    [W300]::keybd_event(0x0D, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Milliseconds 80
    [W300]::keybd_event(0x0D, 0, [W300]::KU, [IntPtr]::Zero)
    Start-Sleep -Seconds 3
    $afterEnter = MenuPixels $rect
    Write-Output ("menu pixels after Enter: {0}" -f $afterEnter)
    if ($afterEnter -gt 300) {
        throw "front end did not dismiss (click=$afterClick enter=$afterEnter); not burning a run on a paused world"
    }
}
$playAt = Get-Date
Write-Output ("night started at {0}" -f $playAt.ToString('HH:mm:ss'))

if ($Photo) {
    # -gnphoto puts the adopted Grandpa 420 cm in front of the camera, facing it, on the
    # first unpaused second. Photo mode therefore does not wait for an arrival, and it
    # does not walk either: a step forward at 4 m only changes the distance at which the
    # height is measured. Frame 1 is the FRONT view; the per-frame turn walks the camera
    # round to the side, which is the other view the change has to be judged from.
    $StartSeconds = $PhotoFrontSeconds
}
else {
    # A short walk makes noise. The beat's lure does the rest, but noise cannot hurt.
    Start-Sleep -Seconds 3
    [W300]::keybd_event(0x57, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Milliseconds 900
    [W300]::keybd_event(0x57, 0, [W300]::KU, [IntPtr]::Zero)
}

while (((Get-Date) - $playAt).TotalSeconds -lt $StartSeconds) { Start-Sleep -Milliseconds 250 }

if ($Photo) {
    # One guaranteed clean FRONT frame, taken before any rotation, so the front view
    # does not depend on where the sweep happens to start or on whether the intro
    # cutscene is still eating input.
    [W300]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    Shot ('{0}_pfront.png' -f $OutPrefix) $rect | Out-Null
    Write-Output ("front frame taken at t+{0:N0}s" -f ((Get-Date) - $playAt).TotalSeconds)
}

$saved = 0
for ($i = 1; $i -le $Frames; $i++) {
    [W300]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    if ((MenuPixels $rect) -gt 300) {
        [W300]::SetForegroundWindow($hwnd) | Out-Null
        Start-Sleep -Milliseconds 200
        ClickPlay $rect
        Start-Sleep -Milliseconds 900
        Write-Output ("  frame {0}: menu was up (focus loss) -- resumed" -f $i)
    }
    [W300]::mouse_event([W300]::MOVE, $TurnPerStep, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Milliseconds $IntervalMs
    [W300]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    $path = '{0}_{1:D2}.png' -f $OutPrefix, $i
    if (Shot $path $rect) { $saved++ }
}
Write-Output ("burst captured {0} frames by t+{1:N0}s" -f $saved, ((Get-Date) - $playAt).TotalSeconds)

# Keep watching in case the run resolves into the attack / death screen.
while (((Get-Date) - $playAt).TotalSeconds -lt $TotalSeconds) {
    Start-Sleep -Seconds 8
    [W300]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    if ((MenuPixels $rect) -gt 300) {
        [W300]::SetForegroundWindow($hwnd) | Out-Null
        Start-Sleep -Milliseconds 200
        ClickPlay $rect
        Start-Sleep -Milliseconds 900
        Write-Output ("  late t+{0:N0}s: menu was up -- resumed" -f ((Get-Date) - $playAt).TotalSeconds)
    }
    if (-not $Photo) { [W300]::mouse_event([W300]::MOVE, $TurnPerStep, 0, 0, [IntPtr]::Zero) }
    [W300]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    $path = '{0}_late_{1:D2}.png' -f $OutPrefix, [int](((Get-Date) - $playAt).TotalSeconds)
    Shot $path $rect | Out-Null
}
Write-Output ("finished at t+{0:N0}s" -f ((Get-Date) - $playAt).TotalSeconds)

Get-Process GrandpaNight*,NightWithGrandpa* -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output "closed."
