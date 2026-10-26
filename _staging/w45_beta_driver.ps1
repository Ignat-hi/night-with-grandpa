# w45_beta_driver.ps1 -- packaged beta0 driver that touches the widget only when it can prove it.
#
# WHY A NEW DRIVER. Every input failure this session was an instrument failure wearing the costume
# of a product defect, and each had a different cause: a maximized browser covering the desktop, a
# second monitor putting the window out of the primary screen's coordinate space, the first click on
# a non-foreground window being eaten by activation, and a cursor that is sometimes warped away
# between SetCursorPos and the click. The one reliable, self-checking signal found is HOVER: a move
# onto a row repaints ~35 000 pixels of the menu band, and a move that misses repaints ~180.
#
# So this driver never "just clicks". It moves, measures the repaint, and only presses once the
# pointer is proven to be on the row; then it measures again and only believes the press if the
# screen actually changed. Captures go through PrintWindow with PW_RENDERFULLCONTENT, which
# photographs the window's own pixels, so a browser on top can no longer produce a wrong frame.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'beta0',
    [int]$NightSeconds = 360,
    [int]$ShotEverySeconds = 60,
    [string]$DefaultMapOverride = '',
    [switch]$NoDrive
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class W45D {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    // MEASURED (w45_fg_probe.ps1): on this desktop neither SetForegroundWindow nor a click -- not even
    // on the title bar, which the OS handles and the game cannot refuse -- moves the foreground away
    // from a Chrome window. Injected clicks are consumed before the window manager sees them, which is
    // what RustDesk's input hook does. SwitchToThisWindow does take the foreground, and once it has,
    // GetGUIThreadInfo shows the game holding active, focus AND capture. So every activation goes
    // through it, and a plain click is never trusted to activate anything.
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    // MEASURED 2026-10-26: Process.MainWindowHandle can read [IntPtr]::Zero for two minutes while
    // the process owns a perfectly visible top-level window -- the dev build's was on screen at
    // (312,125)-(1608,884) titled "NightWithGrandpa (64-bit Development PCD3D_SM6)" and the old
    // wait loop gave up with "ABORT: no game window" and left the game running. That is the same
    // species of failure as every other input bug in this file: an instrument fault wearing the
    // costume of a product defect. So the handle is enumerated from the window manager instead,
    // and MainWindowHandle is only the fast path.
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);

    // Largest visible top-level window whose title says NightWithGrandpa and whose owner is a
    // GrandpaNight process. Title is matched, pid is checked, and size breaks ties, so a splash or
    // a tooltip cannot win.
    public static IntPtr FindGameWindow() {
        IntPtr best = IntPtr.Zero;
        int bestArea = 0;
        EnumWindows(delegate(IntPtr h, IntPtr l) {
            if (!IsWindowVisible(h)) return true;
            int n = GetWindowTextLength(h);
            if (n <= 0) return true;
            System.Text.StringBuilder sb = new System.Text.StringBuilder(n + 2);
            GetWindowText(h, sb, sb.Capacity);
            if (sb.ToString().IndexOf("NightWithGrandpa", StringComparison.OrdinalIgnoreCase) < 0) return true;
            uint pid;
            GetWindowThreadProcessId(h, out pid);
            bool ours = false;
            try { ours = System.Diagnostics.Process.GetProcessById((int)pid).ProcessName.StartsWith("GrandpaNight", StringComparison.OrdinalIgnoreCase); }
            catch { ours = false; }
            if (!ours) return true;
            RECT r;
            if (!GetWindowRect(h, out r)) return true;
            int area = (r.Right - r.Left) * (r.Bottom - r.Top);
            if (area > bestArea) { bestArea = area; best = h; }
            return true;
        }, IntPtr.Zero);
        return best;
    }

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

# --- the desktop belongs to the operator -------------------------------------------------------
$script:browsers = @()
function Hide-Browsers {
    foreach ($b in @(Get-Process firefox -ErrorAction SilentlyContinue)) {
        if ($b.MainWindowHandle -eq [IntPtr]::Zero) { continue }
        if ([W45D]::IsIconic($b.MainWindowHandle)) { continue }
        [void][W45D]::ShowWindow($b.MainWindowHandle, 6)
        $script:browsers += $b.MainWindowHandle
    }
    if ($script:browsers.Count -gt 0) {
        Write-Output "minimised $($script:browsers.Count) browser window(s)"
        Start-Sleep -Milliseconds 700
    }
}
function Restore-Browsers {
    foreach ($w in $script:browsers) {
        [void][W45D]::ShowWindow($w, 9)
        Write-Output ("restored browser 0x{0:X} iconic={1}" -f [int64]$w, [W45D]::IsIconic($w))
    }
    $script:browsers = @()
}

function Get-Foreground([IntPtr]$h) {
    if ([W45D]::GetForegroundWindow() -eq $h) { return $true }
    [W45D]::SwitchToThisWindow($h, $true)
    Start-Sleep -Milliseconds 600
    if ([W45D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W45D]::SetForegroundWindow($h)
    Start-Sleep -Milliseconds 400
    if ([W45D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W45D]::ShowWindow($h, 6); Start-Sleep -Milliseconds 600
    [void][W45D]::ShowWindow($h, 9); Start-Sleep -Milliseconds 700
    return ([W45D]::GetForegroundWindow() -eq $h)
}

function Shot([IntPtr]$h, [string]$name) { return [W45D]::Capture($h, "$SW\w45_$Tag`_$name.png") }

function Park([IntPtr]$h) {
    [void][W45D]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 350
    return (Shot $h 'ref_parked')
}

# Move onto a candidate row and report how much the menu band repainted. ~35 000 px is a hover,
# ~200 px is a miss. This is the only signal in the whole session that never lied.
function Measure-Hover([IntPtr]$h, [string]$ref, [int]$x, [int]$y, [int]$originX, [int]$originY) {
    [void][W45D]::SetCursorPos($originX + $x, $originY + $y)
    Start-Sleep -Milliseconds 420
    $cp = New-Object W45D+POINT
    [void][W45D]::GetCursorPos([ref]$cp)
    $img = Shot $h "probe_y$y"
    $px = [W45D]::Diff($ref, $img, 40, 1250, 100, 320)
    return @{ Score = $px; LandedX = ($cp.X - $originX); LandedY = ($cp.Y - $originY); Image = $img }
}

# The cursor warp is a startup transient that mostly clears, but round-trips still miss 2 in 5
# (w45_geom_probe.ps1). A press sent "right after SetCursorPos" is therefore a press sent from an
# unknown place, which is how a row that provably hovers was clicked to no effect. This retries the
# placement until the cursor is verifiably on the row.
function Place-OnRow([IntPtr]$h, [int]$x, [int]$y, [int]$originX, [int]$originY) {
    for ($t = 0; $t -lt 20; $t++) {
        [void][W45D]::SetCursorPos($originX + $x, $originY + $y)
        Start-Sleep -Milliseconds 130
        $cp = New-Object W45D+POINT
        [void][W45D]::GetCursorPos([ref]$cp)
        if (($cp.X - $originX) -eq $x -and ($cp.Y - $originY) -eq $y) { return $true }
    }
    return $false
}

Hide-Browsers
$p = $null
try {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
    Start-Sleep -Seconds 2

    $overrideIni = "E:\GNight\_ship\Beta0\Windows\NightWithGrandpa\Saved\Config\Windows\Engine.ini"
    if ($DefaultMapOverride) {
        $dir = Split-Path $overrideIni -Parent
        if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
        @"
[/Script/EngineSettings.GameMapsSettings]
GameDefaultMap=/Game/GrandpaNight/Maps/$DefaultMapOverride.$DefaultMapOverride
"@ | Set-Content -Path $overrideIni -Encoding ASCII
        Write-Output "default map override -> $DefaultMapOverride"
    } elseif (Test-Path $overrideIni) {
        Write-Output 'WARNING: a map override from an earlier run is still present and was left alone'
    }

    Write-Output "launch: $Exe -windowed -ResX=1280 -ResY=720 -nosplash"
    $p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 1
        $p.Refresh()
        if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode) after ${i}s"; break }
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
    }
    if ($h -eq [IntPtr]::Zero) {
        # MainWindowHandle stayed zero. That is not "no window" -- ask the window manager.
        for ($k = 0; $k -lt 60; $k++) {
            $cand = [W45D]::FindGameWindow()
            if ($cand -ne [IntPtr]::Zero) {
                $h = $cand
                Write-Output "window=$h from EnumWindows after MainWindowHandle read 0 for ${i}s"
                break
            }
            Start-Sleep -Seconds 1
        }
    }
    if ($h -eq [IntPtr]::Zero) { Write-Output 'ABORT: no game window'; exit 2 }
    Write-Output "window=$h waited=${i}s title='$($p.MainWindowTitle)'"
    # Let the startup transient clear before anything is aimed at the window: measured in
    # w45_geom_probe.ps1, a fixed screen point is obeyed only from about 9 s in (7 consecutive
    # exact landings after 4 misses), and the game can also reposition or re-show its window
    # during its own init.
    Start-Sleep -Seconds 12
    $fg = Get-Foreground $h
    Write-Output "foreground=$fg"

    $o = New-Object W45D+POINT; $o.X = 0; $o.Y = 0
    [void][W45D]::ClientToScreen($h, [ref]$o)
    Write-Output "client origin=($($o.X),$($o.Y))"

    $menu = Shot $h 'menu'
    Write-Output "menu screenshot: $menu"

    # --- start the night: hover-gated, verified click -------------------------------------------
    # Success is measured on the MENU BAND (client y 90..280). Closing the menu replaces ~300 000 px
    # of rows with scene; hovering one row changes ~36 000 px. Those two numbers cannot be confused,
    # which is why the earlier 50 000 px threshold on the whole frame reported a hover as a change.
    $started = $false
    if (-not $NoDrive) {
        for ($attempt = 1; $attempt -le 4 -and -not $started; $attempt++) {
            $fg = Get-Foreground $h
            [void][W45D]::SetCursorPos(20, 20)
            Start-Sleep -Milliseconds 450
            $parked = Shot $h 'ref_parked'
            Write-Output "attempt $attempt (foreground=$fg)"
            foreach ($cand in @(152, 145, 160)) {
                $placed = Place-OnRow $h 400 $cand $o.X $o.Y
                if (-not $placed) {
                    Write-Output "  y=${cand}: cursor would not stay on the row -- skipped"
                    continue
                }
                $hover = Shot $h "hover_y$cand"
                $hp = [W45D]::Diff($parked, $hover, 40, 1250, 90, 280)
                Write-Output ("  y={0}: hover repaint={1} px, cursor verified" -f $cand, $hp)
                if ($hp -lt 8000) { continue }

                # Zero gap between press and release: SButton fires OnClicked only when the release
                # arrives over the same widget, and the cursor has been seen to move between two
                # events 140 ms apart.
                [W45D]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
                [W45D]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
                Start-Sleep -Seconds 3
                $after = Shot $h "after_click_a${attempt}_y$cand"
                $band = [W45D]::Diff($parked, $after, 40, 1250, 90, 280)
                $whole = [W45D]::Diff($menu, $after, 0, 1280, 0, 700)
                Write-Output ("  after press: band={0} px, whole-frame={1} px" -f $band, $whole)
                if ($band -gt 150000) {
                    $started = $true
                    Write-Output '  the rows are gone -- the menu closed'
                    break
                }
            }
        }
    }
    Write-Output "night started: $started"

    # --- observe --------------------------------------------------------------------------------
    $t0 = Get-Date
    $elapsed = 0
    $shots = @()
    while ($elapsed -lt $NightSeconds) {
        Start-Sleep -Seconds 10
        $elapsed = [int]((Get-Date) - $t0).TotalSeconds
        $p.Refresh()
        if ($p.HasExited) { Write-Output "process exited at ${elapsed}s code=$($p.ExitCode)"; break }
        if ($elapsed % $ShotEverySeconds -lt 10 -and $elapsed -gt 0) {
            $s = Shot $h ("t{0:d3}" -f $elapsed)
            $shots += $s
            Write-Output "t=${elapsed}s shot=$s"
        }
        if (-not $NoDrive -and $started) {
            # Walk / flash / sprint / peek on a cadence: the escalation ladder is loudness-gated and
            # the only noise sources are player actions, so a motionless pawn cannot show it.
            $phase = $elapsed % 120
            if ($phase -ge 10 -and $phase -lt 20) {
                [W45D]::keybd_event(0x57, 0, 0, [UIntPtr]::Zero)      # W
                Start-Sleep -Seconds 5
                [W45D]::keybd_event(0x57, 0, 2, [UIntPtr]::Zero)
                Write-Output "  drive: walk W 5s"
            } elseif ($phase -ge 40 -and $phase -lt 50) {
                [W45D]::keybd_event(0x46, 0, 0, [UIntPtr]::Zero)      # F
                Start-Sleep -Milliseconds 400
                [W45D]::keybd_event(0x46, 0, 2, [UIntPtr]::Zero)
                Write-Output "  drive: flashlight"
            } elseif ($phase -ge 70 -and $phase -lt 80) {
                [W45D]::keybd_event(0x10, 0, 0, [UIntPtr]::Zero)      # SHIFT
                [W45D]::keybd_event(0x57, 0, 0, [UIntPtr]::Zero)      # W
                Start-Sleep -Seconds 4
                [W45D]::keybd_event(0x57, 0, 2, [UIntPtr]::Zero)
                [W45D]::keybd_event(0x10, 0, 2, [UIntPtr]::Zero)
                Write-Output "  drive: sprint W 4s"
            }
        }
    }

    $final = Shot $h 'final'
    Write-Output "final screenshot: $final"
    $p.Refresh()
    $alive = -not $p.HasExited
    $cpu = if ($alive) { [math]::Round($p.CPU) } else { $null }
    Write-Output "result: alive=$alive elapsed_s=$elapsed cpu_s=$cpu"
    if ($shots.Count -gt 0 -and $alive) {
        Write-Output ("scene motion across the night: {0} px between first and last timed shot" -f `
            [W45D]::Diff($shots[0], $final, 0, 1280, 0, 700))
    }
}
finally {
    if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force }
    Start-Sleep -Milliseconds 600
    Restore-Browsers
    if ($DefaultMapOverride -and (Test-Path "E:\GNight\_ship\Beta0\Windows\NightWithGrandpa\Saved\Config\Windows\Engine.ini")) {
        Remove-Item "E:\GNight\_ship\Beta0\Windows\NightWithGrandpa\Saved\Config\Windows\Engine.ini" -Force -ErrorAction SilentlyContinue
        Write-Output 'map override removed'
    }
}
