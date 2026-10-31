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

function Shot([IntPtr]$h, [string]$name) { return [W58D]::Capture($h, "$SW\w60_$Tag`_$name.png") }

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
# THE RESULT-PAGE EXIT PROBE, REWRITTEN AFTER THE DIAGNOSTIC THAT EXPLAINED THE FIRST FAILURE.
#
# WHAT w57_result4 ACTUALLY MEASURED, AND WHY ITS VERDICT WAS VOID
# --------------------------------------------------------------
# w57_result4 printed `foreground=False` at launch (_staging\w57_result4.log:6) and then reported
# six of seven placements as "cursor would not stay on the row" and the one that stuck as
# `hover repaint=0 px` (:29-:35). Read alone, that says "the result page is drawn but not
# clickable". It says no such thing: an UNFOCUSED window receives no WM_MOUSEMOVE, so it cannot
# highlight a row, and a cursor that a background process parks over another application's window
# is exactly the cursor the OS is entitled to move back.
#
# The control that settles it is _staging\w58_click_diag.ps1, run with foreground=True: on the
# SAME executable, AFTER gameplay had started, the PAUSE page's rows repainted 35 582 px under the
# cursor -- the same magnitude as the main menu's Play row -- and DOWN/ENTER moved focus and
# resumed the world (38 473 / 553 048 px). So the widget, the SetScreen path, ApplyInputMode and
# the mouse instrument all work once the window owns the foreground. The only variable w57 left
# unmeasured was focus.
#
# This probe therefore refuses to click until it has PROVEN focus, and it measures a noise floor
# before it believes a hover: the result page is drawn over a LIVE, UNPAUSED world by design
# (GNMenuSystem.cpp:952-962), so two frames differ even with the cursor parked. A row hover is
# ~35 000 px; the park's own motion under a scrim is the thing that could fake one.
#
# Success is the product's own log line: `menu leave action=ReturnToMenu level=<destination>`
# (GNMenuSystem.cpp:1181). A screenshot alone cannot distinguish "the click landed" from
# "the click landed on nothing".

$proj = Split-Path (Split-Path (Split-Path $Exe -Parent) -Parent) -Parent
$logPath = Join-Path $proj 'Saved\Logs\NightWithGrandpa.log'
Write-Host ("  exe: " + $Exe)
Write-Host ("  log: " + $logPath)

# ⛔ READALLINES CANNOT OPEN THIS FILE, AND THE FIRST VERSION OF THIS PROBE REPORTED A FALSE ZERO
# BECAUSE OF IT. Measured 2026-10-31: while the game runs, every attempt throws
#   "The process cannot access the file ... because it is being used by another process."
# The catch below swallowed twelve of those and returned an empty array, and an empty array makes
# Find-LogLine answer "the needle is not there" -- so a probe that could not read the log at all
# printed "the result screen never appeared within 400 s" for a night whose log said, in four
# consecutive lines, that it had. AGENTS.md 3 trap 5b: a count of 0 that came from an exception
# is not a result.
#
# The file is held exclusively, so it must be opened with FileShare::ReadWrite. And a total
# failure now THROWS instead of returning nothing: "I could not look" and "it is not there" must
# never be the same answer.
function Read-LogLines {
    for ($t = 0; $t -lt 12; $t++) {
        try {
            $fs = [System.IO.File]::Open($logPath, [System.IO.FileMode]::Open,
                [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
            try {
                $sr = New-Object System.IO.StreamReader($fs)
                $text = $sr.ReadToEnd()
                $sr.Dispose()
            }
            finally { $fs.Dispose() }
            return ($text -split "`r?`n")
        }
        catch { Start-Sleep -Milliseconds 400 }
    }
    throw "the log could not be opened with FileShare.ReadWrite after 12 attempts: $logPath"
}
function Find-LogLine([string[]]$Lines, [string]$Needle) {
    for ($i = $Lines.Count - 1; $i -ge 0; $i--) {
        if ($Lines[$i].Contains($Needle)) { return [string]$Lines[$i] }
    }
    return [string]''
}
function Get-ClientInfo([IntPtr]$h) {
    $pt = New-Object W58D+POINT; $pt.X = 0; $pt.Y = 0
    [void][W58D]::ClientToScreen($h, [ref]$pt)
    $r = New-Object W58D+RECT
    [void][W58D]::GetWindowRect($h, [ref]$r)
    return @{ X = $pt.X; Y = $pt.Y; W = ($r.Right - $r.Left); H = ($r.Bottom - $r.Top) }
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
        if ($p.HasExited) { throw "EXITED_EARLY code=$($p.ExitCode)" }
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

    # --- focus is a precondition, not a formality ---------------------------------------------
    $fg = $false
    for ($f = 0; $f -lt 8; $f++) {
        $fg = Get-Foreground $h
        if ($fg) { break }
        Start-Sleep -Milliseconds 700
    }
    $ci = Get-ClientInfo $h
    Write-Host ("  foreground={0} client=({1},{2})" -f $fg, $ci.X, $ci.Y)
    if (-not $fg) { throw 'the game window never took the foreground, so no click in this run would mean anything (this is exactly what voided w57_result4)' }

    $menu = Shot $h 'menu'
    Write-Host "  menu shot: $menu"

    $y = Click-Row $h $ci.X $ci.Y @(152, 145, 160) 280 8000 'play'
    if ($y -eq -1) { throw 'the main menu did not accept the Play click' }
    Start-Sleep -Seconds 3
    $after = Shot $h 'after_play'
    Write-Host ("  Play clicked at y=$y, band repaint={0} px" -f [W58D]::Diff($menu, $after, 40, 1250, 90, 280))

    # --- wait for the night to end, watching the log ------------------------------------------
    Write-Host '  waiting for the night to end (up to 400 s)'
    $result = ''
    $t0 = Get-Date
    $deadline = $t0.AddSeconds(430)
    $nextShot = 60
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 3
        $p.Refresh()
        if ($p.HasExited) { throw "the game exited during the night, code=$($p.ExitCode)" }
        $elapsed = [int]((Get-Date) - $t0).TotalSeconds
        if ($elapsed -ge $nextShot) {
            $snap = Shot $h "night_t$nextShot"
            Write-Host "  t=${elapsed}s shot=$snap"
            $nextShot += 60
        }
        $lines = Read-LogLines
        $result = Find-LogLine $lines 'menu state=NightResult'
        if ($result -ne '') { Write-Host "  t=${elapsed}s the log announced the result screen"; break }
    }
    if ($result -eq '') { throw 'the result screen never appeared within 400 s' }

    Start-Sleep -Seconds 2
    $outcome = Find-LogLine (Read-LogLines) 'night survived state='
    Write-Host ("  outcome: " + $outcome)
    Write-Host ("  state: " + $result)

    $page = Shot $h 'result_page'
    Write-Host "  result screenshot: $page"

    # --- focus again: 6 minutes have passed and the desktop is shared --------------------------
    $fg2 = Get-Foreground $h
    $ci2 = Get-ClientInfo $h
    Write-Host ("  at the result page: foreground={0} client=({1},{2})" -f $fg2, $ci2.X, $ci2.Y)
    if (-not $fg2) { throw 'the window lost the foreground during the night, so a click now would be unmeasurable' }

    # --- the noise floor, measured before any hover is believed -------------------------------
    [void][W58D]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 500
    $n1 = Shot $h 'noise1'
    Start-Sleep -Milliseconds 400
    $n2 = Shot $h 'noise2'
    $noise = [W58D]::Diff($n1, $n2, 40, 1250, 90, 300)
    $bar = [Math]::Max(8000, $noise * 2)
    Write-Host ("  live-world noise floor over the page band = $noise px; a row must beat $bar px")

    # --- the hover map ------------------------------------------------------------------------
    $ref = $n2
    $hits = @()
    foreach ($yy in (130, 138, 146, 154, 162, 170, 178, 186, 194, 202, 210, 218, 226)) {
        [void][W58D]::SetCursorPos(20, 20)
        Start-Sleep -Milliseconds 120
        $placed = Place-OnRow $h 400 $yy $ci2.X $ci2.Y
        $cp = New-Object W58D+POINT
        [void][W58D]::GetCursorPos([ref]$cp)
        $img = Shot $h "map_y$yy"
        $px = [W58D]::Diff($ref, $img, 40, 1250, 90, 300)
        Write-Host ("  y={0}: placed={1} cursorNow=(x={2},y={3}) repaint={4} px" -f $yy, $placed, ($cp.X - $ci2.X), ($cp.Y - $ci2.Y), $px)
        if ($px -gt $bar) { $hits += $yy }
    }
    Write-Host ("  rows that responded to hover: " + (($hits -join ', ')))

    if ($hits.Count -eq 0) {
        Write-Host 'VERDICT: the result page is drawn but NO row highlights under a focused cursor'
        Write-Host '  falling back to the keyboard, which w58 proved works on this widget:'
        Write-Host '  DOWN moves focus to the first row, ENTER activates it.'
        [W58D]::keybd_event(0x28, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 120
        [W58D]::keybd_event(0x28, 0, 2, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 500
        $afterDown = Shot $h 'kb_down'
        Write-Host ("  DOWN repainted " + [W58D]::Diff($page, $afterDown, 40, 1250, 90, 300) + " px")
        [W58D]::keybd_event(0x0D, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 120
        [W58D]::keybd_event(0x0D, 0, 2, [UIntPtr]::Zero)
        Start-Sleep -Seconds 3
    }
    else {
        $target = $hits[0]
        Write-Host "  clicking the first responsive row at y=$target"
        $clicked = Click-Row $h $ci2.X $ci2.Y @($target) 300 $bar 'return'
        Write-Host "  Click-Row returned $clicked"
        Start-Sleep -Seconds 3
    }

    # --- the only evidence that counts -------------------------------------------------------
    $p.Refresh()
    $alive = -not $p.HasExited
    $lines = Read-LogLines
    $leave = Find-LogLine $lines 'menu leave action='
    $visible = Find-LogLine $lines 'menu widget visible='
    $state = Find-LogLine $lines 'menu state='
    Write-Host ("  process alive={0}" -f $alive)
    Write-Host ("  last widget line: " + $visible)
    Write-Host ("  last state  line: " + $state)
    Write-Host ("  LEAVE LINE: " + $leave)
    $after = Shot $h 'after_leave'
    Write-Host "  post-click screenshot: $after"
    if ($leave.Contains('ReturnToMenu')) {
        Write-Host 'VERDICT: result-screen-exitable (ReturnToMenu was dispatched and the game travelled)'
    }
    elseif ($leave -ne '') {
        Write-Host ("VERDICT: the row worked but dispatched a different action: " + $leave)
    }
    else {
        Write-Host 'VERDICT: no leave line -- the row did not dispatch anything'
    }
}
finally {
    if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force }
    Start-Sleep -Milliseconds 600
    Restore-Browsers
}
