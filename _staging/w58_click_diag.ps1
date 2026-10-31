# PROVE THE END-OF-NIGHT RESULT SCREEN IN THE PACKAGED BUILD, AND PROVE IT CAN BE LEFT.
#
# WHY THIS FILE EXISTS
# --------------------
# w45_beta_driver.ps1 runs a full night and then kills the process in its `finally`
# block -- which is correct for what it measures (survives 360 s without crashing) and
# useless for this: the result screen appears at the SAME moment the driver stops
# observing. The one screen whose whole purpose is "the night ended and here is how"
# would be the one screen no packaged run ever saw.
#
# So this probe keeps the process alive past the win, screenshots the page, then clicks
# the primary row and checks that the game actually travelled -- because two different
# failures are possible and they look identical from a screenshot:
#   1. the page never appears            -> soft-lock (the defect being fixed)
#   2. the page appears but the row does -> still a soft-lock, now with a button on it
#      nothing (GetAbandonBlocker refusing the finished night is the historical cause)
#
# Success is LOG lines, not pixels: `menu state=NightResult paused=0` and
# `menu leave action=ReturnToMenu level=<destination>` are the product's own claims.
# The PNGs are for the eyes gate on top of them.
#
# The click discipline is the driver's, unchanged and for the same measured reasons
# (w45_geom_probe.ps1): a press is only sent once the cursor is VERIFIABLY on the row,
# and the row is only believed to have responded if the band repaints.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'diag'
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'
$ClientW = 1280
$ClientH = 720

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class W58D {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    // Process.MainWindowHandle reads Zero for minutes on this build while the window is
    // plainly on screen (measured 2026-10-26). EnumWindows is the fast path's fallback.
    // The pid is supplied by PowerShell rather than looked up with System.Diagnostics.Process:
    // under pwsh 7 that type is not in Add-Type's default reference set, and the first version of
    // this file failed to compile for exactly that reason (CS0234, "System.Diagnostics"). A
    // compile error in the probe would have looked like "the probe never ran".
    public static uint PidWanted = 0;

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
            if (PidWanted != 0 && pid != PidWanted) return true;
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

    // Counts pixels that changed by more than 8 total channel difference inside a rect.
    // ~35 000 px is a row hover; ~200 px is a miss.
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
        if ([W58D]::IsIconic($b.MainWindowHandle)) { continue }
        [void][W58D]::ShowWindow($b.MainWindowHandle, 6)
        $script:browsers += $b.MainWindowHandle
    }
    if ($script:browsers.Count -gt 0) { Start-Sleep -Milliseconds 700 }
}
function Restore-Browsers {
    foreach ($w in $script:browsers) { [void][W58D]::ShowWindow($w, 9) }
    $script:browsers = @()
}

function Get-Foreground([IntPtr]$h) {
    if ([W58D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W58D]::SwitchToThisWindow($h, $true)
    Start-Sleep -Milliseconds 600
    if ([W58D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W58D]::SetForegroundWindow($h)
    Start-Sleep -Milliseconds 400
    if ([W58D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W58D]::ShowWindow($h, 6); Start-Sleep -Milliseconds 600
    [void][W58D]::ShowWindow($h, 9); Start-Sleep -Milliseconds 700
    return ([W58D]::GetForegroundWindow() -eq $h)
}

function Shot([IntPtr]$h, [string]$name) { return [W58D]::Capture($h, "$SW\w58_$Tag`_$name.png") }

function Place-OnRow([IntPtr]$h, [int]$x, [int]$y, [int]$originX, [int]$originY) {
    for ($t = 0; $t -lt 20; $t++) {
        [void][W58D]::SetCursorPos($originX + $x, $originY + $y)
        Start-Sleep -Milliseconds 120
        $cp = New-Object W58D+POINT
        [void][W58D]::GetCursorPos([ref]$cp)
        if (($cp.X - $originX) -eq $x -and ($cp.Y - $originY) -eq $y) { return $true }
    }
    return $false
}

# Hover-gated row click. Returns the row's client Y on success, or -1.
# $BandY1 is the bottom of the region searched for a hover repaint: the main menu's rows
# live under y~90..280, the result page's sit lower because it has a sentence above them.
#
# ⛔ EVERYTHING INSIDE PRINTS WITH Write-Host, NOT Write-Output. Measured 2026-10-30: the
# first version used Write-Output, so `$y = Click-Row ...` captured the log lines into $y
# along with the return value, and `if ($y -lt 0)` then compared an ARRAY that contained a
# string. PowerShell compares string-to-int as a string, "  play1 y=152..." sort-before "0",
# so the test was TRUE on every attempt and the caller `continue`d past its own success --
# the click had worked, the night had started, and the probe reported "night started: False".
# Write-Host goes to the host stream and is never captured, which is what a log line wants.
function Click-Row([IntPtr]$h, [int]$originX, [int]$originY, [int[]]$Candidates, [int]$BandY1, [int]$MinHover, [string]$Label) {
    [void][W58D]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 400
    $parked = Shot $h "ref_$Label"
    foreach ($cand in $Candidates) {
        if (-not (Place-OnRow $h 400 $cand $originX $originY)) {
            Write-Host ("  $Label y=${cand}: cursor would not stay on the row -- skipped")
            continue
        }
        $hover = Shot $h "${Label}_hover_y$cand"
        $hp = [W58D]::Diff($parked, $hover, 40, 1250, 90, $BandY1)
        Write-Host ("  $Label y={0}: hover repaint={1} px, cursor verified" -f $cand, $hp)
        if ($hp -lt $MinHover) { continue }
        [W58D]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
        [W58D]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 900
        return [int]$cand
    }
    return [int]-1
}

# ---------------------------------------------------------------------------------------------
# DIAGNOSTIC BODY: is the mouse instrument broken, or is the RESULT page the only page that
# refuses a click?
#
# The control is the PAUSE page: same widget class, same SetScreen path, same ApplyInputMode -
# but opened while the night is still running. MainMenu already proved a click works once
# (Play closed the menu with a 229 572 px repaint). If the pause rows ALSO repaint under the
# cursor, the instrument is sound and the result page is the odd one out. If nothing repaints
# on the pause page either, the mouse stops reaching this window after gameplay starts, and the
# result page is innocent.
#
# It also re-measures the client origin, because the probe measured it once at startup and a
# window that the desktop moves afterwards would put every click in the wrong place - a
# measurement fault that reads exactly like a dead button.
Write-Output ("  exe: " + $Exe)

function Get-ClientInfo([IntPtr]$h) {
    $pt = New-Object W58D+POINT; $pt.X = 0; $pt.Y = 0
    [void][W58D]::ClientToScreen($h, [ref]$pt)
    $r = New-Object W58D+RECT
    [void][W58D]::GetWindowRect($h, [ref]$r)
    return @{ X = $pt.X; Y = $pt.Y; W = ($r.Right - $r.Left); H = ($r.Bottom - $r.Top);
              WX = $r.Left; WY = $r.Top }
}

Hide-Browsers
$p = $null
try {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
    Start-Sleep -Seconds 2

    $p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
    [W58D]::PidWanted = [uint32]$p.Id

    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 1
        $p.Refresh()
        if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode)"; break }
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
    }
    if ($h -eq [IntPtr]::Zero) {
        for ($k = 0; $k -lt 60; $k++) {
            $cand = [W58D]::FindGameWindow()
            if ($cand -ne [IntPtr]::Zero) { $h = $cand; break }
            Start-Sleep -Seconds 1
        }
    }
    if ($h -eq [IntPtr]::Zero) { throw 'no game window' }

    Start-Sleep -Seconds 14
    $fg = Get-Foreground $h
    $ci = Get-ClientInfo $h
    Write-Output ("  foreground=$fg client=({0},{1}) window rect=({2},{3}) {4}x{5}" -f $ci.X, $ci.Y, $ci.WX, $ci.WY, $ci.W, $ci.H)

    $menu = Shot $h 'menu'
    Write-Output "  menu shot: $menu"

    $y = Click-Row $h $ci.X $ci.Y @(152, 145, 160) 280 8000 'play'
    if ($y -eq -1) { throw 'the main menu did not accept the Play click, so this run cannot proceed' }
    Start-Sleep -Seconds 3
    $after = Shot $h 'after_play'
    $band = [W58D]::Diff($menu, $after, 40, 1250, 90, 280)
    Write-Output ("  Play clicked at y=$y, band repaint=$band px")

    Write-Output '  letting the night run 20 s, then pressing Escape'
    Start-Sleep -Seconds 20
    [W58D]::keybd_event(0x1B, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 120
    [W58D]::keybd_event(0x1B, 0, 2, [UIntPtr]::Zero)
    Start-Sleep -Seconds 3

    $ci2 = Get-ClientInfo $h
    Write-Output ("  after Escape: foreground=" + (Get-Foreground $h) + (" client=({0},{1}) window rect=({2},{3}) {4}x{5}" -f $ci2.X, $ci2.Y, $ci2.WX, $ci2.WY, $ci2.W, $ci2.H))

    $pause = Shot $h 'pause'
    $moved = [W58D]::Diff($after, $pause, 0, 1280, 0, 700)
    Write-Output ("  pause shot: $pause   frame delta vs the running night = $moved px")

    # --- the hover map -----------------------------------------------------------------------
    # Park the cursor clear, shoot, then walk a column of client Y values and measure how much
    # each one repaints. A row that highlights shows ~30 000 px; a miss shows ~0. This never
    # clicks, so it cannot press anything by accident.
    [void][W58D]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 400
    $ref = Shot $h 'ref_map'
    $hits = @()

    foreach ($yy in (100, 120, 140, 150, 160, 170, 180, 190, 200, 210, 220, 240, 260, 280, 300, 320, 340, 360, 380, 400, 420, 440, 460)) {
        [void][W58D]::SetCursorPos(20, 20)
        Start-Sleep -Milliseconds 90
        $placed = Place-OnRow $h 400 $yy $ci2.X $ci2.Y
        $cp = New-Object W58D+POINT
        [void][W58D]::GetCursorPos([ref]$cp)
        $img = Shot $h "map_y$yy"
        $px = [W58D]::Diff($ref, $img, 40, 1250, 90, 520)
        $landed = "(x=$($cp.X - $ci2.X),y=$($cp.Y - $ci2.Y))"
        Write-Output ("  y={0}: placed={1} cursorNow={2} repaint={3} px" -f $yy, $placed, $landed, $px)
        if ($px -gt 8000) { $hits += $yy }
    }
    Write-Output ("  rows that responded to hover: " + (($hits -join ', ')))

    # --- and the keyboard path, which is a real player path ----------------------------------
    Write-Output '  pressing DOWN then ENTER on the pause page'
    [W58D]::keybd_event(0x28, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 120
    [W58D]::keybd_event(0x28, 0, 2, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 400
    $afterDown = Shot $h 'after_down'
    Write-Output ("  DOWN repainted " + [W58D]::Diff($pause, $afterDown, 40, 1250, 90, 520) + " px")

    [W58D]::keybd_event(0x0D, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 120
    [W58D]::keybd_event(0x0D, 0, 2, [UIntPtr]::Zero)
    Start-Sleep -Seconds 2
    $afterEnter = Shot $h 'after_enter'
    Write-Output ("  ENTER repainted " + [W58D]::Diff($afterDown, $afterEnter, 0, 1280, 0, 700) + " px over the whole frame")
}
finally {
    if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force }
    Start-Sleep -Milliseconds 600
    Restore-Browsers
}
