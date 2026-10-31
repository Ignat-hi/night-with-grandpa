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
    [string]$Tag = 'result',
    [int]$NightSeconds = 480,
    [int]$ShotEverySeconds = 60,
    [int]$StartupSettleSeconds = 14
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
public class W57D {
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
        if ([W57D]::IsIconic($b.MainWindowHandle)) { continue }
        [void][W57D]::ShowWindow($b.MainWindowHandle, 6)
        $script:browsers += $b.MainWindowHandle
    }
    if ($script:browsers.Count -gt 0) { Start-Sleep -Milliseconds 700 }
}
function Restore-Browsers {
    foreach ($w in $script:browsers) { [void][W57D]::ShowWindow($w, 9) }
    $script:browsers = @()
}

function Get-Foreground([IntPtr]$h) {
    if ([W57D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W57D]::SwitchToThisWindow($h, $true)
    Start-Sleep -Milliseconds 600
    if ([W57D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W57D]::SetForegroundWindow($h)
    Start-Sleep -Milliseconds 400
    if ([W57D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W57D]::ShowWindow($h, 6); Start-Sleep -Milliseconds 600
    [void][W57D]::ShowWindow($h, 9); Start-Sleep -Milliseconds 700
    return ([W57D]::GetForegroundWindow() -eq $h)
}

function Shot([IntPtr]$h, [string]$name) { return [W57D]::Capture($h, "$SW\w57_$Tag`_$name.png") }

function Place-OnRow([IntPtr]$h, [int]$x, [int]$y, [int]$originX, [int]$originY) {
    for ($t = 0; $t -lt 20; $t++) {
        [void][W57D]::SetCursorPos($originX + $x, $originY + $y)
        Start-Sleep -Milliseconds 120
        $cp = New-Object W57D+POINT
        [void][W57D]::GetCursorPos([ref]$cp)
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
    [void][W57D]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 400
    $parked = Shot $h "ref_$Label"
    foreach ($cand in $Candidates) {
        if (-not (Place-OnRow $h 400 $cand $originX $originY)) {
            Write-Host ("  $Label y=${cand}: cursor would not stay on the row -- skipped")
            continue
        }
        $hover = Shot $h "${Label}_hover_y$cand"
        $hp = [W57D]::Diff($parked, $hover, 40, 1250, 90, $BandY1)
        Write-Host ("  $Label y={0}: hover repaint={1} px, cursor verified" -f $cand, $hp)
        if ($hp -lt $MinHover) { continue }
        [W57D]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
        [W57D]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 900
        return [int]$cand
    }
    return [int]-1
}

# ⛔ THE LOG IS REWOUND AT LAUNCH, SO A LINE-OFFSET BASELINE IS THE WRONG INSTRUMENT.
#
# Measured 2026-10-30 (w57_result2): the probe recorded "baseline: 1923 lines" from the
# PREVIOUS session's log, the game then truncated the file and wrote its own run, and every
# poll compared the new file against a line number that now meant nothing. The win happened,
# the result screen appeared, and the probe reported "the result screen was NEVER announced".
# The old file's own tail (a previous night's `menu state=NightResult`) would also have been
# a false POSITIVE with a naive whole-file read, so the fix is a timestamp guard, not a
# bigger read: a matching line only counts if its own in-log clock is newer than this launch.
# The in-log clock is local wall clock and agrees to the second with the shell's own clock -
# checked in this very run (menu at 11.54.04 against a launch at 11:54:0x).
function Read-LogShared([string]$path) {
    if (-not (Test-Path $path)) { return @() }
    try {
        $fs = [System.IO.File]::Open($path, [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read,
            ([System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete))
        try {
            $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8)
            $text = $sr.ReadToEnd()
        } finally { $fs.Dispose() }
    } catch {
        # A reader that cannot open the file is not "no lines": say so once, loudly.
        Write-Host ("  log reader could not open the file: " + $_.Exception.Message)
        return @()
    }
    return @($text -split "`r?`n")
}

function Get-LogOpenTime([string[]]$lines) {
    foreach ($l in $lines) {
        if ($l -match '^Log file open, (\d{2}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})') {
            try {
                return [datetime]::ParseExact($matches[1], 'MM/dd/yy HH:mm:ss',
                    [System.Globalization.CultureInfo]::InvariantCulture)
            } catch { return $null }
        }
        if ($l.Trim().Length -gt 0) { return $null }
    }
    return $null
}

# Returns THIS launch's lines, or @() while the file still belongs to the previous session.
#
# ⛔ Freshness is read from the file's OWN `Log file open` line, never from a clock comparison.
# Measured 2026-10-30 on this build: the game rewinds the log at launch, the `Log file open`
# line carries the real wall clock (`10/30/26 17:04:11`), and every in-log line stamp runs
# EXACTLY 5 HOURS BEHIND it (`[2026.10.30-12.04.15]`). The first version of this probe guarded
# with wall-clock time and therefore discarded the whole run: it reported "the result screen was
# NEVER announced" for a night whose own log contained `menu state=NightResult paused=0`. Two
# clocks is one clock too many -- compare the open-stamp with the launch, which share a clock.
function Get-RunLines([string]$path, [datetime]$launched) {
    $lines = Read-LogShared $path
    if ($lines.Count -eq 0) { return @() }
    $open = Get-LogOpenTime $lines
    if ($null -eq $open -or $open -lt $launched.AddSeconds(-120)) { return @() }
    return $lines
}

function Find-LogLine([string[]]$lines, [string]$pattern) {
    return @($lines | Where-Object { $_ -match $pattern })
}

$log = Join-Path (Split-Path (Split-Path (Split-Path $Exe -Parent) -Parent) -Parent) 'Saved\Logs\NightWithGrandpa.log'
Write-Output "log: $log"
if (Test-Path $log) { Write-Output ("pre-launch log: " + ([System.IO.File]::ReadAllLines($log)).Count + " lines (the game rewinds this file on launch)") }
$LaunchTime = Get-Date
Write-Output ("launch wall clock: " + $LaunchTime.ToString("yyyy.MM.dd-HH.mm.ss"))

Hide-Browsers
$p = $null
$verdict = @()
try {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
    Start-Sleep -Seconds 2

    Write-Output "launch: $Exe -windowed -ResX=$ClientW -ResY=$ClientH -nosplash"
    $p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', "-ResX=$ClientW", "-ResY=$ClientH", '-nosplash') -PassThru
    [W57D]::PidWanted = [uint32]$p.Id

    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 1
        $p.Refresh()
        if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode) after ${i}s"; break }
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
    }
    if ($h -eq [IntPtr]::Zero) {
        for ($k = 0; $k -lt 60; $k++) {
            $cand = [W57D]::FindGameWindow()
            if ($cand -ne [IntPtr]::Zero) { $h = $cand; Write-Output "window=$h from EnumWindows after MainWindowHandle read 0"; break }
            Start-Sleep -Seconds 1
        }
    }
    if ($h -eq [IntPtr]::Zero) { Write-Output 'ABORT: no game window'; exit 2 }
    Write-Output "window=$h title='$($p.MainWindowTitle)'"

    Start-Sleep -Seconds $StartupSettleSeconds
    $fg = Get-Foreground $h
    $o = New-Object W57D+POINT; $o.X = 0; $o.Y = 0
    [void][W57D]::ClientToScreen($h, [ref]$o)
    Write-Output "foreground=$fg client origin=($($o.X),$($o.Y))"

    $menu = Shot $h 'menu'
    Write-Output "menu screenshot: $menu"

    # --- start the night ----------------------------------------------------------------------
    $started = $false
    for ($attempt = 1; $attempt -le 4 -and -not $started; $attempt++) {
        [void](Get-Foreground $h)
        $y = Click-Row $h $o.X $o.Y @(152, 145, 160) 280 8000 "play$attempt"
        if ($y -eq -1) { continue }
        Start-Sleep -Seconds 3
        $after = Shot $h "after_play_a${attempt}"
        $band = [W57D]::Diff($menu, $after, 40, 1250, 90, 280)
        Write-Output ("  after press: band={0} px" -f $band)
        if ($band -gt 150000) { $started = $true; Write-Output '  the rows are gone -- the menu closed' }
    }
    Write-Output "night started: $started"
    if (-not $started) { throw 'the night never started, so there is nothing to observe' }

    # --- wait for the night to end --------------------------------------------------------------
    # The result screen is announced by the subsystem's own state line. Polling the LOG rather
    # than the clock is deliberate: 480 s of wall clock would be a guess about how far the night
    # had got, and a guess that silently succeeds when the page never appears is not a test.
    $t0 = Get-Date
    $elapsed = 0
    $lastShot = 0
    $sawResult = $false
    $runLines = @()
    while ($elapsed -lt $NightSeconds) {
        Start-Sleep -Seconds 5
        $elapsed = [int]((Get-Date) - $t0).TotalSeconds
        $p.Refresh()
        if ($p.HasExited) { Write-Output "process exited at ${elapsed}s code=$($p.ExitCode)"; break }

        if ($elapsed - $lastShot -ge $ShotEverySeconds) {
            $lastShot = $elapsed
            $s = Shot $h ("night_t{0:d3}" -f $elapsed)
            Write-Output "t=${elapsed}s shot=$s"
        }

        $runLines = Get-RunLines $log $LaunchTime
        if ((Find-LogLine $runLines 'menu state=NightResult').Count -gt 0) {
            $sawResult = $true
            Write-Output "t=${elapsed}s the log announced the result screen"
            break
        }
    }

    $runLines = Get-RunLines $log $LaunchTime
    if ($runLines.Count -eq 0) { Write-Output '  the log still belongs to a previous session -- nothing read from it' }
    $outcomeLines = @(Find-LogLine $runLines 'night survived|night failed|OnNightSurvived|OnNightFailed|dawn_timer')
    foreach ($line in $outcomeLines) { Write-Output ("  outcome: " + $line.Trim()) }

    if (-not $sawResult) {
        Write-Output 'VERDICT: the result screen was NEVER announced'
        $verdict += 'no-result-screen'
    } else {
        # The entrance animates; three seconds is the pause page's own settle budget.
        Start-Sleep -Seconds 3
        $resultShot = Shot $h 'result_page'
        Write-Output "result screenshot: $resultShot"
        $stateLines = @(Find-LogLine (Get-RunLines $log $LaunchTime) 'menu state=NightResult|menu widget visible=1 screen=NightResult')
        foreach ($line in $stateLines) { Write-Output ("  state: " + $line.Trim()) }
        $verdict += 'result-screen-shown'

        # --- and now the half that a screenshot cannot prove: leave it ---------------------
        Write-Output '--- clicking the primary row ---'
        [void](Get-Foreground $h)
        $rowY = Click-Row $h $o.X $o.Y @(165, 172, 158, 178, 162, 170, 168) 230 8000 'return'
        if ($rowY -eq -1) {
            Write-Output 'VERDICT: no row repainted under the cursor -- the page may be drawn but not clickable'
            $verdict += 'no-clickable-row'
        } else {
            Write-Output "clicked the row at client y=$rowY"
            $leave = @()
            for ($w = 0; $w -lt 15 -and $leave.Count -eq 0; $w++) {
                Start-Sleep -Seconds 1
                $leave = @(Find-LogLine (Get-RunLines $log $LaunchTime) 'menu leave action=|menu state=MainMenu|menu world paused=')
            }
            foreach ($line in $leave) { Write-Output ("  leave: " + $line.Trim()) }
            if (@($leave | Where-Object { $_ -match 'menu leave action=' }).Count -gt 0) {
                $verdict += 'left-the-result-screen'
            } else {
                $verdict += 'click-proven-but-no-leave-log'
            }
            $afterShot = Shot $h 'after_return'
            Write-Output "after-return screenshot: $afterShot"
        }
    }
}
finally {
    if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force }
    Start-Sleep -Milliseconds 600
    Restore-Browsers
}

Write-Output ("VERDICT: " + ($verdict -join ', '))
